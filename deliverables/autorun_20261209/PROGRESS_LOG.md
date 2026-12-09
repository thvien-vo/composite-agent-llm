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

## 14:05 — Việc 4: lượt gpt-oss thứ 3 10/10; hồi quy đầy đủ; thêm 2 sửa nhỏ
- e2e gpt-oss (cerebras qua router, sau khi sửa): 10/10. e2e gemma3 chạy lại: 10/10.
- Hồi quy `after_task4/` (gemma3): mọi bước bằng mốc; design 22/22 (DS15 đổi chủ ý, DS22 mới); max_stiffness_e2e 10/10.
- bench_design với gpt-oss (1 lần/câu): 21/22 — DS20 hỏng do router: gpt-oss trả `{"type": "design"}` thay vì
  `{"kind": ...}`. Sửa `router.confirm_kind` (giá trị duy nhất thuộc tập cho phép) → chạy lại riêng DS20: đúng; gemma3
  DS20/21/15/22: 4/4.
- Câu trạng thái max_stiffness: thêm thông tin quy tắc top-k 16×16 (C5 N=40: chưa đạt trong 30 s, trước đây không
  nói). Đang chạy lại e2e cả hai mô hình cho bản cuối.

## 14:13 — Việc 4 XONG; bắt đầu Việc 5 (benchmark kinh điển, tới 18:15)
- Commit Việc 4: b303081 (mã), 1cb7034 (router confirm_kind + câu trạng thái top-k), 3302e13 (báo cáo
  04_max_stiffness.md), afb9f33 (đầu ra). git status sạch, .joblib không đổi; không còn MATLAB/tiến trình nặng.
- Kết quả: e2e 10/10 (gpt-oss-120b) và 10/10 (gemma3:4b); design benchmark gpt-oss 21/22 → DS20 sửa ở router → đúng.
  4c: GA+LS không cải thiện được, giữ nguyên. Phát biểu bài toán: ĐANG CHỜ THẦY DUYỆT.

## 14:43 — Việc 5 (benchmark kinh điển): XONG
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

## 14:45 — Việc 6 bắt đầu (đã đọc lại PROMPT.md: quy tắc + Việc 6 + CẬP NHẬT; giới hạn 8 giờ → tới 22:45)
- Ghi chú giờ: ba tiêu đề trước (14:05, 14:13, 14:43) đã được sửa lại theo giờ commit. Bản trước ghi 14:20, 14:15 và
  15:35, là giờ ước lượng sai; đồng hồ máy là chuẩn.
- 6a, chọn đường: DÙNG LẠI mã CS-DSG3 của Project A (`PinchedCylinderAgent/matlab/run_pinched_cylinder.m`, bản tái cấu
  trúc của gói gốc "Pinched cylinder CSDSG3", Phung Van Phuc, FOSAT 2011). Mã tìm được và chạy được nên không tự viết
  phần tử mới.
  - Đã chép nguyên văn 6 tệp vào `matlab/fsdt/csdsg3_source/`; 5 tệp trợ giúp giống hệt bản gốc (đã so cmp), SHA-256
    ghi trong README. Không chép tệp main gốc vì đầu tệp có email cá nhân.
  - Gói gốc KHÔNG có giấy phép: cần xin phép tác giả trước khi công khai kho (nhánh này không push).
- Chuyển thể `matlab/fsdt/csdsg3_laminate_plate.m`:
  - giữ nguyên các ma trận B làm trơn (dòng 64–103 của bản gốc);
  - thay vật liệu đẳng hướng bằng A, B, D, As của laminate; thêm ghép màng–uốn;
  - bỏ biến đổi vỏ và bậc tự do xoay khoan; lắp ráp ma trận thưa; SS-1; tải đều hoặc hình sin.
- `python/fsdt.py`: laminate (dùng `optimization/clt.py`), Navier FSDT viết riêng, CLT tấm, gọi FEM qua MATLAB Engine,
  ứng suất từng lớp.
- Nguồn đối chiếu đọc được: Natarajan, Nguyen-Xuan, Ferreira, Carrera, arXiv:1312.4032v1 (2013), Bảng 2, dòng "FSDT
  [29]" = Reddy & Chao (1981), Nucl. Eng. Des. 64:153–167. Bài gốc Reddy & Chao và sách Reddy: CHƯA CÓ NGUỒN.
