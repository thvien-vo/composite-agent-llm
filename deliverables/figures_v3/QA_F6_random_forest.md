# QA F6_random_forest

Question: What does the ML model predict, and how far can it be trusted?

| # | check | result | detail |
|---|---|---|---|
| 1 | size 496 ± 2 pt, ratio 2:1–3:1 | pass | PDF 497.0 × 241.0 pt (17.53 × 8.50 cm), ratio 2.06:1, 1 page |
| 2 | text ≥ 6 pt, fonts embedded, no Type 3 | pass | smallest text 6.0 pt (50 spans; KaTeX zero-width spacers ignored); 4 fonts, all embedded: True; Type 3: 0 (Arial-BoldMT, ArialMT, Consolas, Consolas-Bold) |
| 3 | palette colours only | pass | 9 colours in the source, outside the palette and its tints: none (icon and logo artwork excluded, inserted unaltered) |
| 4 | icon in every block, label ≤ 4 words | pass | 3 blocks; without icon: none; label > 4 words or sentence: none; icon < 1/3 of block height: none; largest label 2 words |
| 5 | regions: tint, header, number | pass | 3 stage regions (1 Inputs, 2 Random forest, 3 Prediction); tint 22 %, header bar and number circle on each: True |
| 6 | arrow styles, legend, no arrow over text | pass | arrow styles ['stage'] (one style = one meaning, drawn by one function each); legend needed: False, present: False; arrows over text: none; arrow crossings: 0 |
| 7 | ≥ 2 real items, sources | pass | 7 real items (code, json, plot, query); source files missing: none |
| 8 | red = error, green = pass, ply colours | pass | red (#C2185B) used for: ['block:err']; outside error meaning: none; pass marks: 1, fail marks: 1; ply drawings 0, colours as specified: True |
| 9 | logos unaltered, credit line in README | pass | logos none: inserted from the icon set unchanged, aspect ratio kept; README icon and trademark line: True |
| 10 | PNG 600 dpi from the PDF, no cut text | pass | PNG 4142 × 2008 px = 600 dpi, made from the PDF by PyMuPDF; text outside the page: none; spelling: see visual check |

Text boxes that touch (estimate, for the visual check): none

Real content:

- json: inputs of the CFRP group (fibre class, matrix family, default Vf) — `docs/figures/src/data/rf_data.json`
- code: 4 training rows of the data set — `python/composite_lamina_dataset_v4.csv`
- plot: first tree of the E1 forest (splits and leaf values) — `docs/figures/src/data/rf_E1_tree0.json`
- code: ML prediction printed for request A07 — `deliverables/autorun_20261209/agent_eval/run_ollama_1.json`
- query: warning printed with ML properties (design.ML_WARNING) — `python/design.py`
- plot: LOOCV parity plot, E1 — `docs/figures/src/data/rf_E1_loocv.json`
- plot: LOOCV R2 of the 9 properties — `python/model/loocv_results.json`

Icons: fluent-emoji-flat:bar-chart (MIT), fluent-emoji-flat:chart-increasing (MIT), fluent-emoji-flat:check-mark-button (MIT), fluent-emoji-flat:cross-mark (MIT), fluent-emoji-flat:deciduous-tree (MIT), fluent-emoji-flat:test-tube (MIT), fluent-emoji-flat:thread (MIT), fluent-emoji-flat:warning (MIT)

Logos: none

## Visual check

Looked at the 600 dpi PNG, 09/12/2026.

- Spelling: inputs, training rows, tree splits, leaf values, log lines and LOOCV numbers are read from the files
  (asserted in f6_random_forest.py); nothing cut after the fix below.
- First draft: the first log line touched the right border of its box. **Fixed** (box 2 mm wider).
- Colour: green = data / ML everywhere; red only for the warning block and the ✗ of the mean predictor; negative R²
  bars in grey (#444), not red, because they are not an error of the agent.

Comparison with Trae Agent and S1-NexusAgent:
1. S1-NexusAgent opens the model box to show what is inside; here one real tree of the 300 is drawn with its real
   splits and leaf values, under the stacked cards. Kept.
2. Trae keeps the trust information next to the output; here the warning block sits under the prediction and the
   strip below gives the LOOCV numbers. Kept.
3. Weaker: the prompt asked for R² bars of "E1, G12, Xt > 0 only"; loocv_results.json has 5 properties with R² > 0
   (Yt 0.035 and Yc 0.128 too) and 4 below 0. All 9 are drawn (grey below 0), so nothing is hidden. Kept.
