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
- gemma3:4b (1 lần): CHƯA có kết quả, lượt chạy bị dừng vì máy thiếu RAM (xem "Kiểm tra chung").
- `tests/agent_eval/run_eval.py` chờ tối đa 10 phút khi RAM trống dưới 4 GB (máy đang còn 2,5–3 GB), nên mỗi lượt bị chậm
  10 phút. Giữ nguyên cơ chế này.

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
- `LICENSE` (MIT nguyên văn, sau đó là phạm vi và ngoại lệ), `LICENSE-data` (phạm vi, ngoại lệ, rồi toàn văn CC BY 4.0
  lấy từ trang của Creative Commons).
- README có mục License; không ghi tên tác giả vì `tests/check_readme.py` coi đó là lỗi.
- Câu cũ "chưa có tệp LICENSE": sửa ở 2 báo cáo của đợt 09/12 và ở `PR_DESCRIPTION.md` cục bộ của đợt đó; câu tương ứng
  trong `NOTICE.md` và `matlab/fsdt/README.md` cũng được cập nhật (điều khoản không đổi).

## Kiểm tra chung
Lúc 17:03 hai lượt chạy nền bị dừng vì máy gần hết RAM, trước khi có kết quả: H11 với gemma3:4b, và so sánh
`design_search` trước/sau trên các yêu cầu thiết kế (phần "sau" chạy xong, phần "trước" chưa). Không tự chạy lại; sau
đó chỉ chạy các bước không cần MATLAB và Ollama.

Đã chạy (so với `deliverables/data_v2/run_checks/`):

| bước | kết quả | so với baseline |
|---|---|---|
| test_checks, test_explain_checks, test_design_checks, guardrail_compare, guardrail_wiring, rag_guarantee | ALL PASS | đầu ra giống hệt |
| test_ml | exit 0 | đầu ra giống hệt |
| fsdt_plate_mode | 47/47 | đầu ra giống hệt |
| benchmarks_classic | 60/60 | cùng điểm |
| pytest_optimization, không có 4 kiểm thử MATLAB | 172 đạt | baseline 154 gồm 4 kiểm thử MATLAB; nay thêm 22 kiểm thử trạng thái (176 tất cả) |
| unit_reader (mới) | 172/172 | - |

CHƯA chạy:
- demo_reference, demo_analysis, demo_design, fsdt_validation và 4 kiểm thử MATLAB của pytest;
- H11 với gemma3:4b;
- các kiểm thử LLM liên quan Việc 1 (gemma3:4b đầy đủ, gpt-oss-120b mỗi câu 1 lần). Vì vậy danh sách đơn vị mở rộng
  trong JSON schema chưa được kiểm lại bằng gemma3;
- so sánh trực tiếp `design_search` trước/sau. Hiện chỉ dựa vào mã: hàm này không đổi và `exact_full` chỉ có thêm khóa.

Lượt gọi Hugging Face của đợt này: 3 (1 gọi thử, 2 cho H11), `logs/hf_calls.log` từ 746 lên 749 dòng.
