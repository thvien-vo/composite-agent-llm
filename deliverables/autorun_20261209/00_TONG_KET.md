# Tổng kết đợt autorun 09/12/2026

- **Nhánh:** `autorun-20261209`, tạo từ `main` @ eb05e41. Chưa gộp vào main, chưa push.
- **Thời gian:** 11:41 – 17:35 (đồng hồ máy).
- **Mô hình:**
  - gpt-oss-120b qua Hugging Face: mô hình chính, có từ 13:14 khi lên gói Pro, mỗi câu 1 lần;
  - gemma3:4b qua Ollama: dự phòng offline, temperature 0, seed 42.
- **Lượt gọi HF:** `logs/hf_calls.log` có 746 dòng lúc kết thúc. Không có lỗi 402 hay 429 từ khi lên Pro.

## 1. Các việc

| việc | trạng thái | thời gian (hạn) | kết quả chính | báo cáo |
|---|---|---|---|---|
| 0. Chuẩn bị | xong | 11:41–12:20 (30 phút; vượt 9 phút vì chờ mốc benchmark LLM) | mốc kiểm thử, seed Ollama 42, bộ chạy `tests/run_checks.py` | `baseline_tests.md` |
| 1. Tra nguồn, rà soát | xong | ~11:45–11:55 (1 giờ) | nguồn của mọi số cũ; bản đồ 16 chỗ hiển thị số; tìm được mã CS-DSG3 của Project A | `01_ra_soat.md` |
| 2. RAG "không đúng tên thì không đưa số" | xong | 12:20–12:30, bổ sung gpt-oss 17:12 (3 giờ) | gemma bộ A 12/39 → 39/39; gpt-oss 12/13 → 13/13; bộ B giữ đúng | `02_rag_no_guess.md` |
| 3. Guardrail mọi con số + phép so sánh | xong | 12:30–12:55, bổ sung gpt-oss 17:14 (3 giờ) | 15/15 chỗ có số được kiểm tra hoặc đúng do cách tạo; luật so sánh mới | `03_guardrail.md` |
| 4. max_stiffness trong nhánh Design | xong; **phát biểu chờ thầy duyệt** | 12:56–14:13 (5 giờ) | e2e 10/10 với cả hai mô hình; 8/8 ca trùng `results.csv` | `04_max_stiffness.md` |
| 5. Benchmark kinh điển | xong | 14:13–14:43 (4 giờ) | 26/26 giá trị in trong 0,032 %; 63/63 kiểm tra | `05_benchmark_kinh_dien.md` |
| 6. FSDT + FEM | xong (phạm vi hẹp) | 14:45–16:06 (8 giờ) | kiểm chứng 60/60; chế độ tấm 47/47; e2e 8/8 với cả hai mô hình | `06_fsdt_fem.md` |
| 7. Tỉ lệ thành công | xong | 16:07–16:56 (5 giờ) | gpt-oss 71/85, gemma 68/85 (bộ chấm đã khoá) | `07_agent_eval.md` |
| 8. Hình cho bài báo | xong | 16:31–17:00 (6 giờ) | F1–F7, R1–R4; nguồn mọi số trong `docs/figures/SOURCES.md` | `08_hinh_ve.md` |
| 9. README tiếng Anh | xong | 17:00–17:10 (3 giờ) | README mới; kiểm tra liên kết ALL PASS | `09_readme.md` |
| 10. Hồi quy cuối + tổng kết | xong | 17:11–17:35 | xem mục 5 | tệp này |

Không việc nào phải dừng vì hết giờ hay hỏng 3 lần.

## 2. Đối chiếu abstract (A1–A7)

