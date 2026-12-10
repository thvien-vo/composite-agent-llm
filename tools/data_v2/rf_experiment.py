"""rf_experiment.py - the Random Forest of python/ml.py, re-evaluated on the v2 data (experiment only).

Same configuration as python/ml.py (imported from it: 300 trees, max_depth 4, random_state 0; inputs fiber_class,
matrix_family, Vf; one model per property; nu12 of base row 21 excluded). Nothing in python/ is written: the models
of this experiment go to deliverables/data_v2/models/ (not committed). The Agent keeps the model of python/model/.

Evaluations
  A.  before: LOOCV on python/composite_lamina_dataset_v4.csv (25 rows, S_MPa as in v1), exactly as python/ml.py
      trains; must reproduce python/model/loocv_results.json
  B0. reference: LOOCV on the v2 rows with every value (data sheets, Screening data, the flagged AS4/938 E1) and the
      shear definitions merged into one S, i.e. the setup of the first v2 run, on the current data
  B.  after: LOOCV on the v2 rows with usable_for_training values only (user decisions 2, 4, 5 of 2026-12-10) and one
      model per shear definition (S_5pct, S_pm45_max, S_unknown; decision 6); S_5pct only with S_test_method pm45
      (decision 10); scored on all rows (B_all) and on the 25 base rows (B_base)
  C.  grouped CV (leave one matrix family out) on the usable values: base rows (C_base) and v2 rows (C_v2)
  D.  train on the usable new rows only, test on the base rows

  venv_data\\Scripts\\python.exe -I tools\\data_v2\\rf_experiment.py
"""
import glob
import json
import os
import sys

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.base import clone
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import LeaveOneGroupOut, LeaveOneOut

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "python"))
from ml import EXCLUDE, FEATURES, RF_PARAMS, TARGETS, make_pipeline  # noqa: E402  (import only; ml trains nothing)

WIDE = os.path.join(ROOT, "data", "materials_v2.csv")
BASE_CSV = os.path.join(ROOT, "python", "composite_lamina_dataset_v4.csv")
OLD_RESULTS = os.path.join(ROOT, "python", "model", "loocv_results.json")
OUT = os.path.join(ROOT, "deliverables", "data_v2")
MODELS = os.path.join(OUT, "models")
SHEAR = ["S_5pct_MPa", "S_pm45_max_MPa", "S_vnotch_max_MPa", "S_unknown_MPa"]
PLAIN = [c for c in TARGETS if c != "S_MPa"]  # the 8 properties without a shear definition question
MIN_ROWS = 5  # fewer usable rows than this: no model, reported as such


def no_model(n):
    """Too few rows (or one group only): the row count is reported, without a score."""
    return {"n": int(n), "MAE": None, "R2": None, "MAPE_pct": None}


def score(y, p):
    y, p = np.asarray(y, float), np.asarray(p, float)
    return {"n": int(len(y)), "MAE": round(float(mean_absolute_error(y, p)), 4),
            "R2": round(float(r2_score(y, p)), 3) if len(y) > 1 else None,
            "MAPE_pct": round(float(np.mean(np.abs((y - p) / y)) * 100), 1)}


def cv_predict(d, col, splitter, groups=None):
    X, y = d[FEATURES], d[col].astype(float)
    pred = np.full(len(y), np.nan)
    for tr, te in splitter.split(X, y, groups):
        pipe = clone(make_pipeline()).fit(X.iloc[tr], y.iloc[tr])
        pred[te] = pipe.predict(X.iloc[te])
    return pred


def rows_v1(df, col):
    """python/ml.py training_rows: the value is present and the row is not excluded."""
    return df[df[col].notna() & ~df["id"].isin(EXCLUDE.get(col, []))].reset_index(drop=True)


def rows_all(df, col):
    """Every value with a Vf (first v2 run); base rows excluded by python/ml.py stay excluded."""
    m = df[col].notna() & df["Vf"].notna() & ~(df["id"].isin(EXCLUDE.get(col, [])) & (df["origin"] != "new_v2"))
    return df[m].reset_index(drop=True)


