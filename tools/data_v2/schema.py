"""schema.py - column definitions, unit conversion and pandera schemas of the v2 lamina data.

Long file (data/materials_v2_long.csv): one row per value, with its source (document, page, table), the two
extractor readings and the page-image check. Wide file (data/materials_v2.csv): one row per material, built from the
long file (new materials) and from python/composite_lamina_dataset_v4.csv (the 25 base materials, values unchanged).

Units: GPa for moduli, MPa for strengths, g/cm^3 for density, mm for cured ply thickness. Conversions use pint with
1 ksi = 6.894757 MPa and 1 Msi = 6.894757 GPa.
"""
import pandas as pd
import pandera.pandas as pa
import pint

UREG = pint.UnitRegistry()
UREG.define("ksi = 1000 * psi")
UREG.define("Msi = 1000000 * psi")

TARGET_UNIT = {  # property -> unit stored in the data
    "E1": "GPa", "E2": "GPa", "G12": "GPa", "nu12": "-", "nu21": "-",
    "Xt": "MPa", "Xc": "MPa", "Yt": "MPa", "Yc": "MPa", "S": "MPa",
    "density": "g/cm^3", "CPT": "mm", "Vf": "-",
}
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
    "record_id", "material_id", "fibre", "fibre_class", "matrix", "matrix_family", "product_form",
    "property", "value", "unit", "value_raw", "unit_raw", "property_definition",
    "condition_original", "condition_mapped", "statistic", "n_specimens", "n_batches",
    "norm_basis", "vf_nominal", "vf_measured", "cpt_nominal", "cpt_measured",
    "derived", "derivation_formula", "uncertainty_pct",
    "source_type", "source_title", "source_id_revision", "url_or_doi", "page", "table", "source_sha256",
    "distribution_statement", "dist_statement_A", "quality_flag",
    "extractor_a", "extractor_b", "value_extractor_a", "value_extractor_b", "extractors_agree",
    "verified_by_image", "use", "notes",
]

PROPERTIES = list(TARGET_UNIT)
QUALITY = ["primary_report", "typical_datasheet", "literature"]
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
        "property": pa.Column(str, pa.Check.isin(PROPERTIES)),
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
        "quality_flag": pa.Column(str, pa.Check.isin(QUALITY)),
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
    ],
    strict=False,
    coerce=True,
)
