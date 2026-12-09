"""render_checks.py - render the page regions of the values still waiting for a page-image check
(deliverables/data_v2/work/pending_visual.csv) to PNG files in deliverables/data_v2/work/img/checks/.

MIL-HDBK-17 pages: the label column and the room-temperature column (with its Normalized/Measured header), from the
'Temperature' line to the last block needed, and the data-set header when a header value is pending.
Other pages: the region around the table or the text line the value was read from (or the whole page).

  venv_data\\Scripts\\python.exe -I tools\\data_v2\\render_checks.py [--dpi 130]
"""
import argparse
import os
import sys

import pandas as pd
import pdfplumber
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mh17  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
DV2 = os.path.join(ROOT, "deliverables", "data_v2")
OUT = os.path.join(DV2, "work", "img", "checks")
HEADER_PROPS = {"CPT", "Vf", "density"}


def stack(images):
    w = max(i.width for i in images)
    h = sum(i.height for i in images) + 6 * (len(images) - 1)
    out = Image.new("RGB", (w, h), "white")
    y = 0
    for i in images:
        out.paste(i, (0, y))
        y += i.height + 6
    return out


def crop(page, box, dpi):
    x0, top, x1, bottom = box
    box = (max(0, x0), max(0, top), min(page.width, x1), min(page.height, bottom))
    return page.crop(box).to_image(resolution=dpi).original.convert("RGB")


def mh17_regions(page, pdf_path, pno, props):
    ws = mh17._words(pdf_path, pno)
    col = mh17.rt_column(ws)
    temp = [w for w in ws if w["text"] == "Temperature"]
    regions = []
    if any(p in HEADER_PROPS for p in props) or not temp:
        regions.append((55, 60, 560, (temp[0]["top"] - 2) if temp else 300))
    if col and temp and any(p not in HEADER_PROPS for p in props):
        blocks = mh17.blocks_b(ws)
        bottom = max([b[1] for b in blocks] + [temp[0]["top"] + 60])
        regions.append((60, temp[0]["top"] - 4, col[1] + 8, bottom + 6))
    return regions


def text_region(page, needles):
    ws = page.extract_words()
    hit = [w for w in ws if any(n in w["text"].lower() for n in needles)]
    if not hit:
        return None
    w = hit[0]
    return (w["x0"] - 120, w["top"] - 25, w["x1"] + 260, w["bottom"] + 25)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dpi", type=int, default=130)
    args = ap.parse_args()
    pend = pd.read_csv(os.path.join(DV2, "work", "pending_visual.csv"))
    os.makedirs(OUT, exist_ok=True)
    for (pdf_rel, pno), g in pend.groupby(["pdf", "page"]):
        pdf_path = os.path.join(DV2, "sources", pdf_rel.replace("/", os.sep))
        stem = os.path.splitext(os.path.basename(pdf_path))[0]
        with pdfplumber.open(pdf_path) as pdf:
            page = pdf.pages[int(pno) - 1]
            if stem.startswith("MIL-HDBK"):
                regions = mh17_regions(page, pdf_path, int(pno), set(g["property"]))
            elif stem.startswith("NCAMP") or stem.startswith("NMS"):
                r = text_region(page, ["normaliz", "ormaliz", "tply", "cpt"])
                regions = [r] if r else [(0, 0, page.width, page.height)]
            else:
                regions = [(0, 0, page.width, page.height)]
            img = stack([crop(page, r, args.dpi) for r in regions])
        path = os.path.join(OUT, f"{stem}_p{int(pno)}.png")
        img.save(path)
        print(f"{path}  {img.width}x{img.height}  " + "; ".join(
            f"{r.property}/{r.pick} A={r.A} B={r.B}{' (sample)' if r.reason == 'sample' else ''}"
            for r in g.itertuples()))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
