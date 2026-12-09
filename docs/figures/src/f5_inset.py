"""
f5_inset.py - inset of F5: stacking sequences (ply 1 at the bottom) of the demo design problem (IM7/8552,
Nxy = +-40 kN/m, 0.5 m x 0.5 m simply supported, SF 1.5): the proven optimum (24 plies), the quasi-isotropic laminate
with the same 24 plies and the smallest quasi-isotropic laminate that meets the constraints (32 plies), with the
buckling factor lambda (16 x 16 Ritz). Data: data/laminate_buckling.json (data_buckling.py).
Writes build/f5_inset.pdf (included by f5_optimisation.tex).
"""
import json
import os

import figstyle as fs


def main():
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    fs.use(8)
    with open(os.path.join(fs.DATA, "laminate_buckling.json"), encoding="utf-8") as f:
        d = json.load(f)
    qi24 = [0.0, 45.0, -45.0, 90.0] * 3
    qi24 = qi24 + qi24[::-1]
    cols = [("optimum (24)", d["optimum"]["angles_full_ply1_first"], d["optimum"]["lambda_16x16"]),
            ("QI (24)", qi24, d["quasi_isotropic_24_same_thickness"]["lambda_16x16"]),
            ("QI (32)", d["quasi_isotropic"]["angles_full_ply1_first"], d["quasi_isotropic"]["lambda_16x16"])]
    sf = d["problem"]["safety_factor"]
    fig, ax = plt.subplots(figsize=(7.4 * fs.CM, 3.6 * fs.CM))
    h = 0.06                      # drawn thickness of one ply
    for i, (name, angles, lam) in enumerate(cols):
        x0 = i * 1.35
        for k, a in enumerate(angles):
            ax.add_patch(Rectangle((x0, k * h), 0.75, h, facecolor=fs.PLY[int(a)], edgecolor="white", lw=0.25))
        ok = lam >= sf
        ax.text(x0 + 0.375, len(angles) * h + 0.06, f"{name}", ha="center", va="bottom")
        ax.text(x0 + 0.375, -0.08, rf"$\lambda$ = {lam:.2f}", ha="center", va="top",
                color=fs.DATA_ML if ok else fs.ERR)
        ax.text(x0 + 0.375, -0.36, r"$\ge$ 1.5" if ok else r"$<$ 1.5", ha="center", va="top",
                color=fs.DATA_ML if ok else fs.ERR)
    for j, (a, lab) in enumerate([(0, r"0$^\circ$"), (45, r"+45$^\circ$"), (-45, r"$-$45$^\circ$"), (90, r"90$^\circ$")]):
        y = 1.95 - j * 0.28
        ax.add_patch(Rectangle((3.85, y), 0.22, 0.16, facecolor=fs.PLY[a], edgecolor="none"))
        ax.text(4.12, y + 0.08, lab, va="center")
    ax.set_xlim(-0.32, 4.72)
    ax.set_ylim(-0.62, 32 * h + 0.3)
    ax.set_aspect("auto")
    ax.axis("off")
    fig.subplots_adjust(0, 0, 1, 1)
    fig.savefig(os.path.join(fs.SRC, "build", "f5_inset.pdf"))
    plt.close(fig)
    print([(c[0], len(c[1]), round(c[2], 4)) for c in cols])


if __name__ == "__main__":
    main()