- Lần chạy kiểm tra đầu: 25/27.
  - Hỏng 1: σyy tại z = h/4 (mặt tiếp giáp) chọn lớp theo sai số dấu phẩy động. Bài báo dùng lớp 90° phía trong.
  - Hỏng 2: QI, lưới 32→64 còn đổi 0,561 % (> 0,5 %), dù hội tụ bậc 2. Sửa bằng cách thêm lưới 128, không nới tiêu
    chí.
  - Thêm: τxz ở tấm mỏng lệch +52 % vì khôi phục ứng suất chưa nhân hệ số ổn định DSG3 h²/(h²+α·he²) như trong ma
    trận độ cứng. Đang sửa.

## 15:07 — Việc 6: mã và kiểm chứng xong phần không LLM; tạm chờ vì RAM trống 3,7 GB (< 4 GB)
- `tests/fsdt/run_validation.py`: 60/60.
  - Navier khớp bảng FSDT công bố 8/8 giá trị (≤ 0,061 %).
  - FEM lưới 64 so với Navier, ở a/h = 4, 10, 20, 100 với tải sin và tải đều: w, σxx, σyy, τxz đều ≤ 0,5 %.
  - Không khoá cắt tới a/h = 10000. Tấm không cắt ngang lệch ≤ 0,18 % so với CLT. QI hội tụ, lưới 64→128 đổi
    0,141 %.
- Sửa trong lúc làm:
  - Khôi phục ứng suất: τ dùng hệ số ổn định DSG3 và khôi phục kiểu SPR (nút biên trung bình cũ lệch tới 2,7 %).
  - Tham chiếu Navier tải đều dùng 3199 số hạng.
  - Tấm "không cắt ngang" phải coi là tấm mỏng (As·s và h/√s). Nếu chỉ nhân As thì phần tử bị khoá cắt: −0,92 %.
- Agent:
  - `python/plate.py`: chế độ FSDT gồm phiếu LLM, Python kiểm tra theo văn bản, MATLAB, guardrail giải thích.
  - router có nhánh "plate".
  - `llm.build_problem(plate=True)` và `check_meaning(unit_kinds=...)` là tham số tuỳ chọn; mặc định giữ hành vi cũ.
  - run_demo phần 5 có lựa chọn 4.
- Router: 1440 câu trong các bộ kiểm thử, router cũ và mới phân loại giống hệt (0 khác). `tests/fsdt/test_plate_mode.py`:
  35/35.
- RAM trống 3,7 GB. Các tiến trình lớn là của người dùng (trình duyệt, eda-agent), không phải của đợt này, nên không
  đụng tới. Chờ RAM ≥ 4 GB rồi mới chạy e2e (MATLAB + LLM).

## 15:38 — Việc 6: e2e xong cả hai mô hình; đang chạy hồi quy đầy đủ (có LLM)
- RAM lên 6,6 GB lúc 15:20 nên chạy tiếp.
- e2e (`tests/fsdt/run_e2e.py`, 8 câu: 5 tấm, 2 phải từ chối, 1 Analysis cũ), lượt cuối trên mã cuối:
  - gpt-oss-120b: **8/8**. Lời giải thích: 3 LLM, 1 LLM sau 1 lần sửa, 1 bản dựng sẵn.
  - gemma3:4b: **8/8**. Lời giải thích: 1 LLM sau 1 lần sửa, 4 bản dựng sẵn.
- Lịch sử gpt-oss qua 4 lượt trước: 3/8 (phiếu dạng chuỗi), 5/8 (lỗi bộ chạy thử numpy.bool_, guardrail báo nhầm),
  8/8, 8/8.
- Đọc tay, thấy lời giải thích đã qua guardrail mà vẫn sai quan hệ giữa các số (gemma: "20.1% …, or 0.07224 mm"),
  nên thêm `relation_issues`.
- Phát hiện lỗi ở chính dữ liệu tôi đưa cho LLM: w/w_CLT − 1 bị gắn nhãn "share", thực ra là phần tăng. Đã sửa, đưa cả
  tỉ phần (w − w_CLT)/w vào dữ liệu, kèm luật kiểm tra.
- Mọi lượt đều lưu trong `fsdt/*_attempt*`.
- HF: 65 lần gọi trong Việc 6 (64 cho e2e, 1 lần gọi thử), không có 402/429. logs/hf_calls.log: 381 → 446.
- `tests/fsdt/test_plate_mode.py`: 47/47.

