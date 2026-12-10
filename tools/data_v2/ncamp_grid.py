"""ncamp_grid.py - read one cell of an NCAMP lamina summary table (Material Property Data Report, 'LAMINA MECHANICAL
PROPERTY SUMMARY') from the word positions of the PDF page (extractor B, pdfplumber) or from the docling table
(extractor A).

The table has one column group per test condition (CTD/RTD/CTA/RTA/ETW... 'Mean'), each split into 'Normalized' and
'Measured' columns, and one row per property whose label spans several text lines (sub- and superscripts, unit,
'from UNT0'). Extractor B:
  - lines: words grouped by their top coordinate;
  - column groups: the header line that holds two or more condition words; a group runs from its condition word to
    the next 'Mean'; the 'Normalized' / 'Measured' words of the next line belong to the nearest group;
  - data lines: lines below the sub-header with two or more numbers or dashes right of the label column;
  - row label: the label-column words between the midpoints to the previous and the next data line;
  - row labels: the main letters (F, E, G, nu) with the smaller sub- and superscript words just right of them
    joined into one token (F1tu = F, subscript 1, superscript tu), plus the other label words of the data line;
    a data line takes the last main letter at or above it;
  - the row is chosen by tokens: every '&'-separated token (a regex) must match one label word in full,
    a token starting with '!' must match none; exactly one row may match, unless the tokens end with '@n'
    (the n-th matching row from the top);
  - the value is the number of the row whose centre lies in the chosen column (half-way to the neighbours);
  - letter-spaced pages (no condition header found with x_tolerance 1.5) are read again with x_tolerance 10.
Extractor A: lookup.table_cell on the docling table with the spec's row_regex / col_regex / col_occ; the cell must
hold a single number (a merged cell is not guessed).
"""
import re

import pdfplumber

import lookup

NUM = re.compile(r"^-?\d*\.?\d+$")
DASH = re.compile(r"^-{2,}$|^NA$|^N/A$")
COND = re.compile(r"^(CT|RT|ET)[ADW]\d?\**(\(.*)?$")
SUB = {"norm": "Normalized", "meas": "Measured"}
HEAD = re.compile(r"^([FEGν-]|SBS)")


def _lines(words, tol=2.5):
    out = []
    for w in sorted(words, key=lambda w: (w["top"], w["x0"])):
        if out and abs(w["top"] - out[-1]["top"]) <= tol:
            out[-1]["words"].append(w)
        else:
            out.append({"top": w["top"], "words": [w]})
    for ln in out:
        ln["words"].sort(key=lambda w: w["x0"])
        ln["text"] = " ".join(w["text"] for w in ln["words"])
    return out


def _words(page, x_tol):
    return page.extract_words(keep_blank_chars=False, x_tolerance=x_tol, y_tolerance=2, extra_attrs=["size"])


