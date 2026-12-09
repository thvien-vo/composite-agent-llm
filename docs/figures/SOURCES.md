# Sources of every number in the figures

The PNG files in this folder are 200 dpi previews (< 1 MB). The vector PDFs and the 600 dpi PNGs are made by the
same scripts and are not committed. The figure sources are in `src/`.

## How the figures are made

**Schematics F1–F7 (figures_v3).**
- **Style:** [`FIGURE_STYLE.md`](FIGURE_STYLE.md): 17.5 cm wide, 2–4 numbered stage regions, palette of five meaning
  colours (LLM #0047AB, data/ML #009E73, mechanics #D55E00, Python checks #6A1B9A, error/retry #C2185B), one arrow
  style per meaning, Arial for the schematics, KaTeX for the math, Latin Modern in the data insets, text ≥ 6 pt.
- **Pipeline:** each `src/f*_*.py` draws an SVG in millimetres with the builder `src/schem.py` (blocks, regions,
  arrows, icons, code and quote boxes; KaTeX rendered with node). The data insets are matplotlib SVGs made by the same
  script (`src/insets_v3.py`, figures_v2 style). `src/render_v3.py` prints the page to PDF with Playwright Chromium
  (fonts embedded, no Type 3) and makes the PNGs from the PDF with PyMuPDF (600 dpi for the deliverables, 200 dpi
  here).
- **Checks:** `src/qa_v3.py` (10 automatic checks per figure: size, smallest text, fonts, palette, blocks, regions,
  arrows, real content and its sources, logos and credit line, 600 dpi PNG). Each script also asserts, before
  drawing, that the values it shows are the ones in its source files.
- **Icons:** [`assets/ATTRIBUTION.md`](assets/ATTRIBUTION.md) (Microsoft Fluent Emoji, MIT; SVG Logos, CC0; Skill
  Icons, MIT), written by `src/write_assets_v3.py`.
- **Environment:** `venv_fig` (matplotlib, PyMuPDF, Playwright) and `tools/figures/` (node: KaTeX and the Iconify
  icon sets, `npm install` there). Rebuild one figure:

  ```
  cd docs\figures\src
  ..\..\..\venv_fig\Scripts\python.exe f2_router.py
  ..\..\..\venv_fig\Scripts\python.exe render_v3.py F2
  ..\..\..\venv_fig\Scripts\python.exe qa_v3.py F2
  ```

**Data plots R1–R4 (figures_v2 style).** `src/figstyle.py`: Latin Modern through LaTeX, 8.5 cm wide, text ≥ 7 pt,
legend above the plot, no title. `src/qa_r_v3.py` checks them and renders the 600 dpi PNGs from the PDFs.

**Data scripts.** `src/data_*.py` and `src/poster_scripts/*.py` run with the project environment `venv` and only
read the project code and data; their output is in `src/data/`. `data_rag_scores.py` and `poster_scripts/
data_rag_embedding.py` need Ollama with nomic-embed-text; `data_fsdt.py` needs MATLAB; `data_f1_read.py` calls
Ollama gemma3:4b once.

## F1 overview (`src/f1_overview.py`)

| on the figure | value | source |
|---|---|---|
| request | "Design the lightest IM7/8552 laminate for a shear load Nxy = 40 kN/m." | `src/data/f1_read.json` (`src/data_f1_read.py`: `design.parse_design` with Ollama gemma3:4b) |
| JSON read by the LLM | material, loads, objective as returned (keys with 0 or empty values left out) | `src/data/f1_read.json` (`raw`) |
| ABD relation | N = A ε⁰ + B κ, M = B ε⁰ + D κ | `python/optimization/clt.py` |
| answer | 24 plies, proven optimum, λ = 1.70 | `src/data/laminate_buckling.json` (`optimum`) |
| strip | unknown material names, gemma3:4b, 13 names × 3 runs: no number in 12/39 answers (LLM alone), 39/39 (with the Python checks) | `deliverables/autorun_20261209/02_rag_no_guess.md`, `rag_no_guess/before.jsonl`, `after.jsonl` |

## F2 router (`src/f2_router.py`)

| on the figure | value | source |
|---|---|---|
| rules and their order | plate + pressure, stacking sequence, question without loads, design words, weak wording + loads → LLM | `python/router.py`, `classify()` |
| code | 6 lines of `classify()` (long strings shown as "…") | `python/router.py` |
| cue on each arrow | the reason the router gave for H03, H10, Q06, H04, E13 | `deliverables/autorun_20261209/agent_eval/run_ollama_1.json` (`route_reason`) |
| route table | expected route × route taken, 85 requests, 82 on the diagonal; same for gpt-oss-120b | `run_ollama_1.json`, `run_hf_1.json` |

## F3 RAG (`src/f3_rag.py`)

| on the figure | value | source |
|---|---|---|
| question | "What is the Young's modulus E1 of T3000/5208?" (a name not in the database) | `src/data/rag_scores.json`; `rag_no_guess/after.jsonl` (A1) |
| PCA map | 25 rows of `python/rag_index.json`, nomic-embed-text 768-d, PC1 16.8 %, PC2 12.4 % | `src/data/rag_embedding.json` (`src/poster_scripts/data_rag_embedding.py`) |
| scores | T300/5208 1.207 = 0.707 + 0.50, T300/BSL914C 0.906 = 0.656 + 0.25, T40-800/5215 0.657 | `src/data/rag_scores.json`; name bonus `python/rag.py` (`name_boost`) |
| gate note | "[N] The database has no material named … Closest names: …" | `python/rag.py` |
| answer | "The database does not contain it." (3 of 3 runs, no property number) | `deliverables/autorun_20261209/rag_no_guess/after.jsonl` |
| strip | no number for names not in the database: gemma3:4b 12/39 → 39/39, gpt-oss-120b 12/13 → 13/13 | `02_rag_no_guess.md`; `before*.jsonl`, `after*.jsonl` |

## F4 guardrail (`src/f4_guardrail.py`)

| on the figure | value | source |
|---|---|---|
| wrong sentence | "…the safety margin is 1.6988, which is less than the required safety factor of 1.5." (design demo, 30/10/2026, shown before the comparison rule existed) | `deliverables/autorun_20261209/guardrail/demo_log_sentences.txt` |
| four checks | numbers ↔ data, quantity names, safe / not safe, comparisons | `python/llm.py`, `python/compare_check.py`; `03_guardrail.md` (3f) |
| log | request A13: comparison '38.04 … less than … 1' false → retry → Python text | `agent_eval/run_ollama_1.json` (`log`) |
| explanation shown | gemma3:4b 54 / 5 / 10, gpt-oss-120b 50 / 4 / 15 (first try / after retry / Python text, 69 requests) | `agent_eval/tables.md` |
| comparison rule | hand-written 22/22 wrong caught, 0/22 false alarms; demo logs 1/1, 0; design texts 0 wrong, 0 false alarms | `03_guardrail.md` (3d) |

## F5 optimisation (`src/f5_optimisation.py`)

| on the figure | value | source |
|---|---|---|
| goals, constraints | min N or max λ (N fixed), RF ≥ 1.5, λ ≥ 1.5; layup rules | `python/design.py`; `04_max_stiffness.md` (statement still awaiting approval); `final/demo_design.txt` |
| search | exact search (branch and bound) ≤ 30 s, else GA + local search "not proven" | `python/design.py` (`EXACT_TIME_LIMIT`), `python/optimization/exhaustive.py` |
| GA plot | case C7, seed 0: best λ (8 × 8 Ritz) per evaluation, exact optimum 2.880 reached after 3383 designs | `src/data/ga_C7_t0125_N24_seed0.json` (`src/poster_scripts/run_ga_c7_seed0.py`) |
| checks | MATLAB strength PASS; Ritz 1.699 vs polynomial Ritz 1.698; QI needs 32 plies, 25 % more | `deliverables/autorun_20261209/final/demo_design.txt` |
| modes, λ | optimum λ = 1.70, quasi-isotropic 24 plies λ = 1.32 (16 × 16 Ritz) | `src/data/buckling_modes.npz`, `src/data/laminate_buckling.json` |
| stack | [−45/45₂/−45/45/−45₂/45/90/0₂/90]s, 24 plies, exact search 1.6 s | `laminate_buckling.json`; `final/demo_design.txt` |

## F6 random forest (`src/f6_random_forest.py`)

| on the figure | value | source |
|---|---|---|
| inputs | fibre class, matrix family, Vf; CFRP = carbon / epoxy, Vf 0.589 | `python/ml.py`; `src/data/rf_data.json` |
| training rows | T300/5208, Scotchply 1002, Kevlar 49/epoxy, AS4/3501-6 | `python/composite_lamina_dataset_v4.csv` |
| forest and tree | 300 trees, depth 4; first tree of the E1 forest with its splits and leaf values | `src/data/rf_E1_tree0.json` |
| log | request A07: "ML prediction (group CFRP)", E1 = 140.5 GPa … | `agent_eval/run_ollama_1.json` (`log`) |
| warning | "the result is for reference only" | `python/design.py` (`ML_WARNING`) |
| strip | LOOCV E1: R² 0.44, MAE 21.3 GPa (33.3 GPa for the mean); R² of the 9 properties | `python/model/loocv_results.json`; `src/data/rf_E1_loocv.json` |

## F7 thick plate (`src/f7_fsdt_fem.py`)

| on the figure | value | source |
|---|---|---|
| kinematics | u = u₀ + z φx, κ = 5/6 | `python/fsdt.py` (docstring, `K_SHEAR`) |
| element | CS-DSG3, 5 DOF per node; code by Dr. Nguyễn Sỹ Ngọc | `matlab/fsdt/csdsg3_laminate_plate.m`, `matlab/fsdt/csdsg3_source/NOTICE.md` |
| example | CFRP [0/90]s, 200 × 200 mm, 0.5 MPa, a/h = 25; 64 × 64 mesh, 20,349 unknowns; w field | `src/data/fsdt_plate.json`, `src/data/fsdt_plate.npz` (`src/data_fsdt.py`) |
| validation | 60/60 checks; error of w vs Navier per mesh at a/h = 10 (≤ 0.12 % at 64 × 64) | `deliverables/autorun_20261209/fsdt/fsdt_validation.json` |
| strip | w/w_CLT − 1: +54 % at a/h = 10, +0.56 % at 100; example +4.5 %; FEM/CLT − 1 = 0.18 % at a/h = 10 000; a/h < 20 = thick | `fsdt_validation.json`, `fsdt_plate.json`, `python/plate.py` |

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
