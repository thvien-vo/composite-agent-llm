# QA R3_rag_before_after (figures_v3 review of a figures_v2 data plot)

Automatic checks: 8/8 (qa_r_v3.py)

| # | check | result | details |
|---|---|---|---|
| 1 | width 8.5 cm | PASS | page 240.9 x 130.4 pt = 8.50 x 4.60 cm |
| 2 | text >= 7 pt, fonts embedded | PASS | smallest text 7.97 pt; below 7 pt: []; 2 fonts, embedded True, Type 3: 0 |
| 3 | palette colours | PASS | 4 colours in the drawing; outside the palette, its tints and the figstyle greys: [] |
| 4 | Computer Modern | PASS | fonts ['QALUIZ+LMRoman8-Regular', 'QALUMQ+LMRoman8-Regular'] |
| 5 | no title in the figure | PASS | set_title / suptitle in r3_rag.py: False |
| 6 | legend above the plot | PASS | legend anchored at y = 1.0 of the axes (above the plot area): True |
| 7 | README PNG < 1 MB | PASS | docs/figures/R3_rag_before_after.png 30 kB |
| 8 | 600 dpi PNG | PASS | PNG 2008 x 1087 px = 600 dpi, made from the PDF by PyMuPDF |

## Visual check

Looked at the 200 dpi PNGs side by side and the 600 dpi PNG, 10/12/2026.

- Bar fills strong (85 %, before 35 %); "before the fix" keeps the error colour, "after" the data colour. k/n labels above the bars.
- Style kept from figures_v2: Latin Modern through LaTeX, width 8.5 cm, legend above the plot area, no title,
  palette colours.
- Weak point kept: the plot is 8.5 cm wide like a paper column; in the README it is shown at 100 % of that width.
