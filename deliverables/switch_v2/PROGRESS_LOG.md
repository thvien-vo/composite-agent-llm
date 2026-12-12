# Đợt 2: chuyển Agent sang dữ liệu v2, nhật ký

Nhánh `data-v2-switch`, tạo từ `main` 043f86c ngày 2026-12-12 (đã `git pull`, không force).
Đề bài lưu ở `deliverables/switch_v2/PROMPT.md` (không commit).

## 0. Chuẩn bị

- `git checkout main` rồi `git pull` (fast-forward e5266a6..043f86c), tạo nhánh `data-v2-switch`.
- Baseline "main trước khi chuyển" chạy trên một git worktree tách riêng của main (thư mục tạm, venv nối bằng
  junction tới `venv`, không sửa venv). Worktree dùng đúng file CSV v1 và đúng `python/rag_index.json` của thư mục
  làm việc. Lý do: vân tay (fingerprint) của chỉ mục tính trên byte của CSV. Bản checkout mới có kết thúc dòng LF,
  còn thư mục làm việc có CRLF, nên chỉ mục bị dựng lại. Dựng lại bằng nomic-embed-text cho vector lệch tới 2,8e-4,
  tức là không trùng từng bit. Vì vậy với v1 phải giữ nguyên file chỉ mục cũ (đổi tên), không dựng lại.
- `tests/run_checks.py` của main: lượt đầu bị `run_guarded` dừng ở bước `pytest_optimization` vì RAM trống xuống
  0,97 GB (trình duyệt đang mở). Đã `ollama stop nomic-embed-text` và chạy các bước còn lại bằng `--only` vào thư
  mục thứ hai (`main_before_2`). Lượt hai lại dừng ở `demo_design` (RAM trống thấp nhất 0,66 GB), nên đã
  `ollama stop gemma3:4b` và chạy tiếp vào `main_before_3`, rồi `main_before_4` (hai bước FSDT). Bốn thư mục gộp lại đủ
  16 bước của `run_checks.py` (không `--llm`):
  - `test_checks`, `test_explain_checks`, `test_design_checks`: ALL PASS. `test_ml`: exit 0. `demo_reference`: PASS.
  - `pytest_optimization`: 176 passed.
  - `demo_analysis`: max FI 0,3405, ABD11 7,637e+07, lớp tới hạn 4, hệ số an toàn 2,937, lời giải thích do LLM viết
    (sau một lần thử lại).
  - `demo_design`: [-45/45_2/-45/45/-45_2/45/90/0_2/90]s, 24 lớp, proven optimum, MATLAB PASS.
  - `guardrail_compare`, `guardrail_wiring`, `rag_guarantee`: ALL PASS. `unit_reader`: 172/172.
    `benchmarks_classic`: 60/60. `fsdt_plate_mode`: 47/47. `fsdt_validation`: 37/37.
- `tests/data_switch/snapshot.py` ghi ra mọi kết quả tất định của phần tra cứu vật liệu và các hàm RAG: khớp tên,
  thuộc tính lớp của từng vật liệu, `get_material`, văn bản của từng dòng, `exact_materials`, `fact_line`,
  `ranking_block`, câu trả lời dựng sẵn, `property_number_issues`, `check_citations`, điểm tìm kiếm top 5 của 35 câu
  hỏi. Chụp trên main hai lần cho kết quả giống hệt nhau, nên phép so sánh này ổn định.

## 1. Việc 1: một chỗ cấu hình

- Thêm `python/dataset.py`. Biến môi trường `COMPOSITE_DATA` (mặc định `v2`; `v1` thì dùng
  `python/composite_lamina_dataset_v4.csv` và `python/rag_index_v1.json`; giá trị khác thì dừng). Mọi chỗ đọc dữ liệu
  vật liệu đi qua đây: tra tên (`materials.py`), Analysis (`main.py`, `llm.py`), Design (`design.py`,
  `optimization/material.py`), Plate (`plate.py`), RAG (`rag.py`), guardrail (`llm.py`, `rag.py`) và bộ chấm
  `tests/rag_no_guess/score.py`.
- Không xóa, không sửa file v1. `python/rag_index.json` đổi tên thành `python/rag_index_v1.json` (sha256 không đổi,
  d902ada4…); `.gitignore` thêm hai tên mới (chỉ mục vẫn không được theo dõi, như trước).
- Kiểm tra: với `COMPOSITE_DATA=v1`, ảnh chụp tất định của nhánh trùng từng byte với ảnh chụp của main, kể cả điểm
  tìm kiếm (`_tmp/snap_v1.json` = `_tmp/snap_main.json`).

## 2. Việc 2: tra tên, Analysis, Design, Plate

- Đọc file rộng v2, giữ quy tắc khớp tên hiện tại (thớ + nhựa, n-gram tới 3 từ). Các dòng 101–123 có tên ngắn suy
  theo quy tắc (ví dụ `AS4/E7K8`, `T700G/2510`); 23/23 tên ngắn tìm đúng dòng của nó.
- `typical_datasheet`: tính bình thường; nguồn in là "typical datasheet value: <nguồn>"; ghi chú `[data]` nêu nhãn
  và nguồn; lời nhắc cho LLM giải thích yêu cầu nói rõ đây là giá trị datasheet điển hình.
- Thiếu thuộc tính: `MissingPropertyError`, từ chối kèm danh sách thuộc tính thiếu và lời mời ghi chúng trong yêu
  cầu (ví dụ "nu12 = <value>, Yc = <value> MPa"). Không dùng RF hay giá trị khác. RF vẫn dùng khi chỉ nêu nhóm.
- Thứ tự S: S_5pct → S_pm45_max → S_vnotch_max → S_unknown; in định nghĩa đã dùng và test_method. Guardrail chấp
  nhận các cụm định nghĩa S (chỉ ở v2).
- E2c không bao giờ dùng làm E2 (AS4/LMPAEK bị từ chối vì thiếu E2 và Yt, thông báo nêu rõ E2c không dùng).
- Vật liệu ngừng sản xuất: tính bình thường, ghi chú "discontinued".
- CPT của cơ sở dữ liệu chỉ in để tham khảo ("database CPT: … mm (information only, not used in the
  calculation)"); độ dày lớp mặc định của Design giữ 0,125 mm.
