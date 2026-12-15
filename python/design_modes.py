"""
design_modes.py - the design modes of round 3 in the design agent. design.py hands these requests to this module;
its own modes (lightest = min_plies, largest margin = max_margin, stiffest for buckling = max_stiffness) are unchanged.

  min_compliance    stiffest IN THE PLANE: smallest in-plane compliance c = N^T A^-1 N for a fixed ply count
                    (optimization/modes.py). c depends on the number of plies of each angle only (A does not depend on
                    the order); the order is the tie-break: strength reserve factor, then the bending stiffness in the
                    main load direction, then the sequence. The answer says so.
  max_bending       largest bending stiffness D11 (along x), D22 (along y) or twisting stiffness D66 for a fixed ply
                    count (optimization/modes.py); the direction must be written, else the request is refused.
  pareto            Pareto set of two objectives (optimization/pareto.py): (buckling factor, in-plane compliance),
                    (buckling factor, D11 or D22) for a fixed ply count, or (number of plies, buckling factor); NSGA-II,
                    checked by enumeration of every design when N <= 16; a table of <= 10 designs, the knee if there
                    is one, a CSV and a figure. The program does not choose a design for the user.
  material_compare  the lightest laminate (kg/m^2) of every material of data v2 with the data needed
                    (material_compare.py), ranked; the excluded materials and the reason.
The mode is decided by Python rules (mode_words.py, English and Vietnamese) and printed ("mode: ..."); a request that
names two modes keeps the mode of the earlier rules, with a note. The LLM only fills a JSON form; Python checks every
value against the text (units with unit_reader). Constraints: strength reserve factor >= safety factor (default 1.5);
buckling load factor >= safety factor when the loads can buckle the plate (compression or shear). Exact search within
30 s, else GA + local search; the result status is one of proven_optimal, feasible_not_proven, infeasible,
timeout_no_design. Checks: MATLAB clt_engine.m (strength) and the independent polynomial Ritz solution (buckling).
Every sentence of the explanation goes through the guardrail (numbers, names of the quantities, verdicts,
comparisons).
"""
import copy
import csv
import json
import os
import re
import time
from dataclasses import asdict, dataclass, field
from typing import Dict, List, Optional

import numpy as np

import dataset
import design
import llm
import materials
import mode_words as mw
from compare_check import comparison_issues
from design import DEFAULTS, EXACT_TIME_LIMIT, ML_WARNING, RITZ_TERMS, DesignRefusal, DesignSpec
from numwords import convert as numbers_from_words

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "deliverables", "opt_modes")
NEW_MODES = ("min_compliance", "max_bending", "pareto", "material_compare")
DIRECTION_TEXT = {"D11": ("bending stiffness along x", "độ cứng uốn theo phương x"),
                  "D22": ("bending stiffness along y", "độ cứng uốn theo phương y"),
                  "D66": ("twisting stiffness", "độ cứng xoắn")}
PAIR_TEXT = {"lambda": ("buckling load factor", "hệ số tải tới hạn mất ổn định"),
             "compliance": ("in-plane compliance", "độ mềm trong mặt phẳng"),
             "D11": ("bending stiffness D11", "độ cứng uốn D11"), "D22": ("bending stiffness D22", "độ cứng uốn D22"),
             "plies": ("number of plies", "số lớp")}
PAIR_UNIT = {"lambda": "", "compliance": "N/m", "D11": "N m", "D22": "N m", "plies": "plies"}
STATUS_TEXT = {
    "proven_optimal": ("proven optimum (exact search)", "tối ưu đã chứng minh (tìm kiếm chính xác)"),
    "feasible_not_proven": ("feasible design, not proven optimal", "phương án đạt, chưa chứng minh tối ưu"),
    "infeasible": ("proven infeasible: no design meets the constraints", "đã chứng minh không khả thi: không phương án "
                   "nào thỏa các ràng buộc"),
    "timeout_no_design": ("no feasible design found within the limits (not a proof that there is none)",
                          "không tìm được phương án đạt trong giới hạn (không phải chứng minh là không có)"),
}
HINT_DIRECTION = ("say which bending stiffness to maximise: 'bending stiffness along x' (D11), 'bending stiffness "
                  "along y' (D22) or 'twisting stiffness' (D66), e.g. 'Maximize the bending stiffness D11 of a 24-ply "
                  "IM7/8552 laminate under Nx = -200 N/mm' / 'độ cứng uốn theo phương x (D11)'")
ORDER_NOTE = ("the in-plane compliance depends only on the number of plies at each angle (A does not depend on the "
              "order of the plies); the optimiser chooses these numbers, then a valid order by the tie-break rules: "
              "the larger strength reserve factor, then the larger bending stiffness {d} (main load direction), then "
              "the lexicographic order of the sequence")
ORDER_NOTE_VI = ("độ mềm trong mặt phẳng chỉ phụ thuộc số lớp của mỗi góc (A không phụ thuộc thứ tự xếp lớp); bộ tối ưu "
                 "chọn các số lớp này, rồi chọn thứ tự hợp lệ theo luật phân xử: hệ số dự trữ bền lớn hơn, rồi độ cứng "
                 "uốn {d} (phương tải chính) lớn hơn, rồi thứ tự từ điển của dãy")


@dataclass
class ModeSpec(DesignSpec):
    mode: str = ""                   # one of NEW_MODES (also in objective)
    mode_words: str = ""             # the words of the text that chose the mode
    direction: str = ""              # max_bending: D11 / D22 / D66
    pair: tuple = ()                 # pareto: (objective 1, objective 2) of optimization.pareto.PAIRS
    filters: dict = field(default_factory=dict)   # material_compare: restrictions of the request


# ---------------------------------------------------------------------------------------------- step 0: the mode
def detect(text):
    """The mode of round 3 asked by the text (Python rules) -> {"mode", "words"}; {"mode": None, "note"} when the text
    names two modes (the earlier rules then decide, and the note is printed); None for the modes of design.py."""
    t = numbers_from_words(text.strip())[0]
    low = t.lower()
    c = mw.cues(t)
    if "material_compare" not in c and re.search(mw.COMPARE_VERB, low):
        import material_compare
        if len(material_compare.read_filters(t)["named"]) >= 2:
            c["material_compare"] = [re.search(mw.COMPARE_VERB, low).group(0)]
    if not c:
        return None
    if "pareto" in c:
        return {"mode": "pareto", "words": c["pareto"][0]}
    if "material_compare" in c:
        return {"mode": "material_compare", "words": c["material_compare"][0]}
    new = [m for m in ("min_compliance", "max_bending") if m in c]
    old = mw.found(design.MIN_PLIES_WORDS, low) + mw.found(design.MAX_MARGIN_WORDS, low)
    if len(new) == 2:
        return {"mode": None, "note": f"the text asks for '{c['min_compliance'][0]}' and for '{c['max_bending'][0]}': "
                                      "two modes -> the mode of the earlier rules is kept (printed below); to choose, "
                                      "keep the words of one mode only"}
    if old:
        return {"mode": None, "note": f"the text asks for '{c[new[0]][0]}' and for '{old[0]}': two objectives -> the "
                                      f"mode of the earlier rules is kept (printed below); for {new[0]}, remove "
                                      f"'{old[0]}'"}
    return {"mode": new[0], "words": c[new[0]][0]}


# ---------------------------------------------------------------------------------------------- step 1: reading
SCHEMA = copy.deepcopy(design.DESIGN_SCHEMA)
SCHEMA["properties"].update({
    "mode": {"type": "string", "enum": list(NEW_MODES) + [""]},
    "bending_direction": {"type": "string", "enum": ["D11", "D22", "D66", ""]},
    "pareto_objectives": {"type": "array", "items": {"type": "string", "enum": ["buckling", "in_plane_stiffness",
                                                                                "D11", "D22", "plies"]}},
    "material_names": {"type": "array", "items": {"type": "string"}},
    "material_filter": {"type": "string"},
    "exclude_datasheet": {"type": "boolean"},
})
SCHEMA["required"] = SCHEMA["required"] + ["mode", "bending_direction", "pareto_objectives", "material_names",
                                           "material_filter", "exclude_datasheet"]
EXTRA_FIELDS = """Extra fields:
- "mode": "min_compliance" if the text asks for the highest in-plane stiffness (smallest in-plane compliance),
  "max_bending" if it asks for the highest bending or twisting stiffness, "pareto" if it asks for a Pareto set or a
  trade-off between two objectives, "material_compare" if it asks which material gives the lightest laminate or to
  compare materials; "" otherwise.
- "bending_direction": "D11" (bending stiffness along x), "D22" (along y), "D66" (twisting stiffness); "" if the
  text does not say which.
- "pareto_objectives": the two objectives of a Pareto set or trade-off, from "buckling", "in_plane_stiffness", "D11",
  "D22", "plies"; [] if none.
- "material_names": every specific material system written in the text, e.g. ["IM7/8552", "AS4/8552"]; [] if none.
- "material_filter": a restriction of the materials written in the text, e.g. "carbon/epoxy"; "" if none.
- "exclude_datasheet": true if the text says to leave out typical data-sheet values, else false.
"""
PROMPT = design.DESIGN_PROMPT.replace("\nAnswer only with JSON.", "\n" + EXTRA_FIELDS + "\nAnswer only with JSON.")
LLM_OBJECTIVE = {"buckling": "lambda", "in_plane_stiffness": "compliance", "D11": "D11", "D22": "D22",
                 "plies": "plies"}


def _pick(name, text_val, llm_val, default, show, grounded, plausible, notes, defaults):
    """Text value first, else a grounded LLM value, else the default (as design.build_spec)."""
    if text_val is not None:
        if llm_val and abs(llm_val - text_val) > 1e-9 * abs(text_val):
            notes.append(f"LLM read {name} = {show(llm_val)}, the text says {show(text_val)} -> using the text")
        return text_val
    if llm_val and grounded and plausible(llm_val):
        notes.append(f"{name} {show(llm_val)} read by the LLM (written in the text)")
        return llm_val
    if llm_val and not grounded:
        notes.append(f"LLM gave {name} {show(llm_val)}, which is not written in the text -> ignored")
    elif llm_val:
        notes.append(f"LLM gave {name} {show(llm_val)}, which is not a plausible {name} -> ignored")
    defaults.append(f"{name} {show(default)}")
    return default


