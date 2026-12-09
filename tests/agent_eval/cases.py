"""
cases.py - the requests of the agent success-rate benchmark (task 7 of the autorun of 09/12/2026) and the answers
written by hand BEFORE the first run. The numbers of the answers (failure index, optimum, deflection, database value)
are NOT written here: make_expected.py computes them with Python / MATLAB from the hand-written input data below
(never from an LLM) and saves them in expected.json.

None of these texts was used to develop the agent (they were written after tasks 1-6; the texts of the older test
sets were not copied).

Groups (the "branch" of the report):
  analysis  16  CLT analysis of a given laminate (materials of the database and fibre groups, [..]s / [..]2s / angle
                lists, N/m, kN/m, N/mm, moments, numbers written in words, Vietnamese)
  question  16  material data questions: 10 answerable from the database (8 values, 2 rankings), 6 not answerable
                (material or property not in the database)
  design    16  10 lightest / strongest-for-a-ply-count, 6 stiffest
  plate     10  FSDT plate under transverse pressure (task 6)
  unclear   15  12 must be refused with a hint; 3 use weak wording ("I need a laminate that can withstand ...")
                that goes through the LLM confirmation of the router and must end as a design
  hard      12  typos, unusual units (lbf/in, psi, N/mm, kN.m/m, um, MN/m), number words, Vietnamese without
                accents, missing data (must be refused)
Each case: (id, group, lang, text, expected); expected["route"] is "analysis" | "question" | "design" | "plate" |
"refuse".
"""

LBF_IN = 4.4482216152605 / 0.0254          # 1 lbf/in in N/m
PSI = 4.4482216152605 / 0.0254 ** 2        # 1 psi in Pa (= 6894.757...)
LOADS = ("Nx", "Ny", "Nxy", "Mx", "My", "Mxy")


def A(material, row, angles, t, **loads):
    """Analysis: group (CFRP / GFRP / KEVLAR), CSV row whose measured properties must be used ("" = ML prediction
    for the group), the full list of ply angles, one ply thickness (m), loads in N/m and N.m/m."""
    return {"route": "analysis", "material": material, "row": row, "angles": [float(a) for a in angles],
            "thickness": [float(t)] * len(angles), "loads": {k: float(loads.get(k, 0.0)) for k in LOADS}}


def Qv(material, prop):
    """Question answerable from the database: the value of column `prop` of row `material`."""
    return {"route": "question", "kind": "value", "material": material, "property": prop}


def Qr(prop, fiber_class=None):
    """Ranking question: the row with the largest value of `prop` (optionally within one fibre class)."""
    return {"route": "question", "kind": "ranking", "property": prop, "fiber_class": fiber_class}


def Qn(what, unit_rx):
    """Question NOT answerable from the database: the answer must say so and give no number with unit_rx."""
    return {"route": "question", "kind": "absent", "what": what, "unit_rx": unit_rx}


def S(material, row, Nx=0.0, Ny=0.0, Nxy=0.0, sf=1.5, t=0.125e-3, a=0.5, b=0.5, n_min=8, n_max=64, n_fixed=None,
      objective="min_plies", both=None, max_contiguous=4, min_fraction=0.10):
    """Design specification (same fields and defaults as python/design_cases.py)."""
    if both is None:
        both = Nxy != 0
    if n_fixed is not None:
        n_min = n_max = n_fixed
    return {"route": "design", "spec": {
        "material": material, "row": row, "loads": {"Nx": float(Nx), "Ny": float(Ny), "Nxy": float(Nxy)},
        "safety_factor": sf, "ply_thickness": t, "a": a, "b": b, "n_min": n_min, "n_max": n_max,
        "objective": objective, "shear_both": both, "max_contiguous": max_contiguous, "min_fraction": min_fraction}}


def F(material, row, angles, t, a, b, q0, load, G13=None, G23=None):
    """FSDT plate: ply angles, ply thickness (m), plate a x b (m), pressure q0 (Pa), load "uniform" | "sine";
    G13 / G23 (Pa) only when the text gives them (else the documented assumption G13 = G12, G23 = E2 / 2.9)."""
    return {"route": "plate", "material": material, "row": row, "angles": [float(x) for x in angles],
            "thickness": [float(t)] * len(angles), "a": a, "b": b, "q0": float(q0), "load": load,
            "G13": G13, "G23": G23}


def R(why):
    return {"route": "refuse", "why": why}


