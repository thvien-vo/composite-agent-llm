"""
test_design_checks.py - deterministic checks of the design function (no LLM call):
  1. request classifier: the 44 old analysis problems, the 18 RAG questions and the design requests;
  2. reading of the design requests by Python alone (LLM answer empty): hand-written specification or refusal;
  3. LLM values checked against the text (the text wins, values not written in the text are ignored);
  4. checks of the design explanation: wrong sentences are caught (some are real gemma3 outputs), correct ones and
     the pre-built explanations (English, Vietnamese) pass.
Run:  python test_design_checks.py   -> ALL PASS
"""
import sys

import benchmark_design as BD
import benchmark_llm
import benchmark_rag
import design
import design_cases
import llm
import router

EMPTY = {"fibre_words": "", "material_name": "", "material": "NONE", "loads": [], "safety_factor": 0,
         "ply_thickness": {"value": 0, "unit": "mm"}, "plate_a": {"value": 0, "unit": "m"},
         "plate_b": {"value": 0, "unit": "m"}, "ply_count": 0, "ply_count_min": 0, "ply_count_max": 0,
         "objective_words": "", "shear_direction": "", "angles": []}
FAIL = []


def check(ok, msg):
    if not ok:
        FAIL.append(msg)
        print("  FAIL", msg)


def classifier():
    items = [(n, t, "analysis") for n, t, e in benchmark_llm.SETS["old28"] + benchmark_llm.NEW]
    items += [(q[0], q[1], "question") for k in benchmark_rag.SETS for q in benchmark_rag.SETS[k]]
    for n, t, e in design_cases.CASES:
        cid = n.split()[0]
        if cid != "DS20":                       # DS20 needs the LLM to confirm a weak wording
            items.append((n, t, "refused" if cid == "DS19" else "design"))
    for n, t, want in items:
        try:
            got = router.classify(t, use_llm=False)[0]
        except router.UnclearRequest:
            got = "refused"
        check(got == want, f"classify {n.split()[0]}: {got} (expected {want})")
    text20 = next(t for n, t, e in design_cases.CASES if n.startswith("DS20"))
    try:
        got = router.classify(text20, use_llm=False)[0]
    except router.UnclearRequest:
        got = "refused"
    check(got == "refused", "DS20 without the LLM must not be classified by the rules alone")
    print(f"classifier: {len(items) + 1} requests checked")


def reading():
    for n, t, e in design_cases.CASES:
        cid = n.split()[0]
        if cid == "DS19":
            continue                             # refused by the classifier already
        try:
            spec = design.build_spec(dict(EMPTY), t)
            bad = BD.compare_spec(spec, e["spec"]) if e["kind"] == "design" else ["should be refused"]
        except (design.DesignRefusal, llm.AmbiguousTextError) as err:
            bad = [] if e["kind"] == "refuse" else [f"refused: {err}"]
        check(not bad, f"read {cid}: {bad}")
    print("reading: design requests read by Python alone")


