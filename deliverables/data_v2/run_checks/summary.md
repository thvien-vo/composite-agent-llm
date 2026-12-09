# Checks run 2026-12-10 02:17

| step | exit | result | s |
|---|---|---|---|
| test_checks | 0 | ALL_PASS=True, PASS_marker=False | 12.2 |
| test_explain_checks | 0 | ALL_PASS=True, PASS_marker=False | 3.7 |
| test_design_checks | 0 | ALL_PASS=True, PASS_marker=False | 32.6 |
| test_ml | 0 | ALL_PASS=False, PASS_marker=False | 3.1 |
| demo_reference | 0 | ALL_PASS=False, PASS_marker=True | 45.3 |
| pytest_optimization | 0 | passed=154, ALL_PASS=False, PASS_marker=False | 176.2 |
| demo_analysis | 0 | ALL_PASS=False, PASS_marker=False, max_FI=0.3405, ABD11=7.637e+07, critical_ply=4, safety_factor=2.937, explanation_source=llm, guardrail=[guardrail] every number in the explanation matches the CLT data and is named as what it is (after one retry) | 30.8 |
| demo_design | 0 | ALL_PASS=False, PASS_marker=False, sequence=[-45/45_2/-45/45/-45_2/45/90/0_2/90]s, plies=24, status=proven optimum, matlab=PASS, explanation_source=llm | 16.0 |
| guardrail_compare | 0 | ALL_PASS=True, PASS_marker=False | 0.1 |
| guardrail_wiring | 0 | ALL_PASS=True, PASS_marker=False | 5.2 |
| rag_guarantee | 0 | ALL_PASS=True, PASS_marker=False | 6.7 |
| benchmarks_classic | 0 | ALL_PASS=True, PASS_marker=False, scores=['60/60'] | 23.9 |
| fsdt_plate_mode | 0 | ALL_PASS=True, PASS_marker=False, scores=['47/47'] | 4.5 |
| fsdt_validation | 0 | ALL_PASS=True, PASS_marker=False, scores=['37/37'] | 30.6 |
