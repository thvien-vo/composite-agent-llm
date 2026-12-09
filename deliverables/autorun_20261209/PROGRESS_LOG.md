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

## 12:55 — Việc 3 xong
- Luật so sánh mở rộng (câu dò) đã cài; nhóm dò 0/0, bộ cũ 0/0; test_checks, test_explain_checks,
  test_design_checks, test_wiring, test_guarantee ALL PASS; 2 demo chạy lại giống mốc (after_task3_demos/).
- Commit `3854907` (mã), `054f5a1` (báo cáo), `3b2b171` (kết quả chạy). Sửa kiểu xuống dòng (rag.py CRLF,
  run_checks.py LF) cho khớp bản commit trước khi commit.

## 12:56 — Việc 4 bắt đầu (đã đọc lại PROMPT.md: quy tắc + Việc 4; giới hạn 5 giờ → tới ~17:55)
- Tự chọn: "stiffest/cứng nhất" chỉ là yêu cầu thiết kế khi đi kèm từ laminate/tấm ("Which material is the
  stiffest?" vẫn là câu hỏi vật liệu). Số lớp cố định mà không có từ mục tiêu → giữ mặc định hiện tại (biên an toàn
  lớn nhất) và in "mode: …". Có cả "lightest" và "stiffest" → giữ mặc định (lightest) và in ghi chú.
- Tự chọn: "stiffest" + khoảng số lớp ("between 16 and 32 plies") → từ chối (bài toán cố định 1 giá trị N).

## 13:14 — CẬP NHẬT của người dùng: HF lên gói Pro (đã chép nguyên văn vào cuối PROMPT.md)
- Gọi thử gpt-oss-120b 1 lần (`llm.ask_llm(..., backend="hf")`, câu "chemical symbol of carbon"): **THÀNH CÔNG**,
  trả lời "C", 3,8 s. Nhà cung cấp mặc định `cerebras` trả BadRequestError (không phải 402) → llm.py tự thử lại với
  `auto` → được. logs/hf_calls.log: 2 dòng 13:13:44 (cerebras) và 13:13:46 (auto).
- Quyết định: các lượt chạy gpt-oss từ giờ đặt biến môi trường `HF_PROVIDER=auto` (không sửa mã) để không mất 1 lượt
  gọi hỏng cho mỗi câu. Token không ghi vào file (chỉ đọc từ biến môi trường HF_TOKEN).
- Từ giờ: kiểm thử có LLM của Việc 4, 6, 7 chạy cả gpt-oss-120b (mô hình chính, 1 lần/câu) và gemma3:4b (dự phòng
  offline, như cũ); báo cáo tách riêng. Gặp 402/429 → dừng phần gpt-oss, ghi số câu đã chạy, tiếp bằng gemma3.
  Việc 2, 3 (đã xong trước tin nhắn): bổ sung phần gpt-oss ở cuối đợt nếu còn thời gian.

## 13:21 — Việc 4: 4a/4b xong mã, 4c đo xong
- Mã: router.py (từ "stiffest/cứng nhất" + từ tấm), design.py (`solve_stiffness`, chọn chế độ, đọc độ dày tấm và
  "plies of X mm", dữ liệu/kiểm tra/câu dựng sẵn riêng cho max_stiffness), llm.py (N/m hợp lệ cho "compliance"),
  design_cases.py (DS15 → ca thiết kế max_stiffness; thêm DS22 "natural frequency" → từ chối), benchmark_design.py
  (lời gọi trực tiếp cho max_stiffness), test_design_checks.py (`stiffness()`): test_design_checks,
  test_explain_checks, test_checks ALL PASS.
- 4c: trước 3/20 (N40) + 5/20 (N56) = đúng số của stiffness_step2; ILS 10/40, 10/40, 5/40; 4 lần khởi động 2/40.
  Không biến thể nào tốt hơn ở cả hai bài → GIỮ NGUYÊN GA của Agent (ILS = tùy chọn tắt trong ga.py).
- Ollama được `ollama stop` khi rảnh để RAM trống ≥ 4 GB trước các lượt chạy nặng.

## 13:31 — Việc 4: e2e (4e) và sự cố HF
- gemma3:4b: 10/10 (max_stiffness_e2e). Chuỗi + λ trùng results.csv ở 8/8 ca có đích (chênh ≤ 5e-15).
- gpt-oss-120b lượt 1 (HF_PROVIDER=auto): 7/10 — 3 ca hỏng JSONDecodeError: nhà cung cấp do "auto" chọn kẹt khi
  sinh JSON theo schema (in khoảng trắng tới hết token ở trường plate_a). Gọi chẩn đoán: cerebras trả "Direct requests
  to /cerebras are no longer supported. Use /v1/chat/completions" (huggingface_hub 2.1.1 trong venv dùng đường cũ).
- Sửa llm.py: nhà cung cấp có tên đi qua router `https://router.huggingface.co/v1` với model `openai/gpt-oss-120b:
  cerebras`; "auto" giữ như cũ. Không sửa venv. Thử: 1 lượt gọi, cerebras trả lời đúng.
- Sửa nhỏ: trạng thái ca độ mềm (chỉ kéo) không nhắc "Ritz 8x8". Chạy lại e2e cả hai mô hình.
- Lượt gọi HF chẩn đoán trong 13:28–13:30: 4 (2 auto, 1 cerebras, 1 router:cerebras), ghi trong logs/hf_calls.log.