def llm_values():
    text = "Design the lightest AS4/8552 laminate for Nx = -40 kN/m, safety factor 2, with 0.15 mm plies."
    raw = dict(EMPTY, material_name="AS4/8552", material="CFRP", safety_factor=3,
               ply_thickness={"value": 0.2, "unit": "mm"}, loads=[{"name": "Nx", "value": -40, "unit": "kN/m"}])
    spec = design.build_spec(raw, text)
    check(spec.safety_factor == 2.0 and abs(spec.ply_thickness - 0.15e-3) < 1e-12 and spec.loads["Nx"] == -40e3,
          f"text must win over the LLM: {spec}")
    check(any("safety factor" in x and "using the text" in x for x in spec.notes), "note for the safety factor")
    text = "Design the lightest carbon/epoxy laminate for Ny = 30 kN/m on a panel that measures 600 by 400 mm."
    raw = dict(EMPTY, material="CFRP", plate_a={"value": 600, "unit": "mm"}, plate_b={"value": 400, "unit": "mm"},
               loads=[{"name": "Ny", "value": 30, "unit": "kN/m"}])
    spec = design.build_spec(raw, text)
    check((spec.a, spec.b) == (0.6, 0.4), f"plate read by the LLM and written in the text: {spec.a}, {spec.b}")
    raw = dict(raw, plate_a={"value": 0.8, "unit": "m"})
    spec = design.build_spec(raw, text)
    check(spec.a == 0.5 and any("not written in the text" in x for x in spec.notes),
          f"a value that is not in the text is ignored: {spec.a}")
    try:
        design.build_spec(dict(EMPTY, material="CFRP"), "Design a CFRP laminate with Nx = 20 kN/m at 80 °C.")
        ok = True
    except design.DesignRefusal:
        ok = False
    check(ok, "a temperature in °C is not a ply angle")
    # gemma3, 30/10/2026 (demo request 2): the plate size "0,5 m" copied as the ply thickness -> ignored, default
    text = "Thiết kế tấm carbon/epoxy nhẹ nhất chịu nén Nx = -20 kN/m, tấm 0,5 m × 0,5 m."
    spec = design.build_spec(dict(EMPTY, material="CFRP", ply_thickness={"value": 0.5, "unit": "m"}), text)
    check(abs(spec.ply_thickness - 0.125e-3) < 1e-15 and (spec.a, spec.b) == (0.5, 0.5)
          and any("not a plausible ply thickness" in x for x in spec.notes), f"implausible LLM thickness: {spec}")
    # gemma3, 30/10/2026: "at most 24 plies" copied as a fixed ply count -> the text (a limit) wins
    text = ("Design the lightest IM7/8552 laminate with at most 24 plies for Nx = 2000 kN/m and Ny = 1000 kN/m.")
    spec = design.build_spec(dict(EMPTY, material_name="IM7/8552", material="CFRP", ply_count=24), text)
    check((spec.n_min, spec.n_max, spec.objective) == (8, 24, "min_plies"), f"ply limit, not fixed: {spec}")
    # the quasi-isotropic laminate of the comparison meets the same ply-count limits (no negative saving)
    r = design.solve(design.build_spec(dict(EMPTY), "Lightest T700GC/TC1225 laminate with between 16 and 40 plies "
                                                    "for Nx = 300 kN/m, Ny = 150 kN/m."), check_matlab=False)
    check(r["quasi_isotropic"]["n"] >= 16 and r["reduction_pct"] >= 0, f"QI within the ply range: {r['quasi_isotropic']}")
    print("LLM values: checked against the text")


