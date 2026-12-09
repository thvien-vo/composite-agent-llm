# Sources of every number in the figures

The PNG files in this folder are 200 dpi previews. Vector PDFs and 600 dpi PNGs are made by the same scripts but are
not committed. The sources are in `src/`.

## How the figures are made

- **Style:** `src/figstyle.tex` for the TikZ diagrams, `src/figstyle.py` for the matplotlib plots.
- **Fonts and colours:**
  - Latin Modern;
  - LLM #0047AB, data/ML #009E73, mechanics #D55E00, Python checks #6A1B9A, error/retry #C2185B;
  - ply colours 0° #0047AB, +45° #D55E00, −45° #009E73, 90° #6A1B9A.
- **Size:** each figure is drawn at its print size:
  - single column: 8.5 cm wide, text ≥ 8 pt;
  - double column (F1): 17.5 cm wide, text ≥ 9 pt.
- **Size check:** `src/build_tikz.py` reads the PDF and checks both the width and the smallest font. Math sub- and
  superscripts are listed apart; they are at LaTeX script size.
- **Rebuild everything from the stored data** (environment `venv_fig`: matplotlib 3.11, PyMuPDF 2.0, MiKTeX
  pdflatex; no package was added for these figures):

  ```
  venv_fig\Scripts\python.exe docs\figures\src\build_all.py
  ```

- **Data scripts:** `src/data_*.py` run with the project environment `venv`. They only read the project code and
  data. Two of them need extra services:
  - `data_rag_scores.py` needs Ollama with nomic-embed-text;
  - `data_fsdt.py` needs MATLAB, and closes it at the end.

  Their output is in `src/data/`.

## F1 overview (`src/f1_overview.tex`, double column)

| on the figure | value | source |
|---|---|---|
| request | "Design the lightest IM7/8552 laminate for a shear load Nxy = 40 kN/m" | demo design problem; `src/data_buckling.py` (copy of the poster data script) rebuilds it as `design.py` does |
| answer | 24 plies, proven optimum, buckling governs, λ = 1.70 ≥ 1.5 | `src/data/laminate_buckling.json`: `optimum.n_plies` = 24, `design_search_status` = "optimal", `governing` = buckling, `lambda_16x16` = 1.69798; safety factor 1.5 (`problem.safety_factor`) |
| inset | first buckling mode of that optimum (16 × 16 Ritz terms) | `src/data/buckling_modes.npz` (`W_opt`), `src/f1_inset.py` |
| blocks | branch descriptions | `python/router.py`, `llm.py`, `design.py`, `plate.py`, `rag.py`, `ml.py` (module docstrings) |

## F2 router (`src/f2_router.tex`)

| on the figure | source |
|---|---|
| example request | `router.GUIDE`, example (2) |
| rules and LLM confirmation | `router.classify`: Python cues first; the LLM is asked only for weak design wording + loads (`CONFIRM_PROMPT`, JSON schema), and any answer other than "design" is refused |

## F3 RAG (`src/f3_rag.tex`, inset `src/f3_inset.py`)

| on the figure | value | source |
|---|---|---|
| question | "What is the Young's modulus E1 of T3000/5208?" | Task 2 report, set A, A1 (`deliverables/autorun_20261209/rag_no_guess/after.jsonl`) |
| scores (top 5) | T300/5208 1.21 (cosine 0.707 + name match 0.5), T300/BSL914C 0.91 (0.656 + 0.25), T40-800/5215 0.66, T1100GC/TC380 0.66, T1100G/3960 0.65 | `src/data/rag_scores.json`, written by `src/data_rag_scores.py` with `rag.search` (nomic-embed-text, `python/rag_index.json`). The same top 3 and scores appear in `logs/demo_20261101_103216.log` |
| exact-name gate | `rag.exact_materials(question)` = [] | `src/data/rag_scores.json` |
| answer | "The database does not contain it. The database has no material named T3000/5208." | `after.jsonl`, A1, gemma3:4b, all 3 runs |

## F4 guardrail (`src/f4_guardrail.tex`, inset `src/f4_inset.py`)

