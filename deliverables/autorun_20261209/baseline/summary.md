# Checks run 2026-12-09 11:57

| step | exit | result | s |
|---|---|---|---|
| test_checks | 0 | ALL_PASS=True, PASS_marker=False | 3.5 |
| test_explain_checks | 0 | ALL_PASS=True, PASS_marker=False | 3.9 |
| test_design_checks | 0 | ALL_PASS=True, PASS_marker=False | 33.8 |
| test_ml | 0 | ALL_PASS=False, PASS_marker=False | 3.9 |
| demo_reference | 0 | ALL_PASS=False, PASS_marker=True | 10.7 |
| pytest_optimization | 0 | passed=154, ALL_PASS=False, PASS_marker=False | 384.4 |
| demo_analysis | 0 | ALL_PASS=False, PASS_marker=False, max_FI=0.3405, ABD11=7.637e+07, critical_ply=4, safety_factor=2.937, explanation_source=llm, guardrail=[guardrail] every number in the explanation matches the CLT data and is named as what it is (after one retry) | 70.1 |
| demo_design | 0 | ALL_PASS=False, PASS_marker=False, sequence=[-45/45_2/-45/45/-45_2/45/90/0_2/90]s, plies=24, status=proven optimum, matlab=PASS, explanation_source=llm | 20.4 |