def build_mode_spec(raw, text, info):
    """Raw LLM answer + the text -> ModeSpec (SI). The mode, the direction, the pair and the materials are read by
    Python from the text; LLM values are used only if they are written in the text. Unsupported or unclear requests
    raise DesignRefusal."""
    from optimization import pareto as po
    text = numbers_from_words(text)[0]
    mode = info["mode"]
    nums, units = llm._text_numbers(text), llm._text_units(text)
    notes, defaults = [], []
    low = text.lower()
    tv = design.read_text_values(text)
    unread = []
    raw = llm.quantity_objects(raw, text, ("ply_thickness", "plate_a", "plate_b"), notes=notes, unread=unread)
    llm_mode = str(raw.get("mode") or "").strip()
    if llm_mode and llm_mode != mode:
        notes.append(f"LLM read the mode '{llm_mode}', the rules of the text say '{mode}' -> '{mode}'")

    # --- material(s)
    row, note, given, group, filters = "", "", {}, "", {}
    if mode == "material_compare":
        import material_compare as mc
        if not dataset.V2:
            raise DesignRefusal("the material comparison needs data v2 (density and cured ply thickness); data v1 has "
                                "neither (COMPOSITE_DATA=v1)")
        filters = mc.read_filters(text)
        for n in raw.get("material_names") or []:
            r_, _ = materials.resolve(str(n), text) if str(n).strip() else ("", "")
            if r_ and r_ not in filters["named"]:
                notes.append(f"LLM listed '{n}', which the rules did not read as a material of the text -> not used")
        if filters["unknown_names"]:
            notes.append(f"not a material of the data: {', '.join(filters['unknown_names'])} -> not compared")
        if len(filters["named"]) == 1:
            raise DesignRefusal(f"the comparison needs two or more materials, or none (then every material of the data "
                                f"with the data needed is compared); the text names only {filters['named'][0]}")
        if raw.get("exclude_datasheet") is True and not filters["exclude_datasheet"]:
            notes.append("LLM said to leave out the typical data-sheet values, the text does not say so -> they are "
                         "compared, with their label")
        if tv["ply_thickness"] is not None:
            notes.append(f"ply thickness {tv['ply_thickness'] * 1e3:g} mm written in the text is not used: each "
                         "material is designed with its own cured ply thickness (CPT) of the data")
    else:
        row, note = materials.resolve(raw.get("material_name", ""), text)
        group_text = llm._material_from_text(text)
        if row:
            group = materials.group_of(row)
            if group is None:
                raise DesignRefusal(f"{row} is not a CFRP, GFRP or Kevlar material; the ML fallback cannot be used")
            if dataset.V2:
                try:
                    given = materials.check_available(row, text)
                except materials.MissingPropertyError as e:
                    raise DesignRefusal(str(e)) from None
        elif group_text:
            group = group_text
            if raw.get("material") not in (group_text, None):
                notes.append(f"LLM said material {raw.get('material')}, the text names {group_text} -> {group_text}")
        else:
            raise DesignRefusal("the text names no material or fibre type (e.g. 'IM7/8552', 'carbon/epoxy', "
                                "'glass/epoxy', 'Kevlar/epoxy'); the program does not guess it")

    # --- loads: in-plane only (same checks as design.build_spec)
    warn = []
    loads, _ = llm.read_loads(raw.get("loads"), text, nums, units, warn)
    notes += warn
    moments = {k: v for k, v in loads.items() if k.startswith("M") and v != 0}
    if moments:
        raise DesignRefusal(f"the request has moment(s) {', '.join(moments)}; the optimisation handles in-plane loads "
                            "Nx, Ny, Nxy only")
    in_plane = {k: loads[k] for k in ("Nx", "Ny", "Nxy")}
    if all(v == 0 for v in in_plane.values()):
        raise DesignRefusal("no in-plane load (Nx, Ny, Nxy) is given; a design needs the loads")

    # --- what is not supported
    if tv["unsupported_rules"]:
        raise DesignRefusal(f"'{tv['unsupported_rules'][0]}': only symmetric, balanced laminates are designed")
    bad_angles = sorted(a for a in tv["angles"] if a not in (0.0, 45.0, 90.0))
    if bad_angles:
        raise DesignRefusal(f"ply angle(s) {bad_angles} deg: only 0, +45, -45 and 90 degree plies are supported")
    if tv["angles"] and tv["angles"] != {0.0, 45.0, 90.0}:
        raise DesignRefusal(f"the text allows only the angles {sorted(tv['angles'])}; the design uses 0, +45, -45 "
                            "and 90 together (each direction >= 10 % of the plies)")
    if not tv["angles"]:
        defaults.append("ply angles 0, +45, -45, 90")
    if tv["objective_other"]:
        raise DesignRefusal(f"objective '{tv['objective_other'][0]}' is not supported")

    # --- what the mode needs: direction, pair, no other objective
    direction, pair = "", ()
    if mode == "material_compare":
        other = [w for k, ws in mw.cues(text).items() if k != "material_compare" for w in ws]
        other += tv["objective_max"] + tv["objective_stiff"]
        if other:
            raise DesignRefusal(f"the material comparison ranks the lightest laminate (kg/m^2) only; '{other[0]}' "
                                "cannot be combined with it")
    if mode == "max_bending":
        dirs = [d for d, rx in mw.DIRECTIONS.items() if re.search(rx, low)]
        llm_dir = str(raw.get("bending_direction") or "")
        if len(dirs) > 1:
            raise DesignRefusal(f"the text names several bending stiffnesses ({', '.join(dirs)}); maximise one of "
                                "them, or ask for a Pareto set of two objectives")
        if not dirs:
            if llm_dir:
                notes.append(f"LLM gave the direction {llm_dir}, which is not written in the text -> ignored")
            raise DesignRefusal("the bending stiffness to maximise is not given: " + HINT_DIRECTION)
        direction = dirs[0]
        if llm_dir and llm_dir != direction:
            notes.append(f"LLM read the direction {llm_dir}, the text says {direction} -> {direction}")
    if mode == "pareto":
        objs = [k for k, rx in mw.PAIR_WORDS.items() if re.search(rx, low)]
        if not ({"D11", "D22", "D66"} & set(objs)) and re.search(mw.BENDING_ANY, low):
            raise DesignRefusal("say which bending stiffness the Pareto set uses: D11 (bending stiffness along x) or "
                                "D22 (along y)")
        llm_objs = {LLM_OBJECTIVE.get(str(o)) for o in raw.get("pareto_objectives") or []} - {None}
        if llm_objs and llm_objs != set(objs):
            notes.append(f"LLM read the objectives {sorted(llm_objs)}, the text names {objs} -> using the text")
        supported = ", ".join(f"({PAIR_TEXT[a][0]}, {PAIR_TEXT[b][0]})" for a, b in po.PAIRS)
        if len(objs) != 2:
            raise DesignRefusal(f"a Pareto set needs exactly two objectives; the text names "
                                f"{', '.join(PAIR_TEXT.get(o, (o,))[0] for o in objs) or 'none'}. Supported pairs: "
                                + supported)
        try:
            pair = po.normalise_pair(objs)
        except ValueError:
            raise DesignRefusal(f"the pair ({', '.join(objs)}) is not supported. Supported pairs: {supported}") from None

    # --- ply count
    n_min, n_max = DEFAULTS["n_min"], DEFAULTS["n_max"]
    exact = set(tv["n_exact"])
    n_range = tv["n_range"]
    if not n_range:      # "16 to 24 plies" without "between" / "from" (read here only: the earlier modes unchanged)
        m = re.search(r"(?<![\d.,])(\d+)\s*(?:to|đến|tới|-|–)\s*(\d+)\s*" + design.PLY, text, flags=re.IGNORECASE)
        if m:
            n_range = (int(m.group(1)), int(m.group(2)))
            exact.discard(n_range[1])
    ranged = bool(n_range or tv["n_min"] or tv["n_max"])
    fixed = mode in ("min_compliance", "max_bending") or (mode == "pareto" and pair[0] != "plies")
    if fixed:
        if ranged:
            raise DesignRefusal(f"mode {mode} with a range of ply counts: the design is made for ONE ply count; give "
                                "it ('with 24 plies'), or none (default: the smallest quasi-isotropic laminate that "
                                "meets the constraints)")
        if not exact and int(raw.get("ply_count") or 0) > 0:
            n = int(raw["ply_count"])
            if design._grounded_number(n, nums) and re.search(design.PLY, text, flags=re.IGNORECASE):
                exact = {n}
                notes.append(f"ply count {n} read by the LLM (written in the text)")
        if len(exact) > 1:
            raise DesignRefusal(f"the text gives several ply counts {sorted(exact)}; give one")
        if exact:
            n_min = n_max = exact.pop()
    else:
        if exact:
            raise DesignRefusal(f"mode {mode} finds the number of plies itself; a fixed ply count ({sorted(exact)[0]}) "
                                "cannot be used: give a range ('between 8 and 32 plies') or none")
        if n_range:
            n_min, n_max = n_range
        else:
            n_min = tv["n_min"] or n_min
            n_max = tv["n_max"] or n_max
            for key in ("ply_count_min", "ply_count_max"):
                v = int(raw.get(key) or 0)
                if v and not ranged and design._grounded_number(v, nums):
                    if key == "ply_count_min":
                        n_min = v
                    else:
                        n_max = v
                    notes.append(f"{key.replace('_', ' ')} {v} read by the LLM (written in the text)")
        if (n_min, n_max) == (DEFAULTS["n_min"], DEFAULTS["n_max"]):
            defaults.append("ply count 8-64")
    if n_min > n_max:
        raise DesignRefusal(f"ply count range {n_min}-{n_max} is empty")
    if n_max > 64:
        raise DesignRefusal(f"at most 64 plies are supported (the text asks for up to {n_max})")

    # --- safety factor, ply thickness, plate
    sf_llm = float(raw.get("safety_factor") or 0)
    sf = _pick("safety factor", tv["safety_factor"], sf_llm, DEFAULTS["safety_factor"], lambda v: f"{v:g}",
               design._grounded_number(sf_llm, nums), lambda v: 1.0 <= v <= 5.0, notes, defaults)

    def length(q):
        try:
            return llm._si(q, llm.LENGTH_UNITS, "length") if q and float(q.get("value", 0) or 0) > 0 else 0.0
        except ValueError:
            return 0.0

    missing = [u for u in unread if (tv["ply_thickness"] if u[0] == "ply_thickness" else tv["plate"]) is None]
    if missing:
        raise ValueError("a length of the request cannot be read" + llm.unread_hint(missing))
    t_llm = length(raw.get("ply_thickness"))
    lam_t = tv["laminate_thickness"]
    if lam_t is not None and t_llm and abs(t_llm - lam_t) <= 1e-9 * lam_t:
        notes.append(f"LLM gave the laminate thickness {lam_t * 1e3:g} mm as the ply thickness -> ignored")
        t_llm = 0.0
    if mode == "material_compare":
        t = DEFAULTS["ply_thickness"]          # not used: every material has its own CPT
    else:
        t = _pick("ply thickness", tv["ply_thickness"], t_llm, DEFAULTS["ply_thickness"], lambda v: f"{v * 1e3:g} mm",
                  bool(t_llm) and llm._grounded_si(t_llm, nums, units, llm.LENGTH_UNITS),
                  lambda v: 0.02e-3 <= v <= 1e-3, notes, defaults)
    a_llm, b_llm = length(raw.get("plate_a")), length(raw.get("plate_b"))
    pa, pb = tv["plate"] if tv["plate"] else (None, None)
    sides = {u: llm.LENGTH_UNITS[u] for u in ("m", "mm", "cm", "in", "ft")}
    ground = lambda v: bool(v) and llm._grounded_si(v, nums, units, sides)
    plate_ok = lambda v: 0.05 <= v <= 5.0
    a = _pick("plate length a", pa, a_llm, DEFAULTS["a"], lambda v: f"{v:g} m", ground(a_llm), plate_ok, notes,
              defaults)
    b = _pick("plate width b", pb, b_llm, DEFAULTS["b"], lambda v: f"{v:g} m", ground(b_llm), plate_ok, notes,
              defaults)
    if not (1.0 <= sf <= 5.0):
        raise DesignRefusal(f"safety factor {sf:g}: expected a value between 1 and 5")
    if not (0.02e-3 <= t <= 1.0e-3):
        raise DesignRefusal(f"ply thickness {t * 1e3:g} mm is outside 0.02-1 mm")
    if not (0.05 <= a <= 5.0 and 0.05 <= b <= 5.0):
        raise DesignRefusal(f"plate {a:g} m x {b:g} m is outside 0.05-5 m")
    if fixed:
        if lam_t is not None:        # fixed laminate thickness -> ply count
            n_t = lam_t / t
            if abs(n_t - round(n_t)) > 1e-6 * n_t or round(n_t) % 2:
                raise DesignRefusal(f"a laminate thickness of {lam_t * 1e3:g} mm is not an even number of "
                                    f"{t * 1e3:g} mm plies ({n_t:.4g} plies)")
            n_t = int(round(n_t))
            if n_min == n_max and n_min != n_t:
                raise DesignRefusal(f"the text gives {n_min} plies and a laminate thickness of {lam_t * 1e3:g} mm "
                                    f"(= {n_t} plies of {t * 1e3:g} mm): they do not agree")
            n_min = n_max = n_t
            notes.append(f"ply count {n_t} = laminate thickness {lam_t * 1e3:g} mm / ply thickness {t * 1e3:g} mm")
        if n_min == n_max and not 8 <= n_min <= 64:
            raise DesignRefusal(f"{n_min} plies: 8-64 plies are supported")
        if n_min == n_max and n_min % 2:
            raise DesignRefusal(f"{n_min} plies: a symmetric laminate has an even number of plies")
        if n_min != n_max:
            defaults.append("ply count: the smallest quasi-isotropic laminate [0/45/-45/90]ns (8-64 plies) that meets "
                            "the constraints, else the fewest plies (default rule of the fixed-ply-count modes)")
    elif lam_t is not None:
        notes.append(f"laminate thickness {lam_t * 1e3:g} mm written in the text is not used by mode {mode}")

    # --- design rules (symmetric and balanced always)
    max_contig, min_frac = DEFAULTS["max_contiguous"], DEFAULTS["min_fraction"]
    if tv["no_contiguity"]:
        max_contig = None
    elif tv["max_contiguous"]:
        max_contig = tv["max_contiguous"]
        if max_contig < 2:
            raise DesignRefusal("a symmetric laminate needs at least 2 identical plies in a row at the mid-plane")
    if tv["no_10pct"]:
        min_frac = None
    elif tv["min_fraction"] is not None:
        min_frac = tv["min_fraction"]
    if max_contig == 4 and min_frac == 0.10:
        defaults.append("design rules: symmetric, balanced, >= 10 % of the plies in each direction, <= 4 identical "
                        "plies in a row")

    # --- shear direction
    both = False
    if in_plane["Nxy"] != 0:
        if tv["one_direction"]:
            notes.append("the text says the shear acts in one direction only -> only the given sign of Nxy is checked")
        else:
            both = True
            if not tv["both_directions"]:
                defaults.append("shear checked in both directions (+Nxy and -Nxy): the text does not say that the "
                                "shear acts in one direction only")
            if raw.get("shear_direction") == "one":
                notes.append("the LLM said 'one direction', but the text does not say so -> both directions")
    spans = list(tv["spans"]) + materials.given_spans(text)
    spans += [m.span() for m in re.finditer(mw.BENDING + "|" + r"(?<![\w.])\d+\s*%", low)]
    unused = [u for u in design._unused_numbers(text, spans)]
    if unused:
        notes.append(f"numbers in the text that the program did not use: {unused} - check that none of them is a "
                     "load or a requirement")
    return ModeSpec(group=group, row=row, loads=in_plane, safety_factor=sf, ply_thickness=t, a=a, b=b, n_min=n_min,
                    n_max=n_max, objective=mode, shear_both=both, max_contiguous=max_contig, min_fraction=min_frac,
                    material_note=note, defaults=defaults, notes=notes, given=given, mode=mode,
                    mode_words=info.get("words", ""), direction=direction, pair=tuple(pair), filters=filters)


