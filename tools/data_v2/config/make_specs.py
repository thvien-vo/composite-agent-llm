"""make_specs.py - write spec.csv: for every value to extract, where it sits in which source (page, table, row label,
column or text pattern), how to read it, and what it means. Pages, row labels, notes and test methods were checked
on the page images and the page text; every statement in a 'notes' or 'norm_basis' cell quotes its source.

  venv_data\\Scripts\\python.exe -I tools\\data_v2\\config\\make_specs.py
"""
import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
COLS = ["material_id", "property", "source_key", "kind", "page", "table_index", "table_index_b", "row_regex",
        "col_regex", "col_occ", "merged", "pick", "unit_raw", "alt_pick", "alt_unit", "condition_original",
        "statistic", "norm_basis", "property_definition", "use", "notes", "row_tokens"]


def row(**kw):
    r = {c: "" for c in COLS}
    r.update(kw)
    return r


# ---- Toray CMA data sheets ---------------------------------------------------------------------------------------
TORAY_ROWS = {  # label regex (on 'PROPERTY SYMBOL', degree sign removed), pick, unit, alt pick, alt unit
    "Xt": (r"^0 Tensile Strength", "paren", "MPa", "first", "ksi"),
    "Yt": (r"^90 Tensile Strength", "paren", "MPa", "first", "ksi"),
    "E1": (r"^0 Tensile Modulus", "paren", "GPa", "first", "Msi"),
    "E2": (r"^90 Tensile Modulus", "paren", "GPa", "first", "Msi"),
    "Xc": (r"^0 Compressive Strength", "paren", "MPa", "first", "ksi"),
    "Yc": (r"^90 Compressive Strength", "paren", "MPa", "first", "ksi"),
    "S": (r"^In-Plane Shear Strength", "paren", "MPa", "first", "ksi"),
    "G12": (r"^In-Plane Shear Modulus", "paren", "GPa", "first", "Msi"),
    "nu12": (r"^Poisson", "first", "-", "", ""),
    "density": (r"^Laminate Density", "first", "g/cc", "", ""),
    "Vf": (r"^Fiber Volume", "first", "%", "", ""),
    "CPT": (r"^Cured Ply Thickness", "paren", "mm", "first", "in"),
}
TC = {"E1", "E2", "Xt", "Xc", "Yt", "Yc"}  # tension and compression values
NOT_STATED = "not stated on the table page"
TORAY = [  # material_id, source, page, docling table, pdfplumber table, properties, RTA text, norm basis of tension and
    # compression values, S definition, page of the 'lot averages' statement
    ("TCMA-2510-T700G", "TORAY_2510", 2, 0, 0, "E1 E2 G12 nu12 Xt Xc Yt Yc S density Vf CPT",
     "RTA: 72 F (22 C), ambient; oven cure (table title 'P707AG-15 (OVEN CURE)')", NOT_STATED + " (page 3 carries 'Tension and compression values are normalized to "
     "the indicated CPT values' for its own table)", "F12 @ ultimate, ASTM D5379 (V-notch)", 4),
    ("TCMA-2511-T800S", "TORAY_2511", 3, 1, 1, "E1 E2 G12 Xt Xc Yt Yc S density Vf CPT",
     "RTA: 72 F (22 C), ambient", NOT_STATED, "F12 @ 5% strain, ASTM D5379 (V-notch)", 6),
    ("TCMA-2511-M46J", "TORAY_2511", 4, 1, 1, "E1 E2 G12 Xt Xc Yt Yc S density Vf CPT",
     "RTA: 72 F (22 C), ambient", NOT_STATED, "F12 @ 5% strain, ASTM D5379 (V-notch)", 6),
    ("TCMA-3900-T800S", "TORAY_3900", 2, 2, 2, "E1 E2 G12 Xt Xc Yt Yc S density CPT",
     "RTA: 72 F (22 C), ambient", "CPT: 'Tension and compression values are normalized to the indicated CPT values'",
     "F12 @ 5% strain; method printed 'ASTM D5329' (the G12 row reads ASTM D5379)", 4),
    ("TCMA-3960-T1100G-GR192", "TORAY_3960", 3, 0, 0, "E1 E2 G12 Xt Xc Yt Yc S density Vf CPT",
     "RTA: 72 F/22 C, as-received (autoclave cure)", NOT_STATED, "F12 @ 5% strain, ASTM D5379 (V-notch)", 6),
    ("TCMA-4000-T1100G", "TORAY_4000", 2, 1, 2, "E1 E2 G12 Xt Xc Yt S density Vf CPT",
     "RTA: 72 F/22 C, as received (autoclave cure)", "Vf 55.0%: '*Properties normalized to nominal Vf of 55.0%'",
     "F12 @ 5% strain, ASTM D5379 (V-notch)", 3),
]
TORAY_DEF = {"E1": "E1t, ASTM D3039 (tension)", "E2": "E2t, ASTM D3039 (tension)", "nu12": "nu12 (tension)",
             "density": "laminate density, ASTM D792", "Vf": "fibre volume fraction, ASTM D3171",
             "CPT": "cured ply thickness (the CPT the tension/compression values refer to)"}