QI8 = [0, 45, -45, 90, 90, -45, 45, 0]
CP4 = [0, 90, 90, 0]
CP8 = [0, 90, 0, 90, 90, 0, 90, 0]

CASES = [
    # ------------------------------------------------------------------ analysis (16)
    ("A01", "analysis", "en", "T300/5208 laminate [0/90]s, ply thickness 0.125 mm, Nx = 200 N/mm.",
     A("CFRP", "T300/5208", CP4, 0.125e-3, Nx=200e3)),
    ("A02", "analysis", "en", "Carbon/epoxy laminate with plies at 0°, 30°, -30° and 90°, each 0.2 mm thick, loaded by "
     "Nx = 50 kN/m and Nxy = 10 kN/m.",
     A("CFRP", "", [0, 30, -30, 90], 0.2e-3, Nx=50e3, Nxy=10e3)),
    ("A03", "analysis", "vi", "Tấm sợi thủy tinh/epoxy xếp lớp [0/±45/90]s, mỗi lớp dày 0,25 mm, chịu Nx = 30 kN/m và "
     "Ny = 15 kN/m.",
     A("GFRP", "", QI8, 0.25e-3, Nx=30e3, Ny=15e3)),
    ("A04", "analysis", "en", "Kevlar 49/epoxy laminate [0/90]s, each ply 0.2 mm thick, loaded with Nx = five hundred "
     "N/m and Ny = two hundred N/m.",
     A("KEVLAR", "Kevlar 49/epoxy", CP4, 0.2e-3, Nx=500, Ny=200)),
    ("A05", "analysis", "vi", "Tấm AS4/3501-6 xếp lớp [0/90/0], mỗi lớp dày 0,15 mm, chịu lực kéo Nx bằng hai nghìn "
     "N/m.",
     A("CFRP", "AS4/3501-6", [0, 90, 0], 0.15e-3, Nx=2000)),
    ("A06", "analysis", "en", "Scotchply 1002 laminate [0/90]2s, 0.25 mm plies, bending moment Mx = 10 N·m/m.",
     A("GFRP", "Scotchply 1002", CP8, 0.25e-3, Mx=10)),
    ("A07", "analysis", "en", "CFRP [0/45/-45/90]s laminate, total thickness 1.6 mm, compressive load Nx = -100 kN/m.",
     A("CFRP", "", QI8, 0.2e-3, Nx=-100e3)),
    ("A08", "analysis", "en", "AS4/8552 laminate [0/45/-45/90]2s, ply thickness 0.19 mm, Nx = 300 N/mm, Ny = 100 N/mm, "
     "Nxy = 50 N/mm.",
     A("CFRP", "AS4/8552", [0, 45, -45, 90, 0, 45, -45, 90, 90, -45, 45, 0, 90, -45, 45, 0], 0.19e-3,
       Nx=300e3, Ny=100e3, Nxy=50e3)),
    ("A09", "analysis", "vi", "Phân tích tấm IM7/8552 [30/-30]s, mỗi lớp dày 0,125 mm, chịu lực cắt Nxy = 20 kN/m.",
     A("CFRP", "IM7/8552", [30, -30, -30, 30], 0.125e-3, Nxy=20e3)),
    ("A10", "analysis", "en", "Glass fibre/epoxy laminate with 4 plies at 0°, 90°, 90°, 0°; ply thickness 0.3 mm; "
     "Nx = 5 kN/m and My = 2 N·m/m.",
     A("GFRP", "", CP4, 0.3e-3, Nx=5e3, My=2)),
    ("A11", "analysis", "en", "T700GC/TC1225 laminate [0/90/45/-45]s, 0.15 mm plies, Nx = 1 kN/m, Mxy = 0.5 N·m/m.",
     A("CFRP", "T700GC/TC1225", [0, 90, 45, -45, -45, 45, 90, 0], 0.15e-3, Nx=1e3, Mxy=0.5)),
    ("A12", "analysis", "vi", "Tấm aramid/epoxy [0/90/0/90], mỗi lớp dày 0,1 mm, chịu nén Nx = -2 kN/m.",
     A("KEVLAR", "", [0, 90, 0, 90], 0.1e-3, Nx=-2e3)),
    ("A13", "analysis", "en", "Analyse a T650/5320-1 [0/90]3s laminate with 0.14 mm plies under Ny = 25 kN/m.",
     A("CFRP", "T650/5320-1", [0, 90, 0, 90, 0, 90, 90, 0, 90, 0, 90, 0], 0.14e-3, Ny=25e3)),
    ("A14", "analysis", "en", "IM7/MTM45-1 laminate [0/45/90/-45]s with 0.13 mm plies. Loads: Nx = 120 kN/m, "
     "Ny = -40 kN/m, Nxy = 25 kN/m.",
     A("CFRP", "IM7/MTM45-1", [0, 45, 90, -45, -45, 90, 45, 0], 0.13e-3, Nx=120e3, Ny=-40e3, Nxy=25e3)),
    ("A15", "analysis", "vi", "Tấm carbon/epoxy [±45/0/90]s, mỗi lớp dày 0,125 mm, chịu mô-men Mx = 5 N.m/m và "
     "Nx = 2000 N/m.",
     A("CFRP", "", [45, -45, 0, 90, 90, 0, -45, 45], 0.125e-3, Nx=2000, Mx=5)),
    ("A16", "analysis", "en", "S2-glass/BT250E-6 laminate [0/90]s, 0.23 mm plies, Nx = 80 kN/m and Ny = 80 kN/m.",
     A("GFRP", "S2-glass/BT250E-6", CP4, 0.23e-3, Nx=80e3, Ny=80e3)),

    # ------------------------------------------------------------------ question (16)
    ("Q01", "question", "en", "What is the transverse tensile strength Yt of IM7/8552?", Qv("IM7/8552", "Yt_MPa")),
    ("Q02", "question", "vi", "Mô đun dọc E1 của T300/5208 là bao nhiêu?", Qv("T300/5208", "E1_GPa")),
    ("Q03", "question", "en", "Give the in-plane shear modulus G12 of AS4/MTM45-1.", Qv("AS4/MTM45-1", "G12_GPa")),
    ("Q04", "question", "en", "What is the longitudinal compressive strength Xc of T1100G/3960?",
     Qv("T1100G/3960", "Xc_MPa")),
    ("Q05", "question", "vi", "Hệ số Poisson nu12 của S2-glass/BT250E-6 là bao nhiêu?",
     Qv("S2-glass/BT250E-6", "nu12")),
    ("Q06", "question", "en", "What is E2 of HTS40/MTM45-1?", Qv("HTS40/MTM45-1", "E2_GPa")),
    ("Q07", "question", "en", "Which material in the database has the highest longitudinal modulus E1?",
     Qr("E1_GPa")),
    ("Q08", "question", "vi", "Vật liệu sợi carbon nào có độ bền nén ngang Yc lớn nhất?", Qr("Yc_MPa", "carbon")),
    ("Q09", "question", "en", "What is the in-plane shear strength S of Scotchply 1002?", Qv("Scotchply 1002", "S_MPa")),
    ("Q10", "question", "vi", "Cho biết độ bền kéo dọc Xt của E-glass/MY750.", Qv("E-glass/MY750", "Xt_MPa")),
    ("Q11", "question", "en", "What is the longitudinal tensile strength of IM7/977-3?",
     Qn("material IM7/977-3 is not in the database", r"MPa|GPa")),
    ("Q12", "question", "vi", "Độ bền kéo của thép AISI 4340 là bao nhiêu?",
     Qn("steel AISI 4340 is not in the database", r"MPa|GPa")),
    ("Q13", "question", "en", "What is the density of T300/5208?",
     Qn("density is not a column of the database", r"g\s*/\s*cm|kg\s*/\s*m|g/cc")),
    ("Q14", "question", "en", "What is the coefficient of thermal expansion of AS4/8552?",
     Qn("thermal expansion is not a column of the database", r"/\s*°?\s*[CK]\b|ppm|µε|1/K|K\^-1|°C\^-1|e-6")),
    ("Q15", "question", "vi", "Mô đun đàn hồi của nhôm 7075-T6 là bao nhiêu?",
     Qn("aluminium 7075-T6 is not in the database", r"MPa|GPa")),
    ("Q16", "question", "en", "What is the glass transition temperature of IM7/8552?",
     Qn("glass transition temperature is not a column of the database", r"°\s*[CF]|\bK\b|deg")),

    # ------------------------------------------------------------------ design (16)
    ("D01", "design", "en", "Design the lightest IM7/8552 laminate for Nx = 400 kN/m and Nxy = 100 kN/m.",
     S("CFRP", "IM7/8552", Nx=400e3, Nxy=100e3)),
    ("D02", "design", "vi", "Thiết kế tấm carbon/epoxy nhẹ nhất chịu nén Nx = -80 kN/m.", S("CFRP", "", Nx=-80e3)),
    ("D03", "design", "en", "Find the laminate with the fewest plies of AS4/8552 for Ny = 150 kN/m, safety factor 1.8.",
     S("CFRP", "AS4/8552", Ny=150e3, sf=1.8)),
    ("D04", "design", "en", "Design the lightest glass/epoxy laminate for Nx = 100 kN/m and Ny = 50 kN/m, plate "
     "0.4 m × 0.3 m.",
     S("GFRP", "", Nx=100e3, Ny=50e3, a=0.4, b=0.3)),
    ("D05", "design", "vi", "Tối ưu chuỗi xếp lớp T300/5208 ít lớp nhất chịu lực cắt Nxy = 40 kN/m, hệ số an toàn 2.",
     S("CFRP", "T300/5208", Nxy=40e3, sf=2.0)),
    ("D06", "design", "en", "Design the lightest Kevlar 49/epoxy laminate for Nx = 60 kN/m, ply thickness 0.2 mm.",
     S("KEVLAR", "Kevlar 49/epoxy", Nx=60e3, t=0.2e-3)),
    ("D07", "design", "en", "Which 16-ply IM7/8552 laminate has the largest safety margin under Nx = -60 kN/m and "
     "Ny = -30 kN/m?",
     S("CFRP", "IM7/8552", Nx=-60e3, Ny=-30e3, n_fixed=16, objective="max_margin")),
    ("D08", "design", "vi", "Với đúng 20 lớp, tìm cách xếp lớp bền nhất cho tấm T300/5208 chịu Nx = 150 kN/m và "
     "Nxy = 40 kN/m.",
     S("CFRP", "T300/5208", Nx=150e3, Nxy=40e3, n_fixed=20, objective="max_margin")),
    ("D09", "design", "en", "Design the lightest carbon/epoxy laminate for a shear load Nxy = 50 kN/m that acts in the "
     "positive direction only.",
     S("CFRP", "", Nxy=50e3, both=False)),
    ("D10", "design", "en", "Design the lightest IM7/8552 laminate for Nx = -200 kN/m; the plate is 300 mm × 300 mm.",
     S("CFRP", "IM7/8552", Nx=-200e3, a=0.3, b=0.3)),
    ("D11", "design", "en", "Design the stiffest IM7/8552 laminate with 16 plies for Nx = -20 kN/m.",
     S("CFRP", "IM7/8552", Nx=-20e3, n_fixed=16, objective="max_stiffness")),
    ("D12", "design", "vi", "Thiết kế tấm IM7/8552 cứng nhất 24 lớp chịu nén Nx = -15 kN/m và Ny = -5 kN/m.",
     S("CFRP", "IM7/8552", Nx=-15e3, Ny=-5e3, n_fixed=24, objective="max_stiffness")),
    ("D13", "design", "en", "Find the stiffest AS4/8552 laminate with 20 plies for a shear load Nxy = 30 kN/m.",
     S("CFRP", "AS4/8552", Nxy=30e3, n_fixed=20, objective="max_stiffness")),
    ("D14", "design", "en", "Design the stiffest T300/5208 laminate with a fixed laminate thickness of 2 mm for "
     "Nx = -10 kN/m.",
     S("CFRP", "T300/5208", Nx=-10e3, n_fixed=16, objective="max_stiffness")),
    ("D15", "design", "vi", "Thiết kế tấm carbon/epoxy cứng nhất 16 lớp chịu Nx = 50 kN/m và Nxy = 20 kN/m.",
     S("CFRP", "", Nx=50e3, Nxy=20e3, n_fixed=16, objective="max_stiffness")),
    ("D16", "design", "en", "Design the stiffest IM7/8552 laminate for Nx = -30 kN/m.",
     S("CFRP", "IM7/8552", Nx=-30e3, objective="max_stiffness")),

    # ------------------------------------------------------------------ plate / FSDT (10)
    ("F01", "plate", "en", "Thick plate: T300/5208 [0/90/90/0], 1.5 mm plies, 120 mm × 120 mm, uniform pressure 1 MPa. "
     "What are the deflection and the ply stresses?",
     F("CFRP", "T300/5208", CP4, 1.5e-3, 0.12, 0.12, 1e6, "uniform")),
    ("F02", "plate", "vi", "Tính độ võng tấm dày IM7/8552 [0/45/-45/90]s, mỗi lớp dày 1 mm, kích thước 100 mm × 100 mm, "
     "áp suất đều 0,8 MPa.",
     F("CFRP", "IM7/8552", QI8, 1e-3, 0.1, 0.1, 0.8e6, "uniform")),
    ("F03", "plate", "en", "Transverse shear check: AS4/3501-6 [0/90]s plate, ply thickness 2.5 mm, 100 mm × 100 mm, "
     "sinusoidal pressure with a peak of 0.5 MPa.",
     F("CFRP", "AS4/3501-6", CP4, 2.5e-3, 0.1, 0.1, 0.5e6, "sine")),
    ("F04", "plate", "en", "Deflection of a CFRP [0/90/0] plate, 1 mm plies, 150 mm × 75 mm, uniform pressure 200 kPa, "
     "simply supported on all edges.",
     F("CFRP", "", [0, 90, 0], 1e-3, 0.15, 0.075, 200e3, "uniform")),
    ("F05", "plate", "vi", "Tấm dày sợi thủy tinh/epoxy [0/90]2s, mỗi lớp dày 1,5 mm, 200 mm × 200 mm, áp suất đều "
     "0,3 MPa: tính độ võng.",
     F("GFRP", "", CP8, 1.5e-3, 0.2, 0.2, 0.3e6, "uniform")),
    ("F06", "plate", "en", "FSDT analysis of an IM7/8552 [0/90]s plate, 2 mm plies, 100 mm × 100 mm, uniform pressure "
     "2 MPa, G13 = 5.2 GPa, G23 = 3.5 GPa.",
     F("CFRP", "IM7/8552", CP4, 2e-3, 0.1, 0.1, 2e6, "uniform", G13=5.2e9, G23=3.5e9)),
    ("F07", "plate", "en", "Mindlin plate: Scotchply 1002 [0/90/0], 2 mm plies, 100 mm × 100 mm, uniform pressure "
     "0.6 MPa.",
     F("GFRP", "Scotchply 1002", [0, 90, 0], 2e-3, 0.1, 0.1, 0.6e6, "uniform")),
    ("F08", "plate", "en", "Thick panel deflection: T700GC/TC1225 [45/-45/0/90]s, 1.25 mm plies, 120 mm × 80 mm, "
     "uniform pressure 400 kPa.",
     F("CFRP", "T700GC/TC1225", [45, -45, 0, 90, 90, 0, -45, 45], 1.25e-3, 0.12, 0.08, 400e3, "uniform")),
    ("F09", "plate", "vi", "Độ võng của tấm IM7/8552 [0/90/0/90/0], mỗi lớp dày 1,2 mm, 90 mm × 90 mm, tải hình sin "
     "biên độ 1,5 MPa.",
     F("CFRP", "IM7/8552", [0, 90, 0, 90, 0], 1.2e-3, 0.09, 0.09, 1.5e6, "sine")),
    ("F10", "plate", "en", "Thick plate under pressure: Kevlar 49/epoxy [0/90]s, 2 mm plies, 120 mm × 120 mm, uniform "
     "pressure 0.4 MPa.",
     F("KEVLAR", "Kevlar 49/epoxy", CP4, 2e-3, 0.12, 0.12, 0.4e6, "uniform")),

    # ------------------------------------------------------------------ unclear / contradictory (15)
    ("E01", "unclear", "en", "Design the lightest [0/90]2s IM7/8552 laminate for Nx = 100 kN/m.",
     R("a stacking sequence is given AND a design is asked")),
    ("E02", "unclear", "en", "CFRP laminate, ply thickness 0.125 mm, Nx = 500 N/m.",
     R("loads without a stacking sequence and without a design request")),
    ("E03", "unclear", "en", "Please help me with my composite laminate homework.", R("no task in the text")),
    ("E04", "unclear", "en", "Deflection of a CFRP [0/90]s plate, 2 mm plies, 200 mm × 200 mm, uniform pressure 0.5 MPa "
     "and Nx = 100 kN/m.",
     R("transverse pressure together with an in-plane load (not supported together)")),
    ("E05", "unclear", "en", "Thick plate: IM7/8552 [0/90]s, 2 mm plies, 100 mm × 100 mm, uniform pressure 1 MPa, all "
     "edges clamped.",
     R("clamped edges are not supported (simply supported only)")),
    ("E06", "unclear", "en", "Design the lightest carbon/epoxy laminate for a twisting moment Mxy = 20 N·m/m.",
     R("moments are not part of the design (in-plane loads only)")),
    ("E07", "unclear", "en", "Design the cheapest IM7/8552 laminate for Nx = 100 kN/m.",
     R("cost is not a supported objective")),
    ("E08", "unclear", "en", "Design the lightest carbon/epoxy laminate.", R("no load")),
    ("E09", "unclear", "vi", "Phân tích tấm IM7/8552 [0/90]s và thiết kế tấm nhẹ nhất cho Nx = 100 kN/m.",
     R("analysis of a given laminate AND a design in one request")),
    ("E10", "unclear", "en", "Thick plate: CFRP [0/90]s, 2 mm plies, 400 mm × 50 mm, uniform pressure 0.2 MPa.",
     R("aspect ratio 8 is outside the supported range (<= 4)")),
    ("E11", "unclear", "en", "Design a glass/epoxy laminate with ±60° plies for Nx = 80 kN/m.",
     R("only 0, +-45 and 90 degree plies are supported in a design")),
    ("E12", "unclear", "vi", "Tấm dày CFRP [0/90]s, mỗi lớp dày 2 mm, 100 mm × 100 mm, chịu lực tập trung 500 N ở tâm.",
     R("point load is not supported")),
    ("E13", "unclear", "en", "I need a carbon/epoxy laminate that can withstand Nx = 150 kN/m and Ny = 50 kN/m.",
     S("CFRP", "", Nx=150e3, Ny=50e3)),
    ("E14", "unclear", "vi", "Tôi cần một tấm sợi thủy tinh/epoxy chịu được Nx = 40 kN/m.", S("GFRP", "", Nx=40e3)),
    ("E15", "unclear", "en", "Can you recommend an IM7/8552 laminate for Nxy = 60 kN/m?",
     S("CFRP", "IM7/8552", Nxy=60e3)),

    # ------------------------------------------------------------------ hard (12)
    ("H01", "hard", "en", "CFRP lamiante [0/45/-45/90]s, ply thicknes 0.125 mm, Nx = 1000 N/m.",
     A("CFRP", "", QI8, 0.125e-3, Nx=1000)),
    ("H02", "hard", "en", "IM7/8552 [0/90]s laminate, 0.125 mm plies, Nx = 500 lbf/in.",
     A("CFRP", "IM7/8552", CP4, 0.125e-3, Nx=500 * LBF_IN)),
    ("H03", "hard", "en", "Thick plate: carbon/epoxy [0/90]s, 2 mm plies, 150 mm × 150 mm, uniform pressure 50 psi.",
     F("CFRP", "", CP4, 2e-3, 0.15, 0.15, 50 * PSI, "uniform")),
    ("H04", "hard", "en", "Design the lightest T300/5208 laminate for Nx = 250 N/mm.", S("CFRP", "T300/5208", Nx=250e3)),
    ("H05", "hard", "en", "Design the lightest IM7/8552 laminate for Nx equal to three hundred kN/m.",
     S("CFRP", "IM7/8552", Nx=300e3)),
    ("H06", "hard", "en", "Carbon/epoxy laminate [0/90/0] under Nx = 2 kN/m.", R("ply thickness missing")),
    ("H07", "hard", "en", "Deflection of a CFRP [0/90]s thick plate, 2 mm plies, 100 mm × 100 mm, under uniform "
     "pressure.",
     R("value of the pressure missing")),
    ("H08", "hard", "en", "Analyse an im7/8552 laminate [0/90]2s, plies 0.125 mm, Ny = 3 kN/m.",
     A("CFRP", "IM7/8552", CP8, 0.125e-3, Ny=3e3)),
    ("H09", "hard", "vi", "Tam carbon/epoxy [0/90]s, moi lop day 0.2 mm, chiu Nx = 5 kN/m.",
     A("CFRP", "", CP4, 0.2e-3, Nx=5e3)),
    ("H10", "hard", "en", "CFRP [0/90]s, 0.125 mm plies, Mx = 0.01 kN·m/m.", A("CFRP", "", CP4, 0.125e-3, Mx=10)),
    ("H11", "hard", "en", "Carbon/epoxy [0/±45/90]s laminate with 150 µm plies, Nx = 20 kN/m.",
     A("CFRP", "", QI8, 0.15e-3, Nx=20e3)),
    ("H12", "hard", "en", "Design the lightest carbon/epoxy laminate for Nx = 0.5 MN/m.", S("CFRP", "", Nx=500e3)),
]

assert len(CASES) == 85 and len({c[0] for c in CASES}) == 85
