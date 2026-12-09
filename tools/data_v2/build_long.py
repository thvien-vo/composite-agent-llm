"""build_long.py - build data/materials_v2_long.csv from the extraction spec (tools/data_v2/config/spec.csv).

For every spec row: read the value with extractor A (docling) and extractor B (pdfplumber), compare them, apply the
page-image checks (deliverables/data_v2/visual_checks.csv), convert the unit with pint, and cross-check against the
other unit printed in the same cell. A value enters the file only if both extractors agree or the page image settled
it. A deterministic 10 % sample of the agreed values must also have been looked at on the page image.

Outputs: data/materials_v2_long.csv, deliverables/data_v2/work/pending_visual.csv (values still to look at),
deliverables/data_v2/work/build_long_report.txt, and new lines appended to deliverables/data_v2/changes.csv.

  venv_data\\Scripts\\python.exe -I tools\\data_v2\\build_long.py
"""
import csv
import datetime as dt
import hashlib
import json
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lookup  # noqa: E402
import mh17  # noqa: E402
from schema import LONG_COLUMNS, LONG_SCHEMA, TARGET_UNIT, convert  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
CFG = os.path.join(HERE, "config")
DV2 = os.path.join(ROOT, "deliverables", "data_v2")
SRC = os.path.join(DV2, "sources")
WORK = os.path.join(DV2, "work")
BASE_CSV = os.path.join(ROOT, "python", "composite_lamina_dataset_v4.csv")
LONG_OUT = os.path.join(ROOT, "data", "materials_v2_long.csv")
VISUAL = os.path.join(DV2, "visual_checks.csv")
CHANGES = os.path.join(DV2, "changes.csv")
SAMPLE_MOD = 10  # one agreed value in ten is looked at on the page image


def read_csv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def sha256(path, _cache={}):
    if path not in _cache:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        _cache[path] = h.hexdigest()
    return _cache[path]


def same(a, b):
    try:
        return a is not None and b is not None and float(a) == float(b)
    except ValueError:
        return False


def sig(x, n=4):
    """Round a converted value to n significant digits (the printed values carry 3-4)."""
    return float(f"{x:.{n}g}")


def visual_key(s):
    return f"{s['material_id']}|{s['property']}|{s['pick']}|{s['source_key']}|p{s['page']}"


def in_sample(key):
    return int(hashlib.sha1(key.encode()).hexdigest(), 16) % SAMPLE_MOD == 0


def extractor_versions(stem, page):
    out = {}
    for ex in ("docling", "pdfplumber"):
        d = lookup.load(stem, page, ex)
        out[ex] = f"{ex} {d.get('version', '')}".strip() if d else None
    return out


def material_info():
    info = {m["material_id"]: m for m in read_csv(os.path.join(CFG, "materials.csv"))}
    for b in read_csv(BASE_CSV):
        info[f"BASE-{b['id']}"] = dict(material_id=f"BASE-{b['id']}", name=b["material"], fibre=b["fiber"],
                                       fibre_class=b["fiber_class"], matrix=b["matrix"],
                                       matrix_family=b["matrix_family"], product_form="UD tape", notes="")
    return info


