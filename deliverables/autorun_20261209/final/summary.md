# Checks run 2026-12-09 17:21

| step | exit | result | s |
|---|---|---|---|
| test_checks | 0 | ALL_PASS=True, PASS_marker=False | 3.1 |
| test_explain_checks | 0 | ALL_PASS=True, PASS_marker=False | 3.7 |
| test_design_checks | 0 | ALL_PASS=True, PASS_marker=False | 18.1 |
| test_ml | 0 | ALL_PASS=False, PASS_marker=False | 3.4 |
| demo_reference | 0 | ALL_PASS=False, PASS_marker=True | 9.7 |
| pytest_optimization | 0 | passed=154, ALL_PASS=False, PASS_marker=False | 189.6 |
| demo_analysis | 0 | ALL_PASS=False, PASS_marker=False, max_FI=0.3405, ABD11=7.637e+07, critical_ply=4, safety_factor=2.937, explanation_source=llm, guardrail=[guardrail] every number in the explanation matches the CLT data and is named as what it is (after one retry) | 28.0 |
| demo_design | 0 | ALL_PASS=False, PASS_marker=False, sequence=[-45/45_2/-45/45/-45_2/45/90/0_2/90]s, plies=24, status=proven optimum, matlab=PASS, explanation_source=llm | 17.9 |
| guardrail_compare | 0 | ALL_PASS=True, PASS_marker=False | 0.1 |
| guardrail_wiring | 0 | ALL_PASS=True, PASS_marker=False | 4.4 |
| rag_guarantee | 0 | ALL_PASS=True, PASS_marker=False | 6.6 |
| benchmarks_classic | 0 | ALL_PASS=True, PASS_marker=False, scores=['60/60'] | 38.8 |
| fsdt_plate_mode | 0 | ALL_PASS=True, PASS_marker=False, scores=['47/47'] | 5.0 |
| fsdt_validation | 0 | ALL_PASS=True, PASS_marker=False, scores=['37/37'] | 35.8 |
