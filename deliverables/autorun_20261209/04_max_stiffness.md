# Việc 4: nối max_stiffness vào nhánh thiết kế [A5]

> **Phát biểu bài toán "tấm cứng nhất" dưới đây ĐANG CHỜ THẦY DUYỆT.** Mã đã nối vào Agent theo đúng phát biểu này;
> nếu thầy đổi phát biểu (quy tắc chọn N, hàm mục tiêu, ràng buộc, thứ tự phá hòa) thì kết quả của việc này phải chạy
> lại.

Quy ước sai số (chung): giá trị tra bảng khớp tuyệt đối sau làm tròn; kết quả số lệch tương đối ≤ 0,5 %; benchmark
≤ 1 %. Mô hình LLM: `gpt-oss-120b` qua Hugging Face (mô hình chính, nhà cung cấp cerebras qua router, 1 lần/câu) và
Ollama `gemma3:4b` (dự phòng offline, temperature 0, seed 42), báo cáo tách riêng. Vật liệu, tấm, quy tắc như `stiffness_step2`: IM7/8552,
tấm 0,5 m × 0,5 m tựa đơn, SF 1,5, đối xứng, cân bằng, ≥ 10 % mỗi hướng, ≤ 4 lớp giống nhau liền nhau, góc
{0, ±45, 90}.

## Phát biểu bài toán (đang chờ duyệt)

| mục | nội dung | nơi trong mã |
|---|---|---|
| Số lớp N | cố định: (1) cho trong yêu cầu ("24 plies", "24 lớp"), hoặc (2) từ độ dày tấm cho trước (N = độ dày tấm / độ dày lớp, phải là số chẵn), hoặc (3) mặc định: tấm tựa đẳng hướng [0/45/-45/90]ns nhỏ nhất (8–64 lớp) thỏa các ràng buộc ("QI_ks"); không có thì N = số lớp ít nhất của bài toán min_plies ("min_plies fallback"); không có nữa thì từ chối (INFEASIBLE) | `stiffness.resolve_ply_count`, `design.build_spec` |
| Hàm mục tiêu | tải có thể gây mất ổn định: cực đại λ = min(λ(+Nxy), λ(−Nxy)); chỉ có kéo (không mất ổn định): cực tiểu độ mềm c = NᵀA⁻¹N | `stiffness.objective_kind` |
| Ràng buộc | hệ số dự trữ bền (min Max Stress, Tsai-Wu) ≥ 1,5 và λ ≥ 1,5 | `stiffness.make_key` |
| Phá hòa | hệ số dự trữ bền, rồi D11/D22/D66 theo hướng tải chính, rồi thứ tự từ điển | `stiffness.key_better` |
| Mô hình | chứng minh trong mô hình Ritz 8×8; λ báo cáo bằng Ritz 16×16; kiểm tra bằng Ritz đa thức p = 16 | `stiffness.solve_max_stiffness`, `stiffness_record` |
| Thời gian | tìm chính xác ≤ 30 s; quá thời gian: GA + tìm kiếm cục bộ (seed 0, 10 000 thiết kế), lấy phương án tốt hơn của hai cách, ghi "chưa chứng minh tối ưu" kèm khoảng cách tới cận trên của tìm kiếm chính xác | `stiffness.stiffness_search`, `design.solve_stiffness` |

## 4a. Router và đọc yêu cầu

`python/router.py` — thêm vào DESIGN_CUES (chỉ khi có từ chỉ tấm/laminate, để "Which material is the stiffest?",
"Vật liệu nào cứng nhất?" vẫn là câu hỏi vật liệu cho RAG):
"stiffest … laminate/layup/plate/panel", "laminate … with the highest/maximum stiffness", "maximise the stiffness of
the laminate", "fixed/given/constant (laminate) thickness", "tấm … cứng nhất", "cứng nhất … lớp/tấm", "độ dày (tấm) cố
định".

`python/design.py` (`build_spec`) — chọn chế độ:

| văn bản | chế độ | ghi chú in ra |
|---|---|---|
| "stiffest / cứng nhất / maximum buckling load / độ cứng lớn nhất …" | max_stiffness | "mode: stiffest laminate (objective max_stiffness), because the text says '…'" |
| + "with 24 plies" / "24 lớp" | max_stiffness, N = 24 | |
| + "fixed laminate thickness of 3 mm" / "độ dày cố định 3 mm" | max_stiffness, N = 3 mm / t lớp = 24 | "ply count 24 = laminate thickness 3 mm / ply thickness 0.125 mm" |
| không có số lớp | max_stiffness, N theo quy tắc mặc định (QI_ks → min_plies) | trong "defaults used" |
| "lightest and stiffest …" (2 mục tiêu) | **giữ mặc định: min_plies** | "two objectives -> mode used: 'lightest' (the default); for the stiffest laminate, remove 'lightest'" |
| "a 24-ply laminate" không có từ mục tiêu | **giữ mặc định: max_margin** (như mốc) | "mode: largest safety margin with 24 plies (the default when the ply count is fixed …; for the stiffest laminate write 'stiffest')" |
| "lightest …" | min_plies (như mốc) | – |

Từ chối có lý do: "stiffest" + khoảng số lớp ("between 16 and 32 plies"); số lớp lẻ; độ dày tấm không chia hết
thành số chẵn lớp (3,1 mm / 0,125 mm = 24,8); số lớp và độ dày tấm mâu thuẫn (24 lớp và 4 mm); mục tiêu khác chưa hỗ
trợ (tần số riêng, chi phí, độ võng). Thêm cách đọc độ dày lớp "40 plies of 0.18288 mm" (trước đây chỉ LLM đọc được).
Độ dày tấm không được lấy nhầm từ độ dày lớp ("tấm … dày 0,15 mm mỗi lớp").

Kiểm thử đọc (Python một mình, `test_design_checks.py::stiffness`): 9 câu chọn chế độ + 5 câu phải từ chối + 2 câu
hỏi vật liệu — PASS. Benchmark design: ca DS15 ("Design the stiffest IM7/8552 laminate for Nx = 100 kN/m") trước đây
kỳ vọng TỪ CHỐI, nay là ca thiết kế max_stiffness (đổi có chủ đích); thêm DS22 (tần số riêng → từ chối) để vẫn có ca
"mục tiêu chưa hỗ trợ". Các ca min_plies / max_margin còn lại giữ nguyên kỳ vọng.

## 4b. Tìm kiếm chính xác 30 s, quá thì GA + tìm kiếm cục bộ

`design.solve_stiffness`: `resolve_ply_count` (dự phòng min_plies cũng giới hạn 30 s) → `design_search(objective=
"max_stiffness", time_limit=30)` = `stiffness_search`: tìm chính xác trong 30 s; chưa xong thì GA + LS (seed 0,
10 000 thiết kế), lấy phương án tốt hơn giữa GA và phương án tốt nhất của tìm kiếm chính xác dở dang; trạng thái
"best design found (GA + local search), not proven optimal; gap to the upper bound x %" (gap = (cận trên mở của tìm
kiếm chính xác − λ) / λ, trong mô hình 8×8). Sau đó `stiffness_record`: λ 16×16 (báo cáo), λ đa thức p = 16 (kiểm
tra), λ 8×8, hệ số bền, tấm QI cùng N; MATLAB `clt_engine.m` kiểm tra lại hệ số bền (`verify_design`, mô hình 8×8 như
bộ tối ưu).

## 4c. Cải thiện GA + tìm kiếm cục bộ trên C5 — KHÔNG cải thiện được, giữ nguyên

C5 = cắt thuần Nxy = 300 kN/m (cả hai chiều), IM7/8552; N = 40 (t = 0,18288 mm, đích = tối ưu đã chứng minh trong
mô hình 8×8) và N = 56 (t = 0,125 mm, đích = phương án tốt nhất đã biết, tìm kiếm chính xác chưa xong, gap 0,455 %).
20 seed (0–19), ngân sách 10 000 thiết kế khác nhau mỗi lần; "trúng" = thiết kế cuối đạt đích theo đúng thứ tự của
`stiffness.py` (khả thi, λ 8×8 trong 1e-9, rồi phá hòa). Script: `python/optimization/experiments/ga_c5_hitrate.py`;
số liệu: `max_stiffness/ga_c5_hitrate*.csv`.

