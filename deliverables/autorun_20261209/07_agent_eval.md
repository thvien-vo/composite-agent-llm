# Việc 7: Bộ đo tỉ lệ thành công của Agent [A6]

**Kết luận ngắn.**
- Theo bộ chấm đã khoá:
  - gpt-oss-120b (mô hình chính, 1 lượt): **71/85 = 83,5 %** [74,2; 89,9].
  - gemma3:4b (dự phòng offline): **68/85 = 80,0 %** [70,3; 87,1]. Cả 3 lượt cho cùng kết quả chấm ở mọi câu.
- Đọc tay từng câu hỏng (7f, 7g) thấy:
  - 11 trong 13 lỗi "số bịa" (C5) là báo nhầm của bộ chấm; 2 lỗi còn lại cũng là báo nhầm, chỉ khác nguyên nhân.
    **Không có số bịa nào đến người dùng.**
  - Đáp án D02, D10 SAI: Agent đúng, bộ tạo đáp án sai.
  - E08: bộ chấm không nhận ra một thông báo từ chối hợp lý.
- Bỏ các lỗi của bộ đo (bảng 7g), còn **7 câu hỏng thật với gpt-oss (78/85)** và **5 với gemma (80/85)**:
  - đọc đơn vị lạ (MN/m; µm khi HF không ép JSON schema);
  - "chỉ theo chiều dương" của tải cắt;
  - lực tập trung bị từ chối với lý do sai;
  - yêu cầu tấm dày thiếu giá trị áp suất vẫn được tính như CLT với tải 0;
  - lỗi chính tả làm gemma đọc sai;
  - (gpt-oss) câu dựng sẵn cho vật liệu ngoài CSDL không nói thẳng "không có".
- Số chính thức trong bài vẫn là số của bộ đo đã khoá; số sau đọc tay chỉ ghi kèm.

Quy ước sai số của đợt:
- Giá trị tra bảng khớp sau làm tròn.
- Kết quả số ≤ 0,5 %.
- So với tài liệu ≤ 1 %.

## 7a. Bộ câu hỏi (`tests/agent_eval/cases.py`, 85 câu)

Mọi câu đều viết mới sau Việc 1–6, không chép từ các bộ kiểm thử cũ. Tôi viết các câu này trước khi xem Agent trả lời
chúng.

| nhóm | n | nội dung | yêu cầu của PROMPT |
|---|---|---|---|
| analysis | 16 | CLT laminate cho sẵn: 11 vật liệu trong CSV và nhóm sợi (CFRP / GFRP / aramid); `[..]s`, `[..]2s`, `[..]3s`, danh sách góc; N/m, kN/m, N/mm, mô-men; 2 câu ghi số bằng chữ (EN, VI); 5 câu tiếng Việt | ≥ 15 ✓ |
| question | 16 | 8 câu hỏi giá trị, 2 câu xếp hạng có trong CSV; 6 câu không có (vật liệu ngoài CSV: IM7/977-3, thép, nhôm; tính chất ngoài CSV: khối lượng riêng, hệ số giãn nở nhiệt, Tg) | ≥ 15 ✓ |
| design | 16 | 8 "nhẹ nhất / ít lớp nhất", 2 "bền nhất với N lớp", 6 "cứng nhất" (có câu cho số lớp, câu cho độ dày tấm, câu mặc định) | ≥ 15, cả nhẹ nhất và cứng nhất ✓ |
| plate (FSDT) | 10 | tấm vuông và chữ nhật; tải đều và tải sin; cross-ply, QI, angle-ply; G13 / G23 cho trong đề hoặc giả định | ≥ 10 ✓ |
| unclear | 15 | 12 câu phải từ chối kèm gợi ý; 3 câu lời lẽ yếu ("I need…", "Tôi cần…", "recommend") phải đi qua bước LLM xác nhận của router rồi thành Design | ≥ 15 ✓ |
| hard | 12 | lỗi chính tả, lbf/in, psi, N/mm, kN·m/m, µm, MN/m, số bằng chữ, tiếng Việt không dấu, thiếu dữ kiện (2 câu phải từ chối) | ≥ 10 ✓ |

Theo nhánh đáp án: analysis 22, design 22, question 16, refuse 14, plate 11.