def toray_rows():
    out = []
    for mid, src, page, ta, tb, props, cond, norm, sdef, lot_page in TORAY:
        for prop in props.split():
            rx, pick, unit, apick, aunit = TORAY_ROWS[prop]
            use, notes = "wide", []
            if mid == "TCMA-3960-T1100G-GR192":  # same product as base row 23 (NCAMP T1100G/3960 Gr 192)
                use = "comparison:23"  # density of base row 23: its MPDR (same data set), user decision 16
                if prop == "density":
                    use = "long_only"
                    notes.append("base row 23 takes its density from MPDR CAM-RP-2023-002 (same data set)")
            if mid == "TCMA-2511-M46J" and prop in ("Yt", "E2", "Yc", "G12"):
                notes.append("value identical to the T800S-24K UD table (P211AS-200) of the same data sheet: "
                             "possibly not measured on the M46J product")
            notes.append(f"data sheet p.{lot_page}: 'The data listed herein are lot averages, for reference purposes "
                         "only, and are offered AS-IS'")
            stat = "mean"
            if prop == "CPT":  # 3960/4000 print method ASTM D3171 (measured); 3900 normalizes to it; 2510/2511: '-'
                stat = {"TCMA-3960-T1100G-GR192": "mean", "TCMA-4000-T1100G": "mean",
                        "TCMA-3900-T800S": "nominal"}.get(mid, "typical")
            if mid == "TCMA-4000-T1100G" and prop == "Vf":
                stat = "nominal"
            out.append(row(material_id=mid, property=prop, source_key=src, kind="table", page=page, table_index=ta,
                           table_index_b=tb, row_regex=rx, col_regex=r"^RTA$", col_occ=1,
                           merged="yes" if prop in ("density", "Vf", "CPT") else "", pick=pick, unit_raw=unit,
                           alt_pick=apick, alt_unit=aunit,
                           condition_original=cond if prop not in ("density", "Vf", "CPT") else "laminate",
                           statistic=stat, norm_basis=norm if prop in TC else "none",
                           property_definition=sdef if prop == "S" else TORAY_DEF.get(prop, ""), use=use,
                           notes="; ".join(notes)))
    return out


