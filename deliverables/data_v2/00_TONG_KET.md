# TỔNG KẾT — mở rộng dữ liệu lamina (data v2)

Nhánh `data-v2` (tách từ `main` 2710454). Chưa push. Agent, RAG, Random Forest và demo **vẫn dùng dữ liệu 25 dòng
cũ**. Chỉ chuyển sang dữ liệu mới khi bạn duyệt (mục 9).

## 0. Tóm tắt

- **Bước 1 (25 dòng cũ):** 16/25 dòng có CPT (đều là CPT danh nghĩa của nguồn), 4/25 dòng có density. Không suy ra
  giá trị nào bằng công thức. Giá trị số của 25 dòng cũ giữ nguyên 100 % (kiểm bằng máy, cả 23 cột).
- **Bước 2:** thêm **19 vật liệu UD mới** (id 101–119). 13 dòng lấy từ MIL-HDBK-17-2F (`primary_report`), 6 dòng từ
  datasheet Toray/Hexcel (`typical_datasheet`). Không đạt mục tiêu 60–100 dòng: tôi chọn ít mà sạch, đúng như prompt.
- **Truy vết:** 297 giá trị trong `data/materials_v2_long.csv`, mỗi giá trị có nguồn, trang, bảng và SHA-256. 205 giá
  trị hai bộ trích xuất (docling, pdfplumber) đọc khớp nhau. 92 giá trị không khớp hoặc chỉ một bộ đọc được; cả 92
  đã chốt bằng ảnh trang. Ngoài ra kiểm ảnh mẫu ngẫu nhiên 10 % (29 giá trị) trong số đã khớp: khớp 29/29.
- **Sáu phép kiểm tra:** 0 lỗi cứng, 5 cảnh báo mềm (mục 4).
- **RF:** tái lập đúng `loocv_results.json` (9/9 tính chất). Thêm dữ liệu mới làm MAE giảm ở 8/9 tính chất, nhưng R² chấm
  trên 25 dòng cũ chỉ đổi ít. Riêng S kém đi rõ. Grouped CV theo họ nhựa: R² âm ở 9/9 tính chất với 25 dòng cũ và 8/9 với v2. Giới hạn chính là ba đầu
  vào thô (nhóm sợi, họ nhựa, Vf), không phải số dòng (mục 6).
- **run_checks (không --llm):** 14/14 bước giống hệt baseline 2026-12-09 (mục 7).

## 1. Bước 1 — density và CPT cho 25 dòng cũ

| đại lượng | có giá trị | trong đó: đo (mean) | danh nghĩa / typical | suy ra | không tìm thấy |
|---|---|---|---|---|---|
| CPT | 16 dòng | 0 | 16 (nominal) | 0 | 9 dòng (1–6, 8–10) |
| density | 4 dòng | 1 (dòng 23) | 3 (dòng 7 typical; 11, 12 nominal) | 0 | 21 dòng |

- **CPT:**
  - 14 dòng NCAMP lấy "normalizing tply" in trên bảng tóm tắt lamina của SAR (dòng 11–14, 18–27).
  - Dòng 17 lấy từ NMS 451/6 trang 5 ("cured ply thickness (CPT) value of 0.0055 inch").
  - Dòng 7 (AS4/3501-6) lấy CPT chuẩn hoá của MIL-HDBK-17-2F trang 184.
  - SAR không in CPT đo, nên cột `CPT_basis` ghi rõ là `nominal`.
- **Density:**
  - Dòng 23 (T1100G/3960): 1.573 g/cm³, ASTM D792, datasheet Toray 3960 trang 3. Đây là trung bình lô, cùng sản
    phẩm nhưng khác bộ dữ liệu NCAMP.
  - Dòng 11 (IM7/8552) 1.57 và dòng 12 (AS4/8552) 1.58: "Nominal Laminate Density" của datasheet Hexcel 8552 trang 2.
  - Dòng 7: 1.56 g/cm³, giá trị đơn in trong header của MIL-HDBK trang 184.
  - Mọi giá trị lấy từ bộ dữ liệu khác đều ghi "same system, different data set" trong `density_basis` / `CPT_basis`.
- **Vì sao không tìm thấy:**
  - 10 dòng văn liệu (Tsai & Hahn, WWFE) không có nguồn gốc truy cập được: WWFE là bài báo trả phí.
  - SAR NCAMP không có density.
  - Không suy ra ρc = Vf·ρf + (1−Vf)·ρm vì phần lớn hệ nhựa không có ρm từ nguồn truy cập được. Tôi không điền ρm
    từ trí nhớ.

## 2. Bước 2 — vật liệu mới

