# Checks of the v2 lamina data

long file: 297 values; wide file: 44 rows (19 new, 25 base).

Base rows of the wide file are identical to python/composite_lamina_dataset_v4.csv (all 23 columns).

## Checks 1-3: source, page, table / extractor agreement / units (pandera, hard)

- pandera LONG_SCHEMA: pass on 297 values (source, page, table and SHA-256 non-empty; unit fixed by property; disagreement settled on the page image; derived values carry a formula).
- extractor agreement: 205 values agree (of which 29 also in the 10 % image sample); 92 disagree or one extractor had no reading, all 92 settled on the page image.
- units: every stored value re-derives from value_raw/unit_raw with pint (1 ksi = 6.894757 MPa, 1 Msi = 6.894757 GPa; imperial conversions kept at 4 significant digits).
- raw units by property: CPT [in] 35; CPT [mm] 8; E1 [GPa] 9; E1 [Msi] 29; E2 [GPa] 9; E2 [Msi] 15; G12 [GPa] 7; G12 [Msi] 7; S [MPa] 9; S [ksi] 12; Vf [%] 28; Xc [MPa] 9; Xc [ksi] 27; Xt [MPa] 9; Xt [ksi] 29; Yc [MPa] 5; Yc [ksi] 5; Yt [MPa] 9; Yt [ksi] 15; density [g/cc] 6; density [g/cm^3] 7; nu12 [-] 8

## Check 4: soft physical bounds (engineering judgement, warnings only)

Bounds are my engineering judgement for RT dry UD prepreg laminae, not values from a source:
- carbon: E1 90-350, E2 5-13, G12 2.5-8, nu12 0.2-0.42, Xt 900-4000, Xc 700-2500, Yt 20-120, Yc 100-350, S 40-200, density 1.45-1.7, CPT 0.05-0.4, Vf 0.45-0.7
- glass: E1 30-65, E2 7-20, G12 2.5-8, nu12 0.2-0.35, Xt 700-2200, Xc 500-1600, Yt 20-100, Yc 80-250, S 40-150, density 1.8-2.2, CPT 0.05-0.4, Vf 0.4-0.7

1 values outside the bounds (listed below; base rows are reported, not edited). Rows of other fibre classes (boron, aramid) are not bounded.

- BASE-21 nu12: 0.164 outside 0.2-0.42 (carbon; base_v4 (values unchanged))

## Check 5: reciprocity and density / CPT / Vf consistency (warnings)

**5a. nu21 = nu12 * E2 / E1.** No source used here prints a measured nu21 (the MIL-HDBK-17 nu21 rows of the transverse tables are empty, and the data sheets give none), so nu21 is computed for each row and two physical conditions are checked: 0 < nu21 < nu12, and nu12^2 < E1/E2 (positive definite compliance).
Computed for 33 rows with nu12; failures: 0.

**5b. Density, CPT and Vf.** Inputs (FAW, fibre and resin density) are read from the cited pages of `tools/data_v2/config/consistency_inputs.csv`. With FAW in g/m^2 and CPT in mm, FAW/CPT/1000 is the fibre mass per volume of composite (= Vf * rho_f, in g/cm^3). Tolerance +-3 % (rule of mixtures, prompt). Data sheet values may mix statistics (typical CPT with mean Vf), so a difference is a flag, not an error.