def parse(user_text, info, backend=None):
    """As design.parse_design, with the form of the new modes (one retry when a check fails)."""
    text, words = numbers_from_words(user_text.strip())
    base = PROMPT.format(text=text)
    prompt, attempts = base, []
    raw = None
    invalid_before = False
    for attempt in (1, 2):
        # after a reply that was not valid JSON the schema is not sent: gpt-oss-120b through the Hugging Face router
        # (openrouter, 12/12/2026) breaks off into whitespace up to the token limit under the JSON schema
        reply = llm.ask_llm(prompt, json_schema=None if invalid_before else SCHEMA, backend=backend)
        try:
            raw = llm._extract_json(reply)
        except ValueError as e:
            attempts.append({"invalid_json": reply[:2000]})
            if attempt == 2:
                design.LAST_DESIGN = {"raw": None, "attempts": attempts, "backend": llm.LAST_BACKEND, "error": str(e)}
                raise DesignRefusal(f"the LLM did not answer with valid JSON twice: {str(e)[:200]}") from None
            print(f"[design.py] the LLM answer is not valid JSON ({str(e)[:200]}) -> asking the LLM again")
            prompt = base + (f"\nYour previous answer was not valid JSON ({str(e)[:200]}). Answer only with the "
                             "JSON object.")
            invalid_before = True
            continue
        attempts.append(raw)
        try:
            spec = build_mode_spec(raw, text, info)
            break
        except (DesignRefusal, llm.AmbiguousTextError) as e:
            design.LAST_DESIGN = {"raw": raw, "attempts": attempts, "backend": llm.LAST_BACKEND, "refused": str(e)}
            if isinstance(e, llm.AmbiguousTextError):
                raise DesignRefusal(f"the request is ambiguous: {e}") from None
            raise
        except ValueError as e:
            if attempt == 2:
                design.LAST_DESIGN = {"raw": raw, "attempts": attempts, "backend": llm.LAST_BACKEND, "error": str(e)}
                raise DesignRefusal(f"the LLM could not read the request reliably: {e}") from None
            print(f"[design.py] check failed ({e}) -> asking the LLM to correct its answer")
            prompt = (base + f"\nYour previous answer was:\n{json.dumps(raw, ensure_ascii=False)}\n"
                      f"It has this problem: {e}.\nRead the TEXT again and answer with the corrected JSON.")
    for w, v in words:
        spec.notes.insert(0, f"number written in words '{w}' read as {v:g}")
    design.LAST_DESIGN = {"raw": raw, "attempts": attempts, "backend": llm.LAST_BACKEND, "spec": asdict(spec)}
    return spec


# ------------------------------------------------------------------------------- step 2-4: optimise and check
def _ply_count(spec, p):
    """Problem with the ply count fixed (given, or the default rule of max_stiffness) -> (problem, source)."""
    from optimization import stiffness as st
    try:
        pf, nsrc = st.resolve_ply_count(p, None, fallback_time_limit=EXACT_TIME_LIMIT)
    except st.NoFeasiblePlyCount as e:
        raise DesignRefusal(f"no ply count can be fixed for mode {spec.mode}: {str(e)[:300]}") from None
    except ValueError as e:
        raise DesignRefusal(f"mode {spec.mode} cannot be designed: {str(e)[:300]}") from None
    if nsrc["source"] == "rules":
        nsrc = {"source": "given", "n": pf.rules.n_min}
    return pf, nsrc


def _matlab(pf, full, check_matlab):
    if not check_matlab:
        return None
    try:
        design._share_matlab_engine()
        from optimization.evaluate import analyze_design
        from optimization.matlab_check import verify_design
        v = verify_design(pf, full, analyze_design(pf, full))
        rfm = v["rf_matlab"]
        return {"pass": v["pass"], "e_rf": v["e_rf"], "rf_matlab": rfm,
                "e_clt": max(v["clt"]["e_ABD"], v["clt"]["e_stress"], v["clt"]["e_FI"]),
                "strength_margin": min(rfm[k] for k in ("max_stress", "tsai_wu") if k in rfm)}
    except Exception as e:
        return {"pass": None, "error": f"{type(e).__name__}: {str(e)[:200]}"}


