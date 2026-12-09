"""
F5 design / optimisation (figures_v3).
Question: how does the agent find the optimal stacking sequence, and how does it prove it?

Real content and sources:
- goals and constraints: python/design.py (objectives min_plies / max_stiffness, EXACT_TIME_LIMIT = 30.0 s,
  "exact search (branch and bound with proven bounds)", GA + local search when the exact search does not finish,
  status "not proven optimal"); deliverables/autorun_20261209/04_max_stiffness.md, table "Phát biểu bài toán":
  constraints strength reserve factor (min Max Stress, Tsai-Wu) >= 1.5 and lambda >= 1.5 (the max-stiffness statement
  is still waiting for the supervisor's approval, as the report says)
- demo request and its log: deliverables/autorun_20261209/final/demo_design.txt (IM7/8552, Nxy = 40 kN/m checked for
  +Nxy and -Nxy, 0.5 m x 0.5 m simply supported, SF 1.5, layup rules; exact search optimal in 1.6 s; MATLAB
  clt_engine.m strength PASS, largest relative difference 2.5e-15; sine-series Ritz 1.699 vs polynomial Ritz 1.698
  (+0.05 %); smallest quasi-isotropic laminate meeting the constraints = 32 plies, 25.0 % fewer plies)
- optimum and quasi-isotropic laminates: docs/figures/src/data/laminate_buckling.json (optimum.angles_full_ply1_first,
  lambda_16x16 = 1.698; quasi_isotropic_24_same_thickness.lambda_16x16 = 1.315)
- buckling modes (16 x 16 Ritz, normalised): docs/figures/src/data/buckling_modes.npz (W_opt, W_qi24)
- GA convergence: docs/figures/src/data/ga_C7_t0125_N24_seed0.json (case C7: Nx = -10, Nxy = 5 kN/m, 24 plies of
  0.125 mm, plain GA, seed 0, 10 005 designs; best lambda_8x8 per generation; exact optimum 2.8798; first reached at
  generation 123, 3383 designs = checks.stored_hit_evals); made by poster_scripts/run_ga_c7_seed0.py
"""
import json
import os

import numpy as np
from matplotlib.colors import LinearSegmentedColormap

import insets_v3 as iv
from schem import Fig, PLY, ROLE, ROOT, rel

SRC = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(SRC, "data")
LOG = "deliverables/autorun_20261209/final/demo_design.txt"
M = ROLE["mech"][0]


def ga_plot(ga):
    fig = iv.start(40, 27)
    ax = fig.add_axes([0.2, 0.26, 0.76, 0.7])
    b = ga["best_by_generation"]
    ev = np.array([r["evals"] for r in b])
    lam = np.array([r["lambda_8x8"] for r in b])
    opt = ga["optimum_lambda_8x8_exact"]
    ax.step(ev / 1000, lam, where="post", color=M, lw=1.0)
    ax.axhline(opt, color=iv.TEXT, lw=0.6, ls=(0, (3, 2)))
    hit = ga["checks"]["stored_hit_evals"]
    ax.plot([hit / 1000], [opt], "o", ms=3.0, color=M, mec=iv.TEXT, mew=0.4)
    ax.text(10.0, opt - 0.012, "exact optimum", ha="right", va="top", fontsize=6.5)
    ax.set_xlim(0, 10.2)
    ax.set_ylim(2.64, 2.91)
    ax.set_yticks([2.7, 2.8, 2.9])
    ax.set_xlabel(r"designs evaluated ($\times 10^3$)")
    ax.set_ylabel(r"best $\lambda$")
    ax.tick_params(labelsize=6.5)
    return iv.svg(fig)


def mode_plot(z, key):
    fig = iv.start(19, 15)
    ax = fig.add_axes([-0.12, -0.14, 1.24, 1.3], projection="3d")
    cmap = LinearSegmentedColormap.from_list("mech", ["#FFFFFF", M])
    s = 4
    X, Y, W = z["X"][::s, ::s], z["Y"][::s, ::s], z[key][::s, ::s]
    ax.plot_surface(X, Y, W, facecolors=cmap(np.clip(W, 0, 1)), shade=False, linewidth=0.15,
                    edgecolor=ROLE["mech"][3], antialiased=False, rstride=1, cstride=1)
    ax.view_init(elev=28, azim=-55)
    ax.set_box_aspect((1, 1, 0.45))
    ax.set_axis_off()
    return iv.svg(fig)


