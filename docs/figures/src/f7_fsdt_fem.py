"""
F7 FSDT plate (figures_v3).
Question: when is FSDT-FEM needed, and how accurate is it?

Real content and sources:
- kinematics and shear factor: python/fsdt.py docstring "u(z) = u0 + z phi_x; gamma_xz = w,x + phi_x", K_SHEAR = 5/6;
  matlab/fsdt/csdsg3_laminate_plate.m line 19 (5 dofs per node u, v, w, phi_x, phi_y)
- element: CS-DSG3, adapted from the CS-DSG3 code of Dr. Nguyễn Sỹ Ngọc (matlab/fsdt/csdsg3_source/NOTICE.md)
- example plate and fields: docs/figures/src/data/fsdt_plate.json and fsdt_plate.npz (made by data_fsdt.py with
  plate.solve): CFRP [0/90]s, 2 mm plies, 200 mm x 200 mm, simply supported, uniform 0.5 MPa, a/h = 25, mesh 64 x 64,
  20 349 unknowns, w_max 1.823 mm, Navier check +0.059 %, w / w_CLT - 1 = 4.51 %; 8 x 8 triangles for the drawing
- validation: deliverables/autorun_20261209/fsdt/fsdt_validation.json (60/60 checks; fem_vs_navier errors per mesh,
  a/h = 10; clt_limit: Navier FSDT / CLT - 1 for a/h = 4 ... 10000); report 06_fsdt_fem.md section 6c
- thick-plate limit a/h < 20: python/plate.py line 419 ("below about 20 the transverse shear matters") and line 736
  (printed "(thick: transverse shear matters)" when a/h < 20); the shaded band of the strip plot ends at 20
"""
import json
import os

import matplotlib.tri as mtri
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

import insets_v3 as iv
from schem import Fig, ROLE, ROOT, rel

SRC = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(SRC, "data")
VAL = "deliverables/autorun_20261209/fsdt/fsdt_validation.json"
M, P = ROLE["mech"][0], ROLE["py"][0]


def contour_plot(z):
    fig = iv.start(42, 27)
    ax = fig.add_axes([0.03, 0.05, 0.62, 0.9])
    cax = fig.add_axes([0.7, 0.12, 0.05, 0.76])
    x, y, w = z["x"] * 1000, z["y"] * 1000, z["w"] * 1000
    cmap = LinearSegmentedColormap.from_list("mech", ["#FFFFFF", M])
    tri = mtri.Triangulation(x, y)
    cs = ax.tricontourf(tri, w, levels=np.linspace(0, 1.9, 11), cmap=cmap)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(True)
        s.set_color(iv.TEXT)
        s.set_linewidth(0.6)
    cb = fig.colorbar(cs, cax=cax, ticks=[0, 0.5, 1.0, 1.5])
    cb.outline.set_linewidth(0.5)
    cb.ax.tick_params(labelsize=6.5, width=0.5, length=1.5)
    cb.set_label(r"$w$ (mm)", fontsize=6.5, labelpad=1.5)
    return iv.svg(fig)


def conv_plot(val):
    fig = iv.start(30, 27)
    ax = fig.add_axes([0.3, 0.27, 0.66, 0.68])
    for load, col, mk in (("uniform", M, "o"), ("sine", P, "s")):
        r = [e for e in val["fem_vs_navier"] if e["a_h"] == 10 and e["load"] == load]
        ax.loglog([e["mesh"] for e in r], [abs(e["err_w"]) * 100 for e in r], marker=mk, ms=2.6, lw=0.9,
                  color=col, label=load)
    ax.set_xticks([4, 16, 64], ["4", "16", "64"])
    ax.minorticks_off()
    ax.set_yticks([0.1, 1, 10], ["0.1", "1", "10"])
    ax.set_xlabel("cells per side")
    ax.set_ylabel(r"error in $w$ (\%)")
    ax.legend(fontsize=6.5, frameon=False, loc="upper right", handlelength=1.2, borderaxespad=0.1,
              handletextpad=0.3, labelspacing=0.2)
    ax.tick_params(labelsize=6.5)
    return iv.svg(fig)


