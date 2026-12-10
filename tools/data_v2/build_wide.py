"""build_wide.py - build data/materials_v2.csv (one row per material) for the Agent.

Rows 1-27 (25 base materials): the values of python/composite_lamina_dataset_v4.csv, unchanged, plus density and
CPT from the long file (use = base:<id>) where a source gives them. New materials (id 101+): the long-file values
with use = wide, kept only if the source carries at least 6 of the 9 lamina properties including E1 and E2 (values
removed later by a user decision in config/decisions.csv still count for this admission rule).

Shear strength (user decision 6, 2026-12-10): there is no merged S column. S_5pct_MPa, S_pm45_max_MPa,
S_vnotch_max_MPa and S_unknown_MPa hold one definition each; the S_MPa value of a base row moves, unchanged, to the
column of its definition (config/base_s_definition.csv, read on the source page; 'unknown' when the source is not
accessible).

Training flags (user decisions 2, 4, 5): usable_for_training is false for a typical data-sheet row (lookup only,
value_label 'typical'); train_excluded lists the other values of a row that a model must not train on
(Screening data class, suspect normalisation, nu12 of base row 21 as in python/ml.py).

Second set of decisions of 2026-12-10 (10-12): S_test_method (pm45 / vnotch / unknown) of the shear value of each
row (base rows: config/base_s_definition.csv); an S_5pct value that is not pm45 is listed in train_excluded.
Base rows whose CPT came from a report that left the source list (config/removed_sources.csv) have no CPT, and
CPT_basis says why. cure_process and cure_process_basis come from config/cure_process.csv. Every changed cell of
the wide file is appended to deliverables/data_v2/changes.csv (new columns as one line).

Third set (13-15): NCP-RP-2008-006 and NMS 451/6 left the source list, so base row 17 has no CPT and its
cure_process is unknown. Only the removed sources marked cpt_withdrawn = yes explain a missing CPT.

User decision 16 (2026-12-10) replaces 11-14 on distribution labels: the six statistical analysis reports and
NMS 451/6 carry the 'intended for general distribution to the public' sentence and are back (removed_sources.csv,
status restored), so base rows 12, 13, 17, 18, 19, 21 and 22 have their nominal CPT again; only sources with status
'removed' and cpt_withdrawn = yes explain a missing CPT. The hand-downloaded NCAMP Material Property Data Reports
(MPDR) give the density of the LT test group of their base row (use base:<id>, preferred to a data sheet of the
same system) and its measured fibre volume (new columns Vf_measured / Vf_measured_basis; the v4 Vf column is
unchanged). New MPDR materials take data_type ncamp_mean, as the v4 NCAMP rows.

User decision 17 (2026-12-10): a value renamed by decisions.csv (action rename: AS4/LMPAEK E2 -> E2c) stays in the
long file only, its wide column is empty and the note gives the reason; the admission rule still counts it, as it
counts a dropped value.

User decision 19 (2026-12-10): columns status (active / discontinued) and status_basis. config/material_status.csv
lists the discontinued materials with their evidence (base rows 21 and 22); every other row is active. A discontinued
material stays usable for training.

User decision 18 (2026-12-10): the note of a new row whose matrix family is unknown gives the reason
(config/materials.csv, column matrix_family_source).

  venv_data\\Scripts\\python.exe -I tools\\data_v2\\build_wide.py
"""
import csv
import datetime as dt
import numbers
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BASE_CSV = os.path.join(ROOT, "python", "composite_lamina_dataset_v4.csv")
LONG = os.path.join(ROOT, "data", "materials_v2_long.csv")
WIDE = os.path.join(ROOT, "data", "materials_v2.csv")
MATS = os.path.join(HERE, "config", "materials.csv")
LAMINA = ["E1", "E2", "G12", "nu12", "Xt", "Xc", "Yt", "Yc", "S"]
DECISIONS = os.path.join(HERE, "config", "decisions.csv")
BASE_S = os.path.join(HERE, "config", "base_s_definition.csv")
CURE = os.path.join(HERE, "config", "cure_process.csv")
STATUS = os.path.join(HERE, "config", "material_status.csv")
STATUSES = ["active", "discontinued"]
ACTIVE_BASIS = "no source used for this row marks the material discontinued (user decision 19, 2026-12-10)"
REMOVED_SOURCES = os.path.join(HERE, "config", "removed_sources.csv")
CHANGES = os.path.join(ROOT, "deliverables", "data_v2", "changes.csv")
S5_RULE = "test_method {tm} (S_5pct trains on pm45 only, user decision 10, 2026-12-10)"
SHEAR = ["S_5pct", "S_pm45_max", "S_vnotch_max", "S_unknown"]
COL = {"E1": "E1_GPa", "E2": "E2_GPa", "G12": "G12_GPa", "nu12": "nu12", "Xt": "Xt_MPa", "Xc": "Xc_MPa",
       "Yt": "Yt_MPa", "Yc": "Yc_MPa", **{p: f"{p}_MPa" for p in SHEAR},
       "density": "density_gcm3", "CPT": "CPT_mm", "Vf": "Vf"}
