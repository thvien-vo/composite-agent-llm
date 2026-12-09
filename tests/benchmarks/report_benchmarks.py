"""
Markdown tables of tests/benchmarks/run_benchmarks.py results (benchmarks.json).
Run: venv\\Scripts\\python.exe tests\\benchmarks\\report_benchmarks.py DIR\\benchmarks.json [--out file.md]
"""
import json
import sys


def pct(x, nd=5):
    return "–" if x is None else f"{100 * x:+.{nd}f} %"


def f2(x):
    return "–" if x is None else f"{x:.2f}"


def main():
    with open(sys.argv[1], encoding="utf-8") as fh:
        r = json.load(fh)
    L = []
    L += ["### A + D. Thiết kế công bố, tính lại bằng mô hình của bài gốc (công thức kín, m, n ≤ 5) và bằng Ritz "
          "đầy đủ của dự án", "",
          "| bài | nguồn | chuỗi (ký hiệu dự án) | λ_b dự án / in | λ_cs dự án / in | λ_cr dự án / in | chênh | "
          "D16/D11, D26/D22 | λ_b Ritz 16 (có D16, D26) | Ritz − công thức kín |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for x in r["published_designs"]:
        diffs = [x.get(f"rel_diff_{k}") for k in ("lambda_b", "lambda_cs", "lambda_cr")]
        diffs = [d for d in diffs if d is not None]
        pb, pc, pcr = x.get("printed_lambda_b"), x.get("printed_lambda_cs"), x.get("printed_lambda_cr")
        L.append(f"| {x['case']} | {x['label'].split(' ', 1)[1]} | `{x['notation']}` | {f2(x['lambda_b'])} / "
                 f"{pb if pb is not None else '–'} | {f2(x['lambda_cs'])} / {pc if pc is not None else '–'} | "
                 f"{f2(x['lambda_cr'])} / {pcr if pcr is not None else '–'} | "
                 f"{', '.join(pct(d) for d in diffs) or '–'} | {x['D16_over_D11']:.4f}, {x['D26_over_D22']:.4f} | "
                 f"{f2(x['lambda_b_ritz16'])} | {x['ritz_vs_closed_form_pct']:+.3f} % |")
    L += ["", "### B. Tối ưu chính xác (vét cạn toàn bộ không gian) so với giá trị công bố tốt nhất", "",
          "| bài | không gian / hợp lệ | λ* dự án (lb/in) | số tối ưu | chuỗi tối ưu (một trong số đó) | "
          "công bố tốt nhất | chênh | λ_b Ritz 16 của chuỗi tối ưu | λ_cr Ritz 16 | thời gian (s) |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for x in r["exact_optima"]:
        o = x["opt_ritz"]
        L.append(f"| {x['case']} | {x['design_space']:,} / {x['valid_designs']:,} | {x['lambda_opt']:.4f} | "
                 f"{x['n_optima']} | `{x['design_opt']}` | {x['published_best']} ({x['published_ref']}) | "
                 f"{pct(x['rel_diff_vs_published'])} | {f2(o['lambda_b_ritz16'])} | {f2(o['lambda_cr_ritz16'])} | "
                 f"{x['time_s']:.1f} |")
    L += ["", "### C. Bài khối lượng nhỏ nhất (luận án Chương 4 = Le Riche & Haftka 1995)", "",
          "| load case | Nx, Ny (lb/in) | số lớp ít nhất (dự án / bài) | λ_cr tối ưu 48 lớp (dự án) | thiết kế Bảng "
          "4.2 | λ_cr của thiết kế Bảng 4.2 (mô hình dự án) | trùng chuỗi | tốt nhất 44 / 48 / 52 lớp (dự án) | "
          "thời gian (s) |", "|---|---|---|---|---|---|---|---|---|"]
    for x in r["min_thickness"]:
        b = x["best_per_n"]
        L.append(f"| {x['case']} | {x['Nx_lbin']:g}, {x['Ny_lbin']:g} | {x['n_opt']} / 48 | {x['lambda_opt']:.6f} "
                 f"(`{x['design_opt']}`) | `{x['table_4_2_design']}` | {x['table_4_2_lambda_cr_ours']:.6f} | "
                 f"{'có' if x['same_sequence'] else 'không (cùng λ_cr: tối ưu khác)' if x['table_design_is_optimum'] else 'không'} | "
                 f"{b.get('44', b.get(44)):.4f} / {b.get('48', b.get(48)):.4f} / {b.get('52', b.get(52)):.4f} | "
                 f"{x['time_s']:.1f} |")
    if r.get("ritz_rerank"):
        L += ["", "### E. Xếp hạng lại bằng Ritz đầy đủ (có D16, D26) các thiết kế trong dải 1 % của tối ưu "
              "công thức kín (48 lớp)", "",
              "| bài | thiết kế hợp lệ | trong dải 1 % | tốt nhất theo Ritz | λ_cr Ritz 8 / 16 | tối ưu công thức kín | "
              "λ_cr Ritz 8 của tối ưu công thức kín | cùng thiết kế | Ritz − công thức kín trong dải (min … max) |",
              "|---|---|---|---|---|---|---|---|---|"]
        for x in r["ritz_rerank"]:
            L.append(f"| {x['case']} | {x['valid_designs']:,} | {x['designs_in_band']} | `{x['best_ritz_design']}` | "
                     f"{x['best_ritz8_lambda_cr']:.4f} / {x['best_ritz16_lambda_cr']:.4f} | "
                     f"`{x['closed_form_optimum_design']}` | {x['closed_form_optimum_ritz8_lambda_cr']:.4f} | "
                     f"{'có' if x['same_design'] else 'KHÔNG'} | {x['min_ritz_minus_closed_form_pct']:+.3f} % … "
                     f"{x['max_ritz_minus_closed_form_pct']:+.3f} % |")
    if r.get("ga"):
        L += ["", "### F. GA của dự án (20 seed, 6000 phân tích mỗi lượt)", "",
              "| bài | mục tiêu | GA: trúng tối ưu / trong 0,1 % | GA + LS: trúng tối ưu / trong 0,1 % | "
              "số phân tích TB tới tối ưu (GA / GA + LS) |", "|---|---|---|---|---|"]
        for x in r["ga"]:
            def ev(k):
                v = x.get(k)
                return "–" if v is None else f"{v:.0f}"
            L.append(f"| {x['case']} | {x['objective']} | {x['ga_exact_hits']}/{x['ga_runs']} / "
                     f"{x['ga_practical_hits']}/{x['ga_runs']} | {x['ga_ls_exact_hits']}/{x['ga_ls_runs']} / "
                     f"{x['ga_ls_practical_hits']}/{x['ga_ls_runs']} | {ev('ga_evals_to_exact_mean')} / "
                     f"{ev('ga_ls_evals_to_exact_mean')} |")
    L += ["", f"**Kiểm tra: {r['n_checks'] - r['n_failed']}/{r['n_checks']} đạt** (thời gian chạy {r['time_s']:.0f} s)."]
    text = "\n".join(L)
    if "--out" in sys.argv:
        with open(sys.argv[sys.argv.index("--out") + 1], "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    sys.stdout.reconfigure(encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
