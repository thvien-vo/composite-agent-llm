# figures_v3: nhật ký tiến độ và quyết định

Nhánh `autorun-20261209`, không push. Người dùng vắng mặt: mọi lựa chọn tự quyết được ghi ở đây kèm lý do.

## 09/12/2026

### Chuẩn bị
- 19:10: việc ghi công CS-DSG3 đã xong (commit 94cbfe5, run_checks 14/14 giống lần trước). Bắt đầu figures_v3.
- PROMPT.md lưu nguyên văn. `.git/info/exclude` thêm: `deliverables/figures_v3/PROMPT.md`, `*.pdf`, `*.png`, `_*`
  (đầu ra cục bộ, không commit), như cách đã làm với `autorun_20261209/PROMPT.md`.
- **Quyết định:** các tệp ghi chú `REFERENCE_NOTES.md`, `QA_F#.md`, `PROGRESS_LOG.md` sẽ được commit (như báo cáo của
  autorun_20261209); chỉ PDF, PNG 600 dpi, PROMPT.md và tệp tạm `_*` không commit. Lý do: prompt chỉ cấm commit
  PDF/PNG 600 dpi và PROMPT.md; các ghi chú là bằng chứng của vòng kiểm tra.
- Bước 0: đã xem 17 ảnh mẫu (GIF ByteByteGo 90 khung: xem khung cuối). Ghi chú ở `REFERENCE_NOTES.md`.
- `docs/figures/FIGURE_STYLE.md`: cắt nguyên văn từ PROMPT.md (từ "# FIGURE_STYLE.md" đến hết mục 7).

### Công cụ
- venv_fig: đã có pymupdf 2.0, SciencePlots 2.2.2, matplotlib 3.11.2; cài thêm `playwright` + Chromium
  (`python -m playwright install chromium`). Không đụng venv demo.
- `tools/figures/`: `npm install` 8 bộ icon iconify + katex. `node_modules` sẽ thêm vào `.gitignore`.
- **Giấy phép đọc từ `info.json` của từng bộ (SPDX):** fluent-emoji-flat MIT, fluent-emoji MIT, noto Apache-2.0,
  streamline-color CC-BY-4.0, logos CC0-1.0, skill-icons MIT, tabler MIT, flat-color-icons MIT.
- **Quyết định: KHÔNG dùng flat-color-icons.** Tác giả trong `info.json` là Icons8; prompt cấm Icons8 dù giấy phép
  là MIT.
- **Robot 3D:** tải `microsoft/fluentui-emoji/assets/Robot/3D/robot_3d.png`: 256 × 256 px → 406 dpi ở 16 mm, 325 dpi
  ở 20 mm, 296 dpi ở 22 mm: < 600 dpi. **Quyết định:** dùng `fluent-emoji:robot` (vector, MIT) cho robot "anh hùng".
- **Logo:** `logos:python`, `logos:ollama`, `logos:hugging-face-icon` (CC0, bộ gilbarbara/logos). Bộ logos không có
  MATLAB → dùng `skill-icons:matlab-light` (MIT): logo MATLAB gốc trên ô vuông bo góc của bộ skill-icons; không đổi
  màu, không kéo méo.
- **Dữ liệu poster** (`D:\poster_images_CompositeAgent\data`, ngoài repo): GA C7 seed 0, PCA embedding, cây RF số 0,
  LOOCV E1. **Quyết định:** chép các JSON cần dùng vào `docs/figures/src/data/` để mọi số trong hình truy được tới
  một tệp trong repo; ghi cách tạo trong SOURCES.md.

### Hệ thống dựng hình (19:35–20:20)
- `docs/figures/src/schem.py` (dựng SVG theo mm, ghi lại mọi khối / vùng / mũi tên / màu / nguồn để kiểm tra),
  `render_v3.py` (Playwright → PDF; PyMuPDF → PNG 600 dpi và PNG 200 dpi cho README), `qa_v3.py` (10 mục).
- Thử nghiệm: phông Arial, Consolas, KaTeX đều nhúng dạng TrueType (Type0), không có Type 3. Chromium cho trang rộng
  497,0 pt (17,5 cm = 496,06 pt; trong dung sai ± 2 pt).
