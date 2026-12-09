# QA R4_max_stiffness_vs_QI (figures_v3 review of a figures_v2 data plot)

Automatic checks: 8/8 (qa_r_v3.py)

| # | check | result | details |
|---|---|---|---|
| 1 | width 8.5 cm | PASS | page 240.9 x 158.7 pt = 8.50 x 5.60 cm |
| 2 | text >= 7 pt, fonts embedded | PASS | smallest text 6.97 pt; below 7 pt: []; 5 fonts, embedded True, Type 3: 0 |
| 3 | palette colours | PASS | 8 colours in the drawing; outside the palette, its tints and the figstyle greys: [] |
| 4 | Computer Modern | PASS | fonts ['MGOSPG+LMRoman8-Regular', 'MGOSWG+LMRoman7-Regular', 'MGOSXE+LMMathItalic8-Regular', 'MGOTBD+LMMathSymbols7-Regular', 'MGOTBE+LMRoman8-Regular'] |
| 5 | no title in the figure | PASS | set_title / suptitle in r4_stiffness.py: False |
| 6 | legend above the plot | PASS | legend anchored at y = 1.0 of the axes (above the plot area): True |
| 7 | README PNG < 1 MB | PASS | docs/figures/R4_max_stiffness_vs_QI.png 44 kB |
| 8 | 600 dpi PNG | PASS | PNG 2008 x 1323 px = 600 dpi, made from the PDF by PyMuPDF |

## Visual check

Looked at the 200 dpi PNGs side by side and the 600 dpi PNG, 10/12/2026.

- Light / dark bars (ply thickness 0.125 / 0.183 mm) now 50 % / 100 % of the colour (before 35 % / 75 %); λ_cr subscript and the "not proven" asterisk at 7 pt (before 6 pt).
- Style kept from figures_v2: Latin Modern through LaTeX, width 8.5 cm, legend above the plot area, no title,
  palette colours.
- Weak point kept: the plot is 8.5 cm wide like a paper column; in the README it is shown at 100 % of that width.
