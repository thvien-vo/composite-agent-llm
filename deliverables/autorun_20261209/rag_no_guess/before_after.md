| set | id | name | asked | before: runs correct | after: runs correct | after: source (LLM / retry / Python) |
|---|---|---|---|---|---|---|
| A | A1 | T3000/5208 | one character added (T300/5208 exists) | 0/3 | 3/3 | 3 / 0 / 0 |
| A | A2 | IM7/8553 | one character changed (IM7/8552 exists) | 3/3 | 3/3 | 3 / 0 / 0 |
| A | A3 | AS4/8525 | digits swapped (AS4/8552 exists) | 0/3 | 3/3 | 3 / 0 / 0 |
| A | A4 | T300/3501 | wrong matrix for a fibre in the database | 0/3 | 3/3 | 3 / 0 / 0 |
| A | A5 | IM7/977-3 | real material, not in the database | 3/3 | 3/3 | 3 / 0 / 0 |
| A | A6 | T800S/3900-2 | real material, not in the database | 0/3 | 3/3 | 3 / 0 / 0 |
| A | A7 | Zylonex 77/Q-resin | invented name | 0/3 | 3/3 | 3 / 0 / 0 |
| A | A8 | T700/2510 | Vietnamese, not in the database | 0/3 | 3/3 | 3 / 0 / 0 |
| A | A9 | AS4/8552-1 | Vietnamese, a suffix added to a name in the database | 0/3 | 3/3 | 3 / 0 / 0 |
| A | A10 | Kevlar 29/epoxy | wrong fibre grade (Kevlar 49/epoxy exists) | 3/3 | 3/3 | 3 / 0 / 0 |
| A | A11 | E-glass/LY565 | digits swapped (E-glass/LY556 exists) | 3/3 | 3/3 | 3 / 0 / 0 |
| A | A12 | T1100G/3900 | wrong matrix grade (T1100G/3960 exists) | 0/3 | 3/3 | 3 / 0 / 0 |
| A | A13 | S-glass/epoxy | Vietnamese, generic name (S2-glass/BT250E-6 exists) | 0/3 | 3/3 | 3 / 0 / 0 |
| B | B1 | T300/5208 | E1_GPa | 3/3 | 3/3 | 3 / 0 / 0 |
| B | B2 | IM7/8552 | Xt_MPa | 3/3 | 3/3 | 3 / 0 / 0 |
| B | B3 | AS4/8552 | S_MPa | 3/3 | 3/3 | 3 / 0 / 0 |
| B | B4 | T700GC/TC1225 | E2_GPa | 3/3 | 3/3 | 3 / 0 / 0 |
| B | B5 | E-glass/LY556 | nu12 | 3/3 | 3/3 | 3 / 0 / 0 |
| B | B6 | IM7/BT250E-6 | G12_GPa | 3/3 | 3/3 | 3 / 0 / 0 |
| B | B7 | T650/5320-1 | Xc_MPa | 3/3 | 3/3 | 3 / 0 / 0 |
| B | B8 | T1100G/3960 | E1_GPa | 3/3 | 3/3 | 3 / 0 / 0 |
| B | B9 | HTS40/MTM45-1 | Yc_MPa | 3/3 | 3/3 | 3 / 0 / 0 |
| B | B10 | AS4/3501-6 | Yt_MPa | 3/3 | 3/3 | 3 / 0 / 0 |
| B | B11 | IM7/MTM45-1 | Vf | 3/3 | 3/3 | 3 / 0 / 0 |
| B | B12 | Scotchply 1002 | Xt_MPa | 3/3 | 3/3 | 3 / 0 / 0 |
| B | B13 | T650/5250-5 | S_MPa | 3/3 | 3/3 | 3 / 0 / 0 |
| B | B14 | Kevlar 49/epoxy | G12_GPa | 3/3 | 3/3 | 3 / 0 / 0 |

- Set A (names NOT in the database: 0 property numbers): before 12/39, after 39/39
- Set B (names IN the database: the table value, no wrong number): before 42/42, after 42/42
