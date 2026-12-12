"""
dataset.py - the one place that chooses the material data of the agent.

  COMPOSITE_DATA=v2 (default)  data/materials_v2.csv (48 unidirectional laminae: the 25 rows of v1, values unchanged,
                               and ids 101-123), data/materials_v2_long.csv (one value per row, with its page) and
                               the RAG index python/rag_index_v2.json
  COMPOSITE_DATA=v1            python/composite_lamina_dataset_v4.csv (25 laminae) and the RAG index
                               python/rag_index_v1.json: reproduces the results measured before the switch

Every reader of material data goes through this module: the look-up by name (materials.py: analysis, design, plate),
the RAG (rag.py) and the guardrail words of the explanations (llm.py). The Random Forest is NOT switched: ml.py keeps
training data python/composite_lamina_dataset_v4.csv and its saved models python/model/*.joblib, whatever this
setting is. The v1 files are never written.

v2 only (derived when the table is loaded; the CSV files are not changed):
  - S_MPa / S_used: the in-plane shear strength used, the first non-empty of S_5pct -> S_pm45_max -> S_vnotch_max ->
    S_unknown, and the name of that definition. E2c (AS4/LMPAEK, long file only) is never read as E2.
  - short_name of rows 101-123: "fibre/matrix" with maker names, tow size and sizing code removed
    ("MIL-HDBK-17-2F 4.2.3 AS4 12k/E7K8 UD tape" -> "AS4/E7K8"); when two rows would get the same short name (or one
    equals the name of another row), the tow size is kept ("S2-449 43.5k/SP381", "T700GC-12K/TC1225"); if that is
    still not unique, the row has no short name. Rows 1-27 keep their name, which is already short.
"""
import os
import re

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
V1_CSV = os.path.join(HERE, "composite_lamina_dataset_v4.csv")
V2_CSV = os.path.join(ROOT, "data", "materials_v2.csv")
V2_LONG_CSV = os.path.join(ROOT, "data", "materials_v2_long.csv")
RAG_INDEX = {"v1": os.path.join(HERE, "rag_index_v1.json"), "v2": os.path.join(HERE, "rag_index_v2.json")}

NAME = (os.environ.get("COMPOSITE_DATA") or "v2").strip().lower()
if NAME not in ("v1", "v2"):
    raise SystemExit(f"COMPOSITE_DATA={os.environ.get('COMPOSITE_DATA')!r}: use v1 or v2 (default v2)")
V2 = NAME == "v2"
WIDE_CSV = V2_CSV if V2 else V1_CSV
INDEX_PATH = RAG_INDEX[NAME]
N_DESCRIPTION = "48 laminae (data v2)" if V2 else "25 laminae (data v1)"

# in-plane shear strength: the definitions of the v2 wide file, in the order they are used
S_ORDER = [  # (column, name, meaning)
    ("S_5pct_MPa", "S_5pct", "shear stress at 5 % shear strain"),
    ("S_pm45_max_MPa", "S_pm45_max", "maximum shear stress of the +-45 tension test"),
    ("S_vnotch_max_MPa", "S_vnotch_max", "maximum shear stress of the V-notch shear test"),
    ("S_unknown_MPa", "S_unknown", "shear strength as reported, definition not stated"),
]
S_NAMES = {name: meaning for _, name, meaning in S_ORDER}
DATASHEET_LABEL = "typical datasheet value"

# maker, product-line and descriptor words that are not part of a fibre or resin grade (short names, look-up)
MAKER_WORDS = {"toray", "hexcel", "cytec", "cycom", "tencate", "polymeric", "ici", "fiberite", "hercules", "3m",
               "syensqo", "solvay", "victrex", "cetex", "narmco", "hexply", "torayca", "hextow", "u.s.", "us"}
_TOW = re.compile(r"\d+(?:\.\d+)?k", re.IGNORECASE)

_table = None
_long = None