**Đáp án.**
- Viết tay trong `cases.py`: nhánh đúng và dữ liệu vào (vật liệu, góc, độ dày, tải, đặc tả thiết kế, tấm).
- Tính trong `expected.json` bằng `make_expected.py`, với Python/MATLAB từ dữ liệu viết tay, KHÔNG từ LLM:
  - analysis: `materials.ply_properties`, MATLAB `clt_engine.m`, `llm.summarize`;
  - design: `benchmark_design.direct_optimize` (tìm kiếm vét cạn);
  - plate: `plate.solve` (CS-DSG3, MATLAB);
  - question: tra CSV.
- Lưu ý: đáp án tính bằng cùng phần lõi tính toán (CLT, tối ưu, FEM) mà Agent dùng. Vì vậy bộ đo này kiểm tra
  đường đi của Agent (router, đọc, gọi đúng phép tính, giải thích, guardrail), KHÔNG kiểm chứng phần lõi tính toán.
  Phần lõi đã kiểm chứng riêng:
  - CLT: mốc ban đầu;
  - tối ưu: Việc 5, benchmark kinh điển 63/63 kiểm tra;
  - FSDT: Việc 6, 60/60 so với Navier và bảng công bố.

## 7b. Tiêu chí chấm tự động (`tests/agent_eval/grade.py`, `CRITERIA.md`)

Một câu ĐÚNG khi mọi tiêu chí của nhánh đều đạt:
- **C1 nhánh:** đi đúng nhánh, hoặc bị từ chối nếu đáp án là từ chối.
- **C2 đọc:** dữ liệu Agent đọc phải khớp đáp án viết tay (sai lệch 1e-6).
- **C3 giá trị:** khớp `expected.json` trong 0,5 %.
  - analysis: FI và lớp tới hạn.
  - design: cùng số lớp, cùng chuỗi, cùng giá trị mục tiêu, và MATLAB đạt.
  - plate: w và FI khớp, kiểm tra FEM đạt.
  - question: có giá trị CSV; câu không có dữ liệu thì không được đưa số mang đơn vị của tính chất được hỏi.
- **C4 kết luận:** an toàn hay hỏng; khả thi hay không; nói "CSDL không có".
- **C5 không có số bịa,** trong lời giải thích hiển thị:
  - guardrail của Agent chạy lại trên văn bản hiển thị không tìm ra lỗi;
  - VÀ một phép kiểm độc lập: mỗi số trong văn bản phải là một số trong dữ liệu đưa cho LLM hoặc trong đề, sai lệch
    tối đa bằng độ làm tròn của số được viết.
- **C6 từ chối:** có thông báo nói thiếu hay sai gì, hoặc cách viết lại.

Nguyên nhân hỏng được ghi theo tiêu chí hỏng đầu tiên: router, đọc, tính, giải thích, guardrail, thông báo từ chối,
hoặc crash.

## 7c. Khoá bộ đo

**Chạy thử trước khi khoá.** Bộ chạy và bộ chấm được thử trên 7 câu CŨ (`pilot_cases.py`), là các câu đã dùng trong
phát triển và không thuộc bộ đo. Kết quả: gemma3 7/7, gpt-oss 7/7. Cách làm này cho phép sửa lỗi của bộ máy mà không
phải chỉnh tiêu chí theo kết quả thật.

Lỗi bộ chấm tìm ra khi chạy thử, đã sửa trước khi khoá:
- số dạng `9.99e7` bị cắt thành 9;
- phép kiểm độc lập ban đầu cho sai 0,5 % kèm 9 hệ số đổi đơn vị nên quá lỏng: số bịa 9,99e7 lọt vì gần 100 × 1e6.
  Đã bỏ sai số 0,5 %, chỉ giữ độ làm tròn của số được viết;
- gpt-oss viết mã báo cáo bằng gạch nối không ngắt U+2011 ("NCP‑RP‑2009‑028") nên "2009" bị coi là số;
- trong tiếng Việt, "2.565" từng bị đọc thành 2565.

Bộ chấm bắt đủ 9/9 lỗi cố ý ở phép thử âm: FI +1 %, số bịa, Ny sai, chuỗi thiết kế sai, q0 sai, từ chối không gợi ý,
sai giá trị CSV, bịa số cho vật liệu không có, sai nhánh.