def main():
    with open(os.path.join(D, "laminate_buckling.json"), encoding="utf-8") as f:
        lb = json.load(f)
    with open(os.path.join(D, "ga_C7_t0125_N24_seed0.json"), encoding="utf-8") as f:
        ga = json.load(f)
    z = np.load(os.path.join(D, "buckling_modes.npz"))
    with open(os.path.join(ROOT, LOG), encoding="utf-8") as f:
        log = f.read()
    for s in ("search   : exact search optimal (1.6 s)", "24 plies (3 mm)  ->  proven optimum (exact search)",
              "check MATLAB clt_engine.m (strength): PASS  (largest relative difference Python/MATLAB 2.5e-15)",
              "sine-series Ritz 1.699 vs independent polynomial Ritz 1.698 -> difference +0.05 %",
              "= 32 plies -> this design has 25.0 % fewer plies"):
        assert s in log, s
    opt, qi24 = lb["optimum"], lb["quasi_isotropic_24_same_thickness"]
    assert opt["n_plies"] == 24 and opt["design_search_status"] == "optimal"
    assert round(opt["lambda_16x16"], 2) == 1.70 and round(qi24["lambda_16x16"], 2) == 1.32
    assert ga["checks"]["stored_hit_evals"] == 3383 and ga["first_generation_at_optimum"] == 123

    f = Fig("F5", 85.0, "How does the agent find the optimal stacking sequence, and how does it prove it?",
            out_name="F5_optimisation")
    LB = rel(os.path.join(D, "laminate_buckling.json"))

    # 1 Goal ---------------------------------------------------------------------------------------------------------
    f.region(2, 2, 37, 81, "mech", 1, "Goal")
    f.block(5, 10.5, 31, 11.5, "mech", "fluent-emoji-flat:feather", "Lightest", sub="fewest plies", icon_h=7.5)
    f.block(5, 25.0, 31, 11.5, "mech", "fluent-emoji-flat:flexed-biceps", "Stiffest", sub="max λ, N fixed",
            icon_h=7.5)
    f.math(20.5, 46.0, r"\begin{aligned}&\min\ N\ \ \text{or}\ \ \max\ \lambda\\[1pt]"
                       r"\text{s.t. }&RF\ge 1.5\\[1pt]&\lambda\ge 1.5\end{aligned}", size=8.6, source="python/design.py",
           desc="problem statement: min N or max lambda s.t. RF >= 1.5, lambda >= 1.5")
    f.text(5.0, 56.4, "RF: strength reserve factor", 6.5, color="#444444", weight="normal")
    f.text(5.0, 61.0, "Layup rules", 7, tag="text")
    for k, s in enumerate(["symmetric, balanced", "≥ 10 % per angle", "≤ 4 same plies in a row",
                           "angles 0, ±45, 90"]):
        f.text(5.0, 64.6 + k * 2.9, s, 6.5, color="#444444", weight="normal")
    f.text(5.0, 77.6, "IM7/8552, Nxy = ±40 kN/m", 6.5, color="#444444", weight="normal", italic=True)
    f.real("query", "demo request: IM7/8552, Nxy = 40 kN/m, layup rules", LOG)
    f.stage_arrow(39.0, 30.0, 45.0)

    # 2 Search -------------------------------------------------------------------------------------------------------
    f.region(45, 2, 44, 81, "mech", 2, "Search")
    ex = f.block(48, 10.5, 38, 12.0, "mech", "fluent-emoji-flat:magnifying-glass-tilted-right", "Exact search",
                 sub="branch and bound", icon_h=8.0)
    gab = f.block(48, 31.0, 38, 12.0, "mech", "fluent-emoji-flat:dna", "GA + local search", sub="“not proven”",
                  icon_h=8.0)
    f.tool([ex.anchor("s"), gab.anchor("n")], "mech", label="> 30 s", at=(ex.cx, 26.75), mono=True)
    f.text(48.0, 48.8, "GA run, case C7, seed 0", 7, tag="text")
    f.inset(ga_plot(ga), 47.0, 50.5, 40.0, rel(os.path.join(D, "ga_C7_t0125_N24_seed0.json")),
            "GA convergence, case C7, seed 0", min_pt=6.5)
    f.stage_arrow(89.0, 30.0, 95.0)

    # 3 Check --------------------------------------------------------------------------------------------------------
    f.region(95, 2, 37, 81, "py", 3, "Check")
    f.block(98, 10.5, 31, 11.5, "py", "fluent-emoji-flat:abacus", "Strength", sub="PASS", icon_h=7.5,
            logo="skill-icons:matlab-light")
    f.block(98, 25.0, 31, 11.5, "py", "fluent-emoji-flat:straight-ruler", "Buckling", sub="2 Ritz models",
            icon_h=7.5)
    f.block(98, 39.5, 31, 11.5, "py", "fluent-emoji-flat:balance-scale", "vs QI", sub="same 24 plies",
            icon_h=7.5)
    f.real("log", "checks of the demo design: MATLAB PASS, Ritz 1.699 vs 1.698, QI 32 plies", LOG)
    for k, (key, lam, ok) in enumerate([("W_opt", opt["lambda_16x16"], True),
                                        ("W_qi24", qi24["lambda_16x16"], False)]):
        x = 97.0 + k * 17.0
        f.inset(mode_plot(z, key), x, 55.0, 16.5, rel(os.path.join(D, "buckling_modes.npz")),
                f"first buckling mode, {'optimum' if ok else 'QI'} 24 plies", min_pt=None)
        f.text(x + 8.25, 70.2, "optimum" if ok else "QI", 7, anchor="middle")
        f.math(x + 6.6, 74.4, rf"\lambda = {lam:.2f}", size=7.5, source=LB,
               desc=f"lambda_16x16 {'optimum' if ok else 'QI 24'}")
        f.mark(x + 13.6, 74.4, 3.0, ok)
    f.text(113.5, 79.4, "λ ≥ 1.5 needed", 6.5, color="#444444", weight="normal", anchor="middle")
    f.stage_arrow(132.0, 30.0, 138.0)

    # 4 Result -------------------------------------------------------------------------------------------------------
    f.region(138, 2, 35, 81, "mech", 4, "Result")
    ang = [int(a) for a in opt["angles_full_ply1_first"]]
    f.laminate(141.0, 11.0, 11.0, 33.6, ang, vertical=True, gap=0.18, source=LB)
    for k, (a, lab) in enumerate([(0, "0°"), (45, "+45°"), (-45, "−45°"), (90, "90°")]):
        yy = 12.0 + k * 4.4
        f.rect(155.0, yy, 3.0, 3.0, PLY[a], tag=f"ply:{a}")
        f.text(159.2, yy + 1.5, lab, 6.5, weight="normal")
    f.text(155.0, 31.8, "ply 1", 6.5, color="#444444", weight="normal")
    f.text(155.0, 34.8, "at bottom", 6.5, color="#444444", weight="normal")
    f.text(141.0, 49.0, "24 plies", 8.5)
    f.text(141.0, 52.6, "proven optimum", 7, color="#444444", weight="normal")
    f.text(141.0, 55.6, "exact search, 1.6 s", 6.5, color="#444444", weight="normal")
    f.code(141.0, 59.0, 29.0, ["[-45/45_2/-45/45/", " -45_2/45/90/0_2/90]s"], kind="text", size=6.2, role="mech",
           source=LB, desc="optimum stacking sequence (notation)", real_kind="code")
    f.math(155.5, 71.6, r"\lambda = 1.70 \ge 1.5", size=8.0, source=LB, desc="lambda_16x16 of the optimum")
    f.text(155.5, 77.6, "25 % fewer plies than QI", 6.5, color="#444444", weight="normal", anchor="middle")
    f.save()


if __name__ == "__main__":
    main()
