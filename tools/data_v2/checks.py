"""checks.py - the six checks of the v2 lamina data.

  1. every value has a source, page and table                   (pandera, hard fail)
  2. the two extractors agree, or the page image settled it      (pandera, hard fail)
  3. units: fixed per property; SI value re-derived from the raw value with pint     (hard fail)
  4. soft physical bounds                                         (warnings; engineering judgement, not a source)
  5. nu21 = nu12*E2/E1 reciprocity; density / CPT / Vf consistency                    (warnings)
  6. comparison with the 25 base rows (differences reported, base rows never edited)
plus the user decisions of 2026-12-10 (hard): shear strength split by definition, no merged S column; the four
M46J values removed; AS4/938 E1 flagged; usable_for_training of the long file and train_excluded of the wide
file consistent with each other; test_method on every shear strength and S_5pct trainable only when pm45 (10);
no value from the six reports without Distribution Statement A, their base rows without CPT and with the reason
(11); cure_process on every value and row, Toray 2510 OOA (12); NCP-RP-2008-006 and NMS 451/6 out of the
source list too (13, 14), and no page of a removed source cited in the config or in the columns built from it.
User decision 16 (replaces 11-14 on distribution labels): every source names its distribution basis
(statement_A / general_public_sentence with its page for NCAMP documents; public_datasheet_no_statement for the data
sheets, which stay lookup-only), the SHA-256 of every source file matches sources.csv, the sources with status
'removed' or 'rejected' are neither listed nor read, the restored ones are listed and read, the nominal CPT of a
statistical analysis report equals the normalization CPT of the MPDR of the same data set, and the new MPDR
materials are primary-report means usable for training.

User decisions 17-22 (2026-12-10): a value renamed by decisions.csv (AS4/LMPAEK E2 -> E2c) is in the long file only,
not usable for training, and the wide E2 and Yt of that row are empty with the reason in the note; the wide status
column is active / discontinued, discontinued exactly for the rows of config/material_status.csv (base rows 21 and
22), each with its evidence, and a discontinued row stays usable for training; the matrix family of IMS65/EP2190 is
unknown unless a listed source names it; the v4 source text of base row 17 is unchanged (covered by the base-row
identity check); the shear test method of Toray 3900 stays unknown.

Writes deliverables/data_v2/checks_report.md and checks_warnings.csv. Exit code 1 on a hard failure.

  venv_data\\Scripts\\python.exe -I tools\\data_v2\\checks.py
"""
import hashlib
import numbers
import os
import re
import sys

import pandas as pd
import pandera.pandas as pa

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from schema import (CURE_PROCESSES, LONG_SCHEMA, SHEAR_PROPERTIES, SHEAR_TEST_METHODS, TARGET_UNIT,  # noqa: E402
                    convert, usable_for_training)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
LONG = os.path.join(ROOT, "data", "materials_v2_long.csv")
WIDE = os.path.join(ROOT, "data", "materials_v2.csv")
BASE_CSV = os.path.join(ROOT, "python", "composite_lamina_dataset_v4.csv")
INPUTS = os.path.join(HERE, "config", "consistency_inputs.csv")
DECISIONS = os.path.join(HERE, "config", "decisions.csv")
BASE_S = os.path.join(HERE, "config", "base_s_definition.csv")
CURE = os.path.join(HERE, "config", "cure_process.csv")
REMOVED_SOURCES = os.path.join(HERE, "config", "removed_sources.csv")
SOURCES = os.path.join(HERE, "config", "sources.csv")
MATERIAL_STATUS = os.path.join(HERE, "config", "material_status.csv")
MATERIALS = os.path.join(HERE, "config", "materials.csv")
OUT_DIR = os.path.join(ROOT, "deliverables", "data_v2")
COL = {"E1": "E1_GPa", "E2": "E2_GPa", "G12": "G12_GPa", "nu12": "nu12", "Xt": "Xt_MPa", "Xc": "Xc_MPa",
       "Yt": "Yt_MPa", "Yc": "Yc_MPa", **{p: f"{p}_MPa" for p in SHEAR_PROPERTIES},
       "density": "density_gcm3", "CPT": "CPT_mm", "Vf": "Vf"}
LAMINA = ["E1", "E2", "G12", "nu12", "Xt", "Xc", "Yt", "Yc"] + SHEAR_PROPERTIES

# Check 4 bounds: engineering judgement for RT dry UD prepreg laminae (not taken from a source). Outside = warning.
BOUNDS = {
    "carbon": {"E1": (90, 350), "E2": (5, 13), "G12": (2.5, 8), "nu12": (0.2, 0.42), "Xt": (900, 4000),
               "Xc": (700, 2500), "Yt": (20, 120), "Yc": (100, 350), "S": (40, 200), "density": (1.45, 1.70),
               "CPT": (0.05, 0.40), "Vf": (0.45, 0.70)},
    "glass": {"E1": (30, 65), "E2": (7, 20), "G12": (2.5, 8), "nu12": (0.2, 0.35), "Xt": (700, 2200),
              "Xc": (500, 1600), "Yt": (20, 100), "Yc": (80, 250), "S": (40, 150), "density": (1.8, 2.2),
              "CPT": (0.05, 0.40), "Vf": (0.40, 0.70)},
}
TOL_PCT = 3.0  # the +-3 % of the rule of mixtures (prompt)


