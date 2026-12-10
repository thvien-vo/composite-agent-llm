# Checks of the v2 lamina data

long file: 493 values; wide file: 48 rows (23 new, 25 base).

Base rows of the wide file are identical to python/composite_lamina_dataset_v4.csv (all 22 other columns); each base S_MPa value sits, unchanged, in the column of its definition (S_5pct: 14, S_unknown: 10, none: 1).

## Checks 1-3: source, page, table / extractor agreement / units (pandera, hard)

- pandera LONG_SCHEMA: pass on 493 values (source, page, table and SHA-256 non-empty; unit fixed by property; disagreement settled on the page image; derived values carry a formula).
- extractor agreement: 328 values agree (of which 45 also in the 10 % image sample); 165 disagree or one extractor had no reading, all 165 settled on the page image.
- units: every stored value re-derives from value_raw/unit_raw with pint (1 ksi = 6.894757 MPa, 1 Msi = 6.894757 GPa; imperial conversions kept at 4 significant digits).
- raw units by property: CPT [in] 51; CPT [mm] 8; E1 [GPa] 9; E1 [Msi] 49; E2 [GPa] 8; E2 [Msi] 30; E2c [Msi] 1; G12 [GPa] 6; G12 [Msi] 23; S_5pct [MPa] 5; S_5pct [ksi] 14; S_pm45_max [ksi] 12; S_unknown [MPa] 3; S_vnotch_max [MPa] 1; Vf [%] 44; Xc [MPa] 9; Xc [ksi] 47; Xt [MPa] 9; Xt [ksi] 49; Yc [MPa] 4; Yc [ksi] 21; Yt [MPa] 8; Yt [ksi] 30; density [g/cc] 22; density [g/cm^3] 7; nu12 [-] 23

## Check 4: soft physical bounds (engineering judgement, warnings only)

Bounds are my engineering judgement for RT dry UD prepreg laminae, not values from a source (the S bound applies to each shear definition):
- carbon: E1 90-350, E2 5-13, G12 2.5-8, nu12 0.2-0.42, Xt 900-4000, Xc 700-2500, Yt 20-120, Yc 100-350, S 40-200, density 1.45-1.7, CPT 0.05-0.4, Vf 0.45-0.7
- glass: E1 30-65, E2 7-20, G12 2.5-8, nu12 0.2-0.35, Xt 700-2200, Xc 500-1600, Yt 20-100, Yc 80-250, S 40-150, density 1.8-2.2, CPT 0.05-0.4, Vf 0.4-0.7

1 values outside the bounds (listed below; base rows are reported, not edited). Rows of other fibre classes (boron, aramid) are not bounded.

- BASE-21 nu12: 0.164 outside 0.2-0.42 (carbon; base_v4 (values unchanged))

## Check 5: reciprocity and density / CPT / Vf consistency (warnings)

**5a. nu21 = nu12 * E2 / E1.** No source used here prints a measured nu21 (the MIL-HDBK-17 nu21 rows of the transverse tables are empty, and the data sheets give none), so nu21 is computed for each row and two physical conditions are checked: 0 < nu21 < nu12, and nu12^2 < E1/E2 (positive definite compliance).
Computed for 36 rows with nu12, E1 and E2; failures: 0.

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

