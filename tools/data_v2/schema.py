"""schema.py - column definitions, unit conversion and pandera schemas of the v2 lamina data.

Long file (data/materials_v2_long.csv): one row per value, with its source (document, page, table), the two
extractor readings and the page-image check. Wide file (data/materials_v2.csv): one row per material, built from the
long file (new materials) and from python/composite_lamina_dataset_v4.csv (the 25 base materials, values unchanged).

Units: GPa for moduli, MPa for strengths, g/cm^3 for density, mm for cured ply thickness. Conversions use pint with
1 ksi = 6.894757 MPa and 1 Msi = 6.894757 GPa.

In-plane shear strength is stored as separate properties, one per definition, never merged (user decision 6,
2026-12-10): S_5pct (stress at 5 % shear strain), S_pm45_max (maximum stress of the +-45 tension test), S_vnotch_max
(maximum stress of the V-notched beam test, ASTM D5379) and S_unknown (the source does not state the definition).

usable_for_training (user decisions 2, 4 and 5, 2026-12-10) is false for typical data-sheet values, for values flagged
suspect_normalisation and for MIL-HDBK-17 values of data class Screening; such values are kept for lookup only.

Second set of decisions of 2026-12-10, numbered 10-12 after the first nine:
  10. every shear strength carries test_method (pm45: +-45 tension, ASTM D3518 / SRM 7-88; vnotch: V-notched beam,
      ASTM D5379; unknown: not stated or not readable); the property names stay. S_5pct trains on pm45 only, so an
      S_5pct value of another test method is usable_for_training false.
  11. the six NCAMP statistical analysis reports without a Distribution Statement A label are out of the source list
      (tools/data_v2/config/removed_sources.csv).
  12. every value carries cure_process (autoclave / OOA / unknown) of its material (config/cure_process.csv);
      OOA and autoclave data stay in the same files.

User decision 17 (2026-12-10): the transverse modulus of AS4/LMPAEK (CAM-RP-2021-025) is a compression modulus (the
report has no transverse tension test); it is stored as property E2c (config/decisions.csv, action rename), which is
not a model target and so never usable_for_training. E2 (tension) and Yt of that material stay empty.
"""
import re

import pandas as pd
import pandera.pandas as pa
import pint

UREG = pint.UnitRegistry()
UREG.define("ksi = 1000 * psi")
UREG.define("Msi = 1000000 * psi")

SHEAR_PROPERTIES = ["S_5pct", "S_pm45_max", "S_vnotch_max", "S_unknown"]
TARGET_UNIT = {  # property -> unit stored in the data
    "E1": "GPa", "E2": "GPa", "E2c": "GPa", "G12": "GPa", "nu12": "-", "nu21": "-",
    "Xt": "MPa", "Xc": "MPa", "Yt": "MPa", "Yc": "MPa", **{p: "MPa" for p in SHEAR_PROPERTIES},
    "density": "g/cm^3", "CPT": "mm", "Vf": "-",
}
# The extraction spec names every shear strength "S"; its property_definition (quoted from the source page) decides
# the stored property. Checked in order; a definition that matches none of them stops the build.
SHEAR_BY_DEFINITION = [
    (r"5\s*% strain", "S_5pct"),                                  # 'F12 @ 5% strain, ASTM D5379 (V-notch)'
    (r"^Fsu12 ultimate, in-plane shear \(\+-45 tension", "S_pm45_max"),  # MIL-HDBK-17: D3518-76/-82, SRM 7-88
    (r"ultimate, ASTM D5379", "S_vnotch_max"),                    # 'F12 @ ultimate, ASTM D5379 (V-notch)'
    (r"not stated", "S_unknown"),                                 # data sheets that do not state offset/ultimate
]


def shear_property(definition):
    """Stored property name of a shear strength from its source definition."""
    for rx, name in SHEAR_BY_DEFINITION:
        if re.search(rx, definition):
            return name
    raise ValueError(f"shear strength definition not classified: {definition!r}")


# Test method of a shear strength (user decision 10), from the same quoted definition. Checked in order.
SHEAR_TEST_METHODS = ["pm45", "vnotch", "unknown"]
TEST_METHOD_BY_DEFINITION = [
    # Toray 3900 p.2 prints 'ASTM D5329' (not an in-plane shear standard) on the strength row: not guessed
    (r"printed 'ASTM D5329'", "unknown"),
    (r"D ?5379|V-notch", "vnotch"),                               # Toray data sheets
    (r"\+-45 tension|D ?3518|SRM 7-88", "pm45"),                  # MIL-HDBK-17 tables, HexPly F655 'Shear (+-45)'
    (r"definition not stated", "unknown"),                        # HexPly 8552 p.2 'In-plane Shear'
]


