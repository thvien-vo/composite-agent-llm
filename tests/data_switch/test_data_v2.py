r"""
test_data_v2.py - tests of the switch of the Agent to data v2 (data/materials_v2.csv, 48 laminae), no LLM call and
no MATLAB (the CLT of the optimization module gives the same numbers as clt_engine.m). The search of the RAG uses
nomic-embed-text on Ollama and python/rag_index_v2.json (built on first use), like tests/rag_no_guess/test_guarantee.py.

Covered: lookup of the new rows (ids 101-123) through Analysis (llm.build_problem -> materials.ply_properties -> CLT)
and through the RAG; the "typical datasheet value" label with its source; a value missing from the database is
refused with the list of missing properties and the hint to give them (never filled by the Random Forest or another
value); values given in the request; the definition of S used (S_5pct -> S_pm45_max -> S_vnotch_max -> S_unknown) and
its guardrail words; discontinued materials; E2c (transverse compression modulus) never used as E2; the database CPT
printed for information only (default ply thickness of Design unchanged); Design and Plate refusals; the switch back
with COMPOSITE_DATA=v1.

Run (data v2 is the default):  venv\Scripts\python.exe tests\data_switch\test_data_v2.py
"""
import json
import math
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
PY = os.path.join(ROOT, "python")
sys.path.insert(0, PY)
os.environ.setdefault("LLM_BACKEND", "ollama")

import pandas as pd  # noqa: E402

import dataset  # noqa: E402

if not dataset.V2:   # run_checks.py with COMPOSITE_DATA=v1: nothing to test here
    print("COMPOSITE_DATA=v1: this suite tests data v2 -> skipped")
    sys.exit(0)

import design  # noqa: E402
import llm  # noqa: E402
import materials  # noqa: E402
import plate  # noqa: E402
import rag  # noqa: E402
from materials import DATA, MissingPropertyError  # noqa: E402
from optimization.clt import analyze  # noqa: E402

RESULTS = []
TABLE = dataset.table()
BY_ID = TABLE.set_index("id")
TARGETS = materials.TARGETS          # csv column -> (key, scale to SI)
E2C_AS4_LMPAEK = 9.694               # E2c of AS4/LMPAEK in the long file (GPa): must never be used or shown as E2


def case(name):
    def deco(f):
        def run():
            try:
                msg = f()
                ok = True
            except AssertionError as e:
                ok, msg = False, f"assertion: {e}"
            except Exception as e:                      # noqa: BLE001
                ok, msg = False, f"{type(e).__name__}: {str(e)[:300]}"
            RESULTS.append((name, ok, msg or ""))
            print(f"{'PASS' if ok else 'FAIL'} {name}" + (f" - {msg}" if msg else ""), flush=True)
        run.__name__ = f.__name__
        CASES.append(run)
        return run
    return deco


CASES = []


def raw_for(name, layup="[0/45/-45/90]s", t_mm=0.15, loads=(("Nx", 100, "N/mm"),)):
    return {"fibre_words": "", "material_name": name, "material": "CFRP", "layup": layup,
            "ply_thickness": {"value": t_mm, "unit": "mm"}, "total_thickness": {"value": 0, "unit": "mm"},
            "ply_thickness_list": [], "loads": [{"name": k, "value": v, "unit": u} for k, v, u in loads]}


def analysis(name, extra=""):
    """Analysis path without the LLM: request text -> build_problem -> ply_properties -> CLT (Python)."""
    text = f"{name} laminate [0/45/-45/90]s, 0.15 mm plies, Nx = 100 N/mm.{(' ' + extra) if extra else ''}"
    problem, warns = llm.build_problem(raw_for(name), text)
    props, source, notes = materials.ply_properties(problem, text=text)
    angles = [p.angle for p in problem.plies]
    L = problem.loads.model_dump()
    r = analyze(angles, problem.plies[0].thickness, type("M", (), props), L["Nx"], L["Ny"], L["Nxy"], L["Mx"],
                L["My"], L["Mxy"])
    return problem, props, source, notes, r


def table_props(r):
    return {key: float(f"{float(r[col]) * scale:.6g}") for col, (key, scale) in TARGETS.items() if not pd.isna(r[col])}