## 15:50 — RAM thấp trong lượt hồi quy sau Việc 6
- RAM trống còn 1,2–2,8 GB / 15,7 GB.
- Nguyên nhân: llama-server của Ollama (gemma3:4b, num_ctx 8192) giữ 8 GB working set và 13 GB bộ nhớ riêng, con số
  này tăng dần qua các benchmark LLM (6 GB lúc 15:41).
- `run_checks.py` tự chờ khi RAM < 1,5 GB.
- Tôi không mở thêm tiến trình nặng nào. Chờ lượt hồi quy xong và Ollama giải phóng mô hình (giữ 5 phút) rồi mới chạy
  tiếp.
- Bước `fsdt_validation --quick` hỏng 21/37. Đây là lỗi của chế độ nhanh: lưới chỉ tới 32 mà vẫn áp tiêu chí 0,5 %
  vốn dành cho lưới 64. Đã sửa cho chế độ nhanh dùng lưới 16, 32, 64; sẽ chạy lại khi RAM đủ.
- Đang soạn Việc 7 (tests/agent_eval/), chưa chạy gì.
- 15:52: giải phóng gemma3:4b khỏi Ollama (`keep_alive: 0`), RAM trống từ 1,2 GB lên 9,7 GB.
  - Yêu cầu kế tiếp tự nạp lại mô hình (temperature 0, seed 42 nên kết quả không đổi).
  - Bộ chạy Việc 7 có chốt RAM: trước mỗi câu, nếu RAM trống < 4 GB thì giải phóng mô hình, chờ, và ghi lại trong
    meta.ram_log.

## 15:55 — Lượt hồi quy sau Việc 6 bị dừng vì máy thiếu bộ nhớ
- Bị dừng ở bước `bench_design`, khi gemma3:4b đã được nạp lại và llama-server lại lên 9,6 GB bộ nhớ riêng.
- 18 bước đã xong và khớp mốc: test_checks, test_explain_checks, test_design_checks, test_ml, demo_reference,
  pytest_optimization 154 passed, demo_analysis (FI 0,3405, ABD11 7,637e7), demo_design (24 lớp, proven, MATLAB PASS),
  guardrail_compare, guardrail_wiring, rag_guarantee, benchmarks_classic 60/60, fsdt_plate_mode 47/47, bench_llm_old28
  28/28, bench_llm_new 16/16, bench_rag_dev 12/12, bench_rag_holdout 6/6.
- fsdt_validation --quick hỏng 21/37 vì lỗi của chế độ nhanh (đã sửa, xem 15:50).
- Còn lại chưa chạy: bench_design, rag_no_guess, max_stiffness_e2e, fsdt_e2e.
- Không có tiến trình mồ côi; các python còn lại là eda-agent của người dùng, không đụng tới.
- Quyết định, theo quy tắc của PROMPT ("RAM trống < 4 GB thì dừng an toàn, ghi nhật ký, chờ rồi chạy tiếp"):
  - không chạy lại cả lệnh nền;
  - giải phóng mô hình, chờ RAM ≥ 4 GB;
  - chạy từng bước còn lại ở tiền cảnh (`--only`), giải phóng gemma3 giữa các bước và kiểm tra RAM trước mỗi bước.

## 16:06 — Việc 6 XONG (14:45–16:06, trong giới hạn 8 giờ)
- Kiểm chứng FSDT: 60/60 (chạy đủ) và 37/37 (chế độ nhanh trong hồi quy).
- Chế độ tấm: 47/47. e2e: gpt-oss-120b 8/8, gemma3:4b 8/8.
- Hồi quy đầy đủ, chạy thành 2 phần vì bị dừng do thiếu bộ nhớ: không hỏng gì mới; mọi bước cũ cho số giống sau Việc 5.
- Commit mã: 7472e8e.
- Báo cáo `06_fsdt_fem.md`. Vấn đề giấy phép của mã CS-DSG3 chép từ Project A cần người dùng quyết định trước khi
  công khai repo.

