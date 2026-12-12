"""
materials.py - ply properties for the CLT step.

If the problem names ONE material system that matches exactly one row of composite_lamina_dataset_v4.csv
(fibre AND matrix both recognised; case, "/", "-", spaces and maker names such as "Hexcel" ignored), the
MEASURED values of that row are used (GPa x 1e9, MPa x 1e6 -> Pa). Otherwise - no name, only a fibre name
("IM7" is in 4 rows), or a name that is not in the data - the ML prediction for the group (CFRP / GFRP /
KEVLAR) is used, as before, and the reason is printed.
Missing values (S of T650/5250-5) and values excluded as anomalous in ml.EXCLUDE (nu12 = 0.164 of
T40-800/5215) are replaced by the ML prediction for the group, with a warning naming the column.
Reads the CSV only; ml.py, the trained models and the CSV are not changed.

The table is the data set chosen in dataset.py (COMPOSITE_DATA, default v2 = data/materials_v2.csv, 48 laminae;
v1 = composite_lamina_dataset_v4.csv, the behaviour described above, unchanged). With v2:
  - a row is also found by its short name (dataset.short_name: "AS4/E7K8" for "MIL-HDBK-17-2F 4.2.3 AS4 12k/E7K8 UD
    tape"), with the same rule (fibre AND matrix recognised); when the fibre + matrix rule finds several rows, a row
    whose full name or short name is written as such wins ("T700GC/TC1225" = row 25, not the slit tape of row 123);
  - a value that is missing (empty cell, e.g. E2 and Yt of AS4/LMPAEK, whose E2c is never used as E2) is NOT filled
    by the Random Forest or by any other value: the request is refused (MissingPropertyError) with the list of these
    properties, unless the request itself gives them ("E2 = 8.6 GPa, Yt = 60 MPa"); the Random Forest stays for
    requests that name only a fibre group;
  - a value flagged as anomalous (ml.EXCLUDE: nu12 = 0.164 of T40-800/5215) is only kept out of the Random Forest
    training; the lookup uses the source value as reported and the answer carries a warning;
  - S is the first of S_5pct -> S_pm45_max -> S_vnotch_max -> S_unknown, and the notes name the definition used;
    a typical data-sheet value is labelled "typical datasheet value" with its source, a discontinued material is
    noted "discontinued", and the cured ply thickness of the database is printed for information only.
"""
import re

import pandas as pd

import dataset
import unit_reader
from ml import EXCLUDE, TARGETS, predict_material

GROUP_OF_CLASS = {"carbon": "CFRP", "glass": "GFRP", "aramid": "KEVLAR"}
# maker / product words that do not identify the fibre or the resin
MAKERS = {"hexcel", "cytec", "cycom", "toray", "tencate", "newport", "narmco", "hercules", "avco", "3m", "ciba",
          "tenax", "tenaxe", "thornel", "pyrofil", "cetex", "gevetex", "silenka", "solvay", "unitape", "tape",
          "prepreg", "uni", "unidirectional", "laminate", "composite", "resin", "fibre", "fiber", "matrix"}
GENERIC = {"epoxy", "carbon", "glass", "aramid", "kevlar", "graphite", "cfrp", "gfrp"}
# data v2: makers / product lines of the new rows (ICI Fiberite 938, Victrex LMPAEK, HexPly F655...)
_MAKERS = MAKERS | ({w for w in dataset.MAKER_WORDS if w.isalnum()} if dataset.V2 else set())

_df = None
_keys = None


def table():
    global _df
    if _df is None:
        _df = dataset.table()
    return _df