def rows_usable(df, col):
    """Values a model may train on: usable row, value not listed in train_excluded, a Vf to predict from; for
    S_5pct also test_method pm45 (user decision 10; train_excluded lists the others too)."""
    listed = df["train_excluded"].fillna("").str.contains(f"{col}:", regex=False)
    m = df[col].notna() & df["Vf"].notna() & df["usable_for_training"].astype(bool) & ~listed
    if col == "S_5pct_MPa":
        m &= df["S_test_method"].eq("pm45")
    return df[m].reset_index(drop=True)


def loocv(d, col):
    if len(d) < MIN_ROWS:
        return no_model(len(d)), None
    p = cv_predict(d, col, LeaveOneOut())
    return score(d[col], p), p


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    wide = pd.read_csv(WIDE)
    v4 = pd.read_csv(BASE_CSV)
    v4["Vf"] = v4["Vf"].astype(float)
    assert len(v4) == 25 and (wide["origin"] != "new_v2").sum() == 25
    old = json.load(open(OLD_RESULTS))
    wide["S_merged_MPa"] = wide[SHEAR].bfill(axis=1).iloc[:, 0]  # B0 only: definitions merged, as in the first run
    no_vf = wide[(wide["origin"] == "new_v2") & wide["Vf"].isna()]["material_id"].tolist()
    shear_b = [c for c in SHEAR if len(rows_usable(wide, c)) >= 1]
    res = {"config": {"rf_params": RF_PARAMS, "features": FEATURES, "sklearn": sklearn.__version__,
                      "rows_v2_total": int(len(wide)), "excluded_no_vf": no_vf, "min_rows_for_a_model": MIN_ROWS},
           "A": {}, "B0_all": {}, "B_all": {}, "B_base": {}, "C_base": {}, "C_v2": {}, "D": {},
           "usable_rows": {}}
    # A: before (the model in use)
    for col in TARGETS:
        res["A"][col] = loocv(rows_v1(v4, col), col)[0]
    res["A_matches_old"] = {c: (res["A"][c]["MAE"] == old[c]["MAE"] and res["A"][c]["R2"] == old[c]["R2"])
                            for c in TARGETS}
    # B0: reference, every value, shear merged
    for col in PLAIN + ["S_merged_MPa"]:
        res["B0_all"][col] = loocv(rows_all(wide, col), col)[0]
    # B, C, D: usable values, one model per shear definition
    for col in PLAIN + shear_b:
        d = rows_usable(wide, col)
        isb = (d["origin"] != "new_v2").values
        res["usable_rows"][col] = {"base": int(isb.sum()), "new": int((~isb).sum()),
                                   "new_materials": d.loc[~isb, "material_id"].tolist()}
        res["B_all"][col], p = loocv(d, col)
        res["B_base"][col] = score(d[col][isb], p[isb]) if p is not None and isb.any() else no_model(isb.sum())
        for key, dd in (("C_base", d[isb].reset_index(drop=True)), ("C_v2", d)):
            if len(dd) >= MIN_ROWS and dd["matrix_family"].nunique() > 1:
                res[key][col] = score(dd[col], cv_predict(dd, col, LeaveOneGroupOut(), dd["matrix_family"]))
            else:
                res[key][col] = no_model(len(dd))
            res[key][col]["groups"] = {g: int(n) for g, n in dd["matrix_family"].value_counts().items()}
        tr, te = d[~isb], d[isb]
        if len(tr) >= MIN_ROWS and len(te):
            pipe = clone(make_pipeline()).fit(tr[FEATURES], tr[col].astype(float))
            res["D"][col] = score(te[col], pipe.predict(te[FEATURES]))
        else:
            res["D"][col] = no_model(len(te))
        res["D"][col]["n_train"] = int(len(tr))
    # experimental models on the usable v2 values (not used by the Agent)
    os.makedirs(MODELS, exist_ok=True)
    for f in glob.glob(os.path.join(MODELS, "rf_*.joblib")):
        os.remove(f)
    saved = []
    for col in PLAIN + shear_b:
        d = rows_usable(wide, col)
        if len(d) >= MIN_ROWS:
            joblib.dump(clone(make_pipeline()).fit(d[FEATURES], d[col].astype(float)),
                        os.path.join(MODELS, f"rf_{col}.joblib"))
            saved.append(col)
    json.dump({"sklearn_version": sklearn.__version__, "n_rows": int(len(wide)), "data": "data/materials_v2.csv",
               "rows": "usable_for_training values only; one model per shear definition", "models": saved,
               "note": "experiment only; python/model/ is unchanged"},
              open(os.path.join(MODELS, "meta.json"), "w"), indent=2)
    json.dump(res, open(os.path.join(OUT, "rf_results.json"), "w"), indent=2)
    write_report(res, no_vf, shear_b)