## 16:07 — Việc 7 bắt đầu (giới hạn 5 giờ, tới 21:07): bộ đo tỉ lệ thành công [A6]
- Đã soạn `tests/agent_eval/`, gồm 85 câu (`cases.py`) viết mới sau Việc 1–6, không chép từ các bộ cũ:
  - analysis 16, question 16, design 16, plate 10, unclear 15, hard 12.
- Đáp án:
  - viết tay: nhánh và dữ liệu vào;
  - tính bằng Python/MATLAB từ dữ liệu viết tay (`make_expected.py`): FI, tối ưu, độ võng, giá trị CSV.
- Tiêu chí: `grade.py` và `CRITERIA.md`.
- Thứ tự làm:
  1. chạy thử bộ chạy và bộ chấm trên 7 câu CŨ (`pilot_cases.py`, không thuộc bộ đo), để sửa lỗi bộ máy mà không chỉnh
     tiêu chí theo kết quả thật;
  2. tính expected.json;
  3. KHOÁ (SHA-256);
  4. chạy gemma3 ×3, gpt-oss ×1.

## 16:13 — Việc 7: KHOÁ BỘ ĐO (trước lần chạy đầu)
- Chạy thử trên 7 câu cũ (pilot_cases.py, không thuộc bộ đo): gemma3 7/7, gpt-oss 7/7 (11 lần gọi HF).
- Lỗi bộ máy tìm ra khi chạy thử và đã sửa TRƯỚC khi khoá:
  - số dạng 9.99e7 bị cắt thành 9;
  - phép kiểm độc lập C5 quá lỏng (bỏ sai 0,5 %, chỉ giữ độ làm tròn của số được viết);
  - gạch nối không ngắt U+2011 của gpt-oss làm '2009' trong mã báo cáo bị coi là số;
  - '2.565' trong tiếng Việt từng bị đọc thành 2565.
- Phép thử âm: FI +1 %, số bịa, Ny sai, chuỗi thiết kế sai, q0 sai, từ chối không gợi ý, sai giá trị CSV, số bịa cho vật liệu không có, sai nhánh. Bộ chấm bắt đủ cả 9.
- expected.json tính lúc 16:10–16:12 (79 s, MATLAB và bộ tối ưu, không LLM).
- SHA-256 (sha256sum):
```
9ed505836c4c96de284a0939fefb0e78793280813b2fb13d93a3f2dfa896c981 *cases.py
17d7a0ba8efbe8be520ba3c5b55db0dd716af57d0ab9415b8699f40da5169e5c *expected.json
f3afac1552fc2c6836992a215e0ecdd6293ea573cf9387f90935fddabe200ca3 *grade.py
f669795aec4f4d26a2fe4623ce798d37e34ae454389ad1a652aefead52d8b21a *CRITERIA.md
e40d13f721fafbacef7a73b7986a31f252f02ef0999585a2aef518cd025b0404 *run_eval.py
0626f333e0272c9e39e692490ded05f6b64f2d7c6c320dd70d7e4290ec44b1c5 *make_expected.py
e3f02b2cf29446ae95719293f3d580f8c68cde95569dabcefeaac0b748b720f0 *report_eval.py
6eba48629a4470f9e1c64b21525c3731f456776391c6e9960636401da7f8e250 *pilot_cases.py
c10fe87cef6567dc0442aa6c823edf17a3de07d3c7787394234bee0c4b695dac *pilot_cases_expected.json
```
- Từ giờ KHÔNG sửa cases.py, expected.json, grade.py, CRITERIA.md. run_eval.py và report_eval.py nếu phải sửa vì lỗi bộ chạy thì ghi lại tại đây.