A shear strength is compared with the base S only when both have the same definition (base definitions in `tools/data_v2/config/base_s_definition.csv`); other pairs are listed below the table, without a difference.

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
| 11 | IM7/8552 | BASE-11 | E1 | 162.1 | 162.1 | +0.0 | CAM-RP-2009-015 Rev B (April 16 2019) p.28 |
| 11 | IM7/8552 | BASE-11 | E2 | 8.96 | 8.963 | +0.0 | CAM-RP-2009-015 Rev B (April 16 2019) p.28 |
| 11 | IM7/8552 | BASE-11 | G12 | 4.69 | 4.688 | -0.0 | CAM-RP-2009-015 Rev B (April 16 2019) p.28 |
| 11 | IM7/8552 | BASE-11 | S_5pct | 91.1 | 91.15 | +0.1 | CAM-RP-2009-015 Rev B (April 16 2019) p.28 |
| 11 | IM7/8552 | BASE-11 | Vf | 0.584 | 0.573 | -1.9 | CAM-RP-2009-015 Rev B (April 16 2019) p.30 |
| 11 | IM7/8552 | BASE-11 | Xc | 1731 | 1731 | +0.0 | CAM-RP-2009-015 Rev B (April 16 2019) p.28 |
| 11 | IM7/8552 | BASE-11 | Xt | 2212 | 2212 | +0.0 | CAM-RP-2009-015 Rev B (April 16 2019) p.28 |
| 11 | IM7/8552 | BASE-11 | Yc | 286 | 285.7 | -0.1 | CAM-RP-2009-015 Rev B (April 16 2019) p.28 |
| 11 | IM7/8552 | BASE-11 | Yt | 64.1 | 64.05 | -0.1 | CAM-RP-2009-015 Rev B (April 16 2019) p.28 |
| 11 | IM7/8552 | BASE-11 | nu12 | 0.316 | 0.316 | +0.0 | CAM-RP-2009-015 Rev B (April 16 2019) p.28 |
| 11 | IM7/8552 | HEX-8552-IM7-134 | E1 | 162.1 | 164 | +1.2 | HexPly 8552 EU data sheet (c) 2023 p.2 |
| 11 | IM7/8552 | HEX-8552-IM7-134 | E2 | 8.96 | 12 | +33.9 | HexPly 8552 EU data sheet (c) 2023 p.2 |
| 11 | IM7/8552 | HEX-8552-IM7-134 | Vf | 0.584 | 0.577 | -1.2 | HexPly 8552 EU data sheet (c) 2023 p.2 |
| 11 | IM7/8552 | HEX-8552-IM7-134 | Xc | 1731 | 1690 | -2.4 | HexPly 8552 EU data sheet (c) 2023 p.2 |
| 11 | IM7/8552 | HEX-8552-IM7-134 | Xt | 2212 | 2724 | +23.1 | HexPly 8552 EU data sheet (c) 2023 p.2 |
| 11 | IM7/8552 | HEX-8552-IM7-134 | Yt | 64.1 | 64 | -0.2 | HexPly 8552 EU data sheet (c) 2023 p.2 |
| 12 | AS4/8552 | BASE-12 | E1 | 131.6 | 131.6 | +0.0 | CAM-RP-2010-002 Rev A (May 6 2011) p.30 |
| 12 | AS4/8552 | BASE-12 | E2 | 9.24 | 9.239 | -0.0 | CAM-RP-2010-002 Rev A (May 6 2011) p.30 |
| 12 | AS4/8552 | BASE-12 | G12 | 4.83 | 4.826 | -0.1 | CAM-RP-2010-002 Rev A (May 6 2011) p.30 |
| 12 | AS4/8552 | BASE-12 | S_5pct | 91.6 | 91.56 | -0.0 | CAM-RP-2010-002 Rev A (May 6 2011) p.30 |
| 12 | AS4/8552 | BASE-12 | Vf | 0.565 | 0.5956 | +5.4 | CAM-RP-2010-002 Rev A (May 6 2011) p.32 |
| 12 | AS4/8552 | BASE-12 | Xc | 1484 | 1484 | +0.0 | CAM-RP-2010-002 Rev A (May 6 2011) p.30 |
| 12 | AS4/8552 | BASE-12 | Xt | 1928 | 1928 | +0.0 | CAM-RP-2010-002 Rev A (May 6 2011) p.30 |
| 12 | AS4/8552 | BASE-12 | Yc | 268 | 267.9 | -0.0 | CAM-RP-2010-002 Rev A (May 6 2011) p.30 |
| 12 | AS4/8552 | BASE-12 | Yt | 63.9 | 63.91 | +0.0 | CAM-RP-2010-002 Rev A (May 6 2011) p.30 |
| 12 | AS4/8552 | BASE-12 | nu12 | 0.302 | 0.302 | +0.0 | CAM-RP-2010-002 Rev A (May 6 2011) p.30 |
| 12 | AS4/8552 | HEX-8552-AS4-134 | E1 | 131.6 | 141 | +7.1 | HexPly 8552 EU data sheet (c) 2023 p.2 |
| 12 | AS4/8552 | HEX-8552-AS4-134 | E2 | 9.24 | 10 | +8.2 | HexPly 8552 EU data sheet (c) 2023 p.2 |
| 12 | AS4/8552 | HEX-8552-AS4-134 | Vf | 0.565 | 0.5742 | +1.6 | HexPly 8552 EU data sheet (c) 2023 p.2 |
| 12 | AS4/8552 | HEX-8552-AS4-134 | Xc | 1484 | 1531 | +3.2 | HexPly 8552 EU data sheet (c) 2023 p.2 |
| 12 | AS4/8552 | HEX-8552-AS4-134 | Xt | 1928 | 2207 | +14.5 | HexPly 8552 EU data sheet (c) 2023 p.2 |
| 12 | AS4/8552 | HEX-8552-AS4-134 | Yt | 63.9 | 81 | +26.8 | HexPly 8552 EU data sheet (c) 2023 p.2 |
| 14 | T650/5320-1 | BASE-14 | E1 | 138.4 | 138.4 | +0.0 | CAM-RP-2013-002 Rev A (January 27 2017) p.22 |
| 14 | T650/5320-1 | BASE-14 | E2 | 9.18 | 9.177 | -0.0 | CAM-RP-2013-002 Rev A (January 27 2017) p.22 |
| 14 | T650/5320-1 | BASE-14 | G12 | 4.95 | 4.95 | +0.0 | CAM-RP-2013-002 Rev A (January 27 2017) p.22 |
| 14 | T650/5320-1 | BASE-14 | S_5pct | 93.1 | 93.09 | -0.0 | CAM-RP-2013-002 Rev A (January 27 2017) p.22 |
| 14 | T650/5320-1 | BASE-14 | Vf | 0.586 | 0.6188 | +5.6 | CAM-RP-2013-002 Rev A (January 27 2017) p.24 |
| 14 | T650/5320-1 | BASE-14 | Xc | 1640 | 1640 | +0.0 | CAM-RP-2013-002 Rev A (January 27 2017) p.22 |
| 14 | T650/5320-1 | BASE-14 | Xt | 2062 | 2062 | +0.0 | CAM-RP-2013-002 Rev A (January 27 2017) p.22 |
| 14 | T650/5320-1 | BASE-14 | Yc | 274 | 274.1 | +0.0 | CAM-RP-2013-002 Rev A (January 27 2017) p.22 |
| 14 | T650/5320-1 | BASE-14 | Yt | 69.6 | 69.61 | +0.0 | CAM-RP-2013-002 Rev A (January 27 2017) p.22 |
| 14 | T650/5320-1 | BASE-14 | nu12 | 0.326 | 0.326 | +0.0 | CAM-RP-2013-002 Rev A (January 27 2017) p.22 |
| 18 | HTS40/MTM45-1 | BASE-18 | E1 | 129.3 | 129.3 | +0.0 | CAM-RP-2009-010 Rev B (March 25 2016) p.24 |
| 18 | HTS40/MTM45-1 | BASE-18 | E2 | 8.27 | 8.274 | +0.0 | CAM-RP-2009-010 Rev B (March 25 2016) p.24 |
| 18 | HTS40/MTM45-1 | BASE-18 | G12 | 3.94 | 3.93 | -0.3 | CAM-RP-2009-010 Rev B (March 25 2016) p.24 |
| 18 | HTS40/MTM45-1 | BASE-18 | S_5pct | 70.2 | 70.19 | -0.0 | CAM-RP-2009-010 Rev B (March 25 2016) p.24 |
| 18 | HTS40/MTM45-1 | BASE-18 | Vf | 0.586 | 0.5931 | +1.2 | CAM-RP-2009-010 Rev B (March 25 2016) p.26 |
| 18 | HTS40/MTM45-1 | BASE-18 | Xc | 1346 | 1346 | +0.0 | CAM-RP-2009-010 Rev B (March 25 2016) p.24 |
| 18 | HTS40/MTM45-1 | BASE-18 | Xt | 2116 | 2116 | +0.0 | CAM-RP-2009-010 Rev B (March 25 2016) p.24 |
| 18 | HTS40/MTM45-1 | BASE-18 | Yc | 195 | 195.1 | +0.1 | CAM-RP-2009-010 Rev B (March 25 2016) p.24 |
| 18 | HTS40/MTM45-1 | BASE-18 | Yt | 60.1 | 60.12 | +0.0 | CAM-RP-2009-010 Rev B (March 25 2016) p.24 |
| 19 | MR60H/NB4708 | BASE-19 | E1 | 142.2 | 142.2 | +0.0 | CAM-RP-2010-041 Rev A (August 19 2011) p.31 |
| 19 | MR60H/NB4708 | BASE-19 | E2 | 7.72 | 7.722 | +0.0 | CAM-RP-2010-041 Rev A (August 19 2011) p.31 |
| 19 | MR60H/NB4708 | BASE-19 | G12 | 3.79 | 3.792 | +0.1 | CAM-RP-2010-041 Rev A (August 19 2011) p.31 |
| 19 | MR60H/NB4708 | BASE-19 | S_5pct | 53.8 | 53.78 | -0.0 | CAM-RP-2010-041 Rev A (August 19 2011) p.31 |
| 19 | MR60H/NB4708 | BASE-19 | Vf | 0.518 | 0.5433 | +4.9 | CAM-RP-2010-041 Rev A (August 19 2011) p.33 |
| 19 | MR60H/NB4708 | BASE-19 | Xc | 1333 | 1333 | +0.0 | CAM-RP-2010-041 Rev A (August 19 2011) p.31 |
| 19 | MR60H/NB4708 | BASE-19 | Xt | 2458 | 2458 | +0.0 | CAM-RP-2010-041 Rev A (August 19 2011) p.31 |
| 19 | MR60H/NB4708 | BASE-19 | Yc | 165 | 165.3 | +0.2 | CAM-RP-2010-041 Rev A (August 19 2011) p.31 |
| 19 | MR60H/NB4708 | BASE-19 | Yt | 39.6 | 39.64 | +0.1 | CAM-RP-2010-041 Rev A (August 19 2011) p.31 |
| 19 | MR60H/NB4708 | BASE-19 | nu12 | 0.337 | 0.337 | +0.0 | CAM-RP-2010-041 Rev A (August 19 2011) p.31 |
| 20 | IM7G/EP2202 | BASE-20 | E1 | 157.2 | 157.2 | +0.0 | CAM-RP-2014-017 Rev N/C (August 23 2017) p.24 |
| 20 | IM7G/EP2202 | BASE-20 | E2 | 8.84 | 8.839 | -0.0 | CAM-RP-2014-017 Rev N/C (August 23 2017) p.24 |
| 20 | IM7G/EP2202 | BASE-20 | G12 | 4.57 | 4.571 | +0.0 | CAM-RP-2014-017 Rev N/C (August 23 2017) p.24 |
| 20 | IM7G/EP2202 | BASE-20 | S_5pct | 79.7 | 79.72 | +0.0 | CAM-RP-2014-017 Rev N/C (August 23 2017) p.24 |
| 20 | IM7G/EP2202 | BASE-20 | Vf | 0.584 | 0.6195 | +6.1 | CAM-RP-2014-017 Rev N/C (August 23 2017) p.26 |
| 20 | IM7G/EP2202 | BASE-20 | Xc | 1685 | 1685 | +0.0 | CAM-RP-2014-017 Rev N/C (August 23 2017) p.24 |
| 20 | IM7G/EP2202 | BASE-20 | Xt | 2967 | 2967 | +0.0 | CAM-RP-2014-017 Rev N/C (August 23 2017) p.24 |
| 20 | IM7G/EP2202 | BASE-20 | Yc | 262 | 261.6 | -0.2 | CAM-RP-2014-017 Rev N/C (August 23 2017) p.24 |
| 20 | IM7G/EP2202 | BASE-20 | Yt | 77 | 77.01 | +0.0 | CAM-RP-2014-017 Rev N/C (August 23 2017) p.24 |
| 20 | IM7G/EP2202 | BASE-20 | nu12 | 0.317 | 0.317 | +0.0 | CAM-RP-2014-017 Rev N/C (August 23 2017) p.24 |
| 21 | T40-800/5215 | BASE-21 | E1 | 150.4 | 150.4 | +0.0 | CAM-RP-2010-048 Rev N/C (July 27 2012) p.24 |
| 21 | T40-800/5215 | BASE-21 | E2 | 7.79 | 7.791 | +0.0 | CAM-RP-2010-048 Rev N/C (July 27 2012) p.24 |
| 21 | T40-800/5215 | BASE-21 | G12 | 3.74 | 3.737 | -0.1 | CAM-RP-2010-048 Rev N/C (July 27 2012) p.24 |
| 21 | T40-800/5215 | BASE-21 | Vf | 0.553 | 0.5668 | +2.5 | CAM-RP-2010-048 Rev N/C (July 27 2012) p.26 |
| 21 | T40-800/5215 | BASE-21 | Xc | 1423 | 1423 | +0.0 | CAM-RP-2010-048 Rev N/C (July 27 2012) p.24 |
| 21 | T40-800/5215 | BASE-21 | Xt | 2473 | 2473 | +0.0 | CAM-RP-2010-048 Rev N/C (July 27 2012) p.24 |
| 21 | T40-800/5215 | BASE-21 | Yc | 205 | 204.6 | -0.2 | CAM-RP-2010-048 Rev N/C (July 27 2012) p.24 |
| 21 | T40-800/5215 | BASE-21 | Yt | 42 | 41.99 | -0.0 | CAM-RP-2010-048 Rev N/C (July 27 2012) p.24 |
| 21 | T40-800/5215 | BASE-21 | nu12 | 0.164 | 0.16 | -2.4 | CAM-RP-2010-048 Rev N/C (July 27 2012) p.24 |
| 22 | T650/5250-5 | BASE-22 | E1 | 141.2 | 141.2 | +0.0 | CAM-RP-2010-079 Rev C (October 10 2017) p.23 |
| 22 | T650/5250-5 | BASE-22 | E2 | 9.31 | 9.308 | -0.0 | CAM-RP-2010-079 Rev C (October 10 2017) p.23 |
| 22 | T650/5250-5 | BASE-22 | G12 | 4.96 | 4.964 | +0.1 | CAM-RP-2010-079 Rev C (October 10 2017) p.23 |
| 22 | T650/5250-5 | BASE-22 | Vf | 0.586 | 0.5991 | +2.2 | CAM-RP-2010-079 Rev C (October 10 2017) p.26 |
| 22 | T650/5250-5 | BASE-22 | Xc | 1720 | 1720 | +0.0 | CAM-RP-2010-079 Rev C (October 10 2017) p.23 |
| 22 | T650/5250-5 | BASE-22 | Xt | 2079 | 2079 | +0.0 | CAM-RP-2010-079 Rev C (October 10 2017) p.23 |
| 22 | T650/5250-5 | BASE-22 | Yc | 270 | 270.3 | +0.1 | CAM-RP-2010-079 Rev C (October 10 2017) p.23 |
| 22 | T650/5250-5 | BASE-22 | Yt | 75.8 | 75.84 | +0.1 | CAM-RP-2010-079 Rev C (October 10 2017) p.23 |
| 22 | T650/5250-5 | BASE-22 | nu12 | 0.304 | 0.304 | +0.0 | CAM-RP-2010-079 Rev C (October 10 2017) p.23 |
| 23 | T1100G/3960 | BASE-23 | E1 | 170.5 | 170.5 | +0.0 | CAM-RP-2023-002 Rev B (January 2 2026) p.33 |
| 23 | T1100G/3960 | BASE-23 | E2 | 9.17 | 9.17 | +0.0 | CAM-RP-2023-002 Rev B (January 2 2026) p.33 |
| 23 | T1100G/3960 | BASE-23 | G12 | 5.06 | 5.059 | -0.0 | CAM-RP-2023-002 Rev B (January 2 2026) p.33 |
| 23 | T1100G/3960 | BASE-23 | S_5pct | 92.6 | 92.6 | +0.0 | CAM-RP-2023-002 Rev B (January 2 2026) p.33 |
| 23 | T1100G/3960 | BASE-23 | Vf | 0.603 | 0.5786 | -4.0 | CAM-RP-2023-002 Rev B (January 2 2026) p.37 |
| 23 | T1100G/3960 | BASE-23 | Xc | 1936 | 1936 | +0.0 | CAM-RP-2023-002 Rev B (January 2 2026) p.33 |
| 23 | T1100G/3960 | BASE-23 | Xt | 3645 | 3645 | +0.0 | CAM-RP-2023-002 Rev B (January 2 2026) p.33 |
| 23 | T1100G/3960 | BASE-23 | Yc | 262 | 262.1 | +0.0 | CAM-RP-2023-002 Rev B (January 2 2026) p.33 |
| 23 | T1100G/3960 | BASE-23 | Yt | 64.8 | 64.8 | +0.0 | CAM-RP-2023-002 Rev B (January 2 2026) p.33 |
| 23 | T1100G/3960 | BASE-23 | nu12 | 0.3344 | 0.3344 | +0.0 | CAM-RP-2023-002 Rev B (January 2 2026) p.33 |
| 23 | T1100G/3960 | TCMA-3960-T1100G-GR192 | E1 | 170.5 | 172 | +0.9 | 3960 Prepreg System_Rev. 6.29.2026 p.3 |
| 23 | T1100G/3960 | TCMA-3960-T1100G-GR192 | E2 | 9.17 | 9.24 | +0.8 | 3960 Prepreg System_Rev. 6.29.2026 p.3 |
| 23 | T1100G/3960 | TCMA-3960-T1100G-GR192 | G12 | 5.06 | 5.38 | +6.3 | 3960 Prepreg System_Rev. 6.29.2026 p.3 |
| 23 | T1100G/3960 | TCMA-3960-T1100G-GR192 | S_5pct | 92.6 | 107 | +15.6 | 3960 Prepreg System_Rev. 6.29.2026 p.3 |
| 23 | T1100G/3960 | TCMA-3960-T1100G-GR192 | Vf | 0.603 | 0.579 | -4.0 | 3960 Prepreg System_Rev. 6.29.2026 p.3 |
| 23 | T1100G/3960 | TCMA-3960-T1100G-GR192 | Xc | 1936 | 2062 | +6.5 | 3960 Prepreg System_Rev. 6.29.2026 p.3 |
| 23 | T1100G/3960 | TCMA-3960-T1100G-GR192 | Xt | 3645 | 3778 | +3.6 | 3960 Prepreg System_Rev. 6.29.2026 p.3 |
| 23 | T1100G/3960 | TCMA-3960-T1100G-GR192 | Yc | 262 | 259 | -1.1 | 3960 Prepreg System_Rev. 6.29.2026 p.3 |
| 23 | T1100G/3960 | TCMA-3960-T1100G-GR192 | Yt | 64.8 | 68.3 | +5.4 | 3960 Prepreg System_Rev. 6.29.2026 p.3 |
| 24 | T1100GC/TC380 | BASE-24 | E1 | 158.4 | 158.4 | +0.0 | CAM-RP-2025-021 Rev - (September 24 2025) p.32 |
| 24 | T1100GC/TC380 | BASE-24 | E2 | 7.66 | 7.66 | +0.0 | CAM-RP-2025-021 Rev - (September 24 2025) p.32 |
| 24 | T1100GC/TC380 | BASE-24 | G12 | 3.96 | 3.958 | -0.1 | CAM-RP-2025-021 Rev - (September 24 2025) p.32 |
| 24 | T1100GC/TC380 | BASE-24 | S_5pct | 76.9 | 76.95 | +0.1 | CAM-RP-2025-021 Rev - (September 24 2025) p.32 |
| 24 | T1100GC/TC380 | BASE-24 | Vf | 0.55 | 0.5596 | +1.7 | CAM-RP-2025-021 Rev - (September 24 2025) p.39 |
| 24 | T1100GC/TC380 | BASE-24 | Xc | 1629 | 1629 | +0.0 | CAM-RP-2025-021 Rev - (September 24 2025) p.32 |
| 24 | T1100GC/TC380 | BASE-24 | Xt | 3277 | 3277 | +0.0 | CAM-RP-2025-021 Rev - (September 24 2025) p.32 |
| 24 | T1100GC/TC380 | BASE-24 | Yc | 202 | 202.2 | +0.1 | CAM-RP-2025-021 Rev - (September 24 2025) p.32 |
| 24 | T1100GC/TC380 | BASE-24 | Yt | 73.8 | 73.77 | -0.0 | CAM-RP-2025-021 Rev - (September 24 2025) p.32 |
| 24 | T1100GC/TC380 | BASE-24 | nu12 | 0.3132 | 0.3132 | +0.0 | CAM-RP-2025-021 Rev - (September 24 2025) p.32 |
| 25 | T700GC/TC1225 | BASE-25 | E1 | 130.5 | 130.5 | +0.0 | CAM-RP-2019-036 Rev A (May 10 2021) p.27 |
| 25 | T700GC/TC1225 | BASE-25 | E2 | 9.09 | 9.087 | -0.0 | CAM-RP-2019-036 Rev A (May 10 2021) p.27 |
| 25 | T700GC/TC1225 | BASE-25 | G12 | 4.65 | 4.646 | -0.1 | CAM-RP-2019-036 Rev A (May 10 2021) p.27 |
| 25 | T700GC/TC1225 | BASE-25 | S_5pct | 65.5 | 65.53 | +0.0 | CAM-RP-2019-036 Rev A (May 10 2021) p.27 |
| 25 | T700GC/TC1225 | BASE-25 | Vf | 0.587 | 0.5893 | +0.4 | CAM-RP-2019-036 Rev A (May 10 2021) p.29 |
| 25 | T700GC/TC1225 | BASE-25 | Xc | 1250 | 1250 | +0.0 | CAM-RP-2019-036 Rev A (May 10 2021) p.27 |
| 25 | T700GC/TC1225 | BASE-25 | Xt | 2422 | 2422 | +0.0 | CAM-RP-2019-036 Rev A (May 10 2021) p.27 |
| 25 | T700GC/TC1225 | BASE-25 | Yc | 212 | 212.1 | +0.0 | CAM-RP-2019-036 Rev A (May 10 2021) p.27 |
| 25 | T700GC/TC1225 | BASE-25 | Yt | 94.3 | 94.32 | +0.0 | CAM-RP-2019-036 Rev A (May 10 2021) p.27 |
| 25 | T700GC/TC1225 | BASE-25 | nu12 | 0.3371 | 0.3371 | +0.0 | CAM-RP-2019-036 Rev A (May 10 2021) p.27 |
| 26 | IM7/BT250E-6 | BASE-26 | E1 | 155.8 | 155.8 | +0.0 | CAM-RP-2015-038 Rev N/C (October 25 2017) p.19 |
| 26 | IM7/BT250E-6 | BASE-26 | E2 | 8.6 | 8.605 | +0.1 | CAM-RP-2015-038 Rev N/C (October 25 2017) p.19 |
| 26 | IM7/BT250E-6 | BASE-26 | G12 | 4.34 | 4.337 | -0.1 | CAM-RP-2015-038 Rev N/C (October 25 2017) p.19 |
| 26 | IM7/BT250E-6 | BASE-26 | S_5pct | 69.5 | 69.53 | +0.0 | CAM-RP-2015-038 Rev N/C (October 25 2017) p.19 |
| 26 | IM7/BT250E-6 | BASE-26 | Vf | 0.564 | 0.577 | +2.3 | CAM-RP-2015-038 Rev N/C (October 25 2017) p.20 |
| 26 | IM7/BT250E-6 | BASE-26 | Xc | 1474 | 1474 | +0.0 | CAM-RP-2015-038 Rev N/C (October 25 2017) p.19 |
| 26 | IM7/BT250E-6 | BASE-26 | Xt | 2453 | 2453 | +0.0 | CAM-RP-2015-038 Rev N/C (October 25 2017) p.19 |
| 26 | IM7/BT250E-6 | BASE-26 | Yc | 190 | 189.8 | -0.1 | CAM-RP-2015-038 Rev N/C (October 25 2017) p.19 |
| 26 | IM7/BT250E-6 | BASE-26 | Yt | 39.3 | 39.31 | +0.0 | CAM-RP-2015-038 Rev N/C (October 25 2017) p.19 |
| 26 | IM7/BT250E-6 | BASE-26 | nu12 | 0.309 | 0.309 | +0.0 | CAM-RP-2015-038 Rev N/C (October 25 2017) p.19 |