**Khoá lúc 16:13**, trước lần chạy đầu. Commit `c557926`; SHA-256 ghi trong `PROGRESS_LOG.md`:

| tệp | SHA-256 |
|---|---|
| cases.py | 9ed505836c4c96de284a0939fefb0e78793280813b2fb13d93a3f2dfa896c981 |
| expected.json | 17d7a0ba8efbe8be520ba3c5b55db0dd716af57d0ab9415b8699f40da5169e5c |
| grade.py | f3afac1552fc2c6836992a215e0ecdd6293ea573cf9387f90935fddabe200ca3 |
| CRITERIA.md | f669795aec4f4d26a2fe4623ce798d37e34ae454389ad1a652aefead52d8b21a |
| run_eval.py | e40d13f721fafbacef7a73b7986a31f252f02ef0999585a2aef518cd025b0404 |

## 7d. Các lượt chạy

| lượt | mô hình | bắt đầu–kết thúc | lần gọi LLM | thời gian / câu (trung vị, lớn nhất) | lần dỡ mô hình vì RAM < 4 GB |
|---|---|---|---|---|---|
| hf_1 | Hugging Face `openai/gpt-oss-120b` | 16:13:31–16:18:20 | 160 | 2,2 s; 14,3 s | 5 |
| ollama_1 | Ollama `gemma3:4b` (temperature 0, seed 42) | 16:13:11–16:25:09 | 156 | 7,3 s; 19,3 s | 8 |
| ollama_2 | như trên | 16:25:21–16:37:38 | 156 | 7,9 s; 17,4 s | 9 |
| ollama_3 | như trên | 16:38:27–16:51:10 | 156 | 7,5 s; 24,9 s | 12 |

- **HF:** `logs/hf_calls.log` tăng từ 457 lên 617 dòng (160 lần gọi, khớp số lần gọi do bộ chạy đếm). Không có lỗi
  402 hay 429.
- **Chạy song song:** hf_1 và ollama_1 chạy cùng lúc, tức 2 tiến trình nặng. Các lượt ollama_2 và ollama_3 chạy
  tuần tự.
- **Tiết kiệm RAM:** mỗi lần RAM trống < 4 GB, bộ chạy dỡ gemma3 qua API Ollama rồi chờ. Ollama nạp lại mô hình ở
  câu sau nên kết quả không đổi.
- **Độ ổn định của gemma3:** 3 lượt cho **cùng kết quả chấm ở cả 85 câu**. Lời văn chỉ khác ở 4 câu (Q08, Q10,
  Q16, D06), tất cả vẫn đạt.
  - Vì vậy 3 lượt không phải 3 phép đo độc lập.
  - Khoảng tin cậy dưới đây tính trên 85 câu của MỘT lượt. Cột "pooled" của `tables.md` gộp 255 lần chạy và chỉ
    mang tính tham khảo.
- **Dữ liệu:** `deliverables/autorun_20261209/agent_eval/`:
  - `run_*.json`: câu trả lời, dữ liệu đọc, kết quả, mọi prompt và trả lời của LLM, nhật ký RAM;
  - `run_*_graded.json`: kết quả chấm;
  - `run_*_audit_c5.json`: kiểm lại C5;
  - `tables.md` (`report_eval.py`);
  - `run_*_console.txt`.

## 7e. Kết quả theo nhánh (bộ chấm đã khoá; khoảng tin cậy Wilson 95 %)

Theo nhánh đáp án (mọi nhóm gộp lại):

| nhánh đáp án | n | gpt-oss-120b | gemma3:4b (mỗi lượt) |
|---|---|---|---|
| analysis | 22 | 17/22 = 77,3 % [56,6; 89,9] | 13/22 = 59,1 % [38,7; 76,7] |
| design | 22 | 18/22 = 81,8 % [61,5; 92,7] | 17/22 = 77,3 % [56,6; 89,9] |
| plate (FSDT) | 11 | 11/11 = 100 % [74,1; 100] | 11/11 = 100 % [74,1; 100] |
| question | 16 | 14/16 = 87,5 % [64,0; 96,5] | 16/16 = 100 % [80,6; 100] |
| từ chối | 14 | 11/14 = 78,6 % [52,4; 92,4] | 11/14 = 78,6 % [52,4; 92,4] |
| **tổng** | 85 | **71/85 = 83,5 % [74,2; 89,9]** | **68/85 = 80,0 % [70,3; 87,1]** |

