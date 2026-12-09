# Việc 5: Tái tạo benchmark tối ưu kinh điển [A7]

**Kết luận ngắn.** Bài benchmark kinh điển của Le Riche & Haftka (tải oằn tấm chữ nhật tựa đơn, nén hai trục, độ dày
cố định) được tái tạo bằng bộ tối ưu của dự án, với ĐÚNG mô hình của nguồn: công thức kín, bỏ qua D16 và D26,
m, n ≤ 5. Dữ liệu tham chiếu lấy từ luận án Le Riche (1994), đã đọc lại hôm nay từ PDF (ảnh trang).
- Bài báo AIAA 1993 không đọc được. Chương 3 của luận án có cùng tên bài, nhưng luận án không nói rõ là tái bản bài đó.
- 26 giá trị in trong bảng / hình đều tái tạo được trong 0,032 %. Mọi giá trị trừ một đều trong 0,00015 %.
- **Sửa lúc 17:05 (Việc 9):** câu cũ ghi thêm "tức bằng nhau sau khi làm tròn tới 0,01 của bảng". Câu đó SAI.
  - Kiểm lại trên `benchmarks.json`: 14/26 giá trị KHÔNG bằng số in sau khi làm tròn tới 0,01.
  - 14 = λ_cs lệch 0,032 % nói dưới đây + 13 giá trị khác. Ở 13 giá trị này, giá trị dự án cao hơn số in từ 0,0065
    đến 0,0204, tức tối đa 2 đơn vị của chữ số cuối (ví dụ 9998,1988 so với 9998,19; 14168,1318 so với 14168,12).
  - Có thể nguồn cắt bớt chữ số thay vì làm tròn, hoặc khác một chi tiết nhỏ của mô hình. Không đủ thông tin để kết
    luận.
  - Mọi chênh lệch vẫn ≤ 0,00015 %, trong dung sai benchmark 1 %. Riêng λ_cs của LH-B Bảng 3.1 dòng 1 lệch 0,032 %.
- Tối ưu chính xác (vét cạn toàn bộ không gian):
  - 3/4 bài bằng giá trị công bố.
  - Bài thứ tư (Ny/Nx = 0,25): dự án tìm được thiết kế TỐT HƠN thiết kế GA công bố, +0,031 %, chuỗi khác.
- Bài khối lượng nhỏ nhất (Chương 4 của luận án, cùng tên bài Composites Engineering 1995): cả 3 load case ra 48 lớp như
  nguồn. 2/3 trùng chuỗi; ca còn lại có cùng λ_cr (một tối ưu khác, nguồn ghi ca này có > 13 tối ưu thực tế).
- Một con số lệch > 1 %: λ_cr của thiết kế 52 lớp tốt nhất ở LC1 (dự án 1,2619, luận án 1,201). Nguồn chỉ gọi đó là
  thiết kế "obtained", tức thiết kế tìm được, không khẳng định là tối ưu theo λ ở 52 lớp. Xem mục 5c.
- Kiểm tra tự động: **63/63 đạt** (`tests/benchmarks/run_benchmarks.py`).

Quy ước sai số (chung cho đợt này):
- Giá trị tra bảng khớp tuyệt đối sau làm tròn.
- Kết quả số lệch tương đối ≤ 0,5 %.
- So với tài liệu benchmark ≤ 1 %. Lớn hơn thì ghi riêng, có lý do.

Đơn vị như nguồn: Nx = 1 lb/in nên λ có đơn vị lb/in. Bài khối lượng nhỏ nhất dùng tải thật, nên λ không thứ nguyên.

## 5a. Nguồn và dữ liệu bài toán

