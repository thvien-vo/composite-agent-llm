# RF experiment on the v2 data

Configuration from python/ml.py: {'n_estimators': 300, 'max_depth': 4, 'random_state': 0}; inputs ['fiber_class', 'matrix_family', 'Vf']; scikit-learn 1.9.1. New rows without a Vf are left out (TCMA-3900-T800S, HEX-F655-IM7). nu12 of base row 21 stays excluded, as in ml.py. A property with fewer than 5 rows (or, in grouped CV, a single matrix family) gets no model: n is shown, R2 and MAE are '-'.

A reproduces python/model/loocv_results.json: yes, all 9 properties identical.

- **A (before):** the model in use: 25 base rows of v1, S_MPa mixing 14 values at 5 % strain and 10 of unknown definition.
- **B0 (reference):** v2 rows, every value (data sheets, Screening, the flagged E1), shear definitions merged into one S: the setup of the first v2 run, on the current data.
- **B (after):** v2 rows, usable_for_training values only, one model per shear definition. B_base scores the same LOOCV predictions on the base rows only.

## LOOCV before and after

| property | A n | A R2 | A MAE | B0 n | B0 R2 | B0 MAE | B n | B R2 | B MAE | B_base n | B_base R2 | B_base MAE |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| E1_GPa | 25 | 0.44 | 21.3263 | 42 | 0.506 | 18.5594 | 31 | 0.567 | 17.2787 | 25 | 0.448 | 20.0777 |
| E2_GPa | 25 | -0.023 | 1.8501 | 41 | 0.082 | 1.2639 | 29 | -0.035 | 1.6263 | 25 | -0.039 | 1.838 |
| G12_GPa | 25 | 0.302 | 0.6098 | 35 | 0.291 | 0.5961 | 27 | 0.245 | 0.6455 | 25 | 0.335 | 0.6118 |
| nu12 | 24 | -0.406 | 0.0275 | 32 | -0.238 | 0.0221 | 25 | -0.358 | 0.0263 | 24 | -0.36 | 0.027 |
| Xt_MPa | 25 | 0.305 | 421.4855 | 42 | 0.299 | 359.2403 | 32 | 0.272 | 385.5687 | 25 | 0.282 | 426.8948 |
| Xc_MPa | 25 | -0.104 | 326.4966 | 41 | 0.018 | 240.217 | 29 | -0.071 | 286.91 | 25 | -0.078 | 316.2426 |
| Yt_MPa | 25 | 0.035 | 15.0988 | 41 | 0.032 | 14.2043 | 30 | 0.032 | 14.6581 | 25 | 0.046 | 15.0712 |
| Yc_MPa | 25 | 0.128 | 41.7173 | 32 | 0.115 | 37.4956 | 28 | 0.107 | 40.9885 | 25 | 0.078 | 42.9349 |
| S_MPa (v1, mixed) | 24 | -0.229 | 12.5971 | - | - | - | - | - | - | - | - | - |
| S merged (all definitions) | - | - | - | 40 | -0.484 | 22.1974 | - | - | - | - | - | - |
| S_5pct_MPa | - | - | - | - | - | - | 14 | -0.169 | 12.4144 | 14 | -0.169 | 12.4144 |
| S_pm45_max_MPa | - | - | - | - | - | - | 4 | - | - | 0 | - | - |
| S_unknown_MPa | - | - | - | - | - | - | 10 | -0.126 | 11.3303 | 10 | -0.126 | 11.3303 |

## Usable rows per property (B)