| on the figure | value | source |
|---|---|---|
| wrong sentence | "… the safety margin is 1.6988, which is less than the required safety factor of 1.5." | real gemma3:4b output, `logs/demo_20261030_143623.log` line 256; flagged by `compare_check` (Task 3 report, 3d, `deliverables/autorun_20261209/guardrail/demo_log_sentences.txt` line 40) |
| inset: shown text | gpt-oss-120b: 50 LLM first try, 4 LLM after the retry, 15 Python text; gemma3:4b: 54 / 5 / 10 | `deliverables/autorun_20261209/agent_eval/run_hf_1_graded.json`, `run_ollama_1_graded.json` (field `explanation_source`); gemma runs 2 and 3 give the same counts (`agent_eval/tables.md`) |

## F5 optimisation (`src/f5_optimisation.tex`, inset `src/f5_inset.py`)

| on the figure | value | source |
|---|---|---|
| exact search limit | ≤ 30 s | `design.EXACT_TIME_LIMIT` = 30.0 |
| GA | GA + local search when the exact search cannot finish | `optimization/api.py`, `design_search` (seed 0, budget 10 000) |
| rules | symmetric, balanced, ≥ 10 % per direction, ≤ 4 identical plies in a row, SF 1.5 | `design.DesignSpec` defaults (`safety_factor` 1.5, `max_contiguous` 4, `min_fraction` 0.10) |
| inset: optimum (24) | [−45/45₂/−45/45/−45₂/45/90/0₂/90]s, λ = 1.70 | `src/data/laminate_buckling.json`, `optimum` (`lambda_16x16` = 1.69798) |
| inset: QI (24) | [0/45/−45/90]₃s, λ = 1.32 | `quasi_isotropic_24_same_thickness.lambda_16x16` = 1.31536 |
| inset: QI (32) | [0/45/−45/90]₄s, λ = 3.17 | `quasi_isotropic.lambda_16x16` = 3.17268; it is the smallest QI laminate that meets the constraints (`api.quasi_isotropic`) |

## F6 random forest (`src/f6_random_forest.tex`, inset `src/f6_inset.py`)

| on the figure | value | source |
|---|---|---|
| features, trees | fibre class, matrix family, Vf; 300 trees, depth ≤ 4 | `ml.FEATURES`, `ml.RF_PARAMS` (in `src/data/rf_data.json`) |
| training data | 25 materials: 19 carbon, 4 glass, 1 aramid, 1 boron | `python/composite_lamina_dataset_v4.csv` through `ml.load_training_data` (`rf_data.json`: `n_rows`, `fiber_class_counts`) |
| Vf of CFRP | 0.589 | `python/model/meta.json`, `default_vf.CFRP` |
| prediction | E1 = 140.5 GPa, E2 = 8.95 GPa, G12 = 4.52 GPa, ν12 = 0.320, Xt = 2194 MPa | `ml.predict_material("CFRP")` (`rf_data.json`: 1.40526e11, 8.94776e9, 4.51525e9, 0.32019, 2.19445e9 Pa) |
| label | "ML prediction (group CFRP)" | `materials.ply_properties` (source string) |
| inset | leave-one-out MAE / MAE of the mean: E1 0.64, E2 0.82, G12 0.66, ν12 1.16, Xt 0.77, Xc 0.92, Yt 0.93, Yc 1.02, S 1.15 | `python/model/loocv_results.json` (MAE, MAE_baseline_mean), copied in `rf_data.json` |

## F7 thick plate (`src/f7_fsdt_fem.tex`, inset `src/f7_inset.py`)