| ý | bằng chứng (tệp, con số) | mức đạt | cách nói trung thực |
|---|---|---|---|
| **A1** LLM chỉ đọc và giải thích | LLM chỉ làm 3 việc: điền phiếu JSON (`schemas.py`, `llm.py`), xác nhận lời lẽ yếu ở router, viết lời giải thích. 16 chỗ hiển thị số (`01_ra_soat.md` 1c): mọi số do Python/MATLAB tính hoặc chép từ đề rồi đối chiếu với đề (`03_guardrail.md` 3f). | **Đạt** | "The LLM reads the request into a fixed form and writes the explanation; every number shown is computed by the CLT, FSDT or optimisation code, or copied from the request and checked against it." |
| **A2** CLT + FSDT + FEM | CLT: `clt_engine.m`, Python và MATLAB khớp 60/60, sai lệch 2,5e-15. FSDT: CS-DSG3 (MATLAB), kiểm chứng 60/60; Navier khớp bảng công bố 8/8, ≤ 0,061 %; FEM khớp Navier ≤ 0,5 % ở a/h 4–100; e2e 8/8 với cả hai mô hình; Việc 7, nhánh tấm 11/11 với cả hai mô hình. | **Đạt, phạm vi hẹp** | "CLT for laminate analysis, and FSDT with CS-DSG3 finite elements for simply supported rectangular plates under transverse pressure, checked against Navier solutions and published FSDT values." Không nói FEM tổng quát; nói rõ phần tử lấy từ mã CS-DSG3 có sẵn. |
| **A3** RAG + Random Forest | RAG có cổng đúng tên: bộ A gemma 12/39 → 39/39, gpt-oss 12/13 → 13/13; bộ B 42/42 (gemma) và 14/14 khi đọc tay (gpt-oss); RAG dev 12/12, holdout 6/6 với cả hai mô hình. RF: LOOCV R² 0,44 (E1), 0,30 (G12), 0,31 (Xt); 6 tính chất còn lại ≤ 0,13 hoặc âm. | **Đạt một phần** | Hai điểm lệch với câu abstract. (1) Ở nhánh tính toán, tính chất lấy bằng tra bảng theo đúng tên (`materials.py`); RAG chỉ dùng cho nhánh hỏi đáp. (2) RF cho giá trị tham khảo khi đề chỉ nêu nhóm vật liệu (CFRP, GFRP, Kevlar); nó KHÔNG điền ô trống của một vật liệu có tên. Nên nói: "Properties come from a database of 25 lamina systems (exact names); questions are answered by retrieval with sources; for a generic material class a Random Forest gives reference values." |
| **A4** Guardrail kiểm tra MỌI con số | `03_guardrail.md` 3f: 15/15 chỗ có số được kiểm tra hoặc đúng do cách tạo; 3/3 chỗ LLM viết đi qua guardrail (số, tên đại lượng, so sánh, kết luận). RAG: mọi số tính chất phải là giá trị của đúng dòng. Việc 7: guardrail chặn câu đầu 19 lần (gpt-oss) và 15 lần (gemma); không số bịa nào đến người dùng (đọc tay). | **Đạt cho các con số**; chưa phải mọi ý | "Before an explanation is shown, Python checks every number in it against the computed data, with its quantity name, every comparison with a threshold and the verdict; on failure there is one retry, then a text written by Python." Không nói "eliminates hallucinations": câu định tính không có số không được kiểm tra. Việc 6 từng thấy một quan hệ sai giữa hai số lọt qua, sau đó đã thêm `relation_issues`. |
| **A5** Tìm chính xác + GA; khối lượng nhỏ nhất HOẶC độ cứng lớn nhất | Ít lớp nhất: 15/16 bài chứng minh được tối ưu; GA + LS 300/300 (`BAO_CAO_LOP1.md`). Cứng nhất: 14 tối ưu chứng minh, 1 chưa xong (C5 0,125 mm, khoảng cách 0,455 %), 1 vô nghiệm (`stiffness_step2`). Agent: e2e max_stiffness 10/10 với cả hai mô hình; benchmark thiết kế 22/22 (gemma), 21/22 rồi 22/22 (gpt-oss). Việc 7, nhánh design: 18/22 (gpt-oss), 17/22 (gemma); D02, D10 là đáp án sai. | **Đạt, có hai điều kiện** | "Khối lượng nhỏ nhất" thực chất là ít lớp nhất: dữ liệu không có khối lượng riêng, nên với một vật liệu hai cách nói tương đương. Phát biểu "cứng nhất" đang chờ thầy duyệt. Nên nói: "stacking sequences for the fewest plies, or for the largest buckling factor or smallest compliance at a fixed ply count, by exact search with proven bounds and a GA with local search when the exact search cannot finish". |
| **A6** Tỉ lệ thành công | `07_agent_eval.md`: 85 câu mới, bộ chấm khoá SHA-256 trước lần chạy đầu. gpt-oss 71/85 = 83,5 % [74,2; 89,9]; gemma 68/85 = 80,0 % [70,3; 87,1]. Sau khi đọc tay: 78/85 và 80/85. | **Đạt (đã đo)** | "On 85 new requests written before the first run, 71 (gpt-oss-120b) and 68 (gemma3:4b) were answered correctly under a grader fixed in advance." Luôn kèm khoảng tin cậy, và nói rõ bộ câu nhỏ, do nhóm tự viết. Không nói "high success rate". |
| **A7** Tái tạo chính xác benchmark kinh điển | `05_benchmark_kinh_dien.md`: Le Riche & Haftka, cùng mô hình của nguồn. 26/26 giá trị in trong 0,032 %, 25/26 trong 0,00015 %. Tối ưu chính xác: 3/4 bằng công bố, 1 tốt hơn GA công bố +0,031 %. Khối lượng nhỏ nhất: 48 lớp ở 3/3 load case. 63/63 kiểm tra. Một số lệch > 1 %: thiết kế 52 lớp LC1, nguồn gọi là "obtained". | **Đạt một phần** về chữ "chính xác" | 14/26 giá trị khác số in ở chữ số cuối (tối đa 2 đơn vị). Chỉ có một họ bài (Le Riche & Haftka), và đọc qua luận án 1994, không phải bài AIAA 1993. Nên nói: "reproduced the Le Riche & Haftka buckling benchmarks within 0.032 % of the printed values, including the published optima and the 48-ply minimum-mass designs". |