Shear strengths not compared (different or unknown definition):
- base 11 S (S_5pct) = 91.1 vs HEX-8552-IM7-134 S_unknown = 120 (HexPly 8552 EU data sheet (c) 2023 p.2)
- base 12 S (S_5pct) = 91.6 vs HEX-8552-AS4-134 S_unknown = 114 (HexPly 8552 EU data sheet (c) 2023 p.2)

Values of a data sheet (typical, lot averages) or of another data set of the same system are expected to differ from the base values by several percent; the base rows are kept as they are.

## User decisions of 2026-12-10 (hard)

- **6. shear strength:** no merged S; values by definition (long file: S_5pct 19, S_pm45_max 12, S_vnotch_max 1, S_unknown 3; wide file: S_5pct_MPa 22, S_pm45_max_MPa 12, S_vnotch_max_MPa 1, S_unknown_MPa 11).
- **drop** TCMA-2511-M46J E2: absent from both files
- **drop** TCMA-2511-M46J Yt: absent from both files
- **drop** TCMA-2511-M46J Yc: absent from both files
- **drop** TCMA-2511-M46J G12: absent from both files
- **flag** MH17-AS4-938 E1: 2 values (picks norm, meas) with quality_flag suspect_normalisation, usable_for_training false: yes
- **rename** NCAMP-AS4-LMPAEK E2 -> E2c: 1 value(s) in the long file only, usable_for_training false, wide E2_GPa empty: yes

