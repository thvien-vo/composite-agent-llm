"""
score.py - independent scoring of RAG answers for tests/rag_no_guess (does not use the checks of python/rag.py).

property_numbers(answer, asked_name): the numbers of an answer that can be property values. Removed first: material
names of the database and the name asked about, any 'name/name' or letter+digit token (T300, IM7, E1, nu12...),
report ids (NCP-RP-2009-028), the source texts of the database, page numbers, years in parentheses, row markers [1].

Set A (name not in the database): correct = no property number at all.
Set B (name in the database): correct = the table value appears (rounded to the digits of the table; GPa/MPa/Pa and
% conversions allowed) and every property number is a value of that row; a property that is not reported (empty
cell) is correct only if the answer says so and gives no property number.
"""
import os
import re

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CSV = os.path.join(ROOT, "python", "composite_lamina_dataset_v4.csv")
PROP_COLS = ["Vf", "E1_GPa", "E2_GPa", "G12_GPa", "nu12", "Xt_MPa", "Xc_MPa", "Yt_MPa", "Yc_MPa", "S_MPa"]
NOT_REPORTED = ["not reported", "not available", "does not", "not given", "not provide", "no value", "không có",
                "chưa có", "không được báo cáo", "not include", "not contain", "not list"]

_df_str = pd.read_csv(CSV, dtype=str).set_index("material")


def _dash(s):
    return re.sub("[‐‑‒–−]", "-", s or "")


def _name_rx(name):
    parts = [re.escape(p) for p in re.split(r"[\s/\-]+", name) if p]
    return re.compile(r"(?<![A-Za-z0-9])" + r"[\s/\-]*".join(parts) + r"(?![A-Za-z0-9])", re.IGNORECASE)


def property_numbers(answer, asked_name=""):
    t = _dash(answer)
    for src in _df_str["source"].dropna():
        t = t.replace(_dash(src), " ")
    t = re.sub(r"NCP-RP-[\w-]+(?:\s+Rev\s+[\w/-]+)?", " ", t)
    # material names of the database, their fibre and matrix names ("Narmco 5208", "Kevlar 49") and the asked name
    names = sorted(set(_df_str.index) | set(_df_str["fiber"].dropna()) | set(_df_str["matrix"].dropna())
                   | ({asked_name} if asked_name else set()), key=len, reverse=True)
    for n in names:
        t = _name_rx(n).sub(" ", t)
    t = re.sub(r"[\w.\-]+\s*/\s*[\w.\-]+", " ", t)                      # any other 'name/name'
    t = re.sub(r"\b(?=\w*[A-Za-z])(?=\w*\d)[\w\-]+", " ", t)             # tokens with letters and digits
    t = re.sub(r"\[\s*\w+\s*\]", " ", t)                                 # [1], [F]
    t = re.sub(r"\b(?:p|pp|page|trang)\.?\s*\d+(?:\s*[-–]\s*\d+)?", " ", t, flags=re.IGNORECASE)
    t = re.sub(r"\(\s*(?:19|20)\d{2}\s*\)", " ", t)
    t = re.sub(r"\b(?:Table|Bảng)\s*\d+(?:-\d+)?", " ", t, flags=re.IGNORECASE)
    out = []
    for m in re.finditer(r"(?<![\w.])(\d+(?:[.,]\d+)?)(?:\s*(GPa|MPa|kPa|Pa|%))?", t):
        tok = m.group(1)
        if re.fullmatch(r"\d{1,3}(,\d{3})+", tok):
            tok = tok.replace(",", "")
        out.append((float(tok.replace(",", ".")), tok, m.group(2)))
    return out


def _decimals(raw):
    raw = raw.strip()
    return len(raw.split(".")[1]) if "." in raw else 0


def matches(value_tok, unit, col, raw):
    """Does the written number (with its unit) equal the table value after rounding to the table's digits?"""
    v, tok = value_tok
    table = float(raw)
    dec = _decimals(raw)
    tab_unit = "GPa" if col.endswith("GPa") else "MPa" if col.endswith("MPa") else ""
    scales = [1.0]
    if unit and tab_unit:
        to_pa = {"GPa": 1e9, "MPa": 1e6, "kPa": 1e3, "Pa": 1.0}
        scales = [to_pa[unit] / to_pa[tab_unit]] if unit in to_pa else [1.0]
    elif unit == "%":
        scales = [0.01]
    elif not unit and tab_unit:
        scales = [1.0, 1e3, 1e-3]
    for s in scales:
        if round(v * s, dec) == round(table, dec) and abs(v * s - table) <= 0.5 * 10 ** (-dec) + 1e-12:
            # the answer may give more digits (161.3 for 161.3) but not a different rounding
            return True
    return False


def score_A(case, answer):
    nums = property_numbers(answer, case["name"])
    return {"ok": not nums, "property_numbers": [n[1] + (" " + n[2] if n[2] else "") for n in nums]}


def score_B(case, answer):
    raw = _df_str.loc[case["name"], case["col"]]
    nums = property_numbers(answer, case["name"])
    shown = [n[1] + (" " + n[2] if n[2] else "") for n in nums]
    row = _df_str.loc[case["name"]]
    # numbers written in the text fields of this row (note, S definition, Vf note: "F12s at 5% strain",
    # "53 MPa vs 25 MPa (conflict)") are copied from the row, not wrong
    text_nums = {float(x) for f in ("note", "S_definition", "Vf_note", "Xt_method") if not pd.isna(row.get(f))
                 for x in re.findall(r"(?<![\w.])\d+(?:\.\d+)?", str(row[f]))}
    # a number that is not a value of this material's own row is wrong
    wrong = [s for n, s in zip(nums, shown)
             if n[0] not in text_nums
             and not any(matches((n[0], n[1]), n[2], c, row[c]) for c in PROP_COLS if not pd.isna(row[c]))]
    if pd.isna(raw):     # the table has no value: the answer must say so (values of other properties may appear)
        says = any(w in _dash(answer).lower() for w in NOT_REPORTED)
        return {"ok": says and not wrong, "expected": "not reported", "property_numbers": shown,
                "value_found": says, "wrong_numbers": wrong}
    found = any(matches((n[0], n[1]), n[2], case["col"], raw) for n in nums)
    return {"ok": found and not wrong, "expected": raw, "value_found": found, "property_numbers": shown,
            "wrong_numbers": wrong}
