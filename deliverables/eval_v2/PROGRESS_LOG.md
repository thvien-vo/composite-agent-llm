# Việc 4a – Design: gọi lại không kèm JSON schema khi JSON hỏng/cụt (2026-12-15)

Làm trực tiếp trên `main` (đã `git pull`, main = 0f0e383, có đợt 3 đã merge). Đề bài: `PROMPT_4a.md` (không commit).

## Quyết định tự chọn

1. **Chỗ sửa.** Có hai đường đọc yêu cầu Design, cả hai đều gửi lại kèm schema sau JSON hỏng:
   `design.parse_design` (các chế độ cũ) và `design_modes.parse` (4 chế độ của đợt 3; `parse_design` chuyển sang khi
   `design_modes.detect` thấy một chế độ mới). Cả hai được sửa giống hệt `llm.parse_input` và `plate.parse_plate` của
   đợt 2: cờ `invalid_before`; sau một câu trả lời không phải JSON hợp lệ, lần gọi lại (vẫn đúng 1 lần, vẫn kèm câu nhắc
   "Your previous answer was not valid JSON") gửi `json_schema=None`. Lần gọi lại vì **kiểm tra giá trị không đạt**
   (JSON hợp lệ nhưng sai) vẫn kèm schema như cũ. Không gộp hai vòng lặp thành một hàm chung, để thay đổi nhỏ nhất và
   đường đọc cũ giữ nguyên từng dòng.
2. **Python vẫn kiểm tra như cũ.** Câu trả lời của lần gọi lại đi qua đúng `build_spec` / `build_mode_spec`; không bớt
   kiểm tra nào. Kiểm thử đơn vị kiểm cả điều này: lần đầu cụt, lần hai trả tải Nx = −99 kN/m không có trong văn bản →
   Python bỏ giá trị đó và dùng giá trị của văn bản (−10 kN/m), đúng như hành vi có schema (ban đầu tôi viết kiểm thử
   chờ "từ chối", sai với thiết kế cũ của Design: tải sai bị bỏ qua và lấy theo văn bản, không từ chối; đã sửa kiểm thử,
   không sửa mã).
3. **Kiểm thử đơn vị** thêm vào `python/test_design_checks.py::json_retry` (bước `test_design_checks` của
   run_checks), LLM giả, JSON cụt kiểu gpt-oss ngày 12/12 (`"ply_thickness":` rồi 3000 khoảng trắng):
   - đường cũ (max_stiffness) và đường chế độ mới (min_compliance): cụt rồi hợp lệ → đọc đúng, lần đầu có schema đúng
     của đường đó, lần gọi lại `json_schema=None`, đúng 2 lần gọi;
   - cụt hai lần → từ chối "valid JSON twice" sau đúng 2 lần gọi (không gọi thêm);
   - cụt rồi giá trị sai → Python vẫn kiểm tra (mục 2).
   Chạy kiểm thử mới trên mã cũ (git stash chỉ hai tệp mã): 3 lỗi, đúng chỗ (schema gửi lại 2 lần). Trên mã mới: ALL PASS.
4. **run_checks (không --llm), các bước chọn:** `test_design_checks`, `guardrail_wiring` (nối Design với guardrail, LLM
   giả), `opt_modes_exact`, `opt_modes_pareto`, `opt_modes_material_compare`, `opt_modes_routing` (các chế độ đợt 3) và
   `demo_design`. Không chạy `pytest_optimization`, `benchmarks_classic` (chỉ bộ tối ưu, không qua bước đọc của LLM) và
   các bước Analysis/RAG/Plate. Mốc so sánh: `deliverables/opt_modes/run_checks/v2` (2026-12-14, data v2 mặc định).
5. **Benchmark gemma3:4b:** chạy như đợt 2 (`switch_v2`): `benchmark_design.py --backend ollama --explain`, nhóm 3
   câu, mỗi nhóm một tiến trình, `ollama stop gemma3:4b` (và nomic-embed-text) sau mỗi nhóm, chờ khi RAM trống < 3 GB và
   dừng tiến trình nếu < 0,6 GB. Script nhóm là bản sao của `switch_v2/_tmp/run_groups.py` đổi thư mục ra
   (`_tmp/`, không commit). Mốc: `deliverables/switch_v2/llm_gemma3/bench_design` (22/22, 2026-12-12).
6. **Benchmark gpt-oss-120b:** không có `--explain` (như mốc 22/22 của `fixes_20261211/llm_gptoss`, để bớt lượt gọi;
   việc 4a chỉ liên quan bước đọc). Chạy bằng `run_design_hf.py` (commit cùng kết quả): gọi đúng
   `benchmark_design.run_case` cho từng câu, mỗi câu 1 lần, và ghi mỗi lần gọi LLM (có schema hay không, JSON hợp lệ
   hay không, số ký tự, provider, số lượt HF). Chặn: trước mỗi câu, nếu số lượt đã dùng + 6 (tối đa một câu: xác nhận của
   router + 2 lần đọc, mỗi lần có thể sang provider thứ hai) > 50 thì dừng. Đếm lượt bằng số dòng `logs/hf_calls.log`
   (trước việc này: 1129).

## Kết quả

(điền bên dưới)
### 1. Kiểm thử đơn vị (JSON cụt giả lập): ĐẠT
`test_design_checks.py` ALL PASS (mã cũ: 3 lỗi, đúng chỗ schema bị gửi lại).