def layout(page, x_tol=1.5):
    """Column groups, sub-columns and data rows of the summary table on a pdfplumber page."""
    lines = _lines(_words(page, x_tol))
    hi = next((i for i, ln in enumerate(lines) if sum(bool(COND.match(w["text"])) for w in ln["words"]) >= 2), None)
    if hi is None:
        return None, "no condition header line"
    groups = []
    hw = lines[hi]["words"]
    for i, w in enumerate(hw):
        if COND.match(w["text"]):
            end = w
            for v in hw[i + 1:]:
                if COND.match(v["text"]):
                    break
                end = v
                if v["text"].lower().startswith("mean"):
                    break
            groups.append({"name": w["text"], "x0": w["x0"], "x1": end["x1"], "cols": {}})
    for g in groups:
        g["c"] = (g["x0"] + g["x1"]) / 2
    # sub-header: the first line below with Normalized / Measured words (within 3 lines)
    si = None
    for j in range(hi + 1, min(hi + 4, len(lines))):
        subs = [w for w in lines[j]["words"] if w["text"] in SUB.values()]
        if subs:
            si = j
            for w in subs:
                c = (w["x0"] + w["x1"]) / 2
                g = min(groups, key=lambda g: abs(g["c"] - c))
                g["cols"][w["text"]] = c
            break
    if si is None:  # no sub-header: one column per group
        si = hi
        for g in groups:
            g["cols"]["Mean"] = g["c"]
    centres = sorted(c for g in groups for c in g["cols"].values())
    half = min(b - a for a, b in zip(centres, centres[1:])) / 2 if len(centres) > 1 else 20
    left = centres[0] - half
    body = []
    for ln in lines[si + 1:]:
        if re.match(r"^(Table \d|\d+$|Page \d+)", ln["text"]) and not any(
                NUM.match(w["text"]) and (w["x0"] + w["x1"]) / 2 > left for w in ln["words"][1:]):
            if ln["text"].startswith("Table"):
                break
        body.append(ln)
    data = [ln for ln in body
            if sum(1 for w in ln["words"] if (w["x0"] + w["x1"]) / 2 > left and
                   (NUM.match(w["text"].replace(",", "")) or DASH.match(w["text"]))) >= 2]
    label_words = [w for ln in body for w in ln["words"] if (w["x0"] + w["x1"]) / 2 <= left]
    big = max((w["size"] for w in label_words), default=0)
    small = [w for w in label_words if w["size"] < 0.85 * big]
    main = [w for w in label_words if w["size"] >= 0.85 * big]
    heads = [w for w in main if HEAD.match(w["text"])]
    for h in heads:
        h["subs"], h["sups"] = [], []
    for w in small:  # a sub- or superscript belongs to the main letter just left of it
        near = [h for h in heads if -2.5 <= w["x0"] - h["x1"] <= 12 and abs(w["top"] - h["top"]) <= 7]
        if near:
            h = min(near, key=lambda h: abs(w["x0"] - h["x1"]) + abs(w["top"] - h["top"]))
            cw, ch = (w["top"] + w["bottom"]) / 2, (h["top"] + h["bottom"]) / 2
            (h["subs"] if cw > ch else h["sups"]).append(w["text"])
    rows = []
    for d in data:
        above = [h for h in heads if h["top"] <= d["top"] + 3]
        if not above:
            continue
        h = max(above, key=lambda h: h["top"])
        token = h["text"] + "".join(h["subs"]) + "".join(h["sups"])
        own = [w["text"] for w in main if w is not h and abs(w["top"] - d["top"]) <= 3.5]
        between = [w["text"] for w in main if w is not h and h["top"] - 1 <= w["top"] < d["top"] - 3.5]
        cells = [w for w in d["words"] if (w["x0"] + w["x1"]) / 2 > left]
        rows.append({"top": d["top"], "label": [token] + between + own, "cells": cells})
    return {"groups": groups, "rows": rows, "half": half, "left": left}, ""


def match_row(rows, tokens):
    nth = None
    if "@" in tokens:
        tokens, nth = tokens.rsplit("@", 1)
        nth = int(nth)
    toks = [t for t in tokens.split("&") if t]
    hits = []
    for r in rows:
        ok = True
        for t in toks:
            neg = t.startswith("!")
            rx = re.compile(t[1:] if neg else t)
            found = any(rx.fullmatch(x) for x in r["label"])
            if found == neg:
                ok = False
                break
        if ok:
            hits.append(r)
    if nth is not None:
        return hits[nth - 1:nth]
    return hits


def read_a(doc, spec):
    """Extractor A (docling table). Returns (value or None, where)."""
    cell, where = lookup.table_cell(doc, int(spec["table_index"]), spec["row_regex"], spec["col_regex"],
                                    int(spec["col_occ"]))
    if not cell:
        return None, f"docling table {spec['table_index']}: {where}"
    v = lookup.pick_number(cell, "only")
    return v, f"docling table {spec['table_index']}, {where}" + ("" if v else f": cell '{cell}' is not one number")


def read_b(pdf_path, page_no, spec):
    """Extractor B. Returns (value or None, where)."""
    with pdfplumber.open(pdf_path) as pdf:
        lay, why = layout(pdf.pages[page_no - 1], 1.5)
        if lay is None:  # letter-spaced text
            lay, why = layout(pdf.pages[page_no - 1], 10)
    if lay is None:
        return None, why
    g = [g for g in lay["groups"] if re.search(spec["col_regex"], g["name"])]
    if len(g) != 1:
        return None, f"column group {spec['col_regex']}: {len(g)} found ({[x['name'] for x in lay['groups']]})"
    g = g[0]
    sub = SUB.get(spec["pick"], "Mean")
    if sub not in g["cols"]:
        sub = "Mean" if "Mean" in g["cols"] else None
        if sub is None:
            return None, f"group {g['name']}: no '{SUB.get(spec['pick'])}' column"
    c = g["cols"][sub]
    hits = match_row(lay["rows"], spec["row_tokens"])
    if len(hits) != 1:
        return None, f"row {spec['row_tokens']}: {len(hits)} rows match ({[' '.join(h['label']) for h in hits][:3]})"
    r = hits[0]
    cell = [w for w in r["cells"] if abs((w["x0"] + w["x1"]) / 2 - c) < lay["half"]]
    where = f"row '{' '.join(r['label'])[:50]}' / col '{g['name']} {sub}' (word positions)"
    if len(cell) != 1:
        return None, where + f": {len(cell)} words in the column"
    t = cell[0]["text"].replace(",", "")
    if not NUM.match(t):
        return None, where + f": '{t}' is not a number"
    return t, where