| property | base rows | new rows | new materials |
|---|---|---|---|
| E1_GPa | 25 | 6 | MH17-CELION-938, MH17-AS4-3502, MH17-AS4-997, MH17-T650-976, MH17-S2-SP381-284, MH17-S2-SP381-111 |
| E2_GPa | 25 | 4 | MH17-AS4-938, MH17-CELION-938, MH17-AS4-3502, MH17-AS4-997 |
| G12_GPa | 25 | 2 | MH17-AS4-3502, MH17-T650-976 |
| nu12 | 24 | 1 | MH17-CELION-938 |
| Xt_MPa | 25 | 7 | MH17-AS4-938, MH17-CELION-938, MH17-AS4-3502, MH17-AS4-997, MH17-T650-976, MH17-S2-SP381-284, MH17-S2-SP381-111 |
| Xc_MPa | 25 | 4 | MH17-AS4-938, MH17-CELION-938, MH17-AS4-3502, MH17-AS4-997 |
| Yt_MPa | 25 | 5 | MH17-AS4-938, MH17-CELION-938, MH17-AS4-3502, MH17-AS4-997, MH17-T650-976 |
| Yc_MPa | 25 | 3 | MH17-AS4-3502, MH17-AS4-997, MH17-T650-976 |
| S_5pct_MPa | 14 | 0 | - |
| S_pm45_max_MPa | 0 | 4 | MH17-CELION-938, MH17-AS4-3502, MH17-T650-976, MH17-S2-SP381-111 |
| S_unknown_MPa | 10 | 0 | - |

## Grouped CV, leave one matrix family out (usable values)

| property | C_base n | C_base R2 | C_base MAE | C_v2 n | C_v2 R2 | C_v2 MAE | v2 groups |
|---|---|---|---|---|---|---|---|
| E1_GPa | 25 | -0.011 | 30.8004 | 31 | -0.048 | 31.2781 | {"epoxy": 29, "bismaleimide": 1, "PAEK": 1} |
| E2_GPa | 25 | -0.051 | 1.9036 | 29 | -0.044 | 1.6635 | {"epoxy": 27, "bismaleimide": 1, "PAEK": 1} |
| G12_GPa | 25 | -0.034 | 0.9099 | 27 | -0.029 | 0.8908 | {"epoxy": 25, "bismaleimide": 1, "PAEK": 1} |
| nu12 | 24 | -0.289 | 0.0251 | 25 | -0.284 | 0.0244 | {"epoxy": 23, "bismaleimide": 1, "PAEK": 1} |
| Xt_MPa | 25 | -0.135 | 572.084 | 32 | -0.214 | 534.3928 | {"epoxy": 30, "bismaleimide": 1, "PAEK": 1} |
| Xc_MPa | 25 | -0.036 | 339.5429 | 29 | -0.029 | 305.4847 | {"epoxy": 27, "bismaleimide": 1, "PAEK": 1} |
| Yt_MPa | 25 | -3.154 | 33.5258 | 30 | -3.195 | 32.5383 | {"epoxy": 28, "bismaleimide": 1, "PAEK": 1} |
| Yc_MPa | 25 | -0.52 | 55.2529 | 28 | -0.431 | 50.3363 | {"epoxy": 26, "bismaleimide": 1, "PAEK": 1} |
| S_5pct_MPa | 14 | -0.703 | 13.7531 | 14 | -0.703 | 13.7531 | {"epoxy": 13, "PAEK": 1} |
| S_pm45_max_MPa | 0 | - | - | 4 | - | - | {"epoxy": 4} |
| S_unknown_MPa | 10 | - | - | 10 | - | - | {"epoxy": 10} |

## Train on the usable new rows only, test on the base rows (D)

| property | n train | n test | R2 | MAE |
|---|---|---|---|---|
| E1_GPa | 6 | 25 | 0.451 | 22.2314 |
| E2_GPa | 4 | 25 | - | - |
| G12_GPa | 2 | 25 | - | - |
| nu12 | 1 | 24 | - | - |
| Xt_MPa | 7 | 25 | 0.045 | 505.1561 |
| Xc_MPa | 4 | 25 | - | - |
| Yt_MPa | 5 | 25 | -0.146 | 16.3792 |
| Yc_MPa | 3 | 25 | - | - |
| S_5pct_MPa | 0 | 14 | - | - |
| S_pm45_max_MPa | 4 | 0 | - | - |
| S_unknown_MPa | 0 | 10 | - | - |