MIN_PROPS = 6
EXCLUDE_ML = {"nu12": [21]}  # python/ml.py EXCLUDE (rows the current model does not train on)


def basis(r):
    return f"{r['statistic']} ({r['source_id_revision']}, p.{r['page']})"


def why_not(r):
    """Reason a long-file value is not usable for training (schema.usable_for_training)."""
    if r["quality_flag"] in ("typical_datasheet", "suspect_normalisation"):
        return r["quality_flag"]
    if r["data_class"] == "screening":
        return "MIL-HDBK-17 data class Screening"
    if r["property"] == "S_5pct" and r["test_method"] != "pm45":
        return S5_RULE.format(tm=r["test_method"])
    raise SystemExit(f"{r['record_id']}: not usable for training without a known reason")


def lamina_have(val):
    """The 9 lamina properties present (a shear strength of any definition counts as S)."""
    have = [p for p in LAMINA[:-1] if len(val[p])]
    return have + (["S"] if any(len(val[p]) for p in SHEAR) else [])


def main():
    base = pd.read_csv(BASE_CSV)
    long = pd.read_csv(LONG, dtype={"page": str})
    mats = pd.read_csv(MATS).set_index("material_id")
    dec = pd.read_csv(DECISIONS)
    base_s = pd.read_csv(BASE_S).set_index("base_id")
    cure = pd.read_csv(CURE).set_index("material_id")
    gone = pd.read_csv(REMOVED_SOURCES)
    gone = gone[(gone["status"] == "removed") & (gone["cpt_withdrawn"] == "yes")].set_index("base_id")
    if gone.index.duplicated().any():
        raise SystemExit("two removed CPT sources for one base row")
    out = []
    # ---- base rows: values unchanged; density / CPT added from sources ----------------------------------------
    for _, b in base.iterrows():
        r = b.to_dict()
        r["material_id"] = f"BASE-{b['id']}"
        r["origin"] = "base_v4 (values unchanged)"
        r["quality_flag"] = "primary_report" if b["data_type"] == "ncamp_mean" else "literature"
        # shear strength: the v4 value, unchanged, in the column of its definition
        sd = base_s.loc[b["id"]]
        sval = r.pop("S_MPa")
        for p in SHEAR:
            r[COL[p]] = sval if sd["s_property"] == p else None
        if pd.notna(sval) and sd["s_property"] not in SHEAR:
            raise SystemExit(f"base row {b['id']}: S = {sval} without a definition class")
        r["S_definition_source"] = sd["evidence"]
        r["S_test_method"] = sd["test_method"] if pd.notna(sval) else None
        excl = [f"{COL[p]}: excluded in python/ml.py" for p, ids in EXCLUDE_ML.items() if b["id"] in ids]
        if pd.notna(sval) and sd["s_property"] == "S_5pct" and sd["test_method"] != "pm45":
            excl.append(f"{COL['S_5pct']}: {S5_RULE.format(tm=sd['test_method'])}")
        for prop, col in (("density", "density_gcm3"), ("CPT", "CPT_mm")):
            hit = long[(long["use"] == f"base:{b['id']}") & (long["property"] == prop)]
            if len(hit) > 1:
                raise SystemExit(f"two {prop} sources for base row {b['id']}")
            if len(hit):
                h = hit.iloc[0]
                r[col] = h["value"]
                r[col.split("_")[0] + "_basis"] = basis(h) + ("; same system, different data set"
                                                              if h["material_id"] != f"BASE-{b['id']}" else "")
                if not h["usable_for_training"]:
                    excl.append(f"{col}: {why_not(h)}")
            elif prop == "CPT" and b["id"] in gone.index:
                g = gone.loc[b["id"]]
                r[col] = None
                r["CPT_basis"] = (f"not available: the CPT was read from {g['source_id_revision']}, which left the "
                                  f"source list ({g['decision']}: {g['reason']}). {g['replacement_search']}")
            else:
                r[col] = None
                r[col.split("_")[0] + "_basis"] = "not found in an accessible source"
        hit = long[(long["use"] == f"base:{b['id']}") & (long["property"] == "Vf")]
        if len(hit) > 1:
            raise SystemExit(f"two Vf sources for base row {b['id']}")
        r["Vf_measured"] = hit.iloc[0]["value"] if len(hit) else None
        r["Vf_measured_basis"] = (f"{basis(hit.iloc[0])}: {hit.iloc[0]['property_definition']}" if len(hit)
                                  else "not found in an accessible source")
        r["cure_process"] = cure.loc[r["material_id"], "cure_process"]
        r["cure_process_basis"] = cure.loc[r["material_id"], "evidence"]
        r["usable_for_training"] = True
        r["train_excluded"] = "; ".join(excl)
        r["value_label"] = "mean" if b["data_type"] == "ncamp_mean" else "as reported"
        out.append(r)
    # ---- new materials -------------------------------------------------------------------------------------------
    new_id = 101
    excluded = []
    for mid, m in mats.iterrows():
        g = long[(long["material_id"] == mid) & (long["use"] == "wide")]
        if m["role"] != "new" or g.empty:
            continue
        val = {p: g[g.property == p] for p in LAMINA[:-1] + SHEAR + ["Vf", "density", "CPT"]}
        for p, d in val.items():
            if len(d) > 1:
                raise SystemExit(f"{mid}: {len(d)} wide values for {p}")
        if sum(len(val[p]) for p in SHEAR) > 1:
            raise SystemExit(f"{mid}: more than one shear definition in the wide values")
        have = lamina_have(val)
        md = dec[dec["material_id"] == mid]
        removed = md[md["action"].isin(["drop", "rename"])]["property"].tolist()
        admitted = set(have) | set(removed)  # the admission rule counts what the source carries
        if len(admitted) < MIN_PROPS or not {"E1", "E2"} <= admitted:
            excluded.append(f"{mid}: {len(have)}/9 lamina properties {have}")
            continue
        first = g.iloc[0]
        r = dict(id=new_id, material_id=mid, material=m["name"], fiber_class=m["fibre_class"], fiber=m["fibre"],
                 matrix=m["matrix"], matrix_family=m["matrix_family"])
        for p in LAMINA[:-1] + SHEAR:
            r[COL[p]] = val[p].iloc[0]["value"] if len(val[p]) else None
        vf = val["Vf"]
        r["Vf"] = round(vf.iloc[0]["value"], 4) if len(vf) else None
        r["Vf_note"] = (f"{vf.iloc[0]['statistic']} Vf: {vf.iloc[0]['property_definition']}" if len(vf)
                        else "not given by the source")
        measured = len(vf) and vf.iloc[0]["statistic"] == "mean"
        r["Vf_measured"] = r["Vf"] if measured else None
        r["Vf_measured_basis"] = (f"{basis(vf.iloc[0])}: {vf.iloc[0]['property_definition']}" if measured
                                  else "not given by the source")
        s = pd.concat([val[p] for p in SHEAR])
        r["S_definition"] = s.iloc[0]["property_definition"] if len(s) else ""
        r["S_definition_source"] = (f"{s.iloc[0]['source_id_revision']} p.{s.iloc[0]['page']} "
                                    f"({s.iloc[0]['property']})" if len(s) else "")
        r["S_test_method"] = s.iloc[0]["test_method"] if len(s) else None
        r["cure_process"] = cure.loc[mid, "cure_process"]
        r["cure_process_basis"] = cure.loc[mid, "evidence"]
        if set(g["cure_process"]) != {r["cure_process"]}:
            raise SystemExit(f"{mid}: cure_process of the long file differs from config/cure_process.csv")
        fdom = g[g.property.isin(["E1", "Xt", "Xc"])]["norm_basis"].unique()
        r["data_type"] = {"government_handbook": "milhdbk17_mean", "ncamp_mpdr": "ncamp_mean"}.get(
            first["source_type"], "datasheet_typical")
        pages = sorted(g["page"].unique(), key=int)
        r["source"] = f"{first['source_title']} ({first['source_id_revision']}), pp. {', '.join(pages)}"
        r["source_url"] = first["url_or_doi"]
        r["verify_status"] = "two extractors agree or page image checked (see materials_v2_long.csv)"
        r["note"] = (f"E1/Xt/Xc basis: {'; '.join(fdom)}. " + (m["notes"] if isinstance(m["notes"], str) else "")).strip()
        if m["matrix_family"] == "unknown" and isinstance(m.get("matrix_family_source"), str):  # decision 18
            r["note"] = r["note"].rstrip(".") + f". Matrix family unknown: {m['matrix_family_source']}."
        for (action, decision, reason), d in md.groupby(["action", "decision", "reason"]):
            props = ", ".join(sorted(d["property"]))
            what = ("left empty" if action == "drop" else
                    f"stored as {d['set_property'].iloc[0]} in the long file only (not for training), left empty here"
                    if action == "rename" else f"flagged {d['set_quality_flag'].iloc[0]}")
            if action == "rename":  # decision 17: a sentence of its own
                r["note"] = r["note"].rstrip(".") + "."
            r["note"] += f" {props} {what}, {decision}: {reason}."
        xt = val["Xt"]
        if len(xt) and "back-out" in str(xt.iloc[0]["property_definition"]):
            raise SystemExit(f"{mid}: Xt is a back-out value; give it an Xt_method")
        r["Xt_method"] = "direct (0 deg tension)"
        for prop, col in (("density", "density_gcm3"), ("CPT", "CPT_mm")):
            d = val[prop]
            r[col] = d.iloc[0]["value"] if len(d) else None
            r[col.split("_")[0] + "_basis"] = basis(d.iloc[0]) if len(d) else "not given by the source"
        r["origin"] = "new_v2"
        r["quality_flag"] = first["quality_flag"]
        r["usable_for_training"] = first["quality_flag"] != "typical_datasheet"
        if r["usable_for_training"]:
            r["train_excluded"] = "; ".join(f"{COL[p]}: {why_not(val[p].iloc[0])}" for p in COL
                                            if p in val and len(val[p]) and not val[p].iloc[0]["usable_for_training"])
            r["value_label"] = "mean"
        else:
            r["train_excluded"] = "all values: typical data sheet (lookup only)"
            r["value_label"] = "typical"
        out.append(r)
        new_id += 1
    wide = pd.DataFrame(out)
    st = pd.read_csv(STATUS).set_index("material_id")  # decision 19: the discontinued materials and their evidence
    bad = sorted(set(st.index) - set(wide["material_id"])) + sorted(set(st["status"]) - set(STATUSES))
    if bad or (st["evidence"].fillna("").str.strip() == "").any():
        raise SystemExit(f"config/material_status.csv: unknown material or status, or no evidence: {bad}")
    wide["status"] = wide["material_id"].map(st["status"]).fillna("active")
    wide["status_basis"] = wide["material_id"].map(
        st["evidence"] + " (user decision 19, 2026-12-10)").fillna(ACTIVE_BASIS)
    shear_cols = [COL[p] for p in SHEAR]
    wide["n_lamina_props"] = (wide[[COL[p] for p in LAMINA[:-1]]].notna().sum(axis=1)
                              + wide[shear_cols].notna().any(axis=1).astype(int))
    v4 = list(base.columns)
    i = v4.index("S_MPa")
    cols = v4[:i] + shear_cols + v4[i + 1:v4.index("S_definition") + 1] + ["S_definition_source", "S_test_method"] + \
        v4[v4.index("S_definition") + 1:] + ["material_id", "density_gcm3", "density_basis", "CPT_mm", "CPT_basis",
                                             "Vf_measured", "Vf_measured_basis", "cure_process", "cure_process_basis",
                                             "status", "status_basis", "quality_flag", "value_label",
                                             "usable_for_training", "train_excluded", "origin", "n_lamina_props"]
    wide = wide[cols]
    log_changes(wide)
    wide.to_csv(WIDE, index=False, encoding="utf-8")
    print(f"{len(wide)} rows ({(wide.origin == 'new_v2').sum()} new); excluded: {excluded or 'none'}")


