"""
Markdown tables of the FSDT validation (fsdt_validation.json) and of the end-to-end runs (e2e_hf.json, e2e_ollama.json).
Run: venv\\Scripts\\python.exe tests\\fsdt\\report_fsdt.py DIR  (DIR holds the JSON files; writes DIR\\tables.md)
"""
import json
import os
import sys


def pct(x, d=3):
    return f"{100 * x:+.{d}f}"


def main(d):
    out = []
    v = json.load(open(os.path.join(d, "fsdt_validation.json"), encoding="utf-8"))
    out.append(f"## Validation: {v['n_checks'] - v['n_failed']}/{v['n_checks']} checks passed "
               f"({v['time_s']:.0f} s); material {v['material']}\n")
    out.append("### 1. Navier (this project) vs published FSDT values\n")
    out.append("| a/h | quantity | Navier | published | difference (%) |\n|---|---|---|---|---|")
    for r in v["published"]:
        out.append(f"| {r['a_h']} | {r['quantity']} | {abs(r['navier']):.4f} | {r['published']} | {pct(r['rel_diff'])} |")
    out.append("\n### 2. CS-DSG3 FEM vs Navier: error (%) per mesh (cells per side)\n")
    for load in ("sine", "uniform"):
        rows = [r for r in v["fem_vs_navier"] if r["load"] == load]
        out.append(f"\n**{'Sinusoidal' if load == 'sine' else 'Uniform'} load**\n")
        out.append("| a/h | mesh | unknowns | w̄ Navier | err w | err σxx | err σyy | err τxz |\n"
                   "|---|---|---|---|---|---|---|---|")
        for r in rows:
            out.append(f"| {r['a_h']} | {r['mesh']} | {r['n_dof']} | {r['navier_w']:.5f} | {pct(r['err_w'])} | "
                       f"{pct(r['err_sxx'])} | {pct(r['err_syy'])} | {pct(r['err_txz'])} |")
    out.append("\n### 3. Thin-plate limit (classical plate theory, project D matrix)\n")
    out.append("| a/h | Navier FSDT / CLT − 1 (%) | FEM 64 / CLT − 1 (%) | FEM 64 / Navier FSDT − 1 (%) |\n|---|---|---|---|")
    for r in v["clt_limit"]:
        if "rel_diff" in r:
            out.append(f"| {r['a_h']} | {pct(r['rel_diff'])} | {pct(r['fem_vs_clt']) if 'fem_vs_clt' in r else '–'} | "
                       f"{pct(r['fem_vs_navier']) if 'fem_vs_navier' in r else '–'} |")
    out.append("\nFEM without transverse shear (shear_scale 1e6) vs classical plate theory, mesh 64:\n")
    out.append("| a/h | load | error (%) |\n|---|---|---|")
    for r in v["clt_limit"]:
        if "err" in r:
            out.append(f"| {r['a_h']} | {r['load']} | {pct(r['err'])} |")
    out.append("\n### 4. Other laminates (uniform load)\n")
    out.append("| laminate | a/h | mesh | w (m) | vs Navier (%) | change from previous mesh (%) |\n|---|---|---|---|---|---|")
    for r in v["other"]:
        ch = r.get("change_from_previous_mesh")
        out.append(f"| {r['laminate']} | {r['a_h']} | {r['mesh']} | {r['fem_w']:.6e} | "
                   f"{pct(r['err_w']) if 'err_w' in r else '–'} | {'–' if ch is None else f'{100 * ch:.3f}'} |")
    for be in ("hf", "ollama"):
        p = os.path.join(d, f"e2e_{be}.json")
        if not os.path.exists(p):
            continue
        e = json.load(open(p, encoding="utf-8"))
        out.append(f"\n## End-to-end, {e['model']} ({be}): {e['n_pass']}/{e['n']} passed; HF calls {e['hf_calls']}\n")
        out.append("| id | lang | expected | got | values read | FEM check | w max (mm) | shear: increase over CLT / part of w (%) | FI | "
                   "explanation | time (s) | result |\n|---|---|---|---|---|---|---|---|---|---|---|---|")
        for r in e["rows"]:
            c = r.get("check") or {}
            chk = (f"{c['method']} {c['diff_pct']:+.3f} %" if c else "–")
            out.append(f"| {r['id']} | {r['lang']} | {r['expected_kind']} | {r.get('kind', '?')} | "
                       f"{('wrong: ' + ', '.join(r['read_wrong'])) if r.get('read_wrong') else ('all correct' if 'read' in r else '–')} | "
                       f"{chk} | {r['w_max_mm']:.4g} | {r['shear_pct']:.3g} / {r.get('shear_share_pct', float('nan')):.3g} | {r['fi']:.4g} | "
                       f"{r.get('explanation_source') or '–'} | {r['time_s']:.0f} | {'PASS' if r['pass'] else 'FAIL'} |"
                       if 'w_max_mm' in r else
                       f"| {r['id']} | {r['lang']} | {r['expected_kind']} | {r.get('kind', '?')} | – | – | – | – | – | – | "
                       f"{r['time_s']:.0f} | {'PASS' if r['pass'] else 'FAIL'} |")
    text = "\n".join(out) + "\n"
    with open(os.path.join(d, "tables.md"), "w", encoding="utf-8") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1])
