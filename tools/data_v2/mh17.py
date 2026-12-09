"""mh17.py - read MIL-HDBK-17-2F lamina data tables (one table per page) with two independent methods.

Both methods find the property block by its symbol in the left label column (Ftu1, Et1, nu12, Fcu1, Fsu12, G12 ...),
the room-temperature ambient column (72-77 F, 'ambient'/'dry'), and the 'Mean' statistic in that block.
  B (pdfplumber words): the number on the 'Mean' line whose x-centre lies under the column header 'Normalized' or
    'Measured' of the room-temperature column (within 30 pt), or the single number in that column ('only').
  A (docling grid): the stat-label cell and the value cell of the room-temperature column are tokenised and aligned
    (Mean, Minimum, Maximum, C.V., B-value, Distribution, C1, C2, No. Specimens, No. Batches, Data Class).
A value is returned as printed (text). None means the method could not read it unambiguously: the page image decides.
"""
import re

import pdfplumber

NUM = r"-?\d+(?:\.\d+)?"
RT_TEMPS = {"70", "72", "73", "74", "75", "77", "75.0"}
SYMBOL = {  # regex on the label with spaces removed
    "Xt": r"Ftu1(?!\d)", "Yt": r"Ftu?2(?!\d)", "Xc": r"Fcu1(?!\d)", "Yc": r"Fcu2(?!\d)",
    "E1": r"Et1(?!\d)", "E2": r"Et2(?!\d)", "Ec1": r"Ec1(?!\d)", "nu12": r"ν(t)?(\(\d\))?12",
    "S": r"Fsu12", "G12": r"G(s)?12",
}
UNIT = {"Xt": "ksi", "Yt": "ksi", "Xc": "ksi", "Yc": "ksi", "S": "ksi", "E1": "Msi", "E2": "Msi", "Ec1": "Msi",
        "G12": "Msi", "nu12": None}
ANY_SYMBOL = r"^(F|E|ν|ε|G|γ)"


# ---- B: pdfplumber word positions --------------------------------------------------------------------------------
_PDF = {}


def _words(pdf_path, page):
    if pdf_path not in _PDF:
        _PDF[pdf_path] = pdfplumber.open(pdf_path)
    return _PDF[pdf_path].pages[page - 1].extract_words()


def _line(ws, top, x_min=0, tol=3):
    return sorted([w for w in ws if abs(w["top"] - top) < tol and w["x0"] >= x_min], key=lambda w: w["x0"])


def _cx(w):
    return (w["x0"] + w["x1"]) / 2


def rt_column(ws):
    """(x_left, x_right, x_centre, header text) of the room-temperature ambient column, or None."""
    temp = [w for w in ws if w["text"] == "Temperature"]
    moist = [w for w in ws if w["text"] == "Moisture"]
    if not temp or not moist:
        return None
    tl = [w for w in _line(ws, temp[0]["top"]) if re.fullmatch(NUM, w["text"]) and w["x0"] > 150]
    ml = [w for w in _line(ws, moist[0]["top"]) if w["x0"] > 150]
    if not tl:
        return None
    centres = [_cx(w) for w in tl]
    for i, w in enumerate(tl):
        if w["text"] not in RT_TEMPS:
            continue
        below = [m for m in ml if abs(_cx(m) - centres[i]) < 40]
        if not below or below[0]["text"].lower() not in ("ambient", "dry"):
            continue
        left = 165 if i == 0 else (centres[i - 1] + centres[i]) / 2
        right = 600 if i == len(tl) - 1 else (centres[i] + centres[i + 1]) / 2
        return left, right, centres[i], f"{w['text']} F / {below[0]['text']}"
    return None


def blocks_b(ws):
    """[(top, bottom, label)] of the property blocks: one per 'Mean' word in the stat column (x0 < 160)."""
    means = sorted([w for w in ws if w["text"] == "Mean" and w["x0"] < 160], key=lambda w: w["top"])
    out = []
    for k, m in enumerate(means):
        bottom = means[k + 1]["top"] - 4 if k + 1 < len(means) else m["top"] + 120
        lab = [w for w in ws if w["x1"] < m["x0"] - 2 and m["top"] - 4 <= w["top"] < bottom]
        lines = []  # cluster words into lines (super/subscripts sit a few points off the base line), then by x
        for w in sorted(lab, key=lambda w: w["top"]):
            if lines and w["top"] - lines[-1][0] <= 5:
                lines[-1][1].append(w)
            else:
                lines.append((w["top"], [w]))
        text = "".join(w["text"] for _, ln in lines for w in sorted(ln, key=lambda w: w["x0"]))
        out.append((m["top"], bottom, text))
    return out


