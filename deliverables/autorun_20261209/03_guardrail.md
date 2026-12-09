# Việc 3: guardrail phủ mọi con số + kiểm tra phép so sánh [A4]

Quy ước sai số (chung): giá trị tra bảng khớp tuyệt đối sau làm tròn tới số chữ số của bảng; kết quả số lệch tương
đối ≤ 0,5 %; benchmark ≤ 1 %. Mô hình: Ollama `gemma3:4b`, temperature 0, seed 42.

## 3a. Đưa mọi chỗ hiển thị số chưa được kiểm tra qua guardrail

Xuất phát từ bản đồ 16 chỗ hiển thị ở `01_ra_soat.md` (1c). Thay đổi:

| # | chỗ hiển thị | trước | sau |
|---|---|---|---|
| 4 | Analysis, lời giải thích của LLM | số + tên + kết luận an toàn + so sánh chỉ với 1 | thêm luật so sánh tổng quát (3b) |
| 5 | Analysis, lời giải thích dựng sẵn | Python viết, không kiểm tra lúc chạy | ghi rõ "correct by construction / đúng do cách tạo"; vẫn chạy lại đúng các kiểm tra của #4 trước khi in, sai thì in cảnh báo (`llm.explain_checked`, `prebuilt_self_check`) |
| 8 | Question (RAG), câu trả lời của LLM | MỘT PHẦN: số chỉ cần có mặt đâu đó trong ngữ cảnh | Việc 2: mọi số tính chất phải là giá trị của đúng dòng vật liệu khớp đúng tên; + luật so sánh (3b) |
| 9 | Question (RAG), câu dựng sẵn | Python viết | ghi rõ "correct by construction"; chạy lại các kiểm tra của #8 trước khi in. Tự kiểm tra này tìm ra 1 lỗi thật: với câu hỏi nêu 2 vật liệu, câu dựng sẵn còn kê nguồn của vật liệu thứ 3 không được hỏi → sửa: chỉ nêu vật liệu khớp đúng tên (kèm giá trị của tính chất được hỏi) |
| 13 | Design, lời giải thích của LLM | số + tên + đạt/không đạt + chứng minh + chiều cắt + tiêu chuẩn quyết định; không có luật so sánh | thêm luật so sánh tổng quát với ngưỡng = hệ số an toàn yêu cầu (3b) |
| 14 | Design, lời giải thích dựng sẵn | Python viết | ghi rõ "correct by construction"; chạy lại các kiểm tra của #13 trước khi in (`design.explain_design`) |

Các chỗ còn lại không đổi: #1, #11 là số LLM chép từ đề, đã được Python đối chiếu với văn bản đề; #2, #3, #6, #7, #10,
#12, #15 là số Python/MATLAB in thẳng (đúng do cách tạo); #16 không có số.
Ngoài phạm vi Agent: `llm_hf_old.py`, `llm_v1_baseline.py` là bản cũ chỉ dùng để chạy lại benchmark "original code",
không được Agent gọi.

## 3b. Luật so sánh — `python/compare_check.py`

`comparison_issues(text, threshold=None)`: với mỗi từ so sánh, lấy số ngay trước (cùng câu, cùng mệnh đề, ≤ 80 ký tự,
bỏ qua số hiệu lớp, góc, phần trăm) và số ngay sau (≤ 40 ký tự; cho phép "… strength Yt = 40 MPa"), rồi kiểm tra quan
hệ. Khi sau từ so sánh không có số mà có "required / safety factor / yêu cầu / hệ số an toàn", dùng `threshold`
(Design: hệ số an toàn yêu cầu).

- Lớn hơn: greater/larger/higher/bigger than, more than, above, exceed(s/ed/ing), surpass(es), in excess of, well
  above, over / trên (chỉ khi có số ngay sau), lớn hơn, cao hơn, vượt (quá), `>`; ≥: at least, ít nhất, tối thiểu,
  not less than, không nhỏ hơn, `>=`, `≥`.
- Nhỏ hơn: less/lower/smaller than, below, well below, falls short of, under (chỉ khi có số ngay sau), nhỏ hơn, thấp
  hơn, bé hơn, dưới (chỉ khi có số theo sau), `<`; ≤: at most, tối đa, no/not more than, does not exceed, không vượt
  quá, không lớn hơn, `<=`, `≤`.