def _tokens(s):
    """'Hexcel 8552 / IM7' -> ['8552', 'im7'];  'T650/5320-1' -> ['t650', '53201'] (maker words dropped)."""
    s = re.sub(r"\([^)]*\)", " ", str(s))  # "(LM PAEK)"
    out = []
    for w in re.findall(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", s):
        w = w.lower().replace("-", "")
        if w not in _MAKERS:
            out.append(w)
    return out


def _ngrams(tokens, nmax=3):
    return {"".join(tokens[i:i + n]) for n in range(1, nmax + 1) for i in range(len(tokens) - n + 1)}


def _norm(s):
    return "".join(_tokens(s))


def _row_keys():
    """For every row: fibre keys, matrix keys (from the 'material' name and the fibre / matrix columns)."""
    global _keys
    if _keys is None:
        _keys = []
        for _, r in table().iterrows():
            name = r["material"]
            if "/" in name:
                f_part, m_part = name.split("/", 1)
                fk, mk = {_norm(f_part)}, {_norm(m_part)}
            else:  # "Scotchply 1002"
                fk, mk = set(), set()
            fk.add(_norm(r["fiber"]))
            mk.add(_norm(str(r["matrix"]).split("/")[0]))
            names = [name]
            if dataset.V2 and int(r["id"]) >= 100:   # long names of data v2: keys from the fibre and matrix grades
                fb, tow = dataset.fibre_parts(r["fiber"])
                fk = {_norm(fb), _norm(fb + tow), _norm(r["fiber"])}
                mk = {_norm(dataset.matrix_base(r["matrix"])), _norm(str(r["matrix"]).split("/")[0])}
                names = dataset.all_names(r)
            _keys.append({"material": name, "fibre": {k for k in fk if k}, "matrix": {k for k in mk if k},
                          "full": _norm(name), "names": names})
    return _keys


def _written(rows, s):
    """data v2: the rows (of `rows`) whose full name or short name is written as such in s ('/', '-' and spaces
    optional, not part of a longer name: 'T700GC/TC1225' is not 'T700GC-12K/TC1225')."""
    s = re.sub("[‐‑‒–−]", "-", s or "")
    out = []
    for k in _row_keys():
        if k["material"] in rows and any(_strict_rx(n).search(s) for n in k["names"]):
            out.append(k["material"])
    return out


def _strict_rx(name):
    parts = [re.escape(p) for p in re.split(r"[\s/\-]+", name) if p]
    return re.compile(r"(?<![A-Za-z0-9])(?<![A-Za-z0-9][/\-])" + r"[\s/\-]*".join(parts)
                      + r"(?![A-Za-z0-9])(?![/\-][A-Za-z0-9])", re.IGNORECASE)


def _match(tokens, contiguous):
    """Rows whose fibre AND matrix are both in the tokens. contiguous=True: the two must be next to each
    other (used to scan a whole problem text); False: anywhere (used for the short name the LLM copied)."""
    grams = _ngrams(tokens)
    full, fibre_only, matrix_only = [], [], []
    for k in _row_keys():
        f_hit = any(f in grams for f in k["fibre"])
        m_hit = any(m in grams and m not in GENERIC for m in k["matrix"]) or (
            any(m in grams for m in k["matrix"] & GENERIC) and f_hit)
        if contiguous:
            pair = k["full"] in grams or any(f + m in grams or m + f in grams for f in k["fibre"] for m in k["matrix"])
        else:
            pair = k["full"] in grams or (f_hit and m_hit)
        if pair:
            full.append(k["material"])
        elif f_hit:
            fibre_only.append(k["material"])
        elif m_hit:
            matrix_only.append(k["material"])
    return full, fibre_only, matrix_only


def resolve(llm_name, text):
    """-> (row material name or "", note). llm_name = material name copied by the LLM (may be empty)."""
    name = (llm_name or "").strip()
    text_tokens = set(_tokens(text))
    if name and not set(_tokens(name)) <= text_tokens:
        note = f"material name '{name}' from the LLM is not written in the text -> ignored"
        name = ""
    else:
        note = ""
    from_text, _, _ = _match(_tokens(text), contiguous=True)
    if dataset.V2 and len(set(from_text)) > 1 and len(_written(set(from_text), text)) == 1:
        from_text = _written(set(from_text), text)
    if name:
        full, fibre_only, matrix_only = _match(_tokens(name), contiguous=False)
        if dataset.V2 and len(full) > 1 and len(_written(full, name)) == 1:
            full = _written(full, name)
        if len(full) == 1:
            return full[0], note
        if len(set(from_text)) == 1:
            return from_text[0], f"'{name}' did not identify one row; the text names {from_text[0]}"
        if len(full) > 1:
            return "", f"'{name}' matches {len(full)} rows ({', '.join(full)}) -> not unique"
        if fibre_only:
            return "", (f"'{name}' identifies only the fibre: {len(fibre_only)} row(s) ({', '.join(fibre_only)}) "
                        "-> not unique")
        if matrix_only:
            return "", (f"'{name}' identifies only the matrix: {len(matrix_only)} row(s) "
                        f"({', '.join(matrix_only)}) -> not unique")
        return "", f"'{name}' is not in the database ({len(table())} materials)"
    if len(set(from_text)) == 1:
        return from_text[0], (note + "; " if note else "") + f"the text names {from_text[0]}"
    if len(set(from_text)) > 1:
        return "", f"the text names several materials ({', '.join(sorted(set(from_text)))}) -> not unique"
    _, fibre_only, matrix_only = _match(_tokens(text), contiguous=False)
    prefix = note + "; " if note else ""
    if fibre_only:
        return "", (prefix + f"the text identifies only the fibre: {len(fibre_only)} row(s) "
                    f"({', '.join(fibre_only)}) -> not unique")
    if matrix_only:
        return "", (prefix + f"the text identifies only the matrix: {len(matrix_only)} row(s) "
                    f"({', '.join(matrix_only)}) -> not unique")
    return "", note or "no specific material system named"


def group_of(material_name):
    r = table().set_index("material").loc[material_name]
    return GROUP_OF_CLASS.get(r["fiber_class"])


def source_text(r):
    """'measured: NCAMP NCP-RP-2009-028 Rev B, p.37' or 'measured: Tsai & Hahn (1980) ..., no page'."""
    src = str(r["source"])
    page = re.search(r"p\.\s*(\d+)", src)
    if r["data_type"] == "ncamp_mean":
        rep = re.search(r"(NCP-RP[^,]*)", src)
        return f"measured: NCAMP {rep.group(1).strip() if rep else src}, p.{page.group(1) if page else '?'}"
    return f"measured: {src}, no page" + ("" if page is None else f" p.{page.group(1)}")


class MissingPropertyError(ValueError):
    """Data v2: the named material lacks values that the calculation needs. They are never filled by the Random
    Forest or by any other value; the message lists them and asks for them in the request."""


DATA = "data: "   # prefix of the information lines of ply_properties (printed as [data], not as warnings)
LABELS = {"E1": "E1 (longitudinal modulus)", "E2": "E2 (transverse modulus)", "G12": "G12 (in-plane shear modulus)",
          "nu12": "nu12 (Poisson's ratio)", "Xt": "Xt (longitudinal tensile strength)",
          "Xc": "Xc (longitudinal compressive strength)", "Yt": "Yt (transverse tensile strength)",
          "Yc": "Yc (transverse compressive strength)", "S": "S (in-plane shear strength)"}
_SYMBOLS = {"E1": r"E1|E_1|E11", "E2": r"E2|E_2|E22", "G12": r"G12|G_12", "Xt": r"Xt|X_t|XT", "Xc": r"Xc|X_c|XC",
            "Yt": r"Yt|Y_t|YT", "Yc": r"Yc|Y_c|YC", "S": r"S12|S_12|S"}
_NU = r"nu12|nu_12|ν12|ν_12|[Pp]oisson(?:'s|’s)?\s+ratio(?:\s+nu12)?"
_NUM = r"([-+]?\d+(?:[.,]\d+)?(?:[eE][-+]?\d+)?)"
_ASSIGN = r"\s*(?:=|:)\s*|\s+(?:is|of|là|bằng)\s+"
_STRESS_UNIT = r"(GPa|MPa|kPa|Pa|Msi|ksi|psi)"


def given_values(text):
    """Ply properties written in the request ('E2 = 8.6 GPa', 'nu12 = 0.3', 'Yt: 60 MPa') -> (dict key -> SI value,
    list of problems). A modulus or strength needs a stress unit; nu12 has none. A property written twice with two
    values is not read (problem)."""
    found, problems = {}, []
    text = re.sub("[‐‑‒–−]", "-", text or "")
    for key, sym in _SYMBOLS.items():
        rx = r"(?<![\w])(?:" + sym + r")(?:" + _ASSIGN + r")" + _NUM + r"\s*" + _STRESS_UNIT + r"(?![\w/])"
        for m in re.finditer(rx, text):
            found.setdefault(key, set()).add(float(m.group(1).replace(",", ".")) * unit_reader.STRESS[m.group(2)])
    for m in re.finditer(r"(?<![\w])(?:" + _NU + r")(?:" + _ASSIGN + r")" + _NUM + r"(?![\w.%/])(?!\s*(?:GPa|MPa|Pa))",
                         text):
        found.setdefault("nu12", set()).add(float(m.group(1).replace(",", ".")))
    out = {}
    for key, vals in found.items():
        if len(vals) > 1:
            problems.append(f"{key} is written with {len(vals)} different values in the request")
        elif key == "nu12" and not 0 < next(iter(vals)) < 0.5:
            problems.append(f"nu12 = {next(iter(vals)):g} in the request is outside 0 < nu12 < 0.5")
        elif next(iter(vals)) <= 0:
            problems.append(f"{key} = {next(iter(vals)):g} in the request is not positive")
        else:
            out[key] = next(iter(vals))
    return out, problems


def given_spans(text):
    """Data v2: (start, end) of the 'E2 = 8.6 GPa' parts of the request; [] with data v1."""
    if not dataset.V2 or not text:
        return []
    text = re.sub("[‐‑‒–−]", "-", text)   # one character for one: the positions do not move
    rxs = [r"(?<![\w])(?:" + sym + r")(?:" + _ASSIGN + r")" + _NUM + r"\s*" + _STRESS_UNIT + r"(?![\w/])"
           for sym in _SYMBOLS.values()] + [r"(?<![\w])(?:" + _NU + r")(?:" + _ASSIGN + r")" + _NUM]
    return [m.span() for rx in rxs for m in re.finditer(rx, text)]


def given_text(text):
    """Data v2: the 'E2 = 8.6 GPa' parts of the request (so that their numbers are not reported as unused); '' with
    data v1."""
    return " ".join(text[a:b] for a, b in given_spans(text))


def row(name):
    """The table row of a material name (dict), or None."""
    df = table()
    hit = df[df["material"] == name]
    return hit.iloc[0].to_dict() if len(hit) else None


def _has_e2c(r):
    lt = dataset.long_table()
    return lt is not None and bool(((lt["material_id"] == r["material_id"]) & (lt["property"] == "E2c")).any())


def source_text_v2(r):
    """Data v2: rows 1-27 as in v1; rows 101-123: 'typical datasheet value: <source>' or 'measured: <source>'."""
    if int(r["id"]) < 100:
        return source_text(r)
    return f"{dataset.DATASHEET_LABEL if dataset.is_datasheet(r) else 'measured'}: {r['source']}"


def material_notes(r, s_given=False):
    """Data v2: information lines on a row (each starts with DATA): typical data-sheet label and source,
    discontinued, the definition of S used, the cured ply thickness of the database."""
    name = dataset.display_name(r)
    out = []
    if dataset.is_datasheet(r):
        out.append(DATA + f"{name}: {dataset.DATASHEET_LABEL}s (manufacturer data sheet, not the mean of a "
                   f"qualification report); source: {r['source']}")
    if dataset.is_discontinued(r):
        out.append(DATA + f"{r['material']} is discontinued (status of data/materials_v2.csv); its values are used as "
                   "reported")
    if s_given:
        out.append(DATA + "S used: the value given in the request")
    elif r.get("S_used"):
        out.append(DATA + f"S used: {dataset.s_definition(r)}")
    if not pd.isna(r.get("CPT_mm")):
        out.append(DATA + f"database CPT: {float(r['CPT_mm']):g} mm (information only, not used in the calculation)")
    return out


def _ply_properties_v2(name, problem, text, given):
    r = table().set_index("material").loc[name]
    r = r.to_dict() | {"material": name}
    user, problems = given_values(text) if text else ({}, [])
    user |= dict(given or {})
    props, missing, from_user = {}, [], []
    for col, (key, scale) in TARGETS.items():
        value = r[col]
        if pd.isna(value):
            if key in user:
                props[key] = float(user[key])
                from_user.append(key)
                continue
            why = "empty cell"
            if key == "E2" and _has_e2c(r):
                why += ("; the source gives only E2c, the transverse COMPRESSION modulus, which is not used as E2")
            missing.append((key, why))
        else:
            props[key] = float(f"{float(value) * scale:.6g}")
    if missing:
        units = {"nu12": ""} | {k: " GPa" for k in ("E1", "E2", "G12")}
        example = ", ".join(f"{k} = <value>{units.get(k, ' MPa')}" for k, _ in missing)
        raise MissingPropertyError(
            f"{dataset.display_name(r)}: the database has no usable value for "
            + "; ".join(f"{LABELS[k]} ({why})" for k, why in missing)
            + ". A value missing from the database is not filled by the Random Forest or by any other value. "
            f"Give {'it' if len(missing) == 1 else 'them'} in the request, e.g. \"{example}\", or choose another "
            "material." + (f" (Not read from the request: {'; '.join(problems)}.)" if problems else ""))
    warnings = []
    if int(r["id"]) < 100 and r["verify_status"] != "verified_pdf":
        warnings.append(f"{name} comes from a textbook; verification status '{r['verify_status']}'"
                        + (f" ({r['note']})" if isinstance(r["note"], str) and r["note"].strip() else ""))
    for col, (key, _) in TARGETS.items():
        if int(r["id"]) in EXCLUDE.get(col, []) and key in props:
            warnings.append(DATA + f"warning: {key} = {props[key]:g} of {name} is flagged as anomalous in the "
                            "source notes; the source value is used as reported (the flag only keeps it out of the "
                            "Random Forest training)")
    for k in from_user:
        warnings.append(f"{k} of {name} is not in the database -> the value given in the request is used: "
                        + (f"{props[k]:.4g}" if k == "nu12" else
                           f"{props[k] / TARGETS[next(c for c, (kk, _) in TARGETS.items() if kk == k)][1]:.4g} "
                           + ("GPa" if k in ("E1", "E2", "G12") else "MPa")))
    warnings += material_notes(r, s_given="S" in from_user)
    if not 0 < props["nu12"] < 0.5 or any(v <= 0 for v in props.values()):
        raise ValueError(f"implausible properties for {name}: {props}")
    return props, source_text_v2(r), warnings


def check_available(name, text="", given=None):
    """Data v2: raises MissingPropertyError if the row lacks a value that the request does not give (used by the
    design reader before any optimisation). Returns the values of the request that fill the gaps of the row (SI).
    No-op with data v1."""
    if not dataset.V2 or not name:
        return {}
    import types
    _ply_properties_v2(name, types.SimpleNamespace(material_name=name), text, given)
    r = table().set_index("material").loc[name]
    user = (given_values(text)[0] if text else {}) | dict(given or {})
    gaps = [key for col, (key, _) in TARGETS.items() if pd.isna(r[col])]
    return {k: user[k] for k in gaps if k in user}


def ply_properties(problem, text=None, given=None):
    """-> (dict E1..S in SI units for clt_engine.m, source text, list of warnings).
    text / given (data v2 only): the request, to read the values that the database lacks ('E2 = 8.6 GPa'), or these
    values already read (SI). Data v1 ignores both and behaves as before."""
    name = getattr(problem, "material_name", "") or ""
    if not name:
        return predict_material(problem.material), f"ML prediction (group {problem.material})", []
    if dataset.V2:
        return _ply_properties_v2(name, problem, text, given)
    r = table().set_index("material").loc[name]
    group = GROUP_OF_CLASS.get(r["fiber_class"], problem.material)
    props, warnings, ml = {}, [], None
    for col, (key, scale) in TARGETS.items():
        value = r[col]
        excluded = int(r["id"]) in EXCLUDE.get(col, [])
        if pd.isna(value) or excluded:
            ml = ml or predict_material(group)
            props[key] = ml[key]
            why = "not reported" if pd.isna(value) else f"excluded as anomalous ({float(value):g})"
            shown = f"{ml[key]:.4g}" if key == "nu12" else f"{ml[key] / scale:.4g} {col.split('_')[1]}"
            warnings.append(f"{key} of {name} {why} -> ML prediction for group {group} used: {shown}")
        else:
            props[key] = float(f"{float(value) * scale:.6g}")
    if r["verify_status"] != "verified_pdf":
        warnings.append(f"{name} comes from a textbook; verification status '{r['verify_status']}'"
                        + (f" ({r['note']})" if isinstance(r["note"], str) and r["note"].strip() else ""))
    if not 0 < props["nu12"] < 0.5 or any(v <= 0 for v in props.values()):
        raise ValueError(f"implausible properties for {name}: {props}")
    return props, source_text(r), warnings


if __name__ == "__main__":
    tests = [("IM7/8552", "IM7/8552 laminate"), ("Hexcel 8552 / IM7", "Hexcel 8552 / IM7 prepreg"),
             ("IM7", "IM7 carbon/epoxy"), ("T800S/3900-2", "T800S/3900-2 carbon/epoxy"),
             ("", "Cytec Cycom 5250-5 / T650 unitape"), ("T40-800/5215", "T40-800/5215 laminate"),
             ("AS4/3501-6", "AS4/3501-6, 6 plies"), ("Kevlar 49/epoxy", "Kevlar 49/epoxy laminate"),
             ("Kevlar/epoxy", "Kevlar/epoxy [0/90]s"), ("E-glass/epoxy", "E-glass/epoxy [0/90/0]"),
             ("S2-glass/epoxy", "S2-glass/epoxy"), ("S2-glass/BT250E-6", "S2-glass/BT250E-6, [0/90/0]"),
             ("IM7/8552", "IM8/8552 typo"), ("", "Carbon/epoxy laminate [0/45/-45/90]s")]
    for nm, tx in tests:
        print(f"{nm!r:22} | {tx!r:40} -> {resolve(nm, tx)}")
