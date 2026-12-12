"""
plate.py - FSDT mode of the agent: a GIVEN laminated plate under transverse pressure -> deflection, ply stresses.
  (1) LLM fills a form (PLATE_SCHEMA) from the text; Python checks every field against the text: stacking sequence,
      thicknesses and material as the CLT analysis (llm.build_problem); plate size, pressure, load shape, edges and
      G13 / G23 read by Python too (the text wins; a value that is not written in the text is not used)
  (2) ply properties: measured (CSV) or ML prediction, as the CLT analysis (materials.ply_properties); G13 and G23
      are not in the data: from the text if written, else ASSUMED (G13 = G12, G23 = E2 / (2 (1 + 0.45)))
  (3) MATLAB CS-DSG3 finite elements (fsdt.fem, matlab/fsdt/csdsg3_laminate_plate.m) + checks by Python: the
      closed-form Navier solution for cross-ply laminates, else the change between two meshes; the same plate without
      transverse shear (classical plate theory) gives the share of the transverse shear in the deflection
  (4) LLM explains -> guardrail: every number must be one of the data and be named as what it is, the safe / not
      safe verdict and every comparison must be true; one retry, else a pre-built Python explanation
Scope: rectangular plate, all four edges simply supported, uniform or sinusoidal pressure, any stacking sequence of
one material; linear, static. Not covered: clamped or free edges, point / patch loads, in-plane loads together with
the pressure, buckling, vibration, holes, interlaminar (transverse shear) failure.
Run: python plate.py "Thick plate [0/90]s, 2 mm plies, CFRP, 200 mm x 200 mm, uniform pressure 0.5 MPa"
"""
from __future__ import annotations

import argparse
import re
import sys
import time

import numpy as np

import fsdt
import llm
import unit_reader
from compare_check import comparison_issues
from llm import MATERIAL_DB, SCHEMA_LENGTHS, _qty
from materials import DATA, MissingPropertyError, given_spans, ply_properties
from numwords import convert as numbers_from_words

NU23_ASSUMED = 0.45
MESH_FINE = 64            # elements per side of the longer edge (two triangles per cell)
ALPHA_STAB = 0.1
STRESS_UNITS = unit_reader.STRESS      # every unit of pressure and modulus that Python reads (factor to Pa)
SCHEMA_PRESSURES = ("Pa", "kPa", "MPa", "N/m2", "N/mm2", "psi", "bar", "ksi")   # offered to the LLM in the schema
SCHEMA_MODULI = ("Pa", "MPa", "GPa", "ksi", "Msi")
SCHEMA_SIDES = ("mm", "cm", "m", "in")
_N = r"(\d+(?:[.,]\d+)?(?:[eE][-+]?\d+)?)"
_LEN = {u: unit_reader.LENGTH[unit_reader.canonical_unit(u, "length")]
        for u in ("mm", "cm", "m", "in", "inch", "inches", "ft")}
_SIDE = r"(mm|cm|m|inch(?:es)?|in|ft)"                       # units of a plate side
_NOT_WORD_IN = r"(?!\s+(?:the|a|an|x|y|one|each|both)\b)"    # "4 in the x direction": not inches
_PU = (r"(kPa|MPa|Pa|k?N\s*/\s*mm\s*(?:²|\^?2)|[kM]?N\s*/\s*m\s*(?:²|\^?2)|psi|ksi|bar)\b")
PRESSURE_WORDS = (r"pressure|áp\s+suất|áp\s+lực|\bq0?\s*=|transverse\s+load|lateral\s+load|distributed\s+load|"
                  r"tải\s+(?:trọng\s+)?(?:phân\s+bố|ngang|vuông\s+góc)|load(?:ed)?\b|tải")
SINE_WORDS = r"sinusoidal|\bsine\b|\bsin\s*\(|hình\s+sin|dạng\s+sin"
UNIFORM_WORDS = r"uniform|evenly|đều|phân\s+bố\s+đều"
SS_WORDS = r"simply[- ]supported|simple\s+supports?|pinned|hinged|tựa\s+đơn|tựa\s+khớp|liên\s+kết\s+khớp|gối\s+tựa\s+đơn"
UNSUPPORTED_EDGES = (r"\bclamped\b|\bfixed\s+(?:edges?|support)|\bbuilt[- ]in\b|\bencastr|\bcantilever|free\s+edges?|"
                     r"edges?\s+(?:are\s+)?free|one\s+edge\s+free|ngàm|tự\s+do|công\s+xôn")
UNSUPPORTED_LOADS = (r"point\s+load|concentrated|central\s+load|patch\s+load|line\s+load|tải\s+(?:trọng\s+)?tập\s+trung|"
                     r"lực\s+tập\s+trung|hydrostatic|\bbuckl|mất\s+ổn\s+định|vibration|natural\s+frequenc|dao\s+động|"
                     r"\bhole\b|cutout|\blỗ\b")
EDGES = ["simply supported", "clamped", "free", "mixed", "not given"]


class PlateRefusal(ValueError):
    """The request is outside the FSDT plate mode (the message says what is supported)."""


SUPPORTED = ("supported: a rectangular plate with ALL edges simply supported, a uniform or sinusoidal transverse "
             "pressure (Pa, kPa, MPa, psi), a given stacking sequence and ply thickness, plate size 'a x b' / "
             "'a = .., b = ..'. Not supported: clamped or free edges, point loads, in-plane loads with the pressure, "
             "buckling, vibration, holes")

PLATE_SCHEMA = {
    "type": "object",
    "properties": {
        "fibre_words": {"type": "string"},
        "material_name": {"type": "string"},
        "material": {"type": "string", "enum": list(MATERIAL_DB)},
        "layup": {"type": "string"},
        "ply_thickness": _qty(SCHEMA_LENGTHS),
        "total_thickness": _qty(SCHEMA_LENGTHS),
        "ply_thickness_list": {"type": "array", "items": _qty(SCHEMA_LENGTHS)},
        "plate_a": _qty(SCHEMA_SIDES),
        "plate_b": _qty(SCHEMA_SIDES),
        "pressure": _qty(SCHEMA_PRESSURES),
        "load_shape": {"type": "string", "enum": ["uniform", "sinusoidal", "other"]},
        "edges": {"type": "string", "enum": EDGES},
        "G13": _qty(SCHEMA_MODULI),
        "G23": _qty(SCHEMA_MODULI),
    },
    "required": ["fibre_words", "material_name", "material", "layup", "ply_thickness", "total_thickness",
                 "ply_thickness_list", "plate_a", "plate_b", "pressure", "load_shape", "edges", "G13", "G23"],
}

PLATE_PROMPT = """You read a request about a composite laminated PLATE under a transverse (out-of-plane) pressure and
fill in a form. Copy the values exactly as they are written in the text (same number, same unit); do not compute or
convert anything. Use value 0 when a quantity is not written.

- fibre_words: the words of the text that name the fibre or material ("" if none)
- material_name: the material system named in the text, e.g. "T300/5208" ("" if none)
- material: the fibre class, one of {materials}
- layup: the stacking sequence as written, e.g. "[0/90]s" or "0/45/-45/90"
- ply_thickness: thickness of ONE ply; total_thickness: thickness of the whole laminate (if written)
- ply_thickness_list: only if the text gives a different thickness for each ply, else []
- plate_a, plate_b: the plate lengths along x and y (a square plate: both equal)
- pressure: the transverse pressure (its magnitude; for a sinusoidal load, its peak value q0)
- load_shape: "uniform", "sinusoidal" or "other" (point load, patch load...)
- edges: the support of the plate edges: "simply supported", "clamped", "free", "mixed" or "not given"
- G13, G23: transverse shear moduli, only if written in the text

TEXT:
{text}

Answer only with JSON."""