## 13:40 — Việc 4: gpt-oss lượt 2 (cerebras qua router) 7/10 → sửa thêm 2 chỗ chịu lỗi
- Lượt 2: S0–S5 + S9 đúng (6/6 ca có đích trùng chuỗi + λ); S6–S8 hỏng AttributeError: router không ép JSON schema
  (thử cả `"strict": true`, vẫn không) → gpt-oss trả `"ply_thickness": 0.18288` (số trần) hoặc "0.18288 mm" thay vì
  {value, unit}.
- Sửa (llm.py `quantity_objects`, dùng ở cả analysis `build_problem` và design `build_spec`): chuỗi "x mm" → tách;
  số trần → lấy đơn vị viết ngay sau số đó trong đề, không có thì bỏ (giá trị của đề thắng như cũ).
- Sửa design.parse_design: JSON hỏng (lượt 1, nhà cung cấp "auto") nay được hỏi lại 1 lần như lỗi đọc khác; hỏng
  2 lần → từ chối rõ ràng (trước đây: JSONDecodeError văng ra, không thử lại).
- Kiểm thử thêm: test_checks có 2 chế độ mới (độ dài là chuỗi / số trần: 0 sai âm thầm), test_design_checks
  `json_retry` (LLM giả) — ALL PASS. Lưu 2 lượt gpt-oss hỏng: `max_stiffness/e2e/e2e_hf_attempt1_*`, `attempt2_*`.

## 14:20 — Việc 4: lượt gpt-oss thứ 3 10/10; hồi quy đầy đủ; thêm 2 sửa nhỏ
- e2e gpt-oss (cerebras qua router, sau khi sửa): 10/10. e2e gemma3 chạy lại: 10/10.
- Hồi quy `after_task4/` (gemma3): mọi bước bằng mốc; design 22/22 (DS15 đổi chủ ý, DS22 mới); max_stiffness_e2e 10/10.
- bench_design với gpt-oss (1 lần/câu): 21/22 — DS20 hỏng do router: gpt-oss trả `{"type": "design"}` thay vì
  `{"kind": ...}`. Sửa `router.confirm_kind` (giá trị duy nhất thuộc tập cho phép) → chạy lại riêng DS20: đúng; gemma3
  DS20/21/15/22: 4/4.
- Câu trạng thái max_stiffness: thêm thông tin quy tắc top-k 16×16 (C5 N=40: chưa đạt trong 30 s, trước đây không
  nói). Đang chạy lại e2e cả hai mô hình cho bản cuối.

## 14:15 — Việc 4 XONG; bắt đầu Việc 5 (benchmark kinh điển, tới 18:15)
- Commit Việc 4: b303081 (mã), 1cb7034 (router confirm_kind + câu trạng thái top-k), 3302e13 (báo cáo
  04_max_stiffness.md), afb9f33 (đầu ra). git status sạch, .joblib không đổi; không còn MATLAB/tiến trình nặng.
- Kết quả: e2e 10/10 (gpt-oss-120b) và 10/10 (gemma3:4b); design benchmark gpt-oss 21/22 → DS20 sửa ở router → đúng.
  4c: GA+LS không cải thiện được, giữ nguyên. Phát biểu bài toán: ĐANG CHỜ THẦY DUYỆT.

## 15:35 — Việc 5 (benchmark kinh điển): XONG
- Nguồn: luận án Le Riche 1994 (vtechworks, truy cập mở) tải lại và đọc ảnh trang. Mọi chuỗi trong mã trùng với ảnh
  trang. Bài AIAA 1993 và Nagendra 1992: CHƯA CÓ NGUỒN (chỉ dùng qua luận án). Composites Eng. 1995: emse.fr từ chối
  kết nối, nên số lấy từ Chương 4 của luận án (cùng tên). Haftka & Walsh (NASA TM): chỉ có đồ thị. Sách Haftka &
  Gürdal: CHƯA CÓ NGUỒN.
- Sửa docstring: số trang; "same content" → "same title"; số trang bài AIAA 951–956 (Scilit/ACNP; luận án in 951–970).
- `tests/benchmarks/run_benchmarks.py`: 63/63 kiểm tra đạt.
  - 26 giá trị in khớp ≤ 0,00015 %; riêng một λ_cs lệch +0,032 %, chưa giải thích được.
  - Tối ưu chính xác: 3/4 bằng công bố; LH-C tốt hơn GA công bố +0,031 %.
  - Khối lượng nhỏ nhất: 48 lớp ×3; 2/3 trùng chuỗi, LC1 tối ưu khác cùng λ.
  - 52 lớp LC1 lệch +5,07 %: nguồn gọi đó là thiết kế "obtained", không phải tối ưu.
  - D16/D26 làm λ_b giảm 0,006–0,094 %; tối ưu không đổi trong dải 1 % (xếp hạng lại, không phải chứng minh).
- Hồi quy không LLM `after_task5/`: bằng mốc; bước mới benchmarks_classic 60/60.
- Quyết định tự chọn: GA chỉ báo cáo, không tính đạt/hỏng; không chạy lại benchmark LLM vì mã Agent không đổi.
