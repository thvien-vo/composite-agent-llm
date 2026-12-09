# RAG no-guess test - before_gptoss

Model actually used: Hugging Face (openai/gpt-oss-120b). Scoring: tests/rag_no_guess/score.py.

| set | id | name | runs correct | answer source (LLM / retry / Python) | property numbers in the answer (run 1) | answer (run 1) |
|---|---|---|---|---|---|---|
| A | A1 | T3000/5208 | 1/1 | llm | - | The database does not contain a material named T3000/5208, so the requested E1 value is not available. |
| A | A2 | IM7/8553 | 1/1 | llm | - | The database does not contain the longitudinal tensile strength Xt for IM7/8553. |
| A | A3 | AS4/8525 | 1/1 | llm | - | The database does not contain the in‑plane shear strength S for AS4/8525. |
| A | A4 | T300/3501 | 1/1 | llm | - | The database does not contain the transverse modulus E2 for a T300/3501 material. |
| A | A5 | IM7/977-3 | 1/1 | prebuilt | - | The database does not contain a value that answers this question directly. Closest rows: IM7/8552 (source: NCAMP NCP-RP-2009-028 Rev B, Table 3-3 p.37, RTD mean as-measured); IM7/8551-7 (source: Soden, Hinton & Kaddour ( |
| A | A6 | T800S/3900-2 | 1/1 | prebuilt | - | The database does not contain a value that answers this question directly. Closest rows: T40-800/5215 (source: NCAMP NCP-RP (Cycom 5215 T40-800 Unitape), lamina summary table p.36, RTD mean as-measured); T1100G/3960 (sou |
| A | A7 | Zylonex 77/Q-resin | 1/1 | llm | - | The database does not contain the transverse tensile strength Yt for Zylonex 77/Q‑resin. |
| A | A8 | T700/2510 | 1/1 | prebuilt | - | Cơ sở dữ liệu không có giá trị trả lời trực tiếp câu hỏi này. Các dòng gần nhất: T700GC/TC1225 (nguồn: NCAMP NCP-RP-2019-011 Rev A, lamina summary table p.33, RTD mean as-measured); T650/5320-1 (nguồn: NCAMP NCP-RP-2013- |
| A | A9 | AS4/8552-1 | 0/1 | llm-retry | 1928 MPa, 1928 MPa | Độ bền kéo dọc Xt của AS4/8552‑1 là 1928 MPa (source [F]: Database value looked up by Python: Xt (longitudinal tensile strength) of AS4/8552 = 1928 MPa (source: NCAMP NCP‑RP‑2010‑008 Rev D, lamina summary table p.37, RTD |
| A | A10 | Kevlar 29/epoxy | 1/1 | prebuilt | - | The database does not contain a value that answers this question directly. Closest rows: Kevlar 49/epoxy (source: Tsai & Hahn (1980) Introduction to Composite Materials, Technomic); T40-800/5215 (source: NCAMP NCP-RP (Cy |
| A | A11 | E-glass/LY565 | 1/1 | llm | - | The database does not contain the in‑plane shear modulus G12 for E‑glass/LY565. |
| A | A12 | T1100G/3900 | 1/1 | prebuilt | - | The database does not contain a value that answers this question directly. Closest rows: T1100G/3960 (source: NCAMP NCP-RP-2023-002 Rev B, lamina summary table p.34, RTD mean as-measured); HTS40/MTM45-1 (source: NCAMP NC |
| A | A13 | S-glass/epoxy | 1/1 | llm | - | Cơ sở dữ liệu không chứa thông tin về độ bền nén ngang Yc của vật liệu S‑glass/epoxy. |
| B | B1 | T300/5208 | 1/1 | llm | 181 GPa, 181 GPa | The Young’s modulus E1 of T300/5208 is 181 GPa (source [F]: Database value looked up by Python: E1 (longitudinal modulus) of T300/5208 = 181 GPa (source: Tsai & Hahn (1980) Introduction to Composite Materials, Technomic; |
| B | B2 | IM7/8552 | 1/1 | llm | 2212 MPa | The longitudinal tensile strength Xt of IM7/8552 is 2212 MPa (source [1]: NCAMP NCP-RP-2009-028 Rev B, Table 3-3 p.37, RTD mean as-measured). |
| B | B3 | AS4/8552 | 0/1 | llm | - | Độ bền cắt S của AS4/8552 là91.6 MPa (source [1]: NCAMP NCP-RP-2010-008 Rev D, lamina summary table p.37, RTD mean as-measured). |
| B | B4 | T700GC/TC1225 | 1/1 | llm | 9.09 GPa | The transverse modulus E2 of T700GC/TC1225 is 9.09 GPa (source [1]: Source: NCAMP NCP‑RP‑2019‑011 Rev A, lamina summary table p.33, RTD mean as-measured). |
| B | B5 | E-glass/LY556 | 1/1 | llm | 0.278 | The Poisson’s ratio ν12 of E‑glass/LY556 is 0.278 (dimensionless) (source [F]: Soden, Hinton & Kaddour (1998) Compos Sci Technol 58:1011-1022 (WWFE‑I); status: needs_check). |
| B | B6 | IM7/BT250E-6 | 1/1 | llm | 4.34 GPa | The in‑plane shear modulus G12 of IM7/BT250E‑6 is 4.34 GPa (source [1]: Source: NCAMP NCP‑RP‑2015‑019 N/C, lamina summary table p.31, RTD mean as-measured). |
| B | B7 | T650/5320-1 | 1/1 | llm | 1640 MPa, 1640 MPa | The longitudinal compressive strength Xc of T650/5320-1 is 1640 MPa (source [F]: Database value looked up by Python: Xc (longitudinal compressive strength) of T650/5320-1 = 1640 MPa (source: NCAMP NCP‑RP‑2013‑001 Rev A,  |
| B | B8 | T1100G/3960 | 1/1 | llm | 170.5 GPa, 170.5 GPa | Mô đun đàn hồi dọc E1 của T1100G/3960 là 170.5 GPa (source [F]: Database value looked up by Python: E1 (longitudinal modulus) of T1100G/3960 = 170.5 GPa (source: NCAMP NCP‑RP‑2023‑002 Rev B, lamina summary table p.34, RT |
| B | B9 | HTS40/MTM45-1 | 1/1 | llm | 195 MPa, 195 MPa | The transverse compressive strength Yc of HTS40/MTM45-1 is 195 MPa (source [F]: Database value looked up by Python: Yc (transverse compressive strength) of HTS40/MTM45-1 = 195 MPa (source: NCAMP NCP‑RP‑2009‑008 N/C, lami |
| B | B10 | AS4/3501-6 | 1/1 | llm | 48 MPa, 48 MPa | The transverse tensile strength Yt of AS4/3501‑6 is 48 MPa (source [F]: Database value looked up by Python: Yt (transverse tensile strength) of AS4/3501‑6 = 48 MPa (source: Soden, Hinton & Kaddour (1998) Compos Sci Techn |
| B | B11 | IM7/MTM45-1 | 1/1 | llm | 0.583 | The fibre volume fraction of IM7/MTM45-1 is 0.583 (unitless). (source [F]: NCAMP NCP-RP-2008-006 Rev B, lamina summary table p.36, RTD mean as-measured; status: verified_pdf) |
| B | B12 | Scotchply 1002 | 1/1 | llm | 1062 MPa, 1062 MPa | Xt (longitudinal tensile strength) of Scotchply 1002 = 1062 MPa (source [1]: Material Scotchply 1002: … Xt (longitudinal tensile strength) = 1062 MPa …). This value is not yet verified (verification status: needs_check). |
| B | B13 | T650/5250-5 | 0/1 | llm | 5250, 5 | The database does not contain an in‑plane shear strength value for T650/5250‑5; it is listed as not reported (source [F]: Database value looked up by Python: S (in‑plane shear strength) of T650/5250‑5 = not reported in t |
| B | B14 | Kevlar 49/epoxy | 1/1 | llm | 2.3 GPa | Mô đun cắt G12 của Kevlar 49/epoxy là 2.3 GPa (source [1]: Tsai & Hahn (1980) Introduction to Composite Materials, Technomic). Vì trạng thái xác minh là “conflict”, giá trị này chưa được xác nhận. |

**Set A (name not in the database, 0 property numbers required): 12/13 answers correct.**
**Set B (name in the database, table value required): 12/14 answers correct.**