- Kết quả trên 48 dòng: tính được ngay (không cần người dùng cho thêm số) 23 dòng gốc (trừ T40-800/5215 và
  T650/5250-5) và 5 dòng mới (T700G/2510, T300/976, IMS65/EP2190, AS7/LMPAEK, T700GC-12K/TC1225); 18 dòng mới còn lại
  bị từ chối kèm danh sách thuộc tính thiếu.

## 3. Việc 3: RAG

- Chỉ mục mới `python/rag_index_v2.json` (48 vật liệu, nomic-embed-text qua Ollama, sha256 c2529676…). Văn bản mỗi
  dòng giữ thứ tự cũ và thêm: tên ngắn, trang của từng giá trị (dòng 101–123), định nghĩa S đã dùng, quality_flag
  (kèm "typical datasheet value"), nguồn, trạng thái discontinued, ghi chú. Cách tính điểm không đổi
  (cosine + khớp tên trên tên đầy đủ).
- Câu trả lời RAG dẫn nguồn và trang, mang nhãn "typical datasheet value" và "discontinued" khi áp dụng, nêu định
  nghĩa S; nếu LLM bỏ sót, Python thêm một dòng "(Database labels added by Python: …)". Quy tắc "không có đúng tên thì
  không đưa số" giữ nguyên.
- Top-3 cho câu "What is the Young's modulus E1 of T3000/5208?" (dùng cho hình F3 đợt sau):

  | hạng | v1 (main, rag_index_v1.json) | điểm (cosine + tên) | v2 (rag_index_v2.json) | điểm (cosine + tên) |
  |---|---|---|---|---|
  | 1 | T300/5208 | 1,2066 (0,7066 + 0,50) | T300/5208 | 1,2038 (0,7038 + 0,50) |
  | 2 | T300/BSL914C | 0,9060 (0,6560 + 0,25) | T300/BSL914C | 0,9051 (0,6551 + 0,25) |
  | 3 | T40-800/5215 | 0,6569 (0,6569 + 0) | Toray 2511 / T800SC-24K UD 200 gsm (P211AS-200) | 0,8978 (0,6478 + 0,25) |

  Ghi chú: hạng 3 của v2 được cộng 0,25 điểm tên vì một phần của tên đầy đủ là "gsm", và chuỗi câu hỏi sau khi bỏ
  dấu cách có "youn**gsm**odulus". Đây là hệ quả của công thức điểm cũ (không đổi theo đề bài) gặp tên dài có chữ
  "gsm" (dòng 101, 102, 103, 104 và 123). Mọi câu hỏi có "Young's modulus" đều cộng 0,25 cho năm dòng này. Không ảnh hưởng
  quy tắc không đoán số (câu này vẫn trả lời "không có T3000/5208"), nhưng nên cân nhắc khi vẽ lại F3. Cùng cơ chế: câu
  hỏi có chữ "NCAMP" cộng 0,25 cho bốn dòng 120–123 (tên đầy đủ có "(NCAMP)"), câu có chữ "tape" cộng cho 15 dòng
  MIL-HDBK/HexPly/Toray Cetex. Câu xếp hạng vẫn dùng bảng xếp hạng của Python trên toàn bộ cơ sở dữ liệu, nên không bị
  ảnh hưởng. Muốn bỏ hiện tượng này thì cho phần khớp tên dùng tên ngắn của các dòng mới (một thay đổi cách tính điểm,
  cần duyệt riêng).
- `tests/rag_no_guess/`: không tên nào của bộ A có trong v2 (cả tên đầy đủ lẫn tên ngắn), nên kỳ vọng bộ A giữ
  nguyên. Bốn câu có tên gần trong v2 được ghi chú `v2_note`: A6 T800S/3900-2 (v2 có T800S/3900), A8 T700/2510 (v2 có
  T700G/2510), A12 T1100G/3900 (v2 có T1100G/4000 và T800S/3900), A13 S-glass/epoxy (v2 có hai dòng S2-449/SP381).
  Bộ B thêm B15–B21 (dòng mới, gọi bằng tên ngắn, đánh dấu `"data": "v2"`, bỏ qua khi chạy v1): T700G/2510 S,
  AS4/E7K8 Xt, IMS65/EP2190 E1, AS4/LMPAEK E2 (ô trống, chỉ có E2c), M46JB/2511 G12 (ô trống), T300/976 nu12,
  IM6/APC-2 S.

## 4. Việc 4: kiểm thử

### `tests/run_checks.py` (không `--llm`) trên nhánh, dữ liệu v2 (mặc định)

Thư mục `run_checks/branch_v2/`. 17 bước (16 bước cũ + `data_v2`), tất cả exit 0:

| bước | main trước khi chuyển | nhánh, v2 |
|---|---|---|
| test_checks, test_explain_checks, test_design_checks | ALL PASS | ALL PASS |
| test_ml | exit 0 | exit 0 |
| demo_reference | PASS | PASS |
| pytest_optimization | 176 passed | 176 passed |
| demo_analysis | max FI 0,3405; ABD11 7,637e+07; lớp 4; SF 2,937 | giống hệt |
| demo_design | [-45/45_2/-45/45/-45_2/45/90/0_2/90]s, 24 lớp, proven optimum, MATLAB PASS | giống hệt |
| guardrail_compare, guardrail_wiring, rag_guarantee | ALL PASS | ALL PASS (rag_guarantee 34/34, trước 27/27: thêm 7 câu B mới) |
| unit_reader | 172/172 | 172/172 |
| benchmarks_classic | 60/60 | 60/60 |
| fsdt_plate_mode / fsdt_validation | 47/47 / 37/37 | 47/47 / 37/37 |
| data_v2 (mới) | - | 30/30 |

So từng dòng đầu ra của hai demo (bỏ thời gian và RAM trống):
- Analysis T300/5208 [0/45/-45/90]s, Nx = 100 N/mm: mọi số của bước đọc, thuộc tính lớp, CLT và kết luận giống hệt.
  Khác: thêm dòng `[data] S used: S_unknown (...)` và dòng "Material data: …" sau lời giải thích; câu chữ lời giải thích
  của gemma3 khác (lời nhắc nay ghi định nghĩa S trong nhãn của S), qua guardrail ngay lần đầu (main: sau một lần thử
  lại).
