"""Run the comparison-rule cases: count false alarms (a true sentence flagged) and misses (a false one not flagged).
Usage: python tests/guardrail/run_compare_cases.py [--out file.md]"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "python"))
sys.path.insert(0, HERE)
from compare_cases import CASES, PROBES  # noqa: E402
from compare_check import comparison_issues   # noqa: E402


def score(cases):
    rows, fa, miss = [], 0, 0
    for cid, sent, thr, exp in cases:
        iss = comparison_issues(sent, threshold=thr)
        flagged = bool(iss)
        ok = flagged == (exp == "wrong")
        if not ok and exp == "ok":
            fa += 1
        if not ok and exp == "wrong":
            miss += 1
        rows.append((cid, exp, "flagged" if flagged else "-", "PASS" if ok else "FAIL", sent, "; ".join(iss)))
    n_ok = sum(1 for c in cases if c[3] == "ok")
    n_bad = len(cases) - n_ok
    lines = ["| id | expected | checker | result | sentence | message |", "|---|---|---|---|---|---|"]
    lines += [f"| {a} | {b} | {c} | {d} | {e.replace('|', '/')} | {f.replace('|', '/')} |" for a, b, c, d, e, f in rows]
    lines.append("")
    lines.append(f"True sentences: {n_ok}, false alarms: {fa}. False sentences: {n_bad}, misses: {miss}.")
    return lines, fa, miss


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    lines, fa, miss = score(CASES)
    plines, pfa, pmiss = score(PROBES)
    lines = (["## Development set (written with the rule)", ""] + lines
             + ["", "## Probe sentences (written after the first version; the rule was then extended to cover them)",
                ""] + plines)
    fa, miss = fa + pfa, miss + pmiss
    out = "\n".join(lines)
    if "--out" in sys.argv:
        with open(sys.argv[sys.argv.index("--out") + 1], "w", encoding="utf-8") as f:
            f.write(out + "\n")
    print(out)
    print("ALL PASS" if fa == 0 and miss == 0 else f"FAILED: {fa} false alarm(s), {miss} miss(es)")
    return 0 if fa == 0 and miss == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
