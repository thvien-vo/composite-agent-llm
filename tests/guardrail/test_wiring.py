"""
The comparison rule is wired into the three places where the LLM writes numbers (no real LLM call, no MATLAB):
  analysis  llm.explanation_issues / llm.explain_checked
  design    design.design_explanation_issues / design.explain_design (threshold = required safety factor)
  question  rag.answer (problems of the answer)
and a false comparison goes through the existing flow: one retry, then the Python text.
The LLM is replaced by a fake one that returns given texts in order.
Run: venv\\Scripts\\python.exe tests\\guardrail\\test_wiring.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "python"))
os.chdir(os.path.join(ROOT, "python"))

import design   # noqa: E402
import llm      # noqa: E402
import rag      # noqa: E402
from test_explain_checks import fake_result   # noqa: E402

FAILS = []


def check(ok, msg):
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        FAILS.append(msg)


def fake_llm(*answers):
    it = iter(answers)
    return lambda prompt, backend=None, **kw: next(it)


def analysis():
    data = fake_result("P1")       # max FI 0.002381, sigma2 0.1518 MPa vs Yt 63.76 MPa, SF 420.0, SAFE
    wrong = "The transverse stress of 0.1518 MPa exceeds the transverse tensile strength Yt of 63.76 MPa."
    right = "The transverse stress of 0.1518 MPa is far below the transverse tensile strength Yt of 63.76 MPa."
    iss = llm.explanation_issues(wrong, *data)
    check(any("comparison" in x for x in iss), f"analysis: false comparison flagged: {iss}")
    iss = llm.explanation_issues(right, *data)
    check(not iss, f"analysis: true comparison passes: {iss}")
    llm.ask_llm, keep = fake_llm(wrong, wrong), llm.ask_llm
    text, info = llm.explain_checked(*data, backend="ollama")
    check(info["source"] == "prebuilt" and not info.get("prebuilt_self_check"),
          f"analysis: wrong twice -> pre-built Python text ({info['source']})")
    llm.ask_llm = fake_llm(wrong, right)
    text, info = llm.explain_checked(*data, backend="ollama")
    check(info["source"] == "llm-retry", f"analysis: wrong then right -> retry text ({info['source']})")
    llm.ask_llm = keep


def design_branch():
    r = design.solve(design.build_spec({"material_name": "IM7/8552", "material": "CFRP", "loads": []},
                                       "Design the lightest IM7/8552 laminate for Nx = -10 kN/m."), check_matlab=False)
    m, sf = r["margin"], r["spec"]["safety_factor"]
    assert m > sf
    wrong = f"The safety margin is {m:.4g}, which is less than the required safety factor of {sf:g}."
    wrong2 = f"The safety margin {m:.4g} is below the required safety factor."        # threshold not written
    right = f"The safety margin is {m:.4g}, which exceeds the required safety factor of {sf:g}."
    for t in (wrong, wrong2):
        iss = design.design_explanation_issues(t, r)
        check(any("comparison" in x for x in iss), f"design: flagged '{t}': {iss}")
    iss = design.design_explanation_issues(right, r)
    check(not iss, f"design: true comparison passes: {iss}")
    keep = llm.ask_llm
    llm.ask_llm = fake_llm(wrong, wrong)
    text, info = design.explain_design(r, backend="ollama")
    check(info["source"] == "prebuilt" and not info.get("prebuilt_self_check"),
          f"design: wrong twice -> pre-built Python text ({info['source']})")
    llm.ask_llm = fake_llm(wrong, right)
    text, info = design.explain_design(r, backend="ollama")
    check(info["source"] == "llm-retry", f"design: wrong then right -> retry text ({info['source']})")
    llm.ask_llm = keep


def question():
    q = "Compare the longitudinal tensile strength Xt of IM7/8552 and AS4/8552."
    wrong = ("IM7/8552 has a lower Xt (2212 MPa, NCAMP NCP-RP-2009-028) than AS4/8552 (1928 MPa, NCAMP "
             "NCP-RP-2010-008).")
    right = ("IM7/8552 has a higher Xt (2212 MPa, NCAMP NCP-RP-2009-028) than AS4/8552 (1928 MPa, NCAMP "
             "NCP-RP-2010-008).")
    keep = rag.ask_llm
    rag.ask_llm = fake_llm(wrong, wrong)
    res = rag.answer(q, backend="ollama", show_context=False)
    check(res["source"] == "prebuilt" and any("comparison" in x for x in res["citation_issues"]),
          f"question: false comparison flagged, then Python answer ({res['source']}, {res['citation_issues']})")
    rag.ask_llm = fake_llm(right)
    res = rag.answer(q, backend="ollama", show_context=False)
    check(res["source"] == "llm" and not res["citation_issues"],
          f"question: true comparison passes ({res['source']}, {res['citation_issues']})")
    rag.ask_llm = keep


if __name__ == "__main__":
    analysis()
    design_branch()
    question()
    print("ALL PASS" if not FAILS else f"FAILED: {len(FAILS)}")
    sys.exit(1 if FAILS else 0)
