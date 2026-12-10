# Checks run 2026-12-10 12:48 to 2026-12-10 12:56

Note: three invocations of tests/run_checks.py (same code, same output folder): steps 1-7 at 2026-12-10 12:48 (run_guarded stopped the run at demo_design: available RAM fell to 0.72 GB while MATLAB started); the six light steps with --only at 2026-12-10 12:55; demo_design alone with --only at 2026-12-10 12:56.

| step | exit | result | s |
|---|---|---|---|
| test_checks | 0 | ALL_PASS=True, PASS_marker=False | 11.5 |
| test_explain_checks | 0 | ALL_PASS=True, PASS_marker=False | 3.8 |
| test_design_checks | 0 | ALL_PASS=True, PASS_marker=False | 17.2 |
| test_ml | 0 | ALL_PASS=False, PASS_marker=False | 3.4 |
| demo_reference | 0 | ALL_PASS=False, PASS_marker=True | 42.2 |
| pytest_optimization | 0 | passed=154, ALL_PASS=False, PASS_marker=False | 158.4 |
| demo_analysis | 0 | ALL_PASS=False, PASS_marker=False, max_FI=0.3405, ABD11=7.637e+07, critical_ply=4, safety_factor=2.937, explanation_source=llm, guardrail=[guardrail] every number in the explanation matches the CLT data and is named as what it is (after one retry) | 33.5 |
| demo_design | 0 | ALL_PASS=False, PASS_marker=False, sequence=[-45/45_2/-45/45/-45_2/45/90/0_2/90]s, plies=24, status=proven optimum, matlab=PASS, explanation_source=llm | 26.3 |
| guardrail_compare | 0 | ALL_PASS=True, PASS_marker=False | 0.1 |
| guardrail_wiring | 0 | ALL_PASS=True, PASS_marker=False | 5.5 |
| rag_guarantee | 0 | ALL_PASS=True, PASS_marker=False | 6.8 |
| benchmarks_classic | 0 | ALL_PASS=True, PASS_marker=False, scores=['60/60'] | 25.4 |
| fsdt_plate_mode | 0 | ALL_PASS=True, PASS_marker=False, scores=['47/47'] | 4.8 |
| fsdt_validation | 0 | ALL_PASS=True, PASS_marker=False, scores=['37/37'] | 33.1 |
