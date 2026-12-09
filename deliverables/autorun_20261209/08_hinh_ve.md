# Việc 8: Hình cho bài báo

**Kết luận ngắn.**
- Đã có 11 hình: 7 sơ đồ (F1–F7, TikZ) và 4 hình kết quả (R1–R4, matplotlib).
- Mọi hình đều vẽ đúng cỡ in và có PDF vector, PNG 600 dpi, PNG 200 dpi.
- Mọi con số trên hình đều có nguồn trong `docs/figures/SOURCES.md`.
- Không có số lấy từ trí nhớ: mọi số đều đọc từ tệp kết quả của Việc 2–7, hoặc tính lại bằng mã dự án qua các
  script `data_*.py`.

## 8a. Phong cách (theo `docs/figure_refs`, không chép hình nào)

- **Giai đoạn:** khung nét đứt bo góc, nhãn đậm có đánh số, đặt trên viền khung.
- **Khối:**
  - khối vuông có biểu tượng bên trái (fontawesome5);
  - thanh tiêu đề màu đặc, chữ trắng;
  - nền là màu tint 30 %, viền 1,4 pt.
- **Mũi tên:** mũi tên khối đen dày giữa các giai đoạn; mũi tên màu nét đứt cho phản hồi (thử lại của guardrail).
- **Hộp hội thoại:** hộp kiểu chat cho đầu vào và đầu ra, nội dung là câu hỏi hay câu trả lời thật.
- **Màu:**
  - LLM #0047AB, dữ liệu/ML #009E73, cơ học #D55E00, kiểm tra Python #6A1B9A, lỗi/thử lại #C2185B;
  - lớp 0° #0047AB, +45° #D55E00, −45° #009E73, 90° #6A1B9A.
- **Chữ:**
  - Latin Modern (lmodern) cho cả TikZ và matplotlib (usetex);
  - không có tiêu đề lớn trong hình;
  - chú giải đặt phía trên vùng vẽ.
- **Hình số liệu thật nhỏ nằm trong sơ đồ:**
  - F1: dạng oằn của tấm tối ưu;
  - F3: điểm truy hồi;
  - F4: nguồn lời giải thích ở Việc 7;
  - F5: chuỗi xếp lớp tối ưu và hai tấm QI;
  - F6: lỗi LOOCV;
  - F7: lưới và độ võng.

## 8b. Danh sách hình

| hình | nội dung | cỡ in (cm) | chữ nhỏ nhất | nguồn số |
|---|---|---|---|---|
| F1 | tổng quan 5 bước (yêu cầu → hiểu → tính → giải thích → trả lời), hai cột | 16,91 × 13,54 | 9,0 pt | bài thiết kế demo, `data_buckling.py` |
| F2 | router: luật Python trước, LLM chỉ xác nhận lời lẽ yếu | 8,03 × 10,79 | 8,0 pt | `router.classify` |
| F3 | RAG: tìm tên gần nhất, nhưng chỉ đưa số khi tên khớp đúng | 7,98 × 11,13 | 8,0 pt | `data_rag_scores.py`, Việc 2 |
| F4 | guardrail: câu so sánh sai THẬT của gemma3, thử lại 1 lần, rồi câu Python | 8,07 × 12,03 | 8,0 pt | log demo, Việc 3, Việc 7 |
| F5 | tối ưu: tìm chính xác, sau đó GA, rồi kiểm tra MATLAB | 8,02 × 13,62 | 8,0 pt | `data_buckling.py` |
| F6 | Random Forest cho tên nhóm vật liệu, kèm lỗi LOOCV thật (3 tính chất kém hơn trung bình) | 7,98 × 10,65 | 8,0 pt | `data_rf.py`, `loocv_results.json` |
| F7 | tấm dày: FSDT, CS-DSG3 (MATLAB), các kiểm tra Python | 7,98 × 11,28 | 8,0 pt | `data_fsdt.py` |
| R1 | benchmark kinh điển: sai lệch tương đối so với số công bố | 8,5 × 5,4 | 8,0 pt | Việc 5, `benchmarks.json` |
| R2 | tỉ lệ đúng theo nhánh, khoảng Wilson, 2 mô hình | 8,5 × 5,4 | 8,0 pt | Việc 7, `run_*_graded.json` |
| R3 | RAG trước và sau khi sửa | 8,5 × 4,6 | 8,0 pt | Việc 2, `before/after.jsonl` |
| R4 | tấm cứng nhất so với QI cùng số lớp | 8,5 × 5,6 | 8,0 pt | `stiffness_step2/results.csv` |

