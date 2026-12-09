# Mốc ban đầu (trước mọi sửa đổi của đợt autorun 2026-12-09)

Mã: commit `eb05e41` (nhánh `autorun-20261209`) + seed Ollama cố định (commit `34c2c94`, chỉ thêm `seed = 42`).
LLM: Ollama `gemma3:4b`, temperature 0, seed 42, `num_ctx` 8192; embedding `nomic-embed-text`. Hugging Face (gpt-oss-120b)
hết credit (402) → không dùng trong mốc. Chạy bằng `tests/run_checks.py`, mỗi lúc 1 tiến trình.

## 1. Kiểm thử không dùng LLM + 2 ví dụ demo (11:57, `baseline/summary.md`)

| bước | exit | kết quả | thời gian (s) |
|---|---|---|---|
| test_checks.py | 0 | ALL PASS | 3.5 |
| test_explain_checks.py | 0 | ALL PASS | 3.9 |
| test_design_checks.py | 0 | ALL PASS | 33.8 |
| test_ml.py | 0 | chạy được (in giá trị, không có PASS/FAIL) | 3.9 |
| demo.py (tham chiếu, không LLM) | 0 | PASS | 10.7 |
| pytest `optimization.run_tests` | 0 | 154 passed | 384.4 |
| Demo Analysis (main.py, gemma3) | 0 | xem dưới | 70.1 |
| Demo Design (design.py, gemma3) | 0 | xem dưới | 20.4 |

**Demo Analysis** — "T300/5208 laminate [0/45/-45/90]s, 0.125 mm plies, Nx = 100 N/mm.":
T300/5208 giá trị đo (Tsai & Hahn 1980); ABD(1,1) = 7.637e7 N/m; FI lớn nhất 0.3405 (lớp 4 và 5, 90°, σ2 kéo 13.62 MPa
so với Yt = 40 MPa); hệ số an toàn 1/FI = 2.937; SAFE. Lời giải thích của LLM qua guardrail sau 1 lần thử lại.

**Demo Design** — "Design the lightest IM7/8552 laminate for a shear load Nxy = 40 kN/m.":
`[-45/45_2/-45/45/-45_2/45/90/0_2/90]s`, 24 lớp, proven optimum, MATLAB kiểm tra lại PASS, lời giải thích của LLM.

## 2. Benchmark có LLM (12:00–12:19, `baseline_llm/summary.md`, file gốc trong `baseline_llm/benchmark_files/`)

| benchmark | kết quả | thời gian (s) |
|---|---|---|
| benchmark_llm.py --set old28 (đọc yêu cầu Analysis, có Python kiểm tra) | 28/28 | 109.8 |
| benchmark_llm.py --set new | 16/16 | 48.5 |
| benchmark_rag.py --set dev | 12/12 | 41.8 |
| benchmark_rag.py --set holdout | 6/6 | 37.5 |
| benchmark_design.py --explain (21 đề: 15 thiết kế, 6 phải từ chối) | 21/21 đúng hoàn toàn; giải thích LLM / sau 1 lần thử lại / dựng sẵn = 14 / 0 / 1 | 296.7 |

Ghi chú benchmark design: DS15 ("stiffest") đang được tính là ĐÚNG vì hệ thống TỪ CHỐI (mục tiêu chưa hỗ trợ). Sau
Việc 4 câu này sẽ được thiết kế thật, nên mong đợi của DS15 phải đổi (ghi lại trong báo cáo Việc 4).

## 3. Lỗi đã biết từ trước (chưa sửa ở mốc này)

- RAG: "T3000/5208" (không có trong cơ sở dữ liệu) → gemma3 trả "E1 = 181 GPa" của T300/5208
  (`logs/demo_20261120_235853.log`). Nguyên nhân xem `02_rag_no_guess.md`.
- Giải thích Design: "the safety margin is 1.6988, which is less than the required safety factor of 1.5" lọt qua
  guardrail (`deliverables/demo_log_backup_offline.txt:256`).

## 4. Điều kiện máy

RAM 16 GB; khi gemma3 đang nạp, `llama-server` giữ khoảng 2–7.5 GB, RAM trống thường còn 0.2–3 GB (dưới ngưỡng 4 GB
của quy tắc). Quyết định: chỉ 1 tiến trình nặng mỗi lúc, chờ khi RAM trống < 1.5 GB (xem PROGRESS_LOG 11:46).
