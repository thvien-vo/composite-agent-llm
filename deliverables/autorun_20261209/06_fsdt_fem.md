# Việc 6: FSDT + phần tử hữu hạn cho tấm nhiều lớp [A2]

**Kết luận ngắn.** Dự án nay có thêm một nhánh tấm FSDT: tấm chữ nhật nhiều lớp chịu áp suất ngang, tính bằng phần tử
CS-DSG3. Phần tử lấy lại từ mã CS-DSG3 của Project A (tác giả mã: TS. Nguyễn Sỹ Ngọc), không tự viết phần tử mới.
- **Kiểm chứng (không LLM): 60/60 kiểm tra đạt** (`tests/fsdt/run_validation.py`).
  - Nghiệm Navier FSDT tự viết khớp bảng FSDT công bố ở 8/8 giá trị, lệch ≤ 0,061 %.
  - FEM lưới 64 × 64 khớp Navier ≤ 0,5 % về w, σxx, σyy, τxz ở a/h = 4, 10, 20, 100, với cả tải hình sin và tải đều.
  - Tấm mỏng tiến về CLT của dự án; không có khoá cắt tới a/h = 10000.
- **Agent:** router có nhánh mới "plate". LLM chỉ điền phiếu; Python kiểm tra từng ô theo văn bản; lời giải thích đi
  qua guardrail.
  - Trên 1440 câu của các bộ kiểm thử cũ, router cũ và mới phân loại giống hệt (0 câu khác).
  - Kiểm tra không LLM của chế độ này: 47/47 (`tests/fsdt/test_plate_mode.py`).
- **e2e (8 câu): gpt-oss-120b 8/8, gemma3:4b 8/8.**
  - Đọc đúng mọi giá trị ở 5/5 câu tấm; 2 câu không hỗ trợ bị từ chối; câu Analysis cũ vẫn đi đúng nhánh.
  - Lời giải thích hiển thị:
    - gpt-oss: 4 do LLM viết (1 trong đó sau một lần sửa), 1 bản dựng sẵn;
    - gemma3: 1 do LLM viết (sau một lần sửa), 4 bản dựng sẵn.
  - Bộ câu nhỏ, do tôi viết, và guardrail đã được sửa dựa trên chính các câu này. Đây là phép thử chức năng,
    không phải số đo tỉ lệ thành công (tỉ lệ thành công thuộc Việc 7).
- **Tự phát hiện và sửa một lỗi nội dung:** đại lượng w/w_CLT − 1 từng bị gắn nhãn "tỉ phần của cắt ngang"; đúng ra
  nó là phần tăng so với CLT. Chi tiết ở mục 6e.
- **Phạm vi hẹp:** chỉ tấm chữ nhật tựa đơn cả bốn cạnh, tải áp suất đều hoặc hình sin, tĩnh, tuyến tính. Xem mục 6f.

Quy ước sai số của đợt:
- Giá trị tra bảng khớp sau làm tròn.
- Kết quả số ≤ 0,5 %.
- So với tài liệu ≤ 1 %.

## 6a. Chọn đường: dùng lại CS-DSG3 của Project A

| câu hỏi | trả lời |
|---|---|
| Tìm thấy mã gốc? | Có. `PinchedCylinderAgent/matlab/run_pinched_cylinder.m` (Project A) là bản tái cấu trúc của gói "Pinched cylinder CSDSG3". Đầu tệp main gốc ghi "Coded by Phung Van Phuc, FOSAT Group, HCMC, Vietnam, August 2011". |
| Chạy được? | Có. Phần ma trận làm trơn (dòng 64–103) dùng nguyên văn, và kết quả FEM khớp nghiệm giải tích (mục 6c). |
| Chép vào dự án | `matlab/fsdt/csdsg3_source/`: 6 tệp chép nguyên văn (sau đó chỉ thêm một dòng ghi công ở đầu mỗi tệp). 5 tệp trợ giúp giống hệt gói gốc từng byte (đã so `cmp`); SHA-256 ghi trong `matlab/fsdt/README.md`. Bản gốc không bị sửa. Tệp main gốc KHÔNG chép, vì đầu tệp có email cá nhân. |
| Đóng gói | `matlab/fsdt/csdsg3_laminate_plate.m` (MATLAB) và `python/fsdt.py` (gọi qua MATLAB Engine; laminate A, B, D, As; Navier; khôi phục ứng suất) |
| Vì sao không viết DSG3/MITC4 mới | Đề bài ưu tiên dùng lại; mã tìm được và chạy được. |

**Đã sửa gì khi chuyển thể** (chi tiết trong `matlab/fsdt/README.md`):
1. Tấm phẳng trong mặt xy, 5 bậc tự do mỗi nút (u, v, w, φx, φy). Bỏ phép biến đổi vỏ và bậc tự do xoay khoan.
2. Vật liệu đẳng hướng thay bằng A, B, D, As của laminate (k = 5/6). Thêm ghép màng–uốn Bmᵀ·B·Bb + Bbᵀ·B·Bm.
3. Ổn định hoá DSG3 giữ đúng dạng gốc, As·h²/(h² + α·he²) với α = 0,1. Lắp ráp ma trận thưa. Lưới chữ nhật có
   đường chéo đối xứng qua hai trục giữa. Biên SS-1. Tải nút nhất quán.

**Giấy phép:** đã được tác giả cho phép, đã ghi công.
- Tác giả mã CS-DSG3: TS. Nguyễn Sỹ Ngọc (HCMUT, ĐHQG-HCM). Mã được dùng trong dự án với sự cho phép của tác giả.
- Ghi công ở `matlab/fsdt/csdsg3_source/NOTICE.md`, ở dòng đầu mỗi tệp trong `csdsg3_source/`, ở đầu
  `csdsg3_laminate_plate.m` và `python/fsdt.py`, và trong README.
