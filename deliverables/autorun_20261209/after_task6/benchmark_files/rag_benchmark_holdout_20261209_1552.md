# RAG benchmark (holdout set, 6 questions)
Run: 2026-12-09 15:52. Embedding: nomic-embed-text (Ollama).

| backend | answer correct | right material retrieved | guardrail clean | fact-check agrees | mean s/question |
|---|---|---|---|---|---|
| ollama | **6/6** | 6/6 | 6/6 | 4/4 | 3.2 |

## Answers

- **ollama Q1** OK - What is the transverse tensile strength Yt of AS4/MTM45-1?  
  The transverse tensile strength Yt of AS4/MTM45-1 is 47.7 MPa (source: NCAMP NCP-RP-2008-004 Rev B, Table 3-3 p.35, RTD (75F) mean as-measured; verification status: verified_pdf). This value was obtained from a database lookup. The material AS4/MTM45-1 consists of AS4 fibre (carbon) in Cytec MTM45-1 matrix (epoxy) with a fibre volume fraction of 0.58.
- **ollama Q2** OK - Cho biết mô đun ngang E2 của vật liệu T700GC/TC1225.  
  The transverse modulus E2 of material T700GC/TC1225 is 9.09 GPa (source: NCAMP NCP-RP-2019-011 Rev A, lamina summary table p.33, RTD mean as-measured; status: verified_pdf). This value was obtained from a database lookup. The material is T700GC 12K T1E fibre in Toray Cetex TC1225 (LM PAEK) matrix.
- **ollama Q3** OK - Which glass fibre material has the lowest Xc?  
  The E-glass/LY556 material has a longitudinal compressive strength (Xc) of 570 MPa (source: Soden, Hinton & Kaddour (1998) Compos Sci Technol 58:1011-1022 (WWFE-I); status: needs_check). Scotchply 1002 has a value of 610 MPa (source: Tsai & Hahn (1980) Introduction to Composite Materials, Technomic; status: needs_check), and E-glass/MY750 has a value of 800 MPa (source: Soden, Hinton & Kaddour (1998) Compos Sci Technol 58:1011-1022 (WWFE-I); status: needs_check). The database does not contain data for S2-glass/BT250E-6.
- **ollama Q4** OK - What is the in-plane shear strength of IM7/8552 and how is it defined?  
  The in-plane shear strength of IM7/8552 is 91.1 MPa (source: NCAMP NCP-RP-2009-028 Rev B, Table 3-3 p.37, RTD mean as-measured). This value is defined as F12s at 5% strain (source: NCAMP NCP-RP-2009-028 Rev B, Table 3-3 p.37, RTD mean as-measured). The database value was looked up by Python (status: verified_pdf).
- **ollama Q5** OK - Xt của T300/5208 là bao nhiêu và lấy từ nguồn nào?  
  The longitudinal tensile strength (Xt) of T300/5208 is 1500 MPa (source: Tsai & Hahn (1980) Introduction to Composite Materials, Technomic; status: verified_online).
- **ollama Q6** OK - What is the density of IM7/8552?  
  The database does not contain the density of IM7/8552. [1]
