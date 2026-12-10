# TỔNG KẾT — mở rộng dữ liệu lamina (data v2)

Nhánh `data-v2` (tách từ `main` 2710454). Đã push lên origin ngày 2026-12-10, chưa merge vào main. Agent, RAG, Random
Forest và demo **vẫn dùng dữ liệu 25 dòng cũ**. Chỉ chuyển sang dữ liệu mới khi bạn duyệt. Quyết định ngày 2026-12-10
cho các điểm mở đã áp dụng (mục 9).

## 0. Tóm tắt

- **Bước 1 (25 dòng cũ):** 16/25 dòng có CPT (đều là CPT danh nghĩa của nguồn), 4/25 dòng có density. Không suy ra
  giá trị nào bằng công thức. Giá trị số của 25 dòng cũ giữ nguyên 100 % (kiểm bằng máy): 22 cột như cũ; S_MPa
  chuyển nguyên vẹn sang cột S_* đúng định nghĩa.
- **Bước 2:** thêm **19 vật liệu UD mới** (id 101–119). 13 dòng lấy từ MIL-HDBK-17-2F (`primary_report`), 6 dòng từ
  datasheet Toray/Hexcel (`typical_datasheet`). Không đạt mục tiêu 60–100 dòng: tôi chọn ít mà sạch, đúng như prompt.
- **Truy vết:** 293 giá trị trong `data/materials_v2_long.csv` (297 trước, bỏ 4 giá trị M46J theo quyết định 3), mỗi
  giá trị có nguồn, trang, bảng và SHA-256. 201 giá trị hai bộ trích xuất (docling, pdfplumber) đọc khớp nhau.
  92 giá trị không khớp hoặc chỉ một bộ đọc được; cả 92 đã chốt bằng ảnh trang. Ngoài ra kiểm ảnh mẫu ngẫu nhiên 10 % (29 giá trị) trong số đã khớp: khớp 29/29.
- **Sáu phép kiểm tra + kiểm các quyết định:** 0 lỗi cứng, 5 cảnh báo mềm (giống trước) (mục 4).
- **Quyết định 2026-12-10 (mục 9) đã áp dụng:**
  - Datasheet: chỉ tra cứu.
  - M46J: bỏ 4 giá trị.
  - E1 của AS4/938: gắn cờ `suspect_normalisation`.
  - Dữ liệu Screening: giữ, nhưng `usable_for_training = false`.
  - S tách theo định nghĩa.
  - Tổng: 123/293 giá trị dùng được để huấn luyện.
- **RF (chỉ giá trị usable, mỗi định nghĩa S riêng):** tái lập đúng `loocv_results.json` (9/9).
  - Chấm trên đúng 25 dòng cũ, R² đổi rất ít so với mô hình đang dùng (−0.05 đến +0.05). Lý do: mỗi tính chất chỉ thêm
    1–7 dòng mới dùng được.
  - S: tách định nghĩa thì hết cảnh kém đi do trộn (S gộp R² −0.48). Nhưng từng định nghĩa vẫn có R² âm: S_5pct −0.17
    (14 dòng), S_unknown −0.13 (10 dòng). S_pm45_max chỉ có 4 dòng, không dựng mô hình.
  - Grouped CV theo họ nhựa vẫn âm. Giới hạn chính vẫn là ba đầu vào thô (mục 6).
- **run_checks (không --llm):** chạy lại sau các quyết định: 14/14 bước giống hệt baseline 2026-12-09 và lần chạy
  data-v2 đầu (mục 7).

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