- Danh sách ("Both 1.2 and 1.8 exceed 1.5": so từng số) và đại từ ("1.2; this exceeds 1.5", "… 1.2. This is above
  …": lấy số cuối của mệnh đề/câu trước). Ba ý này thêm sau đợt câu dò (mục 3d).
- Dạng tách: "a higher Xt (2212 MPa) than T300/5208 (1500 MPa)".
- Không coi là so sánh: "25.0 % fewer plies than …" (hiệu tương đối), "in ply 4 the index is below 1" (4 là số hiệu
  lớp), "phía dưới", mũi tên "->", "=>".
- Câu kết luận đạt/không đạt: đã có từ trước (Analysis: SAFE/NOT SAFE theo FI; Design: meets/does not meet theo biên
  an toàn, proven hay không, tiêu chuẩn quyết định); nay thêm: mọi câu "biên … nhỏ hơn / vượt … hệ số yêu cầu" phải
  đúng với số thật.

Được gọi trong: `llm.explanation_issues` (Analysis), `design.design_explanation_issues` (Design, threshold = SF yêu
cầu), `rag.answer → problems` (Question).

## 3c. Luồng khi vi phạm

Không thêm luồng mới: lỗi so sánh được thêm vào danh sách lỗi hiện có → LLM thử lại 1 lần kèm danh sách lỗi → vẫn sai
thì câu do Python viết. Kiểm chứng bằng `tests/guardrail/test_wiring.py` (LLM giả trả câu sai; không gọi LLM thật):

| nhánh | câu so sánh sai bị bắt | câu đúng không bị chặn | sai 2 lần → câu Python | sai rồi đúng → câu LLM lần 2 |
|---|---|---|---|---|
| Analysis (`llm.explain_checked`) | PASS ("0.1518 … exceeds … 63.76") | PASS | PASS (prebuilt) | PASS (llm-retry) |
| Design (`design.explain_design`, ngưỡng = SF) | PASS ("1.762 … less than … 1.5", "1.762 … below the required safety factor") | PASS | PASS (prebuilt) | PASS (llm-retry) |
| Question (`rag.answer`) | PASS ("2212 … lower … than … 1928") | PASS | PASS (prebuilt) | – |

Kết quả: ALL PASS (`after_task3/guardrail_wiring.txt`). Câu Python ở cả 3 nhánh còn được chạy lại chính các kiểm
tra này trước khi in (tự kiểm tra lúc chạy).

## 3d. Kiểm thử đơn vị: câu đúng / câu sai, báo nhầm / bỏ sót

### Bộ câu viết tay (`tests/guardrail/compare_cases.py`, `run_compare_cases.py`)

22 câu đúng + 22 câu sai, tiếng Anh và tiếng Việt, theo văn phong của 3 nhánh, dùng số thật của dự án.
Kết quả: **báo nhầm 0/22, bỏ sót 0/22** (`guardrail/compare_cases.md`).
Lưu ý trung thực: bộ câu này được viết cùng lúc với bộ kiểm tra (bộ phát triển), nên kết quả lạc quan. Câu bad08 (dạng
tách "higher Xt (1500 MPa) than …") lúc đầu bị bỏ sót → đã thêm luật dạng tách.

### Văn bản thật của LLM (không viết cho kiểm thử)

| nguồn | số văn bản | câu có từ so sánh + số | câu so sánh sai (đọc tay) | bắt được | báo nhầm |
|---|---|---|---|---|---|
| Lời giải thích Design đã lưu (7 lần chạy benchmark design, 30/10 và 09/12; cả câu được chấp nhận lẫn câu đã bị guardrail cũ từ chối) — `guardrail/real_design_texts.md` | 104 | 32 | 0 | – | 0 |
| Log demo (`logs/demo_*.log`, `deliverables/demo_log_backup_offline.txt`, gồm cả dòng Python in ra) — `guardrail/demo_log_sentences.txt` | – | 50 | 1 ("1.6988 … less than … 1.5") | 1/1 | 0 |

Lần chạy đầu trên log demo có 2 báo nhầm: dòng Python "margin : 1.699 (required 1.5) … -> MEETS" — dấu `>` của mũi
tên bị đọc là "lớn hơn". Đã sửa (`>` sau `-`/`=` không phải so sánh); sau sửa 0 báo nhầm. Hai dòng này là dòng do Python
in (không đi qua guardrail khi chạy thật), nhưng LLM cũng có thể viết mũi tên nên vẫn sửa.

### Cách diễn đạt chưa được phủ (thử thêm sau đánh giá)

Sau khi bộ trên đạt 0/0, thử thêm các cách nói khác (nhóm `PROBES` trong `compare_cases.py`, 11 câu đúng + 8 câu
sai). Bản luật đầu tiên: **0 báo nhầm, bỏ sót 8/8** — không nhận ra "surpasses", "well over 1.5", "trên 1,5",
"under 1", "falls short of", "Both 1.2 and 1.8 exceed 1.5", "1.2; this exceeds 1.5", "1.2. This is above …".

Đã mở rộng luật:
- thêm `surpass(es/ed/ing)`; `over` / `trên` / `under` chỉ khi số đứng ngay sau ("over 1.5", không phải "over the 0°
  plies", "nằm trên các lớp 0°");
- thêm `falls/fell/falling short of` (= nhỏ hơn);
- liệt kê "Both 1.2 and 1.8 exceed 1.5", "1.2, 1.6 and 1.8 …": so từng số trong danh sách;
- đại từ đầu mệnh đề/câu ("this / it / which / that / these / both / điều này / giá trị này …") ngay trước từ so
  sánh: lấy số cuối của mệnh đề/câu liền trước (chỉ khi hai phần cách nhau bằng `.`, `;` hoặc `!`).

Sau sửa: nhóm PROBES 0 báo nhầm / 0 bỏ sót; bộ 44 câu cũ vẫn 0/0; chạy lại trên văn bản thật: 104 lời giải thích
Design, 51 dòng log demo, 243 câu trả lời RAG của Việc 2 — **không đổi kết quả nào** (không thêm báo nhầm). Vì nhóm
PROBES được viết TRƯỚC khi sửa luật nhưng luật được sửa ĐỂ phủ chúng, đây là bộ hồi quy, không phải thước đo độc lập
của tỉ lệ bỏ sót.

Còn chưa phủ (ghi nhận, không sửa): "twice", "double", "half of"; so sánh định tính không có số thứ hai ("a low
margin", "significantly higher").

## 3e. Chạy lại 2 ví dụ demo

Chạy 2 lần: trong bộ kiểm thử đầy đủ `after_task3/` (luật bản 1) và lại sau khi mở rộng luật
(`after_task3_demos/`, luật cuối).

| demo | mốc (Việc 0) | sau Việc 3 (luật cuối) |
|---|---|---|
| Analysis CFRP [0/90/±45]s | max FI 0,3405, SF 2,937, lớp tới hạn 4; giải thích LLM qua guardrail sau 1 lần thử lại (lý do: "2.937 … calls it 'load'") | giống hệt: cùng số, cùng lý do thử lại (không phải luật so sánh); không có báo lỗi so sánh nào |
| Design 24 lớp | `[-45/45_2/-45/45/-45_2/45/90/0_2/90]s`, proven, MATLAB PASS, giải thích LLM qua ngay | giống hệt; câu "1.6988 … meets the required safety factor of 1.5" và "25.0 % fewer plies than … 32 plies" không bị chặn nhầm |

Kết luận 3e: guardrail mới không chặn nhầm câu đúng nào trong 2 demo.

## Hồi quy toàn bộ (`after_task3/summary.md` so với mốc Việc 0)

| kiểm thử | mốc | sau Việc 2 + 3 |
|---|---|---|
| test_checks / test_explain_checks / test_design_checks | ALL PASS | ALL PASS |
| pytest python/optimization | 154 passed | 154 passed |
| demo_reference, demo_analysis, demo_design | PASS, số như trên | giống hệt |
| guardrail_compare (mới) / guardrail_wiring (mới) / rag_guarantee (Việc 2) | – | ALL PASS / ALL PASS / 27/27 |
| benchmark LLM old28 / new / RAG dev / RAG holdout / design --explain | 28/28, 16/16, 12/12, 6/6, 21/21 | 28/28, 16/16, 12/12, 6/6, 21/21 |
| rag_no_guess (Việc 2, 1 lượt) | – | A 13/13, B 14/14 |

Sau khi mở rộng luật (câu dò), chạy lại phần không-LLM liên quan: test_checks, test_explain_checks,
test_design_checks, test_wiring, test_guarantee — ALL PASS; run_compare_cases — 0/0 trên cả hai nhóm.

gpt-oss (HF): không gọi trong Việc 3 — mọi kiểm thử của Việc 3 là kiểm thử Python (LLM giả hoặc văn bản đã lưu);
lần thử 1 lần/việc lớn đã làm ở Việc 2 (402 Payment Required).

## 3f. Bảng phủ cuối cùng

| loại chỗ hiển thị | số chỗ | được kiểm tra / bảo đảm |
|---|---|---|
| Câu do LLM viết có số (#4, #8, #13) | 3 | 3/3 qua guardrail Python (số ↔ dữ liệu, tên đại lượng, kết luận, so sánh; RAG: số ↔ đúng dòng vật liệu) trước khi in; sai → thử lại 1 lần → câu Python |
| Số LLM chép từ đề (#1, #11) | 2 | 2/2 đối chiếu với văn bản đề (văn bản thắng), thử lại 1 lần, không được thì từ chối |
| Câu/số do Python/MATLAB viết (#2, #3, #5, #6, #7, #9, #10, #12, #14, #15) | 10 | 10/10 đúng do cách tạo; 3 câu dựng sẵn (#5, #9, #14) còn được chạy lại guardrail lúc in |
| Không có số (#16) | 1 | – |
| **Tổng chỗ có số** | **15** | **15/15 được kiểm tra hoặc đúng do cách tạo; 3/3 chỗ LLM viết qua guardrail** |

Giới hạn của "kiểm tra mọi con số" (A4): guardrail kiểm tra GIÁ TRỊ, TÊN ĐẠI LƯỢNG và CÁC PHÉP SO SÁNH/KẾT LUẬN có
trong danh sách; nó không hiểu mọi câu chữ. Câu định tính không có số ("significantly higher", "a low margin") và các
cách so sánh ngoài danh sách (mục trên) không được kiểm tra đầy đủ.


## Bổ sung 09/12 17:14: benchmark LLM của mốc kiểm thử, chạy bằng gpt-oss-120b (mục 4 của CẬP NHẬT 13:10)

Kiểm thử riêng của Việc 3 là kiểm thử Python, dùng LLM giả hoặc văn bản đã lưu, nên không có phần gpt-oss. Các
benchmark LLM trong mốc kiểm thử trước đây chỉ chạy bằng gemma3. Nay tôi chạy chúng bằng gpt-oss-120b trên mã hiện
tại, mỗi câu 1 lần (`--versions current --backends hf`).
- Benchmark thiết kế đã chạy bằng gpt-oss ở Việc 4: 21/22, rồi DS20 đúng sau khi sửa router.
- 64 lượt gọi (682 → 746 dòng trong `logs/hf_calls.log`), không có lỗi 402 hay 429.
- Tệp kết quả: `gptoss_supplement/`.

| benchmark | gemma3:4b (mốc, sau Việc 3) | gpt-oss-120b (1 lượt) |
|---|---|---|
| benchmark_llm old28 (đọc đề Analysis, có Python kiểm tra) | 28/28 | **27/28** |
| benchmark_llm new | 16/16 | **16/16** |
| benchmark_rag dev | 12/12 | **12/12** |
| benchmark_rag holdout | 6/6 | **6/6** |

**Câu hỏng duy nhất: T5** ("… mỗi lớp dày 150 µm …"). Agent từ chối rõ ràng: "no ply thickness or total thickness
found in the text". Đây là từ chối, không phải đáp số sai âm thầm.
- Nguyên nhân: router HF không ép JSON schema (đã ghi ở Việc 4, 13:40), nên gpt-oss trả `"ply_thickness": 150`, tức
  số trần không có đơn vị.
- `quantity_objects` tìm đơn vị viết ngay sau số đó trong đề nhưng không nhận "µm", nên bỏ giá trị, và đề bị coi là
  thiếu độ dày.
- gemma3 qua Ollama có ép schema ({value, unit}) nên không gặp lỗi này.
- Đề xuất: ép schema ở đường HF (đề xuất 5 trong Việc 7), hoặc thêm µm/μm/um vào bảng đơn vị của đường số trần.
  Chưa sửa trong đợt này.

Cột "LLM alone" của gpt-oss là 0/28 và 0/16. Nghĩa là câu trả lời đầu của gpt-oss không bao giờ đúng dạng schema
(số trần thay vì {value, unit}), do cùng nguyên nhân trên. Mọi kết quả đúng đều nhờ bước Python chuyển dạng và đối
chiếu với văn bản. Không nên dùng con số này để so độ chính xác của hai mô hình.