def main():
    sources = {s["source_key"]: s for s in read_csv(os.path.join(CFG, "sources.csv"))}
    spec = read_csv(os.path.join(CFG, "spec.csv"))
    mats = material_info()
    visual = {v["key"]: v for v in read_csv(VISUAL)} if os.path.exists(VISUAL) else {}
    rows, pending, absent, warnings = [], [], [], []
    used_visual = set()

    for s in spec:
        src = sources[s["source_key"]]
        pdf = os.path.join(SRC, src["file"].replace("/", os.sep))
        stem = os.path.splitext(os.path.basename(pdf))[0]
        page = int(s["page"])
        prop = s["property"]
        vers = extractor_versions(stem, page)
        meta, table_txt = {}, ""
        if s["kind"] == "mh17":
            A = mh17.read_a(lookup.load(stem, page, "docling"), prop, s["pick"])
            B = mh17.read_b(pdf, page, prop, s["pick"])
            va, vb, wa, wb = A["value"], B["value"], A["where"], B["where"]
            ca = cb = None
            hdr = mh17.page_header(pdf, page)
            meta = {k: B.get(k, "") for k in ("n_specimens", "n_batches", "data_class", "unit_ok")}
            table_txt = f"{hdr['table']} - {wb}"
            if B.get("unit_ok") is False:
                warnings.append(f"{visual_key(s)}: unit label of the block does not match {s['unit_raw']}")
        else:
            va, ca, wa = lookup.lookup(s, stem, "docling")
            vb, cb, wb = lookup.lookup(s, stem, "pdfplumber")
            hdr = None
            table_txt = wb if vb is not None else wa
            if s["kind"] in ("text", "textns"):
                table_txt = f"{s['table_index']} - {table_txt}"
        key = visual_key(s)
        agree = same(va, vb)
        vis = visual.get(key)
        if vis:
            used_visual.add(key)
        if not agree and va is None and vb is None and not vis:
            absent.append(dict(key=key, reason=f"A: {wa} | B: {wb}"))
            continue
        need_visual = (not agree) or in_sample(key)
        if need_visual and not vis:
            pending.append(dict(key=key, pdf=src["file"], page=page, property=prop, pick=s["pick"],
                                A=va, B=vb, where_a=wa, where_b=wb, reason="disagree" if not agree else "sample"))
            continue
        if vis and vis["value_seen"].strip().lower() == "absent":
            absent.append(dict(key=key, reason=f"page image: value absent ({vis.get('note', '')})"))
            continue
        raw = vis["value_seen"].strip() if (vis and not agree) else va
        if vis and agree and not same(vis["value_seen"], va):
            raise SystemExit(f"{key}: page image shows {vis['value_seen']} but both extractors read {va}")
        value_raw = float(raw)
        value, unit = convert(value_raw, s["unit_raw"].replace("g/cc", "g/cm^3"), prop)
        if s["unit_raw"] not in (TARGET_UNIT[prop], "g/cc", "%", "-"):
            value = sig(value)
        notes = [s["notes"]] if s["notes"] else []
        # cross-check against the other unit printed in the same cell
        if s.get("alt_pick") and s["kind"] == "table":
            cell = cb or ca
            alt = lookup.pick_number(cell, s["alt_pick"]) if cell else None
            if alt is not None:
                alt_si, _ = convert(float(alt), s["alt_unit"], prop) if s["alt_unit"] != "lb/in^3" else \
                    (float(alt) * 27.6799047, "g/cm^3")
                d = abs(alt_si - value) / value * 100
                notes.append(f"cell also prints {alt} {s['alt_unit']} = {alt_si:.4g} {unit} ({d:.1f}% apart)")
                if d > 2.5:
                    warnings.append(f"{key}: SI {value} vs {alt} {s['alt_unit']} -> {alt_si:.4g} differ {d:.1f}%")
        if meta.get("data_class"):
            notes.append(f"data class {meta['data_class']}")
        norm = s["norm_basis"]
        cond = s["condition_original"]
        if s["kind"] == "mh17":
            if s["pick"] == "norm":
                norm = "normalized: " + (hdr["normalized_by"] or "(text not read)")
            col = wb.split("column ")[-1].split(",")[0] if "column " in wb else ""
            cond = f"{col} (MIL-HDBK-17 condition column)" if col else cond
        m = mats[s["material_id"]]
        rows.append(dict(
            record_id=f"{s['material_id']}|{prop}|{s['statistic']}|{s['pick']}|{s['source_key']}|p{page}",
            material_id=s["material_id"], fibre=m["fibre"], fibre_class=m["fibre_class"], matrix=m["matrix"],
            matrix_family=m["matrix_family"], product_form=m.get("product_form") or "UD tape",
            property=prop, value=value, unit=unit, value_raw=raw, unit_raw=s["unit_raw"],
            property_definition=s["property_definition"], condition_original=cond,
            condition_mapped="not_applicable" if prop in ("density", "CPT", "Vf") else "RTD",
            statistic=s["statistic"], n_specimens=meta.get("n_specimens", ""), n_batches=meta.get("n_batches", ""),
            norm_basis=norm, derived=False, derivation_formula="", uncertainty_pct="",
            source_type=src["source_type"], source_title=src["title"], source_id_revision=src["source_id_revision"],
            url_or_doi=src["url_or_doi"], page=str(page), table=table_txt, source_sha256=sha256(pdf),
            distribution_statement=src["distribution_statement"],
            dist_statement_A=src["dist_statement_A"].lower() == "true", quality_flag=src["quality_flag"],
            extractor_a=vers["docling"] or "docling: not run on this page (stopped for low memory)",
            extractor_b=vers["pdfplumber"] or "pdfplumber: no output",
            value_extractor_a="" if va is None else va, value_extractor_b="" if vb is None else vb,
            extractors_agree=agree, verified_by_image=bool(vis), use=s["use"],
            notes="; ".join(n for n in notes if n)))

    df = pd.DataFrame(rows, columns=LONG_COLUMNS)
    fill_context(df)
    df = LONG_SCHEMA.validate(df)  # hard fail on a schema error
    if not pending:  # the data file (and its change log) is written only once every check is settled
        os.makedirs(os.path.dirname(LONG_OUT), exist_ok=True)
        log_changes(df)
        df.to_csv(LONG_OUT, index=False, encoding="utf-8")
    else:
        df.to_csv(os.path.join(WORK, "long_draft.csv"), index=False, encoding="utf-8")
    pd.DataFrame(pending).to_csv(os.path.join(WORK, "pending_visual.csv"), index=False, encoding="utf-8")
    unused = sorted(set(visual) - used_visual)
    with open(os.path.join(WORK, "build_long_report.txt"), "w", encoding="utf-8") as f:
        f.write(f"rows written: {len(df)}\npending page-image checks: {len(pending)}\n"
                f"absent (not in source): {len(absent)}\nunused visual checks: {len(unused)}\n\n")
        f.write("WARNINGS\n" + "\n".join(warnings) + "\n\nABSENT\n")
        f.write("\n".join(f"{a['key']}: {a['reason']}" for a in absent) + "\n\nUNUSED VISUAL KEYS\n")
        f.write("\n".join(unused) + "\n")
    print(f"rows {len(df)}, pending {len(pending)}, absent {len(absent)}, warnings {len(warnings)}, "
          f"agree {int(df['extractors_agree'].sum())}, image-verified {int(df['verified_by_image'].sum())}")


