# QA F1_overview

Question: How does CompositeAgent turn a request written in words into a checked answer?

| # | check | result | detail |
|---|---|---|---|
| 1 | size 496 ± 2 pt, ratio 2:1–3:1 | pass | PDF 497.0 × 241.0 pt (17.53 × 8.50 cm), ratio 2.06:1, 1 page |
| 2 | text ≥ 6 pt, fonts embedded, no Type 3 | pass | smallest text 6.02 pt (70 spans; KaTeX zero-width spacers ignored); 8 fonts, all embedded: True; Type 3: 0 (Arial-BoldMT, Arial-ItalicMT, ArialMT, Consolas, KaTeX_Main-Bold, KaTeX_Main-Regular, KaTeX_Math-BoldItalic, KaTeX_Size3-Regular) |
| 3 | palette colours only | pass | 14 colours in the source, outside the palette and its tints: none (icon and logo artwork excluded, inserted unaltered) |
| 4 | icon in every block, label ≤ 4 words | pass | 9 blocks; without icon: none; label > 4 words or sentence: none; icon < 1/3 of block height: none; largest label 2 words |
| 5 | regions: tint, header, number | pass | 4 stage regions (1 Request, 2 Understand, 3 Compute, 4 Verify & explain); tint 22 %, header bar and number circle on each: True |
| 6 | arrow styles, legend, no arrow over text | pass | arrow styles ['flow', 'retry', 'stage', 'tool'] (one style = one meaning, drawn by one function each); legend needed: True, present: True; arrows over text: none; arrow crossings: 0 |
| 7 | ≥ 2 real items, sources | pass | 5 real items (count, json, laminate, math, query); source files missing: none |
| 8 | red = error, green = pass, ply colours | pass | red (#C2185B) used for: ['arrow:retry', 'err', 'legend']; outside error meaning: none; pass marks: 2, fail marks: 1; ply drawings 1, colours as specified: True |
| 9 | logos unaltered, credit line in README | pass | logos ['logos:python', 'skill-icons:matlab-light']: inserted from the icon set unchanged, aspect ratio kept; README icon and trademark line: True |
| 10 | PNG 600 dpi from the PDF, no cut text | pass | PNG 4142 × 2008 px = 600 dpi, made from the PDF by PyMuPDF; text outside the page: none; spelling: see visual check |

Text boxes that touch (estimate, for the visual check): none

Real content:

- query: design request (README example) — `docs/figures/src/data/f1_read.json`
- json: JSON written by gemma3:4b (excerpt) — `docs/figures/src/data/f1_read.json`
- math: laminate stiffness relation (ABD) — `python/optimization/clt.py`
- laminate: stacking sequence (24 plies) — `docs/figures/src/data/laminate_buckling.json`
- count: names not in the database answered without a number: 12/39 before, 39/39 after (gemma3:4b) — `deliverables/autorun_20261209/02_rag_no_guess.md`, `deliverables/autorun_20261209/rag_no_guess/before.jsonl`, `deliverables/autorun_20261209/rag_no_guess/after.jsonl`

Icons: fluent-emoji-flat:abacus (MIT), fluent-emoji-flat:card-file-box (MIT), fluent-emoji-flat:check-mark-button (MIT), fluent-emoji-flat:cross-mark (MIT), fluent-emoji-flat:magnifying-glass-tilted-right (MIT), fluent-emoji-flat:page-facing-up (MIT), fluent-emoji-flat:shield (MIT), fluent-emoji-flat:shuffle-tracks-button (MIT), fluent-emoji-flat:technologist (MIT), fluent-emoji-flat:triangular-ruler (MIT), fluent-emoji:robot (MIT)

Logos: logos:python (CC0-1.0), skill-icons:matlab-light (MIT)

## Visual check

Looked at the 600 dpi PNG (whole figure, and the comparison strip cropped at 200 %), 09/12/2026.

- Spelling: all labels, the request, the JSON and the strip read correctly; no text cut at a block or page edge.
- Arrows: no arrow crosses text; the retry curve passes under its own pill only; stage arrows sit in the 6 mm gaps.
- Blocks: one icon each, labels 1–2 words, sub-labels ≤ 3 words; the hero robot is 16 mm high.
- Colour: red only on the retry arrow, the fail mark and the 27 wrong answers of the strip; green only on the pass
  marks and on correct answers; the 24 plies use the four ply colours.
- Real content: request, JSON, ABD relation, 24-ply optimum and λ, strip counts (see list above).

Comparison with Trae Agent (Fig. 2) and S1-NexusAgent (Fig. 1), placed side by side:
1. The strip did not say what was counted (Trae and S1 name every quantity). **Fixed:** sub-label
   "13 × 3 answers, gemma3:4b" under the strip title.
2. S1-NexusAgent labels flows inside a stage (‹subtask›, ‹code›); here the gaps between blocks are 3 mm, too short
   for a pill. Kept: the stage headers and the JSON inset say what is passed on.
3. The references mix boxed blocks and free icons; here every element is a boxed block (style spec 2). Kept, as the
   spec asks for it.
