# RF experiment on the v2 data

Configuration from python/ml.py: {'n_estimators': 300, 'max_depth': 4, 'random_state': 0}; inputs ['fiber_class', 'matrix_family', 'Vf']; scikit-learn 1.9.1. New rows without a Vf are left out (TCMA-3900-T800S, HEX-F655-IM7). nu12 of base row 21 stays excluded, as in ml.py. A property with fewer than 5 rows (or, in grouped CV, a single matrix family) gets no model: n is shown, R2 and MAE are '-'.

A reproduces python/model/loocv_results.json: yes, all 9 properties identical.

- **A (before):** the model in use: 25 base rows of v1, S_MPa mixing 14 values at 5 % strain and 10 of unknown definition.
- **B0 (reference):** v2 rows, every value (data sheets, Screening, the flagged E1), shear definitions merged into one S: the setup of the first v2 run, on the current data.
- **B (after):** v2 rows, usable_for_training values only, one model per shear definition; S_5pct only with S_test_method pm45 (user decision 10). B_base scores the same LOOCV predictions on the base rows only.

## LOOCV before and after

| property | A n | A R2 | A MAE | B0 n | B0 R2 | B0 MAE | B n | B R2 | B MAE | B_base n | B_base R2 | B_base MAE |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| E1_GPa | 25 | 0.44 | 21.3263 | 46 | 0.514 | 17.2773 | 35 | 0.543 | 16.2302 | 25 | 0.41 | 20.3865 |
| E2_GPa | 25 | -0.023 | 1.8501 | 45 | 0.099 | 1.1595 | 33 | -0.033 | 1.4561 | 25 | -0.043 | 1.8211 |
| G12_GPa | 25 | 0.302 | 0.6098 | 39 | 0.284 | 0.5827 | 31 | 0.239 | 0.6219 | 25 | 0.342 | 0.6118 |
| nu12 | 24 | -0.406 | 0.0275 | 36 | -0.211 | 0.0221 | 29 | -0.326 | 0.0255 | 24 | -0.381 | 0.0271 |
| Xt_MPa | 25 | 0.305 | 421.4855 | 46 | 0.305 | 363.9093 | 36 | 0.291 | 386.5982 | 25 | 0.288 | 426.6792 |
| Xc_MPa | 25 | -0.104 | 326.4966 | 45 | 0.004 | 224.8788 | 33 | -0.045 | 249.2878 | 25 | -0.055 | 309.5215 |
| Yt_MPa | 25 | 0.035 | 15.0988 | 44 | 0.22 | 13.8548 | 33 | 0.323 | 13.0563 | 25 | 0.127 | 14.2453 |
| Yc_MPa | 25 | 0.128 | 41.7173 | 36 | 0.159 | 36.1645 | 32 | 0.156 | 38.9458 | 25 | 0.128 | 41.5608 |
| S_MPa (v1, mixed) | 24 | -0.229 | 12.5971 | - | - | - | - | - | - | - | - | - |
| S merged (all definitions) | - | - | - | 44 | -0.427 | 21.0027 | - | - | - | - | - | - |
| S_5pct_MPa | - | - | - | - | - | - | 15 | -0.07 | 10.3095 | 11 | -0.207 | 12.0831 |
| S_pm45_max_MPa | - | - | - | - | - | - | 4 | - | - | 0 | - | - |
| S_unknown_MPa | - | - | - | - | - | - | 10 | -0.126 | 11.3303 | 10 | -0.126 | 11.3303 |

## Usable rows per property (B)