def needed_missing(r, i):
    """Keys of the 9 ply properties that row id i cannot give (empty cell; a value flagged as anomalous is used)."""
    out = []
    for col, (key, _) in TARGETS.items():
        if pd.isna(r[col]):
            out.append(key)
    return out


# ------------------------------------------------------------------ lookup of the new rows
@case("short names of rows 101-123 resolve to their own row (name lookup)")
def t_short_names():
    bad = []
    for i in range(101, 124):
        r = BY_ID.loc[i]
        got, _ = materials.resolve(r["short_name"], f"{r['short_name']} laminate [0/90]s")
        if got != r["material"]:
            bad.append((i, r["short_name"], got))
    assert not bad, bad
    return "23/23"


@case("every new row (101-123) through Analysis: table values used, or refused with exactly the missing properties")
def t_all_new_rows():
    used, refused = [], []
    for i in range(101, 124):
        r = BY_ID.loc[i]
        miss = needed_missing(r, i)
        try:
            problem, props, source, notes, res = analysis(r["short_name"])
        except MissingPropertyError as e:
            assert miss, f"{r['short_name']} refused but has every value: {e}"
            for k in miss:
                assert materials.LABELS[k] in str(e), f"{r['short_name']}: {k} not named in the refusal"
            refused.append(r["short_name"])
            continue
        assert not miss, f"{r['short_name']} computed although {miss} are missing"
        assert problem.material_name == r["material"], problem.material_name
        assert props == table_props(r), f"{r['short_name']}: {props} != table"
        assert math.isfinite(res["max_failure_index"]) and res["max_failure_index"] > 0
        used.append(r["short_name"])
    assert set(used) == {"T700G/2510", "T300/976", "IMS65/EP2190", "AS7/LMPAEK", "T700GC-12K/TC1225"}, used
    return f"computed {len(used)}: {', '.join(used)}; refused {len(refused)}"


@case("Analysis T300/976 (MIL-HDBK-17-2F row 113): measured source, S_pm45_max, no datasheet label")
def t_t300_976():
    problem, props, source, notes, res = analysis("T300/976")
    assert source.startswith("measured: ") and "MIL-HDBK-17-2F" in source, source
    assert not any(dataset.DATASHEET_LABEL in n for n in notes), notes
    s = [n for n in notes if "S used" in n]
    assert s and "S_pm45_max" in s[0] and "test method: pm45" in s[0], notes
    return f"max FI {res['max_failure_index']:.4g}"


@case("datasheet row T700G/2510: label 'typical datasheet value' with its source, computed normally")
def t_datasheet_label():
    problem, props, source, notes, res = analysis("T700G/2510")
    r = BY_ID.loc[101]
    assert source.startswith(dataset.DATASHEET_LABEL + ": ") and r["source"] in source, source
    lab = [n for n in notes if dataset.DATASHEET_LABEL in n]
    assert lab and r["source"] in lab[0] and lab[0].startswith(DATA), notes
    return lab[0][:110]


@case("S definition: T700G/2510 uses S_vnotch_max (no S_5pct, no S_pm45_max) and prints it with the test method")
def t_s_vnotch():
    r = BY_ID.loc[101]
    assert pd.isna(r["S_5pct_MPa"]) and pd.isna(r["S_pm45_max_MPa"]) and not pd.isna(r["S_vnotch_max_MPa"])
    _, props, _, notes, _ = analysis("T700G/2510")
    assert props["S"] == float(r["S_vnotch_max_MPa"]) * 1e6
    s = [n for n in notes if "S used" in n][0]
    assert "S_vnotch_max" in s and "V-notch" in s and "test method" in s, s
    return s[:120]


@case("S order S_5pct -> S_pm45_max -> S_vnotch_max -> S_unknown holds for all 48 rows")
def t_s_order():
    cols = [c for c, _, _ in dataset.S_ORDER]
    for _, r in TABLE.iterrows():
        first = next((c for c in cols if not pd.isna(r[c])), None)
        if first is None:
            assert pd.isna(r["S_MPa"]) and not r["S_used"], r["material"]
        else:
            assert r["S_MPa"] == r[first] and r["S_used"] == first.replace("_MPa", ""), r["material"]
    n = TABLE["S_used"].value_counts().to_dict()
    return ", ".join(f"{k or 'none'} {v}" for k, v in sorted(n.items()))


