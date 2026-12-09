# QA R2_success_per_branch (figures_v3 review of a figures_v2 data plot)

Automatic checks: 8/8 (qa_r_v3.py)

| # | check | result | details |
|---|---|---|---|
| 1 | width 8.5 cm | PASS | page 240.9 x 153.1 pt = 8.50 x 5.40 cm |
| 2 | text >= 7 pt, fonts embedded | PASS | smallest text 7.97 pt; below 7 pt: []; 2 fonts, embedded True, Type 3: 0 |
| 3 | palette colours | PASS | 4 colours in the drawing; outside the palette, its tints and the figstyle greys: [] |
| 4 | Computer Modern | PASS | fonts ['SZAPNK+LMRoman8-Regular', 'SZAPRA+LMRoman8-Regular'] |
| 5 | no title in the figure | PASS | set_title / suptitle in r2_success.py: False |
| 6 | legend above the plot | PASS | legend anchored at y = 1.0 of the axes (above the plot area): True |
| 7 | README PNG < 1 MB | PASS | docs/figures/R2_success_per_branch.png 39 kB |
| 8 | 600 dpi PNG | PASS | PNG 2008 x 1276 px = 600 dpi, made from the PDF by PyMuPDF |

## Visual check

Looked at the 200 dpi PNGs side by side and the 600 dpi PNG, 10/12/2026.

- Bar fills strong (85 % of the colour, before 35 %); k/n labels inside the bars now white so they stay readable. Error bars = 95 % Wilson intervals, as before.
- Style kept from figures_v2: Latin Modern through LaTeX, width 8.5 cm, legend above the plot area, no title,
  palette colours.
- Weak point kept: the plot is 8.5 cm wide like a paper column; in the README it is shown at 100 % of that width.
