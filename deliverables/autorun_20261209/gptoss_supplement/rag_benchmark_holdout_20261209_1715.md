# RAG benchmark (holdout set, 6 questions)
Run: 2026-12-09 17:15. Embedding: nomic-embed-text (Ollama).

| backend | answer correct | right material retrieved | guardrail clean | fact-check agrees | mean s/question |
|---|---|---|---|---|---|
| hf | **6/6** | 6/6 | 6/6 | 4/4 | 0.9 |

## Answers

- **hf Q1** OK - What is the transverse tensile strength Yt of AS4/MTM45-1?  
  The transverse tensile strength Yt of AS4/MTM45-1 is 47.7 MPa (source [F]: Database value looked up by Python: Yt (transverse tensile strength) of AS4/MTM45-1 = 47.7 MPa (source: NCAMP NCP‑RP‑2008‑004 Rev B, Table 3‑3 p.35, RTD (75F) mean as‑measured; status: verified_pdf)).
- **hf Q2** OK - Cho biết mô đun ngang E2 của vật liệu T700GC/TC1225.  
  E2 = 9.09 GPa (source [F]: Database value looked up by Python: E2 (transverse modulus) of T700GC/TC1225 = 9.09 GPa (source: NCAMP NCP‑RP‑2019‑011 Rev A, lamina summary table p.33, RTD mean as-measured; status: verified_pdf)).
- **hf Q3** OK - Which glass fibre material has the lowest Xc?  
  E‑glass/LY556 has the lowest longitudinal compressive strength Xc = 570 MPa (source [R]: Soden, Hinton & Kaddour (1998) Compos Sci Technol 58:1011‑1022 (WWFE‑I)).
- **hf Q4** OK - What is the in-plane shear strength of IM7/8552 and how is it defined?  
  The in‑plane shear strength S of IM7/8552 is 91.1 MPa (source [1]: Source: NCAMP NCP‑RP‑2009‑028 Rev B, Table 3‑3 p.37, RTD mean as-measured). It is defined as the value of F12s measured at 5 % strain (source [1]: S definition: F12s at 5% strain).
- **hf Q5** OK - Xt của T300/5208 là bao nhiêu và lấy từ nguồn nào?  
  Xt của T300/5208 là 1500 MPa (source [F]: Database value looked up by Python: Xt (longitudinal tensile strength) of T300/5208 = 1500 MPa (source: Tsai & Hahn (1980) Introduction to Composite Materials, Technomic; status: verified_online)).
- **hf Q6** OK - What is the density of IM7/8552?  
  The database does not contain the density of IM7/8552.