# ---------------------------------------------------------------------------------------------- step 1: the form
def _f(s):
    return float(s.replace(",", "."))


def read_text_values(text):
    """Plate size, pressure, load shape and edges read by Python from the text (None = not written)."""
    out = {"plate": None, "pressures": [], "pressure_spans": [], "shape": None, "edges": None, "unsupported": [],
           "G13": None, "G23": None}
    for p in (_N + r"\s*" + _SIDE + r"?\s*[x×*]\s*" + _N + r"\s*" + _SIDE + r"\b" + _NOT_WORD_IN,
              r"\ba\s*=\s*" + _N + r"\s*" + _SIDE + r"\b[^.;]*?\bb\s*=\s*" + _N + r"\s*" + _SIDE + r"\b"):
        m = re.search(p, text, flags=re.IGNORECASE)
        if m:
            u1 = (m.group(2) or m.group(4)).lower()
            a, b = _f(m.group(1)) * _LEN[u1], _f(m.group(3)) * _LEN[m.group(4).lower()]
            if a >= 0.01 and b >= 0.01:       # plate sizes, not "8 x 0.125 mm"
                out["plate"] = (a, b)
                break
    if out["plate"] is None:
        m = re.search(r"(?:square\s+(?:plate|panel)[^.;]{0,30}?(?:side|edge|of)\s*(?:length\s*)?(?:of|=|:)?\s*|"
                      r"(?:side|edge)\s+length\s*(?:of|=|:)?\s*|tấm\s+vuông[^.;]{0,20}?cạnh\s*(?:dài\s*)?(?:=|:|là)?\s*|"
                      r"cạnh\s+(?:dài\s+)?(?:=|:|là)?\s*)" + _N + r"\s*" + _SIDE + r"\b", text, flags=re.IGNORECASE)
        if m:
            a = _f(m.group(1)) * _LEN[m.group(2).lower()]
            out["plate"] = (a, a)
    for m in re.finditer(r"(?<![\w.])" + _N + r"\s*" + _PU, text):
        lo = text.rfind(".", 0, m.start()) + 1
        clause = text[max(lo, m.start() - 80):m.end() + 40].lower()
        if re.search(PRESSURE_WORDS, clause) and not re.search(r"\b(?:x|y)[tc]\b|\bs\s*=|strength|modul|độ\s+bền|"
                                                               r"mô\s*đun|\bg1[23]\b|\bg23\b|\be[12]\b",
                                                               text[max(lo, m.start() - 25):m.start()].lower()):
            out["pressures"].append((_f(m.group(1)) * STRESS_UNITS[unit_reader.canonical_unit(m.group(2), "stress")],
                                     m.group(0)))
            out["pressure_spans"].append(m.span())
    low = text.lower()
    out["shape"] = ("sine" if re.search(SINE_WORDS, low) else "uniform" if re.search(UNIFORM_WORDS, low) else None)
    out["edges"] = "simply supported" if re.search(SS_WORDS, low) else None
    out["unsupported"] = [m.group(0) for m in re.finditer(UNSUPPORTED_EDGES + "|" + UNSUPPORTED_LOADS, low)]
    for key in ("G13", "G23"):
        m = re.search(r"\b" + key + r"\s*(?:=|:|is|of|là|bằng)?\s*" + _N + r"\s*(GPa|MPa|kPa|Pa|Msi|ksi|psi)\b", text)
        if m:
            out[key] = _f(m.group(1)) * STRESS_UNITS[m.group(2)]
    return out


def mask_pressures(text, tv=None):
    """The text with the pressure quantities blanked out ("10 N/m²" is not an in-plane load of 10 N/m)."""
    tv = tv or read_text_values(text)
    for s0, s1 in tv["pressure_spans"]:
        text = text[:s0] + " " * (s1 - s0) + text[s1:]
    return text


def has_inplane_loads(text, tv=None):
    t = mask_pressures(text, tv)
    return bool(llm._load_quantities(t) or re.search(llm._LOAD_SYMBOL + llm._ASSIGN + r"[-+]?\d", t))


def _stress(v):
    """A pressure or a modulus of the form -> (Pa, why it cannot be read). Providers that do not enforce the JSON schema
    (gpt-oss through Hugging Face) write "0.5 MPa" or a bare 0; a number without a unit is not used."""
    q = unit_reader.read(v, "stress")
    if q.problem == "" or (q.problem == "blank" and isinstance(v, dict)):
        return q.si, ""
    return None, "" if q.problem in ("blank", "no unit") else q.problem


def _written_with_unit(si, text, units_table):
    """The SI value is written in the text as a number followed by one of the units of the table ("300 mm")."""
    for m in re.finditer(r"(?<![\w.])" + _N + r"\s*(" + "|".join(sorted(map(re.escape, units_table), key=len,
                                                                       reverse=True)) + r")\b", text):
        if si > 0 and abs(_f(m.group(1)) * units_table[m.group(2)] - si) <= 1e-9 * si:
            return True
    return False