## 3. Các con số chính (trước → sau)

| đại lượng | trước đợt | sau đợt | nguồn |
|---|---|---|---|
| RAG, tên không có trong CSDL mà vẫn có số (gemma, 3 lượt) | 27/39 câu sai (12/39 đúng) | 0/39 sai | `rag_no_guess/before.md`, `after.md` |
| Như trên, gpt-oss (1 lượt) | 1/13 sai (A9) | 0/13 sai | `rag_no_guess/*_gptoss.md` |
| Chỗ LLM viết số mà có kiểm tra phép so sánh | 1/3 (chỉ Analysis, chỉ so với 1) | 3/3 (so sánh tổng quát) | `03_guardrail.md` 3a |
| Mục tiêu thiết kế trong Agent | ít lớp nhất ("stiffest" bị từ chối) | ít lớp nhất + cứng nhất (e2e 10/10 với cả hai mô hình) | `04_max_stiffness.md` |
| Benchmark kinh điển đã tái tạo | 3 tối ưu công bố + bài khối lượng nhỏ nhất 48 lớp (báo cáo Lớp 1, không có bộ kiểm tra tự động) | 26 giá trị in + 4 tối ưu + 3 load case khối lượng nhỏ nhất; 63/63 kiểm tra tự động | `05_benchmark_kinh_dien.md` |
| Tấm dày FSDT | không có (đề bị từ chối) | nhánh tấm; kiểm chứng 60/60; e2e 8/8 với cả hai mô hình | `06_fsdt_fem.md` |
| Tỉ lệ thành công đo được | chưa có | gpt-oss 71/85, gemma 68/85 (đã khoá) | `07_agent_eval.md` |
| Benchmark LLM cũ, gemma | old28 28/28, new 16/16, RAG 12/12 + 6/6, design 21/21 | giống mốc: old28 28/28, new 16/16, RAG 12/12 + 6/6; design 22/22 (bộ đề mở rộng ở Việc 4) | `baseline_tests.md`, mục 5 |
| Benchmark LLM cũ, gpt-oss | 402, không chạy được | old28 27/28 (T5 bị từ chối), new 16/16, RAG 12/12 + 6/6, design 21/22 → 22/22 | `03_guardrail.md` (bổ sung), `04_max_stiffness.md` |
| pytest tối ưu | 154 passed | 154 passed | mục 5 |

## 4. Commit trên nhánh `autorun-20261209`