class Report:
    def __init__(self):
        self.lines, self.warn, self.hard = [], [], []

    def h(self, t):
        self.lines += ["", f"## {t}", ""]

    def p(self, t=""):
        self.lines.append(t)

    def w(self, check, material, prop, msg):
        self.warn.append(dict(check=check, material_id=material, property=prop, message=msg))

    def fail(self, msg):
        self.hard.append(msg)
        self.p(f"**HARD FAIL:** {msg}")


def check_1_2_3(long, rep):
    rep.h("Checks 1-3: source, page, table / extractor agreement / units (pandera, hard)")
    try:
        LONG_SCHEMA.validate(long, lazy=True)
        rep.p(f"- pandera LONG_SCHEMA: pass on {len(long)} values (source, page, table and SHA-256 non-empty; "
              "unit fixed by property; disagreement settled on the page image; derived values carry a formula).")
    except pa.errors.SchemaErrors as e:
        rep.fail(f"pandera LONG_SCHEMA: {len(e.failure_cases)} failure cases")
        rep.p("```\n" + e.failure_cases.head(30).to_string() + "\n```")
    agree = long["extractors_agree"].astype(bool)
    img = long["verified_by_image"].astype(bool)
    rep.p(f"- extractor agreement: {agree.sum()} values agree (of which {(agree & img).sum()} also in the 10 % "
          f"image sample); {(~agree).sum()} disagree or one extractor had no reading, all {(~agree & img).sum()} "
          "settled on the page image.")
    # units: re-derive every SI value from the raw value
    bad = []
    for _, r in long.iterrows():
        if pd.isna(r["value_raw"]) or r["derived"]:
            continue
        v, u = convert(float(r["value_raw"]), r["unit_raw"], r["property"])
        if u != TARGET_UNIT[r["property"]]:
            bad.append((r["record_id"], "unit"))
        elif r["unit_raw"] in ("ksi", "Msi", "in", "lb/in^3"):  # converted values are stored at 4 significant digits
            if abs(v - r["value"]) > 0.0005 * abs(v) + 1e-12:
                bad.append((r["record_id"], f"{r['value']} vs pint {v:.6g}"))
        elif abs(v - r["value"]) > 1e-9 * max(1.0, abs(v)):
            bad.append((r["record_id"], f"{r['value']} vs {v}"))
    if bad:
        rep.fail(f"{len(bad)} values do not re-derive from value_raw/unit_raw: {bad[:5]}")
    else:
        rep.p("- units: every stored value re-derives from value_raw/unit_raw with pint (1 ksi = 6.894757 MPa, "
              "1 Msi = 6.894757 GPa; imperial conversions kept at 4 significant digits).")
    raw = long.groupby(["property", "unit_raw"]).size().reset_index(name="n")
    rep.p("- raw units by property: " + "; ".join(f"{a} [{b}] {n}" for a, b, n in raw.itertuples(index=False)))


def check_4(wide, rep):
    rep.h("Check 4: soft physical bounds (engineering judgement, warnings only)")
    rep.p("Bounds are my engineering judgement for RT dry UD prepreg laminae, not values from a source (the S "
          "bound applies to each shear definition):")
    for fc, b in BOUNDS.items():
        rep.p(f"- {fc}: " + ", ".join(f"{k} {lo}-{hi}" for k, (lo, hi) in b.items()))
    n = 0
    for _, r in wide.iterrows():
        b = BOUNDS.get(r["fiber_class"])
        if b is None:
            continue
        for p0, (lo, hi) in b.items():
            for p in (SHEAR_PROPERTIES if p0 == "S" else [p0]):  # the S bound covers every shear definition
                v = r[COL[p]]
                if pd.notna(v) and not lo <= v <= hi:
                    n += 1
                    rep.w(4, r["material_id"], p, f"{v:g} outside {lo}-{hi} ({r['fiber_class']}; {r['origin']})")
    rep.p(f"\n{n} values outside the bounds (listed below; base rows are reported, not edited). "
          "Rows of other fibre classes (boron, aramid) are not bounded.")
    rep.p("")
    for x in [w for w in rep.warn if w["check"] == 4]:
        rep.p(f"- {x['material_id']} {x['property']}: {x['message']}")