# ---- Hexcel data sheets ------------------------------------------------------------------------------------------
def hexcel_rows():
    out = []
    for mid, col, base in (("HEX-8552-AS4-134", r"^AS4$", 12), ("HEX-8552-IM7-134", r"^IM7$", 11)):
        phys = {"density": (r"^Nominal Laminate Density", "g/cm^3", "long_only",
                            "nominal laminate density (8552/35%/134 product)", "paren", "lb/in^3"),
                "CPT": (r"^Nominal Cured Ply Thickness", "mm", f"comparison:{base}",
                        "nominal CPT of the 134 g/m2 product (not the 190 g/m2 NCAMP product)", "paren", "in"),
                "Vf": (r"^Nominal Fibre Volume", "%", f"comparison:{base}", "nominal fibre volume", "", "")}
        for prop, (rx, unit, use, d, apick, aunit) in phys.items():
            out.append(row(material_id=mid, property=prop, source_key="HEXCEL_8552_EU", kind="table", page=2,
                           table_index=0, table_index_b=0, row_regex=rx, col_regex=col, col_occ=1, pick="first",
                           unit_raw=unit, alt_pick=apick, alt_unit=aunit, condition_original="laminate",
                           statistic="nominal", norm_basis="none", property_definition=d, use=use,
                           notes=f"base row {base} takes its density from its MPDR (same data set), user decision 16"
                           if prop == "density" else ""))
        # the mechanical table is mis-structured by both extractors; its lines are intact in the page text
        g = r"(\S+) \(\S+\) \S+ \(\S+\)" if col == r"^AS4$" else r"\S+ \(\S+\) (\S+) \(\S+\)"
        mech = {"Xt": r"0 ?Tensile Strength MPa \(ksi\) 25 \(77\) Dry " + g,
                "Yt": r"90 ?Tensile Strength MPa \(ksi\) 25 \(77\) Dry " + g,
                "E1": r"0 ?Tensile Modulus GPa \(msi\) 25 \(77\) Dry " + g,
                "E2": r"90 ?Tensile GPa \(msi\) 25 \(77\) Dry " + g,
                "Xc": r"0 ?Compression MPa \(ksi\) 25 \(77\) Dry " + g,
                "S": r"In-plane Shear 25 \(77\) Dry " + g}
        for prop, rx in mech.items():
            out.append(row(material_id=mid, property=prop, source_key="HEXCEL_8552_EU", kind="text", page=2,
                           table_index=1, row_regex=rx, pick="first",
                           unit_raw="GPa" if prop in ("E1", "E2") else "MPa", condition_original="25 C (77 F), Dry",
                           statistic="typical", norm_basis="not stated",
                           property_definition={"S": "in-plane shear strength (definition not stated on page 2)"}
                           .get(prop, "0 deg / 90 deg tension or compression (data sheet)"),
                           use=f"comparison:{base}", notes="data sheet values (no statistic stated)"))
    f655 = {"Xt": (r"^Tension \(0 ?\)>>^Strength", "MPa", "ksi"), "E1": (r"^Tension \(0 ?\)>>^Modulus", "GPa", "Msi"),
            "Yt": (r"^Tension \(90 ?\)>>^Strength", "MPa", "ksi"),
            "E2": (r"^Tension \(90 ?\)>>^Modulus", "GPa", "Msi"),
            "Xc": (r"^Compression \(0 ?\)>>^Strength", "MPa", "ksi"),
            "S": (r"^Shear \(.45 ?\)>>^(S )?Strength", "MPa", "ksi"),
            "G12": (r"^Shear \(.45 ?\)>>^Modulus", "GPa", "Msi")}
    for prop, (rx, unit, aunit) in f655.items():
        out.append(row(material_id="HEX-F655-IM7", property=prop, source_key="HEXCEL_F655", kind="table", page=4,
                       table_index=0, table_index_b=0, row_regex=rx, col_regex=r"^RT$", col_occ=2, pick="paren",
                       unit_raw=unit, alt_pick="first", alt_unit=aunit, condition_original="RT, autoclave cured",
                       statistic="typical", norm_basis="not stated",
                       property_definition={"E1": "0 deg tension modulus", "S": "shear (+-45) strength (+-45 tension; "
                                            "offset or ultimate not stated)", "G12": "shear (+-45) modulus"}
                       .get(prop, "data sheet tension/compression value"),
                       use="wide", notes="IM7 (12K) carbon tape column; data sheet values (no statistic stated)"))
    return out