@case("S definition when several are given: the first of the order wins (rule of dataset.py on test rows)")
def t_s_5pct_wins():
    # data/materials_v2.csv has one S definition per row; the rule is checked on rows with two or more
    nan = float("nan")
    rows = [({"S_5pct_MPa": 90.0, "S_pm45_max_MPa": 120.0, "S_vnotch_max_MPa": nan, "S_unknown_MPa": 70.0},
             (90.0, "S_5pct")),
            ({"S_5pct_MPa": nan, "S_pm45_max_MPa": 120.0, "S_vnotch_max_MPa": 110.0, "S_unknown_MPa": nan},
             (120.0, "S_pm45_max")),
            ({"S_5pct_MPa": nan, "S_pm45_max_MPa": nan, "S_vnotch_max_MPa": 110.0, "S_unknown_MPa": 70.0},
             (110.0, "S_vnotch_max")),
            ({"S_5pct_MPa": nan, "S_pm45_max_MPa": nan, "S_vnotch_max_MPa": nan, "S_unknown_MPa": 70.0},
             (70.0, "S_unknown"))]
    for r, want in rows:
        assert dataset._select_s(pd.Series(r)) == want, (r, dataset._select_s(pd.Series(r)))
    v, name = dataset._select_s(pd.Series({c: nan for c, _, _ in dataset.S_ORDER}))
    assert math.isnan(v) and name == ""
    return "4 orders + none"


@case("missing properties: M46JB/2511 refused, lists E2, G12, nu12, Yt, Yc and invites the user to give them")
def t_missing_m46jb():
    try:
        analysis("M46JB/2511")
    except MissingPropertyError as e:
        m = str(e)
        for k in ("E2", "G12", "nu12", "Yt", "Yc"):
            assert materials.LABELS[k] in m, k
        assert "not filled by the Random Forest" in m and "Give them in the request" in m, m
        return m[:140]
    raise AssertionError("not refused")


@case("missing properties: AS4/LMPAEK refused for E2 and Yt; E2c is named as NOT used, its value never appears")
def t_missing_as4_lmpaek():
    try:
        analysis("AS4/LMPAEK")
    except MissingPropertyError as e:
        m = str(e)
        assert materials.LABELS["E2"] in m and materials.LABELS["Yt"] in m, m
        assert "E2c" in m and "not used as E2" in m, m
        assert str(E2C_AS4_LMPAEK) not in m, m
        return m[:140]
    raise AssertionError("not refused")


@case("E2c never used as E2: no row of the 48 gets E2 from E2c (rows with empty E2 are refused)")
def t_e2c_never():
    lt = dataset.long_table()
    long_ids = set(lt[lt["property"] == "E2c"]["material_id"])
    ids = sorted(int(i) for i in TABLE[TABLE["material_id"].isin(long_ids)]["id"])
    assert 121 in ids, ids
    for i in ids:
        r = BY_ID.loc[i]
        name = r["material"]
        e2c = float(lt[(lt["material_id"] == r["material_id"]) & (lt["property"] == "E2c")]["value"].iloc[0]) * 1e9
        try:
            props, _, _ = materials._ply_properties_v2(name, None, "", None)
        except MissingPropertyError:
            assert pd.isna(r["E2_GPa"]), name
            continue
        assert props["E2"] != e2c or float(r["E2_GPa"]) * 1e9 == e2c, name
    return f"rows with E2c: {ids}"


@case("values given in the request fill the missing properties only (AS4/LMPAEK with E2 = 9 GPa, Yt = 80 MPa)")
def t_given_values():
    problem, props, source, notes, res = analysis("AS4/LMPAEK", "E2 = 9 GPa, Yt = 80 MPa, E1 = 100 GPa")
    r = BY_ID.loc[121]
    assert props["E2"] == 9e9 and props["Yt"] == 80e6, props
    assert props["E1"] == float(r["E1_GPa"]) * 1e9, "a database value must not be replaced by the request"
    assert any("given in the request" in n for n in notes), notes
    return f"E2 {props['E2']:g}, Yt {props['Yt']:g}, E1 {props['E1']:g} (database)"


