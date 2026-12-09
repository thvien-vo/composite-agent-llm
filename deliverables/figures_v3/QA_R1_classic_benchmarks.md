# QA R1_classic_benchmarks (figures_v3 review of a figures_v2 data plot)

Automatic checks: 8/8 (qa_r_v3.py)

| # | check | result | details |
|---|---|---|---|
| 1 | width 8.5 cm | PASS | page 240.9 x 153.1 pt = 8.50 x 5.40 cm |
| 2 | text >= 7 pt, fonts embedded | PASS | smallest text 6.97 pt; below 7 pt: []; 7 fonts, embedded True, Type 3: 0 |
| 3 | palette colours | PASS | 9 colours in the drawing; outside the palette, its tints and the figstyle greys: [] |
| 4 | Computer Modern | PASS | fonts ['QBPRHT+LMRoman7-Regular', 'QBPSCY+LMMathItalic8-Regular', 'QBPSDY+LMMathSymbols7-Regular', 'QBPSDY+LMRoman8-Regular', 'QBPSHW+LMMathSymbols8-Regular', 'QBPSHX+LMRoman7-Regular', 'QBPSHY+LMRoman8-Regular'] |
| 5 | no title in the figure | PASS | set_title / suptitle in r1_benchmarks.py: False |
| 6 | legend above the plot | PASS | legend anchored at y = 1.0 of the axes (above the plot area): True |
| 7 | README PNG < 1 MB | PASS | docs/figures/R1_classic_benchmarks.png 39 kB |
| 8 | 600 dpi PNG | PASS | PNG 2008 x 1276 px = 600 dpi, made from the PDF by PyMuPDF |

## Visual check

Looked at the 200 dpi PNGs side by side and the 600 dpi PNG, 10/12/2026.

- Log axis labels now 10 with a 7 pt exponent and λ subscripts at 7 pt (before: 6 pt). Grey band = printed resolution, explained in the legend. Values unchanged (same data, same script).
- Style kept from figures_v2: Latin Modern through LaTeX, width 8.5 cm, legend above the plot area, no title,
  palette colours.
- Weak point kept: the plot is 8.5 cm wide like a paper column; in the README it is shown at 100 % of that width.
