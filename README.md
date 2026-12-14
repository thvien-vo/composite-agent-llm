# CompositeAgent

**An LLM agent for composite laminates in which the language model only reads the request and explains the result;
every number comes from deterministic code (CLT, FSDT finite elements, exact search and genetic algorithms) and is
checked by Python before it is shown.**

![Overview of CompositeAgent](docs/figures/F1_overview.png)

*Figure 1. A request in English or Vietnamese is classified by Python rules, read into a fixed form by the LLM and
checked by Python, computed by one of four branches, and explained by the LLM under a numeric guardrail. Example:
the design request of the demo (24 plies, proven optimum, λ = 1.70). Bottom strip: answers about material names that
are not in the database, without a guessed number, by `gemma3:4b` alone (12/39) and with the Python checks (39/39).*

## Highlights

- **Four branches:**
  - laminate analysis with Classical Laminate Theory (CLT, MATLAB);
  - design of the lightest or the stiffest stacking sequence (exact search with proven bounds, else GA + local
    search);
  - thick plates with first-order shear deformation theory (FSDT, CS-DSG3 finite elements, checked against Navier);
  - questions on a database of 48 lamina systems, data v2 (retrieval + exact-name gate); `COMPOSITE_DATA=v1`
    switches back to the 25 lamina systems of the earlier results.
- **The LLM never produces a number that is shown without a check:**
  - the values it copies from the request are matched against the text;
  - every number, quantity name and comparison in its explanations is matched against the computed data;
  - one retry, then a text written by Python.
  - 15 of the 15 places in the answers that show numbers are covered
    ([guardrail report](deliverables/autorun_20261209/03_guardrail.md)).
- **Classic benchmarks reproduced:** Le Riche & Haftka laminate buckling problems, 26 printed values within 0.032 %,
  minimum-mass designs of 48 plies as published ([benchmark report](deliverables/autorun_20261209/05_benchmark_kinh_dien.md)).
- **Measured end to end on 85 new requests** written before the first run (grader locked by SHA-256): 71/85 correct
  with `gpt-oss-120b`, 68/85 with the offline `gemma3:4b`
  ([evaluation report](deliverables/autorun_20261209/07_agent_eval.md)); measured on data v1, to be re-measured on
  data v2.

## How it works

### Request type: Python rules first

<p align="center"><img src="docs/figures/F2_router.png" alt="Router" width="100%"></p>

`python/router.py` decides from cues in the text:
- analysis of a given laminate;
- a design request;
- a thick-plate problem: only with a pressure and its unit and a stacking sequence;
- a question on the material data.

The LLM is asked only to confirm weak design wording such as "I need a laminate that can carry …". Any other answer
than "design" is refused, and unclear text is refused with a hint of what to write.

### Reading the request and the guardrail

<p align="center"><img src="docs/figures/F4_guardrail.png" alt="Guardrail" width="100%"></p>

**Reading.** The LLM copies the values and units of the request into a fixed JSON form (`python/schemas.py`,
`python/llm.py`). Python then:
- expands the stacking sequence (`[0/90]2s` → 8 plies);
- converts the units;
- checks that each value is written in the text with its unit;
- states the defaults it used.

A load without a clear direction is refused, not guessed.

**Explaining.** The explanation of the result is accepted only if:
- every number is a value of the computed data;
- each number is named as the quantity it is;
- every comparison with a threshold (for example "1.70 ≥ 1.5") is true;
- the verdict matches the computed one.

If the first explanation fails, the LLM gets one retry with the list of problems. If that also fails, a text written
by Python is shown. Figure 4 uses a real sentence of `gemma3:4b` that an older guardrail let through and the
comparison check now rejects, and the log of a request that fails twice. Its strip shows which text was shown in the
85-request evaluation (69 requests with an explanation) and the counts of the comparison check.

### Stacking-sequence design: exact search, else GA

<p align="center"><img src="docs/figures/F5_optimisation.png" alt="Optimisation" width="100%"></p>