def fill_context(df):
    """vf/cpt nominal and measured of each material (from its own Vf and CPT rows) on every row of the material."""
    for c in ("vf_nominal", "vf_measured", "cpt_nominal", "cpt_measured"):
        df[c] = df[c].astype(object)
    for mid, g in df.groupby("material_id"):
        ctx = {}
        for prop, col in (("Vf", "vf"), ("CPT", "cpt")):
            nom = g[(g.property == prop) & (g.statistic == "nominal")]["value"]
            mea = g[(g.property == prop) & (g.statistic.isin(["mean", "typical"]))]["value"]
            ctx[f"{col}_nominal"] = nom.iloc[0] if len(nom) else ""
            ctx[f"{col}_measured"] = mea.iloc[0] if len(mea) else ""
        for k, v in ctx.items():
            df.loc[df.material_id == mid, k] = v


def log_changes(df):
    """Append one line per new or changed value to changes.csv (never rewrites it)."""
    old = {}
    if os.path.exists(LONG_OUT):
        for r in read_csv(LONG_OUT):
            old[r["record_id"]] = r["value"]
    new_file = not os.path.exists(CHANGES)
    now = dt.datetime.now().isoformat(timespec="seconds")
    with open(CHANGES, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new_file:
            w.writerow(["timestamp", "file", "record_id", "field", "old", "new", "reason", "who"])
        for r in df.itertuples():
            if r.record_id not in old:
                w.writerow([now, "data/materials_v2_long.csv", r.record_id, "value", "", r.value,
                            "added from source (two extractors / page image)", "build_long.py"])
            elif float(old[r.record_id]) != float(r.value):
                w.writerow([now, "data/materials_v2_long.csv", r.record_id, "value", old[r.record_id], r.value,
                            "re-extracted", "build_long.py"])
        for rid in sorted(set(old) - set(df.record_id)):
            w.writerow([now, "data/materials_v2_long.csv", rid, "value", old[rid], "", "removed", "build_long.py"])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
