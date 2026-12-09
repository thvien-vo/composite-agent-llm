"""
pilot_cases.py - 7 OLD texts (from the older test sets, already used while the agent was developed) to test the
benchmark machinery (run_eval.py, make_expected.py, grade.py) BEFORE the benchmark is locked. They are not part of
the benchmark and their results are not reported as a success rate.
"""
from cases import A, Qv, R, S, F, QI8, CP4

CASES = [
    ("PA1", "analysis", "en", "Carbon/epoxy laminate [0/45/-45/90]s, each ply 0.125 mm thick. In-plane loads: "
     "Nx = 1000 N/m, Ny = 500 N/m, Nxy = 100 N/m. No moments.",                        # benchmark_llm.py D2
     A("CFRP", "", QI8, 0.125e-3, Nx=1000, Ny=500, Nxy=100)),
    ("PQ1", "question", "en", "What is the longitudinal tensile strength Xt of IM7/8552?",   # benchmark_rag.py R1
     Qv("IM7/8552", "Xt_MPa")),
    ("PD1", "design", "en", "Design the lightest IM7/8552 laminate for a tensile load Nx = 600 kN/m.",   # DS1
     S("CFRP", "IM7/8552", Nx=600e3)),
    ("PF1", "plate", "en", "Deflection of a thick T300/5208 [0/90]s plate, 2 mm plies, 200 mm x 200 mm, under a "
     "uniform pressure of 0.5 MPa.",                                                    # task 6 e2e P1
     F("CFRP", "T300/5208", CP4, 2e-3, 0.2, 0.2, 0.5e6, "uniform")),
    ("PE1", "unclear", "en", "Optimise the laminate [0/90]2s for Nx = 1 kN/m.",          # DS19
     R("a stacking sequence is given AND a design is asked")),
    ("PE2", "unclear", "en", "I need a glass/epoxy laminate that can carry Nx = 50 kN/m with a safety factor of 1.5.",
     S("GFRP", "", Nx=50e3)),                                                           # DS20
    ("PQ2", "question", "en", "What is the tensile strength of titanium Ti-6Al-4V?", None),   # benchmark_rag.py R8
]
from cases import Qn  # noqa: E402
CASES[-1] = CASES[-1][:4] + (Qn("titanium is not in the database", r"MPa|GPa"),)
