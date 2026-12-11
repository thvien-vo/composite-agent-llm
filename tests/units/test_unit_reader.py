"""
test_unit_reader.py - quantities with units in the LLM answers (python/unit_reader.py), no LLM and no MATLAB:
  A  one string -> value in SI, or not read (never guessed): lengths, forces and moments per length, stresses, moduli
  B  the same request answered in the shapes seen with Hugging Face (no JSON schema enforced: "150 µm", a bare number)
     and with Ollama ({"value", "unit"}) -> the same problem, in the Analysis, Design and Plate branches
  C  a value that cannot be read -> refused with a hint (fake LLM), or not used when the text gives it clearly
  D  every unit of the tables is also recognised in the text of a request (the check of the values needs it)
Run: venv\\Scripts\\python.exe tests\\units\\test_unit_reader.py
"""
import contextlib
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "python"))

import design       # noqa: E402
import llm          # noqa: E402
import plate        # noqa: E402
import router       # noqa: E402
import unit_reader  # noqa: E402

RESULTS = []
MU_MICRO, MU_GREEK = "µ", "μ"      # the two characters used for "micro"


def check(ok, what):
    RESULTS.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + what)


def close(a, b):
    return abs(a - b) <= 1e-9 * max(abs(b), 1e-30)


def raised(fn, *a):
    """The message of the exception of fn(*a) ("" when there is none)."""
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            fn(*a)
    except Exception as e:      # noqa: BLE001
        return f"{type(e).__name__}: {e}"
    return ""


# ------------------------------------------------------------------------------------------- A one string
LBF_IN = 4.4482216152605 / 0.0254     # N/m
GOOD = [  # (kind, string, SI value)
    ("length", f"150 {MU_MICRO}m", 150e-6), ("length", f"150 {MU_GREEK}m", 150e-6), ("length", "150 um", 150e-6),
    ("length", "150um", 150e-6), ("length", "150 microns", 150e-6), ("length", "0.15 mm", 0.15e-3),
    ("length", "0,15 mm", 0.15e-3), ("length", "0.006 in", 0.006 * 0.0254), ("length", "0.006 inch", 0.006 * 0.0254),
    ("length", '0.006"', 0.006 * 0.0254), ("length", "6 mil", 6 * 0.0254e-3), ("length", "6 mils", 6 * 0.0254e-3),
    ("length", "1.5e-4 m", 1.5e-4), ("length", "1.5 × 10⁻⁴ m", 1.5e-4), ("length", "0.4 cm", 4e-3),
    ("length", "2 ft", 0.6096), ("length", " 0.125  MM ", 0.125e-3),
    ("force", "40 kN/m", 40e3), ("force", "0.04 MN/m", 40e3), ("force", "40 N/mm", 40e3), ("force", "40000 N/m", 40e3),
    ("force", "-40 kN/m", -40e3), ("force", "−40 kN / m", -40e3), ("force", "40 KN/m", 40e3),
    ("force", "40 kN per metre", 40e3), ("force", "40 kN·m⁻¹", 40e3), ("force", "500 lbf/in", 500 * LBF_IN),
    ("force", "500 lb/in", 500 * LBF_IN),
    ("moment", "5 N·m/m", 5.0), ("moment", "5 N.m/m", 5.0), ("moment", "5 N m/m", 5.0), ("moment", "5 Nm/m", 5.0),
    ("moment", "0.005 kN*m/m", 5.0), ("moment", "5 N", 5.0), ("moment", "5 lbf-in/in", 5 * 4.4482216152605),
    ("stress", "100 MPa", 100e6), ("stress", "100 N/mm²", 100e6), ("stress", "100 N/mm^2", 100e6),
    ("stress", "14.5 ksi", 14.5 * 6.894757293168e6), ("stress", "20 Msi", 20 * 6.894757293168e9),
    ("stress", "50 PSI", 50 * 6894.757293168), ("stress", "5.2 GPa", 5.2e9), ("stress", "5 kN/m²", 5e3),
    ("stress", "0,3 MPa", 0.3e6),
]
BAD = [  # (kind, string, why): not read
    ("length", "150", "no unit"), ("length", "150 foo", "unknown unit"), ("length", "150 MPa", "unit of a stress"),
    ("length", "150 kN/m", "unit of a force"), ("length", "0.1-0.2 mm", "range"), ("length", "0.1–0.2 mm", "range"),
    ("length", "150 ± 5 µm", "tolerance"), ("length", "about 150 µm", "words"), ("length", "1,500 mm", "1.5 or 1500"),
    ("length", "1.5.2 mm", "not a number"), ("length", "8 x 100 mm", "two numbers"), ("length", "0.15 Mm", "megametre"),
    ("length", "nan mm", "no digits"), ("length", "1e999 mm", "infinite"), ("length", "0.15 mm mm", "unit twice"),
    ("force", "40 mN/m", "milli, not mega"), ("force", "40 kN", "not per length"), ("force", "40 kgf/m", "unknown"),
    ("force", "5 N·m/m", "unit of a moment"), ("force", "40 MPa", "unit of a stress"),
    ("moment", "5 N/m", "unit of a force"), ("stress", "100 mPa", "milli, not mega"), ("stress", "100 mm", "length"),
    ("stress", "5 kN/m", "unit of a force"),
]
for kind, s, want in GOOD:
    q = unit_reader.read(s, kind)
    check(q.problem == "" and close(q.si, want), f"A {kind} '{s}' -> {q.si} (expected {want:g})")
