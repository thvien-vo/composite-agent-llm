"""
unit_reader.py - reads a quantity written with its unit ("150 µm", "0.04 MN/m", "14.5 ksi") and gives it in the units
of the project (SI: m, N/m, N·m/m, Pa).

Why: the JSON schema sent to the LLM asks for {"value": number, "unit": one of a list}, but some providers do not
enforce it (gpt-oss-120b through Hugging Face answers "ply_thickness": "150 µm"). The values of the answer are read
here, in Python, whatever the model is. Pure Python, no extra package.

Never guesses: a number without a unit, an unknown unit, a unit of another kind (MPa for a length), two different
units, a range, or a number that can be read in two ways ("1,500") is not read; the caller refuses or ignores it.
The case of SI prefixes matters: "MN/m" is mega, "mN/m" and "mPa" (milli) are not accepted.
"""
import math
import re
import unicodedata
from collections import namedtuple

_LBF = 4.4482216152605       # N   (1 lbf)
_IN = 0.0254                 # m   (1 in = 25.4 mm, so 1 mil = 0.001 in = 0.0254 mm)
_FT = 0.3048                 # m
_PSI = 6894.757293168        # Pa  (1 psi; 1 ksi = 6.894757 MPa, 1 Msi = 6.894757 GPa)

# ---- factor to SI of every accepted unit, per kind of quantity ----
LENGTH = {"m": 1.0, "mm": 1e-3, "um": 1e-6, "in": _IN, "cm": 1e-2, "mil": 1e-3 * _IN, "ft": _FT}
FORCE = {"N/m": 1.0, "kN/m": 1e3, "N/mm": 1e3, "lbf/in": _LBF / _IN, "MN/m": 1e6, "kN/mm": 1e6, "N/cm": 1e2,
         "kN/cm": 1e5, "lbf/ft": _LBF / _FT, "kip/in": 1e3 * _LBF / _IN}
MOMENT = {"N*m/m": 1.0, "N": 1.0, "N*mm/mm": 1.0, "N*mm/m": 1e-3, "kN*m/m": 1e3, "lbf*in/in": _LBF, "MN*m/m": 1e6,
          "kN*mm/mm": 1e3, "lbf*ft/ft": _LBF}
STRESS = {"Pa": 1.0, "kPa": 1e3, "MPa": 1e6, "GPa": 1e9, "N/m2": 1.0, "kN/m2": 1e3, "MN/m2": 1e6, "N/mm2": 1e6,
          "kN/mm2": 1e9, "psi": _PSI, "ksi": 1e3 * _PSI, "Msi": 1e6 * _PSI, "bar": 1e5}   # stress, modulus, pressure
TABLES = {"length": LENGTH, "force": FORCE, "moment": MOMENT, "stress": STRESS}
NAMES = {"length": "length", "force": "force per length", "moment": "moment per length", "stress": "stress"}
EXAMPLES = {"length": "'0.15 mm' or '150 um'", "force": "'20 kN/m' or '20 N/mm'", "moment": "'5 N*m/m'",
            "stress": "'100 MPa' or '14.5 ksi'"}

