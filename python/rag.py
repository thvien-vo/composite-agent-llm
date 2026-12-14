"""
rag.py - RAG (Retrieval-Augmented Generation) over the composite material database.

Flow (the one GS. Nishikawa / MathWorks proposed; vector store is a JSON file for now):
  question -> nomic-embed-text (Ollama, text -> 768-number vector)
           -> similarity search over the materials (48 with data v2, 25 with v1; cosine similarity + exact
              material-name match)
           -> best rows (+ a ranking computed by Python for "highest / lowest" questions) put in the prompt
           -> LLM (gpt-oss-120b on Hugging Face, or gemma3:4b on Ollama) answers and cites report + page
           -> guardrail: every number in the answer must appear in the retrieved context

"No exact name, no number" (2026-12-09): the property values of a row are put in the prompt only if the FULL name
of that material is written in the question (exact_materials: '/', '-' and spaces optional, not part of a longer
name, so T3000/5208 is not T300/5208 and AS4/8552-1 is not AS4/8552). Other retrieved rows are given by name only.
Python then checks every property number of the answer against the rows named exactly (property_number_issues;
rounding and GPa/MPa/% conversions allowed): with no such row, no property number is allowed. One retry with the
list of problems, then a sentence written by Python ("The database does not contain a material named T3000/5208.
Closest names: ..."). The search score (cosine + name match) is unchanged; ranking questions ("highest Xt") keep
the ranking computed by Python over the whole database.

Database = the data set chosen in dataset.py (COMPOSITE_DATA): v2 (default) = data/materials_v2.csv, 48 laminae
(the 25 rows of v1 and ids 101-123: data sheets, MIL-HDBK-17-2F, NCAMP), vectors in rag_index_v2.json; v1 =
composite_lamina_dataset_v4.csv (25 lamina systems: 15 NCAMP reports checked against the PDF, 10 textbook rows),
vectors in rag_index_v1.json (the index of the earlier runs, kept to reproduce them). The index is rebuilt
automatically when the CSV changes. Later this store can be replaced by PostgreSQL + pgvector without changing the
idea.
Data v2: a row is also named by its short name ("AS4/E7K8", dataset.py); the text of a row adds its quality flag
("typical datasheet value"), the page of each value, the status (discontinued) and the definition of S used (first
of S_5pct -> S_pm45_max -> S_vnotch_max -> S_unknown); the answer always carries these labels (Python adds a line
when the LLM leaves one out). The search score (cosine + name match on the full name) is the same.

Run:
  python rag.py                                   interactive (type 'exit' to stop)
  python rag.py "What is Xt of IM7/8552?"
  python rag.py --backend ollama "Độ bền cắt S của AS4/8552 là bao nhiêu?"
Needs:  ollama pull nomic-embed-text   (and gemma3:4b for offline answers)
"""
import argparse
import hashlib
import json
import math
import os
import re
import sys

import pandas as pd

import dataset
import llm
from compare_check import comparison_issues
from llm import _post, ask_llm

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_CSV = dataset.WIDE_CSV
INDEX_PATH = dataset.INDEX_PATH
EMBED_MODEL = os.environ.get("OLLAMA_EMBED_MODEL", "nomic-embed-text")
DOC_VERSION = "v2-1" if dataset.V2 else "2"  # change when row_to_text changes -> index is rebuilt
TOP_K = 3

PROPS = [  # (csv column, label, unit)
    ("E1_GPa", "E1 (longitudinal modulus)", "GPa"),
    ("E2_GPa", "E2 (transverse modulus)", "GPa"),
    ("G12_GPa", "G12 (in-plane shear modulus)", "GPa"),
    ("nu12", "nu12 (Poisson's ratio)", ""),
    ("Xt_MPa", "Xt (longitudinal tensile strength)", "MPa"),
    ("Xc_MPa", "Xc (longitudinal compressive strength)", "MPa"),
    ("Yt_MPa", "Yt (transverse tensile strength)", "MPa"),
    ("Yc_MPa", "Yc (transverse compressive strength)", "MPa"),
    ("S_MPa", "S (in-plane shear strength)", "MPa"),
]

# phrases that point to one property (checked in this order: specific phrases first),
# then the bare symbols (Xt, E1, S...) as separate words
PROP_PHRASES = [
    ("Yt_MPa", ["transverse tensile", "kéo ngang"]),
    ("Yc_MPa", ["transverse compressive", "transverse compression", "nén ngang"]),
    ("E2_GPa", ["transverse modulus", "mô đun ngang", "mô-đun ngang", "modun ngang"]),
    ("G12_GPa", ["shear modulus", "mô đun cắt", "mô-đun cắt", "modun cắt"]),
    ("nu12", ["poisson", "ν12"]),
    ("S_MPa", ["shear strength", "độ bền cắt", "bền cắt"]),
    ("Xc_MPa", ["compressive strength", "compression strength", "độ bền nén", "bền nén"]),
    ("Xt_MPa", ["tensile strength", "độ bền kéo", "bền kéo"]),
    ("E1_GPa", ["longitudinal modulus", "young", "stiffest", "mô đun dọc", "mô-đun dọc", "modun dọc",
                "mô đun đàn hồi", "cứng nhất", "modulus"]),
]
PROP_SYMBOLS = {"E1_GPa": "e1", "E2_GPa": "e2", "G12_GPa": "g12", "nu12": "nu12", "Xt_MPa": "xt",
                "Xc_MPa": "xc", "Yt_MPa": "yt", "Yc_MPa": "yc", "S_MPa": "s"}
MAX_WORDS = ["highest", "largest", "maximum", "greatest", "strongest", "stiffest", r"\bbest\b", r"\bmax\b",
             "cao nhất", "lớn nhất", "mạnh nhất", "cứng nhất", "tốt nhất"]
MIN_WORDS = ["lowest", "smallest", "minimum", "weakest", r"\bmin\b", "thấp nhất", "nhỏ nhất", "yếu nhất",
             "kém nhất"]
GENERIC_PARTS = {"epoxy"}


