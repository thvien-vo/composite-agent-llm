# Checks run 2026-12-12 11:22

| step | exit | result | s |
|---|---|---|---|
| test_checks | 0 | ALL_PASS=True, PASS_marker=False | 3.2 |
| test_explain_checks | 0 | ALL_PASS=True, PASS_marker=False | 3.8 |
| test_design_checks | 0 | ALL_PASS=True, PASS_marker=False | 33.7 |
| test_ml | 0 | ALL_PASS=False, PASS_marker=False | 3.4 |
| demo_reference | 0 | ALL_PASS=False, PASS_marker=True | 9.9 |
| pytest_optimization | 0 | passed=176, ALL_PASS=False, PASS_marker=False | 383.4 |
| demo_analysis | 0 | ALL_PASS=False, PASS_marker=False, max_FI=0.3405, ABD11=7.637e+07, critical_ply=4, safety_factor=2.937, explanation_source=llm, guardrail=[guardrail] every number in the explanation matches the CLT data and is named as what it is | 25.8 |
| demo_design | 0 | ALL_PASS=False, PASS_marker=False, sequence=[-45/45_2/-45/45/-45_2/45/90/0_2/90]s, plies=24, status=proven optimum, matlab=PASS, explanation_source=llm | 20.5 |
| guardrail_compare | 0 | ALL_PASS=True, PASS_marker=False | 0.1 |
| guardrail_wiring | 0 | ALL_PASS=True, PASS_marker=False | 4.6 |
| unit_reader | 0 | ALL_PASS=True, PASS_marker=False, scores=['172/172'] | 4.9 |
| rag_guarantee | 0 | ALL_PASS=True, PASS_marker=False | 11.8 |
| benchmarks_classic | 0 | ALL_PASS=True, PASS_marker=False, scores=['60/60'] | 41.7 |
| fsdt_plate_mode | 0 | ALL_PASS=True, PASS_marker=False, scores=['47/47'] | 5.4 |
| fsdt_validation | 0 | ALL_PASS=True, PASS_marker=False, scores=['37/37'] | 88.4 |
| data_v2 | 0 | ALL_PASS=True, PASS_marker=False | 8.8 |