| material | test | value | from | diff % | status |
|---|---|---|---|---|---|
| TCMA-2510-T700G | rho_m implied = (rho_c - FAW/CPT)/(1-Vf) | 1.163 | rho_m 1.267 (data sheet) | -8.2 | FLAG |
| TCMA-2511-T800S | rho_m implied = (rho_c - FAW/CPT)/(1-Vf) | 1.208 | rho_m 1.267 (data sheet) | -4.6 | FLAG |
| TCMA-2511-M46J | rho_m implied = (rho_c - FAW/CPT)/(1-Vf) | 1.186 | rho_m 1.267 (data sheet) | -6.4 | FLAG |
| TCMA-4000-T1100G | rho_m implied = (rho_c - FAW/CPT)/(1-Vf) | 1.246 | rho_m 1.260 (data sheet) | -1.1 | ok |
| MH17-AS4-E7K8 | rho_f implied = FAW/(CPT*Vf), nominal set; band 1.7-1.95 (judgement) | 1.761 | FAW, CPT and Vf of the normalization; diff = distance to the band | +0.0 | ok |
| MH17-AS4-938 | rho_f implied = FAW/(CPT*Vf), nominal set; band 1.7-1.95 (judgement) | 1.795 | FAW, CPT and Vf of the normalization; diff = distance to the band | +0.0 | ok |
| MH17-CELION-938 | rho_f implied = FAW/(CPT*Vf), nominal set; band 1.7-1.95 (judgement) | 1.795 | FAW, CPT and Vf of the normalization; diff = distance to the band | +0.0 | ok |
| MH17-AS4-3502 | rho_f implied = FAW/(CPT*Vf), nominal set; band 1.7-1.95 (judgement) | 1.754 | FAW, CPT and Vf of the normalization; diff = distance to the band | +0.0 | ok |
| MH17-AS4-997 | rho_f implied = FAW/(CPT*Vf), nominal set; band 1.7-1.95 (judgement) | 1.699 | FAW, CPT and Vf of the normalization; diff = distance to the band | -0.0 | FLAG |
| MH17-T650-976 | rho_f implied = FAW/(CPT*Vf), nominal set; band 1.7-1.95 (judgement) | 1.829 | FAW, CPT and Vf of the normalization; diff = distance to the band | +0.0 | ok |
| MH17-AS4-5250-3 | rho_f implied = FAW/(CPT*Vf), nominal set; band 1.7-1.95 (judgement) | 1.754 | FAW, CPT and Vf of the normalization; diff = distance to the band | +0.0 | ok |
| MH17-S2-SP381-284 | rho_f implied = FAW/(CPT*Vf), nominal set; band 2.4-2.6 (judgement) | 2.485 | FAW, CPT and Vf of the normalization; diff = distance to the band | +0.0 | ok |
| MH17-S2-SP381-111 | rho_f implied = FAW/(CPT*Vf), nominal set; band 2.4-2.6 (judgement) | 2.497 | FAW, CPT and Vf of the normalization; diff = distance to the band | +0.0 | ok |

## Check 6: comparison with the base rows (differences reported; base rows unchanged)