| id | material_id | vật liệu | họ nhựa | Vf | số tính chất (/9) | thiếu | S (định nghĩa) | giá trị lamina dùng huấn luyện | nguồn (trang) | quality_flag |
|---|---|---|---|---|---|---|---|---|---|---|
| 101 | TCMA-2510-T700G | Toray 2510 / T700G UD 150 gsm (P707AG-15) | epoxy | 0.544 | 9 | - | S_vnotch_max | 0 (typical, chỉ tra cứu) | 2510 Prepreg System_Rev.6.5.2025 (2) | typical_datasheet |
| 102 | TCMA-2511-T800S | Toray 2511 / T800SC-24K UD 200 gsm (P211AS-200) | epoxy | 0.549 | 8 | nu12 | S_5pct | 0 (typical, chỉ tra cứu) | 2511 Prepreg System_Rev.7.15.2023 (3) | typical_datasheet |
| 103 | TCMA-2511-M46J | Toray 2511 / M46JB-12K UD 200 gsm (P6111-200) | epoxy | 0.510 | 4 | E2, G12, nu12, Yt, Yc | S_5pct | 0 (typical, chỉ tra cứu) | 2511 Prepreg System_Rev.7.15.2023 (4) | typical_datasheet |
| 104 | TCMA-3900-T800S | Toray 3900 / T800S-24K UD 191 gsm (P2362W-19L) | epoxy |  | 8 | nu12 | S_5pct | 0 (typical, chỉ tra cứu) | 3900 Prepreg System_Rev.7.30.2020 (2) | typical_datasheet |
| 105 | TCMA-4000-T1100G | Toray 4000 / T1100G-12K UD Gr 145 (P17C1AG-145) | bismaleimide | 0.550 | 7 | nu12, Yc | S_5pct | 0 (typical, chỉ tra cứu) | 4000 Prepreg System_Rev.8.30.2026 (2) | typical_datasheet |
| 106 | HEX-F655-IM7 | HexPly F655 / IM7 12K carbon tape | bismaleimide |  | 7 | nu12, Yc | S_unknown | 0 (typical, chỉ tra cứu) | HexPly F655 US data sheet (4) | typical_datasheet |
| 107 | MH17-HITEX33-E7K8 | 4.2.2 HITEX 33 6k/E7K8 UD tape | epoxy | 0.600 | 7 | G12, Yc | S_pm45_max | 0/7 | MIL-HDBK-17-2F (80, 82, 83, 85) | primary_report |
| 108 | MH17-AS4-E7K8 | 4.2.3 AS4 12k/E7K8 UD tape | epoxy | 0.600 | 7 | G12, Yc | S_pm45_max | 0/7 | MIL-HDBK-17-2F (89, 91, 92, 94) | primary_report |
| 109 | MH17-CELION-E7K8 | 4.2.4 Celion 12k/E7K8 UD tape | epoxy | 0.600 | 7 | G12, Yc | S_pm45_max | 0/7 | MIL-HDBK-17-2F (98, 100, 101, 103) | primary_report |
| 110 | MH17-AS4-938 | 4.2.5 AS4 12k/938 UD tape | epoxy | 0.600 | 7 | G12, nu12 | S_pm45_max | 4/7 (E2, Xt, Xc, Yt) | MIL-HDBK-17-2F (107, 108, 109, 110, 111) | primary_report |
| 111 | MH17-CELION-938 | 4.2.7 Celion 12k/938 UD tape | epoxy | 0.600 | 7 | G12, Yc | S_pm45_max | 7/7 (E1, E2, nu12, Xt, Xc, Yt, S_pm45_max) | MIL-HDBK-17-2F (127, 129, 130, 132) | primary_report |
| 112 | MH17-AS4-3502 | 4.2.8 AS4 12k/3502 UD tape | epoxy | 0.600 | 8 | nu12 | S_pm45_max | 8/8 (E1, E2, G12, Xt, Xc, Yt, Yc, S_pm45_max) | MIL-HDBK-17-2F (137, 139, 140, 142, 143) | primary_report |
| 113 | MH17-T300-976 | 4.2.17 T300 15k/976 UD tape | epoxy | 0.600 | 9 | - | S_pm45_max | 0/9 | MIL-HDBK-17-2F (226, 228, 229, 231, 232) | primary_report |
| 114 | MH17-AS4-997 | 4.2.28 AS4 12k/997 UD tape | epoxy | 0.600 | 6 | G12, nu12, S | - | 6/6 (E1, E2, Xt, Xc, Yt, Yc) | MIL-HDBK-17-2F (289, 290, 291, 292) | primary_report |
| 115 | MH17-T650-976 | 4.2.29 T650-35 12k/976 UD tape | epoxy | 0.600 | 7 | nu12, Xc | S_pm45_max | 6/7 (E1, G12, Xt, Yt, Yc, S_pm45_max) | MIL-HDBK-17-2F (301, 302, 303, 304) | primary_report |
| 116 | MH17-AS4-5250-3 | 4.4.4 AS4/5250-3 UD tape | bismaleimide | 0.600 | 8 | Yc | S_pm45_max | 0/8 | MIL-HDBK-17-2F (353, 356, 357, 360) | primary_report |
| 117 | MH17-IM6-APC2 | 4.9.1 IM6/APC-2 UD tape | PAEK | 0.600 | 8 | Yc | S_pm45_max | 0/8 | MIL-HDBK-17-2F (376, 379, 380, 383) | primary_report |
| 118 | MH17-S2-SP381-284 | 6.2.1 S2-449 43.5k/SP381 UD tape (284 g/m2) | epoxy | 0.500 | 7 | nu12, Yc | S_pm45_max | 2/7 (E1, Xt) | MIL-HDBK-17-2F (397, 399, 400, 402) | primary_report |
| 119 | MH17-S2-SP381-111 | 6.2.2 S2-449 17k/SP381 UD tape (111 g/m2) | epoxy | 0.500 | 7 | nu12, Yc | S_pm45_max | 3/7 (E1, Xt, S_pm45_max) | MIL-HDBK-17-2F (411, 413, 414, 416) | primary_report |