# ---- MIL-HDBK-17-2F ----------------------------------------------------------------------------------------------
MH_PLAN = {"page_T1": [("Xt", "norm"), ("Xt", "meas"), ("E1", "norm"), ("E1", "meas"), ("nu12", "only")],
           "page_T2": [("Yt", "only"), ("E2", "only")], "page_C1": [("Xc", "norm"), ("Xc", "meas")],
           "page_C2": [("Yc", "only")], "page_S12": [("S", "only"), ("G12", "only")]}
MH_DEF = {"Xt": "Ftu1, 0 deg tension", "E1": "Et1, 0 deg tension modulus", "nu12": "nu12 (tension)",
          "Yt": "Ftu2, 90 deg tension", "E2": "Et2, 90 deg tension modulus", "Xc": "Fcu1, 0 deg compression",
          "Yc": "Fcu2, 90 deg compression", "S": "Fsu12 ultimate, in-plane shear (+-45 laminate)",
          "G12": "Gs12, in-plane shear modulus (+-45 laminate)"}
# test method printed in the header of each shear table (all are +-45 tension tests; read from the page text)
MH_S_METHOD = {"MH17-HITEX33-E7K8": "ASTM D 3518-76", "MH17-AS4-E7K8": "ASTM D 3518-76", "MH17-CELION-E7K8":
               "ASTM D 3518-76", "MH17-AS4-938": "ASTM D 3518-76", "MH17-CELION-938": "ASTM D 3518-76",
               "MH17-AS4-3502": "ASTM D 3518-76", "MH17-T300-976": "ASTM D 3518-76", "MH17-T650-976": "ASTM D 3518-82",
               "MH17-AS4-5250-3": "ASTM D 3518-76", "MH17-IM6-APC2": "ASTM D 3518-76", "MH17-S2-SP381-284": "SRM 7-88",
               "MH17-S2-SP381-111": "SRM 7-88"}
MH_HEADER = [  # property, text pattern (one group), unit, statistic, definition
    ("CPT", r"\((0\.\d+)\s*in\.?\s*CPT\)", "in", "nominal", "CPT of the normalization ('NORMALIZED BY: ... (x in. CPT)')"),
    ("Vf", r"NORMALIZED BY:[^%]{0,90}?to (\d+)\s*%", "%", "nominal",
     "fibre volume of the normalization ('NORMALIZED BY: ... to x%')"),
    ("density", r"DENSITY:\s*(\d\.\d+)\s*g/cm", "g/cm^3", "typical",
     "composite density printed (single value) in the data-set header of the 0 deg tension table"),
    ("Vf", r"FIBER VOLUME:\s*(\d+(?:\.\d+)?)\s*%", "%", "typical",
     "fibre volume printed (single value) in the data-set header of the 0 deg tension table"),
    ("CPT", r"PLY THICKNESS:\s*(0\.\d+)\s*in", "in", "typical",
     "ply thickness printed (single value) in the data-set header of the 0 deg tension table"),
]