| nguồn | quality_flag | số vật liệu |
|---|---|---|
| MIL-HDBK-17-2F (Distribution Statement A) | primary_report | 13 |
| Toray CMA datasheet (2510, 2511 ×2, 3900, 4000) | typical_datasheet | 5 |
| Hexcel datasheet (F655/IM7) | typical_datasheet | 1 |
| **tổng** | | **19** |

| id | material_id | vật liệu | họ nhựa | Vf | số tính chất (/9) | thiếu | nguồn (trang) | quality_flag |
|---|---|---|---|---|---|---|---|---|
| 101 | TCMA-2510-T700G | Toray 2510 / T700G UD 150 gsm (P707AG-15) | epoxy | 0.544 | 9 | - | 2510 Prepreg System_Rev.6.5.2025 (2) | typical_datasheet |
| 102 | TCMA-2511-T800S | Toray 2511 / T800SC-24K UD 200 gsm (P211AS-200) | epoxy | 0.549 | 8 | nu12 | 2511 Prepreg System_Rev.7.15.2023 (3) | typical_datasheet |
| 103 | TCMA-2511-M46J | Toray 2511 / M46JB-12K UD 200 gsm (P6111-200) | epoxy | 0.510 | 8 | nu12 | 2511 Prepreg System_Rev.7.15.2023 (4) | typical_datasheet |
| 104 | TCMA-3900-T800S | Toray 3900 / T800S-24K UD 191 gsm (P2362W-19L) | epoxy |  | 8 | nu12 | 3900 Prepreg System_Rev.7.30.2020 (2) | typical_datasheet |
| 105 | TCMA-4000-T1100G | Toray 4000 / T1100G-12K UD Gr 145 (P17C1AG-145) | bismaleimide | 0.550 | 7 | nu12, Yc | 4000 Prepreg System_Rev.8.30.2026 (2) | typical_datasheet |
| 106 | HEX-F655-IM7 | HexPly F655 / IM7 12K carbon tape | bismaleimide |  | 7 | nu12, Yc | HexPly F655 US data sheet (4) | typical_datasheet |
| 107 | MH17-HITEX33-E7K8 | 4.2.2 HITEX 33 6k/E7K8 UD tape | epoxy | 0.600 | 7 | G12, Yc | MIL-HDBK-17-2F (80, 82, 83, 85) | primary_report |
| 108 | MH17-AS4-E7K8 | 4.2.3 AS4 12k/E7K8 UD tape | epoxy | 0.600 | 7 | G12, Yc | MIL-HDBK-17-2F (89, 91, 92, 94) | primary_report |
| 109 | MH17-CELION-E7K8 | 4.2.4 Celion 12k/E7K8 UD tape | epoxy | 0.600 | 7 | G12, Yc | MIL-HDBK-17-2F (98, 100, 101, 103) | primary_report |
| 110 | MH17-AS4-938 | 4.2.5 AS4 12k/938 UD tape | epoxy | 0.600 | 7 | G12, nu12 | MIL-HDBK-17-2F (107, 108, 109, 110, 111) | primary_report |
| 111 | MH17-CELION-938 | 4.2.7 Celion 12k/938 UD tape | epoxy | 0.600 | 7 | G12, Yc | MIL-HDBK-17-2F (127, 129, 130, 132) | primary_report |
| 112 | MH17-AS4-3502 | 4.2.8 AS4 12k/3502 UD tape | epoxy | 0.600 | 8 | nu12 | MIL-HDBK-17-2F (137, 139, 140, 142, 143) | primary_report |
| 113 | MH17-T300-976 | 4.2.17 T300 15k/976 UD tape | epoxy | 0.600 | 9 | - | MIL-HDBK-17-2F (226, 228, 229, 231, 232) | primary_report |
| 114 | MH17-AS4-997 | 4.2.28 AS4 12k/997 UD tape | epoxy | 0.600 | 6 | G12, nu12, S | MIL-HDBK-17-2F (289, 290, 291, 292) | primary_report |
| 115 | MH17-T650-976 | 4.2.29 T650-35 12k/976 UD tape | epoxy | 0.600 | 7 | nu12, Xc | MIL-HDBK-17-2F (301, 302, 303, 304) | primary_report |
| 116 | MH17-AS4-5250-3 | 4.4.4 AS4/5250-3 UD tape | bismaleimide | 0.600 | 8 | Yc | MIL-HDBK-17-2F (353, 356, 357, 360) | primary_report |
| 117 | MH17-IM6-APC2 | 4.9.1 IM6/APC-2 UD tape | PAEK | 0.600 | 8 | Yc | MIL-HDBK-17-2F (376, 379, 380, 383) | primary_report |
| 118 | MH17-S2-SP381-284 | 6.2.1 S2-449 43.5k/SP381 UD tape (284 g/m2) | epoxy | 0.500 | 7 | nu12, Yc | MIL-HDBK-17-2F (397, 399, 400, 402) | primary_report |
| 119 | MH17-S2-SP381-111 | 6.2.2 S2-449 17k/SP381 UD tape (111 g/m2) | epoxy | 0.500 | 7 | nu12, Yc | MIL-HDBK-17-2F (411, 413, 414, 416) | primary_report |

