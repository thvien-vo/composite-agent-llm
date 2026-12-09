"""
data_rf.py - data of F6 (Random Forest of python/ml.py): the prediction for "CFRP" (features fiber_class, matrix_family
and the default Vf of python/model/meta.json) and the leave-one-out results of python/model/loocv_results.json
(MAE of the forest and MAE of the mean of the training data, per property).
Run with the PROJECT venv; reads python/model/*.joblib (never trains or writes them).
Writes docs/figures/src/data/rf_data.json.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "python"))
sys.dont_write_bytecode = True

import ml  # noqa: E402


def main():
    models, meta = ml._load()
    df = ml.load_training_data()
    with open(os.path.join(ml.MODEL_DIR, "loocv_results.json"), encoding="utf-8") as f:
        loocv = json.load(f)
    out = {"features": ml.FEATURES, "rf_params": ml.RF_PARAMS, "n_rows": int(len(df)),
           "fiber_class_counts": {k: int(v) for k, v in df["fiber_class"].value_counts().items()},
           "material_db": {k: list(v) for k, v in ml.MATERIAL_DB.items()}, "default_vf": meta["default_vf"],
           "prediction_CFRP": ml.predict_material("CFRP"), "loocv": loocv}
    with open(os.path.join(HERE, "data", "rf_data.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    print(out["n_rows"], out["fiber_class_counts"], out["default_vf"], out["prediction_CFRP"])


if __name__ == "__main__":
    main()