def clt_plot(val):
    fig = iv.start(46, 21)
    ax = fig.add_axes([0.22, 0.33, 0.74, 0.62])
    r = [e for e in val["clt_limit"] if "navier_fsdt" in e and e["rel_diff"] > 1e-5]
    ax.loglog([e["a_h"] for e in r], [e["rel_diff"] * 100 for e in r], marker="o", ms=2.6, lw=0.9, color=M)
    ax.axvspan(3, 20, color=ROLE["mech"][1], lw=0)
    ax.text(7.8, 0.004, "thick", ha="center", va="bottom", fontsize=6.5, color=iv.TEXT)
    ax.set_xlim(3, 1500)
    ax.set_xticks([4, 10, 100, 1000], ["4", "10", "100", "1000"])
    ax.set_yticks([0.01, 1, 100], ["0.01", "1", "100"])
    ax.minorticks_off()
    ax.set_xlabel(r"$a/h$")
    ax.set_ylabel(r"$w/w_{\mathrm{CLT}}-1$ (\%)")
    ax.tick_params(labelsize=6.5)
    return iv.svg(fig)


def main():
    with open(os.path.join(D, "fsdt_plate.json"), encoding="utf-8") as fh:
        ex = json.load(fh)
    z = np.load(os.path.join(D, "fsdt_plate.npz"))
    with open(os.path.join(ROOT, VAL), encoding="utf-8") as fh:
        val = json.load(fh)
    assert val["n_checks"] == 60 and val["n_failed"] == 0 and "k = 5/6" in val["material"]
    assert ex["n_dof"] == 20349 and ex["mesh"] == [64, 64] and ex["a_h"] == 25.0 and ex["check"]["pass"]
    with open(os.path.join(ROOT, "python/fsdt.py"), encoding="utf-8") as fh:
        src = fh.read()
    assert "u(z) = u0 +\nz phi_x" in src and "K_SHEAR = 5.0 / 6.0" in src
    lim = {e["a_h"]: e["rel_diff"] for e in val["clt_limit"] if "navier_fsdt" in e}
    f10k = [e for e in val["clt_limit"] if e["a_h"] == 10000 and "fem_vs_clt" in e][0]["fem_vs_clt"]
    assert round(f10k * 100, 2) == 0.18

    f = Fig("F7", 85.0, "When is FSDT-FEM needed, and how accurate is it?", out_name="F7_fsdt_fem")
    PJ = rel(os.path.join(D, "fsdt_plate.json"))

    # 1 Model --------------------------------------------------------------------------------------------------------
    f.region(2, 2, 37, 57, "mech", 1, "Model")
    f.block(5, 10.5, 31, 10.5, "mech", "fluent-emoji-flat:triangular-ruler", "Plate", sub="simply supported",
            icon_h=7.0)
    f.block(5, 24.0, 31, 10.5, "mech", "fluent-emoji-flat:down-arrow", "Pressure", sub="uniform or sine",
            icon_h=7.0)
    f.math(20.5, 42.6, r"\begin{aligned}u&=u_0+z\,\varphi_x\\[1pt]\kappa&=5/6\end{aligned}", size=8.6,
           source="python/fsdt.py", desc="FSDT kinematics u = u0 + z phi_x and shear factor 5/6")
    f.text(5.0, 51.4, "example: CFRP [0/90]s,", 6.5, color="#444444", weight="normal")
    f.text(5.0, 54.4, "200 × 200 mm, a/h = 25", 6.5, color="#444444", weight="normal")
    f.real("query", "example plate: CFRP [0/90]s, 200 x 200 mm, uniform 0.5 MPa, a/h = 25", PJ)
    f.stage_arrow(39.0, 30.0, 45.0)

    # 2 Mesh ---------------------------------------------------------------------------------------------------------
    f.region(45, 2, 38, 57, "mech", 2, "Mesh")
    f.block(48, 10.5, 32, 10.5, "mech", "fluent-emoji-flat:spider-web", "CS-DSG3", sub="5 DOF per node",
            icon_h=7.0)
    x0, y0, s = 51.0, 24.5, 26.0
    cx, cy = z["cx"] / z["cx"].max() * s, z["cy"] / z["cy"].max() * s
    for t in z["cel"]:
        pts = " ".join(f"{x0 + cx[i]:.3f},{y0 + s - cy[i]:.3f}" for i in t)
        f.add(f'<polygon points="{pts}" fill="{f.col(ROLE["mech"][1], "mesh")}" stroke="{f.col(M, "mesh")}" '
              f'stroke-width="{0.4 * 25.4 / 72:.3f}" stroke-linejoin="round"/>')
    f.real("plot", "8 x 8 CS-DSG3 mesh (drawing of the 64 x 64 solution mesh)", rel(os.path.join(D, "fsdt_plate.npz")))
    f.text(48.0, 53.4, "8 × 8 shown, 64 × 64 solved", 6.5, color="#444444", weight="normal")
    f.text(48.0, 56.4, "CS-DSG3 by Dr. Nguyễn Sỹ Ngọc", 6, color="#444444", weight="normal", italic=True)
    f.stage_arrow(83.0, 30.0, 89.0)

    # 3 Solve --------------------------------------------------------------------------------------------------------
    f.region(89, 2, 47, 57, "mech", 3, "Solve")
    f.block(92, 10.5, 41, 10.5, "mech", "fluent-emoji-flat:gear", "FEM solve", sub=f"{ex['n_dof']:,} unknowns",
            icon_h=7.0, logo="skill-icons:matlab-light")
    f.block(92, 24.0, 41, 10.5, "py", "fluent-emoji-flat:abacus", "ABD, stresses", sub="and Navier check",
            icon_h=7.0, logo="logos:python")
    f.inset(contour_plot(z), 93.0, 36.2, 34.5, rel(os.path.join(D, "fsdt_plate.npz")),
            "deflection w of the example plate, 64 x 64 mesh", min_pt=6.5)
    f.stage_arrow(136.0, 30.0, 142.0)

    # 4 Validate -----------------------------------------------------------------------------------------------------
    f.region(142, 2, 31, 57, "py", 4, "Validate")
    f.block(145, 10.5, 25, 14.0, "py", "fluent-emoji-flat:balance-scale", "vs Navier", sub="60/60 checks",
            layout="top", icon_h=5.0)
    f.text(145.0, 28.2, "a/h = 10", 7)
    f.inset(conv_plot(val), 143.0, 29.2, 29.0, VAL, "mesh convergence of w vs Navier, a/h = 10", min_pt=6.5)
    f.text(145.0, 56.6, "64 × 64: ≤ 0.12 %", 6.5, color="#444444", weight="normal")

    # strip: when is FSDT needed ----------------------------------------------------------------------------------
    y0s, h = 62.0, 21.0
    f.rect(2, y0s, 171, h, "#FFFFFF", "#444444", 0.5, r=1.8, tag="strip")
    f.text(4.0, y0s + 3.6, "When is FSDT needed?", 7.5, tag="strip")
    f.text(4.0, y0s + 7.0, "extra deflection from transverse", 6.5, color="#444444", weight="normal", tag="strip")
    f.text(4.0, y0s + 10.0, "shear, Navier FSDT vs CLT", 6.5, color="#444444", weight="normal", tag="strip")
    f.text(4.0, y0s + 14.6, "thick plate (a/h < 20): shear matters", 6.5, tag="strip")
    f.text(4.0, y0s + 18.2, "thin plate: CLT is enough", 6.5, tag="strip")
    f.inset(clt_plot(val), 50.0, y0s + 0.2, 46.0, VAL, "w / w_CLT - 1 versus a/h (Navier FSDT)", min_pt=6.5)
    rows = [(f"a/h = 10:  +{lim[10] * 100:.0f} %", "thick"),
            (f"a/h = 25:  +{ex['shear_pct']:.1f} %  (example)", "FEM"),
            (f"a/h = 100:  +{lim[100] * 100:.2f} %", "thin")]
    for k, (s1, _) in enumerate(rows):
        f.text(102.0, y0s + 4.6 + k * 3.6, s1, 7, tag="strip")
    f.text(102.0, y0s + 16.0, "no shear locking: FEM / CLT − 1 = 0.18 %", 6.5, color="#444444", weight="normal",
           tag="strip")
    f.text(102.0, y0s + 19.0, "at a/h = 10 000 (64 × 64 mesh)", 6.5, color="#444444", weight="normal", tag="strip")
    f.real("code", "thick-plate limit a/h < 20 (plate.py)", "python/plate.py")
    f.real("count", "w/w_CLT - 1 at a/h 10, 25 (example), 100; FEM/CLT - 1 at 10000",
           [VAL, PJ])
    f.save()


if __name__ == "__main__":
    main()