@case("a given value that cannot be used (nu12 = 0.7) is not taken: still refused, with the reason")
def t_given_invalid():
    try:
        analysis("M46JB/2511", "nu12 = 0.7")
    except MissingPropertyError as e:
        assert "nu12" in str(e) and "Not read from the request" in str(e), str(e)
        return str(e)[-120:]
    raise AssertionError("not refused")


@case("T650/5250-5 (S empty in v1 and v2): refused, never filled by the Random Forest")
def t_t650_no_rf():
    try:
        analysis("T650/5250-5")
    except MissingPropertyError as e:
        assert materials.LABELS["S"] in str(e) and "ML prediction" not in str(e)
        return str(e)[:120]
    raise AssertionError("not refused")


@case("T40-800/5215 (nu12 = 0.164 flagged as anomalous): the source value is used, with a warning")
def t_t40_flagged():
    problem, props, source, notes, res = analysis("T40-800/5215")
    assert props["nu12"] == 0.164, props
    w = [n for n in notes if "flagged as anomalous" in n]
    assert w and w[0].startswith(DATA) and "0.164" in w[0] and "Random Forest training" in w[0], notes
    assert "ML prediction" not in " ".join(notes)
    return w[0][len(DATA):][:120]


@case("discontinued material computed normally with a note (T650/5250-5 with S = 80 MPa given)")
def t_discontinued():
    problem, props, source, notes, res = analysis("T650/5250-5", "S = 80 MPa")
    assert props["S"] == 80e6
    d = [n for n in notes if "discontinued" in n]
    assert d and d[0].startswith(DATA), notes
    return d[0]


@case("only a fibre group named: the Random Forest is still used (Carbon/epoxy)")
def t_group_rf():
    text = "Carbon/epoxy laminate [0/90]s, 0.125 mm plies, Nx = 10 N/mm."
    problem, _ = llm.build_problem(raw_for("", "[0/90]s", 0.125, (("Nx", 10, "N/mm"),)), text)
    assert not problem.material_name
    props, source, notes = materials.ply_properties(problem, text=text)
    assert "ML prediction" in source, source
    return source


@case("database CPT printed for information only; Design keeps its default ply thickness 0.125 mm")
def t_cpt():
    notes = materials.material_notes(TABLE[TABLE["id"] == 101].iloc[0].to_dict())
    cpt = [n for n in notes if "database CPT" in n]
    assert cpt and "0.152 mm" in cpt[0] and "not used in the calculation" in cpt[0], notes
    text = "Design a T700G/2510 laminate for Nx = 200 kN/m."
    spec = design.build_spec(dict(raw_design(), material_name="T700G/2510", material="CFRP"), text)
    assert spec.row == BY_ID.loc[101, "material"] and spec.ply_thickness == design.DEFAULTS["ply_thickness"]
    return f"{cpt[0]}; design ply {spec.ply_thickness * 1e3:g} mm"


def raw_design():
    return {"fibre_words": "", "material_name": "", "material": "NONE", "loads": [], "safety_factor": 0,
            "ply_thickness": {"value": 0, "unit": "mm"}, "plate_a": {"value": 0, "unit": "m"},
            "plate_b": {"value": 0, "unit": "m"}, "ply_count": 0, "ply_count_min": 0, "ply_count_max": 0,
            "objective_words": "", "shear_direction": "", "angles": []}


@case("Design refuses M46JB/2511 before any search, with the missing list")
def t_design_refusal():
    text = "Design a M46JB/2511 laminate for Nx = 200 kN/m."
    try:
        design.build_spec(dict(raw_design(), material_name="M46JB/2511", material="CFRP"), text)
    except design.DesignRefusal as e:
        assert materials.LABELS["G12"] in str(e) and "Give them in the request" in str(e), str(e)
        return str(e)[:120]
    raise AssertionError("not refused")