def shear_test_method(definition):
    """pm45 / vnotch / unknown for a shear strength, from its source definition."""
    for rx, method in TEST_METHOD_BY_DEFINITION:
        if re.search(rx, definition):
            return method
    raise ValueError(f"shear test method not classified: {definition!r}")


CURE_PROCESSES = ["autoclave", "OOA", "unknown"]

PINT_NAME = {"GPa": "gigapascal", "MPa": "megapascal", "ksi": "ksi", "Msi": "Msi", "g/cm^3": "g/cm**3",
             "g/cc": "g/cm**3", "mm": "millimeter", "in": "inch", "lb/in^3": "pound/inch**3", "-": None, "%": None}


def convert(value, unit_raw, prop):
    """Convert a raw value to the stored unit of `prop` with pint. Returns (value, unit)."""
    target = TARGET_UNIT[prop]
    if target == "-":
        if unit_raw == "%":
            return value / 100.0, "-"
        if unit_raw in ("-", "", None):
            return value, "-"
        raise ValueError(f"{prop}: cannot convert unit {unit_raw!r} to a ratio")
    q = UREG.Quantity(value, PINT_NAME[unit_raw]).to(PINT_NAME[target])
    return float(q.magnitude), target


# check: the conversion factors fixed by the prompt
assert abs(convert(1.0, "ksi", "Xt")[0] - 6.894757) < 1e-6
assert abs(convert(1.0, "Msi", "E1")[0] - 6.894757) < 1e-6

LONG_COLUMNS = [
    "record_id", "material_id", "fibre", "fibre_class", "matrix", "matrix_family", "product_form", "cure_process",
    "property", "value", "unit", "value_raw", "unit_raw", "property_definition", "test_method",
    "condition_original", "condition_mapped", "statistic", "n_specimens", "n_batches",
    "norm_basis", "vf_nominal", "vf_measured", "cpt_nominal", "cpt_measured",
    "derived", "derivation_formula", "uncertainty_pct",
    "source_type", "source_title", "source_id_revision", "url_or_doi", "page", "table", "source_sha256",
    "distribution_statement", "dist_statement_A", "distribution_basis", "quality_flag", "data_class",
    "usable_for_training",
    "extractor_a", "extractor_b", "value_extractor_a", "value_extractor_b", "extractors_agree",
    "verified_by_image", "use", "notes",
]

PROPERTIES = list(TARGET_UNIT)
QUALITY = ["primary_report", "typical_datasheet", "literature", "suspect_normalisation"]
NOT_FOR_TRAINING_QUALITY = ["typical_datasheet", "suspect_normalisation"]
# properties stored for lookup that no model trains on: E2c, the transverse compression modulus (user decision 17)
NOT_FOR_TRAINING_PROPERTIES = ["E2c"]
# MIL-HDBK-17 data classes as printed on the tables (lower case); not_applicable for other sources and header values
DATA_CLASSES = ["screening", "interim", "b18", "b30", "mean", "not_applicable"]


def usable_for_training(quality_flag, data_class, prop=None, test_method=None):
    """Rule of user decisions 2, 4, 5, 10 and 17 (2026-12-10)."""
    return (quality_flag not in NOT_FOR_TRAINING_QUALITY and data_class != "screening"
            and not (prop == "S_5pct" and test_method != "pm45") and prop not in NOT_FOR_TRAINING_PROPERTIES)


FIBRE_CLASSES = ["carbon", "glass", "aramid", "boron"]


def _nonempty(s):
    return s.astype(str).str.strip().ne("") & s.notna()


