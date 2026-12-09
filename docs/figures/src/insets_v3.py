"""
insets_v3.py - data-plot insets of the figures_v3 schematics: matplotlib with the figures_v2 style (Latin Modern
through LaTeX, figstyle.use), exported as SVG with the text as paths, ready for schem.Fig.inset().
Sizes are in mm and the plots are drawn at print size, so a font size here is the printed size (>= 6 pt).
"""
import io

import matplotlib.pyplot as plt

import figstyle

MM = 1 / 25.4
TEXT, TEXT2 = "#1A1A1A", "#444444"


def start(w_mm, h_mm, fs=6.5):
    figstyle.use(fs)
    plt.rcParams.update({"svg.fonttype": "path", "axes.edgecolor": TEXT, "axes.labelcolor": TEXT,
                         "xtick.color": TEXT, "ytick.color": TEXT, "text.color": TEXT,
                         "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
                         "xtick.major.size": 2.0, "ytick.major.size": 2.0, "xtick.major.pad": 1.5,
                         "ytick.major.pad": 1.5, "axes.labelpad": 1.5,
                         "figure.facecolor": "none", "savefig.facecolor": "none", "axes.facecolor": "none"})
    fig = plt.figure(figsize=(w_mm * MM, h_mm * MM))
    return fig


def svg(fig):
    buf = io.StringIO()
    fig.savefig(buf, format="svg", transparent=True)
    plt.close(fig)
    return buf.getvalue()