@case("Design accepts the missing values given in the request (T650/5250-5, S = 80 MPa)")
def t_design_given():
    text = "Design a T650/5250-5 laminate for Nx = 200 kN/m, S = 80 MPa."
    spec = design.build_spec(dict(raw_design(), material_name="T650/5250-5", material="CFRP"), text)
    m = design.material_of(spec) if hasattr(design, "material_of") else None
    assert spec.given == {"S": 80e6}, spec.given
    if m is not None:
        assert m.S == 80e6, m.S
    return f"given {spec.given}"


@case("Plate mode refuses AS4/LMPAEK (E2 and Yt missing)")
def t_plate_refusal():
    text = "Thick AS4/LMPAEK plate [0/90]s, 1 mm plies, 300 mm x 300 mm, simply supported, uniform pressure 5 kPa"
    raw = {"fibre_words": "", "material_name": "AS4/LMPAEK", "material": "CFRP", "layup": "[0/90]s",
           "ply_thickness": {"value": 1, "unit": "mm"}, "total_thickness": {"value": 0, "unit": "mm"},
           "ply_thickness_list": [], "plate_a": {"value": 300, "unit": "mm"}, "plate_b": {"value": 300, "unit": "mm"},
           "pressure": {"value": 5, "unit": "kPa"}, "load_shape": "uniform", "edges": "simply supported",
           "G13": {"value": 0, "unit": "GPa"}, "G23": {"value": 0, "unit": "GPa"}}
    try:
        plate.build_spec(raw, text)
    except plate.PlateRefusal as e:
        assert materials.LABELS["E2"] in str(e), str(e)
        return str(e)[:120]
    raise AssertionError("not refused")


# ------------------------------------------------------------------ guardrail words of the explanation
def _explained(name, extra=""):
    problem, props, source, notes, r = analysis(name, extra)
    result = {"ABD": r["ABD"].tolist(), "ply_stress": r["ply_stress"].tolist(),
              "failure_index": [[float(x)] for x in r["failure_index"]],
              "max_failure_index": r["max_failure_index"], "critical_ply": float(r["critical_ply"])}
    return problem, result, props


@case("guardrail: the S definition (S_vnotch_max, V-notch, ASTM D5379) and 'typical datasheet value' pass")
def t_guardrail_ok():
    problem, result, mat = _explained("T700G/2510")
    d = llm.explanation_data(problem, result, mat)
    assert d["datasheet"] and any("definition used: S_vnotch_max" in x[3] for x in d["strengths"]), d["strengths"]
    base, _ = llm.prebuilt_explanation(problem, result, mat)
    text = (base + " The ply properties are typical datasheet values (manufacturer data sheet). The shear strength "
            "S used is S_vnotch_max, the maximum shear stress of the V-notch shear test (ASTM D5379).")
    issues = llm.explanation_issues(text, problem, result, mat)
    assert not issues, issues
    text2 = base + " S is the shear stress at 5 % shear strain (S_5pct definition, +-45 tension test)."
    assert not llm.explanation_issues(text2, problem, result, mat), llm.explanation_issues(text2, problem, result, mat)
    return "no issue"


@case("guardrail still catches a wrong number written next to the S definition")
def t_guardrail_catches():
    problem, result, mat = _explained("T700G/2510")
    base, _ = llm.prebuilt_explanation(problem, result, mat)
    text = base + " The shear strength S (S_vnotch_max, V-notch) is 999 MPa."
    issues = llm.explanation_issues(text, problem, result, mat)
    assert any("999" in i for i in issues), issues
    return issues[0][:100]


# ------------------------------------------------------------------ RAG
def hits_of(i):
    """Search hits as rag.search gives them, with row id i among them (the fact line needs the row in the hits)."""
    return [{"material": BY_ID.loc[i, "material"], "score": 1.0}]