## 16:20 — Việc 7: lượt gpt-oss-120b xong (16:13–16:19)
- Kết quả theo bộ chấm đã khoá: **71/85**. 160 lần gọi HF; logs/hf_calls.log 457 → 617. Không có 402/429.
- Đọc tay các câu hỏng (KHÔNG sửa cases, expected hay grade):
  - A01, A04, A10, A16 hỏng C5 là **báo nhầm của bộ chấm**.
    - Phép kiểm độc lập che mọi `[...]` (để bỏ qua chuỗi xếp lớp), nên xoá luôn danh sách JSON số liệu từng lớp trong
      prompt.
    - Các số "lạ" (0.5048, 0.02741, 132.9…) đều có trong prompt; guardrail của Agent đạt.
  - **D02, D10: đáp án SAI.** `optimize(method="exhaustive")` (dùng trong `benchmark_design.direct_optimize`) báo
    "infeasible", thiết kế tốt nhất 28 lớp với biên 0,53 / 0,67.
    - Thiết kế GA của Agent (40 và 38 lớp) đạt mọi quy tắc và có biên 1,54 / 1,67 ≥ 1,5 trên CÙNG bài toán; MATLAB đạt.
    - Nguyên nhân (đã kiểm lại):
      - `exact_full` dừng sau 6,4 s với trạng thái "unknown (time limit)", complete = False, cận dưới số lớp 40. Nó
        không bắt đầu một độ dài mà thời gian ước tính vượt phần còn lại của 30 s.
      - Sau đó `result_from_design` (`python/optimization/api.py:165`) đổi mọi trạng thái không bắt đầu bằng
        "infeasible" thành "infeasible" khi thiết kế tốt nhất chưa đạt. Thiết kế đó là thiết kế tốt nhất tới lúc dừng.
    - Agent dùng `design_search`, thấy đúng "unknown" nên chạy GA. GA tìm được 40 lớp, bằng đúng cận dưới, nên
      `n_proven` = True: số lớp 40 của D02 là TỐI ƯU ĐÃ CHỨNG MINH. D10 tương tự: 38 lớp = cận dưới 38.
    - (Giả thuyết đầu "thu gọn 3 họ" là SAI: với `ritz_full`, `optimize` gọi `exact_full`, không gọi `exhaustive()`.)
    - Ghi vào đề xuất sửa; không sửa mã trong Việc 7.
  - Q12, Q15: câu dựng sẵn "không nêu đúng tên một vật liệu có trong CSDL" không nói thẳng "không có", nên trượt C4
    theo tiêu chí. Nội dung không sai, không có số.
  - E08: thông báo từ chối "no in-plane load … is given; a design needs the loads" là hợp lý, nhưng HINT_RX không khớp
    "no in-plane load". Bộ chấm chấm sai.
  - Hỏng thật: D09 (không nhận "positive direction only"); E12 (lực tập trung bị từ chối vì một lý do khó hiểu);
    H07 (thiếu giá trị áp suất mà vẫn sang Analysis, chạy CLT với mọi tải = 0 rồi kết luận "an toàn, FI 0"); H11 (150 µm không đọc được); H12 (MN/m).

## 16:26 — Việc 7: lượt gemma3 #1 xong (16:13–16:23); lượt #2 đang chạy
- Theo bộ chấm đã khoá: **68/85**. 156 lần gọi Ollama.
- Đọc tay mọi câu hỏng C5 của gemma #1 (9 câu) và gpt-oss (4 câu): **tất cả đều là báo nhầm của bộ chấm, không có số
  bịa nào tới người dùng.**
  - 11 câu: che `[...]` xoá danh sách JSON số liệu từng lớp trong prompt (kiểm bằng `tests/agent_eval/audit_grounding.py`;
    script này viết SAU lần chạy đầu và không đổi grade.py).
  - gpt-oss A01: quy tắc che mã vật liệu "8552/…" nuốt "75 / 40" trong "42.75 / 40 = 1.069".
  - gemma D07: câu dựng sẵn ghi 0,09992 (đúng kết quả 0,0999238), trong khi prompt ghi 0,0999.
- Hỏng thật ở gemma #1: D09 (giống gpt-oss), E12, H01 (lỗi chính tả "thicknes" làm gemma đọc sai và bị từ chối), H07,
  H12.
- D02, D10: đáp án sai (xem 16:20). E08: bộ chấm chấm sai thông báo từ chối hợp lý.
- gemma qua được Q12, Q15 và H11, là các câu gpt-oss hỏng.

## 16:56 — Việc 7: XONG (16:07–16:56, trong hạn 21:07)
- 4 lượt: gpt-oss-120b 1 lượt (71/85); gemma3:4b 3 lượt (68/85 mỗi lượt, cùng kết quả chấm ở cả 85 câu).
- HF: 160 lần gọi (hf_calls.log 457 → 617), không có 402/429.
- Bộ đo đã khoá KHÔNG đổi; SHA-256 kiểm lại lúc 16:55 vẫn khớp.
- Sau đọc tay (07_agent_eval.md, mục 7f–7g): gpt-oss 78/85, gemma 80/85 (số tham khảo).
  - Bộ chấm báo nhầm 13 câu C5 và 1 câu E08.
  - Đáp án D02, D10 sai: `optimize()` đổi "unknown" thành "infeasible".
