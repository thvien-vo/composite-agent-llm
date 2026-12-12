# Materials refused by the name lookup (data v2)

Data set: `data/materials_v2.csv` (48 laminae), `COMPOSITE_DATA=v2` (default). A material named in a request
(Analysis, Design, Plate) is refused when the database has no value for a property that the calculation needs
(E1, E2, G12, nu12, Xt, Xc, Yt, Yc, S) and the request does not give it ("nu12 = 0.3", "Yc = 200 MPa"). A
missing value is never filled by the Random Forest or by any other value.

After the fix of 2026-12-12: **19 of 48 materials are refused** (before: 20). T40-800/5215 is no longer refused:
its nu12 = 0.164 is flagged as anomalous, but the flag only keeps it out of the Random Forest training
(`ml.EXCLUDE`); the lookup uses the source value and the answer carries a warning.

| id | short name | full name in the database | missing properties | note |
|---|---|---|---|---|
| 22 | T650/5250-5 | T650/5250-5 | S | discontinued; S is empty in v1 and v2 |
| 102 | T800SC/2511 | Toray 2511 / T800SC-24K UD 200 gsm (P211AS-200) | nu12 | |
| 103 | M46JB/2511 | Toray 2511 / M46JB-12K UD 200 gsm (P6111-200) | E2, G12, nu12, Yt, Yc | |
| 104 | T800S/3900 | Toray 3900 / T800S-24K UD 191 gsm (P2362W-19L) | nu12 | |
| 105 | T1100G/4000 | Toray 4000 / T1100G-12K UD Gr 145 (P17C1AG-145) | nu12, Yc | |
| 106 | IM7/F655 | HexPly F655 / IM7 12K carbon tape | nu12, Yc | |
| 107 | HITEX 33/E7K8 | MIL-HDBK-17-2F 4.2.2 HITEX 33 6k/E7K8 UD tape | G12, Yc | |
| 108 | AS4/E7K8 | MIL-HDBK-17-2F 4.2.3 AS4 12k/E7K8 UD tape | G12, Yc | |
| 109 | Celion/E7K8 | MIL-HDBK-17-2F 4.2.4 Celion 12k/E7K8 UD tape | G12, Yc | |
| 110 | AS4/938 | MIL-HDBK-17-2F 4.2.5 AS4 12k/938 UD tape | G12, nu12 | |
| 111 | Celion/938 | MIL-HDBK-17-2F 4.2.7 Celion 12k/938 UD tape | G12, Yc | |
| 112 | AS4/3502 | MIL-HDBK-17-2F 4.2.8 AS4 12k/3502 UD tape | nu12 | |
| 114 | AS4/997 | MIL-HDBK-17-2F 4.2.28 AS4 12k/997 UD tape | G12, nu12, S | |
| 115 | T650-35/976 | MIL-HDBK-17-2F 4.2.29 T650-35 12k/976 UD tape | nu12, Xc | |
| 116 | AS4/5250-3 | MIL-HDBK-17-2F 4.4.4 AS4/5250-3 UD tape | Yc | |
| 117 | IM6/APC-2 | MIL-HDBK-17-2F 4.9.1 IM6/APC-2 UD tape | Yc | |
| 118 | S2-449 43.5k/SP381 | MIL-HDBK-17-2F 6.2.1 S2-449 43.5k/SP381 UD tape (284 g/m2) | nu12, Yc | |
| 119 | S2-449 17k/SP381 | MIL-HDBK-17-2F 6.2.2 S2-449 17k/SP381 UD tape (111 g/m2) | nu12, Yc | |
| 121 | AS4/LMPAEK | Victrex LMPAEK UDT AS4-143-34 (NCAMP) | E2, Yt | the source gives only E2c (transverse compression modulus), never used as E2 |

Count of missing properties over the 19 refused rows: nu12 11, Yc 11, G12 7, E2 2, S 2, Yt 2, Xc 1.

Not refused (29): the 25 rows of v1 except T650/5250-5 (24, T40-800/5215 included) and 5 new rows
(T700G/2510, T300/976, IMS65/EP2190, AS7/LMPAEK, T700GC-12K/TC1225).

With `COMPOSITE_DATA=v1` nothing changes: the 25 rows of v1 are never refused; S of T650/5250-5 and nu12 of
T40-800/5215 are filled by the Random Forest of the group, with a warning, exactly as on main before the switch.

## nu12 of T40-800/5215: which value

The lookup uses **0.164**, the value of the wide table `data/materials_v2.csv` (unchanged from v1). Reasons:

- it is the value of the source of the row: NCAMP NCP-RP-2010-037 (statistical analysis report), lamina summary
  table p.36, RTD mean as measured; every other property of the row comes from the same table;
- the MPDR value 0.16 (CAM-RP-2010-048 p.24, `materials_v2_long.csv`, record `BASE-21|nu12|...|p24`) is the
  same quantity printed with two decimals; the long file marks it `use = comparison:21`, i.e. a cross-check of the
  base row, not the value of the row. The two agree (0.164 rounds to 0.16), so the MPDR confirms the value rather
  than replacing it;
- the rule "take the value of the source as reported" keeps one rule for all 48 rows; choosing the rounded copy
  would change a number of the 25 v1 rows without a reason in the data.

The anomaly flag (source note: "nu12t = 0.164 is anomalously low (nu12c = 0.366 in same table) - consider excluding
nu12 for this row"; `train_excluded = nu12: excluded in python/ml.py`) is printed as a warning in the answer:
"warning: nu12 = 0.164 of T40-800/5215 is flagged as anomalous in the source notes; the source value is used as
reported (the flag only keeps it out of the Random Forest training)".
