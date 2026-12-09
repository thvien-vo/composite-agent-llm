"""
report_eval.py - tables of the graded runs (DIR/run_*_graded.json): success per branch with the 95 % Wilson interval,
per run and pooled; failure causes; requests that fail in every run / in some runs; explanation sources.
Run: venv\\Scripts\\python.exe tests\\agent_eval\\report_eval.py DIR [--out DIR/tables.md]
"""
import argparse
import glob
import json
import math
import os
from collections import Counter, defaultdict

GROUPS = ["analysis", "question", "design", "plate", "unclear", "hard"]


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def pct(k, n):
    lo, hi = wilson(k, n)
    return f"{k}/{n} = {100 * k / n:.1f} % [{100 * lo:.1f}; {100 * hi:.1f}]" if n else "–"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    runs = []
    for p in sorted(glob.glob(os.path.join(args.dir, "run_*_graded.json"))):
        with open(p, encoding="utf-8") as f:
            g = json.load(f)
        name = os.path.basename(p).replace("_graded.json", "").replace("run_", "")
        runs.append((name, g))
    out = ["# Agent success-rate benchmark: results", "",
           "Cells: correct/total = rate [95 % Wilson interval]. Pooled = all runs of one model together (the repeated "
           "runs of the same request are not independent: the pooled interval is only indicative).", ""]
    models = defaultdict(list)
    for name, g in runs:
        models[name.split("_")[0]].append((name, g))
    header = "| branch | " + " | ".join(n for n, _ in runs) + " | " + " | ".join(f"{m} pooled" for m in models) + " |"
    out += [header, "|" + "---|" * (1 + len(runs) + len(models))]
    for grp in GROUPS + ["all"]:
        cells = []
        for _, g in runs:
            rows = [r for r in g["rows"] if grp == "all" or r["group"] == grp]
            cells.append(pct(sum(r["correct"] for r in rows), len(rows)))
        for m, lst in models.items():
            rows = [r for _, g in lst for r in g["rows"] if grp == "all" or r["group"] == grp]
            cells.append(pct(sum(r["correct"] for r in rows), len(rows)))
        out.append(f"| {grp} | " + " | ".join(cells) + " |")
    # by expected route (the unclear and hard groups contain several routes)
    out += ["", "## By expected route (all groups)", "",
            "| expected route | " + " | ".join(n for n, _ in runs) + " |", "|" + "---|" * (1 + len(runs))]
    for route in ["analysis", "question", "design", "plate", "refuse"]:
        cells = []
        for _, g in runs:
            rows = [r for r in g["rows"] if r["route_expected"] == route]
            cells.append(pct(sum(r["correct"] for r in rows), len(rows)))
        out.append(f"| {route} | " + " | ".join(cells) + " |")
    # criteria
    out += ["", "## Criteria that fail (number of requests)", "",
            "| run | C1 route | C2 reading | C3 values | C4 conclusion | C5 no invented number | C6 refusal message |",
            "|---|---|---|---|---|---|---|"]
    for name, g in runs:
        c = Counter(k for r in g["rows"] for k, v in r["criteria"].items() if v is False)
        out.append(f"| {name} | " + " | ".join(str(c.get(k, 0)) for k in ("C1", "C2", "C3", "C4", "C5", "C6")) + " |")
    out += ["", "## Failure causes", "", "| run | " + " | ".join(["router", "reading", "computation", "explanation",
                                                                     "guardrail", "refusal message", "crash",
                                                                     "other"]) + " |", "|" + "---|" * 9]
    for name, g in runs:
        c = Counter()
        for r in g["rows"]:
            if r["correct"]:
                continue
            cause = r.get("cause") or "other"
            key = next((k for k in ("router", "reading", "computation", "explanation", "guardrail", "refusal message",
                                    "crash") if cause.startswith(k)), "other")
            c[key] += 1
        out.append(f"| {name} | " + " | ".join(str(c.get(k, 0)) for k in ("router", "reading", "computation",
                                                                            "explanation", "guardrail",
                                                                            "refusal message", "crash", "other"))
                   + " |")
    out += ["", "## Explanation shown (requests with an explanation)", "", "| run | llm | llm-retry | prebuilt |",
            "|---|---|---|---|"]
    for name, g in runs:
        c = Counter(r.get("explanation_source") for r in g["rows"] if r.get("explanation_source"))
        out.append(f"| {name} | {c.get('llm', 0)} | {c.get('llm-retry', 0)} | {c.get('prebuilt', 0)} |")
    # per request
    ids = [r["id"] for r in runs[0][1]["rows"]] if runs else []
    out += ["", "## Requests that fail at least once", "",
            "| id | group | " + " | ".join(n for n, _ in runs) + " | cause / details (first failing run) |",
            "|---|---|" + "---|" * len(runs) + "---|"]
    for cid in ids:
        res = [next((r for r in g["rows"] if r["id"] == cid), None) for _, g in runs]
        if all(r is None or r["correct"] for r in res):
            continue
        first = next(r for r in res if r is not None and not r["correct"])
        det = "; ".join(first["details"])[:300].replace("|", "/")
        out.append(f"| {cid} | {first['group']} | " + " | ".join("–" if r is None else ("ok" if r["correct"] else
                                                                                         "FAIL") for r in res)
                   + f" | {first.get('cause')}: {det} |")
    text = "\n".join(out) + "\n"
    dst = args.out or os.path.join(args.dir, "tables.md")
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