| property | base rows | new rows | new materials |
|---|---|---|---|
| E1_GPa | 25 | 10 | MH17-CELION-938, MH17-AS4-3502, MH17-AS4-997, MH17-T650-976, MH17-S2-SP381-284, MH17-S2-SP381-111, NCAMP-IMS65-EP2190, NCAMP-AS4-LMPAEK, NCAMP-AS7-LMPAEK, NCAMP-T700GC-TC1225-SLIT |
| E2_GPa | 25 | 8 | MH17-AS4-938, MH17-CELION-938, MH17-AS4-3502, MH17-AS4-997, NCAMP-IMS65-EP2190, NCAMP-AS4-LMPAEK, NCAMP-AS7-LMPAEK, NCAMP-T700GC-TC1225-SLIT |
| G12_GPa | 25 | 6 | MH17-AS4-3502, MH17-T650-976, NCAMP-IMS65-EP2190, NCAMP-AS4-LMPAEK, NCAMP-AS7-LMPAEK, NCAMP-T700GC-TC1225-SLIT |
| nu12 | 24 | 5 | MH17-CELION-938, NCAMP-IMS65-EP2190, NCAMP-AS4-LMPAEK, NCAMP-AS7-LMPAEK, NCAMP-T700GC-TC1225-SLIT |
| Xt_MPa | 25 | 11 | MH17-AS4-938, MH17-CELION-938, MH17-AS4-3502, MH17-AS4-997, MH17-T650-976, MH17-S2-SP381-284, MH17-S2-SP381-111, NCAMP-IMS65-EP2190, NCAMP-AS4-LMPAEK, NCAMP-AS7-LMPAEK, NCAMP-T700GC-TC1225-SLIT |
| Xc_MPa | 25 | 8 | MH17-AS4-938, MH17-CELION-938, MH17-AS4-3502, MH17-AS4-997, NCAMP-IMS65-EP2190, NCAMP-AS4-LMPAEK, NCAMP-AS7-LMPAEK, NCAMP-T700GC-TC1225-SLIT |
| Yt_MPa | 25 | 8 | MH17-AS4-938, MH17-CELION-938, MH17-AS4-3502, MH17-AS4-997, MH17-T650-976, NCAMP-IMS65-EP2190, NCAMP-AS7-LMPAEK, NCAMP-T700GC-TC1225-SLIT |
| Yc_MPa | 25 | 7 | MH17-AS4-3502, MH17-AS4-997, MH17-T650-976, NCAMP-IMS65-EP2190, NCAMP-AS4-LMPAEK, NCAMP-AS7-LMPAEK, NCAMP-T700GC-TC1225-SLIT |
| S_5pct_MPa | 11 | 4 | NCAMP-IMS65-EP2190, NCAMP-AS4-LMPAEK, NCAMP-AS7-LMPAEK, NCAMP-T700GC-TC1225-SLIT |
| S_pm45_max_MPa | 0 | 4 | MH17-CELION-938, MH17-AS4-3502, MH17-T650-976, MH17-S2-SP381-111 |
| S_unknown_MPa | 10 | 0 | - |

## Grouped CV, leave one matrix family out (usable values)

| property | C_base n | C_base R2 | C_base MAE | C_v2 n | C_v2 R2 | C_v2 MAE | v2 groups |
|---|---|---|---|---|---|---|---|
| E1_GPa | 25 | -0.011 | 30.8004 | 35 | -0.111 | 28.3584 | {"epoxy": 29, "PAEK": 4, "bismaleimide": 1, "unknown": 1} |
| E2_GPa | 25 | -0.051 | 1.9036 | 33 | -0.056 | 1.471 | {"epoxy": 27, "PAEK": 4, "bismaleimide": 1, "unknown": 1} |
| G12_GPa | 25 | -0.034 | 0.9099 | 31 | -0.151 | 0.8464 | {"epoxy": 25, "PAEK": 4, "bismaleimide": 1, "unknown": 1} |
| nu12 | 24 | -0.289 | 0.0251 | 29 | -0.716 | 0.027 | {"epoxy": 23, "PAEK": 4, "bismaleimide": 1, "unknown": 1} |
| Xt_MPa | 25 | -0.135 | 572.084 | 36 | -0.841 | 676.8608 | {"epoxy": 30, "PAEK": 4, "bismaleimide": 1, "unknown": 1} |
| Xc_MPa | 25 | -0.036 | 339.5429 | 33 | -0.039 | 267.1839 | {"epoxy": 27, "PAEK": 4, "bismaleimide": 1, "unknown": 1} |
| Yt_MPa | 25 | -3.154 | 33.5258 | 33 | -1.926 | 29.2337 | {"epoxy": 28, "PAEK": 3, "bismaleimide": 1, "unknown": 1} |
| Yc_MPa | 25 | -0.52 | 55.2529 | 32 | -0.908 | 56.8178 | {"epoxy": 26, "PAEK": 4, "bismaleimide": 1, "unknown": 1} |
| S_5pct_MPa | 11 | -1.132 | 15.9471 | 15 | -1.162 | 15.0782 | {"epoxy": 10, "PAEK": 4, "unknown": 1} |
| S_pm45_max_MPa | 0 | - | - | 4 | - | - | {"epoxy": 4} |
| S_unknown_MPa | 10 | - | - | 10 | - | - | {"epoxy": 10} |

## Train on the usable new rows only, test on the base rows (D)

| property | n train | n test | R2 | MAE |
|---|---|---|---|---|
| E1_GPa | 10 | 25 | 0.605 | 19.0774 |
| E2_GPa | 8 | 25 | -0.048 | 1.9052 |
| G12_GPa | 6 | 25 | -0.11 | 0.9072 |
| nu12 | 5 | 24 | -0.369 | 0.0257 |
| Xt_MPa | 11 | 25 | 0.074 | 491.9437 |
| Xc_MPa | 8 | 25 | -0.072 | 331.0468 |
| Yt_MPa | 8 | 25 | -0.251 | 16.6871 |
| Yc_MPa | 7 | 25 | -0.626 | 56.4086 |
| S_5pct_MPa | 4 | 11 | - | - |
| S_pm45_max_MPa | 4 | 0 | - | - |
| S_unknown_MPa | 0 | 10 | - | - |