def read_b(pdf_path, page, prop, pick):
    """Returns dict(value, where, unit_ok, n_specimens, n_batches, data_class) or dict(value=None, where=reason)."""
    ws = _words(pdf_path, page)
    col = rt_column(ws)
    if col is None:
        return dict(value=None, where="room-temperature column not found")
    xl, xr, xc, head = col
    blk = [b for b in blocks_b(ws) if re.match(SYMBOL[prop], b[2])]
    if len(blk) != 1:
        return dict(value=None, where=f"{len(blk)} blocks match {SYMBOL[prop]}")
    top, bottom, label = blk[0]
    unit = UNIT[prop]
    unit_ok = (unit is None and "ksi" not in label and "Msi" not in label) or (unit is not None and unit in label)
    nm = [w for w in ws if w["text"] in ("Normalized", "Measured") and xl <= _cx(w) <= xr]
    nums = [w for w in _line(ws, top, x_min=160) if re.fullmatch(NUM, w["text"]) and xl <= _cx(w) <= xr]
    if pick in ("norm", "meas"):
        lab = [w for w in nm if w["text"] == ("Normalized" if pick == "norm" else "Measured")]
        if not lab:
            return dict(value=None, where="no Normalized/Measured header in the room-temperature column")
        tx = _cx(lab[0])
        near = [w for w in nums if abs(_cx(w) - tx) < 30]
        value = near[0]["text"] if len(near) == 1 else None
    else:  # only: the single number of the block's Mean line in the column
        value = nums[0]["text"] if len(nums) == 1 else None
    meta = {}
    for key, word in (("n_specimens", "Specimens"), ("n_batches", "Batches"), ("data_class", "Class")):
        lw = [w for w in ws if w["text"] == word and w["x0"] < 200 and top - 2 <= w["top"] < bottom]
        vals = [w["text"] for w in _line(ws, lw[0]["top"], x_min=160) if xl <= _cx(w) <= xr] if lw else []
        meta[key] = " ".join(vals)
    where = (f"block '{label[:24]}' (Mean line at y={top:.0f}), column {head}"
             + (f", under '{'Normalized' if pick == 'norm' else 'Measured'}'" if pick in ("norm", "meas") else ""))
    return dict(value=value, where=where, unit_ok=unit_ok, **meta)


def page_header(pdf_path, page):
    """Data-set header fields of the table, from the page text lines (pdfplumber)."""
    pdf = _PDF.get(pdf_path) or pdfplumber.open(pdf_path)
    _PDF[pdf_path] = pdf
    text = pdf.pages[page - 1].extract_text() or ""
    one = " ".join(text.split())
    out = {}
    m = re.search(r"NORMALIZED BY:\s*(.*?)\s*(?:Temperature|Table|$)", one)
    out["normalized_by"] = m.group(1) if m else ""
    m = re.search(r"\((0\.\d+)\s*in\.?\s*CPT\)", one)
    out["cpt_nominal_in"] = m.group(1) if m else ""
    m = re.search(r"to (\d+)\s*%", out["normalized_by"])
    out["vf_nominal_pct"] = m.group(1) if m else ""
    for key, rx in (("density", r"DENSITY:\s*(\d\.\d+)\s*g/cm"), ("fiber_volume", r"FIBER VOLUME:\s*(\d+(?:\.\d+)?)\s*%"),
                    ("ply_thickness_in", r"PLY THICKNESS:\s*(0\.\d+)\s*in")):
        m = re.search(rx, one)
        out[key] = m.group(1) if m else ""
    for key, rx in (("density_range", r"DENSITY:\s*(\d\.\d+\s*-\s*\d\.\d+)\s*g/cm"),
                    ("fiber_volume_range", r"FIBER VOLUME:\s*([\d.]+\s*-\s*[\d.]+)\s*%"),
                    ("ply_thickness_range", r"PLY THICKNESS:\s*([\d.]+\s*-\s*[\d.]+)\s*in")):
        m = re.search(rx, one)
        out[key] = m.group(1) if m else ""
    m = re.search(r"(Table \d\.\d+\.\d+\([a-z]\))", one)
    out["table"] = m.group(1) if m else ""
    return out


# ---- A: docling grid ---------------------------------------------------------------------------------------------
STAT_RX = r"Mean|Minimum|Maximum|C\.V\.\s*\(%\)|B-value|Distribution|C ?1|C ?2|No\.\s*Specimens|No\.\s*Batches|Data\s+Class"
NUMERIC_STATS = {"Mean", "Minimum", "Maximum", "CV", "C1", "C2", "NoSpecimens", "NoBatches"}