def milhdbk_rows():
    out = []
    with open(os.path.join(HERE, "milhdbk_pages.csv"), encoding="utf-8") as f:
        mats = list(csv.DictReader(f))
    for m in mats:
        wide = m["use"]  # 'wide' or 'comparison:<base id>'
        for key, props in MH_PLAN.items():
            if not m[key]:
                continue
            for prop, pick in props:
                out.append(row(material_id=m["material_id"], property=prop, source_key="MILHDBK17_2F", kind="mh17",
                               page=m[key], pick=pick, unit_raw="Msi" if prop in ("E1", "E2", "G12") else
                               ("-" if prop == "nu12" else "ksi"),
                               condition_original="room temperature, ambient (column read from the table)",
                               statistic="mean", norm_basis={"norm": "(normalized; text read from the table)",
                                                             "meas": "as measured", "only": "not normalized"}[pick],
                               property_definition=(MH_DEF[prop] if prop not in ("S", "G12") else
                                                    MH_DEF[prop].replace("(+-45 laminate)", "(+-45 tension, "
                                                    + MH_S_METHOD[m["material_id"]] + ")")),
                               use=wide if pick != "meas" else "long_only",
                               notes=f"MIL-HDBK-17-2F section {m['section']}"))
        for prop, rx, unit, stat, d in MH_HEADER:
            use = wide if stat == "nominal" or prop == "density" else "long_only"
            # (the wide Vf and CPT are those of the normalization; single printed values go to the long file only)
            if m["material_id"] == "MH17-AS4-3501-6-BLEED" and (prop == "density" or (prop == "CPT" and
                                                                                     stat == "nominal")):
                use = "base:7"  # same system as base row 7; the bleed data set prints a single density
            out.append(row(material_id=m["material_id"], property=prop, source_key="MILHDBK17_2F", kind="text",
                           page=m["page_T1"], table_index="header", row_regex=rx, pick="first", unit_raw=unit,
                           condition_original="laminate", statistic=stat, norm_basis="none",
                           property_definition=d, use=use, notes=f"MIL-HDBK-17-2F section {m['section']}"))
    return out


# ---- NCAMP reports: CPT of the base rows -------------------------------------------------------------------------
SAR_CPT = [  # base id, source, summary page
    (11, "NCAMP_2009_028", 37), (14, "NCAMP_2013_001", 35), (20, "NCAMP_2014_006", 35), (23, "NCAMP_2023_002", 34),
    (24, "NCAMP_2025_010", 38), (25, "NCAMP_2019_011", 33), (26, "NCAMP_2015_019", 31), (27, "NCAMP_2015_021", 31),
    # restored by user decision 16 (2026-12-10): these reports carry the 'intended for general distribution to the
    # public' sentence, which the new source rule accepts (config/removed_sources.csv, status restored)
    (12, "NCAMP_2010_008", 37), (13, "NCAMP_2008_004", 35), (18, "NCAMP_2009_008", 35), (19, "NCAMP_2010_074", 35),
    (21, "NCAMP_2010_037", 36), (22, "NCAMP_2010_068", 36),
]


def base_rows():
    out = []
    for bid, src, page in SAR_CPT:
        kind, rx = "text", r"normalizing\s*t\s*ply:\s*(0\.\d+)\s*in"
        if src == "NCAMP_2025_010":  # letter-spaced text in pdfplumber; the label reads 'Normalizing CPT'
            kind, rx = "textns", r"NormalizingCPT:(0\.\d+)in"
        out.append(row(material_id=f"BASE-{bid}", property="CPT", source_key=src, kind=kind, page=page,
                       table_index="lamina summary table", row_regex=rx, pick="first", unit_raw="in",
                       condition_original="laminate", statistic="nominal", norm_basis="none",
                       property_definition="normalizing cured ply thickness of the lamina summary table ('as measured "
                       "followed by normalized values in parentheses')", use=f"base:{bid}"))
    # BASE-17: its report NCP-RP-2008-006 has no distribution sentence (stays removed) and its MPDR CAM-RP-2008-007
    # neither (rejected); NMS 451/6 carries the 'general distribution' sentence and is restored (user decision 16)
    out.append(row(material_id="BASE-17", property="CPT", source_key="NMS_451_6", kind="text", page=5,
                   table_index="section text (normalization)",
                   row_regex=r"cured ply thickness \(CPT\) value of (0\.\d+) inch", pick="first", unit_raw="in",
                   condition_original="laminate", statistic="nominal", norm_basis="none",
                   property_definition="nominal CPT used to normalize the properties (material specification)",
                   use="base:17", notes="report NCP-RP-2008-006 of base row 17 carries no distribution sentence; "
                                        "the CPT is taken from the public material specification of the same system"))
    return out