- Phần mã này không thuộc giấy phép chung của repo; dùng lại nơi khác phải xin phép tác giả.

## 6b. Tính được gì

- Tấm chữ nhật a × b, tựa đơn 4 cạnh, chịu áp suất đều q0 hoặc hình sin q0·sin(πx/a)·sin(πy/b).
- Laminate bất kỳ của một vật liệu: đối xứng hay không, lớp góc bất kỳ.
- Kết quả:
  - độ võng w;
  - biến dạng màng, độ cong, biến dạng cắt ngang theo phần tử, khôi phục về nút;
  - ứng suất từng lớp (đáy và đỉnh mỗi lớp), trong trục laminate và trục vật liệu;
  - chỉ số phá hủy Max Stress trong mặt phẳng;
  - lực cắt ngang Qx, Qy.
- Oằn tuyến tính theo FSDT: **chưa làm.** Oằn của dự án vẫn là Ritz CLT trong nhánh thiết kế.

## 6c. Kiểm chứng

### Nguồn đối chiếu

| ký hiệu | tài liệu | trạng thái |
|---|---|---|
| [N13] | S. Natarajan, H. Nguyen-Xuan, A.J.M. Ferreira, E. Carrera, "Static bending and free vibration of cross ply laminated composite plates using NURBS based finite element method and unified formulation", arXiv:1312.4032v1, 14/12/2013, **Bảng 2**: tấm vuông [0/90/90/0] tựa đơn, tải hình sin, E1 = 25E2, G12 = G13 = 0,5E2, G23 = 0,2E2, ν12 = 0,25; dòng "FSDT [29]" ở a/h = 10 và 100 | **ĐÃ ĐỌC hôm nay** (PDF arXiv truy cập mở; tải vào thư mục tạm, không commit) |
| [RC81] | J.N. Reddy, W.C. Chao, "A comparison of closed-form and finite-element solutions of thick laminated anisotropic rectangular plates", *Nuclear Engineering and Design* 64 (1981) 153–167. Là nguồn [29] của dòng FSDT trong [N13]. | **CHƯA CÓ NGUỒN** (không đọc bài gốc). Số dùng là số [N13] chép lại. |
| Sách Reddy, *Mechanics of Laminated Composite Plates and Shells* | | **CHƯA CÓ NGUỒN** (không đọc được). Không dùng số nào từ sách. |

Ghi chú về [N13] Bảng 2:
- Ô w ở a/h = 100 in là "04337"; tôi đọc là 0,4337.
- Bảng chỉ có a/h = 10 và 100. Ở a/h = 4 và 20 không có số công bố, nên các tỉ số này chỉ so FEM với Navier tự viết.

### Kết quả

Bảng sinh tự động từ `fsdt/fsdt_validation.json` (`tests/fsdt/report_fsdt.py`). w̄ = 100·w·E2·h³/(q0·a⁴); σ̄ = σ·h²/(q0·a²); τ̄ = τ·h/(q0·a). Vị trí như [N13]: w và σ tại tâm, σxx ở z = h/2, σyy ở z = h/4, τxz tại (0, b/2, 0).

#### Validation: 60/60 checks passed (46 s); material E1 = 25 E2, G12 = G13 = 0.5 E2, G23 = 0.2 E2, nu12 = 0.25, k = 5/6

#### 1. Navier (this project) vs published FSDT values

| a/h | quantity | Navier | published | difference (%) |
|---|---|---|---|---|
| 10 | w | 0.6627 | 0.6628 | -0.013 |
| 10 | sxx | 0.4989 | 0.4989 | -0.004 |
| 10 | syy | 0.3614 | 0.3615 | -0.022 |
| 10 | txz | 0.1666 | 0.1667 | -0.061 |
| 100 | w | 0.4337 | 0.4337 | -0.006 |
| 100 | sxx | 0.5382 | 0.5382 | +0.004 |
| 100 | syy | 0.2705 | 0.2705 | -0.018 |
| 100 | txz | 0.1779 | 0.178 | -0.036 |

#### 2. CS-DSG3 FEM vs Navier: error (%) per mesh (cells per side)


**Sinusoidal load**

| a/h | mesh | unknowns | w̄ Navier | err w | err σxx | err σyy | err τxz |
|---|---|---|---|---|---|---|---|
| 4 | 4 | 69 | 1.70951 | +7.981 | -35.604 | -26.949 | -22.661 |
| 4 | 8 | 301 | 1.70951 | +2.648 | -9.788 | -6.117 | -6.568 |
| 4 | 16 | 1245 | 1.70951 | +0.846 | -2.196 | -1.015 | -1.904 |
| 4 | 32 | 5053 | 1.70951 | +0.257 | -0.405 | -0.090 | -0.536 |
| 4 | 64 | 20349 | 1.70951 | +0.076 | -0.052 | +0.020 | -0.147 |
| 10 | 4 | 69 | 0.66271 | +24.307 | -38.556 | -13.374 | -26.083 |
| 10 | 8 | 301 | 0.66271 | +6.580 | -10.759 | -1.041 | -7.825 |
| 10 | 16 | 1245 | 0.66271 | +1.736 | -2.399 | +0.417 | -2.215 |
| 10 | 32 | 5053 | 0.66271 | +0.454 | -0.444 | +0.291 | -0.564 |
| 10 | 64 | 20349 | 0.66271 | +0.118 | -0.058 | +0.121 | -0.125 |
| 20 | 4 | 69 | 0.49117 | +35.575 | -39.352 | -4.907 | -27.104 |
| 20 | 8 | 301 | 0.49117 | +9.446 | -10.938 | +2.054 | -8.302 |
| 20 | 16 | 1245 | 0.49117 | +2.416 | -2.404 | +1.257 | -2.419 |
| 20 | 32 | 5053 | 0.49117 | +0.612 | -0.451 | +0.510 | -0.575 |
| 20 | 64 | 20349 | 0.49117 | +0.155 | -0.063 | +0.178 | -0.066 |
| 100 | 4 | 69 | 0.43368 | +41.580 | -39.649 | -0.524 | -27.504 |
| 100 | 8 | 301 | 0.43368 | +10.986 | -10.977 | +3.640 | -8.585 |
| 100 | 16 | 1245 | 0.43368 | +2.783 | -2.416 | +1.702 | -2.812 |
| 100 | 32 | 5053 | 0.43368 | +0.698 | -0.502 | +0.633 | -0.993 |
| 100 | 64 | 20349 | 0.43368 | +0.175 | -0.097 | +0.209 | -0.269 |

