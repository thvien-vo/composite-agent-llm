"""
The comparison rule on REAL LLM texts (not written for the test): every design explanation saved by the design
benchmark runs (accepted texts and the texts the guardrail rejected), and the explanations in the demo logs.
Prints each sentence that contains a comparison word with the checker's verdict, so that a person can label them
(false alarms / misses). Labels of the autorun of 2026-12-09 are in deliverables/autorun_20261209/03_guardrail.md.
Run: venv\\Scripts\\python.exe tests\\guardrail\\real_texts.py [--out file.md]
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "python"))
from compare_check import _OP_RE, _SPLIT_RE, comparison_issues   # noqa: E402

FILES = sorted(glob.glob(os.path.join(ROOT, "deliverables", "benchmark", "design_benchmark_*.json"))
               + glob.glob(os.path.join(ROOT, "deliverables", "autorun_20261209", "baseline_llm", "benchmark_files",
                                        "design_benchmark_*.json")))


def texts():
    seen = set()
    for f in FILES:
        with open(f, encoding="utf-8") as fh:
            rows = json.load(fh)
        for r in rows:
            e = r.get("explanation") or {}
            sf = ((r.get("spec") or {}).get("safety_factor")) or 1.5
            cands = [(e.get("text"), e.get("source"))] + [(t, "rejected") for t in e.get("rejected") or []]
            for t, src in cands:
                if t and src != "prebuilt" and t not in seen:
                    seen.add(t)
                    yield os.path.basename(f), r["id"], src, t, sf


def main():
    lines = ["| file | id | text source | sentence with a comparison word | checker |", "|---|---|---|---|---|"]
    n_txt = n_sent = n_flag = 0
    for f, rid, src, t, sf in texts():
        n_txt += 1
        for sent in re.split(r"(?<=[.!?])\s+(?=[A-ZĐ])", t):
            if not (_OP_RE.search(sent) or _SPLIT_RE.search(sent)) or not re.search(r"\d", sent):
                continue
            n_sent += 1
            iss = comparison_issues(sent, threshold=sf)
            n_flag += bool(iss)
            lines.append(f"| {f.replace('design_benchmark_', '').replace('.json', '')} | {rid} | {src} | "
                         f"{sent.strip().replace('|', '/')} | {'FLAGGED: ' + '; '.join(iss) if iss else '-'} |")
    lines += ["", f"{n_txt} distinct LLM texts; {n_sent} sentences with a comparison word and a number; "
                  f"{n_flag} flagged."]
    out = "\n".join(lines)
    if "--out" in sys.argv:
        with open(sys.argv[sys.argv.index("--out") + 1], "w", encoding="utf-8") as fh:
            fh.write(out + "\n")
    print(out)


if __name__ == "__main__":
    main()
