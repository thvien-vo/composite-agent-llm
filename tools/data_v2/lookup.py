"""lookup.py - read one value from the saved outputs of the two extractors (docling = A, pdfplumber = B).

Three kinds of look-up, chosen by the `kind` column of the spec:
  table : a table cell, found by row label (regex on the first non-empty cells; 'A>>B' = row matching B at or after
          the row matching A) and column header (regex, `col_occ`-th match in the header rows); an empty cell takes
          the value of the nearest non-empty cell on its left (merged cells).
  text  : a regex with one group applied to the page text of each extractor.
  mh17  : a MIL-HDBK-17 data table: the `row_regex`-th property block ("Mean" rows in page order, 1-based) at the
          room-temperature column; `pick` = norm (normalized mean) or meas (measured mean) or only (single mean).
Numbers are returned as the text printed in the source (e.g. "2172", "0.0060"), never re-rounded.
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EXTRACT = os.path.join(ROOT, "deliverables", "data_v2", "work", "extract")
NUM = r"-?\d{1,3}(?:,\d{3})+(?:\.\d+)?|-?\d+(?:\.\d+)?"


def load(stem, page, extractor):
    path = os.path.join(EXTRACT, stem, f"p{page}.{extractor}.json")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def norm_text(s):
    s = (s or "").replace("°", " ").replace("�", " ").replace("º", " ")
    return " ".join(s.split())


def pick_number(cell, pick):
    """first: first number; paren: number inside (...); only: the cell must hold a single number."""
    cell = norm_text(cell)
    if pick == "paren":
        m = re.search(r"\(\s*(" + NUM + r")\s*\)", cell)
        return m.group(1).replace(",", "") if m else None
    nums = re.findall(NUM, cell)
    if not nums:
        return None
    if pick == "only" and len(nums) != 1:
        return None
    return nums[0].replace(",", "")


def table_cell(doc, table_index, row_regex, col_regex, col_occ=1, label_cols=2, merged=False):
    """Returns (cell text, 'row <label> / col <header>') or (None, reason)."""
    if doc is None or table_index >= len(doc["tables"]):
        return None, "no table (or no extraction of this page)"
    rows = doc["tables"][table_index]["rows"]
    # column: col_occ-th cell matching col_regex, scanning header rows top-down, left to right
    col, seen, header_end = None, 0, 0
    for hi, r in enumerate(rows[:6]):
        for ci, c in enumerate(r):
            if re.search(col_regex, norm_text(c)):
                seen += 1
                if seen == col_occ:
                    col, header_end = ci, hi
                    break
        if col is not None:
            break
    if col is None:
        return None, "column not found"
    header = norm_text(rows[header_end][col])
    parts = row_regex.split(">>")
    start = header_end + 1
    for k, part in enumerate(parts):
        found = None
        stop = len(rows) if k == 0 else min(len(rows), start + 5)  # a sub-row lies within 4 rows of its parent
        for ri in range(start, stop):
            label = " ".join(norm_text(c) for c in rows[ri][:label_cols] if norm_text(c))
            if re.search(part, label, re.I):
                found = ri
                break
        if found is None:
            return None, f"row not found: {part}"
        start = found  # next part may match the same row (merged label cells)
    r = rows[start]
    label = " ".join(norm_text(c) for c in r[:label_cols] if norm_text(c))[:60]
    where = f"row '{label}' / col '{header}'"
    if col < len(r) and norm_text(r[col]):
        return norm_text(r[col]), where
    if not merged:
        return None, where + ": empty cell"
    for ci in range(col - 1, label_cols - 1, -1):  # merged cell (spec says so): nearest non-empty cell on the left
        if ci < len(r) and norm_text(r[ci]):
            return norm_text(r[ci]), where + f" (merged cell, read from col {ci})"
    return None, where + ": empty cell"



def text_value(doc, regex):
    if doc is None:
        return None, "no extraction of this page"
    m = re.search(regex, norm_text(doc.get("text", "")), re.I)
    return (m.group(1), "page text: '" + m.group(0)[:70] + "'") if m else (None, "text pattern not found")


# ---- MIL-HDBK-17 tables ------------------------------------------------------------------------------------------
RT_TEMPS = {"70", "72", "73", "74", "75", "77"}


def mh17_columns_docling(text):
    """Condition columns from the docling text: temperatures after 'Temperature (F)' and moisture after
    'Moisture Content (%)'. Returns the index of the room-temperature, ambient column, and the column count."""
    m = re.search(r"Temperature \( ?F\)\s+(.*?)\s+Moisture Content \(%\)\s+(.*?)\s+(?:Equilibrium|Source)", text)
    if not m:
        return None, None
    temps = re.findall(NUM, m.group(1))
    moist = re.findall(r"ambient|dry|" + NUM, m.group(2))
    for i, t in enumerate(temps):
        if t in RT_TEMPS and i < len(moist) and moist[i] in ("ambient", "dry"):
            return i, len(temps)
    return None, len(temps)


def mh17_docling(doc, block, pick):
    """block = 1-based index of the 'Mean' row on the page. Values are row-major over the condition columns, two per
    column (normalized, measured) when the page has a 'Normalized Measured' header, else one. Returns None when the
    count of numbers does not fit the column layout (ambiguous: settle on the page image)."""
    if doc is None:
        return None
    text = norm_text(doc.get("text", ""))
    rt, ncol = mh17_columns_docling(text)
    if rt is None:
        return None
    means = [m.end() for m in re.finditer(r"\bMean\b", text)]
    if block > len(means):
        return None
    seg = text[means[block - 1]:]
    stop = re.search(r"[A-Za-z]", seg)
    nums = re.findall(NUM, seg[:stop.start()] if stop else seg)
    paired = "Normalized Measured" in text
    per = 2 if (paired and pick in ("norm", "meas")) else 1
    if len(nums) != per * ncol:
        return None
    k = rt * per + (1 if pick == "meas" else 0)
    return nums[k]


def mh17_pdfplumber(doc, block, pick):
    """pdfplumber puts each property block of one condition column in one cell, column-major inside the cell:
    Mean(N, M), Minimum(N, M), ... The room-temperature column is the first cell whose header reads '<RT> ambient'."""
    if doc is None or not doc["tables"]:
        return None
    rows = doc["tables"][0]["rows"]
    col = None
    for r in rows[:4]:
        for ci, c in enumerate(r):
            t = norm_text(c)
            m = re.match(r"(" + NUM + r") (ambient|dry)\b", t)
            if m and m.group(1) in RT_TEMPS:
                col = ci
                break
        if col is not None:
            break
    if col is None:
        return None
    blocks = [r for r in rows if r and re.match(r"Mean\b", norm_text(r[0]))]
    if block > len(blocks):
        return None
    cell = norm_text(blocks[block - 1][col]) if col < len(blocks[block - 1]) else ""
    nums = re.findall(NUM, cell)
    if not nums:
        return None
    if pick == "meas":
        return nums[1] if len(nums) > 1 else None
    return nums[0]


def lookup(spec, stem, extractor):
    doc = load(stem, int(spec["page"]), extractor)
    kind = spec["kind"]
    if kind == "table":
        ti = spec["table_index"] if extractor == "docling" or not spec.get("table_index_b") else spec["table_index_b"]
        cell, where = table_cell(doc, int(ti), spec["row_regex"], spec["col_regex"], int(spec.get("col_occ") or 1),
                                 merged=str(spec.get("merged", "")).lower() in ("1", "true", "yes"))
        return (pick_number(cell, spec["pick"]) if cell else None), cell, f"table {ti}, {where}"
    if kind == "text":
        v, where = text_value(doc, spec["row_regex"])
        return v, v, where
    if kind == "textns":  # all white space removed first (pages whose text comes out letter-spaced)
        if doc is None:
            return None, None, "no extraction"
        m = re.search(spec["row_regex"], re.sub(r"\s+", "", doc.get("text", "")), re.I)
        if not m:
            return None, None, "text pattern not found"
        return m.group(1), m.group(1), "page text (spaces removed): '" + m.group(0)[:60] + "'"
    if kind == "mh17":
        f = mh17_docling if extractor == "docling" else mh17_pdfplumber
        v = f(doc, int(spec["row_regex"]), spec["pick"])
        return v, v, f"property block {spec['row_regex']} ('Mean' row), room-temperature column, {spec['pick']}"
    raise ValueError(kind)
