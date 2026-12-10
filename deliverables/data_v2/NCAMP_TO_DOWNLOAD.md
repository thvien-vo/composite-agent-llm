# Tài liệu NCAMP cần tải bằng tay

Lập ngày 2026-12-10, trên nhánh data-v2. Đây chỉ là danh sách: chưa trích số liệu nào từ các tài liệu này.

## Cách tải

- **Thư mục lưu:** `D:\CompositeAgent\deliverables\data_v2\sources\manual\`
  - Thư mục này nằm trong `deliverables/data_v2/sources/`, đã bị git bỏ qua, nên không bị commit.
- **Cách tải:** mở trang NIAR bằng trình duyệt của bạn rồi tải file về.
  - wichita.edu chặn truy cập tự động, nên tôi không mở được trang nào và không tìm cách lách.
  - Mọi URL dưới đây là URL mà công cụ tìm kiếm trả về. Tôi chưa mở được file nào.
  - Nếu URL file không chạy, hãy vào trang vật liệu và tìm theo mã báo cáo.
- **Lưu ý cho mọi mục:** chỉ tải bản có **Distribution Statement A** trên bìa. Bỏ qua bản proprietary/limited.
  - Một số báo cáo NCAMP cũ không có nhãn A, chỉ có câu "intended for general distribution to the public". Ví dụ là 6 SAR đã bỏ theo quyết định 11.
  - NCP-RP-2008-006 không có câu phân phối nào.
  - MPDR cùng bộ với các báo cáo đó có thể cũng không có nhãn A. Nếu bìa không có nhãn A thì đừng tải; tôi cũng sẽ không dùng.
  - Cột "SAR cùng bộ" ghi tình trạng nhãn của SAR mà dữ liệu đã kiểm, chỉ để tham khảo, không thay cho việc xem bìa.
- **Không đăng nhập, không trả phí.**
  - Một số trang ghi "available in NCAMP Portal", tức là phải có tài khoản. Bỏ qua các bản đó.
  - Cũng bỏ qua mọi bản "available upon request" hoặc phải gửi email xin.
- **Sau khi tải:** báo tôi tên file. Tôi sẽ kiểm tra bìa (nhãn A, mã, bản sửa đổi, ngày), tính SHA-256 và thêm vào `sources.csv`. Chỉ đến lúc đó mới trích số liệu, với số trang và số bảng.

## A. MPDR cho các dòng cũ còn trống

MPDR (Material Property Data Report, mã CAM-RP-…) in số liệu của từng tấm thử: CPT, mật độ (density), Vf và chu trình đóng rắn (cure). Phần A gồm ba nhóm:
- A1: dòng thiếu CPT danh nghĩa;
- A2: dòng có CPT nhưng thiếu density;
- A3: dòng chỉ thiếu bằng chứng cure_process.

Mọi dòng NCAMP cũ hiện đều có cure_process = unknown, nên MPDR nào cũng có thể giúp phần cure.

Các dòng văn liệu 1–6 và 8–10 cũng thiếu density, nhưng đó không phải vật liệu NCAMP (Tsai & Hahn, WWFE-I), nên không có trong danh sách này.

### A1. Dòng thiếu CPT (12, 13, 17, 18, 19, 21, 22)

**A1.1 — Dòng 12: AS4/8552 (Hexcel 8552 AS4 unidirectional, 190 gsm, 35% RC)**
- Báo cáo: CAM-RP-2010-002 Rev A (May 6, 2011).
- Trang NIAR: https://www.wichita.edu/industry_and_defense/NIAR/Research/hexcel8552.php
- URL file: https://www.wichita.edu/industry_and_defense/NIAR/Research/hexcel-8552/AS4-Unitape-2.pdf
- Tên file gợi ý: `NCAMP_AS4-8552_CAM-RP-2010-002_MPDR.pdf`
- Cần lấy: CPT danh nghĩa, cure. Density hiện lấy từ datasheet Hexcel, tức một bộ dữ liệu khác, nên MPDR sẽ cho density của đúng bộ này.
- SAR cùng bộ: NCP-RP-2010-008, không có nhãn A, đã bỏ.
- Lưu ý: chỉ tải bản có Distribution Statement A trên bìa; bỏ qua bản proprietary/limited.

**A1.2 — Dòng 13: AS4/MTM45-1 (MTM45-1/12K AS4 145 gsm 32% RW unidirectional, chu trình "MH")**
- Báo cáo: không thấy mã CAM-RP.
  - SAR NCP-RP-2008-004 Rev B dẫn tới file "MTM45-1 AS4 Data MH Cure Cycle.pdf".
  - Trang vật liệu ghi tên "MTM45-1 AS4 CPT Normal Data MH Cure Cycle".
- Trang NIAR: https://www.wichita.edu/industry_and_defense/NIAR/Research/cytec-mtm45-1.php (mục 12K AS4 Unidirectional).
- URL file: chưa thấy. Tìm trên trang theo tên ở trên.
- Tên file gợi ý: `NCAMP_AS4-MTM45-1_MH-cure-data_MPDR.pdf`
- Cần lấy: CPT, density, cure.
- Không tải các báo cáo tương đương (equivalency) cho chu trình LH và M (NCP-RP-2019-001, NCP-RP-2008-009). Đó không phải bộ dữ liệu của dòng 13.
- SAR cùng bộ: NCP-RP-2008-004, không có nhãn A, đã bỏ.
- Lưu ý: chỉ tải bản có Distribution Statement A trên bìa; bỏ qua bản proprietary/limited.

**A1.3 — Dòng 17: IM7/MTM45-1 (MTM45-1/IM7 unidirectional)**
- Báo cáo: CAM-RP-2008-007 Rev C (February 12, 2024).
- Trang NIAR: https://www.wichita.edu/industry_and_defense/NIAR/Research/cytec-mtm45-1.php
- URL file: https://www.wichita.edu/industry_and_defense/NIAR/Research/cytec-mtm45-1/ACG-IM7-Uni-CAM-RP-2008-007-Rev-C-2.12.2024-MPDR-FINAL.pdf
- Tên file gợi ý: `NCAMP_IM7-MTM45-1_CAM-RP-2008-007_MPDR.pdf`
- Cần lấy: CPT, density, cure. Quyết định 13 và 14 đã làm dòng này mất cả CPT lẫn cure.
- SAR cùng bộ: NCP-RP-2008-006 Rev B (2024) không có câu phân phối nào và đã bỏ. MPDR cùng năm có thể cũng vậy.
- Lưu ý: chỉ tải bản có Distribution Statement A trên bìa; bỏ qua bản proprietary/limited.

**A1.4 — Dòng 18: HTS40/MTM45-1 (MTM45-1/12K HTS40 unidirectional)**
- Báo cáo: CAM-RP-2009-010 Rev B.
- Tên sợi khác nhau giữa các nguồn: trang vật liệu ghi "HTS5631", còn SAR NCP-RP-2009-008 ghi "Tenax-E HTS40 F13 12K 800tex". Kiểm tra trên bìa.
- Trang NIAR: https://www.wichita.edu/industry_and_defense/NIAR/Research/cytec-mtm45-1.php
- URL file: chưa thấy. SAR cùng bộ có đuôi `12K-HTS5631-Unidirectional-HTS40-3.pdf`, nên MPDR nhiều khả năng ở ngay cạnh trên trang đó.
- Tên file gợi ý: `NCAMP_HTS40-MTM45-1_CAM-RP-2009-010_MPDR.pdf`
- Cần lấy: CPT, density, cure.
- SAR cùng bộ: NCP-RP-2009-008, không có nhãn A, đã bỏ.
- Lưu ý: chỉ tải bản có Distribution Statement A trên bìa; bỏ qua bản proprietary/limited.

**A1.5 — Dòng 19: MR60H/NB4708 (Newport NCT4708 MR60H 300 gsm 38% RC unidirectional)**
- Báo cáo: CAM-RP-2010-041 Rev A (August 19, 2011).
- Trang NIAR: https://www.wichita.edu/research/NIAR/Research/newport-nct4708.php
- URL file: https://www.wichita.edu/industry_and_defense/NIAR/Research/newport-nct4708/4708-Unitape-2.pdf
- Tên file gợi ý: `NCAMP_MR60H-NB4708_CAM-RP-2010-041_MPDR.pdf`
- Cần lấy: CPT, density, cure.
- SAR cùng bộ: NCP-RP-2010-074, không có nhãn A, đã bỏ.
- Lưu ý: chỉ tải bản có Distribution Statement A trên bìa; bỏ qua bản proprietary/limited.

**A1.6 — Dòng 21: T40-800/5215 (Cycom 5215 T40-800 Unitape Gr 145, 33% RC; trang ghi "Discontinued")**
- Báo cáo: CAM-RP-2010-048 Rev N/C (July 27, 2012).
- Trang NIAR: https://www.wichita.edu/industry_and_defense/NIAR/Research/cytec5215.php
- URL file: https://www.wichita.edu/industry_and_defense/NIAR/Research/cytec-5215/T40-800-Unitape-2.pdf
  - URL này suy theo cách đặt tên của các trang khác: -1 là NMS, -2 là MPDR, -3 là SAR.
  - Xác nhận mã CAM-RP-2010-048 trên bìa. File -3 có thể là SAR NCP-RP-2010-037 đã bỏ.
- Tên file gợi ý: `NCAMP_T40-800-5215_CAM-RP-2010-048_MPDR.pdf`
- Cần lấy: CPT, density, cure.
- SAR cùng bộ: NCP-RP-2010-037, không có nhãn A, đã bỏ.
- Lưu ý: chỉ tải bản có Distribution Statement A trên bìa; bỏ qua bản proprietary/limited.

**A1.7 — Dòng 22: T650/5250-5 (Cycom 5250-5 T650 Unitape Gr 145, 32% RC; trang ghi "Discontinued")**
- Báo cáo: CAM-RP-2010-079 Rev C (October 10, 2017).
- Trang NIAR: https://www.wichita.edu/industry_and_defense/NIAR/Research/cytec5250-5.php
- URL file: https://www.wichita.edu/industry_and_defense/NIAR/Research/cytec-5250-5/T650-Unitape-2.pdf
- Tên file gợi ý: `NCAMP_T650-5250-5_CAM-RP-2010-079_MPDR.pdf`
- Cần lấy: CPT, density, cure.
- SAR cùng bộ: NCP-RP-2010-068, không có nhãn A, đã bỏ.
- Lưu ý: chỉ tải bản có Distribution Statement A trên bìa; bỏ qua bản proprietary/limited.

### A2. Dòng có CPT nhưng thiếu density (14, 20, 24, 25, 26, 27)

**A2.1 — Dòng 14: T650/5320-1 (Cycom 5320-1 T650 Unitape)**
- Báo cáo: CAM-RP-2013-002 Rev A (January 27, 2017).
- Trang NIAR: https://www.wichita.edu/industry_and_defense/NIAR/Research/cytec5320-1.php
- URL file: https://www.wichita.edu/industry_and_defense/NIAR/Research/cytec-5320-1/T650-Unitape-2.pdf
- Tên file gợi ý: `NCAMP_T650-5320-1_CAM-RP-2013-002_MPDR.pdf`
- Cần lấy: density, cure.
- SAR cùng bộ: NCP-RP-2013-001 Rev A, có nhãn A, đang dùng.
- Lưu ý: chỉ tải bản có Distribution Statement A trên bìa; bỏ qua bản proprietary/limited.

**A2.2 — Dòng 20: IM7G/EP2202 (Cycom EP 2202 IM7G Unitape Gr 190, RC 33%)**
- Báo cáo: CAM-RP-2014-017 Rev N/C (August 23, 2017).
- Trang NIAR: https://wichita.edu/research/NIAR/Research/cytec-ep2202.php
- URL file: https://www.wichita.edu/industry_and_defense/NIAR/Research/cytec-ep2202/IM7G-Unitape-2.pdf
- Tên file gợi ý: `NCAMP_IM7G-EP2202_CAM-RP-2014-017_MPDR.pdf`
- Cần lấy: density, cure.
- SAR cùng bộ: NCP-RP-2014-006, có nhãn A, đang dùng.
- Lưu ý: chỉ tải bản có Distribution Statement A trên bìa; bỏ qua bản proprietary/limited.

**A2.3 — Dòng 24: T1100GC/TC380 (Toray TC380 T1100GC 24K 120 gsm Unitape, 35% RC)**
- Báo cáo: CAM-RP-2025-021 Rev – (September 24, 2025).
  - Trang ghi có Rev A trong NCAMP Portal, nhưng Portal cần đăng nhập nên bỏ qua; chỉ tải bản công khai.
- Trang NIAR: https://www.wichita.edu/industry_and_defense/NIAR/Research/toray-tac-tc380.php
- URL file: https://www.wichita.edu/industry_and_defense/NIAR/Documents/Toray-TC380-T1100GC-24K-Uni-CAM-RP-2025-021-Rev-9-24-2025-MPDR.pdf
- Tên file gợi ý: `NCAMP_T1100GC-TC380_CAM-RP-2025-021_MPDR.pdf`
- Cần lấy: density, cure.
- SAR cùng bộ: NCP-RP-2025-010, có nhãn A, đang dùng.
- Lưu ý: chỉ tải bản có Distribution Statement A trên bìa; bỏ qua bản proprietary/limited.

**A2.4 — Dòng 25: T700GC/TC1225 (Toray Cetex TC1225 LM PAEK T700GC 12K T1E unitape 145 gsm 34% RC, nhựa nhiệt dẻo)**
- Báo cáo: CAM-RP-2019-036 Rev A (May 10, 2021).
- Trang NIAR: https://www.wichita.edu/industry_and_defense/NIAR/Research/toray-tc1225.php
- URL file: https://www.wichita.edu/research/NIAR/Documents/TorayTC1225UnitapeCAM-RP-2019-036RevA5.10.2021MPDRFinal.pdf
- Tên file gợi ý: `NCAMP_T700GC-TC1225_CAM-RP-2019-036_MPDR.pdf`
- Cần lấy: density, cách gia công tấm thử (autoclave, ép hay cách khác) theo đúng lời báo cáo.
- SAR cùng bộ: NCP-RP-2019-011 Rev A, có nhãn A, đang dùng.
- Lưu ý: chỉ tải bản có Distribution Statement A trên bìa; bỏ qua bản proprietary/limited.

**A2.5 — Dòng 26: IM7/BT250E-6 (BT250E-6 IM7 GP 12k Unitape 148 gsm 33% RC)**
- Báo cáo: CAM-RP-2015-038 Rev N/C (October 25, 2017).
- Trang NIAR: https://www.wichita.edu/research/NIAR/Research/tencate-BT250E-6.php
- URL file: https://www.wichita.edu/industry_and_defense/NIAR/Research/tencate-bt250e-6/CAM-RP-2015-038-Rev-NC-TenCate-BT250E-6-IM7-GP-Unitape-MPDR-10.25.2017.pdf
- Tên file gợi ý: `NCAMP_IM7-BT250E-6_CAM-RP-2015-038_MPDR.pdf`
- Cần lấy: density, cure.
- SAR cùng bộ: NCP-RP-2015-019, có nhãn A, đang dùng.
- Lưu ý: chỉ tải bản có Distribution Statement A trên bìa; bỏ qua bản proprietary/limited.

**A2.6 — Dòng 27: S2-glass/BT250E-6 (BT250E-6 S2 Unitape 284 gsm 33% RC)**
- Báo cáo: CAM-RP-2015-040 Rev N/C. SAR NCP-RP-2015-021 dẫn tới mã này.
- Trang NIAR: https://www.wichita.edu/research/NIAR/Research/tencate-BT250E-6.php
- URL file: chưa thấy. Tìm trên trang theo mã CAM-RP-2015-040.
- Tên file gợi ý: `NCAMP_S2-BT250E-6_CAM-RP-2015-040_MPDR.pdf`
- Cần lấy: density, cure.
- SAR cùng bộ: NCP-RP-2015-021, có nhãn A, đang dùng.
- Lưu ý: chỉ tải bản có Distribution Statement A trên bìa; bỏ qua bản proprietary/limited.

### A3. Dòng chỉ thiếu bằng chứng cure (11, 23)

Hai dòng này đã có CPT và density, nhưng density lấy từ datasheet, tức một bộ dữ liệu khác.

**A3.1 — Dòng 11: IM7/8552 (Hexcel 8552 IM7 unidirectional 190 gsm 35% RC)**
- Báo cáo: CAM-RP-2009-015 Rev B (April 16, 2019).
- Trang NIAR: https://www.wichita.edu/industry_and_defense/NIAR/Research/hexcel8552.php
- URL file: https://www.wichita.edu/industry_and_defense/NIAR/Documents/Qual-CAM-RP-2009-015-Rev-B-Hexcel-8552-IM7-MPDR-04.16.19.pdf
- Tên file gợi ý: `NCAMP_IM7-8552_CAM-RP-2009-015_MPDR.pdf`
- Cần lấy: cure, density của đúng bộ dữ liệu.
- ORNL (energy.ornl.gov) có bản sao Rev A của báo cáo này. Nếu bạn muốn, tôi có thể tải bản đó mà không cần qua wichita.edu, nhưng bản cần dùng là Rev B, cùng bản sửa đổi với SAR đang dùng.
- SAR cùng bộ: NCP-RP-2009-028 Rev B, có nhãn A, đang dùng.
- Lưu ý: chỉ tải bản có Distribution Statement A trên bìa; bỏ qua bản proprietary/limited.

**A3.2 — Dòng 23: T1100G/3960 (Toray 3960/T1100GC 71E Gr 192 RC 33.5% 24K slit tape 0.25 in)**
- Báo cáo: CAM-RP-2023-002 Rev B (January 2, 2026).
- Trang NIAR: https://www.wichita.edu/industry_and_defense/NIAR/Research/toray-cma3960.php
- URL file: https://www.wichita.edu/industry_and_defense/NIAR/Documents/Toray-3960-T1100G-Uni-Qualification-CAM-RP-2023-002-RevB-MPDR-1.2.2026.pdf
- Tên file gợi ý: `NCAMP_T1100G-3960_CAM-RP-2023-002_MPDR.pdf`
- Cần lấy: cure, density của đúng bộ dữ liệu.
- SAR cùng bộ: NCP-RP-2023-002 Rev B, có nhãn A, đang dùng.
- Lưu ý: chỉ tải bản có Distribution Statement A trên bìa; bỏ qua bản proprietary/limited.

## B. MPDR của vật liệu băng một hướng chưa có trong dữ liệu

Nhiều ví dụ trong yêu cầu đã là dòng cũ, nên được xếp vào phần A, không vào phần B:

| ví dụ trong yêu cầu | đã có ở |
|---|---|
| 8552 AS4 | dòng 12 (A1.1) |
| 5320-1 (T650 unitape) | dòng 14 (A2.1) |
| MTM45-1 | dòng 13, 17, 18 (A1.2–A1.4) |
| TC380/T1100GC | dòng 24 (A2.3) |
| BT250E-6 | dòng 26, 27 (A2.5, A2.6) |
| NCT4708 | dòng 19 (A1.5) |
| TC1225 T700GC unitape (nhiệt dẻo) | dòng 25 (A2.4) |

Phần B chỉ gồm vật liệu mà dữ liệu chưa có. Danh sách này lấy từ công cụ tìm kiếm, nên có thể còn sót. Danh sách đầy đủ ở trang NCAMP: https://www.wichita.edu/industry_and_defense/NIAR/Research/ncamp.php

**B1 — Syensqo (Solvay) Cycom EP2190 IMS65 Unitape Gr 145, RC 35%**
- Báo cáo: CAM-RP-2022-001. SAR NCP-RP-2022-002 (August 28, 2025) dẫn tới mã này.
- Trang NIAR: https://www.wichita.edu/industry_and_defense/NIAR/Research/cytecEP2190.php
- URL file MPDR: chưa thấy. Tìm trên trang theo mã CAM-RP-2022-001.
- SAR kèm theo, nếu bạn muốn bảng tóm tắt lamina: https://www.wichita.edu/industry_and_defense/NIAR/Documents/EP2190-IMS65-UNI-NCP-RP-2022-002-Rev-09-26-2025-SAR.pdf
- Tên file gợi ý: `NCAMP_IMS65-EP2190_CAM-RP-2022-001_MPDR.pdf` (SAR: `NCAMP_IMS65-EP2190_NCP-RP-2022-002_SAR.pdf`)
- Trang có ghi dạng "EP2190 IMS65 Unitape Gr 145 RC 35% 0.25" Slit Tape" thuộc nhóm proprietary: **không tải** bản đó.
- Lưu ý: chỉ tải bản có Distribution Statement A trên bìa; bỏ qua bản proprietary/limited.

**B2 — Victrex LMPAEK UDT AS4-143-34 (tên cũ VICTREX AE 250, Hexcel AS4 12k unitape 143 gsm 34% RC, nhựa nhiệt dẻo)**
- Báo cáo: CAM-RP-2021-025 Rev N/C (November 18, 2022).
- Trang NIAR: https://www.wichita.edu/industry_and_defense/NIAR/Research/victrex-ae-250.php
- URL file: https://www.wichita.edu/industry_and_defense/NIAR/Documents/CAM-RP-2021-025-NC-Victrex-AE250-AS4-12k-Uni-MPDR-Rev-NC-11.18.22.pdf
- SAR kèm theo: NCP-RP-2021-015. Có bản ngày 13/01/2026 đã đổi tên vật liệu: https://www.wichita.edu/industry_and_defense/NIAR/Documents/NCAMP/Stat_Analysis_Report_Victrex_UDT_AS4_01-13-2026.pdf
- Tên file gợi ý: `NCAMP_AS4-LMPAEK_CAM-RP-2021-025_MPDR.pdf` (SAR: `NCAMP_AS4-LMPAEK_NCP-RP-2021-015_SAR.pdf`)
- Lưu ý: chỉ tải bản có Distribution Statement A trên bìa; bỏ qua bản proprietary/limited.

**B3 — Victrex LMPAEK UDT AS7-192-34 (Hexcel AS7 12k unitape 192 gsm 34% RC, nhựa nhiệt dẻo)**
- Báo cáo: CAM-RP-2025-009 Rev NC (September 15, 2025).
- Trang NIAR: https://www.wichita.edu/industry_and_defense/NIAR/Research/victrex-ae-250.php
- URL file MPDR: chưa thấy. Tìm trên trang theo mã CAM-RP-2025-009.
- SAR kèm theo: NCP-RP-2025-005: https://www.wichita.edu/industry_and_defense/NIAR/Documents/NCAMP/Victrex_NCP-RP-2025-005_LMPAEK_AS7_UDT_192_gsm_Rev-09.16.25_FINAL_SAR.pdf
- Tên file gợi ý: `NCAMP_AS7-LMPAEK_CAM-RP-2025-009_MPDR.pdf` (SAR: `NCAMP_AS7-LMPAEK_NCP-RP-2025-005_SAR.pdf`)
- Lưu ý: chỉ tải bản có Distribution Statement A trên bìa; bỏ qua bản proprietary/limited.

**B4 — Toray Cetex TC1225 LM PAEK T700GC, băng xẻ 0.25 in không hồ (unsized slit tape), 145 gsm 34% RC (NMS 122/2)**
- Báo cáo: CAM-RP-2025-016 Rev A (February 24, 2026).
- Đây là dạng sản phẩm khác với dòng 25 (sized T1E unitape). Nếu dùng, nó sẽ thành một dòng mới, không thay dòng 25.
- Trang NIAR: https://www.wichita.edu/industry_and_defense/NIAR/Research/toray-tc1225.php
- URL file: https://www.wichita.edu/industry_and_defense/NIAR/Documents/Toray-TC1225-LM-PAEK-T700GC-UNI-Qualification-CAM-RP-2025-016-RevA-2.24.2026-MPDR-Final.pdf
- SAR kèm theo: NCP-RP-2025-008 Rev A: https://www.wichita.edu/industry_and_defense/NIAR/Documents/Toray-TC1225-LM-PAEK-T700GC-UNI-Qualification-NCP-RP-2025-008-RevA-2-24-2026-SAR-Final.pdf
- Tên file gợi ý: `NCAMP_T700GC-TC1225-slit_CAM-RP-2025-016_MPDR.pdf` (SAR: `NCAMP_T700GC-TC1225-slit_NCP-RP-2025-008_SAR.pdf`)
- Lưu ý: chỉ tải bản có Distribution Statement A trên bìa; bỏ qua bản proprietary/limited.

**B5 — Toray (TenCate) TC250, dạng băng một hướng: chưa xác nhận**
- Trang NIAR: https://www.wichita.edu/research/NIAR/Research/tencate-tc250.php
- Công cụ tìm kiếm chỉ thấy báo cáo dạng vải (TC250 12k HTS40 fabric, CAM-RP-2011-005), không phải băng một hướng, nên không tải.
  - Có một kết quả nói trang NCAMP liệt kê "TC250 … T1100GC Unidirectional Tape", nhưng tôi chưa thấy mã báo cáo.
- Nếu trang có MPDR dạng unitape, tải về với tên `NCAMP_<sợi>-TC250_<mã CAM-RP>_MPDR.pdf`.
- Lưu ý: chỉ tải bản có Distribution Statement A trên bìa; bỏ qua bản proprietary/limited.

### Đã tìm nhưng không liệt kê

- **TC1320 (PEKK), TC1200 (PEEK), TC275-1, TC350-1, Teijin Tenax TPUD PEEK:** công cụ tìm kiếm không thấy báo cáo NCAMP nào.
- **Tenax-E TPWF PEEK-HTA40 3K 5HS (CAM-RP-2019-007):** là vải, không phải băng một hướng.
- **Toray T700G/2510 unitape:** không thấy MPDR NCAMP.
  - Chỉ có báo cáo của chương trình AGATE (2002, do Toray lập) trên agate.niar.wichita.edu. Đó không phải MPDR NCAMP nên không liệt kê.
  - Dữ liệu hiện có dòng TCMA-2510 lấy từ datasheet Toray.
- **Các báo cáo tương đương (equivalency) và báo cáo sửa chữa (repair):** không phải dữ liệu chứng nhận (qualification) của vật liệu.