| biến thể | C5 N=40 trúng | C5 N=56 trúng | tổng | trung vị (max) khoảng cách λ 8×8 tới đích, N40 / N56 | thời gian TB (s) |
|---|---|---|---|---|---|
| **GA + LS hiện tại (trước)** | **3/20** | **5/20** | **8/40** | 0,108 (0,808) % / 0,059 (0,640) % | 11,5 / 11,4 |
| ILS: đá 3 hoán vị, chờ 40 thế hệ | 7/20 | 3/20 | 10/40 | 0,103 (0,323) % / 0,196 (0,857) % | 8,8 / 9,9 |
| ILS: đá 2 hoán vị, chờ 80 thế hệ | 6/20 | 4/20 | 10/40 | 0,103 (0,500) % / 0,099 (0,740) % | 10,5 / 10,2 |
| ILS: đá 5 hoán vị, chờ 40 thế hệ | 3/20 | 2/20 | 5/40 | 0,103 (0,486) % / 0,295 (1,128) % | 8,7 / 7,2 |
| 4 lần khởi động × 2 500 thiết kế | 2/20 | 0/20 | 2/40 | 0,237 (0,917) % / 0,353 (0,984) % | 11,3 / 9,8 |

- Dòng "trước" tái tạo đúng số của `stiffness_step2/ga_summary.csv` (3/20 và 5/20, cùng seed) → phép đo lặp lại được.
- Không biến thể nào tốt hơn ở CẢ HAI bài: ILS tăng N=40 (3 → 6–7) nhưng giảm N=56 (5 → 3–4); với 20 seed, chênh 2–4
  lần trúng nằm trong nhiễu thống kê (độ lệch chuẩn nhị thức ≈ 2 lần). Khởi động nhiều lần (chia nhỏ ngân sách) kém
  hơn rõ.
- Hạt giống từ QI không thử riêng: với cắt thuần, tấm QI cách xa nghiệm (nghiệm gần như toàn ±45), không có lý do
  để kỳ vọng cải thiện; "lời giải bài gần" (ví dụ N = 40 → 56) không dùng được trong Agent vì Agent chỉ giải 1 bài.
- **Quyết định: giữ nguyên GA + LS của Agent** (`GAConfig.ils_kicks = 0` mặc định; mã ILS để lại dưới dạng tùy chọn
  tắt, chỉ dùng cho phép đo này, hành vi mặc định không đổi — pytest xác nhận).
- Khi trượt, GA vẫn luôn ra thiết kế khả thi và λ 8×8 thường chỉ kém đích 0,06–0,11 % (trung vị), tối đa 0,81 %.
  Trong Agent, kết quả GA còn được so với phương án tốt nhất của tìm kiếm chính xác dở dang (30 s) và báo
  "chưa chứng minh tối ưu" kèm gap.

## 4d. Câu trả lời của Agent

Ví dụ thật (S4, gemma3:4b, "Thiết kế tấm IM7/8552 cứng nhất 32 lớp chịu Nx = 800 kN/m và Nxy = 300 kN/m."), phần do
Python/MATLAB in (đúng do cách tạo):

```
  ply count: 32 plies, fixed by given in the request
  search   : exact search optimal (1.9 s)
  RESULT   : [90_4/45/90_3/-45_3/45/0/45/0_2]s   32 plies (4 mm)  ->  proven optimum in the 8x8 Ritz model (exact search); also the best by the 16x16 value (top-k check)
  plies per angle: 0: 6   +45: 6   -45: 6   90: 14
  buckling factor (maximised): 10.0389 (Ritz sine series 16x16, reported); check: polynomial Ritz p = 16 10.0337 (+0.052 %); optimisation model 8x8 10.0952
  strength reserve factor: 1.6033 (Max Stress 1.883, Tsai-Wu 1.603); MATLAB clt_engine.m 1.6033 -> PASS
  margin   : 1.603 (required 1.5) governed by Tsai-Wu  -> MEETS the safety factor
  quasi-isotropic with the same 32 plies: [0/45/-45/90]_4s  buckling factor 5.31597  -> this design +88.8 %
  [note] the stiffest-laminate formulation (fixed ply count rule, objective, tie-breaks) is awaiting the supervisor's approval
```

Lời giải thích của gemma3:4b ở lượt cuối (qua guardrail ngay lần đầu):
"… The buckling load factor for this design is 10.0389. The strength reserve factor is 1.6033, and the required safety
factor is 1.5, confirming the design meets the safety factor. The buckling load factor is 88.8 % higher than that of
the quasi-isotropic laminate [0/45/-45/90]_4s with the same number of plies (5.316)."

