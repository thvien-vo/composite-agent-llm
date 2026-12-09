# QA F4_guardrail

Question: What does Python catch that the LLM misses?

| # | check | result | detail |
|---|---|---|---|
| 1 | size 496 ± 2 pt, ratio 2:1–3:1 | pass | PDF 497.0 × 241.0 pt (17.53 × 8.50 cm), ratio 2.06:1, 1 page |
| 2 | text ≥ 6 pt, fonts embedded, no Type 3 | pass | smallest text 6.2 pt (52 spans; KaTeX zero-width spacers ignored); 6 fonts, all embedded: True; Type 3: 0 (Arial-BoldMT, Arial-ItalicMT, ArialMT, Consolas, Consolas-Bold, KaTeX_Main-Regular) |
| 3 | palette colours only | pass | 12 colours in the source, outside the palette and its tints: none (icon and logo artwork excluded, inserted unaltered) |
| 4 | icon in every block, label ≤ 4 words | pass | 5 blocks; without icon: none; label > 4 words or sentence: none; icon < 1/3 of block height: none; largest label 2 words |
| 5 | regions: tint, header, number | pass | 2 stage regions (1 LLM alone, 2 LLM + Python checks); tint 22 %, header bar and number circle on each: True |
| 6 | arrow styles, legend, no arrow over text | pass | arrow styles ['flow', 'retry'] (one style = one meaning, drawn by one function each); legend needed: False, present: False; arrows over text: none; arrow crossings: 0 |
| 7 | ≥ 2 real items, sources | pass | 5 real items (code, count, math, query); source files missing: none |
| 8 | red = error, green = pass, ply colours | pass | red (#C2185B) used for: ['arrow:retry', 'err', 'quote:err', 'region:err']; outside error meaning: none; pass marks: 1, fail marks: 1; ply drawings 0, colours as specified: True |
| 9 | logos unaltered, credit line in README | pass | logos ['logos:python']: inserted from the icon set unchanged, aspect ratio kept; README icon and trademark line: True |
| 10 | PNG 600 dpi from the PDF, no cut text | pass | PNG 4142 × 2008 px = 600 dpi, made from the PDF by PyMuPDF; text outside the page: none; spelling: see visual check |

Text boxes that touch (estimate, for the visual check): none

Real content:

- query: wrong comparison written by the LLM (design demo, 30/10/2026) — `deliverables/autorun_20261209/guardrail/demo_log_sentences.txt`
- math: Python line of the same run: margin 1.699 (required 1.5) -> MEETS — `deliverables/autorun_20261209/guardrail/demo_log_sentences.txt`
- code: guardrail log of request A13 — `deliverables/autorun_20261209/agent_eval/run_ollama_1.json`
- count: explanation shown: LLM first try / after retry / Python text, two LLMs — `deliverables/autorun_20261209/agent_eval/tables.md`
- count: comparison rule: wrong sentences caught / false alarms — `deliverables/autorun_20261209/03_guardrail.md`

Icons: fluent-emoji-flat:balance-scale (MIT), fluent-emoji-flat:check-mark-button (MIT), fluent-emoji-flat:chequered-flag (MIT), fluent-emoji-flat:cross-mark (MIT), fluent-emoji-flat:input-numbers (MIT), fluent-emoji-flat:label (MIT), fluent-emoji-flat:page-facing-up (MIT), fluent-emoji-flat:shield (MIT), fluent-emoji-flat:speech-balloon (MIT), fluent-emoji-flat:warning (MIT), fluent-emoji:robot (MIT)

Logos: logos:python (CC0-1.0)

## Visual check

Looked at the 600 dpi PNG (whole figure; region 2 cropped at 200 %), 09/12/2026.

- Spelling: the wrong sentence, the log lines and all counts are copied from the files (asserted in f4_guardrail.py).
- First draft: the "fails again" path went down, right and up again and its label sat on the bend. **Fixed**: one
  straight arrow with a ✗ mark (pass arrow has a ✓ mark), and the output block says "after 2nd fail".
- Colour: red only for the "LLM alone" region, the wrong sentence, the retry arrow and the ✗ mark; purple for the
  Python checks; blue for the LLM.

Comparison with Trae Agent and S1-NexusAgent:
1. S1-NexusAgent shows a failure next to the fixed path; here region 1 ("LLM alone", a sentence really shown to the
   user on 30/10/2026) sits next to region 2. Kept.
2. Trae lists the tools inside the agent block; the four checks are tags inside the guardrail block. Kept.
3. Weaker: region 1 has free space under the math line; a second real wrong sentence was not used because the
   rejected LLM texts of the evaluation are not saved (only the issue lists). Kept.