**Uniform load**

| a/h | mesh | unknowns | w̄ Navier | err w | err σxx | err σyy | err τxz |
|---|---|---|---|---|---|---|---|
| 4 | 4 | 69 | 2.56734 | +10.245 | -29.128 | -17.220 | -28.987 |
| 4 | 8 | 301 | 2.56734 | +2.968 | -7.474 | -3.080 | -9.046 |
| 4 | 16 | 1245 | 2.56734 | +0.858 | -1.643 | -0.386 | -2.917 |
| 4 | 32 | 5053 | 2.56734 | +0.244 | -0.297 | +0.008 | -1.037 |
| 4 | 64 | 20349 | 2.56734 | +0.069 | -0.036 | +0.027 | -0.404 |
| 10 | 4 | 69 | 1.02502 | +26.484 | -33.203 | +2.352 | -30.797 |
| 10 | 8 | 301 | 1.02502 | +7.007 | -8.841 | +3.584 | -9.323 |
| 10 | 16 | 1245 | 1.02502 | +1.813 | -1.962 | +1.382 | -2.855 |
| 10 | 32 | 5053 | 1.02502 | +0.466 | -0.364 | +0.444 | -0.938 |
| 10 | 64 | 20349 | 1.02502 | +0.120 | -0.049 | +0.132 | -0.336 |
| 20 | 4 | 69 | 0.76938 | +37.481 | -34.322 | +15.811 | -31.251 |
| 20 | 8 | 301 | 0.76938 | +9.865 | -9.191 | +8.395 | -9.262 |
| 20 | 16 | 1245 | 0.76938 | +2.513 | -2.040 | +2.728 | -2.809 |
| 20 | 32 | 5053 | 0.76938 | +0.634 | -0.394 | +0.794 | -0.862 |
| 20 | 64 | 20349 | 0.76938 | +0.160 | -0.059 | +0.219 | -0.252 |
| 100 | 4 | 69 | 0.68331 | +43.284 | -34.762 | +23.507 | -31.390 |
| 100 | 8 | 301 | 0.68331 | +11.391 | -9.330 | +11.339 | -9.208 |
| 100 | 16 | 1245 | 0.68331 | +2.892 | -2.108 | +3.685 | -2.905 |
| 100 | 32 | 5053 | 0.68331 | +0.726 | -0.462 | +1.096 | -1.010 |
| 100 | 64 | 20349 | 0.68331 | +0.182 | -0.097 | +0.309 | -0.272 |

#### 3. Thin-plate limit (classical plate theory, project D matrix)

| a/h | Navier FSDT / CLT − 1 (%) | FEM 64 / CLT − 1 (%) | FEM 64 / Navier FSDT − 1 (%) |
|---|---|---|---|
| 4 | +296.410 | – | – |
| 10 | +53.673 | – | – |
| 20 | +13.896 | – | – |
| 50 | +2.249 | – | – |
| 100 | +0.563 | +0.739 | +0.175 |
| 1000 | +0.006 | +0.181 | +0.176 |
| 10000 | +0.000 | +0.176 | +0.176 |

FEM without transverse shear (shear_scale 1e6) vs classical plate theory, mesh 64:

| a/h | load | error (%) |
|---|---|---|
| 10 | sine | +0.176 |
| 10 | uniform | +0.183 |
| 25 | sine | +0.176 |
| 25 | uniform | +0.183 |
| 100 | sine | +0.176 |
| 100 | uniform | +0.183 |

#### 4. Other laminates (uniform load)

| laminate | a/h | mesh | w (m) | vs Navier (%) | change from previous mesh (%) |
|---|---|---|---|---|---|
| [0/90] antisymmetric | 10 | 4 | 1.934009e-05 | -0.661 | – |
| [0/90] antisymmetric | 10 | 8 | 1.941244e-05 | -0.289 | – |
| [0/90] antisymmetric | 10 | 16 | 1.945762e-05 | -0.057 | – |
| [0/90] antisymmetric | 10 | 32 | 1.946707e-05 | -0.008 | – |
| [0/90] antisymmetric | 10 | 64 | 1.946860e-05 | -0.001 | – |
| [0/45/-45/90]s | 20 | 4 | 7.045984e-05 | – | – |
| [0/45/-45/90]s | 20 | 8 | 5.308187e-05 | – | 24.664 |
| [0/45/-45/90]s | 20 | 16 | 4.876457e-05 | – | 8.133 |
| [0/45/-45/90]s | 20 | 32 | 4.769121e-05 | – | 2.201 |
| [0/45/-45/90]s | 20 | 64 | 4.742348e-05 | – | 0.561 |
| [0/45/-45/90]s | 20 | 128 | 4.735666e-05 | – | 0.141 |