LONG_SCHEMA = pa.DataFrameSchema(
    {
        "record_id": pa.Column(str, unique=True),
        "material_id": pa.Column(str, pa.Check(_nonempty)),
        "fibre": pa.Column(str, pa.Check(_nonempty)),
        "fibre_class": pa.Column(str, pa.Check.isin(FIBRE_CLASSES)),
        "matrix": pa.Column(str, pa.Check(_nonempty)),
        "matrix_family": pa.Column(str, pa.Check(_nonempty)),
        "product_form": pa.Column(str, pa.Check.isin(["UD tape"])),
        "cure_process": pa.Column(str, pa.Check.isin(CURE_PROCESSES)),
        "property": pa.Column(str, pa.Check.isin(PROPERTIES)),
        "test_method": pa.Column(str, pa.Check.isin(SHEAR_TEST_METHODS + ["not_applicable"])),
        "value": pa.Column(float, pa.Check.gt(0)),
        "unit": pa.Column(str),
        "condition_original": pa.Column(str, pa.Check(_nonempty)),
        "condition_mapped": pa.Column(str, pa.Check.isin(["RTD", "not_applicable"])),
        "statistic": pa.Column(str, pa.Check.isin(["mean", "typical", "nominal", "derived"])),
        "derived": pa.Column(bool),
        "derivation_formula": pa.Column(str, nullable=True),
        "source_type": pa.Column(str, pa.Check(_nonempty)),
        "source_title": pa.Column(str, pa.Check(_nonempty)),
        "source_id_revision": pa.Column(str, pa.Check(_nonempty)),
        "url_or_doi": pa.Column(str, pa.Check(_nonempty)),
        "page": pa.Column(str, pa.Check(_nonempty)),   # check 1: every value has a page ...
        "table": pa.Column(str, pa.Check(_nonempty)),  # ... and a table
        "source_sha256": pa.Column(str, pa.Check.str_matches(r"^[0-9a-f]{64}$")),
        "distribution_statement": pa.Column(str, pa.Check(_nonempty)),
        "dist_statement_A": pa.Column(bool),
        "distribution_basis": pa.Column(str, pa.Check.str_matches(
            r"^(statement_A|general_public_sentence) \(p\.\d+\)$|^public_datasheet_no_statement$")),
        "quality_flag": pa.Column(str, pa.Check.isin(QUALITY)),
        "data_class": pa.Column(str, pa.Check.isin(DATA_CLASSES)),
        "usable_for_training": pa.Column(bool),
        "extractor_a": pa.Column(str, pa.Check(_nonempty)),
        "extractor_b": pa.Column(str, pa.Check(_nonempty)),
        "extractors_agree": pa.Column(bool),
        "verified_by_image": pa.Column(bool),
        "use": pa.Column(str, pa.Check.str_matches(r"^(wide|long_only|comparison:\d+|base:\d+)$")),
    },
    checks=[
        # unit fixed by the property (check 3)
        pa.Check(lambda d: (d["unit"] == d["property"].map(TARGET_UNIT)).all(), error="unit does not match property"),
        # a derived value must carry its formula
        pa.Check(lambda d: (~d["derived"] | _nonempty(d["derivation_formula"].fillna(""))).all(),
                 error="derived value without derivation_formula"),
        # check 2: a value the two extractors disagree on must have been settled on the page image
        pa.Check(lambda d: (d["derived"] | d["extractors_agree"] | d["verified_by_image"]).all(),
                 error="extractor disagreement not settled by page image"),
        # mean only, never basis values (statistic is constrained above); derived density carries +-3 %
        pa.Check(lambda d: ((d["property"] != "density") | ~d["derived"] |
                            (pd.to_numeric(d["uncertainty_pct"], errors="coerce") == 3)).all(),
                 error="derived density without the 3 % uncertainty"),
        # usable_for_training follows the rule of the user decisions exactly
        pa.Check(lambda d: (d["usable_for_training"] == [usable_for_training(q, c, p, t) for q, c, p, t in
                                                         zip(d["quality_flag"], d["data_class"], d["property"],
                                                             d["test_method"])]).all(),
                 error="usable_for_training does not follow the quality_flag / data_class / test_method rule"),
        # every shear strength has a test method, and only shear strengths have one
        pa.Check(lambda d: (d["property"].isin(SHEAR_PROPERTIES) == d["test_method"].isin(SHEAR_TEST_METHODS)).all(),
                 error="test_method missing on a shear strength or set on another property"),
        # data classes exist only on MIL-HDBK-17 tables
        pa.Check(lambda d: ((d["data_class"] == "not_applicable") | (d["source_type"] == "government_handbook")).all(),
                 error="data_class set on a value that is not from MIL-HDBK-17"),
    ],
    strict=False,
    coerce=True,
)