# ---- other spellings, after _clean() (µ and μ are already "u", "²" is "2", "·" is "*", "per" is "/") ----
# exact spelling (the case of the letters counts)
_EXACT = {
    "length": {"MM": "mm", "''": "in", '"': "in"},
    "force": {"MN/M": "MN/m"},
    "moment": {"Nm/m": "N*m/m", "kNm/m": "kN*m/m", "MNm/m": "MN*m/m", "Nmm/mm": "N*mm/mm", "Nmm/m": "N*mm/m",
               "N*m/M": "N*m/m"},
    "stress": {"Mpa": "MPa", "MPA": "MPa"},
}
# any case ("KN/m", "PSI", "Inches"): only spellings that cannot be confused with a milli / mega prefix
_ANY_CASE = {
    "length": {"meter": "m", "metre": "m", "meters": "m", "metres": "m", "mét": "m", "millimeter": "mm",
               "millimetre": "mm", "millimeters": "mm", "millimetres": "mm", "milimet": "mm", "milimét": "mm",
               "micron": "um", "microns": "um", "micrometer": "um", "micrometre": "um", "micrometers": "um",
               "micrometres": "um", "micromet": "um", "micromét": "um", "um": "um", "cm": "cm",
               "centimeter": "cm", "centimetre": "cm", "centimeters": "cm", "centimetres": "cm", "in": "in",
               "inch": "in", "inches": "in", "mil": "mil", "mils": "mil", "ft": "ft", "foot": "ft", "feet": "ft"},
    "force": {"n/m": "N/m", "kn/m": "kN/m", "n/mm": "N/mm", "kn/mm": "kN/mm", "n/cm": "N/cm", "kn/cm": "kN/cm",
              "lbf/in": "lbf/in", "lb/in": "lbf/in", "lbs/in": "lbf/in", "lbf/inch": "lbf/in", "lb/inch": "lbf/in",
              "lbf/ft": "lbf/ft", "lb/ft": "lbf/ft", "kip/in": "kip/in", "kips/in": "kip/in",
              "newton/meter": "N/m", "newton/metre": "N/m", "newtons/meter": "N/m", "newtons/metre": "N/m",
              "kilonewton/meter": "kN/m", "kilonewton/metre": "kN/m", "kilonewtons/meter": "kN/m",
              "kilonewtons/metre": "kN/m", "meganewton/meter": "MN/m", "meganewton/metre": "MN/m",
              "meganewtons/meter": "MN/m", "meganewtons/metre": "MN/m", "n/millimeter": "N/mm",
              "n/millimetre": "N/mm", "n/meter": "N/m", "n/metre": "N/m", "kn/meter": "kN/m", "kn/metre": "kN/m"},
    "moment": {"n*m/m": "N*m/m", "kn*m/m": "kN*m/m", "n*mm/mm": "N*mm/mm", "n*mm/m": "N*mm/m",
               "kn*mm/mm": "kN*mm/mm", "lbf*in/in": "lbf*in/in", "lb*in/in": "lbf*in/in", "in*lbf/in": "lbf*in/in",
               "in*lb/in": "lbf*in/in", "lbf*ft/ft": "lbf*ft/ft", "lb*ft/ft": "lbf*ft/ft", "ft*lbf/ft": "lbf*ft/ft"},
    "stress": {"pa": "Pa", "kpa": "kPa", "gpa": "GPa", "n/mm2": "N/mm2", "n/m2": "N/m2", "kn/m2": "kN/m2",
               "kn/mm2": "kN/mm2", "psi": "psi", "ksi": "ksi", "msi": "Msi", "bar": "bar", "lbf/in2": "psi",
               "lb/in2": "psi", "megapascal": "MPa", "megapascals": "MPa", "gigapascal": "GPa",
               "gigapascals": "GPa", "kilopascal": "kPa", "kilopascals": "kPa", "pascal": "Pa", "pascals": "Pa"},
}

_SUPERSCRIPT = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺", "0123456789-+")
_NUMBER = r"[-+]?(?:\d+(?:[.,]\d+)?|[.,]\d+)(?:[eE][-+]?\d+|\s*[x*]\s*10\s*\^\s*[-+]?\d+)?"


def _clean(s):
    """One spelling for the signs: µ/μ -> u, ² -> 2, · ⋅ × -> *, − -> -, " per " -> "/"."""
    s = re.sub(r"10([⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺]+)", lambda m: "10^" + m.group(1).translate(_SUPERSCRIPT), str(s))
    s = unicodedata.normalize("NFC", unicodedata.normalize("NFKC", s))      # U+00B5 -> U+03BC, superscripts -> digits
    for old, new in (("μ", "u"), ("−", "-"), ("‑", "-"), ("–", "-"), ("·", "*"), ("⋅", "*"), ("∙", "*"), ("×", "x"),
                     ("′′", "''"), ("”", '"'), ("**", "^")):
        s = s.replace(old, new)
    return s.strip()