for kind, s, why in BAD:
    q = unit_reader.read(s, kind)
    check(q.problem != "" and q.si in (None, 0.0), f"A {kind} '{s}' not read ({why}): {q.problem}")
for v, what in [(None, "None"), ("", "empty"), ("not given", "words"), (0, "0"), ("0 mm", "0 mm"),
                ({"value": 0, "unit": "mm"}, "value 0")]:
    check(unit_reader.read(v, "length").problem == "blank", f"A nothing given: {what}")
for v, want in [({"value": 150, "unit": f"{MU_MICRO}m"}, 150e-6), ({"value": "150", "unit": "um"}, 150e-6),
                ({"value": f"150 {MU_GREEK}m", "unit": "um"}, 150e-6), ({"value": "0.15 mm", "unit": ""}, 0.15e-3)]:
    q = unit_reader.read(v, "length")
    check(q.problem == "" and close(q.si, want), f"A object {v} -> {q.si}")
for v in ({"value": "150 um", "unit": "mm"}, {"value": 150, "unit": "foo"}, True, [150, "um"]):
    check(unit_reader.read(v, "length").problem not in ("", "blank"), f"A {v} not read")
check(close(unit_reader.STRESS["ksi"], 6.894757293168e6) and close(unit_reader.LENGTH["mil"], 0.0254e-3)
      and close(unit_reader.LENGTH["in"], 25.4e-3), "A factors: 1 ksi = 6.894757 MPa, 1 mil = 0.0254 mm, 1 in = 25.4 mm")


# ------------------------------------------------------------------------------------------- B the three branches
def lam(t, loads=(), layup="[0/±45/90]s", **k):
    return dict({"fibre_words": "Carbon/epoxy", "material_name": "", "material": "CFRP", "layup": layup,
                 "ply_thickness": t, "total_thickness": 0, "ply_thickness_list": [], "loads": list(loads)}, **k)


def nx(value, unit=None):
    return [dict({"name": "Nx", "value": value}, **({"unit": unit} if unit else {}))]


H11 = "Carbon/epoxy [0/±45/90]s laminate with 150 µm plies, Nx = 20 kN/m."
for t, how in [("150 µm", "string, U+00B5 (the gpt-oss answer of H11)"), (f"150 {MU_GREEK}m", "string, U+03BC"),
               ("150 um", "string um"), ("0.15 mm", "another unit, same length"), (150, "bare number"),
               ("150", "number as a string"), ({"value": 150, "unit": "um"}, "object (Ollama)"),
               ({"value": 150, "unit": "µm"}, "object with µm"), ({"value": "150 µm", "unit": "um"}, "unit twice")]:
    for text in (H11, H11.replace(MU_MICRO, MU_GREEK)):
        try:
            p, _ = llm.build_problem(lam(t, nx(20, "kN/m")), text)
            got = (len(p.plies), p.plies[0].thickness, p.loads.Nx)
        except ValueError as e:
            got = str(e)
        ok = not isinstance(got, str) and got[0] == 8 and close(got[1], 150e-6) and got[2] == 20e3
        check(ok, f"B analysis H11 ({'µ' if text == H11 else 'μ'}), ply thickness as {how}: {got}")