def row_to_text(r):
    """One CSV row -> one readable 'document' that is embedded and shown to the LLM."""
    if dataset.V2:
        return row_to_text_v2(r)
    parts = [
        f"Material {r['material']}: {r['fiber']} fibre ({r['fiber_class']}) in {r['matrix']} "
        f"matrix ({r['matrix_family']}), fibre volume fraction Vf = {r['Vf']}."
    ]
    for col, label, unit in PROPS:
        v = r[col]
        if pd.isna(v):
            parts.append(f"{label}: not reported.")
        else:
            parts.append(f"{label} = {v:g} {unit}".rstrip() + ".")
    if isinstance(r.get("S_definition"), str) and r["S_definition"] != "as reported":
        parts.append(f"S definition: {r['S_definition']}.")
    parts.append(f"Source: {r['source']}. Verification status: {r['verify_status']}.")
    if isinstance(r.get("note"), str) and r["note"].strip():
        parts.append(f"Note: {r['note']}")
    return " ".join(parts)


def row_to_text_v2(r):
    """Data v2: the text of v1 (same order), plus the short name, the quality flag, the page of each value, the status
    and the definition of S used."""
    sn = r.get("short_name")
    head = f"Material {r['material']}" + (f" (short name {sn})" if isinstance(sn, str) and sn else "")
    parts = [f"{head}: {r['fiber']} fibre ({r['fiber_class']}) in {r['matrix']} matrix ({r['matrix_family']}), "
             f"fibre volume fraction Vf = {r['Vf']}."]
    for col, label, unit in PROPS:
        v = r[col]
        if pd.isna(v):
            parts.append(f"{label}: not reported.")
        else:
            pg = dataset.property_page(r, col) if int(r["id"]) >= 100 else ""
            parts.append(f"{label} = {v:g} {unit}".rstrip() + (f" (p. {pg})" if pg else "") + ".")
    if r.get("S_used"):
        parts.append(f"S definition used: {dataset.s_definition(r)}.")
    elif isinstance(r.get("S_definition"), str) and r["S_definition"] != "as reported":
        parts.append(f"S definition: {r['S_definition']}.")
    flag = r.get("quality_flag")
    parts.append(f"Quality flag: {flag}" + (f" ({dataset.DATASHEET_LABEL})" if flag == "typical_datasheet" else "")
                 + ".")
    pg = dataset.pages(r)
    parts.append(f"Source: {r['source']}" + ("" if pg or int(r["id"]) >= 100 else ", no page") + ". "
                 f"Verification status: {r['verify_status']}.")
    if r.get("status") == "discontinued":
        parts.append("Status: discontinued.")
    if isinstance(r.get("note"), str) and r["note"].strip():
        parts.append(f"Note: {r['note']}")
    return " ".join(parts)