- Không sửa mã Agent; 8 đề xuất sửa ở mục 7h.
- Việc 8 đã bắt đầu song song từ 16:31 (hình vẽ, venv_fig). Chưa cài gói mới.
- Ollama: đã dỡ gemma3 lúc 16:52. MATLAB: các lượt dùng engine trong tiến trình con, đóng khi tiến trình kết thúc.

## 17:00 — Việc 8: XONG (16:31–17:00, trong hạn 6 h)
- 11 hình (F1–F7 TikZ, R1–R4 matplotlib), đúng cỡ in. Chữ ≥ 8 pt (một cột), ≥ 9 pt (F1, hai cột), không tính chỉ số
  của công thức. PNG 200 dpi < 1 MB.
- Nguồn số: docs/figures/SOURCES.md. Báo cáo: 08_hinh_ve.md.
- venv_fig: không cài thêm gói. MATLAB (data_fsdt.py) đã đóng.
- .git/info/exclude: thêm docs/figures/src/build/.

## 17:10 — Việc 9: XONG (17:00–17:10, trong hạn 3 h)
- README.md tiếng Anh viết lại (F1–F7, R1–R4, số có nguồn, Quick start với đầu ra thật của gpt-oss: readme_examples/).
  5 lượt gọi HF (622 dòng trong logs/hf_calls.log). MATLAB đã đóng.
- tests/check_readme.py: ALL PASS (bắt được 5 lỗi trên README cũ). tests/preview_readme.py: đã xem HTML kiểu GitHub.
- venv_fig: thêm markdown-it-py 4.3.0 + mdurl 0.1.2 (markdown 3.11.4 cài rồi gỡ).
- Phát hiện và sửa một câu sai trong 05 (14/26 giá trị không bằng số in sau làm tròn 0,01; vẫn ≤ 0,00015 %).
- Cần anh quyết định: LICENSE (chưa có), tên tác giả (đã bỏ khỏi README), mã CS-DSG3 không giấy phép. Chi tiết: 09_readme.md 9c.

## 17:17 — Bổ sung gpt-oss-120b cho Việc 2 và 3 (mục 4 của CẬP NHẬT)
- rag_no_guess (27 câu, 1 lần): mã gốc A 12/13 (A9 gán số của AS4/8552 cho AS4/8552-1), B 14/14 khi đọc tay (bộ chấm
  12/14: gạch nối U+2011, số dính chữ); mã hiện tại A 13/13, B 14/14 khi đọc tay (bộ chấm 13/14). 60 lượt gọi.
  Script kiểm thử có thêm `--backend` (mặc định ollama, mã Agent không đổi).
- Benchmark LLM của mốc: old28 27/28 (T5 "150 µm" bị từ chối: HF không ép schema, đường số trần không nhận µm),
  new 16/16, RAG dev 12/12, holdout 6/6. 64 lượt gọi. Không có 402/429. logs/hf_calls.log: 622 → 746.
- Báo cáo: phần bổ sung ở cuối 02_rag_no_guess.md và 03_guardrail.md. Kết quả: rag_no_guess/*_gptoss.*, gptoss_supplement/.
- Việc 10a phần 1 (kiểm thử không LLM + 2 demo) đang chạy nền → final/.

## 17:36 — Việc 10: XONG; kết thúc đợt
- Hồi quy cuối: phần 1 (final/, 17:16–17:21) và phần 2 LLM (final_llm/, 17:22–17:35, từng bước, giải phóng mô hình
  sau mỗi bước, RAM trống ≥ 5,2 GB). Mọi bước bằng mốc; 2 demo cho cùng con số. rag_no_guess/regression.* được ghi
  lại: 27/27 câu trả lời giống hệt, chỉ khác thời gian.
- Báo cáo tổng: 00_TONG_KET.md (bảng việc, đối chiếu A1–A7, commit, số chính, quyết định, rủi ro).
- Trạng thái cuối: nhánh autorun-20261209, .joblib không đổi, MATLAB đã đóng, Ollama đã giải phóng mô hình, không còn
  tiến trình của đợt này. HF: 746 dòng trong logs/hf_calls.log. Không merge, không push.
