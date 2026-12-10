# Checks run 2026-12-10 14:58 to 2026-12-10 15:00

Note: three invocations of tests/run_checks.py (same code): the first 13 steps, 14:53 to 2026-12-10 14:58 (run_guarded stopped the run at fsdt_validation: available RAM fell to 0.58 GB while the Ollama models of the two demos were still loaded); a first --only run of fsdt_validation was stopped too (lowest 0.85 GB) and left no result; fsdt_validation alone with --only at 2026-12-10 15:00, after the two Ollama models were unloaded (lowest 4.05 GB).

| step | exit | result | s |
|---|---|---|---|
| test_checks | 0 | ALL_PASS=True, PASS_marker=False, kind=unit | 3.9 |
| test_explain_checks | 0 | ALL_PASS=True, PASS_marker=False, kind=unit | 4.0 |
| test_design_checks | 0 | ALL_PASS=True, PASS_marker=False, kind=unit | 17.3 |
| test_ml | 0 | ALL_PASS=False, PASS_marker=False, kind=unit | 3.3 |
| demo_reference | 0 | ALL_PASS=False, PASS_marker=True, kind=unit | 11.4 |
| pytest_optimization | 0 | passed=154, ALL_PASS=False, PASS_marker=False, kind=unit | 155.0 |
| demo_analysis | 0 | ALL_PASS=False, PASS_marker=False, max_FI=0.3405, ABD11=7.637e+07, critical_ply=4, safety_factor=2.937, explanation_source=llm, guardrail=[guardrail] every number in the explanation matches the CLT data and is named as what it is (after one retry), kind=demo | 30.5 |
| demo_design | 0 | ALL_PASS=False, PASS_marker=False, sequence=[-45/45_2/-45/45/-45_2/45/90/0_2/90]s, plies=24, status=proven optimum, matlab=PASS, explanation_source=llm, kind=demo | 18.4 |
| guardrail_compare | 0 | ALL_PASS=True, PASS_marker=False, kind=unit | 0.1 |
| guardrail_wiring | 0 | ALL_PASS=True, PASS_marker=False, kind=unit | 5.7 |
| rag_guarantee | 0 | ALL_PASS=True, PASS_marker=False, kind=unit | 6.6 |
| benchmarks_classic | 0 | ALL_PASS=True, PASS_marker=False, scores=['60/60'], kind=unit | 27.3 |
| fsdt_plate_mode | 0 | ALL_PASS=True, PASS_marker=False, scores=['47/47'], kind=unit | 5.5 |
| fsdt_validation | 0 | ALL_PASS=True, PASS_marker=False, scores=['37/37'], kind=unit | 33.0 |