for text, t, want in [("CFRP [0/90]s, 0.006 in plies, Nx = 1 kN/m", "0.006 in", 0.006 * 0.0254),
                      ("CFRP [0/90]s, 6 mil plies, Nx = 1 kN/m", "6 mil", 6 * 0.0254e-3),
                      ("CFRP [0/90]s, 6-mil plies, Nx = 1 kN/m", {"value": 6, "unit": "mil"}, 6 * 0.0254e-3),
                      ("CFRP [0/90]s, total thickness 0.2 cm, Nx = 1 kN/m", None, 0.5e-3)]:
    raw = lam(t or 0, nx(1, "kN/m"), "[0/90]s")
    if t is None:
        raw["total_thickness"] = "0.2 cm"
    p, _ = llm.build_problem(raw, text)
    check(close(p.plies[0].thickness, want), f"B analysis '{text}' -> {p.plies[0].thickness * 1e3:.6g} mm")

text = "CFRP [0/90]s, 0.125 mm plies, Nx = 0.04 MN/m."
for loads, how in [(nx(0.04, "MN/m"), "object with MN/m"), (nx("0.04 MN/m"), "unit inside the value"),
                   (nx("0.04", "MN/m"), "number as a string"), ({"Nx": "0.04 MN/m"}, "{'Nx': '0.04 MN/m'}"),
                   (["Nx = 0.04 MN/m"], "a string"), (nx(0.04, "kN/m"), "wrong unit (the text wins)"),
                   ([], "no load in the answer (the text gives it)")]:
    p, _ = llm.build_problem(dict(lam("0.125 mm", layup="[0/90]s"), loads=loads), text)
    check(p.loads.Nx == 40e3 and close(p.plies[0].thickness, 0.125e-3), f"B analysis MN/m, load as {how}: "
          f"{p.loads.Nx:g} N/m")
p, _ = llm.build_problem(lam("0.125 mm", [{"name": "Nx", "value": "40 N/mm"}, {"name": "Mx", "value": "5 N·m/m"}],
                             "[0/90]s"), "CFRP [0/90]s, 0.125 mm plies, tension of 40 N/mm along x, Mx = 5 N·m/m.")
check(p.loads.Nx == 40e3 and p.loads.Mx == 5.0, f"B analysis: force in words and moment: {p.loads.model_dump()}")

EMPTY = {"fibre_words": "carbon/epoxy", "material_name": "", "material": "CFRP", "loads": [], "safety_factor": 0,
         "ply_thickness": 0, "plate_a": 0, "plate_b": 0, "ply_count": 0, "ply_count_min": 0, "ply_count_max": 0,
         "objective_words": "lightest", "shear_direction": "", "angles": []}
H12 = "Design the lightest carbon/epoxy laminate for Nx = 0.5 MN/m."
for loads, how in [(nx(0.5, "MN/m"), "MN/m (gpt-oss)"), (nx(0.5, "kN/m"), "kN/m (gemma3, wrong)"),
                   (nx("0.5 MN/m"), "string")]:
    sp = design.build_spec(dict(EMPTY, loads=loads), H12)
    check(sp.loads["Nx"] == 500e3, f"B design H12, load as {how}: {sp.loads['Nx']:g} N/m")
text = "Design the lightest carbon/epoxy laminate for Nx = -40 N/mm, ply thickness 150 µm, plate 12 in x 10 in."
for k in ({"ply_thickness": "150 µm", "plate_a": "12 in", "plate_b": "10 in"},
          {"ply_thickness": {"value": 150, "unit": "um"}, "plate_a": {"value": 12, "unit": "in"},
           "plate_b": {"value": 10, "unit": "in"}}):
    sp = design.build_spec(dict(EMPTY, loads=nx("-40 N/mm"), **k), text)
    check(sp.loads["Nx"] == -40e3 and close(sp.ply_thickness, 150e-6) and close(sp.a, 0.3048) and close(sp.b, 0.254),
          f"B design: {sp.loads['Nx']:g} N/m, {sp.ply_thickness * 1e3:g} mm, {sp.a:g} x {sp.b:g} m")
sp = design.build_spec(dict(EMPTY, loads=nx(40, "kN/m"), ply_thickness="6 mil"),
                       "Design the lightest carbon/epoxy laminate for Nx = 40 kN/m with 6 mil plies.")
check(close(sp.ply_thickness, 6 * 0.0254e-3), f"B design: 6 mil plies -> {sp.ply_thickness * 1e3:g} mm")

PLATE = dict(lam("2 mm", layup="[0/90]s"), plate_a="100 mm", plate_b="100 mm", pressure="100 kPa",
             load_shape="uniform", edges="simply supported", G13=0, G23=0)