### Nhận xét kiểm chứng

**1. Ba nguồn tính độc lập nhau:**
- **Navier FSDT:** viết riêng trong `fsdt.navier`, ma trận 5 × 5 cho mỗi (m, n). Đây là nghiệm giải tích, không dùng
  chung mã với FEM; chỉ dùng chung A, B, D của `optimization/clt.py`.
- **FEM:** CS-DSG3 trong MATLAB.
- **CLT:** công thức kín của tấm cổ điển với ma trận D của dự án.

Navier khớp bảng công bố ([N13] chép lại từ [RC81]) ở 8/8 giá trị, lệch ≤ 0,061 %. Như vậy nghiệm Navier đúng, và
quy ước của nó đúng, tới độ chính xác 4 chữ số của bảng.

**2. Hội tụ lưới.** w hội tụ đơn điệu, gần bậc 2: sai số giảm khoảng 4 lần mỗi lần chia đôi lưới.

| lưới | 4 | 8 | 16 | 32 | 64 |
|---|---|---|---|---|---|
| số ẩn | 69 | 301 | 1245 | 5053 | 20349 |

Ở lưới 64, mọi đại lượng ở mọi a/h ≤ 0,5 %:
- w: ≤ 0,18 %;
- σxx: ≤ 0,10 %;
- σyy: ≤ 0,31 %;
- τxz: ≤ 0,40 %.

Lưới 32 CHƯA đạt 0,5 % cho mọi đại lượng (w của tấm mỏng +0,7 %). Vì vậy Agent dùng lưới 64.

**3. Những lỗi tìm ra và đã sửa trong quá trình kiểm chứng.** Ghi lại để thấy kiểm chứng có tác dụng:

| lần chạy | hiện tượng | nguyên nhân | sửa |
|---|---|---|---|
| 1 (25/27) | σyy(h/4) ở a/h = 100 lệch −95 % so với bảng | z = h/4 là mặt tiếp giáp hai lớp; hàm chọn lớp phụ thuộc sai số dấu phẩy động nên lấy nhầm lớp 0°. Bảng dùng lớp 90° phía trong. | Ở mặt tiếp giáp, chọn lớp gần mặt trung bình (đúng quy ước Pagano) |
| 1 | Bộ kiểm tra lúc đó chưa có điều kiện cho τxz. In ra thì τxz tấm mỏng lệch +52 %. | Lực cắt phải tính bằng độ cứng cắt **đã ổn định hoá** As·h²/(h² + α·he²), như trong ma trận độ cứng; lúc đó lại dùng As. Ở a/h = 100, lưới 64, hệ số này ≈ 0,67. | Nhân hệ số ổn định của từng phần tử khi khôi phục τ |
| 2 (49/54) | Còn lại: τxz tại cạnh lệch 1–2,7 % | Lấy trung bình các phần tử hằng số tại nút biên chỉ chính xác bậc 1 | Khôi phục kiểu patch (SPR, Zienkiewicz–Zhu): khớp tuyến tính qua tâm phần tử, ở nút biên dùng vòng rộng hơn. Sau sửa ≤ 0,40 %. |
| 2 | Tham chiếu Navier cho τxz tại cạnh, tải đều, hội tụ chậm (∝ 1/số hạng). Với 199 số hạng, tham chiếu thấp hơn khoảng 0,25 %. | Chuỗi Fourier của lực cắt tại biên | Dùng m, n lẻ ≤ 3199. Sai số cắt chuỗi ước tính ≤ 0,013 %. |
| 1 | QI [0/45/−45/90]s: lưới 32→64 đổi 0,561 % (> 0,5 %) | Chưa đủ mịn (hội tụ bậc 2: tỉ số giảm 3,7 rồi 3,9) | Thêm lưới 128: 64→128 đổi 0,141 %. Tiêu chí 0,5 % giữ nguyên. |
| 3 (lúc tích hợp) | Tấm "không biến dạng cắt" làm bằng cách nhân As × 10⁶: lệch −0,92 % so với CLT | Chỉ nhân As mà giữ h trong hệ số ổn định thì phần tử gần như không được ổn định hoá và bị **khoá cắt** | Coi là tấm rất mỏng: As × s và h/√s trong hệ số ổn định. Sau sửa lệch +0,18 % so với CLT (thêm 6 kiểm tra). |

**4. Không khoá cắt.** Ở a/h = 100, 1000 và 10000, FEM lưới 64 lệch +0,175 %, +0,176 % và +0,176 % so với Navier
FSDT, tức không đổi khi tấm mỏng dần. Đây là ưu điểm đã biết của DSG3 có ổn định hoá; ở đây nó được đo lại.

**5. Giới hạn tấm mỏng.** FSDT (Navier) chia cho CLT trừ 1:

| a/h | 4 | 10 | 20 | 50 | 100 | 1000 | 10000 |
|---|---|---|---|---|---|---|---|
| FSDT / CLT − 1 | +296 % | +53,7 % | +13,9 % | +2,25 % | +0,56 % | +0,0056 % | +0,00006 % |

Kết quả tiến về đúng CLT của dự án. Với laminate này (E1/E2 = 25, G23 = 0,2E2), khi a/h ≤ 20 biến dạng cắt ngang làm
độ võng tăng hơn 10 % so với CLT. Ở a/h = 20, mức tăng 13,9 % tương ứng với tỉ phần 12,2 % của độ võng FSDT.

**6. Laminate khác.**
- [0/90] phản đối xứng (B ≠ 0, có ghép màng–uốn): FEM lưới 64 lệch −0,001 % so với Navier.
- [0/45/−45/90]s: không có nghiệm Navier (có D16, D26). Chỉ kiểm hội tụ lưới: 64→128 đổi 0,141 %.