@case("RAG name bonus: whole words of the fibre / resin / short name only; generic words and lone numbers do not count")
def t_name_boost_tokens():
    full = {r["short_name"] or r["material"]: r["material"] for _, r in TABLE.iterrows()}
    nb = rag.name_boost
    assert nb("What is the Young's modulus E1 of T3000/5208?", "T300/5208") == 0.25     # 5208 only, not t300
    assert nb("What is the Young's modulus E1 of T3000/5208?", "T300/BSL914C") == 0.0
    assert nb("What is E1 of T300/5208?", "T300/5208") == 1.0
    gsm = [m for m in TABLE["material"] if "gsm" in m.lower()]
    assert gsm and all(nb("What is the Young's modulus of a 200 gsm UD tape (NCAMP data report)?", m) == 0.0
                       for m in gsm + [full["IMS65/EP2190"], full["AS4/E7K8"]])
    assert nb("What is Xt of AS4/E7K8?", full["AS4/E7K8"]) == 1.0                         # short name = full match
    assert nb("What is Xt of AS4/E7K8?", full["AS4/938"]) == 0.25                         # as4 only
    assert nb("Toray 2511 / T800SC-24K UD 200 gsm (P211AS-200) E1?", full["T800SC/2511"]) == 1.0
    assert nb("T800SC E1?", full["M46JB/2511"]) == 0.0
    assert nb("E1 of IM7/8552?", "IM7/8551-7") == 0.25 and nb("E1 of T40-800/5215", "T40-800/5215") == 1.0
    return "ok"


@case("RAG exact name: short names point to their row; 'M46J/2511' (no B) and 'T700/2510' are not names")
def t_rag_exact():
    assert rag.exact_materials("What is Xt of AS4/E7K8?") == [BY_ID.loc[108, "material"]]
    assert rag.exact_materials("E1 of IMS65/EP2190?") == [BY_ID.loc[120, "material"]]
    assert rag.exact_materials("What is E1 of M46J/2511?") == []
    assert rag.exact_materials("Mô đun E1 của T700/2510 là bao nhiêu?") == []
    return "ok"


@case("RAG fact line T700G/2510 S: value, source and page, typical datasheet value, S definition")
def t_rag_fact_datasheet():
    q = "What is the in-plane shear strength S of T700G/2510?"
    f = rag.fact_line(q, hits_of(101))
    assert f and f[1] == float(BY_ID.loc[101, "S_vnotch_max_MPa"]), f
    pg = dataset.property_page(TABLE[TABLE["id"] == 101].iloc[0].to_dict(), "S_MPa")
    assert pg and re.search(r"\bpp?\.\s*" + pg + r"\b|page " + pg + r"\b", f[0]), (pg, f[0])
    assert dataset.DATASHEET_LABEL in f[0] and "S definition used: S_vnotch_max" in f[0], f[0]
    return f[0][-160:]


@case("RAG fact line AS4/LMPAEK E2: 'not reported', E2c value never shown")
def t_rag_fact_e2c():
    f = rag.fact_line("What is the transverse modulus E2 of AS4/LMPAEK?", hits_of(121))
    assert f and f[1] is None and "not reported" in f[0] and str(E2C_AS4_LMPAEK) not in f[0], f
    return f[0][:120]


@case("RAG labels: Python adds 'typical datasheet value' and the source when the LLM leaves them out")
def t_rag_labels():
    q = "What is the in-plane shear strength S of T700G/2510?"
    f = rag.fact_line(q, hits_of(101))
    m = f[3]
    bare = f"S of T700G/2510 is {f[1]:g} MPa."
    adds = rag.missing_labels(bare, f, [m])
    assert any(dataset.DATASHEET_LABEL in a and BY_ID.loc[101, "source"] in a for a in adds), adds
    assert any("S definition used" in a for a in adds), adds
    full = (f"S of T700G/2510 is {f[1]:g} MPa, a typical datasheet value (V-notch maximum, "
            f"source {BY_ID.loc[101, 'source']}, p. {dataset.property_page(TABLE[TABLE['id'] == 101].iloc[0].to_dict(), 'S_MPa')}).")
    assert rag.missing_labels(full, f, [m]) == [], rag.missing_labels(full, f, [m])
    return f"{len(adds)} labels added to the bare answer, none to the full one"


