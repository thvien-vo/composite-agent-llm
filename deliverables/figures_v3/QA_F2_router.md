# QA F2_router

Question: On what does the router base its choice of branch?

| # | check | result | detail |
|---|---|---|---|
| 1 | size 496 ± 2 pt, ratio 2:1–3:1 | pass | PDF 497.0 × 241.0 pt (17.53 × 8.50 cm), ratio 2.06:1, 1 page |
| 2 | text ≥ 6 pt, fonts embedded, no Type 3 | pass | smallest text 6.0 pt (83 spans; KaTeX zero-width spacers ignored); 5 fonts, all embedded: True; Type 3: 0 (Arial-BoldMT, Arial-ItalicMT, ArialMT, Consolas, Consolas-Bold) |
| 3 | palette colours only | pass | 15 colours in the source, outside the palette and its tints: none (icon and logo artwork excluded, inserted unaltered) |
| 4 | icon in every block, label ≤ 4 words | pass | 7 blocks; without icon: none; label > 4 words or sentence: none; icon < 1/3 of block height: none; largest label 3 words |
| 5 | regions: tint, header, number | pass | 2 stage regions (1 Python rules, 2 Branch); tint 22 %, header bar and number circle on each: True |
| 6 | arrow styles, legend, no arrow over text | pass | arrow styles ['flow', 'tool'] (one style = one meaning, drawn by one function each); legend needed: False, present: False; arrows over text: none; arrow crossings: 0 |
| 7 | ≥ 2 real items, sources | pass | 3 real items (code, count, query); source files missing: none |
| 8 | red = error, green = pass, ply colours | pass | red (#C2185B) used for: ['arrow:tool:err', 'block:err']; outside error meaning: none; pass marks: 0, fail marks: 0; ply drawings 0, colours as specified: True |
| 9 | logos unaltered, credit line in README | pass | logos ['logos:python']: inserted from the icon set unchanged, aspect ratio kept; README icon and trademark line: True |
| 10 | PNG 600 dpi from the PDF, no cut text | pass | PNG 4142 × 2008 px = 600 dpi, made from the PDF by PyMuPDF; text outside the page: none; spelling: see visual check |

Text boxes that touch (estimate, for the visual check): none

Real content:

- code: rule order in classify() (excerpt) — `python/router.py`
- count: expected route x route taken, 85 requests (82 on the diagonal) — `deliverables/autorun_20261209/agent_eval/run_ollama_1.json`, `deliverables/autorun_20261209/agent_eval/run_hf_1.json`
- query: router cues of real requests H03, H10, Q06, H04, E13 — `deliverables/autorun_20261209/agent_eval/run_ollama_1.json`

Icons: fluent-emoji-flat:abacus (MIT), fluent-emoji-flat:bookmark-tabs (MIT), fluent-emoji-flat:card-file-box (MIT), fluent-emoji-flat:magnifying-glass-tilted-right (MIT), fluent-emoji-flat:red-question-mark (MIT), fluent-emoji-flat:shuffle-tracks-button (MIT), fluent-emoji-flat:technologist (MIT), fluent-emoji-flat:thinking-face (MIT), fluent-emoji-flat:triangular-ruler (MIT), fluent-emoji-flat:warning (MIT), fluent-emoji:robot (MIT)

Logos: logos:python (CC0-1.0)

## Visual check

Looked at the 600 dpi PNG (whole figure; rule column and route table cropped at 200 %), 09/12/2026.

- Spelling: rule tags, cues, code and table read correctly; nothing cut.
- First draft: the table footnote sat on the region border, the code box and table ran past the page, the Python logo
  touched the "Question" tag, the LLM sub-label overflowed its block. **All fixed** (rows 9 mm apart, 6-line code
  excerpt, tags moved right, LLM block widened); arrows do not cross text.
- Colour: dashed arrows take the colour of their target branch; red only for the arrow to "Refused + hint", the
  refused block and the wrong cells of the table; green tint only on the diagonal (right routes).

Comparison with Trae Agent and S1-NexusAgent:
1. Trae puts the tool list inside one block as pills; the router here does the same with its five rules. Kept.
2. S1-NexusAgent labels its arrows with what flows; here every rule → branch arrow carries the cue the router really
   matched in the evaluation. Kept.
3. Weaker: the LLM → Design arrow needs two bends (a straight path would cross the Question arrow). Kept, no crossing.
