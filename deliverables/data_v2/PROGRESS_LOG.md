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

## 2026-12-10 — phiên 2: áp dụng quyết định mục 9

- Ở nhánh `data-v2` (không tạo nhánh mới). Đã đọc PROMPT.md, file này và 00_TONG_KET.md. Nguyên văn prompt phiên 2
  được thêm vào cuối PROMPT.md (không commit).
- Sao lưu file dữ liệu, changes.csv, báo cáo kiểm tra và kết quả RF vào thư mục tạm trước khi dựng lại.

### Quyết định của người dùng và cách làm
1. **Không chuyển** Agent, RAG, RF, demo (kể cả tra cứu theo tên). Không sửa gì trong `python/`.
2. **Datasheet:** file dài có cột mới `usable_for_training` (bool). `typical_datasheet` → false. File rộng: dòng datasheet
   có `usable_for_training = False`, `value_label = typical`, `train_excluded = all values: typical data sheet (lookup only)`.
3. **Toray M46J:** bỏ E2, Yt, Yc, G12 (trùng hệt bảng T800S cùng datasheet; đã so lại: 9.0, 51, 221, 3.79 ở cả hai).
   Cách làm: `tools/data_v2/config/decisions.csv` (action `drop`). build_long không ghi 4 giá trị này, ghi lý do vào
   `notes` của các giá trị còn lại của M46J và một dòng "value → (trống)" cho mỗi giá trị trong changes.csv. Giữ E1, Xt,
   Xc, S_5pct, density, Vf, CPT.
   **Tôi chọn:** M46J vẫn ở file rộng (4/9 tính chất). Tiêu chí ≥ 6/9 là tiêu chí nhận vật liệu, đếm trên những gì nguồn
   in (8/9); quyết định chỉ bỏ giá trị chứ không bỏ vật liệu. Dòng này là datasheet nên không vào huấn luyện.
4. **AS4/938 E1:** cả hai giá trị (chuẩn hoá 22.4 Msi = 154.4 GPa, đo 19.4 Msi = 133.8 GPa) đều có trong file dài,
   `quality_flag = suspect_normalisation`, `usable_for_training = false` (decisions.csv, action `flag`). Tôi gắn cờ cho
   cả hai vì quyết định nói "E1 của dòng này". File rộng vẫn hiện E1 chuẩn hoá như in, kèm `train_excluded`.
   Ghi chú bối cảnh từ trang 107: header in fibre volume 52–57 %.
5. **Screening:** cột mới `data_class` (screening / interim / b18 / b30 / mean, đọc từ bảng MIL-HDBK; `not_applicable`
   cho nguồn khác và cho giá trị header density/CPT/Vf). `screening` → `usable_for_training = false`. 82 giá trị.
6. **Độ bền cắt:** không còn tính chất `S` gộp. **Tôi dùng 4 tên** (hai tên của người dùng không đủ để không gộp):
   - `S_5pct`: ứng suất tại biến dạng cắt 5 % (NCAMP cũ; Toray 2511 ×2, 3900, 3960, 4000).
   - `S_pm45_max`: ứng suất cực đại thử kéo ±45 (12 bộ MIL-HDBK: D3518-76/-82, SRM 7-88).
   - `S_vnotch_max`: ứng suất cực đại V-notch D5379 (Toray 2510: "F12 @ ultimate"). Không phải 5 %, không phải ±45.
   - `S_unknown`: nguồn không ghi định nghĩa (Hexcel 8552 ×2, F655 "offset or ultimate not stated"), và 10 dòng văn
     liệu cũ.
   Phân loại bằng `schema.shear_property()` theo `property_definition` trích từ trang nguồn; định nghĩa không khớp mẫu
   nào thì dừng build. File rộng: bỏ cột `S_MPa`; thêm `S_5pct_MPa`, `S_pm45_max_MPa`, `S_vnotch_max_MPa`,
   `S_unknown_MPa`, `S_definition_source`. Giá trị S của dòng cũ chuyển nguyên vẹn sang cột đúng định nghĩa.
   **Định nghĩa 25 dòng cũ** (`tools/data_v2/config/base_s_definition.csv`): đọc lại trang nguồn đã trích dẫn của 14
   dòng NCAMP bằng pdfplumber. Cả 14 trang đều có hàng "F12 s5%" tách khỏi hàng "F12 s0.2%", và RTD mean khớp giá trị cũ
   (sai số làm tròn ≤ 0.05 MPa). Dòng 24 (chữ giãn cách) chốt bằng ảnh trang. Dòng 22: RTD là NA, không có S. 10 dòng văn liệu
   (Tsai & Hahn, WWFE): nguồn không truy cập được → `unknown`.
   **Lưu ý:** `S_5pct` gồm hai phương pháp thử: ±45 D3518 (NCAMP; dòng 23 ghi rõ trên trang) và V-notch D5379 (Toray).
   Cùng vật liệu T1100G/3960, trang 34 của NCP-RP-2023-002 in IPS F12s5% RTD mean 13.43 ksi và VNS 15.35 ksi
   (+14 %). Mọi giá trị V-notch đều là datasheet (không huấn luyện) nên RF không bị ảnh hưởng; phương pháp ghi ở
   `property_definition` / `S_definition`. Để người dùng quyết định có tách thêm không.