def check_5(wide, inputs, rep):
    rep.h("Check 5: reciprocity and density / CPT / Vf consistency (warnings)")
    rep.p("**5a. nu21 = nu12 * E2 / E1.** No source used here prints a measured nu21 (the MIL-HDBK-17 nu21 rows of "
          "the transverse tables are empty, and the data sheets give none), so nu21 is computed for each row "
          "and two physical conditions are checked: 0 < nu21 < nu12, and nu12^2 < E1/E2 (positive definite "
          "compliance).")
    k = 0
    for _, r in wide.iterrows():
        if pd.isna(r["nu12"]) or pd.isna(r["E1_GPa"]) or pd.isna(r["E2_GPa"]):  # E2 empty: AS4/LMPAEK (decision 17)
            continue
        nu21 = r["nu12"] * r["E2_GPa"] / r["E1_GPa"]
        k += 1
        if not 0 < nu21 < r["nu12"] or r["nu12"] ** 2 >= r["E1_GPa"] / r["E2_GPa"]:
            rep.w(5, r["material_id"], "nu21", f"nu21 = {nu21:.4f} fails a reciprocity condition")
    rep.p(f"Computed for {k} rows with nu12, E1 and E2; failures: {sum(1 for w in rep.warn if w['property'] == 'nu21')}.")
    rep.p("")
    rep.p("**5b. Density, CPT and Vf.** Inputs (FAW, fibre and resin density) are read from the cited pages of "
          "`tools/data_v2/config/consistency_inputs.csv`. With FAW in g/m^2 and CPT in mm, FAW/CPT/1000 is the fibre "
          "mass per volume of composite (= Vf * rho_f, in g/cm^3). Tolerance +-3 % (rule of mixtures, prompt). Data "
          "sheet values may mix statistics (typical CPT with mean Vf), so a difference is a flag, not an error.")
    rep.p("")
    rep.p("| material | test | value | from | diff % | status |")
    rep.p("|---|---|---|---|---|---|")
    inp = {(r.material_id, r.quantity): r.value for r in inputs.itertuples()}
    for _, r in wide.iterrows():
        mid = r["material_id"]
        faw, rf, rm = (inp.get((mid, q)) for q in ("faw", "rho_fibre", "rho_resin"))
        rc, cpt, vf = r["density_gcm3"], r["CPT_mm"], r["Vf"]
        tests = []
        if all(pd.notna(x) for x in (faw, cpt, vf, rf)):
            vcalc = faw / (rf * cpt * 1000)
            tests.append(("Vf = FAW/(rho_f*CPT)", f"{vcalc:.3f}", f"Vf {vf:.3f}", 100 * (vcalc - vf) / vf))
        if all(pd.notna(x) for x in (rc, vf, rf, rm)):
            rcalc = vf * rf + (1 - vf) * rm
            tests.append(("rho_c = Vf*rho_f + (1-Vf)*rho_m", f"{rcalc:.3f}", f"rho_c {rc:.3f}", 100 * (rcalc - rc) / rc))
        if all(pd.notna(x) for x in (rc, faw, cpt, vf, rm)) and pd.isna(rf):
            rmi = (rc - faw / cpt / 1000) / (1 - vf)
            tests.append(("rho_m implied = (rho_c - FAW/CPT)/(1-Vf)", f"{rmi:.3f}", f"rho_m {rm:.3f} (data sheet)",
                          100 * (rmi - rm) / rm))
        if pd.isna(rc) and all(pd.notna(x) for x in (faw, cpt, vf)) and mid.startswith("MH17"):
            rfi = faw / (cpt * 1000 * vf)
            lo, hi = (1.70, 1.95) if r["fiber_class"] == "carbon" else (2.40, 2.60)
            d = 0.0 if lo <= rfi <= hi else 100 * ((rfi - lo) / lo if rfi < lo else (rfi - hi) / hi)
            tests.append((f"rho_f implied = FAW/(CPT*Vf), nominal set; band {lo}-{hi} (judgement)", f"{rfi:.3f}",
                          "FAW, CPT and Vf of the normalization; diff = distance to the band", d, d == 0.0))
        for t in tests:
            name, val, frm, d = t[:4]
            ok = t[4] if len(t) > 4 else abs(d) <= TOL_PCT
            if not ok:
                rep.w(5, mid, "density/CPT/Vf", f"{name}: {val} vs {frm} ({d:+.1f} %)")
            rep.p(f"| {mid} | {name} | {val} | {frm} | {d:+.1f} | {'ok' if ok else 'FLAG'} |")


def check_6(long, base, base_s, rep):
    rep.h("Check 6: comparison with the base rows (differences reported; base rows unchanged)")
    rep.p("A shear strength is compared with the base S only when both have the same definition (base definitions in "
          "`tools/data_v2/config/base_s_definition.csv`); other pairs are listed below the table, without a difference.")
    rep.p("")
    rep.p("| base id | base material | v2 material | property | base value | v2 value | diff % | v2 source, page |")
    rep.p("|---|---|---|---|---|---|---|---|")
    b = base.set_index("id")
    cmp = long[long["use"].str.match(r"^(comparison|base):")].copy()
    cmp["bid"] = cmp["use"].str.split(":").str[1].astype(int)
    not_compared = []
    for _, r in cmp.sort_values(["bid", "material_id", "property"]).iterrows():
        prop = r["property"]
        col = "S_MPa" if prop in SHEAR_PROPERTIES else COL.get(prop)
        if col not in b.columns:
            continue
        bv = b.loc[r["bid"], col]
        if pd.isna(bv):
            continue
        if prop in SHEAR_PROPERTIES and base_s.loc[r["bid"], "s_property"] != prop:
            not_compared.append(f"base {r['bid']} S ({base_s.loc[r['bid'], 's_property']}) = {bv:g} vs "
                                f"{r['material_id']} {prop} = {r['value']:g} ({r['source_id_revision']} p.{r['page']})")
            continue
        d = 100 * (r["value"] - bv) / bv
        rep.p(f"| {r['bid']} | {b.loc[r['bid'], 'material']} | {r['material_id']} | {prop} | {bv:g} | "
              f"{r['value']:g} | {d:+.1f} | {r['source_id_revision']} p.{r['page']} |")
    rep.p("")
    rep.p("Shear strengths not compared (different or unknown definition):")
    for x in not_compared:
        rep.p(f"- {x}")
    rep.p("")
    rep.p("Values of a data sheet (typical, lot averages) or of another data set of the same system are expected to "
          "differ from the base values by several percent; the base rows are kept as they are.")