| ký hiệu | tài liệu | trạng thái |
|---|---|---|
| [T] | R. Le Riche, *Optimization of composite structures by genetic algorithms*, PhD dissertation, Virginia Polytechnic Institute and State University, 15/10/1994. https://vtechworks.lib.vt.edu/handle/10919/38270 (PDF LD5655.V856_1994.L467.pdf, 215 trang, truy cập mở) | **ĐÃ ĐỌC hôm nay** (tải PDF vào thư mục tạm, không commit; đọc lớp chữ OCR và **ảnh trang** cho mọi chuỗi xếp lớp vì OCR làm mất chỉ số dưới) |
| [A] | R. Le Riche, R.T. Haftka, "Optimization of laminate stacking sequence for buckling load maximization by genetic algorithm", *AIAA Journal* 31(5):951–956, 1993, doi:10.2514/3.11710 (số trang theo Scilit và chỉ mục ACNP; danh mục tài liệu của [T], tr. 157, in "951-970") | **CHƯA CÓ NGUỒN** (không đọc được bài). [T] trích bài này là [LeRiche93]; Chương 3 của [T] trùng tên bài, nhưng [T] không nói rõ là tái bản. Mọi số trong báo cáo này lấy từ [T]. |
| [P] | R. Le Riche, R.T. Haftka, "Improved genetic algorithm for minimum thickness composite laminate design", *Composites Engineering* 5(2):143–161, 1995 | PDF ở emse.fr **không truy cập được hôm nay** (từ chối kết nối; báo cáo Lớp 1 trước đây ghi là đã đọc). Chương 4 của [T] trùng tên, [T] trích là [LeRiche94a] "submitted for publication in Composites Engineering". Số liệu lấy từ [T] Chương 4. |
| [N] | S. Nagendra, R.T. Haftka, Z. Gürdal, "Stacking sequence optimization of simply supported laminates with stability and strain constraints", *AIAA Journal* 30(8):2132–2137, 1992 (theo danh mục của [T]) | **CHƯA CÓ NGUỒN** (không đọc bài). Chỉ dùng 2 giá trị λ_cr của thiết kế branch-and-bound mà [T] Hình 3.12 trích lại. |
| [HW] | R.T. Haftka, J.L. Walsh, *Stacking-sequence optimization for buckling of laminated plates by integer programming*, NASA TM-104033, 01/1991 (bản báo cáo của AIAA J. 30(3):814–819, 1992), ntrs.nasa.gov 19910012267 | Đã đọc. Cùng tấm và vật liệu, nhưng kết quả chỉ có ở dạng đồ thị, không có bảng λ, nên **không dùng để đối chiếu số**. |
| [HG] | R.T. Haftka, Z. Gürdal, *Elements of Structural Optimization* (sách) | **CHƯA CÓ NGUỒN** (không truy cập được). Không tái tạo. |

Dữ liệu bài toán ([T] mục 3.1, tr. 31–35; Chương 4 tr. 73):

| mục | giá trị | trang trong [T] |
|---|---|---|
| Tấm | tựa đơn 4 cạnh, a = 20 in, b = 5 in (bài chỉ xét oằn ở Bảng 3.2: b = 10 in) | 51, 52, 55, 73 |
| Vật liệu | graphite-epoxy E1 = 18,5·10⁶ psi, E2 = 1,89·10⁶ psi, G12 = 0,93·10⁶ psi, ν12 = 0,3; lớp t = 0,005 in | 35, 73 |
| Số lớp, góc | 48 lớp (64 lớp ở Bảng 3.2); đối xứng, cân bằng; cụm 2 lớp 0₂, ±45, 90₂ (N/4 gen) | 31, 34 |
| Ràng buộc | ≤ 4 lớp liền nhau cùng hướng (trong bài là hàm phạt; dự án dùng ràng buộc cứng, các thiết kế công bố đều thỏa); biến dạng chính lớn nhất: ε1ᵘ = 0,008, ε2ᵘ = 0,029, γ12ᵘ = 0,015, hệ số an toàn f = 1,5 áp cho biến dạng | 32–34 |
| Tải | λNx, λNy nén; Ny/Nx = 0,5 (Bảng 3.1), 1,0 (Bảng 3.2), 0,25 và 0,125 (Hình 3.12, Bảng 3.3); khối lượng nhỏ nhất: LC1 13 000 / 1 625, LC2 12 500 / 3 125, LC3 9 800 / 4 900 lb/in | 51–55, 73 |
| Mô hình oằn | công thức kín (3.1), tấm trực hướng đặc biệt (bỏ D16, D26), mọi (m, n) với m, n ≤ 5 | 32 |
| Mục tiêu | cực đại λ_cr = min(λ_cb, λ_cs) với độ dày cố định; Chương 4: số lớp ít nhất với λ_cr ≥ 1 | 34, 73 |
| Kết quả công bố | Bảng 3.1 (tr. 51), 3.2 (tr. 51), 3.3 (tr. 52), Hình 3.12 (tr. 55), Bảng 4.2 (tr. 74), câu về 44/48/52 lớp (tr. 64) | |