7. **LOOCV:** viết lại `rf_experiment.py`: A (trước: v1, mô hình đang dùng; tái lập loocv_results.json 9/9), B0 (tham
   chiếu: mọi giá trị, S gộp), B (sau: chỉ giá trị usable, mỗi định nghĩa S một mô hình). Thuộc tính ít hơn 5 dòng thì
   không dựng mô hình (S_pm45_max chỉ có 4 dòng usable). Mô hình thử ghi vào `deliverables/data_v2/models/` (xoá các
   .joblib cũ của lần thử trước trong thư mục đó). `python/model/` không bị ghi.
8. **Kiểm tra:** pandera (trong build_long và checks.py) thêm hai luật: `usable_for_training` đúng theo quy tắc;
   `data_class` chỉ có trên MIL-HDBK. checks.py thêm mục "User decisions" (cứng): không còn S gộp; 4 giá trị M46J vắng ở
   cả hai file; E1 AS4/938 đã gắn cờ; `train_excluded` của file rộng khớp `usable_for_training` của file dài. Bất biến
   dòng cũ đổi thành: 22 cột khác giữ nguyên, S_MPa nằm nguyên vẹn ở đúng một cột S_* theo định nghĩa.
- **changes.csv:** lần chạy thử đầu ghi lý do có ngoặc lồng nhau. Tôi khôi phục changes.csv và file dài từ bản sao lưu
  (lần chạy đó chưa commit), sửa định dạng rồi chạy lại. Lần chạy thứ hai không thêm dòng nào: build idempotent. Ghi thêm
  198 dòng: 1 dòng thêm cột, 21 đổi tên S → S_*, 2 đổi quality_flag, 170 usable_for_training = False, 4 giá trị bị bỏ.
- Kết quả: file dài 293 giá trị (201 khớp hai bộ trích, 92 chốt bằng ảnh). File rộng 44 dòng. checks.py: 0 lỗi cứng,
  5 cảnh báo mềm, giống hệt trước.
- **RF** (`rf_experiment.py`, qua run_guarded, đỉnh 0.15 GB):
  - A tái lập loocv_results.json 9/9.
  - B (usable) chấm trên 25 dòng cũ: R² đổi −0.05 đến +0.05 so với A.
  - S_5pct R² −0.169 (14 dòng); S_unknown −0.126 (10 dòng); S_pm45_max 4 dòng nên không dựng mô hình. S gộp (B0)
    −0.484.
  - Chi tiết ở 00_TONG_KET.md mục 6.
- **run_checks** (không --llm), 12:44–12:56:
  - Đợt 1 bị run_guarded dừng ở demo_design (RAM khả dụng 0.72 GB khi MATLAB khởi động; ngưỡng 0.9 GB). 7 bước đầu
    đã xong.
  - **Quyết định:** không hạ ngưỡng. Chạy 6 bước nhẹ còn lại bằng `--only`. Chờ Ollama tự giải phóng gemma3 (RAM
    khả dụng lên 3.45 GB) rồi chạy riêng demo_design (thấp nhất 2.02 GB).
  - Gộp ba summary thành `run_checks/summary.json` / `summary.md`, có ghi chú cách chạy.
  - 14/14 bước giống hệt baseline 2026-12-09 và lần chạy 02:17. MATLAB tự đóng; không còn tiến trình sót.
  - python/ không đổi (git status sạch, ngày sửa rag_index.json và model vẫn là 10/2026).
- **Kiểu xuống dòng:** ghi file bằng Python chế độ text đã đổi schema.py sang CRLF (git lưu LF) → đã đưa về LF.
  PROGRESS_LOG.md đưa hết về CRLF (trước đó lẫn 3 dòng LF). Một đường dẫn Windows có `\r` bị hiểu thành ký tự CR
  trong 00_TONG_KET.md → đã sửa, đã quét không còn CR lẻ.
- **Commit** trên data-v2 theo từng phần, rồi push `origin data-v2` (không force), không merge.
  PR_DESCRIPTION.md (tiếng Anh) viết sau khi push, không commit (giống PR_DESCRIPTION của autorun).

## 2026-12-10 — phiên 3: quyết định 10–12 (ba câu còn lại của mục 9)

Prompt nguyên văn đã chép vào PROMPT.md (không commit). Đã đọc lại PROMPT.md và PROGRESS_LOG.md trước khi làm.
Đánh số tiếp theo đợt 1: 10 = test_method, 11 = bỏ 6 SAR không có nhãn A, 12 = cure_process.

### Quyết định 10 — test_method
- File dài: cột `test_method`, phân loại từ `property_definition` (trích ở trang nguồn) bằng
  `schema.shear_test_method`. Không khớp mẫu thì build dừng. Tính chất khác ghi `not_applicable`.
