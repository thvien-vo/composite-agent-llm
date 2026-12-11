# Nhật ký đợt 1: sửa 3 lỗi đã biết + thêm giấy phép (2026-12-11)

Nhánh `fixes-and-license`, tách từ `main` (e5266a6, đã gồm bản gộp data-v2). Agent, RAG, Random Forest và demo vẫn
dùng dữ liệu v1 (25 vật liệu). Không sửa venv demo, không ghi đè mô hình hay chỉ mục RAG.

## Chuẩn bị
- `git pull --ff-only`: main đi từ 2710454 tới e5266a6 (61 commit của data-v2 đã được gộp trên web).
- Baseline để so: `deliverables/data_v2/run_checks/summary.md` (2026-12-10, cùng mã `python/` với main hiện tại).

## Việc 1: đơn vị trong câu trả lời của LLM
Nguyên nhân (đọc lại log của `agent_eval/run_hf_1.json`):
- H11: gpt-oss-120b trả `"ply_thickness": "150 µm"`. `quantity_objects` tách được chuỗi nhưng giữ nguyên tên đơn vị
  "µm", trong khi bảng `LENGTH_UNITS` chỉ có "um", nên giá trị bị bỏ và yêu cầu bị từ chối.
- H12: "MN/m" không có trong `FORCE_UNITS` và cũng không có trong mẫu đọc đơn vị của văn bản.

Quyết định:
1. venv demo không có thư viện đơn vị nào (không có pint), nên viết `python/unit_reader.py` bằng Python thuần với bảng
   hệ số rõ ràng. Mọi cách viết được chấp nhận đều nằm trong bảng; ngoài bảng thì không đọc.
2. Không đoán: số không đơn vị, đơn vị lạ, đơn vị khác loại (MPa cho độ dài), hai đơn vị khác nhau, khoảng giá trị,
   và "1,500" (1,5 hay 1500?) đều không đọc. Chữ hoa/thường của tiền tố được giữ nghĩa: "mN/m", "mPa" không phải
   "MN/m", "MPa".
3. Bộ đọc áp dụng ở bước kiểm tra chung của cả hai đường gọi: `llm.quantity_objects`, `llm.read_loads`,
   `plate._stress`. Nhận thêm các dạng sai schema: đơn vị nằm trong giá trị ("40 kN/m"), `{"Nx": "40 kN/m"}`,
   "Nx = 40 kN/m".
4. Phần đọc văn bản của Python cũng phải biết các đơn vị đó (MN/m, mil, cm, ksi...), vì mọi giá trị của LLM đều được
   đối chiếu với văn bản. So cũ/mới trên 169 câu của các bộ benchmark: chỉ H12 thay đổi (nay đọc được 500 000 N/m).
5. Danh sách đơn vị trong JSON schema gửi cho LLM được thêm cm, mil, MN/m, ksi, Msi, in (cạnh tấm); prompt giữ
   nguyên. Kiểm lại bằng gemma3 đầy đủ ở cuối đợt.
6. Từ chối chặt hơn ở bốn chỗ, đều để không mất dữ kiện một cách im lặng:
   - tải viết với đơn vị chương trình không biết ("Nx = 20 kgf/m"): trước đây Ollama (bị ép schema) có thể ghi "N/m"
     và lọt qua kiểm tra; nay từ chối kèm gợi ý;
   - một tải có trong yêu cầu mà không đọc được thì từ chối, không chạy với tải còn lại;
   - Design: độ dày lớp hoặc kích thước tấm có trong yêu cầu mà không đọc được thì từ chối, không dùng giá trị mặc định;
   - lớp dày hơn 5 mm viết bằng đơn vị khác mm và m (cm, in...): từ chối, thay vì chia 1000.
   Giữ nguyên: lớp > 5 mm viết bằng mm hoặc m vẫn bị chia 1000 như cũ (không thuộc việc này; ghi trong báo cáo).

### Chạy lại H11 qua Agent
- gpt-oss-120b (1 lần): đọc đúng 8 lớp × 0,15 mm, Nx = 20 kN/m; chỉ số phá hủy lớn nhất 0,03957, lớp 4, an toàn.
  2 lượt gọi (đọc + giải thích), không lượt hỏng. Lần trước (09/12) bị từ chối.
- gemma3:4b (1 lần): kết quả giống hệt (8 lớp × 0,15 mm, 0,03957, lớp 4, an toàn); 18,9 s.
- `tests/agent_eval/run_eval.py` chờ RAM trống đạt 4 GB; giữ nguyên ngưỡng này. Lượt gemma3 chỉ được khởi động khi máy có
  5 GB trống (lượt trước đó chờ 10 phút không đủ nên không chạy).

## Việc 2: trạng thái khi tìm kiếm chính xác dừng sớm
Nguyên nhân: `result_from_design` đổi mọi trạng thái của một thiết kế dưới hệ số an toàn thành "infeasible", kể cả khi
tìm kiếm chỉ mới dừng. Ngoài ra, thiết kế tìm được trong số lớp đang xét dở bị bỏ qua.