def solve_fixed(spec, check_matlab=True):
    """min_compliance and max_bending (optimization/modes.py): ply count fixed; exact search within 30 s, else GA +
    local search; reported: the objective, D11 / D22 / D66, c, the 16 x 16 buckling factor with the polynomial check,
    the strength margin (Python and MATLAB), the quasi-isotropic laminate with the same ply count."""
    import numpy as np
    from optimization import modes
    from optimization.evaluate import analyze_design
    from optimization.rules import check_rules
    t0 = time.time()
    mat = design.material_of(spec)
    p = design.problem_of(spec, mat)
    pf, nsrc = _ply_count(spec, p)
    direction = spec.direction or None
    search = modes.mode_search(pf, spec.mode, direction, time_limit=EXACT_TIME_LIMIT)
    full = [int(x) for x in search["full"]]
    half = full[:len(full) // 2]
    rec = modes.mode_record(pf, half, spec.mode, direction or search["direction"], search)
    det = analyze_design(pf, full, report_lambda=True)
    sf = pf.safety_factor
    out = {"mode": spec.mode, "objective": spec.mode, "spec": asdict(spec), "material": mat.to_dict(),
           "search": search, "full": full, "notation": rec["notation"], "n_plies": len(full),
           "counts": design.counts_per_angle(full), "thickness_mm": len(full) * spec.ply_thickness * 1e3,
           "rf": dict(det["rf"]), "margin": rec["margin"], "feasible": bool(rec["feasible"]),
           "governing": det["governing"], "critical_ply": det["critical_ply"], "critical_angle": det["critical_angle"],
           "rules_ok": all(check_rules(full, pf.rules).values()), "search_time_s": search["time_s"],
           "n_source": nsrc, "record": rec, "status4": rec["status4"], "direction": rec["direction"],
           "main_direction": rec["main_direction"], "value": rec["value"], "value_name": rec["value_name"],
           "value_unit": rec["value_unit"], "lambda_16x16": rec["lambda_16x16"], "lambda_poly16": rec["lambda_poly16"],
           "lambda_8x8": rec["lambda_8x8"], "strength_margin": rec["strength_margin"], "compliance": rec["c_N_per_m"],
           "D11": rec["D11_Nm"], "D22": rec["D22_Nm"], "D66": rec["D66_Nm"], "qi_same_n": rec["qi"],
           "qi_value": rec["qi_value"], "vs_qi_pct": rec["vs_qi_pct"], "can_buckle": bool(np.isfinite(rec["lambda_8x8"])
                                                                                          or pf.has_compression
                                                                                          or pf.loads[2] != 0)}
    out["can_buckle"] = bool(np.isfinite(rec["lambda_16x16"]))
    if not out["feasible"]:
        out["failing"] = [c for c, v in out["rf"].items() if v < sf]
    bk = []
    if out["can_buckle"]:
        lp = rec["lambda_poly16"]
        lam16 = rec["lambda_16x16"]
        bk.append({"lambda_sine": lam16, "lambda_polynomial": lp,
                   "difference_pct": 100.0 * (lam16 - lp) / lp if (lp and np.isfinite(lp)) else None,
                   "terms": tuple(rec["report_terms"])})
    out["buckling_check"] = bk
    out["matlab"] = _matlab(pf, full, check_matlab)
    out["time_s"] = time.time() - t0
    return out


def _slug(spec):
    L = spec.loads
    parts = [f"{k}{L[k] / 1e3:g}k" for k in ("Nx", "Ny", "Nxy") if L[k]]
    return re.sub(r"[^\w.\-]", "", "_".join(["pareto", "-".join(spec.pair), (spec.row or spec.group).replace("/", "-")]
                                             + parts))


def write_pareto_files(r, out_dir=OUT_DIR, name=None):
    """CSV of every point of the Pareto set (NSGA-II, and the exact points it missed when the set was enumerated)
    and one figure (PDF + PNG, style of deliverables/figures_v2). Returns the paths."""
    import numpy as np
    os.makedirs(out_dir, exist_ok=True)
    name = name or r["file_stem"]
    pair = r["pair"]
    csv_path = os.path.join(out_dir, name + ".csv")
    cols = ["source", "in_table", "knee", "sequence", "n_plies", PAIR_TEXT[pair[0]][0] + (
        f" ({PAIR_UNIT[pair[0]]})" if PAIR_UNIT[pair[0]] else ""), PAIR_TEXT[pair[1]][0] + (
        f" ({PAIR_UNIT[pair[1]]})" if PAIR_UNIT[pair[1]] else ""), "buckling factor 8x8 (search model)",
        "strength reserve factor", "in-plane compliance (N/m)", "D11 (N m)", "D22 (N m)", "D66 (N m)"]
    rows_tab = {id(p) for p in r["table_points"]}
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for i, q in enumerate(r["points"]):
            w.writerow(["nsga2", id(q) in rows_tab, i == r["knee"], q["notation"], q["n"],
                        f"{q['values'][0]:.10g}", f"{q['values'][1]:.10g}", f"{q['lam']:.10g}", f"{q['rs']:.10g}",
                        f"{q['c']:.10g}", f"{q['D11']:.10g}", f"{q['D22']:.10g}", f"{q['D66']:.10g}"])
        e = r.get("enumeration")
        if e:
            missing = {tuple(np.round(m["values"], 9)) for m in e["missing"]}
            for q in e["exact_points"]:
                if tuple(np.round(q["values"], 9)) in missing:
                    w.writerow(["exact only (missed by NSGA-II)", False, False, q["notation"], q["n"],
                                f"{q['values'][0]:.10g}", f"{q['values'][1]:.10g}", f"{q['lam']:.10g}",
                                f"{q['rs']:.10g}", f"{q['c']:.10g}", f"{q['D11']:.10g}", f"{q['D22']:.10g}",
                                f"{q['D66']:.10g}"])
    fig_paths = pareto_figure(r, os.path.join(out_dir, name))
    return {"csv": csv_path, **fig_paths}


def pareto_figure(r, stem):
    """Small figure of the Pareto set in the figures_v2 style (Computer Modern, bold colours), PDF + PNG."""
    import logging
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    logging.getLogger("fontTools").setLevel(logging.ERROR)     # "'created' timestamp seems very low" of cmr10
    pair = r["pair"]
    rc = {"font.family": "serif", "font.serif": ["cmr10", "Computer Modern Roman", "DejaVu Serif"],
          "mathtext.fontset": "cm", "axes.formatter.use_mathtext": True, "axes.unicode_minus": False,
          "font.size": 9, "axes.labelsize": 9, "legend.fontsize": 7.5, "xtick.labelsize": 8, "ytick.labelsize": 8,
          "axes.linewidth": 0.8, "xtick.direction": "in", "ytick.direction": "in", "xtick.top": True,
          "ytick.right": True, "savefig.dpi": 300, "pdf.fonttype": 42}
    lab = {"lambda": r"buckling load factor $\lambda$", "compliance": r"in-plane compliance $c$ (N/m)",
           "D11": r"$D_{11}$ (N$\cdot$m)", "D22": r"$D_{22}$ (N$\cdot$m)", "plies": r"number of plies $N$"}
    COBALT, ORANGE, BLACK, GREEN = "#0047AB", "#D55E00", "#000000", "#009E73"
    with plt.rc_context(rc):
        fig, ax = plt.subplots(figsize=(3.4, 2.6))
        xs = [q["values"][0] for q in r["points"]]
        ys = [q["values"][1] for q in r["points"]]
        e = r.get("enumeration")
        if e and e["exact_points"]:
            ax.plot([q["values"][0] for q in e["exact_points"]], [q["values"][1] for q in e["exact_points"]], "o",
                    ms=6.5, mfc="none", mec=GREEN, mew=1.0, label="exact set (enumeration)", zorder=2)
        ax.plot(xs, ys, "-", color=COBALT, lw=1.0, zorder=3)
        ax.plot(xs, ys, "o", color=COBALT, ms=3.2, label="NSGA-II", zorder=4)
        if r["knee"] is not None:
            k = r["points"][r["knee"]]
            ax.plot([k["values"][0]], [k["values"][1]], "D", color=ORANGE, ms=5.5, label="knee", zorder=5)
        ax.set_xlabel(lab[pair[0]])
        ax.set_ylabel(lab[pair[1]])
        ax.legend(frameon=False, loc="best")
        for sp in ax.spines.values():
            sp.set_color(BLACK)
        fig.tight_layout()
        pdf, png = stem + ".pdf", stem + ".png"
        fig.savefig(pdf)
        fig.savefig(png)
        plt.close(fig)
    return {"pdf": pdf, "png": png}


def solve_pareto(spec, check_matlab=True, out_dir=OUT_DIR):
    """Pareto set (optimization/pareto.py) with a table of <= 10 designs; each table row is checked: 16 x 16 buckling
    factor with the polynomial Ritz check, strength reserve factor in MATLAB."""
    import numpy as np
    from optimization import pareto as po
    from optimization import stiffness as st
    from optimization.evaluate import analyze_design
    t0 = time.time()
    mat = design.material_of(spec)
    p = design.problem_of(spec, mat)
    pair = tuple(spec.pair)
    if not st.can_buckle(p):
        raise DesignRefusal("the loads cannot make the plate buckle (no compression and no shear): the buckling load "
                            "factor is infinite for every laminate, so there is no trade-off with it")
    nsrc = None
    if pair[0] != "plies":
        p, nsrc = _ply_count(spec, p)
    res = po.solve_pareto(p, pair, seed=0, budget=8000, time_limit=60.0)
    pts = res["points"]
    table = []
    for i in res["table"]:
        q = pts[i]
        pq = st.fixed_problem(p, q["n"])
        full = [int(x) for x in q["half"]] + [int(x) for x in q["half"][::-1]]
        det = analyze_design(pq, full, report_lambda=True)
        lam16 = det["lambda_16x16"] if det["lambda_16x16"] is not None else float("inf")
        lp = st.lambda_poly(pq, det["D"])
        row = dict(q, index=i, knee=(i == res["knee"]), full=full, lambda_16x16=lam16, lambda_poly16=lp,
                   poly_diff_pct=100.0 * (lam16 - lp) / lp if (lp and np.isfinite(lp)) else None,
                   feasible_16=bool(q["rs"] >= p.safety_factor and lam16 >= p.safety_factor),
                   matlab=_matlab(pq, full, check_matlab))
        table.append(row)
    e = res["enumeration"]
    if not pts:
        status4 = "infeasible" if (e is not None and e["n_exact"] == 0) else "timeout_no_design"
    else:
        status4 = "proven_optimal" if res["verified"] else "feasible_not_proven"
    out = {"mode": "pareto", "objective": "pareto", "spec": asdict(spec), "material": mat.to_dict(), "pair": pair,
           "points": pts, "table": res["table"], "table_points": [pts[i] for i in res["table"]], "rows": table,
           "knee": res["knee"], "knee_distance": res["knee_distance"], "enumeration": e,
           "verified": res["verified"], "status4": status4, "nsga": {k: res[k] for k in (
               "n_evaluations", "generations", "stopped_by", "seed", "pop_size", "budget", "time_s", "n_feasible")},
           "n_source": nsrc, "n_plies": p.rules.n_min if pair[0] != "plies" else None,
           "search_time_s": res["time_s"], "feasible": bool(pts)}
    out["file_stem"] = _slug(spec)
    try:
        out["files"] = write_pareto_files(out, out_dir=out_dir) if pts else {
            "none": "no design meets the constraints: no CSV and no figure"}
    except Exception as ex:       # the answer does not depend on the files
        out["files"] = {"error": f"{type(ex).__name__}: {str(ex)[:200]}"}
    out["time_s"] = time.time() - t0
    return out


def solve_compare(spec, check_matlab=True, progress=None):
    """material_compare.compare with the request's loads and rules, then the checks of the first 10 designs."""
    import material_compare as mc
    t0 = time.time()
    try:
        res = mc.compare(spec.loads, safety_factor=spec.safety_factor, a=spec.a, b=spec.b, n_min=spec.n_min,
                         n_max=spec.n_max, max_contiguous=spec.max_contiguous, min_fraction=spec.min_fraction,
                         shear_both=spec.shear_both, ritz_terms=RITZ_TERMS, filters=spec.filters, progress=progress)
    except mc.CompareRefusal as e:
        raise DesignRefusal(str(e)) from None
    mc.check_top(res, mc.TABLE_ROWS, check_matlab=check_matlab)
    return {"mode": "material_compare", "objective": "material_compare", "spec": asdict(spec), "compare": res,
            "ranked": res["ranked"], "not_ranked": res["not_ranked"], "excluded": res["excluded"],
            "filtered_out": res["filtered_out"], "feasible": bool(res["ranked"]),
            "material": {"warnings": [], "source": "data v2 (each material)"},
            "search_time_s": res["time_s"], "time_s": time.time() - t0}


def solve(spec, check_matlab=True):
    if spec.mode in ("min_compliance", "max_bending"):
        return solve_fixed(spec, check_matlab=check_matlab)
    if spec.mode == "pareto":
        return solve_pareto(spec, check_matlab=check_matlab)
    if spec.mode == "material_compare":
        return solve_compare(spec, check_matlab=check_matlab)
    raise ValueError(f"unknown mode {spec.mode}")


# ---------------------------------------------------------------------------------------------- printing
def mode_line(spec):
    if spec.mode == "min_compliance":
        return ("min_compliance - stiffest in the plane: smallest in-plane compliance c = N^T A^-1 N for a fixed ply "
                "count")
    if spec.mode == "max_bending":
        return f"max_bending - largest {spec.direction} ({DIRECTION_TEXT[spec.direction][0]}) for a fixed ply count"
    if spec.mode == "pareto":
        a, b = spec.pair
        return (f"pareto - Pareto set of two objectives: {PAIR_TEXT[a][0]} and {PAIR_TEXT[b][0]}"
                + (" (ply count free)" if a == "plies" else " for a fixed ply count"))
    return "material_compare - the lightest laminate (kg/m^2) of every material with the data needed, ranked"


def constraints_line(spec):
    sf = spec.safety_factor
    out = f"strength reserve factor (Max Stress, Tsai-Wu) >= {sf:g}"
    L = spec.loads
    if L["Nx"] < 0 or L["Ny"] < 0 or L["Nxy"] != 0:
        out += (f"; buckling load factor >= {sf:g} (compression or shear: Ritz 8x8 in the search, 16x16 reported, "
                "checked with the polynomial Ritz solution)")
    else:
        out += "; no buckling constraint (the loads cannot make the plate buckle)"
    return out


def print_spec(spec, material_source):
    L = spec.loads
    print(f"  mode     : {mode_line(spec)}   (text: '{spec.mode_words}')")
    if spec.mode == "material_compare":
        f = spec.filters
        rest = []
        if f.get("named"):
            rest.append("named: " + ", ".join(f["named"]))
        if f.get("fibres"):
            rest.append("fibre: " + ", ".join(f["fibres"]))
        if f.get("matrices"):
            rest.append("matrix: " + ", ".join(f["matrices"]))
        if f.get("exclude_datasheet"):
            rest.append("typical data-sheet rows left out")
        print("  materials: every material of data v2 with all ply properties, a density and a cured ply thickness"
              + (f" ({'; '.join(rest)})" if rest else ""))
    else:
        print(f"  material : {spec.row or spec.group} -> {material_source}")
    print(f"  loads    : Nx={L['Nx']:g}  Ny={L['Ny']:g}  Nxy={L['Nxy']:g} N/m"
          + ("   (shear checked for +Nxy and -Nxy)" if spec.shear_both else ""))
    if spec.mode == "material_compare" or (spec.mode == "pareto" and spec.pair[0] == "plies"):
        nn = f"plies {spec.n_min}-{spec.n_max}"
    else:
        nn = (f"{spec.n_min} plies" if spec.n_min == spec.n_max else
              "default ply count (smallest quasi-isotropic laminate meeting the constraints)")
    ply_t = ("ply thickness: the cured ply thickness of each material" if spec.mode == "material_compare" else
             f"ply thickness {spec.ply_thickness * 1e3:g} mm")
    print(f"  ply count: {nn}; safety factor {spec.safety_factor:g}")
    print(f"  plate    : {spec.a:g} m x {spec.b:g} m, simply supported; {ply_t}")
    rules = ["symmetric", "balanced"]
    rules.append(f">= {spec.min_fraction * 100:g} % per direction" if spec.min_fraction else "no 10 % rule")
    rules.append(f"<= {spec.max_contiguous} identical plies in a row" if spec.max_contiguous else "no contiguity limit")
    print(f"  rules    : {', '.join(rules)}; angles 0, +45, -45, 90")
    print(f"  constraints: {constraints_line(spec)}")
    if spec.defaults:
        print("  defaults used (not given in the text): " + "; ".join(spec.defaults))
    for n in spec.notes:
        print(f"  [note] {n}")


PARETO_STATUS_TEXT = {
    "proven_optimal": ("exact Pareto set: checked by enumeration of every valid design",
                       "tập Pareto chính xác: đã kiểm bằng liệt kê mọi phương án hợp lệ"),
    "feasible_not_proven": ("Pareto set found by NSGA-II, not proven complete",
                            "tập Pareto do NSGA-II tìm, chưa chứng minh là đầy đủ"),
}


def status_text(r, lang="en"):
    if r.get("mode") == "pareto" and r["status4"] in PARETO_STATUS_TEXT:
        return PARETO_STATUS_TEXT[r["status4"]][1 if lang == "vi" else 0]
    return STATUS_TEXT[r["status4"]][1 if lang == "vi" else 0]


def _material_lines(r):
    sp = r["spec"]
    if not sp.get("row") and r["mode"] != "material_compare":
        print(f"  [warning] {ML_WARNING}")
    for w in r["material"]["warnings"]:
        if w != ML_WARNING:
            print(f"  [data] {w[len(materials.DATA):]}" if w.startswith(materials.DATA) else
                  f"  [warning] material: {w}")


def print_fixed(r):
    s = r["search"]
    sp = r["spec"]
    ex = s["exact"]
    print(f"  ply count: {r['n_plies']} plies, fixed by {design.N_SOURCE_TEXT[r['n_source']['source']][0]}")
    print(f"  search   : exact search {ex.get('status')}" + (f" ({ex['time_s']:.1f} s)" if ex.get("time_s") else "")
          + (f", stopped: {ex['stop_reason']}" if ex.get("stop_reason") else "")
          + (f"; GA + local search (seed {s['ga']['seed']}, {s['ga']['budget']} designs, {s['ga']['time_s']:.1f} s)"
             if s.get("ga") else ""))
    print(f"  RESULT   : {r['notation']}   {r['n_plies']} plies ({r['thickness_mm']:.4g} mm)  ->  status "
          f"{r['status4']} ({status_text(r)})")
    c = r["counts"]
    print(f"  plies per angle: 0: {c['0']}   +45: {c['+45']}   -45: {c['-45']}   90: {c['90']}")
    if r["mode"] == "min_compliance":
        print(f"  objective: in-plane compliance c = {r['compliance']:.6g} N/m (minimised)")
        print(f"  [order] {ORDER_NOTE.format(d=r['main_direction'])}")
    else:
        print(f"  objective: {r['direction']} = {r['value']:.6g} N m ({DIRECTION_TEXT[r['direction']][0]}, maximised)")
    print(f"  bending stiffness: D11 {r['D11']:.6g}   D22 {r['D22']:.6g}   D66 {r['D66']:.6g} N m;  in-plane "
          f"compliance {r['compliance']:.6g} N/m")
    if r["buckling_check"]:
        b = r["buckling_check"][0]
        print(f"  buckling factor: {r['lambda_16x16']:.6g} (Ritz sine series 16x16, reported); check: polynomial Ritz "
              f"p = 16 {b['lambda_polynomial']:.6g}"
              + (f" ({b['difference_pct']:+.3f} %)" if b["difference_pct"] is not None else "")
              + f"; search model 8x8 {r['lambda_8x8']:.6g}")
    else:
        print("  buckling factor: none (the loads cannot make the plate buckle)")
    m = r["matlab"]
    mtxt = ("MATLAB not run" if m is None else f"MATLAB not available ({m['error']})" if m.get("pass") is None else
            f"MATLAB clt_engine.m {m['strength_margin']:.6g} -> {'PASS' if m['pass'] else 'FAIL'}")
    print(f"  strength reserve factor: {r['strength_margin']:.6g} (Max Stress {r['rf']['max_stress']:.4g}, Tsai-Wu "
          f"{r['rf']['tsai_wu']:.4g}); {mtxt}")
    print(f"  margin   : {r['margin']:.4g} (required {sp['safety_factor']:g}) governed by "
          f"{design.CRIT_NAME[r['governing']]}  -> "
          f"{'MEETS the safety factor' if r['feasible'] else 'DOES NOT MEET the safety factor'}")
    qi = r["qi_same_n"]
    if qi:
        better = "lower" if r["mode"] == "min_compliance" else "higher"
        print(f"  quasi-isotropic with the same {r['n_plies']} plies: {qi['notation']}  {r['value_name']} "
              f"{r['qi_value']:.6g} {r['value_unit']}  -> this design {abs(r['vs_qi_pct']):.1f} % "
              f"{better if r['vs_qi_pct'] >= 0 else ('higher' if better == 'lower' else 'lower')}")
    else:
        print(f"  quasi-isotropic: no [0/45/-45/90]ns laminate has {r['n_plies']} plies (not a multiple of 8)")
    _material_lines(r)


def _fmt(o, v):
    return f"{v:.0f}" if o == "plies" else f"{v:.5g}"


def print_pareto(r):
    a, b = r["pair"]
    nz = r["nsga"]
    e = r["enumeration"]
    print(f"  search   : NSGA-II (pymoo, GA operators and repair of this project; seed {nz['seed']}, population "
          f"{nz['pop_size']}, {nz['n_evaluations']} designs analysed, {nz['generations']} generations, stopped by "
          f"{nz['stopped_by']}, {nz['time_s']:.1f} s); every analysed design kept")
    if r["n_plies"]:
        print(f"  ply count: {r['n_plies']} plies, fixed by {design.N_SOURCE_TEXT[r['n_source']['source']][0]}")
    if e:
        print(f"  check    : enumeration of every valid design ({e['n_designs']} designs, {e['n_feasible']} feasible, "
              f"{e['time_s']:.1f} s): exact Pareto set {e['n_exact']} points; NSGA-II found {e['n_matched']}, missed "
              f"{e['n_missing']}, {e['n_extra']} of its points are not in the exact set")
    else:
        print("  check    : no enumeration (more than 16 plies); the Pareto set of NSGA-II is not proven")
    print(f"  RESULT   : {len(r['points'])} Pareto designs -> status {r['status4']} "
          + ("(the set is the exact one: checked by enumeration)" if r["status4"] == "proven_optimal" else
             f"({status_text(r)})"))
    if not r["rows"]:
        return
    ua, ub = PAIR_UNIT[a], PAIR_UNIT[b]
    print(f"  table ({len(r['rows'])} of {len(r['points'])} designs, from one end of the set to the other):")
    print(f"    {'#':>2}  {'stacking sequence':<40} {PAIR_TEXT[a][0] + (' [' + ua + ']' if ua and ua != 'plies' else ''):>24} "
          f"{PAIR_TEXT[b][0] + (' [' + ub + ']' if ub and ub != 'plies' else ''):>26} {'strength RF':>11} "
          f"{'lambda 16x16':>12} {'poly diff':>9} {'MATLAB':>6}")
    for k, row in enumerate(r["rows"], 1):
        m = row["matlab"]
        mt = "-" if m is None else ("n/a" if m.get("pass") is None else ("PASS" if m["pass"] else "FAIL"))
        pdiff = f"{row['poly_diff_pct']:+.2f}%" if row["poly_diff_pct"] is not None else "-"
        print(f"    {k:>2}  {row['notation']:<40} {_fmt(a, row['values'][0]):>24} {_fmt(b, row['values'][1]):>26} "
              f"{row['rs']:>11.4g} {row['lambda_16x16']:>12.5g} {pdiff:>9} {mt:>6}" + ("   <- knee" if row["knee"]
                                                                                       else ""))
    if r["knee"] is not None:
        k = r["points"][r["knee"]]
        print(f"  knee     : {k['notation']} (largest distance to the line between the two ends of the scaled set: "
              f"{r['knee_distance']:.3f}); the program names it, it does not choose a design for you")
    else:
        print(f"  knee     : none (no point is {0.05:g} or more from the line between the two ends of the scaled "
              "set)")
    print("  [note] lambda of the search and of the table columns: Ritz 8x8 (search model); 'lambda 16x16' is the "
          "reported value with the polynomial Ritz check")
    f = r.get("files") or {}
    if f.get("csv"):
        print(f"  files    : {os.path.relpath(f['csv'], ROOT)}, {os.path.relpath(f['pdf'], ROOT)}, "
              f"{os.path.relpath(f['png'], ROOT)}")
    elif f.get("error"):
        print(f"  files    : not written ({f['error']})")
    elif f.get("none"):
        print(f"  files    : {f['none']}")
    _material_lines(r)


def _short(name, n=34):
    return name if len(name) <= n else name[:n - 3] + "..."


def print_compare(r):
    c = r["compare"]
    print(f"  search   : {c['n_included']} materials, lightest laminate of each (exact search within 30 s, else GA + "
          f"local search), {c['workers']} processes, total limit {c['total_time_limit']:.0f} s, {c['time_s']:.1f} s")
    print(f"  ranking by mass per unit area m = N x CPT x density (top {min(10, len(r['ranked']))} of "
          f"{len(r['ranked'])} with a design that meets the safety factor):")
    print(f"    {'#':>2}  {'material':<34} {'N':>3} {'CPT mm':>7} {'g/cm3':>6} {'kg/m2':>7}  {'stacking sequence':<44} "
          f"{'str.RF':>6} {'lambda':>6}  {'status':<20} label")
    for x in r["ranked"][:10]:
        lam = "inf" if x["lam"] == float("inf") else f"{x['lam']:.3g}"
        m = x.get("matlab")
        print(f"    {x['rank']:>2}  {_short(x['name']):<34} {x['n']:>3} {x['cpt_mm']:>7.4g} {x['rho_gcm3']:>6.4g} "
              f"{x['mass_kg_m2']:>7.4g}  {_short(x['notation'], 44):<44} {x['strength_margin']:>6.3g} {lam:>6}  "
              f"{x['status']:<20} {', '.join(x['labels'] + ([x['tie_note']] if x.get('tie_note') else [])) or '-'}"
              + ("" if m is None else "  MATLAB " + ("n/a" if m.get("pass") is None else
                                                     "PASS" if m["pass"] else "FAIL")))
    for x in r["not_ranked"]:
        print(f"    --  {_short(x['name']):<34} {x['status']}" + (f" ({x['reason']})" if x.get("reason") else
                                                                   f" (best design {x.get('n')} plies, margin "
                                                                   f"{x.get('margin', 0):.3g})"))
    if r["excluded"]:
        print(f"  excluded ({len(r['excluded'])} materials, data missing):")
        for name, why in r["excluded"]:
            print(f"    - {_short(name, 60)}: {why}")
    if r["filtered_out"]:
        print(f"  left out by the request ({len(r['filtered_out'])}):")
        for name, why in r["filtered_out"]:
            print(f"    - {_short(name, 60)}: {why}")
    tie = _tie_group(r)
    if tie:
        import material_compare as mc
        print(f"  [note] ranks 1-{len(tie)} ({', '.join(_short_name(x) for x in tie)}): mass per unit area less than "
              f"{100 * mc.TIE_REL:g} % above the lightest -> {mc.TIE_NOTE}; no single material is the lightest")
    print("  [note] CPT and density are the values of the data (nominal / typical / mean of the source), not derived; "
          "a ranking is proven only when every design above it is proven_optimal")


def print_result(r):
    {"min_compliance": print_fixed, "max_bending": print_fixed, "pareto": print_pareto,
     "material_compare": print_compare}[r["mode"]](r)


# ---------------------------------------------------------------------------------------- step 5: explanation
def _sig(x, n=5):
    return float(f"{x:.{n}g}")


def _qi_sentence(r):
    better = "lower" if r["mode"] == "min_compliance" else "higher"
    if r["vs_qi_pct"] < 0:
        better = "higher" if better == "lower" else "lower"
    return better


def data_fixed(r):
    sp = r["spec"]
    c = r["counts"]
    obj = "minimised" if r["mode"] == "min_compliance" else "maximised"
    rows = [("design mode", mode_line(ModeSpec(**{k: sp[k] for k in sp})), "", ""),
            ("stacking sequence", r["notation"], "", "half laminate from the outer surface to the mid-plane, s = "
             "symmetric"),
            ("number of plies", r["n_plies"], "plies", "fixed: " + design.N_SOURCE_TEXT[r["n_source"]["source"]][0]),
            ("0 deg plies", c["0"], "plies", ""), ("+45 deg plies", c["+45"], "plies", ""),
            ("-45 deg plies", c["-45"], "plies", ""), ("90 deg plies", c["90"], "plies", ""),
            ("laminate thickness", round(r["thickness_mm"], 4), "mm", "total thickness"),
            ("result status", f"{r['status4']} ({status_text(r)})", "", "")]
    if r["mode"] == "min_compliance":
        rows.append(("in-plane compliance", _sig(r["compliance"]), "N/m", "N^T A^-1 N: the quantity that is minimised "
                     "(smaller = stiffer in the plane)"))
        rows.append(("how the order of the plies was chosen", ORDER_NOTE.format(d=r["main_direction"]), "",
                     "say this in one sentence"))
    else:
        rows.append((f"{DIRECTION_TEXT[r['direction']][0]} {r['direction']}", _sig(r["value"]), "N m",
                     f"the quantity that is {obj}"))
    for d in ("D11", "D22", "D66"):
        if r["mode"] == "max_bending" and d == r["direction"]:
            continue
        rows.append((f"bending stiffness {d}" if d != "D66" else "twisting stiffness D66", _sig(r[d]), "N m", ""))
    if r["can_buckle"]:
        rows.append(("buckling load factor", round(r["lambda_16x16"], 4), "", "load multiplier at which the plate "
                     "buckles (Rayleigh-Ritz, 16 x 16 terms); must be at least the required safety factor"))
    rows += [("strength reserve factor", round(r["strength_margin"], 4), "", "smallest of the Max Stress and Tsai-Wu "
              "reserve factors"),
             ("required safety factor", sp["safety_factor"], "", "the strength reserve factor"
              + (" and the buckling load factor" if r["can_buckle"] else "") + " must be at least this"),
             ("verdict", "the design meets the safety factor" if r["feasible"] else
              "the design does NOT meet the safety factor", "", "")]
    qi = r["qi_same_n"]
    if qi:
        w = _qi_sentence(r)
        rows.append(("quasi-isotropic laminate with the same number of plies", qi["notation"], "",
                     f"its {r['value_name']} is {_sig(r['qi_value'])} {r['value_unit']}"))
        rows.append((f"{r['value_name']} {w} than the quasi-isotropic laminate", round(abs(r["vs_qi_pct"]), 1), "%",
                     f"say it with this sentence: 'The {r['value_name']} of this design is {abs(r['vs_qi_pct']):.1f} % "
                     f"{w} than that of the quasi-isotropic laminate {qi['notation']} with the same number of plies "
                     f"({_sig(r['qi_value'])} {r['value_unit']}).'"))
    rows.append(("material properties", "measured (" + r["material"]["source"] + ")" if sp["row"] else
                 f"ML prediction for {sp['group']} (has an error, result for reference only)", "", ""))
    return rows


def data_pareto(r):
    a, b = r["pair"]
    rows = [("design mode", f"Pareto set of two objectives: {PAIR_TEXT[a][0]} and {PAIR_TEXT[b][0]}", "",
             "improving one objective makes the other worse; the engineer chooses the design"),
            ("number of Pareto designs", len(r["points"]), "designs", "found by NSGA-II")]
    if r["n_plies"]:
        rows.append(("number of plies", r["n_plies"], "plies", "the same for every design of the set"))
    e = r["enumeration"]
    if e:
        rows.append(("check by enumeration", f"exact Pareto set {e['n_exact']} designs; NSGA-II found {e['n_matched']},"
                     f" missed {e['n_missing']}", "", "every valid design was evaluated"))
    else:
        rows.append(("check by enumeration", "not done (more than 16 plies): the set is not proven", "", ""))
    rows.append(("result status", f"{r['status4']} ({status_text(r)})", "", ""))
    for k, row in enumerate(r["rows"], 1):
        va, vb = row["values"]
        rows.append((f"design {k}" + (" (knee)" if row["knee"] else ""), row["notation"], "",
                     f"{PAIR_TEXT[a][0]} {_fmt(a, va)}{(' ' + PAIR_UNIT[a]) if PAIR_UNIT[a] else ''}, "
                     f"{PAIR_TEXT[b][0]} {_fmt(b, vb)}{(' ' + PAIR_UNIT[b]) if PAIR_UNIT[b] else ''}, strength reserve "
                     f"factor {row['rs']:.4g}"))
    if r["knee"] is None:
        rows.append(("knee", "none: no design stands out from the straight line between the two ends", "", ""))
    rows.append(("rule", "do not recommend or choose a design; name the knee as the knee only", "", ""))
    return rows


def data_compare(r):
    rk = r["ranked"]
    rows = [("design mode", "material comparison: the lightest laminate of each material, ranked by mass per unit "
             "area (number of plies x cured ply thickness x density)", "", ""),
            ("materials compared", r["compare"]["n_included"], "materials", "all ply properties, a density and a cured "
             "ply thickness in the data"),
            ("materials excluded", len(r["excluded"]), "materials", "data missing")]
    tie = _tie_group(r)
    if tie:
        import material_compare as mc
        rows.append(("tie", f"{len(tie)} materials ({', '.join(_short_name(x) for x in tie)})", "",
                     f"mass per unit area less than {100 * mc.TIE_REL:g} % above the lightest: {mc.TIE_NOTE}; do not "
                     "call any one of them the lightest"))
    for x in rk[:5]:
        rows.append((f"rank {x['rank']}", x["name"].split(" (")[0], "",
                     f"{x['n']} plies, cured ply thickness {x['cpt_mm']:g} mm, density {x['rho_gcm3']:g} g/cm³, "
                     f"mass per unit area {x['mass_kg_m2']:.4g} kg/m², strength reserve factor "
                     f"{x['strength_margin']:.4g}, status {x['status']}"
                     + (f", label: {', '.join(x['labels'])}" if x["labels"] else "")
                     + ((f", {x['above_lightest_pct']:.1f} % above the lightest" if x["rank"] > 1 else "")
                        + ", tied within data uncertainty" if x.get("tie_note") else "")))
    if not rk:
        rows.append(("result", "no material gives a design that meets the safety factor", "", ""))
    return rows


def design_data(r):
    return {"min_compliance": data_fixed, "max_bending": data_fixed, "pareto": data_pareto,
            "material_compare": data_compare}[r["mode"]](r)


# guardrail: the quantity names of the new modes are added to the vocabulary of the design explanations
KIND_WORDS = dict(design.DESIGN_KIND_WORDS_STIFF)
KIND_WORDS.update({
    "bending": ["bending stiffness", "flexural stiffness", "twisting stiffness", "torsional stiffness",
                "bending rigidity", "độ cứng uốn", "độ cứng xoắn", "độ cứng chống uốn", "độ cứng chống xoắn"],
    "mass": ["mass", "areal mass", "mass per unit area", "mass per area", "weight", "khối lượng", "kg/m²", "kg/m2"],
    "density": ["density", "khối lượng riêng", "mật độ", "g/cm³", "g/cm3"],
    "rank": ["rank", "ranked", "ranking", "place", "position", "hạng", "xếp hạng", "thứ hạng"],
    "count": ["materials", "material", "designs", "points", "Pareto designs", "vật liệu", "phương án", "điểm",
              "thiết kế"],
})
KIND_WORDS["thickness"] = KIND_WORDS["thickness"] + ["cured ply thickness", "CPT", "ply thickness"]
KIND_SYMBOLS = dict(design.DESIGN_KIND_SYMBOLS, bending=["D11", "D22", "D66"], buckling=["λ"])
KIND_NAMES = dict(design.DESIGN_KIND_NAMES, bending="a bending stiffness (N m)", mass="a mass per unit area (kg/m2)",
                  density="a density (g/cm3)", rank="a rank", count="a number of materials or designs")
_VOCAB = None


def vocab():
    global _VOCAB
    if _VOCAB is None:
        _VOCAB = llm.keyword_vocabulary(KIND_WORDS, KIND_SYMBOLS, design.DESIGN_COMPATIBLE, KIND_NAMES)
    return _VOCAB


def _loads_rows(sp):
    return [(v, "load", k) for k, v in sp["loads"].items() if v]


def table_fixed(r):
    sp = r["spec"]
    rows = [(r["n_plies"], "ply", "the number of plies")]
    rows += [(v, "ply", f"the number of {a} deg plies") for a, v in r["counts"].items() if v]
    rows += [(r["thickness_mm"] * 1e-3, "thickness", "the laminate thickness"),
             (sp["ply_thickness"], "thickness", "the ply thickness"),
             (r["strength_margin"], "safety_factor", "the strength reserve factor"),
             (r["margin"], "safety_factor", "the safety margin"),
             (sp["safety_factor"], "safety_factor", "the required safety factor"),
             (r["compliance"], "compliance", "the in-plane compliance")]
    for d in ("D11", "D22", "D66"):
        rows.append((r[d], "bending", f"the bending stiffness {d}"))
    for c, v in r["rf"].items():
        if v != float("inf"):
            rows.append((v, "buckling" if c == "buckling" else "safety_factor",
                         f"the {design.CRIT_NAME[c]} reserve factor"))
    if r["can_buckle"]:
        rows.append((r["lambda_16x16"], "buckling", "the buckling load factor"))
    if r["qi_same_n"]:
        rows.append((r["qi_value"], "compliance" if r["mode"] == "min_compliance" else "bending",
                     "the value of the quasi-isotropic laminate with the same number of plies"))
        rows.append((abs(r["vs_qi_pct"]), "percent", "the difference from the quasi-isotropic laminate"))
    if r["critical_ply"]:
        rows.append((r["critical_ply"], "ply", "the critical ply"))
    rows += [(a, "angle", "a ply angle") for a in (45.0, 90.0)]
    rows += _loads_rows(sp)
    return [(float(v), k, lab) for v, k, lab in rows if v is not None and float(v) != 0]


ENUM_MAX_N = 16      # optimization/pareto.ENUM_MAX_N: the Pareto set is checked by enumeration up to this ply count
PAIR_KIND = {"lambda": "buckling", "compliance": "compliance", "D11": "bending", "D22": "bending", "plies": "ply"}


def table_pareto(r):
    sp = r["spec"]
    rows = [(len(r["points"]), "count", "the number of Pareto designs"),
            (sp["safety_factor"], "safety_factor", "the required safety factor")]
    if r["n_plies"]:
        rows.append((r["n_plies"], "ply", "the number of plies"))
    e = r["enumeration"]
    if e:
        rows += [(e["n_exact"], "count", "the size of the exact set"), (e["n_matched"], "count", "the points found"),
                 (e["n_missing"], "count", "the points missed")]
    else:
        rows.append((ENUM_MAX_N, "ply", "the largest ply count checked by enumeration"))
    if r["pair"][0] == "plies":
        rows += [(r["spec"]["n_min"], "ply", "the smallest ply count of the range"),
                 (r["spec"]["n_max"], "ply", "the largest ply count of the range")]
    for k, row in enumerate(r["rows"], 1):
        for o, v in zip(r["pair"], row["values"]):
            rows.append((v, PAIR_KIND[o], f"the {PAIR_TEXT[o][0]} of design {k}"))
        rows += [(row["rs"], "safety_factor", f"the strength reserve factor of design {k}"),
                 (row["lambda_16x16"], "buckling", f"the 16x16 buckling load factor of design {k}"),
                 (row["n"], "ply", f"the number of plies of design {k}"), (k, "rank", "a design number")]
    rows += [(a, "angle", "a ply angle") for a in (45.0, 90.0)]
    rows += _loads_rows(sp)
    return [(float(v), k, lab) for v, k, lab in rows if v is not None and float(v) != 0 and v != float("inf")]


def _material_rows(x):
    lam = [] if x["lam"] == float("inf") else [(x["lam"], "buckling", f"the buckling load factor of {x['name']}")]
    return [(x["n"], "ply", f"the plies of {x['name']}"), (x["cpt_mm"] * 1e-3, "thickness", f"the CPT of {x['name']}"),
            (x["rho_gcm3"], "density", f"the density of {x['name']}"),
            (x["mass_kg_m2"], "mass", f"the mass per unit area of {x['name']}"),
            (x["thickness_mm"] * 1e-3, "thickness", f"the laminate thickness of {x['name']}"),
            (x["strength_margin"], "safety_factor", f"the strength reserve factor of {x['name']}"),
            (x["margin"], "safety_factor", f"the margin of {x['name']}"), (x["rank"], "rank", "a rank")] + lam + \
        ([(x["above_lightest_pct"], "percent", f"how much the mass per unit area of {x['name']} is above the lightest")]
         if x.get("tie_note") and x["rank"] > 1 else [])


def table_compare(r):
    sp = r["spec"]
    rows = [(r["compare"]["n_included"], "count", "the number of materials compared"),
            (len(r["excluded"]), "count", "the number of materials excluded"),
            (len(r["ranked"]), "count", "the number of materials ranked"),
            (sp["safety_factor"], "safety_factor", "the required safety factor")]
    for x in r["ranked"][:10]:
        rows += _material_rows(x)
    tie = _tie_group(r)
    if tie:
        import material_compare as mc
        rows += [(100 * mc.TIE_REL, "percent", "the tie threshold of the mass per unit area"),
                 (len(tie), "count", "the number of tied materials")]
    rows += [(a, "angle", "a ply angle") for a in (45.0, 90.0)]
    rows += _loads_rows(sp)
    return [(float(v), k, lab) for v, k, lab in rows if v is not None and float(v) != 0]


def value_table(r):
    return {"min_compliance": table_fixed, "max_bending": table_fixed, "pareto": table_pareto,
            "material_compare": table_compare}[r["mode"]](r)


RECOMMEND_RE = (r"\b(?:recommend(?:ed|s)?|should\s+(?:choose|select|use|pick|go\s+with)|we\s+suggest|i\s+suggest|"
                r"(?:the\s+)?best\s+(?:choice|option|compromise|design|trade-?off|balance)|is\s+the\s+best|preferred|"
                r"optimal\s+(?:choice|compromise))\b|nên\s+chọn|nên\s+dùng|khuyên|khuyến\s+nghị|đề\s+xuất|"
                r"lựa\s+chọn\s+tốt\s+nhất|phương\s+án\s+tốt\s+nhất")
KNEE_RE = r"\bknee\b|điểm\s+gối|điểm\s+khuỷu"
NO_KNEE_RE = (r"\bno\s+(?:[\w-]+\s+){0,2}knee|\b(?:not|n't)\s+(?:have|has|show|contain)s?\s+(?:a\s+|any\s+)?(?:[\w-]+\s+)?"
              r"knee|\bwithout\s+(?:a\s+|any\s+)?(?:[\w-]+\s+)?knee|không\s+có\s+(?:[\w-]+\s+){0,2}(?:điểm\s+)?(?:gối|khuỷu)")
# "design 3", "Design no. 3", "phương án 3", "phương án số 3" (a row of the table), not "thiết kế 16 lớp" (16 plies)
DESIGN_REF_RE = (r"\b(?:design|phương\s+án|thiết\s+kế)\s+(?:no\.?\s*|number\s+|#|số\s+|thứ\s+)?(\d{1,2})(?!\d|[.,]\d)"
                 r"(?!\s*(?:-?\s*ply|plies|lớp|%|designs|phương\s+án))")
RANK1_RE = (r"lightest|nhẹ\s+nhất|\brank(?:ed)?\s+(?:1|first|number\s+one)\b|\bfirst\s+place\b|"
            r"đứng\s+đầu|hạng\s+(?:1|nhất)")
# "second lightest", "the third-lightest", "nhẹ thứ hai": the rank said in words
ORDINAL_RE = (r"\b(second|third|fourth|fifth|2nd|3rd|4th|5th|next)[\s-]+lightest|"
              r"nhẹ\s+thứ\s+(hai|ba|tư|năm|2|3|4|5)|hạng\s+(hai|ba|tư|năm|2|3|4|5)\b")
ORDINAL = {"second": 2, "2nd": 2, "third": 3, "3rd": 3, "fourth": 4, "4th": 4, "fifth": 5, "5th": 5, "hai": 2, "ba": 3,
           "tư": 4, "năm": 5, "2": 2, "3": 3, "4": 4, "5": 5, "next": None}
# labels of a material: a sentence that names one material and gives it a label must name a label it has
LABEL_WORDS = {"discontinued": r"discontinued|no\s+longer\s+(?:made|produced|available|sold)|ngừng\s+sản\s+xuất",
               dataset.DATASHEET_LABEL: r"data\s*-?\s*sheet|typical\s+value|giá\s+trị\s+điển\s+hình",
               "density / CPT from another data set of the same system":
                   r"another\s+data\s*set|same\s+system|bộ\s+số\s+liệu\s+khác"}


# words that say materials are tied (3 % rule of material_compare.mark_ties); "tie-break" is not one
TIE_CUE_RE = (r"\bti(?:e|ed|es)\b(?![\s-]*break)|\btying\b|within\s+(?:the\s+)?(?:data\s+)?uncertaint|"
              r"within\s+3\s*%|indistinguishable|(?:cannot|can't|can\s+not)\s+be\s+(?:separated|distinguished|told\s+apart)|"
              r"ngang\s+(?:nhau|bằng)|hòa\s+nhau|tương\s+đương|bất\s+định|trong\s+(?:phạm\s+vi\s+|ngưỡng\s+)?sai\s+số|"
              r"không\s+(?:thể\s+)?phân\s+biệt")
# "lighter than the lightest", "3 % above the lightest", "so với vật liệu nhẹ nhất": the lightest is the reference of a
# comparison, the sentence does not call the material it names the lightest
RANK1_REF_RE = (r"(?:\b(?:than|above|over|below|from|of)\s+the\s+|(?:so\s+với|hơn)\s+(?:vật\s+liệu\s+|tấm\s+)?)"
                r"(?:[\w/-]+\s+){0,2}$")


def _short_name(x):
    return x["name"].split(" (")[0]


def _tie_group(r):
    """Ranked results tied with the lightest (material_compare.mark_ties): empty when no other material is within 3 %."""
    return [x for x in r.get("ranked") or [] if x.get("tie_note")]


def _material_names_in(sent, ranked):
    """Ranked materials named in a sentence (lower case); a name that is part of a longer named one is dropped."""
    hits = []
    for x in ranked:
        nm = _short_name(x).lower()
        for m in re.finditer(r"(?<![\w/\-])" + re.escape(nm) + r"(?![\w/\-])", sent):
            hits.append((m.start(), m.end(), x))
    return [x for s, e, x in hits if not any(s2 <= s and e <= e2 and (s2, e2) != (s, e) for s2, e2, _ in hits)]


def _mask_names(text, r):
    """Digits inside material names ("IM7/8552", "T700GC-12K/TC1225") are names, not values."""
    names = sorted({n for x in r["ranked"] + r["not_ranked"] for n in (_short_name(x), x["material"])}
                   | {n for n, _ in r["excluded"]} | {n.split(" (")[0] for n, _ in r["excluded"]}, key=len,
                   reverse=True)
    for n in names:
        text = re.sub(r"(?<![\w/])" + re.escape(n) + r"(?![\w/])", lambda m: re.sub(r"\d", "#", m.group()), text,
                      flags=re.IGNORECASE)
    return text


END_RE = r"\bends?\b|\bextremes?\b|hai\s+đầu|một\s+đầu|đầu\s+kia|đầu\s+còn\s+lại|đầu\s+của\s+tập"


def _mask_design_refs(text):
    """'design 3' -> 'design #': the row number of a design is not a value (it is checked by pareto_issues)."""
    return re.sub(DESIGN_REF_RE, lambda m: m.group(0)[:m.start(1) - m.start(0)] + "#", text, flags=re.IGNORECASE)


def pareto_issues(text, r):
    """Pareto set: 'design k' must be a row of the table; a sentence that names ONE design gives that design's values;
    a sentence that names one design and calls it the knee names the knee row."""
    issues = []
    rows = r["rows"]
    general = table_pareto(dict(r, rows=[]))
    t = llm._normalize(text)
    for sm in re.finditer(r"(?:[^.!?;\n]|\.(?=\d))+", t):
        sent = sm.group()
        refs = [int(m.group(1)) for m in re.finditer(DESIGN_REF_RE, sent, flags=re.IGNORECASE)]
        for k in refs:
            if not 1 <= k <= len(rows):
                issues.append(f"the table has no design {k} (designs 1 to {len(rows)})")
        ks = sorted({k for k in refs if 1 <= k <= len(rows)})
        if re.search(END_RE, sent.lower()) and any(k not in (1, len(rows)) for k in ks):
            issues.append(f"the ends of the set are design 1 and design {len(rows)}, but the sentence calls design "
                          f"{next(k for k in ks if k not in (1, len(rows)))} an end")
        if len(ks) != 1:
            continue
        k = ks[0]
        row = rows[k - 1]
        low = sent.lower()
        m = re.search(KNEE_RE, low)
        if m and not row["knee"] and not llm._negated(low, m.start()) and not re.search(NO_KNEE_RE, low):
            knee = next((j for j, x in enumerate(rows, 1) if x["knee"]), None)
            issues.append(f"the sentence calls design {k} the knee, but " + (f"the knee is design {knee}" if knee
                                                                             else "the set has no knee"))
        own = general + [(float(v), PAIR_KIND[o], f"the {PAIR_TEXT[o][0]} of design {k}")
                         for o, v in zip(r["pair"], row["values"])] + \
            [(float(row["rs"]), "safety_factor", f"the strength reserve factor of design {k}"),
             (float(row["n"]), "ply", f"the number of plies of design {k}")] + \
            ([(float(row["lambda_16x16"]), "buckling", f"the 16x16 buckling load factor of design {k}")]
             if np.isfinite(row["lambda_16x16"]) else [])
        allv = table_pareto(r)
        masked = _mask_design_refs(sent)
        masked = re.sub(r"\[[^\]]*\](?:_?\d*s?)?", "[sequence]", masked)
        for mm in llm._NUM_RE.finditer(masked):
            tok = mm.group()
            try:
                v = float(tok.replace(",", "."))
            except ValueError:
                continue
            if v in (0, 1, 100):
                continue
            if not llm._candidates(v, tok, own) and llm._candidates(v, tok, allv):
                issues.append(f"'{tok}' is not a value of design {k}, the design named in its sentence (it belongs to "
                              "another design)")
    return issues


def compare_issues(text, r):
    """Material comparison: the numbers of a sentence that names ONE material must be that material's; a sentence
    that calls a material the lightest (rank 1) must name the material ranked first. When other materials are less
    than 3 % above the lightest (tied within data uncertainty), a sentence that names a material and calls it the
    lightest must say in the same sentence that they are tied; a sentence that calls materials tied must name at least
    one tied material."""
    issues = []
    rk = r["ranked"][:10]
    if not rk:
        return issues
    tie = _tie_group(r)
    tie_ids = {id(x) for x in tie}
    general = table_compare(dict(r, ranked=[]))
    t = llm._normalize(text).lower()
    for sm in re.finditer(r"(?:[^.!?;\n]|\.(?=\d))+", t):
        sent = sm.group()
        names = _material_names_in(sent, rk)
        if len(names) == 1:
            x = names[0]
            own = [(float(v), k, lab) for v, k, lab in _material_rows(x)] + general
            masked = _mask_names(sent, r)
            for m in llm._NUM_RE.finditer(masked):
                tok = m.group()
                try:
                    v = float(tok.replace(",", "."))
                except ValueError:
                    continue
                if v in (0, 1, 100):
                    continue
                if not llm._candidates(v, tok, own) and llm._candidates(v, tok, table_compare(r)):
                    issues.append(f"'{tok}' is not a value of {_short_name(x)}, the material named in its sentence "
                                  "(it belongs to another material)")
        ordm = re.search(ORDINAL_RE, sent)
        m = re.search(RANK1_RE, sent)
        if m and ordm and ordm.start() <= m.start() <= ordm.end():
            m = None                         # "second lightest" is not a claim of the first place
        if m and re.search(RANK1_REF_RE, sent[:m.start()]):
            m = None                         # "3 % above the lightest": the lightest is the reference
        cue = re.search(TIE_CUE_RE, sent)
        if cue and (llm._negated(sent, cue.start()) or re.search(r"\b(?:no|none|neither)\b[^,;]*$",
                                                                  sent[:cue.start()])):
            cue = None
        if m and names and tie and not cue and not llm._negated(sent, m.start()):
            issues.append(f"the sentence calls {', '.join(_short_name(x) for x in names)} '{m.group()}', but "
                          f"{len(tie)} materials ({', '.join(_short_name(x) for x in tie)}) have a mass per unit area "
                          "less than 3 % above the lightest (tied within data uncertainty: nominal CPT, source "
                          "density): no single material is the lightest; say in the same sentence that they are tied")
        if m and len(names) == 1 and not llm._negated(sent, m.start()) and names[0] is not rk[0] \
                and id(names[0]) not in tie_ids:
            issues.append(f"the sentence calls {_short_name(names[0])} '{m.group()}', but the lightest material is "
                          f"{_short_name(rk[0])}")
        if cue and names and not any(id(x) in tie_ids for x in names):
            issues.append(f"the sentence calls {', '.join(_short_name(x) for x in names)} tied ('{cue.group()}'), but "
                          + (f"only {', '.join(_short_name(x) for x in tie)} are less than 3 % above the lightest" if tie
                             else "no other material is less than 3 % above the lightest"))
        if ordm and len(names) == 1:
            k = ORDINAL.get(next(g for g in ordm.groups() if g))
            if k and names[0]["rank"] != k:
                issues.append(f"the sentence gives {_short_name(names[0])} the rank {k} ('{ordm.group()}'), but its "
                              f"rank is {names[0]['rank']}")
        if len(names) == 1:
            for lab, rx in LABEL_WORDS.items():
                lm = re.search(rx, sent)
                if lm and lab not in names[0]["labels"] and not llm._negated(sent, lm.start()) and not re.search(
                        r"\b(?:no|without|none)\b[^,;]*$|không\s+(?:có\s+)?[^,;]*$", sent[:lm.start()]):
                    issues.append(f"the sentence gives {_short_name(names[0])} the label '{lm.group()}', but its "
                                  "labels are " + (", ".join(names[0]["labels"]) or "none"))
    return issues


def explanation_issues(text, r):
    """Every number is one of the data and is named as what it is (new quantity names included: bending stiffness
    D11 / D22 / D66, mass per unit area, density, cured ply thickness, rank, number of materials or designs); the
    verdicts agree with the result; comparisons of two numbers are true; Pareto: no recommendation, the knee only if
    there is one; material comparison: the numbers belong to the material named, the lightest is the first."""
    text = re.sub(r"NCP[-‑–]RP[-‑–][\w‑–-]+(?:\s+Rev\s+[\w-]+)?|CAM[-‑–]RP[-‑–][\w‑–-]+", "report", text)
    text = re.sub(r"\bp\.\s*\d+|\(\d{4}\)", "", text)
    text = re.sub(r"(?<![\w.])(\d+)\s*[x×]\s*(\d+)(?![\w.])",
                  lambda m: "N-term" if m.group(1) == m.group(2) else m.group(0), text)
    masked = _mask_names(text, r) if r["mode"] == "material_compare" else \
        _mask_design_refs(text) if r["mode"] == "pareto" else text
    issues = llm.check_meaning(masked, None, None, None, table=value_table(r), vocab=vocab(), report_unknown=True,
                               noun_after=True)
    t = llm._normalize(text).lower()
    feasible = r["feasible"] if r["mode"] in ("min_compliance", "max_bending") else None
    if feasible is True and re.search(design._NOT_FEASIBLE_RE, t):
        issues.append(f"the design meets the safety factor, but the text says "
                      f"'{re.search(design._NOT_FEASIBLE_RE, t).group()}'")
    if feasible is False:
        for m in re.finditer(design._FEASIBLE_RE, t):
            if not re.search(r"\b(?:not|neither|nor|none|no|never|fails?|không|chưa)\b",
                             t[max(0, m.start() - 40):m.start()]):
                issues.append(f"the design does NOT meet the safety factor, but the text says '{m.group()}'")
                break
    if r["mode"] == "material_compare":
        proven = bool(r["ranked"]) and r["ranked"][0]["status"] == "proven_optimal"
        status = r["ranked"][0]["status"] if r["ranked"] else "no design"
    else:
        proven = r["status4"] in ("proven_optimal", "infeasible")
        status = r["status4"]
    for m in re.finditer(design._PROVEN_RE, t):
        if proven:
            break
        before = t[max(0, m.start() - 14):m.start()]
        if llm._negated(t, m.start()) or re.search(r"\b(?:not|chưa)\s+(?:been\s+|được\s+)?$", before):
            continue
        issues.append(f"the result is not proven ({status}), but the text says '{m.group()}'")
        break
    if r["mode"] == "pareto":
        m = re.search(RECOMMEND_RE, t)
        if m and not llm._negated(t, m.start()):
            issues.append(f"the program does not choose a design from the Pareto set, but the text says '{m.group()}'")
        for m in re.finditer(KNEE_RE, t):
            sent = t[t.rfind(".", 0, m.start()) + 1:]
            sent = sent[:sent.find(".") if "." in sent else None]
            if r["knee"] is None and not llm._negated(t, m.start()) and not re.search(NO_KNEE_RE, sent):
                issues.append(f"the Pareto set has no knee, but the text says '{m.group()}'")
                break
        issues += pareto_issues(text, r)
    if r["mode"] == "material_compare":
        issues += compare_issues(text, r)
    issues += comparison_issues(masked, threshold=r["spec"]["safety_factor"])
    return issues


def prebuilt_fixed(r, lang="en"):
    c = r["counts"]
    sf = r["spec"]["safety_factor"]
    qi = r["qi_same_n"]
    src = design.N_SOURCE_TEXT[r["n_source"]["source"]]
    unit = r["value_unit"].replace("N m", "N·m")
    if lang == "vi":
        out = [f"Thứ tự xếp lớp {r['notation']} có {r['n_plies']} lớp: {c['0']} lớp 0°, {c['+45']} lớp +45°, "
               f"{c['-45']} lớp -45° và {c['90']} lớp 90°; số lớp được cố định theo {src[1]}; trạng thái: "
               f"{status_text(r, 'vi')}."]
        if r["mode"] == "min_compliance":
            out.append(f"Độ mềm trong mặt phẳng (đại lượng được cực tiểu) là {_sig(r['compliance'])} N/m; "
                       + ORDER_NOTE_VI.format(d=r["main_direction"]) + ".")
        else:
            out.append(f"{DIRECTION_TEXT[r['direction']][1].capitalize()} {r['direction']} (đại lượng được cực đại) "
                       f"là {_sig(r['value'])} N·m.")
        if r["can_buckle"]:
            out.append(f"Hệ số tải tới hạn mất ổn định là {r['lambda_16x16']:.4g}.")
        out.append(f"Hệ số dự trữ bền là {r['strength_margin']:.4g} (yêu cầu hệ số an toàn {sf:g}), "
                   + ("thiết kế đạt yêu cầu." if r["feasible"] else "thiết kế KHÔNG đạt yêu cầu."))
        if qi and r["vs_qi_pct"] is not None:
            w = {"lower": "thấp", "higher": "cao"}[_qi_sentence(r)]
            name = "độ mềm" if r["mode"] == "min_compliance" else DIRECTION_TEXT[r["direction"]][1]
            out.append(f"Tấm tựa đẳng hướng {qi['notation']} cùng số lớp có {name} {_sig(r['qi_value'])} {unit}; "
                       f"thiết kế này {w} hơn {abs(r['vs_qi_pct']):.1f} %.")
        note = ("(bản dựng sẵn bằng Python từ kết quả tính, đúng do cách tạo, vì lời giải thích của LLM không qua "
                "được bước kiểm tra)")
    else:
        out = [f"The stacking sequence {r['notation']} has {r['n_plies']} plies: {c['0']} plies at 0°, "
               f"{c['+45']} plies at +45°, {c['-45']} plies at -45° and {c['90']} plies at 90°; the number of plies "
               f"is fixed by {src[0]}; status: {status_text(r)}."]
        if r["mode"] == "min_compliance":
            out.append(f"The in-plane compliance, the quantity that is minimised, is {_sig(r['compliance'])} N/m; "
                       + ORDER_NOTE.format(d=r["main_direction"]) + ".")
        else:
            out.append(f"The {DIRECTION_TEXT[r['direction']][0]} {r['direction']}, the quantity that is maximised, is "
                       f"{_sig(r['value'])} N·m.")
        if r["can_buckle"]:
            out.append(f"The buckling load factor is {r['lambda_16x16']:.4g}.")
        out.append(f"The strength reserve factor is {r['strength_margin']:.4g} for a required safety factor of "
                   f"{sf:g}, so the design " + ("meets the safety factor." if r["feasible"] else
                                                "does NOT meet the safety factor."))
        if qi and r["vs_qi_pct"] is not None:
            art = "an" if r["value_name"][0] in "aeiou" else "a"
            out.append(f"The quasi-isotropic laminate {qi['notation']} with the same number of plies has {art} "
                       f"{r['value_name']} of {_sig(r['qi_value'])} {unit}; the {r['value_name']} of this design is "
                       f"{abs(r['vs_qi_pct']):.1f} % {_qi_sentence(r)}.")
        note = ("(pre-built explanation written by Python from the results (correct by construction): the LLM text "
                "did not pass the checks)")
    return " ".join(out), note


def _pv(o, v, vi=False):
    """'buckling load factor 2.7716', 'bending stiffness D11 33.73 N·m', '12 plies'."""
    u = PAIR_UNIT[o].replace("N m", "N·m")
    if o == "plies":
        return f"{v:.0f} " + ("lớp" if vi else "plies")
    return PAIR_TEXT[o][1 if vi else 0] + " " + _fmt(o, v) + (f" {u}" if u else "")


def prebuilt_pareto(r, lang="en"):
    a, b = r["pair"]
    vi = lang == "vi"
    n = len(r["points"])
    e = r["enumeration"]
    out = []
    if not r["rows"]:
        out.append("Không có phương án nào thỏa các ràng buộc." if vi else "No design meets the constraints.")
    else:
        lo, hi = r["rows"][0], r["rows"][-1]
        if vi:
            out.append(f"Tập Pareto giữa {PAIR_TEXT[a][1]} và {PAIR_TEXT[b][1]} có {n} phương án: cải thiện một mục "
                       "tiêu thì mục tiêu kia kém đi.")
            out.append(f"Một đầu của tập là {lo['notation']} ({_pv(a, lo['values'][0], vi)}, "
                       f"{_pv(b, lo['values'][1], vi)}); đầu kia là {hi['notation']} ({_pv(a, hi['values'][0], vi)}, "
                       f"{_pv(b, hi['values'][1], vi)}).")
        else:
            out.append(f"The Pareto set of the {PAIR_TEXT[a][0]} and the {PAIR_TEXT[b][0]} has {n} designs: improving "
                       "one objective makes the other worse.")
            out.append(f"One end of the set is {lo['notation']} ({_pv(a, lo['values'][0])}, "
                       f"{_pv(b, lo['values'][1])}); the other end is {hi['notation']} ({_pv(a, hi['values'][0])}, "
                       f"{_pv(b, hi['values'][1])}).")
        if r["knee"] is not None:
            k = r["points"][r["knee"]]
            out.append(f"Điểm gối (knee) của tập là {k['notation']}; chương trình chỉ gọi tên, không chọn thay người "
                       "thiết kế." if vi else f"The knee of the set is {k['notation']}; the program names it, it does "
                                              "not choose a design for you.")
        else:
            out.append("Tập không có điểm gối rõ ràng." if vi else "The set has no clear knee.")
    if e:
        out.append(f"Kiểm tra bằng liệt kê mọi phương án hợp lệ: tập chính xác có {e['n_exact']} phương án, NSGA-II "
                   f"tìm được {e['n_matched']}, bỏ sót {e['n_missing']}; trạng thái: {status_text(r, 'vi')}." if vi else
                   f"Check by enumeration of every valid design: the exact set has {e['n_exact']} designs, NSGA-II "
                   f"found {e['n_matched']} and missed {e['n_missing']}; status: {status_text(r)}.")
    else:
        out.append(f"Không liệt kê được (hơn 16 lớp); trạng thái: {status_text(r, 'vi')}." if vi else
                   f"No enumeration (more than 16 plies); status: {status_text(r)}.")
    note = ("(bản dựng sẵn bằng Python từ kết quả tính, đúng do cách tạo, vì lời giải thích của LLM không qua được bước "
            "kiểm tra)" if vi else "(pre-built explanation written by Python from the results (correct by "
                                   "construction): the LLM text did not pass the checks)")
    return " ".join(out), note


def prebuilt_compare(r, lang="en"):
    vi = lang == "vi"
    rk = r["ranked"]
    nin, nex = r["compare"]["n_included"], len(r["excluded"])
    out = [f"Đã so sánh {nin} vật liệu có đủ tính chất lớp, khối lượng riêng và chiều dày lớp sau đóng rắn; {nex} "
           "vật liệu bị loại vì thiếu số liệu." if vi else
           f"{nin} materials with all ply properties, a density and a cured ply thickness were compared; {nex} "
           "materials were excluded for missing data."]
    tie = _tie_group(r)
    if tie:
        out += _prebuilt_tie(r, tie, vi)
        for y in rk[len(tie):3]:
            out.append(f"Hạng {y['rank']}: {_short_name(y)} với {y['mass_kg_m2']:.4g} kg/m²." if vi else
                       f"Rank {y['rank']}: {_short_name(y)} with {y['mass_kg_m2']:.4g} kg/m².")
    elif rk:
        x = rk[0]
        nm = _short_name(x)
        out.append(f"Vật liệu cho tấm nhẹ nhất là {nm}: {x['n']} lớp, CPT {x['cpt_mm']:g} mm, khối lượng riêng "
                   f"{x['rho_gcm3']:g} g/cm³, khối lượng {x['mass_kg_m2']:.4g} kg/m², trạng thái {x['status']}."
                   if vi else f"The lightest laminate is made of {nm}: {x['n']} plies, CPT {x['cpt_mm']:g} mm, density "
                              f"{x['rho_gcm3']:g} g/cm³, mass per unit area {x['mass_kg_m2']:.4g} kg/m², status "
                              f"{x['status']}.")
        for y in rk[1:3]:
            out.append(f"Hạng {y['rank']}: {_short_name(y)} với {y['mass_kg_m2']:.4g} kg/m²." if vi else
                       f"Rank {y['rank']}: {_short_name(y)} with {y['mass_kg_m2']:.4g} kg/m².")
        if x["labels"]:
            out.append(("Nhãn của vật liệu hạng 1: " if vi else "Label of the first material: ")
                       + ", ".join(x["labels"]) + ".")
    else:
        out.append("Không vật liệu nào cho phương án đạt hệ số an toàn." if vi else
                   "No material gives a design that meets the safety factor.")
    note = ("(bản dựng sẵn bằng Python từ kết quả tính, đúng do cách tạo, vì lời giải thích của LLM không qua được bước "
            "kiểm tra)" if vi else "(pre-built explanation written by Python from the results (correct by "
                                   "construction): the LLM text did not pass the checks)")
    return " ".join(out), note


def _prebuilt_tie(r, tie, vi):
    """Sentences of the pre-built explanation when materials are tied with the lightest (at most 5 named one by one)."""
    out = [f"{len(tie)} vật liệu có khối lượng trên một mét vuông chênh dưới 3 % so với vật liệu nhẹ nhất, nên được xem "
           "là ngang nhau trong phạm vi bất định của số liệu (CPT danh nghĩa, khối lượng riêng theo nguồn): không có "
           "một vật liệu nhẹ nhất duy nhất." if vi else
           f"{len(tie)} materials have a mass per unit area less than 3 % above the lightest one, so they are tied "
           "within data uncertainty (nominal CPT, source density): no single material is the lightest."]
    for x in tie[:5]:
        above = x["rank"] > 1
        if vi:
            out.append(f"{_short_name(x)} (hạng {x['rank']}, ngang nhau): {x['n']} lớp, CPT {x['cpt_mm']:g} mm, khối "
                       f"lượng riêng {x['rho_gcm3']:g} g/cm³, khối lượng {x['mass_kg_m2']:.4g} kg/m²"
                       + (f", cao hơn mức nhẹ nhất {x['above_lightest_pct']:.1f} %" if above else "")
                       + f", trạng thái {x['status']}" + (f", nhãn: {', '.join(x['labels'])}" if x["labels"] else "")
                       + ".")
        else:
            out.append(f"{_short_name(x)} (rank {x['rank']}, tied): {x['n']} plies, CPT {x['cpt_mm']:g} mm, density "
                       f"{x['rho_gcm3']:g} g/cm³, mass per unit area {x['mass_kg_m2']:.4g} kg/m²"
                       + (f", {x['above_lightest_pct']:.1f} % above the lightest" if above else "")
                       + f", status {x['status']}" + (f", label: {', '.join(x['labels'])}" if x["labels"] else "")
                       + ".")
    if len(tie) > 5:
        out.append("Các vật liệu ngang nhau còn lại có trong bảng." if vi else "The other tied materials are in the table.")
    return out


def prebuilt_explanation(r, lang="en"):
    return {"min_compliance": prebuilt_fixed, "max_bending": prebuilt_fixed, "pareto": prebuilt_pareto,
            "material_compare": prebuilt_compare}[r["mode"]](r, lang)


EXPLAIN_HEAD = """You explain the result of a composite laminate design to an engineer, in {language}.
{what} Use ONLY the data below. Give every number exactly as written, together with its name. Do not compute new
numbers, do not convert units{extra_rule}.

DATA (name = value unit - meaning):
{data}

"""
EXPLAIN_TASK = {
    "min_compliance": ("The design is the laminate with the highest IN-PLANE stiffness (smallest in-plane compliance) "
                       "for a fixed number of plies.", ", do not add advice about other laminates",
                       "Write 4 to 7 sentences: the stacking sequence and its number of plies (with the plies of each "
                       "angle) and how the number of plies was fixed, the result status, the in-plane compliance, why "
                       "the order of the plies does not change it and how the order was chosen, the strength reserve "
                       "factor (and the buckling load factor if given) and whether the design meets the safety "
                       "factor, and the comparison with the quasi-isotropic laminate with the same number of plies."),
    "max_bending": ("The design is the laminate with the highest bending stiffness in the direction asked, for a fixed "
                    "number of plies.", ", do not add advice about other laminates",
                    "Write 4 to 7 sentences: the stacking sequence and its number of plies (with the plies of each "
                    "angle) and how the number of plies was fixed, the result status, the bending stiffness that is "
                    "maximised and its value, the strength reserve factor (and the buckling load factor if given) and "
                    "whether the design meets the safety factor, and the comparison with the quasi-isotropic laminate "
                    "with the same number of plies."),
    "pareto": ("The result is a SET of designs (a Pareto set): improving one objective makes the other worse.",
               ", do not recommend, prefer or choose a design: the engineer chooses",
               "Write 3 to 6 sentences: the two objectives, how many Pareto designs were found, the two ends of the "
               "set with their values, the knee design if there is one (call it the knee, not the best), whether the "
               "set was checked by enumeration and the result, and the status."),
    "material_compare": ("The result compares materials by the mass per unit area of their lightest laminate.",
                         ", give each number together with the material it belongs to",
                         "Write 4 to 6 sentences: how many materials were compared and how many were excluded for "
                         "missing data, the lightest material with its number of plies, cured ply thickness, density "
                         "and mass per unit area, the next two materials with their mass per unit area, and the status "
                         "of the first one with its label if it has one."),
}


def explain_prompt(r, lang):
    lines = []
    for name, v, unit, meaning in design_data(r):
        lines.append(f"- {name} = {v}{(' ' + unit) if unit else ''}" + (f" - {meaning}" if meaning else ""))
    what, rule, task = EXPLAIN_TASK[r["mode"]]
    if r["mode"] == "material_compare" and _tie_group(r):
        task += (" Several materials are tied within data uncertainty (the 'tie' line of the data): name them together "
                 "as tied, and do not call any one of them the lightest.")
    return (EXPLAIN_HEAD.format(language="Vietnamese" if lang == "vi" else "English", what=what, extra_rule=rule,
                                data="\n".join(lines))
            + task + ' Write natural sentences (do not copy the data lines as "name = value") and answer only with the '
                     "explanation, without an introduction.\n")


def explain(r, backend=None, lang="en"):
    """LLM explanation + guardrail; one retry with the list of problems; else the pre-built explanation."""
    prompt = explain_prompt(r, lang)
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


def main(user_text, info, backend=None, lang="en", explain_it=True, check_matlab=True):
    t_all = time.time()
    print("\n[1/4] LLM reads the design request ...")
    t = time.time()
    spec = parse(user_text, info, backend=backend)
    print(f"  ({llm.LAST_BACKEND}, {time.time() - t:.1f} s)")
    src = "data v2, each material" if spec.mode == "material_compare" else design.material_of(spec).source
    print_spec(spec, src)
    print("\n[2/4] Optimiser ...")
    print("\n[3/4] Checks: MATLAB strength, polynomial Ritz buckling ...")
    r = solve(spec, check_matlab=check_matlab)
    print(f"  ({r['time_s']:.1f} s, of which search {r['search_time_s']:.1f} s)")
    print_result(r)
    answer, inf = None, {}
    if explain_it:
        print("\n[4/4] LLM explains the result ...")
        t = time.time()
        try:
            answer, inf = explain(r, backend=backend, lang=lang)
            print(f"  ({llm.LAST_BACKEND}, {time.time() - t:.1f} s)")
        except Exception as e:
            print(f"  explanation not available: {type(e).__name__}: {str(e)[:200]}")
    print(f"\nTotal time: {time.time() - t_all:.1f} s")
    return {"spec": spec, "result": r, "answer": answer, "explanation": inf, "mode": spec.mode}


def print_explanation(out):
    if not out.get("answer"):
        return
    info = out.get("explanation") or {}
    if info.get("source") == "prebuilt":
        print("\n===== EXPLANATION (pre-built by Python from the results: correct by construction) =====")
        print(out["answer"].strip())
        print(f"  {info['note']}")
    else:
        print("\n===== EXPLANATION (LLM) =====")
        print(out["answer"].strip())
        print("\n[guardrail] every number in the explanation is one of the result data and is named as what it is"
              + (" (after one retry)" if info.get("source") == "llm-retry" else ""))
    if out["result"]["mode"] in ("min_compliance", "max_bending"):
        design.print_material_data(out)
