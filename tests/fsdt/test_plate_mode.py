"""
Checks of the FSDT plate mode (python/plate.py, python/router.py) that need neither the LLM nor MATLAB:
  A router: FSDT words + pressure + stacking sequence -> "plate"; the CLT analysis texts are unchanged
  B form checks: the text wins over a wrong LLM value; values not written in the text are not used; refusals
  C guardrail of the explanation on a fixed result: correct texts pass, wrong ones are caught
Run: venv\\Scripts\\python.exe tests\\fsdt\\test_plate_mode.py
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "python"))

import plate   # noqa: E402
import router  # noqa: E402

RESULTS = []


def check(ok, what):
    RESULTS.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + what)


def kind(text):
    try:
        return router.classify(text, use_llm=False)[0]
    except router.UnclearRequest:
        return "unclear"


# ------------------------------------------------------------------------------------------- A router
A = [("Thick plate [0/90]s, 2 mm plies, CFRP, 200 mm x 200 mm, uniform pressure 0.5 MPa", "plate"),
     ("Deflection of a [0/45/-45/90]s IM7/8552 plate, 0.125 mm plies, a = 150 mm, b = 100 mm, pressure 20 kPa", "plate"),
     ("FSDT analysis: [0/90/90/0] carbon plate, total thickness 10 mm, 100 mm x 100 mm, q0 = 1 MPa sinusoidal", "plate"),
     ("Tấm dày [0/90]s GFRP, mỗi lớp 3 mm, 120 mm x 120 mm, áp suất 2 MPa, tính độ võng", "plate"),
     ("Transverse shear in a laminate [0/90]s, 1 mm plies, 300 mm x 300 mm under a pressure of 3 psi", "plate"),
     ("CFRP [0/90]s, 0.125 mm plies, Nx = 1 kN/m", "analysis"),
     ("Deflection of [0/90]s CFRP, 0.125 mm plies, Nx = 1 kN/m", "analysis"),           # no pressure: as before
     ("Thick plate [0/90]s with Xt = 1500 MPa, 0.125 mm plies, Nx = 2 kN/m", "analysis"),  # MPa of a strength
     ("Thick plate [0/90]s, 1 mm plies, 300 mm x 300 mm, pressure 5 kPa and Nx = 10 kN/m", "unclear"),
     ("Design the lightest IM7/8552 laminate for Nx = -50 kN/m", "design"),
     ("What is the deflection of a plate under 10 kPa?", "question")]
for text, want in A:
    got = kind(text)
    check(got == want, f"A router '{text[:60]}...' -> {got} (expected {want})")

# ------------------------------------------------------------------------------------------- B form checks
Z = {"value": 0, "unit": "GPa"}


def raw(**k):
    base = {"fibre_words": "carbon", "material_name": "", "material": "CFRP", "layup": "[0/90]s",
            "ply_thickness": {"value": 1, "unit": "mm"}, "total_thickness": {"value": 0, "unit": "mm"},
            "ply_thickness_list": [], "plate_a": {"value": 300, "unit": "mm"}, "plate_b": {"value": 300, "unit": "mm"},
            "pressure": {"value": 5, "unit": "kPa"}, "load_shape": "uniform", "edges": "simply supported",
            "G13": Z, "G23": Z}
    base.update(k)
    return base


T = "Thick carbon plate [0/90]s, 1 mm plies, 300 mm x 300 mm, simply supported, uniform pressure 5 kPa"
sp = plate.build_spec(raw(), T)
check(sp["angles"] == [0, 90, 90, 0] and np.allclose(sp["thicknesses"], 1e-3) and (sp["a"], sp["b"]) == (0.3, 0.3)
      and sp["q0"] == 5e3 and sp["load"] == "uniform", "B correct form read as written")
sp = plate.build_spec(raw(pressure={"value": 5, "unit": "MPa"}, plate_a={"value": 30, "unit": "mm"}), T)
check(sp["q0"] == 5e3 and sp["a"] == 0.3 and any("using the text" in n for n in sp["notes"]),
      "B wrong LLM pressure and plate size -> the text wins (noted)")
sp = plate.build_spec(raw(ply_thickness="1 mm", total_thickness=0, plate_a="300 mm", plate_b="300 mm",
                          pressure="5 kPa", G13=0, G23=0), T)
check(sp["angles"] == [0, 90, 90, 0] and np.allclose(sp["thicknesses"], 1e-3) and (sp["a"], sp["b"]) == (0.3, 0.3)
      and sp["q0"] == 5e3, "B form with strings / bare numbers (gpt-oss through the HF router) is read")
sp = plate.build_spec(raw(layup="[0/90]"), T)
check(sp["angles"] == [0, 90, 90, 0], "B wrong LLM layup -> the [..] notation of the text wins")
sp = plate.build_spec(raw(G13={"value": 5, "unit": "GPa"}), T)
check(sp["G_source"]["G13"] == "assumed", "B G13 not written in the text -> not used (assumed value, stated)")
sp = plate.build_spec(raw(G13={"value": 5, "unit": "GPa"}), T + ", G13 = 5 GPa, G23 = 3.5 GPa")
check(sp["G_source"] == {"G13": "text", "G23": "text"} and sp["G13"] == 5e9 and sp["G23"] == 3.5e9,
      "B G13, G23 written in the text -> used")
sp = plate.build_spec(raw(load_shape="uniform"), T.replace("uniform pressure", "sinusoidal pressure (peak)"))
check(sp["load"] == "sine", "B 'sinusoidal' in the text -> sine load even if the LLM says uniform")
sp = plate.build_spec(raw(), "Thick carbon plate [0/90]s, 1 mm plies, 300 mm x 300 mm, pressure 5 kPa")
check(any("simply supported" in d for d in sp["defaults"]) and any("uniform" in d for d in sp["defaults"]),
      "B edges and load shape not written -> defaults stated")
for text, why in [(T.replace("simply supported", "clamped"), "clamped edges"),
                  (T + ", and a point load at the centre", "point load"),
                  (T.replace("300 mm x 300 mm", "a square plate"), "no plate size"),
                  (T.replace("uniform pressure 5 kPa", "uniform pressure"), "no pressure value"),
                  (T + " or 8 kPa", "two pressures"),
                  (T.replace("300 mm x 300 mm", "1500 mm x 300 mm"), "aspect ratio 5")]:
    try:
        plate.build_spec(raw(), text)
        check(False, f"B refusal: {why}")
    except plate.PlateRefusal:
        check(True, f"B refusal: {why}")

# ------------------------------------------------------------------------------------------- C guardrail
spec = plate.build_spec(raw(), T)
R = {"spec": spec, "n_plies": 4, "h": 4e-3, "a_h": 75.0, "w_max": 1.234e-3, "w_center": 1.234e-3,
     "w_max_xy": (0.15, 0.15), "w_clt": 1.2e-3, "shear_pct": 2.83, "shear_share_pct": 2.755, "check": {"method": "navier", "diff_pct": 0.051,
                                                                              "w_navier": 1.2334e-3, "pass": True},
     "g_sensitivity_pct": 2.6, "safe": True, "safety_factor": 2.5,
     "failure": {"fi": 0.4, "ply": 4, "angle": 0.0, "where": "top", "mode": "transverse tension", "component": "sigma2",
                 "stress": 16e6, "strength_name": "Yt", "strength": 40e6, "Q_max": 750.0, "tau_avg": 0.1875e6}}
good = [
    "The largest deflection is 1.234 mm, of which 2.76 % comes from transverse shear; without it the deflection "
    "would be 1.2 mm. The largest failure index is 0.4 in ply 4 (0°), so no ply fails, and the safety factor is 2.5. "
    "The largest transverse shear force is 0.75 kN/m and the average transverse shear stress is 0.1875 MPa, which is "
    "not checked against a strength. The finite elements differ by 0.051 % from the Navier solution.",
    "Độ võng lớn nhất là 1.234 mm, cắt ngang làm độ võng tăng 2.83 % so với lý thuyết cổ điển. Chỉ số phá hủy lớn nhất là 0.4 ở lớp 4, "
    "tấm an toàn với hệ số an toàn 2.5.",
    "The 300 mm x 300 mm plate, simply supported and loaded by a uniform pressure of 5 kPa, deflects by 1.234 mm."]
for i, text in enumerate(good):
    issues = plate.explanation_issues(text, R)
    check(not issues, f"C correct explanation {i + 1} passes {issues}")
bad = [("The largest deflection is 1.234 MPa.", "deflection with a stress unit"),
       ("The plate thickness is 1.234 mm.", "deflection called a thickness"),
       ("The largest deflection is 2.1 mm.", "number not in the data"),
       ("The failure index is 0.4, so the plate is unsafe.", "safe plate called unsafe"),
       ("The safety factor 2.5 is below 1.", "false comparison"),
       ("The transverse shear stress of 0.1875 MPa was checked against the strength.", "shear stress said checked"),
       ("The stress of 0.4 MPa in ply 4 governs.", "failure index called a stress"),
       ("The deflection is 1.234 mm under a pressure of 50 kPa.", "wrong pressure"),
       ("Tấm 300 mm × 300 mm được tự do chịu đỡ ở các mép, độ võng lớn nhất là 1.234 mm.", "edges called free"),
       ("The clamped plate deflects by 1.234 mm.", "edges called clamped"),
       # wrong relations seen in the e2e runs (gemma3:4b, 09/12/2026)
       ("Approximately 2.83% of this deflection, or 1.2 mm, is attributable to transverse shear.", "shear part in mm"),
       ("This deflection of 1.234 mm is 1.2 mm greater than the classical plate theory value.", "difference in mm"),
       ("Phần lớn độ võng này, khoảng 2.83%, đến từ biến dạng cắt ngang.", "'most of' for 2.83 %"),
       ("The transverse shear stress of 0.1875 MPa was not checked against a strength of 40 MPa.",
        "in-plane strength given to the transverse shear"),
       # increase over the classical value vs part of the FSDT deflection (gpt-oss-120b, 09/12/2026)
       ("The largest deflection is 1.234 mm. Of that, 2.83 % is contributed by transverse shear.",
        "increase given as a part of the deflection"),
       ("The transverse shear increases the deflection by 2.76 % over the classical value.",
        "part given as an increase"),
       ("Phần biến dạng cắt này chiếm khoảng 2.76% tổng độ võng, và đạt mức 0.1875 MPa.", "stress called a strain"),
       ("Lực cắt dọc lớn nhất là 0.75 kN/m.", "'cắt dọc' for transverse shear")]
for text, why in bad:
    issues = plate.explanation_issues(text, R)
    check(bool(issues), f"C wrong explanation caught ({why}): {issues[:1]}")
pre, _ = plate.prebuilt_explanation(R, "en")
pre_vi, _ = plate.prebuilt_explanation(R, "vi")
check(not plate.explanation_issues(pre, R) and not plate.explanation_issues(pre_vi, R),
      "C pre-built explanations (EN, VI) pass their own checks")

n_ok = sum(RESULTS)
print(f"{n_ok}/{len(RESULTS)} checks passed")
print("ALL PASS" if n_ok == len(RESULTS) else f"FAILED: {len(RESULTS) - n_ok} check(s)")
sys.exit(0 if n_ok == len(RESULTS) else 1)
