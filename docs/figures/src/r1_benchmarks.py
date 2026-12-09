"""
r1_benchmarks.py - R1: reproduction of the classic laminate buckling benchmarks (Task 5).
Source: deliverables/autorun_20261209/benchmarks/benchmarks.json (tests/benchmarks/run_benchmarks.py, 63/63 checks).
  - published_designs: designs printed in [T] (Le Riche & Haftka problems LH-A..LH-D as tabulated in the thesis
    cited in the Task 5 report), re-evaluated with the closed-form buckling and strain model of the paper;
    relative difference to the printed lambda_b, lambda_cs (or lambda_cr when only that is printed).
  - exact_optima: optimum of the full enumeration against the best published value.
y axis: |relative difference| in % (log scale); values below 1e-6 % are drawn at 1e-6 % (open marker).
Grey band: one unit of the last printed digit (0.01 / lambda), i.e. the resolution of the printed table.
"""
import json
import math
import os

import figstyle as fs

SRC = os.path.join(fs.ROOT, "deliverables", "autorun_20261209", "benchmarks", "benchmarks.json")
FLOOR = 1e-6


def main():
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    fs.use(8)
    with open(SRC, encoding="utf-8") as f:
        b = json.load(f)
    pts = []          # (x, kind, rel %, case)
    x, ticks, groups, last = 0, [], [], None
    for d in b["published_designs"]:
        case = d["case"]
        if case != last:
            if last is not None:
                x += 0.8
            groups.append([case, x, x])
            last = case
        for kind, key, pkey in (("b", "lambda_b", "printed_lambda_b"), ("cs", "lambda_cs", "printed_lambda_cs"),
                                ("cr", "lambda_cr", "printed_lambda_cr")):
            if d.get(pkey) is not None:
                rel = 100 * abs(d[key] - d[pkey]) / d[pkey]
                pts.append((x, kind, rel, case, 100 * 0.01 / d[pkey]))
        groups[-1][2] = x
        x += 1
    x += 1.0
    xo = x
    for i, d in enumerate(b["exact_optima"]):
        pts.append((xo + i, "opt", 100 * abs(d["rel_diff_vs_published"]), d["case"],
                    100 * 0.01 / d["published_best"]))
    fig, ax = plt.subplots(figsize=(fs.W1, 5.4 * fs.CM))
    style = {"b": ("o", fs.MECH, r"$\lambda_{\mbox{\scriptsize b}}$"),
             "cs": ("s", fs.LLM, r"$\lambda_{\mbox{\scriptsize cs}}$"),
             "cr": ("D", fs.DATA_ML, r"$\lambda_{\mbox{\scriptsize cr}}$"),
             "opt": ("*", fs.PY, "exact optimum")}
    for xx, kind, rel, case, res in pts:
        m, c, _ = style[kind]
        ax.fill_between([xx - 0.4, xx + 0.4], [FLOOR] * 2, [res] * 2, color="#dddddd", lw=0, zorder=0)
        y = max(rel, FLOOR)
        ax.plot(xx + {"b": -0.15, "cs": 0.15, "cr": 0.0, "opt": 0.0}[kind], y, m, ms=7 if kind == "opt" else 4,
                mfc=c if rel >= FLOOR else "white", mec=c, mew=1.0, zorder=3)
    ax.axhline(1.0, color=fs.ERR, ls="--", lw=1.0)
    ax.text(-0.5, 1.25, r"tolerance 1\,\%", color=fs.ERR, ha="left", va="bottom")
    ax.set_yscale("log")
    ax.set_ylim(5e-7, 4)
    # powers of ten written with a 7 pt exponent (\scriptsize; the default superscript would be 6 pt)
    from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator
    ax.yaxis.set_major_locator(FixedLocator([1e-6, 1e-4, 1e-2, 1.0]))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.yaxis.set_major_formatter(FuncFormatter(
        lambda v, _: r"$10$\raisebox{0.8ex}{\scriptsize $" + f"{round(math.log10(v)):d}" + "$}"))
    ax.set_ylabel(r"$|$relative difference$|$ (\%)")
    tick_x = [(g[1] + g[2]) / 2 for g in groups] + [xo + i for i in range(len(b["exact_optima"]))]
    tick_l = [g[0] for g in groups] + [d["case"][-1] for d in b["exact_optima"]]
    ax.set_xticks(tick_x)
    ax.set_xticklabels(tick_l)
    ax.tick_params(axis="x", length=0)
    ax.set_xlim(-0.8, xo + len(b["exact_optima"]) - 0.2)
    ax.axvline(xo - 1.0, color="#999999", lw=0.6)
    ax.text((groups[0][1] + groups[-1][2]) / 2, -0.17, "designs printed in the reference", ha="center",
            va="top", transform=ax.get_xaxis_transform())
    ax.text(xo + 3.4, -0.17, "exact optima", ha="right", va="top", transform=ax.get_xaxis_transform())
    for xx, kind, rel, case, _ in pts:
        if rel > 1e-3:
            lab = f"{rel:.3f}" + r"\,\%"
            ax.annotate(lab if kind != "opt" else "+" + lab, (xx, rel),
                        xytext=(-4 if kind == "opt" else 5, 0), textcoords="offset points",
                        ha="right" if kind == "opt" else "left", va="center")
    hand = [Line2D([], [], ls="", marker=style[k][0], mfc=style[k][1], mec=style[k][1], ms=6 if k == "opt" else 4,
                   label=style[k][2]) for k in ("b", "cs", "cr", "opt")]
    hand.append(plt.Rectangle((0, 0), 1, 1, color="#dddddd", label="printed resolution"))
    ax.legend(handles=hand, loc="lower left", bbox_to_anchor=(-0.02, 1.0), ncol=3, handlelength=1.0,
              columnspacing=0.6, borderaxespad=0.2)
    fig.tight_layout(pad=0.3)
    big = [(case, kind, round(rel, 4)) for _, kind, rel, case, _ in pts if rel > 1e-3]
    print(fs.save(fig, "R1_classic_benchmarks"), "points:", len(pts), "above 1e-3 %:", big,
          "max other:", max(rel for _, _, rel, _, _ in pts if rel <= 1e-3))


if __name__ == "__main__":
    main()
