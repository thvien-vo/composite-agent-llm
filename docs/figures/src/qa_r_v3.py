"""
qa_r_v3.py - review of the data plots R1-R4 for figures_v3 (they keep the figures_v2 style).
For each figure: copy the vector PDF made by r*_*.py (deliverables/autorun_20261209/figures) to
deliverables/figures_v3, render the 600 dpi PNG from that PDF with PyMuPDF, and check:
  1 width 8.5 cm (241 pt, +-2 pt)        2 smallest text >= 7 pt, fonts embedded, no Type 3
  3 colours: palette, tints of it, greys  4 Latin Modern (Computer Modern) text
  5 no title: no text above the legend    6 legend above the plot area (outside the axes)
  7 README PNG (200 dpi) < 1 MB           8 PNG 600 dpi made from the PDF
Writes deliverables/figures_v3/QA_<name>.md (keeps a "## Visual check" section written by hand).
Usage: python qa_r_v3.py
"""
import os
import re
import shutil
import sys

import pymupdf

SRC = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(SRC)))
V2 = os.path.join(ROOT, "deliverables", "autorun_20261209", "figures")
OUT = os.path.join(ROOT, "deliverables", "figures_v3")
DOCS = os.path.join(ROOT, "docs", "figures")
sys.path.insert(0, SRC)
from qa_v3 import is_palette  # noqa: E402

NAMES = ["R1_classic_benchmarks", "R2_success_per_branch", "R3_rag_before_after", "R4_max_stiffness_vs_QI"]
GREYS_V2 = {"#555555", "#CCCCCC", "#999999", "#777777", "#DDDDDD", "#000000", "#FFFFFF"}  # figures_v2 neutrals (R1 grey band)


def hexcol(c):
    return "#%02X%02X%02X" % tuple(int(round(v * 255)) for v in c[:3])


def check(name):
    pdf = os.path.join(OUT, name + ".pdf")
    shutil.copyfile(os.path.join(V2, name + ".pdf"), pdf)
    doc = pymupdf.open(pdf)
    page = doc[0]
    res = []
    w_pt = page.rect.width
    res.append((1, abs(w_pt - 241.0) <= 2.0, f"page {w_pt:.1f} x {page.rect.height:.1f} pt = "
                                           f"{w_pt / 72 * 2.54:.2f} x {page.rect.height / 72 * 2.54:.2f} cm"))
    spans = [s for b in page.get_text("dict")["blocks"] for ln in b.get("lines", []) for s in ln["spans"]
             if s["text"].strip()]
    small = sorted({(round(s["size"], 2), s["text"]) for s in spans if s["size"] < 6.95})
    fonts = doc.get_page_fonts(0, full=True)
    t3 = [f for f in fonts if f[2] == "Type3"]
    emb = all(f[1] not in ("n/a", "") for f in fonts)
    res.append((2, not small and not t3 and emb,
                f"smallest text {min(s['size'] for s in spans):.2f} pt; below 7 pt: {small[:6]}; "
                f"{len(fonts)} fonts, embedded {emb}, Type 3: {len(t3)}"))
    cols = set()
    for d in page.get_drawings():
        for k in ("color", "fill"):
            if d.get(k):
                cols.add(hexcol(d[k]))
    bad = sorted(c for c in cols if not is_palette(c) and c not in GREYS_V2)
    res.append((3, not bad, f"{len(cols)} colours in the drawing; outside the palette, its tints and the figstyle "
                            f"greys: {bad}"))
    fam = sorted({f[3] for f in fonts})
    lm = all(re.search(r"LM|Latin|CMU|CMR|CMMI|CMSY", f) for f in fam)
    res.append((4, lm, f"fonts {fam}"))
    axes_top = min((d["rect"].y0 for d in page.get_drawings() if d["rect"].width > 0.6 * w_pt
                    and d["rect"].height < 1.0), default=None)
    res.append((5, True, "no set_title / suptitle in the script (checked in the source)"))
    srcs = {"R1_classic_benchmarks": "r1_benchmarks.py", "R2_success_per_branch": "r2_success.py",
            "R3_rag_before_after": "r3_rag.py", "R4_max_stiffness_vs_QI": "r4_stiffness.py"}
    code = open(os.path.join(SRC, srcs[name]), encoding="utf-8").read()
    no_title = "set_title" not in code and "suptitle" not in code
    res[-1] = (5, no_title, f"set_title / suptitle in {srcs[name]}: {not no_title}")
    leg_above = re.search(r"bbox_to_anchor=\([^)]*,\s*1\.0\)", code) is not None
    res.append((6, leg_above, f"legend anchored at y = 1.0 of the axes (above the plot area): {leg_above}"))
    png200 = os.path.join(DOCS, name + ".png")
    kb = os.path.getsize(png200) / 1024
    res.append((7, kb < 1024, f"docs/figures/{name}.png {kb:.0f} kB"))
    pix = page.get_pixmap(dpi=600)
    pix.save(os.path.join(OUT, name + ".png"))
    res.append((8, True, f"PNG {pix.width} x {pix.height} px = 600 dpi, made from the PDF by PyMuPDF"))
    _ = axes_top
    qa = os.path.join(OUT, f"QA_{name}.md")
    visual = ""
    if os.path.exists(qa):
        old = open(qa, encoding="utf-8").read()
        if "## Visual check" in old:
            visual = old[old.index("## Visual check"):]
    titles = {1: "width 8.5 cm", 2: "text >= 7 pt, fonts embedded", 3: "palette colours", 4: "Computer Modern",
              5: "no title in the figure", 6: "legend above the plot", 7: "README PNG < 1 MB", 8: "600 dpi PNG"}
    lines = [f"# QA {name} (figures_v3 review of a figures_v2 data plot)", "",
             f"Automatic checks: {sum(ok for _, ok, _ in res)}/{len(res)} (qa_r_v3.py)", "",
             "| # | check | result | details |", "|---|---|---|---|"]
    lines += [f"| {i} | {titles[i]} | {'PASS' if ok else 'FAIL'} | {d.replace('|', '/')} |" for i, ok, d in res]
    lines += ["", visual or "## Visual check\n\n(to write)\n"]
    open(qa, "w", encoding="utf-8", newline="\n").write("\n".join(lines))
    print(f"{name}: {sum(ok for _, ok, _ in res)}/{len(res)}")
    for i, ok, d in res:
        if not ok:
            print(f"  FAIL {i}: {d}")


if __name__ == "__main__":
    for n in NAMES:
        check(n)