Quyết định:
1. Bốn trạng thái mới chỉ nằm ở `OptimizationResult.status` (hàm `api.result_status`). Từ trạng thái bên trong của các
   hàm tìm kiếm giữ nguyên, vì `design_search` (Agent) đọc trực tiếp chúng. Trường mới: `search_status`,
   `n_lower_bound`, `gap`, `gap_unit`.
2. D02 và D10 không dừng vì hết giờ mà vì giới hạn 3 000 000 cách xếp của `exact_full`. Cùng ý nghĩa (chưa chứng minh
   được), nên cùng nhóm; `search_status` ghi rõ lý do dừng.
3. Không có thiết kế nào để trả: trước đây ném `RuntimeError`, nay trả kết quả rỗng (`stacking_deg` rỗng, `margin` None).
4. GA và NSGA-II không chứng minh được gì nên không còn trả "infeasible"; nay là "no feasible design found" (từ mà
   `design_search` đã dùng).
5. Trường hợp tìm kiếm (mô hình 8×8) báo tối ưu nhưng hệ số 16×16 của thiết kế dưới hệ số an toàn: không phải tối ưu,
   cũng không phải bằng chứng vô nghiệm, nên xếp vào "timeout_no_design". Riêng max_stiffness, khi quy tắc k đã thỏa
   thì chứng minh được, nên là "infeasible".
6. `make_expected.py` (nơi bị ảnh hưởng thật): trước đây bỏ qua GA vì thấy chữ "infeasible", nên D02 và D10 sai. Nay chạy
   GA khi chưa chứng minh được. KHÔNG chạy lại, không sửa `expected.json`.
7. Hai script thí nghiệm `stiffness_step1/2.py` vẫn ghi "optimal" vào CSV, để các tệp kết quả cũ và mới dùng cùng từ.

## Việc 3: nhà cung cấp Hugging Face
- Mặc định "auto"; `HF_PROVIDER` vẫn ghi đè được. `run_demo.bat`, `run_demo.py` không đặt nhà cung cấp nên không phải sửa.
- Giữ một lần thử lại bằng "auto" khi lượt đầu hỏng.
- Gọi thử 1 câu: `logs/hf_calls.log` từ 746 lên 747 dòng, đúng 1 lượt.

## Việc 4: giấy phép
- `LICENSE`: chỉ có nguyên văn MIT, để GitHub nhận ra được (so với bản mẫu MIT của GitHub: giống từng từ).
- `NOTICE`: các phần không thuộc hai giấy phép (mã CS-DSG3, icon và logo).
- `LICENSE-data`: phạm vi (`data/`, `python/composite_lamina_dataset_v4.csv`, `docs/figures/` trừ `assets/`,
  `deliverables/`), rồi toàn văn CC BY 4.0. Tự quyết: ghi thêm các script trong `docs/figures/` và `deliverables/` là mã
  nguồn, thuộc MIT.
- README có mục License; không ghi tên tác giả vì `tests/check_readme.py` coi đó là lỗi.
- Câu cũ "chưa có tệp LICENSE": sửa ở 2 báo cáo của đợt 09/12 và ở `PR_DESCRIPTION.md` cục bộ của đợt đó; câu tương ứng
  trong `NOTICE.md` và `matlab/fsdt/README.md` cũng được cập nhật (điều khoản không đổi).

## Kiểm tra chung
Chạy từng bước một. Bước nào có ngưỡng RAM thì giữ nguyên ngưỡng; không đủ thì không chạy.

### So với baseline `deliverables/data_v2/run_checks/`

| bước | kết quả | so với baseline |
|---|---|---|
| test_checks, test_explain_checks, test_design_checks, guardrail_compare, guardrail_wiring, rag_guarantee | ALL PASS | đầu ra giống hệt |
| test_ml | exit 0 | đầu ra giống hệt |
| fsdt_plate_mode | 47/47 | đầu ra giống hệt |
| benchmarks_classic | 60/60 | cùng điểm |
| unit_reader (mới) | 172/172 | - |
| demo_reference, demo_analysis, demo_design (MATLAB) | exit 0 | đầu ra giống hệt, trừ thời gian |
| fsdt_validation (MATLAB) | 37/37 | đầu ra giống hệt, trừ thời gian |
| pytest_optimization, đủ cả 4 kiểm thử MATLAB | 176 đạt | baseline 154; thêm 22 kiểm thử trạng thái |

### `design_search` trước và sau khi sửa
Chạy mã của `main` và mã của nhánh trên cùng bài toán: 31 bài min_plies / max_margin và 8 bài max_stiffness. Kết quả
giống hệt 39/39 (mọi trường, trừ thời gian). Tệp: `design_search/`.

