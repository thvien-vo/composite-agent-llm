# Checks run 2026-12-09 12:53

| step | exit | result | s |
|---|---|---|---|
| test_checks | 0 | ALL_PASS=True, PASS_marker=False | 3.0 |
| test_explain_checks | 0 | ALL_PASS=True, PASS_marker=False | 3.6 |
| test_design_checks | 0 | ALL_PASS=True, PASS_marker=False | 34.3 |
| test_ml | 0 | ALL_PASS=False, PASS_marker=False | 3.5 |
| demo_reference | 0 | ALL_PASS=False, PASS_marker=True | 10.7 |
| pytest_optimization | 0 | passed=154, ALL_PASS=False, PASS_marker=False | 401.9 |
| demo_analysis | 0 | ALL_PASS=False, PASS_marker=False, max_FI=0.3405, ABD11=7.637e+07, critical_ply=4, safety_factor=2.937, explanation_source=llm, guardrail=[guardrail] every number in the explanation matches the CLT data and is named as what it is (after one retry) | 28.4 |
| demo_design | 0 | ALL_PASS=False, PASS_marker=False, sequence=[-45/45_2/-45/45/-45_2/45/90/0_2/90]s, plies=24, status=proven optimum, matlab=PASS, explanation_source=llm | 18.1 |
| guardrail_compare | 0 | ALL_PASS=True, PASS_marker=False | 0.1 |
| guardrail_wiring | 0 | ALL_PASS=True, PASS_marker=False | 5.5 |
| rag_guarantee | 0 | ALL_PASS=True, PASS_marker=False | 5.9 |
| bench_llm_old28 | 0 | ALL_PASS=False, PASS_marker=False, scores=['28/28'], saved=llm_benchmark_old28_20261209_1240 | 114.5 |
| bench_llm_new | 0 | ALL_PASS=False, PASS_marker=False, scores=['16/16'], saved=llm_benchmark_new_20261209_1241 | 53.0 |
| bench_rag_dev | 0 | ALL_PASS=False, PASS_marker=False, scores=['12/12'], saved=rag_benchmark_dev_20261209_1243 | 31.9 |
| bench_rag_holdout | 0 | ALL_PASS=False, PASS_marker=False, scores=['6/6'], saved=rag_benchmark_holdout_20261209_1243 | 16.3 |
| bench_design | 0 | ALL_PASS=False, PASS_marker=False, scores=['21/21'], saved=design_benchmark_ollama_20261209_1248 | 247.3 |
| rag_no_guess | 0 | ALL_PASS=False, PASS_marker=False, scores=['13/13', '14/14'] | 42.4 |