def build_spec(raw, text):
    """Raw LLM form + text -> checked plate problem (dict). Raises PlateRefusal or ValueError."""
    text = numbers_from_words(text)[0]
    tv = read_text_values(text)
    notes, defaults = [], []
    if tv["unsupported"]:
        raise PlateRefusal(f"the request asks for '{tv['unsupported'][0]}', which this mode does not handle. "
                           + SUPPORTED)
    if raw.get("edges") in ("clamped", "free", "mixed") and not tv["edges"]:
        raise PlateRefusal(f"the LLM read the edges as '{raw['edges']}'. " + SUPPORTED)
    if has_inplane_loads(text, tv):
        raise PlateRefusal("the text gives in-plane loads (N or M per length) together with the plate problem. "
                           + SUPPORTED)
    raw = llm.quantity_objects(raw, text, ("plate_a", "plate_b"), notes=notes)   # the thicknesses: llm.build_problem
    problem, warnings = llm.build_problem({k: raw.get(k) for k in ("fibre_words", "material_name", "material", "layup",
                                                                   "ply_thickness", "total_thickness",
                                                                   "ply_thickness_list")} | {"loads": []},
                                          text, plate=True)
    notes += warnings

    # plate size
    def length(key):
        q = raw.get(key) or {}
        v, u = float(q.get("value", 0) or 0), q.get("unit")
        return v * _LEN[u] if v > 0 and u in _LEN else None
    a_llm, b_llm = length("plate_a"), length("plate_b")
    if tv["plate"]:
        a, b = tv["plate"]
        if (a_llm, b_llm) not in ((None, None),) and not (a_llm and b_llm and abs(a_llm - a) <= 1e-9 * a and
                                                       abs(b_llm - b) <= 1e-9 * b):
            notes.append(f"LLM read the plate as {a_llm} m x {b_llm} m, the text gives {a:g} m x {b:g} m -> using the "
                         "text")
    elif a_llm and b_llm and _written_with_unit(a_llm, text, _LEN) and _written_with_unit(b_llm, text, _LEN):
        a, b = a_llm, b_llm
    else:
        raise PlateRefusal("the plate size is not written in a form the program can check (write e.g. '300 mm x "
                           "200 mm' or 'a = 0.3 m, b = 0.2 m'). " + SUPPORTED)
    if max(a, b) / min(a, b) > 4:
        raise PlateRefusal(f"the plate is {a:g} m x {b:g} m: aspect ratio above 4 is outside the tested range. "
                           + SUPPORTED)

    # pressure
    q_llm, why = _stress(raw.get("pressure"))
    if why:
        notes.append(f"LLM gave the pressure '{unit_reader.show(raw['pressure'])}': {why} -> not used")
    found = sorted({round(v, 9) for v, _ in tv["pressures"]})
    if len(found) > 1:
        raise PlateRefusal(f"the text gives {len(found)} different pressures ({', '.join(t for _, t in tv['pressures'])})"
                           ": one load case per request. " + SUPPORTED)
    if found:
        q0 = found[0]
        if q_llm is not None and abs(abs(q_llm) - q0) > 1e-9 * q0:
            notes.append(f"LLM read the pressure as {q_llm:g} Pa, the text gives {tv['pressures'][0][1]} -> using the "
                         "text")
    else:      # the pressure is taken only from Python's reading of the text (number + unit + pressure words)
        raise PlateRefusal("no transverse pressure with a unit (Pa, kPa, MPa, psi) was found in the text. " + SUPPORTED)
    if q0 <= 0:
        raise PlateRefusal("the pressure is 0. " + SUPPORTED)

    # load shape and edges
    shape = tv["shape"]
    if shape is None:
        if raw.get("load_shape") == "other":
            raise PlateRefusal("the LLM read the load as neither uniform nor sinusoidal. " + SUPPORTED)
        shape = "uniform"
        defaults.append("uniform pressure (the shape is not written)")
    if not tv["edges"]:
        defaults.append("all edges simply supported (the support is not written)")

    # material and transverse shear moduli
    try:
        material, source, mat_notes = ply_properties(problem, text=text)
    except MissingPropertyError as e:      # data v2: a value of the named material is missing (never filled)
        raise PlateRefusal(str(e)) from None
    notes += mat_notes
    g = {}
    for key in ("G13", "G23"):
        v_llm, why = _stress(raw.get(key))
        if why and not tv[key] and unit_reader.numbers_in(raw[key]) & llm._text_numbers(text):
            raise PlateRefusal(f"{key} '{unit_reader.show(raw[key])}' cannot be read ({why}); write it e.g. as "
                               f"'{key} = 5 GPa'. " + SUPPORTED)
        if tv[key]:       # only from Python's reading of the text ("G13 = 5 GPa")
            g[key] = (tv[key], "text")
            if v_llm and abs(v_llm - tv[key]) > 1e-9 * tv[key]:
                notes.append(f"LLM read {key} = {v_llm:g} Pa, the text gives {tv[key]:g} Pa -> using the text")
        else:
            if v_llm:
                notes.append(f"LLM gave {key} = {v_llm:g} Pa, which is not written as '{key} = <value> GPa' in the "
                             "text -> not used")
            g[key] = (material["G12"] if key == "G13" else material["E2"] / (2 * (1 + NU23_ASSUMED)), "assumed")
    if any(src == "assumed" for _, src in g.values()):
        defaults.append("transverse shear moduli not in the data: "
                        + ", ".join(f"{k} = {'G12' if k == 'G13' else f'E2 / (2 (1 + {NU23_ASSUMED}))'}"
                                    for k, (v, s) in g.items() if s == "assumed") + " (ASSUMED)")
    return {"problem": problem, "angles": [p.angle for p in problem.plies],
            "thicknesses": [p.thickness for p in problem.plies], "a": a, "b": b, "q0": q0, "load": shape,
            "edges": "simply supported", "material": material, "material_source": source,
            "material_name": problem.material_name or problem.material, "G13": g["G13"][0], "G23": g["G23"][0],
            "G_source": {k: s for k, (v, s) in g.items()}, "notes": notes, "defaults": defaults,
            "unused_numbers": _unused(text, problem, tv)}


def _unused(text, problem, tv):
    """Numbers of the text that no reader used (reported as a note)."""
    used = {abs(p.angle) for p in problem.plies} | {p.thickness * s for p in problem.plies for s in (1, 1e3, 1e6)}
    h = sum(p.thickness for p in problem.plies)
    used |= {h * s for s in (1, 1e3, 1e2)} | {len(problem.plies)}
    used |= {t / f for t in [h] + [p.thickness for p in problem.plies] for f in unit_reader.LENGTH.values()}
    if tv["plate"]:
        used |= {x * s for x in tv["plate"] for s in (1, 1e3, 1e2)} | {x / f for x in tv["plate"] for f in _LEN.values()}
    used |= {v / f for v, _ in tv["pressures"] for f in STRESS_UNITS.values()}
    used |= {tv[k] / f for k in ("G13", "G23") if tv[k] for f in STRESS_UNITS.values()}
    out = []
    for s0, s1 in given_spans(text):          # data v2: "E2 = 8.6 GPa" written for a value the database lacks
        text = text[:s0] + " " * (s1 - s0) + text[s1:]
    masked = re.sub(r"\[[^\]]*\]\s*\w*|[A-Za-z]+\d+(?:/\d+)?|\d+/\d+|[A-Za-z]\d\d?\b", " ", text)
    for tok in re.findall(r"(?<![\w.])\d+(?:[.,]\d+)?", masked):
        v = _f(tok)
        if v not in (0, 1, 2) and not any(abs(v - u) <= 1e-9 * max(v, 1e-12) for u in used):
            out.append(tok)
    return out


def parse_plate(user_text, backend=None):
    """LLM form -> Python checks; one retry with the problem when a check fails."""
    text, _ = numbers_from_words(user_text.strip())
    base = PLATE_PROMPT.format(text=text, materials=", ".join(MATERIAL_DB))
    prompt, attempts = base, []
    invalid_before = False
    for attempt in (1, 2):
        # after a reply that was not valid JSON the schema is not sent: gpt-oss-120b through the Hugging Face router
        # (openrouter, 12/12/2026) breaks off into whitespace up to the token limit under the JSON schema
        reply = llm.ask_llm(prompt, json_schema=None if invalid_before else PLATE_SCHEMA, backend=backend)
        try:
            raw = llm._extract_json(reply)
        except ValueError as e:   # not valid JSON (a reply cut off by the provider): ask again once, as design.py
            attempts.append({"invalid_json": reply[:2000]})
            if attempt == 2:
                raise ValueError(f"the LLM did not answer with valid JSON twice: {str(e)[:200]}") from None
            print(f"  [check] the LLM answer is not valid JSON ({str(e)[:200]}) -> asking the LLM again")
            prompt = base + (f"\nYour previous answer was not valid JSON ({str(e)[:200]}). Answer only with the "
                             "JSON object.")
            invalid_before = True
            continue
        attempts.append(raw)
        try:
            spec = build_spec(raw, text)
            spec["raw"], spec["attempts"] = raw, attempts
            return spec
        except PlateRefusal:
            raise
        except (ValueError, TypeError, AttributeError, KeyError) as e:   # a form the checks cannot read
            if attempt == 2:
                raise ValueError(f"the LLM could not read the plate problem reliably: {e}") from None
            print(f"  [check] {e} -> asking the LLM to correct its answer")
            prompt = (base + f"\nYour previous answer was:\n{raw}\nIt has this problem: {e}.\n"
                      "Read the TEXT again and answer with the corrected JSON.")