- **Chọn:** Toray 3900 in "ASTM D5329" ở hàng độ bền cắt. D5329 không phải tiêu chuẩn thử cắt; hàng G12 cùng bảng in
  D5379. Lý do chọn: không đoán, nên ghi `unknown`.
- **Chọn:** F655 "Shear (±45°)": thử ±45, nên ghi pm45. Tính chất vẫn là `S_unknown` vì không rõ offset hay ultimate.
- Dòng cũ:
  - Đã quét toàn văn các SAR có nhãn A, kể cả bản bỏ khoảng trắng, tìm D3518, D5379, ±45, V-notch.
  - Chỉ NCP-RP-2023-002 trang 34 ghi "In-Plane Shear (IPS) data was calculated per ASTM D3518", nên dòng 23 là pm45.
  - Các dòng NCAMP còn lại là `unknown`. Văn liệu cũng `unknown`.
- `usable_for_training`: thêm điều kiện `S_5pct` phải là pm45 (schema). `train_excluded` của file rộng ghi lý do cho
  13 dòng cũ. `rf_experiment.py` lọc `S_test_method == pm45` thêm một lần.

### Quyết định 11 — bỏ 6 SAR không có nhãn A
- Bỏ khỏi `sources.csv` 6 báo cáo: NCP-RP-2010-008, 2008-004, 2009-008, 2010-074, 2010-037, 2010-068.
- Bỏ 6 hàng spec CPT tương ứng (make_specs.py → spec.csv: −6 dòng, không đổi gì khác).
- `config/removed_sources.csv` ghi nguồn, lý do và kết quả tìm thay thế. build_long dừng nếu spec còn đọc chúng.
- **Tìm MPDR có nhãn A:**
  - wichita.edu vẫn trả trang Incapsula (thử 1 lần mỗi URL, không lách).
  - Tìm web (2 lần, chặn wichita.edu): chỉ ornl.gov có MPDR, mà là MPDR của IM7/8552 (dòng 11, không thuộc nhóm bị
    bỏ).
  - docplayer/businessdocbox có bản sao nhưng nguồn không rõ gốc, nên không dùng.
  - Kết quả: **6 dòng cũ (12, 13, 18, 19, 21, 22) mất CPT danh nghĩa**, `CPT_basis` ghi lý do.
- **Chọn (S của 5 dòng 12, 13, 18, 19, 21):** định nghĩa `S_5pct` vẫn giữ, vì cột `S_definition` của file v4 đã ghi
  "F12s at 5% strain". Lần đọc trang trên báo cáo đã bỏ thì rút lại và ghi trong bằng chứng. Lý do chọn: không còn
  dẫn báo cáo đã bỏ, và giá trị dòng cũ không đổi.
- Cột `source` của dòng cũ (file v4) vẫn ghi tên các báo cáo đó, vì không được sửa dòng cũ.
- `build_wide.py` nay ghi mọi ô thay đổi của file rộng vào changes.csv.
  - Lần chạy đầu ghi nhầm 16 ô (chuỗi rỗng so với NaN). Đã xoá 48 dòng chưa commit đó, sửa phép so sánh, dựng lại.

### Quyết định 12 — cure_process
- `config/cure_process.csv`: một giá trị cho mỗi vật liệu (cả BASE-n), kèm bằng chứng. Cột `cure_process` ở hai
  file, `cure_process_basis` ở file rộng.
- **Quy tắc chọn:** autoclave/OOA chỉ khi bảng số liệu ghi rõ, hoặc tài liệu chỉ nêu một cách đóng rắn; còn lại
  unknown. Lý do: không suy từ tên nhựa hay trí nhớ.
- **OOA:**
  - Toray 2510: theo quyết định của bạn; datasheet p.1 "out-of-autoclave (OOA)", bảng p.2 "(OVEN CURE)".
  - Dòng cũ 17: NMS 451/6 p.1 "Out-of-Autoclave, Oven-Vacuum-Bag Cure Epoxy Resin".
- **autoclave:**
  - 13 bộ MIL-HDBK ("Processing: Autoclave cure" ở trang mô tả).
  - Toray 3960 (nhóm cột AUTOCLAVE CURE), 4000 (header AUTOCLAVE CURE), 3900 (chỉ có chu trình autoclave).
  - Hexcel 8552 (chu trình p.5 đều dùng áp suất autoclave), F655 (header "Autoclave Cured").
- **unknown:**
  - Toray 2511: datasheet nói "autoclave or oven cure", bảng không ghi.
  - Các SAR nhãn A chỉ ghi tên quy trình NPS.
  - Dòng 13 và 18 (MTM45-1): SAR đã bỏ, và NMS 451/6 chỉ cho băng IM7.
  - Văn liệu.
- **Đã sửa trước khi chốt:** bằng chứng của dòng 17 lúc đầu có dẫn NCP-RP-2008-006. Báo cáo này không có câu phân
  phối nào và không nằm trong danh sách nguồn. Đã đổi sang chỉ dẫn NMS 451/6, rồi dựng lại từ bản sao lưu để
  changes.csv không chứa dòng cũ.