def canonical_unit(unit, kind):
    """The name used in the tables above for a unit written in any accepted way, or None ("kN / m" -> "kN/m",
    "µm" -> "um", "N.m/m" -> "N*m/m", "kN m^-1" -> "kN/m", "MPa" for kind "length" -> None)."""
    u = _clean(unit)
    u = re.sub(r"\s+per\s+", "/", u, flags=re.IGNORECASE)
    u = re.sub(r"[()]", "", u).rstrip(".")
    u = re.sub(r"\s*([/*])\s*", r"\1", u)
    u = re.sub(r"[\s*]*(?<=[\sA-Za-z*])(mm|cm|m|in|ft)\^?-([12])$",        # "kN m^-1" -> "kN/m", "N mm-2" -> "N/mm2"
               lambda m: "/" + m.group(1) + ("2" if m.group(2) == "2" else ""), u)
    u = re.sub(r"\^(?=2$)", "", u)                                         # "N/mm^2" -> "N/mm2"
    u = re.sub(r"(?<=[A-Za-z])[.\-\s](?=[A-Za-z])", "*", u)                # "N.m/m", "N m/m", "lbf-in/in"
    if u in TABLES[kind]:
        return u
    return _EXACT[kind].get(u) or _ANY_CASE[kind].get(u.lower())


def _number(s):
    """Text of a number -> float, or None when it is not one number or can be read in two ways ("1,500")."""
    s = re.sub(r"\s*[x*]\s*10\s*\^\s*", "e", s.strip())
    if re.fullmatch(r"[-+]?[1-9]\d{0,2},\d{3}", s):      # 1.5 (decimal comma) or 1500 (thousands)?
        return None
    try:
        v = float(s.replace(",", "."))
    except ValueError:
        return None
    return v if math.isfinite(v) else None


# value, unit (name of the tables), si (value in SI); problem: "" = read, "blank" = nothing (or 0) was given,
# "no unit" = a number alone (value is set), else why it cannot be read
Quantity = namedtuple("Quantity", "value unit si problem")
_BLANK = Quantity(0.0, None, 0.0, "blank")


def _bad(why):
    return Quantity(None, None, None, why)


def _other_kind(unit, kind):
    return next((k for k in TABLES if k != kind and canonical_unit(unit, k)), None)


def _read_text(s, kind):
    c = _clean(s)
    if not re.search(r"\d", c):
        return _BLANK                                    # "", "none", "not given"
    m = re.fullmatch(r"(" + _NUMBER + r")\s*(.*)", c, flags=re.DOTALL)
    if not m:
        return _bad("it is not one number followed by a unit")
    v = _number(m.group(1))
    if v is None:
        return _bad(f"the number '{m.group(1)}' is not clear")
    unit = m.group(2).strip()
    if v == 0:
        return _BLANK
    if not unit:
        return Quantity(v, None, None, "no unit")
    return _with_unit(v, unit, kind)


def _with_unit(v, unit, kind):
    name = canonical_unit(unit, kind)
    if name is None:
        other = _other_kind(unit, kind)
        return _bad(f"'{unit}' is a unit of {NAMES[other]}, not of {NAMES[kind]}" if other else
                    f"'{unit}' is not a known unit of {NAMES[kind]}")
    return Quantity(v, name, float(v) * TABLES[kind][name], "")


def read(v, kind):
    """One value of the LLM answer -> Quantity. v: a string "150 µm", a number, or {"value": .., "unit": ..} where the
    value may itself be a string. kind: "length", "force" (per length), "moment" (per length) or "stress"."""
    if v is None:
        return _BLANK
    if isinstance(v, bool):
        return _bad("it is not a number")
    if isinstance(v, (int, float)):
        if not math.isfinite(v):
            return _bad("it is not a finite number")
        return Quantity(v, None, None, "no unit") if v else _BLANK
    if isinstance(v, str):
        return _read_text(v, kind)
    if isinstance(v, dict):
        q, unit = read(v.get("value"), kind), v.get("unit")
        unit = unit.strip() if isinstance(unit, str) else ""
        if q.problem == "no unit" and unit:
            return _with_unit(q.value, unit, kind)
        if q.problem == "" and unit and canonical_unit(unit, kind) != q.unit:
            return _bad(f"two different units ('{v.get('value')}' and '{unit}')")
        return q
    return _bad("it is not a number with a unit")


def numbers_in(v):
    """The numbers written in a value that could not be read (positive floats), to look them up in the request."""
    s = " ".join(str(x) for x in v.values()) if isinstance(v, dict) else str(v)
    return {abs(float(x.replace(",", "."))) for x in re.findall(r"\d+(?:[.,]\d+)?", _clean(s))}


def show(v):
    """A value of the LLM answer as text for a message: {"value": 5, "unit": "foo"} -> "5 foo"."""
    if isinstance(v, dict):
        return " ".join(str(v[k]) for k in ("value", "unit") if v.get(k) not in (None, ""))
    return str(v)
