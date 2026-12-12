# Checks run 2026-12-12 20:02

| step | exit | result | s |
|---|---|---|---|
| test_checks | 0 | ALL_PASS=True, PASS_marker=False | 3.5 |
| test_explain_checks | 0 | ALL_PASS=True, PASS_marker=False | 3.8 |
| test_design_checks | 0 | ALL_PASS=True, PASS_marker=False | 36.5 |
| test_ml | 0 | ALL_PASS=False, PASS_marker=False | 3.6 |
| demo_reference | 0 | ALL_PASS=False, PASS_marker=True | 47.9 |
| pytest_optimization | 0 | passed=176, ALL_PASS=False, PASS_marker=False | 565.3 |
| demo_analysis | 0 | ALL_PASS=False, PASS_marker=False, max_FI=0.3405, ABD11=7.637e+07, critical_ply=4, safety_factor=2.937, explanation_source=llm, guardrail=[guardrail] every number in the explanation matches the CLT data and is named as what it is | 20.5 |
| demo_design | 0 | ALL_PASS=False, PASS_marker=False, sequence=[-45/45_2/-45/45/-45_2/45/90/0_2/90]s, plies=24, status=proven optimum, matlab=PASS, explanation_source=llm | 20.8 |
| guardrail_compare | 0 | ALL_PASS=True, PASS_marker=False | 0.1 |
| guardrail_wiring | 0 | ALL_PASS=True, PASS_marker=False | 6.0 |
| unit_reader | 0 | ALL_PASS=True, PASS_marker=False, scores=['172/172'] | 4.8 |
| rag_guarantee | 0 | ALL_PASS=True, PASS_marker=False | 11.4 |
| benchmarks_classic | 0 | ALL_PASS=True, PASS_marker=False, scores=['60/60'] | 73.9 |
| fsdt_plate_mode | 0 | ALL_PASS=True, PASS_marker=False, scores=['47/47'] | 4.4 |
| fsdt_validation | 0 | ALL_PASS=True, PASS_marker=False, scores=['37/37'] | 75.6 |
| data_v2 | 0 | ALL_PASS=True, PASS_marker=False | 8.4 |