Mã: `python/optimization/leriche_haftka.py`. Phần dữ liệu cũ giữ nguyên. Thêm hôm nay:
- `FIG_3_12`: 2 thiết kế GA và 2 giá trị B&B của Hình 3.12.
- `TABLE_4_2`: thiết kế tối ưu của LC1–LC3.
- Số trang chính xác, và sửa câu "same content as AIAA 1993" thành "same title".

Từng chuỗi trong mã đã được so với ảnh trang: Bảng 3.1 (3/3), Bảng 3.2 (5/5), Bảng 3.3 (4/4), Hình 3.12 (2 thiết kế GA)
và Bảng 4.2 (3 load case), tất cả trùng.

Ký hiệu in của 2 thiết kế B&B ở Hình 3.12 chỉ cho 14 lớp mỗi nửa (28 lớp), không phải 48. Vì vậy không giải mã được
thành thiết kế 48 lớp, chỉ dùng giá trị λ_cr in kèm.

## 5b. Cách tái tạo

- **Chế độ công thức kín** `buckling_model="closed_form"`, `buckling_modes=(5, 5)`. Chế độ này đã có từ Lớp 1, viết
  riêng (`buckling.closed_form`), không đụng tới mô hình Ritz. Kiểm tra chéo trong lần chạy này: chuỗi Ritz cỡ 16 của
  dự án khi đặt D16 = D26 = 0 cho đúng giá trị công thức kín. Sai khác ≤ 6,5·10⁻¹⁶ ở cả 14 thiết kế, vậy mode tới hạn của
  mọi thiết kế công bố nằm trong m, n ≤ 5.
- **Tối ưu**:
  - vét cạn của dự án (`optimization.exhaustive`): duyệt TOÀN BỘ không gian, gồm 3¹² = 531 441 chuỗi (48 lớp,
    243 569 chuỗi hợp lệ) và 3¹⁶ = 43 046 721 chuỗi (64 lớp);
  - GA của dự án, có và không có tìm kiếm cục bộ, 20 seed, 6000 phân tích mỗi lượt, bằng mức trần của [T] Chương 4.
- Biến dạng: CLT, f = 1,5 nhân vào biến dạng như (3.4) của nguồn.

## 5c. So sánh với kết quả công bố

### A + D. Thiết kế công bố, tính lại bằng mô hình của bài gốc (công thức kín, m, n ≤ 5) và bằng Ritz đầy đủ của dự án

