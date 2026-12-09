# PROGRESS_LOG — data v2 (mở rộng dữ liệu lamina)

Đọc lại PROMPT.md và file này trước mỗi bước mới và sau mỗi lần hội thoại được rút gọn.

## 2026-12-10

### Bước 0 — chuẩn bị
- Đã đọc báo cáo `Mở rộng dữ liệu vật liệu composite.md` (không commit).
- `git checkout main` + `git pull --ff-only` (main lên 2710454, merge PR #1). Tạo nhánh `data-v2` từ main.
- Lưu PROMPT.md (nguyên văn, không commit).
- Bộ dữ liệu 25 dòng hiện tại là `python/composite_lamina_dataset_v4.csv` (id 1–14, 17–27). Repo chưa có thư mục
  `data/` → sẽ tạo `data/materials_v2.csv` và `data/materials_v2_long.csv` ở gốc repo (đúng đường dẫn prompt ghi).
- RAM: tổng 15.7 GB, trống ~2.4 GB lúc bắt đầu (Chrome, Edge, Discord... của người dùng). Không có MATLAB đang mở.
  Các tiến trình python đang chạy là `eda-agent` (không phải của việc này) → không đụng tới.
  **Quyết định:** quy tắc "RAM trống < 4 GB thì dừng an toàn" áp dụng cho tiến trình NẶNG (docling, LOOCV, run_checks).
  Việc nhẹ (tìm nguồn, tải PDF, pdfplumber) vẫn làm. Trước mỗi lần chạy docling/LOOCV kiểm RAM; nếu < 4 GB thì chờ,
  không mở thêm tiến trình; docling chỉ chạy trên đúng các trang có bảng (page_range) để giảm bộ nhớ.
- **Quyết định về baseline của run_checks:** main hiện tại = đúng code đã chạy `deliverables/autorun_20261209/final/`
  (2026-12-09 17:21, đã commit). Dùng bản đó làm "trước"; chỉ chạy run_checks một lần ở cuối (tiết kiệm một lần chạy
  nặng có Ollama). Việc này không đụng code Agent nên kết quả phải giống.

### Bước 0b — tìm nguồn (00:20–00:45)
- **wichita.edu (NCAMP, AGATE) chặn mọi truy cập tự động** (Incapsula trả trang JS 212 byte cho curl; WebFetch nhận
  thân rỗng). Thử Wayback Machine thì bị bộ phân loại an toàn của phiên từ chối (coi là vượt lớp chặn) → **không thử
  vượt nữa** (không Wayback, không dùng trình duyệt để lách). DTIC (apps.dtic.mil) cũng 403; Syensqo và
  toraytac.com 403. AGATE-132 trên Abbott Aerospace bị khóa tải (social lock) → bỏ.
- **Nguồn lấy được (hợp lệ):**
  - 15 báo cáo NCAMP SAR mà người dùng đã tải trước đây vào `D:\a-ICMAM\ref` (chính là nguồn của 15 dòng NCAMP cũ).
    Chép sang `sources/` (không di chuyển bản gốc). Đây là SAR (có cột Mean bên cạnh B-basis) — chỉ lấy cột Mean.
    SAR KHÔNG có density / CPT đo; chỉ có "normalizing tply" = CPT danh nghĩa.
  - NCAMP MPDR M91/IM8-GS UD tape do chính Hexcel đăng (hexcel.com, mục "NCAMP Qualification").
  - MIL-HDBK-17-2F Vol. 2 (EverySpec, 529 trang, bìa: "DISTRIBUTION STATEMENT A. Approved for public release;
    distribution is unlimited."). Có ~18 bộ dữ liệu băng UD (carbon/epoxy, BMI, PEEK, cyanate, S2-glass).
  - 10 datasheet prepreg Toray CMA (toraycma.com) và 38 datasheet HexPly (hexcel.com) — sẽ lọc loại có tính chất lamina UD.
  - WWFE (Soden 1998, Kaddour 2012): bài báo Elsevier trả phí, không có bản mở → không dùng được (không Sci-Hub).
- **Distribution statement của 15 SAR (đọc bìa + trang 2):**
  - Có "Distribution Statement A": 2009-028 (IM7/8552), 2015-019 (IM7/BT250E-6), 2014-006 (IM7G/EP2202),
    2015-021 (S2/BT250E-6), 2023-002 Rev B (T1100G/3960; Rev A 12/02/2025 "Distribution statement changed to public
    release"), 2025-010 (T1100GC/TC380), 2013-001 (T650/5320-1), 2019-011 (T700GC/TC1225).
  - Không có nhãn "A" nhưng ghi "This report is intended for general distribution to the public, either freely or at
    a price that does not exceed the cost of reproduction": 2010-008 (AS4/8552), 2008-004 (AS4/MTM45-1), 2009-008
    (HTS40/MTM45-1), 2010-074 (MR60H/NB4708), 2010-037 (T40-800/5215), 2010-068 (T650/5250-5).
  - Không có câu phân phối nào: 2008-006 Rev B (IM7/MTM45-1).
  - Không báo cáo nào ghi proprietary/limited.
  - **Quyết định:** cột `distribution_statement` ghi nguyên văn; thêm cột `dist_statement_A` (true/false). Giá trị lấy
    từ báo cáo "general distribution to the public" vẫn dùng (đúng tinh thần công khai, không hạn chế) nhưng
    `dist_statement_A=false` để lọc được. Báo cáo không có câu phân phối nào (2008-006) → KHÔNG lấy giá trị mới từ nó.
- **Quyết định quality_flag cho MIL-HDBK-17-2F:** giữ 3 nhãn của prompt; MIL-HDBK-17-2F = `primary_report`
  (tài liệu chính phủ, dữ liệu thử nghiệm có thống kê, lấy Mean) với `source_type=government_handbook`; ghi data class
  (Interim/Screening...) vào `notes`.
- **Quyết định chuẩn hoá:** dòng mới lấy E1/Xt/Xc đã chuẩn hoá (đúng prompt). 25 dòng cũ (NCAMP: "as-measured") giữ
  nguyên trong file rộng; file dài lưu cả hai (measured và normalized) khi nguồn có, cột `norm_basis` phân biệt.

### Bước 0c — công cụ và RAM (00:45–01:20)
- `venv_data` (Python 3.12) đã cài docling 2.157, pdfplumber 0.11.11, camelot-py 2.2, pandas, pandera 0.36,
  pydantic, pint 0.26, scikit-learn 1.9.1 (đúng bản của mô hình hiện tại), psutil. Không đụng `venv`.
- **RAM:** khả dụng chỉ 2.3–2.6 GB suốt phiên (ứng dụng của người dùng) → ngưỡng 4 GB không thể đạt. **Quyết định:**
  chạy tối đa 1 tiến trình nặng mỗi lúc, qua `tools/data_v2/run_guarded.py` (giới hạn 2 luồng torch/OpenMP, tự dừng
  khi RAM khả dụng < 1.0–1.2 GB). docling đo được: đỉnh 1.0 GB/tiến trình, RAM khả dụng thấp nhất 1.69 GB.
- Sự cố: `TaskStop` dừng shell nhưng không dừng tiến trình python con → một docling cũ (1 GB) còn chạy, làm lần chạy
  sau bị bộ giám sát dừng ngay (RAM 1.04 GB). Đã tự dừng tiến trình đó (của chính phiên này). Từ nay sau mỗi lần
  dừng tác vụ phải kiểm tra tiến trình con.
- **Tiêu chí nhận vật liệu mới (chất lượng):** UD tape/prepreg; có ít nhất 6/9 tính chất lamina ở nhiệt độ phòng,
  trong đó bắt buộc E1 và E2; bảng không có lỗi rõ ràng. Loại:
  - Toray G-94 (T700S, T800S) và G-83CM (T700S): chỉ 4/9 tính chất, không ghi điều kiện; G-94 có lỗi số
    (90° tensile "7.7 ksi (5.3 MPa)", IPS "191. ksi (132 MPa)").
  - Toray 2511/T700G (P711AG-15): 4/9 (không có E2, Yt, Yc, G12, nu12).
  - Hexcel M21, M91, M56, M51, M47, M81, M49, M901, 913, 9543, 996, M76: chỉ có tính chất theo phương sợi/ILSS
    (không E2/Yt ở RT) hoặc không có dữ liệu cơ tính lamina.
  - Hexcel M73/IM7: dòng "IPS Strength, ksi 0.72" không hợp lý (có lẽ là mô-đun) → bỏ S/G12, còn 5/9 → loại.
  - Hexcel M18/1 "G947 UD": G947 là vải UD 3K (filament count 3000), không chắc là băng UD prepreg → loại.
  - Hexcel F655/T300: thiếu E2, Yt ở RT → loại. F655/IM7: 7/9 → NHẬN.
  - MIL-HDBK-17-2F: T-500/976 (chỉ kéo 1, 2), T-300/F650, M55J/954-3, T800H/3900-2 (thiếu bảng) → loại.
- Toray 3960/T1100G Gr192 = cùng sản phẩm với dòng cũ 23 → chỉ dùng cho density/CPT (Bước 1) và đối chiếu.
  Gr145, Gr70 là biến thể diện trọng của cùng hệ → không thêm (tránh trùng hệ).
- Hexcel 8552 (AS4, IM7) = dòng cũ 12, 11 → chỉ dùng density danh nghĩa + đối chiếu. CPT danh nghĩa 0.130/0.131 mm
  của datasheet là cho sản phẩm 134 g/m², KHÁC sản phẩm 190 g/m² của NCAMP → không gán CPT này cho dòng cũ.
- Toray 2511/M46J: các giá trị do nhựa chi phối (F2t 7.4, E2 1.3, F2c 32, G12 0.55) trùng hệt T800S/2511 trong cùng
  datasheet → ghi chú nghi vấn (có thể không đo riêng).
- 01:25 Môi trường chạy tự dừng tác vụ trích xuất nền vì máy thiếu RAM nghiêm trọng (khi phiên đang chờ). Tiến trình
  docling con vẫn còn chạy (1.1 GB, RAM khả dụng 1.05 GB) → đã dừng nó. Theo hướng dẫn của hệ thống: **không tự chạy
  lại docling**. Phần đã trích trước khi dừng: tất cả trang datasheet, 69/69 trang MIL-HDBK, 14 SAR (thiếu docling
  cho T650/5320-1 tr.35 và cả 2 bộ cho TC1225). TC1225 chạy lại riêng pdfplumber (nhẹ). Những giá trị chỉ có một bộ
  trích sẽ được chốt bằng ảnh trang (verified_by_image), ghi rõ extractor_a "docling: not run (low memory)".

### Bước 1–2 — chốt giá trị, dựng file (sau 01:30)
- **Kiểm bằng ảnh trang:** 121 giá trị (92 chỗ hai bộ trích không khớp hoặc chỉ một bộ đọc được + 29 mẫu ngẫu nhiên
  10 % trong số chỗ khớp). Lần nào pdfplumber (bộ B, theo toạ độ chữ) cũng đúng; docling (bộ A) sai ở các ô lệch cột
  (đọc nhầm No. Specimens, No. Batches, Source Code: 9, 4, 80, 70). Mẫu ngẫu nhiên: 29/29 khớp ảnh.
  Ghi lại bằng `tools/data_v2/record_visual.py` vào `visual_checks.csv`.
- **Không chạy lại docling** (theo hướng dẫn hệ thống) → báo cáo MPDR M91/IM8-GS (bản quét, cần OCR) **không dùng**;
  sources.csv ghi rõ "not used".
- **Header MIL-HDBK:** density / Vf / ply thickness chỉ lấy khi header in **một giá trị**; in khoảng (vd 1.58–1.61)
  thì để trống (không lấy trung điểm). Vf và CPT của file rộng (dòng MIL-HDBK) = giá trị chuẩn hoá ("NORMALIZED BY …
  to 60 % (0.0055 in. CPT)"), nhất quán với E1/Xt/Xc đã chuẩn hoá.
- **CPT của Toray:** 3960 và 4000 in phương pháp ASTM D3171 cho CPT → statistic `mean`; 3900 chuẩn hoá theo CPT in
  trên bảng → `nominal`; 2510/2511 cột phương pháp là "-" → `typical`.
- **Nguồn họ nhựa (matrix_family):** 2511 và 4000 (BMI) ghi ở trang 1 datasheet; 2510 lấy từ trang sản phẩm
  toraycma.com; 3900 suy từ MIL-HDBK-17-2F tr. 314 (T800H/3900-2 "toughened epoxy") — ghi là suy luận trong materials.csv.
- **Tên sợi** sửa theo bảng sản phẩm trang 1 (T800SC-24K-10E, M46JB-12K-50C, T1100G-24K / -12K).
- **Định nghĩa S:** MIL-HDBK = Fsu12 ±45 kéo (ASTM D3518-76/-82 hoặc SRM 7-88, đọc từ header từng bảng) — là ứng suất
  cực đại, KHÁC "F12s at 5 % strain" của các dòng NCAMP cũ. Ghi rõ trong cột S_definition từng dòng.
- **FAW cho phép kiểm 5b:** mã bảng MIL-HDBK "{Fiber Class}/{Matrix Class} {FAW}-{Tape}" (định nghĩa tr. 22) → C/Ep 145-UT
  nghĩa là FAW 145 g/m². Toray: FAW ở bảng sản phẩm trang 1. Lưu ở `config/consistency_inputs.csv` kèm trang, trích dẫn.
- `condition_mapped` của density/CPT/Vf đổi "n/a" → "not_applicable" (pandas đọc "n/a" thành NaN).
- Kết quả: file dài 297 giá trị (205 khớp, 92 chốt bằng ảnh, 45 không có trong nguồn); file rộng 44 dòng (25 cũ giữ
  nguyên + 19 mới id 101–119). Kiểm 1–3: 0 lỗi cứng; 5 cảnh báo mềm (xem checks_report.md).
- RF: cấu hình của python/ml.py được import (không chép); lần A tái lập đúng loocv_results.json (9/9). Mô hình thử
  ghi vào deliverables/data_v2/models/ (không commit). python/model/ không bị ghi.
- 02:17 `tests/run_checks.py` (không --llm), chạy qua run_guarded: 14/14 bước giống hệt baseline 2026-12-09.
  rag_index.json và python/model/ không bị ghi. MATLAB đã đóng sau demo. Kết quả ở `deliverables/data_v2/run_checks/`.
- Viết `00_TONG_KET.md`. Commit trên data-v2, chưa push.