def explanations():
    def solved(text):
        return design.solve(design.build_spec(dict(EMPTY), text), check_matlab=False)

    proven = solved("Design the lightest IM7/8552 laminate for Nx = -10 kN/m.")
    best = solved("Design an IM7/8552 laminate for Nxy = 80 kN/m.")
    infeasible = solved("Design the lightest IM7/8552 laminate with at most 24 plies for Nx = 2000 kN/m and "
                        "Ny = 1000 kN/m.")
    check(proven["search"]["proven"] and proven["feasible"], "proven case")
    check(not best["search"]["proven"] and best["feasible"], "best-found case")
    check(infeasible["search"]["proven"] and not infeasible["feasible"], "proven infeasible case")
    for r in (proven, best, infeasible):
        for lang in ("en", "vi"):
            text, _ = design.prebuilt_explanation(r, lang)
            issues = design.design_explanation_issues(text, r)
            check(not issues, f"pre-built {lang} {r['notation']} must pass: {issues}\n    {text}")
    n, m = best["n_plies"], best["margin"]
    qi, red = best["quasi_isotropic"]["n"], best["reduction_pct"]
    rf = best["rf"]
    wrong = [  # (text, why it is wrong)
        (f"Notably, a quasi-isotropic laminate needing {qi} plies would have provided {red:.1f} % fewer plies than "
         "this design.", "comparison the wrong way round (real gemma3 output, 30/10/2026)"),
        (f"Tấm tựa đẳng hướng {qi} lớp có ít hơn {red:.1f} % số lớp so với thiết kế này.", "wrong way round (VI)"),
        (f"The stacking sequence has {n} plies and is the proven global optimum.", "claims a proof"),
        (f"The safety margin of {m:.4g} is governed by Tsai-Wu.", "wrong governing criterion"),
        (f"The design has {n} plies and does not meet the safety factor.", "wrong verdict"),
        (f"The laminate needs {rf['tsai_wu']:.4g} plies.", "reserve factor called a ply count"),
        ("The laminate has 77 plies.", "number not in the data"),
        (f"Thiết kế có {n} lớp, biên an toàn {m:.4g} và đã được chứng minh là tối ưu.", "claims a proof (VI)"),
    ]
    for text, why in wrong:
        check(bool(design.design_explanation_issues(text, best)), f"should be flagged ({why}): {text}")
    right = [
        f"The stacking sequence {best['notation']} has {n} plies; it is the best design found, not proven optimal.",
        f"The safety margin is {m:.4g}, governed by buckling, so the design meets the required safety factor of 1.5.",
        f"The buckling load factor is {rf['buckling']:.4g} and the Tsai-Wu reserve factor is {rf['tsai_wu']:.4g}.",
        f"This design has {red:.1f} % fewer plies than the smallest quasi-isotropic laminate ({qi} plies).",
        f"Thiết kế này có ít hơn {red:.1f} % số lớp so với tấm tựa đẳng hướng nhỏ nhất ({qi} lớp).",
        f"Biên an toàn là {m:.4g}, do mất ổn định quyết định; kết quả chưa được chứng minh là tối ưu.",
    ]
    for text in right:
        issues = design.design_explanation_issues(text, best)
        check(not issues, f"should pass: {text}\n    {issues}")
    t = (f"The lightest design found has {infeasible['n_plies']} plies, but its margin of "
         f"{infeasible['margin']:.4g} meets the safety factor.")
    check(bool(design.design_explanation_issues(t, infeasible)), "infeasible design called acceptable")
    # found in the gemma3 run of 30/10/2026: a correct negation, a ply count named after the number, the shear check
    t = (f"The Max Stress and Tsai-Wu reserve factors are {infeasible['rf']['max_stress']:.4g} and "
         f"{infeasible['rf']['tsai_wu']:.4g}, but neither meets the required safety factor of 1.5.")
    check(not design.design_explanation_issues(t, infeasible), "'neither meets' is a negation")
    t = f"The smallest quasi-isotropic laminate needed to achieve the same safety factor is {qi} plies."
    check(not design.design_explanation_issues(t, best), "'... is 32 plies' names a ply count")
    one = solved("Optimise the stacking sequence of an IM7/8552 plate for Nxy = 60 kN/m; the shear always acts in "
                 "the positive direction.")
    check(bool(design.design_explanation_issues("Shear checking was not checked in either direction.", one)),
          "the shear WAS checked (given sign)")
    check(bool(design.design_explanation_issues("The shear was checked in both directions.", one)),
          "one-direction case described as both directions")
    check(bool(design.design_explanation_issues("The shear was checked in one direction only.", best)),
          "both-direction case described as one direction")
    check(not design.design_explanation_issues("The shear was checked for the given sign only.", one),
          "correct one-direction sentence")
    # gemma3, 30/10/2026: "a load multiplier of X" is the meaning of a reserve factor, not a load
    t = f"The governing criterion is buckling, which at a load multiplier of {m:.4g} gives the margin."
    check(not design.design_explanation_issues(t, best), "'load multiplier' names a reserve factor")
    # gpt-oss-120b (Hugging Face), 30/10/2026: data copied as "name = value"; a report number is not a quantity
    fixed = solved("Which 24-ply IM7/8552 laminate has the largest safety margin under Nx = -100 kN/m and "
                   "Nxy = 30 kN/m?")
    check(fixed["search"]["proven"] and not fixed["feasible"], "fixed ply count, proven largest margin < SF")
    t = (f"The safety margin = {fixed['margin']:.4f} is below the required safety factor = 1.5, and therefore "
         "design meets the safety factor = NO.")
    check(not design.design_explanation_issues(t, fixed), "'meets the safety factor = NO' is a negation")
    t = ("The ply properties are measured (measured: NCAMP NCP-RP-2009-028 Rev B, p.37) and the laminate has "
         f"{proven['n_plies']} plies.")
    check(not design.design_explanation_issues(t, proven), "a report number is not a quantity")
    text, _ = design.prebuilt_explanation(fixed, "en")
    check("largest safety margin for 24 plies" in text and not design.design_explanation_issues(text, fixed),
          f"fixed ply count: status and pre-built text\n    {text}")
    # gemma3, 30/10/2026 (DS6): the design's margin given to the quasi-isotropic laminate
    t = (f"A quasi-isotropic laminate with {fixed['quasi_isotropic']['n']} plies ([0/45/-45/90]ns) would have achieved "
         f"a safety margin of {fixed['margin']:.4f}.")
    check(bool(design.design_explanation_issues(t, fixed)), "design margin attributed to the quasi-isotropic laminate")
    t = (f"The safety margin is {m:.4g}; this design has {red:.1f} % fewer plies than the smallest quasi-isotropic "
         f"laminate ({qi} plies).")
    check(not design.design_explanation_issues(t, best), "margin before the quasi-isotropic comparison is fine")
    print("explanations: wrong sentences caught, correct ones and pre-built texts pass")


