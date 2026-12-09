# RF experiment on the v2 data

Configuration from python/ml.py: {'n_estimators': 300, 'max_depth': 4, 'random_state': 0}; inputs ['fiber_class', 'matrix_family', 'Vf']; scikit-learn 1.9.1. New rows without a Vf are left out (TCMA-3900-T800S, HEX-F655-IM7). nu12 of base row 21 stays excluded, as in ml.py.

A reproduces python/model/loocv_results.json: yes, all 9 properties identical.

## LOOCV: before (A, 25 base rows) and after (B, v2 rows; B_base = the same 25 base rows scored)

| property | A n | A R2 | A MAE | B_all n | B_all R2 | B_all MAE | B_base n | B_base R2 | B_base MAE |
|---|---|---|---|---|---|---|---|---|---|
| E1_GPa | 25 | 0.44 | 21.3263 | 42 | 0.506 | 18.5594 | 25 | 0.427 | 21.2387 |
| E2_GPa | 25 | -0.023 | 1.8501 | 42 | 0.096 | 1.2392 | 25 | -0.016 | 1.8102 |
| G12_GPa | 25 | 0.302 | 0.6098 | 36 | 0.308 | 0.5861 | 25 | 0.373 | 0.5983 |
| nu12 | 24 | -0.406 | 0.0275 | 32 | -0.238 | 0.0221 | 24 | -0.265 | 0.0253 |
| Xt_MPa | 25 | 0.305 | 421.4855 | 42 | 0.299 | 359.2403 | 25 | 0.326 | 404.8004 |
| Xc_MPa | 25 | -0.104 | 326.4966 | 41 | 0.018 | 240.217 | 25 | 0.036 | 289.6715 |
| Yt_MPa | 25 | 0.035 | 15.0988 | 42 | 0.036 | 13.8421 | 25 | 0.171 | 14.7135 |
| Yc_MPa | 25 | 0.128 | 41.7173 | 33 | 0.107 | 37.3136 | 25 | 0.104 | 42.416 |
| S_MPa | 24 | -0.229 | 12.5971 | 40 | -0.484 | 22.1974 | 24 | -2.376 | 19.2498 |

## Grouped CV, leave one matrix family out

| property | C_base n | C_base R2 | C_base MAE | C_v2 n | C_v2 R2 | C_v2 MAE |
|---|---|---|---|---|---|---|
| E1_GPa | 25 | -0.011 | 30.8004 | 42 | -0.116 | 28.6415 |
| E2_GPa | 25 | -0.051 | 1.9036 | 42 | -0.124 | 1.4672 |
| G12_GPa | 25 | -0.034 | 0.9099 | 36 | 0.126 | 0.7228 |
| nu12 | 24 | -0.289 | 0.0251 | 32 | -0.347 | 0.0236 |
| Xt_MPa | 25 | -0.135 | 572.084 | 42 | -0.384 | 513.6224 |
| Xc_MPa | 25 | -0.036 | 339.5429 | 41 | -0.076 | 319.0413 |
| Yt_MPa | 25 | -3.154 | 33.5258 | 42 | -0.761 | 18.3636 |
| Yc_MPa | 25 | -0.52 | 55.2529 | 33 | -0.479 | 47.1126 |
| S_MPa | 24 | -0.455 | 13.7318 | 40 | -0.36 | 22.7425 |

## Train on the new rows only, test on the 25 base rows (D), and on its carbon and glass rows

| property | D n | D R2 | D MAE | D_carbon_glass n | D_carbon_glass R2 | D_carbon_glass MAE |
|---|---|---|---|---|---|---|
| E1_GPa | 25 | 0.626 | 20.6075 | 23 | 0.736 | 17.2763 |
| E2_GPa | 25 | 0.254 | 1.735 | 23 | 0.312 | 1.3617 |
| G12_GPa | 25 | 0.102 | 0.8141 | 23 | 0.213 | 0.7136 |
| nu12 | 24 | 0.025 | 0.0213 | 22 | 0.052 | 0.0183 |
| Xt_MPa | 25 | 0.184 | 465.9011 | 23 | 0.15 | 459.6931 |
| Xc_MPa | 25 | -0.107 | 327.4067 | 23 | 0.087 | 242.8858 |
| Yt_MPa | 25 | -0.117 | 16.3864 | 23 | -0.152 | 15.7808 |
| Yc_MPa | 25 | -0.177 | 46.7639 | 23 | -0.095 | 42.6078 |
| S_MPa | 24 | -4.624 | 26.2115 | 22 | -6.012 | 23.7176 |

Groups (matrix families, v2 rows): {"epoxy": 37, "bismaleimide": 3, "PAEK": 2}

## S with one definition only (F12 at 5 % shear strain), LOOCV

| rows | n | R2 | MAE |
|---|---|---|---|
| base rows defined at 5 % | 14 | -0.169 | 12.4144 |
| + new rows defined at 5 % | 17 | -0.231 | 14.1087 |