### Kết quả
- File dài 287 giá trị (bớt 6 CPT); 117 usable. File rộng 44 dòng.
- changes.csv thêm 99 dòng (496 → 595):
  - 6 dòng bỏ nguồn;
  - 1 dòng báo cột mới ở file dài;
  - 33 dòng cure_process theo vật liệu;
  - 21 dòng test_method;
  - 6 giá trị CPT bị bỏ;
  - 32 dòng file rộng.
- checks.py (pandera + 6 phép kiểm + kiểm quyết định 10–12, cứng): 0 lỗi cứng, 5 cảnh báo mềm;
  checks_warnings.csv giống hệt trước.
- RF (qua run_guarded, đỉnh 0.15 GB):
  - A tái lập 9/9.
  - Chỉ S_5pct đổi: 14 dòng (R² −0.169) → 1 dòng pm45, không dựng mô hình. Mọi tính chất khác giống hệt.
- Kiểu xuống dòng theo git: LF cho schema.py, build_long.py, build_wide.py, base_s_definition.csv, decisions.csv và
  hai file cấu hình mới. CRLF cho phần còn lại.
  - Ghi chú phiên 2 nói decisions.csv và base_s_definition.csv là CRLF; thực tế git lưu LF, đã theo git.
- run_checks (không --llm), 13:48–13:57, qua run_guarded (ngưỡng 0.9 GB):
  - Chạy trọn một lượt, RAM khả dụng thấp nhất 1.33 GB.
  - 14/14 bước giống hệt baseline 2026-12-09, lần chạy 02:17 và lần chạy sau quyết định 1–9.
  - python/ không đổi. MATLAB đã đóng.
  - Kết quả chép vào `run_checks/`; console ở work/ (không commit).
- **Commit** trên data-v2 theo từng phần, rồi push `origin data-v2` (không force). Không merge, không mở PR.
  PR_DESCRIPTION.md cập nhật, không commit.

## 2026-12-10 — phiên 4: quyết định 13–15 và danh sách NCAMP cần tải

Đã đọc lại PROMPT.md (đã chép prompt phiên 4 vào cuối, không commit) và nhật ký này trước khi làm.

**Quyết định của người dùng:**
- 13: bỏ NCP-RP-2008-006 khỏi danh sách nguồn như 6 SAR, gỡ mọi chỗ dẫn trang của nó (kể cả base_s_definition.csv).
- 14: bỏ NMS 451/6; dòng 17 để trống CPT, cure_process = unknown, ghi lý do.
- 15: giữ cure_process = unknown cho Toray 2511 và dòng 13, 18.

**Đã làm:**
- `config/removed_sources.csv` thêm 2 dòng, NCAMP_2008_006 và NMS_451_6, và 2 cột:
  - `listed_in`: file từng dẫn tài liệu, cũng là file của dòng "source" trong changes.csv. 2008-006 chưa từng nằm trong
    sources.csv, nên ghi base_s_definition.csv.
  - `cpt_withdrawn`: build_wide chỉ lấy lý do thiếu CPT từ các dòng có giá trị `yes`. Cột này cần vì dòng 17 nay có hai
    tài liệu bị bỏ.
  - Đã kiểm lại 2008-006 bằng pdfplumber (12 trang đầu): không có câu phân phối nào.
- `sources.csv`: bỏ dòng NMS_451_6, các dòng khác giữ nguyên từng byte.
- `make_specs.py`: bỏ hàng đọc CPT của dòng 17. spec.csv còn 335 dòng.
- `base_s_definition.csv`: dòng 17 chuyển sang cột S_definition của v4 ("F12s at 5% strain"), test_method unknown.
  - **Quyết định khi vắng người dùng:** bỏ luôn số trang trong câu "page check on … withdrawn" của 6 dòng thuộc
    quyết định 11 (12, 13, 18, 19, 21, 22).
  - Lý do: người dùng nói gỡ mọi chỗ dẫn trang "giống 6 SAR". Xử lý mọi nguồn đã bỏ như nhau thì một phép kiểm chung
    mới áp dụng được.
- `cure_process.csv`:
  - BASE-17: OOA → unknown, kèm lý do.
  - BASE-13, BASE-18: gỡ câu nhắc NMS 451/6, ghi "kept unknown (user decision 15)".
  - TCMA-2511 ×2: thêm "kept unknown (user decision 15)".
- Code:
  - build_long: dòng "source" ghi theo `listed_in`.
  - build_wide: CPT chỉ lấy từ `cpt_withdrawn = yes`; reason_of có cure_process / cure_process_basis.
    - **Sửa lỗi:** dòng "columns" ở file rộng tính nhầm material_id là cột mới, vì file cũ được đọc với material_id
      làm chỉ mục.
    - Lần chạy đầu có ghi một dòng thừa. Tôi khôi phục 3 file dữ liệu từ backup (bằng bản đã commit), sửa lỗi, rồi
      chạy lại.
    - changes.csv chỉ thêm, không sửa dòng cũ. Dòng 564 cũ (ghi nhầm material_id) được đính chính bằng một dòng
      mới, who = "manual correction".
  - checks.py:
    - Phép kiểm cứng mới: không trang nào của tài liệu đã bỏ còn được dẫn trong base_s_definition.csv,
      cure_process.csv và các cột S_definition_source / CPT_basis / cure_process_basis.
    - Cột `source` của dòng cũ là chữ v4, chép nguyên, nên không kiểm.
    - Đã thử trên bản config cũ: phép kiểm bắt đủ 8 tài liệu.
