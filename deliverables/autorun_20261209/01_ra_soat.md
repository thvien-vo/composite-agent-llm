# 01 — Rà soát hiện trạng (Việc 1, chỉ đọc)

Ngày: 2026-12-09. Nhánh `autorun-20261209`, mã gốc = `main` @ eb05e41. Không sửa mã trong việc này.

## 1a. Nguồn các số benchmark "đọc yêu cầu"

Định nghĩa "đúng hoàn toàn" (ghi ở đầu mỗi file `llm_benchmark_*.md`, do `python/benchmark_llm.py` sinh ra):
*"'fully correct' = final CLT input of the agent (for the 'new' set also the source of the ply properties; 'must
refuse' cases are correct only if the agent stops with a clear error). 'LLM alone' = first LLM answer without the
Python checks against the text"*. So sánh vật liệu, số lớp, góc, chiều dày, 6 thành phần tải với dung sai tương đối
1e-6 (`benchmark_llm.py`, docstring dòng 4-6). Bộ `old28` = DEV (10) + HOLDOUT (6) + HOLDOUT2 (6) + HOLDOUT3 (6)
(`benchmark_llm.py:220`); bộ `new` = 16 đề (14 phải tính, 2 phải từ chối).

| Số trong abstract / README | Giá trị đúng theo file | File (thư mục `deliverables/benchmark/`), dòng | Commit đưa file vào | Ngày chạy |
|---|---|---|---|---|
| gemma3:4b đọc một mình 9/28 | 9/28 (cột "LLM alone") | `llm_benchmark_old28_20261030_1038.md`, dòng 8 (`v5 / ollama`) | 1b292a3 | 2026-10-30 10:38 |
| gemma3:4b đọc một mình 3/16 | 3/16 | `llm_benchmark_new_20261030_1039.md`, dòng 8 | 1b292a3 | 2026-10-30 10:39 |
| có Python kiểm tra 28/28 | 28/28 ("fully correct") | `llm_benchmark_old28_20261030_1038.md`, dòng 8 | 1b292a3 | 2026-10-30 |
| có Python kiểm tra 16/16 | 16/16 (gồm 2/2 từ chối đúng) | `llm_benchmark_new_20261030_1039.md`, dòng 8 | 1b292a3 | 2026-10-30 |
| gpt-oss-120b một mình 28/28 | 28/28 ("LLM alone", bộ old28) | `llm_benchmark_old28_20261027_2157.md`, dòng 8 (`v4-after / hf`) | c1002db | 2026-10-27 21:57 |
| (bổ sung, không có trong abstract) gpt-oss-120b một mình trên bộ new | **8/16** | `llm_benchmark_new_20261027_2158.md`, dòng 8 | c1002db | 2026-10-27 21:58 |
| "original code" 0/28 (gpt-oss) | 0/10 + 0/6 + 0/6 + 0/6 = 0/28 (dòng `v1 / hf`) | `llm_benchmark_dev_20261027_1804.md` d.6; `..._holdout_20261027_1830.md` d.6; `..._holdout2_20261027_1836.md` d.6; `..._holdout3_20261027_1843.md` d.8 | ebc589f (dev), a8522de (3 holdout) | 2026-10-27 18:04-18:43 |
| "original code" 7/28 (gemma) | 4/10 + 2/6 + 0/6 + 1/6 = 7/28 (dòng `v1 / ollama`) | `llm_benchmark_dev_20261027_1821.md` d.6; `..._holdout_20261027_1830.md` d.7; `..._holdout2_20261027_1836.md` d.7; `..._holdout3_20261027_1843.md` d.9 | a8522de | 2026-10-27 18:21-18:43 |