**Values by quality_flag and usable_for_training (long file):**

| quality_flag | usable | not usable | total |
|---|---|---|---|
| primary_report | 322 | 83 | 405 |
| suspect_normalisation | 0 | 2 | 2 |
| typical_datasheet | 0 | 86 | 86 |
| **all** | 322 | 171 | 493 |

MIL-HDBK-17 data classes (long file): screening 82, interim 31, b30 16, mean 13, b18 4; Screening values are kept and marked usable_for_training false.
- wide file: data-sheet rows are usable_for_training false with value_label 'typical'; for the other new rows, train_excluded lists exactly the values that are not usable in the long file.

## User decisions 10-15 of 2026-12-10 (hard)

- **10. test_method** (long file, shear strengths):

| property | pm45 | vnotch | unknown |
|---|---|---|---|
| S_5pct | 14 | 4 | 1 |
| S_pm45_max | 12 | 0 | 0 |
| S_vnotch_max | 0 | 1 | 0 |
| S_unknown | 1 | 0 | 2 |

  Wide file, rows with a shear value: S_5pct_MPa pm45: 15, S_5pct_MPa vnotch: 3, S_5pct_MPa unknown: 4, S_pm45_max_MPa pm45: 12, S_vnotch_max_MPa vnotch: 1, S_unknown_MPa pm45: 1, S_unknown_MPa unknown: 10. S_5pct rows a model may train on: 15 (BASE-11, BASE-12, BASE-14, BASE-18, BASE-19, BASE-20, BASE-21, BASE-23, BASE-24, BASE-25, BASE-26, NCAMP-IMS65-EP2190, NCAMP-AS4-LMPAEK, NCAMP-AS7-LMPAEK, NCAMP-T700GC-TC1225-SLIT), all pm45.
