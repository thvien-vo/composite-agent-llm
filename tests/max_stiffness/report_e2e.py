"""
Markdown tables of the end-to-end runs of the stiffest-laminate mode (run_e2e.py --out DIR): one table per backend
(e2e_hf.json = gpt-oss-120b, e2e_ollama.json = gemma3:4b), against stiffness_step2/results.csv.
Run: venv\\Scripts\\python.exe tests\\max_stiffness\\report_e2e.py DIR [--out file.md]
"""
import json
import math
import os
import sys

NAMES = {"hf": "gpt-oss-120b (Hugging Face, main model)", "ollama": "gemma3:4b (Ollama, offline fallback)"}


def fmt(x, nd=8):
    if x is None:
        return "–"
    if isinstance(x, float) and not math.isfinite(x):
        return "∞"
    return f"{x:.{nd}g}" if isinstance(x, float) else str(x)


def table(rows):
    out = ["| ca | yêu cầu | chế độ | N (nguồn) | chuỗi xếp lớp của Agent | λ 16×16 hoặc c (N/m) | đích results.csv | "
           "trùng chuỗi | chênh tương đối | λ đa thức p=16 | hệ số bền Python / MATLAB | so với QI cùng N (Agent / đích) | "
           "trạng thái | giải thích | thời gian tổng / tìm kiếm (s) | đúng |",
           "|" + "---|" * 16]
    for r in rows:
        ref = r.get("reference") or {}
        kind = r.get("kind")
        val = r.get("lambda_16x16") if kind == "lambda" else r.get("compliance")
        rval = (ref.get("lambda_16x16") if kind == "lambda" else ref.get("c")) if ref else None
        expl = r.get("explanation") or {}
        out.append(
            f"| {r['id']} | {r['text'].replace('|', '/')} | {r.get('mode', '–')} | {r.get('n', '–')} "
            f"({r.get('n_source', '–')}) | `{r.get('sequence', '–')}` | {fmt(val)} | "
            + (f"`{ref['sequence']}` {fmt(rval)}" if ref else "–") + " | "
            f"{r.get('same_sequence', '–')} | {fmt(r.get('rel_diff_objective'), 2)} | {fmt(r.get('lambda_poly16'), 7)} | "
            f"{fmt(r.get('strength_margin'), 6)} / {fmt(r.get('matlab_strength_margin'), 6)} | "
            + (f"{r['vs_qi_pct']:.1f} % / {ref.get('vs_qi_1dp', '–')} %" if r.get("vs_qi_pct") is not None else "–")
            + f" | {'proven' if r.get('proven') else r.get('status', '–')} | "
            f"{expl.get('source', '–')}{' (' + str(len(expl.get('first_issues') or [])) + ' lỗi lần 1)' if expl.get('first_issues') else ''} | "
            f"{r.get('total_s', '–')} / {r.get('search_s', '–')} | {'PASS' if r.get('correct') else 'FAIL'} |"
            + (f" {r['outcome'][:120]}" if r.get("outcome") and not r.get("correct") else ""))
    n_ok = sum(1 for r in rows if r.get("correct"))
    out += ["", f"**{n_ok}/{len(rows)} ca đúng.**"]
    return out


def main():
    d = sys.argv[1]
    lines = []
    for b in ("hf", "ollama"):
        p = os.path.join(d, f"e2e_{b}.json")
        if not os.path.exists(p):
            continue
        with open(p, encoding="utf-8") as f:
            rows = json.load(f)
        lines += [f"### {NAMES[b]}", ""] + table(rows) + [""]
    text = "\n".join(lines)
    if "--out" in sys.argv:
        with open(sys.argv[sys.argv.index("--out") + 1], "w", encoding="utf-8") as f:
            f.write(text + "\n")
    sys.stdout.reconfigure(encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