- **Tiêu chí nhận:**
  - UD tape/prepreg.
  - Có ≥ 6/9 tính chất lamina ở nhiệt độ phòng, khô; bắt buộc có E1 và E2.
  - Bảng không có lỗi rõ ràng.
  - Danh sách vật liệu bị loại và lý do nằm trong PROGRESS_LOG.md, Bước 0c.
  - Tiêu chí đếm những gì nguồn in. M46J (id 103) có 8/9 khi nhận; quyết định 3 bỏ 4 giá trị nên nay còn 4/9, nhưng
    vật liệu vẫn ở file rộng (quyết định bỏ giá trị, không bỏ vật liệu).
- **Dùng để đối chiếu, không thêm làm dòng mới:**
  - Toray 3960 Gr192 và Hexcel 8552 (AS4, IM7) trùng hệ với dòng cũ 23, 12 và 11.
  - Hai bộ AS4/3501-6 của MIL-HDBK (bleed, no-bleed) trùng hệ với dòng 7.
- **Quy ước của file rộng:**
  - **MIL-HDBK:** E1, Xt, Xc là giá trị chuẩn hoá (theo `norm_basis`). Vf và CPT là giá trị chuẩn hoá ("NORMALIZED
    BY … to 60 % (0.0055 in. CPT)"). Giá trị đo (measured) nằm trong file dài với `use = long_only`.
  - **Datasheet:** lấy cột RTA (72 °F, khô) như in. Cách chuẩn hoá của từng datasheet ghi ở cột `note`. Từ
    2026-12-10: `usable_for_training = False`, `value_label = typical`, chỉ dùng để tra cứu.
  - **Độ bền cắt (từ 2026-12-10):** không có cột `S_MPa` gộp. Bốn cột `S_5pct_MPa`, `S_pm45_max_MPa`,
    `S_vnotch_max_MPa`, `S_unknown_MPa`, mỗi cột một định nghĩa (mục 9).
  - **Cột "giá trị lamina dùng huấn luyện":** số giá trị lamina không bị loại (Screening, suspect_normalisation,
    datasheet) trên số giá trị có.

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
| Toray Composite Materials America - 2511 Prepreg System data sheet | 2511 Prepreg System_Rev.7.15.2023 | Public web data sheet, no distribution statement; footer: 'The data listed herein are lot averages, for reference pur... | không | 18 | `cce21221ee914198b4a4b73d32e69a888bb87a303e6e7b2f5ae60afc882433a7` |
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
| 1 | mọi giá trị có nguồn, trang, bảng, SHA-256 (pandera) | đạt, 293/293 |
| 2 | hai bộ trích khớp, hoặc đã chốt bằng ảnh (pandera) | đạt: 201 khớp, 92 chốt bằng ảnh; mẫu 10 % khớp 29/29 |
| 3 | đơn vị: cố định theo tính chất; tính lại mọi giá trị SI từ giá trị thô bằng pint | đạt |
| 4 | khoảng vật lý mềm (phán đoán kỹ thuật, không phải nguồn) | 1 cảnh báo: dòng cũ 21 nu12 = 0.164 (đã bị loại khỏi RF trong ml.py) |
| 5 | nu21 = nu12·E2/E1; nhất quán density/CPT/Vf | nu21: 0 lỗi trên 33 dòng có nu12. Density/CPT/Vf: 4 cờ (bên dưới) |
| 6 | so với 25 dòng cũ | báo khác biệt, không sửa dòng cũ (mục 5); S chỉ so khi cùng định nghĩa |
| + | quyết định 2026-12-10 (pandera + checks.py, cứng) | đạt: `usable_for_training` đúng quy tắc; `data_class` chỉ ở MIL-HDBK; không còn S gộp; 4 giá trị M46J vắng ở cả hai file; 2 giá trị E1 AS4/938 gắn cờ; `train_excluded` của file rộng khớp file dài; dòng cũ: 22 cột khác giữ nguyên, S_MPa nằm nguyên vẹn ở đúng một cột S_* |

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
  - S_5pct +15.6 %: cùng định nghĩa (5 %), nhưng NCAMP thử ±45 (D3518) còn datasheet thử V-notch (D5379). Báo cáo
    NCAMP cũng in V-notch 5 % cao hơn ±45 5 % 14 % (mục 9).
  - Vf −4 %.
- **Dòng 11, IM7/8552 (NCAMP 190 g/m² so với datasheet Hexcel 134 g/m²):**
  - Xt +23 %, E2 +34 % (khác sản phẩm diện trọng).
  - S không so: datasheet không ghi định nghĩa (`S_unknown`), dòng cũ là `S_5pct`. Lần đầu báo +32 %.
  - E1, Xc, Yt, Vf lệch trong khoảng ±2.5 %.
- **Dòng 12, AS4/8552:** Xt +14.5 %, Yt +27 %, E1 +7 %. S không so, cùng lý do như dòng 11 (lần đầu báo +24.5 %).
- **Dòng 7, AS4/3501-6 (WWFE so với MIL-HDBK):**
  - E2 −7 % (bleed) và −25 % (no-bleed); Yt +12 / +15 %.
  - Xt, Xc lệch trong khoảng ±9 %.
  - Giá trị WWFE chưa đối chiếu được với bản gốc (bài báo trả phí).

## 6. Random Forest — LOOCV trước và sau

Cấu hình import trực tiếp từ `python/ml.py`:
- 300 cây, max_depth 4, random_state 0
- đầu vào: fiber_class, matrix_family, Vf
- nu12 của dòng 21 vẫn bị loại

Mô hình thử nằm ở `deliverables/data_v2/models/` (không commit). `python/model/` không bị ghi, và Agent vẫn dùng mô
hình cũ. Chạy lại bằng `tools/data_v2/rf_experiment.py`; chi tiết ở `rf_report.md` và `rf_results.json`.

- **A (trước):** mô hình đang dùng, 25 dòng v1. `S_MPa` trộn 14 giá trị tại 5 % với 10 giá trị không rõ định nghĩa.
  Tái lập đúng `loocv_results.json` (9/9).
- **B0 (tham chiếu):** dòng v2 với mọi giá trị (datasheet, Screening, E1 bị gắn cờ) và S gộp mọi định nghĩa. Đây là
  cách chạy của lần đầu, trên dữ liệu hiện tại (khác lần đầu chỉ ở 4 giá trị M46J đã bỏ).
- **B (sau, quyết định 7):** chỉ giá trị `usable_for_training`, mỗi định nghĩa S một mô hình. B_base chấm cùng các dự
  đoán LOOCV đó, nhưng chỉ trên 25 dòng cũ (so sánh công bằng với A).
- Tính chất có ít hơn 5 dòng thì không dựng mô hình.
- Hai dòng không có Vf (Toray 3900, F655) không vào RF. Cả hai đều là datasheet.

| tính chất | A n | A R² | A MAE | B0 n | B0 R² | B0 MAE | B n | B R² | B MAE | B_base R² | B_base MAE |
|---|---|---|---|---|---|---|---|---|---|---|---|
| E1_GPa | 25 | 0.44 | 21.33 | 42 | 0.506 | 18.56 | 31 | 0.567 | 17.28 | 0.448 | 20.08 |
| E2_GPa | 25 | -0.023 | 1.850 | 41 | 0.082 | 1.264 | 29 | -0.035 | 1.626 | -0.039 | 1.838 |
| G12_GPa | 25 | 0.302 | 0.6098 | 35 | 0.291 | 0.5961 | 27 | 0.245 | 0.6455 | 0.335 | 0.6118 |
| nu12 | 24 | -0.406 | 0.0275 | 32 | -0.238 | 0.0221 | 25 | -0.358 | 0.0263 | -0.36 | 0.0270 |
| Xt_MPa | 25 | 0.305 | 421.5 | 42 | 0.299 | 359.2 | 32 | 0.272 | 385.6 | 0.282 | 426.9 |
| Xc_MPa | 25 | -0.104 | 326.5 | 41 | 0.018 | 240.2 | 29 | -0.071 | 286.9 | -0.078 | 316.2 |
| Yt_MPa | 25 | 0.035 | 15.10 | 41 | 0.032 | 14.20 | 30 | 0.032 | 14.66 | 0.046 | 15.07 |
| Yc_MPa | 25 | 0.128 | 41.72 | 32 | 0.115 | 37.50 | 28 | 0.107 | 40.99 | 0.078 | 42.93 |
| S_MPa (v1, trộn) | 24 | -0.229 | 12.60 | | | | | | | | |
| S gộp mọi định nghĩa | | | | 40 | -0.484 | 22.20 | | | | | |
| S_5pct_MPa | | | | | | | 14 | -0.169 | 12.41 | -0.169 | 12.41 |
| S_pm45_max_MPa | | | | | | | 4 | - | - | (không có dòng cũ) | |
| S_unknown_MPa | | | | | | | 10 | -0.126 | 11.33 | -0.126 | 11.33 |

**Số dòng mới dùng được cho từng tính chất (B):**

| tính chất | số dòng mới | vật liệu |
|---|---|---|
| E1 | 6 | CELION-938, AS4-3502, AS4-997, T650-976, S2 ×2 |
| E2 | 4 | AS4-938, CELION-938, AS4-3502, AS4-997 |
| G12 | 2 | AS4-3502, T650-976 |
| nu12 | 1 | CELION-938 |
| Xt | 7 | AS4-938, CELION-938, AS4-3502, AS4-997, T650-976, S2 ×2 |
| Xc | 4 | AS4-938, CELION-938, AS4-3502, AS4-997 |
| Yt | 5 | AS4-938, CELION-938, AS4-3502, AS4-997, T650-976 |
| Yc | 3 | AS4-3502, AS4-997, T650-976 |
| S_5pct | 0 | (mọi S_5pct mới là datasheet) |
| S_pm45_max | 4 | CELION-938, AS4-3502, T650-976, S2-SP381-111 |

Sáu bộ MIL-HDBK không góp giá trị nào vì mọi bảng của chúng là Screening: HITEX33-E7K8, AS4-E7K8, CELION-E7K8,
T300-976, AS4/5250-3, IM6/APC-2. Hệ quả là BMI và PAEK chỉ còn một dòng mỗi họ trong B.

**Grouped CV theo họ nhựa (giá trị usable):**
- R² vẫn âm ở mọi tính chất, cả với 25 dòng cũ và với v2. Ví dụ E1 −0.01 / −0.05, Yt −3.15 / −3.20.
- S_5pct: −0.70. S_pm45_max và S_unknown chỉ có một họ nhựa (epoxy), nên không chạy grouped CV được.

**Train chỉ trên dòng mới usable, test trên 25 dòng cũ:**
- E1: R² 0.45 với 6 dòng train. Lần đầu đạt 0.63, nhưng khi đó train trên 17 dòng gồm cả datasheet và Screening.
- Xt: R² 0.05. Yt: R² −0.15.
- Các tính chất còn lại có dưới 5 dòng train.

**Nhận xét (không hứa hẹn):**
- **So với mô hình đang dùng (A → B_base, cùng 25 dòng cũ):** R² thay đổi trong khoảng −0.05 đến +0.05.
  - Tăng nhẹ: E1 (+0.008), G12 (+0.033), nu12 (+0.046), Xc (+0.026), Yt (+0.011).
  - Giảm nhẹ: E2 (−0.016), Xt (−0.023), Yc (−0.050).
  - Không có thay đổi nào đủ lớn để nói là tốt hơn.
- **Tách S** loại bỏ được nguyên nhân làm S kém đi ở lần đầu (S gộp R² −0.48). Nhưng R² của từng định nghĩa vẫn âm,
  nên ba đầu vào thô không dự đoán được S.
- **Lọc theo `usable_for_training`** bỏ 170/293 giá trị: 86 datasheet, 82 Screening và 2 giá trị E1 của AS4/938 bị
  gắn cờ. Số dòng mới cho huấn luyện vì thế rất ít.
- **Kết luận giữ nguyên:** giới hạn là ba đầu vào thô, không phải số dòng. Không thay mô hình đang dùng.

## 7. run_checks (không --llm)

**Lần chạy sau quyết định (2026-12-10 12:48–12:56):**
- Lệnh: `venv\Scripts\python.exe tests\run_checks.py --out deliverables\data_v2\run_checks`, qua `run_guarded.py`.
- Chạy ba đợt:
  - Đợt 1 chạy 7 bước đầu. Bộ giám sát dừng an toàn ở `demo_design` vì RAM khả dụng xuống 0.72 GB khi MATLAB khởi
    động.
  - Đợt 2 chạy 6 bước nhẹ bằng `--only`.
  - Đợt 3 chạy riêng `demo_design` khi RAM khả dụng 3.45 GB (thấp nhất 2.02 GB).
  - `summary.json` / `summary.md` gộp cả ba và ghi rõ cách chạy.
- So với `deliverables/autorun_20261209/final/summary.json` và với lần chạy data-v2 lúc 02:17 (bỏ cột thời gian):
  **14/14 bước giống hệt cả hai**.
- `python/rag_index.json` và `python/model/` không bị ghi (ngày sửa vẫn là 10/2026).
- MATLAB tự đóng sau demo. Không còn tiến trình python hay MATLAB nào sót lại.

**Lần chạy đầu (2026-12-10 02:17):** cùng lệnh; RAM khả dụng thấp nhất 1.12 GB. Gồm:
- unit tests và pytest optimization;
- hai demo (Ollama gemma3:4b, MATLAB);
- các kiểm tra guardrail, RAG và FSDT.

Bảng dưới đúng cho cả hai lần chạy:
- `test_ml` và `demo_reference` có `ALL_PASS=False` ở mọi lần chạy, vì hai script này không in dấu ALL_PASS (exit 0).
- "bây giờ" ở bảng là kết quả lần chạy sau quyết định.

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
- **Chưa chuyển** Agent, RAG, RF hay demo sang dữ liệu mới (quyết định 1). Không merge vào main.

## 9. Quyết định của bạn (2026-12-10) và cách áp dụng

| # | quyết định | đã làm |
|---|---|---|
| 1 | Chưa chuyển Agent, RAG, RF, demo (kể cả tra cứu theo tên) | Không sửa gì trong `python/`. `rag_index.json` và `python/model/` không bị ghi. run_checks giống hệt trước (mục 7). |
| 2 | Datasheet: lọc theo `quality_flag`, `usable_for_training = false`, chỉ tra cứu, nhãn "typical" | File dài: cột `usable_for_training`, 86 giá trị datasheet = false. File rộng: 6 dòng datasheet có `usable_for_training = False`, `value_label = typical`, `train_excluded = all values: typical data sheet (lookup only)`. |
| 3 | M46J: xoá 4 giá trị do nhựa chi phối trùng T800S, giữ giá trị do sợi chi phối | Đã so lại: E2 9.0, Yt 51, Yc 221, G12 3.79 trùng hệt bảng T800S. Bốn giá trị bị bỏ (`config/decisions.csv`, action `drop`). Lý do ghi trong `notes` của 7 giá trị còn lại, trong `note` của file rộng và bằng 4 dòng trong changes.csv. Còn giữ E1, Xt, Xc, S_5pct, density, Vf, CPT. |
| 4 | AS4/938: lưu cả E1 chuẩn hoá và E1 đo, `suspect_normalisation`, không huấn luyện | Cả hai giá trị (22.4 Msi = 154.4 GPa và 19.4 Msi = 133.8 GPa) đều trong file dài, `quality_flag = suspect_normalisation`, `usable_for_training = false`. File rộng vẫn hiện E1 chuẩn hoá như in, kèm `train_excluded`. |
| 5 | MIL-HDBK Screening: giữ, `data_class = screening`, không huấn luyện | Cột `data_class` đọc từ bảng (screening 82, interim 31, b30 16, mean 13, b18 4). 82 giá trị Screening có `usable_for_training = false`. |
| 6 | Tách độ bền cắt theo định nghĩa, không gộp; ghi định nghĩa của 25 dòng cũ | Bốn tính chất (bảng dưới). File rộng bỏ cột `S_MPa`. Định nghĩa dòng cũ ở `config/base_s_definition.csv`: 14 dòng NCAMP là `S_5pct` (đọc lại hàng "F12 s5%" trên trang nguồn, RTD mean khớp); 10 dòng văn liệu là `unknown`; dòng 22 không có S (RTD = NA). |
| 7 | LOOCV chỉ với giá trị usable và từng định nghĩa S | Mục 6. Mô hình đang dùng không đổi. |
| 8 | pandera, 6 phép kiểm, run_checks | Mục 4 và mục 7: 0 lỗi cứng, cảnh báo giống trước, run_checks giống trước. |
| 9 | Commit, push data-v2, viết PR_DESCRIPTION.md, không merge | Xem cuối mục 10. |

**Bốn tính chất độ bền cắt.** Hai tên bạn đưa không đủ để không gộp, nên tôi thêm hai tên:

| tính chất | định nghĩa | file dài | file rộng |
|---|---|---|---|
| `S_5pct` | ứng suất tại biến dạng cắt 5 % | 5 (Toray 2511 ×2, 3900, 3960, 4000) | 18 (14 NCAMP cũ + 4 Toray) |
| `S_pm45_max` | ứng suất cực đại khi thử kéo ±45 | 12 (MIL-HDBK: D3518-76/-82, SRM 7-88) | 12 |
| `S_vnotch_max` | ứng suất cực đại, V-notch D5379 | 1 (Toray 2510 "F12 @ ultimate") | 1 |
| `S_unknown` | nguồn không ghi định nghĩa | 3 (Hexcel 8552 ×2, F655) | 11 (10 dòng văn liệu cũ + F655) |

Phân loại tự động từ `property_definition` (trích từ trang nguồn). Định nghĩa không khớp mẫu nào thì build dừng.

**Còn chờ bạn quyết định:**
1. **`S_5pct` gồm hai phương pháp thử:** ±45 D3518 (NCAMP) và V-notch D5379 (Toray). Cùng vật liệu T1100G/3960, trang
   34 của NCP-RP-2023-002 in F12s5% RTD mean 13.43 ksi (±45) và 15.35 ksi (V-notch), lệch 14 %.
   - Hiện mọi giá trị V-notch là datasheet, nên không vào huấn luyện. Phương pháp ghi ở `S_definition`.
   - Có muốn tách thêm (ví dụ `S_5pct_vnotch`) không?
2. **Sáu SAR chỉ ghi "general distribution to the public"** (`dist_statement_A = false`), không có nhãn A. Chúng chỉ
   dùng cho CPT danh nghĩa của dòng cũ. Bạn có đồng ý không?
3. **Toray 2510 là hệ đóng rắn trong lò (oven cure, OOA).** Giữ chung với các hệ autoclave? Hiện dòng này là
   datasheet, không vào huấn luyện.
4. **Chuyển Agent/RAG/RF sang v2:** vẫn chưa. Đề xuất:
   - RF: giữ mô hình cũ. Số liệu mục 6 không tốt hơn.
   - Tra cứu theo tên: có thể chuyển khi bạn duyệt. Giá trị "typical" phải hiện kèm nhãn.
5. **Merge PR vào main:** tôi không merge. Bạn xem PR rồi quyết định.

## 10. File và cách tạo lại

- `data/materials_v2_long.csv`: 293 giá trị, mỗi giá trị một dòng. Có cột `data_class` và `usable_for_training`.
- `data/materials_v2.csv`: 44 dòng, gồm 25 dòng cũ giữ nguyên cộng 19 dòng mới.
  - Độ bền cắt nằm ở bốn cột `S_*_MPa`, không có `S_MPa`.
  - Cột mới: `S_definition_source`, `value_label`, `usable_for_training`, `train_excluded`.
- `tools/data_v2/config/decisions.csv`: các quyết định bỏ giá trị / gắn cờ (2026-12-10).
- `tools/data_v2/config/base_s_definition.csv`: định nghĩa S của 25 dòng cũ, kèm bằng chứng trang nguồn.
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
- **Commit trên data-v2**, mỗi commit một thay đổi logic. Không commit PDF, .joblib, PROMPT.md hay báo cáo nghiên cứu.
- **2026-12-10:** đã push nhánh `data-v2` lên origin (không force) và chưa merge vào main. Nội dung PR (tiếng Anh) nằm
  ở `deliverables/data_v2/PR_DESCRIPTION.md`, không commit.