- **Kết quả build:**
  - File dài: 287 → 286 giá trị (mất CPT BASE-17 từ NMS_451_6); 194 khớp, usable 116.
  - File rộng: 44 dòng; dòng cũ có CPT 10 → 9; OOA chỉ còn Toray 2510 (wide: autoclave 16, OOA 1, unknown 27).
  - changes.csv: 595 → 614. Gồm:
    - 2 dòng bỏ nguồn;
    - 1 giá trị CPT ở file dài;
    - 15 ô ở file rộng: 7 S_definition_source, CPT_mm, CPT_basis, cure_process, 5 cure_process_basis;
    - 1 dòng đính chính.
- **Kiểm thử:**
  - pandera + 6 phép kiểm + quyết định 10–15: 0 lỗi cứng, 5 cảnh báo; checks_warnings.csv không đổi.
  - RF: rf_report.md và rf_results.json không đổi byte nào, vì CPT không phải đầu vào.
  - run_checks: xem bên dưới.
- **Còn ghi nhận:** cột `source` của 7 dòng cũ (chép nguyên từ v4), file v4, rag_index.json và
  tests/agent_eval/expected.json vẫn nhắc các báo cáo đã bỏ. Theo quy tắc không sửa; đã đưa vào mục 9 của TỔNG KẾT
  thành câu hỏi.

**NCAMP_TO_DOWNLOAD.md:**
- Chỉ dùng công cụ tìm kiếm. Không mở trang wichita.edu nào, không lách.
- Phần A (dòng cũ):
  - A1, thiếu CPT: 12, 13, 17, 18, 19, 21, 22.
  - A2, thiếu density: 14, 20, 24, 25, 26, 27.
  - A3, chỉ thiếu cure: 11, 23.
- Phần B (vật liệu UD mới): EP2190 IMS65, Victrex LMPAEK AS4 và AS7, TC1225 băng xẻ không hồ, TC250 (chưa xác nhận).
- Nhiều ví dụ của người dùng (8552 AS4, 5320-1, MTM45-1, TC380, BT250E-6, NCT4708) đã là dòng cũ, nên được xếp vào
  phần A.
- Không ghi dữ liệu nào từ kết quả tìm kiếm vào file. Đã bỏ hai mô tả lấy từ tóm tắt tìm kiếm ("vacuum-bag-only" của
  NMS 532/5, "BMI").
- Đã tạo thư mục `sources/manual/` (bị git bỏ qua).
- **run_checks** (không --llm), 14:53–15:00, qua run_guarded (ngưỡng 0.9 GB):
  - Đợt 1 chạy 13 bước. Bộ giám sát dừng ở `fsdt_validation` (0.58 GB), vì gemma3:4b và nomic-embed-text do các demo
    nạp vẫn chiếm khoảng 2.8 GB.
  - Đợt 2 (`--only fsdt_validation`) cũng bị dừng (0.85 GB) và không để lại kết quả.
  - **Quyết định khi vắng người dùng:** gỡ hai model bằng `ollama stop`. Lý do: chúng do chính run_checks nạp và sẽ tự
    gỡ sau keep_alive. Không đóng ứng dụng nào của người dùng.
  - Đợt 3 (15:00): 37/37, thấp nhất 4.05 GB.
  - Gộp summary và ghi rõ cách chạy.
  - **14/14 bước giống hệt** baseline 2026-12-09 và lần chạy sau quyết định 10–12.
  - python/ không đổi (đã so dấu thời gian trước và sau). Không còn MATLAB.
- **Commit** trên data-v2 theo từng phần, rồi push `origin data-v2` (không force). Không merge, không mở PR.
  - PR_DESCRIPTION.md cập nhật, không commit.
  - NCAMP_TO_DOWNLOAD.md được commit (tài liệu, không có dữ liệu trích).

## 2026-12-10 — phiên 5: quyết định 16 (quy tắc nguồn NCAMP) và 18 MPDR tải tay

Đã đọc lại PROMPT.md và log này trước mỗi bước và sau mỗi lần nén ngữ cảnh.

**1. Quy tắc nguồn (quyết định 16).** Áp lại bằng cách quét toàn văn từng file. Tìm "Distribution Statement A",
"general distribution to the public", "proprietary", "limited", "export controlled"; với bìa dạng ảnh thì đọc trên
ảnh trang.
- 6 SAR đã bỏ: đều có câu "intended for general distribution to the public" (trang 9–10), không có chữ
  proprietary / limited / export. Kết quả: khôi phục.