| bài | nguồn | chuỗi (ký hiệu dự án) | λ_b dự án / in | λ_cs dự án / in | λ_cr dự án / in | chênh | D16/D11, D26/D22 | λ_b Ritz 16 (có D16, D26) | Ritz − công thức kín |
|---|---|---|---|---|---|---|---|---|---|
| LH-A | [T] Table 3.2 row 1 | `[90_10/(±45)_2/90_2/(±45)_3/90_2/(±45)_4]s` | 3973.01 / 3973.01 | 14205.19 / 14205.18 | 3973.01 / – | +0.00009 %, +0.00005 % | 0.0239, 0.0047 | 3972.43 | -0.015 % |
| LH-A | [T] Table 3.2 row 2 | `[±45/90_10/±45/90_8/±45/90_8]s` | 3973.01 / 3973.01 | 8935.74 / 8935.74 | 3973.01 / – | +0.00009 %, -0.00000 % | 0.0148, 0.0029 | 3972.79 | -0.006 % |
| LH-A | [T] Table 3.2 row 3 | `[90_4/(±45)_2/90_16/±45/90_6]s` | 3973.01 / 3973.01 | 8935.74 / 8935.74 | 3973.01 / – | +0.00009 %, -0.00000 % | 0.0148, 0.0029 | 3972.79 | -0.006 % |
| LH-A | [T] Table 3.2 row 4 | `[90_2/±45/90_6/±45/90_8/±45/90_10]s` | 3973.01 / 3973.01 | 8935.74 / 8935.74 | 3973.01 / – | +0.00009 %, -0.00000 % | 0.0153, 0.0030 | 3972.77 | -0.006 % |
| LH-A | [T] Table 3.2 row 5 | `[90_8/±45/90_2/±45/90_2/±45/90_2/(±45)_6]s` | 3973.01 / 3973.01 | 14205.19 / 14205.18 | 3973.01 / – | +0.00009 %, +0.00005 % | 0.0234, 0.0046 | 3972.46 | -0.014 % |
| LH-B | [T] Table 3.1 row 1 | `[90_2/(±45)_2/90_2/±45/90_2/(±45)_6]s` | 9998.20 / 9998.19 | 10398.14 / 10394.81 | 9998.20 / – | +0.00009 %, +0.03200 % | 0.0372, 0.0142 | 9993.48 | -0.047 % |
| LH-B | [T] Table 3.1 row 2 | `[90_2/(±45)_2/90_2/(±45)_2/90_2/±45/90_2/(±45)_3]s` | 9997.61 / 9997.6 | 10187.94 / 10187.93 | 9997.61 / – | +0.00015 %, +0.00006 % | 0.0352, 0.0134 | 9993.40 | -0.042 % |
| LH-B | [T] Table 3.1 row 3 | `[±45/90_4/±45/90_2/(±45)_5/90_2/±45]s` | 9976.59 / 9976.58 | 10187.94 / 10187.93 | 9976.59 / – | +0.00011 %, +0.00006 % | 0.0359, 0.0131 | 9972.42 | -0.042 % |
| LH-C | [T] Fig. 3.12 row 1 | `[90_2/(±45)_5/0_2/±45/0_4/±45/0_2]s` | 12674.85 / – | 12678.78 / – | 12674.85 / 12674.84 | +0.00011 % | 0.0276, 0.0200 | 12666.94 | -0.062 % |
| LH-D | [T] Table 3.3 row 1 | `[90_2/(±45)_4/0_4/±45/0_4/±45/0_2]s` | 14168.13 / 14168.12 | 13518.66 / 13518.66 | 13518.66 / – | +0.00008 %, +0.00000 % | 0.0209, 0.0180 | 14159.76 | -0.059 % |
| LH-D | [T] Table 3.3 row 2 | `[(±45)_3/0_2/(±45)_2/0_2/90_2/0_4/±45/0_2]s` | 14134.78 / 14134.76 | 13518.66 / 13518.66 | 13518.66 / – | +0.00014 %, +0.00000 % | 0.0194, 0.0292 | 14123.95 | -0.077 % |
| LH-D | [T] Table 3.3 row 3 | `[90_2/(±45)_3/0_2/±45/0_2/±45/0_4/±45/0_2]s` | 14013.72 / 14013.71 | 13518.66 / 13518.66 | 13518.66 / – | +0.00010 %, +0.00000 % | 0.0196, 0.0178 | 14005.62 | -0.058 % |
| LH-D | [T] Table 3.3 row 4 | `[(±45)_2/0_2/(±45)_2/90_2/0_4/±45/0_2/±45/0_2]s` | 13662.62 / 13662.61 | 13518.66 / 13518.66 | 13518.66 / – | +0.00009 %, +0.00000 % | 0.0170, 0.0255 | 13653.61 | -0.066 % |
| LH-D | [T] Fig. 3.12 GA [T] | `[90_2/(±45)_2/0_2/±45/0_2/±45/0_2/±45/0_2/±45/0_2]s` | 13514.15 / – | 13518.66 / – | 13514.15 / 13514.13 | +0.00014 % | 0.0165, 0.0171 | 13508.06 | -0.045 % |

