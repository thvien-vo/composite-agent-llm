"""rf_experiment.py - the Random Forest of python/ml.py, re-evaluated on the v2 data (experiment only).

Same configuration as python/ml.py (imported from it: 300 trees, max_depth 4, random_state 0; inputs fiber_class,
matrix_family, Vf; one model per property; nu12 of base row 21 excluded). Nothing in python/ is written: the models
of this experiment go to deliverables/data_v2/models/ (not committed).

Evaluations
  A. LOOCV on the 25 base rows (must reproduce python/model/loocv_results.json)
  B. LOOCV on the v2 wide file (base + new rows with a Vf), scored on all rows and on the 25 base rows only
  C. grouped CV, leave one matrix family out, on the base rows and on the v2 rows
  D. train on the new rows only, test on the 25 base rows

  venv_data\\Scripts\\python.exe -I tools\\data_v2\\rf_experiment.py
"""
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


def rows(df, col):
    m = df[col].notna() & df["Vf"].notna() & ~(df["id"].isin(EXCLUDE.get(col, [])) & (df["origin"] != "new_v2"))
    return df[m].reset_index(drop=True)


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


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    wide = pd.read_csv(WIDE)
    base = wide[wide["origin"] != "new_v2"].copy()
    base_v4 = pd.read_csv(BASE_CSV)
    assert len(base) == len(base_v4) == 25
    old = json.load(open(OLD_RESULTS))
    no_vf = wide[(wide["origin"] == "new_v2") & wide["Vf"].isna()]["material_id"].tolist()
    res = {"config": {"rf_params": RF_PARAMS, "features": FEATURES, "sklearn": sklearn.__version__,
                      "rows_v2_total": int(len(wide)), "excluded_no_vf": no_vf}, "A": {}, "B_all": {}, "B_base": {},
           "C_base": {}, "C_v2": {}, "D": {}, "D_carbon_glass": {}}
    for col in TARGETS:
        # A: LOOCV, base rows (reproduces the old run)
        d = rows(base, col)
        res["A"][col] = score(d[col], cv_predict(d, col, LeaveOneOut()))
        # B: LOOCV on v2 rows; scored on all rows and on base rows only
        d = rows(wide, col)
        p = cv_predict(d, col, LeaveOneOut())
        res["B_all"][col] = score(d[col], p)
        isb = (d["origin"] != "new_v2").values
        res["B_base"][col] = score(d[col][isb], p[isb])
        # C: leave one matrix family out
        for key, dd in (("C_base", rows(base, col)), ("C_v2", d)):
            pc = cv_predict(dd, col, LeaveOneGroupOut(), dd["matrix_family"])
            res[key][col] = score(dd[col], pc)
            res[key][col]["groups"] = {g: int(n) for g, n in dd["matrix_family"].value_counts().items()}
        # D: train on new rows only, test on base rows
        tr, te = d[d["origin"] == "new_v2"], rows(base, col)
        pipe = clone(make_pipeline()).fit(tr[FEATURES], tr[col].astype(float))
        pd_ = pipe.predict(te[FEATURES])
        res["D"][col] = score(te[col], pd_)
        cg = te["fiber_class"].isin(["carbon", "glass"]).values
        res["D_carbon_glass"][col] = score(te[col][cg], pd_[cg])
        res["D"][col]["n_train"] = int(len(tr))
    # E: S only where the source defines it at 5 % shear strain (mixing definitions is a suspected cause of noise)
    five = wide["S_definition"].fillna("").str.contains("5%")
    for key, dd in (("E_S5_base", rows(wide[five & (wide["origin"] != "new_v2")], "S_MPa")),
                    ("E_S5_v2", rows(wide[five], "S_MPa"))):
        res[key] = score(dd["S_MPa"], cv_predict(dd, "S_MPa", LeaveOneOut()))
    # reproduction check of A against the stored results
    res["A_matches_old"] = {c: (res["A"][c]["MAE"] == old[c]["MAE"] and res["A"][c]["R2"] == old[c]["R2"])
                            for c in TARGETS}
    # experimental models on all v2 rows (not used by the Agent)
    os.makedirs(MODELS, exist_ok=True)
    for col in TARGETS:
        d = rows(wide, col)
        joblib.dump(clone(make_pipeline()).fit(d[FEATURES], d[col].astype(float)),
                    os.path.join(MODELS, f"rf_{col}.joblib"))
    json.dump({"sklearn_version": sklearn.__version__, "n_rows": int(len(wide)), "data": "data/materials_v2.csv",
               "note": "experiment only; python/model/ is unchanged"},
              open(os.path.join(MODELS, "meta.json"), "w"), indent=2)
    json.dump(res, open(os.path.join(OUT, "rf_results.json"), "w"), indent=2)
    # report
    L = ["# RF experiment on the v2 data", "",
         f"Configuration from python/ml.py: {RF_PARAMS}; inputs {FEATURES}; scikit-learn {sklearn.__version__}. "
         f"New rows without a Vf are left out ({', '.join(no_vf)}). nu12 of base row 21 stays excluded, as in ml.py.",
         "", "A reproduces python/model/loocv_results.json: " +
         ("yes, all 9 properties identical." if all(res["A_matches_old"].values()) else
          f"NO for {[c for c, v in res['A_matches_old'].items() if not v]}."), ""]

    def table(title, keys):
        L.extend([f"## {title}", "", "| property | " + " | ".join(f"{k} n | {k} R2 | {k} MAE" for k in keys) + " |",
                  "|---|" + "---|---|---|" * len(keys)])
        for c in TARGETS:
            L.append(f"| {c} | " + " | ".join(f"{res[k][c]['n']} | {res[k][c]['R2']} | {res[k][c]['MAE']}"
                                             for k in keys) + " |")
        L.append("")
    table("LOOCV: before (A, 25 base rows) and after (B, v2 rows; B_base = the same 25 base rows scored)",
          ["A", "B_all", "B_base"])
    table("Grouped CV, leave one matrix family out", ["C_base", "C_v2"])
    table("Train on the new rows only, test on the 25 base rows (D), and on its carbon and glass rows", ["D", "D_carbon_glass"])
    L.append("Groups (matrix families, v2 rows): " + json.dumps(res["C_v2"]["E1_GPa"]["groups"]))
    L.extend(["", "## S with one definition only (F12 at 5 % shear strain), LOOCV", "",
              "| rows | n | R2 | MAE |", "|---|---|---|---|",
              f"| base rows defined at 5 % | {res['E_S5_base']['n']} | {res['E_S5_base']['R2']} | {res['E_S5_base']['MAE']} |",
              f"| + new rows defined at 5 % | {res['E_S5_v2']['n']} | {res['E_S5_v2']['R2']} | {res['E_S5_v2']['MAE']} |"])
    open(os.path.join(OUT, "rf_report.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
