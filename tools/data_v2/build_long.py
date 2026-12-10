"""build_long.py - build data/materials_v2_long.csv from the extraction spec (tools/data_v2/config/spec.csv).

For every spec row: read the value with extractor A (docling) and extractor B (pdfplumber), compare them, apply the
page-image checks (deliverables/data_v2/visual_checks.csv), convert the unit with pint, and cross-check against the
other unit printed in the same cell. A value enters the file only if both extractors agree or the page image settled
it. A deterministic 10 % sample of the agreed values must also have been looked at on the page image.

User decisions of 2026-12-10 applied here: a shear strength is stored under the property of its definition
(schema.shear_property: S_5pct, S_pm45_max, S_vnotch_max, S_unknown); tools/data_v2/config/decisions.csv removes
values (action drop: the value is left out and the reason goes to the notes of the material's other values and to
changes.csv) or overrides their quality_flag (action flag); data_class is the MIL-HDBK-17 data class of the table;
usable_for_training follows schema.usable_for_training.

Second set of decisions of 2026-12-10 (numbered 10-12): every shear strength carries test_method
(schema.shear_test_method; an S_5pct value that is not pm45 is not usable for training); the sources listed in
config/removed_sources.csv are out of the source list (a spec row that still uses one stops the build; the values
they gave are logged as removed, with the reason); every value carries the cure_process of its material
(config/cure_process.csv, with the evidence).

Third set (13-15): NCP-RP-2008-006 and NMS 451/6 joined config/removed_sources.csv; the file where a removed source
was listed (column listed_in) is the file of its line in changes.csv.

User decision 16 (2026-12-10) replaces decisions 11-14 on distribution labels: an NCAMP document is used if it carries
'Distribution Statement A' or the sentence 'intended for general distribution to the public'. Every source carries
distribution_basis and distribution_page (sources.csv), copied to the long file; the SHA-256 listed in sources.csv
must match the file. removed_sources.csv keeps its rows with a status: 'removed' and 'rejected' sources must not be
listed or read; 'restored' ones are back in sources.csv (their restore is logged once, and the values they give
again are logged with the restore reason). Spec kind 'grid' reads an NCAMP lamina summary table (ncamp_grid.py):
extractor A the docling cell (it must hold a single number), extractor B the word positions of the PDF page.

User decision 17 (2026-12-10): decisions.csv action 'rename' stores a value under the property set_property (long
file only, use long_only); the record id changes with the property and the rename is logged once (AS4/LMPAEK E2 is
the compression modulus E2c, not usable for training).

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
import ncamp_grid  # noqa: E402
from schema import (LONG_COLUMNS, LONG_SCHEMA, NOT_FOR_TRAINING_PROPERTIES, SHEAR_PROPERTIES,  # noqa: E402
                    TARGET_UNIT, convert, shear_property, shear_test_method, usable_for_training)

ROOT = os.path.dirname(os.path.dirname(HERE))
CFG = os.path.join(HERE, "config")
DV2 = os.path.join(ROOT, "deliverables", "data_v2")
SRC = os.path.join(DV2, "sources")
WORK = os.path.join(DV2, "work")
BASE_CSV = os.path.join(ROOT, "python", "composite_lamina_dataset_v4.csv")
LONG_OUT = os.path.join(ROOT, "data", "materials_v2_long.csv")
VISUAL = os.path.join(DV2, "visual_checks.csv")
CHANGES = os.path.join(DV2, "changes.csv")
DECISIONS = os.path.join(CFG, "decisions.csv")
REMOVED_SOURCES = os.path.join(CFG, "removed_sources.csv")
CURE = os.path.join(CFG, "cure_process.csv")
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
    decisions = {(d["material_id"], d["property"]): d for d in read_csv(DECISIONS)}
    status = {r["source_key"]: r for r in read_csv(REMOVED_SOURCES)}
    removed = {k: r for k, r in status.items() if r["status"] in ("removed", "rejected")}
    restored = {k: r for k, r in status.items() if r["status"] == "restored"}
    if set(status) != set(removed) | set(restored):
        raise SystemExit("removed_sources.csv: status must be removed, rejected or restored")
    cure = {c["material_id"]: c for c in read_csv(CURE)}
    still = sorted(set(removed) & set(sources))
    if still:
        raise SystemExit(f"sources.csv still lists removed sources: {still}")
    missing = sorted(set(restored) - set(sources))
    if missing:
        raise SystemExit(f"restored sources not in sources.csv: {missing}")
    for k, src in sources.items():  # decision 16: every source names its distribution basis
        if src["distribution_basis"] not in ("statement_A", "general_public_sentence",
                                             "public_datasheet_no_statement"):
            raise SystemExit(f"{k}: distribution_basis {src['distribution_basis']!r}")
        if src["source_type"].startswith("ncamp") and (src["distribution_basis"] == "public_datasheet_no_statement"
                                                       or not src["distribution_page"]):
            raise SystemExit(f"{k}: an NCAMP document needs a distribution sentence and its page")
    still = sorted({s["source_key"] for s in spec} & set(removed))
    if still:
        raise SystemExit(f"spec.csv still reads removed sources: {still}")
    used_decisions, dropped, flagged = set(), {}, {}  # dropped: record_id -> (material_id, property, reason)
    renamed = {}  # decision 17: new record_id -> (old record_id, reason)
    rows, pending, absent, warnings = [], [], [], []
    used_visual = set()

    for s in spec:
        src = sources[s["source_key"]]
        pdf = os.path.join(SRC, src["file"].replace("/", os.sep))
        stem = os.path.splitext(os.path.basename(pdf))[0]
        if sha256(pdf) != src["sha256"]:
            raise SystemExit(f"{s['source_key']}: SHA-256 of {src['file']} differs from sources.csv")
        page = int(s["page"])
        prop = s["property"]  # extraction key of the spec
        out_prop = shear_property(s["property_definition"]) if prop == "S" else prop  # stored property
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
        elif s["kind"] == "grid":
            va, wa = ncamp_grid.read_a(lookup.load(stem, page, "docling"), s)
            vb, wb = ncamp_grid.read_b(pdf, page, s)
            ca = cb = None
            hdr = None
            table_txt = f"lamina summary table - {wb if vb is not None else wa}"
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
        value, unit = convert(value_raw, s["unit_raw"].replace("g/cc", "g/cm^3"), out_prop)
        if s["unit_raw"] not in (TARGET_UNIT[out_prop], "g/cc", "%", "-"):
            value = sig(value)
        notes = [s["notes"]] if s["notes"] else []
        # cross-check against the other unit printed in the same cell
        if s.get("alt_pick") and s["kind"] == "table":
            cell = cb or ca
            alt = lookup.pick_number(cell, s["alt_pick"]) if cell else None
            if alt is not None:
                alt_si, _ = convert(float(alt), s["alt_unit"], out_prop) if s["alt_unit"] != "lb/in^3" else \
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
        quality = src["quality_flag"]
        use = s["use"]
        dec = decisions.get((s["material_id"], out_prop))
        if dec and dec["action"] == "rename":  # decision 17: stored under another property, long file only
            used_decisions.add((s["material_id"], out_prop))
            new_prop = dec["set_property"]
            if new_prop not in TARGET_UNIT or TARGET_UNIT[new_prop] != TARGET_UNIT[out_prop]:
                raise SystemExit(f"decisions.csv: cannot rename {out_prop} to {new_prop!r}")
            old_id = f"{s['material_id']}|{out_prop}|{s['statistic']}|{s['pick']}|{s['source_key']}|p{page}"
            why = f"{dec['reason']}; {dec['decision']}"
            notes.append(f"stored as {new_prop}, not {out_prop} ({dec['decision']}): {dec['reason']}")
            out_prop, use, dec = new_prop, "long_only", None
            renamed[f"{s['material_id']}|{out_prop}|{s['statistic']}|{s['pick']}|{s['source_key']}|p{page}"] =                 (old_id, why)
        record_id = f"{s['material_id']}|{out_prop}|{s['statistic']}|{s['pick']}|{s['source_key']}|p{page}"
        if dec:
            used_decisions.add((s["material_id"], out_prop))
            if dec["action"] == "drop":
                dropped[record_id] = (s["material_id"], out_prop, f"{dec['reason']}; {dec['decision']}")
                continue
            if dec["action"] != "flag" or not dec["set_quality_flag"]:
                raise SystemExit(f"decisions.csv: unknown action for {s['material_id']} {out_prop}: {dec}")
            quality = dec["set_quality_flag"]
            flagged[record_id] = f"{dec['reason']}; {dec['decision']}"
            notes.append(f"quality_flag {quality} ({dec['decision']}): {dec['reason']}")
        data_class = (meta.get("data_class") or "not_applicable").strip().lower()
        test_method = shear_test_method(s["property_definition"]) if out_prop in SHEAR_PROPERTIES else "not_applicable"
        if s["material_id"] not in cure:
            raise SystemExit(f"cure_process.csv has no row for {s['material_id']}")
        rows.append(dict(
            record_id=record_id,
            material_id=s["material_id"], fibre=m["fibre"], fibre_class=m["fibre_class"], matrix=m["matrix"],
            matrix_family=m["matrix_family"], product_form=m.get("product_form") or "UD tape",
            cure_process=cure[s["material_id"]]["cure_process"],
            property=out_prop, value=value, unit=unit, value_raw=raw, unit_raw=s["unit_raw"],
            property_definition=s["property_definition"], test_method=test_method, condition_original=cond,
            condition_mapped="not_applicable" if out_prop in ("density", "CPT", "Vf") else "RTD",
            statistic=s["statistic"], n_specimens=meta.get("n_specimens", ""), n_batches=meta.get("n_batches", ""),
            norm_basis=norm, derived=False, derivation_formula="", uncertainty_pct="",
            source_type=src["source_type"], source_title=src["title"], source_id_revision=src["source_id_revision"],
            url_or_doi=src["url_or_doi"], page=str(page), table=table_txt, source_sha256=sha256(pdf),
            distribution_statement=src["distribution_statement"],
            dist_statement_A=src["dist_statement_A"].lower() == "true",
            distribution_basis=f"{src['distribution_basis']} (p.{src['distribution_page']})"
            if src["distribution_page"] else src["distribution_basis"], quality_flag=quality,
            data_class=data_class, usable_for_training=usable_for_training(quality, data_class, out_prop, test_method),
            extractor_a=vers["docling"] or "docling: not run on this page (stopped for low memory)",
            extractor_b=vers["pdfplumber"] or "pdfplumber: no output",
            value_extractor_a="" if va is None else va, value_extractor_b="" if vb is None else vb,
            extractors_agree=agree, verified_by_image=bool(vis), use=use,
            notes="; ".join(n for n in notes if n)))

    unused_dec = set(decisions) - used_decisions
    if unused_dec:
        raise SystemExit(f"decisions.csv rows that match no value: {sorted(unused_dec)}")
    # the reason of a removed value goes to the notes of the material's remaining values
    for mid in sorted({v[0] for v in dropped.values()}):
        gone = sorted({v[1] for v in dropped.values() if v[0] == mid})
        why = sorted({v[2] for v in dropped.values() if v[0] == mid})
        msg = f"{', '.join(gone)} removed: " + " | ".join(why)
        for r in rows:
            if r["material_id"] == mid:
                r["notes"] = f"{r['notes']}; {msg}" if r["notes"] else msg
    df = pd.DataFrame(rows, columns=LONG_COLUMNS)
    fill_context(df)
    df = LONG_SCHEMA.validate(df)  # hard fail on a schema error
    if not pending:  # the data file (and its change log) is written only once every check is settled
        os.makedirs(os.path.dirname(LONG_OUT), exist_ok=True)
        log_changes(df, {rid: v[2] for rid, v in dropped.items()}, flagged, removed, cure, restored, sources,
                    renamed)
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
          f"agree {int(df['extractors_agree'].sum())}, image-verified {int(df['verified_by_image'].sum())}, "
          f"dropped by decision {len(dropped)}, usable_for_training {int(df['usable_for_training'].sum())}")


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


RULE_TEXT = {  # why a value is not usable for training (schema.usable_for_training)
    "typical_datasheet": "typical data-sheet value: lookup only, labelled typical (user decision 2, 2026-12-10)",
    "suspect_normalisation": "quality_flag suspect_normalisation (user decision 4, 2026-12-10)",
    "screening": "MIL-HDBK-17 data class Screening (user decision 5, 2026-12-10)",
    "s5": "S_5pct with test_method {tm}: S_5pct trains on pm45 only (user decision 10, 2026-12-10)",
    "property": "property {p} is stored for lookup and is not a model target (user decision 17, 2026-12-10)",
}


def removed_reason(rid, removed):
    """Reason for a value whose source left the source list (user decision 11), or None."""
    r = removed.get(rid.split("|")[4]) if rid.count("|") >= 5 else None
    if r is None:
        return None
    return (f"source {r['source_id_revision']} removed from the source list: {r['reason']}; {r['decision']}. "
            f"{r['replacement_search']}")


def restore_reason(r):
    return (f"restored: {r['source_id_revision']} is back in the source list ({r['status_decision']}): "
            f"{r['status_reason']}")


def log_changes(df, drop_reasons, flag_reasons, removed, cure, restored, sources, renamed):
    """Append one line per new, changed, renamed or removed value to changes.csv (never rewrites it)."""
    old = {}
    if os.path.exists(LONG_OUT):
        for r in read_csv(LONG_OUT):
            old[r["record_id"]] = r
    new_file = not os.path.exists(CHANGES)
    logged = set()  # (file, record_id, field) already in changes.csv, for the one-off lines below
    logged_new = set()  # (file, record_id, field, new) for lines that may come twice with another value
    if not new_file:
        for c in read_csv(CHANGES):
            logged.add((c["file"], c["record_id"], c["field"]))
            logged_new.add((c["file"], c["record_id"], c["field"], c["new"]))
    now = dt.datetime.now().isoformat(timespec="seconds")
    f_long = "data/materials_v2_long.csv"
    f_src = "tools/data_v2/config/sources.csv"
    old_cols = set(next(iter(old.values()))) if old else set()
    with open(CHANGES, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new_file:
            w.writerow(["timestamp", "file", "record_id", "field", "old", "new", "reason", "who"])
        for key, r in sorted(removed.items()):  # decisions 11, 13, 14, 16: the source list itself
            if (r["listed_in"], key, "source") not in logged:
                what = "not admitted to" if r["status"] == "rejected" else "removed from"
                w.writerow([now, r["listed_in"], key, "source", r["source_id_revision"] if r["status"] == "removed"
                            else "", "", f"{what} the source list: {r['reason']}; {r['decision']}", "build_long.py"])
        for key, r in sorted(restored.items()):  # decision 16: back in the source list
            if (f_src, key, "source", r["source_id_revision"]) not in logged_new:
                w.writerow([now, f_src, key, "source", "", r["source_id_revision"], restore_reason(r),
                            "build_long.py"])
        for key, src in sorted(sources.items()):  # decision 16: new sources (the hand-downloaded MPDRs)
            if (f_src, key, "source") not in logged and key not in restored and src["source_type"] == "ncamp_mpdr" \
                    and src["file"].startswith("manual/"):
                w.writerow([now, f_src, key, "source", "", src["source_id_revision"],
                            f"added: hand-downloaded NCAMP report, cover checked, {src['distribution_basis']} "
                            f"(p.{src['distribution_page']}), SHA-256 {src['sha256']} (user decision 16, 2026-12-10)",
                            "build_long.py"])
        if old and "distribution_basis" not in old_cols:
            w.writerow([now, f_long, "*", "columns", "", "distribution_basis",
                        "column added: distribution basis of the source and its page (user decision 16, 2026-12-10; "
                        "tools/data_v2/config/sources.csv)", "build_long.py"])
        if old and "usable_for_training" not in old_cols:
            w.writerow([now, f_long, "*", "columns", "", "data_class; usable_for_training",
                        "columns added (user decisions 2, 4, 5, 2026-12-10)", "build_long.py"])
        if old and "test_method" not in old_cols:
            w.writerow([now, f_long, "*", "columns", "", "cure_process; test_method",
                        "columns added: cure_process of every value (user decision 12, 2026-12-10; evidence in "
                        "tools/data_v2/config/cure_process.csv), test_method of every shear strength, "
                        "not_applicable for other properties (user decision 10, 2026-12-10)", "build_long.py"])
        if old and "cure_process" not in old_cols:  # one line per material: the value is a material attribute
            for mid, g in df.groupby("material_id"):
                w.writerow([now, f_long, f"{mid}|*", "cure_process", "", g["cure_process"].iloc[0],
                            f"{cure[mid]['evidence']} (user decision 12, 2026-12-10)", "build_long.py"])
        matched = set()
        for r in df.itertuples():
            rid = r.record_id
            prev = old.get(rid)
            if prev is None and r.property.startswith("S_"):  # same value, stored before as property S
                cand = rid.replace(f"|{r.property}|", "|S|", 1)
                if cand in old:
                    prev = old[cand]
                    w.writerow([now, f_long, f"{cand} -> {rid}", "property", "S", r.property,
                                f"shear strength stored by its definition ({r.property_definition}); "
                                "user decision 6, 2026-12-10", "build_long.py"])
                    matched.add(cand)
            if prev is None and rid in renamed and renamed[rid][0] in old:  # decision 17: same value, new property
                cand, why = renamed[rid]
                prev = old[cand]
                w.writerow([now, f_long, f"{cand} -> {rid}", "property", prev["property"], r.property, why,
                            "build_long.py"])
                if prev["use"] != r.use:
                    w.writerow([now, f_long, rid, "use", prev["use"], r.use, why, "build_long.py"])
                matched.add(cand)
            if prev is None:
                src_key = rid.split("|")[4]
                w.writerow([now, f_long, rid, "value", "", r.value,
                            restore_reason(restored[src_key]) if src_key in restored else
                            "added from source (two extractors / page image)", "build_long.py"])
                continue
            matched.add(prev["record_id"])
            if float(prev["value"]) != float(r.value):
                w.writerow([now, f_long, rid, "value", prev["value"], r.value, "re-extracted", "build_long.py"])
            if r.test_method != "not_applicable" and prev.get("test_method", "") != r.test_method:
                w.writerow([now, f_long, rid, "test_method", prev.get("test_method", ""), r.test_method,
                            f"from the source definition '{r.property_definition}' (user decision 10, 2026-12-10)",
                            "build_long.py"])
            if "cure_process" in prev and prev["cure_process"] != r.cure_process:
                w.writerow([now, f_long, rid, "cure_process", prev["cure_process"], r.cure_process,
                            f"{cure[r.material_id]['evidence']} (user decision 12, 2026-12-10)", "build_long.py"])
            if prev["quality_flag"] != r.quality_flag:
                w.writerow([now, f_long, rid, "quality_flag", prev["quality_flag"], r.quality_flag,
                            flag_reasons.get(rid, "source quality flag changed"), "build_long.py"])
            prev_use = prev.get("usable_for_training", "")
            if str(prev_use) != str(r.usable_for_training):
                why = (RULE_TEXT["screening"] if r.data_class == "screening" else
                       RULE_TEXT.get(r.quality_flag) or
                       (RULE_TEXT["s5"].format(tm=r.test_method) if r.property == "S_5pct" else "") or
                       (RULE_TEXT["property"].format(p=r.property) if r.property in NOT_FOR_TRAINING_PROPERTIES
                        else ""))
                if prev_use or not r.usable_for_training:  # a first True is the default and is not logged
                    w.writerow([now, f_long, rid, "usable_for_training", prev_use, r.usable_for_training, why,
                                "build_long.py"])
        for rid in sorted(set(old) - matched):
            why = drop_reasons.get(rid) or removed_reason(rid, removed) or "removed"
            w.writerow([now, f_long, rid, "value", old[rid]["value"], "", why, "build_long.py"])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
