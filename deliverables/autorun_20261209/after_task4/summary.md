# Checks run 2026-12-09 13:57

| step | exit | result | s |
|---|---|---|---|
| test_checks | 0 | ALL_PASS=True, PASS_marker=False | 3.3 |
| test_explain_checks | 0 | ALL_PASS=True, PASS_marker=False | 3.9 |
| test_design_checks | 0 | ALL_PASS=True, PASS_marker=False | 18.8 |
| test_ml | 0 | ALL_PASS=False, PASS_marker=False | 3.6 |
| demo_reference | 0 | ALL_PASS=False, PASS_marker=True | 9.7 |
| pytest_optimization | 0 | passed=154, ALL_PASS=False, PASS_marker=False | 204.6 |
| demo_analysis | 0 | ALL_PASS=False, PASS_marker=False, max_FI=0.3405, ABD11=7.637e+07, critical_ply=4, safety_factor=2.937, explanation_source=llm, guardrail=[guardrail] every number in the explanation matches the CLT data and is named as what it is (after one retry) | 31.5 |
| demo_design | 0 | ALL_PASS=False, PASS_marker=False, sequence=[-45/45_2/-45/45/-45_2/45/90/0_2/90]s, plies=24, status=proven optimum, matlab=PASS, explanation_source=llm | 19.0 |
| guardrail_compare | 0 | ALL_PASS=True, PASS_marker=False | 0.1 |
| guardrail_wiring | 0 | ALL_PASS=True, PASS_marker=False | 6.1 |
| rag_guarantee | 0 | ALL_PASS=True, PASS_marker=False | 6.7 |
| bench_llm_old28 | 0 | ALL_PASS=False, PASS_marker=False, scores=['28/28'], saved=llm_benchmark_old28_20261209_1346 | 127.3 |
| bench_llm_new | 0 | ALL_PASS=False, PASS_marker=False, scores=['16/16'], saved=llm_benchmark_new_20261209_1347 | 58.8 |
| bench_rag_dev | 0 | ALL_PASS=False, PASS_marker=False, scores=['12/12'], saved=rag_benchmark_dev_20261209_1348 | 32.3 |
| bench_rag_holdout | 0 | ALL_PASS=False, PASS_marker=False, scores=['6/6'], saved=rag_benchmark_holdout_20261209_1349 | 17.1 |
| bench_design | 0 | ALL_PASS=False, PASS_marker=False, scores=['22/22'], saved=design_benchmark_ollama_20261209_1353 | 258.8 |
| rag_no_guess | 0 | ALL_PASS=False, PASS_marker=False, scores=['13/13', '14/14'] | 48.4 |
| max_stiffness_e2e | 0 | ALL_PASS=True, PASS_marker=False, scores=['10/10'] | 172.2 |
