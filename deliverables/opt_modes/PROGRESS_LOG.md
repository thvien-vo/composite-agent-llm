# Round 3 (branch opt-modes): progress log

The task text is in `PROMPT.md` (not committed). Branch `opt-modes` was created from `main` at 0cb5614 after
`git pull` (no force). Data: v2 (the default). The decisions below were made without asking, as the task allows;
each one has its reason.

## Decisions

1. **Buckling model of the constraint and of the exact answers.** The feasibility check `lambda >= safety factor` of
   the new modes uses the Ritz 8 x 8 model, the model the optimiser already uses for min_plies and max_stiffness
   (`design.RITZ_TERMS = 8`). The reported buckling factor is the 16 x 16 value, checked with the polynomial Ritz
   solution p = 16 (as now). If the 16 x 16 value of the chosen design is below the safety factor, the status follows
   `api.result_status` (it is not called a proven optimum). Reason: the 16 x 16 value costs about 24 ms per design
   against 0.19 ms for 8 x 8; the exhaustive checks evaluate every design of N <= 16 with the same model as the
   optimiser, so they test the search, not the model.
2. **min_compliance with a load that cannot buckle the plate** (tension only) calls the existing
   `stiffness.exact_stiffness`, so the answer is the same as the automatic choice of max_stiffness today.
3. **min_compliance with compression or shear.** c and the strength margin depend on the ply counts only. The count
   tuples are taken by increasing c; for each tuple a best-first search over its arrangements (exact bound of the
   bending stiffness by dynamic programming, proven buckling bounds) finds a feasible order. Ties of c (relative
   1e-9): strength margin, then the bending stiffness in the main load direction, then the sequence (the existing
   tie-break rules of stiffness.py).
4. **max_bending.** Maximise D11, D22 or D66 with N fixed; ties: strength margin, then the sequence. Without a
   direction the request is refused with a hint. A load that cannot buckle the plate: exact dynamic programming.
5. **No feasible design.** If no design meets the strength margin: the largest margin is shown. If some designs meet
   strength but none meets buckling (proven): the best design of the objective with the buckling constraint relaxed
   is shown, status `infeasible`.
6. **GA fallback.** Past 30 s (or a node limit in the tests) the GA + local search of the project runs with the new
   order ("compliance" with the buckling constraint, or the new "bending" kind of `stiffness.make_key`). The existing
   kinds ("lambda", "compliance") are unchanged.
7. **"bending stiffness" wording.** Before, a request with "maximum bending stiffness" went to max_stiffness (stiffest
   for buckling). It now goes to max_bending, which needs a direction. No existing test used this phrase.
8. **Pareto set.** NSGA-II keeps every design it analysed; the Pareto set is taken from all of them. Each objective
   vector appears once, with the lexicographically smallest sequence (vectors equal within a relative 1e-9 are the
   same point). The exact set for N <= 16 is computed by enumerating every valid design. Pairs with lambda are refused
   when the load cannot buckle the plate (lambda infinite for every laminate). Knee: largest scaled distance to the
   line between the two end points, at least 0.05.
9. **Long exact searches.** Measured: 24-48 plies are usually proven within 1 s; some cases with a tight buckling
   constraint and a bending direction against the load (for example D22 under Nx compression, 48 plies; biaxial
   compression, 64 plies) do not finish in 30 s, and the GA answer is then given as `feasible_not_proven`.
10. **Two modes in one request.** If the words of two new modes are found (in-plane stiffness and a bending stiffness),
    or of a new mode and an earlier objective ("lightest", "strongest"), the earlier rules choose the mode as before
    and the note "two objectives -> the mode of the earlier rules is kept" is printed. A Pareto request is never
    ambiguous: it names two objectives on purpose; "compare" with two named materials is a material comparison.
11. **Router.** The words of a new mode send a request to design only together with loads and without a stacking
    sequence; for min_compliance and max_bending a word asking to optimise is also needed ("maximize", "highest",
    "lớn nhất", "tối đa"...). So "Which material is the stiffest?", "What is the bending stiffness D11 of [0/90]s ...?"
    or "What is D11 of a 0/90/90/0 laminate under Nx = 1 kN/m?" keep their earlier route. Checked: the 1 238 request
    texts found in the tests and benchmark sets of the repository get the same route as with the router of `main`.
12. **Ply count of the fixed-N modes.** min_compliance, max_bending and the Pareto pairs with lambda need one ply
    count; a range is refused. Without a count, N is chosen as for max_stiffness (the smallest quasi-isotropic
    laminate that meets the constraints). "16 to 24 plies" (without "between" / "from") is read as a range by the
    new modes only; the reader of the earlier modes is unchanged (it reads 24 plies, as before).