`python/design.py` and `python/optimization/`:
- **Objectives:** the fewest plies, the stiffest laminate with a fixed ply count, and the modes listed in
  [Design modes](#design-modes).
- **Constraints:** Max Stress and Tsai-Wu with a safety factor, and Rayleigh-Ritz buckling with D16, D26 and shear of
  both signs.
- **Design rules:** symmetric, balanced, ≥ 10 % of the plies in each direction, ≤ 4 identical plies in a row; angles
  0, ±45, 90.
- **Search:**
  - the exact search with proven bounds runs first (30 s per request in the agent);
  - if it cannot finish, the agent uses GA + local search and reports the best design found together with the
    proven lower bound.
- **Checks of every design:**
  - strength again in MATLAB (`matlab/clt_engine.m`);
  - buckling with an independent polynomial Ritz solution;
  - comparison with the smallest quasi-isotropic laminate.

### Design modes

Python rules choose the mode from the words of the request (English or Vietnamese) and print `mode: ...`. When a
request names two objectives, the earlier rules decide and a note says so. Every mode keeps the design rules and the
constraints above (strength safety factor ≥ 1.5; buckling factor ≥ 1.5 under compression or shear). Each result has
one of four statuses: `proven_optimal`, `feasible_not_proven`, `infeasible` or `timeout_no_design`.

| Mode | What it finds | Example request |
|---|---|---|
| `min_plies` | The fewest plies. | "Design the lightest IM7/8552 laminate for a shear load Nxy = 40 kN/m." |
| `max_stiffness` | The largest buckling factor for a fixed ply count (under tension: the smallest in-plane compliance). | "Design the stiffest IM7/8552 laminate with 24 plies for Nx = -10 kN/m." |
| `min_compliance` | The smallest in-plane compliance c = NᵀA⁻¹N for a fixed ply count. A depends only on the plies per angle, so the order comes from the tie-breaks: strength factor, then D in the main load direction, then the lexicographic order. | "Design the laminate with the highest in-plane stiffness, 16 plies, IM7/8552, Nx = 500 N/mm" |
| `max_bending` | The largest D11, D22 or D66 for a fixed ply count. A request without the direction is refused with a hint. | "Maximize the bending stiffness D11 of a 24-ply IM7/8552 laminate under Nx = -200 N/mm" |
| `pareto` | A Pareto set (NSGA-II) of (λ, in-plane stiffness), (λ, D11 or D22) or (plies, λ). The answer has a table of ≤ 10 designs, names the knee if there is one, and writes a CSV and a figure. For N ≤ 16 the set is compared with every valid sequence. | "Show the Pareto front of the buckling load factor and the bending stiffness D11 for a 16-ply IM7/8552 laminate under Nxy = 10 kN/m" |
| `material_compare` | The lightest laminate (kg/m² = plies × CPT × density) of every data v2 material that has all ply properties, a density and a CPT, ranked. Materials less than 3 % above the lightest are marked tied within data uncertainty (nominal CPT, source density). Excluded materials are listed with the reason. | "Which material gives the lightest laminate for Nx = -300 N/mm and Nxy = 50 N/mm?" |

### Material data: retrieval with an exact-name gate

<p align="center"><img src="docs/figures/F3_rag.png" alt="RAG" width="100%"></p>

`python/rag.py` ranks the database rows by embedding similarity (`nomic-embed-text`) plus a name-match score
(1.00 for the full or short name; 0.25 per fibre or resin word, at most 0.50; whole words only, so T300 is not found
in T3000, and words such as "gsm", "tape" or "NCAMP" and lone numbers do not count). The figure was drawn with the
earlier substring match (T300/5208 then scored 0.50 for "T3000/5208"; now 0.25). Values
are passed to the LLM only for a material whose name is written in the question. For a near name, such as T3000/5208 for
T300/5208, the LLM is told that the name is not in the database and gets the nearest names, never their numbers. Every property number in the answer
must be a value of the matched material, and every report id must be the source of that material.
With data v2 the answer also carries the page of the value, the label "typical datasheet value" for data-sheet rows,
"discontinued" when it applies and the definition of the shear strength S used; Python adds any of them that the LLM
leaves out.

### Material data: one setting

`python/dataset.py` chooses the data set for every part of the agent (name lookup, analysis, design, plate,
retrieval and the guardrails):
- **data v2 (default):** `data/materials_v2.csv`, 48 lamina systems (the 25 of v1 and 23 new ones from data sheets,
  MIL-HDBK-17-2F and qualification reports), retrieval index `python/rag_index_v2.json`;
- **data v1:** `COMPOSITE_DATA=v1`, `python/composite_lamina_dataset_v4.csv` and `python/rag_index_v1.json`, to
  reproduce the earlier results.

With data v2, a named material is used with its own values only:
- a value missing from the database is not filled by the Random Forest or any other value; the request is refused
  with the list of missing properties, which the user can give in the request ("E2 = 9 GPa");
- a value flagged as anomalous (nu12 = 0.164 of T40-800/5215) is used as reported, with a warning; the flag only
  keeps it out of the Random Forest training;
- data-sheet values are computed normally and labelled "typical datasheet value" with their source;
- S is the first of S at 5 % shear strain, the maximum of the ±45 tension test, the maximum of the V-notch test and
  S as reported; the definition used is printed;
- the database ply thickness is printed for information; the default ply thickness of the design mode is unchanged.

### Generic material names: Random Forest

<p align="center"><img src="docs/figures/F6_random_forest.png" alt="Random forest" width="100%"></p>

When the text names only a material group (CFRP, GFRP, Kevlar), `python/ml.py` predicts the nine ply properties with
Random Forest models trained on the 25 lamina systems of data v1 (`python/model/`, not retrained on data v2). The
result is labelled "ML prediction" and is
for reference only. The strip of Figure 6 shows the leave-one-out test: E1 predicted with a mean error of 21.3 GPa
(33.3 GPa when the mean of the data is used), and R² of the nine properties.

### Thick plates: FSDT finite elements

<p align="center"><img src="docs/figures/F7_fsdt_fem.png" alt="FSDT" width="100%"></p>

`python/plate.py` and `matlab/fsdt/`:
- **Problem:** a simply supported rectangular laminated plate under uniform or sinusoidal pressure.
- **Solver:** FSDT with the CS-DSG3 triangle, 64 × 64 mesh in MATLAB.
- **Origin of the element code:** adapted from the CS-DSG3 code by Dr. Nguyễn Sỹ Ngọc, used with permission
  ([`NOTICE.md`](matlab/fsdt/csdsg3_source/NOTICE.md)).
- **Checks by Python before the answer:**
  - the closed-form Navier solution;
  - the change from a 32 × 32 mesh;
  - the share of transverse shear;
  - the sensitivity to the transverse shear moduli.

## Results

All numbers below are copied from the reports in this repository. The plotting scripts and the source of every number
are listed in [`docs/figures/SOURCES.md`](docs/figures/SOURCES.md).

**Data used:** the results that depend on the material data were measured on data v1 (25 lamina systems) and are to
be re-measured on data v2; `COMPOSITE_DATA=v1` reproduces them.

### Classic benchmarks (Le Riche & Haftka)

<p align="center"><img src="docs/figures/R1_classic_benchmarks.png" alt="Benchmarks" width="560"></p>

**Reference.** R. Le Riche, *Optimization of composite structures by genetic algorithms*, PhD dissertation, Virginia
Polytechnic Institute and State University, 1994, Chapters 3 and 4. The same model as the source is used: closed-form
buckling, D16 = D26 = 0, m, n ≤ 5.

| check | result |
|---|---|
| printed buckling factors of published designs | 26/26 within 0.032 %; 25/26 within 0.00015 % |
| exact optimum of the 4 fixed-thickness problems | 3 equal to the published optimum; 1 (Ny/Nx = 0.25) +0.031 % above the published GA design |
| minimum-mass problem, 3 load cases | 48 plies in 3/3, as published |
| automatic checks (`tests/benchmarks/run_benchmarks.py`) | 63/63 |

Source: [`deliverables/autorun_20261209/05_benchmark_kinh_dien.md`](deliverables/autorun_20261209/05_benchmark_kinh_dien.md).

One value differs by more than 1 %. It is λ_cr of the best 52-ply design of load case 1: 1.2619 here, 1.201 in the
thesis. The thesis calls it a design "obtained", not an optimum by λ; the details are in the report.

### End-to-end success rate

<p align="center"><img src="docs/figures/R2_success_per_branch.png" alt="Success rate" width="560"></p>

**Test set.** 85 new requests in six groups: analysis, question, design, plate, unclear and hard wording. They were
written before the first run, with the expected answers and the grader locked by SHA-256.

| expected route | n | `gpt-oss-120b` (main) | `gemma3:4b` (offline) |
|---|---|---|---|
| analysis | 22 | 17/22 = 77.3 % [56.6; 89.9] | 13/22 = 59.1 % [38.7; 76.7] |
| design | 22 | 18/22 = 81.8 % [61.5; 92.7] | 17/22 = 77.3 % [56.6; 89.9] |
| plate (FSDT) | 11 | 11/11 = 100 % [74.1; 100] | 11/11 = 100 % [74.1; 100] |
| question | 16 | 14/16 = 87.5 % [64.0; 96.5] | 16/16 = 100 % [80.6; 100] |
| refuse | 14 | 11/14 = 78.6 % [52.4; 92.4] | 11/14 = 78.6 % [52.4; 92.4] |
| **all** | **85** | **71/85 = 83.5 % [74.2; 89.9]** | **68/85 = 80.0 % [70.3; 87.1]** |

- **Runs:** `gpt-oss-120b` ran once per request. `gemma3:4b` (temperature 0, seed 42) ran 3 times with the same grade
  on all 85 requests.
- **Intervals:** brackets are 95 % Wilson intervals.
- **Grader false alarms:**
  - the locked grader removes every bracketed text to skip stacking sequences, which also removes the per-ply data
    list, so correctly quoted per-ply values are flagged as unsupported;
  - with that check corrected, after the runs, the scores are 74/85 and 76/85 (open diamonds in the figure);
  - every failure was also read by hand; the causes, and the remaining real failures, are listed in the report.

Source: [`deliverables/autorun_20261209/07_agent_eval.md`](deliverables/autorun_20261209/07_agent_eval.md).

### Retrieval: no number for a name that is not in the database

<p align="center"><img src="docs/figures/R3_rag_before_after.png" alt="RAG before and after" width="560"></p>

**Test.** Questions on names that are close to, but not in, the database (set A), and on names that are in it
(set B). `gemma3:4b`, 3 runs of each question.

| set | before | after |
|---|---|---|
| A, name not in the database: answer without numbers | 12/39 | 39/39 |
| B, name in the database: correct value | 42/42 | 42/42 |

A deliberately wrong fake LLM is stopped by the Python checks in 27/27 cases.

Source: [`deliverables/autorun_20261209/02_rag_no_guess.md`](deliverables/autorun_20261209/02_rag_no_guess.md).

### Stiffest laminate against the quasi-isotropic laminate

<p align="center"><img src="docs/figures/R4_max_stiffness_vs_QI.png" alt="Stiffness" width="560"></p>

**Problem.** IM7/8552, 0.5 m × 0.5 m simply supported plate, safety factor 1.5. Each design is compared with the
quasi-isotropic laminate `[0/45/-45/90]ns` with the same ply count. The measure:
- loads that can buckle the plate: increase of the buckling factor λ (16 × 16 Ritz terms);
- tension only: decrease of the in-plane compliance.

| load case | 0.125 mm plies | 0.18288 mm plies |
|---|---|---|
| C1 uniaxial tension (compliance) | −50.3 % | −52.4 % |
| C2 biaxial tension (compliance) | −17.6 % | −17.4 % |
| C3 uniaxial compression (λ) | +26.2 % | +28.7 % |
| C4 biaxial compression (λ) | +26.2 % | +26.2 % |
| C5 pure shear (λ) | +25.5 % (best known; search incomplete after 3600 s, gap 0.455 %) | +26.9 % |
| C6 tension + shear (λ) | +88.8 % | +102.9 % |
| C7 compression + shear (λ) | +28.3 % | +31.5 % |

- **Proven optima:** 14 of the 16 problems. C5 at 0.125 mm is incomplete (above). C8, a very large load, has no
  feasible design within 64 plies at 0.125 mm; at 0.18288 mm it needs 64 plies and has no quasi-isotropic laminate
  to compare with, so it is not drawn.
- **Agent:** 8 design requests in words that ask for the stiffest laminate give the same stacking sequence and the
  same λ (or compliance) as `results.csv`, with both models; 10/10 end-to-end cases are correct
  ([report](deliverables/autorun_20261209/04_max_stiffness.md)).

Source: [`deliverables/optimization/stiffness_step2/summary.md`](deliverables/optimization/stiffness_step2/summary.md),
`results.csv`.

### Other checks

| check | result | source |
|---|---|---|
| FSDT: own Navier solution vs published FSDT values (Natarajan et al., arXiv:1312.4032, Table 2) | 8/8 within 0.061 % | [`06_fsdt_fem.md`](deliverables/autorun_20261209/06_fsdt_fem.md) |
| FSDT: CS-DSG3 (64 × 64) vs Navier, a/h = 4 to 100, w and stresses | within 0.5 %; 60/60 validation checks | [`06_fsdt_fem.md`](deliverables/autorun_20261209/06_fsdt_fem.md) |
| Python CLT vs MATLAB `clt_engine.m` | 60/60 random laminates, largest relative difference 2.5 × 10⁻¹⁵ | [`BAO_CAO_LOP1.md`](deliverables/optimization/BAO_CAO_LOP1.md) |
| optimisation test suite (pytest) | 154/154 | `python/optimization/tests/` |
| Random Forest, leave-one-out over 25 materials | R² = 0.44 (E1), 0.30 (G12), 0.31 (Xt); below 0.13 or negative for the other six properties | `python/model/loocv_results.json` |

## Installation

**Tested environment:**
- Windows 11;
- Python 3.12;
- MATLAB R2025a with the MATLAB Engine API for Python (the engine version must match the MATLAB release);
- [Ollama](https://ollama.com).

```bat
git clone <repository URL>
cd CompositeAgent
py -3.12 -m venv venv
venv\Scripts\python.exe -m pip install -r python\requirements.txt
venv\Scripts\python.exe -m pip install -r python\optimization\requirements-opt.txt
ollama pull gemma3:4b
ollama pull nomic-embed-text
```

**Main LLM (optional).** `openai/gpt-oss-120b` is used through Hugging Face Inference Providers. The token is read
from the environment variable `HF_TOKEN`; it is never stored in the repository. Hugging Face chooses the inference
provider (`auto`); set `HF_PROVIDER` to use a given one. Without a token, or when the service is unavailable, the agent
uses `gemma3:4b` on Ollama.

**Prebuilt files:**
- the Random Forest models are included in `python/model/`;
- the retrieval index is built on first use.

## Quick start

The outputs below were recorded with data v1; with data v2 the retrieval scores differ slightly.

**Analysis of a given laminate.** The material is generic, so the ply properties come from the Random Forest:

```bat
venv\Scripts\python.exe python\main.py "CFRP [0/90]s, 0.125 mm plies, Nx = 1 kN/m"
```

```text
[1/4] LLM reads the problem ...
  material : CFRP
  plies    : 4  angles = [0.0, 90.0, 90.0, 0.0]
  loads    : Nx=1000  Ny=0  Nxy=0 N/m   Mx=0  My=0  Mxy=0 N*m/m
[2/4] Ply properties ...
  source   : ML prediction (group CFRP)
[3/4] MATLAB computes CLT ...
  max failure index = 0.003715   (Max Stress; >= 1 means failure)
  critical ply      = 2 (angle 90 deg), same index in plies [2, 3]
  safety factor     = 269.2   -> SAFE
[4/4] LLM explains the result ...
===== EXPLANATION (LLM) =====
The maximum failure index = 0.003715 occurs in the critical ply = 2 (ply number) whose fibre angle is 90 deg. ...
[guardrail] every number in the explanation matches the CLT data and is named as what it is
```

**Question on the material data:**

```bat
venv\Scripts\python.exe python\rag.py "What is Xt of IM7/8552?"
```

```text
[1] IM7/8552           score 1.558 (similarity 0.558 + name match 1.00)
[2] IM7/8551-7         score 0.783 (similarity 0.533 + name match 0.25)   [name not in the question: values withheld]
[F] Database value looked up by Python: Xt (longitudinal tensile strength) of IM7/8552 = 2212 MPa
    (source: NCAMP NCP-RP-2009-028 Rev B, Table 3-3 p.37, RTD mean as-measured; status: verified_pdf)
=== ANSWER (Hugging Face (openai/gpt-oss-120b)) ===
Xt of IM7/8552 is 2212 MPa (source [1]: Source: NCAMP NCP-RP-2009-028 Rev B, Table 3-3 p.37, RTD mean as-measured).
[guardrail] every property number in the answer is a value of IM7/8552 (checked by Python)
[fact-check] the answer AGREES with the database value looked up by Python
```

**Design from a request in words:**

```bat
venv\Scripts\python.exe python\design.py "Design the lightest IM7/8552 laminate for a shear load Nxy = 40 kN/m."
```

```text
  loads    : Nx=0  Ny=0  Nxy=40000 N/m   (shear checked for +Nxy and -Nxy)
  objective: lightest (fewest plies); plies 8-64; safety factor 1.5
  search   : exact search optimal (1.4 s)
  RESULT   : [-45/45_2/-45/45/-45_2/45/90/0_2/90]s   24 plies (3 mm)  ->  proven optimum (exact search)
  margin   : 1.699 (required 1.5) governed by buckling, shear -Nxy  -> MEETS the safety factor
  check MATLAB clt_engine.m (strength): PASS  (largest relative difference Python/MATLAB 2.5e-15)
  check buckling (Nxy=40000): sine-series Ritz 1.699 vs independent polynomial Ritz 1.698 -> difference +0.05 %
  quasi-isotropic: smallest [0/45/-45/90]ns meeting the same constraints = 32 plies -> this design has 25.0 % fewer plies
[guardrail] every number in the explanation is one of the design data and is named as what it is
```

These outputs are shortened from real runs with `gpt-oss-120b` (full outputs in
[`deliverables/autorun_20261209/readme_examples/`](deliverables/autorun_20261209/readme_examples/); total times printed:
7.8 s and 10.8 s).

**Other commands:**
- add `--backend ollama` to run offline, and `--lang vi` for a Vietnamese explanation;
- `run_demo.bat` runs a complete demo;
- `venv\Scripts\python.exe tests\run_checks.py --out <folder>` runs every deterministic test.

## Repository structure

```
python/
  main.py, router.py          agent entry point and request type
  llm.py, schemas.py          LLM reading, explanation and guardrails
  compare_check.py            check of comparisons in explanations
  design.py                   design from a request in words
  design_modes.py, mode_words.py   design modes min_compliance, max_bending, pareto, material_compare
  material_compare.py         lightest laminate of each material, ranked by kg/m2
  plate.py, fsdt.py           thick-plate branch, Navier solution
  rag.py                      material questions with sources
  dataset.py                  choice of the material data (COMPOSITE_DATA: v2 by default, v1)
  materials.py, ml.py, model/ measured properties and Random Forest models
  composite_lamina_dataset_v4.csv   data v1: 25 lamina systems with their sources
data/
  materials_v2.csv            data v2: 48 lamina systems (materials_v2_long.csv: one value per line, with its page)
  optimization/               CLT, failure criteria, Ritz buckling, exact search, GA, NSGA-II (pareto.py), the
                              exact searches of the design modes (modes.py), pytest suite
matlab/
  clt_engine.m                CLT engine
  fsdt/                       CS-DSG3 plate element (see its README for the origin of the code)
tests/                        evaluation and check suites (agent_eval, benchmarks, fsdt, guardrail, rag_no_guess, ...)
docs/figures/                 figures of this README, their sources and SOURCES.md
deliverables/                 reports and result files (several reports are in Vietnamese)
```

## Limitations

- **Small models need the guardrail.** `gemma3:4b` writes wrong comparisons and wrong numbers in some explanations.
  In the evaluation its first explanation was rejected in 15 of 69 requests: 5 were corrected by the retry and 10
  were replaced by a Python text. The guardrail checks
  values, quantity names, comparisons and verdicts. It does not understand every sentence: qualitative statements
  without numbers are not checked.
- **The test sets are small and written by the project.** The success rates have wide confidence intervals (the 95 %
  interval of the overall rate is about 16 points wide, and wider per branch). The router and the guardrails use keyword rules in English and
  Vietnamese, so unusual wording is refused or answered with a Python text.
- **FSDT branch:** only simply supported rectangular plates, uniform or sinusoidal pressure, static and linear.
  Transverse shear stresses come from the constitutive law (constant in each ply).
- **Optimisation:**
  - in-plane loads, one load case (or ±Nxy), angles 0/±45/90, symmetric and balanced laminates;
  - Ritz buckling values are upper bounds, and "proven" means proven in the 8 × 8 Ritz model;
  - the exact search may not finish within its time limit; the best design found is then reported, with the gap.
- **The "stiffest laminate" problem statement awaits review by the supervisor.** That covers the choice of the ply
  count, the objective and the tie-breaking order; the results above may change with it.
- **Material data:**
  - 48 lamina systems (data v2) at room temperature, dry; 6 of them are typical data-sheet values;
  - 18 of the 23 new materials miss at least one of the nine ply properties, so they are refused unless the request
    gives the missing values;
  - strengths are mean values, not design allowables;
  - the Random Forest reaches R² ≥ 0.3 only for E1, G12 and Xt (0.13 or less, or negative, for the other six
    properties), so designs with predicted properties are for reference only;
  - retrieval needs the material name written in the order of the database.
- **Code of others:** the CS-DSG3 element routines in `matlab/fsdt/csdsg3_source/` are by Dr. Nguyễn Sỹ Ngọc and
  are used with the author's permission. They are not under the licences of this repository; reusing them needs the
  author's permission (see [License](#license) and `matlab/fsdt/csdsg3_source/NOTICE.md`).

## Supervisors

- Dr. Nguyễn Sỹ Ngọc — Ho Chi Minh City University of Technology (HCMUT), VNU-HCM
- Prof. Masaaki Nishikawa — Kyoto University

Dr. Nguyễn Sỹ Ngọc is also the author of the CS-DSG3 code (FSDT plate elements) that the plate mode is built on; it
is used with the author's permission, see [`NOTICE.md`](matlab/fsdt/csdsg3_source/NOTICE.md).

## Citation

Coming soon.

## License

- **Code** (`python/`, `matlab/`, `tools/`, `tests/`, scripts): MIT, see [`LICENSE`](LICENSE).
- **Data, figures and reports** (`data/`, `python/composite_lamina_dataset_v4.csv`, `docs/figures/`, `deliverables/`):
  CC BY 4.0, see [`LICENSE-data`](LICENSE-data). The material values are facts from the original sources given in each
  row; cite those sources too when you reuse the data.
- **Not under these licences**, see [`NOTICE`](NOTICE): the CS-DSG3 element code by Dr. Nguyễn Sỹ Ngọc, and the icons
  and logos in `docs/figures/assets/`.

## Data sources

- NCAMP qualification reports (Wichita State University, NIAR): 15 material systems of data v1 and 4 of data v2;
  values checked on the PDF page.
- S.W. Tsai, H.T. Hahn, *Introduction to Composite Materials*, 1980: 5 material systems.
- P.D. Soden, M.J. Hinton, A.S. Kaddour, *Composites Science and Technology* 58 (1998) 1011–1022 (World-Wide Failure
  Exercise): 5 material systems.
- MIL-HDBK-17-2F, *Composite Materials Handbook*, Volume 2, 2002: 13 material systems (data v2).
- Manufacturer data sheets (Toray Composite Materials America, Hexcel): 6 material systems (data v2), typical values.
- R. Le Riche, PhD dissertation, Virginia Polytechnic Institute and State University, 1994: optimisation benchmarks.

## Figure credits

Icons: Microsoft Fluent Emoji (MIT), SVG Logos by Gil Barbara (CC0 1.0), Skill Icons by tandpfun (MIT). Product logos
are trademarks of their respective owners and are used for identification only. The icon files, their sources and
the licence texts are in [`docs/figures/assets/`](docs/figures/assets/ATTRIBUTION.md).
