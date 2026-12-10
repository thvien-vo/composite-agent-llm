"""render_page.py - render PDF pages to PNG with pdfplumber (page.to_image), for checking extracted values by eye.

  venv_data\\Scripts\\python.exe -I tools\\data_v2\\render_page.py <pdf> <page[,page...]> [--dpi 150] [--out DIR]
      [--crop x0,top,x1,bottom]   (crop box in PDF points, optional)

Pages are 1-based. Images go to deliverables/data_v2/work/img/<pdf stem>_p<page>.png by default.
"""
import argparse
import os

import pdfplumber

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_OUT = os.path.join(ROOT, "deliverables", "data_v2", "work", "img")


def render(pdf_path, pages, dpi=150, out=DEFAULT_OUT, crop=None):
    os.makedirs(out, exist_ok=True)
    stem = os.path.splitext(os.path.basename(pdf_path))[0]
    paths = []
    with pdfplumber.open(pdf_path) as pdf:
        for p in pages:
            page = pdf.pages[p - 1]
            if crop:
                page = page.crop(crop)
            suffix = "" if not crop else "_crop"
            path = os.path.join(out, f"{stem}_p{p}{suffix}.png")
            page.to_image(resolution=dpi).save(path)
            paths.append(path)
    return paths


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("pages")
    ap.add_argument("--dpi", type=int, default=150)
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--crop", default=None)
    a = ap.parse_args()
    crop = tuple(float(x) for x in a.crop.split(",")) if a.crop else None
    for path in render(a.pdf, [int(x) for x in a.pages.split(",")], a.dpi, a.out, crop):
        print(path)