| base id | base material | v2 material | property | base value | v2 value | diff % | v2 source, page |
|---|---|---|---|---|---|---|---|
| 7 | AS4/3501-6 | MH17-AS4-3501-6-BLEED | E1 | 126 | 135.1 | +7.2 | MIL-HDBK-17-2F (17 June 2002) p.184 |
| 7 | AS4/3501-6 | MH17-AS4-3501-6-BLEED | E2 | 11 | 10.2 | -7.3 | MIL-HDBK-17-2F (17 June 2002) p.185 |
| 7 | AS4/3501-6 | MH17-AS4-3501-6-BLEED | Vf | 0.6 | 0.6 | +0.0 | MIL-HDBK-17-2F (17 June 2002) p.184 |
| 7 | AS4/3501-6 | MH17-AS4-3501-6-BLEED | Xc | 1480 | 1448 | -2.2 | MIL-HDBK-17-2F (17 June 2002) p.186 |
| 7 | AS4/3501-6 | MH17-AS4-3501-6-BLEED | Xt | 1950 | 2006 | +2.9 | MIL-HDBK-17-2F (17 June 2002) p.184 |
| 7 | AS4/3501-6 | MH17-AS4-3501-6-BLEED | Yt | 48 | 53.64 | +11.8 | MIL-HDBK-17-2F (17 June 2002) p.185 |
| 7 | AS4/3501-6 | MH17-AS4-3501-6-NOBLEED | E1 | 126 | 130.3 | +3.4 | MIL-HDBK-17-2F (17 June 2002) p.194 |
| 7 | AS4/3501-6 | MH17-AS4-3501-6-NOBLEED | E2 | 11 | 8.274 | -24.8 | MIL-HDBK-17-2F (17 June 2002) p.195 |
| 7 | AS4/3501-6 | MH17-AS4-3501-6-NOBLEED | Vf | 0.6 | 0.6 | +0.0 | MIL-HDBK-17-2F (17 June 2002) p.194 |
| 7 | AS4/3501-6 | MH17-AS4-3501-6-NOBLEED | Xc | 1480 | 1606 | +8.5 | MIL-HDBK-17-2F (17 June 2002) p.196 |
| 7 | AS4/3501-6 | MH17-AS4-3501-6-NOBLEED | Xt | 1950 | 1999 | +2.5 | MIL-HDBK-17-2F (17 June 2002) p.194 |
| 7 | AS4/3501-6 | MH17-AS4-3501-6-NOBLEED | Yt | 48 | 55.16 | +14.9 | MIL-HDBK-17-2F (17 June 2002) p.195 |
| 11 | IM7/8552 | HEX-8552-IM7-134 | E1 | 162.1 | 164 | +1.2 | HexPly 8552 EU data sheet (c) 2023 p.2 |
| 11 | IM7/8552 | HEX-8552-IM7-134 | E2 | 8.96 | 12 | +33.9 | HexPly 8552 EU data sheet (c) 2023 p.2 |
| 11 | IM7/8552 | HEX-8552-IM7-134 | S | 91.1 | 120 | +31.7 | HexPly 8552 EU data sheet (c) 2023 p.2 |
| 11 | IM7/8552 | HEX-8552-IM7-134 | Vf | 0.584 | 0.577 | -1.2 | HexPly 8552 EU data sheet (c) 2023 p.2 |
| 11 | IM7/8552 | HEX-8552-IM7-134 | Xc | 1731 | 1690 | -2.4 | HexPly 8552 EU data sheet (c) 2023 p.2 |
| 11 | IM7/8552 | HEX-8552-IM7-134 | Xt | 2212 | 2724 | +23.1 | HexPly 8552 EU data sheet (c) 2023 p.2 |
| 11 | IM7/8552 | HEX-8552-IM7-134 | Yt | 64.1 | 64 | -0.2 | HexPly 8552 EU data sheet (c) 2023 p.2 |
| 12 | AS4/8552 | HEX-8552-AS4-134 | E1 | 131.6 | 141 | +7.1 | HexPly 8552 EU data sheet (c) 2023 p.2 |
| 12 | AS4/8552 | HEX-8552-AS4-134 | E2 | 9.24 | 10 | +8.2 | HexPly 8552 EU data sheet (c) 2023 p.2 |
| 12 | AS4/8552 | HEX-8552-AS4-134 | S | 91.6 | 114 | +24.5 | HexPly 8552 EU data sheet (c) 2023 p.2 |
| 12 | AS4/8552 | HEX-8552-AS4-134 | Vf | 0.565 | 0.5742 | +1.6 | HexPly 8552 EU data sheet (c) 2023 p.2 |
| 12 | AS4/8552 | HEX-8552-AS4-134 | Xc | 1484 | 1531 | +3.2 | HexPly 8552 EU data sheet (c) 2023 p.2 |
| 12 | AS4/8552 | HEX-8552-AS4-134 | Xt | 1928 | 2207 | +14.5 | HexPly 8552 EU data sheet (c) 2023 p.2 |
| 12 | AS4/8552 | HEX-8552-AS4-134 | Yt | 63.9 | 81 | +26.8 | HexPly 8552 EU data sheet (c) 2023 p.2 |
| 23 | T1100G/3960 | TCMA-3960-T1100G-GR192 | E1 | 170.5 | 172 | +0.9 | 3960 Prepreg System_Rev. 6.29.2026 p.3 |
| 23 | T1100G/3960 | TCMA-3960-T1100G-GR192 | E2 | 9.17 | 9.24 | +0.8 | 3960 Prepreg System_Rev. 6.29.2026 p.3 |
| 23 | T1100G/3960 | TCMA-3960-T1100G-GR192 | G12 | 5.06 | 5.38 | +6.3 | 3960 Prepreg System_Rev. 6.29.2026 p.3 |
| 23 | T1100G/3960 | TCMA-3960-T1100G-GR192 | S | 92.6 | 107 | +15.6 | 3960 Prepreg System_Rev. 6.29.2026 p.3 |
| 23 | T1100G/3960 | TCMA-3960-T1100G-GR192 | Vf | 0.603 | 0.579 | -4.0 | 3960 Prepreg System_Rev. 6.29.2026 p.3 |
| 23 | T1100G/3960 | TCMA-3960-T1100G-GR192 | Xc | 1936 | 2062 | +6.5 | 3960 Prepreg System_Rev. 6.29.2026 p.3 |
| 23 | T1100G/3960 | TCMA-3960-T1100G-GR192 | Xt | 3645 | 3778 | +3.6 | 3960 Prepreg System_Rev. 6.29.2026 p.3 |
| 23 | T1100G/3960 | TCMA-3960-T1100G-GR192 | Yc | 262 | 259 | -1.1 | 3960 Prepreg System_Rev. 6.29.2026 p.3 |
| 23 | T1100G/3960 | TCMA-3960-T1100G-GR192 | Yt | 64.8 | 68.3 | +5.4 | 3960 Prepreg System_Rev. 6.29.2026 p.3 |

Values of a data sheet (typical, lot averages) or of another data set of the same system are expected to differ from the base values by several percent; the base rows are kept as they are.

## Summary

- hard failures: 0
- check 4 warnings: 1
- check 5 warnings: 4