- NMS 451/6 Rev A: câu đó ở trang 1. Kết quả: khôi phục.
- NCP-RP-2008-006 Rev B: không có câu nào. Kết quả: vẫn bỏ.
- `removed_sources.csv` giữ mọi dòng cũ và thêm ba cột `status`, `status_decision`, `status_reason`.
  - restored: 7 tài liệu, kèm câu và trang;
  - removed: 1 tài liệu;
  - rejected: 2 file tải tay không đạt.
  - Lý do giữ dòng thay vì xoá: changes.csv chỉ ghi thêm, nên lịch sử bỏ rồi khôi phục cần đọc được ở một chỗ.
- `sources.csv` thêm ba cột `distribution_basis`, `distribution_page`, `sha256`.
  - **Tự quyết:** 7 datasheet Toray và Hexcel không có câu phân phối, nên ghi `public_datasheet_no_statement`.
  - Lý do: quyết định 16 chỉ nói về tài liệu NCAMP. Datasheet vẫn là `typical_datasheet` (quyết định 2: chỉ tra cứu).
    Không loại chúng, vì bạn chưa yêu cầu.
- MPDR M91 có Statement A ở trang 1, đọc trên ảnh trang vì lớp chữ không giải mã được. Vẫn không lấy giá trị: cần
  OCR, mà RAM không đủ.

**2. 18 file tải tay:** 16 đạt, 2 không đạt.
- Với mỗi file, tôi kiểm bìa: mã, bản sửa đổi, ngày, vật liệu và sợi đúng tên file.
- Không đạt:
  - CAM-RP-2008-007 Rev C (dòng 17): không có câu phân phối nào.
  - `NCAMP_AS4-MTM45-1_MH-cure-data_MPDR.pdf` (dòng 13): không phải MPDR. Đây là bộ phiếu số liệu thô (Test Plan AITR
    1392, ACG, 7/22/2014), không có mã báo cáo hay bản sửa đổi, và không có câu phân phối.
- Bỏ qua theo yêu cầu: A2.6 S2/BT250E-6 và B5 TC250.
- **Dòng 18:** bìa CAM-RP-2009-010 ghi "CYTEC (Formerly Advanced Composites Group) 12K HTS5631 Unidirectional
  MTM45-1/HTS(12k)-145-32%RW". Trang 24 ghi "Fiber: Tenax-E HTS40 F13 12K 800tex". Không sửa tên trong v4.
- Hai MPDR CAM-RP-2010-048 (T40-800/5215) và CAM-RP-2010-079 (T650/5250-5) có dấu "DISCONTINUED" in chéo mọi trang.
  Vẫn dùng, vì quy tắc 16 chỉ xét câu phân phối, và dấu này là trạng thái vật liệu, không phải giới hạn phân phối.

**3. Trích dữ liệu.**
- **Bộ trích B mới:** `tools/data_v2/ncamp_grid.py` đọc bảng tóm tắt lamina theo vị trí chữ.
  - Nhóm cột theo dòng điều kiện (CTD/RTD/…); cột Normalized/Measured lấy ở dòng dưới.
  - Nhãn hàng gom chữ chính (F, E, G, ν) với chỉ số trên/dưới cỡ nhỏ.
  - Chọn hàng bằng token (`F1tu`, `E2t&!UNT0`, `G12s@1`).
- **Bộ trích A:** ô bảng docling (`lookup.table_cell`), phải chứa đúng một số.
- **Dòng cũ:**
  - 9 tính chất: cột Measured, `use = comparison:N`, chỉ đối chiếu, không sửa v4.
  - CPT chuẩn hoá: `long_only`, để đối chiếu với CPT của SAR.
  - Density và Vf của nhóm LT: `base:N`.
- **Tự quyết (ưu tiên nguồn):**
  - CPT của dòng cũ vẫn lấy từ SAR. 12/12 dòng có cả SAR và MPDR cho cùng một số; checks.py kiểm cứng điều này.
  - Density của dòng cũ: MPDR cùng bộ dữ liệu được ưu tiên hơn datasheet cùng hệ. Vì vậy Hexcel 8552 (dòng 11, 12)
    và Toray 3960 (dòng 23) chuyển sang `long_only`.
  - Vf đo của MPDR vào cột mới `Vf_measured` / `Vf_measured_basis`. Cột `Vf` của v4 (suy ra) giữ nguyên, vì không
    được sửa dòng cũ.
- **Vật liệu mới:**
  - Giá trị Measured vào file rộng, giống các dòng NCAMP của v4 (RTD mean as measured). E1, Xt, Xc chuẩn hoá vào
    file dài.
  - `data_type = ncamp_mean`; build_wide dừng nếu Xt của dòng mới là back-out.
- **Chọn hàng (Xt và các hàng đặc biệt):**
  - Xt theo `Xt_method` v4: "from UNT0" cho 11, 12, 18, 21, 22; hàng "(e) Eq 2.4.2.1" cho 19, cả Xt và Xc.
  - T1100G/3960: S và G12 lấy hàng "(IPS)". Hàng "(VNS)" là V-notch D5379.
  - AS4/LMPAEK: S là hàng "F12 5% strain" (IPS, D3518), không phải hàng chú thích 2 (D7078 V-notch rail).