### B. Tối ưu chính xác (vét cạn toàn bộ không gian) so với giá trị công bố tốt nhất

| bài | không gian / hợp lệ | λ* dự án (lb/in) | số tối ưu | chuỗi tối ưu (một trong số đó) | công bố tốt nhất | chênh | λ_b Ritz 16 của chuỗi tối ưu | λ_cr Ritz 16 | thời gian (s) |
|---|---|---|---|---|---|---|---|---|---|
| LH-A | 43,046,721 / 43,046,721 | 3973.0137 | 7 | `[±45/90_8/±45/90_18/±45]s` | 3973.01 ([T] Table 3.2 (5 optima listed)) | +0.00009 % | 3972.83 | 3972.83 | 177.6 |
| LH-B | 531,441 / 243,569 | 9998.1988 | 1 | `[90_2/(±45)_2/90_2/±45/90_2/(±45)_6]s` | 9998.19 ([T] Table 3.1 (global optimum and next best)) | +0.00009 % | 9993.48 | 9993.48 | 1.1 |
| LH-C | 531,441 / 243,569 | 12678.7773 | 2 | `[(±45)_2/90_2/(±45)_3/0_2/±45/0_4/±45/0_2]s` | 12674.84 ([T] Fig. 3.12 (GA design; no table for this ratio)) | +0.03106 % | 12737.22 | 12678.78 | 1.1 |
| LH-D | 531,441 / 243,569 | 13518.6606 | 169 | `[±45/0_2/(±45)_4/0_2/±45/0_4/90_2/0_2]s` | 13518.66 ([T] Table 3.3 (multiple optima, strain critical)) | +0.00000 % | 13568.15 | 13518.66 | 1.1 |

### C. Bài khối lượng nhỏ nhất (luận án Chương 4 = Le Riche & Haftka 1995)

| load case | Nx, Ny (lb/in) | số lớp ít nhất (dự án / bài) | λ_cr tối ưu 48 lớp (dự án) | thiết kế Bảng 4.2 | λ_cr của thiết kế Bảng 4.2 (mô hình dự án) | trùng chuỗi | tốt nhất 44 / 48 / 52 lớp (dự án) | thời gian (s) |
|---|---|---|---|---|---|---|---|---|
| LC1 | 13000, 1625 | 48 / 48 | 1.039897 (`[±45/0_2/(±45)_4/0_2/±45/0_4/90_2/0_2]s`) | `[±45_5/0_4/±45/0_4/90_2/0_2]s` | 1.039897 | không (cùng λ_cr: tối ưu khác) | 0.8790 / 1.0399 / 1.2619 | 7.3 |
| LC2 | 12500, 3125 | 48 / 48 | 1.014302 (`[(±45)_2/90_2/(±45)_3/0_2/±45/0_4/±45/0_2]s`) | `[±45_2/90_2/±45_3/0_2/±45/0_4/±45/0_2]s` | 1.014302 | có | 0.8069 / 1.0143 / 1.1929 | 7.8 |
| LC3 | 9800, 4900 | 48 / 48 | 1.020224 (`[90_2/(±45)_2/90_2/±45/90_2/(±45)_6]s`) | `[90_2/±45_2/(90_2/±45)_2/±45_5]s` | 1.020224 | có | 0.7859 / 1.0202 / 1.2618 | 7.3 |

### E. Xếp hạng lại bằng Ritz đầy đủ (có D16, D26) các thiết kế trong dải 1 % của tối ưu công thức kín (48 lớp)