PTEXT = "Thick plate: carbon/epoxy [0/90]s, 2 mm plies, 100 mm x 100 mm, uniform pressure {p}"
for p, want in [("0.1 MPa", 1e5), ("14.5 ksi", 14.5 * 6.894757293168e6), ("50 psi", 50 * 6894.757293168),
                ("5 kN/m²", 5e3), ("0.2 N/mm²", 2e5)]:
    text = PTEXT.format(p=p)
    sp = plate.build_spec(dict(PLATE, pressure=p), text)
    check(close(sp["q0"], want) and router.classify(text, use_llm=False)[0] == "plate"
          and not any("pressure" in n for n in sp["notes"]), f"B plate: pressure '{p}' -> {sp['q0']:g} Pa")
text = "Thick plate: carbon/epoxy [0/90]s, 2000 µm plies, 4 in x 4 in, uniform pressure 0.1 MPa, G13 = 725 ksi, G23 = 3.5 GPa"
for k in ({"ply_thickness": "2000 µm", "plate_a": "4 in", "plate_b": "4 in", "pressure": "0.1 MPa", "G13": "725 ksi",
           "G23": "3.5 GPa"},
          {"ply_thickness": {"value": 2000, "unit": "um"}, "plate_a": {"value": 4, "unit": "in"},
           "plate_b": {"value": 4, "unit": "in"}, "pressure": {"value": 0.1, "unit": "MPa"},
           "G13": {"value": 725, "unit": "ksi"}, "G23": {"value": 3.5, "unit": "GPa"}}):
    sp = plate.build_spec(dict(PLATE, **k), text)
    check(close(sp["thicknesses"][0], 2e-3) and close(sp["a"], 0.1016) and close(sp["G13"], 725 * 6.894757293168e6)
          and sp["G23"] == 3.5e9 and sp["q0"] == 1e5, f"B plate: {sp['thicknesses'][0] * 1e3:g} mm, a = {sp['a']:g} m, "
          f"G13 = {sp['G13'] / 1e9:.4g} GPa, q0 = {sp['q0']:g} Pa")


# ------------------------------------------------------------------------------------------- C refusals with a hint
def with_fake_llm(answer, fn, *a):
    """fn(*a) with an LLM that always gives this answer -> (message of the refusal, number of LLM calls)."""
    real, calls = llm.ask_llm, []
    llm.ask_llm = lambda *x, **k: calls.append(1) or json.dumps(answer, ensure_ascii=False)
    try:
        return raised(fn, *a), len(calls)
    finally:
        llm.ask_llm = real


msg, n = with_fake_llm(lam("150 foo", nx(20, "kN/m")), llm.parse_input, H11.replace("µm", "foo"))
check("no ply thickness" in msg and "150 foo" in msg and "0.15 mm" in msg and n == 2,
      f"C analysis, unknown unit of the ply thickness: {msg} ({n} calls)")
msg, n = with_fake_llm(lam("150 MPa", nx(20, "kN/m")), llm.parse_input, H11.replace("µm", "MPa"))
check("no ply thickness" in msg and "stress" in msg, f"C analysis, a stress given as a thickness: {msg}")
msg, n = with_fake_llm(lam(150, nx(20, "kN/m")), llm.parse_input, H11.replace("150 µm plies", "150 plies of 0.1 mm"))
check(msg != "", f"C analysis, a number without its unit is not used: {msg}")
msg, n = with_fake_llm(lam(0, nx(20, "kN/m"), "[0/90]s", ply_thickness_list=["0.1 foo", "0.2 mm", "0.2 mm", "0.1 mm"]),
                       llm.parse_input, "CFRP [0/90]s, plies of 0.1 foo, 0.2 mm, 0.2 mm, 0.1 mm, Nx = 20 kN/m")
check("thickness of each ply cannot be read" in msg, f"C analysis, one ply of a list cannot be read: {msg}")
for unit in ("kgf/m", "foo/m"):
    msg, n = with_fake_llm(lam("0.125 mm", nx(20, unit), "[0/90]s"), llm.parse_input,
                           f"CFRP [0/90]s, 0.125 mm plies, Nx = 20 {unit}.")
    check("does not know" in msg and "kN/m" in msg and n == 1, f"C analysis, load in {unit}: {msg} ({n} call)")
msg, n = with_fake_llm(lam("0.125 mm", nx(20, "N/m"), "[0/90]s"), llm.parse_input,
                       "CFRP [0/90]s, 0.125 mm plies, Nx = 20 kgf/m.")