def _norm(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


def fibre_parts(fiber):
    """'T800SC-24K-10E' -> ('T800SC', '-24K'); 'S2-449 43.5k' -> ('S2-449', ' 43.5k'); 'T700G' -> ('T700G', '')."""
    words = str(fiber).split()
    base, tow = [], ""
    for wi, w in enumerate(words):
        pieces = w.split("-")
        for pi, p in enumerate(pieces):
            if _TOW.fullmatch(p):
                tow = ("-" if pi else " ") + p
                head = "-".join(pieces[:pi])
                if head:
                    base.append(head)
                return " ".join(base), tow
        base.append(w)
    return " ".join(base), tow


def matrix_base(matrix):
    """'U.S. Polymeric E7K8' -> 'E7K8'; 'Toray Cetex TC1225 (LM PAEK)' -> 'TC1225'; 'ICI APC-2 (PEEK)' -> 'APC-2'."""
    s = re.sub(r"\([^)]*\)", " ", str(matrix))
    return " ".join(w for w in s.split() if w.lower() not in MAKER_WORDS)


def _short_names(df):
    """Short names of the rows with id >= 100 (see the module docstring); '' for the others."""
    new = df["id"] >= 100
    cand = {}
    for i, r in df[new].iterrows():
        fb, tow = fibre_parts(r["fiber"])
        mb = matrix_base(r["matrix"])
        cand[i] = [f"{fb}/{mb}", f"{fb}{tow}/{mb}" if tow else None]
    taken = {_norm(m) for m in df["material"]}
    out = {i: "" for i in df.index}
    for level in (0, 1):
        names = {i: c[level] for i, c in cand.items() if c[level] and not out[i]}
        counts = {}
        for n in names.values():
            counts[_norm(n)] = counts.get(_norm(n), 0) + 1
        for i, n in names.items():
            if counts[_norm(n)] == 1 and _norm(n) not in taken:
                out[i] = n
        taken |= {_norm(n) for n in out.values() if n}
    return pd.Series(out)


def _select_s(r):
    for col, name, _ in S_ORDER:
        if not pd.isna(r[col]):
            return float(r[col]), name
    return float("nan"), ""


def table():
    """The material table of the data set in use (a copy). v1: the CSV as read. v2: plus S_MPa, S_used, short_name."""
    global _table
    if _table is None:
        df = pd.read_csv(WIDE_CSV)
        if V2:
            sel = df.apply(_select_s, axis=1, result_type="expand")
            df["S_MPa"], df["S_used"] = sel[0], sel[1]
            df["short_name"] = _short_names(df)
        _table = df
    return _table.copy()


def long_table():
    """data/materials_v2_long.csv (v2 only; None with v1)."""
    global _long
    if not V2:
        return None
    if _long is None:
        _long = pd.read_csv(V2_LONG_CSV)
    return _long.copy()


def is_datasheet(r):
    return V2 and r.get("quality_flag") == "typical_datasheet"


def is_discontinued(r):
    return V2 and r.get("status") == "discontinued"


def pages(r):
    """Pages written in the source text of a row ('p.37', 'pp. 80, 82, 83, 85') -> '37' / '80, 82, 83, 85'."""
    m = re.search(r"\bpp?\.\s*(\d+(?:\s*[,\-–]\s*\d+)*)", str(r.get("source", "")))
    return m.group(1) if m else ""


_LONG_PROP = {"E1_GPa": "E1", "E2_GPa": "E2", "G12_GPa": "G12", "nu12": "nu12", "Xt_MPa": "Xt", "Xc_MPa": "Xc",
              "Yt_MPa": "Yt", "Yc_MPa": "Yc", "Vf": "Vf", "CPT_mm": "CPT", "S_5pct_MPa": "S_5pct",
              "S_pm45_max_MPa": "S_pm45_max", "S_vnotch_max_MPa": "S_vnotch_max", "S_unknown_MPa": "S_unknown"}


def property_page(r, col):
    """Page of the source that holds the value of `col` for row r: from the long file for rows 101-123 (the value
    that went into the wide file), else the pages of the row's source text. '' if unknown."""
    if not V2:
        return pages(r)
    if col == "S_MPa":
        col = next((c for c, n, _ in S_ORDER if n == r.get("S_used")), col)
    prop = _LONG_PROP.get(col)
    if prop and int(r["id"]) >= 100:
        lt = long_table()
        hit = lt[(lt["material_id"] == r["material_id"]) & (lt["property"] == prop) & (lt["use"] == "wide")]
        if len(hit) == 1 and not pd.isna(hit.iloc[0]["page"]):
            return str(int(hit.iloc[0]["page"]))
    return pages(r)


def s_definition(r):
    """'S_vnotch_max (maximum shear stress of the V-notch shear test; source definition: F12 @ ultimate, ASTM D5379
    (V-notch); test method: vnotch)' - v2 only."""
    name = r.get("S_used") or ""
    if not name:
        return ""
    extra = []
    if isinstance(r.get("S_definition"), str) and r["S_definition"].strip() and r["S_definition"] != "as reported":
        extra.append(f"source definition: {r['S_definition'].strip()}")
    tm = r.get("S_test_method")
    if isinstance(tm, str) and tm.strip() and tm.strip() != "unknown":
        extra.append(f"test method: {tm.strip()}")
    return f"{name} ({S_NAMES[name]}" + ("; " + "; ".join(extra) if extra else "") + ")"


def display_name(r):
    """'AS4/E7K8 (MIL-HDBK-17-2F 4.2.3 AS4 12k/E7K8 UD tape)' for a row with a short name, else the name."""
    sn = r.get("short_name") if V2 else ""
    return f"{sn} ({r['material']})" if isinstance(sn, str) and sn else str(r["material"])


def all_names(r):
    """Names under which a row can be asked for: its material name and, in v2, its short name."""
    sn = r.get("short_name") if V2 else ""
    return [str(r["material"])] + ([sn] if isinstance(sn, str) and sn else [])
