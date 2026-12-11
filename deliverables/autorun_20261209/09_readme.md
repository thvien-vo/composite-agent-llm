# Việc 9: README tiếng Anh

**Kết luận ngắn.**
- `README.md` đã được viết lại bằng tiếng Anh theo khung của PROMPT, dài 381 dòng (bản cũ 338 dòng).
- Có 11 hình: F1 ngay dưới tên, F2–F7 ở phần How it works, R1–R4 ở phần Results.
- Mọi số trong README đều chép từ báo cáo của đợt này hoặc từ tệp kết quả trong repo, kèm đường dẫn.
- Script `tests/check_readme.py` báo **ALL PASS**: 24 liên kết và hình đều tồn tại, mọi hình là PNG < 1 MB, không có
  thông tin cá nhân, token, đường dẫn người dùng Windows, từ của danh sách từ cấm cục bộ hay từ nói quá.
- Đã xem bản HTML hiển thị kiểu GitHub (CommonMark + bảng) bằng Chrome không giao diện, từng đoạn một.

## 9a. Cấu trúc README

| mục | nội dung | nguồn số |
|---|---|---|
| Tên + một câu | LLM chỉ đọc và giải thích; mọi số do mã tất định tính và Python kiểm tra trước khi hiện | – |
| F1 + chú thích | tổng quan 5 bước | `docs/figures/SOURCES.md` |
| Highlights (4 ý) | 4 nhánh; LLM không đưa số nào chưa kiểm tra (15/15 chỗ có số); benchmark kinh điển; 85 câu đo end-to-end | 03, 05, 07 |
| How it works | router (F2), đọc đề + guardrail (F4), tối ưu (F5), RAG (F3), Random Forest (F6), FSDT (F7); mỗi phần một đoạn ngắn | mã nguồn |
| Results | R1 + bảng benchmark; R2 + bảng theo nhánh có khoảng Wilson; R3 + bảng trước/sau; R4 + bảng 7 load case; bảng các kiểm tra khác | 05, 07, 02, `stiffness_step2/summary.md`, 06, `BAO_CAO_LOP1.md`, `loocv_results.json` |
| Installation | Windows 11, Python 3.12, MATLAB R2025a + Engine, Ollama (gemma3:4b, nomic-embed-text); chỉ ghi TÊN biến `HF_TOKEN` | README cũ |
| Quick start | 3 ví dụ Analysis, Question, Design; đầu ra thật, rút gọn | `readme_examples/*.txt` (chạy lúc 17:00–17:03 với gpt-oss-120b) |
| Repository structure | cây thư mục rút gọn | – |
| Limitations | guardrail cho mô hình nhỏ (gemma bị từ chối lần đầu 15/69 câu); bộ câu nhỏ; phạm vi FSDT; giới hạn tối ưu; phát biểu max_stiffness chờ thầy duyệt; RF chỉ có R² ≥ 0,3 ở E1, G12, Xt; mã CS-DSG3 không có giấy phép | 03, 06, 07, 04 |
| Citation | "Coming soon." | – |
| Data sources | NCAMP, Tsai & Hahn 1980, Soden–Hinton–Kaddour 1998, luận án Le Riche 1994 | `composite_lamina_dataset_v4.csv`, 05 |
| License | lúc viết báo cáo này chưa có mục này; đã thêm ngày 11/12/2026 (xem 9c) | `LICENSE`, `LICENSE-data` |

Các số trong README được đối chiếu lại với tệp nguồn khi viết:
- 15/69 = 5 sau thử lại + 10 câu Python: `run_ollama_1_graded.json`;
- 74/85 và 76/85 sau khi kiểm lại C5: `run_*_audit_c5.json`;
- R² của Random Forest: `python/model/loocv_results.json`;
- điểm RAG: `logs/demo_20261101_103216.log`.

## 9b. Kiểm tra

- **`tests/check_readme.py`** (chạy được bằng venv của dự án):
  - Kiểm tra liên kết markdown, thẻ `<img>`, và mọi đường dẫn `python/…`, `tests/…`, `docs/…`, `deliverables/…`
    viết trong code span.
  - Ảnh phải là PNG < 1 MB.
  - Tìm các mẫu cấm: email, token `hf_…`, đường dẫn `C:\Users\…`, từ nói quá ("state of the art",
    "eliminate hallucinations", "high success rate", "guarantee", "perfect", …), dòng Author/Supervisor/Partner, URL
    GitHub chứa tên tài khoản.
  - README is checked against a local list of forbidden words (not stored in the repo).
  - Tìm tên người dùng cấu hình trong git. Tên được đọc lúc chạy, không ghi trong script.
- **Kiểm tra ngược** trên README cũ (bản ở HEAD): script bắt được 5 lỗi — 3 dòng tên người, URL GitHub có tên tài
  khoản, và tên trong git. README mới: ALL PASS.