- Design IM7/8552, Nxy = 40 kN/m: chuỗi lớp, số lớp, trạng thái, kiểm tra MATLAB và cả lời giải thích giống hệt. Khác:
  hai dòng `[data]` (S used: S_5pct …; database CPT: 0.1829 mm, chỉ để tham khảo) và dòng "Material data: …".
- Nguyên nhân số liệu không đổi: S được chọn của mọi dòng gốc bằng đúng S_MPa của v1 (T300/5208 = 68 MPa,
  IM7/8552 = 91,1 MPa), các giá trị khác của 25 dòng gốc trong v2 không đổi so với v1.

### `tests/run_checks.py` với `COMPOSITE_DATA=v1`

Thư mục `run_checks/branch_v1/`. So từng dòng đầu ra của 16 bước với baseline của main (bỏ thời gian, RAM trống,
ngày giờ và đường dẫn gốc): 16/16 bước giống hệt, kể cả lời giải thích của gemma3 trong hai demo (demo Analysis
cũng "after one retry" như main). Khác duy nhất: thời gian chạy pytest. Bước mới `data_v2` in "skipped" và thoát 0.
Thêm vào đó, ảnh chụp tất định (`snapshot.py`) của nhánh với v1 trùng từng byte với main, và chấm lại 324 câu trả lời
RAG đã lưu của các đợt trước bằng `score.py` mới (v1) cho đúng kết quả cũ.

So lượt v2 với main bằng cùng cách: 13/16 bước giống hệt từng dòng; khác ở demo Analysis, demo Design (các dòng
`[data]`, xem trên) và `rag_guarantee` (tên gần nhất in tên ngắn, câu giả của LLM lấy số của vật liệu gần nhất mới,
thêm B15–B21: 34/34).

Sau khi sửa nhãn tiếng Việt (mục dưới), chạy lại hai bước bị ảnh hưởng: `run_checks/branch_v2_rag_rerun/`,
`rag_guarantee` ALL PASS (34/34), `data_v2` ALL PASS (30/30).

### Bộ kiểm thử mới `tests/data_switch/test_data_v2.py` (30 trường hợp, không gọi LLM)

30/30 đạt, cả khi chạy riêng lẫn trong `run_checks.py`. Nhóm trường hợp:
- tra tên: 23/23 tên ngắn của dòng 101–123 tìm đúng dòng;
- Analysis cho cả 23 dòng mới: 5 dòng tính bằng đúng số của bảng, 18 dòng bị từ chối với đúng danh sách thuộc tính thiếu;
  T300/976 (MIL-HDBK, measured, S_pm45_max);
- nhãn datasheet T700G/2510 kèm nguồn; định nghĩa S (S_vnotch_max với test method, thứ tự S trên 48 dòng, quy tắc thứ tự
  khi có nhiều định nghĩa);
- thiếu thuộc tính: M46JB/2511, AS4/LMPAEK (E2c không dùng, số 9,694 không xuất hiện), T650/5250-5 (không RF),
  T40-800/5215 (giá trị bất thường không dùng); E2c không bao giờ thành E2;
- giá trị người dùng cho thêm (chỉ điền chỗ thiếu; nu12 = 0,7 bị từ chối kèm lý do);
- discontinued (T650/5250-5 với S cho thêm); chỉ nêu nhóm thì vẫn dùng RF; CPT chỉ in tham khảo, Design giữ 0,125 mm;
- Design từ chối M46JB/2511, nhận S cho thêm của T650/5250-5; Plate từ chối AS4/LMPAEK;
- guardrail: chữ định nghĩa S và "typical datasheet value" không bị báo, số sai cạnh định nghĩa S vẫn bị bắt;
- RAG: tên ngắn đúng dòng, "M46J/2511" và "T700/2510" không phải tên; dòng tra cứu có trang, nhãn, định nghĩa S; E2 của
  AS4/LMPAEK là "not reported"; Python thêm nhãn khi LLM bỏ sót; LLM giả trả số sai thì người dùng không thấy; xếp hạng
  mang nhãn datasheet;
- `COMPOSITE_DATA=v1`: 25 dòng, `rag_index_v1.json`, RF điền S của T650/5250-5 như cũ; giá trị lạ thì dừng.

### Kiểm thử LLM (không chạy lại bộ đo 85 yêu cầu)

| bộ | gemma3:4b (theo nhóm) | baseline gemma3 | gpt-oss-120b (1 lần) | baseline gpt-oss |
|---|---|---|---|---|
| RAG no-guess, bộ A | 39/39 (13 câu × 3) | 39/39 (2026-12-09, `after`) | 13/13 | 13/13 (2026-12-09, `after_gptoss`) |
| RAG no-guess, bộ B | 63/63 (21 câu × 3; mới B15–B21: 21/21) | 42/42 (14 câu × 3) | 21/21 | 13/14 |
| đọc yêu cầu, old28 | 28/28 | 28/28 (2026-12-11) | 21/28 | 27/28 (2026-12-11) |
| đọc yêu cầu, new | 16/16 | 16/16 | 15/16 | 16/16 |
| benchmark Design (gemma có giải thích) | 22/22 | 22/22 | không chạy (xem dưới) | 22/22 |

