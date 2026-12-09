"""
F6 Random Forest (figures_v3).
Question: what does the ML model predict, and how far can it be trusted?

Real content and sources:
- inputs and model: python/ml.py (features fiber_class, matrix_family, Vf; RandomForestRegressor n_estimators 300,
  max_depth 4, one model per property); docs/figures/src/data/rf_data.json (rf_params, n_rows 25, default_vf CFRP
  0.589, MATERIAL_DB CFRP = carbon / epoxy, prediction_CFRP)
- training rows: python/composite_lamina_dataset_v4.csv (rows 1, 4, 5, 7: material, fiber_class, Vf, E1_GPa)
- real tree: docs/figures/src/data/rf_E1_tree0.json (first tree of the E1 forest of python/model, read with sklearn
  1.9.1; splits, thresholds and leaf values; one-hot "fiber_class_glass <= 0.5" is drawn as "not glass?")
- request and log: request A07 of the end-to-end evaluation, gemma3:4b run 1
  (deliverables/autorun_20261209/agent_eval/run_ollama_1.json, field "log": "source : ML prediction (group CFRP)",
  "E1=140.5 GPa  E2=8.948 GPa  G12=4.515 GPa  nu12=0.32"; shown here on 3 lines, leading spaces removed)
- warning: python/design.py ML_WARNING "ply properties are ML predictions with an error: the result is for reference
  only"
- LOOCV: python/model/loocv_results.json (R2 of the 9 properties; E1 R2 0.44, MAE 21.3 GPa, MAE of the mean predictor
  33.3 GPa); parity points: docs/figures/src/data/rf_E1_loocv.json (matches_saved = True)
"""
import csv
import json
import os

import numpy as np

import insets_v3 as iv
from schem import Fig, ROLE, ROOT, rel

SRC = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(SRC, "data")
G = ROLE["data"][0]
RUN = "deliverables/autorun_20261209/agent_eval/run_ollama_1.json"
LOO = "python/model/loocv_results.json"
CSV = "python/composite_lamina_dataset_v4.csv"


def parity_plot(lo):
    fig = iv.start(30, 24)
    ax = fig.add_axes([0.27, 0.3, 0.68, 0.66])
    m, p = np.array(lo["measured_GPa"]), np.array(lo["predicted_GPa"])
    ax.plot([30, 215], [30, 215], color=iv.TEXT2, lw=0.6, ls=(0, (3, 2)))
    ax.scatter(m, p, s=6, color=G, edgecolor=iv.TEXT, linewidth=0.3, zorder=3)
    ax.set_xlim(30, 215)
    ax.set_ylim(30, 215)
    ax.set_xticks([50, 100, 150, 200])
    ax.set_yticks([50, 100, 150, 200])
    ax.set_xlabel(r"measured $E_1$ (GPa)")
    ax.set_ylabel(r"predicted")
    ax.tick_params(labelsize=6.5)
    return iv.svg(fig)


def r2_plot(loo):
    keys = ["E1_GPa", "E2_GPa", "G12_GPa", "nu12", "Xt_MPa", "Xc_MPa", "Yt_MPa", "Yc_MPa", "S_MPa"]
    labs = [r"$E_1$", r"$E_2$", r"$G_{12}$", r"$\nu_{12}$", r"$X_t$", r"$X_c$", r"$Y_t$", r"$Y_c$", r"$S$"]
    r2 = [loo[k]["R2"] for k in keys]
    fig = iv.start(46, 24)
    ax = fig.add_axes([0.15, 0.22, 0.83, 0.74])
    x = np.arange(len(keys))
    ax.bar(x, r2, width=0.62, color=[G if v > 0 else iv.TEXT2 for v in r2])
    ax.axhline(0, color=iv.TEXT, lw=0.6)
    ax.set_xticks(x, labs)
    ax.set_ylim(-0.5, 0.55)
    ax.set_yticks([-0.4, 0, 0.4])
    ax.set_ylabel(r"LOOCV $R^2$")
    ax.tick_params(labelsize=6.5)
    ax.tick_params(axis="x", length=0)
    ax.spines["bottom"].set_visible(False)
    return iv.svg(fig)


