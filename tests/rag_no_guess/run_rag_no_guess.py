r"""
run_rag_no_guess.py - run the RAG 'no exact name, no number' test (tests/rag_no_guess/cases.json) through
python/rag.py answer() with Ollama gemma3:4b (temperature 0, seed 42), each question --repeat times.

  ..\venv\Scripts\python.exe tests\rag_no_guess\run_rag_no_guess.py --label before --repeat 3
  ..\venv\Scripts\python.exe tests\rag_no_guess\run_rag_no_guess.py --label after --repeat 3 [--reuse]

Writes deliverables/autorun_20261209/rag_no_guess/<label>.jsonl (one line per answer, resumable with --reuse) and
<label>.md (table); --out <folder> writes them elsewhere. Scoring: tests/rag_no_guess/score.py (independent of the
checks in rag.py). The data set is the one of python/dataset.py (COMPOSITE_DATA); the cases marked "data": "v2"
are skipped with COMPOSITE_DATA=v1.
"""
import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "python"))
# --rag-dir <folder>: import rag.py from that folder first (used for the 'before' run with a frozen copy of the
# original rag.py, git eb05e41, next to the same CSV; llm.py and the rest come from python/)
if "--rag-dir" in sys.argv:
    sys.path.insert(0, os.path.abspath(sys.argv[sys.argv.index("--rag-dir") + 1]))
sys.path.insert(0, HERE)
os.environ.setdefault("LLM_BACKEND", "ollama")
os.environ.setdefault("LLM_SEED", "42")

import score  # noqa: E402

OUT = os.path.join(ROOT, "deliverables", "autorun_20261209", "rag_no_guess")
if "--out" in sys.argv:
    OUT = os.path.abspath(sys.argv[sys.argv.index("--out") + 1])


def cases_for_data(cases):
    """The cases of the data set in use: the cases marked "data": "v2" need data v2."""
    import dataset
    return {k: ([c for c in v if dataset.V2 or c.get("data") != "v2"] if k in ("A", "B") else v)
            for k, v in cases.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--repeat", type=int, default=3)
    ap.add_argument("--reuse", action="store_true")
    ap.add_argument("--ids", default="")
    ap.add_argument("--rag-dir", default="")
    ap.add_argument("--out", default="", help="folder of the .jsonl / .md files (default: " + OUT + ")")
    ap.add_argument("--rescore", action="store_true", help="score the saved answers again (no LLM call)")
    ap.add_argument("--backend", default="ollama", choices=["ollama", "hf"],
                    help="hf = gpt-oss-120b through Hugging Face (added 09/12/2026 for the two-model runs); the model "
                         "actually used is saved per answer (field backend_used)")
    args = ap.parse_args()
    if args.rescore:
        return rescore(args.label)
    import llm
    import rag
    print(f"rag module: {rag.__file__}", flush=True)
    llm.BACKEND = args.backend
    with open(os.path.join(HERE, "cases.json"), encoding="utf-8") as f:
        cases = cases_for_data(json.load(f))
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"{args.label}.jsonl")
    done = {}
    if args.reuse and os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                done[(r["id"], r["rep"])] = r
    else:
        open(path, "w").close()
    want = set(args.ids.split(",")) if args.ids else None
    rows = list(done.values())
    for set_name in ("A", "B"):
        for case in cases[set_name]:
            if want and case["id"] not in want:
                continue
            for rep in range(args.repeat):
                if (case["id"], rep) in done:
                    continue
                t0 = time.time()
                try:
                    res = rag.answer(case["q"], backend=args.backend, show_context=False)
                    ans, err = res["answer"], None
                    extra = {"source": res.get("source"), "backend_used": res.get("backend", llm.LAST_BACKEND),
                             "hits": [h["material"] for h in res["hits"]],
                             "fact": res["fact"][0] if res.get("fact") else None,
                             "first_issues": res.get("citation_issues"),
                             "guardrail_suspicious": res.get("suspicious_numbers")}
                except Exception as e:
                    ans, err, extra = "", f"{type(e).__name__}: {str(e)[:200]}", {}
                sc = score.score_A(case, ans) if set_name == "A" else score.score_B(case, ans)
                r = {"set": set_name, "id": case["id"], "rep": rep, "q": case["q"], "name": case["name"],
                     "answer": ans, "error": err, "seconds": round(time.time() - t0, 1), **extra, **sc}
                rows.append(r)
                with open(path, "a", encoding="utf-8") as f:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
                print(f"{case['id']:4} rep{rep} {'OK  ' if sc['ok'] else 'FAIL'} {r['seconds']:5.1f}s "
                      f"src={extra.get('source')} nums={sc.get('property_numbers')} | {ans[:160]!r}", flush=True)
    write_md(args.label, rows, cases)


def rescore(label):
    """Score the saved answers of <label>.jsonl again with the current score.py (same scorer for before / after)."""
    with open(os.path.join(HERE, "cases.json"), encoding="utf-8") as f:
        cases = cases_for_data(json.load(f))
    by_id = {c["id"]: (k, c) for k in ("A", "B") for c in cases[k]}
    path = os.path.join(OUT, f"{label}.jsonl")
    with open(path, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    for r in rows:
        k, c = by_id[r["id"]]
        for key in [x for x in list(r) if x in ("ok", "property_numbers", "wrong_numbers", "expected",
                                                  "value_found")]:
            del r[key]
        r.update(score.score_A(c, r["answer"]) if k == "A" else score.score_B(c, r["answer"]))
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    write_md(label, rows, cases)
    print(f"rescored {len(rows)} answers of {label}")


def write_md(label, rows, cases):
    used = sorted({str(r.get("backend_used")) for r in rows if r.get("backend_used")})
    model = ("Model actually used: " + ", ".join(used) + "." if used else
             "Model gemma3:4b (Ollama), temperature 0, seed 42.")
    lines = [f"# RAG no-guess test - {label}", "",
             f"{model} Scoring: tests/rag_no_guess/score.py.", "",
             "| set | id | name | runs correct | answer source (LLM / retry / Python) | property numbers in the answer (run 1) | answer (run 1) |",
             "|---|---|---|---|---|---|---|"]
    tot = {"A": [0, 0], "B": [0, 0]}
    for set_name in ("A", "B"):
        for case in cases[set_name]:
            rs = sorted([r for r in rows if r["id"] == case["id"]], key=lambda r: r["rep"])
            if not rs:
                continue
            ok = sum(r["ok"] for r in rs)
            tot[set_name][0] += ok
            tot[set_name][1] += len(rs)
            src = "/".join(str(r.get("source")) for r in rs)
            a = rs[0]["answer"].replace("\n", " ").replace("|", "\\|")
            lines.append(f"| {set_name} | {case['id']} | {case['name']} | {ok}/{len(rs)} | {src} | "
                         f"{', '.join(rs[0].get('property_numbers') or []) or '-'} | {a[:220]} |")
    lines += ["", f"**Set A (name not in the database, 0 property numbers required): {tot['A'][0]}/{tot['A'][1]} "
                  f"answers correct.**",
              f"**Set B (name in the database, table value required): {tot['B'][0]}/{tot['B'][1]} answers correct.**"]
    with open(os.path.join(OUT, f"{label}.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines[-2:]))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
