"""BEFORE / AFTER table of the RAG no-guess test (reads the saved answers of the two runs).
Usage: python tests/rag_no_guess/compare_runs.py before after [--out file.md]"""
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(os.path.dirname(HERE)), "deliverables", "autorun_20261209", "rag_no_guess")


def load(label):
    with open(os.path.join(OUT, f"{label}.jsonl"), encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def main():
    a, b = sys.argv[1], sys.argv[2]
    ra, rb = load(a), load(b)
    with open(os.path.join(HERE, "cases.json"), encoding="utf-8") as f:
        cases = json.load(f)
    lines = [f"| set | id | name | asked | {a}: runs correct | {b}: runs correct | {b}: source (LLM / retry / Python) |",
             "|---|---|---|---|---|---|---|"]
    tot = {}
    for s in ("A", "B"):
        for c in cases[s]:
            xa = [r for r in ra if r["id"] == c["id"]]
            xb = [r for r in rb if r["id"] == c["id"]]
            ka, kb = sum(r["ok"] for r in xa), sum(r["ok"] for r in xb)
            src = Counter(r.get("source") for r in xb)
            for lab, k, n in ((a, ka, len(xa)), (b, kb, len(xb))):
                t = tot.setdefault((s, lab), [0, 0])
                t[0] += k
                t[1] += n
            lines.append(f"| {s} | {c['id']} | {c['name']} | {c.get('col') or c.get('kind', '')} | {ka}/{len(xa)} | "
                         f"{kb}/{len(xb)} | {src.get('llm', 0)} / {src.get('llm-retry', 0)} / {src.get('prebuilt', 0)} |")
    lines.append("")
    for s, name in (("A", "names NOT in the database: 0 property numbers"),
                    ("B", "names IN the database: the table value, no wrong number")):
        ka, na = tot[(s, a)]
        kb, nb = tot[(s, b)]
        lines.append(f"- Set {s} ({name}): {a} {ka}/{na}, {b} {kb}/{nb}")
    out = "\n".join(lines)
    if "--out" in sys.argv:
        with open(sys.argv[sys.argv.index("--out") + 1], "w", encoding="utf-8") as f:
            f.write(out + "\n")
    print(out)


if __name__ == "__main__":
    main()
