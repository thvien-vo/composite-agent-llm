"""
f7_inset.py - inset of F7: (left) the CS-DSG3 triangles of an 8 x 8 mesh of the plate (the solution uses 64 x 64);
(right) the deflection w (mm) of the 64 x 64 solution. Example: CFRP [0/90]s, 2 mm plies, 200 mm x 200 mm, simply
supported, uniform 0.5 MPa. Data: data/fsdt_plate.npz and fsdt_plate.json (data_fsdt.py, MATLAB).
Writes build/f7_inset.pdf (included by f7_fsdt_fem.tex).
"""
import json
import os

import numpy as np

import figstyle as fs


def main():
    import matplotlib.pyplot as plt
    import matplotlib.tri as mtri
    from matplotlib.colors import LinearSegmentedColormap
    fs.use(8)
    z = np.load(os.path.join(fs.DATA, "fsdt_plate.npz"))
    with open(os.path.join(fs.DATA, "fsdt_plate.json"), encoding="utf-8") as f:
        info = json.load(f)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.4 * fs.CM, 3.3 * fs.CM))
    tri = mtri.Triangulation(z["cx"] * 1e3, z["cy"] * 1e3, z["cel"])
    a1.triplot(tri, color=fs.MECH, lw=0.6)
    a1.set_title("mesh (coarse)", fontsize=8, pad=2)
    cmap = LinearSegmentedColormap.from_list("w", ["white", fs.MECH])
    t2 = mtri.Triangulation(z["x"] * 1e3, z["y"] * 1e3)
    w = np.abs(z["w"]) * 1e3
    cs = a2.tricontourf(t2, w, levels=np.linspace(0, w.max(), 9), cmap=cmap)
    a2.tricontour(t2, w, levels=np.linspace(0, w.max(), 9)[1:], colors="black", linewidths=0.3)
    a2.set_title(rf"$w$, max {info['w_center_mm']:.2f} mm", fontsize=8, pad=2)
    for ax in (a1, a2):
        ax.set_aspect("equal")
        ax.set_xlim(0, 200)
        ax.set_ylim(0, 200)
        ax.set_xticks([0, 200])
        ax.set_yticks([0, 200])
        ax.tick_params(length=2, pad=1)
    a2.set_yticklabels([])
    a1.set_xlabel("mm", labelpad=-6)
    a2.set_xlabel("mm", labelpad=-6)
    fig.subplots_adjust(left=0.09, right=0.99, bottom=0.14, top=0.87, wspace=0.08)
    fig.savefig(os.path.join(fs.SRC, "build", "f7_inset.pdf"))
    plt.close(fig)
    print(round(float(w.max()), 4), cs.levels[-1])


if __name__ == "__main__":
    main()