check("does not know" in msg, f"C the same when the LLM writes a known unit instead (Ollama): {msg}")
msg, n = with_fake_llm(lam("0.125 mm", [{"name": "Nx", "value": "20 foo"}, {"name": "Ny", "value": 5, "unit": "kN/m"}],
                           "[0/90]s"), llm.parse_input, "CFRP [0/90]s, 0.125 mm plies, Nx 20 foo and Ny = 5 kN/m.")
check("load Nx" in msg and "cannot be read" in msg, f"C a load that cannot be read is not left out silently: {msg}")
msg, n = with_fake_llm(dict(EMPTY, loads=nx(40, "kN/m"), ply_thickness="0.15 foo"), design.parse_design,
                       "Design the lightest carbon/epoxy laminate for Nx = 40 kN/m, plies of 0.15 foo.")
check("DesignRefusal" in msg and "0.15 foo" in msg and n == 2, f"C design, ply thickness: no default in its place: "
      f"{msg} ({n} calls)")
msg, n = with_fake_llm(dict(EMPTY, loads=nx("40 kgf/m")), design.parse_design,
                       "Design the lightest carbon/epoxy laminate for Nx = 40 kgf/m.")
check("DesignRefusal" in msg and "does not know" in msg, f"C design, load in kgf/m: {msg}")
msg, n = with_fake_llm(dict(PLATE, G13="5.2 GPz"), plate.parse_plate, PTEXT.format(p="0.1 MPa") + ", G13 = 5.2 GPz")
check("PlateRefusal" in msg and "G13" in msg, f"C plate, G13 with an unknown unit: {msg[:110]}")
msg, n = with_fake_llm(dict(PLATE, ply_thickness="2 foo"), plate.parse_plate,
                       PTEXT.format(p="0.1 MPa").replace("2 mm plies", "2 foo plies"))
check("no ply thickness" in msg and "2 foo" in msg, f"C plate, ply thickness: {msg}")
msg, n = with_fake_llm(dict(PLATE, pressure="3 foo"), plate.parse_plate, PTEXT.format(p="3 foo"))
check("no transverse pressure" in msg, f"C plate, pressure: {msg[:110]}")
msg, n = with_fake_llm(lam("1 cm", nx(20, "kN/m"), "[0/90]s"), llm.parse_input, "CFRP [0/90]s, 1 cm plies, Nx = 20 kN/m")
check("thicker than 5 mm" in msg, f"C a 1 cm ply is refused, not rescaled: {msg}")
sp = design.build_spec(dict(EMPTY, loads=nx(40, "kN/m"), ply_thickness="9 foo"),
                       "Design the lightest carbon/epoxy laminate for Nx = 40 kN/m, ply thickness 0.2 mm.")
check(close(sp.ply_thickness, 0.2e-3) and any("9 foo" in x for x in sp.notes),
      "C a value that cannot be read does not matter when the text gives it (noted)")
sp = design.build_spec(dict(EMPTY, loads=nx(40, "kN/m"), ply_thickness="0.19 foo"),
                       "Design the lightest carbon/epoxy laminate for Nx = 40 kN/m.")
check(sp.ply_thickness == design.DEFAULTS["ply_thickness"] and any("0.19 foo" in x for x in sp.notes),
      "C an invented value (not in the text) that cannot be read: default, noted")

# ------------------------------------------------------------------------------------------- D units of the text
for table in (llm.LENGTH_UNITS, llm.FORCE_UNITS, llm.MOMENT_UNITS):
    for u in table:
        text = f"a value of 5 {u} in the text"
        check(u in llm._text_units(text), f"D the unit {u} is recognised in a text")
for kind, units in (("length", llm.SCHEMA_LENGTHS + plate.SCHEMA_SIDES), ("force", llm.SCHEMA_FORCES),
                    ("moment", llm.SCHEMA_MOMENTS), ("stress", plate.SCHEMA_PRESSURES + plate.SCHEMA_MODULI)):
    check(all(unit_reader.canonical_unit(u, kind) == u for u in units), f"D every {kind} unit of the schemas can be read")

n_ok = sum(RESULTS)
print(f"strings read or refused in A: {len(GOOD)} good, {len(BAD)} bad")
print(f"{n_ok}/{len(RESULTS)} checks passed")
print("ALL PASS" if n_ok == len(RESULTS) else f"FAILED: {len(RESULTS) - n_ok} check(s)")
sys.exit(0 if n_ok == len(RESULTS) else 1)
