"""build_wide.py - build data/materials_v2.csv (one row per material) for the Agent.

Rows 1-27 (25 base materials): the values of python/composite_lamina_dataset_v4.csv, unchanged, plus density and
CPT from the long file (use = base:<id>) where a source gives them. New materials (id 101+): the long-file values
with use = wide, kept only if they carry at least 6 of the 9 lamina properties including E1 and E2.

  venv_data\\Scripts\\python.exe -I tools\\data_v2\\build_wide.py
"""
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
COL = {"E1": "E1_GPa", "E2": "E2_GPa", "G12": "G12_GPa", "nu12": "nu12", "Xt": "Xt_MPa", "Xc": "Xc_MPa",
       "Yt": "Yt_MPa", "Yc": "Yc_MPa", "S": "S_MPa"}
MIN_PROPS = 6


def basis(r):
    return f"{r['statistic']} ({r['source_id_revision']}, p.{r['page']})"


def main():
    base = pd.read_csv(BASE_CSV)
    long = pd.read_csv(LONG, dtype={"page": str})
    mats = pd.read_csv(MATS).set_index("material_id")
    out = []
    # ---- base rows: values unchanged; density / CPT added from sources ----------------------------------------
    for _, b in base.iterrows():
        r = b.to_dict()
        r["material_id"] = f"BASE-{b['id']}"
        r["origin"] = "base_v4 (values unchanged)"
        r["quality_flag"] = "primary_report" if b["data_type"] == "ncamp_mean" else "literature"
        for prop, col in (("density", "density_gcm3"), ("CPT", "CPT_mm")):
            hit = long[(long["use"] == f"base:{b['id']}") & (long["property"] == prop)]
            if len(hit) > 1:
                raise SystemExit(f"two {prop} sources for base row {b['id']}")
            if len(hit):
                h = hit.iloc[0]
                r[col] = h["value"]
                r[col.split("_")[0] + "_basis"] = basis(h) + ("; same system, different data set"
                                                              if h["material_id"] != f"BASE-{b['id']}" else "")
            else:
                r[col] = None
                r[col.split("_")[0] + "_basis"] = "not found in an accessible source"
        out.append(r)
    # ---- new materials -------------------------------------------------------------------------------------------
    new_id = 101
    excluded = []
    for mid, m in mats.iterrows():
        g = long[(long["material_id"] == mid) & (long["use"] == "wide")]
        if m["role"] != "new" or g.empty:
            continue
        val = {p: g[g.property == p] for p in LAMINA + ["Vf", "density", "CPT"]}
        for p, d in val.items():
            if len(d) > 1:
                raise SystemExit(f"{mid}: {len(d)} wide values for {p}")
        have = [p for p in LAMINA if len(val[p])]
        if len(have) < MIN_PROPS or not {"E1", "E2"} <= set(have):
            excluded.append(f"{mid}: {len(have)}/9 lamina properties {have}")
            continue
        first = g.iloc[0]
        r = dict(id=new_id, material_id=mid, material=m["name"], fiber_class=m["fibre_class"], fiber=m["fibre"],
                 matrix=m["matrix"], matrix_family=m["matrix_family"])
        for p in LAMINA:
            r[COL[p]] = val[p].iloc[0]["value"] if len(val[p]) else None
        vf = val["Vf"]
        r["Vf"] = round(vf.iloc[0]["value"], 4) if len(vf) else None
        r["Vf_note"] = (f"{vf.iloc[0]['statistic']} Vf: {vf.iloc[0]['property_definition']}" if len(vf)
                        else "not given by the source")
        s = val["S"]
        r["S_definition"] = s.iloc[0]["property_definition"] if len(s) else ""
        fdom = g[g.property.isin(["E1", "Xt", "Xc"])]["norm_basis"].unique()
        r["data_type"] = "milhdbk17_mean" if first["source_type"] == "government_handbook" else "datasheet_typical"
        pages = sorted(g["page"].unique(), key=int)
        r["source"] = f"{first['source_title']} ({first['source_id_revision']}), pp. {', '.join(pages)}"
        r["source_url"] = first["url_or_doi"]
        r["verify_status"] = "two extractors agree or page image checked (see materials_v2_long.csv)"
        r["note"] = (f"E1/Xt/Xc basis: {'; '.join(fdom)}. " + (m["notes"] if isinstance(m["notes"], str) else "")).strip()
        r["Xt_method"] = "direct (0 deg tension)"
        for prop, col in (("density", "density_gcm3"), ("CPT", "CPT_mm")):
            d = val[prop]
            r[col] = d.iloc[0]["value"] if len(d) else None
            r[col.split("_")[0] + "_basis"] = basis(d.iloc[0]) if len(d) else "not given by the source"
        r["origin"] = "new_v2"
        r["quality_flag"] = first["quality_flag"]
        out.append(r)
        new_id += 1
    wide = pd.DataFrame(out)
    wide["n_lamina_props"] = wide[[COL[p] for p in LAMINA]].notna().sum(axis=1)
    cols = list(base.columns) + ["material_id", "density_gcm3", "density_basis", "CPT_mm", "CPT_basis",
                                 "quality_flag", "origin", "n_lamina_props"]
    wide = wide[cols]
    wide.to_csv(WIDE, index=False, encoding="utf-8")
    print(f"{len(wide)} rows ({(wide.origin == 'new_v2').sum()} new); excluded: {excluded or 'none'}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