def check_decisions(long, wide, rep):
    rep.h("User decisions of 2026-12-10 (hard)")
    # 6: shear strength split by definition
    if "S" in set(long["property"]) or "S_MPa" in wide.columns:
        rep.fail("a merged shear strength (property S or column S_MPa) is still present")
    multi = wide[wide[[COL[p] for p in SHEAR_PROPERTIES]].notna().sum(axis=1) > 1]
    if len(multi):
        rep.fail(f"rows with more than one shear definition: {multi['material_id'].tolist()}")
    rep.p("- **6. shear strength:** no merged S; values by definition (long file: " +
          ", ".join(f"{p} {int((long['property'] == p).sum())}" for p in SHEAR_PROPERTIES) + "; wide file: " +
          ", ".join(f"{COL[p]} {int(wide[COL[p]].notna().sum())}" for p in SHEAR_PROPERTIES) + ").")
    # 3 and 4: decisions file
    dec = pd.read_csv(DECISIONS)
    for _, d in dec.iterrows():
        hit = long[(long["material_id"] == d["material_id"]) & (long["property"] == d["property"])]
        wrow = wide[wide["material_id"] == d["material_id"]]
        if d["action"] == "drop":
            ok = hit.empty and (wrow.empty or wrow[COL[d["property"]]].isna().all())
            rep.p(f"- **drop** {d['material_id']} {d['property']}: {'absent from both files' if ok else 'STILL PRESENT'}")
        elif d["action"] == "rename":  # decision 17
            new = long[(long["material_id"] == d["material_id"]) & (long["property"] == d["set_property"])]
            ok = (hit.empty and len(new) > 0 and (new["use"] == "long_only").all()
                  and (~new["usable_for_training"].astype(bool)).all()
                  and (wrow.empty or wrow[COL[d["property"]]].isna().all()))
            rep.p(f"- **rename** {d['material_id']} {d['property']} -> {d['set_property']}: {len(new)} value(s) in the "
                  f"long file only, usable_for_training false, wide {COL[d['property']]} empty: {'yes' if ok else 'NO'}")
        else:
            ok = (len(hit) > 0 and (hit["quality_flag"] == d["set_quality_flag"]).all()
                  and (~hit["usable_for_training"].astype(bool)).all())
            rep.p(f"- **flag** {d['material_id']} {d['property']}: {len(hit)} values "
                  f"(picks {', '.join(hit['record_id'].str.split('|').str[3])}) with quality_flag {d['set_quality_flag']}, "
                  f"usable_for_training false: {'yes' if ok else 'NO'}")
        if not ok:
            rep.fail(f"decision not applied: {d['material_id']} {d['property']} {d['action']}")
    # 2, 4, 5, 10: usable_for_training of the long file
    rule = [usable_for_training(q, c, p, t) for q, c, p, t in
            zip(long["quality_flag"], long["data_class"], long["property"], long["test_method"])]
    if (long["usable_for_training"].astype(bool) != rule).any():
        rep.fail("usable_for_training does not follow the rule")
    rep.p("")
    rep.p("**Values by quality_flag and usable_for_training (long file):**")
    rep.p("")
    rep.p("| quality_flag | usable | not usable | total |")
    rep.p("|---|---|---|---|")
    for q, g in long.groupby("quality_flag"):
        u = int(g["usable_for_training"].astype(bool).sum())
        rep.p(f"| {q} | {u} | {len(g) - u} | {len(g)} |")
    rep.p(f"| **all** | {int(long['usable_for_training'].astype(bool).sum())} | "
          f"{int((~long['usable_for_training'].astype(bool)).sum())} | {len(long)} |")
    rep.p("")
    rep.p("MIL-HDBK-17 data classes (long file): " + ", ".join(
        f"{c} {n}" for c, n in long[long["data_class"] != "not_applicable"]["data_class"].value_counts().items()) +
        "; Screening values are kept and marked usable_for_training false.")
    # wide file flags consistent with the long file
    bad = []
    for _, r in wide[wide["origin"] == "new_v2"].iterrows():
        g = long[(long["material_id"] == r["material_id"]) & (long["use"] == "wide")]
        excl = str(r["train_excluded"]) if pd.notna(r["train_excluded"]) else ""
        if r["quality_flag"] == "typical_datasheet":
            if bool(r["usable_for_training"]) or r["value_label"] != "typical":
                bad.append(f"{r['material_id']}: data-sheet row not marked lookup-only / typical")
            continue
        for _, v in g.iterrows():
            listed = f"{COL[v['property']]}:" in excl
            if listed == bool(v["usable_for_training"]):
                bad.append(f"{r['material_id']} {v['property']}: train_excluded disagrees with the long file")
    if bad:
        rep.fail(f"wide training flags inconsistent: {bad[:5]}")
    else:
        rep.p("- wide file: data-sheet rows are usable_for_training false with value_label 'typical'; for the other "
              "new rows, train_excluded lists exactly the values that are not usable in the long file.")
    check_decisions_10_12(long, wide, rep)