def stiffness():
    """Stiffest-laminate mode (objective max_stiffness, autorun 09/12/2026, formulation awaiting approval):
    reading by Python alone, the result against stiffness_step2/results.csv, the explanation checks."""
    def spec_of(text):
        return design.build_spec(dict(EMPTY), text)

    cases = [  # (text, objective, n_min, n_max, ply thickness)
        ("Design the stiffest IM7/8552 laminate with 24 plies for Nxy = 40 kN/m", "max_stiffness", 24, 24, 0.125e-3),
        ("Thiết kế tấm IM7/8552 cứng nhất 24 lớp chịu Nxy = 40 kN/m.", "max_stiffness", 24, 24, 0.125e-3),
        ("Design the stiffest IM7/8552 laminate for Nx = -10 kN/m.", "max_stiffness", 8, 64, 0.125e-3),
        ("Design the stiffest IM7/8552 laminate with 40 plies of 0.18288 mm for Nxy = 300 kN/m.", "max_stiffness", 40,
         40, 0.18288e-3),
        ("Find the stiffest IM7/8552 laminate with a fixed laminate thickness of 3 mm for Nx = -10 kN/m.",
         "max_stiffness", 24, 24, 0.125e-3),
        ("Thiết kế tấm IM7/8552 cứng nhất có độ dày cố định 3 mm chịu Nx = -10 kN/m.", "max_stiffness", 24, 24,
         0.125e-3),
        ("Design the IM7/8552 laminate with the maximum buckling load for Nx = -10 kN/m.", "max_stiffness", 8, 64,
         0.125e-3),
        # ambiguous: two objectives -> the default (lightest) is kept, with a note
        ("Design the lightest and stiffest IM7/8552 laminate for Nx = -10 kN/m.", "min_plies", 8, 64, 0.125e-3),
        # a fixed ply count without objective words: the default (largest margin) is kept, with a note
        ("Design a 24-ply IM7/8552 laminate for Nx = -10 kN/m.", "max_margin", 24, 24, 0.125e-3),
    ]
    for text, obj, n0, n1, t in cases:
        try:
            s = spec_of(text)
            got = (s.objective, s.n_min, s.n_max, round(s.ply_thickness, 12))
            ok = got == (obj, n0, n1, round(t, 12)) and any("mode" in n for n in s.notes)
        except design.DesignRefusal as e:
            got, ok = f"refused: {e}", False
        check(ok, f"stiffest reading '{text[:60]}': {got}")
    for text in ("Design the stiffest IM7/8552 laminate between 16 and 32 plies for Nx = -10 kN/m.",
                 "Design the stiffest IM7/8552 laminate with 25 plies for Nx = -10 kN/m.",
                 "Design the stiffest IM7/8552 laminate with a fixed laminate thickness of 3.1 mm for Nx = -10 kN/m.",
                 "Design the stiffest IM7/8552 laminate with 24 plies and a laminate thickness of 4 mm for "
                 "Nx = -10 kN/m.",
                 "Design the IM7/8552 laminate with the highest natural frequency for Nx = -10 kN/m."):
        try:
            spec_of(text)
            ok = False
        except design.DesignRefusal:
            ok = True
        check(ok, f"stiffest request refused: '{text[:70]}'")
    for text in ("Which material is the stiffest?", "Vật liệu nào cứng nhất?"):
        check(router.classify(text, use_llm=False)[0] == "question", f"'{text}' stays a material question")
    # C3, t = 0.125 mm, N = 24 (stiffness_step2/results.csv): proven, [45/-45_2/45/-45/45_2/-45/0_2/90_2]s,
    # lambda 16x16 = 3.0072528654121404, +26.2 % vs the quasi-isotropic laminate with 24 plies
    r = design.solve(spec_of("Design the stiffest IM7/8552 laminate with 24 plies for Nx = -10 kN/m."),
                     check_matlab=False)
    check(r["notation"] == "[45/-45_2/45/-45/45_2/-45/0_2/90_2]s" and r["search"]["proven"]
          and abs(r["lambda_16x16"] - 3.0072528654121404) <= 1e-9 * 3.0072528654121404
          and f"{r['vs_qi_pct']:.1f}" == "26.2", f"C3 N24 as in results.csv: {r['notation']} {r['lambda_16x16']}")
    # C2, t = 0.18288 mm, N = 24 (tension only: smallest compliance): [0_4/45/0_3/90/-45/90_2]s, c = 2892.748 N/m
    rc = design.solve(spec_of("Design the stiffest IM7/8552 laminate with 24 plies of 0.18288 mm for Nx = 1000 kN/m "
                              "and Ny = 500 kN/m."), check_matlab=False)
    check(rc["kind"] == "compliance" and rc["notation"] == "[0_4/45/0_3/90/-45/90_2]s"
          and abs(rc["compliance"] - 2892.7482548776647) <= 1e-6 * 2892.7482548776647,
          f"C2 N24 t0.18288 as in results.csv: {rc['notation']} {rc['compliance']}")
    for res in (r, rc):
        for lang in ("en", "vi"):
            text, _ = design.prebuilt_explanation(res, lang)
            issues = design.design_explanation_issues(text, res)
            check(not issues, f"pre-built stiffest {lang} {res['notation']} must pass: {issues}\n    {text}")
    lam, pct, q = r["lambda_16x16"], r["vs_qi_pct"], r["qi_same_n"]
    good = [f"The buckling load factor is {lam:.4g}, which exceeds the required safety factor of 1.5.",
            f"The buckling load factor is {pct:.1f} % higher than that of the quasi-isotropic laminate "
            f"{q['notation']} with the same number of plies ({q['lambda_16x16']:.4g})."]
    for t in good:
        check(not design.design_explanation_issues(t, r), f"correct stiffest sentence passes: {t} "
              f"{design.design_explanation_issues(t, r)}")
    wrong = [f"The buckling load factor {lam:.4g} is below the required safety factor of 1.5.",
             f"The buckling load factor is {lam * 1.1:.4g}.",
             f"The strength reserve factor is {r['strength_margin']:.4g}, so the design does not meet the safety "
             "factor.",
             f"The buckling load factor of {lam:.4g} is lower than the quasi-isotropic laminate's "
             f"{q['lambda_16x16']:.4g}."]
    for t in wrong:
        check(bool(design.design_explanation_issues(t, r)), f"wrong stiffest sentence caught: {t}")
    print("stiffest laminate: reading, results.csv values, explanation checks")