def tree_draw(f, t, x0, y0, dx, dy):
    """Draw the real tree: internal nodes as pills with the test (left branch = yes), leaves with E1 in GPa."""
    L, R = t["children_left"], t["children_right"]
    feat, thr, val = t["feature"], t["threshold"], t["value"]
    names = t["feature_names"]
    leaves = []

    def order(n):
        if L[n] == -1:
            leaves.append(n)
        else:
            order(L[n])
            order(R[n])
    order(0)
    pos = {}

    def place(n, d):
        if L[n] == -1:
            pos[n] = (x0 + leaves.index(n) * dx, y0 + d * dy)
        else:
            place(L[n], d + 1)
            place(R[n], d + 1)
            pos[n] = ((pos[L[n]][0] + pos[R[n]][0]) / 2, y0 + d * dy)
    place(0, 0)
    for n in pos:
        if L[n] != -1:
            for c in (L[n], R[n]):
                f.add(f'<line x1="{pos[n][0]:.3f}" y1="{pos[n][1]:.3f}" x2="{pos[c][0]:.3f}" y2="{pos[c][1]:.3f}" '
                      f'stroke="{f.col("#444444", "tree")}" stroke-width="{0.5 * 25.4 / 72:.3f}"/>')
    for n, (x, y) in pos.items():
        if L[n] == -1:
            s = f"{val[n]:.0f}" if val[n] >= 100 else f"{val[n]:.1f}"
            w = 7.0
            f.rect(x - w / 2, y - 1.7, w, 3.4, G, None, r=0.8, tag="tree")
            f.text(x, y, s, 6.5, color="#FFFFFF", anchor="middle", tag="tree")
        else:
            nm = names[feat[n]]
            if nm.startswith("cat__fiber_class_"):
                assert abs(thr[n] - 0.5) < 1e-9
                s = f"not {nm.split('_')[-1]}?"
            else:
                assert nm == "remainder__Vf"
                s = f"Vf ≤ {thr[n]:.3g}?"
            w = 15.0
            f.rect(x - w / 2, y - 1.7, w, 3.4, ROLE["data"][1], G, 0.5, r=1.7, tag="tree")
            f.text(x, y, s, 6.5, anchor="middle", tag="tree", weight="normal")
    return pos