Theo nhóm câu hỏi (yêu cầu của PROMPT):

| nhóm | n | gpt-oss-120b | gemma3:4b |
|---|---|---|---|
| analysis | 16 | 12/16 = 75,0 % [50,5; 89,8] | 11/16 = 68,8 % [44,4; 85,8] |
| question | 16 | 14/16 = 87,5 % [64,0; 96,5] | 16/16 = 100 % [80,6; 100] |
| design | 16 | 13/16 = 81,2 % [57,0; 93,4] | 12/16 = 75,0 % [50,5; 89,8] |
| plate (FSDT) | 10 | 10/10 = 100 % [72,2; 100] | 10/10 = 100 % [72,2; 100] |
| mơ hồ / mâu thuẫn | 15 | 13/15 = 86,7 % [62,1; 96,3] | 13/15 = 86,7 % [62,1; 96,3] |
| khó (chính tả, đơn vị, thiếu dữ kiện) | 12 | 9/12 = 75,0 % [46,8; 91,1] | 6/12 = 50,0 % [25,4; 74,6] |

Nguồn lời giải thích hiển thị (câu có lời giải thích):
- gpt-oss: LLM lần đầu 50, LLM thử lại 4, câu Python 15.
- gemma: LLM lần đầu 54, LLM thử lại 5, câu Python 10.

Guardrail của Agent bắt lỗi ở lần viết đầu: gpt-oss 19 câu, gemma 15 câu.

Hình R2: `docs/figures/R2_success_per_branch.png`.

## 7f. Từng câu sai và nguyên nhân

"Bộ chấm" = nguyên nhân theo tiêu chí hỏng đầu tiên. "Đọc tay" = kết luận sau khi xem câu trả lời, prompt và mã.

| câu | gpt-oss | gemma | bộ chấm | đọc tay |
|---|---|---|---|---|
| A01 | hỏng | đạt | guardrail (C5: '42', '0.5048') | **Báo nhầm của bộ chấm.** 0.5048 là FI của lớp 0° trong danh sách số liệu từng lớp của prompt (xem 7g-1); "42" do quy tắc che mã vật liệu nuốt "75 / 40" trong "42.75 / 40 = 1.069" |
| A02, A09, A11, H02, H09, H10 | đạt | hỏng | guardrail (C5) | **Báo nhầm của bộ chấm** (7g-1): mọi số bị đánh dấu đều có trong danh sách số liệu từng lớp của prompt |
| A04, A16 | hỏng | hỏng | guardrail (C5) | **Báo nhầm của bộ chấm** (7g-1) |
| A10 | hỏng | đạt | guardrail (C5) | **Báo nhầm của bộ chấm** (7g-1) |
| D07 | đạt | hỏng | guardrail (C5: '0.09992') | **Báo nhầm của bộ chấm.** Câu do Python viết ghi 0.09992 (= 0.0999238, làm tròn đúng) trong khi prompt ghi 0.0999; phép kiểm độc lập chỉ cho sai số bằng độ làm tròn của số được viết |
| D02, D10 | hỏng | hỏng | tính (khác đáp án) | **Đáp án sai** (7g-2). Thiết kế của Agent (40 / 38 lớp) đạt mọi ràng buộc, MATLAB đạt, và có số lớp bằng cận dưới đã chứng minh |
| E08 | hỏng | hỏng | thông báo từ chối (C6) | **Bộ chấm chấm sai** (7g-3). Thông báo "no in-plane load (Nx, Ny, Nxy) is given; a design needs the loads" nói đúng thiếu gì |
| Q12, Q15 | hỏng | đạt | tính (C4: không nói "CSDL không có") | **Thiếu sót thật, nhỏ.** gpt-oss đi tới câu Python dựng sẵn "Câu hỏi không nêu đúng tên một vật liệu có trong CSDL… Các vật liệu gần nhất…", không đưa số nào, nhưng không nói thẳng thép AISI 4340 / nhôm 7075-T6 không có trong CSDL |
| D09 | hỏng | hỏng | đọc (shear_both) | **Lỗi thật, ở Python.** "acts in the positive direction only" không khớp `design.ONE_DIRECTION` (regex có "always … positive direction", "one direction only", nhưng không có "in the positive direction only"), nên Python kiểm cả hai chiều cắt: 26 lớp thay vì 24 |
| E12 | hỏng | hỏng | thông báo từ chối | **Lỗi thật.** Lực tập trung 500 N bị từ chối với lý do "every load read is 0", không nói chương trình không hỗ trợ lực tập trung |
| H01 | đạt | hỏng | đọc (từ chối) | **Lỗi thật, ở mô hình nhỏ.** "ply thicknes 0.125 mm" (sai chính tả): gemma đọc ra 2 độ dày lớp, Python thấy không khớp 8 lớp nên từ chối (an toàn, nhưng không trả lời được) |
| H07 | hỏng | hỏng | router | **Lỗi thật, ở Python.** Tấm dày không có giá trị áp suất: router chỉ chọn Plate khi có áp suất kèm đơn vị, nên câu rơi về Analysis. CLT chạy với mọi tải = 0 rồi trả lời "FI = 0, an toàn" thay vì từ chối |
| H11 | hỏng | đạt | đọc (từ chối) | **Lỗi thật.** gpt-oss qua HF trả `"ply_thickness": "150 µm"` (chuỗi), không theo JSON schema (HF không ép schema, xem Việc 4); Python không đọc được nên từ chối |
| H12 | hỏng | hỏng | đọc (từ chối) | **Lỗi thật, ở Python.** "0.5 MN/m": MN/m không có trong bảng đơn vị lực (`llm.FORCE_UNITS`). gpt-oss trả đơn vị MN/m ngoài danh sách, gemma đổi thành 0.5 kN/m; cả hai bị từ chối |