**7. FSDT và lời giải đàn hồi 3D (từ cùng bảng [N13]).** Ở a/h = 10, FSDT cho w̄ = 0,6628, lời giải đàn hồi
(Pagano) cho 0,7430, tức FSDT thấp hơn 10,8 %. τxz của FSDT (0,1667, lấy từ luật vật liệu, hằng số trong mỗi lớp)
thấp hơn đàn hồi (0,3010) khoảng 45 %. Ở a/h = 100 hai lời giải gần nhau về w và σ.

Đây là giới hạn của **lý thuyết FSDT**, không phải lỗi mã. Vì vậy Agent:
- không so τ ngang với độ bền;
- chỉ báo lực cắt Q và ứng suất cắt trung bình Q/h;
- in cảnh báo khi a/h < 10.

## 6d. Tích hợp vào Agent

Luồng: router → `plate.parse_plate` (LLM điền phiếu `PLATE_SCHEMA`) → `plate.build_spec` (Python kiểm tra) →
`plate.solve` (MATLAB và các kiểm tra) → `plate.explain_checked` (LLM giải thích, guardrail kiểm).

**Router** (`python/router.py`). Nhánh "plate" chỉ được chọn khi có đủ ba điều kiện:
1. có từ khoá FSDT: "thick plate", "transverse shear", "FSDT", "first-order shear", "Mindlin", "deflection",
   "tấm dày", "độ võng", "võng", "biến dạng/ứng suất cắt ngang";
2. có áp suất kèm đơn vị (Pa, kPa, MPa, N/m², psi, bar) trong một mệnh đề nói về áp suất/tải;
3. có thứ tự xếp lớp.