| bài | thiết kế hợp lệ | trong dải 1 % | tốt nhất theo Ritz | λ_cr Ritz 8 / 16 | tối ưu công thức kín | λ_cr Ritz 8 của tối ưu công thức kín | cùng thiết kế | Ritz − công thức kín trong dải (min … max) |
|---|---|---|---|---|---|---|---|---|
| LH-B | 243,569 | 128 | `[90_2/(±45)_2/90_2/±45/90_2/(±45)_6]s` | 9993.6409 / 9993.4787 | `[90_2/(±45)_2/90_2/±45/90_2/(±45)_6]s` | 9993.6409 | có | -0.050 % … -0.022 % |
| LH-C | 243,569 | 11 | `[(±45)_2/90_2/(±45)_3/0_2/±45/0_4/±45/0_2]s` | 12678.7773 / 12678.7773 | `[(±45)_2/90_2/(±45)_3/0_2/±45/0_4/±45/0_2]s` | 12678.7773 | có | -0.064 % … -0.045 % |
| LH-D | 243,569 | 274 | `[±45/0_2/(±45)_4/0_2/±45/0_4/90_2/0_2]s` | 13518.6606 / 13518.6606 | `[±45/0_2/(±45)_4/0_2/±45/0_4/90_2/0_2]s` | 13518.6606 | có | -0.094 % … -0.040 % |

### F. GA của dự án (20 seed, 6000 phân tích mỗi lượt)

| bài | mục tiêu | GA: trúng tối ưu / trong 0,1 % | GA + LS: trúng tối ưu / trong 0,1 % | số phân tích TB tới tối ưu (GA / GA + LS) |
|---|---|---|---|---|
| LH-A | max_margin | 14/20 / 20/20 | 15/20 / 20/20 | 2502 / 2663 |
| LH-B | max_margin | 18/20 / 20/20 | 17/20 / 20/20 | 2529 / 2679 |
| LH-C | max_margin | 17/20 / 19/20 | 20/20 / 20/20 | 2519 / 717 |
| LH-D | max_margin | 20/20 / 20/20 | 20/20 / 20/20 | 328 / 270 |
| LC1 | min_plies | 20/20 / 20/20 | 20/20 / 20/20 | 789 / 730 |
| LC2 | min_plies | 6/20 / 7/20 | 20/20 / 20/20 | 2988 / 1057 |
| LC3 | min_plies | 2/20 / 8/20 | 3/20 / 10/20 | 3666 / 3826 |

**Kiểm tra: 63/63 đạt** (thời gian chạy 380 s).

Nhận xét:

1. **Mô hình tái tạo đúng.** 26 giá trị in (λ_b, λ_cs, λ_cr của 14 thiết kế) tính lại lệch tối đa +0,00015 %. Ngoại lệ duy nhất:
   λ_cs của thiết kế tốt nhất ở Bảng 3.1, 10 398,14 so với 10 394,81 in trong bảng (+0,032 %).
   - Lệch này vẫn trong ngưỡng 0,5 % nhưng chưa giải thích được.
   - Hai thiết kế khác cùng bảng khớp tới 0,00006 %, và λ_b của chính thiết kế này khớp tới 0,00009 %.
   - Có thể là lỗi in, hoặc nguồn tính λ_cs khác một chi tiết. Không đủ thông tin để kết luận.