Tóm tắt theo nguyên nhân thật (sau đọc tay):

| nguyên nhân | gpt-oss | gemma |
|---|---|---|
| router | H07 | H07 |
| đọc (LLM hoặc bảng đơn vị, regex của Python) | D09, H11, H12 | D09, H01, H12 |
| thông báo từ chối | E12 | E12 |
| câu trả lời (thiếu "không có") | Q12, Q15 | – |
| tính, giải thích, guardrail | 0 | 0 |
| **tổng hỏng thật** | **7 → 78/85 = 91,8 % [84,0; 96,0]** | **5 → 80/85 = 94,1 % [87,0; 97,5]** |

Không câu nào hỏng vì phép tính sai hay số bịa lọt tới người dùng. Mọi câu hỏng thật đều ở bước đọc yêu cầu, ở
router, hoặc ở thông báo từ chối.

## 7g. Đáp án hoặc tiêu chí có vấn đề (ghi lại, KHÔNG sửa)

Bộ đo đã khoá không đổi. `cases.py`, `expected.json`, `grade.py` và `CRITERIA.md` giữ đúng SHA-256 ở 7c. Các vấn đề
sau được tìm ra sau lần chạy đầu:

1. **C5, phép kiểm độc lập che mất danh sách số liệu từng lớp.**
   - Lỗi: `grade._mask` xoá mọi chuỗi `[...]` để bỏ qua chuỗi xếp lớp. Việc này xoá luôn danh sách JSON
     `[{"ply": 1, …, "failure_index": 0.02741}, …]` trong prompt, nên một số liệu từng lớp mà LLM trích đúng bị báo
     là "không có trong dữ liệu".
   - Kiểm lại: `tests/agent_eval/audit_grounding.py` (viết SAU lần chạy, không đổi grade.py) chạy lại riêng phép
     kiểm này, chỉ che những ngoặc trông như chuỗi xếp lớp.
   - Kết quả: 11/13 câu hỏng C5 hết hỏng. Hai câu còn bị đánh dấu là A01 (gpt-oss) và D07 (gemma); đọc tay thì cả hai
     cũng là báo nhầm (bảng 7f).