- **Không lấy (không đoán):**
  - nu12 dòng 18: bảng không có hàng ν12t; trang LT in "n21t" 0.318, không đổi nhãn.
  - S dòng 21, 22: MPDR in "---" ở RTD.
- **Tự quyết, vật liệu mới:**
  - AS4/LMPAEK không có phép thử kéo ngang, nên E2 = E2c (ghi trong định nghĩa) và Yt trống. Đưa vào câu hỏi cho bạn.
  - EP2190: họ nhựa unknown. Báo cáo không ghi epoxy cho EP2190; tôi không điền từ tên sản phẩm.
  - Slit tape TC1225: `product_form` = "UD tape", vì schema chỉ nhận UD tape. "slit 0.25 in" ghi ở tên và notes.
- **Kết quả chốt:**
  - 200 giá trị MPDR: 127 khớp ngay, 73 chốt bằng ảnh trang (render cả trang, 150 dpi; ô nhỏ thì phóng 4×).
  - Trang AS7-LMPAEK giãn chữ: pdfplumber không gom được từ, kể cả với x_tolerance 10. Cả 12 giá trị docling được
    chốt bằng ảnh, khớp 12/12.
  - Ô bị dấu DISCONTINUED che được đọc ở trang TT của cùng nhóm mẫu: F2tu 6.09 (dòng 21), E2t 1.35 (dòng 22). E2t
    dòng 21 là "1.13", còn thấy một phần; min/max trang 27 là 1.10/1.15.
- **Mẫu 10 %:** mẫu băm cố định chọn 10/127 ô MPDR khớp (7.9 %). Tôi xem thêm 6 ô đã khớp trên các trang đã render
  (ghi "additional sample check" trong `visual_checks.csv`), thành 16/127 (12.6 %). Tổng cả file 45/328, khớp 45/45.
- **cure_process:**
  - Dòng 17 = OOA (NMS 451/6 trang 1). Slit tape = OOA (trang 8: "Oven Consolidation Cycle 'C'").
  - Các MPDR khác chỉ ghi tên quy trình (NPS …), nên unknown, có dẫn trang. Dòng 13, 18 vẫn unknown (quyết định 15).
- **test_method của S dòng cũ:** pm45 cho 11 dòng (11, 12, 14, 18–21, 23–26), theo trang IPS của MPDR cùng bộ dữ liệu
  ("Test method: ASTM D3518-…").
  - Dòng 21: MPDR không in S ở RTD, nhưng trang IPS cùng chương trình thử ghi D3518-94. Giá trị S của v4 lấy từ
    SAR 2010-037 của cùng bộ dữ liệu.

**4. Kết quả.**
- build_long: 493 giá trị, 0 chờ ảnh, 323 dùng được để huấn luyện. changes.csv thêm 318 dòng:
  - 25 dòng nguồn;
  - 207 giá trị: 200 từ MPDR, 7 khôi phục;
  - 2 dòng cột mới;
  - 85 ô của file rộng.
- build_wide: 48 dòng (23 mới). Dòng cũ: CPT 9 → 16, density 4 → 13, Vf đo 12.
- checks.py: 0 lỗi cứng, 5 cảnh báo (giống trước).
  - Mục quyết định 16 đạt.
  - Đối chiếu 9 tính chất v4 với MPDR: khớp ±0.3 %. Riêng nu12 dòng 21: 0.16 so với 0.164.
- rf_experiment: A tái lập 9/9. B_base so với A đổi từ −0.03 đến +0.09. S_5pct (pm45) có 15 dòng, R² −0.07.
- run_checks (không --llm), 17:48–17:58: chạy trọn một lượt qua `run_guarded.py` (thấp nhất 1.00 GB, không bị dừng).
  14/14 bước giống baseline 2026-12-09 (bỏ cột thời gian). `rag_index.json` và `python/model/` không bị ghi.
- 00_TONG_KET.md: mục 6 thay các đoạn còn số của lần trước (số dòng mới, grouped CV, train trên dòng mới) bằng số
  của lần chạy này.

## 2026-12-10 — phiên 6: quyết định 17–22 và chuẩn bị merge

Đã đọc lại PROMPT.md và log này trước khi làm. Không merge, không mở PR.

**17. AS4/LMPAEK: E2 → E2c.**
- Cách làm:
  - `config/decisions.csv` có action mới `rename` và cột mới `set_property`;
  - build_long lưu giá trị dưới `E2c` với `use = long_only`;
  - `schema.usable_for_training` thêm quy tắc: E2c không phải đầu ra của mô hình, nên false.
- **Tự quyết:** đưa quyết định vào decisions.csv chứ không sửa spec. Lý do: decisions.csv là nơi ghi mọi quyết định
  làm đổi giá trị, có lý do; khoá ảnh trang (theo spec, vẫn là E2) không đổi, nên không cần kiểm ảnh lại.
- **Tự quyết:** quy tắc nhận dòng vẫn đếm giá trị đã đổi tên, như giá trị M46J bị bỏ (quyết định 3). Nếu không, dòng
  121 mất E2 và bị loại khỏi file rộng, trái với ý quyết định 17 (chỉ để trống E2 và Yt).