# ---------------------------------------------------------------------------------------------- step 3: compute
def _mesh(a, b, n):
    """Cells along x and y: n along the longer side, a multiple of 4 along the shorter one (the half mesh of the
    convergence check still has a node at the centre)."""
    if a >= b:
        return n, max(8, 4 * round(n * b / a / 4))
    return max(8, 4 * round(n * a / b / 4)), n


def _stresses(lam, res, mat):
    """Ply stresses at every node (bottom and top of each ply) -> Max Stress index, transverse shear."""
    best = {"fi": -1.0}
    for k, th in enumerate(lam.angles):
        for where, z in (("bottom", lam.z[k]), ("top", lam.z[k + 1])):
            e = res["eps0"] + z * res["kappa"]
            s12 = fsdt.strain_to_material(e, th) @ lam.Q.T
            parts = np.stack([np.where(s12[:, 0] >= 0, s12[:, 0] / mat["Xt"], -s12[:, 0] / mat["Xc"]),
                              np.where(s12[:, 1] >= 0, s12[:, 1] / mat["Yt"], -s12[:, 1] / mat["Yc"]),
                              np.abs(s12[:, 2]) / mat["S"]], axis=1)
            i, c = np.unravel_index(np.argmax(parts), parts.shape)
            if parts[i, c] > best["fi"] + 1e-12:
                mode = [("fibre direction", "Xt", "Xc"), ("transverse", "Yt", "Yc"), ("in-plane shear", "S", "S")][c]
                sv = float(s12[i, c])
                best = {"fi": float(parts[i, c]), "ply": k + 1, "angle": float(th), "where": where,
                        "x": float(res["x"][i]), "y": float(res["y"][i]), "component": ["sigma1", "sigma2", "tau12"][c],
                        "stress": sv, "strength_name": mode[1] if (sv >= 0 or c == 2) else mode[2],
                        "strength": mat[mode[1] if (sv >= 0 or c == 2) else mode[2]],
                        "mode": mode[0] + ("" if c == 2 else " tension" if sv >= 0 else " compression")}
    # transverse shear force resultants Q = As gamma (stabilised): largest and its average shear stress Q / h
    Q = res["gamma"] @ lam.As.T
    i, c = np.unravel_index(np.argmax(np.abs(Q)), Q.shape)
    best["Q_max"] = float(abs(Q[i, c]))
    best["Q_dir"] = "xz" if c == 0 else "yz"
    best["Q_x"], best["Q_y"] = float(res["x"][i]), float(res["y"][i])
    best["tau_avg"] = best["Q_max"] / lam.h
    return best