2. **Tối ưu chính xác.**
   - LH-A (64 lớp, chỉ xét oằn): 7 tối ưu cùng λ* = 3973,0137. Cả 5 thiết kế in ở Bảng 3.2 nằm trong số đó
     (sai khác ≤ 7·10⁻¹⁶).
   - LH-B: tối ưu duy nhất, TRÙNG chuỗi với Bảng 3.1 ("global optimum").
   - LH-D: 169 tối ưu cùng λ*, cả 4 thiết kế ở Bảng 3.3 đều là tối ưu.
   - LH-C (Ny/Nx = 0,25):
     - Nguồn không có bảng, chỉ có thiết kế GA ở Hình 3.12 với λ_cr = 12 674,84; dự án tính lại thiết kế đó được
       12 674,85.
     - Vét cạn tìm được 2 tối ưu với λ* = 12 678,78 (+0,031 %), chuỗi khác:
       `[(±45)_2/90_2/(±45)_3/0_2/±45/0_4/±45/0_2]s`. Vậy thiết kế GA công bố không phải tối ưu toàn cục của chính mô
       hình đó.
     - Giá trị B&B của [N] mà [T] trích lại (12 622,44 ở 0,25; 13 511,33 ở 0,125) thấp hơn tối ưu của dự án.
   - Thiết kế GA ở Hình 3.12 cho 0,125 (13 514,13, tính lại được 13 514,15) thấp hơn tối ưu 13 518,66 của Bảng 3.3.
     Điều này nhất quán với nguồn: bảng là kết quả tốt hơn của một lượt khác.
3. **Khối lượng nhỏ nhất (Chương 4).** Cả LC1–LC3 có số lớp ít nhất là 48, như Bảng 4.2.
   - LC2, LC3: trùng chuỗi.
   - LC1: chuỗi khác, nhưng thiết kế Bảng 4.2 tính lại cho đúng λ_cr tối ưu 1,039897. Đây là một tối ưu khác cùng
     giá trị; nguồn ghi LC1 có > 13 tối ưu thực tế.
   - Giá trị của "thiết kế 44 / 48 / 52 lớp tốt nhất" ở LC1 ([T] tr. 64): 0,879 / 1,040 / 1,201. Dự án (tối ưu
     chính xác cho từng số lớp): 0,8790 / 1,0399 / **1,2619**.
   - 44 và 48 lớp trùng. **52 lớp lệch +5,07 % (> 1 %, ghi riêng).** Lý do: [T] viết "the best 44, 48 and 52 ply
     designs obtained for load case 1", tức là thiết kế tìm được trong lượt GA khối lượng nhỏ nhất, dùng để minh họa
     hàm phạt (Hình 4.2). GA đó không cực đại λ ở 52 lớp, vì mọi thiết kế 52 lớp có λ ≥ 1 đều khả thi. Nên 1,201 là
     một thiết kế 52 lớp, không phải tối ưu theo λ.
   - Load case nhiều tải ("mult." ở Bảng 4.2) **không tái tạo**: dự án chưa có chế độ nhiều trường hợp tải.
4. **Ảnh hưởng của D16, D26 (cột Ritz đầy đủ).**
   - Mô hình Ritz của dự án có D16, D26. Trên các thiết kế này, D16/D11 = 0,015–0,037 và D26/D22 = 0,003–0,029, làm
     λ_b giảm 0,006–0,094 %.
   - λ_cr chỉ đổi khi oằn khống chế: LH-A −0,006 … −0,015 %, LH-B −0,042 … −0,047 %. Ở các bài khống chế bởi biến
     dạng (LH-C, LH-D, LC1, LC2), λ_cr không đổi.
   - Xếp hạng lại bằng Ritz (phần E) mọi thiết kế trong dải 1 % của tối ưu công thức kín, ở 3 bài 48 lớp: thiết kế tốt
     nhất KHÔNG đổi.
   - Trong dải, Ritz luôn thấp hơn công thức kín 0,02–0,09 %. Đây là xếp hạng lại, **không phải chứng minh**: một
     thiết kế ngoài dải 1 % chỉ vượt lên được nếu Ritz của nó cao hơn công thức kín > 1 %; điều này không gặp trong
     dải nhưng chưa chứng minh tổng quát.
   - Ở LH-A, 7 tối ưu cùng λ theo công thức kín được Ritz tách ra trong 0,01 % (3972,43–3972,83). Thiết kế
     `[±45/90_8/±45/90_18/±45]s` mà vét cạn chọn có Ritz cao nhất trong các thiết kế được tính. Chưa xếp hạng lại
     toàn bộ 43 triệu chuỗi bằng Ritz.