def trainable(wide, col):
    """Rows of the wide file a model may train on for `col` (as tools/data_v2/rf_experiment.py selects them)."""
    listed = wide["train_excluded"].fillna("").str.contains(f"{col}:", regex=False)
    return wide[wide[col].notna() & wide["usable_for_training"].astype(bool) & ~listed]


def check_decisions_10_12(long, wide, rep):
    rep.h("User decisions 10-15 of 2026-12-10 (hard)")
    # 10: test_method of every shear strength; S_5pct trains on pm45 only
    sh = long[long["property"].isin(SHEAR_PROPERTIES)]
    if not sh["test_method"].isin(SHEAR_TEST_METHODS).all() or \
            (long.loc[~long["property"].isin(SHEAR_PROPERTIES), "test_method"] != "not_applicable").any():
        rep.fail("long file: test_method missing on a shear strength or set on another property")
    has_s = wide[[COL[p] for p in SHEAR_PROPERTIES]].notna().any(axis=1)
    if (has_s != wide["S_test_method"].isin(SHEAR_TEST_METHODS)).any():
        rep.fail("wide file: S_test_method missing on a row with a shear value, or set on a row without one")
    for _, r in wide[(wide["origin"] == "new_v2") & has_s].iterrows():
        lt = set(long[(long["material_id"] == r["material_id"]) & (long["use"] == "wide") &
                      long["property"].isin(SHEAR_PROPERTIES)]["test_method"])
        if lt != {r["S_test_method"]}:
            rep.fail(f"{r['material_id']}: S_test_method {r['S_test_method']} differs from the long file {lt}")
    t5 = trainable(wide, COL["S_5pct"])
    if (t5["S_test_method"] != "pm45").any():
        rep.fail(f"S_5pct values without test_method pm45 are trainable: {t5['material_id'].tolist()}")
    rep.p("- **10. test_method** (long file, shear strengths):")
    rep.p("")
    rep.p("| property | pm45 | vnotch | unknown |")
    rep.p("|---|---|---|---|")
    for p in SHEAR_PROPERTIES:
        g = sh[sh["property"] == p]["test_method"]
        rep.p(f"| {p} | " + " | ".join(str(int((g == m).sum())) for m in SHEAR_TEST_METHODS) + " |")
    rep.p("")
    rep.p("  Wide file, rows with a shear value: " + ", ".join(
        f"{c} {m}: {int(((wide[c].notna()) & (wide['S_test_method'] == m)).sum())}"
        for c in (COL[p] for p in SHEAR_PROPERTIES) for m in SHEAR_TEST_METHODS
        if ((wide[c].notna()) & (wide["S_test_method"] == m)).any()) +
        f". S_5pct rows a model may train on: {len(t5)} ({', '.join(t5['material_id']) or 'none'}), all pm45.")
    # 11: the removed sources (decision 16: only the rows with status removed or rejected are out)
    removed = pd.read_csv(REMOVED_SOURCES)
    removed = removed[removed["status"].isin(["removed", "rejected"])]
    src_keys = set(pd.read_csv(SOURCES)["source_key"])
    used = long["record_id"].str.split("|").str[4]
    left = sorted(set(removed["source_key"]) & (src_keys | set(used)))
    if left:
        rep.fail(f"removed sources still listed or used: {left}")
    cpt_gone = removed[(removed["status"] == "removed") & (removed["cpt_withdrawn"] == "yes")]
    for _, g in cpt_gone.iterrows():
        w = wide[wide["material_id"] == f"BASE-{g['base_id']}"]
        if len(w) != 1 or pd.notna(w["CPT_mm"].iloc[0]) or "left the source list" not in str(w["CPT_basis"].iloc[0]):
            rep.fail(f"base row {g['base_id']}: CPT still set, or CPT_basis without the reason")
    # 13, 14: no page of a removed source is cited, in the config or in the wide-file columns built from it (the
    # source column of a base row is the v4 text, copied unchanged, and is not checked)
    names = [re.split(r" Rev | N/C| \(|,", s)[0].strip() for s in removed["source_id_revision"]]
    cite = re.compile(r"(?:" + "|".join(map(re.escape, names)) + r")(?: Rev [^ ,;]+)?,? p\.\s?\d")
    texts = ([("base_s_definition.csv", t) for c in ("evidence", "test_method_evidence")
              for t in pd.read_csv(BASE_S)[c].dropna()] +
             [("cure_process.csv", t) for t in pd.read_csv(CURE)["evidence"].dropna()] +
             [(f"wide {c}", t) for c in ("S_definition_source", "CPT_basis", "cure_process_basis")
              for t in wide[c].dropna()])
    cited = sorted({(where, m.group(0)) for where, t in texts for m in [cite.search(str(t))] if m})
    if cited:
        rep.fail(f"pages of removed sources still cited: {cited}")
    base = wide[wide["origin"] != "new_v2"]
    lost = ", ".join(str(b) for b in sorted(set(cpt_gone["base_id"])))
    rep.p(f"- **11, 13, 14 (as revised by 16). sources out of the source list:** {len(removed)} documents, read by "
          f"no value ({', '.join(names)}); no page of them is cited in "
          f"base_s_definition.csv, cure_process.csv or the wide-file columns built from them. "
          + (f"Base rows {lost} lost their CPT, with the reason in CPT_basis. " if lost else
             "No base row lost its CPT to a removed source. ") +
          f"Base rows with a CPT: {int(base['CPT_mm'].notna().sum())} of {len(base)}.")
    # 12: cure_process
    if not (long["cure_process"].isin(CURE_PROCESSES).all() and wide["cure_process"].isin(CURE_PROCESSES).all()):
        rep.fail("cure_process outside autoclave / OOA / unknown")
    per_mat = long.groupby("material_id")["cure_process"].nunique()
    if (per_mat > 1).any():
        rep.fail(f"materials with two cure_process values: {per_mat[per_mat > 1].index.tolist()}")
    if set(wide.loc[wide["material_id"] == "TCMA-2510-T700G", "cure_process"]) != {"OOA"}:
        rep.fail("Toray 2510 is not OOA")
    rep.p("- **12. cure_process** (Toray 2510 = OOA): wide file " + ", ".join(
        f"{k} {v}" for k, v in wide["cure_process"].value_counts().items()) + "; long file " + ", ".join(
        f"{k} {v}" for k, v in long["cure_process"].value_counts().items()) +
        " values. OOA rows: " + ", ".join(wide.loc[wide["cure_process"] == "OOA", "material_id"]) + ".")