- **Quyết định:** dấu đạt / không đạt dùng `fluent-emoji-flat:check-mark-button` / `cross-mark` (biểu tượng, giữ
  nguyên màu). Lý do: bảng màu chỉ có một màu xanh lá (#009E73, nghĩa "dữ liệu"); biểu tượng ✓ / ✗ có màu riêng nên
  không lẫn với màu vùng dữ liệu. Mục 3 (quét màu) bỏ qua phần vẽ của icon và logo (chèn nguyên bản), như logo.
- **Quyết định:** chấp nhận cả các sắc độ (tint) của 5 màu chính khi quét màu (ví dụ thang màu contour), vì chúng
  cùng sắc với màu trong bảng.
- KaTeX đặt các ký tự rộng 0 (U+200B) cỡ 0,75 pt để căn chỉnh; mục 2 bỏ qua các ký tự vô hình này.

### F1 (20:20–20:45)
- Câu yêu cầu thật: ví dụ Design của README. Không tệp nào trong repo lưu JSON thô của LLM cho câu này
  → chạy `docs/figures/src/data_f1_read.py` (design.parse_design, Ollama gemma3:4b, seed 42, 1 lần gọi, không gọi HF)
  → `data/f1_read.json`. Hình dùng 5 dòng trích (bỏ các khoá giá trị 0 / rỗng).
- Bố cục: ① Request là dải ngang trên cùng (câu yêu cầu dài 77 mm ở 7 pt, chỉ vừa một dòng khi dải rộng); ②③④ bên
  dưới, đọc trái → phải; dải so sánh ở đáy.
- **Quyết định màu vùng:** ① xanh dương (giao tiếp với agent), ② tím (router Python + Python kiểm JSON của LLM:
  `design.parse_design` "LLM copies the request -> Python checks it"), ③ cam (tính toán cơ học), ④ tím (guardrail).
- Dải so sánh: tên vật liệu không có trong CSDL, 12/39 → 39/39 (gemma3:4b, Việc 2). "LLM alone" = rag.py ở eb05e41,
  khi LLM tự quyết có đưa số hay không.
- QA: 9/10 tự động (mục 9 chờ dòng ghi công trong README); xem `QA_F1_overview.md`.

### F2 (20:45–21:15)
- Luật thật: `router.classify` (thứ tự plate → mâu thuẫn → analysis → design → question → lời lẽ yếu + tải → LLM).
- **Quyết định:** quy tắc vẽ thành 5 "tag" trong một khối Router (như danh sách công cụ của Trae Agent) thay vì 5 khối
  riêng; lý do: tối đa 5 khối mỗi vùng. Nhãn trên mũi tên = lý do router ghi cho một câu thật của bộ đo Việc 7
  (H03, H10, Q06, H04, E13), không tự đặt.
- Bảng route: expected × route của 85 câu (run_ollama_1 và run_hf_1 giống hệt), 82 trên đường chéo. Vẽ thành bảng
  (không phải biểu đồ matplotlib) vì vùng chỉ còn 22 mm chiều cao.
- QA: 9/10 tự động (mục 9 chờ README).

### F3 (21:15–21:50)
- Số thật: rag_scores.json (1.207 / 0.906 / 0.657 = cosine + điểm tên), rag_embedding.json (PCA 16.8 % / 12.4 %),
  ghi chú [N] của rag.py dòng 555, câu trả lời A1 của after.jsonl (3/3 lượt, không có số).
- **Quyết định:** dải so sánh dùng bảng của 02_rag_no_guess.md cho cả hai LLM (gemma3:4b 12/39 → 39/39,
  gpt-oss-120b 12/13 → 13/13) thay vì chỉ gemma3; lý do: prompt đòi "before/after cho gemma3:4b và gpt-oss-120b".
- Sửa builder: `quote()` báo lỗi khi chữ dài hơn khung; logo trong khối bố cục "top" đặt cạnh icon, không đè lên.
- QA: 9/10 tự động (mục 9 chờ README).

### F4 (21:50–22:30)
- Câu sai thật "…1.6988, which is less than the required safety factor of 1.5" (log demo 30/10, gemma3:4b, đã hiện
  cho người dùng vì guardrail cũ chưa có luật so sánh); log thật của câu A13 (bộ đo Việc 7: sai so sánh → thử lại →
  câu Python); đếm nguồn lời giải thích (tables.md, 69 câu); bảng luật so sánh của Việc 3.
- **Quyết định:** không dùng câu "2.937 … load" vì câu gốc của LLM không được lưu (chỉ có lý do); dùng log A13 vì nó
  cho thấy đủ đường retry → thất bại lần hai → câu Python.
- QA: 9/10 tự động (mục 9 chờ README).

### F5 (22:30–23:15)
- Số thật: final/demo_design.txt (tìm chính xác 1,6 s, MATLAB PASS 2,5e-15, Ritz 1,699 / 1,698, QI 32 lớp, ít hơn
  25 %), laminate_buckling.json (λ 1,70 và QI-24 1,32), buckling_modes.npz, ga_C7_t0125_N24_seed0.json.
- **Quyết định:** phát biểu toán "min N hoặc max λ, s.t. RF ≥ 1,5, λ ≥ 1,5" theo bảng của 04_max_stiffness.md (bảng
  này ghi phát biểu "tấm cứng nhất" còn chờ thầy duyệt; ghi chú này nằm trong nguồn hình). Đồ thị GA là ca C7 (bài
  toán của GA), không phải bài demo (tìm chính xác xong trong 1,6 s); tiêu đề đồ thị ghi rõ "case C7".
- Dạng oằn vẽ 3D bằng matplotlib, màu = sắc độ cam (nằm trên đường trắng → #D55E00 nên qua được kiểm tra bảng màu).
- QA: 9/10 tự động (mục 9 chờ README).

### F6 (23:15–23:50)
- Số thật: rf_data.json (300 cây, độ sâu 4, Vf mặc định CFRP 0,589), cây thật đầu tiên của rừng E1 (rf_E1_tree0.json),
  4 dòng CSV, log câu A07 (E1 = 140,5 GPa), ML_WARNING của design.py, loocv_results.json (E1 R² 0,44, MAE 21,3 GPa so
  với 33,3 GPa khi đoán bằng trung bình).
- **Quyết định:** prompt ghi "thanh R² chỉ E1, G12, Xt > 0", nhưng loocv_results.json có 5 tính chất R² > 0 (thêm Yt
  0,035, Yc 0,128) và 4 tính chất < 0. Vẽ đủ 9 thanh (âm tô xám) để không giấu số nào; chữ cạnh hình nói E1, G12, Xt
  là ba tính chất đạt R² ≈ 0,3–0,44.
- QA: 9/10 tự động (mục 9 chờ README).

### F7 (23:50–00:30)
- Số thật: fsdt.py (u = u0 + z φx, K_SHEAR = 5/6), fsdt_plate.json/.npz (ví dụ a/h = 25, 20 349 ẩn, w_max 1,823 mm,
  +4,5 % so với CLT), fsdt_validation.json (60/60, hội tụ lưới ở a/h = 10, giới hạn CLT), plate.py (a/h < 20: cắt
  ngang đáng kể).
- **Quyết định:** dùng κ = 5/6 vì mã dùng đúng giá trị này (prompt: "nếu mã dùng đúng giá trị đó"). Lưới vẽ 8 × 8
  (lưới giải 64 × 64), ghi rõ dưới hình. Ghi công "CS-DSG3 by Dr. Nguyễn Sỹ Ngọc" dưới lưới.
- Builder: `block()` từ chối nhãn dài hơn khối (bắt được 2 lỗi ở F7).
- QA: 9/10 tự động (mục 9 chờ README).

### R1–R4 (00:30–01:00, 10/12)
- Giữ dạng biểu đồ figures_v2; thêm `qa_r_v3.py` (8 mục: rộng 8,5 cm, chữ ≥ 7 pt, font nhúng, màu, Latin Modern,
  không tiêu đề, chú giải trên, PNG 600 dpi từ PDF).
- Sửa: chỉ số trên/dưới ở R1, R4 là 6 pt (< 7 pt) → \scriptsize 7 pt; nền cột R2–R4 nhạt (35 %) → đậm theo yêu cầu
  "màu đậm". Số liệu không đổi.
- **Quyết định:** chấp nhận xám #DDDDDD (dải "printed resolution" của R1) và các xám của figstyle.py, vì R1–R4 giữ
  phong cách figures_v2.
- QA: 8/8 cả bốn hình.
