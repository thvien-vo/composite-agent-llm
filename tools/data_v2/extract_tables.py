"""extract_tables.py - extract the tables of selected PDF pages with two independent extractors.

  venv_data\\Scripts\\python.exe -I tools\\data_v2\\extract_tables.py <pdf> <pages> [--only docling|pdfplumber]
      [--ocr]   (docling OCR, for pages whose text layer cannot be decoded)

Extractor A = docling (layout model + TableFormer, ACCURATE mode, OCR off unless --ocr).
Extractor B = pdfplumber (ruling lines; text-alignment strategy when a page has no ruled table).
Each writes deliverables/data_v2/work/extract/<pdf stem>/p<page>.<extractor>.json:
  {"extractor": "...", "version": "...", "page": n, "tables": [{"index": i, "bbox": [x0, top, x1, bottom],
   "rows": [[cell, ...], ...]}, ...], "text": "<page text: pdfplumber extract_text / docling markdown>"}
Tables are sorted top to bottom (bbox in PDF points, origin top-left). Pages are 1-based.
"""
import argparse
import json
import os
from importlib.metadata import version

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "deliverables", "data_v2", "work", "extract")


def parse_pages(spec):
    pages = []
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-")
            pages.extend(range(int(a), int(b) + 1))
        else:
            pages.append(int(part))
    return sorted(set(pages))


def clean(c):
    return "" if c is None else " ".join(str(c).split())


def save(stem, page, extractor, tables, text=""):
    d = os.path.join(OUT, stem)
    os.makedirs(d, exist_ok=True)
    tables = sorted(tables, key=lambda t: (round(t["bbox"][1]), t["bbox"][0]))
    for i, t in enumerate(tables):
        t["index"] = i
    with open(os.path.join(d, f"p{page}.{extractor}.json"), "w", encoding="utf-8") as f:
        json.dump({"extractor": extractor, "version": version(extractor), "page": page, "tables": tables,
                   "text": text}, f,
                  indent=1, ensure_ascii=False)


def run_pdfplumber(pdf_path, pages):
    import pdfplumber
    stem = os.path.splitext(os.path.basename(pdf_path))[0]
    with pdfplumber.open(pdf_path) as pdf:
        for p in pages:
            page = pdf.pages[p - 1]
            found = page.find_tables()
            strategy = "lines"
            if not found:
                found = page.find_tables({"vertical_strategy": "text", "horizontal_strategy": "text"})
                strategy = "text"
            tables = [{"bbox": list(t.bbox), "strategy": strategy,
                       "rows": [[clean(c) for c in row] for row in t.extract()]} for t in found]
            save(stem, p, "pdfplumber", tables, page.extract_text() or "")
            print(f"pdfplumber p{p}: {len(tables)} table(s) ({strategy})", flush=True)


_CONVERTERS = {}


def run_docling(pdf_path, pages, ocr=False):
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import PdfPipelineOptions, TableFormerMode
    from docling.document_converter import DocumentConverter, PdfFormatOption
    if ocr not in _CONVERTERS:  # one converter per process: the models are loaded once
        opts = PdfPipelineOptions(do_ocr=ocr, do_table_structure=True)
        opts.table_structure_options.mode = TableFormerMode.ACCURATE
        opts.table_structure_options.do_cell_matching = True
        _CONVERTERS[ocr] = DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=opts)})
    conv = _CONVERTERS[ocr]
    stem = os.path.splitext(os.path.basename(pdf_path))[0]
    # contiguous page runs, converted one run at a time to keep memory low
    runs, cur = [], [pages[0]]
    for p in pages[1:]:
        if p == cur[-1] + 1 and len(cur) < 8:
            cur.append(p)
        else:
            runs.append(cur)
            cur = [p]
    runs.append(cur)
    for run in runs:
        res = conv.convert(pdf_path, page_range=(run[0], run[-1]))
        doc = res.document
        by_page = {p: [] for p in run}
        for t in doc.tables:
            prov = t.prov[0]
            h = doc.pages[prov.page_no].size.height
            bb = prov.bbox.to_top_left_origin(page_height=h)
            grid = t.data.grid
            rows = [[clean(cell.text) for cell in row] for row in grid]
            by_page.setdefault(prov.page_no, []).append({"bbox": [bb.l, bb.t, bb.r, bb.b], "rows": rows})
        for p in run:
            save(stem, p, "docling", by_page.get(p, []), doc.export_to_markdown(page_no=p))
            print(f"docling p{p}: {len(by_page.get(p, []))} table(s)", flush=True)


def skip_done(pdf, pages, extractor):
    """Pages whose output already exists are not extracted again (resumable runs)."""
    stem = os.path.splitext(os.path.basename(pdf))[0]
    return [p for p in pages if not os.path.exists(os.path.join(OUT, stem, f"p{p}.{extractor}.json"))]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf", nargs="?")
    ap.add_argument("pages", nargs="?")
    ap.add_argument("--jobs", help="text file, one '<pdf>|<pages>' per line (one process for all docling runs)")
    ap.add_argument("--only", choices=["docling", "pdfplumber"])
    ap.add_argument("--ocr", action="store_true")
    ap.add_argument("--redo", action="store_true", help="extract again even if the output exists")
    a = ap.parse_args()
    jobs = []
    if a.jobs:
        with open(a.jobs, encoding="utf-8") as f:
            for line in f:
                if line.strip() and not line.startswith("#"):
                    pdf, pages = line.strip().split("|")
                    jobs.append((pdf.strip(), parse_pages(pages.strip())))
    else:
        jobs.append((a.pdf, parse_pages(a.pages)))
    for pdf, pg in jobs:
        if a.only != "docling":
            todo = pg if a.redo else skip_done(pdf, pg, "pdfplumber")
            if todo:
                run_pdfplumber(pdf, todo)
        if a.only != "pdfplumber":
            todo = pg if a.redo else skip_done(pdf, pg, "docling")
            if todo:
                run_docling(pdf, todo, ocr=a.ocr)
