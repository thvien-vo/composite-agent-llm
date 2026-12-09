"""
build_tikz.py - compile the TikZ diagrams f*.tex (pdflatex, MiKTeX) and export them like figstyle.save:
vector PDF + 600 dpi PNG in deliverables/autorun_20261209/figures, 200 dpi PNG in docs/figures.
Also checks the print size and the smallest font size in the PDF (PyMuPDF text spans):
single column (width <= 8.5 cm): >= 8 pt; double column (<= 17.5 cm): >= 9 pt.
Run with venv_fig:  venv_fig\\Scripts\\python.exe docs\\figures\\src\\build_tikz.py [f1_overview ...]
"""
import glob
import os
import shutil
import subprocess
import sys

import pymupdf

import figstyle as fs

BUILD = os.path.join(fs.SRC, "build")
NAMES = {"f1_overview": "F1_overview", "f2_router": "F2_router", "f3_rag": "F3_rag", "f4_guardrail": "F4_guardrail",
         "f5_optimisation": "F5_optimisation", "f6_random_forest": "F6_random_forest", "f7_fsdt_fem": "F7_fsdt_fem"}


def check(pdf):
    d = pymupdf.open(pdf)
    p = d[0]
    w, h = p.rect.width / 72 * 2.54, p.rect.height / 72 * 2.54
    sizes, scripts = [], []
    for b in p.get_text("dict")["blocks"]:
        for line in b.get("lines", []):
            for sp in line["spans"]:
                if sp["text"].strip() and "FontAwesome" not in sp["font"]:
                    # math sub- and superscripts (LaTeX script size, about 70 % of the text) are reported apart
                    script = len(sp["text"].strip()) <= 3 and 5.4 < sp["size"] < 7.5
                    (scripts if script else sizes).append((round(sp["size"], 2), sp["text"][:30]))
    d.close()
    need = 8.0 if w <= 8.5 + 1e-6 else 9.0
    small = sorted({s for s in sizes if s[0] < need - 0.05})
    return w, h, need, min(s[0] for s in sizes) if sizes else None, small, len(scripts)


def build(stem):
    os.makedirs(BUILD, exist_ok=True)
    tex = os.path.join(fs.SRC, stem + ".tex")
    r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "-output-directory", BUILD, tex],
                       cwd=fs.SRC, capture_output=True, text=True, encoding="utf-8", errors="replace")
    pdf = os.path.join(BUILD, stem + ".pdf")
    if r.returncode != 0 or not os.path.exists(pdf):
        err = [ln for ln in r.stdout.splitlines() if ln.startswith("!")]
        raise RuntimeError(f"{stem}: pdflatex failed: {err[:3]}")
    log = open(os.path.join(BUILD, stem + ".log"), encoding="utf-8", errors="replace").read()
    overfull = log.count("Overfull \\hbox")
    name = NAMES.get(stem, stem)
    os.makedirs(fs.OUT600, exist_ok=True)
    shutil.copyfile(pdf, os.path.join(fs.OUT600, name + ".pdf"))
    d = pymupdf.open(pdf)
    d[0].get_pixmap(dpi=600).save(os.path.join(fs.OUT600, name + ".png"))
    d[0].get_pixmap(dpi=200).save(os.path.join(fs.DOCS_FIG, name + ".png"))
    d.close()
    w, h, need, fmin, small, nscript = check(pdf)
    kb = os.path.getsize(os.path.join(fs.DOCS_FIG, name + ".png")) / 1024
    print(f"{name}: {w:.2f} x {h:.2f} cm; smallest text {fmin} pt (need >= {need}); overfull boxes {overfull}; "
          f"math scripts {nscript}; 200 dpi PNG {kb:.0f} kB" + (f"; TOO SMALL: {small[:4]}" if small else ""))
    return not small and overfull == 0


if __name__ == "__main__":
    stems = sys.argv[1:] or sorted(os.path.basename(p)[:-4] for p in glob.glob(os.path.join(fs.SRC, "f*_*.tex")))
    ok = [build(s) for s in stems]
    sys.exit(0 if all(ok) else 1)
