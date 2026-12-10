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
        "statistic", "norm_basis", "property_definition", "use", "notes"]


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
                use = "base:23" if prop in ("density",) else "comparison:23"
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
        phys = {"density": (r"^Nominal Laminate Density", "g/cm^3", f"base:{base}",
                            "nominal laminate density (8552/35%/134 product)", "paren", "lb/in^3"),
                "CPT": (r"^Nominal Cured Ply Thickness", "mm", f"comparison:{base}",
                        "nominal CPT of the 134 g/m2 product (not the 190 g/m2 NCAMP product)", "paren", "in"),
                "Vf": (r"^Nominal Fibre Volume", "%", f"comparison:{base}", "nominal fibre volume", "", "")}
        for prop, (rx, unit, use, d, apick, aunit) in phys.items():
            out.append(row(material_id=mid, property=prop, source_key="HEXCEL_8552_EU", kind="table", page=2,
                           table_index=0, table_index_b=0, row_regex=rx, col_regex=col, col_occ=1, pick="first",
                           unit_raw=unit, alt_pick=apick, alt_unit=aunit, condition_original="laminate",
                           statistic="nominal", norm_basis="none", property_definition=d, use=use))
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
]
# Base rows 12, 13, 18, 19, 21 and 22 took their CPT from reports without a Distribution Statement A label; those
# reports left the source list (user decision 11, 2026-12-10; config/removed_sources.csv), so these rows have no CPT.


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
    out.append(row(material_id="BASE-17", property="CPT", source_key="NMS_451_6", kind="text", page=5,
                   table_index="section text (normalization)",
                   row_regex=r"cured ply thickness \(CPT\) value of (0\.\d+) inch", pick="first", unit_raw="in",
                   condition_original="laminate", statistic="nominal", norm_basis="none",
                   property_definition="nominal CPT used to normalize the properties (material specification)",
                   use="base:17", notes="report NCP-RP-2008-006 of base row 17 carries no distribution statement; "
                                        "the CPT is taken from the public material specification of the same system"))
    return out


if __name__ == "__main__":
    rows = toray_rows() + hexcel_rows() + milhdbk_rows() + base_rows()
    with open(os.path.join(HERE, "spec.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "spec rows")
