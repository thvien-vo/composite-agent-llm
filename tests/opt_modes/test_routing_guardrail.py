"""
Checks of the routing of the new modes and of the guardrail of their explanations (no LLM):
  A mode words (python/mode_words.py, design_modes.detect) in English and Vietnamese; the requests of the earlier
    modes are not taken; two modes in one request -> the earlier rules decide and a note is printed
  B router: the new modes go to "design" only with loads; material questions stay questions
  C form read by Python from the text (empty LLM form): direction, pair, ply count
  D guardrail of the explanations of min_compliance and max_bending on fixed results: the pre-built texts (EN, VI)
    pass; a wrong number, a value given the name of another quantity, a false verdict and a false "proven" are caught
  E RAG near-name suggestion (task 5): '8552-1' gives '8552' for the partial name score only
Run: venv\\Scripts\\python.exe tests\\opt_modes\\test_routing_guardrail.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "python"))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import dataset  # noqa: E402
import design_modes  # noqa: E402
import rag  # noqa: E402
import router  # noqa: E402
from test_exact_modes_helpers import raw_empty  # noqa: E402

RESULTS = []


def check(ok, what):
    RESULTS.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + what, flush=True)


def kind(text):
    try:
        return router.classify(text, use_llm=False)[0]
    except router.UnclearRequest:
        return "unclear"


# ------------------------------------------------------------------------- A mode words
A = [("Design the laminate with the highest in-plane stiffness, 16 plies, IM7/8552, Nx = 500 N/mm", "min_compliance"),
     ("Thiết kế tấm 24 lớp IM7/8552 cứng nhất trong mặt phẳng chịu Nx = 300 kN/m", "min_compliance"),
     ("Minimise the in-plane compliance of a 16-ply AS4/8552 laminate under Nx = 200 kN/m", "min_compliance"),
     ("Maximize the bending stiffness D11 of a 24-ply IM7/8552 laminate under Nx = -200 N/mm", "max_bending"),
     ("Tối đa hóa độ cứng xoắn của tấm IM7/8552 16 lớp chịu Nxy = 30 kN/m", "max_bending"),
     ("Thiết kế tấm 16 lớp IM7/8552 có độ cứng uốn theo phương y lớn nhất, Ny = -10 kN/m", "max_bending"),
     ("Show the Pareto front of buckling load factor and in-plane stiffness for a 16-ply IM7/8552 laminate under "
      "Nx = -100 kN/m", "pareto"),
     ("Đánh đổi giữa số lớp và hệ số tải tới hạn của tấm IM7/8552 chịu Nxy = 3 kN/m", "pareto"),
     ("Which material gives the lightest laminate for Nx = -300 N/mm and Nxy = 50 N/mm?", "material_compare"),
     ("so sánh vật liệu nhẹ nhất cho tấm chịu cắt Nxy = 40 kN/m", "material_compare"),
     ("Compare IM7/8552, AS4/8552 and T700GC/TC1225 for Nx = -200 kN/m", "material_compare"),
     ("Design the lightest IM7/8552 laminate for Nx = -50 kN/m", None),
     ("Design the stiffest IM7/8552 laminate with 24 plies for Nx = -10 kN/m.", None),
     ("Design the strongest 16-ply IM7/8552 laminate for Nx = 300 kN/m", None),
     ("Thiết kế tấm IM7/8552 nhẹ nhất chịu Nx = -50 kN/m", None)]
for text, want in A:
    info = design_modes.detect(text)
    got = info.get("mode") if info else None
    check(got == want, f"A '{text[:72]}' -> {got}")
for text in ["Design the lightest IM7/8552 laminate with the highest bending stiffness D11 for Nx = -50 kN/m",
             "Design the 16-ply laminate with the highest in-plane stiffness and the highest bending stiffness D11, "
             "IM7/8552, Nx = -20 kN/m"]:
    info = design_modes.detect(text)
    check(info and info.get("mode") is None and info.get("note"), f"A two modes -> earlier rules + note: "
                                                                  f"{(info or {}).get('note', '')[:90]}")

# ------------------------------------------------------------------------- B router
B = [(A[0][0], "design"), (A[3][0], "design"), (A[6][0], "design"), (A[9][0], "design"), (A[10][0], "design"),
     ("Which material is the stiffest?", "question"),
     ("What is the bending stiffness D11 of [0/90]s IM7/8552 with 0.125 mm plies?", "analysis"),
     ("Design the lightest IM7/8552 laminate for Nx = -50 kN/m", "design"),
     # a mode word without a word asking to optimise: the route of the earlier rules (same as on main)
     ("What is D11 of a 0/90/90/0 IM7/8552 laminate with 0.125 mm plies under Nx = 1 kN/m?", "unclear"),
     ("In-plane stiffness of plies 0, 90, 90, 0 of IM7/8552, 0.125 mm plies, Nx = 1 kN/m", "unclear"),
     ("Tính độ cứng uốn D11 của tấm 0/90/90/0 IM7/8552 lớp 0.125 mm chịu Nx = 1 kN/m", "unclear")]
for text, want in B:
    got = kind(text)
    check(got == want, f"B router '{text[:70]}' -> {got} (expected {want})")


# ------------------------------------------------------------------------- C form read from the text
def spec_of(text):
    return design_modes.build_mode_spec(raw_empty(), text, design_modes.detect(text))


s = spec_of(A[3][0])
check(s.direction == "D11" and s.n_min == s.n_max == 24 and s.loads["Nx"] == -200e3,
      f"C max_bending D11, 24 plies, Nx = -200 kN/m: {s.direction}, {s.n_min}, {s.loads}")
s = spec_of(A[4][0])
check(s.direction == "D66" and s.n_min == 16 and s.loads["Nxy"] == 30e3, f"C twisting -> D66: {s.direction}")
s = spec_of(A[5][0])
check(s.direction == "D22", f"C 'độ cứng uốn theo phương y' -> {s.direction}")
s = spec_of(A[6][0])
check(tuple(s.pair) == ("lambda", "compliance") and s.n_min == 16, f"C Pareto pair {s.pair}")
s = spec_of("Trade-off between the number of plies and the buckling load factor for IM7/8552 under Nxy = 3 kN/m, "
            "between 8 and 16 plies")
check(tuple(s.pair) == ("plies", "lambda") and (s.n_min, s.n_max) == (8, 16), f"C plies pair {s.pair} "
                                                                             f"{s.n_min}-{s.n_max}")

# ------------------------------------------------------------------------- D guardrail on fixed results
r1 = design_modes.solve(spec_of("Design the laminate with the highest in-plane stiffness, 16 plies, IM7/8552, "
                                "Nx = 500 N/mm"), check_matlab=False)
r2 = design_modes.solve(spec_of("Maximize the twisting stiffness D66 of a 16-ply IM7/8552 laminate under "
                                "Nxy = 10 kN/m"), check_matlab=False)
r3 = design_modes.solve(spec_of(A[3][0]), check_matlab=False)       # proven infeasible (buckling)
for r, name in ((r1, "min_compliance"), (r2, "max_bending D66"), (r3, "max_bending D11 infeasible")):
    for lang in ("en", "vi"):
        pre, _ = design_modes.prebuilt_explanation(r, lang)
        iss = design_modes.explanation_issues(pre, r)
        check(not iss, f"D pre-built {name} ({lang}) passes {iss}")
cases = [
    (r1, f"The in-plane compliance of the design is {r1['compliance'] * 1.3:.5g} N/m.", "wrong number"),
    (r1, f"The strength reserve factor is {r1['compliance']:.5g}.", "number with the name of another quantity"),
    (r1, "The design does not meet the safety factor.", "false verdict"),
    (r2, f"The bending stiffness D11 is {r2['compliance']:.5g} N/m.", "compliance called a bending stiffness"),
    (r2, f"The twisting stiffness D66 is {r2['D66'] * 0.8:.5g} N·m.", "wrong D66"),
    (r3, "The design meets the safety factor.", "false verdict (infeasible design)"),
]
for r, text, what in cases:
    iss = design_modes.explanation_issues(text, r)
    check(bool(iss), f"D caught ({what}): '{text}' -> {iss[:1]}")
ok_text = (f"The twisting stiffness D66 of this design is {r2['D66']:.5g} N·m and its buckling load factor is "
           f"{r2['lambda_16x16']:.4g}.")
check(not design_modes.explanation_issues(ok_text, r2), f"D correct sentence passes: '{ok_text}'")
r_np = dict(r2, status4="feasible_not_proven")
iss = design_modes.explanation_issues("This laminate is the proven optimum.", r_np)
check(any("not proven" in x for x in iss), f"D 'proven optimum' of a result not proven caught: {iss[:1]}")

# ------------------------------------------------------------------------- E RAG near-name suggestion (task 5)
nb = rag.name_boost
check(nb("What is the tensile strength Xt of AS4/8552-1?", "AS4/8552") == 0.5,
      "E AS4/8552-1: partial score of AS4/8552 is 0.50 ('8552-1' gives '8552')")
check(nb("What is the tensile strength Xt of AS4/8552?", "AS4/8552") == 1.0, "E full name AS4/8552: 1.00")
check("AS4/8552" not in rag.exact_materials("What is the tensile strength Xt of AS4/8552-1?"),
      "E AS4/8552-1 is not the exact name AS4/8552 (no number given)")
check(nb("What is the Young's modulus E1 of T3000/5208?", "T300/5208") == 0.25,
      "E T3000/5208: T300/5208 still 0.25 (5208 only, 't300' not inside 'T3000')")
check(nb("What is the tensile strength Xt of AS4/8552-1?", "AS4/3501-6") == 0.25,
      "E AS4/8552-1: AS4/3501-6 still 0.25")
print(f"   (data {'v2' if dataset.V2 else 'v1'})")

n_ok = sum(RESULTS)
print(f"{n_ok}/{len(RESULTS)} checks passed")
print("ALL PASS" if n_ok == len(RESULTS) else f"FAILED: {len(RESULTS) - n_ok} check(s)")
sys.exit(0 if n_ok == len(RESULTS) else 1)