### 2. run_checks (không --llm, `--only`): ĐẠT, khớp mốc
`run_checks/summary.md`: test_design_checks ALL PASS, guardrail_wiring ALL PASS, opt_modes_exact 58/58, pareto 41/41,
material_compare 60/60, routing 52/52, demo_design [-45/45_2/-45/45/-45_2/45/90/0_2/90]s, 24 lớp, proven optimum,
MATLAB PASS, giải thích llm. So từng chữ với `opt_modes/run_checks/v2`: chỉ khác RAM, thời gian và các dòng in của
kiểm thử mới; lời giải thích của demo_design giống hệt.

### 3. Benchmark Design gemma3:4b (--explain, 8 nhóm): 22/22 = mốc 22/22 — ĐẠT
- Không có lần đọc nào trả JSON hỏng → đường mã đã sửa không chạy với gemma3.
- So với tệp mốc 12/12 (`_tmp/compare_gemma.py`): chuỗi lớp, kết quả, phép gọi trực tiếp giống hết; 4 câu khác ở `raw` do
  LLM chép (DS3 objective_words, DS5 shear_direction, DS10 và DS21 có/không chép thừa một tải mà Python vẫn bỏ), DS10/DS21
  vì vậy khác `spec.notes`; 11 lời giải thích khác chữ, đều được kiểm tra và đúng.
- Kiểm chứng nguyên nhân (`design_gemma3/old_vs_new/`): chạy lại DS3, DS5, DS10, DS21 bằng **mã cũ** (git stash hai tệp
  mã) rồi bằng mã mới: mã cũ hôm nay cho `raw` và lời giải thích giống từng chữ mã mới và lượt nhóm hôm nay; khác mốc
  12/12 cho cả hai. Khác biệt là do gemma3/Ollama (ollama 0.40.22) trả lời khác giữa hai ngày, không do việc 4a.
- RAM trống thấp nhất 1,56 GB (nhóm DS10–DS12), không nhóm nào bị dừng.

### 4. Benchmark Design gpt-oss-120b (mỗi câu 1 lần, không --explain): 21/22, mốc 22/22 — KHÔNG BẰNG MỐC
- Lần đọc đầu bị cụt: **4/16** (DS3, DS8, DS11, DS21; `finish=length`, 3473–7752 ký tự, sau khi bỏ khoảng trắng chỉ còn
  210–332 ký tự: JSON bị cắt rồi khoảng trắng tới giới hạn token, đúng kiểu lỗi 12/12).
- Lần gọi lại: 4/4 gửi **không kèm schema**, 4/4 JSON hợp lệ (`finish=stop`, 381–470 ký tự), 4/4 câu đọc đúng, kết quả =
  phép gọi trực tiếp, MATLAB PASS. Không câu nào cần lần gọi thứ ba.
- Câu sai duy nhất: **DS20** ("I need a laminate that can carry ...", không có chữ "design"). Router gọi LLM xác nhận
  (`router.py`, có schema riêng, không thuộc việc 4a, mã không đổi); gpt-oss trả JSON hợp lệ `"unclear"` → từ chối trước
  khi tới bước đọc. Ở mốc 11/12 cùng lời gọi đó trả "design". Không chạy lại vì đề bài nói mỗi câu 1 lần.
- Lượt gọi Hugging Face: **25** (log 1129 → 1154), trong giới hạn 50: 20 lần đọc đầu, 4 lần gọi lại không schema,
  1 lần xác nhận của router (DS20); DS19 bị luật Python từ chối, không gọi LLM. Không lần nào phải chuyển
  provider (đều openrouter). Bảng từng lần gọi: `design_gptoss/report.md`, `design_gptoss/calls.jsonl`.

## Quyết định cuối: commit và push (người dùng đồng ý, 2026-12-15)
Lần dừng đầu: đề bài cho commit/push chỉ khi mọi kiểm thử đạt, và benchmark gpt-oss ra 21/22, thấp hơn mốc 22/22, nên tôi
dừng và báo, chưa commit.

Người dùng xác nhận: **DS20 là dao động của LLM ở bước router, không phải lỗi của bản sửa.** Mã router không đổi; ở
DS20 lời xác nhận của router (gpt-oss, JSON hợp lệ, `"unclear"`) chặn câu trước bước đọc đã sửa, nên phần mã của
việc 4a không chạy với câu này. Kết quả gpt-oss được ghi nhận là **21/22**, với nguyên nhân là DS20 ở router. Phần
việc 4a kiểm được: **4/4 câu bị cụt ở lần đọc đầu đều đọc đúng ở lần gọi lại không kèm schema** (DS3, DS8, DS11,
DS21; kết quả = phép gọi trực tiếp, MATLAB PASS).

Ba commit, push thẳng lên main, không force:
1. `design: send the one retry after invalid JSON without the JSON schema` (python/design.py, python/design_modes.py)
2. `tests: check that a cut design reply is asked again once without the schema` (python/test_design_checks.py)
3. `reports: add the task 4a results of the design JSON retry` (deliverables/eval_v2: PROGRESS_LOG.md,
   run_design_hf.py, design_gptoss/, design_gemma3/, run_checks/, design_gptoss_console.txt, run_checks_driver.log;
   không commit PROMPT_4a.md và _tmp/)