# ---- NCAMP Material Property Data Reports (hand-downloaded, user decision 16) ---------------------------------------
# One lamina summary table per report ('LAMINA MECHANICAL PROPERTY SUMMARY', Table 2-1), read at the RTD / RTA mean.
# Extractor A: docling table (row_regex on the label cells, col_regex/col_occ on the header rows: occurrence 1 is the
# Normalized column, 2 the Measured one). Extractor B: word positions (tools/data_v2/ncamp_grid.py; row_tokens: label
# tokens such as F1tu = F, subscript 1, superscript tu; '!' excludes, '@n' takes the n-th match from the top).
# Base rows: the measured values are compared with the v4 values (use comparison:<id>, check 6; v4 unchanged); the
# v4 NCAMP rows are RTD means as measured. New materials: measured values in the wide file, as the v4 NCAMP rows;
# the normalized E1, Xt, Xc go to the long file only. CPT: the normalization CPT printed above the table. Density and
# Vf: 'Comp. density' and 'Fiber volume' printed in the header of the longitudinal tension (LT) test summary.
MPDR_DEF = {
    "E1": "E1t, longitudinal tension (LT)",
    "E2": "E2t, transverse tension (TT)",
    "nu12": "nu12t, longitudinal tension (LT)",
    "Xt": "F1tu, longitudinal tension (LT)",
    "Xc": "F1cu derived from the cross-ply UNC0 laminate (back-out factor)",
    "Yt": "F2tu, transverse tension (TT)",
    "Yc": "F2cu, transverse compression (TC)",
    "S": "F12 @ 5% strain, in-plane shear (IPS, +-45 tension, {ips})",
    "G12": "G12s, in-plane shear (IPS, +-45 tension, {ips})",
}
MPDR_ROWS = {  # property: (docling row regex, word-position row tokens)
    "E1": (r"^E1 ?t\b", "E1t"), "E2": (r"^E2 ?t\b", "E2t"), "nu12": (r"^ν ?1 ?2 ?t\b|^ν νν12 t", r"\D*(?:12|)t"),
    "Xt": (r"^F1 ?tu", "F1tu"), "Xc": (r"^F1 ?cu", "F1cu"), "Yt": (r"^F2 ?tu", "F2tu"), "Yc": (r"^F2 ?cu", "F2cu"),
    "S": (r"F12 ?s ?5% ?strain", "F12s5%strain"), "G12": (r"G12 ?s\b", "G12s"),
}
NU12 = r"\D*(?:12|)?"  # 'ν12' printed without 't'; some reports map '12' and a space to private glyphs
MPDR = [  # source key, material id, summary page, LT test page, docling table, RT column, IPS test page and its
    # 'Test method' text, overrides {prop: (A regex, B tokens, definition) or None to skip}
    ("NCAMP_CAM_2009_015", "BASE-11", 28, 30, 0, "RTD", (34, "ASTM D3518-94"), {
        "Xt": (r"^from UNT0", r"F1tu&UNT0\*?", "F1tu back-out from the UNT0 laminate (v4 Xt_method)"),
        "E2": (r"^E2 ?t\b", "E2t&!UNT0", None)}),  # the 'UNT0 Strength' lines below E2t are other rows
    ("NCAMP_CAM_2010_002", "BASE-12", 30, 32, 0, "RTD", (38, "ASTM D3518-94"), {
        "Xt": (r"^F1 ?tu", r"F1tu&UNT0\*?", "F1tu back-out from the UNT0 laminate (v4 Xt_method)")}),
    ("NCAMP_CAM_2013_002", "BASE-14", 22, 24, 0, "RTD", (28, "ASTM D 3518-07"), {
        "nu12": (r"^ν ?12$", NU12,"nu12, row after E1t (label 'ν12', tension group)")}),
    ("NCAMP_CAM_2009_010", "BASE-18", 24, 26, 0, "RTD", (30, "ASTM D3518-94"), {
        "Xt": (r"^F1 ?tu", "F1tu", "F1tu back-out from the UNT0 laminate (row label 'from UNT0')"),
        "E1": (r"^E1 ?t.*from LT", "E1t&LT", None),
        # no nu12 tension row in Table 2-1 (only nu12c); the LT page p.26 prints 'n21t' 0.318: not relabelled
        "nu12": None}),
    ("NCAMP_CAM_2010_041", "BASE-19", 31, 33, 0, "RTD", (37, "ASTM D3518-94"), {
        "Xt": (r"^from UNT0", r"Eq&\(e\)@1", "F1tu back-out from UNT0, equation 2.4.2.1 (e) of MIL-HDBK-17-1F "
               "(row '(e)'; v4 Xt_method)"),
        "Xc": (r"^F1 ?cu", r"Eq&\(e\)@2", "F1cu back-out from UNC0, equation 2.4.2.1 (e) of MIL-HDBK-17-1F (row '(e)')")}),
    ("NCAMP_CAM_2014_017", "BASE-20", 24, 26, 0, "RTD", (30, "ASTM D 3518-07"), {
        "nu12": (r"^ν ?12$", NU12,"nu12, row after E1t (label 'ν12', tension group)")}),
    ("NCAMP_CAM_2010_048", "BASE-21", 24, 26, 0, "RTD", (30, "ASTM D3518-94"), {
        "Xt": (r"^from UNT0", r"F1tu&UNT0\*?", "F1tu back-out from the UNT0 laminate (v4 Xt_method)"),
        "nu12": (r"^ν ?12", NU12, "nu12, row after E1t (label 'ν12', tension group)"),
        "S": None}),  # RTD F12 at 5 % strain printed '---' in the MPDR; base row 21 takes S from NCP-RP-2010-037
    ("NCAMP_CAM_2010_079", "BASE-22", 23, 26, 0, "RTD", (30, "ASTM D3518-94"), {
        "Xt": (r"^from UNT0", r"F1tu&UNT0\*?", "F1tu back-out from the UNT0 laminate (v4 Xt_method)"),
        "S": None}),  # base row 22 has no S (RTD 'NA'/'---' in the reports)
    ("NCAMP_CAM_2023_002", "BASE-23", 33, 37, 0, "RTA", (41, "ASTM D3518-18"), {
        "S": (r"^\(IPS\) F12 ?s ?5%", r"F12s5%strain&\(IPS\)", None),
        "G12": (r"^\(IPS\) G12", r"G12s&\(IPS\)", None)}),
    ("NCAMP_CAM_2025_021", "BASE-24", 32, 39, 0, "RTD", (43, "ASTM D3518-18"), {}),
    ("NCAMP_CAM_2019_036", "BASE-25", 27, 29, 0, "RTA", (34, "ASTM D3518-18"), {
        "G12": (r"G12 ?s\b", "G12s&!0FLEX", None)}),  # the 0FLEX lines below G12s are other rows
    ("NCAMP_CAM_2015_038", "BASE-26", 19, 20, 0, "RTD", (24, "ASTM D 3518-07"), {}),
    ("NCAMP_CAM_2022_001", "NCAMP-IMS65-EP2190", 33, 39, 0, "RTA", (45, "ASTM D3518-18"), {
        "Xc": (r"^F1 ?cu", "F1cu", "F1cu, longitudinal compression (row 'F1cu', no back-out mark on the page)")}),
    ("NCAMP_CAM_2021_025", "NCAMP-AS4-LMPAEK", 27, 29, 1, "RTA", (33, "ASTM D3518-18"), {
        "E2": (r"^E2 ?c\b", "E2c", "E2c, transverse compression (TC); the report has no transverse tension test"),
        "Yt": None,
        "S": (r"^F12 ?5% ?strain", "F125%strain", None),  # the 'F12s5%strain 2' row is ASTM D7078 V-notched rail
        "G12": (r"^G12 ?s", "G12s@1", None)}),
    ("NCAMP_CAM_2025_009", "NCAMP-AS7-LMPAEK", 26, 28, 0, "RTA", (33, "ASTM D3518-18"), {}),
    ("NCAMP_CAM_2025_016", "NCAMP-T700GC-TC1225-SLIT", 29, 33, 0, "RTA", (37, "ASTM D3518-18"), {}),
]
# density, Vf and CPT are read as 'textns' (white space removed): docling writes the LT header block as a table
# ('|Fibervolume:|59.31%vol|'), and on letter-spaced pages pdfplumber loses the first letter of a line ('ibervolume:')