@case("RAG end to end with a wrong LLM (fake): T700G/2510 answer has the table value, the label and the page")
def t_rag_answer_new_row():
    q = "What is the in-plane shear strength S of T700G/2510?"
    rag.ask_llm = lambda prompt, backend=None, **kw: "S of T700G/2510 is 169.4 MPa."
    res = rag.answer(q, backend="ollama", show_context=False)
    v = float(BY_ID.loc[101, "S_vnotch_max_MPa"])
    a = res["answer"]
    assert res["source"] == "prebuilt" and f"{v:g} MPa" in a and "169.4" not in a, a
    assert dataset.DATASHEET_LABEL in a and "S_vnotch_max" in a, a
    return a[:160]


@case("RAG end to end: a name that is not in v2 (M46J/2511) gets no number, the closest names are listed")
def t_rag_answer_not_in_db():
    q = "What is the Young's modulus E1 of M46J/2511?"
    rag.ask_llm = lambda prompt, backend=None, **kw: "E1 of M46J/2511 is 216 GPa."
    res = rag.answer(q, backend="ollama", show_context=False)
    a = res["answer"]
    assert res["source"] == "prebuilt" and not re.search(r"\d+(?:\.\d+)?\s*GPa", a), a
    return a[:160]


@case("RAG ranking: datasheet rows carry the label in the Python ranking")
def t_rag_ranking():
    block, names = rag.ranking_block("Which material has the highest tensile strength?")
    lines = [ln for ln in block.splitlines() if ln[:2].rstrip(".").isdigit()]
    for ln, m in zip(lines, names):
        r = TABLE.set_index("material").loc[m].to_dict()
        assert (dataset.DATASHEET_LABEL in ln) == dataset.is_datasheet(r), ln
    return f"top: {', '.join(names[:3])}"


# ------------------------------------------------------------------ switch
@case("COMPOSITE_DATA=v1: 25 rows of the v1 CSV, index rag_index_v1.json, RF fill of T650/5250-5 as before")
def t_switch_v1():
    code = ("import json, dataset, materials, llm\n"
            "t = 'Cytec Cycom 5250-5 / T650 unitape [0/90]s, 0.14 mm plies, Nx = 10 N/mm.'\n"
            "raw = {'fibre_words': '', 'material_name': 'T650/5250-5', 'material': 'CFRP', 'layup': '[0/90]s',"
            " 'ply_thickness': {'value': 0.14, 'unit': 'mm'}, 'total_thickness': {'value': 0, 'unit': 'mm'},"
            " 'ply_thickness_list': [], 'loads': [{'name': 'Nx', 'value': 10, 'unit': 'N/mm'}]}\n"
            "p, _ = llm.build_problem(raw, t)\n"
            "props, src, w = materials.ply_properties(p)\n"
            "print(json.dumps({'name': dataset.NAME, 'rows': len(dataset.table()), 'csv': dataset.WIDE_CSV,"
            " 'index': dataset.INDEX_PATH, 'w': w}))\n")
    env = dict(os.environ, COMPOSITE_DATA="v1", PYTHONIOENCODING="utf-8")
    out = subprocess.run([sys.executable, "-c", code], cwd=PY, env=env, capture_output=True, text=True,
                         encoding="utf-8", timeout=300)
    assert out.returncode == 0, out.stderr[-400:]
    d = json.loads(out.stdout.strip().splitlines()[-1])
    assert d["name"] == "v1" and d["rows"] == 25 and d["csv"].endswith("composite_lamina_dataset_v4.csv"), d
    assert d["index"].endswith("rag_index_v1.json"), d
    assert any("ML prediction" in w and "S of T650/5250-5" in w for w in d["w"]), d["w"]
    bad = subprocess.run([sys.executable, "-c", "import dataset"], cwd=PY, capture_output=True, text=True,
                         env=dict(os.environ, COMPOSITE_DATA="v3"))
    assert bad.returncode != 0 and "COMPOSITE_DATA" in (bad.stderr + bad.stdout), bad.stderr[-200:]
    return f"{d['rows']} rows, {os.path.basename(d['index'])}, an invalid value stops"


def main():
    for f in CASES:
        f()
    bad = [n for n, ok, _ in RESULTS if not ok]
    print(f"\n{len(RESULTS) - len(bad)}/{len(RESULTS)} cases as expected")
    print("ALL PASS" if not bad else f"FAILED: {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