- **11, 13, 14 (as revised by 16). sources out of the source list:** 3 documents, read by no value (NCP-RP-2008-006, CAM-RP-2008-007, AS4/MTM45-1 'MH' cure cycle test data sheets); no page of them is cited in base_s_definition.csv, cure_process.csv or the wide-file columns built from them. No base row lost its CPT to a removed source. Base rows with a CPT: 16 of 25.
- **12. cure_process** (Toray 2510 = OOA): wide file unknown 29, autoclave 16, OOA 3; long file autoclave 248, unknown 217, OOA 28 values. OOA rows: BASE-17, TCMA-2510-T700G, NCAMP-T700GC-TC1225-SLIT.

## User decision 16 of 2026-12-10: source rule for NCAMP documents (hard)

- **sources:** 40 listed; distribution basis statement_A 21, general_public_sentence 12, public_datasheet_no_statement 7; NCAMP documents 32, each with the page of its sentence; SHA-256 of all 40 files match.
- **restored (sentence 'intended for general distribution to the public'):** 7 (NCP-RP-2010-008 Rev D, NCP-RP-2008-004 Rev B, NCP-RP-2009-008 N/C, NCP-RP-2010-074 N/C, NCP-RP-2010-037, NCP-RP-2010-068, NMS 451/6 Rev A); values read from them: 7. **Removed / rejected:** NCP-RP-2008-006 Rev B (removed); CAM-RP-2008-007 Rev C (rejected); AS4/MTM45-1 'MH' cure cycle test data sheets (rejected).

