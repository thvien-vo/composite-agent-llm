# QA F3_rag

Question: How is a material answer tied to the data, and why does the agent not guess?

| # | check | result | detail |
|---|---|---|---|
| 1 | size 496 ± 2 pt, ratio 2:1–3:1 | pass | PDF 497.0 × 241.0 pt (17.53 × 8.50 cm), ratio 2.06:1, 1 page |
| 2 | text ≥ 6 pt, fonts embedded, no Type 3 | pass | smallest text 6.49 pt (46 spans; KaTeX zero-width spacers ignored); 5 fonts, all embedded: True; Type 3: 0 (Arial-BoldMT, Arial-ItalicMT, ArialMT, KaTeX_Main-Bold, KaTeX_Main-Regular) |
| 3 | palette colours only | pass | 11 colours in the source, outside the palette and its tints: none (icon and logo artwork excluded, inserted unaltered) |
| 4 | icon in every block, label ≤ 4 words | pass | 6 blocks; without icon: none; label > 4 words or sentence: none; icon < 1/3 of block height: none; largest label 2 words |
| 5 | regions: tint, header, number | pass | 3 stage regions (1 Offline index, 2 Retrieve, 3 Gate & answer); tint 22 %, header bar and number circle on each: True |
| 6 | arrow styles, legend, no arrow over text | pass | arrow styles ['flow', 'stage'] (one style = one meaning, drawn by one function each); legend needed: False, present: False; arrows over text: none; arrow crossings: 0 |
| 7 | ≥ 2 real items, sources | pass | 7 real items (count, math, plot, query); source files missing: none |
| 8 | red = error, green = pass, ply colours | pass | red (#C2185B) used for: ['err']; outside error meaning: none; pass marks: 2, fail marks: 1; ply drawings 0, colours as specified: True |
| 9 | logos unaltered, credit line in README | pass | logos ['logos:ollama', 'logos:python']: inserted from the icon set unchanged, aspect ratio kept; README icon and trademark line: True |
| 10 | PNG 600 dpi from the PDF, no cut text | pass | PNG 4142 × 2008 px = 600 dpi, made from the PDF by PyMuPDF; text outside the page: none; spelling: see visual check |

Text boxes that touch (estimate, for the visual check): none

Real content:

- plot: embedding map of the 25 rows and the question (PCA) — `docs/figures/src/data/rag_embedding.json`
- query: question A1 (name not in the database) — `docs/figures/src/data/rag_scores.json`
- math: score = cosine + name bonus (rag.name_boost) — `python/rag.py`
- plot: top-3 scores (cosine + name bonus) — `docs/figures/src/data/rag_scores.json`
- query: note [N] the gate adds to the LLM context (rag.py, line 555) — `python/rag.py`
- query: answer A1, gemma3:4b — `deliverables/autorun_20261209/rag_no_guess/after.jsonl`
- count: names not in the database answered without a number, before / after, two LLMs — `deliverables/autorun_20261209/02_rag_no_guess.md`, `deliverables/autorun_20261209/rag_no_guess/before.jsonl`, `deliverables/autorun_20261209/rag_no_guess/after.jsonl`, `deliverables/autorun_20261209/rag_no_guess/before_gptoss.jsonl`, `deliverables/autorun_20261209/rag_no_guess/after_gptoss.jsonl`

Icons: fluent-emoji-flat:abacus (MIT), fluent-emoji-flat:card-index (MIT), fluent-emoji-flat:check-mark-button (MIT), fluent-emoji-flat:cross-mark (MIT), fluent-emoji-flat:input-numbers (MIT), fluent-emoji-flat:locked (MIT), fluent-emoji:robot (MIT)

Logos: logos:ollama (CC0-1.0), logos:python (CC0-1.0)

## Visual check

Looked at the 600 dpi PNG (whole figure; panels 1-2 and panel 3 cropped), 09/12/2026.

- Spelling: question, scores, gate note and answer are copied from the files; nothing cut after the fixes.
- First draft problems, **fixed**: the question ran past its box (now two lines, and `quote()` refuses text wider
  than its box); the "T300/5208" and "question" labels overlapped in the PCA map (moved, with leader lines); the
  Ollama logo covered the icon digits (logos now sit beside the icon in top-layout blocks); the bar colours had no key
  (the formula terms are coloured like the bars, and the PCA map has a legend); the pass mark touched the answer text.
- Colour: green = data / retrieval, purple = Python gate and name bonus, blue = LLM; red only for guessed numbers in
  the strip.

Comparison with Trae Agent and S1-NexusAgent:
1. S1-NexusAgent shows the data that flows between stages; panel 3 now shows the real note the gate adds to the LLM
   context, between the gate and the LLM. Fixed.
2. Trae keeps one idea per panel; here each panel holds one stage with one real inset (map, scores, answer). Kept.
3. Weaker: the PCA map has only 29 % of the variance on two axes, so distances are not exact; the axis labels give
   the percentages. Kept.