def cell(r):
    return f"{r['n']} | {r['R2'] if r['R2'] is not None else '-'} | {r['MAE'] if r['MAE'] is not None else '-'}"


def write_report(res, no_vf, shear_b):
    dash = "- | - | -"
    L = ["# RF experiment on the v2 data", "",
         f"Configuration from python/ml.py: {RF_PARAMS}; inputs {FEATURES}; scikit-learn {sklearn.__version__}. "
         f"New rows without a Vf are left out ({', '.join(no_vf)}). nu12 of base row 21 stays excluded, as in ml.py. "
         f"A property with fewer than {MIN_ROWS} rows (or, in grouped CV, a single matrix family) gets no model: "
         "n is shown, R2 and MAE are '-'.",
         "", "A reproduces python/model/loocv_results.json: " +
         ("yes, all 9 properties identical." if all(res["A_matches_old"].values()) else
          f"NO for {[c for c, v in res['A_matches_old'].items() if not v]}."), "",
         "- **A (before):** the model in use: 25 base rows of v1, S_MPa mixing 14 values at 5 % strain and 10 of "
         "unknown definition.",
         "- **B0 (reference):** v2 rows, every value (data sheets, Screening, the flagged E1), shear definitions "
         "merged into one S: the setup of the first v2 run, on the current data.",
         "- **B (after):** v2 rows, usable_for_training values only, one model per shear definition; S_5pct only "
         "with S_test_method pm45 (user decision 10). B_base scores the same LOOCV predictions on the base rows "
         "only.", "",
         "## LOOCV before and after", "",
         "| property | A n | A R2 | A MAE | B0 n | B0 R2 | B0 MAE | B n | B R2 | B MAE | B_base n | B_base R2 | "
         "B_base MAE |", "|---|" + "---|" * 12]
    for c in PLAIN:
        L.append(f"| {c} | {cell(res['A'][c])} | {cell(res['B0_all'][c])} | {cell(res['B_all'][c])} | "
                 f"{cell(res['B_base'][c])} |")
    L.append(f"| S_MPa (v1, mixed) | {cell(res['A']['S_MPa'])} | {dash} | {dash} | {dash} |")
    L.append(f"| S merged (all definitions) | {dash} | {cell(res['B0_all']['S_merged_MPa'])} | {dash} | {dash} |")
    for c in shear_b:
        L.append(f"| {c} | {dash} | {dash} | {cell(res['B_all'][c])} | {cell(res['B_base'][c])} |")
    L += ["", "## Usable rows per property (B)", "", "| property | base rows | new rows | new materials |",
          "|---|---|---|---|"]
    for c, u in res["usable_rows"].items():
        L.append(f"| {c} | {u['base']} | {u['new']} | {', '.join(u['new_materials']) or '-'} |")
    L += ["", "## Grouped CV, leave one matrix family out (usable values)", "",
          "| property | C_base n | C_base R2 | C_base MAE | C_v2 n | C_v2 R2 | C_v2 MAE | v2 groups |",
          "|---|---|---|---|---|---|---|---|"]
    for c in res["C_v2"]:
        L.append(f"| {c} | {cell(res['C_base'][c])} | {cell(res['C_v2'][c])} | "
                 f"{json.dumps(res['C_v2'][c]['groups'])} |")
    L += ["", "## Train on the usable new rows only, test on the base rows (D)", "",
          "| property | n train | n test | R2 | MAE |", "|---|---|---|---|---|"]
    for c, r in res["D"].items():
        L.append(f"| {c} | {r['n_train']} | {r['n']} | {r['R2'] if r['R2'] is not None else '-'} | "
                 f"{r['MAE'] if r['MAE'] is not None else '-'} |")
    open(os.path.join(OUT, "rf_report.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
