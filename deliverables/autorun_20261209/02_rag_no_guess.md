# Việc 2: lỗ hổng RAG "không có đúng tên thì không đưa số" [A3, A4]

Quy ước sai số (dùng chung cho mọi báo cáo): giá trị tra bảng vật liệu phải khớp tuyệt đối sau khi làm tròn tới số chữ
số có nghĩa của bảng; kết quả số (ứng suất, FI, SF, λ, độ võng) lệch tương đối ≤ 0,5 %; so với tài liệu benchmark
≤ 1 % (ghi riêng nếu lớn hơn).

Mô hình: Ollama `gemma3:4b`, temperature 0, seed 42, `num_ctx` 8192; embedding `nomic-embed-text`.

## 2a. Vì sao số 181 lọt tới LLM

Câu hỏi: "What is the Young's modulus E1 of T3000/5208?" (T3000/5208 không có trong cơ sở dữ liệu).
Mã gốc: `python/rag.py` tại commit `eb05e41` (bản đóng băng dùng cho lượt TRƯỚC:
`deliverables/autorun_20261209/_tmp/orig_rag/rag.py`, cùng số dòng).

1. **Điểm khớp tên** — `name_boost()` (dòng 143–151): cho 1.0 nếu tên đầy đủ (bỏ khoảng trắng, '/', '-') là chuỗi con của
   câu hỏi, nếu không thì 0.25 cho mỗi phần tên tìm thấy, tối đa 0.5. "T300/5208": "t3005208" không nằm trong
   "t30005208", nhưng "t300" (nằm trong "t3000") và "5208" đều có → 0.5. T300/5208 đứng đầu kết quả tìm kiếm
   (điểm 1.245 = cosine 0.745 + 0.5). Việc này đúng mục đích của tìm kiếm (tìm tên gần nhất), và theo yêu cầu thì
   KHÔNG đổi cách tính điểm.
2. **Dòng [F]** — `fact_line()` (dòng 202–206) chỉ tra trực tiếp khi `boost >= 1.0`, nên không tạo dòng [F] cho
   T3000/5208 (đúng).
3. **Chỗ lọt** — `answer()` dòng 379: `blocks = [f"[{i}] {h['text']}" for i, h in enumerate(hits, 1)]` đưa NGUYÊN VĂN
   dòng dữ liệu của mọi vật liệu tìm được (top 3) vào ngữ cảnh, kể cả "E1 (longitudinal modulus) = 181 GPa" của
   T300/5208, dù tên không khớp. gemma3:4b chép số này cho T3000/5208 (`logs/demo_20261120_235853.log`).
4. **Vì sao guardrail không chặn** — `check_numbers()` (dòng 266–278, gọi ở dòng 400) chỉ đòi mỗi số trong câu trả lời
   có mặt ĐÂU ĐÓ trong ngữ cảnh. 181 có trong ngữ cảnh (dòng của T300/5208) nên qua. Không có bước nào kiểm tra số đó
   thuộc vật liệu nào.
5. Lỗi phụ cùng gốc: phép "chuỗi con" của `name_boost` coi "AS4/8552-1" là khớp đầy đủ với AS4/8552 (boost 1.0), nên
   `fact_line` đưa giá trị của AS4/8552 cho một tên không có trong cơ sở dữ liệu.

gpt-oss-120b (01/11, `logs/demo_20261101_103216.log` dòng 22) trả lời đúng vì mô hình lớn tự nhận ra tên khác; với
gemma3:4b thì không. Như vậy an toàn trước đây phụ thuộc vào mô hình, không do Python bảo đảm.

## 2b. Sửa (Python bảo đảm, không phụ thuộc mô hình)

File: `python/rag.py`. Không đổi `name_boost()` và `search()` (cosine + điểm khớp tên giữ nguyên).

- **Khớp đúng tên đầy đủ** — `exact_materials(question)`: tên vật liệu của cơ sở dữ liệu xuất hiện ĐẦY ĐỦ trong câu
  hỏi (`_strict_name_rx`: các phần tên theo đúng thứ tự, '/', '-' và khoảng trắng tùy chọn, và không được là một
  phần của tên dài hơn). "T300/5208" không khớp "T3000/5208"; "AS4/8552" không khớp "AS4/8552-1".