Ghi chú:
- "Chữ nhỏ nhất" do `build_tikz.py` đo trên PDF; 7,97 pt là 8 pt của Latin Modern sau khi làm tròn.
- Không tính chỉ số trên và dưới của công thức (cỡ script của LaTeX). Ví dụ "x" trong N_x là khoảng 6 pt.

## 8c. Kiểm tra đã làm

- **Đã xem từng hình ở 200 dpi (khoảng 2,4 lần cỡ in) và ở 96 dpi (đúng cỡ in trên màn hình).** Những lỗi tìm ra
  và đã sửa:
  - chữ tràn khỏi khối (sai độ rộng cột của tabular);
  - nhãn giai đoạn đè lên viền nét đứt;
  - F1 rộng 20,5 cm, quá khổ hai cột: đổi sang bố cục chữ U, còn 16,9 cm;
  - ô Answer của F1 đè lên ô Explain;
  - chú giải R1, R2, R4 quá rộng và nhãn trục chồng nhau;
  - nhãn trong inset của F3, F5, F6 bị cắt mép (thấy ở cỡ in);
  - dấu của sai lệch FEM so với Navier ghi nhầm là âm. Sửa thành +0,06 % theo `check.diff_pct` = +0,0594.
- **Kích thước tệp:** PNG 200 dpi từ 31 đến 233 kB (< 1 MB).
- **Tính lại dữ liệu bằng mã hiện tại:**
  - `data_buckling.py`: 24 lớp, λ 1,69798, khớp poster cũ;
  - `data_rag_scores.py`: điểm 1,207 / 0,906 / 0,657, khớp log demo 01/11;
  - `data_rf.py`: không ghi `.joblib` (git status sạch trước và sau khi chạy);
  - `data_fsdt.py`: MATLAB đã đóng sau khi chạy.

## 8d. Lưu trữ

- **Mã nguồn** (commit), trong `docs/figures/src/`:
  - `figstyle.tex`, `figstyle.py`;
  - `f1_overview.tex` … `f7_fsdt_fem.tex` và `f*_inset.py`;
  - `r1_*.py` … `r4_*.py`;
  - `data_*.py` và `data/`;
  - `build_tikz.py`, `build_all.py`.
- **PNG 200 dpi** (commit): `docs/figures/*.png`.
- **PDF vector + PNG 600 dpi** (KHÔNG commit, đã thêm vào `.git/info/exclude`): `deliverables/autorun_20261209/figures/`.
- **Tệp trung gian** (không commit): `docs/figures/src/build/`.
- **venv_fig:** KHÔNG cài thêm gói. matplotlib 3.11.2, PyMuPDF 2.0 và scikit-learn 1.9.1 đã có từ trước.

## 8e. Điều cần lưu ý khi đưa vào bài

- **R2** dùng số của bộ đo đã khoá. Hình thoi rỗng là số sau khi kiểm lại C5 (báo nhầm của bộ chấm). Chú thích hình
  phải nói rõ điều này.
- **R4:** phát biểu bài toán "tấm cứng nhất" vẫn đang chờ thầy duyệt (Việc 4).
- **F6:** LOOCV cho thấy Random Forest chỉ tốt hơn giá trị trung bình ở 6/9 tính chất. Nên ghi đúng như vậy trong bài,
  không gọi là "dự đoán chính xác".
- **R1:** điểm 0,032 % là λ_cs của LH-B Bảng 3.1 dòng 1. Số in là 10394.81, mô hình tính ra 10398.14; Việc 5 đã ghi
  chênh lệch này.
