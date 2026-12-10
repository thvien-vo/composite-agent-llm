# Checks run 2026-12-10 18:49 to 2026-12-10 18:56

Note: three invocations of tests/run_checks.py (same code): the first 7 steps, 18:49 to 18:53 (run_guarded stopped the run as demo_design started: available RAM fell to 0.70 GB while gemma3:4b, loaded by demo_analysis, was still resident and MATLAB was starting); demo_design alone with --only at 18:55, after the Ollama models were unloaded (lowest 2.13 GB); the last 6 steps with --only, 18:55 to 18:56 (lowest 1.62 GB).

| step | exit | result | s |
|---|---|---|---|
| test_checks | 0 | ALL_PASS=True, PASS_marker=False | 3.8 |
| test_explain_checks | 0 | ALL_PASS=True, PASS_marker=False | 3.9 |
| test_design_checks | 0 | ALL_PASS=True, PASS_marker=False | 17.2 |
| test_ml | 0 | ALL_PASS=False, PASS_marker=False | 3.3 |
| demo_reference | 0 | ALL_PASS=False, PASS_marker=True | 21.4 |
| pytest_optimization | 0 | passed=154, ALL_PASS=False, PASS_marker=False | 151.0 |
| demo_analysis | 0 | ALL_PASS=False, PASS_marker=False, max_FI=0.3405, ABD11=7.637e+07, critical_ply=4, safety_factor=2.937, explanation_source=llm, guardrail=[guardrail] every number in the explanation matches the CLT data and is named as what it is (after one retry) | 30.1 |
| demo_design | 0 | ALL_PASS=False, PASS_marker=False, sequence=[-45/45_2/-45/45/-45_2/45/90/0_2/90]s, plies=24, status=proven optimum, matlab=PASS, explanation_source=llm | 24.4 |
| guardrail_compare | 0 | ALL_PASS=True, PASS_marker=False | 0.1 |
| guardrail_wiring | 0 | ALL_PASS=True, PASS_marker=False | 6.3 |
| rag_guarantee | 0 | ALL_PASS=True, PASS_marker=False | 6.1 |
| benchmarks_classic | 0 | ALL_PASS=True, PASS_marker=False, scores=['60/60'] | 24.1 |
| fsdt_plate_mode | 0 | ALL_PASS=True, PASS_marker=False, scores=['47/47'] | 4.7 |
| fsdt_validation | 0 | ALL_PASS=True, PASS_marker=False, scores=['37/37'] | 31.6 |