Đủ các mục yêu cầu: chuỗi xếp lớp; λ (16×16, kèm kiểm tra đa thức p = 16 và giá trị 8×8 của mô hình tối ưu); hệ số bền
(Python và MATLAB `clt_engine.m`, phải khớp); % so với tấm QI cùng số lớp; đã chứng minh hay chưa (kèm gap khi chưa).
Guardrail của câu giải thích cho chế độ này: mọi số phải thuộc bảng giá trị của kết quả (N, số lớp từng góc, độ dày,
λ, hệ số bền, các RF, λ và c của tấm QI, %, gap) và được gọi đúng tên; câu đạt/không đạt, "proven", tiêu chuẩn quyết
định phải đúng; mọi phép so sánh phải đúng (luật Việc 3, ngưỡng = SF yêu cầu). Câu dựng sẵn riêng cho chế độ này (EN/VI)
tự qua guardrail (kiểm thử `test_design_checks.py::stiffness`). Không áp dụng cho chế độ này: kiểm tra "ít lớp hơn tấm
QI" (cùng N) và kiểm tra "số RF của thiết kế bị gán cho tấm QI" (tấm QI có số riêng trong dữ liệu).

## 4e. Kiểm thử đầu-cuối qua Agent (`tests/max_stiffness/run_e2e.py`)

10 yêu cầu bằng lời (EN + VI) đi qua đủ Agent: router → LLM đọc yêu cầu → Python kiểm tra với văn bản → tìm kiếm →
16×16 / đa thức / MATLAB / QI → LLM giải thích qua guardrail. 8 ca có đích trong `stiffness_step2/results.csv`
(C2, C3 ×2, C4, C5, C6, C7 ×2; gồm C3, C5, C6, C7 như yêu cầu), S0 là ví dụ của đề bài (Nxy = 40 kN/m, không có đích),
S9 là yêu cầu mơ hồ ("lightest and stiffest" → phải giữ min_plies và in ghi chú). Một ca "đúng" khi: đúng chế độ, đúng
nguồn của N, trùng chuỗi xếp lớp VÀ λ (hoặc c) trong 1e-9 tương đối, cùng N, MATLAB PASS, và câu dựng sẵn (nếu dùng) tự
qua guardrail. Bảng cuối: mỗi câu 1 lần với mỗi mô hình, trên mã cuối cùng (các lượt trước khi sửa mã: xem diễn biến).

Tóm tắt (bảng chi tiết bên dưới):

| mô hình | ca đúng | trùng chuỗi + λ/c với results.csv | MATLAB PASS | giải thích LLM qua ngay / sau 1 lần thử lại / câu Python |
|---|---|---|---|---|
| gpt-oss-120b (chính, 1 lần/câu) | 10/10 | 8/8 | 9/9 | 9 / 0 / 0 |
| gemma3:4b (dự phòng offline) | 10/10 | 8/8 | 9/9 | 9 / 0 / 0 |

