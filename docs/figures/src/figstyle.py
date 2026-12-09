"""
figstyle.py - shared style of the paper figures (Task 8). Latin Modern through LaTeX (lmodern), the colour code of
the figure brief, white background, no in-figure titles, legend above the plot area.
Sizes: single column 8.5 cm (text >= 8 pt), double column 17.5 cm (text >= 9 pt); figures are drawn at their print
size, so a font size here is the printed size.
Output: vector PDF + PNG 600 dpi in deliverables/autorun_20261209/figures (not committed) and PNG 200 dpi in
docs/figures (committed, < 1 MB).
Run with venv_fig (matplotlib 3.11, PyMuPDF 2.0; MiKTeX for usetex).
"""
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

SRC = os.path.dirname(os.path.abspath(__file__))
DOCS_FIG = os.path.dirname(SRC)                                   # docs/figures (200 dpi PNG, committed)
ROOT = os.path.dirname(os.path.dirname(DOCS_FIG))                 # repository root
OUT600 = os.path.join(ROOT, "deliverables", "autorun_20261209", "figures")
DATA = os.path.join(SRC, "data")

CM = 1.0 / 2.54
W1 = 8.5 * CM          # single column
W2 = 17.5 * CM         # double column

LLM, DATA_ML, MECH, PY, ERR = "#0047AB", "#009E73", "#D55E00", "#6A1B9A", "#C2185B"
PLY = {0: "#0047AB", 45: "#D55E00", -45: "#009E73", 90: "#6A1B9A"}
GREY = "#555555"


def use(fs=8):
    """fs: smallest text size in pt (8 for single column, 9 for double column)."""
    plt.rcParams.update({
        "text.usetex": True,
        "font.family": "serif",
        "text.latex.preamble": r"\usepackage[T1]{fontenc}\usepackage{lmodern}\usepackage{amsmath}",
        "font.size": fs,
        "axes.labelsize": fs,
        "xtick.labelsize": fs,
        "ytick.labelsize": fs,
        "legend.fontsize": fs,
        "axes.linewidth": 0.8,
        "xtick.major.width": 0.8,
        "ytick.major.width": 0.8,
        "xtick.major.size": 3,
        "ytick.major.size": 3,
        "xtick.direction": "out",
        "ytick.direction": "out",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.facecolor": "white",
        "legend.frameon": False,
        "pdf.fonttype": 42,
    })


def save(fig, name):
    """Vector PDF + 600 dpi PNG (deliverables) and 200 dpi PNG (docs/figures)."""
    os.makedirs(OUT600, exist_ok=True)
    pdf = os.path.join(OUT600, name + ".pdf")
    fig.savefig(pdf)
    fig.savefig(os.path.join(OUT600, name + ".png"), dpi=600)
    fig.savefig(os.path.join(DOCS_FIG, name + ".png"), dpi=200)
    plt.close(fig)
    return pdf


def wilson(k, n, z=1.959963984540054):
    """95 % Wilson score interval of k successes in n trials."""
    if n == 0:
        return 0.0, 0.0, 1.0
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / den
    return p, max(0.0, c - h), min(1.0, c + h)