Ghi chú trung thực:
- 0/28 và 7/28 là **tổng của 4 lần chạy riêng** (dev + 3 holdout), không phải một lần chạy 28 đề. Mã v1 ("original")
  là `python/llm_v1_baseline.py`, không đổi giữa các lần, nên cộng được; bảng tổng có trong `PROGRESS.md` dòng 234.
  Nguyên nhân 0/28 với HF: gpt-oss trả tải ở ngoài khóa `"loads"` → mã v1 âm thầm điền 0 (PROGRESS.md dòng 211).
- "gpt-oss-120b một mình 28/28" chỉ đúng với bộ old28; trên bộ new (16 đề, có tải viết bằng lời, vật liệu có tên)
  gpt-oss một mình chỉ 8/16 và cần Python kiểm tra để đạt 16/16. Khi nói phải kèm tên bộ đề.
- Các bộ old28 đã được dùng để sửa prompt/luật (PROGRESS.md dòng 237-238: holdout chỉ "mù" ở lần chạy đầu), nên 28/28
  sau khi sửa không còn là kết quả trên đề mù. Lần chạy đầu trên đề mù của mã cuối: holdout3 gemma 5/6, HF 6/6
  (`llm_benchmark_holdout3_20261027_1843.md` dòng 10-11).
- Tất cả các đề do tác giả tự viết (README, mục Limitations).

## 1b. Quy tắc của `python/router.py` (commit b89e0b7, 2026-10-30)

Hàm `classify(text, backend, use_llm=True)` → `("analysis" | "design" | "question", lý do)` hoặc ném
`UnclearRequest` (từ chối kèm gợi ý `GUIDE`). Trước khi so luật, số viết bằng chữ được đổi sang số
(`numwords.convert`). Tín hiệu (`signals`):

| Tín hiệu | Cách nhận |
|---|---|
| `layup` (chuỗi xếp lớp) | regex `_LAYUP` = `[...]` + hệ số lặp + `s`/`T`/`sym`, và `layup.expand_layup` phải cho ≥ 2 lớp ("[1]" là trích dẫn, bị bỏ) |
| `angle_list` | `llm._angles_from_text`: ≥ 2 góc có ký hiệu độ (`30°, -30°`) hoặc danh sách sau "Ply angles:"; mọi góc trong [-90, 90] |
| `loads` | `llm._load_quantities` (số + đơn vị lực/mô-men trên chiều dài, kể cả bằng chữ) hoặc regex `Nx = <số>` / `Mxy: <số>` / "Nx là ..." |
| `design` (từ thiết kế mạnh) | `DESIGN_CUES`: design/designing, optimi[sz]…, optimum, optimal, lightest, fewest, thinnest, minimum (number of) plies, minimi[sz]e weight/mass/thickness/number of plies, strongest, largest/highest/maximum/max (safety) margin, maximi[sz]e (safety) margin, best stacking/layup/lay-up/laminate, which/what stacking/layup, how many plies, find (the/a) (best/optimum/lightest) stacking/layup/laminate; tiếng Việt: thiết kế, tối ưu, nhẹ nhất, ít lớp nhất, mỏng nhất, bền nhất, bao nhiêu lớp, tìm/chọn thứ tự/cách xếp, biên an toàn lớn nhất |
| `weak_design` | `WEAK_DESIGN_CUES`: I/we need/want/require/am looking for, suggest, recommend, suitable, which/what laminate, that can carry/withstand/take/resist; tôi cần, chúng tôi cần, cần một tấm, đề xuất, gợi ý, nên dùng, phù hợp |
| `question` | `QUESTION_CUES`: câu kết thúc bằng "?", hoặc bắt đầu bằng what/which/give/list/tell me/show me/is there/cho biết/cho tôi biết/liệt kê, hoặc chứa "là bao nhiêu", "là gì", "nào" |

Thứ tự ưu tiên (đúng thứ tự trong mã, dòng 86-109), mỗi đường kèm câu thật đã chạy qua `classify(use_llm=False)`
hôm nay:

| # | Điều kiện | Kết quả | Câu ví dụ (đã chạy) |
|---|---|---|---|
| 1 | có `design` **và** `layup` | từ chối (mâu thuẫn) | "Design the lightest laminate [0/90]s for Nx = 10 kN/m." → REFUSED "gives a stacking sequence ([0/90]s) AND asks for a design" |
| 2 | có `layup`, hoặc có `angle_list` mà không có `design` | analysis | "T300/5208 laminate [0/45/-45/90]s, 0.125 mm plies, Nx = 100 N/mm." → analysis; "CFRP laminate. Ply angles: 0, 45, -45, 90. … Nx=1000 N/m." → analysis (plies [0, 45, -45, 90]) |
| 3 | có `design` | design | "Design the lightest IM7/8552 laminate for a shear load Nxy = 40 kN/m." → design (design, lightest); "Which 24-ply AS4/8552 laminate has the largest safety margin under Nx = -10 kN/m?" → design (dù có "?") |
| 4 | `question` và **không** có `loads` | question | "What is the longitudinal tensile strength Xt of IM7/8552?" → question; "Độ bền cắt S của AS4/8552 là bao nhiêu?" → question |
| 5 | `weak_design` và `loads` và `use_llm` | **gọi LLM** (`CONFIRM_PROMPT`, JSON schema `{kind}`); chỉ nhận nếu LLM trả "design", ngược lại từ chối | "I need a laminate that can carry Nx = -20 kN/m, made of IM7/8552." → (với use_llm=False: REFUSED theo #6; với LLM: design nếu LLM xác nhận) |
| 6 | có `loads` (không layup, không từ thiết kế) | từ chối kèm gợi ý | "CFRP plate, load Nx = 1000 N/m." → REFUSED "gives loads but no stacking sequence and does not ask for a design" |
| 7 | còn lại | từ chối kèm gợi ý | "Hello, how are you" → REFUSED "no stacking sequence, no design request and no question found" |

LLM chỉ được gọi ở đường #5. Câu trả lời của LLM chỉ là nhãn, không có số. Từ chối luôn kèm `GUIDE` (3 câu mẫu).

Phát hiện liên quan đến các việc sau (chưa sửa ở Việc 1):
- "Design the stiffest IM7/8552 laminate with 24 plies for Nxy = 40 kN/m" → router cho **design** (do từ "design"),
  nhưng `design.py` từ chối vì "stiffest" thuộc `OTHER_OBJECTIVE` (dòng 166). "thiết kế tấm cứng nhất 24 lớp …" cũng
  vào design. → Việc 4.
- "IM7/8552 thick plate, a/h = 10, transverse shear, deflection under pressure 10 kPa" → từ chối (#7): chưa có nhánh
  FSDT. → Việc 6.
- Không có điểm vào chung "một câu → router → nhánh" ngoài phần tương tác của `run_demo.py` (part5, chế độ "a").
  `main.py`, `rag.py`, `design.py` là 3 lệnh riêng. → cần một điểm vào chung cho Việc 7.

## 1c. Bản đồ guardrail: mọi chỗ Agent hiển thị con số

Loại: **G** = câu do LLM viết, được guardrail kiểm tra trước khi in; **E** = số do LLM chép từ đề, được Python đối
chiếu với văn bản đề (kiểm tra đọc); **P** = số do Python/MATLAB tính và in thẳng (đúng do cách tạo, không qua LLM).

| # | Nhánh | Chỗ in (hàm, file) | Số hiển thị | Loại | Có được kiểm tra? |
|---|---|---|---|---|---|
| 1 | Analysis | `main.print_problem` (`main.py:35`) | vật liệu, số lớp, góc, chiều dày, 6 tải | E | Có: `llm.build_problem` đối chiếu từng giá trị với văn bản, thử lại 1 lần, không được thì từ chối |
| 2 | Analysis | `main.main` bước [2/4] (`main.py:56-65`) | E1…S (CSV hoặc RF) | P | Đúng do cách tạo (tra bảng/RF) |
| 3 | Analysis | `main.main` bước [3/4] (`main.py:73-79`) | ABD(1,1), FI max, lớp tới hạn, ứng suất quyết định, độ bền, hệ số an toàn | P | Đúng do cách tạo (MATLAB `clt_engine.m`) |
| 4 | Analysis | `main.print_explanation`, nguồn LLM (`llm.explain_checked`) | mọi số trong lời giải thích | G | Có: `explanation_issues` = số phải có trong dữ liệu (`check_explanation`) + gọi đúng tên (`check_meaning`) + kết luận an toàn + **so sánh chỉ với ngưỡng 1** (`_CMP_RE`); thử lại 1 lần, sau đó câu Python |
| 5 | Analysis | lời giải thích dựng sẵn (`llm.prebuilt_explanation`) | FI, lớp, ứng suất, độ bền, SF, ABD11 | P | Đúng do cách tạo (không chạy lại kiểm tra) |
| 6 | Analysis | thông báo lỗi/từ chối (`ValueError`) | số lớp, chiều dày đọc được | P | Văn bản Python |
| 7 | Question (RAG) | `rag.answer` phần in ngữ cảnh (`rag.py:387-394`) | điểm cosine, điểm khớp tên, dòng [R], dòng [F] | P | Đúng do cách tạo |
| 8 | Question (RAG) | `rag.print_answer`, câu LLM (`rag.py:431`) | giá trị tính chất, số hiệu báo cáo | G | **Một phần**: `check_numbers` chỉ yêu cầu số có mặt *ở đâu đó trong ngữ cảnh* (3 dòng gần nhất), không yêu cầu đúng dòng của vật liệu được hỏi; `_fact_consistent` chỉ chạy khi có dòng [F] (tên khớp đúng); không kiểm tra đơn vị/ý nghĩa, không kiểm tra so sánh. → lỗi T3000/5208 (Việc 2) |
| 9 | Question (RAG) | `rag.prebuilt_answer` | giá trị dòng [F], top-3 xếp hạng | P | Đúng do cách tạo |
| 10 | Question (RAG) | danh sách nguồn (`rag.print_answer`) | số hiệu báo cáo, trang | P | Đúng do cách tạo |
| 11 | Design | `design.print_spec` (`design.py:889`) | vật liệu, tải, số lớp min-max, SF, kích thước tấm, độ dày lớp | E | Có: `design.build_spec` đối chiếu với văn bản (`_grounded_number`, `read_text_values`) |
| 12 | Design | `design.print_result` (`design.py:907`) | chuỗi xếp lớp, số lớp, RF Max Stress/Tsai-Wu/oằn, biên, MATLAB, Ritz đa thức, QI, % | P | Đúng do cách tạo (bộ tối ưu + MATLAB + Ritz độc lập) |
| 13 | Design | `design.print_explanation`, câu LLM (`design.explain_design`) | mọi số trong lời giải thích | G | Có: `design_explanation_issues` = số phải thuộc bảng giá trị + gọi đúng tên + đạt/không đạt + chứng minh hay không + chiều cắt + tiêu chuẩn quyết định + gán đúng cho QI. **Không có luật so sánh tổng quát**: câu "the safety margin is 1.6988, which is less than the required safety factor of 1.5" đã qua (`deliverables/demo_log_backup_offline.txt:256`) |
| 14 | Design | lời giải thích dựng sẵn (`design.prebuilt_explanation`) | như #12 | P | Đúng do cách tạo |
| 15 | Router | thông báo từ chối (`router.UnclearRequest`) | chuỗi xếp lớp lấy từ đề | P | Văn bản Python |
| 16 | Router | nhãn LLM xác nhận (`router.classify` #5) | không có số | – | – |

Tổng: 16 chỗ; 3 chỗ là câu LLM tự viết (#4, #8, #13): #4 và #13 có guardrail, #8 chỉ có một phần; 2 chỗ là số LLM
chép từ đề (#1, #11), có kiểm tra đọc; 10 chỗ là số Python/MATLAB (đúng do cách tạo); 1 chỗ không có số.
Lỗ hổng: #8 (số không gắn với đúng vật liệu), #4 và #13 (so sánh giữa hai số bất kỳ không được kiểm tra; #4 chỉ
kiểm tra so sánh với 1).

## 1d. Mã FSDT / FEM / S-FEM / CS-DSG3 của "Project A" trên máy

Tìm theo tên file và nội dung (`DSG3`, `Mindlin`, `FSDT`, `first-order shear`, `smoothed finite`, `MITC`,
`Reissner`) trong `D:\` và `C:\Users\<user>\{Documents, Desktop, Downloads}` (bỏ qua venv, site-packages, công cụ
nhúng). Kết quả liên quan:

| Đường dẫn | Ngôn ngữ | Nội dung | Phần tử | Bài toán | Kiểm chứng |
|---|---|---|---|---|---|
| `D:\MyData_D\Documents\PinchedCylinderAgent\` ("Project A": agent điều khiển mô phỏng bằng mô hình tinh chỉnh `cylinder-agent` trên Ollama) | MATLAB (`matlab\run_pinched_cylinder.m` + các hàm phụ) và Python (`python\agent_local.py`, `matlab_bridge.py`) | `run_pinched_cylinder.m`: "Static analysis of the pinched cylinder with CS-DSG3 shell elements. Refactored from main_Pinched_cylinder_CSDSG3.m (Phung Van Phuc, 2011)" | CS-DSG3 (tam giác 3 nút, làm trơn theo ô với 3 tam giác con, ổn định α = 0,1), vỏ phẳng 6 bậc tự do/nút (màng + uốn + cắt, hệ số cắt 5/6) | Trụ bị ép (pinched cylinder), 1/8 mô hình, R = 300, L = 600, t = 3, E = 3e6, ν = 0,3, lưới vuông nx = ny | Không có file kết quả kiểm chứng trong thư mục (chỉ có ảnh `demo.png`, `test.png`, `result_*.png`); header bản gốc ghi đáp án lý thuyết 0,3086 cho bài mái Scordelis-Lo, không phải cho bài trụ bị ép |
| `D:\Pinched cylinder CSDSG3\Pinched cylinder CSDSG3\` (và `D:\Pinched cylinder CSDSG3.zip`, `D:\MyData_D\Downloads\Pinched cylinder CSDSG3.zip`) | MATLAB | Bản gốc: `main_Pinched_cylinder_CSDSG3.m` (tĩnh), `..._dynamic.m` (dao động), hàm phụ `cal_area.m`, `cal_side.m`, `feeldof.m`, `fematiso.m`, `fetransh_3node.m`, `quadrature.m`, `lagrange_basis.m`… Header: "Coded by Phung Van Phuc, FOSAT Group – HCMC, Vietnam, August 2011" | như trên | như trên (+ dao động riêng) | Không có |

Kết luận cho Việc 6:
- Có mã CS-DSG3, nhưng là **vỏ đẳng hướng** (một vật liệu E, ν; không có ma trận A, B, D, As của tấm nhiều lớp),
  không có bài tấm composite, không có kiểm chứng đi kèm. Muốn dùng cho tấm composite nhiều lớp phải thay
  Dm → A, Db → D, thêm B (ghép màng-uốn), Ds → As (FSDT, hệ số 5/6) và áp dụng ổn định DSG3 cho As.
- Bản gốc không có tuyên bố giấy phép; tác giả là người ngoài (Phung Van Phuc, nhóm FOSAT). Sao chép vào repo (có
  thể công khai trên GitHub) cần người dùng xác nhận được phép. Đây là điểm cần quyết định (ghi vào tổng kết).
- Không tìm thấy mã FSDT/FEM nào khác (không có mã cho tấm composite, không có S-FEM/ES-FEM khác, không có MITC4).