| base row | CPT used (source) | MPDR normalization CPT | agree |
|---|---|---|---|
| 7 | 0.0053 in (MIL-HDBK-17-2F) | - | - |
| 11 | 0.0072 in (NCP-RP-2009-028 Rev B) | 0.0072 in (CAM-RP-2009-015 Rev B) | yes |
| 12 | 0.0074 in (NCP-RP-2010-008 Rev D) | 0.0074 in (CAM-RP-2010-002 Rev A) | yes |
| 13 | 0.0055 in (NCP-RP-2008-004 Rev B) | - | - |
| 14 | 0.0055 in (NCP-RP-2013-001 Rev A) | 0.0055 in (CAM-RP-2013-002 Rev A) | yes |
| 17 | 0.0055 in (NMS 451/6 Rev A) | - | - |
| 18 | 0.0055 in (NCP-RP-2009-008 N/C) | 0.0055 in (CAM-RP-2009-010 Rev B) | yes |
| 19 | 0.0126 in (NCP-RP-2010-074 N/C) | 0.0126 in (CAM-RP-2010-041 Rev A) | yes |
| 20 | 0.0072 in (NCP-RP-2014-006 Rev N/C) | 0.0072 in (CAM-RP-2014-017 Rev N/C) | yes |
| 21 | 0.0057 in (NCP-RP-2010-037) | 0.0057 in (CAM-RP-2010-048 Rev N/C) | yes |
| 22 | 0.0055 in (NCP-RP-2010-068) | 0.0055 in (CAM-RP-2010-079 Rev C) | yes |
| 23 | 0.007 in (NCP-RP-2023-002 Rev B) | 0.007 in (CAM-RP-2023-002 Rev B) | yes |
| 24 | 0.0048 in (NCP-RP-2025-010 Rev -) | 0.0048 in (CAM-RP-2025-021 Rev -) | yes |
| 25 | 0.0054 in (NCP-RP-2019-011 Rev A) | 0.0054 in (CAM-RP-2019-036 Rev A) | yes |
| 26 | 0.0058 in (NCP-RP-2015-019 N/C) | 0.0058 in (CAM-RP-2015-038 Rev N/C) | yes |
| 27 | 0.0092 in (NCP-RP-2015-021 N/C) | - | - |