5. **GA của dự án** (bảng F):
   - Cả 7 bài đều đạt tối ưu thực tế (trong 0,1 %, định nghĩa của [T]) ở phần lớn các lượt, trừ LC2 khi không có tìm
     kiếm cục bộ (7/20) và LC3.
   - LC3 khó: trúng tối ưu chính xác 3/20 với GA + LS (trong 0,1 %: 10/20). [T] tr. 74 gọi LC3 là bài "misleading for
     the genetic algorithm" (dẫn Kogiso et al. 1994b). Tối ưu của LC3 chỉ có ±45 và 90, nhưng GA khó bỏ hết lớp 0°.
   - Vì vậy kết quả benchmark dựa vào tìm kiếm chính xác. GA chỉ là phương án khi bài quá lớn.
   - Các số này trùng hệt lần chạy Lớp 1 (`deliverables/optimization/results/tables.md`, T6), vì cùng seed.

## 5d. Kiểm thử chạy lại được

- `tests/benchmarks/run_benchmarks.py`: các phần A–E (F khi thêm `--ga`), kèm 63 kiểm tra theo ngưỡng của đợt.
  - Đầy đủ: 380 s, có GA.
  - `--quick`: 39 s, bỏ vét cạn 64 lớp và phần E.
  - Thoát với mã 0 khi mọi kiểm tra đạt.
- `tests/benchmarks/report_benchmarks.py`: tạo các bảng trên từ `benchmarks.json`.
- Đã thêm vào bộ hồi quy `tests/run_checks.py` bước `benchmarks_classic` (`--quick`, không cần LLM).
- Đầu ra lần chạy này: `deliverables/autorun_20261209/benchmarks/`:
  - `benchmarks.json`, `run_full.txt`, `tables.md`;
  - lần chạy đầu chưa có GA: `*_first_without_ga.*`.

## Giới hạn (ghi trung thực)

- [A] (AIAA 1993) và [N] không đọc được bài gốc. Mọi số lấy từ luận án [T], cùng tác giả và cùng tên chương; luận án
  không tuyên bố bằng lời là tái bản. [P] (1995) không truy cập được hôm nay; số lấy từ [T] Chương 4.
- Sách [HG]: CHƯA CÓ NGUỒN. [HW]: chỉ có đồ thị, không đối chiếu số.
- Mới có MỘT họ benchmark (Le Riche & Haftka, cùng tấm 20 × 5 in), nhưng có 7 bài:
  - 4 bài độ dày cố định: Ny/Nx = 1 với 64 lớp; 0,5, 0,25, 0,125 với 48 lớp;
  - 3 bài khối lượng nhỏ nhất.
- Chế độ công thức kín chỉ dùng qua Python (bộ tối ưu, benchmark), không qua Agent bằng lời. Agent luôn dùng mô hình
  Ritz đầy đủ của dự án.
- Ràng buộc "≤ 4 lớp liền nhau": nguồn dùng hàm phạt, dự án dùng ràng buộc cứng. Các thiết kế công bố đều thỏa ràng
  buộc này, nên so sánh tối ưu vẫn hợp lệ.

## Hồi quy sau Việc 5 (`after_task5/`, không LLM)

Mã đổi trong việc này: chỉ thêm hằng dữ liệu và docstring vào `optimization/leriche_haftka.py`, cộng các script mới
trong `tests/benchmarks/` và một bước mới trong `tests/run_checks.py`. Mã của Agent không đổi, nên không chạy lại các
benchmark LLM. Kết quả bằng mốc:
- test_checks, test_explain_checks, test_design_checks: ALL PASS;
- pytest: 154 passed;
- demo_reference: PASS;
- demo_analysis: FI 0,3405, SF 2,937;
- demo_design: `[-45/45_2/-45/45/-45_2/45/90/0_2/90]s`, proven, MATLAB PASS;
- guardrail, rag_guarantee: ALL PASS;
- bước mới benchmarks_classic: 60/60.
