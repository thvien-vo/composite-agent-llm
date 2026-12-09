"""
r4_stiffness.py - R4: stiffest laminate (objective max_stiffness) against the quasi-isotropic laminate [0/45/-45/90]_ks
with the same ply count N, IM7/8552, 0.5 m x 0.5 m simply supported plate, SF 1.5, 8 load cases x 2 ply thicknesses.
Source: deliverables/optimization/stiffness_step2/results.csv (columns "vs QI (%)", "vs QI meaning", "status",
"objective", "N (-)"), the targets used by the Task 4 agent checks. Load cases that can buckle the plate: increase of
the buckling factor lambda (16 x 16 Ritz); tension only: decrease of the in-plane compliance c = N^T A^-1 N.
C8 (very large load) has no QI laminate that meets the constraints with the same N and is not drawn.
The problem statement of max_stiffness is still awaiting the supervisor's approval (Task 4 report).
"""
import csv
import os

import figstyle as fs

CSV = os.path.join(fs.ROOT, "deliverables", "optimization", "stiffness_step2", "results.csv")


def rows():
    with open(CSV, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["vs QI (%)"].strip():
                yield r


def main():
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch
    fs.use(8)
    rs = list(rows())
    cases = []
    for r in rs:
        if r["case"] not in cases:
            cases.append(r["case"])
    fig, ax = plt.subplots(figsize=(fs.W1, 5.6 * fs.CM))
    w = 0.38
    for r in rs:
        i = cases.index(r["case"])
        j = 0 if abs(float(r["t (mm)"]) - 0.125) < 1e-9 else 1
        x = i + (j - 0.5) * w
        v = float(r["vs QI (%)"])
        lam = r["objective"].strip() == "max lambda"
        col = fs.MECH if lam else fs.LLM
        proven = r["status"].lower().startswith("proven")
        ax.bar(x, v, w * 0.9, color=col, alpha=0.5 if j == 0 else 1.0, edgecolor=col, linewidth=1.2,
               hatch=None if proven else "////")
        ax.text(x, v + 2, f"{v:.1f}" + ("" if proven else r"\raisebox{0.8ex}{\scriptsize $\ast$}"), ha="center", va="bottom", rotation=90)
    ax.set_xticks(range(len(cases)))
    ax.set_xticklabels(cases)
    ax.set_xlabel("load case")
    ax.set_ylabel(r"improvement over QI, same $N$ (\%)")
    ax.set_ylim(0, 128)
    ax.set_xlim(-0.6, len(cases) - 0.4)
    leg = [Patch(facecolor=fs.MECH, alpha=0.8, edgecolor=fs.MECH, label=r"increase of $\lambda_{\mbox{\scriptsize cr}}$"),
           Patch(facecolor=fs.LLM, alpha=0.8, edgecolor=fs.LLM, label=r"decrease of compliance $c$"),
           Patch(facecolor="#cccccc", edgecolor="#999999", label=r"light: $t = 0.125$ mm"),
           Patch(facecolor="#777777", edgecolor="#555555", label=r"dark: $t = 0.183$ mm")]
    ax.legend(handles=leg, loc="lower left", bbox_to_anchor=(-0.02, 1.0), ncol=2, handlelength=1.2,
              columnspacing=0.8, borderaxespad=0.2)
    fig.tight_layout(pad=0.3)
    print(fs.save(fig, "R4_max_stiffness_vs_QI"))


if __name__ == "__main__":
    main()