- **base rows** with CPT 16, density 13, measured Vf 12 of 25. **New MPDR materials:** 4 (NCAMP-IMS65-EP2190, NCAMP-AS4-LMPAEK, NCAMP-AS7-LMPAEK, NCAMP-T700GC-TC1225-SLIT), data_type ncamp_mean, primary_report, usable for training.

## User decisions 17-22 of 2026-12-10 (hard)

- **17. AS4/LMPAEK E2c:** 1 value(s) of property E2c, long file only (use long_only), usable_for_training false; wide E2_GPa and Yt_MPa empty, the note gives the reason: yes.
- **18. IMS65/EP2190 matrix family:** unknown; the reason is in config/materials.csv (matrix_family_source) and in the wide note: yes.
- **19. status:** active 46, discontinued 2; discontinued: BASE-21, BASE-22, each with its evidence in status_basis and still usable_for_training: yes.
- **20. base row 17 source:** identical to v4 ('NCAMP NCP-RP-2008-006 Rev B, lamina summary table p.36, RTD mean as-measured'): yes.
- **21. Toray 3900 S test method:** unknown in both files: yes.
- **22.** The Agent, RAG, RF and demo still read the v1 files; nothing under python/ is written (tests/run_checks.py results, deliverables/data_v2/run_checks).

## Summary

- hard failures: 0
- check 4 warnings: 1
- check 5 warnings: 4