def check_decision_16(long, wide, rep):
    rep.h("User decision 16 of 2026-12-10: source rule for NCAMP documents (hard)")
    src = pd.read_csv(SOURCES, dtype=str, keep_default_na=False)
    status = pd.read_csv(REMOVED_SOURCES, dtype=str, keep_default_na=False)
    ok_basis = {"statement_A", "general_public_sentence", "public_datasheet_no_statement"}
    bad = src[~src["distribution_basis"].isin(ok_basis)]
    if len(bad):
        rep.fail(f"sources without a valid distribution_basis: {bad['source_key'].tolist()}")
    nc = src[src["source_type"].str.startswith("ncamp")]
    bad = nc[(nc["distribution_basis"] == "public_datasheet_no_statement") | (nc["distribution_page"] == "")]
    if len(bad):
        rep.fail(f"NCAMP documents without a distribution sentence and its page: {bad['source_key'].tolist()}")
    ds = src[src["distribution_basis"] == "public_datasheet_no_statement"]
    if (ds["source_type"] != "manufacturer_datasheet").any() or (ds["quality_flag"] != "typical_datasheet").any():
        rep.fail("a source without a distribution sentence is not a typical data sheet")
    wrong = []
    for _, r in src.iterrows():
        path = os.path.join(OUT_DIR, "sources", r["file"].replace("/", os.sep))
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        if h.hexdigest() != r["sha256"]:
            wrong.append(r["source_key"])
    if wrong:
        rep.fail(f"SHA-256 of the source file differs from sources.csv: {wrong}")
    # the long file carries the basis of its source
    key = long["record_id"].str.split("|").str[4]
    want = key.map(src.set_index("source_key").apply(
        lambda r: f"{r['distribution_basis']} (p.{r['distribution_page']})" if r["distribution_page"]
        else r["distribution_basis"], axis=1))
    if (want != long["distribution_basis"]).any():
        rep.fail("long file: distribution_basis differs from sources.csv")
    out = status[status["status"].isin(["removed", "rejected"])]
    back = status[status["status"] == "restored"]
    if set(out["source_key"]) & (set(src["source_key"]) | set(key)):
        rep.fail("a removed or rejected source is listed or read")
    if not set(back["source_key"]) <= set(src["source_key"]):
        rep.fail("a restored source is not in sources.csv")
    unread = sorted(set(back["source_key"]) - set(key))
    if unread:
        rep.fail(f"restored sources read by no value: {unread}")
    restored_basis = src[src["source_key"].isin(back["source_key"])]["distribution_basis"]
    if (restored_basis != "general_public_sentence").any():
        rep.fail("a restored source has no 'general distribution' sentence recorded")
    rep.p(f"- **sources:** {len(src)} listed; distribution basis " + ", ".join(
        f"{k} {v}" for k, v in src["distribution_basis"].value_counts().items()) +
        f"; NCAMP documents {len(nc)}, each with the page of its sentence; SHA-256 of all {len(src)} files match.")
    rep.p(f"- **restored (sentence 'intended for general distribution to the public'):** {len(back)} "
          f"({', '.join(back['source_id_revision'].str.split(' (', regex=False).str[0])}); values read from them: "
          f"{int(key.isin(back['source_key']).sum())}. **Removed / rejected:** " + "; ".join(
              f"{r['source_id_revision'].split(' (')[0]} ({r['status']})" for _, r in out.iterrows()) + ".")
    # nominal CPT of the statistical analysis report = normalization CPT of the MPDR of the same data set
    rep.p("")
    rep.p("| base row | CPT used (source) | MPDR normalization CPT | agree |")
    rep.p("|---|---|---|---|")
    cpt = long[long["property"] == "CPT"]
    for bid in sorted(int(u.split(":")[1]) for u in cpt["use"] if u.startswith("base:")):
        used = cpt[cpt["use"] == f"base:{bid}"].iloc[0]
        m = cpt[(cpt["material_id"] == f"BASE-{bid}") & (cpt["use"] == "long_only") &
                cpt["source_type"].eq("ncamp_mpdr")]
        if m.empty:
            rep.p(f"| {bid} | {used['value_raw']} in ({used['source_id_revision'].split(' (')[0]}) | - | - |")
            continue
        agree = float(m.iloc[0]["value_raw"]) == float(used["value_raw"])
        if not agree:
            rep.fail(f"base row {bid}: CPT {used['value_raw']} differs from the MPDR CPT {m.iloc[0]['value_raw']}")
        rep.p(f"| {bid} | {used['value_raw']} in ({used['source_id_revision'].split(' (')[0]}) | "
              f"{m.iloc[0]['value_raw']} in ({m.iloc[0]['source_id_revision'].split(' (')[0]}) | "
              f"{'yes' if agree else 'NO'} |")
    rep.p("")
    base = wide[wide["origin"] != "new_v2"]
    new = wide[wide["material_id"].isin(long.loc[long["source_type"] == "ncamp_mpdr", "material_id"]) &
               (wide["origin"] == "new_v2")]
    if ((new["data_type"] != "ncamp_mean") | (new["quality_flag"] != "primary_report") |
            ~new["usable_for_training"].astype(bool)).any():
        rep.fail("a new MPDR row is not a primary-report mean usable for training")
    rep.p(f"- **base rows** with CPT {int(base['CPT_mm'].notna().sum())}, density "
          f"{int(base['density_gcm3'].notna().sum())}, measured Vf {int(base['Vf_measured'].notna().sum())} "
          f"of {len(base)}. **New MPDR materials:** {len(new)} ({', '.join(new['material_id'])}), data_type "
          "ncamp_mean, primary_report, usable for training.")