def json_retry():
    """An answer that is not valid JSON is asked again once (fake LLM; seen with a Hugging Face provider, 09/12/2026:
    the reply stopped in the middle of the object), twice -> a clear refusal."""
    import json as _json
    good = _json.dumps(dict(EMPTY, material_name="IM7/8552", material="CFRP", objective_words="stiffest",
                            loads=[{"name": "Nx", "value": -10, "unit": "kN/m"}], ply_count=24))
    text = "Design the stiffest IM7/8552 laminate with 24 plies for Nx = -10 kN/m."
    real = llm.ask_llm
    try:
        replies = iter(['{\n  "angles": [],\n  "plate_a":      \n\n   ', good])
        llm.ask_llm = lambda *a, **k: next(replies)
        spec = design.parse_design(text)
        check(spec.objective == "max_stiffness" and spec.n_min == 24, f"invalid JSON then valid -> read: {spec}")
        replies = iter(["no json here", '{"a": 1,,}'])
        llm.ask_llm = lambda *a, **k: next(replies)
        try:
            design.parse_design(text)
            ok = False
        except design.DesignRefusal as e:
            ok = "valid JSON twice" in str(e)
        check(ok, "invalid JSON twice -> refusal")
        # a reply cut off under the JSON schema (gpt-oss-120b through the Hugging Face router, 12/12/2026: the object
        # broke off into whitespace up to the token limit): the one retry is sent without the schema, in the design
        # of the earlier rules and in the modes of round 3 (design_modes.parse); the values are still checked
        cut = '{\n  "fibre_words": "",\n  "material": "CFRP",\n  "ply_thickness":' + " " * 3000
        mode_text = "Design the laminate with the highest in-plane stiffness, 16 plies, IM7/8552, Nx = 500 N/mm"
        mode_good = _json.dumps(dict(EMPTY, material_name="IM7/8552", material="CFRP", ply_count=16,
                                     loads=[{"name": "Nx", "value": 500, "unit": "N/mm"}], mode="min_compliance",
                                     bending_direction="", pareto_objectives=[], material_names=[],
                                     material_filter="", exclude_datasheet=False))
        import design_modes
        for t, reply, schema, want in ((text, good, design.DESIGN_SCHEMA, "max_stiffness"),
                                       (mode_text, mode_good, design_modes.SCHEMA, "min_compliance")):
            replies, schemas = iter([cut, reply]), []
            llm.ask_llm = lambda *a, **k: schemas.append(k.get("json_schema")) or next(replies)
            spec = design.parse_design(t)
            check(spec.objective == want and "invalid_json" in design.LAST_DESIGN["attempts"][0],
                  f"cut JSON then valid JSON ({want}) -> read: {spec.objective}")
            check(len(schemas) == 2 and schemas[0] is schema and schemas[1] is None,
                  f"cut JSON ({want}): the one retry is sent without the JSON schema: "
                  f"{[None if s is None else 'schema' for s in schemas]}")
            replies, schemas = iter([cut, cut]), []
            try:
                design.parse_design(t)
                ok = False
            except design.DesignRefusal as e:
                ok = "valid JSON twice" in str(e)
            check(ok and len(schemas) == 2, f"cut JSON twice ({want}) -> refusal after one retry ({len(schemas)} calls)")
        # the retry without the schema still goes through the checks of Python: a load that is not in the text is
        # ignored and the value of the text is used (as with the schema)
        bad = _json.dumps(dict(EMPTY, material_name="IM7/8552", material="CFRP", objective_words="stiffest",
                               loads=[{"name": "Nx", "value": -99, "unit": "kN/m"}], ply_count=24))
        replies, schemas = iter([cut, bad]), []
        spec = design.parse_design(text)
        check(spec.loads["Nx"] == -10e3 and any("-99" in n and "ignored" in n for n in spec.notes)
              and schemas[1] is None, f"cut JSON then a load not in the text -> the text value: {spec.loads}")
    finally:
        llm.ask_llm = real
    # lengths as a bare number or a string (provider without schema enforcement): no crash, unit from the text
    text = "Design the stiffest IM7/8552 laminate with 24 plies for Nx = -10 kN/m, ply thickness 0.18288 mm."
    for v in (0.18288, "0.18288 mm", "0.18288"):
        try:
            spec = design.build_spec(dict(EMPTY, material="CFRP", material_name="IM7/8552", ply_thickness=v), text)
            ok = abs(spec.ply_thickness - 0.18288e-3) <= 1e-15
        except Exception as e:     # noqa: BLE001
            ok, spec = False, f"{type(e).__name__}: {e}"
        check(ok, f"ply thickness {v!r} from the LLM: {getattr(spec, 'ply_thickness', spec)}")
    spec = design.build_spec(dict(EMPTY, material="CFRP", plate_a=0.6, plate_b="0.4 m"),
                             "Design the lightest carbon/epoxy laminate for Ny = 30 kN/m.")
    check((spec.a, spec.b) == (0.5, 0.5), f"plate size not written in the text is not used: {spec.a}, {spec.b}")
    # status text: "proven" only for what was proven (8x8 optimum; 16x16 best only when the top-k rule is met)
    for ex, want in (({"k_rule_met": True, "best_differs": False}, "also the best by the 16x16"),
                     ({"k_rule_met": False, "best_differs": False}, "not proven best by the 16x16"),
                     ({"k_rule_met": True, "best_differs": True}, "proven optimum by the 16x16"),
                     ({"k_rule_met": False, "best_differs": True}, "not proven optimal")):
        got = design.stiffness_status_text({"search": {"proven": True, "status": "optimal", "exact": ex},
                                            "kind": "lambda"})
        check(want in got and (ex["k_rule_met"] or "not proven" in got), f"status {ex}: {got}")
    # router confirmation answered with another key (provider without schema enforcement)
    for reply, want in (('{"kind": "design"}', "design"), ('{"type": "design"}', "design"),
                        ('{"answer": "unclear"}', "unclear"), ('{"a": "design", "b": "analysis"}', None),
                        ('{"type": "yes"}', None)):
        check(router.confirm_kind(reply) == want, f"router confirmation {reply} -> {router.confirm_kind(reply)!r}")
    print("JSON retry: checked with a fake LLM; lengths without the schema object read safely")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    classifier()
    reading()
    llm_values()
    explanations()
    stiffness()
    json_retry()
    print("ALL PASS" if not FAIL else f"{len(FAIL)} PROBLEM(S)")
    sys.exit(1 if FAIL else 0)