- **Tiêu chí nhận:**
  - UD tape/prepreg.
  - Có ≥ 6/9 tính chất lamina ở nhiệt độ phòng, khô; bắt buộc có E1 và E2.
  - Bảng không có lỗi rõ ràng.
  - Danh sách vật liệu bị loại và lý do nằm trong PROGRESS_LOG.md, Bước 0c.
- **Dùng để đối chiếu, không thêm làm dòng mới:**
  - Toray 3960 Gr192 và Hexcel 8552 (AS4, IM7) trùng hệ với dòng cũ 23, 12 và 11.
  - Hai bộ AS4/3501-6 của MIL-HDBK (bleed, no-bleed) trùng hệ với dòng 7.
- **Quy ước của file rộng:**
  - **MIL-HDBK:** E1, Xt, Xc là giá trị chuẩn hoá (theo `norm_basis`). Vf và CPT là giá trị chuẩn hoá ("NORMALIZED
    BY … to 60 % (0.0055 in. CPT)"). Giá trị đo (measured) nằm trong file dài với `use = long_only`.
  - **Datasheet:** lấy cột RTA (72 °F, khô) như in. Cách chuẩn hoá của từng datasheet ghi ở cột `note`.

## 3. Bảng nguồn

Các nguồn có ít nhất một giá trị trong file dài:

| nguồn | ID / bản | distribution statement | Dist. A | số giá trị | SHA-256 |
|---|---|---|---|---|---|
| Cytec Cycom 5215 T40-800 Unitape Qualification Statistical Analysis Report | NCP-RP-2010-037 | This report is intended for general distribution to the public, either freely or at a price that does not exceed the ... | không | 1 | `8bbba4215d978a70b073a152a8e3e0f6c172972bb7a870c316cce82d6aed33d0` |
| Cytec Cycom 5250-5 T650 Unitape Qualification Statistical Analysis Report | NCP-RP-2010-068 | This report is intended for general distribution to the public, either freely or at a price that does not exceed the ... | không | 1 | `6cbdb570652f84acd278cc2cf05d051ec080e18f4d606550c98117491b02e4e0` |
| Cytec Cycom 5320-1 T650 Unitape Qualification Statistical Analysis Report | NCP-RP-2013-001 Rev A | Distribution Statement A. Approved for public release; distribution is unlimited. | có | 1 | `1f90f7f2520da6c4fd8e192b95b0f0f1baca86e42ef02a480038ed5e26896686` |
| Cytec MTM45-1/AS4-145gsm-32%RW Qualification Statistical Analysis Report | NCP-RP-2008-004 Rev B (October 20 2023) | This report is intended for general distribution to the public, either freely or at a price that does not exceed the ... | không | 1 | `bc7514281d16c1f9cf2c55f79af478590436de0e8432d72d4e283ce5a3b9431a` |
| Cytec MTM45-1/HTS40 145gsm Unidirectional Qualification Statistical Analysis Report | NCP-RP-2009-008 N/C (March 25 2016) | This report is intended for general distribution to the public, either freely or at a price that does not exceed the ... | không | 1 | `af63413d5acb0991a9247d3988068e0cab11ac8be9c13ef7ff7f36fd5485d865` |
| HexPly 8552 Product Data Sheet (EU) | HexPly 8552 EU data sheet (c) 2023 | Public web data sheet, no distribution statement | không | 18 | `be8db3daa2ebc662842c09385a754995a4c2fcf5560d5c08c51120187fd51b14` |
| HexPly F655 Product Data Sheet (US) | HexPly F655 US data sheet (c) 2020 | Public web data sheet, no distribution statement | không | 7 | `a259a25b30ec23a96304cfb0b08dbb8542395d9817426f3774c0ffb936f5ab41` |
| Hexcel 8552 AS4 Unidirectional Prepreg Qualification Statistical Analysis Report | NCP-RP-2010-008 Rev D (October 26 2011) | This report is intended for general distribution to the public, either freely or at a price that does not exceed the ... | không | 1 | `f92977f3427210121cf6e667fe1c6cfd021931f42d4cab6c0516fab510150123` |
| Hexcel 8552 IM7 Unidirectional Prepreg Qualification Statistical Analysis Report | NCP-RP-2009-028 Rev B (April 16 2019) | Distribution Statement A. Approved for public release; distribution is unlimited. | có | 1 | `6313ba07cc0205aa0677f0a1f6233952f847fc4f0b093acc98f2d2a1bcd9628d` |
| MIL-HDBK-17-2F, Composite Materials Handbook, Volume 2. Polymer Matrix Composites Materials Properties | MIL-HDBK-17-2F (17 June 2002) | DISTRIBUTION STATEMENT A. Approved for public release; distribution is unlimited. | có | 192 | `2030c588ffe0f66bab1b0a9a75ad71546531cee372b4e2c9fc1a384a5dc83779` |
| NCAMP Material Specification NMS 451/6 - Solvay MTM45-1/IM7 Unitape | NMS 451/6 Rev A (April 22 2024) | The specification is intended for general distribution to the public, either freely or at a price that does not excee... | không | 1 | `c38bf2c0e21549e7d56c75e7ac0d85425df53a853f7a5f11995cda080526dce6` |
| Newport NCT4708 MR60H 300gsm 38%RC Unidirectional Material Qualification Statistical Analysis Report | NCP-RP-2010-074 N/C (November 22 2011) | This report is intended for general distribution to the public, either freely or at a price that does not exceed the ... | không | 1 | `cd46c254c7dcf8769870770755dc163f38f860e6cbe1c7d6c9b3a0246ff98735` |
| Solvay Cytec Cycom EP 2202 IM7G Unidirectional Qualification Statistical Analysis Report | NCP-RP-2014-006 Rev N/C (August 23 2017) | Distribution Statement A. Approved for public release; distribution is unlimited. | có | 1 | `4f42474a2cb8a191f79ec649ecc0559cf93c269de86740bd6f5e032c7c533454` |
| TenCate BT250E-6 IM7 GP Unitape Qualification Statistical Analysis Report | NCP-RP-2015-019 N/C (October 20 2017) | Distribution Statement A. Approved for public release; distribution is unlimited. | có | 1 | `d0b9b3db52540d28da64d51ae3a8542612d70995896063c4a54771bca65cddbf` |
| TenCate BT250E-6 S2 Unitape Qualification Statistical Analysis Report | NCP-RP-2015-021 N/C (October 20 2017) | Distribution Statement A. Approved for public release; distribution is unlimited. | có | 1 | `b170aef0eb0882913b6bfba05f1237863be6825671e86120095fc64cebc5df6c` |
| Toray (TenCate) Cetex TC1225 T700GC Unitape Qualification Statistical Analysis Report | NCP-RP-2019-011 Rev A (May 14 2021) | Distribution Statement A. Approved for public release; distribution is unlimited. | có | 1 | `3b1426d5a383715dbc68028c82e3e6848a560513893e301c66ade0f7c9712e1f` |
| Toray 3960/T1100GC 71E Gr 192 RC Unidirectional Qualification Statistical Analysis Report | NCP-RP-2023-002 Rev B (January 5 2026) | Distribution Statement A. Approved for public release; distribution is unlimited. (Rev A 2/12/2025: 'Distribution sta... | có | 1 | `0b4908dfc41916ddac4e1d5f1d25f53cefbf9ab5d9022d4881d55fd421025f3d` |
| Toray Composite Materials America - 2510 Prepreg System data sheet | 2510 Prepreg System_Rev.6.5.2025 | Public web data sheet, no distribution statement; footer: 'The data listed herein are lot averages, for reference pur... | không | 12 | `b97b967f41ade78673d476de2ccabfb5e3c4b73ed2f22a1602a854ee390bd6bb` |
| Toray Composite Materials America - 2511 Prepreg System data sheet | 2511 Prepreg System_Rev.7.15.2023 | Public web data sheet, no distribution statement; footer: 'The data listed herein are lot averages, for reference pur... | không | 22 | `cce21221ee914198b4a4b73d32e69a888bb87a303e6e7b2f5ae60afc882433a7` |
| Toray Composite Materials America - 3900 Prepreg System data sheet | 3900 Prepreg System_Rev.7.30.2020 | Public web data sheet, no distribution statement; footer: 'The data listed herein are lot averages, for reference pur... | không | 10 | `b6c1a6aadd57fda50cc7beb936bd486feb06f937d5193f9baea03279998bd94b` |
| Toray Composite Materials America - 3960 Prepreg System data sheet | 3960 Prepreg System_Rev. 6.29.2026 | Public web data sheet, no distribution statement; footer: 'The data listed herein are lot averages, for reference pur... | không | 11 | `c94be18e6f8afde7eaf37b4bd716049d24a1067d92d44cf98ad5efe51dabbbf5` |
| Toray Composite Materials America - 4000 Prepreg System data sheet | 4000 Prepreg System_Rev.8.30.2026 | Public web data sheet, no distribution statement; footer: 'The data listed herein are lot averages, for reference pur... | không | 10 | `8c42a61842ef38c3af86abe8c9046e8e7d5696aca25e5b3edea8147dd78b8e07` |
| Toray TC380 T1100GC 24K Unidirectional Qualification Statistical Analysis Report | NCP-RP-2025-010 Rev - (October 3 2025) | Distribution Statement A. Approved for public release; distribution is unlimited. | có | 1 | `7d334c5861aaa17ee858ff47fa026e80e69334067f6b095d8b73d75d00cabc82` |

**Nguồn đã tải nhưng không lấy giá trị nào:**
- MPDR NCAMP M91/IM8-GS (hexcel.com), SHA-256 `d398231f1efa775017588620844181add02b3217ede52e26c0677cf03e8b6ddc`: bản quét cần OCR, không chạy được vì thiếu RAM.
- SAR 2008-006 (IM7/MTM45-1): không có câu phân phối nào.

Mọi PDF nằm trong `deliverables/data_v2/sources/` và không commit.

## 4. Sáu phép kiểm tra

Chi tiết trong `checks_report.md` và `checks_warnings.csv`. Chạy lại bằng `tools/data_v2/checks.py`.

| # | phép kiểm | kết quả |
|---|---|---|
| 1 | mọi giá trị có nguồn, trang, bảng, SHA-256 (pandera) | đạt, 297/297 |
| 2 | hai bộ trích khớp, hoặc đã chốt bằng ảnh (pandera) | đạt: 205 khớp, 92 chốt bằng ảnh; mẫu 10 % khớp 29/29 |
| 3 | đơn vị: cố định theo tính chất; tính lại mọi giá trị SI từ giá trị thô bằng pint | đạt |
| 4 | khoảng vật lý mềm (phán đoán kỹ thuật, không phải nguồn) | 1 cảnh báo: dòng cũ 21 nu12 = 0.164 (đã bị loại khỏi RF trong ml.py) |
| 5 | nu21 = nu12·E2/E1; nhất quán density/CPT/Vf | nu21: 0 lỗi trên 33 dòng có nu12. Density/CPT/Vf: 4 cờ (bên dưới) |
| 6 | so với 25 dòng cũ | báo khác biệt, không sửa dòng cũ (mục 5) |

**Cờ của phép kiểm 5b** (±3 %; với FAW tính bằng g/m² và CPT bằng mm, FAW/CPT/1000 = Vf·ρf):
- **Toray 2510, 2511/T800S, 2511/M46J:** ρm suy ra từ (ρc − FAW/CPT)/(1−Vf) thấp hơn ρ nhựa của datasheet 4.6–8.2 %.
  CPT của ba sản phẩm này có cột phương pháp là "-", nên có thể là giá trị typical không đo trên cùng tấm với ρc và
  Vf. Datasheet không ghi độ rỗng. Giá trị giữ nguyên như in.
- **MH17-AS4-997:** ρf suy ra từ bộ danh nghĩa (FAW 145, 0.0056 in, 60 %) = 1.699, ngay dưới dải 1.70–1.95 mà tôi
  đặt. Số in đã kiểm trên trang 289.
- **Đạt:** Toray 4000 (−1.1 %), 8 bộ MIL-HDBK còn lại. Hai dòng S2-glass suy ra ρf = 2.485–2.497, hợp lý cho S2.

## 5. Khác biệt so với dòng cũ

Bảng đầy đủ ở `checks_report.md`, mục Check 6. Dòng cũ không bị sửa.
- **Dòng 23, T1100G/3960 (NCAMP so với datasheet Toray):**
  - E1, E2, Xt, Yc, Yt lệch trong khoảng ±6 %; G12 +6 %, Xc +6.5 %.
  - S +15.6 %: NCAMP lấy S từ IPS (D3518), datasheet dùng V-notch (D5379), tức khác phương pháp.
  - Vf −4 %.
- **Dòng 11, IM7/8552 (NCAMP 190 g/m² so với datasheet Hexcel 134 g/m²):**
  - Xt +23 %, E2 +34 %, S +32 % (khác sản phẩm diện trọng và khác phương pháp).
  - E1, Xc, Yt, Vf lệch trong khoảng ±2.5 %.
- **Dòng 12, AS4/8552:** Xt +14.5 %, Yt +27 %, S +24.5 %, E1 +7 %.
- **Dòng 7, AS4/3501-6 (WWFE so với MIL-HDBK):**
  - E2 −7 % (bleed) và −25 % (no-bleed); Yt +12 / +15 %.
  - Xt, Xc lệch trong khoảng ±9 %.
  - Giá trị WWFE chưa đối chiếu được với bản gốc (bài báo trả phí).

## 6. Random Forest — LOOCV trước và sau

Cấu hình import trực tiếp từ `python/ml.py`:
- 300 cây, max_depth 4, random_state 0
- đầu vào: fiber_class, matrix_family, Vf
- nu12 của dòng 21 vẫn bị loại

Hai dòng mới không có Vf (Toray 3900, F655) bị bỏ khỏi RF. Mô hình thử nằm ở `deliverables/data_v2/models/` (không
commit); `python/model/` không bị ghi. Chạy lại bằng `tools/data_v2/rf_experiment.py`.

| tính chất | A: trước (25) n | R² | MAE | B: sau (v2) n | R² | MAE | B chấm trên 25 dòng cũ R² | MAE |
|---|---|---|---|---|---|---|---|---|
| E1_GPa | 25 | 0.44 | 21.33 | 42 | 0.506 | 18.56 | 0.427 | 21.24 |
| E2_GPa | 25 | -0.023 | 1.85 | 42 | 0.096 | 1.239 | -0.016 | 1.81 |
| G12_GPa | 25 | 0.302 | 0.6098 | 36 | 0.308 | 0.5861 | 0.373 | 0.5983 |
| nu12 | 24 | -0.406 | 0.0275 | 32 | -0.238 | 0.0221 | -0.265 | 0.0253 |
| Xt_MPa | 25 | 0.305 | 421.5 | 42 | 0.299 | 359.2 | 0.326 | 404.8 |
| Xc_MPa | 25 | -0.104 | 326.5 | 41 | 0.018 | 240.2 | 0.036 | 289.7 |
| Yt_MPa | 25 | 0.035 | 15.1 | 42 | 0.036 | 13.84 | 0.171 | 14.71 |
| Yc_MPa | 25 | 0.128 | 41.72 | 33 | 0.107 | 37.31 | 0.104 | 42.42 |
| S_MPa | 24 | -0.229 | 12.6 | 40 | -0.484 | 22.2 | -2.376 | 19.25 |

| tính chất | nhóm CV theo họ nhựa, 25 dòng cũ R² | nhóm CV, v2 R² | train dòng mới → test 25 dòng cũ R² | MAE |
|---|---|---|---|---|
| E1_GPa | -0.011 | -0.116 | 0.626 | 20.61 |
| E2_GPa | -0.051 | -0.124 | 0.254 | 1.735 |
| G12_GPa | -0.034 | 0.126 | 0.102 | 0.8141 |
| nu12 | -0.289 | -0.347 | 0.025 | 0.0213 |
| Xt_MPa | -0.135 | -0.384 | 0.184 | 465.9 |
| Xc_MPa | -0.036 | -0.076 | -0.107 | 327.4 |
| Yt_MPa | -3.154 | -0.761 | -0.117 | 16.39 |
| Yc_MPa | -0.52 | -0.479 | -0.177 | 46.76 |
| S_MPa | -0.455 | -0.36 | -4.624 | 26.21 |

- **Nhận xét (không hứa hẹn):**
  - **MAE:** giảm ở 8/9 tính chất khi chấm trên toàn bộ dòng v2. Tập chấm khác tập A, nên không so trực tiếp.
  - **R²:** chấm trên đúng 25 dòng cũ (so sánh công bằng), R² chỉ đổi ít: tăng nhẹ ở G12, nu12, Xt, Xc, Yt; giảm
    nhẹ ở E1 (0.44 → 0.43) và Yc (0.13 → 0.10).
  - **S kém đi rõ** (R² trên 25 dòng cũ −0.23 → −2.38). Lý do:
    - S trộn nhiều định nghĩa: 5 % strain (NCAMP, Toray) và ứng suất cực đại ±45 (MIL-HDBK, D3518-76).
    - Chỉ dùng các dòng định nghĩa ở 5 %, R² vẫn âm (−0.17 với 14 dòng cũ, −0.23 với 17 dòng).
  - **Grouped CV theo họ nhựa:** R² âm ở 9/9 tính chất (25 dòng cũ) và 8/9 (v2; G12 +0.13). Mô hình không ngoại suy được sang họ nhựa chưa thấy (BMI chỉ có
    3–4 dòng, PAEK 2).
  - **Train chỉ trên dòng mới, test trên 25 dòng cũ:** E1 đạt R² 0.63 (0.74 trên phần carbon/glass). Tính chất do
    nhựa chi phối thì không.
  - **Kết luận:** ba đầu vào thô là giới hạn. Mô hình không phân biệt T300 với T1100G hay epoxy giòn với epoxy dai.
    Thêm dòng không giải quyết được điều đó. Muốn tiến bộ cần đầu vào như mô-đun và độ bền sợi, hoặc dùng tra cứu
    theo tên vật liệu.

## 7. run_checks (không --llm)

Chạy 2026-12-10 02:17 bằng `venv\Scripts\python.exe tests\run_checks.py --out deliverables\data_v2\run_checks` (qua `run_guarded.py`; RAM khả dụng thấp nhất 1.12 GB). Gồm unit tests, pytest optimization, hai demo (Ollama gemma3:4b, MATLAB) và các kiểm tra guardrail/RAG/FSDT. So với `deliverables/autorun_20261209/final/summary.json` (bỏ cột thời gian): **14/14 bước giống hệt**. `test_ml` và `demo_reference` có `ALL_PASS=False` ở cả hai lần, vì hai script này không in dấu ALL_PASS (exit 0). `python/rag_index.json` và `python/model/` không bị ghi (ngày sửa vẫn là 10/2026). MATLAB đã đóng sau khi chạy.

| bước | trước (2026-12-09) | bây giờ | giống? |
|---|---|---|---|
| test_checks | exit=0, ALL_PASS=True, PASS_marker=False | exit=0, ALL_PASS=True, PASS_marker=False | có |
| test_explain_checks | exit=0, ALL_PASS=True, PASS_marker=False | exit=0, ALL_PASS=True, PASS_marker=False | có |
| test_design_checks | exit=0, ALL_PASS=True, PASS_marker=False | exit=0, ALL_PASS=True, PASS_marker=False | có |
| test_ml | exit=0, ALL_PASS=False, PASS_marker=False | exit=0, ALL_PASS=False, PASS_marker=False | có |
| demo_reference | exit=0, ALL_PASS=False, PASS_marker=True | exit=0, ALL_PASS=False, PASS_marker=True | có |
| pytest_optimization | exit=0, passed=154, ALL_PASS=False, PASS_marker=False | exit=0, passed=154, ALL_PASS=False, PASS_marker=False | có |
| demo_analysis | exit=0, ALL_PASS=False, PASS_marker=False, max_FI=0.3405, ABD11=7.637e+07, critical_ply=4, safety_factor=2.937, explanation_source=llm, guardrail=[guardrail] every number in the explanation matches the CLT data and is named as what it is (after one retry) | exit=0, ALL_PASS=False, PASS_marker=False, max_FI=0.3405, ABD11=7.637e+07, critical_ply=4, safety_factor=2.937, explanation_source=llm, guardrail=[guardrail] every number in the explanation matches the CLT data and is named as what it is (after one retry) | có |
| demo_design | exit=0, ALL_PASS=False, PASS_marker=False, sequence=[-45/45_2/-45/45/-45_2/45/90/0_2/90]s, plies=24, status=proven optimum, matlab=PASS, explanation_source=llm | exit=0, ALL_PASS=False, PASS_marker=False, sequence=[-45/45_2/-45/45/-45_2/45/90/0_2/90]s, plies=24, status=proven optimum, matlab=PASS, explanation_source=llm | có |
| guardrail_compare | exit=0, ALL_PASS=True, PASS_marker=False | exit=0, ALL_PASS=True, PASS_marker=False | có |
| guardrail_wiring | exit=0, ALL_PASS=True, PASS_marker=False | exit=0, ALL_PASS=True, PASS_marker=False | có |
| rag_guarantee | exit=0, ALL_PASS=True, PASS_marker=False | exit=0, ALL_PASS=True, PASS_marker=False | có |
| benchmarks_classic | exit=0, ALL_PASS=True, PASS_marker=False, scores=['60/60'] | exit=0, ALL_PASS=True, PASS_marker=False, scores=['60/60'] | có |
| fsdt_plate_mode | exit=0, ALL_PASS=True, PASS_marker=False, scores=['47/47'] | exit=0, ALL_PASS=True, PASS_marker=False, scores=['47/47'] | có |
| fsdt_validation | exit=0, ALL_PASS=True, PASS_marker=False, scores=['37/37'] | exit=0, ALL_PASS=True, PASS_marker=False, scores=['37/37'] | có |

## 8. Những việc chưa làm và lý do

- **Báo cáo NCAMP/AGATE mới:** wichita.edu chặn mọi truy cập tự động (Incapsula). Tôi không lách: không Wayback,
  không dùng trình duyệt để vượt. Chỉ có 15 SAR bạn đã tải sẵn, vốn là nguồn của các dòng cũ, nên không thêm được dòng
  NCAMP mới.
- **MPDR M91:** bản quét cần OCR (docling). Môi trường đã dừng tác vụ docling vì thiếu RAM, và theo hướng dẫn tôi
  không chạy lại.
- **Đối chiếu WWFE:** bài báo Elsevier trả phí, không có bản mở. Không dùng Sci-Hub.
- **Density suy ra cho dòng cũ:** thiếu ρm từ nguồn truy cập được (mục 1).
- **nu21 đo:** không nguồn nào in giá trị này. Phép kiểm reciprocity chỉ kiểm điều kiện vật lý.
- **Mục tiêu 60–100 dòng:** chưa đạt (19). Các datasheet còn lại thiếu E2/Yt ở RT hoặc có lỗi số (PROGRESS_LOG, Bước 0c).
- **RAM:** chỉ 2.0–2.6 GB khả dụng suốt phiên, nên ngưỡng 4 GB của prompt không bao giờ đạt. Tôi chạy từng tiến
  trình nặng một qua `tools/data_v2/run_guarded.py`, tự dừng khi RAM < 0.9–1.2 GB. MATLAB không mở ngoài lúc demo
  chạy.
- **Chưa chuyển** Agent, RAG, RF hay demo sang dữ liệu mới, và chưa push.

## 9. Các điểm cần bạn quyết định

1. **Có chuyển Agent sang `data/materials_v2.csv` không?** Tôi đề xuất:
   - **RF:** chưa chuyển. Số liệu RF không tốt hơn, và S kém đi vì trộn định nghĩa. Nếu muốn chuyển, nên lọc S theo
     một định nghĩa, hoặc loại S khỏi RF.
   - **Tra cứu theo tên vật liệu** (Agent/RAG trích dẫn nguồn): có lợi. 19 hệ mới, mỗi số có trang và bảng. Nên
     dùng sau khi bạn xem lại danh sách ở mục 2.
2. **Nhận dữ liệu datasheet** (`typical_datasheet`, trung bình lô, không có thống kê) chung với dữ liệu báo cáo, hay
   lọc theo `quality_flag`?
3. **Toray 2511/M46J:** bốn giá trị do nhựa chi phối (Yt, E2, Yc, G12) trùng hệt T800S trong cùng datasheet, có thể
   không đo riêng. Giữ hay bỏ bốn giá trị đó?
4. **MH17-AS4-938:** E1 chuẩn hoá in là 22.4 Msi (154 GPa), cao hơn nhiều so với giá trị đo 19.4 Msi. Giữ như in,
   hay dùng giá trị đo cho dòng này?
5. **Cờ "data submitted before June 1989"** có trên nhiều bảng MIL-HDBK. Nhiều bộ chỉ ở mức "Screening" (ghi trong
   `notes`). Giữ cả, hay chỉ giữ Interim/B18/B30/Mean?
6. **Sáu SAR chỉ ghi "general distribution to the public"** (`dist_statement_A = false`), không có nhãn A. Tôi vẫn
   dùng chúng cho CPT. Bạn có đồng ý không?
7. **Toray 2510 là hệ đóng rắn trong lò (oven cure, OOA).** Giữ chung với các hệ autoclave?
8. **Push nhánh `data-v2` và mở PR:** tôi chưa làm.

## 10. File và cách tạo lại

- `data/materials_v2_long.csv`: 297 giá trị, mỗi giá trị một dòng.
- `data/materials_v2.csv`: 44 dòng, gồm 25 dòng cũ giữ nguyên cộng 19 dòng mới.
- `deliverables/data_v2/`:
  - `changes.csv` (chỉ ghi thêm)
  - `visual_checks.csv` (kết quả xem ảnh trang)
  - `checks_report.md` và `checks_warnings.csv`
  - `rf_report.md` và `rf_results.json`
  - `PROGRESS_LOG.md` (mọi quyết định và lý do)
- **Tạo lại** (venv_data, Python 3.12):
  `config/make_specs.py` → `extract_tables.py` (docling + pdfplumber) → `build_long.py` (dừng và liệt kê các chỗ
  cần xem ảnh) → `render_checks.py` + `record_visual.py` → `build_long.py` → `build_wide.py` → `checks.py` →
  `rf_experiment.py`.
- **Commit trên data-v2** (không push), mỗi commit một thay đổi logic. Không commit PDF, .joblib, PROMPT.md hay báo
  cáo nghiên cứu.
