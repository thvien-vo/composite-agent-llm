# Checks run 2026-12-14 14:43 (each step run alone with --only)

| step | exit | result | s |
|---|---|---|---|
| test_checks | 0 | ALL_PASS=True, PASS_marker=False | 3.0 |
| test_explain_checks | 0 | ALL_PASS=True, PASS_marker=False | 3.5 |
| test_design_checks | 0 | ALL_PASS=True, PASS_marker=False | 17.6 |
| test_ml | 0 | ALL_PASS=False, PASS_marker=False | 3.1 |
| demo_reference | 0 | ALL_PASS=False, PASS_marker=True | 8.6 |
| pytest_optimization | 0 | passed=176, ALL_PASS=False, PASS_marker=False | 194.9 |
| demo_analysis | 0 | ALL_PASS=False, PASS_marker=False, max_FI=0.3405, ABD11=7.637e+07, critical_ply=4, safety_factor=2.937, explanation_source=llm, guardrail=[guardrail] every number in the explanation matches the CLT data and is named as what it is | 20.0 |
| demo_design | 0 | ALL_PASS=False, PASS_marker=False, sequence=[-45/45_2/-45/45/-45_2/45/90/0_2/90]s, plies=24, status=proven optimum, matlab=PASS, explanation_source=llm | 21.4 |
| guardrail_compare | 0 | ALL_PASS=True, PASS_marker=False | 0.1 |
| guardrail_wiring | 0 | ALL_PASS=True, PASS_marker=False | 7.9 |
| unit_reader | 0 | ALL_PASS=True, PASS_marker=False, scores=['172/172'] | 5.1 |
| rag_guarantee | 0 | ALL_PASS=True, PASS_marker=False | 14.0 |
| benchmarks_classic | 0 | ALL_PASS=True, PASS_marker=False, scores=['60/60'] | 76.0 |
| fsdt_plate_mode | 0 | ALL_PASS=True, PASS_marker=False, scores=['47/47'] | 4.6 |
| fsdt_validation | 0 | ALL_PASS=True, PASS_marker=False, scores=['37/37'] | 51.4 |
| data_v2 | 0 | ALL_PASS=True, PASS_marker=False | 10.9 |
| opt_modes_exact | 0 | ALL_PASS=True, PASS_marker=False, scores=['58/58'] | 40.9 |
| opt_modes_pareto | 0 | ALL_PASS=True, PASS_marker=False, scores=['41/41'] | 129.1 |
| opt_modes_material_compare | 0 | ALL_PASS=True, PASS_marker=False, scores=['60/60'] | 29.9 |
| opt_modes_routing | 0 | ALL_PASS=True, PASS_marker=False, scores=['52/52'] | 4.2 |
