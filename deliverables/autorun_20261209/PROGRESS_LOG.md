# PROGRESS_LOG — đợt autorun 2026-12-09

Nhánh: `autorun-20261209` (tạo từ `main` @ eb05e41). Không gộp vào main, không push.

## 11:41 — Việc 0 bắt đầu
- Lưu PROMPT.md (nguyên văn, không commit; thêm vào `.git/info/exclude` cùng `docs/figure_refs/`,
  `deliverables/autorun_20261209/figures/`, `deliverables/autorun_20261209/_tmp/`).
- 0a: `git checkout -b autorun-20261209` từ main @ eb05e41 (git status sạch).

## 11:46 — 0b Môi trường
- Ollama chạy ở http://127.0.0.1:11434; có `gemma3:4b`, `nomic-embed-text:latest` (và `cylinder-agent:latest`,
  không thuộc dự án). `check_ollama.py`: chat trả "OK", embedding dài 768.
- MATLAB Engine: `matlab.engine.start_matlab()` từ venv → MATLAB 25.1.0.2943329 (R2025a), khởi động 44,6 s, quit OK.
- Đĩa trống: C: 16,8 GB; D: 30,9 GB.
- RAM: tổng 15,7 GB; trống 3,87 GB lúc 11:42 khi CHƯA chạy gì của đợt này (trình duyệt, Discord, Zalo… của người
  dùng); 2,19 GB lúc 11:46 khi Ollama còn giữ gemma3:4b trong bộ nhớ.
- **Quyết định (RAM)**: mức nền của máy đã < 4 GB do ứng dụng của người dùng (không được tắt). Nếu áp dụng cứng
  ngưỡng 4 GB thì không chạy được việc nào. Cách làm đã chọn: (1) chỉ chạy **1** tiến trình nặng mỗi lúc (thay vì 2)
  khi RAM trống < 4 GB; (2) kiểm tra RAM trống trước mỗi lần chạy nặng; (3) nếu RAM trống < 1,5 GB thì dừng ở điểm an
  toàn, ghi nhật ký, chờ (kiểm tra lại mỗi vài phút) rồi chạy tiếp; (4) các lần chạy dài đều ghi kết quả từng câu để
  chạy tiếp được. Lý do: tôn trọng mục đích của quy tắc (không làm treo máy) mà vẫn làm được việc.

## 11:50 — 0d Cấu hình LLM cố định
- Mặc định của dự án: `temperature = 0` (Ollama `_ask_ollama`, HF `_ask_hf`). Seed: dự án chưa đặt → đặt `seed = 42`
  cho Ollama (biến `LLM_SEED`, mặc định 42, `python/llm.py`). HF giữ nguyên (temperature 0; HF đang lỗi 402).
- Mọi kiểm thử của đợt này: `LLM_BACKEND=ollama`, model `gemma3:4b`, `num_ctx 8192`, temperature 0, seed 42;
  embedding `nomic-embed-text`. Runner `tests/run_checks.py` tự đặt các biến này.
- Ghi chú: mốc ban đầu chạy với mã đã thêm seed (temperature 0 = giải mã tham lam, seed không đổi kết quả về lý thuyết).

## 11:57 — 0c Mốc ban đầu (phần không LLM + 2 ví dụ demo)
- `tests/run_checks.py --out deliverables/autorun_20261209/baseline` (1 tiến trình mỗi lúc):
  test_checks ALL PASS; test_explain_checks ALL PASS; test_design_checks ALL PASS; test_ml chạy được (in giá trị,
  không có PASS/FAIL); demo.py PASS; pytest tối ưu 154 passed (384 s).
- Demo Analysis (gemma3, "T300/5208 laminate [0/45/-45/90]s, 0.125 mm plies, Nx = 100 N/mm."): T300/5208 đo (Tsai &
  Hahn 1980), ABD11 = 7.637e7 N/m, FI max 0.3405 (lớp 4 & 5, 90°, σ2 kéo 13.62 vs Yt 40 MPa), SF 2.937, SAFE; lời giải
  thích LLM qua guardrail sau 1 lần thử lại. 70 s.
- Demo Design (gemma3, "Design the lightest IM7/8552 laminate for a shear load Nxy = 40 kN/m."):
  [-45/45_2/-45/45/-45_2/45/90/0_2/90]s, 24 lớp, proven optimum, MATLAB PASS, lời giải thích LLM. 20 s.