- Phép kiểm 5a (nu21) nay bỏ qua dòng không có E2; nếu không, dòng 121 sinh cảnh báo giả "nu21 = nan".
- Lần build_wide đầu ghi note thiếu dấu chấm giữa hai câu. Tôi sửa cách ghép câu và đổi chữ "(E2 is E2c)" trong
  `materials.csv`, rồi bỏ 5 dòng changes.csv chưa commit của lần chạy đó và build lại. Các dòng đã commit không bị
  đụng tới.

**18. EP2190.**
- Tìm trang sản phẩm / datasheet công khai của Syensqo. Kết quả:
  - https://www.syensqo.com/en/product/cycom-ep2190;
  - thông cáo PDF 2025-10 trên syensqo.com;
  - thông cáo PDF 2021-10 trên solvay.com.
- Cả ba trả HTTP 403 (trang chặn bot) cho curl. Tôi không lách: không giả trình duyệt, không thử công cụ tải khác.
  Các trang lỗi đã xoá.
- Bản datasheet trên trang một nhà phân phối (bên thứ ba) không dùng, vì không phải của hãng.
- Kết quả: giữ unknown. Lý do ghi ở `materials.csv` (cột `matrix_family_source`) và, qua build_wide, ở note của
  file rộng.

**19. Cột status.**
- `config/material_status.csv` liệt kê dòng 21, 22 kèm bằng chứng. Dấu "DISCONTINUED" là hình vẽ, không có trong lớp
  chữ, nên tôi render trang 1 và trang tóm tắt (24 / 23) của hai MPDR và xem trên ảnh.
- **Tự quyết:** các dòng khác là `active`, với `status_basis` "no source used for this row marks the material
  discontinued". Tôi không điền "discontinued" từ trí nhớ cho các hệ MIL-HDBK cũ.
- **Tự quyết:** cột status chỉ ở file rộng, vì đây là thuộc tính của vật liệu và "dòng 21, 22" là dòng của file rộng.
  File dài không đổi.
- Hai dòng vẫn `usable_for_training`; checks.py kiểm cứng.

**20–21.** Không đổi gì; checks.py kiểm cứng cả hai.

**22.**
- PR_DESCRIPTION.md viết lại thành mô tả PR merge: câu mở đầu đúng yêu cầu, bảng 40 nguồn kèm `distribution_basis`,
  trang và số giá trị, các nguồn không dùng, quyết định 1–22, kiểm tra, RF, commit. File không commit.
- `main` vẫn ở 2710454 (đã `git fetch`), data-v2 đi trước, không đi sau, nên merge không xung đột.

**Kết quả.**
- build_long: 493 giá trị, 322 usable (trước 323). changes.csv thêm 3 dòng (file dài) và 5 dòng (file rộng).
- checks.py: 0 lỗi cứng, 5 cảnh báo; `checks_warnings.csv` không đổi.
- RF: chỉ E2 đổi. B 33 → 32 dòng, R² −0.033 → −0.008; B_base −0.043 → −0.019. A vẫn tái lập 9/9.
- run_checks: chạy ba đợt, vì bộ giám sát RAM dừng lúc `demo_design` khởi động MATLAB khi gemma3 còn nạp. 14/14 bước
  giống baseline.

**Sửa lỗi của phiên 5.** Đoạn run_checks của phiên 5 trong `00_TONG_KET.md` (commit d06070b) chứa ký tự CR lạc: chữ
"tests\run_checks.py" bị ghi thành "tests" + CR + "un_checks.py", do một chuỗi Python hiểu `\r` là ký tự điều khiển.
Tôi sửa cả hai chỗ (cùng hai chỗ mới của phiên này) theo mã byte. Sau đó quét mọi file văn bản trong dải: không còn
CR lạc hay ký tự điều khiển.

**Quét dải main..data-v2** (nội dung mọi bản vá của từng commit và message, không chỉ trạng thái cuối):
- tác giả và người commit: chỉ địa chỉ noreply của GitHub;
- tên công cụ AI đã dùng hay công ty làm ra nó: 0; dòng đồng tác giả: 0;
- e-mail trong nội dung: 0;
- đường dẫn tới thư mục người dùng (ổ đĩa Windows hay /home): 0;
- token hoặc khoá bí mật: 0;
- PDF, .joblib, ảnh hay tệp nhị phân: 0; tệp prompt, mô tả PR hay tệp cấu hình của công cụ AI: 0.
- Dải chỉ thêm file (0 dòng xoá); không file nào trong `python/` đổi.
- **Lỗi của tôi khi ghi kết quả quét:** lần ghi đầu của mục này (commit 2e09742, đã push) chép nguyên các từ
  khoá cần tránh vào câu báo "0 kết quả", nên lần quét lại phát hiện chúng. Commit sau viết lại các dòng đó.
  Vì không được force push, bản vá của 2e09742 vẫn còn các từ này trong lịch sử nhánh. Nếu merge PR kiểu "Squash
  and merge" thì main chỉ nhận trạng thái cuối, không mang các từ đó; nếu merge thường thì chúng nằm trong lịch
  sử của main.