Diễn biến với gpt-oss-120b (ghi đủ, không giấu):
1. Lượt 1 (`HF_PROVIDER=auto`): 7/10 — 3 ca JSON hỏng (nhà cung cấp do HF tự chọn sinh khoảng trắng vô hạn trong
   chế độ JSON-schema). Nguyên nhân gốc: đường `/cerebras` cũ của huggingface_hub 2.1.1 bị HF đóng ("Direct requests to
   /cerebras are no longer supported").
2. Lượt 2 (cerebras qua router `/v1`): 7/10 — 3 ca văng AttributeError vì router không ép schema (độ dày lớp trả về là
   số trần / chuỗi).
3. Sửa 3 chỗ (llm.py đường gọi router; `quantity_objects` cho cả analysis và design; parse_design thử lại khi JSON
   hỏng), thêm kiểm thử, chạy lại cả 10 ca: **10/10**.
4. Sau khi sửa câu trạng thái (top-k 16×16, xem dưới) chạy lại lần cuối: **10/10** (bảng dưới là lượt này).

Vì mỗi lần sửa mã đều phải chạy lại trên mã cuối, các câu e2e đã chạy với gpt-oss 4 lần (2 lượt đầu hỏng do lỗi
đường gọi). Số lượt gọi HF trong Việc 4: 266 → 381 dòng trong `logs/hf_calls.log` (115 lượt, gồm 4 lượt e2e,
benchmark thiết kế 22 câu + chạy lại DS20, và 7 lượt chẩn đoán: đường gọi, chế độ strict, router DS20). Không gặp lỗi 402/429.

Benchmark thiết kế (22 yêu cầu, `--explain`) với gpt-oss-120b, 1 lần/câu: **21/22**. DS20 hỏng ở router: gpt-oss
trả `{"type": "design"}` thay cho `{"kind": "design"}`. Đã sửa `router.confirm_kind` (nhận giá trị duy nhất thuộc
tập cho phép) và chạy lại riêng DS20: đúng. Kiểm tra lại DS20/21/15/22 với gemma3: 4/4
(`max_stiffness/bench_design_files/`, `bench_design_hf_*.txt`). Giải thích của gpt-oss: 15/15 qua guardrail ngay lần
đầu.

Thời gian. Tìm kiếm max_stiffness gồm các vòng k = 20 → 40 → 80 …: mỗi vòng là một lần tìm kiếm chính xác 8×8
(giữ k phương án đầu) cộng một lần tính 16×16 cho k phương án đó; k được nhân đôi tới khi quy tắc top-k chứng minh
được phương án tốt nhất theo 16×16. Giới hạn 30 s được kiểm tra trước mỗi vòng; vòng cuối có thể vượt, nên tổng thời
gian tìm có thể > 30 s (32,0 s ở C5 N=40; 46,7 s ở C6 N=32 trong một lượt khi máy đang chạy Ollama + MATLAB, 20–22 s
ở các lượt khác). Phần tìm kiếm chính xác 8×8 chỉ chiếm ≤ 8,2 s; phần lớn thời gian còn lại là tính 16×16 cho top-k.
Trong 10 ca không ca nào phải dùng GA.

Riêng C5 N = 40: chứng minh tối ưu trong 8×8 (0,8–8 s), nhưng quy tắc top-k cho 16×16 **chưa đạt** trong 30 s
(k = 80 chưa xong, giữ k = 40). Thiết kế vẫn trùng results.csv, nơi quy tắc đạt với k = 320 (77,6 s, không giới
hạn 30 s). Câu trạng thái của Agent ban đầu chỉ ghi "proven optimum in the 8x8 Ritz model" (đúng nhưng chưa đủ). Đã
sửa để nói rõ cả bốn trường hợp: (8×8 tối ưu | thiết kế khác được chọn theo 16×16) × (quy tắc top-k đạt | chưa đạt).
Trường hợp "chưa đạt" ghi "not proven best by the 16x16 value within the time limit" / "chưa chứng minh là tốt nhất
theo giá trị 16x16 trong giới hạn thời gian". Lượt chạy trước khi sửa câu này được lưu ở `e2e/before_status_fix/`.

### gpt-oss-120b (Hugging Face, main model)

| ca | yêu cầu | chế độ | N (nguồn) | chuỗi xếp lớp của Agent | λ 16×16 hoặc c (N/m) | đích results.csv | trùng chuỗi | chênh tương đối | λ đa thức p=16 | hệ số bền Python / MATLAB | so với QI cùng N (Agent / đích) | trạng thái | giải thích | thời gian tổng / tìm kiếm (s) | đúng |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S0 | Design the stiffest IM7/8552 laminate with 24 plies for Nxy = 40 kN/m | max_stiffness | 24 (given) | `[45/-45_2/45/-45/45_2/-45/0/90_2/0]s` | 1.6979759 | – | – | – | 1.697938 | 26.0279 / 26.0279 | 29.1 % / – % | proven | llm | 12.0 / 1.9 | PASS |
| S1 | Design the stiffest IM7/8552 laminate with 24 plies for Nx = -10 kN/m. | max_stiffness | 24 (given) | `[45/-45_2/45/-45/45_2/-45/0_2/90_2]s` | 3.0072529 | `[45/-45_2/45/-45/45_2/-45/0_2/90_2]s` 3.0072529 | True | 0 | 3.007253 | 138.697 / 138.697 | 26.2 % / 26.2 % | proven | llm | 3.0 / 1.0 | PASS |
| S2 | Thiết kế tấm IM7/8552 cứng nhất chịu nén Nx = -10 kN/m. | max_stiffness | 24 (QI_ks) | `[45/-45_2/45/-45/45_2/-45/0_2/90_2]s` | 3.0072529 | `[45/-45_2/45/-45/45_2/-45/0_2/90_2]s` 3.0072529 | True | 0 | 3.007253 | 138.697 / 138.697 | 26.2 % / 26.2 % | proven | llm | 3.2 / 1.0 | PASS |
| S3 | Design the stiffest IM7/8552 laminate with 40 plies of 0.18288 mm for a shear load Nxy = 300 kN/m. | max_stiffness | 40 (given) | `[45_2/-45_2/45/-45_2/45/-45/45/-45_3/45_3/0/90_2/0]s` | 3.3169706 | `[45_2/-45_2/45/-45_2/45/-45/45/-45_3/45_3/0/90_2/0]s` 3.3169706 | True | 0 | 3.316896 | 9.88358 / 9.88358 | 26.9 % / 26.9 % | proven | llm | 36.7 / 33.8 | PASS |
| S4 | Thiết kế tấm IM7/8552 cứng nhất 32 lớp chịu Nx = 800 kN/m và Nxy = 300 kN/m. | max_stiffness | 32 (given) | `[90_4/45/90_3/-45_3/45/0/45/0_2]s` | 10.038938 | `[90_4/45/90_3/-45_3/45/0/45/0_2]s` 10.038938 | True | 5e-15 | 10.03374 | 1.6033 / 1.6033 | 88.8 % / 88.8 % | proven | llm | 24.1 / 21.1 | PASS |
| S5 | Find the stiffest IM7/8552 laminate with a fixed laminate thickness of 3 mm for Nx = -10 kN/m and Nxy = 5 kN/m. | max_stiffness | 24 (given) | `[45/-45_2/45/-45/45_2/-45/0_2/90_2]s` | 2.8797773 | `[45/-45_2/45/-45/45_2/-45/0_2/90_2]s` 2.8797773 | True | 0 | 2.879774 | 126.848 / 126.848 | 28.3 % / 28.3 % | proven | llm | 5.4 / 2.1 | PASS |
| S6 | Design the stiffest IM7/8552 laminate with 24 plies of 0.18288 mm for Nx = -10 kN/m and Ny = -5 kN/m. | max_stiffness | 24 (given) | `[45/-45_2/45/-45/45_2/-45/0_2/90_2]s` | 6.2783755 | `[45/-45_2/45/-45/45_2/-45/0_2/90_2]s` 6.2783755 | True | 0 | 6.278376 | 294.655 / 294.655 | 26.2 % / 26.2 % | proven | llm | 5.0 / 1.0 | PASS |
| S7 | Design the stiffest IM7/8552 laminate with 24 plies of 0.18288 mm for Nx = 1000 kN/m and Ny = 500 kN/m. | max_stiffness | 24 (given) | `[0_4/45/0_3/90/-45/90_2]s` | 2892.7483 | `[0_4/45/0_3/90/-45/90_2]s` 2892.7483 | True | 0 | ∞ | 2.77122 / 2.77122 | 17.4 % / 17.4 % | proven | llm | 1.9 / 0.1 | PASS |
| S8 | Thiết kế tấm IM7/8552 cứng nhất 16 lớp dày 0,18288 mm mỗi lớp chịu Nx = -10 kN/m và Nxy = 5 kN/m. | max_stiffness | 16 (given) | `[45/-45_2/45/-45/45/0/90]s` | 2.6900459 | `[45/-45_2/45/-45/45/0/90]s` 2.6900459 | True | 0 | 2.690022 | 103.245 / 103.245 | 31.5 % / 31.5 % | proven | llm | 4.0 / 1.5 | PASS |
| S9 | Design the lightest and stiffest IM7/8552 laminate for Nx = -10 kN/m. | min_plies | 20 (–) | `[45/-45/45/-45_3/45_2/0/90]s` | – | – | – | – | – | – / – | – | – | – | 1.2 / – | PASS |

**10/10 ca đúng.**

### gemma3:4b (Ollama, offline fallback)

| ca | yêu cầu | chế độ | N (nguồn) | chuỗi xếp lớp của Agent | λ 16×16 hoặc c (N/m) | đích results.csv | trùng chuỗi | chênh tương đối | λ đa thức p=16 | hệ số bền Python / MATLAB | so với QI cùng N (Agent / đích) | trạng thái | giải thích | thời gian tổng / tìm kiếm (s) | đúng |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S0 | Design the stiffest IM7/8552 laminate with 24 plies for Nxy = 40 kN/m | max_stiffness | 24 (given) | `[45/-45_2/45/-45/45_2/-45/0/90_2/0]s` | 1.6979759 | – | – | – | 1.697938 | 26.0279 / 26.0279 | 29.1 % / – % | proven | llm | 21.4 / 1.9 | PASS |
| S1 | Design the stiffest IM7/8552 laminate with 24 plies for Nx = -10 kN/m. | max_stiffness | 24 (given) | `[45/-45_2/45/-45/45_2/-45/0_2/90_2]s` | 3.0072529 | `[45/-45_2/45/-45/45_2/-45/0_2/90_2]s` 3.0072529 | True | 0 | 3.007253 | 138.697 / 138.697 | 26.2 % / 26.2 % | proven | llm | 8.7 / 1.5 | PASS |
| S2 | Thiết kế tấm IM7/8552 cứng nhất chịu nén Nx = -10 kN/m. | max_stiffness | 24 (QI_ks) | `[45/-45_2/45/-45/45_2/-45/0_2/90_2]s` | 3.0072529 | `[45/-45_2/45/-45/45_2/-45/0_2/90_2]s` 3.0072529 | True | 0 | 3.007253 | 138.697 / 138.697 | 26.2 % / 26.2 % | proven | llm | 8.4 / 1.1 | PASS |
| S3 | Design the stiffest IM7/8552 laminate with 40 plies of 0.18288 mm for a shear load Nxy = 300 kN/m. | max_stiffness | 40 (given) | `[45_2/-45_2/45/-45_2/45/-45/45/-45_3/45_3/0/90_2/0]s` | 3.3169706 | `[45_2/-45_2/45/-45_2/45/-45/45/-45_3/45_3/0/90_2/0]s` 3.3169706 | True | 0 | 3.316896 | 9.88358 / 9.88358 | 26.9 % / 26.9 % | proven | llm | 37.8 / 30.2 | PASS |
| S4 | Thiết kế tấm IM7/8552 cứng nhất 32 lớp chịu Nx = 800 kN/m và Nxy = 300 kN/m. | max_stiffness | 32 (given) | `[90_4/45/90_3/-45_3/45/0/45/0_2]s` | 10.038938 | `[90_4/45/90_3/-45_3/45/0/45/0_2]s` 10.038938 | True | 5e-15 | 10.03374 | 1.6033 / 1.6033 | 88.8 % / 88.8 % | proven | llm | 29.8 / 21.8 | PASS |
| S5 | Find the stiffest IM7/8552 laminate with a fixed laminate thickness of 3 mm for Nx = -10 kN/m and Nxy = 5 kN/m. | max_stiffness | 24 (given) | `[45/-45_2/45/-45/45_2/-45/0_2/90_2]s` | 2.8797773 | `[45/-45_2/45/-45/45_2/-45/0_2/90_2]s` 2.8797773 | True | 0 | 2.879774 | 126.848 / 126.848 | 28.3 % / 28.3 % | proven | llm | 10.2 / 2.5 | PASS |
| S6 | Design the stiffest IM7/8552 laminate with 24 plies of 0.18288 mm for Nx = -10 kN/m and Ny = -5 kN/m. | max_stiffness | 24 (given) | `[45/-45_2/45/-45/45_2/-45/0_2/90_2]s` | 6.2783755 | `[45/-45_2/45/-45/45_2/-45/0_2/90_2]s` 6.2783755 | True | 0 | 6.278376 | 294.655 / 294.655 | 26.2 % / 26.2 % | proven | llm | 8.7 / 1.1 | PASS |
| S7 | Design the stiffest IM7/8552 laminate with 24 plies of 0.18288 mm for Nx = 1000 kN/m and Ny = 500 kN/m. | max_stiffness | 24 (given) | `[0_4/45/0_3/90/-45/90_2]s` | 2892.7483 | `[0_4/45/0_3/90/-45/90_2]s` 2892.7483 | True | 0 | ∞ | 2.77122 / 2.77122 | 17.4 % / 17.4 % | proven | llm | 7.4 / 0.1 | PASS |
| S8 | Thiết kế tấm IM7/8552 cứng nhất 16 lớp dày 0,18288 mm mỗi lớp chịu Nx = -10 kN/m và Nxy = 5 kN/m. | max_stiffness | 16 (given) | `[45/-45_2/45/-45/45/0/90]s` | 2.6900459 | `[45/-45_2/45/-45/45/0/90]s` 2.6900459 | True | 0 | 2.690022 | 103.245 / 103.245 | 31.5 % / 31.5 % | proven | llm | 9.4 / 1.2 | PASS |
| S9 | Design the lightest and stiffest IM7/8552 laminate for Nx = -10 kN/m. | min_plies | 20 (–) | `[45/-45/45/-45_3/45_2/0/90]s` | – | – | – | – | – | – / – | – | – | – | 4.1 / – | PASS |

**10/10 ca đúng.**

## Hồi quy toàn bộ sau Việc 4 (`after_task4/`, gemma3:4b)

| kiểm thử | mốc (Việc 0) | sau Việc 4 |
|---|---|---|
| test_checks / test_explain_checks / test_design_checks | ALL PASS | ALL PASS (test_checks thêm 2 chế độ "độ dài không đúng schema"; test_design_checks thêm `stiffness`, `json_retry`) |
| pytest python/optimization | 154 passed | 154 passed (GA mặc định không đổi) |
| demo_reference / demo_analysis / demo_design | PASS; FI 0,3405, SF 2,937; `[-45/45_2/-45/45/-45_2/45/90/0_2/90]s` proven, MATLAB PASS | giống hệt |
| guardrail_compare / guardrail_wiring / rag_guarantee | – | ALL PASS |
| old28 / new / RAG dev / RAG holdout | 28/28, 16/16, 12/12, 6/6 | 28/28, 16/16, 12/12, 6/6 |
| design --explain | 21/21 | 22/22 (DS15 đổi kỳ vọng: từ chối → thiết kế max_stiffness, kết quả `[0/45/-45/90]s` 8 lớp = lời gọi trực tiếp, MATLAB PASS; thêm DS22 từ chối "natural frequency") |
| rag_no_guess (1 lượt) | – | A 13/13, B 14/14 |
| max_stiffness_e2e (mới) | – | 10/10 |

Sau lượt hồi quy này có 2 sửa nhỏ: `router.confirm_kind` và câu trạng thái top-k. Đã chạy lại test_checks,
test_explain_checks và test_design_checks (ALL PASS), e2e cho cả hai mô hình (10/10, 10/10), DS20/21/15/22 với
gemma3 (4/4) và DS20 với gpt-oss (đúng). Toàn bộ bộ kiểm thử sẽ chạy lại ở Việc 10.

Chế độ "nhẹ nhất" (min_plies) chạy y như mốc: 20 ca min_plies / max_margin của benchmark design cho cùng kết quả
(22/22 đúng, kết quả Agent = lời gọi trực tiếp `optimize(...)`), demo design giống hệt.

## Giới hạn và việc còn mở

- Phát biểu bài toán (quy tắc N, mục tiêu, ràng buộc, phá hòa) **đang chờ thầy duyệt**.
- "Đã chứng minh" là trong mô hình Ritz 8×8; λ báo cáo 16×16 được kiểm tra bằng Ritz đa thức p = 16 (chênh ≤ 0,06 %
  trong các ca trên), không phải chứng minh tối ưu trong mô hình 16×16 trừ khi quy tắc top-k đạt (cột k_rule_met).
- GA + LS cho C5 không cải thiện được (4c); trong Agent, C5 N = 56 (t = 0,125 mm) chưa có lời giải chứng minh được
  trong 30 s → Agent sẽ trả "best design found, not proven" kèm gap.
- Giới hạn 30 s không bao gồm bước tính lại 16×16 cho top-k (tổng thời gian tìm tối đa đo được 46,7 s).
- Router HF không ép JSON schema cho gpt-oss: đã thêm lớp chịu lỗi (độ dài là số trần/chuỗi; JSON hỏng → hỏi lại 1
  lần), các trường khác (tải, tên vật liệu) vẫn được Python đối chiếu với văn bản như trước.
