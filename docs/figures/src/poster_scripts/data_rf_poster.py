r"""
data_rf.py - data of figure 4 (run with the project venv; read-only use of ml.py, nothing in D:\CompositeAgent is
written: the saved model rf_E1_GPa.joblib is only loaded, never retrained or overwritten).

(a) the first tree (estimators_[0]) of the saved E1 Random Forest: structure exported to ..\data\rf_E1_tree0.json;
(b) leave-one-out predictions of E1, recomputed with the configuration of evaluate_model.py (same rows, same pipeline
    ml.make_pipeline(), same LeaveOneOut loop), checked against model\loocv_results.json -> ..\data\rf_E1_loocv.json.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "data")
PROJ = r"D:\CompositeAgent\python"
sys.path.insert(0, PROJ)
sys.dont_write_bytecode = True

import joblib  # noqa: E402
import sklearn  # noqa: E402
from sklearn.base import clone  # noqa: E402
from sklearn.metrics import mean_absolute_error, r2_score  # noqa: E402
from sklearn.model_selection import LeaveOneOut  # noqa: E402

import ml  # noqa: E402

COL = "E1_GPa"


def main():
    meta = json.load(open(ml.META_PATH))
    pipe = joblib.load(os.path.join(ml.MODEL_DIR, f"rf_{COL}.joblib"))
    names = list(pipe.named_steps["pre"].get_feature_names_out())
    rf = pipe.named_steps["rf"]
    t = rf.estimators_[0].tree_
    tree = {"feature_names": names, "children_left": t.children_left.tolist(),
            "children_right": t.children_right.tolist(), "feature": t.feature.tolist(),
            "threshold": t.threshold.tolist(), "value": t.value[:, 0, 0].tolist(),
            "n_node_samples": t.n_node_samples.tolist(), "weighted_n_node_samples": t.weighted_n_node_samples.tolist(),
            "max_depth": int(t.max_depth), "n_leaves": int(t.n_leaves), "n_estimators": len(rf.estimators_),
            "rf_params": {k: v for k, v in rf.get_params().items() if k in ("n_estimators", "max_depth", "random_state",
                                                                           "bootstrap")},
            "sklearn_saved": meta.get("sklearn_version"), "sklearn_now": sklearn.__version__}
    # (b) LOOCV exactly as evaluate_model.main()
    df = ml.load_training_data()
    X, y = ml.training_rows(df, COL)
    mask = df[COL].notna() & ~df["id"].isin(ml.EXCLUDE.get(COL, []))
    rows = df.loc[mask].reset_index(drop=True)
    preds = np.empty(len(y))
    for tr, te in LeaveOneOut().split(X):
        p = clone(ml.make_pipeline())
        p.fit(X.iloc[tr], y.iloc[tr])
        preds[te[0]] = p.predict(X.iloc[te])[0]
    mae, r2 = float(mean_absolute_error(y, preds)), float(r2_score(y, preds))
    saved = json.load(open(os.path.join(ml.MODEL_DIR, "loocv_results.json")))[COL]
    loocv = {"materials": rows["material"].tolist(), "fiber_class": rows["fiber_class"].tolist(),
             "matrix_family": rows["matrix_family"].tolist(), "Vf": rows["Vf"].astype(float).tolist(),
             "measured_GPa": y.astype(float).tolist(), "predicted_GPa": preds.tolist(), "MAE": mae, "R2": r2,
             "saved_loocv_results": saved,
             "matches_saved": bool(round(mae, 4) == saved["MAE"] and round(r2, 3) == saved["R2"])}
    os.makedirs(OUT, exist_ok=True)
    json.dump(tree, open(os.path.join(OUT, "rf_E1_tree0.json"), "w"), indent=1)
    json.dump(loocv, open(os.path.join(OUT, "rf_E1_loocv.json"), "w"), indent=1)
    print("features:", names)
    print("tree0: depth", t.max_depth, "leaves", t.n_leaves, "nodes", t.node_count)
    print(f"LOOCV E1: MAE {mae:.4f}  R2 {r2:.4f}  saved {saved}  match {loocv['matches_saved']}")


if __name__ == "__main__":
    main()