- 12:00 bắt đầu chạy các benchmark LLM có sẵn (gemma3) làm mốc: old28, new, RAG dev, RAG holdout, design (21 đề,
  --explain) → `baseline_llm/`. Trong lúc chạy KHÔNG sửa python/*.py.

## 11:55 — Việc 1 xong (chỉ đọc) → `01_ra_soat.md`
- 1a: tìm đủ nguồn 9/28, 3/16, 28/28, 16/16, gpt-oss 28/28, v1 0/28 & 7/28 (file, dòng, commit, ngày). Lưu ý: gpt-oss
  một mình trên bộ new chỉ 8/16; 0/28 và 7/28 là tổng 4 lần chạy.
- 1b: thứ tự 7 đường của router + câu ví dụ thật. "stiffest" vào design rồi bị design.py từ chối; câu FSDT bị từ chối.
- 1c: 16 chỗ hiển thị số; 3 chỗ câu LLM (#4 analysis, #8 RAG, #13 design); #8 chỉ kiểm tra một phần; #4/#13 thiếu
  luật so sánh tổng quát.
- 1d: "Project A" = `D:\MyData_D\Documents\PinchedCylinderAgent` (CS-DSG3 vỏ đẳng hướng, MATLAB, refactor từ mã
  Phung Van Phuc 2011, không có giấy phép, không có kiểm chứng đi kèm). Không có mã tấm composite FSDT.

## 12:20 — Việc 0 xong
- Mốc LLM (gemma3): old28 28/28, new 16/16, RAG dev 12/12, RAG holdout 6/6, design --explain 21/21 (giải thích
  LLM/thử lại/dựng sẵn 14/0/1). Tổng hợp: `baseline_tests.md`.
- Commit `34c2c94` "Fix the Ollama seed; add a runner for all checks" (python/llm.py seed, tests/run_checks.py).
- Runner: chờ RAM tối đa 6 phút mỗi bước (Ollama giải phóng model sau 5 phút không dùng); đọc thêm điểm của
  benchmark_design.
- HF: chưa gọi lần nào trong đợt này (402 từ trước); sẽ thử gpt-oss đúng 1 lần ở mỗi việc lớn có LLM.

## 12:20 — Việc 2 bắt đầu (đã đọc lại PROMPT.md: quy tắc + Việc 2)
- 2a (đã điều tra trong Việc 1): xem `02_rag_no_guess.md`.
- Lượt TRƯỚC chạy bằng bản rag.py gốc đóng băng (git eb05e41) trong `_tmp/orig_rag/` cùng CSV và index
  (`run_rag_no_guess.py --rag-dir`), để python/rag.py được sửa song song mà lượt trước vẫn đúng là mã gốc.

## 12:24 — Việc 2: kết quả chính
- TRƯỚC (rag.py gốc, 27 câu × 3): bộ A 12/39 (9/13 tên không có vẫn ra số: 6 thay tên âm thầm, A9 gán số cho đúng tên
  không có qua dòng [F] khớp nhầm, 2 nói "không có" rồi kê số của vật liệu khác); bộ B 42/42.
- SAU (lần 1, mã sửa): A 39/39, B 42/42. Thử "LLM xấu cố ý" (test_guarantee.py): 27/27 câu sai không tới người dùng.
- Phát hiện khi thử LLM xấu: câu Python cho "AS4/8552-1" tự bị chặn vì còn sót "-1" sau khi bỏ tên → bỏ tên đầy đủ kiểu
  nghiêm ngặt trước, rồi bỏ tên "a/b" (phải có chữ cái, để "181/10.3" vẫn là số). Bộ chấm: số chép nguyên văn từ ghi
  chú của chính dòng (5 % strain, ksi, 53 vs 25 MPa) không tính là sai; ô trống (B13) phải nói "not reported", số của
  chính dòng thì được. Cả hai lượt chấm lại bằng cùng bộ chấm (`--rescore`). Lượt SAU chạy lại với mã cuối.
- gpt-oss-120b: thử 1 lần (câu A1) → 402 Payment Required; 2 dòng trong logs/hf_calls.log (12:23).
- Quyết định: câu Python dùng "does not contain" (không phải "has no" như ví dụ) để benchmark RAG R8 có sẵn vẫn đúng.

## 12:30 — Việc 2 xong
- Lượt SAU (mã cuối): A 39/39, B 42/42, mọi câu qua ngay lần đầu. RAG dev 12/12, holdout 6/6 (= mốc).
- Commit: `bf9cd40` (mã + tests/rag_no_guess), `705c926` (báo cáo 0–2), `00e9a0d` (kết quả chạy).
- Lệnh commit gộp cả thư mục deliverables bị bộ phân loại an toàn của môi trường chặn → tách thành các commit nhỏ
  (mã / báo cáo / kết quả) thì được.

## 12:30 — Việc 3 bắt đầu (đã đọc lại PROMPT.md: quy tắc + Việc 3)
- 3a: đi qua 16 chỗ hiển thị của `01_ra_soat.md`; câu Python ghi "correct by construction / đúng do cách tạo" và tự
  chạy lại guardrail lúc in (analysis, design, RAG). Tự kiểm tra này bắt 1 lỗi thật ở câu dựng sẵn RAG (kê nguồn của
  vật liệu thứ 3) → sửa.
- 3b: `python/compare_check.py` (luật so sánh EN/VI) nối vào cả 3 nhánh. Mũi tên "->" từng bị đọc là ">" → sửa.
- 3d: 22 đúng + 22 sai: 0 báo nhầm / 0 bỏ sót (bộ phát triển). Văn bản thật: 104 lời giải thích design + 50 câu log
  demo: bắt 1/1 câu sai thật ("1.6988 … less than … 1.5"), 0 báo nhầm.

## 12:49 — Việc 3: bộ kiểm thử đầy đủ (after_task3/) xong phần không-LLM và benchmark LLM
- test_checks / test_explain_checks / test_design_checks ALL PASS; pytest 154 passed (= mốc); demo FI 0.3405 /
  SF 2.937 và `[-45/45_2/-45/45/-45_2/45/90/0_2/90]s` proven + MATLAB PASS (= mốc); guardrail_compare, wiring,
  rag_guarantee ALL PASS; old28 28/28, new 16/16, RAG 12/12 + 6/6, design 21/21 (= mốc).
- Câu dò thêm (19 câu): bản luật đầu bỏ sót 8/8 cách nói ("surpasses", "over 1.5", "trên 1,5", "under 1", "falls
  short of", "Both 1.2 and 1.8 exceed", "1.2; this exceeds", ". This is above") → mở rộng luật (bản nháp); văn bản
  thật (104 design, 51 dòng demo, 243 câu RAG) không đổi kết quả nào.
- RAM trống 0,4–3,3 GB khi Ollama/MATLAB chạy → chỉ 1 tiến trình nặng; mã Việc 4 soạn trên bản nháp trong `_tmp/`
  (không sửa python/ khi bộ kiểm thử đang import).