def main():
    with open(os.path.join(D, "rf_data.json"), encoding="utf-8") as fh:
        rf = json.load(fh)
    with open(os.path.join(D, "rf_E1_tree0.json"), encoding="utf-8") as fh:
        tree = json.load(fh)
    with open(os.path.join(D, "rf_E1_loocv.json"), encoding="utf-8") as fh:
        lo = json.load(fh)
    with open(os.path.join(ROOT, LOO), encoding="utf-8") as fh:
        loo = json.load(fh)
    with open(os.path.join(ROOT, CSV), encoding="utf-8") as fh:
        rows = {r["id"]: r for r in csv.DictReader(fh)}
    with open(os.path.join(ROOT, RUN), encoding="utf-8") as fh:
        a07 = [r for r in json.load(fh)["rows"] if r["id"] == "A07"][0]["log"]
    assert rf["rf_params"] == {"n_estimators": 300, "max_depth": 4, "random_state": 0}
    assert tree["n_estimators"] == 300 and tree["max_depth"] == 4 and lo["matches_saved"]
    assert rf["default_vf"]["CFRP"] == 0.589 and rf["material_db"]["CFRP"] == ["carbon", "epoxy"]
    assert "  source   : ML prediction (group CFRP)" in a07
    assert "  E1=140.5 GPa  E2=8.948 GPa  G12=4.515 GPa  nu12=0.32" in a07
    e1 = loo["E1_GPa"]
    assert (e1["R2"], e1["MAE"], e1["MAE_baseline_mean"]) == (0.44, 21.3263, 33.3075)

    f = Fig("F6", 85.0, "What does the ML model predict, and how far can it be trusted?", out_name="F6_random_forest")

    # 1 Inputs -------------------------------------------------------------------------------------------------------
    f.region(2, 2, 52, 54, "data", 1, "Inputs")
    f.text(37.0, 11.2, "CFRP", 7, anchor="start")
    feats = [("fluent-emoji-flat:thread", "Fibre class", "carbon"),
             ("fluent-emoji-flat:test-tube", "Matrix family", "epoxy"),
             ("fluent-emoji-flat:bar-chart", "Vf", "0.589")]
    for k, (ic, lab, v) in enumerate(feats):
        y = 13.6 + k * 6.4
        f.tag(5.0, y, 29.0, 5.2, "data", ic, lab, size=7.0)
        f.text(37.0, y + 2.6, v, 6.5, family="mono", weight="normal", color=G)
    f.real("json", "inputs of the CFRP group (fibre class, matrix family, default Vf)", rel(os.path.join(D, "rf_data.json")))
    hdr = "material         fibre    Vf    E1"
    lines = [hdr]
    for i in ("1", "4", "5", "7"):
        r = rows[i]
        lines.append(f"{r['material']:<16} {r['fiber_class']:<7} {float(r['Vf']):.2f}  {float(r['E1_GPa']):g}")
    f.code(5.0, 34.0, 46.0, lines, kind="text", size=6.0, role="data", title="training rows (4 of 25)",
           source=CSV, desc="4 training rows of the data set", real_kind="code")
    f.stage_arrow(54.0, 28.0, 60.0)

    # 2 Forest -------------------------------------------------------------------------------------------------------
    f.region(60, 2, 56, 54, "data", 2, "Random forest")
    f.stack(63.0, 11.5, 48.0, 11.0, "data", "fluent-emoji-flat:deciduous-tree", "300 trees", sub="depth 4, per property",
            icon_h=7.5)
    tree_draw(f, tree, 66.6, 29.0, 8.55, 5.0)
    f.text(63.0, 53.0, "tree 1 of 300 (E1, GPa); left = yes", 6.5, color="#444444", weight="normal")
    f.real("plot", "first tree of the E1 forest (splits and leaf values)", rel(os.path.join(D, "rf_E1_tree0.json")))
    f.stage_arrow(116.0, 28.0, 122.0)

    # 3 Prediction ---------------------------------------------------------------------------------------------------
    f.region(122, 2, 51, 54, "data", 3, "Prediction")
    f.block(125, 10.5, 45, 10.5, "data", "fluent-emoji-flat:chart-increasing", "9 properties", sub="mean of 300 trees",
            icon_h=7.0)
    f.code(124.0, 24.5, 47.0, ["source   : ML prediction (group CFRP)", "E1=140.5 GPa  E2=8.948 GPa",
                             "G12=4.515 GPa  nu12=0.32"], kind="text", size=6.0, role="data",
           title="agent log, request A07", source=RUN, desc="ML prediction printed for request A07", real_kind="code")
    f.block(125, 41.5, 45, 11.0, "err", "fluent-emoji-flat:warning", "Warning", sub="for reference only",
            icon_h=7.0)
    f.real("query", "warning printed with ML properties (design.ML_WARNING)", "python/design.py")

    # strip: how far to trust it ---------------------------------------------------------------------------------
    y0, h = 59.0, 24.0
    f.rect(2, y0, 171, h, "#FFFFFF", "#444444", 0.5, r=1.8, tag="strip")
    f.text(4.0, y0 + 3.6, "How far to trust it?", 7.5, tag="strip")
    f.text(4.0, y0 + 7.0, "leave-one-out, 25 materials", 6.5, color="#444444", weight="normal", tag="strip")
    f.text(4.0, y0 + 12.4, "E1 error (MAE)", 7, tag="strip")
    f.mark(5.4, y0 + 16.6, 3.0, True)
    f.text(7.6, y0 + 16.6, f"forest {e1['MAE']:.1f} GPa", 6.5, weight="normal", tag="strip")
    f.mark(5.4, y0 + 20.4, 3.0, False)
    f.text(7.6, y0 + 20.4, f"guess the mean {e1['MAE_baseline_mean']:.1f} GPa", 6.5, weight="normal", tag="fail")
    f.inset(parity_plot(lo), 42.0, y0 + 0.2, 30.0, rel(os.path.join(D, "rf_E1_loocv.json")),
            "LOOCV parity plot, E1", min_pt=6.5)
    f.text(76.0, y0 + 5.0, f"E1: R² = {e1['R2']:.2f}", 7, tag="strip")
    f.text(76.0, y0 + 8.6, "only 25 rows: E1, G12, Xt", 6.5, color="#444444", weight="normal", tag="strip")
    f.text(76.0, y0 + 11.6, "reach R² ≈ 0.3–0.44;", 6.5, color="#444444", weight="normal", tag="strip")
    f.text(76.0, y0 + 14.6, "grey: worse than the mean", 6.5, color="#444444", weight="normal", tag="strip")
    f.inset(r2_plot(loo), 124.0, y0 + 0.2, 46.0, LOO, "LOOCV R2 of the 9 properties", min_pt=6.5)
    f.save()


if __name__ == "__main__":
    main()