### Kiểm thử LLM của Việc 1 (baseline: đợt 2026-12-09)

| bộ | gemma3:4b | baseline | gpt-oss-120b (1 lần) | baseline |
|---|---|---|---|---|
| đọc yêu cầu, old28 | 28/28 | 28/28 | 27/28 | 27/28 |
| đọc yêu cầu, new | 16/16 | 16/16 | 16/16 | 16/16 |
| benchmark Design | 22/22 | 22/22 | 22/22 | 22/22 |
| tấm cứng nhất (max_stiffness) | 10/10 | 10/10 | không nằm trong kế hoạch | - |
| tấm FSDT | 8/8 | 8/8 | 8/8 | 8/8 |

- gemma3:4b, hai bộ đọc yêu cầu: từng câu giống hệt baseline (trừ thời gian), nên danh sách đơn vị mở rộng trong JSON
  schema không làm đổi cách đọc.
- gpt-oss-120b, old28: câu hỏng đã đổi. T5 (µm) hỏng ở baseline, nay đạt. T1 hỏng vì mô hình trả JSON cụt (toàn khoảng
  trắng đến hết giới hạn); Python từ chối đúng. Không chạy lại, vì mỗi câu chỉ chạy 1 lần.
- gpt-oss-120b, benchmark Design: chạy không có phần giải thích, để bớt lượt gọi (Việc 1 chỉ liên quan khâu đọc).
  Baseline 22/22 gồm câu DS20 được sửa riêng sau lượt đầu (21/22).

- gemma3:4b, ba bộ chạy theo nhóm (Design 7 nhóm, tấm cứng nhất 4, FSDT 3), gỡ mô hình sau mỗi nhóm. So từng yêu cầu với
  tệp kết quả của baseline:
  - mọi giá trị đọc được, thiết kế, số lớp, hệ số, chỉ số phá hủy, độ võng và kết luận đều giống;
  - khác biệt có chủ đích: benchmark Design ghi "proven_optimal" thay cho "optimal" ở 10 yêu cầu (Việc 2);
  - khác câu chữ của gemma3 ở 4 yêu cầu: lời giải thích của S5, S6 (đều qua kiểm tra của Python) và bản nháp bị loại của
    P2, P5 (người dùng không thấy). Có thể do trạng thái bộ đệm của Ollama khác nhau; chưa kiểm chứng.

### Vì sao tiến trình gemma3 của Ollama phình tới 12 GB
Nguyên nhân: bộ đệm prompt của `llama-server` (chương trình chạy mô hình bên trong Ollama 0.40.21). Log của Ollama ghi
"prompt cache is enabled, size limit: 8192 MiB": mỗi prompt đã xử lý được giữ lại trong RAM, khoảng 250 MiB một prompt, cho
tới 8 GB. Lúc tiến trình đạt 12 050 MB, bộ đệm giữ 31 prompt, 7 154 MiB; phần còn lại khoảng 5 GB là mức bình thường.

| nghi vấn | kết quả kiểm tra |
|---|---|
| num_ctx = 8192 của dự án | không phải: chỉ tốn 160 MiB, nằm trên GPU; ngữ cảnh dài nhất trong log là 2 066 token |
| OLLAMA_KEEP_ALIVE | mặc định 5 phút; chỉ khiến bộ đệm không được xóa khi chạy liên tục |
| nhiều mô hình cùng lúc | không: chỉ có gemma3:4b |
| bị đẩy sang CPU/RAM | không: 35/35 lớp nằm trên GPU |

Xử lý: dự án không đặt giới hạn này và API của Ollama không có tham số cho nó, nên không sửa cấu hình dự án. Giảm num_ctx
không giúp được. Chia nhóm và gỡ mô hình là đủ:

| | chạy liền một mạch | chạy theo nhóm 2–4 yêu cầu |
|---|---|---|
| bộ nhớ của tiến trình mô hình (cấp phát) | 12 050 MB | 5 572–6 585 MB |
| bộ đệm prompt | 7 154 MiB | 287–1 260 MiB |
| RAM trống thấp nhất | 0,09 GB (bộ đọc yêu cầu 28 câu) | 1,50 GB |

Số đo từng nhóm: `llm_gemma3/memory_per_group.jsonl`.

Đề xuất, CHƯA làm và chưa thử vì là cài đặt của Ollama: đặt biến môi trường `LLAMA_ARG_CACHE_RAM=0` (hoặc 1024) cho Ollama.
Đây là biến mà `llama-server --help` ghi cho tùy chọn `--cache-ram`. Tắt bộ đệm có thể làm gemma3 đổi câu chữ, nên cần chạy
lại kiểm thử sau khi đổi.

### Lượt gọi Hugging Face
`logs/hf_calls.log` từ 746 lên 828 dòng, tức 82 lượt: 1 gọi thử, 2 cho H11, 28 old28, 16 new, 22 Design, 13 FSDT.