def _norm(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


def load_table():
    return dataset.table()


# ------------------------------------------------------------------ embeddings + index
def embed(texts, kind):
    """kind = 'search_document' or 'search_query' (prefixes required by nomic-embed-text)."""
    reply = _post("/api/embed", {"model": EMBED_MODEL, "input": [f"{kind}: {t}" for t in texts]}, timeout=120)
    return reply["embeddings"]


def _fingerprint():
    with open(DATA_CSV, "rb") as f:
        return hashlib.sha256(f.read() + EMBED_MODEL.encode() + DOC_VERSION.encode()).hexdigest()


def load_index():
    """Load vectors from rag_index.json, or (re)build them from the CSV."""
    fp = _fingerprint()
    if os.path.exists(INDEX_PATH):
        with open(INDEX_PATH, encoding="utf-8") as f:
            idx = json.load(f)
        if idx.get("fingerprint") == fp:
            return idx
    print(f"rag.py: building vector index of the material database with {EMBED_MODEL} ...")
    df = load_table()
    docs = [row_to_text(r) for _, r in df.iterrows()]
    vecs = embed(docs, "search_document")
    idx = {"fingerprint": fp, "model": EMBED_MODEL, "materials": df["material"].tolist(),
           "docs": docs, "vectors": vecs}
    with open(INDEX_PATH, "w", encoding="utf-8") as f:
        json.dump(idx, f)
    print(f"rag.py: indexed {len(docs)} materials -> {os.path.basename(INDEX_PATH)}")
    return idx


def _cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


# words of a material name that never count for the name bonus (generic, product-form and report words)
NAME_STOP_WORDS = GENERIC_PARTS | {"gsm", "tape", "unitape", "uni", "ncamp", "rc", "prepreg", "grade", "gr", "data",
                                   "report"}
_NAME_TOKEN = re.compile(r"[a-z0-9]+(?:[.\-][a-z0-9]+)*")
_name_cache = {}


def _name_tokens(s):
    """'T40-800/5215' -> ['t40800', '5215'];  "Young's modulus" -> ['young', 's', 'modulus'] (whole words only,
    case ignored, '-' inside a word dropped, '.' kept between characters: '43.5k', '4.2.8')."""
    s = re.sub("[‐‑‒–−]", "-", str(s).lower())
    return [w.replace("-", "") for w in _NAME_TOKEN.findall(s)]


def _hyphen_parts(s):
    """'AS4/8552-1' -> {'8552', '1'}: the parts of the words written with '-', for the PARTIAL name score only (the
    full-name match keeps '8552-1' as one word, so AS4/8552 is still not AS4/8552-1)."""
    s = re.sub("[‐‑‒–−]", "-", str(s).lower())
    return {p for w in _NAME_TOKEN.findall(s) if "-" in w for p in w.split("-") if p}


def _contains(seq, sub):
    n = len(sub)
    return n > 0 and any(seq[i:i + n] == sub for i in range(len(seq) - n + 1))


def _name_parts(material):
    """(names that give 1.0, distinctive words that give 0.25 each) of a material: the full name and, with data
    v2, the short name; the words of the fibre and resin names (short name for rows 101-123, else the material
    name). A word of NAME_STOP_WORDS, a word shorter than 3 characters, and a number standing alone (not the
    whole fibre or resin name, e.g. '200' of '200 gsm') do not count."""
    if material not in _name_cache:
        names, words = [_name_tokens(material)], set()
        df = load_table()
        hit = df[df["material"] == material]
        r = hit.iloc[0].to_dict() if len(hit) else {}
        sn = r.get("short_name") if dataset.V2 else ""
        base = sn if isinstance(sn, str) and sn else material
        if base != material:
            names.append(_name_tokens(sn))
        resin = "".join(_name_tokens(dataset.matrix_base(r["matrix"]))) if r else ""
        for part in base.split("/"):
            toks = _name_tokens(part)
            for w in toks:
                if len(w) < 3 or w in NAME_STOP_WORDS:
                    continue
                if re.fullmatch(r"[0-9.]+", w) and len(toks) > 1 and w != resin:
                    continue
                words.add(w)
        _name_cache[material] = ([n for n in names if n], words)
    return _name_cache[material]


def name_boost(question, material):
    """1.0 if the full material name (or, with data v2, its short name) is written in the question as whole words
    (case, spaces, '/' and '-' ignored), else 0.25 per distinctive word of the fibre or resin name found as a whole
    word of the question, max 0.5; for this partial score a word written with '-' also gives its parts ('8552-1'
    gives '8552', so the closest names of AS4/8552-1 include AS4/8552). A word is never matched inside a longer word
    ('t300' is not in 'T3000')."""
    q = _name_tokens(question)
    names, words = _name_parts(material)
    if any(_contains(q, n) for n in names):
        return 1.0
    return min(0.25 * len(words & (set(q) | _hyphen_parts(question))), 0.5)


def search(question, k=TOP_K):
    """Return the k best documents as dicts {score, cosine, boost, material, text}.
    If the embedding model is not available, falls back to name matching + word overlap."""
    try:
        idx = load_index()
        q = embed([question], "search_query")[0]
        cos = [_cosine(q, v) for v in idx["vectors"]]
        materials, docs = idx["materials"], idx["docs"]
        mode = "embedding"
    except Exception as e:
        print(f"[rag.py] embedding search not available ({str(e)[:100]}) -> keyword search only")
        df = load_table()
        materials, docs = df["material"].tolist(), [row_to_text(r) for _, r in df.iterrows()]
        qw = set(re.findall(r"\w+", question.lower()))
        cos = [len(qw & set(re.findall(r"\w+", d.lower()))) / (len(qw) or 1) * 0.5 for d in docs]
        mode = "keyword"
    hits = []
    for c, m, d in zip(cos, materials, docs):
        b = name_boost(question, m)
        hits.append({"score": c + b, "cosine": c, "boost": b, "material": m, "text": d, "mode": mode})
    hits.sort(key=lambda h: h["score"], reverse=True)
    return hits[:k]


# ------------------------------------------------------------------ ranking questions ("highest Xt?")
def detect_property(question):
    """'Xt_MPa' for 'What is the tensile strength of ...?', 'Vf' for fibre volume fraction, else None."""
    ql = question.lower()
    if "volume fraction" in ql or "tỷ lệ thể tích" in ql or "tỉ lệ thể tích" in ql or re.search(r"\bvf\b", ql):
        return "Vf"
    for col, words in PROP_PHRASES:
        if any(w in ql for w in words):
            return col
    for col, sym in PROP_SYMBOLS.items():
        if re.search(rf"(?<![\w'’]){sym}(?![\w'’])", ql):
            return col
    return None


def detect_ranking(question):
    """('Xt_MPa', 'max') for 'Which material has the highest tensile strength?', else None."""
    ql = question.lower()
    has = lambda words: any(re.search(w, ql) for w in words)
    direction = "max" if has(MAX_WORDS) else "min" if has(MIN_WORDS) else None
    col = detect_property(question) if direction else None
    return (col, direction) if col and col != "Vf" else None


def _strict_name_rx(material):
    """The FULL material name: its parts in order, '/', '-' and spaces optional between them, and not part of a
    longer name ('T300/5208' does not match 'T3000/5208'; 'AS4/8552' does not match 'AS4/8552-1')."""
    parts = [re.escape(p) for p in re.split(r"[\s/\-]+", material) if p]
    return re.compile(r"(?<![A-Za-z0-9])(?<![A-Za-z0-9][/\-])" + r"[\s/\-]*".join(parts)
                      + r"(?![A-Za-z0-9])(?![/\-][A-Za-z0-9])", re.IGNORECASE)


def exact_materials(question):
    """Materials of the database whose full name is written in the question (see _strict_name_rx); data v2: or the
    short name of the row."""
    q = _ascii(question)
    if dataset.V2:
        return [r["material"] for _, r in load_table().iterrows()
                if any(_strict_name_rx(n).search(q) for n in dataset.all_names(r))]
    return [m for m in load_table()["material"] if _strict_name_rx(m).search(q)]


_ASKED_SLASH = re.compile(r"(?:(?<![\w])[A-Z][a-z]+\s+)?(?<![\w-])[A-Za-z0-9][\w\-]*\s*/\s*[A-Za-z0-9][\w\-]*")
_ASKED_DASH = re.compile(r"(?<![\w-])(?=[\w-]*\d)[A-Za-z][A-Za-z0-9]*(?:-[A-Za-z0-9]+)+")


def asked_name(question):
    """The material name written in the question ('T3000/5208', 'Kevlar 29/epoxy', 'Ti-6Al-4V'), or None."""
    q = _ascii(question)
    m = _ASKED_SLASH.search(q) or _ASKED_DASH.search(q)
    return m.group().strip(" .,;:?!") if m else None


PROPERTY_COLS = ["Vf"] + [c for c, _, _ in PROPS]
_TO_PA = {"GPa": 1e9, "MPa": 1e6, "kPa": 1e3, "Pa": 1.0}


# data v2: numbers that are parts of product names, never property values: areal weight "200 gsm", tow "12k" /
# "43.5k", resin content "34% RC", tape width "0.25 in", handbook section "4.2.8"
_V2_NAME_NUMBERS = re.compile(r"\b\d+(?:\.\d+)?\s*(?:gsm|k(?![A-Za-z])|%\s*RC\b|in(?:ch)?\b)|\b\d+(?:\.\d+){2,}\b",
                              re.IGNORECASE)


def property_number_tokens(answer_text):
    """Numbers of an answer that can be property values: material names (of the database and any 'fibre/matrix'
    or letter+digit name), report ids, source texts, pages, years, table numbers and row markers are removed
    first. -> list of (value, token, unit or None)."""
    t = _ascii(answer_text)
    df = load_table()
    short = set(df["short_name"].replace("", pd.NA).dropna()) if dataset.V2 else set()
    if dataset.V2:   # the long names of v2 hold numbers ("UD 200 gsm (P211AS-200)", "4.2.8 AS4 12k/3502"): names first
        for nm in sorted(set(df["material"]) | short, key=len, reverse=True):
            t = _strict_name_rx(str(nm)).sub(" ", t)
        t = _V2_NAME_NUMBERS.sub(" ", t)
        t = llm.mask_s_definitions(t)   # "S_pm45_max (+-45 tension, ASTM D 3518-76)": names of tests, not values
    for src in sorted(df["source"].dropna().astype(str), key=len, reverse=True):
        t = t.replace(_ascii(src), " ")
    t = re.sub(r"NCP-RP-[\w-]+(?:\s+Rev\s+[\w/-]+)?", " ", t)
    if dataset.V2:
        t = re.sub(r"CAM-RP-[\w-]+(?:\s+Rev\s+[\w/-]+)?", " ", t)
        t = re.sub(r"MIL-HDBK-17-2F", " ", t)
    # full names only (strict: "AS4/8552" is not removed from "AS4/8552-1", which goes whole with the next rule)
    for nm in sorted(set(df["material"]) | set(df["fiber"].dropna()) | set(df["matrix"].dropna()) | short, key=len,
                     reverse=True):
        t = _strict_name_rx(str(nm)).sub(" ", t)                         # "Narmco 5208", "Kevlar 49", "3M 1002"
    # other 'fibre/matrix' names (a letter on one side: "181/10.3" is two numbers, not a name)
    t = re.sub(r"(?=[\w.\-]*[A-Za-z])[\w.\-]+\s*/\s*[\w.\-]+|[\w.\-]+\s*/\s*(?=[\w.\-]*[A-Za-z])[\w.\-]+", " ", t)
    t = re.sub(r"\b(?=[\w-]*[A-Za-z])(?=[\w-]*\d)[\w\-]+", " ", t)        # E1, nu12, T300, IM7, Ti-6Al-4V
    t = re.sub(r"\[\s*\w+\s*\]", " ", t)                                  # [1], [F]
    t = re.sub(r"\b(?:p|pp|page|pages|trang)\.?\s*\d+(?:\s*-\s*\d+)?", " ", t, flags=re.IGNORECASE)
    t = re.sub(r"\(\s*(?:19|20)\d{2}\s*\)", " ", t)
    t = re.sub(r"\b(?:Table|Bảng)\s*\d+(?:-\d+)?", " ", t, flags=re.IGNORECASE)
    out = []
    for m in re.finditer(r"(?<![\w.])([-+]?\d+(?:[.,]\d+)?(?:[eE][-+]?\d+)?)(?:\s*(GPa|MPa|kPa|Pa|%))?", t):
        tok = m.group(1)
        if re.fullmatch(r"[-+]?\d{1,3}(,\d{3})+", tok):
            tok = tok.replace(",", "")
        try:
            out.append((float(tok.replace(",", ".")), m.group(1), m.group(2)))
        except ValueError:
            pass
    return out


def _half_unit(tok):
    """Half a unit of the last digit written: '181' -> 0.5, '2.21' -> 0.005, '1.8e2' -> 5."""
    mant, _, exp = tok.lower().replace(",", ".").partition("e")
    dec = len(mant.split(".")[1]) if "." in mant else 0
    return 0.5 * 10.0 ** ((int(exp) if exp else 0) - dec)


def property_number_issues(answer_text, question, value_rows, name=None):
    """Every property number of the answer must be a value of one of value_rows (materials named exactly in the
    question, or the rows of a ranking), allowing rounding to the digits written and GPa/MPa/Pa/% conversions.
    With no value_rows, no property number is allowed. Numbers written in the question and counts 0-10 without a
    unit are not property values. Returns a list of problems (empty = OK)."""
    df = load_table().set_index("material")
    allowed, row_nums = [], set()
    for m in value_rows:
        r = df.loc[m]
        for col in PROPERTY_COLS:
            if not pd.isna(r[col]):
                allowed.append((float(r[col]), col))
        # any number written in the row itself (note, source, page, Vf note) belongs to that material
        for x in re.findall(r"(?<![\w.])\d+(?:\.\d+)?", _ascii(row_to_text(r.to_dict() | {"material": m}))):
            row_nums.add(float(x))
    q_nums = [float(x.replace(",", ".")) for x in re.findall(r"\d+(?:[.,]\d+)?", _ascii(question))]
    issues = []
    for v, tok, unit in property_number_tokens(answer_text):
        if unit is None and float(v).is_integer() and 0 <= v <= 10:
            continue
        if unit is None and any(abs(v - x) <= 1e-9 * max(1.0, abs(x)) for x in q_nums):
            continue
        if v in row_nums:
            continue
        half = _half_unit(tok) + 1e-12 * abs(v)
        ok = False
        for a, col in allowed:
            cu = "GPa" if col.endswith("GPa") else "MPa" if col.endswith("MPa") else ""
            if unit in _TO_PA:
                scales = [_TO_PA[cu] / _TO_PA[unit]] if cu else []
            elif unit == "%":
                scales = [100.0] if col in ("Vf",) else []
            else:
                scales = [1.0, 1e3, 1e-3]
            if any(abs(v - a * s) <= half for s in scales):
                ok = True
                break
        if ok:
            continue
        shown = f"{tok} {unit}" if unit else tok
        if not value_rows:
            issues.append(f"'{shown}' looks like a property value, but the database has no material named "
                          f"{name or 'as in the question'}: give no property value, only say that it is not in the "
                          "database and name the closest materials")
        else:
            issues.append(f"'{shown}' is not a value of {', '.join(value_rows)} in the database")
    return issues


def fact_line(question, hits):
    """If the question names one material exactly and one property, look the value up directly in the table
    (no LLM) -> (text for the prompt, value or None if not reported, unit). Else None.
    'Exactly' = the full name is written in the question (exact_materials)."""
    col = detect_property(question)
    names = set(exact_materials(question))
    exact = [h for h in hits if h["material"] in names]
    if col is None or len(exact) != 1:
        return None
    m = exact[0]["material"]
    r = load_table().set_index("material").loc[m]
    label, unit = ("Vf (fibre volume fraction)", "") if col == "Vf" else next(
        (lab, u) for c, lab, u in PROPS if c == col)
    v = None if pd.isna(r[col]) else float(r[col])
    shown = "not reported in the database" if v is None else f"{v:g} {unit}".rstrip()
    if dataset.V2:
        return (f"Database value looked up by Python: {label} of {m} = {shown} "
                f"({'; '.join(fact_labels(r.to_dict() | {'material': m}, col, v is not None))})", v, unit, m, col)
    return (f"Database value looked up by Python: {label} of {m} = {shown} "
            f"(source: {r['source']}; status: {r['verify_status']})", v, unit, m, col)


_VI_LABELS = [("source: ", "nguồn: "), ("status: ", "trạng thái: "), (", value on page ", ", giá trị ở trang "),
              (", no page", ", không ghi trang"), ("the material is discontinued", "vật liệu đã ngừng sản xuất (discontinued)"),
              ("S definition used: ", "định nghĩa S đã dùng: ")]


def _vi(labels):
    """Vietnamese answer: the words of fact_labels in Vietnamese (the label "typical datasheet value" and the names of
    the S definitions stay as they are)."""
    out = []
    for x in labels:
        for en, vi in _VI_LABELS:
            x = x.replace(en, vi)
        out.append(x)
    return out


def fact_labels(r, col, reported=True):
    """Data v2: the parts that an answer about one value must carry: source and page, typical datasheet value,
    discontinued, definition of S. -> list of texts."""
    new = int(r["id"]) >= 100
    pg = dataset.property_page(r, col) if (reported and new) else ""
    out = [f"source: {r['source']}" + (f", value on page {pg}" if pg and pg != dataset.pages(r) else "")
           + ("" if new or dataset.pages(r) else ", no page"), f"status: {r['verify_status']}"]
    if dataset.is_datasheet(r):
        out.append(dataset.DATASHEET_LABEL)
    if dataset.is_discontinued(r):
        out.append("the material is discontinued")
    if col == "S_MPa" and r.get("S_used"):
        out.append(f"S definition used: {dataset.s_definition(r)}")
    return out


def ranking_block(question, n=5):
    """Text block with the top-n materials for a 'highest/lowest' question, and their names; or (None, [])."""
    det = detect_ranking(question)
    if det is None:
        return None, []
    col, direction = det
    df = load_table()
    ql = question.lower()
    scope = "all materials"
    if "ncamp" in ql:
        df, scope = df[df["data_type"] == "ncamp_mean"], "NCAMP materials only"
    for fc, words in {"carbon": ["carbon", "cfrp"], "glass": ["glass", "gfrp", "thủy tinh", "thuỷ tinh"],
                      "aramid": ["aramid", "kevlar"]}.items():
        if any(w in ql for w in words):
            df, scope = df[df["fiber_class"] == fc], f"{scope}, {fc} fibre"
    df = df[df[col].notna()].sort_values(col, ascending=(direction == "min"))
    label, unit = next((lab, u) for c, lab, u in PROPS if c == col)
    lines = [f"{i}. {r['material']}: {r[col]:g} {unit} (source: {r['source']}; status: {r['verify_status']})".replace(" )", ")")
             for i, (_, r) in enumerate(df.head(n).iterrows(), 1)]
    if dataset.V2:   # labels of data v2 (typical datasheet value, discontinued, S definition) on each line
        lines = [ln[:-1] + "".join(f"; {x}" for x in fact_labels(r.to_dict(), col)[2:]) + ")"
                 for ln, (_, r) in zip(lines, df.head(n).iterrows())]
    head = (f"Ranking computed by Python from the whole database ({scope}, {len(df)} materials with data), "
            f"property {label}, {'highest' if direction == 'max' else 'lowest'} first:")
    return head + "\n" + "\n".join(lines), df["material"].head(n).tolist()


# ------------------------------------------------------------------ answer
PROMPT = """
You are an assistant for composite material data. Answer the question using ONLY the context below.
- Give each number with its unit, and cite the source of THAT row exactly as written in the context, in the
  form "(source [<row number>]: <the Source text of that row>)". If that source has no page, say so.
- If a line [F] is given, it is the exact database value for the question: use it.
- If a ranking [R] is given, cite the source written after the material in the ranking.
- If a Note says a value is anomalous, conflicting or should be excluded, say that the value is doubtful.
- If the verification status is "needs_check" or "conflict", say that this value is not yet verified.
- If the answer is not in the context, say that the database does not contain it. Do not invent numbers.
- A row whose values are "not given" is NOT the material asked about: never give a number for it, and never give
  the values of one material for another one with a similar name.
- Answer in the same language as the question, in 1-4 sentences of plain text (no markdown, no LaTeX).

Context:
{context}

Question: {question}
"""


PROMPT_V2_RULES = """- If a row or line says "typical datasheet value", write "typical datasheet value" next to its numbers and cite
  its source and page.
- If a row says "Status: discontinued" or a line says the material is discontinued, say that it is discontinued.
- For the shear strength S, say which definition was used (the "S definition used" of the row).
- Cite the page of each value when the context gives it ("p. 33" after a value, or the page in the source).
"""


def _ascii(s):
    return re.sub("[‐‑‒–−]", "-", s or "")


def check_numbers(answer_text, context):
    """Numbers and NCAMP report ids in the answer that are not in the context (rounding allowed).
    Empty list = OK."""
    answer_text, context = _ascii(answer_text), _ascii(context)
    bad = [rid for rid in re.findall(r"NCP-RP-\d{4}-\d{3}", answer_text) if rid not in context]
    allowed = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", context)]
    for tok in re.findall(r"(?<![\w.])\d+(?:[.,]\d+)?", answer_text):
        v = float(tok.replace(",", "."))
        digits = len(re.sub(r"[^0-9]", "", tok).lstrip("0")) or 1
        rel = max(0.5 * 10 ** (1 - digits), 0.005)
        if not any(abs(v - a) <= rel * max(a, 1e-12) for a in allowed):
            bad.append(tok)
    return bad


REPORT_RE = re.compile(r"(?:NCP|CAM)-RP-\d{4}-\d{3}" if dataset.V2 else r"NCP-RP-\d{4}-\d{3}")


def _material_patterns():
    """(material, regex) for every material of the database, longest names first ('/', '-', spaces optional); data
    v2: the short names too (each pointing to its row)."""
    names = [(m, m) for m in load_table()["material"]]
    if dataset.V2:
        names += [(r["material"], r["short_name"]) for _, r in load_table().iterrows() if r["short_name"]]
    out = []
    for m, nm in sorted(names, key=lambda x: len(x[1]), reverse=True):
        parts = [re.escape(p) for p in re.split(r"[\s/\-]+", nm) if p]
        out.append((m, re.compile(r"(?<![A-Za-z0-9])" + r"[\s/\-]*".join(parts) + r"(?![A-Za-z0-9])", re.IGNORECASE)))
    return out


def check_citations(answer_text, must_cite=()):
    """Each NCAMP report id in the answer must be the source of the material it is attached to: the nearest material
    named before it in the same sentence (else the first one after it in the sentence; a sentence without any
    material name speaks of every material named in the answer). must_cite = materials whose report id the answer
    must contain ([F] line, top of a ranking). Returns a list of problems (empty = OK)."""
    t = _ascii(answer_text)
    df = load_table().set_index("material")
    reports = {m: REPORT_RE.findall(_ascii(df.loc[m, "source"])) for m in df.index}
    mentions, taken = [], []
    for m, rx in _material_patterns():
        for mm in rx.finditer(t):
            if not any(a < mm.end() and mm.start() < b for a, b in taken):
                mentions.append((mm.start(), mm.end(), m))
                taken.append((mm.start(), mm.end()))
    mentions.sort()
    issues = []
    for sm in re.finditer(r"[^\n]+?(?:[.!?](?=\s|$)|$)", t, flags=re.MULTILINE):
        inside = [x for x in mentions if sm.start() <= x[0] < sm.end()]
        for rm in REPORT_RE.finditer(t, sm.start(), sm.end()):
            before = [x for x in inside if x[1] <= rm.start()]
            after = [x for x in inside if x[0] >= rm.end()]
            mats = ([before[-1][2]] if before else [after[0][2]] if after
                    else sorted({x[2] for x in mentions}))
            for m in mats:
                if rm.group() not in reports[m]:
                    issues.append(f"{rm.group()} is given as the source of {m}, but the source of {m} is "
                                  f"\"{df.loc[m, 'source']}\"")
    for m in must_cite:
        if reports.get(m) and not any(r in t for r in reports[m]):
            issues.append(f"the answer does not cite the report of {m}: {reports[m][0]}")
    return issues


def _is_vietnamese(text):
    return bool(re.search(r"[ăâđêôơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ]", text.lower()))


def _shown(m):
    """Name shown in the lists of closest names: data v2 the short name of a row that has one ('T800SC/2511' for
    'Toray 2511 / T800SC-24K UD 200 gsm (P211AS-200)', whose numbers would be copied by the LLM), else the name."""
    if not dataset.V2:
        return m
    return load_table().set_index("material").loc[m, "short_name"] or m


def no_exact_name_answer(question, hits):
    """Answer written by Python when no material of the database is named exactly in the question (no number)."""
    vi = _is_vietnamese(question)
    name = asked_name(question)
    close = ", ".join(_shown(h["material"]) for h in hits)
    if name:
        return (f"Cơ sở dữ liệu không có vật liệu tên {name}. Các tên gần nhất: {close}." if vi else
                f"The database does not contain a material named {name}. Closest names: {close}.")
    return (f"Câu hỏi không nêu đúng tên một vật liệu có trong cơ sở dữ liệu (cần đúng tên đầy đủ để đưa giá trị). "
            f"Các vật liệu gần nhất: {close}." if vi else
            f"The question does not name a material of the database (the full name is needed to give values). "
            f"Closest materials: {close}.")


def prebuilt_answer(question, hits, ranking, fact, exact=None):
    """Answer written by Python from the database rows only (used when the LLM answer fails the checks twice)."""
    vi = _is_vietnamese(question)
    df = load_table().set_index("material")
    if not ranking and not fact and not exact:
        return no_exact_name_answer(question, hits)
    if fact and dataset.V2:
        _, v, unit, m, col = fact
        r = df.loc[m]
        label = "Vf (fibre volume fraction)" if col == "Vf" else next(lab for c, lab, u in PROPS if c == col)
        shown = ("không có trong cơ sở dữ liệu" if vi else "not reported in the database") \
            if v is None else f"{v:g} {unit}".rstrip()
        disp = dataset.display_name(r.to_dict() | {"material": m})   # 'T700G/2510 (Toray 2510 / T700G UD ...)'
        labels = fact_labels(r.to_dict() | {"material": m}, col, v is not None)
        out = [f"{label} {'của' if vi else 'of'} {disp} = {shown} ({'; '.join(_vi(labels) if vi else labels)})."]
        if r["verify_status"] in ("needs_check", "conflict"):
            out.append("Giá trị này chưa được kiểm chứng." if vi else "This value is not yet verified.")
        if isinstance(r.get("note"), str) and r["note"].strip():
            out.append(f"{'Ghi chú' if vi else 'Note'}: {r['note'].strip()}")
    elif fact:
        _, v, unit, m, col = fact
        r = df.loc[m]
        label = "Vf (fibre volume fraction)" if col == "Vf" else next(lab for c, lab, u in PROPS if c == col)
        shown = ("không có trong cơ sở dữ liệu" if vi else "not reported in the database") \
            if v is None else f"{v:g} {unit}".rstrip()
        out = [f"{label} {'của' if vi else 'of'} {m} = {shown} ({'nguồn' if vi else 'source'}: {r['source']}; "
               f"{'trạng thái' if vi else 'status'}: {r['verify_status']})."]
        if col == "S_MPa" and isinstance(r.get("S_definition"), str):
            out.append(f"{'Định nghĩa S' if vi else 'S definition'}: {r['S_definition']}.")
        if r["verify_status"] in ("needs_check", "conflict"):
            out.append("Giá trị này chưa được kiểm chứng." if vi else "This value is not yet verified.")
        if isinstance(r.get("note"), str) and r["note"].strip():
            out.append(f"{'Ghi chú' if vi else 'Note'}: {r['note'].strip()}")
    elif ranking:
        lines = ranking.split("\n")
        out = [("Xếp hạng do Python tính trên toàn bộ cơ sở dữ liệu: " if vi else "") + lines[0]] \
            + ["; ".join(x.strip() for x in lines[1:4]) + "."]
    else:   # materials named exactly (e.g. two of them compared): only their own rows, never another material's
        col = detect_property(question)
        parts = []
        for m in exact:
            r = df.loc[m]
            src = f"{'nguồn' if vi else 'source'}: {r['source']}"
            if col:
                label = "Vf (fibre volume fraction)" if col == "Vf" else next(lab for c, lab, u in PROPS if c == col)
                unit = "" if col == "Vf" else next(u for c, lab, u in PROPS if c == col)
                v = r[col]
                shown = (("không có trong cơ sở dữ liệu" if vi else "not reported in the database") if pd.isna(v)
                         else f"{float(v):g} {unit}".rstrip())
                if dataset.V2:
                    extra = fact_labels(r.to_dict() | {"material": m}, col)[2:]
                    src = "; ".join([src] + (_vi(extra) if vi else extra))
                parts.append(f"{label} {'của' if vi else 'of'} {m} = {shown} ({src})")
            else:
                parts.append(f"{m} ({src})")
        out = [("Giá trị trong cơ sở dữ liệu của các vật liệu được nêu đúng tên: " if vi else
                "Database rows of the materials named in the question: ") + "; ".join(parts) + "."]
    return " ".join(out)


_S_SAID = {"S_5pct": r"5\s*%|S_5pct", "S_pm45_max": r"(?:±|\+-|\+/-)\s*45|S_pm45", "S_vnotch_max": r"v-?\s*notch|S_vnotch",
           "S_unknown": r"not stated|as reported|unknown|S_unknown|không (?:nêu|rõ)"}


def missing_labels(text, fact, rows):
    """Data v2: labels that the answer must carry and does not: typical datasheet value (with its source),
    discontinued, the definition of S of a fact about S, the page of a fact value. rows = materials whose values are
    given (the [F] row, else the top of a ranking, else the materials named exactly). -> list of texts to add."""
    if not dataset.V2:
        return []
    t = _ascii(text).lower()
    df = load_table().set_index("material")
    adds = []
    for m in rows:
        r = df.loc[m].to_dict() | {"material": m}
        nm = r["short_name"] or m
        if dataset.is_datasheet(r) and dataset.DATASHEET_LABEL not in t:
            adds.append(f"{nm}: {dataset.DATASHEET_LABEL} (source: {r['source']})")
        if dataset.is_discontinued(r) and "discontinued" not in t:
            adds.append(f"{nm} is discontinued")
    if fact and fact[1] is not None:
        r = df.loc[fact[3]].to_dict() | {"material": fact[3]}
        if fact[4] == "S_MPa" and r.get("S_used") and not re.search(_S_SAID[r["S_used"]], t, flags=re.IGNORECASE):
            adds.append(f"S definition used: {dataset.s_definition(r)}")
        pg = dataset.property_page(r, fact[4])
        if pg and not re.search(r"(?<![\d.])" + re.escape(pg.split(",")[0].strip()) + r"(?![\d.])", t):
            adds.append(f"{r['short_name'] or fact[3]}: source {r['source']}, page {pg}")
    return adds


def _fact_consistent(text, fact):
    t = _ascii(text).lower()
    if fact[1] is None:
        return any(w in t for w in ["not reported", "not available", "does not", "not given", "not provide",
                                    "no value", "không có", "chưa có", "không được báo cáo"])
    return any(abs(float(x.replace(",", ".")) - fact[1]) <= 1e-9 + 0.005 * abs(fact[1])
               for x in re.findall(r"\d+(?:[.,]\d+)?", t))


def answer(question, k=TOP_K, backend=None, show_context=True):
    """Returns dict: answer, hits, ranking, context, suspicious_numbers, backend, source ("llm" | "llm-retry" |
    "prebuilt"), citation_issues (problems of the first LLM answer)."""
    ranking, top = ranking_block(question)
    df = load_table().set_index("material")
    exact = [] if ranking else exact_materials(question)
    name = None if (ranking or exact) else asked_name(question)
    if ranking:  # "highest / lowest" question: the rows to show are the top of the ranking
        hits = [{"score": 0.0, "cosine": 0.0, "boost": 0.0, "material": m, "text": row_to_text(df.loc[m].to_dict()
                 | {"material": m}), "mode": "ranking"} for m in top[:k]]
        value_rows = list(top)          # the ranking (top 5) is computed by Python over the whole database
    else:
        hits = search(question, k)
        for m in exact:                 # a material named exactly is always in the context
            if m not in [h["material"] for h in hits]:
                hits.append({"score": 0.0, "cosine": 0.0, "boost": 1.0, "material": m, "mode": "exact name",
                             "text": row_to_text(df.loc[m].to_dict() | {"material": m})})
        value_rows = list(exact)
    blocks = []
    for i, h in enumerate(hits, 1):
        if ranking or h["material"] in exact:
            blocks.append(f"[{i}] {h['text']}")
        else:   # "no exact name, no number": the values of a row whose name is not in the question are not given
            blocks.append(f"[{i}] Material {_shown(h['material'])}: a similar name, but NOT the material named in the "
                          "question; its values are not given.")
    if not ranking and not exact:
        close = ", ".join(_shown(h["material"]) for h in hits)
        blocks.append(f"[N] The database has no material named {name}. Closest names: {close}." if name else
                      f"[N] The question does not name a material of the database exactly. Closest names: {close}.")
    if ranking:
        blocks.append(f"[R] {ranking}")
    fact = None if ranking else fact_line(question, hits)
    if fact:
        blocks.append(f"[F] {fact[0]}")
    context = "\n\n".join(blocks)
    if show_context:
        print(f"\n--- Retrieved from database ({hits[0]['mode']} search, top {k}) ---")
        for i, h in enumerate(hits, 1):
            print(f"[{i}] {h['material']:18} " + ("(top of the ranking below)" if h["mode"] == "ranking" else
                  f"score {h['score']:.3f} (similarity {h['cosine']:.3f} + name match {h['boost']:.2f})")
                  + ("" if (ranking or h["material"] in exact) else "   [name not in the question: values withheld]"))
        if not ranking and not exact:
            print("[N] " + (f"no material named {name} in the database" if name else
                            "the question names no material of the database exactly")
                  + ": no property value is given to the LLM")
        if ranking:
            print("[R] " + ranking.replace("\n", "\n    "))
        if fact:
            print("[F] " + fact[0])
    template = PROMPT.replace("- Answer in the same language", PROMPT_V2_RULES + "- Answer in the same language") \
        if dataset.V2 else PROMPT
    prompt = template.format(context=context, question=question)
    must_cite = [fact[3]] if fact else top[:1]

    def problems(txt):
        out = check_citations(txt, must_cite)
        out += [f"'{x}' is not in the context" for x in check_numbers(txt, context)]
        if fact and not _fact_consistent(txt, fact):
            out.append(f"the answer does not give the database value of line [F] ({fact[0]})")
        out += property_number_issues(txt, question, value_rows, name)
        out += comparison_issues(txt)        # "IM7/8552 has a higher Xt (2212 MPa) than ...": must be true
        return out

    text = ask_llm(prompt, backend=backend)
    first = problems(text)
    source, backend_used = "llm", llm.LAST_BACKEND
    if first:
        if show_context:
            print(f"[check] the answer has {len(first)} problem(s) -> asking the LLM again (once):")
            for x in first:
                print(f"        - {x}")
        text = ask_llm(prompt + "\nYour previous answer was:\n" + text.strip() + "\n\nThe program found these "
                       "problems in it:\n" + "\n".join(f"- {x}" for x in first)
                       + "\nAnswer again without these problems: cite for each material the source of ITS OWN row"
                       + ("" if value_rows else "; the database has no material with the name asked: say so, name the "
                          "closest materials and give NO number") + ".\n",
                       backend=backend)
        source, backend_used = "llm-retry", llm.LAST_BACKEND
        if problems(text):
            text, source = prebuilt_answer(question, hits, ranking, fact, exact), "prebuilt"
            # correct by construction; it still goes through the same checks before it is shown
            self_issues = problems(text)
            if self_issues:
                print(f"[guardrail] WARNING: the pre-built answer fails its own checks: {self_issues}")
    out = {"answer": text.strip(), "hits": hits, "ranking": ranking, "fact": fact,
           "fact_consistent": _fact_consistent(text, fact) if fact else None,
           "context": context, "suspicious_numbers": check_numbers(text, context), "backend": backend_used,
           "source": source, "citation_issues": first, "exact_materials": exact, "value_rows": value_rows,
           "asked_name": name, "property_issues": property_number_issues(text, question, value_rows, name)}
    if dataset.V2:   # labels the answer must carry: added by Python from the database rows when the LLM left them out
        out["labels_added"] = missing_labels(text, fact, [fact[3]] if fact else top[:1] if ranking else exact)
        if out["labels_added"]:
            out["answer"] += ("\n(Database labels added by Python: " + "; ".join(out["labels_added"]) + ".)")
    return out


def print_answer(res):
    if res.get("source") == "prebuilt":
        print(f"\n=== ANSWER (pre-built by Python from the database rows, correct by construction: the LLM answer failed "
              f"the checks twice) ===\n{res['answer']}")
    else:
        print(f"\n=== ANSWER ({res['backend']}) ===\n{res['answer']}")
    print("\nSources of the retrieved rows:")
    df = load_table().set_index("material")
    for i, h in enumerate(res["hits"], 1):
        r = df.loc[h["material"]]
        print(f"  [{i}] {h['material']}: {r['source']} (status: {r['verify_status']})"
              + (f" [{dataset.DATASHEET_LABEL}]" if dataset.is_datasheet(r.to_dict()) else "")
              + (" [discontinued]" if dataset.is_discontinued(r.to_dict()) else ""))
    if res.get("property_issues"):
        print(f"[guardrail] property numbers that are not values of the material named in the question: "
              f"{res['property_issues']} - check them")
    elif "value_rows" in res and not res["value_rows"]:
        print("[guardrail] no material of the database is named exactly in the question: the answer gives no "
              "property value (checked by Python)")
    elif "value_rows" in res:
        print(f"[guardrail] every property number in the answer is a value of {', '.join(res['value_rows'][:5])}"
              " (checked by Python)")
    if res["suspicious_numbers"]:
        print(f"[guardrail] numbers / report ids not found in the retrieved rows: {res['suspicious_numbers']}"
              " - check them")
    else:
        print("[guardrail] every number and report id in the answer appears in the retrieved database rows"
              + (" and each report id is the source of its material" if res.get("source") != "prebuilt" else "")
              + (" (after one retry)" if res.get("source") == "llm-retry" else ""))
    if res.get("fact_consistent") is not None:
        print(f"[fact-check] the answer {'AGREES' if res['fact_consistent'] else 'does NOT agree'} with the "
              f"database value looked up by Python")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="RAG over the composite material database")
    ap.add_argument("question", nargs="*")
    ap.add_argument("--backend", default=None, choices=["auto", "hf", "ollama"])
    ap.add_argument("-k", type=int, default=TOP_K)
    args = ap.parse_args()
    if args.question:
        print_answer(answer(" ".join(args.question), k=args.k, backend=args.backend))
    else:
        print(f"RAG demo - ask about the {dataset.N_DESCRIPTION} in the database (type 'exit' to stop).")
        while True:
            q = input("\nQuestion: ").strip()
            if q.lower() in ("exit", "quit", ""):
                break
            print_answer(answer(q, k=args.k, backend=args.backend))
