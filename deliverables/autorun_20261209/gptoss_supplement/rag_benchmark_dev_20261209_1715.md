# RAG benchmark (dev set, 12 questions)
Run: 2026-12-09 17:15. Embedding: nomic-embed-text (Ollama).

| backend | answer correct | right material retrieved | guardrail clean | fact-check agrees | mean s/question |
|---|---|---|---|---|---|
| hf | **12/12** | 12/12 | 12/12 | 9/9 | 0.9 |

## Answers

- **hf R1** OK - What is the longitudinal tensile strength Xt of IM7/8552?  
  The longitudinal tensile strength Xt of IM7/8552 is 2212 MPa (source [F]: Database value looked up by Python: Xt (longitudinal tensile strength) of IM7/8552 = 2212 MPa (source: NCAMP NCP‑RP‑2009‑028 Rev B, Table 3‑3 p.37, RTD mean as‑measured; status: verified_pdf)).
- **hf R2** OK - Độ bền cắt S của AS4/8552 là bao nhiêu?  
  Độ bền cắt S của AS4/8552 là 91.6 MPa (source [1]: Source: NCAMP NCP‑RP‑2010‑008 Rev D, lamina summary table p.37, RTD mean as-measured).
- **hf R3** OK - What is E1 of T1100G/3960 and which report is it from?  
  E1 of T1100G/3960 is 170.5 GPa (source [1]: NCAMP NCP‑RP‑2023‑002 Rev B, lamina summary table p.34, RTD mean as-measured).
- **hf R4** OK - Give the transverse compressive strength Yc of T650/5320-1.  
  Yc = 274 MPa (source [F]: Database value looked up by Python: Yc (transverse compressive strength) of T650/5320-1 = 274 MPa (source: NCAMP NCP‑RP‑2013‑001 Rev A, Table 3‑3 p.35, RTD mean as‑measured; status: verified_pdf)).
- **hf R5** OK - What is the Poisson's ratio nu12 of T40-800/5215? Is the value reliable?  
  The Poisson’s ratio ν12 for T40‑800/5215 is 0.164 (dimensionless) (source [1]: Source: NCAMP NCP‑RP (Cycom 5215 T40‑800 Unitape), lamina summary table p.36, RTD mean as‑measured). However, the note in the same row states that ν12 = 0.164 is anomalously low (ν12c = 0.366 in the same table) and should be considered doubtful (source [1]: nu12t = 0.164 is anomalously low … consider excluding nu12 for this row).
- **hf R6** OK - Which NCAMP material has the highest Xt?  
  Ranking computed by Python from the whole database (NCAMP materials only, 15 materials with data), property Xt (longitudinal tensile strength), highest first: 1. T1100G/3960: 3645 MPa (source: NCAMP NCP-RP-2023-002 Rev B, lamina summary table p.34, RTD mean as-measured; status: verified_pdf); 2. T1100GC/TC380: 3277 MPa (source: NCAMP NCP-RP-2025-010 Rev -, lamina summary table p.38, RTD mean as-measured; status: verified_pdf); 3. IM7G/EP2202: 2967 MPa (source: NCAMP NCP-RP-2014-006 N/C, lamina summary table p.35, RTD mean as-measured; status: verified_pdf).
- **hf R7** OK - Vật liệu sợi thủy tinh nào có mô đun dọc E1 lớn nhất?  
  Vật liệu E‑glass/LY556 có mô đun dọc E1 lớn nhất, bằng 53.48 GPa (giá trị chưa được xác thực) (source [1]: Material E-glass/LY556: … E1 (longitudinal modulus) = 53.48 GPa).
- **hf R8** OK - What is the tensile strength of titanium Ti-6Al-4V?  
  The database does not contain a material named Ti‑6Al‑4V, so its tensile strength is not available. (source [N]: The database has no material named Ti-6Al-4V. Closest names: AS4/3501-6, HTS40/MTM45-1, T1100G/3960.)
- **hf R9** OK - What is the in-plane shear strength S of T650/5250-5?  
  The in‑plane shear strength S of T650/5250‑5 is not reported in the database (source [1]: “S (in‑plane shear strength): not reported. … Source: NCAMP NCP‑RP (Cycom 5250‑5 T650 Unitape), lamina summary table p.36, RTD mean as‑measured; Verification status: verified_pdf”).
- **hf R10** OK - What is the fibre volume fraction of AS4/MTM45-1?  
  The fibre volume fraction of AS4/MTM45-1 is 0.58 (unitless) (source [F]: Database value looked up by Python: Vf (fibre volume fraction) of AS4/MTM45-1 = 0.58 (source: NCAMP NCP‑RP‑2008‑004 Rev B, Table 3‑3 p.35, RTD (75F) mean as‑measured; status: verified_pdf)).
- **hf R11** OK - What is Yc of Kevlar 49/epoxy?  
  Yc (transverse compressive strength) of Kevlar 49/epoxy is 53 MPa (source [F]: Database value looked up by Python: Yc (transverse compressive strength) of Kevlar 49/epoxy = 53 MPa (source: Tsai & Hahn (1980) Introduction to Composite Materials, Technomic; status: conflict)). This value is not yet verified.
- **hf R12** OK - Mô đun cắt G12 của IM7/BT250E-6 là bao nhiêu?  
  Mô đun cắt G12 của IM7/BT250E-6 là 4.34 GPa (source [F]: Database value looked up by Python: G12 (in-plane shear modulus) of IM7/BT250E-6 = 4.34 GPa (source: NCAMP NCP-RP-2015-019 N/C, lamina summary table p.31, RTD mean as-measured; status: verified_pdf)).