def solve(spec):
    """FEM (two meshes), checks, plate without transverse shear, sensitivity to the assumed G13 / G23."""
    t0 = time.time()
    mat = spec["material"]
    ply = fsdt.Ply(mat["E1"], mat["E2"], mat["G12"], mat["nu12"], spec["G13"], spec["G23"])
    lam = fsdt.laminate(spec["angles"], spec["thicknesses"], ply)
    a, b, q0, load = spec["a"], spec["b"], spec["q0"], spec["load"]
    nx, ny = _mesh(a, b, MESH_FINE)
    fine = fsdt.fem(lam, a, b, q0, load, nx=nx, ny=ny, alstab=ALPHA_STAB)
    coarse = fsdt.fem(lam, a, b, q0, load, nx=nx // 2, ny=ny // 2, alstab=ALPHA_STAB)
    w = fine["U"][:, 2]
    i_max = int(np.argmax(np.abs(w)))
    w_max = float(abs(w[i_max]))
    w_c = abs(coarse["w_center"])
    r = {"spec": spec, "laminate": lam, "n_plies": len(lam.angles), "h": lam.h, "a_h": min(a, b) / lam.h,
         "mesh": (nx, ny), "w_max": w_max, "w_center": abs(fine["w_center"]),
         "w_max_xy": (float(fine["x"][i_max]), float(fine["y"][i_max])), "n_dof": fine["n_dof"],
         "mesh_change_pct": 100 * (abs(fine["w_center"]) / w_c - 1)}
    if lam.cross_ply:
        nav = fsdt.navier(lam, a, b, q0, load, terms=399)
        r["check"] = {"method": "navier", "w_navier": abs(nav["w_center"]),
                      "diff_pct": 100 * (abs(fine["w_center"]) / abs(nav["w_center"]) - 1)}
    else:
        # second-order convergence (validation): error of the fine mesh ~ (fine - coarse) / 3
        r["check"] = {"method": "mesh", "w_coarse": w_c, "diff_pct": r["mesh_change_pct"] / 3.0}
    r["check"]["pass"] = bool(abs(r["check"]["diff_pct"]) <= 1.0)
    # the same plate without transverse shear deformation (classical plate theory), as a very thin plate
    w_clt = abs(fsdt.fem(lam, a, b, q0, load, nx=nx, ny=ny, alstab=ALPHA_STAB, shear_scale=1e6)["w_center"])
    r["w_clt"] = w_clt
    r["shear_pct"] = 100 * (r["w_center"] / w_clt - 1)            # increase over the classical plate theory value
    r["shear_share_pct"] = 100 * (1 - w_clt / r["w_center"])      # part of the FSDT deflection due to transverse shear
    if lam.cross_ply and lam.symmetric:
        r["w_clt_navier"] = abs(fsdt.clt_plate(lam, a, b, q0, load)["w_center"])
    # sensitivity to the assumed transverse shear moduli: both halved
    r["g_sensitivity_pct"] = None
    if "assumed" in spec["G_source"].values():
        soft = fsdt.laminate(lam.angles, lam.thicknesses, fsdt.Ply(mat["E1"], mat["E2"], mat["G12"], mat["nu12"],
                                                                   spec["G13"] / 2, spec["G23"] / 2))
        r["g_sensitivity_pct"] = 100 * (abs(fsdt.fem(soft, a, b, q0, load, nx=nx, ny=ny,
                                                    alstab=ALPHA_STAB)["w_center"]) / r["w_center"] - 1)
    st = _stresses(lam, fine, mat)
    r.update(failure=st, safe=bool(st["fi"] < 1.0), safety_factor=(1.0 / st["fi"]) if st["fi"] > 0 else float("inf"))
    r["time_s"] = time.time() - t0
    return r


# ---------------------------------------------------------------------------------------------- step 4: explain
def explanation_data(r):
    """(name, value, unit, meaning) lines given to the LLM; the same values make the guardrail table."""
    sp, f = r["spec"], r["failure"]
    d = [("number of plies", r["n_plies"], "", ""),
         ("laminate thickness", round(r["h"] * 1e3, 6), "mm", ""),
         ("plate size a x b", f"{sp['a'] * 1e3:g} mm x {sp['b'] * 1e3:g} mm", "", "simply supported on all edges"),
         ("side-to-thickness ratio a/h", float(f"{r['a_h']:.4g}"), "", "below about 20 the transverse shear matters"),
         ("pressure", float(f"{sp['q0'] / 1e3:.6g}"), "kPa", "uniform" if sp["load"] == "uniform" else
          "peak of a sinusoidal distribution"),
         ("largest deflection (FSDT, finite elements)", float(f"{r['w_max'] * 1e3:.4g}"), "mm", "at the centre"
          if np.allclose(r["w_max_xy"], (sp["a"] / 2, sp["b"] / 2)) else ""),
         ("deflection without transverse shear (classical plate theory)", float(f"{r['w_clt'] * 1e3:.4g}"), "mm", ""),
         ("increase of the deflection due to transverse shear", float(f"{r['shear_pct']:.3g}"), "%",
          "FSDT deflection above the classical plate theory value, relative to the classical value"),
         ("part of the FSDT deflection that comes from transverse shear", float(f"{r['shear_share_pct']:.3g}"), "%",
          "(FSDT - classical) / FSDT"),
         ("largest Max Stress failure index", float(f"{f['fi']:.4g}"), "", f"in ply {f['ply']} ({f['angle']:g} deg), "
          f"{f['mode']}; below 1 = no ply fails"),
         ("governing stress", float(f"{f['stress'] / 1e6:.4g}"), "MPa", f"{f['component']} compared with "
          f"{f['strength_name']}"),
         ("strength", float(f"{f['strength'] / 1e6:.4g}"), "MPa", f["strength_name"]),
         ("safety factor 1/FI", float(f"{r['safety_factor']:.4g}"), "", "the pressure could be multiplied by this "
          "before the first ply fails (linear)"),
         ("largest transverse shear force", float(f"{f['Q_max'] / 1e3:.4g}"), "kN/m", "near the edges"),
         ("average transverse shear stress Q/h", float(f"{f['tau_avg'] / 1e6:.4g}"), "MPa",
          "not checked against a strength (no interlaminar strength in the data)")]
    c = r["check"]
    if c["method"] == "navier":
        d.append(("difference from the closed-form Navier solution", float(f"{c['diff_pct']:.2g}"), "%",
                  "check of the finite elements"))
    else:
        d.append(("estimated discretisation error of the deflection", float(f"{abs(c['diff_pct']):.2g}"), "%",
                  "from two meshes"))
    if r["g_sensitivity_pct"] is not None:
        d.append(("deflection increase if G13 and G23 were half the assumed values",
                  float(f"{r['g_sensitivity_pct']:.3g}"), "%", "G13, G23 are assumed, not measured"))
    return d


EXPLAIN_PROMPT = """You explain the result of a composite plate analysis (first-order shear deformation theory,
finite elements) to an engineer, in {language}. Use ONLY the numbers below, written as they are (you may round to
fewer digits, keep the unit); do not compute new numbers. Say: the largest deflection and how much of it comes from
transverse shear; whether a ply fails (failure index below 1 = no ply fails) and the safety factor; that the transverse
shear stress is not checked against a strength; how the finite elements were checked. 4 to 6 sentences, no list.

DATA:
{data}

Write natural sentences (do not copy the data lines as "name = value") and answer only with the explanation.
"""

PLATE_KIND_WORDS = {
    "deflection": ["deflection", "deflects", "deflect", "displacement", "sag", "độ võng", "võng", "chuyển vị"],
    "stress": ["stress", "stresses", "ứng suất", "sigma1", "sigma2", "tau12", "shear stress"],
    "strength": ["strength", "độ bền", "allowable", "xt", "xc", "yt", "yc"],
    "failure_index": ["failure index", "index", "chỉ số phá hủy", "chỉ số phá huỷ", "chỉ số"],
    "safety_factor": ["safety factor", "factor of safety", "reserve factor", "multiplied", "times", "hệ số an toàn",
                      "lần", "hệ số"],
    "pressure": ["pressure", "load", "áp suất", "áp lực", "tải"],
    "length": ["side", "size", "span", "length", "width", "cạnh", "kích thước"],   # not "plate": the object
    "thickness": ["thickness", "thick", "độ dày", "dày", "chiều dày"],
    "ratio": ["ratio", "slenderness", "a/h", "tỉ số", "tỷ số", "tỉ lệ"],
    "percent": ["share", "part", "contribution", "difference", "error", "increase", "larger", "more", "higher",
                "above", "phần trăm", "chiếm", "chênh lệch", "sai số", "tăng", "lớn hơn", "đóng góp"],
    "ply": ["ply", "plies", "layer", "layers", "lớp"],
    "angle": ["degree", "degrees", "deg", "angle", "góc"],
    "shear_force": ["shear force", "force", "lực cắt", "lực"],
    "criterion": ["max stress", "maximum stress", "tsai-wu", "tsai wu"],   # a name: skipped by check_meaning
}
PLATE_KIND_SYMBOLS = {"angle": ["°"], "deflection": ["w"], "ratio": ["a/h"]}
PLATE_KIND_NAMES = {"deflection": "a deflection", "stress": "a stress", "strength": "a strength",
                    "failure_index": "a failure index", "safety_factor": "a safety factor", "pressure": "a pressure",
                    "length": "a plate length", "thickness": "a thickness", "ratio": "a side-to-thickness ratio",
                    "percent": "a percentage", "ply": "a ply count / ply number", "angle": "an angle",
                    "shear_force": "a shear force per length"}
PLATE_COMPATIBLE = {"ply": {"angle", "thickness"}, "shear_force": {"stress"}, "stress": {"shear_force"},
                    "length": {"thickness", "deflection"}, "safety_factor": {"failure_index"}}
_VOCAB = None


def _vocab():
    global _VOCAB
    if _VOCAB is None:
        _VOCAB = llm.keyword_vocabulary(PLATE_KIND_WORDS, PLATE_KIND_SYMBOLS, PLATE_COMPATIBLE, PLATE_KIND_NAMES)
    return _VOCAB


def unit_kinds(u):
    u = re.sub(r"\s", "", u.lower())
    if u.endswith("pa"):
        return {"stress", "strength", "pressure"}
    if u in ("kn/m", "n/mm", "n/m"):
        return {"shear_force"}
    if u == "mm":
        return {"thickness", "deflection", "length"}
    if u in ("°", "degree", "degrees", "deg", "độ"):
        return {"angle"}
    return None


def value_table(r):
    sp, f = r["spec"], r["failure"]
    rows = [(r["n_plies"], "ply", "the number of plies"), (r["h"], "thickness", "the laminate thickness"),
            (sp["a"], "length", "the plate length a"), (sp["b"], "length", "the plate length b"),
            (r["a_h"], "ratio", "the side-to-thickness ratio"), (sp["q0"], "pressure", "the pressure"),
            (r["w_max"], "deflection", "the largest deflection"),
            (r["w_clt"], "deflection", "the deflection without transverse shear"),
            (r["shear_pct"], "percent", "the increase of the deflection due to transverse shear"),
            (r["shear_share_pct"], "percent", "the part of the FSDT deflection from transverse shear"),
            (f["fi"], "failure_index", "the largest failure index"), (abs(f["stress"]), "stress", "the governing stress"),
            (f["strength"], "strength", f"the strength {f['strength_name']}"),
            (r["safety_factor"], "safety_factor", "the safety factor"), (f["ply"], "ply", "the critical ply"),
            (f["angle"], "angle", "the angle of the critical ply"), (f["Q_max"], "shear_force",
                                                                     "the largest transverse shear force"),
            (f["tau_avg"], "stress", "the average transverse shear stress"),
            (abs(r["check"]["diff_pct"]), "percent", "the check of the finite elements"),
            (20.0, "ratio", "the a/h below which the transverse shear matters (said in the data)")]
    rows += [(t, "thickness", "the ply thickness") for t in set(sp["thicknesses"])]
    rows += [(abs(x), "angle", "a ply angle") for x in set(sp["angles"])]
    if r["g_sensitivity_pct"] is not None:
        rows.append((r["g_sensitivity_pct"], "percent", "the sensitivity to the assumed shear moduli"))
    return [(float(v), k, lab) for v, k, lab in rows if v is not None and float(v) != 0 and np.isfinite(float(v))]


def explanation_issues(text, r):
    """Every number is one of the data and named as what it is; safe / not safe verdict; every comparison true."""
    t0 = re.sub(r"(?<![\w.])(\d+)\s*[x×]\s*(\d+)(?=\s*(?:mesh|elements|cells|lưới|phần))", "N-by-N", text)
    issues = llm.check_meaning(t0, None, None, None, table=value_table(r), vocab=_vocab(), report_unknown=True,
                               noun_after=True, unit_kinds=unit_kinds)
    t = llm._normalize(t0)
    verdict = "SAFE (failure index < 1)" if r["safe"] else "NOT SAFE (failure index >= 1)"
    bad = (llm._UNSAFE_RE if r["safe"] else llm._SAFE_RE).search(t)
    if bad:
        issues.append(f"the plate is {verdict}, but the text says '{bad.group()}'")
    m = re.search(r"(?:transverse|interlaminar|cắt\s+ngang|liên\s+lớp)(?:[^.;]|\.(?=\d)){0,80}?(?:(?:was|is|were|are|"
                  r"has\s+been|have\s+been)\s+(?:also\s+)?checked|(?:is|are)\s+safe|within\s+(?:the\s+)?"
                  r"(?:strength|allowable)|đã\s+(?:được\s+)?kiểm\s+tra|đạt\s+độ\s+bền)", t, flags=re.IGNORECASE)
    if m and not re.search(r"\b(?:not|no|never|without)\b|không|chưa", m.group(), flags=re.IGNORECASE):
        issues.append(f"the transverse shear stress is NOT checked against a strength, but the text says "
                      f"'{m.group()}'")
    # the plate is simply supported on all edges: other supports must not be named ("được tự do chịu đỡ ở các mép")
    m = re.search(r"\bclamped\b|\bfixed\s+(?:edges?|supports?)|\bbuilt[- ]in\b|\bfree\s+edges?|\bedges?\s+(?:are\s+)?"
                  r"free\b|\bcantilever|ngàm|(?<!bậc\s)tự\s+do|công\s+xôn", t, flags=re.IGNORECASE)
    if m and not llm._negated(t, m.start()):
        issues.append(f"the plate is simply supported on all edges, but the text says '{m.group()}'")
    issues += relation_issues(t, r)
    issues += comparison_issues(t0, threshold=1.0)
    return issues


_NUMX = r"(\d+(?:[.,]\d+)?(?:[eE][-+]?\d+)?)"


def relation_issues(t, r):
    """Relations between numbers that the meaning check cannot see (found in the e2e runs of 09/12/2026):
    "20.1% of this deflection, or 0.07224 mm, is due to transverse shear" (0.07224 mm is the classical plate theory
    deflection; the data give no deflection in mm of the shear part); "3.977 mm ... is 3.97 mm greater than the
    classical value" (no deflection difference in mm is in the data); "most of the deflection, about 0.995 %, comes
    from shear"; the in-plane strength given as the transverse shear strength; a plate that fails called still safe."""
    issues = []
    m = re.search(r"\d+(?:[.,]\d+)?\s*%(?:[^.;%]|\.(?=\d)){0,40}?(?:,\s*)?\b(?:or|i\.?e\.?|that\s+is|namely|hay|tức(?:\s+là)?|"
                  r"tương\s+đương(?:\s+với)?)\s*(?:about\s+|approximately\s+|khoảng\s+)?" + _NUMX + r"\s*mm\b", t,
                  flags=re.IGNORECASE)
    if m:
        issues.append(f"'{m.group(1)} mm' is given as the deflection of the shear part ('{m.group().strip()}'), but the "
                      "data give only the share in %, not that part in mm")
    m = re.search(_NUMX + r"\s*mm\s+(?:greater|higher|larger|more|bigger|less|lower|smaller|above|below)\s+than|" + _NUMX
                  + r"\s*mm\s+(?:lớn|cao|nhiều|nhỏ|thấp|ít)\s+hơn", t, flags=re.IGNORECASE)
    if m:
        issues.append(f"'{m.group().strip()}': the data give no deflection difference in mm (the two deflections are "
                      "the FSDT and the classical plate theory values; their difference is given only in %)")
    if r["shear_share_pct"] < 50:
        m = re.search(r"\b(?:most|the\s+majority|the\s+bulk)\s+of\s+(?:the\s+|this\s+)?deflection|"
                      r"(?:phần\s+lớn|đa\s+số|hầu\s+hết)(?:\s+của)?\s+độ\s+võng", t, flags=re.IGNORECASE)
        if m:
            issues.append(f"the transverse shear gives {r['shear_share_pct']:.3g} % of the deflection, but the text "
                          f"says '{m.group()}'")
    # "X % of the deflection / chiếm X % / X % đến từ" is a part of the FSDT deflection; "increases by X % / X %
    # higher / tăng X %" is the increase over the classical value: each must use its own number of the data
    share, inc = r["shear_share_pct"], r["shear_pct"]
    share_w = (r"\bshare\b|\bpart\b|\bportion\b|\bfraction\b|\bof\s+(?:the\s+|this\s+|that\s+)?(?:total\s+|overall\s+)?"
               r"deflection|\bof\s+(?:that|this|it)\b|attributable|comes?\s+from|stems?\s+from|due\s+to|chiếm|đóng\s+góp|"
               r"đến\s+từ|xuất\s+phát\s+từ|trong\s+đó|của\s+(?:tổng\s+)?độ\s+võng")
    inc_w = (r"increase|\badds?\b|higher|larger|greater|\bmore\b|\babove\b|difference|differs|\btăng|lớn\s+hơn|cao\s+hơn|"
             r"khác\s+biệt|chênh\s+lệch|so\s+với")
    for sm in re.finditer(r"(?:[^.!?;\n]|\.(?=\d))+", t):
        sent = sm.group()
        for x in re.finditer(r"(?<![\w.])" + _NUMX + r"\s*%", sent):
            v = _f(x.group(1))
            tok = x.group(1).replace(",", ".")
            half = max(0.5 * 10.0 ** (-(len(tok.split(".")[1]) if "." in tok else 0)), 0.005 * v)
            is_share, is_inc = abs(v - share) <= half, abs(v - inc) <= half
            others = [abs(r["check"]["diff_pct"])] + ([r["g_sensitivity_pct"]] if r.get("g_sensitivity_pct") else [])
            if is_share == is_inc or any(abs(v - o) <= half for o in others):
                continue      # another percentage, or numbers that round to the same digits
            win = sent[max(0, x.start() - 50):x.end() + 30]
            says_share, says_inc = bool(re.search(share_w, win, re.I)), bool(re.search(inc_w, win, re.I))
            if is_inc and says_share and not says_inc:
                issues.append(f"'{x.group().strip()}' is the increase over the classical plate theory deflection, but "
                              f"the sentence gives it as a part of the deflection (that part is {share:.3g} %)")
            elif is_share and says_inc and not says_share:
                issues.append(f"'{x.group().strip()}' is the part of the FSDT deflection due to transverse shear, but the "
                              f"sentence gives it as an increase (the increase is {inc:.3g} %)")
    # a stress written as a strain / deformation ("biến dạng cắt ... đạt 11.68 MPa")
    for sm in re.finditer(r"(?:[^.!?;\n]|\.(?=\d))+", t):
        sent = sm.group()
        for x in re.finditer(r"(?<![\w.])" + _NUMX + r"\s*(?:MPa|kPa|GPa|Pa)\b", sent):
            before = sent[:x.start()]
            strain = [m.end() for m in re.finditer(r"biến\s+dạng|deformation|\bstrain", before, re.I)]
            stress = [m.end() for m in re.finditer(r"ứng\s+suất|stress|pressure|áp\s+suất|strength|độ\s+bền|"
                                                   r"modul|mô\s*đun|\bload|tải", before, re.I)]
            if strain and (not stress or max(strain) > max(stress)):
                issues.append(f"'{x.group().strip()}' is a stress (MPa), but its sentence calls it a strain / "
                              "deformation")
                break
    m = re.search(r"cắt\s+dọc", t, flags=re.IGNORECASE)
    if m:
        issues.append("'cắt dọc' (longitudinal shear) is used for the transverse shear: write 'cắt ngang'")
    s_val = r["failure"]["strength"] / 1e6
    for sm in re.finditer(r"(?:[^.!?;\n]|\.(?=\d))+", t):
        sent = sm.group()
        if re.search(r"(?:transverse|interlaminar)\s+shear|cắt\s+ngang|liên\s+lớp", sent, flags=re.IGNORECASE):
            for x in re.finditer(r"(?<![\w.])" + _NUMX + r"\s*MPa", sent):
                if abs(_f(x.group(1)) - s_val) <= max(0.005 * s_val, 0.05):
                    issues.append(f"'{x.group().strip()}' is the in-plane strength {r['failure']['strength_name']}, "
                                  "but its sentence is about the transverse shear (no transverse shear strength is in "
                                  "the data)")
                    break
    if not r["safe"]:
        m = re.search(r"(?<!không\s)(?<!chưa\s)\b(?:vẫn\s+còn|vẫn|còn)\s+an\s+toàn|\bstill\s+safe\b", t, flags=re.IGNORECASE)
        if m:
            issues.append(f"the plate is NOT SAFE (failure index >= 1), but the text says '{m.group()}'")
    return issues


def prebuilt_explanation(r, lang="en"):
    sp, f, c = r["spec"], r["failure"], r["check"]
    chk_en = (f"the finite elements differ by {c['diff_pct']:+.2g} % from the closed-form Navier solution"
              if c["method"] == "navier" else
              f"the estimated discretisation error of the deflection is {abs(c['diff_pct']):.2g} %")
    chk_vi = (f"phần tử hữu hạn lệch {c['diff_pct']:+.2g} % so với nghiệm giải tích Navier"
              if c["method"] == "navier" else f"sai số rời rạc hoá ước tính của độ võng là {abs(c['diff_pct']):.2g} %")
    if lang == "vi":
        out = [f"Độ võng lớn nhất của tấm là {r['w_max'] * 1e3:.4g} mm; nếu bỏ biến dạng cắt ngang (lý thuyết tấm "
               f"cổ điển) độ võng là {r['w_clt'] * 1e3:.4g} mm: cắt ngang làm độ võng tăng {r['shear_pct']:.3g} % so "
               f"với giá trị cổ điển, tức chiếm {r['shear_share_pct']:.3g} % độ võng FSDT.",
               f"Chỉ số phá hủy Max Stress lớn nhất là {f['fi']:.4g} ở lớp {f['ply']} ({f['angle']:g}°), "
               + ("không lớp nào bị phá hủy" if r["safe"] else "lớp này bị phá hủy")
               + f"; hệ số an toàn 1/FI là {r['safety_factor']:.4g}.",
               f"Lực cắt ngang lớn nhất là {f['Q_max'] / 1e3:.4g} kN/m (ứng suất cắt ngang trung bình "
               f"{f['tau_avg'] / 1e6:.4g} MPa), không được so với độ bền vì dữ liệu không có độ bền liên lớp.",
               f"Kiểm tra: {chk_vi}."]
        if r["g_sensitivity_pct"] is not None:
            out.append(f"G13 và G23 là giá trị giả định; nếu chúng chỉ bằng một nửa thì độ võng tăng "
                       f"{r['g_sensitivity_pct']:.3g} %.")
        note = ("(bản dựng sẵn bằng Python từ kết quả tính, đúng do cách tạo, vì lời giải thích của LLM không qua "
                "được bước kiểm tra)")
    else:
        out = [f"The largest deflection of the plate is {r['w_max'] * 1e3:.4g} mm; without transverse shear "
               f"deformation (classical plate theory) the deflection would be {r['w_clt'] * 1e3:.4g} mm: the "
               f"transverse shear increases the deflection by {r['shear_pct']:.3g} % over the classical value, which "
               f"is {r['shear_share_pct']:.3g} % of the FSDT deflection.",
               f"The largest Max Stress failure index is {f['fi']:.4g} in ply {f['ply']} ({f['angle']:g}°), so "
               + ("no ply fails" if r["safe"] else "this ply fails") + f"; the safety factor 1/FI is "
               f"{r['safety_factor']:.4g}.",
               f"The largest transverse shear force is {f['Q_max'] / 1e3:.4g} kN/m (average transverse shear stress "
               f"{f['tau_avg'] / 1e6:.4g} MPa); it is not compared with a strength, because the data have no "
               "interlaminar strength.",
               f"Check: {chk_en}."]
        if r["g_sensitivity_pct"] is not None:
            out.append(f"G13 and G23 are assumed values; if they were half as large, the deflection would increase "
                       f"by {r['g_sensitivity_pct']:.3g} %.")
        note = ("(pre-built explanation written by Python from the results (correct by construction): the LLM text "
                "did not pass the checks)")
    return " ".join(out), note


def explain_checked(r, backend=None, lang="en"):
    lines = [f"- {n} = {v}{(' ' + u) if u else ''}" + (f" ({m})" if m else "") for n, v, u, m in explanation_data(r)]
    prompt = EXPLAIN_PROMPT.format(language="Vietnamese" if lang == "vi" else "English", data="\n".join(lines))
    text = llm.ask_llm(prompt, backend=backend)
    issues = explanation_issues(text, r)
    if not issues:
        return text, {"source": "llm", "issues": [], "first_issues": [], "rejected": []}
    print(f"  [check] the explanation has {len(issues)} problem(s) -> asking the LLM again (once):")
    for x in issues:
        print(f"          - {x}")
    retry = (prompt + "\nYour previous answer was:\n" + text.strip() + "\n\nThe program found these problems in it:\n"
             + "\n".join(f"- {x}" for x in issues) + "\nWrite the explanation again without these problems.\n")
    text2 = llm.ask_llm(retry, backend=backend)
    issues2 = explanation_issues(text2, r)
    if not issues2:
        return text2, {"source": "llm-retry", "issues": [], "first_issues": issues, "rejected": [text]}
    pre, note = prebuilt_explanation(r, lang)
    self_issues = explanation_issues(pre, r)
    if self_issues:
        print(f"  [guardrail] WARNING: the pre-built explanation fails its own checks: {self_issues}")
    return pre, {"source": "prebuilt", "issues": issues2, "first_issues": issues, "note": note,
                 "rejected": [text, text2], "prebuilt_self_check": self_issues}


# ---------------------------------------------------------------------------------------------- CLI
def print_spec(sp):
    print(f"  material : {sp['material_name']} -> {sp['material_source']}")
    print(f"  plies    : {len(sp['angles'])}  angles = {[round(x, 3) for x in sp['angles']]}  thickness "
          f"{sorted({round(t * 1e3, 6) for t in sp['thicknesses']})} mm, total {sum(sp['thicknesses']) * 1e3:.4g} mm")
    print(f"  plate    : {sp['a'] * 1e3:g} mm x {sp['b'] * 1e3:g} mm, all edges simply supported")
    print(f"  pressure : {sp['q0'] / 1e3:.6g} kPa, {'uniform' if sp['load'] == 'uniform' else 'sinusoidal (peak)'}")
    m = sp["material"]
    print(f"  E1={m['E1'] / 1e9:.4g} GPa  E2={m['E2'] / 1e9:.4g} GPa  G12={m['G12'] / 1e9:.4g} GPa  nu12={m['nu12']:.3g}  "
          f"G13={sp['G13'] / 1e9:.4g} GPa ({sp['G_source']['G13']})  G23={sp['G23'] / 1e9:.4g} GPa "
          f"({sp['G_source']['G23']})")
    for d in sp["defaults"]:
        print(f"  [default] {d}")
    for n in sp["notes"]:
        print(f"  [data] {n[len(DATA):]}" if n.startswith(DATA) else f"  [note] {n}")
    if sp["unused_numbers"]:
        print(f"  [note] numbers in the text that the agent did not use: {sp['unused_numbers']}")


def print_result(r):
    f, c = r["failure"], r["check"]
    print(f"  mesh     : {r['mesh'][0]} x {r['mesh'][1]} cells (2 CS-DSG3 triangles each), {r['n_dof']} unknowns")
    print(f"  a/h      : {r['a_h']:.4g}" + ("  (thick: transverse shear matters)" if r["a_h"] < 20 else ""))
    print(f"  deflection: largest {r['w_max'] * 1e3:.6g} mm; without transverse shear (classical plate theory) "
          f"{r['w_clt'] * 1e3:.6g} mm -> transverse shear: +{r['shear_pct']:.3g} % over the classical value "
          f"({r['shear_share_pct']:.3g} % of the FSDT deflection)")
    if c["method"] == "navier":
        print(f"  check    : Navier FSDT (closed form, cross-ply) {c['w_navier'] * 1e3:.6g} mm -> FEM differs "
              f"{c['diff_pct']:+.3f} %  {'PASS' if c['pass'] else 'FAIL'} (<= 1 %)")
    else:
        print(f"  check    : mesh {r['mesh'][0] // 2} -> {r['mesh'][0]} changes w by {r['mesh_change_pct']:+.3f} % -> "
              f"estimated error {abs(c['diff_pct']):.3f} %  {'PASS' if c['pass'] else 'FAIL'} (<= 1 %)")
    if r.get("w_clt_navier"):
        print(f"           classical plate theory: FEM without shear {r['w_clt'] * 1e3:.6g} mm vs Navier "
              f"{r['w_clt_navier'] * 1e3:.6g} mm ({100 * (r['w_clt'] / r['w_clt_navier'] - 1):+.3f} %)")
    if r["g_sensitivity_pct"] is not None:
        print(f"  G13, G23 assumed: halving both increases the deflection by {r['g_sensitivity_pct']:.3g} %")
    print(f"  Max Stress: largest failure index {f['fi']:.4g} in ply {f['ply']} ({f['angle']:g} deg, {f['where']}) at "
          f"x = {f['x'] * 1e3:.4g} mm, y = {f['y'] * 1e3:.4g} mm: {f['mode']}, {f['component']} = "
          f"{f['stress'] / 1e6:.4g} MPa vs {f['strength_name']} = {f['strength'] / 1e6:.4g} MPa")
    print(f"  safety factor 1/FI = {r['safety_factor']:.4g} -> {'SAFE' if r['safe'] else 'FAILS'} (in-plane Max Stress)")
    print(f"  transverse shear: largest Q{f['Q_dir']} = {f['Q_max'] / 1e3:.4g} kN/m at x = {f['Q_x'] * 1e3:.4g} mm, "
          f"y = {f['Q_y'] * 1e3:.4g} mm; average stress Q/h = {f['tau_avg'] / 1e6:.4g} MPa (not checked: no "
          "interlaminar strength in the data)")
    if r["a_h"] < 10:
        print("  [note] a/h < 10: FSDT is approximate for very thick laminates (no warping of the normal)")
    if r["spec"]["material_source"].lower().startswith("ml"):
        print("  [warning] ply properties are ML predictions: the result is for reference only")


def main(user_text, backend=None, lang="en", explain=True):
    t_all = time.time()
    print("\n[1/4] LLM reads the plate problem (form) -> Python checks it against the text ...")
    t = time.time()
    spec = parse_plate(user_text, backend=backend)
    print(f"  ({llm.LAST_BACKEND}, {time.time() - t:.1f} s)")
    print_spec(spec)
    print("\n[2/4] MATLAB CS-DSG3 finite elements (FSDT) ...")
    print("\n[3/4] Checks: Navier (cross-ply) or two meshes; plate without transverse shear ...")
    r = solve(spec)
    print(f"  ({r['time_s']:.1f} s)")
    print_result(r)
    answer, info = None, {}
    if explain:
        print("\n[4/4] LLM explains the result ...")
        t = time.time()
        try:
            answer, info = explain_checked(r, backend=backend, lang=lang)
            print(f"  ({llm.LAST_BACKEND}, {time.time() - t:.1f} s)")
        except Exception as e:
            print(f"  explanation not available: {type(e).__name__}: {str(e)[:200]}")
    print(f"\nTotal time: {time.time() - t_all:.1f} s")
    return {"spec": spec, "result": r, "answer": answer, "explanation": info}


def print_explanation(out):
    if not out.get("answer"):
        return
    info = out.get("explanation") or {}
    if info.get("source") == "prebuilt":
        print("\n===== EXPLANATION (pre-built by Python from the results: correct by construction) =====")
        print(out["answer"].strip())
        print(f"  {info['note']}")
        return
    print("\n===== EXPLANATION (LLM) =====")
    print(out["answer"].strip())
    print("\n[guardrail] every number in the explanation is one of the plate data and is named as what it is"
          + (" (after one retry)" if info.get("source") == "llm-retry" else ""))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="FSDT plate: deflection and ply stresses under transverse pressure")
    ap.add_argument("text", nargs="+")
    ap.add_argument("--backend", default=None, choices=["auto", "hf", "ollama"])
    ap.add_argument("--lang", default="en", choices=["en", "vi"])
    ap.add_argument("--no-explain", action="store_true")
    args = ap.parse_args()
    text = " ".join(args.text)
    print("===== PLATE PROBLEM =====")
    print(text.strip())
    try:
        print_explanation(main(text, backend=args.backend, lang=args.lang, explain=not args.no_explain))
    except PlateRefusal as e:
        print(f"\n[REFUSED] {e}")
    finally:
        try:
            from matlab_clt import close_engine
            close_engine()
        except Exception:
            pass