def mpdr_rows():
    out = []
    for src, mid, sp, ltp, dt, rt, (ips_p, ips_m), over in MPDR:
        base = mid.startswith("BASE-")
        bid = mid.split("-")[1] if base else ""
        for prop, (ra, rb) in MPDR_ROWS.items():
            o = over.get(prop, ())
            if o is None:
                continue
            ra, rb, d = (o[0], o[1], o[2]) if o else (ra, rb, None)
            d = d or MPDR_DEF[prop]
            d = d.format(ips=f"{ips_m}, IPS test summary p.{ips_p}")
            picks = ["meas"] if base or prop not in ("E1", "Xt", "Xc") else ["meas", "norm"]
            for pick in picks:
                use = (f"comparison:{bid}" if base else ("wide" if pick == "meas" else "long_only"))
                unit = "Msi" if prop in ("E1", "E2", "G12") else ("-" if prop == "nu12" else "ksi")
                out.append(row(material_id=mid, property=prop, source_key=src, kind="grid", page=sp, table_index=dt,
                               row_regex=ra, row_tokens=rb, col_regex=f"^{rt}", col_occ=2 if pick == "meas" else 1,
                               pick=pick, unit_raw=unit,
                               condition_original=f"{rt} mean, {'Measured' if pick == 'meas' else 'Normalized'} column "
                                                  "of the lamina summary table",
                               statistic="mean",
                               norm_basis="as measured" if pick == "meas" else "normalized to the CPT of the table "
                                                                               "header ('Normalized by CPT=')",
                               property_definition=d, use=use,
                               notes="MPDR lamina summary table (Table 2-1)"))
        cpt_use = "long_only" if base else "wide"
        out.append(row(material_id=mid, property="CPT", source_key=src, kind="textns", page=sp,
                       table_index="lamina summary table header", row_regex=r"NormalizedbyCPT=?(0?\.\d+)in",
                       pick="first", unit_raw="in", condition_original="laminate", statistic="nominal",
                       norm_basis="none", use=cpt_use,
                       property_definition="normalization CPT of the lamina summary table ('Normalized by CPT=')",
                       notes="cross-check of the CPT of the statistical analysis report" if base else ""))
        for prop, rx, unit, d in (
                ("density", r"Comp\.?\|?densi?t?y?:?\|?(\d\.\d+)", "g/cc",
                 "composite density of the longitudinal tension (LT) specimens ('Comp. density', LT test summary)"),
                ("Vf", r"ibervolume:?\|?(\d+\.\d+)", "%",
                 "fibre volume of the longitudinal tension (LT) specimens ('Fiber volume', LT test summary)")):
            out.append(row(material_id=mid, property=prop, source_key=src, kind="textns", page=ltp,
                           table_index="LT test summary header", row_regex=rx, pick="first", unit_raw=unit,
                           condition_original="LT test group, as measured", statistic="mean", norm_basis="none",
                           property_definition=d, use=f"base:{bid}" if base else "wide"))
    return out


if __name__ == "__main__":
    rows = toray_rows() + hexcel_rows() + milhdbk_rows() + base_rows() + mpdr_rows()
    with open(os.path.join(HERE, "spec.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "spec rows")