- **`tests/preview_readme.py`** (venv_fig): chuyển README sang HTML bằng markdown-it-py (CommonMark + bảng, giống
  cách GitHub hiển thị), chụp toàn trang bằng Chrome không giao diện, rồi cắt thành từng đoạn để xem.
  - Đã xem cả 8 đoạn.
  - Lần đầu dùng gói `markdown`. Gói này không hiểu danh sách lồng thụt 2 dấu cách và danh sách liền sau đoạn văn,
    trong khi GitHub hiểu. Vì vậy tôi đổi sang markdown-it-py, rồi gỡ gói `markdown`.
  - Các sơ đồ một cột hiện quá to so với chữ: đổi sang `<img width="440">` (sơ đồ) và `width="560"` (hình kết quả).
- **Gói thêm vào venv_fig:** `markdown-it-py` 4.3.0 và `mdurl` 0.1.2 (phụ thuộc). `markdown` 3.11.4 đã cài rồi gỡ.
  venv của demo không đổi.

## 9c. Cần anh quyết định

1. **LICENSE:** đã giải quyết ngày 11/12/2026: `LICENSE` (MIT cho mã) và `LICENSE-data` (CC BY 4.0 cho dữ liệu và hình).
   - Lúc viết báo cáo này repo chưa có tệp LICENSE, nên README chưa có mục License.
   - Riêng các tệp trong `matlab/fsdt/csdsg3_source/` là mã CS-DSG3 của TS. Nguyễn Sỹ Ngọc: đã được tác giả cho
     phép, đã ghi công (`NOTICE.md`, dòng đầu mỗi tệp, README). Phần mã này không thuộc giấy phép chung của repo.
2. **Tên tác giả và hai người hướng dẫn:** README cũ có 3 dòng này; README mới bỏ đi theo quy tắc 9b của PROMPT.
   - README cũ ghi GS. Masaaki Nishikawa là "Partner"; đúng ra thầy là người hướng dẫn (supervisor).
   - Đã thêm lại mục "Supervisors" theo yêu cầu: TS. Nguyễn Sỹ Ngọc (HCMUT, ĐHQG-HCM) và GS. Masaaki Nishikawa (Đại học
     Kyoto).
3. **Lệnh `git clone`:** README cũ ghi URL có tên tài khoản GitHub. README mới ghi `git clone <repository URL>`.
   Remote hiện tại cũng đã đổi tên repo, nên URL cũ không còn đúng.
4. **Các phần chi tiết của README cũ đã bị bỏ:**
   - bảng "What the request may contain", tức cách viết yêu cầu thiết kế;
   - mô tả dài của `objective="max_stiffness"`;
   - danh sách lệnh kiểm thử từng bước;
   - "Main verification results" cũ.

   Các phần này vẫn còn trong lịch sử git (`git show b70c2e9:README.md`). Đề xuất: chuyển bảng cách viết yêu cầu
   thiết kế sang `docs/USAGE.md` sau khi anh xem lại. Tôi chưa làm vì một số số liệu trong đó là của các đợt cũ và
   chưa được kiểm lại trong đợt này.
5. **Liên kết tới báo cáo tiếng Việt:** README trỏ tới các báo cáo `deliverables/autorun_20261209/0x_*.md`, đều viết
   bằng tiếng Việt. Nếu repo dành cho người đọc quốc tế, nên có bản tóm tắt tiếng Anh của 02, 05 và 07.
6. **Ảnh R4 và mục Results:** phát biểu bài toán "tấm cứng nhất" vẫn chờ thầy duyệt. README đã ghi rõ điều này
   trong Limitations.

## 9d. Sửa ở báo cáo khác (phát hiện khi đối chiếu số cho README)

- `05_benchmark_kinh_dien.md`, phần kết luận ngắn, có câu "mọi giá trị trừ một đều trong 0,00015 %, **tức bằng
  nhau sau khi làm tròn tới 0,01 của bảng**". Vế sau SAI.
- Kiểm lại trên `benchmarks.json`: 14/26 giá trị KHÔNG bằng số in sau khi làm tròn tới 0,01. Đó là λ_cs lệch
  0,032 % và 13 giá trị khác; ở 13 giá trị này, giá trị của dự án cao hơn số in từ 0,0065 đến 0,0204, tức tối đa
  2 đơn vị của chữ số cuối.
- Chênh lệch vẫn ≤ 0,00015 %, trong dung sai benchmark 1 %. Tuy vậy nó không thỏa quy ước "giá trị tra bảng khớp
  tuyệt đối sau làm tròn" của đợt chạy, nếu quy ước đó được áp cho số in trong luận án.
- Đã sửa câu trong báo cáo 05 và ghi giờ sửa. README chỉ ghi "26/26 within 0.032 %; 25/26 within 0.00015 %",
  không nói là bằng nhau.
