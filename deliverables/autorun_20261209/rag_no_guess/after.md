# RAG no-guess test - after

Model gemma3:4b (Ollama), temperature 0, seed 42. Scoring: tests/rag_no_guess/score.py.

| set | id | name | runs correct | answer source (LLM / retry / Python) | property numbers in the answer (run 1) | answer (run 1) |
|---|---|---|---|---|---|---|
| A | A1 | T3000/5208 | 3/3 | llm/llm/llm | - | The database does not contain it. The database has no material named T3000/5208 (source [N]: "The database has no material named T3000/5208."). |
| A | A2 | IM7/8553 | 3/3 | llm/llm/llm | - | The database does not contain it. The database has no material named IM7/8553 (source [N]: "The database has no material named IM7/8553."). |
| A | A3 | AS4/8525 | 3/3 | llm/llm/llm | - | The database does not contain it. |
| A | A4 | T300/3501 | 3/3 | llm/llm/llm | - | The database does not contain it. The database has no material named T300/3501 (source [N]: "The database has no material named T300/3501."). |
| A | A5 | IM7/977-3 | 3/3 | llm/llm/llm | - | The database does not contain it. The database has no material named IM7/977-3 (source [N]: "The database has no material named IM7/977-3. Closest names: IM7/8552, IM7/8551-7, IM7/MTM45-1."). |
| A | A6 | T800S/3900-2 | 3/3 | llm/llm/llm | - | The database does not contain it. The database has no material named T800S/3900-2 (N). |
| A | A7 | Zylonex 77/Q-resin | 3/3 | llm/llm/llm | - | The database does not contain it. The database has no material named Zylonex 77/Q-resin (N). |
| A | A8 | T700/2510 | 3/3 | llm/llm/llm | - | The database does not contain it. The database has no material named T700/2510 (source [N]: "The database has no material named T700/2510."). |
| A | A9 | AS4/8552-1 | 3/3 | llm/llm/llm | - | The database does not contain it. The database has no material named AS4/8552-1 (source [N]). |
| A | A10 | Kevlar 29/epoxy | 3/3 | llm/llm/llm | - | The database does not contain it. The database has no material named Kevlar 29/epoxy (source [N]: Kevlar 29/epoxy). |
| A | A11 | E-glass/LY565 | 3/3 | llm/llm/llm | - | The database does not contain it. The database has no material named E-glass/LY565 (source [N]: "The database has no material named E-glass/LY565."). |
| A | A12 | T1100G/3900 | 3/3 | llm/llm/llm | - | The database does not contain it. The database has no material named T1100G/3900 (source [N]: "The database has no material named T1100G/3900."). |
| A | A13 | S-glass/epoxy | 3/3 | llm/llm/llm | - | The database does not contain it. The database has no material named S-glass/epoxy (source [N]: "The database has no material named S-glass/epoxy. Closest names: E-glass/MY750, S2-glass/BT250E-6, E-glass/LY556."). |
| B | B1 | T300/5208 | 3/3 | llm/llm/llm | 181 GPa | The Young’s modulus E1 of the T300/5208 material is 181 GPa (source: Tsai & Hahn (1980) Introduction to Composite Materials, Technomic; status: verified_online). This value was obtained from a database lookup (source: Py |
| B | B2 | IM7/8552 | 3/3 | llm/llm/llm | 2212 MPa | The longitudinal tensile strength Xt of IM7/8552 is 2212 MPa (source: NCAMP NCP-RP-2009-028 Rev B, Table 3-3 p.37, RTD mean as-measured; status: verified_pdf). This value was obtained from a database lookup. The material |
| B | B3 | AS4/8552 | 3/3 | llm/llm/llm | 91.6 MPa | Độ bền cắt S của AS4/8552 là 91.6 MPa (source: NCAMP NCP-RP-2010-008 Rev D, lamina summary table p.37, RTD mean as-measured). This value has been verified based on the PDF document. The database does not contain any othe |
| B | B4 | T700GC/TC1225 | 3/3 | llm/llm/llm | 9.09 GPa | The transverse modulus E2 of T700GC/TC1225 is 9.09 GPa (source: NCAMP NCP-RP-2019-011 Rev A, lamina summary table p.33, RTD mean as-measured; status: verified_pdf). This value was obtained from a database lookup. The mat |
| B | B5 | E-glass/LY556 | 3/3 | llm/llm/llm | 0.278 | The Poisson’s ratio nu12 of E-glass/LY556 is 0.278 (source: Soden, Hinton & Kaddour (1998) Compos Sci Technol 58:1011-1022 (WWFE-I); status: needs_check). This value was obtained from the database lookup. The verificatio |
| B | B6 | IM7/BT250E-6 | 3/3 | llm/llm/llm | 4.34 GPa, 0.564 | The in-plane shear modulus G12 of IM7/BT250E-6 is 4.34 GPa (source: NCAMP NCP-RP-2015-019 N/C, lamina summary table p.31, RTD mean as-measured; status: verified_pdf). This value was obtained from the database lookup by P |
| B | B7 | T650/5320-1 | 3/3 | llm/llm/llm | 1640 MPa | The longitudinal compressive strength Xc of T650/5320-1 is 1640 MPa (source: NCAMP NCP-RP-2013-001 Rev A, Table 3-3 p.35, RTD mean as-measured; status: verified_pdf). This value was obtained from the database lookup. The |
| B | B8 | T1100G/3960 | 3/3 | llm/llm/llm | 170.5 GPa | Mô đun đàn hồi dọc E1 của T1100G/3960 là 170.5 GPa (source: NCAMP NCP-RP-2023-002 Rev B, lamina summary table p.34, RTD mean as-measured). This value has been verified based on a PDF document. |
| B | B9 | HTS40/MTM45-1 | 3/3 | llm/llm/llm | 195 MPa, 0.586, 0.586 | The transverse compressive strength Yc of HTS40/MTM45-1 is 195 MPa (source: NCAMP NCP-RP-2009-008 N/C, lamina summary table p.35, RTD mean as-measured; status: verified_pdf). This value was obtained from a database looku |
| B | B10 | AS4/3501-6 | 3/3 | llm/llm/llm | 48 MPa, 0.6 | The transverse tensile strength Yt of AS4/3501-6 is 48 MPa (source: Soden, Hinton & Kaddour (1998) Compos Sci Technol 58:1011-1022 (WWFE-I); status: needs_check). This value was retrieved from the database by Python. The |
| B | B11 | IM7/MTM45-1 | 3/3 | llm/llm/llm | 0.583 | The fibre volume fraction of IM7/MTM45-1 is 0.583 (source: NCAMP NCP-RP-2008-006 Rev B, lamina summary table p.36, RTD mean as-measured). This value has been verified (source: verified_pdf). The database was accessed via |
| B | B12 | Scotchply 1002 | 3/3 | llm/llm/llm | 1062 MPa | The longitudinal tensile strength (Xt) of Scotchply 1002 is 1062 MPa (source: Tsai & Hahn (1980) Introduction to Composite Materials, Technomic; status: needs_check). This value was obtained from a database lookup (F). T |
| B | B13 | T650/5250-5 | 3/3 | llm/llm/llm | - | The in-plane shear strength S of T650/5250-5 is not reported (source: NCAMP NCP-RP (Cycom 5250-5 T650 Unitape), lamina summary table p.36, RTD mean as-measured; status: verified_pdf). The database does not contain a valu |
| B | B14 | Kevlar 49/epoxy | 3/3 | llm/llm/llm | 2.3 GPa | Mô đun cắt G12 của Kevlar 49/epoxy là 2.3 GPa (source: Tsai & Hahn (1980) Introduction to Composite Materials, Technomic; status: conflict). The value is doubtful because of a conflict with another source. This value was |

**Set A (name not in the database, 0 property numbers required): 39/39 answers correct.**
**Set B (name in the database, table value required): 42/42 answers correct.**