| commit | giờ | nội dung |
|---|---|---|
| `34c2c94` | 12:13 | Fix the Ollama seed; add a runner for all checks |
| `bf9cd40` | 12:26 | RAG: give property values only for exactly named materials and check every number |
| `705c926` | 12:26 | Add autorun reports for tasks 0-2 |
| `00e9a0d` | 12:27 | Add autorun test outputs for the baseline and the RAG fix |
| `3854907` | 13:00 | Guardrail: check comparisons in every explanation; self-check pre-built text |
| `054f5a1` | 13:00 | Add autorun report for task 3 (guardrail) |
| `3b2b171` | 13:00 | Add autorun test outputs after task 3 |
| `b303081` | 13:58 | Design: stiffest-laminate mode (max_stiffness) in the agent; HF router fix |
| `1cb7034` | 14:13 | Router: read the design confirmation under any key; state the 16x16 top-k check |
| `3302e13` | 14:13 | Add autorun report for task 4 (stiffest laminate) |
| `afb9f33` | 14:13 | Add autorun test outputs after task 4 |
| `9f3a93c` | 14:43 | Benchmarks: Le Riche & Haftka reproduction suite with sources re-checked |
| `fe3b868` | 14:43 | Add autorun report for task 5 (classical benchmarks) |
| `f296741` | 14:43 | Add autorun test outputs for task 5 |
| `7472e8e` | 16:06 | FSDT plate mode: CS-DSG3 finite elements, Navier checks and plate agent branch |
| `89a4038` | 16:06 | Add autorun report for task 6 (FSDT plate mode) |
| `5215954` | 16:06 | Add autorun test outputs for task 6 |
| `c557926` | 16:12 | Agent success-rate benchmark: 85 requests, answers and grading (locked before first run) |
| `840ced3` | 16:54 | Agent benchmark runs (gpt-oss x1, gemma3 x3), grading, C5 audit and task 7 report |
| `b70c2e9` | 17:00 | Paper figures F1-F7 and R1-R4 with sources, and task 8 report |
| `d59e92d` | 17:10 | Rewrite README in English with figures, sourced results and checks |
| `24e6da1` | 17:17 | RAG no-guess test: add a backend option for the two-model runs |
| `b9dd506` | 17:17 | Add gpt-oss-120b runs for tasks 2 and 3 |
| (commit này) | 17:35 | báo cáo tổng `00_TONG_KET.md` và kết quả hồi quy cuối |

## 5. Hồi quy cuối (Việc 10a)

Mốc so sánh: `baseline_tests.md` (11:57–12:19, mã trước mọi sửa đổi) và các lượt hồi quy sau từng việc. Chạy bằng
`tests/run_checks.py`, mỗi lúc 1 tiến trình nặng. Ollama gemma3:4b, temperature 0, seed 42.

**Phần 1, không LLM + 2 demo** (`final/summary.md`, 17:16–17:21):

| bước | mốc ban đầu | cuối đợt |
|---|---|---|
| test_checks / test_explain_checks / test_design_checks | ALL PASS | ALL PASS |
| test_ml | chạy được | chạy được |
| demo.py (tham chiếu) | PASS | PASS |
| pytest tối ưu | 154 passed | 154 passed |
| Demo Analysis (T300/5208 [0/45/-45/90]s, Nx = 100 N/mm) | FI 0,3405, ABD11 7,637e7, lớp 4, SF 2,937; giải thích LLM sau 1 lần thử lại | giống hệt |
| Demo Design (IM7/8552, Nxy = 40 kN/m) | `[-45/45_2/-45/45/-45_2/45/90/0_2/90]s`, 24 lớp, proven, MATLAB PASS, giải thích LLM | giống hệt |
| guardrail_compare / guardrail_wiring / rag_guarantee (Việc 2–3) | – | ALL PASS |
| benchmarks_classic --quick (Việc 5) | – | 60/60 |
| fsdt_plate_mode / fsdt_validation --quick (Việc 6) | – | 47/47, 37/37 |

**Phần 2, benchmark LLM** (`final_llm/<bước>/summary.md`, 17:22–17:35):
- Mỗi bước chạy riêng; trước bước kiểm tra RAM ≥ 4 GB, sau bước giải phóng mô hình. RAM trống thấp nhất 5,2 GB.

| bước | mốc ban đầu | cuối đợt |
|---|---|---|
| benchmark_llm old28 | 28/28 | 28/28 |
| benchmark_llm new | 16/16 | 16/16 |
| benchmark_rag dev / holdout | 12/12, 6/6 | 12/12, 6/6 |
| benchmark_design --explain | 21/21 (21 đề) | 22/22 (DS15 đổi chủ ý ở Việc 4, thêm DS22) |
| rag_no_guess, 1 lượt (Việc 2) | – | A 13/13, B 14/14; 27/27 câu trả lời giống hệt lượt hồi quy trước |
| max_stiffness e2e (Việc 4) | – | 10/10 |
| fsdt e2e (Việc 6) | – | 8/8 |

