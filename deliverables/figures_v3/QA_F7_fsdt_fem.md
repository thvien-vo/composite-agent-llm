# QA F7_fsdt_fem

Question: When is FSDT-FEM needed, and how accurate is it?

| # | check | result | detail |
|---|---|---|---|
| 1 | size 496 ± 2 pt, ratio 2:1–3:1 | pass | PDF 497.0 × 241.0 pt (17.53 × 8.50 cm), ratio 2.06:1, 1 page |
| 2 | text ≥ 6 pt, fonts embedded, no Type 3 | pass | smallest text 6.0 pt (45 spans; KaTeX zero-width spacers ignored); 5 fonts, all embedded: True; Type 3: 0 (Arial-BoldMT, Arial-ItalicMT, ArialMT, KaTeX_Main-Regular, KaTeX_Math-Italic) |
| 3 | palette colours only | pass | 20 colours in the source, outside the palette and its tints: none (icon and logo artwork excluded, inserted unaltered) |
| 4 | icon in every block, label ≤ 4 words | pass | 6 blocks; without icon: none; label > 4 words or sentence: none; icon < 1/3 of block height: none; largest label 2 words |
| 5 | regions: tint, header, number | pass | 4 stage regions (1 Model, 2 Mesh, 3 Solve, 4 Validate); tint 22 %, header bar and number circle on each: True |
| 6 | arrow styles, legend, no arrow over text | pass | arrow styles ['stage'] (one style = one meaning, drawn by one function each); legend needed: False, present: False; arrows over text: none; arrow crossings: 0 |
| 7 | ≥ 2 real items, sources | pass | 8 real items (code, count, math, plot, query); source files missing: none |
| 8 | red = error, green = pass, ply colours | pass | red (#C2185B) used for: nothing; outside error meaning: none; pass marks: 0, fail marks: 0; ply drawings 0, colours as specified: True |
| 9 | logos unaltered, credit line in README | pass | logos ['logos:python', 'skill-icons:matlab-light']: inserted from the icon set unchanged, aspect ratio kept; README icon and trademark line: True |
| 10 | PNG 600 dpi from the PDF, no cut text | pass | PNG 4142 × 2008 px = 600 dpi, made from the PDF by PyMuPDF; text outside the page: none; spelling: see visual check |

Text boxes that touch (estimate, for the visual check): none

Real content:

- math: FSDT kinematics u = u0 + z phi_x and shear factor 5/6 — `python/fsdt.py`
- query: example plate: CFRP [0/90]s, 200 x 200 mm, uniform 0.5 MPa, a/h = 25 — `docs/figures/src/data/fsdt_plate.json`
- plot: 8 x 8 CS-DSG3 mesh (drawing of the 64 x 64 solution mesh) — `docs/figures/src/data/fsdt_plate.npz`
- plot: deflection w of the example plate, 64 x 64 mesh — `docs/figures/src/data/fsdt_plate.npz`
- plot: mesh convergence of w vs Navier, a/h = 10 — `deliverables/autorun_20261209/fsdt/fsdt_validation.json`
- plot: w / w_CLT - 1 versus a/h (Navier FSDT) — `deliverables/autorun_20261209/fsdt/fsdt_validation.json`
- code: thick-plate limit a/h < 20 (plate.py) — `python/plate.py`
- count: w/w_CLT - 1 at a/h 10, 25 (example), 100; FEM/CLT - 1 at 10000 — `deliverables/autorun_20261209/fsdt/fsdt_validation.json`, `docs/figures/src/data/fsdt_plate.json`

Icons: fluent-emoji-flat:abacus (MIT), fluent-emoji-flat:balance-scale (MIT), fluent-emoji-flat:down-arrow (MIT), fluent-emoji-flat:gear (MIT), fluent-emoji-flat:spider-web (MIT), fluent-emoji-flat:triangular-ruler (MIT)

Logos: logos:python (CC0-1.0), skill-icons:matlab-light (MIT)

## Visual check

Looked at the 600 dpi PNG (whole figure; strip and lower regions cropped), 09/12/2026.

- Spelling: kinematics, shear factor, mesh, example, errors and a/h values are read from fsdt.py, fsdt_plate.json/.npz
  and fsdt_validation.json (asserted in f7_fsdt_fem.py); the credit "CS-DSG3 by Dr. Nguyễn Sỹ Ngọc" is under the
  mesh.
- First draft: two sub-labels were wider than their blocks (now caught by `block()`), the contour plot ran over the
  bottom of region 3 and had only two frame lines, the shaded band of the a/h plot had no label, and the strip used
  ✓ marks for two rules that are not pass/fail. **All fixed**; the a/h < 20 limit is the one printed by plate.py.
- Colour: orange = mechanics (model, mesh, solve, deflection), purple = Python checks and validation; deflection in
  orange tints with a colour bar in mm.

Comparison with Trae Agent and S1-NexusAgent:
1. S1-NexusAgent ends with an evaluation panel; here region 4 shows the convergence against Navier and the strip
   answers "when is FSDT needed" with the real a/h curve. Kept.
2. Trae shows the real tool next to its step; the MATLAB logo sits on the FEM solve block, the Python logo on the ABD /
   stress / Navier block (python/fsdt.py). Kept.
3. Weaker: the mesh drawn is 8 × 8 while the solution uses 64 × 64 (a 64 × 64 drawing is unreadable at this size);
   the text under the mesh says so. Kept.
