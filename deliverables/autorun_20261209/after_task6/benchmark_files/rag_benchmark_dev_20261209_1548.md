# RAG benchmark (dev set, 12 questions)
Run: 2026-12-09 15:48. Embedding: nomic-embed-text (Ollama).

| backend | answer correct | right material retrieved | guardrail clean | fact-check agrees | mean s/question |
|---|---|---|---|---|---|
| ollama | **12/12** | 12/12 | 12/12 | 9/9 | 2.2 |

## Answers

- **ollama R1** OK - What is the longitudinal tensile strength Xt of IM7/8552?  
  The longitudinal tensile strength Xt of IM7/8552 is 2212 MPa (source: NCAMP NCP-RP-2009-028 Rev B, Table 3-3 p.37, RTD mean as-measured; status: verified_pdf). This value was obtained from a database lookup. The material is IM7 fibre in Hexcel 8552 matrix.
- **ollama R2** OK - Độ bền cắt S của AS4/8552 là bao nhiêu?  
  Độ bền cắt S của AS4/8552 là 91.6 MPa (source: NCAMP NCP-RP-2010-008 Rev D, lamina summary table p.37, RTD mean as-measured; status: verified_pdf). This value was obtained from a database lookup. The material AS4/8552 has a fiber volume fraction of 0.565 and a shear strength of 91.6 MPa (source [1]).
- **ollama R3** OK - What is E1 of T1100G/3960 and which report is it from?  
  The longitudinal modulus E1 of T1100G/3960 is 170.5 GPa (source: NCAMP NCP-RP-2023-002 Rev B, lamina summary table p.34, RTD mean as-measured). This value was obtained from the NCAMP NCP-RP-2023-002 Rev B report (source: NCAMP NCP-RP-2023-002 Rev B, lamina summary table p.34, RTD mean as-measured). The verification status of this value is verified_pdf.
- **ollama R4** OK - Give the transverse compressive strength Yc of T650/5320-1.  
  The transverse compressive strength Yc of T650/5320-1 is 274 MPa (source: NCAMP NCP-RP-2013-001 Rev A, Table 3-3 p.35, RTD mean as-measured; status: verified_pdf). This value was obtained from the database lookup performed by Python. It is a verified value according to the PDF document.
- **ollama R5** OK - What is the Poisson's ratio nu12 of T40-800/5215? Is the value reliable?  
  The Poisson’s ratio nu12 for T40-800/5215 is 0.164 (source: NCAMP NCP-RP (Cycom 5215 T40-800 Unitape), lamina summary table p.36, RTD mean as-measured). The value is verified, but it is doubtful because nu12t = 0.164 is anomalously low compared to nu12c = 0.366 in the same table (source: NCAMP NCP-RP (Cycom 5215 T40-800 Unitape), lamina summary table p.36, RTD mean as-measured).
- **ollama R6** OK - Which NCAMP material has the highest Xt?  
  Ranking computed by Python from the whole database (NCAMP materials only, 15 materials with data), property Xt (longitudinal tensile strength), highest first: 1. T1100G/3960: 3645 MPa (source: NCAMP NCP-RP-2023-002 Rev B, lamina summary table p.34, RTD mean as-measured; status: verified_pdf); 2. T1100GC/TC380: 3277 MPa (source: NCAMP NCP-RP-2025-010 Rev -, lamina summary table p.38, RTD mean as-measured; status: verified_pdf); 3. IM7G/EP2202: 2967 MPa (source: NCAMP NCP-RP-2014-006 N/C, lamina summary table p.35, RTD mean as-measured; status: verified_pdf).
- **ollama R7** OK - Vật liệu sợi thủy tinh nào có mô đun dọc E1 lớn nhất?  
  The E-glass/LY556 material has a longitudinal modulus E1 of 53.48 GPa (source [1]: Soden, Hinton & Kaddour (1998) Compos Sci Technol 58:1011-1022 (WWFE-I)). The E-glass/MY750 material has a longitudinal modulus E1 of 45.6 GPa (source [2]: Soden, Hinton & Kaddour (1998) Compos Sci Technol 58:1011-1022 (WWFE-I)). The S2-glass/BT250E-6 material has a longitudinal modulus E1 of 44.7 GPa (source [3]: NCAMP NCP-RP-2015-021 N/C, lamina summary table p.31, RTD mean as-measured). Therefore, the E-glass/LY556 material has the highest longitudinal modulus E1.
- **ollama R8** OK - What is the tensile strength of titanium Ti-6Al-4V?  
  The database does not contain it. The database has no material named Ti-6Al-4V (source [N]: "The database has no material named Ti-6Al-4V.").
- **ollama R9** OK - What is the in-plane shear strength S of T650/5250-5?  
  The in-plane shear strength S of T650/5250-5 is not reported (source: NCAMP NCP-RP (Cycom 5250-5 T650 Unitape), lamina summary table p.36, RTD mean as-measured; status: verified_pdf). The database indicates that F12s(5%) was not reported (NA).
- **ollama R10** OK - What is the fibre volume fraction of AS4/MTM45-1?  
  The fibre volume fraction of AS4/MTM45-1 is 0.58 (source: NCAMP NCP-RP-2008-004 Rev B, Table 3-3 p.35, RTD (75F) mean as-measured; verification status: verified_pdf). This value was obtained from a database lookup. The material is AS4 fibre in Cytec MTM45-1 matrix.
- **ollama R11** OK - What is Yc of Kevlar 49/epoxy?  
  The transverse compressive strength (Yc) of Kevlar 49/epoxy is 53 MPa (source: Tsai & Hahn (1980) Introduction to Composite Materials, Technomic; status: conflict). Note that this value is doubtful due to a conflict with another source (UC3M OCW sheet).
- **ollama R12** OK - Mô đun cắt G12 của IM7/BT250E-6 là bao nhiêu?  
  Mô đun cắt G12 của IM7/BT250E-6 là 4.34 GPa (source: NCAMP NCP-RP-2015-019 N/C, lamina summary table p.31, RTD mean as-measured; status: verified_pdf).