**Kết luận:** không hỏng gì mới. Mọi bước có từ mốc ban đầu cho cùng kết quả, hai demo cho cùng con số.

**Trạng thái cuối:**
- nhánh `autorun-20261209`;
- `.joblib` không đổi;
- MATLAB đã đóng;
- Ollama đã giải phóng cả gemma3:4b và nomic-embed-text;
- các tiến trình python còn chạy là eda-agent của người dùng, có từ 11:39, không phải của đợt này.

**Không commit:** `PROMPT.md`, `figures/` (PDF và PNG 600 dpi), `_tmp/`, `docs/figure_refs/`, `docs/figures/src/build/`.
Các mục này nằm trong `.git/info/exclude`.

## 6. Quyết định tôi đã tự chọn

**Môi trường và quy tắc chạy**
1. **RAM:** mức nền của máy đã < 4 GB do ứng dụng của người dùng.
   - Cách đã chọn: chỉ chạy 1 tiến trình nặng mỗi lúc; kiểm tra RAM trước mỗi lần chạy nặng; giải phóng gemma3 khỏi
     Ollama (`keep_alive: 0`) giữa các bước; dừng và chờ khi RAM trống thấp; các lần chạy dài đều chạy tiếp được.
   - Không tắt ứng dụng nào của người dùng.
2. **Seed 42 cho Ollama** (`LLM_SEED`, mặc định 42), commit đầu tiên của đợt.
3. **HF:**
   - lúc đầu đặt `HF_PROVIDER=auto`, không sửa mã;
   - khi "auto" kẹt khi sinh JSON, sửa `llm.py` để gọi nhà cung cấp có tên qua router `/v1` (cerebras);
   - không sửa venv.

**Việc 2–6**
4. **RAG:** câu Python dùng "does not contain" (không dùng "has no") để benchmark RAG R8 có sẵn vẫn đúng. Không đổi
   cách tính điểm tìm kiếm.
5. **max_stiffness:**
   - "stiffest/cứng nhất" chỉ là yêu cầu thiết kế khi đi kèm từ chỉ tấm;
   - có số lớp cố định mà không nêu mục tiêu thì giữ mặc định (biên an toàn lớn nhất);
   - có cả "lightest" và "stiffest" thì giữ lightest và in ghi chú;
   - "stiffest" kèm một khoảng số lớp thì từ chối.
6. **GA:** thử ILS và khởi động lại nhiều lần trên C5 nhưng không tốt hơn, nên giữ nguyên GA của Agent (`04` 4c).
7. **Benchmark kinh điển:**
   - GA chỉ báo cáo, không tính đạt/hỏng;
   - không chạy lại benchmark LLM ở Việc 5 vì mã Agent không đổi.
8. **FSDT:**
   - dùng lại mã CS-DSG3 của Project A thay vì tự viết phần tử;
   - không chép tệp main gốc vì có email cá nhân;
   - không nới tiêu chí 0,5 % mà thêm lưới 128;
   - chế độ nhanh của bộ kiểm chứng dùng lưới 16, 32, 64.

**Việc 7–9**
9. **Bộ đo Việc 7:**
   - khoá `cases.py`, `expected.json`, `grade.py`, `CRITERIA.md`, `run_eval.py` bằng SHA-256 trước lần chạy đầu;
   - lỗi của bộ chấm và đáp án chỉ ghi lại, không sửa;
   - bộ kiểm lại C5 (`audit_grounding.py`) viết sau và báo riêng.
10. **Bộ chấm RAG (`score.py`):** không sửa sau khi thấy báo nhầm ở lượt gpt-oss. Ghi lại và đề xuất cách sửa.
11. **Hình:** dữ liệu poster được tính lại bằng mã dự án chứ không chép số. venv_fig không cài thêm gói cho hình.
12. **README:**
    - bỏ tên tác giả, tên hai người hướng dẫn và URL clone có tên tài khoản, theo quy tắc 9b (mục "Supervisors"
      được thêm lại sau, xem `09_readme.md`);
    - không thêm LICENSE;
    - bỏ các phần chi tiết của README cũ; chúng vẫn còn trong git.