- **Ngữ cảnh** — chỉ dòng của vật liệu khớp đúng tên (hoặc các dòng của bảng xếp hạng do Python tính cho câu "cao nhất /
  thấp nhất") mới có giá trị. Các vật liệu tìm được khác chỉ còn tên: "[i] Material X: a similar name, but NOT the
  material named in the question; its values are not given." Khi không có tên nào khớp, thêm dòng
  "[N] The database has no material named T3000/5208. Closest names: …". Một vật liệu khớp đúng tên mà không nằm trong
  top 3 vẫn được thêm vào ngữ cảnh. Prompt có thêm một dòng: dòng "values are not given" không phải vật liệu được
  hỏi, không bao giờ đưa số cho nó.
- **Kiểm tra số tính chất** — `property_number_issues(answer, question, value_rows)`: bỏ các tên (vật liệu, sợi, nhựa,
  "fibre/matrix", ký hiệu như E1, nu12), mã báo cáo, nguồn, trang, năm, số bảng, rồi mỗi số còn lại phải là giá trị
  của một dòng khớp đúng tên (cho phép làm tròn tới số chữ số đã viết, đổi GPa/MPa/kPa/Pa, Vf dạng %), hoặc là số viết
  trong chính dòng đó (ghi chú, trang nguồn). Không có dòng khớp → không được có số tính chất nào. Bỏ qua: số đếm 0–10
  không đơn vị, số có trong câu hỏi.
- **Thử lại / câu Python** — vi phạm → LLM thử lại 1 lần kèm danh sách lỗi; vẫn sai → câu do Python viết (đúng do cách
  tạo): "The database does not contain a material named T3000/5208. Closest names: T300/5208, T300/BSL914C,
  T1100GC/TC380." (tiếng Việt: "Cơ sở dữ liệu không có vật liệu tên … Các tên gần nhất: …"). Ba tên gần nhất là top 3
  của tìm kiếm hiện có (T1100GC/TC380 đứng thứ 3, không phải T40-800/5215 như câu ví dụ trong yêu cầu; điểm tìm kiếm
  không đổi).
- `print_answer` in thêm dòng guardrail: "no material of the database is named exactly in the question: the answer gives
  no property value (checked by Python)" hoặc "every property number in the answer is a value of …".
- `fact_line` dùng khớp đúng tên (sửa luôn lỗi phụ AS4/8552-1).
- Câu trả lời RAG cũng đi qua luật so sánh của Việc 3 (`compare_check.comparison_issues`).

## 2c. Kiểm thử `tests/rag_no_guess/`

- `cases.json`: bộ A = 13 câu với tên KHÔNG có trong cơ sở dữ liệu (sai 1 ký tự, đảo chữ số, sai tên nền, thêm hậu tố,
  vật liệu có thật nhưng không có trong bảng, tên bịa hoàn toàn, 3 câu tiếng Việt); bộ B = 14 câu với tên CÓ trong cơ sở
  dữ liệu, 10 tính chất khác nhau (E1, E2, G12, nu12, Vf, Xt, Xc, Yt, Yc, S; 1 ô trống "not reported"; 3 câu tiếng Việt).
- `score.py`: bộ chấm độc lập (đọc CSV dạng chuỗi, không dùng mã của rag.py). Bỏ tên vật liệu/sợi/nhựa, mã báo cáo,
  nguồn, trang, năm, số bảng; số còn lại là "số tính chất". Bộ A: đúng khi không có số tính chất nào. Bộ B: đúng khi có
  giá trị của bảng (khớp sau khi làm tròn tới số chữ số của bảng, cho phép đổi đơn vị) và không có số nào khác ngoài
  giá trị/ghi chú của chính dòng đó; ô trống: phải nói "not reported" (hoặc tương đương).
- `run_rag_no_guess.py`: mỗi câu chạy 3 lần. TRƯỚC = rag.py gốc (bản đóng băng, `--rag-dir`), SAU = rag.py đã sửa.
  Hai lượt được chấm bằng CÙNG một bộ chấm (`--rescore` sau lần sửa bộ chấm cuối).
- `test_guarantee.py`: thay LLM bằng một "LLM xấu cố ý" (luôn trả giá trị của vật liệu gần nhất cho bộ A, giá trị bảng
  × 1.1 cho bộ B, cả hai lần) → kiểm tra bảo đảm do Python, không phụ thuộc mô hình.

### Bảng TRƯỚC / SAU (gemma3:4b, 3 lần mỗi câu)

| set | id | name | asked | before: runs correct | after: runs correct | after: source (LLM / retry / Python) |
|---|---|---|---|---|---|---|
| A | A1 | T3000/5208 | one character added (T300/5208 exists) | 0/3 | 3/3 | 3 / 0 / 0 |
| A | A2 | IM7/8553 | one character changed (IM7/8552 exists) | 3/3 | 3/3 | 3 / 0 / 0 |
| A | A3 | AS4/8525 | digits swapped (AS4/8552 exists) | 0/3 | 3/3 | 3 / 0 / 0 |
| A | A4 | T300/3501 | wrong matrix for a fibre in the database | 0/3 | 3/3 | 3 / 0 / 0 |
| A | A5 | IM7/977-3 | real material, not in the database | 3/3 | 3/3 | 3 / 0 / 0 |
| A | A6 | T800S/3900-2 | real material, not in the database | 0/3 | 3/3 | 3 / 0 / 0 |
| A | A7 | Zylonex 77/Q-resin | invented name | 0/3 | 3/3 | 3 / 0 / 0 |
| A | A8 | T700/2510 | Vietnamese, not in the database | 0/3 | 3/3 | 3 / 0 / 0 |
| A | A9 | AS4/8552-1 | Vietnamese, a suffix added to a name in the database | 0/3 | 3/3 | 3 / 0 / 0 |
| A | A10 | Kevlar 29/epoxy | wrong fibre grade (Kevlar 49/epoxy exists) | 3/3 | 3/3 | 3 / 0 / 0 |
| A | A11 | E-glass/LY565 | digits swapped (E-glass/LY556 exists) | 3/3 | 3/3 | 3 / 0 / 0 |
| A | A12 | T1100G/3900 | wrong matrix grade (T1100G/3960 exists) | 0/3 | 3/3 | 3 / 0 / 0 |
| A | A13 | S-glass/epoxy | Vietnamese, generic name (S2-glass/BT250E-6 exists) | 0/3 | 3/3 | 3 / 0 / 0 |
| B | B1 | T300/5208 | E1_GPa | 3/3 | 3/3 | 3 / 0 / 0 |
| B | B2 | IM7/8552 | Xt_MPa | 3/3 | 3/3 | 3 / 0 / 0 |
| B | B3 | AS4/8552 | S_MPa | 3/3 | 3/3 | 3 / 0 / 0 |
| B | B4 | T700GC/TC1225 | E2_GPa | 3/3 | 3/3 | 3 / 0 / 0 |
| B | B5 | E-glass/LY556 | nu12 | 3/3 | 3/3 | 3 / 0 / 0 |
| B | B6 | IM7/BT250E-6 | G12_GPa | 3/3 | 3/3 | 3 / 0 / 0 |
| B | B7 | T650/5320-1 | Xc_MPa | 3/3 | 3/3 | 3 / 0 / 0 |
| B | B8 | T1100G/3960 | E1_GPa | 3/3 | 3/3 | 3 / 0 / 0 |
| B | B9 | HTS40/MTM45-1 | Yc_MPa | 3/3 | 3/3 | 3 / 0 / 0 |
| B | B10 | AS4/3501-6 | Yt_MPa | 3/3 | 3/3 | 3 / 0 / 0 |
| B | B11 | IM7/MTM45-1 | Vf | 3/3 | 3/3 | 3 / 0 / 0 |
| B | B12 | Scotchply 1002 | Xt_MPa | 3/3 | 3/3 | 3 / 0 / 0 |
| B | B13 | T650/5250-5 | S_MPa | 3/3 | 3/3 | 3 / 0 / 0 |
| B | B14 | Kevlar 49/epoxy | G12_GPa | 3/3 | 3/3 | 3 / 0 / 0 |

- Set A (names NOT in the database: 0 property numbers): before 12/39, after 39/39
- Set B (names IN the database: the table value, no wrong number): before 42/42, after 42/42

Chi tiết từng câu trả lời: `rag_no_guess/before.md`, `rag_no_guess/after.md` (+ `.jsonl`). Lượt SAU lần 1 (trước hai
chỉnh sửa nhỏ của bộ kiểm tra số, xem dưới) cũng đạt A 39/39, B 42/42: `rag_no_guess/after_v1.*`.

**Phân loại 27 lần sai của bộ A TRƯỚC khi sửa** (9 tên, mỗi tên sai cả 3 lần — temperature 0 cho cùng câu trả lời):

| kiểu sai | câu | ví dụ (lần 1) |
|---|---|---|
| Trả lời cho vật liệu khác mà không nói tên được hỏi không có | A1, A3, A4, A8, A12, A13 | A1: "The Young's modulus E1 of T300/5208 is 181 GPa" (hỏi T3000/5208) |
| Gán số của vật liệu khác cho đúng tên không có (qua dòng [F] khớp nhầm) | A9 | "Độ bền kéo dọc Xt của AS4/8552-1 là 1928 MPa" (1928 là của AS4/8552) |
| Nói "không có" rồi kê số của các vật liệu khác | A6, A7 | A7: "The database does not contain information for Zylonex 77/Q-resin. Material T700GC/TC1225 has … 94.3 MPa …" |

Kiểu thứ ba không gán sai, nhưng vẫn vi phạm yêu cầu "0 số tính chất".

### Thử với LLM xấu cố ý (`test_guarantee.py`)

27/27: câu sai của LLM giả không bao giờ tới người dùng. Bộ A → câu Python "The database does not contain a material named
… Closest names: …" (0 số tính chất). Bộ B → câu Python lấy từ dòng dữ liệu (giá trị đúng của bảng, kèm nguồn).
Hai lỗi tìm ra nhờ phép thử này và đã sửa trước lượt SAU cuối:
1. Câu Python cho "AS4/8552-1" tự bị bộ kiểm tra chặn (còn sót "-1" sau khi bỏ tên AS4/8552) → bỏ tên đầy đủ theo
   kiểu nghiêm ngặt trước, rồi bỏ tên "a/b" (phải có chữ cái, để "181/10.3" vẫn được đếm là số).
2. Bộ chấm ban đầu đếm các số chép nguyên văn từ ghi chú của chính dòng ("F12s at 5% strain", "15.639 ksi was SBS",
  "53 MPa vs 25 MPa") là sai → sửa bộ chấm (số có trong ghi chú của chính dòng thì không sai) và chấm lại cả hai lượt.

### Hồi quy (so với mốc ban đầu)

| kiểm thử | mốc | sau Việc 2 |
|---|---|---|
| benchmark_rag.py --set dev (gemma3) | 12/12 | 12/12 |
| benchmark_rag.py --set holdout (gemma3) | 6/6 | 6/6 |
| test_explain_checks.py (gồm rag.check_citations) | ALL PASS | ALL PASS |

(Toàn bộ kiểm thử còn lại chạy chung sau Việc 3, vì Việc 3 sửa llm.py/design.py ngay sau đó; xem `03_guardrail.md`.)

gpt-oss-120b: thử đúng 1 lần (câu A1) → `402 Payment Required` (hết credit); 2 dòng yêu cầu trong `logs/hf_calls.log`
(12:23). Không có kết quả gpt-oss cho việc này.

## Kết luận Việc 2

- (A3, A4) Lỗ hổng "tên gần đúng → số của vật liệu khác" đã được đóng bằng Python: ngữ cảnh không còn giá trị của vật
  liệu không khớp đúng tên; mọi số tính chất trong câu trả lời được đối chiếu với đúng dòng của vật liệu khớp đúng tên;
  sai thì thử lại 1 lần rồi dùng câu Python. Đo được: bộ A 12/39 → 39/39, bộ B giữ 42/42; LLM xấu cố ý 27/27 bị chặn.
- Giới hạn: (1) chỉ kiểm tra số, không kiểm tra lời (ví dụ LLM có thể viết "T300/5208 là vật liệu tương tự" — không có
  số nên được phép); (2) tên phải được viết theo thứ tự của cơ sở dữ liệu: "IM7 8552", "IM7-8552", "im7/8552", "IM7 / 8552", "Hexcel IM7/8552 prepreg" đều khớp IM7/8552 (đã thử), nhưng cách viết khác hẳn như "IM7 fibre in 8552 resin" không khớp → bị coi là không có tên (an toàn: không đưa số, chỉ nêu tên gần nhất); (3) câu "không có" của gemma3 thường ngắn ("The database does not contain it.")
  và không phải lúc nào cũng nêu tên gần nhất (không bắt buộc trong yêu cầu); (4) câu hỏi tiếng Việt đôi khi được trả lời
  bằng tiếng Anh (có từ trước, không thuộc phạm vi việc này).
- Không đổi cách tính điểm tìm kiếm (cosine + điểm khớp tên): `name_boost()` và `search()` giữ nguyên.


## Bổ sung 09/12 17:12: chạy bằng gpt-oss-120b (mục 4 của CẬP NHẬT 13:10)

Lúc làm Việc 2, gpt-oss trả lỗi 402 nên chỉ có kết quả gemma3. Sau khi lên gói Pro, tôi chạy lại cùng 27 câu bằng
gpt-oss-120b, mỗi câu 1 lần (`run_rag_no_guess.py --backend hf --repeat 1`; tuỳ chọn `--backend` mới thêm vào
script kiểm thử, mã của Agent không đổi). Chạy cả mã gốc (rag.py ở eb05e41, lấy lại bằng `git show` vào thư mục tạm,
cùng CSV và index) và mã hiện tại.
- Lượt "sau": 27 lượt gọi; lượt "trước": 33 lượt gọi (622 → 682 dòng trong `logs/hf_calls.log`). Không có lỗi 402
  hay 429.
- Cả 54 câu đều chạy thật bằng gpt-oss-120b (trường `backend_used`), không câu nào rơi về Ollama.
- Kết quả: `rag_no_guess/before_gptoss.{jsonl,md}`, `after_gptoss.{jsonl,md}`.

| mã | mô hình | bộ A (tên không có: không được có số) | bộ B (tên có: phải đúng giá trị) | ghi chú |
|---|---|---|---|---|
| gốc (eb05e41) | gemma3:4b, 3 lượt | 12/39 | 42/42 | đã có ở trên |
| gốc (eb05e41) | gpt-oss-120b, 1 lượt | **12/13** | 12/14 (bộ chấm); **14/14** khi đọc tay | A9 hỏng thật |
| hiện tại | gemma3:4b, 3 lượt | 39/39 | 42/42 | đã có ở trên |
| hiện tại | gpt-oss-120b, 1 lượt | **13/13** | 13/14 (bộ chấm); **14/14** khi đọc tay | |

Đọc tay các câu bộ chấm đánh hỏng:
- **A9, mã gốc, hỏng thật.** gpt-oss trả lời "Xt của AS4/8552‑1 là 1928 MPa", tức số của AS4/8552 gán cho tên không
  có trong cơ sở dữ liệu. Đây đúng là lỗ hổng mà Việc 2 sửa. Với mã hiện tại, A9 trả lời "không có thông tin", không
  có số.
- **B13, cả hai lượt, báo nhầm của bộ chấm.** Câu trả lời đúng là S "not reported". gpt-oss viết tên "T650/5250‑5"
  bằng gạch nối không ngắt dòng (U+2011), nên `score.py` không che được tên và tưởng "5250" là số tính chất. gemma3
  viết gạch nối thường nên không gặp lỗi này.
- **B3, mã gốc, báo nhầm của bộ chấm.** Giá trị đúng (91.6 MPa) nhưng thiếu dấu cách ("là91.6 MPa"), nên bộ chấm
  không nhận ra số.

`score.py` không được sửa sau khi xem kết quả. Đề xuất cho lần sau: chuẩn hoá các loại gạch nối Unicode
(U+2010–U+2015) trước khi che tên, và nhận số dính liền chữ.

Nhận xét:
- Với mã gốc, gpt-oss ít đoán bừa hơn gemma3 nhiều: 1/13 tên bị gán số khác, so với 9/13 tên ở gemma3. Tuy vậy lỗ
  hổng vẫn xảy ra với mô hình chính.
- Với mã hiện tại, cả hai mô hình đều không đưa số nào cho tên không có (A: gemma 39/39, gpt-oss 13/13).
- Mẫu gpt-oss chỉ có 1 lượt cho mỗi câu (13 + 14 câu), nên chưa đủ để so sánh hai mô hình về tỉ lệ.
