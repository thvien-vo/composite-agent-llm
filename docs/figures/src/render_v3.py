"""
render_v3.py - HTML page of a schematic figure -> vector PDF (Playwright / Chromium, fonts embedded) -> PNG 600 dpi
(PyMuPDF, from the PDF) and PNG 200 dpi for the README (< 1 MB).

  venv_fig\\Scripts\\python.exe docs\\figures\\src\\render_v3.py F1 [F2 ...]

Output: deliverables/figures_v3/<out>.pdf and <out>.png (600 dpi, not committed); docs/figures/<out>.png (200 dpi).
"""
import json
import os
import sys

import fitz  # PyMuPDF
from playwright.sync_api import sync_playwright

from schem import BUILD, DOCS_FIG, ROOT

OUT = os.path.join(ROOT, "deliverables", "figures_v3")


def render(names):
    os.makedirs(OUT, exist_ok=True)
    done = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        for name in names:
            with open(os.path.join(BUILD, name + ".meta.json"), encoding="utf-8") as f:
                meta = json.load(f)
            out = meta["out_name"]
            url = "file:///" + os.path.join(BUILD, name + ".html").replace("\\", "/")
            page.goto(url)
            page.wait_for_load_state("networkidle")
            page.evaluate("document.fonts.ready")
            pdf = os.path.join(OUT, out + ".pdf")
            page.pdf(path=pdf, width="17.5cm", height=f"{meta['height_mm'] / 10:.3f}cm", print_background=True,
                     margin={"top": "0", "right": "0", "bottom": "0", "left": "0"}, page_ranges="1")
            doc = fitz.open(pdf)
            pg = doc[0]
            png600 = os.path.join(OUT, out + ".png")
            pg.get_pixmap(dpi=600, alpha=False).save(png600)
            png200 = os.path.join(DOCS_FIG, out + ".png")
            pg.get_pixmap(dpi=200, alpha=False).save(png200)
            size = os.path.getsize(png200)
            print(f"{name}: {pdf} ({pg.rect.width:.1f} x {pg.rect.height:.1f} pt, {len(doc)} page), "
                  f"PNG 600 dpi {png600}, README PNG {size / 1e6:.2f} MB")
            doc.close()
            done.append(out)
        browser.close()
    return done


if __name__ == "__main__":
    render(sys.argv[1:])