def check_decisions_17_22(long, wide, base, rep):
    rep.h("User decisions 17-22 of 2026-12-10 (hard)")
    # 17: AS4/LMPAEK transverse modulus is E2c (compression): long file only, not for training; wide E2 and Yt empty
    e2c = long[long["property"] == "E2c"]
    row = wide[wide["material_id"] == "NCAMP-AS4-LMPAEK"]
    note = str(row["note"].iloc[0]) if len(row) else ""
    ok17 = (len(e2c) > 0 and set(e2c["material_id"]) == {"NCAMP-AS4-LMPAEK"} and (e2c["use"] == "long_only").all()
            and (~e2c["usable_for_training"].astype(bool)).all() and len(row) == 1
            and row[["E2_GPa", "Yt_MPa"]].isna().all(axis=None) and "E2c" in note and "decision 17" in note)
    if not ok17:
        rep.fail("decision 17: E2c of AS4/LMPAEK not stored as decided")
    rep.p(f"- **17. AS4/LMPAEK E2c:** {len(e2c)} value(s) of property E2c, long file only (use long_only), "
          f"usable_for_training false; wide E2_GPa and Yt_MPa empty, the note gives the reason: "
          f"{'yes' if ok17 else 'NO'}.")
    # 18: matrix family of IMS65/EP2190
    mats = pd.read_csv(MATERIALS).set_index("material_id")
    fam = mats.loc["NCAMP-IMS65-EP2190", "matrix_family"]
    src_note = str(mats.loc["NCAMP-IMS65-EP2190", "matrix_family_source"])
    ep = wide[wide["material_id"] == "NCAMP-IMS65-EP2190"]
    ep_note = str(ep["note"].iloc[0]) if len(ep) else ""
    ok18 = (len(ep) == 1 and ep["matrix_family"].iloc[0] == fam
            and (fam != "unknown" or ("decision 18" in src_note and "decision 18" in ep_note)))
    if fam != "unknown":
        cited = pd.read_csv(SOURCES, dtype=str, keep_default_na=False)
        ok18 = ok18 and any(k in src_note for k in cited["source_key"])
    if not ok18:
        rep.fail("decision 18: matrix family of IMS65/EP2190 without its evidence")
    rep.p(f"- **18. IMS65/EP2190 matrix family:** {fam}; the reason is in config/materials.csv "
          f"(matrix_family_source) and in the wide note: {'yes' if ok18 else 'NO'}.")
    # 19: status column
    st = pd.read_csv(MATERIAL_STATUS).set_index("material_id")
    want = wide["material_id"].map(st["status"]).fillna("active")
    ok19 = ("status" in wide.columns and "status_basis" in wide.columns
            and set(wide["status"]) <= {"active", "discontinued"} and (wide["status"] == want).all()
            and wide["status_basis"].fillna("").str.strip().ne("").all())
    disc = wide[wide["status"] == "discontinued"] if "status" in wide.columns else wide.iloc[0:0]
    usable = all(bool(v) for v in disc["usable_for_training"]) if len(disc) else True
    if not ok19 or not usable or sorted(disc["material_id"]) != ["BASE-21", "BASE-22"]:
        rep.fail("decision 19: status column wrong, or a discontinued row is excluded from training")
    rep.p(f"- **19. status:** " + ", ".join(f"{k} {v}" for k, v in wide["status"].value_counts().items()) +
          f"; discontinued: {', '.join(disc['material_id'])}, each with its evidence in status_basis and still "
          f"usable_for_training: {'yes' if ok19 and usable else 'NO'}.")
    # 20: source text of base row 17 copied from v4 (also part of the base-row identity check above)
    w17 = wide.loc[wide["material_id"] == "BASE-17", "source"].iloc[0]
    b17 = base.loc[base["id"] == 17, "source"].iloc[0]
    if w17 != b17:
        rep.fail("decision 20: source text of base row 17 differs from v4")
    rep.p(f"- **20. base row 17 source:** identical to v4 ('{b17}'): {'yes' if w17 == b17 else 'NO'}.")
    # 21: Toray 3900 shear test method stays unknown
    t = long[(long["material_id"] == "TCMA-3900-T800S") & long["property"].isin(SHEAR_PROPERTIES)]
    tw = wide.loc[wide["material_id"] == "TCMA-3900-T800S", "S_test_method"]
    ok21 = len(t) == 1 and (t["test_method"] == "unknown").all() and (tw == "unknown").all()
    if not ok21:
        rep.fail("decision 21: Toray 3900 shear test method is not unknown")
    rep.p(f"- **21. Toray 3900 S test method:** unknown in both files: {'yes' if ok21 else 'NO'}.")
    rep.p("- **22.** The Agent, RAG, RF and demo still read the v1 files; nothing under python/ is written "
          "(tests/run_checks.py results, deliverables/data_v2/run_checks).")


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    long = pd.read_csv(LONG, dtype={"page": str}, keep_default_na=False, na_values=[""])
    wide = pd.read_csv(WIDE)
    base = pd.read_csv(BASE_CSV)
    inputs = pd.read_csv(INPUTS)
    rep = Report()
    rep.p("# Checks of the v2 lamina data")
    rep.p(f"\nlong file: {len(long)} values; wide file: {len(wide)} rows "
          f"({(wide['origin'] == 'new_v2').sum()} new, {(wide['origin'] != 'new_v2').sum()} base).")
    # wide file: base values must be identical to the v4 file
    w = wide[wide["origin"] != "new_v2"].set_index("id")
    bb = base.set_index("id")
    def same(a, b):
        if pd.isna(a) and pd.isna(b):
            return True
        if isinstance(a, numbers.Number) and isinstance(b, numbers.Number):
            return float(a) == float(b)
        return str(a) == str(b)
    base_s = pd.read_csv(BASE_S).set_index("base_id")
    diff = [(i, c) for i in bb.index for c in bb.columns if c != "S_MPa" and not same(bb.loc[i, c], w.loc[i, c])]
    for i in bb.index:  # S_MPa: unchanged, in the column of its definition, and nowhere else
        cls = base_s.loc[i, "s_property"]
        for p in SHEAR_PROPERTIES:
            want = bb.loc[i, "S_MPa"] if p == cls else float("nan")
            if not same(want, w.loc[i, COL[p]]):
                diff.append((i, COL[p]))
    if diff:
        rep.fail(f"base rows differ from composite_lamina_dataset_v4.csv: {diff[:5]}")
    else:
        rep.p("\nBase rows of the wide file are identical to python/composite_lamina_dataset_v4.csv (all "
              f"{len(bb.columns) - 1} other columns); each base S_MPa value sits, unchanged, in the column of its "
              "definition (" + ", ".join(f"{k}: {v}" for k, v in base_s["s_property"].value_counts().items()) + ").")
    check_1_2_3(long, rep)
    check_4(wide, rep)
    check_5(wide, inputs, rep)
    check_6(long, base, base_s, rep)
    check_decisions(long, wide, rep)
    check_decision_16(long, wide, rep)
    check_decisions_17_22(long, wide, base, rep)
    rep.h("Summary")
    rep.p(f"- hard failures: {len(rep.hard)}")
    for c in (4, 5):
        rep.p(f"- check {c} warnings: {sum(1 for x in rep.warn if x['check'] == c)}")
    with open(os.path.join(OUT_DIR, "checks_report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(rep.lines) + "\n")
    pd.DataFrame(rep.warn, columns=["check", "material_id", "property", "message"]).to_csv(
        os.path.join(OUT_DIR, "checks_warnings.csv"), index=False, encoding="utf-8")
    print(f"hard failures {len(rep.hard)}, warnings {len(rep.warn)}")
    sys.exit(1 if rep.hard else 0)


if __name__ == "__main__":
    main()