13. **venv_fig:** thêm `markdown-it-py` 4.3.0 và `mdurl` 0.1.2 để xem trước README. `markdown` 3.11.4 cài rồi gỡ.
14. **Báo cáo 05:** sửa một câu sai mà tôi tự phát hiện khi đối chiếu số cho README. Câu cũ: "bằng nhau sau khi làm
    tròn". Thực tế: 14/26 giá trị khác số in ở chữ số cuối.

## 7. Rủi ro còn lại và việc cần anh hoặc thầy quyết định

**Cần quyết định**
1. **Giấy phép mã CS-DSG3** (`matlab/fsdt/csdsg3_source/`): đã được tác giả cho phép, đã ghi công.
   - Tác giả: TS. Nguyễn Sỹ Ngọc (HCMUT, ĐHQG-HCM). Mã được dùng trong dự án với sự cho phép của tác giả.
   - Ghi công ở `matlab/fsdt/csdsg3_source/NOTICE.md`, ở dòng đầu mỗi tệp CS-DSG3 và tệp chuyển thể
     (`csdsg3_laminate_plate.m`, `python/fsdt.py`), và trong README.
   - Phần mã này không thuộc giấy phép chung của repo; dùng lại nơi khác phải xin phép tác giả.
2. **LICENSE:** đã giải quyết ngày 11/12/2026: `LICENSE` (MIT cho mã), `LICENSE-data` (CC BY 4.0 cho dữ liệu và hình),
   README có mục License. (Lúc viết báo cáo này repo chưa có tệp LICENSE.)
3. **Phát biểu bài toán "tấm cứng nhất"** (cách chọn N, hàm mục tiêu, ràng buộc, thứ tự phá hòa): chờ thầy duyệt.
   Nếu thầy đổi thì phải chạy lại Việc 4, R4 và bảng trong README.
4. **Tên tác giả trong README:** đã bỏ theo quy tắc. Nếu muốn ghi lại thì anh tự thêm.

**Lỗi đã biết, chưa sửa**
5. **`optimize(method="exhaustive")`:** khi `exact_full` dừng vì hết giờ ("unknown"), `result_from_design`
   (`python/optimization/api.py:165`) đổi trạng thái thành "infeasible".
   - Hậu quả: đáp án D02, D10 của Việc 7 sai. Agent không bị ảnh hưởng vì dùng `design_search`.
   - Mọi chỗ khác gọi `optimize(method="exhaustive")` cần xem lại.
6. **Router HF không ép JSON schema:** gpt-oss trả số trần, Python phải tự chuyển dạng.
   - Đơn vị lạ ở đường này (µm, MN/m) dẫn tới từ chối hoặc đọc sai: T5 ở old28; các câu µm và MN/m ở Việc 7.
7. **Bộ chấm:**
   - C5 của Việc 7 che mất danh sách số liệu từng lớp;
   - `score.py` của Việc 2 không nhận gạch nối Unicode và số dính chữ.

   Số chính thức vẫn là số của bộ chấm; số sau đọc tay ghi kèm.
8. **Ollama (llama-server) tăng bộ nhớ dần** qua các benchmark dài, có lúc 13 GB bộ nhớ riêng.
   - Một lượt hồi quy (sau Việc 6) bị môi trường dừng vì máy thiếu bộ nhớ, nên đã chạy lại từng bước.
   - Các bộ chạy mới đều giải phóng mô hình khi RAM thấp.

**Giới hạn của bằng chứng**
9. **Bộ câu nhỏ, tự viết:** khoảng tin cậy rộng, khoảng 16 điểm cho tỉ lệ tổng.
10. **Nguồn chưa đọc trực tiếp** (CHƯA CÓ NGUỒN):
    - bài AIAA 1993 của Le Riche & Haftka;
    - Nagendra 1992;
    - Reddy & Chao 1981;
    - sách của Reddy và của Haftka & Gürdal.

    Mọi số đối chiếu lấy từ nguồn đã đọc: luận án Le Riche 1994, Natarajan et al. arXiv:1312.4032.
11. **README trỏ tới báo cáo tiếng Việt.** Nếu repo dành cho người đọc quốc tế, nên có bản tóm tắt tiếng Anh.
