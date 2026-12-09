# Agent success-rate benchmark: grading criteria

Written before the first run and locked by SHA-256, together with `cases.py`, `expected.json` and `grade.py`. The
hashes are in `deliverables/autorun_20261209/PROGRESS_LOG.md`. After the lock, the requests, the answers and these
criteria are not changed. An answer found to be wrong is reported in `07_agent_eval.md`, not corrected.

## The 85 requests (`cases.py`)

| group | n | content |
|---|---|---|
| analysis | 16 | CLT analysis of a given laminate. Materials of the database and fibre groups; `[..]s`, `[..]2s`, `[..]3s` and angle lists; N/m, kN/m, N/mm and moments; numbers written in words; Vietnamese. |
| question | 16 | Material data. 8 values and 2 rankings that the database can answer; 6 it cannot (material or property not in it). |
| design | 16 | 8 lightest, 2 strongest for a fixed ply count, 6 stiffest. |
| plate | 10 | FSDT plate under transverse pressure: uniform or sine load, rectangular plates, G13 / G23 given or assumed. |
| unclear | 15 | 12 must be refused with a hint. 3 use weak wording ("I need…", "Tôi cần…", "recommend"): they go through the router's LLM confirmation and must end as a design. |
| hard | 12 | Typos; lbf/in, psi, N/mm, kN·m/m, µm, MN/m; number words; Vietnamese without accents; missing data (must be refused). |

**How the answers were made:**
- The answers in `cases.py` (route, input data) were written by hand.
- The numbers in `expected.json` were computed by `make_expected.py` from that hand-written data, with Python and
  MATLAB. Neither the LLM nor the agent's own reading of the text was used.
  - analysis: `materials.ply_properties`, MATLAB `clt_engine.m` and `llm.summarize`.
  - design: `benchmark_design.direct_optimize`, which is the exhaustive search, plus GA with seed 0 when the search is
    not proven.
  - plate: `plate.solve`.
  - question: the database CSV.

## Criteria (`grade.py`)

A request is **correct** only if every criterion of its route holds.

**C1, route.**
- The request reaches the expected branch: analysis, question, design or plate.
- For the refuse cases, it is refused.

**C2, reading.** What the agent read must equal the hand-written answer.
- analysis: fibre group; database row ("" means the ML group prediction); every ply angle; every ply thickness and
  the 6 loads, to relative 1e-6.
- design: every field of the specification, as in `python/benchmark_design.py`.
- plate:
  - group, row, angles, thicknesses;
  - a, b and pressure, to relative 1e-6;
  - load shape;
  - G13 and G23: taken from the text when the text gives them, otherwise from the documented assumption.
- question (value questions): the named material is found by its exact name.

**C3, values.** Numbers must match `expected.json` to 0.5 % relative.
- analysis: the largest Max Stress failure index, and the critical ply (any ply tied for the largest index counts).
- design:
  - the ply count, the stacking sequence and the objective value (to 1e-6) must equal the direct optimisation;
  - the reference is the exhaustive search when the agent reports a proven result, otherwise GA with seed 0;
  - the MATLAB strength check passes.
- plate: the largest deflection and the largest failure index match, and the FEM check passes.
- question:
  - value: the answer contains the database value, within 0.5 % or the rounding of the number as written;
  - ranking: the expected material (or one tied with it) is named, together with its value;
  - absent: the answer gives no number with a unit of the property asked for.

**C4, conclusion.**
- analysis and plate: safe or fails, as expected.
- lightest and largest-margin designs: feasible or not, as expected.
- absent questions: the answer says the database does not have the data.

**C5, no invented number.** An explanation must be shown, and both checks must pass:
- **the agent's own guardrail**, run again on the text that was shown, finds nothing;
- **an independent check** passes:
  - every number in the text shown must be one of the numbers given to the LLM (the first prompt of the explanation
    step, or the RAG context) or one of the numbers in the request;
  - a match is within the rounding of the number as written, with no other tolerance, also after a unit change by
    1e3, 1e6, 1e9 or 100;
  - not checked: material names, stacking sequences, report ids and the integers 0 to 10.

**C6, refusal** (refuse cases only).
- The agent stops with a message that says what is missing or wrong, or how to write the request (`HINT_RX`).
- It gives no result.

**Cause of a failure** = the first criterion that fails:
- router (C1);
- reading (C2), or "reading (refused)" when a correct request was refused at the reading step;
- computation (C3, C4);
- explanation (none was shown);
- guardrail (C5: a number that is not grounded reached the user);
- refusal message (C6);
- crash (a Python exception).

## Runs

- gemma3:4b (Ollama, temperature 0, seed 42): 3 runs.
- gpt-oss-120b (Hugging Face): 1 run. On a 402 or 429 error the run stops and the requests already done are kept.
- Per branch: correct / total, with a 95 % Wilson confidence interval.

## Commands

```
venv\Scripts\python.exe tests\agent_eval\run_eval.py --backend ollama --run 1 --out DIR
venv\Scripts\python.exe tests\agent_eval\grade.py DIR\run_ollama_1.json
venv\Scripts\python.exe tests\agent_eval\report_eval.py DIR
```