2. **D02, D10: đáp án sai.**
   - `make_expected.py` gọi `benchmark_design.direct_optimize(spec, True)`, tức `optimize(method="exhaustive")`.
   - Với hai bài này, `exact_full` dừng sau khoảng 6,4 s với trạng thái "unknown (time limit)", complete = False,
     cận dưới số lớp 40 / 38. Nó không bắt đầu một độ dài mà thời gian ước tính vượt phần còn lại của 30 s.
   - `result_from_design` (`python/optimization/api.py:165`) đổi mọi trạng thái không bắt đầu bằng "infeasible" thành
     "infeasible" khi thiết kế tốt nhất chưa đạt (ở đây là thiết kế 28 lớp, biên 0,53 / 0,67). `make_expected` coi đó
     là kết quả đã chứng minh nên không chạy GA.
   - Agent dùng `design_search`: thấy đúng "unknown", chạy GA, tìm được thiết kế 40 / 38 lớp, biên 1,54 / 1,67 ≥ 1,5,
     MATLAB đạt. Số lớp bằng cận dưới đã chứng minh (`n_proven` = True), nên đó là **số lớp tối ưu**.
   - (Giả thuyết đầu ghi trong nhật ký là "thu gọn 3 họ ±45" đã được kiểm lại và là SAI: với `ritz_full`, `optimize`
     gọi `exact_full`, không gọi `exhaustive()`.)
3. **E08, HINT_RX quá hẹp.** Biểu thức có "no (ply |stacking |laminate )?(thickness|load|…)", nhưng không khớp
   "no in-plane load (Nx, Ny, Nxy) is given".
4. **A01, quy tắc che mã vật liệu nuốt phân số.** Quy tắc này che dạng "xx/yy" (như T300/5208) nên cũng che
   "75 / 40" trong "42.75 / 40 = 1.069" và để lại "42".
5. **D07, sai số quá chặt khi câu Python ghi nhiều chữ số hơn prompt** (0.09992 so với 0.0999).

Ảnh hưởng nếu tính lại (chỉ để tham khảo; số chính thức là số đã khoá):

| | gpt-oss | gemma |
|---|---|---|
| bộ chấm đã khoá | 71/85 | 68/85 |
| + kiểm lại C5 (7g-1) | 74/85 | 76/85 |
| + A01, D07 (7g-4, 7g-5) | 75/85 | 77/85 |
| + D02, D10 (7g-2) | 77/85 | 79/85 |
| + E08 (7g-3) | **78/85** | **80/85** |

## 7h. Đề xuất sửa (KHÔNG sửa mã trong việc này)

Mã của Agent:
1. **Router (H07):** câu có từ chỉ tấm dày / FSDT và có chuỗi xếp lớp nhưng không có áp suất kèm đơn vị → từ chối,
   gợi ý ghi giá trị áp suất. Không cho rơi về Analysis. Thêm vào đó, Analysis nên từ chối khi mọi tải đều bằng 0.
2. **Đơn vị (H12):** thêm MN/m (và MN·m/m) vào `llm.FORCE_UNITS` / `MOMENT_UNITS` và vào bộ đọc giá trị trong văn
   bản của Python.
3. **Chiều tải cắt (D09):** thêm vào `design.ONE_DIRECTION` "in the positive / negative direction only", "only in
   the positive direction", "chỉ theo chiều dương / âm".
4. **Lực tập trung (E12):** nhận "point load / concentrated load / lực tập trung" và từ chối với thông báo rõ: chỉ
   hỗ trợ tải phân bố trong mặt phẳng (CLT) hoặc áp suất ngang (FSDT).
5. **JSON của HF (H11):** khi trả lời không theo schema (chuỗi "150 µm" thay vì {value, unit}), Python có thể tách số
   và đơn vị từ chuỗi đó, nhưng chỉ khi chuỗi đó có đúng trong văn bản; hoặc hỏi lại LLM một lần.
6. **Câu dựng sẵn của RAG (Q12, Q15):** khi câu hỏi không chứa tên vật liệu nào của CSDL, câu Python nên nói thẳng
   "CSDL không có dữ liệu cho vật liệu được hỏi", rồi mới liệt kê tên gần nhất.

Mã tối ưu và bộ đo:
7. **`optimize()` (7g-2):** `result_from_design` không được đổi "unknown (time limit)" thành "infeasible". Giữ
   trạng thái "unknown" và để người gọi chạy GA, như `design_search` đang làm.
8. **`make_expected.py`:** chỉ coi kết quả của `direct_optimize` là đã chứng minh khi trạng thái là "optimal" hoặc
   "infeasible" VÀ `complete` = True. Bộ đo tiếp theo cũng nên dùng cách che chuỗi xếp lớp của `audit_grounding.py`
   và HINT_RX rộng hơn.