Ngoài ra:
- Có từ thiết kế thì nhánh thiết kế giữ ưu tiên như cũ.
- Có cả áp suất lẫn tải trong mặt phẳng (Nx…) thì từ chối và giải thích, không đoán.
- Thiếu một trong ba điều kiện thì đi theo các luật cũ, nên câu Analysis cũ không đổi.
- Kiểm tra trên 1440 chuỗi lấy từ mọi tệp kiểm thử và benchmark (python/*.py, tests/**): router cũ (HEAD) và mới cho
  cùng kết quả trên cả 1440 chuỗi (0 khác).
- Thay đổi duy nhất người dùng thấy: câu hướng dẫn khi từ chối nay có thêm ví dụ (4) cho tấm FSDT.

**LLM chỉ điền phiếu; Python kiểm tra từng ô theo văn bản:**
- **Chuỗi xếp lớp, độ dày lớp, vật liệu:** dùng lại đúng các bước kiểm tra của nhánh CLT (`llm.build_problem`, tham
  số mới `plate=True` bỏ qua phần tải trong mặt phẳng; mặc định không đổi).
- **Kích thước tấm:** Python đọc dạng "a × b" hoặc "a = …, b = …" hoặc "tấm vuông cạnh …". Văn bản thắng LLM. Số của
  LLM chỉ được dùng khi số kèm đơn vị đó viết trong văn bản.
- **Áp suất:** CHỈ lấy từ Python đọc văn bản (số + đơn vị + từ áp suất). Số của LLM chỉ dùng để đối chiếu.
- **Dạng tải:** "sinusoidal/sine/hình sin" → sin; "uniform/đều" → đều. Không ghi thì mặc định là tải đều, và có in ra
  là mặc định.
- **Biên:** không ghi thì giả định tựa đơn và in ra. Từ chối: ngàm, cạnh tự do, công xôn, tải tập trung, tải cục bộ,
  oằn, dao động, lỗ, hai áp suất khác nhau, tỉ lệ cạnh > 4.
- **G13, G23:** dữ liệu vật liệu của dự án KHÔNG có hai mô-đun này.
  - Nếu văn bản ghi "G13 = … GPa" thì dùng giá trị đó.
  - Nếu không, GIẢ ĐỊNH G13 = G12 và G23 = E2/(2(1 + 0,45)); in rõ "ASSUMED".
  - Kèm độ nhạy: độ võng tăng bao nhiêu nếu cả hai chỉ bằng một nửa.
- **Thử lại:** sai kiểm tra (trừ trường hợp từ chối) thì LLM được hỏi lại 1 lần, kèm lỗi.

**Python tính và tự kiểm tra** (`plate.solve`):
- FEM lưới 64 (cạnh dài) và lưới 32.
- **Kiểm tra FEM:**
  - Laminate cross-ply: so Navier.
  - Laminate khác: sai số ước tính bằng (w64 − w32)/3 (hội tụ bậc 2 đã đo).
  - Đạt khi ≤ 1 %.
- Cùng tấm nhưng không biến dạng cắt ngang (CLT), để báo phần độ võng do cắt ngang.
- Chỉ số phá hủy Max Stress trong mặt phẳng ở đáy và đỉnh mỗi lớp, tại mọi nút.
- Lực cắt ngang lớn nhất.

**Guardrail giải thích** (`plate.explanation_issues`):
- Mọi số phải nằm trong dữ liệu và được gọi đúng tên, dùng `llm.check_meaning`.
  - Có bảng giá trị và bộ từ khoá riêng cho tấm: độ võng, ứng suất, độ bền, chỉ số phá hủy, hệ số an toàn, áp suất,
    kích thước, độ dày, a/h, %, lực cắt.
  - Ở chế độ tấm, "mm" có thể là độ dày, cạnh tấm hoặc độ võng, nên chữ đi kèm phải nói rõ là gì (tham số mới
    `unit_kinds`; mặc định không đổi).
- Kết luận an toàn hay không phải đúng với chỉ số phá hủy.
- Không được nói ứng suất cắt ngang "đã kiểm tra" hay "an toàn".
- Mọi phép so sánh hai số phải đúng (`compare_check`).
- Sai thì LLM viết lại 1 lần. Vẫn sai thì dùng lời giải thích dựng sẵn bằng Python, và bản này cũng phải qua chính
  các kiểm tra đó.

**Kiểm tra không LLM** (`tests/fsdt/test_plate_mode.py`): **47/47**.
- 11 câu router.
- 14 phép thử phiếu:
  - văn bản thắng LLM khi LLM đọc sai áp suất, kích thước hoặc chuỗi xếp lớp;
  - phiếu dạng chuỗi của gpt-oss ("0.5 MPa", số trần 0) vẫn đọc được;
  - G13 không ghi trong văn bản thì không dùng (lần chạy đầu bắt được lỗi này: "5 kPa" + "GPa" lọt qua; đã sửa);
  - 6 trường hợp phải từ chối.
- 22 phép thử guardrail trên một kết quả cố định:
  - 3 câu đúng phải qua;
  - 18 câu sai phải bị bắt:
    - sai đơn vị, gọi độ võng là độ dày, số lạ, đảo kết luận an toàn, so sánh sai;
    - nói τ đã kiểm tra (lần đầu lọt vì regex dừng ở dấu chấm thập phân; đã sửa);
    - gọi chỉ số phá hủy là ứng suất, sai áp suất;
    - gọi biên là tự do hoặc ngàm;
    - 4 lỗi quan hệ lấy từ e2e: phần do cắt ghi bằng mm, hiệu độ võng ghi bằng mm, "phần lớn độ võng" cho 2,8 %, độ
      bền trong mặt phẳng gán cho cắt ngang;
    - lẫn phần tăng với tỉ phần (2 chiều), ứng suất gọi là biến dạng, "cắt dọc";
  - 2 bản dựng sẵn (EN, VI) tự qua kiểm tra (gộp 1 phép thử).

## 6e. Yêu cầu end-to-end

Script `tests/fsdt/run_e2e.py`: 8 yêu cầu, chạy với cả hai mô hình, mỗi câu 1 lần.
- 5 câu tấm: 3 tiếng Anh, 2 tiếng Việt.
  - Laminate: cross-ply đối xứng, QI, 3 lớp, angle-ply.
  - Tải đều và tải sin; có câu ghi độ dày lớp, có câu ghi tổng độ dày.
  - Tấm vuông và tấm chữ nhật; vật liệu đo (CSV) và vật liệu ML.
- 2 câu phải bị từ chối: biên ngàm, tải tập trung.
- 1 câu Analysis cũ (chỉ kiểm tra router).

Một câu ĐẠT khi:
- router chọn đúng nhánh;
- mọi giá trị đọc ra (chuỗi xếp lớp, độ dày lớp, a, b, áp suất, dạng tải, vật liệu) đúng như đáp án viết sẵn;
- kiểm tra FEM đạt;
- lời giải thích hiển thị qua được guardrail (kiểm tra lại lúc chấm).

Bản dựng sẵn được tính đạt nhưng báo riêng. Dữ liệu chi tiết: `fsdt/e2e_hf.json`, `fsdt/e2e_ollama.json`, log
`fsdt/e2e_*_run.txt`.

**Kết quả lượt cuối (mã cuối cùng):**

| mô hình | đạt | đọc đúng mọi giá trị | kiểm tra FEM | lời giải thích LLM (lần đầu / sau 1 lần sửa) | bản dựng sẵn | lần gọi HF |
|---|---|---|---|---|---|---|
| gpt-oss-120b (chính) | **8/8** | 5/5 | 5/5 đạt (≤ 0,102 %) | 3 / 1 | 1 (P4) | 14 |
| gemma3:4b (dự phòng offline) | **8/8** | 5/5 | 5/5 đạt | 0 / 1 | 4 | 0 |

#### End-to-end, openai/gpt-oss-120b (hf): 8/8 passed; HF calls 14

| id | lang | expected | got | values read | FEM check | w max (mm) | shear: increase over CLT / part of w (%) | FI | explanation | time (s) | result |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | en | plate | plate | all correct | navier +0.050 % | 1.396 | 4.16 / 3.99 | 0.3899 | llm | 12 | PASS |
| P2 | en | plate | plate | all correct | mesh -0.094 % | 3.977 | 0.185 / 0.185 | 0.2914 | llm | 4 | PASS |
| P3 | vi | plate | plate | all correct | navier -0.016 % | 1.707 | 5.69 / 5.39 | 1.522 | llm-retry | 6 | PASS |
| P4 | en | plate | plate | all correct | navier +0.012 % | 0.08674 | 20.1 / 16.7 | 0.1139 | prebuilt | 6 | PASS |
| P5 | vi | plate | plate | all correct | mesh -0.102 % | 0.202 | 0.995 / 0.985 | 0.04405 | llm | 5 | PASS |
| R1 | en | refused | refused | – | – | – | – | – | – | 1 | PASS |
| R2 | en | refused | refused | – | – | – | – | – | – | 1 | PASS |
| A1 | en | analysis | analysis | – | – | – | – | – | – | 0 | PASS |

#### End-to-end, gemma3:4b (ollama): 8/8 passed; HF calls 0

| id | lang | expected | got | values read | FEM check | w max (mm) | shear: increase over CLT / part of w (%) | FI | explanation | time (s) | result |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | en | plate | plate | all correct | navier +0.050 % | 1.396 | 4.16 / 3.99 | 0.3899 | prebuilt | 20 | PASS |
| P2 | en | plate | plate | all correct | mesh -0.094 % | 3.977 | 0.185 / 0.185 | 0.2914 | prebuilt | 11 | PASS |
| P3 | vi | plate | plate | all correct | navier -0.016 % | 1.707 | 5.69 / 5.39 | 1.522 | prebuilt | 13 | PASS |
| P4 | en | plate | plate | all correct | navier +0.012 % | 0.08674 | 20.1 / 16.7 | 0.1139 | llm-retry | 14 | PASS |
| P5 | vi | plate | plate | all correct | mesh -0.102 % | 0.202 | 0.995 / 0.985 | 0.04405 | prebuilt | 13 | PASS |
| R1 | en | refused | refused | – | – | – | – | – | – | 3 | PASS |
| R2 | en | refused | refused | – | – | – | – | – | – | 4 | PASS |
| A1 | en | analysis | analysis | – | – | – | – | – | – | 0 | PASS |

**Đọc tay từng lời giải thích LLM được chấp nhận ở lượt cuối** (gemma P4; gpt-oss P1, P2, P3, P5):
- Cả 5 đúng về số và về quan hệ giữa các số, ví dụ 16,7 % là tỉ phần còn 20,1 % là phần tăng.
- Tiếng Việt của gpt-oss còn thô: lẫn chữ "deflection", "Độ lỗi phân rã" (ý là sai số rời rạc hoá), "lý thuyết lớp cổ
  điển" (ý là lý thuyết tấm cổ điển).
- Guardrail không kiểm câu chữ, chỉ kiểm số, tên đại lượng, kết luận và quan hệ.

**Số lần gọi HF trong Việc 6: 65.**
- 64 cho 5 lượt e2e: 7, 14, 15, 14 và 14.
- 1 lần gọi thử bằng tay để xem phiếu thô của gpt-oss.
- `logs/hf_calls.log` từ 381 lên 446 dòng. Không gặp lỗi 402 hay 429.

**Lịch sử chạy** (mọi lượt đều lưu trong `fsdt/`, `*_attempt*`):

| lượt | gpt-oss | gemma3 | lỗi tìm ra | sửa |
|---|---|---|---|---|
| 1 | 3/8 | – | Router HF không ép schema: ô áp suất là chuỗi "0.5 MPa", G13 là số trần 0 → AttributeError | `_as_qty` đọc dạng chuỗi và số trần. `parse_plate` thử lại cả khi gặp lỗi kiểu dữ liệu. Thêm phép thử. |
| 2 | 5/8 | – | (a) bộ chạy thử: `numpy.bool_` không phải `True` → P3, P4 báo hỏng oan; (b) guardrail báo nhầm "plate" là từ chỉ kích thước; (c) gpt-oss viết "được tự do chịu đỡ ở các mép" (tự do = cạnh tự do) mà vẫn qua | (a) `bool(...)`; (b) bỏ "plate"/"tấm" khỏi bộ từ kích thước; (c) luật: không được gọi biên là ngàm/tự do |
| 3 | 8/8 | 8/8 (lượt 1) | Đọc tay thấy lời giải thích đã qua guardrail mà vẫn sai quan hệ: "20.1% of this deflection, or 0.07224 mm, is attributable to transverse shear" (0,07224 mm là độ võng CLT); "3.97 mm greater than…" (3,97 mm là độ võng CLT); "Phần lớn độ võng, khoảng 0.995%…"; "not checked against a strength of 48.0 MPa" (48 MPa là Yt) | 4 luật quan hệ mới (`plate.relation_issues`) |
| 4 | 8/8 | 8/8 (lượt 2) | **Lỗi của chính dữ liệu tôi đưa:** đại lượng w/w_CLT − 1 được gắn nhãn "share of the transverse shear in the deflection". Thực ra đó là phần TĂNG so với CLT; tỉ phần trong độ võng là (w − w_CLT)/w, ví dụ 16,7 % thay vì 20,1 %. Bản dựng sẵn cũng viết sai "chiếm". Thêm: số MPa bị gọi là "biến dạng cắt"; "cắt dọc" thay cho "cắt ngang". | Đưa cả hai số vào dữ liệu với nhãn rõ. Luật: câu kiểu "X % của độ võng / chiếm / đến từ" phải dùng tỉ phần, câu kiểu "tăng / lớn hơn X %" phải dùng phần tăng. Sửa bản dựng sẵn. Thêm 2 luật. |
| cuối | 8/8 | 8/8 | Đọc tay: không thấy lỗi số hay quan hệ | – |

Phát lại các lời giải thích đã được chấp nhận ở lượt 4 qua các luật mới: các luật bắt được mọi lỗi đã thấy khi đọc
tay; P1, P2 vốn đúng thì vẫn qua. Có một báo nhầm (số độ nhạy 5,4 % trùng tỉ phần 5,39 % sau làm tròn) và đã sửa:
bỏ qua số nào khớp với một phần trăm khác trong dữ liệu.

**Nhận xét trung thực về e2e:**
- **Đọc đúng 10/10 giá trị là nhờ Python nhiều hơn nhờ LLM.**
  - Áp suất, kích thước tấm, dạng tải và G13/G23 do Python đọc từ văn bản. Chuỗi xếp lớp ở dạng [..] cũng lấy theo
    văn bản.
  - LLM chủ yếu quyết định độ dày lớp hay tổng độ dày, và tên vật liệu.
  - Python đã sửa LLM 1 lần: gpt-oss P3 ghi CFRP cho Scotchply 1002, Python đổi thành GFRP. Có 1 lần bỏ qua: gemma3
    P3 đưa "total thickness 9 mm" không có trong văn bản.
- **Bộ yêu cầu nhỏ (8) và do tôi viết,** không khoá SHA-256, nên chỉ là phép thử chức năng, không phải số đo tỉ lệ
  thành công. Tỉ lệ thành công thuộc Việc 7.
- **Guardrail được sửa 3 lần dựa trên chính các câu này,** nên lượt cuối không độc lập với lúc phát triển luật.
- **gemma3:4b phần lớn phải dùng bản dựng sẵn (4/5).** Dù vậy người dùng luôn nhận được lời giải thích đúng số.

## 6f. Phạm vi

| | ĐÃ làm (kiểm chứng) | CHƯA làm |
|---|---|---|
| Hình dạng | tấm chữ nhật, tỉ lệ cạnh ≤ 4 (kiểm chứng ở tấm vuông; tấm chữ nhật chỉ chạy trong e2e, kèm kiểm tra hai lưới) | tấm có lỗ, tấm cong / vỏ (mã gốc là vỏ nhưng phần vỏ không được chuyển thể), hình dạng bất kỳ |
| Biên | tựa đơn 4 cạnh, kiểu SS-1 (cạnh x = 0, a: v = w = φy = 0; cạnh y = 0, b: u = w = φx = 0). `csdsg3_laminate_plate.m` có thêm tuỳ chọn 'SSH' (u = v = 0 trên mọi cạnh), CHƯA kiểm chứng và Agent không dùng | ngàm, cạnh tự do, biên hỗn hợp, gối đàn hồi |
| Tải | áp suất đều, áp suất hình sin (một số hạng) | tải tập trung, tải cục bộ, tải trong mặt phẳng cùng áp suất, nhiệt, ẩm, động lực |
| Laminate | một vật liệu, xếp lớp bất kỳ (kiểm chứng với Navier: cross-ply đối xứng và phản đối xứng; angle-ply / QI chỉ hội tụ lưới) | lớp lõi sandwich, nhiều vật liệu |
| Vật liệu | E1, E2, G12, ν12 và bền từ CSV hoặc ML; G13, G23 từ văn bản, nếu không có thì GIẢ ĐỊNH (G13 = G12, G23 = E2/(2·1,45)) kèm độ nhạy | G13, G23 đo thực; ν23 |
| Kết quả | độ võng, ứng suất lớp trong mặt phẳng, Max Stress FPF, lực cắt Q, Q/h | ứng suất cắt ngang chính xác theo chiều dày (cần cân bằng), phá hủy liên lớp, Tsai-Wu (chưa nối vào nhánh tấm), oằn FSDT, dao động, phi tuyến |
| Lý thuyết | FSDT, k = 5/6 | lý thuyết bậc cao, layerwise, đàn hồi 3D: ở a/h = 10, FSDT cho w thấp hơn 3D 10,8 % ([N13] Bảng 2) |

Ước lượng thời gian một yêu cầu: 4–20 s.
- Phần tính khoảng 3–9 s, gồm 4 lần chạy FEM: lưới 64, lưới 32, tấm không cắt, tấm có G giảm nửa.
- Lần gọi MATLAB đầu tiên mất thêm khoảng 10–30 s để khởi động engine.

## 6g. Hồi quy

**Cách chạy.** Hồi quy đầy đủ (`tests/run_checks.py --llm`) chạy sau khi mã Việc 6 đã xong.
- Lần 1 (`after_task6/`, log `after_task6_run.txt`): lệnh bị dừng ở bước `bench_design` vì máy thiếu bộ nhớ.
  llama-server của Ollama phình tới 13 GB bộ nhớ riêng.
- 5 bước còn lại chạy lại từng bước ở tiền cảnh (`after_task6_part2/`), giải phóng gemma3 giữa các bước.

**So với mốc** (baseline của Việc 0 và lần chạy sau Việc 5):

| bước | sau Việc 5 | sau Việc 6 | ghi chú |
|---|---|---|---|
| test_checks, test_explain_checks, test_design_checks | ALL_PASS | ALL_PASS | |
| test_ml, demo_reference | như mốc | như mốc | |
| pytest_optimization | 154 passed | 154 passed | |
| demo_analysis | FI 0,3405, ABD11 7,637e7, lớp 4, SF 2,937 | giống hệt | |
| demo_design | [-45/45_2/-45/45/-45_2/45/90/0_2/90]s, 24 lớp, proven, MATLAB PASS | giống hệt | |
| guardrail_compare, guardrail_wiring, rag_guarantee | ALL_PASS | ALL_PASS | |
| benchmarks_classic | 60/60 | 60/60 | |
| bench_llm_old28 / bench_llm_new | 28/28 / 16/16 | 28/28 / 16/16 | gemma3:4b |
| bench_rag_dev / bench_rag_holdout | 12/12 / 6/6 | 12/12 / 6/6 | |
| bench_design | 22/22 | 22/22 | |
| rag_no_guess | 13/13, 14/14 | 13/13, 14/14 | |
| max_stiffness_e2e | 10/10 | 10/10 | |
| **fsdt_plate_mode** (mới) | – | 47/47 | |
| **fsdt_validation --quick** (mới) | – | 37/37 | Lần 1 hỏng 21/37 vì lỗi của chính chế độ nhanh: lưới chỉ tới 32 mà vẫn áp tiêu chí 0,5 % của lưới 64. Sửa thành lưới 16/32/64 rồi chạy lại. |
| **fsdt_e2e** (mới, gemma3) | – | 8/8 | |

**Không hỏng gì mới.**
- Router: 1440 câu cũ phân loại giống hệt router cũ.
- Các nhánh Analysis, Question và Design cho đúng các số như mốc.

