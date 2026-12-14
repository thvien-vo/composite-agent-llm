"""
Checks of the material_compare mode (python/material_compare.py, python/design_modes.py), no LLM:
  A restrictions read from the text (named materials, carbon/epoxy, data-sheet rows left out, unknown names)
  B candidates: every row of data v2 is included, excluded (missing data: the reason is listed) or filtered out;
    the included rows have a density and a cured ply thickness of the data (not derived)
  C INDEPENDENT answer: for 4 materials and a load whose lightest laminates have <= 16 plies, the number of plies of
    each material = the smallest N for which a valid sequence meets the constraints, found by enumerating every
    valid sequence (tests/opt_modes/brute.py) with the material's own CPT; mass = N x CPT x density; ranked by mass
  D total time limit: the materials not run in time get the status timeout_no_design and are not ranked
  E data v1 and a restriction that leaves no material: refused
  F guardrail of the explanation: the pre-built text passes; a number of another material or a wrong "lightest" is
    caught
  G 3 % rule: materials less than 3 % above the lightest kg/m^2 are marked "tied within data uncertainty (nominal
    CPT, source density)" (3.0 % exactly is not); an explanation that calls one material the lightest while others
    are tied is caught, one that says they are tied passes; a tie claimed for a material outside the group is caught
    (synthetic results, run with v1 and v2; the marks of the real comparisons of C and F are checked as well)
  H 3 % rule on a real comparison (Nxy = 5 kN/m, 5 named materials, every ply count checked by enumeration): four
    materials within 2.98 % of the lightest are tied, the fifth (14.7 %) is not; table, pre-built texts, guardrail
Run: venv\\Scripts\\python.exe tests\\opt_modes\\test_material_compare.py  (2 worker processes)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "python"))
sys.path.insert(0, HERE)

import dataset  # noqa: E402
import material_compare as mc  # noqa: E402

RESULTS = []


def check(ok, what):
    RESULTS.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + what, flush=True)


def _row(rank, name, n, cpt, rho, labels=()):
    return {"rank": rank, "name": name, "material": name, "n": n, "cpt_mm": cpt, "rho_gcm3": rho,
            "mass_kg_m2": n * cpt * rho, "thickness_mm": n * cpt, "strength_margin": 1.62 + 0.01 * rank,
            "margin": 1.55 + 0.01 * rank, "lam": 1.5 + 0.02 * rank, "labels": list(labels), "status": "proven_optimal",
            "notation": "[45/-45/0/90]s", "matlab": None}


def _result(ranked):
    return {"mode": "material_compare", "ranked": ranked, "not_ranked": [], "excluded": [("T300/5208", "missing density")],
            "filtered_out": [], "feasible": True,
            "compare": {"n_included": 17, "workers": 2, "total_time_limit": 300.0, "time_s": 12.0},
            "spec": {"safety_factor": 1.5, "loads": {"Nx": -300e3, "Nxy": 50e3}}}


def tie_marks_ok(ranked):
    """Independent definition of the 3 % rule: tied <=> (m - m1) / m1 < 0.03 and at least two materials are."""
    if not ranked:
        return True
    m1 = min(r["mass_kg_m2"] for r in ranked)
    within = [r for r in ranked if (r["mass_kg_m2"] - m1) / m1 < 0.03 - 1e-12]
    want = {id(r) for r in within} if len(within) >= 2 else set()
    return all((r.get("tie_note") == mc.TIE_NOTE) == (id(r) in want) for r in ranked)


def tie_checks():
    """G: the 3 % rule on synthetic results (no search)."""
    import contextlib
    import io
    import design_modes as dm
    issues = dm.explanation_issues
    n = 0
    # G1 marks: 2.9 % tied, 3.0 % exactly not tied (the rule is "less than 3 %"), 8 % not tied
    a = _row(1, "IM7/8552", 24, 0.131, 1.57)
    b = _row(2, "T700GC/TC1225", 24, 0.131, 1.57 * 1.029)
    c = _row(3, "AS4/8552", 24, 0.131, 1.57 * 1.03)
    d = _row(4, "IM7/BT250E-6", 24, 0.131, 1.57 * 1.08, labels=["discontinued"])
    rk = [a, b, c, d]
    group = mc.mark_ties(rk)
    check([x["name"] for x in group] == ["IM7/8552", "T700GC/TC1225"] and a["tie_note"] == b["tie_note"] == mc.TIE_NOTE
          and c["tie_note"] is None and d["tie_note"] is None and abs(b["above_lightest_pct"] - 2.9) < 1e-9
          and tie_marks_ok(rk), f"G1 marks: 2.9 % tied, 3.0 % and 8 % not ({[x['tie_note'] for x in rk]})")
    # G2 no other material within 3 %: nothing is marked, not even the lightest
    rk2 = [_row(1, "IM7/8552", 24, 0.131, 1.57), _row(2, "AS4/8552", 24, 0.131, 1.57 * 1.031),
           _row(3, "T700GC/TC1225", 24, 0.131, 1.57 * 1.2)]
    check(mc.mark_ties(rk2) == [] and all(x["tie_note"] is None for x in rk2) and tie_marks_ok(rk2),
          "G2 3.1 % above the lightest: no tie, nothing marked")
    # G3 equal masses (different N, CPT, density) are tied
    rk3 = [_row(1, "IM7/8552", 24, 0.125, 1.6), _row(2, "AS4/8552", 20, 0.15, 1.6)]
    check(len(mc.mark_ties(rk3)) == 2 and tie_marks_ok(rk3), "G3 equal masses: tied")
    n += 3
    r = _result(rk)
    # G4 the printed table marks the tied rows and says that no single material is the lightest
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        dm.print_compare(r)
    out = buf.getvalue()
    rows = [ln for ln in out.splitlines() if ln.strip()[:2].strip() in ("1", "2", "3", "4")]
    check(len(rows) == 4 and [mc.TIE_NOTE in ln for ln in rows] == [True, True, False, False]
          and "no single material is the lightest" in out, "G4 table: tie note on ranks 1-2 only, note under the table")
    n += 1
    # G5 the pre-built explanations say the tie and pass the guardrail
    for lang in ("en", "vi"):
        pre, _ = dm.prebuilt_explanation(r, lang)
        iss = issues(pre, r)
        ok = not iss and "The lightest laminate is made of" not in pre and "Vật liệu cho tấm nhẹ nhất là" not in pre
        ok = ok and (mc.TIE_NOTE in pre if lang == "en" else "ngang nhau" in pre)
        check(ok, f"G5 pre-built explanation with a tie ({lang}) says the tie and passes the guardrail {iss}")
        n += 1
    ma, mb = f"{a['mass_kg_m2']:.4g}", f"{b['mass_kg_m2']:.4g}"
    caught = "no single material is the lightest"
    # G6-G10 one material called the lightest while another is within 3 %: caught (EN, VI, "ranked first", rank 2)
    for wrong in [f"IM7/8552 gives the lightest laminate with 24 plies and {ma} kg/m².",
                  f"The lightest laminate is made of IM7/8552: 24 plies, mass per unit area {ma} kg/m².",
                  f"IM7/8552 cho tấm nhẹ nhất với 24 lớp và khối lượng {ma} kg/m².",
                  f"IM7/8552 is ranked first with {ma} kg/m².",
                  "T700GC/TC1225 gives the lightest laminate."]:
        iss = issues(wrong, r)
        check(any(caught in x for x in iss), f"G claim of a single lightest caught: '{wrong}'")
        n += 1
    # G11-G14 sentences that say the tie pass
    for good in ["IM7/8552 gives the lightest laminate, tied within data uncertainty with T700GC/TC1225.",
                 "IM7/8552 and T700GC/TC1225 are tied within data uncertainty for the lightest laminate.",
                 f"T700GC/TC1225 is tied with the lightest material within data uncertainty, "
                 f"{b['above_lightest_pct']:.1f} % above it.",
                 "IM7/8552 và T700GC/TC1225 ngang nhau trong phạm vi bất định của số liệu, nên không có vật liệu nhẹ "
                 "nhất duy nhất."]:
        iss = issues(good, r)
        check(not iss, f"G tie said, passes: '{good}' {iss}")
        n += 1
    # G15 a tie claimed for a material outside the group (3.0 % exactly) is caught
    wrong = "AS4/8552 is tied with the lightest material within data uncertainty."
    iss = issues(wrong, r)
    check(any("are less than 3 % above the lightest" in x for x in iss), f"G tie claimed outside the group caught: "
                                                                          f"'{wrong}' {iss}")
    n += 1
    # G16 the prompt asks for the tie when there is one
    pr = dm.explain_prompt(r, "en")
    check("- tie = 2 materials (IM7/8552, T700GC/TC1225)" in pr and "do not call any one of them the lightest" in pr,
          "G16 explanation prompt: 'tie' line and the rule")
    n += 1
    # G17-G20 without a tie (3.1 %): the earlier behaviour
    r2 = _result(rk2)
    pre, _ = dm.prebuilt_explanation(r2, "en")
    pr2 = dm.explain_prompt(r2, "en")
    check(pre.count("The lightest laminate is made of IM7/8552") == 1 and mc.TIE_NOTE not in pre and not issues(pre, r2)
          and "- tie =" not in pr2 and "tied" not in pr2, "G17 no tie: pre-built text and prompt as before")
    good = f"IM7/8552 gives the lightest laminate with 24 plies and {rk2[0]['mass_kg_m2']:.4g} kg/m²."
    iss = issues(good, r2)
    check(not iss, f"G18 no tie: '{good}' passes {iss}")
    wrong = "IM7/8552 and AS4/8552 are tied within data uncertainty."
    iss = issues(wrong, r2)
    check(any("no other material is less than 3 % above the lightest" in x for x in iss),
          f"G19 no tie: a claimed tie is caught: '{wrong}'")
    good = "AS4/8552 is heavier than the lightest material."
    iss = issues(good, r2)
    check(not iss, f"G20 'than the lightest' is a reference, not a claim: '{good}' {iss}")
    n += 4
    return n


def main():
    import brute
    import design
    import design_modes
    from optimization.stiffness import fixed_problem
    from test_exact_modes_helpers import raw_empty
    n_cases = tie_checks()
    if not dataset.V2:
        # ----------------------------------------------------------------- E data v1
        try:
            mc.candidates({})
            check(False, "E data v1: comparison refused")
        except mc.CompareRefusal as e:
            check(True, f"E data v1: comparison refused ({str(e)[:90]})")
        return

    # --------------------------------------------------------------------- A restrictions
    f = mc.read_filters("Compare IM7/8552, AS4/8552 and T700GC/TC1225 for Nx = -200 kN/m")
    check(f["named"] == ["IM7/8552", "AS4/8552", "T700GC/TC1225"] and not f["unknown_names"], f"A named: {f['named']}")
    f = mc.read_filters("Which carbon/epoxy material gives the lightest laminate for Nxy = 40 kN/m?")
    check(f["fibres"] == ["carbon"] and f["matrices"] == ["epoxy"] and not f["named"], f"A carbon/epoxy: {f}")
    f = mc.read_filters("Lightest material for Nx = -300 N/mm, exclude datasheet values")
    check(f["exclude_datasheet"] and not f["named"], "A data-sheet rows left out")
    f = mc.read_filters("so sánh vật liệu nhẹ nhất, chỉ sợi thủy tinh, cho tấm chịu Nxy = 40 kN/m")
    check(f["fibres"] == ["glass"], f"A Vietnamese glass fibre: {f['fibres']}")
    f = mc.read_filters("Compare XQ9/1234 and IM7/8552 for Nx = -100 kN/m")
    check(f["named"] == ["IM7/8552"] and f["unknown_names"] == ["XQ9/1234"], f"A unknown name listed: {f}")
    n_cases += 5

    # --------------------------------------------------------------------- B candidates
    c = mc.candidates({})
    exc = dict(c["excluded"])
    import materials
    n_rows = len(materials.table())
    check(all(i["rho_gcm3"] > 0 and i["cpt_mm"] > 0 for i in c["included"]) and len(c["included"]) >= 10,
          f"B {len(c['included'])} materials included, each with a density and a CPT of the data")
    want = {"T650/5250-5": "missing ply properties: S", "AS4/MTM45-1": "missing density",
            "T300/5208": "missing density and cured ply thickness (CPT)"}
    for name, reason in want.items():
        check(exc.get(name) == reason, f"B excluded {name}: '{exc.get(name)}'")
    check(len(c["included"]) + len(c["excluded"]) == n_rows, f"B every row included or excluded ({n_rows} rows)")
    ce = mc.candidates({"fibres": ["carbon"], "matrices": ["epoxy"]})
    check(all(i["fiber_class"] == "carbon" and i["matrix_family"] == "epoxy" for i in ce["included"])
          and len(ce["filtered_out"]) > 0, f"B carbon/epoxy: {len(ce['included'])} included, "
                                           f"{len(ce['filtered_out'])} filtered out")
    cd = mc.candidates({"exclude_datasheet": True})
    check(all(dataset.DATASHEET_LABEL not in i["labels"] for i in cd["included"])
          and len(cd["included"]) < len(c["included"]), f"B data-sheet rows left out: {len(cd['included'])} included")
    n_cases += 6

    # --------------------------------------------------------------------- C independent answer (<= 16 plies)
    names = ["IM7/8552", "AS4/3501-6", "T1100GC/TC380", "IM7/BT250E-6"]
    loads = {"Nxy": 8e3}
    res = mc.compare(loads, safety_factor=1.5, n_min=8, n_max=16, shear_both=True, filters={"named": names},
                     total_time_limit=240)
    ranked = res["ranked"]
    check(len(ranked) + len(res["not_ranked"]) == len(names), f"C {len(ranked)} ranked of {len(names)}")
    masses = [r["mass_kg_m2"] for r in ranked]
    check(masses == sorted(masses), f"C ranked by mass: {[round(m, 4) for m in masses]}")
    check(tie_marks_ok(ranked), "C 3 % tie marks: " + (", ".join(f"{r['material']} {r['above_lightest_pct']:.2f} %"
                                                                 + (" tied" if r["tie_note"] else "") for r in ranked)))
    infos = {i["material"]: i for i in mc.candidates({"named": names})["included"]}
    for r in ranked + res["not_ranked"]:
        info = infos[r["material"]]
        p, _ = mc._problem(info, **res["setup"])
        ref = brute.fewest_plies(p, list(range(8, 17, 2)))
        got = r.get("n") if r.get("feasible") else None
        mass_ok = got is None or abs(r["mass_kg_m2"] - got * info["cpt_mm"] * info["rho_gcm3"]) < 1e-12
        rules_ok = True
        if got:
            from optimization.rules import check_rules
            rules_ok = all(check_rules(r["full"], fixed_problem(p, got).rules).values())
        n_cases += 1
        check(got == ref and mass_ok and rules_ok and r["status"] == ("proven_optimal" if ref else "infeasible"),
              f"C {r['material']:14} N = {got} (enumeration {ref}), CPT {info['cpt_mm']} mm, density "
              f"{info['rho_gcm3']} g/cm3, {r.get('mass_kg_m2', float('nan')):.4f} kg/m2, status {r['status']}")

    # --------------------------------------------------------------------- D total time limit
    res_t = mc.compare({"Nx": -300e3, "Nxy": 50e3}, safety_factor=1.5, shear_both=True, filters={},
                       total_time_limit=3.0)
    st = [r["status"] for r in res_t["ranked"] + res_t["not_ranked"]]
    n_cases += 1
    check(all(s in ("proven_optimal", "feasible_not_proven", "infeasible", "timeout_no_design") for s in st)
          and st.count("timeout_no_design") >= 1 and all(r["status"] != "timeout_no_design" for r in res_t["ranked"]),
          f"D total limit 3 s: {st.count('timeout_no_design')} of {len(st)} timeout_no_design, "
          f"{len(res_t['ranked'])} ranked, {res_t['time_s']:.1f} s")

    # --------------------------------------------------------------------- E restriction that leaves no material
    try:
        mc.compare({"Nxy": 8e3}, filters={"fibres": ["aramid"], "matrices": ["bismaleimide"]})
        check(False, "E aramid/bismaleimide: refused")
    except mc.CompareRefusal as e:
        check(True, f"E aramid/bismaleimide: refused ({str(e)[:80]})")
    n_cases += 1

    # --------------------------------------------------------------------- F whole mode + guardrail
    text = "Compare IM7/8552, AS4/3501-6, T1100GC/TC380 and IM7/BT250E-6 for a shear load Nxy = 8 kN/m"
    spec = design_modes.build_mode_spec(raw_empty(), text, design_modes.detect(text))
    check(spec.mode == "material_compare" and spec.filters["named"] == names, f"F mode {spec.mode}, named "
                                                                              f"{spec.filters['named']}")
    r = design_modes.solve_compare(spec, check_matlab=False)
    check(tie_marks_ok(r["ranked"]) and r["compare"]["tied"] == [x["material"] for x in r["ranked"] if x["tie_note"]],
          f"F 3 % tie marks: tied {r['compare']['tied']}")
    for lang in ("en", "vi"):
        pre, _ = design_modes.prebuilt_explanation(r, lang)
        iss = design_modes.explanation_issues(pre, r)
        check(not iss, f"F pre-built explanation ({lang}) passes the guardrail {iss}")
    if len(r["ranked"]) >= 2:
        a, b = r["ranked"][0], r["ranked"][1]
        na, nb = a["name"].split(" (")[0], b["name"].split(" (")[0]
        good = f"{na} gives the lightest laminate with {a['n']} plies and {a['mass_kg_m2']:.4g} kg/m²."
        iss = design_modes.explanation_issues(good, r)
        check(not iss, f"F correct sentence passes: '{good}' {iss}")
        wrong = f"{na} has a mass per unit area of {b['mass_kg_m2']:.4g} kg/m²."
        iss = design_modes.explanation_issues(wrong, r)
        check(any("is not a value of" in x for x in iss), f"F number of another material caught: '{wrong}'")
        wrong = f"{nb} gives the lightest laminate."
        iss = design_modes.explanation_issues(wrong, r)
        check(any("the lightest material is" in x for x in iss), f"F wrong 'lightest' caught: '{wrong}'")
        good = f"The second lightest laminate is {nb} with {b['mass_kg_m2']:.4g} kg/m²."
        iss = design_modes.explanation_issues(good, r)
        check(not iss, f"F 'second lightest' of rank 2 passes: '{good}' {iss}")
        wrong = f"The third lightest laminate is {nb}."
        iss = design_modes.explanation_issues(wrong, r)
        check(any("its rank is 2" in x for x in iss), f"F wrong rank in words caught: '{wrong}'")
        lab = "discontinued" if "discontinued" not in a["labels"] else "typical datasheet value"
        wrong = f"{na} is {lab}."
        iss = design_modes.explanation_issues(wrong, r)
        check(any("the label" in x for x in iss), f"F label the material does not have caught: '{wrong}'")
    # --------------------------------------------------------------------- H 3 % rule on a real comparison
    import contextlib
    import io
    text = ("Compare AS4/3501-6, HTS40/MTM45-1, T1100GC/TC380, T700GC/TC1225 and IM7/8552 for a shear load "
            "Nxy = 5 kN/m")
    names = ["AS4/3501-6", "HTS40/MTM45-1", "T1100GC/TC380", "T700GC/TC1225", "IM7/8552"]
    spec = design_modes.build_mode_spec(raw_empty(), text, design_modes.detect(text))
    r = design_modes.solve_compare(spec, check_matlab=False)
    rk = r["ranked"]
    infos = {i["material"]: i for i in mc.candidates({"named": names})["included"]}
    enum = {}
    for x in rk:
        p, _ = mc._problem(infos[x["material"]], **r["compare"]["setup"])
        enum[x["material"]] = brute.fewest_plies(p, list(range(8, 17, 2)))
    check(sorted(spec.filters["named"]) == sorted(names) and len(rk) == 5
          and all(x["status"] == "proven_optimal" and x["n"] == enum[x["material"]] for x in rk),
          "H ply counts = enumeration: " + ", ".join(f"{x['material']} {x['n']} ({enum[x['material']]})" for x in rk))
    tied = [x for x in rk if x["tie_note"]]
    check(tie_marks_ok(rk) and len(tied) == 4 and rk[4]["tie_note"] is None and 2.9 < tied[-1]["above_lightest_pct"] < 3,
          "H tied: " + ", ".join(f"{x['material']} +{x['above_lightest_pct']:.2f} %" + (" tied" if x["tie_note"] else "")
                                 for x in rk))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        design_modes.print_compare(r)
    out = buf.getvalue()
    check(sum(mc.TIE_NOTE in ln for ln in out.splitlines()) == 5 and "[note] ranks 1-4" in out,
          "H table: 4 rows marked tied and the note line")
    for lang in ("en", "vi"):
        pre, _ = design_modes.prebuilt_explanation(r, lang)
        iss = design_modes.explanation_issues(pre, r)
        check(not iss and ("tied within data uncertainty" in pre if lang == "en" else "ngang nhau" in pre),
              f"H pre-built explanation ({lang}) says the tie and passes the guardrail {iss}")
    a = rk[0]
    wrong = f"{a['material']} gives the lightest laminate with {a['n']} plies and {a['mass_kg_m2']:.4g} kg/m²."
    iss = design_modes.explanation_issues(wrong, r)
    check(any("no single material is the lightest" in x for x in iss), f"H single lightest caught: '{wrong}'")
    good = ", ".join(x["material"] for x in tied[:-1]) + f" and {tied[-1]['material']} are tied within data " \
                                                         "uncertainty (nominal CPT, source density)."
    iss = design_modes.explanation_issues(good, r)
    check(not iss, f"H tie said, passes: '{good}' {iss}")
    wrong = "IM7/8552 is tied with the lightest material within data uncertainty."
    iss = design_modes.explanation_issues(wrong, r)
    check(any("the sentence calls IM7/8552 tied" in x for x in iss), f"H tie claimed for IM7/8552 (+"
                                                                     f"{rk[4]['above_lightest_pct']:.1f} %) caught")
    n_cases += 1
    print(f"\ncases of the material_compare mode: {n_cases}")


if __name__ == "__main__":       # worker processes are started with spawn (Windows): the test runs only here
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
    n_ok = sum(RESULTS)
    print(f"{n_ok}/{len(RESULTS)} checks passed")
    print("ALL PASS" if n_ok == len(RESULTS) else f"FAILED: {len(RESULTS) - n_ok} check(s)")
    sys.exit(0 if n_ok == len(RESULTS) else 1)
