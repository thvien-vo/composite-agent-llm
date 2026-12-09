"""
f1_inset.py - inset of F1: first buckling mode w/w_max of the proven 24-ply optimum of the demo design problem
(IM7/8552, Nxy = +-40 kN/m, 0.5 m x 0.5 m simply supported; 16 x 16 Ritz terms), data/buckling_modes.npz and
data/laminate_buckling.json (data_buckling.py). Writes build/f1_inset.pdf (included by f1_overview.tex).
"""
import json
import os

import numpy as np

import figstyle as fs


def main():
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    fs.use(9)
    z = np.load(os.path.join(fs.DATA, "buckling_modes.npz"))
    with open(os.path.join(fs.DATA, "laminate_buckling.json"), encoding="utf-8") as f:
        lam = json.load(f)["optimum"]["mode_lambda"]
    cmap = LinearSegmentedColormap.from_list("mech", [fs.LLM, "white", fs.MECH])
    fig, ax = plt.subplots(figsize=(2.6 * fs.CM, 2.6 * fs.CM))
    ax.contourf(z["X"], z["Y"], z["W_opt"], levels=np.linspace(-1, 1, 17), cmap=cmap)
    ax.contour(z["X"], z["Y"], z["W_opt"], levels=np.linspace(-1, 1, 9), colors="black", linewidths=0.3)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(True)
        s.set_linewidth(0.8)
    fig.subplots_adjust(0.01, 0.01, 0.99, 0.99)
    fig.savefig(os.path.join(fs.SRC, "build", "f1_inset.pdf"))
    plt.close(fig)
    print("lambda", lam)


if __name__ == "__main__":
    main()
