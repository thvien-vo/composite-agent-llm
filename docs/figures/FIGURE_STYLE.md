# FIGURE_STYLE.md — CompositeAgent schematics (F1–F7)
## 0. Canvas
- Width = 17.5 cm (496 pt). Height = 6.0–8.5 cm (aspect 2:1–3:1). Single-column variant: 8.5 cm.
- Outer margin 2 mm. Background white. Output: F#.pdf (vector, fonts embedded) + F#.png (600 dpi, from the PDF).
- No figure title inside the image.
## 1. Layout
- 2–4 stage regions, read left→right (top→bottom allowed for a narrow figure).
- Stage region: rounded rect r = 3 mm, fill = stage color at 22% tint, border 1.5 pt in 100% stage color.
- Stage header: solid bar 100% stage color, height 6 mm, white bold 10 pt text, preceded by a numbered circle (Ø 5 mm, white fill, colored number 9 pt bold) ①②③④.
- Gap between regions 6–8 mm (room for a block arrow). Region inner padding 3 mm. Gap between blocks ≥ 3 mm.
- Max 5 blocks per region, max ~14 blocks per figure. Align to a 1 mm grid; equal block sizes per row.
## 2. Blocks
- Rounded rect r = 2 mm, fill white (or 12% tint), border 1.2 pt in stage color; optional shadow as an SVG offset rect (0.6 mm, 15% black), never CSS blur.
- Every block has an icon; icon height ≥ 1/3 of block height (typ. 9–12 mm); hero LLM robot 16–22 mm.
- Block label 1–3 words (max 4), bold sans 8.5–9 pt. Optional sub-label ≤ 4 words, 7 pt, #444. NO full sentences in blocks (sentences go in the caption).
- "Many" = 3 stacked offset cards (offset 1.2 mm).
## 3. Arrows (one style = one meaning; legend if ≥ 3 styles)
- Stage→stage: thick filled block arrow (shaft 3 mm, head 6 mm), #333.
- Data flow inside a stage: solid 1.0 pt, filled head 2.5 mm, #333.
- Tool call / optional: dashed 1.0 pt (3 pt dash, 2 pt gap), colored by the target.
- Retry / error loop: curved 1.8 pt, #C2185B, label "retry".
- Search / update loop: large curved 2.5 pt arrow, gradient stage color → its 40% tint.
- Arrow labels 6.5–7 pt (italic or monospace), on a white pill. Arrows never cross text; ≤ 1 crossing per figure; endpoints snap to edge midpoints.
## 4. Color (vivid, never pale; one color = one meaning)
- LLM / agent       #0047AB (12% #E0E9F5, 22% #C7D7ED, 35% #A6BFE2)
- Data / ML / RAG / RF  #009E73 (12% #E0F3EE, 22% #C7EAE0, 35% #A6DDCE)
- Mechanics compute (CLT, FSDT-FEM, optimisation) #D55E00 (12% #FAECE0, 22% #F6DCC7, 35% #F0C7A6)
- Python rules / checks / guardrail / router #6A1B9A (12% #EDE4F3, 22% #DECDE9, 35% #CBAFDC)
- Error / retry #C2185B (12% #F8E3EB, 22% #F2CCDB, 35% #EAAEC6)
- Pass = green ✓; fail = red ✗ / warning triangle.
- Ply angles: 0° #0047AB, +45° #D55E00, −45° #009E73, 90° #6A1B9A (every laminate drawing).
- Text #1A1A1A, secondary #444; no other hues except unaltered logos.
## 5. Typography
- Schematics: bold sans (Arial, embedded). Header 10 pt, label 8.5–9 pt, sub-label 7 pt, arrow label 6.5–7 pt, code/JSON 6–6.5 pt monospace (Consolas), legend 7 pt. Minimum 6 pt anywhere.
- Math italic via KaTeX.
- Data-plot insets keep Computer Modern (figures_v2), no in-plot titles, ticks ≥ 6 pt.
## 6. Real content (mandatory, ≥ 2 per figure)
- At least two of: real code (≤ 8 lines), real JSON (≤ 8 lines; keys black, strings #009E73, numbers #D55E00, booleans #6A1B9A), real query text (≤ 2 lines, quoted), math, mini plot from real data (≥ 3.5 × 2.5 cm, matplotlib from repo files).
- Never invent numbers. Every value must come from a repo file; cite the path in a comment in the figure source. No real value → leave the inset out; no placeholders.
## 7. Storytelling
- Where it fits, a comparison strip: "LLM alone" (✗ red) vs "LLM + Python checks" (✓ green), with real counts.
- Each figure answers one question; write it as a comment at the top of its source.