13. **material_compare.** Only the lightest laminate (min_plies) is compared; another objective in the same request is
    refused. A ply thickness in the request is not used (each material keeps its own CPT; a note says so). Density
    and CPT are the values of the data; rows whose density / CPT come from another data set of the same system are
    computed and labelled. "Exclude datasheet values" leaves the typical data-sheet rows out. Exact search 30 s per
    material, at most 2 worker processes, 300 s in total; a material not finished in time is `timeout_no_design`. If
    the process pool breaks (a worker dies), the remaining materials run one by one in the main process within the
    time left.
14. **Status of a ranking.** Each material has its own status. A ranking is a proven order only when every design
    above a given place is `proven_optimal`; the note under the table says so.
15. **Status of a Pareto set.** `proven_optimal` = the set of NSGA-II equals the exact set (enumeration, N <= 16);
    `feasible_not_proven` = otherwise (missed or extra points, or N > 16); `infeasible` = the enumeration finds no
    feasible design; `timeout_no_design` = no feasible design found and no enumeration.
16. **Figure.** figures_v2 style (Computer Modern through matplotlib's cmr10 and mathtext "cm", the bold palette) without
    usetex, so that it runs in the venv of the agent without LaTeX.
17. **Guardrail of the new modes.** New quantity names: bending / twisting stiffness D11, D22, D66, mass per unit area
    (kg/m²), density (g/cm³), cured ply thickness (CPT), rank, number of materials / designs. Extra checks:
    - Pareto: no recommendation ("recommend", "best compromise", "nên chọn"); "knee" only if there is one, and on the
      knee row; "design k" must be a row of the table; a sentence that names one design gives its values; the ends of
      the set are the first and the last row.
    - material comparison: a sentence that names one material gives that material's numbers; "the lightest" names
      rank 1; "second / third lightest" names that rank; a label (discontinued, data sheet) must be one the material
      has.
    The digits inside material names and "design k" are not checked as values.
18. **RAG near names (task 5).** The hyphen split is added to the question words of the partial score only
    (`rag._hyphen_parts`); the full-name match, the exact-name list and "no exact name, no number" are unchanged.

## RAG near names (task 5): top-3 before / after

Files: `rag_near_name/before_v1.txt`, `before_v2.txt`, `after_v1.txt`, `after_v2.txt` (script
`tests/opt_modes/rag_near_name.py`, Ollama nomic-embed-text).
- T3000/5208: the same top-3 before and after, with v1 and v2 (no hyphen in the name): v1 T300/5208 0.957,
  T40-800/5215 0.657, T1100GC/TC380 0.657; v2 T300/5208 0.954, T300/BSL914C 0.655, T40-800/5215 0.651. The name
  bonus of T300/5208 stays 0.25 (5208 only).
- AS4/8552-1 (EN): AS4/8552 was already first (0.999 / 0.998); its name bonus goes from 0.25 to 0.50.
- AS4/8552-1 (VI question): v1 AS4/8552 goes from second to first (0.765 -> 1.015); v2 AS4/8552 was not in the top-3
  (three MIL-HDBK AS4 rows) and is now first (1.015).
- AS4/8552-1 is still not the exact name AS4/8552: no value is given.

## HF calls (gpt-oss-120b)

- `logs/hf_calls.log` had 1079 lines at the start of round 3.
- End to end with gpt-oss-120b, 16 requests (4 per mode), each once (`tests/opt_modes/run_e2e.py --backend hf
  --hf-baseline 1079 --hf-max 60`): first run 36 lines in the log, of which 14 network errors (13 DNS
  `getaddrinfo failed`, 1 read time-out) that made C1-C4 and B1-B3 fail before an answer; the other 9 requests
  passed. The 7 requests were run once more after the network came back (14 lines): 7/7 passed. Total of the round:
  **50 lines** (1079 -> 1129), at most 60. Files: `e2e/e2e_hf_all.json`, `e2e/e2e_hf_console.txt`,
  `e2e/e2e_hf_min_compliance_max_bending.json`, `e2e/e2e_hf_rerun_console.txt`.
- End to end with gemma3:4b (Ollama), 16 requests in 4 groups with `ollama stop` between groups: 16/16 passed
  (`e2e/e2e_ollama_<group>.json`); the guardrail changes made after the first runs are listed in decision 17.