| on the figure | value | source (`src/data/fsdt_plate.json`, written by `src/data_fsdt.py` with `plate.solve`) |
|---|---|---|
| request | CFRP [0/90]s, 2 mm plies, 200 mm × 200 mm, uniform 0.5 MPa | `router.GUIDE`, example (4); the specification is built by hand as `tests/agent_eval/make_expected.py` does |
| a/h, mesh, unknowns | 25; 64 × 64 cells; 20 349 | `a_h`, `mesh`, `n_dof` |
| w | 1.82 mm (1.8227) | `w_center_mm` |
| FEM vs Navier | +0.06 % (0.0594) | `check.diff_pct`, method "navier" |
| mesh 32 → 64 | 0.18 % change (−0.176) | `mesh_change_pct` |
| transverse shear | +4.5 % over the plate without it (4.513) | `shear_pct` |
| G13, G23 halved | +4.4 % (4.407) | `g_sensitivity_pct` |
| failure index | 0.29 (0.2882) | `fi` |
| inset | 8 × 8 triangles of `csdsg3_laminate_plate.m` (drawing only); w of the 64 × 64 solution | `src/data/fsdt_plate.npz` |

## R1 classic benchmarks (`src/r1_benchmarks.py`)

- **Data:** `deliverables/autorun_20261209/benchmarks/benchmarks.json`, made by `tests/benchmarks/run_benchmarks.py`
  in Task 5 (63/63 checks). Citations are in the Task 5 report.
- **What is plotted:**
  - |relative difference| between the project value and the printed value, for the 14 designs printed in the
    reference (λ_b, λ_cs, or λ_cr when only that one is printed);
  - for the exact optima, the difference against the best published value.
- **Largest differences:**
  - all points ≤ 0.00015 %, except two:
  - LH-B Table 3.1 row 1, λ_cs: 0.032 % (printed 10394.81, computed 10398.14);
  - LH-C exact optimum: +0.031 %, higher than the published GA design (the paper has no table for this ratio).
- **Grey bars:** one unit of the last printed digit (0.01 / λ).

## R2 success per branch (`src/r2_success.py`)

- **Data:** `deliverables/autorun_20261209/agent_eval/run_hf_1_graded.json` (gpt-oss-120b) and
  `run_ollama_1_graded.json` (gemma3:4b).
  - The graded files come from `tests/agent_eval/grade.py`, which was locked before the first run (SHA-256 in the
    Task 7 report).
  - The intervals are 95 % Wilson intervals over the requests of one run.
  - gemma3:4b gives the same grade on all 85 requests in its 3 runs.
- **Open diamonds:** `run_*_audit_c5.json` (`tests/agent_eval/audit_grounding.py`, written after the runs). They show
  the grade after removing the false alarms of the locked grader's C5 check.
- **Headline numbers:** gpt-oss-120b 71/85 (83.5 %), gemma3:4b 68/85 (80.0 %).

## R3 RAG before / after (`src/r3_rag.py`)

- **Data:** `deliverables/autorun_20261209/rag_no_guess/before.jsonl` (rag.py at commit eb05e41) and `after.jsonl`.
  Field `ok` comes from the Task 2 checker. Model: gemma3:4b, 3 runs.
- **Results:**
  - names not in the database: 12/39 before, 39/39 after;
  - names in the database: 42/42 before and after.
- **Whiskers:** 95 % Wilson interval.

## R4 stiffest laminate vs quasi-isotropic (`src/r4_stiffness.py`)

- **Data:** `deliverables/optimization/stiffness_step2/results.csv`, columns `vs QI (%)`, `objective`, `status`,
  `t (mm)`. These are the targets of the Task 4 agent checks.
- **Problem:** IM7/8552, 0.5 m × 0.5 m simply supported, SF 1.5.
- **Load cases:**
  - C1 uniaxial tension, C2 biaxial tension, C3 uniaxial compression, C4 biaxial compression, C5 pure shear, C6
    tension + shear, C7 compression + shear;
  - two ply thicknesses, 0.125 mm and 0.18288 mm.
- **Values:** increase of λ_cr where the load can buckle the plate, decrease of the compliance c for tension only.
- **Hatched bar:** C5 with 0.125 mm plies; the exact search did not finish ("INCOMPLETE", gap reported).
- **Not drawn:** C8 (very large load); no QI laminate with the same N meets the constraints.
- **Note:** the problem statement of max_stiffness is still awaiting the supervisor's approval (Task 4 report).
