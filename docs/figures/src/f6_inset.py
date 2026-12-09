"""
f6_inset.py - inset of F6: leave-one-out error of the 9 random forests (python/model/loocv_results.json, copied in
data/rf_data.json by data_rf.py): MAE of the forest divided by the MAE of the mean of the training rows.
Below 1: better than the mean; above 1: worse. Writes build/f6_inset.pdf (included by f6_random_forest.tex).
"""
import json
import os

import figstyle as fs

LAB = {"E1_GPa": r"$E_1$", "E2_GPa": r"$E_2$", "G12_GPa": r"$G_{12}$", "nu12": r"$\nu_{12}$", "Xt_MPa": r"$X_t$",
       "Xc_MPa": r"$X_c$", "Yt_MPa": r"$Y_t$", "Yc_MPa": r"$Y_c$", "S_MPa": r"$S$"}


def main():
    import matplotlib.pyplot as plt
    fs.use(8)
    with open(os.path.join(fs.DATA, "rf_data.json"), encoding="utf-8") as f:
        d = json.load(f)["loocv"]
    keys = list(LAB)
    ratio = [d[k]["MAE"] / d[k]["MAE_baseline_mean"] for k in keys]
    fig, ax = plt.subplots(figsize=(7.4 * fs.CM, 2.9 * fs.CM))
    cols = [fs.DATA_ML if r < 1 else fs.ERR for r in ratio]
    ax.bar(range(len(keys)), ratio, 0.65, color=cols, alpha=0.45, edgecolor=cols, lw=1.0)
    ax.axhline(1.0, color="black", lw=0.8, ls="--")
    for i, r in enumerate(ratio):
        ax.text(i, r + 0.03, f"{r:.2f}", ha="center", va="bottom")
    ax.set_xticks(range(len(keys)))
    ax.set_xticklabels([LAB[k] for k in keys])
    ax.tick_params(axis="x", length=0)
    ax.set_ylim(0, 1.45)
    ax.set_yticks([0, 0.5, 1.0])
    ax.set_yticklabels(["0", "0.5", "1"])
    ax.set_ylabel("error ratio")
    fig.tight_layout(pad=0.1)
    fig.savefig(os.path.join(fs.SRC, "build", "f6_inset.pdf"))
    plt.close(fig)
    print({k: round(r, 3) for k, r in zip(keys, ratio)})


if __name__ == "__main__":
    main()