def same(a, b):
    a, b = (None if isinstance(x, str) and x == "" else x for x in (a, b))  # an empty cell reads back as NaN
    if pd.isna(a) and pd.isna(b):
        return True
    if pd.isna(a) or pd.isna(b):
        return False
    if isinstance(a, (numbers.Number, bool)) and isinstance(b, (numbers.Number, bool)):
        return float(a) == float(b)
    return str(a) == str(b)


def log_changes(new):
    """Append the changed cells of the wide file to changes.csv (by material_id; new columns as one line)."""
    if not os.path.exists(WIDE):
        return
    old = pd.read_csv(WIDE).set_index("material_id")
    now = dt.datetime.now().isoformat(timespec="seconds")
    f_wide = "data/materials_v2.csv"
    lines = []
    added = [c for c in new.columns if c not in old.columns and c != "material_id"]  # old is indexed by it
    dropped = [c for c in old.columns if c not in new.columns]
    if added or dropped:
        lines.append([now, f_wide, "*", "columns", "; ".join(dropped), "; ".join(added),
                      "measured fibre volume of the MPDR LT test group of the base row and its basis (user decision "
                      "16, 2026-12-10)" if added == ["Vf_measured", "Vf_measured_basis"] and not dropped
                      else "status of the material (active / discontinued) and its evidence; a discontinued material "
                      "stays usable for training (user decision 19, 2026-12-10; config/material_status.csv)"
                      if added == ["status", "status_basis"] and not dropped
                      else "columns of the user decisions of 2026-12-10", "build_wide.py"])
    for _, r in new.iterrows():
        mid = r["material_id"]
        if mid not in old.index:
            lines.append([now, f_wide, mid, "row", "", "added", "new row", "build_wide.py"])
            continue
        for c in new.columns:
            if c in old.columns and c != "material_id" and not same(old.loc[mid, c], r[c]):
                lines.append([now, f_wide, mid, c, "" if pd.isna(old.loc[mid, c]) else old.loc[mid, c],
                              "" if pd.isna(r[c]) else r[c], reason_of(c), "build_wide.py"])
    for mid in old.index.difference(new["material_id"]):
        lines.append([now, f_wide, mid, "row", "present", "", "row removed", "build_wide.py"])
    with open(CHANGES, "a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(lines)
    print(f"changes.csv: {len(lines)} lines for the wide file")


def reason_of(col):
    """Reason of a changed cell (the decisions that change cells in this run: user decisions 17 and 18, 2026-12-10)."""
    d17 = "user decision 17, 2026-12-10"
    return {"E2_GPa": f"the transverse modulus of CAM-RP-2021-025 is the compression modulus: stored as E2c in the "
                      f"long file only, not for training; E2 (tension) left empty ({d17})",
            "n_lamina_props": f"count without E2, now stored as E2c in the long file only ({d17})",
            "note": "reason of the empty E2 and Yt (user decision 17) or of the unknown matrix family (user decision "
                    "18, 2026-12-10) added"}.get(col, "rebuilt from the long file and the config")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
