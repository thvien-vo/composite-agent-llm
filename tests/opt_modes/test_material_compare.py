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


def main():
    import brute
    import design
    import design_modes
    from optimization.stiffness import fixed_problem
    from test_exact_modes_helpers import raw_empty
    n_cases = 0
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
    print(f"\ncases of the material_compare mode: {n_cases}")


if __name__ == "__main__":       # worker processes are started with spawn (Windows): the test runs only here
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
    n_ok = sum(RESULTS)
    print(f"{n_ok}/{len(RESULTS)} checks passed")
    print("ALL PASS" if n_ok == len(RESULTS) else f"FAILED: {len(RESULTS) - n_ok} check(s)")
    sys.exit(0 if n_ok == len(RESULTS) else 1)