def _stat_name(s):
    s = re.sub(r"\s+", "", s)
    return {"C.V.(%)": "CV", "No.Specimens": "NoSpecimens", "No.Batches": "NoBatches", "DataClass": "DataClass"}.get(s, s)


def _align(stats, vals):
    """Walk the stat names and value tokens together; return {stat: token} for the aligned prefix."""
    out, i, j = {}, 0, 0
    while i < len(stats) and j < len(vals):
        s, v = stats[i], vals[j]
        isnum = re.fullmatch(NUM, v) is not None
        if s in NUMERIC_STATS:
            if not isnum:
                break
            out[s] = v
            i += 1
            j += 1
        elif s == "B-value":
            if not (isnum or re.fullmatch(r"\(\d\)", v)):
                break
            i += 1
            j += 1
        else:  # Distribution / DataClass take a word; a number here means the value sits in another row
            if not isnum:
                j += 1
            i += 1
    return out


def _mean_checked(al):
    """The aligned Mean if it lies between the aligned Minimum and Maximum (when they are present)."""
    if "Mean" not in al:
        return None
    m = float(al["Mean"])
    if "Minimum" in al and float(al["Minimum"]) > m:
        return None
    if "Maximum" in al and float(al["Maximum"]) < m:
        return None
    return al["Mean"]


def read_a(doc, prop, pick):
    if doc is None or not doc.get("tables"):
        return dict(value=None, where="docling: no table")
    for t in doc["tables"]:
        rows = [[" ".join((c or "").split()) for c in r] for r in t["rows"]]
        if not rows:
            continue
        # room-temperature column(s): cells of the header rows that read '<RT> ambient|dry'
        rt_cols, rt_text = [], None
        for r in rows[:9]:
            for ci, c in enumerate(r):
                m = re.search(r"(?<![\d.-])(7[0-7](?:\.0)?) (ambient|Ambient|dry|Dry)\b", c)
                if m and ci > 0:
                    if rt_text is None:
                        rt_text = m.group(0)
                    if m.group(0) == rt_text and ci not in rt_cols:
                        rt_cols.append(ci)
            if rt_cols:
                break
        if not rt_cols:
            continue
        nm_row = next((r for r in rows[:10] if "Normalized" in r and "Measured" in r), None)
        if pick in ("norm", "meas"):
            want = "Normalized" if pick == "norm" else "Measured"
            cols = [c for c in rt_cols if nm_row and c < len(nm_row) and nm_row[c] == want]
            if not cols:
                return dict(value=None, where=f"docling: no '{want}' column under {rt_text}")
        else:
            cols = rt_cols
        # property block: from the row whose label matches the symbol to the next labelled row
        lab = [re.sub(r"\s+", "", r[0]) for r in rows]
        hits = [k for k, l in enumerate(lab) if re.match(SYMBOL[prop], l)]
        runs = [k for k in hits if k - 1 not in hits]  # contiguous rows with a matching label form one run
        if len(runs) != 1:
            return dict(value=None, where=f"docling: {len(runs)} row groups match {SYMBOL[prop]}")
        k0 = runs[0]
        k1 = next((k for k in range(k0 + 1, len(rows)) if re.match(ANY_SYMBOL, lab[k]) and lab[k] != lab[k0]),
                  len(rows))
        found = []
        for k in range(k0, k1):
            r = rows[k]
            stat_cells = [c for c in r[1:cols[0]] if re.search(STAT_RX, c)]
            if not stat_cells or "Mean" not in stat_cells[-1]:
                continue
            stats = [_stat_name(s) for s in re.findall(STAT_RX, stat_cells[-1])]
            for c in cols:
                if c < len(r) and r[c] and r[c] != stat_cells[-1]:
                    v = _mean_checked(_align(stats, r[c].split()))
                    if v is not None:
                        found.append((c, v))
            break  # the block's first row that carries 'Mean' is its Mean row (later ones belong to the next block)
        vals = sorted({v for _, v in found})
        if pick == "only" and len(vals) == 1:
            return dict(value=vals[0], where=f"docling grid: block row {k0} '{rows[k0][0][:20]}', column {rt_text}")
        if pick in ("norm", "meas") and len(found) == 1:
            return dict(value=found[0][1], where=f"docling grid: block row {k0} '{rows[k0][0][:20]}', "
                                                  f"column {rt_text} / {pick}")
        return dict(value=None, where=f"docling: {len(found)} candidate values {vals}")
    return dict(value=None, where="docling: room-temperature column not found")