- gemma3, so từng câu với tệp kết quả của baseline:
  - hai bộ đọc yêu cầu: mọi giá trị đọc được giống hệt; chỉ khác câu ghi chú vật liệu ("not in the database
    (48 materials)" thay cho 25; IM7 nay khớp 5 dòng; M4 "T800S/3900-2" nay ghi "identifies only the fibre: 1 row(s)
    (Toray 3900 / T800S…) -> not unique" vì v2 có T800S/3900, rồi vẫn dùng RF nhóm như cũ);
  - benchmark Design: chuỗi lớp, số lớp, kết quả, trạng thái và cả 22 lời giải thích giống từng chữ; chỉ thêm trường mới
    `given` (rỗng) và câu đếm 48 vật liệu;
  - RAG no-guess: Python thêm nhãn vào 26/102 câu trả lời (LLM bỏ sót "typical datasheet value", định nghĩa S hoặc
    trang); 3 câu là câu trả lời dựng sẵn.
- gemma3, bộ nhớ: 31 nhóm (RAG 12, old28 7, new 4, Design 8), gỡ mô hình sau mỗi nhóm; RAM trống thấp nhất 2,0 GB
  (Design), không nhóm nào bị dừng. Số đo: `llm_gemma3/memory_per_group.jsonl`.
- gemma3, sự cố hạ tầng: ở lượt RAG cuối, 4 câu đầu nhóm (A4, A7, B3, B18 lượt 0) nhận lỗi Ollama 500 "llama-server
  process has terminated: exit status 0xc0000409" ngay khi mô hình vừa được nạp lại sau lần gỡ của nhóm trước; câu trả lời
  rỗng (A4, A7 bị chấm "đúng" chỉ vì rỗng). Đã xóa 4 dòng lỗi và chạy bù đúng 4 câu đó (`--reuse`); A4 lại gặp lỗi đó ở
  lần bù đầu, nên gửi hai yêu cầu "Say OK." để nạp mô hình trước rồi chạy bù lần nữa. Bản gốc có lỗi:
  `_tmp/v2_gemma3_with_errors.jsonl` (không commit). Lượt gemma RAG trước khi sửa nhãn tiếng Việt (không có lỗi Ollama):
  39/39, 63/63.
- gpt-oss-120b:
  - RAG no-guess chạy lại từ đầu sau khi sửa lỗi ở mục dưới: 13/13, 21/21; Python thêm nhãn vào 8/34 câu. Lượt này chạy
    trước bản sửa nhãn tiếng Việt; bản sửa chỉ đổi chữ của câu trả lời dựng sẵn tiếng Việt, mà lượt này không có câu
    nào như vậy (câu dựng sẵn duy nhất, B17, bằng tiếng Anh), nên không chạy lại.
  - đọc yêu cầu: 8 câu hỏng (old28: D3, D5, D7, H2, H6, T2, T6; new: M4) đều do mô hình trả JSON cụt (chuỗi khoảng
    trắng tới hết giới hạn) hoặc thiếu dấu phẩy, Python từ chối đúng. Đây là cùng kiểu lỗi đợt trước gặp ở T1. Lời nhắc
    đọc yêu cầu không dùng dữ liệu vật liệu, nên giống hệt main; lỗi nằm ở phía nhà cung cấp. Không chạy lại vì đề bài
    nói mỗi câu 1 lần.
- Lượt gọi Hugging Face của đợt này: 828 → 936, tức 108 lượt: 28 (lượt RAG đầu, dừng khi thấy lỗi), 36 (RAG chạy lại),
  44 (old28 + new).

### Lỗi tìm được khi chạy gpt-oss-120b lần đầu, đã sửa

Lượt gpt-oss-120b đầu tiên của bộ RAG no-guess (dừng sau 13 câu A và 12 câu B, tốn 28 lượt gọi HF: 828 → 856) cho
4/13 câu bộ A bị chấm sai. Đọc từng câu thì LLM không đoán số: nó chép danh sách "tên gần nhất" do Python đưa, mà danh
sách này in tên đầy đủ của v2 có số ("T800SC/2511 (Toray 2511 / T800SC-24K UD 200 gsm (P211AS-200))",
"AS4/3502 (MIL-HDBK-17-2F 4.2.8 AS4 12k/3502 UD tape)"). Ba nguyên nhân:
- `score.py`: bộ lọc số trang ("p" + số) ăn mất "P211…" trong tên trước khi tên được gỡ, nên "200" còn lại;
- `rag.py`: "MIL-HDBK-17-2F" bị gỡ trước tên đầy đủ, nên "4.2.8" còn lại và câu trả lời dựng sẵn của A9 không qua
  được chính bước kiểm tra của nó;
- câu B21 (IM6/APC-2): số "-45" của chuỗi định nghĩa S ("+-45 tension, ASTM D 3518-76") bị coi là số thuộc tính.

Sửa (chỉ có hiệu lực với v2, v1 giữ nguyên):
- danh sách tên gần nhất chỉ in tên ngắn (T800SC/2511);
- `rag.py` và `score.py` gỡ tên đầy đủ, tên ngắn và tên được hỏi TRƯỚC mọi bước khác, rồi gỡ các số là một phần
  của tên sản phẩm ("200 gsm", "12k", "34% RC", "0.25 in", số mục "4.2.8"); `rag.py` che thêm các cụm định nghĩa S
  (dùng chung hàm che của guardrail giải thích);
- câu trả lời dựng sẵn ghi "tên ngắn (tên đầy đủ)"; trang của giá trị chỉ thêm khi khác danh sách trang của nguồn
  (trước đó in trùng "pp. 2, page 2").

Kiểm lại: chấm lại các câu đã lưu của lượt dừng thì 13/13 câu A đạt; 34/34 câu trả lời dựng sẵn qua được bước kiểm
tra của chính nó; với v1, ảnh chụp vẫn trùng từng byte với main và chấm lại 324 câu trả lời đã lưu của các đợt trước
không đổi câu nào. Lượt gpt-oss-120b được chạy lại từ đầu sau khi sửa.

Sửa thêm sau khi so đầu ra `rag_guarantee` của v2 với main: câu trả lời dựng sẵn tiếng Việt của v2 ghi "(source: …;
status: …" thay vì "(nguồn: …; trạng thái: …" như v1. Đã dịch các nhãn này (nhãn "typical datasheet value" và tên định
nghĩa S giữ nguyên để luôn khớp yêu cầu của đề bài).

Ghi nhận, không sửa (có từ trước, v1 cũng vậy): câu xếp hạng dựng sẵn ghi "(all materials, 25 materials with data)";
con số đếm này bị `property_number_issues` báo là số lạ (v1: 24, 25; v2: 46, 48). Chỉ in một cảnh báo, câu trả lời
vẫn đúng.

## 5. Việc 5: README

- "database of 25 lamina systems" → 48 lamina systems (data v2), kèm `COMPOSITE_DATA=v1` để quay về 25 hệ của các kết
  quả cũ. Thêm mục ngắn "Material data: one setting" (v2/v1, quy tắc: thiếu thì từ chối, nhãn datasheet, thứ tự S, CPT
  chỉ để tham khảo). RAG: câu trả lời mang trang, nhãn datasheet, discontinued, định nghĩa S.
- Random Forest: ghi rõ huấn luyện trên 25 hệ của data v1, không huấn luyện lại (đúng với hiện trạng).
- Results: thêm "Data used: … measured on data v1 (25 lamina systems) and are to be re-measured on data v2;
  `COMPOSITE_DATA=v1` reproduces them"; dòng 85 yêu cầu ở Highlights cũng ghi "measured on data v1, to be
  re-measured on data v2". Giữ nguyên mọi con số, không vẽ lại hình. Quick start ghi các đầu ra mẫu được ghi với data v1.
- Cấu trúc thư mục: thêm `dataset.py` và `data/materials_v2.csv`. Limitations: 48 hệ, 6 hệ là giá trị datasheet điển
  hình, 18/23 hệ mới thiếu ít nhất một thuộc tính nên bị từ chối nếu yêu cầu không cho thêm. Data sources: NCAMP thêm
  4 hệ (CAM-RP, cả bốn là `ncamp_mpdr`), MIL-HDBK-17-2F 13 hệ, datasheet nhà sản xuất 6 hệ.
- `tests/check_readme.py`: ALL PASS (30 liên kết và ảnh nội bộ, 11 ảnh).

## Quyết định tự chọn (người dùng vắng mặt)

1. **Một mô-đun cấu hình `python/dataset.py`**, còn `ml.py` vẫn đọc CSV v1 để huấn luyện RF. Lý do: đề bài giữ
   nguyên mô hình RF; mô hình trong `python/model/*.joblib` không bị ghi đè.
2. **Hai chỉ mục `rag_index_v1.json` / `rag_index_v2.json` không đưa vào git**, giống `rag_index.json` trước đây (sản
   phẩm dựng, tự dựng lại khi CSV đổi). Lý do: giữ quy ước cũ; chỉ mục v1 cũ được giữ nguyên trên máy để tái lập
   từng bit.
3. **Tên ngắn cho dòng 101–123** (ví dụ `AS4/E7K8`) suy theo quy tắc thớ/nhựa, giữ tow khi trùng
   (`S2-449 43.5k/SP381`, `T700GC-12K/TC1225`). Dùng cho tra tên và cho "đúng tên" của RAG. Lý do: tên đầy đủ của v2
   rất dài ("Toray 2510 / T700G UD 150 gsm (P707AG-15)"), người dùng sẽ không gõ nguyên văn. "M46J/2511" (thiếu B) không
   khớp M46JB/2511, đúng tinh thần "không có đúng tên thì không đưa số".
4. **Quy tắc ưu tiên của v2** khi quy tắc thớ + nhựa cho nhiều dòng: dòng có tên đầy đủ hoặc tên ngắn được viết đúng
   trong câu thắng (ví dụ "T700GC/TC1225" vẫn là dòng 25 của v1, "T700GC-12K/TC1225" là dòng 123). Lý do: giữ kết quả
   tra tên của 25 vật liệu cũ.
5. **nu12 = 0,164 của T40-800/5215 (đã loại là bất thường trong `ml.EXCLUDE`) coi như không có** ở v2, nên bị từ chối
   kèm gợi ý. Lý do: đề bài cấm điền bằng RF; dùng lại giá trị bất thường thì sai với lý do đã loại nó.
6. **Tên không rõ hoặc chỉ nêu nhóm vẫn dùng RF** như cũ (đề bài).
7. **Giá trị người dùng ghi trong yêu cầu** ("E2 = 9 GPa", "nu12 = 0.3") chỉ dùng cho thuộc tính cơ sở dữ liệu thiếu;
   giá trị có sẵn trong cơ sở dữ liệu không bị thay. Môđun và độ bền phải có đơn vị ứng suất; nu12 phải trong (0; 0,5).
   Lý do: đề bài mời người dùng "cho thêm trong yêu cầu"; không cho thay số đo bằng số tùy ý để tránh nhầm.
8. **Dòng thông tin có tiền tố "data: "** và in là `[data]`, sau lời giải thích có dòng "Material data: …". Lý do: tách
   thông tin (nhãn datasheet, định nghĩa S, discontinued, CPT) khỏi cảnh báo thật; bài kiểm thử IM7/8552 "không có cảnh
   báo" đổi thành "không có cảnh báo ngoài các dòng data:" (với v1 hai điều kiện là một).
9. **Guardrail che các cụm định nghĩa S chỉ ở v2** (S_5pct…, "5 % shear strain", "±45 tension", "V-notch",
   "ASTM D####"). Lý do: v1 phải cho kết quả giống hệt main.
10. **Nhãn RAG được bảo đảm bằng một dòng Python** "(Database labels added by Python: …)" khi LLM bỏ sót. Các bước kiểm
    tra số chạy trên văn bản trước khi thêm dòng này. Lý do: đề bài nói câu trả lời "phải" mang nhãn; LLM nhỏ hay bỏ sót.
11. **Lời nhắc giải thích của Analysis** thêm câu về giá trị datasheet điển hình nhưng không đưa tên vật liệu vào. Lý do:
    chữ số trong tên (T700G/2510) sẽ làm guardrail số báo động sai.
12. **Không sửa script vẽ hình.** `docs/figures/src/data_rag_scores.py` và `poster_scripts/data_rag_embedding.py` đọc
    chỉ mục qua `rag.INDEX_PATH`, nên đi theo `dataset.py`: mặc định cho số liệu v2 (dùng cho F3 đợt sau), còn
    `COMPOSITE_DATA=v1` tái lập hình hiện tại. Chỉ docstring của chúng còn ghi tên cũ `rag_index.json`. Lý do: đề bài
    không vẽ lại hình đợt này.
13. **`material_from_dict` của mô-đun tối ưu** (dict thuộc tính do người dùng tự đưa qua API, không phải tra cơ sở dữ
    liệu) vẫn điền độ bền thiếu bằng RF như cũ. Lý do: quy tắc "không điền" áp cho ô trống của cơ sở dữ liệu.
14. **Điểm tên "gsm"** (mục 3 ở trên) để nguyên. Lý do: đề bài không cho đổi cách tính điểm; đã ghi lại cho hình F3.
15. **`score.py` đọc qua `dataset.py`**; với v2, S_MPa là định nghĩa đầu tiên có số (giữ nguyên chuỗi số trong CSV để
    so số chữ số), tên ngắn, mã báo cáo CAM-RP, MIL-HDBK-17-2F và số trang không tính là số thuộc tính. Lý do: bộ chấm
    phải chấm đúng dữ liệu mà Agent dùng; với v1 bộ chấm giữ nguyên hành vi.
16. **Ảnh chụp so sánh `snapshot.py`** chỉ dùng các câu hỏi không đánh dấu `"data": "v2"`, để main và nhánh có cùng tập
    câu hỏi.
17. **Bộ kiểm thử mới `tests/data_switch/test_data_v2.py`** được thêm vào `run_checks.py` (bước `data_v2`); với
    `COMPOSITE_DATA=v1` nó in "skipped" và thoát 0.
18. **Không chạy benchmark Design với gpt-oss-120b.** Lý do: lời nhắc đọc yêu cầu Design không dùng dữ liệu vật liệu;
    phần tra vật liệu của Design đã được kiểm bằng gemma3 (22/22, giống hệt baseline) và bộ kiểm thử tất định; tín dụng
    HF ít mà đợt này đã dùng 108 lượt (28 lượt bị phí ở lượt RAG đầu).
19. **Trình chạy nhóm của gemma3** (`_tmp/run_groups.py`, không commit, như đợt trước) gỡ mô hình sau mỗi nhóm, ghi RAM
    từng nhóm và chuyển ngay tệp kết quả của `benchmark_llm.py` / `benchmark_design.py` vào thư mục của bộ (hai script này
    đặt tên tệp theo phút, hai nhóm xong cùng phút sẽ ghi đè nhau; lượt old28 đầu bị dừng và chạy lại vì lý do này).

## 6. Commit

Nhánh `data-v2-switch`, message tiếng Anh "<phần>: <việc>", email noreply, mỗi commit một thay đổi logic (mã, kiểm
thử, dữ liệu kiểm thử, README và báo cáo tách riêng):

| commit | nội dung |
|---|---|
| 3adf51b | data: add one setting that chooses the material data set |
| 12da342 | materials: look up names and ply properties in data v2 |
| 1653036 | llm: label data-sheet values and accept the S definitions of data v2 |
| 94b0202 | analysis: refuse missing properties and print the material data |
| 503c94c | design: refuse missing properties and print the material data |
| 619a6cb | plate: refuse missing properties of data v2 |
| ddfe1fa | rag: answer from data v2 with pages, labels and short names |
| 50dd850 | tests: expect a refusal for missing database values with data v2 |
| 1221ace | tests: score the RAG no-guess answers on the data set in use |
| db5090e | tests: add data v2 cases to the RAG no-guess set |
| 9385657 | tests: add the data v2 suite to the checks |
| c79208a | tests: add a snapshot of the lookup and RAG results for comparison |
| 2d45863 | readme: describe data v2 and the COMPOSITE_DATA setting |
| e687431 | rag: write the data v2 labels in Vietnamese answers |

Sau đó là ba commit báo cáo (kết quả `run_checks`, kết quả kiểm thử LLM, nhật ký này). Không commit: `PROMPT.md`,
`PR_DESCRIPTION.md`, `_tmp/` (liệt kê trong `.git/info/exclude`), hai tệp chỉ mục RAG (bị `.gitignore`).

## 7. Đợt sửa trước khi merge (2026-12-12, phiên sau)

Đề bài: ba điểm sửa trên `data-v2-switch` (lưu ở `_tmp/fix_round/PROMPT_fix.md`, không commit). `git pull`: đã cập
nhật, không có gì mới (0f412f2).

### 7.1 T40-800/5215: dùng nu12 của nguồn, kèm cảnh báo

- `materials._ply_properties_v2`: cờ bất thường (`ml.EXCLUDE`, nu12 của dòng 21) không còn là "thiếu". Tra cứu dùng
  giá trị nguồn và thêm dòng `data: warning: nu12 = 0.164 of T40-800/5215 is flagged as anomalous in the source
  notes; the source value is used as reported (the flag only keeps it out of the Random Forest training)`. Dòng này
  có tiền tố `data:` nên in ở bước 2 và cả trong dòng "Material data: …" sau lời giải thích (Analysis, Design,
  Plate), tức là nằm trong câu trả lời. Nó không vào lời nhắc của LLM giải thích, nên guardrail số không đổi.
- `check_available` (Design) cũng chỉ coi ô trống là thiếu.
- Giá trị dùng: **0,164**, là giá trị của bảng rộng v2, giống v1, từ NCP-RP-2010-037 tr.36 (nguồn của cả dòng). Giá
  trị MPDR 0,16 (CAM-RP-2010-048 tr.24) trong file dài có `use = comparison:21`: đó là bản đối chiếu, in với hai chữ
  số, và khớp với 0,164 khi làm tròn. Lý do: một quy tắc cho cả 48 dòng ("giá trị của nguồn của dòng, như được báo
  cáo"); dùng bản làm tròn sẽ đổi một số của 25 dòng v1 mà dữ liệu không cho lý do.
- RF vẫn loại nu12 này khi huấn luyện (`ml.py` không đổi, mô hình không huấn luyện lại).
- T650/5250-5 vẫn bị từ chối vì thiếu S. Với `COMPOSITE_DATA=v1` không đổi gì (v1 vẫn điền bằng RF như main).
- Danh sách vật liệu bị từ chối: `deliverables/switch_v2/refused_materials.md`, nay là **19/48** (trước 20).
- Kiểm thử: ca "T40-800/5215 bị từ chối" đổi thành "dùng 0,164, có cảnh báo"; ca "nu12 = 0,7 không được nhận" chuyển
  sang M46JB/2511 (vật liệu thật sự thiếu nu12).

### 7.2 RAG: điểm tên theo từ nguyên vẹn

- `rag.name_boost`: tách câu hỏi và tên thành từ (chữ và số; bỏ "-" trong từ, giữ "." giữa ký tự như "43.5k").
  - 1,00: chuỗi từ của tên đầy đủ, hoặc (v2) của tên ngắn, nằm liền nhau trong câu hỏi;
  - 0,25 cho mỗi từ phân biệt có trong câu hỏi như một từ nguyên vẹn, tối đa 0,50. Từ phân biệt lấy từ phần sợi và
    phần nhựa của tên (tên ngắn cho dòng 101–123, còn lại là tên vật liệu). Không tính: từ trong
    `NAME_STOP_WORDS` (epoxy, gsm, tape, unitape, uni, ncamp, rc, prepreg, grade, gr, data, report), từ ngắn hơn 3 ký
    tự (như cũ), và số đứng riêng, trừ khi số đó là cả tên nhựa (5208, 8552, 938, 1002 của Scotchply 1002).
  - Cosine không đổi; mức điểm 1,00 / ≤ 0,50 không đổi.
- Tên ngắn được tính là tên đầy đủ (1,00). Lý do: quy tắc "đúng tên" của RAG đã nhận tên ngắn; người dùng sẽ gõ
  "AS4/E7K8" chứ không gõ "MIL-HDBK-17-2F 4.2.3 AS4 12k/E7K8 UD tape".
- Áp dụng cho cả v1 và v2 (đề bài yêu cầu báo điểm v1 có đổi không). Vì vậy với v1, điểm tìm kiếm không còn trùng
  từng byte với main (ảnh chụp `snapshot.py` khác ở trường điểm tên); các kết quả khác của v1 không đổi.
- Top-3 của "What is the Young's modulus E1 of T3000/5208?":

  | hạng | v2 | điểm (cosine + tên) | v1 | điểm (cosine + tên) |
  |---|---|---|---|---|
  | 1 | T300/5208 | 0,9538 (0,7038 + 0,25) | T300/5208 | 0,9566 (0,7066 + 0,25) |
  | 2 | T300/BSL914C | 0,6551 (0,6551 + 0) | T40-800/5215 | 0,6569 (0,6569 + 0) |
  | 3 | T40-800/5215 | 0,6509 (0,6509 + 0) | T1100GC/TC380 | 0,6568 (0,6568 + 0) |

  v1 đổi so với 1,207 / 0,906 / 0,657: T300/5208 1,207 → 0,957 (mất 0,25 vì "T300" không còn khớp trong "T3000"),
  T300/BSL914C 0,906 → 0,656 (mất cả 0,25, xuống hạng 4), T40-800/5215 giữ 0,657 và lên hạng 2. v2: dòng Toray 2511
  "gsm" (0,898) không còn được cộng điểm và rời top-3.
- Thêm ca kiểm thử `RAG name bonus: whole words ...` vào `test_data_v2.py` (31 ca).
- README: mô tả điểm tên mới; ghi chú hình F3 vẽ với cách khớp chuỗi con cũ (chưa vẽ lại).

### 7.3 gpt-oss-120b: JSON bị cụt ở bước đọc yêu cầu

- `llm._ask_hf` gửi yêu cầu thẳng tới router OpenAI-compatible của Hugging Face (`/v1/chat/completions`, đúng route mà
  `InferenceClient(provider="auto")` dùng) để đọc header `x-inference-provider`. Mỗi lượt gọi vẫn ghi đúng một dòng
  vào `logs/hf_calls.log`, nay thêm `served_by`, `finish`, `chars`, `completion_tokens`, `max_tokens` (hoặc `error`).
- Chẩn đoán: chạy lại 8 câu đã hỏng (D3, D5, D7, H2, H6, T2, T6, M4) với cấu hình cũ, mỗi câu 1 lượt (8 lượt):
  - nhà cung cấp mà "auto" chọn: **openrouter** (mọi lượt của đợt này);
  - 3/8 hỏng lại (D3, H2, M4), 5/8 lần này đúng, tức là lỗi ngẫu nhiên;
  - khi hỏng: `finish_reason = length`, phản hồi 5 706–13 930 ký tự nhưng chỉ 106–197 ký tự không phải khoảng trắng;
    JSON dừng giữa một giá trị rồi là một chuỗi khoảng trắng 5 415–13 802 ký tự tới hết giới hạn token. D3 chạy tới
    8 096 token dù `max_tokens = 4000` (openrouter không giữ giới hạn này), vẫn chỉ là khoảng trắng;
  - cùng ba câu đó, gửi KHÔNG kèm JSON schema (3 lượt): cả ba trả JSON đúng, `finish = stop`, 294–359 ký tự.
- Nguyên nhân: mô hình rơi vào vòng lặp khoảng trắng khi bị ép theo JSON schema (ngữ pháp JSON cho phép khoảng trắng
  không giới hạn) ở openrouter. Không phải do `max_tokens` quá nhỏ (phần nội dung thật chỉ ~200 ký tự; tăng giới hạn
  chỉ làm chuỗi khoảng trắng dài hơn, như D3 ở 8 096 token). Phần thuộc cấu hình dự án: bước đọc yêu cầu không gọi lại
  khi JSON hỏng (Design thì có), và lượt gọi lại vẫn gửi schema.
- Sửa (`llm.parse_input`, cùng cơ chế cho `plate.parse_plate`): JSON hỏng hoặc cụt thì gọi lại đúng 1 lần như Design,
  và lượt gọi lại KHÔNG gửi schema. Các kiểm tra của Python đã chấp nhận dạng trả lời của nhà cung cấp không ép schema.
  Hai lần đều hỏng thì báo lỗi rõ ràng. Giữ `max_tokens = 4000`. `design.parse_design` không đổi (đề bài lấy nó làm
  mẫu). Lượt gọi lại của nó vẫn gửi schema; nên đổi giống vậy ở một đợt sau, khi có tín dụng để chạy lại benchmark Design.
- Bản sửa đầu (gọi lại nhưng VẪN gửi schema): old28 chỉ được 22/28 (36 lượt, 14 lượt cụt; lượt gọi lại cũng cụt).
  Kết quả lưu ở `fix_round/llm_gptoss/bench_llm_old28_retry_with_schema.txt`. Vì vậy mới chuyển sang gọi lại không
  schema.
- Kết quả sau sửa (mỗi câu 1 lần):

  | bộ | baseline (2026-12-11) | đợt trước (12-12) | sau sửa | lượt gọi | lần đầu bị cụt (gọi lại đúng) |
  |---|---|---|---|---|---|
  | old28 | 27/28 | 21/28 | **28/28** | 40 | 12 (12) |
  | new16 | 16/16 | 15/16 | **16/16** | 20 | 4 (4) |

  Cột "LLM alone" của benchmark giảm (old28 15/28, new 7/16) vì lần trả lời đầu bị cụt được tính là sai; đó là
  đúng định nghĩa của cột.
- Kiểm thử: `test_checks.py` thêm `json_retry` (LLM giả: JSON cụt rồi JSON đúng thì đọc đúng, và lượt hai không gửi
  schema; hai lần hỏng thì báo lỗi).
- Lượt gọi Hugging Face của điểm 3: 936 → 1043 = **107** (≤ 120): 8 chẩn đoán, 36 lượt bản sửa đầu, 3 chẩn đoán không
  schema, 40 old28, 20 new16.

### 7.4 Kiểm thử LLM của RAG no-guess (v2, sau điểm 2)

| bộ | gemma3:4b (12 nhóm, gỡ mô hình sau mỗi nhóm) | gpt-oss-120b (mỗi câu 1 lần) | đợt trước |
|---|---|---|---|
| A (13 tên không có) | 39/39 | 13/13 | 39/39, 13/13 |
| B (21 tên có) | 63/63 | 21/21 | 63/63, 21/21 |

- gemma3: không có lỗi Ollama, không câu trả lời rỗng (99 câu do LLM viết, 3 câu dựng sẵn). Nhóm đầu mất 191 s vì
  nạp lạnh khi RAM trống chỉ 2,55 GB (trình duyệt đang mở); RAM trống thấp nhất 1,22 GB, không nhóm nào bị dừng. Số đo:
  `fix_round/llm_gemma3/memory_per_group.jsonl`.
- gpt-oss-120b: 36 lượt gọi HF (34 câu, 2 lần gọi lại theo kiểm tra của RAG), nhà cung cấp openrouter, không lượt
  nào bị cụt (RAG không dùng JSON schema).
- Không chạy no-guess với v1 bằng LLM. Lý do: tiết kiệm tín dụng HF. Điểm tên của v1 đã được kiểm bằng
  `rag_guarantee` (v1) và ảnh chụp tất định.

### 7.5 `tests/run_checks.py`

- v2 (`fix_round/run_checks/branch_v2/`): 17/17 bước exit 0, như đợt trước. data_v2 31/31, rag_guarantee 34/34,
  pytest 176 passed. Hai demo cho cùng số: Analysis max FI 0,3405, ABD11 7,637e+07, lớp 4, SF 2,937; Design
  [-45/45_2/-45/45/-45_2/45/90/0_2/90]s, 24 lớp, proven optimum, MATLAB PASS, lời giải thích giống từng chữ.
- `COMPOSITE_DATA=v1` (`fix_round/run_checks/branch_v1/`): 16 bước giống từng dòng với lượt v1 đợt trước, trừ:
  - `test_checks`: thêm các dòng của ca mới `json_retry`;
  - `rag_guarantee` (vẫn ALL PASS): tên gần nhất của A1 nay là T300/5208, T40-800/5215, T1100GC/TC380 (trước:
    T300/5208, T300/BSL914C, T40-800/5215); A9 (AS4/8552-1) nay là AS4/MTM45-1, AS4/8552, AS4/3501-6, vì "8552-1" là
    một từ khác "8552", nên AS4/8552 chỉ còn 0,25 điểm như mọi dòng AS4. Đây là hệ quả của quy tắc "chỉ từ nguyên
    vẹn". Câu giả của LLM lấy số của tên gần nhất đầu tiên, nên số trong câu giả cũng đổi;
  - `demo_analysis`: số giống hệt. Lần này gemma3 đọc yêu cầu đúng ngay lần đầu (trước: sai một lần rồi sửa), nên câu
    chữ lời giải thích khác. Lời nhắc đọc yêu cầu không đổi, và ảnh chụp tất định v1 (dưới) trùng main ở mọi phần không
    phải điểm tìm kiếm. Vì vậy khác biệt này là do LLM: phiên này Ollama được khởi động bằng `ollama serve`, không
    phải bằng ứng dụng Ollama như các đợt trước. Bản v2 cũng đổi y như vậy.
- Ảnh chụp tất định v1 (`snapshot.py`) so với main: 33 chỗ khác, tất cả là điểm tên (`name_boost`) và kết quả
  `rag.search`; tra tên, thuộc tính lớp, văn bản từng dòng, `fact_line`, câu trả lời dựng sẵn, kiểm tra số và trích
  dẫn trùng từng byte.

### 7.6 Lượt gọi Hugging Face của đợt sửa

936 → 1079 = **143**: điểm 3 dùng 107 (≤ 120); RAG no-guess gpt-oss dùng 36. Không lượt nào trong `run_checks`.

### 7.7 Commit của đợt sửa

| commit | nội dung |
|---|---|
| e8e4970 | materials: use the source value of a flagged property and warn |
| fa3664d | rag: match material names by whole words only |
| 561ca28 | llm: log the provider and the length of each Hugging Face reply |
| 993c435 | llm: ask again without the schema when the reader reply is not valid JSON |
| ab50c49 | plate: ask again without the schema when the reply is not valid JSON |
| 043a99a | readme: describe the flagged value and the whole-word name match |

Sau đó là ba commit báo cáo: danh sách vật liệu bị từ chối, kết quả kiểm thử của đợt sửa, nhật ký này.
