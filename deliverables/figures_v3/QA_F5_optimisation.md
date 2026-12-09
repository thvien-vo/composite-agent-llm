# QA F5_optimisation

Question: How does the agent find the optimal stacking sequence, and how does it prove it?

| # | check | result | detail |
|---|---|---|---|
| 1 | size 496 ± 2 pt, ratio 2:1–3:1 | pass | PDF 497.0 × 241.0 pt (17.53 × 8.50 cm), ratio 2.06:1, 1 page |
| 2 | text ≥ 6 pt, fonts embedded, no Type 3 | pass | smallest text 6.2 pt (61 spans; KaTeX zero-width spacers ignored); 6 fonts, all embedded: True; Type 3: 0 (Arial-BoldMT, Arial-ItalicMT, ArialMT, Consolas, KaTeX_Main-Regular, KaTeX_Math-Italic) |
| 3 | palette colours only | pass | 239 colours in the source, outside the palette and its tints: none (icon and logo artwork excluded, inserted unaltered) |
| 4 | icon in every block, label ≤ 4 words | pass | 7 blocks; without icon: none; label > 4 words or sentence: none; icon < 1/3 of block height: none; largest label 4 words |
| 5 | regions: tint, header, number | pass | 4 stage regions (1 Goal, 2 Search, 3 Check, 4 Result); tint 22 %, header bar and number circle on each: True |
| 6 | arrow styles, legend, no arrow over text | pass | arrow styles ['stage', 'tool'] (one style = one meaning, drawn by one function each); legend needed: False, present: False; arrows over text: none; arrow crossings: 0 |
| 7 | ≥ 2 real items, sources | pass | 11 real items (code, laminate, log, math, plot, query); source files missing: none |
| 8 | red = error, green = pass, ply colours | pass | red (#C2185B) used for: nothing; outside error meaning: none; pass marks: 1, fail marks: 1; ply drawings 1, colours as specified: True |
| 9 | logos unaltered, credit line in README | pass | logos ['skill-icons:matlab-light']: inserted from the icon set unchanged, aspect ratio kept; README icon and trademark line: True |
| 10 | PNG 600 dpi from the PDF, no cut text | pass | PNG 4142 × 2008 px = 600 dpi, made from the PDF by PyMuPDF; text outside the page: none; spelling: see visual check |

Text boxes that touch (estimate, for the visual check): none

Real content:

- math: problem statement: min N or max lambda s.t. RF >= 1.5, lambda >= 1.5 — `python/design.py`
- query: demo request: IM7/8552, Nxy = 40 kN/m, layup rules — `deliverables/autorun_20261209/final/demo_design.txt`
- plot: GA convergence, case C7, seed 0 — `docs/figures/src/data/ga_C7_t0125_N24_seed0.json`
- log: checks of the demo design: MATLAB PASS, Ritz 1.699 vs 1.698, QI 32 plies — `deliverables/autorun_20261209/final/demo_design.txt`
- plot: first buckling mode, optimum 24 plies — `docs/figures/src/data/buckling_modes.npz`
- math: lambda_16x16 optimum — `docs/figures/src/data/laminate_buckling.json`
- plot: first buckling mode, QI 24 plies — `docs/figures/src/data/buckling_modes.npz`
- math: lambda_16x16 QI 24 — `docs/figures/src/data/laminate_buckling.json`
- laminate: stacking sequence (24 plies) — `docs/figures/src/data/laminate_buckling.json`
- code: optimum stacking sequence (notation) — `docs/figures/src/data/laminate_buckling.json`
- math: lambda_16x16 of the optimum — `docs/figures/src/data/laminate_buckling.json`

Icons: fluent-emoji-flat:abacus (MIT), fluent-emoji-flat:balance-scale (MIT), fluent-emoji-flat:check-mark-button (MIT), fluent-emoji-flat:cross-mark (MIT), fluent-emoji-flat:dna (MIT), fluent-emoji-flat:feather (MIT), fluent-emoji-flat:flexed-biceps (MIT), fluent-emoji-flat:magnifying-glass-tilted-right (MIT), fluent-emoji-flat:straight-ruler (MIT)

Logos: skill-icons:matlab-light (MIT)

## Visual check

Looked at the 600 dpi PNG (whole figure; regions 1-3 cropped), 09/12/2026.

- Spelling: rules, statuses, λ values and the stacking sequence are copied from demo_design.txt and
  laminate_buckling.json (asserted in f5_optimisation.py).
- First draft: the "RF_strength" subscript was 5.3 pt and the "MATLAB: PASS" sub-label ran over the block border.
  **Fixed**: RF without subscript plus a one-line key; sub-label "PASS" next to the MATLAB logo; `block()` now refuses
  a label or sub-label wider than its block.
- Colour: orange = optimisation, purple = checks; plies in the four ply colours with a key; buckling modes in orange
  tints; ✓/✗ for λ ≥ 1.5.

Comparison with Trae Agent and S1-NexusAgent:
1. S1-NexusAgent reads in four numbered stages with one picture of the result at the end; same here (goal, search,
   check, result). Kept.
2. Trae marks the fallback path with a dashed arrow and a short condition; here "> 30 s" on the dashed arrow from the
   exact search to the GA. Kept.
3. Weaker: the GA plot is a different case (C7) from the demo problem, which the exact search solved in 1.6 s; the
   plot title says "case C7" so the two are not mixed up. Kept.
