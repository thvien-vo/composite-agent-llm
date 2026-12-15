r"""Design benchmark with gpt-oss-120b (Hugging Face), each request once, with a record of every LLM call: whether the
JSON schema was sent, and whether the reply was valid JSON (task 4a: after a cut or invalid reply the one retry of the
reading goes without the schema). Stops before a request when the HF calls of the task could pass the budget.

  venv\Scripts\python.exe deliverables\eval_v2\run_design_hf.py [--budget 50] [--ids DS1,DS2]

Writes deliverables/eval_v2/design_gptoss/: rows.jsonl (one row per request, resumable: requests already there are
skipped), calls.jsonl (one line per LLM call), report.md (benchmark_design.report + the calls table).
"""
import argparse
import contextlib
import io
import json
import os
import sys
import time
import types

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PYDIR = os.path.join(ROOT, "python")
OUT = os.path.join(ROOT, "deliverables", "eval_v2", "design_gptoss")
HF_LOG = os.path.join(ROOT, "logs", "hf_calls.log")
MAX_CALLS_PER_CASE = 6     # router confirmation + 2 readings, each possibly sent to a second provider


def hf_lines():
    with open(HF_LOG, encoding="utf-8") as f:
        return sum(1 for _ in f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget", type=int, default=50)
    ap.add_argument("--start", type=int, default=None, help="lines of logs/hf_calls.log before the task")
    ap.add_argument("--ids", default="")
    a = ap.parse_args()
    os.chdir(PYDIR)
    sys.path.insert(0, PYDIR)
    import benchmark_design
    import design
    import design_cases
    import design_modes
    import llm
    import router

    os.makedirs(OUT, exist_ok=True)
    state_path = os.path.join(OUT, "start.json")
    if os.path.exists(state_path):
        start = json.load(open(state_path, encoding="utf-8"))["hf_lines_before"]
    else:
        start = a.start if a.start is not None else hf_lines()
        json.dump({"hf_lines_before": start}, open(state_path, "w", encoding="utf-8"))
    rows_path, calls_path = os.path.join(OUT, "rows.jsonl"), os.path.join(OUT, "calls.jsonl")
    done = set()
    if os.path.exists(rows_path):
        done = {json.loads(x)["id"] for x in open(rows_path, encoding="utf-8") if x.strip()}

    names = {id(design.DESIGN_SCHEMA): "design", id(design_modes.SCHEMA): "design_modes",
             id(router.CONFIRM_SCHEMA): "router"}
    current = {"id": None}
    real_ask = llm.ask_llm

    def ask(prompt, json_schema=None, backend=None):
        n0, t0 = hf_lines(), time.time()
        rec = {"id": current["id"], "schema": None if json_schema is None else names.get(id(json_schema), "other"),
               "retry_prompt": "previous answer was not valid JSON" in prompt}
        try:
            text = real_ask(prompt, json_schema=json_schema, backend=backend)
        except Exception as e:
            rec.update(error=f"{type(e).__name__}: {str(e)[:300]}", hf_calls=hf_lines() - n0)
            with open(calls_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            raise
        try:
            llm._extract_json(text)
            valid = True
        except ValueError:
            valid = False
        rec.update(valid_json=valid, chars=len(text), stripped_chars=len(text.strip()), hf_calls=hf_lines() - n0,
                   provider=(llm.LAST_HF or {}).get("provider"), finish=(llm.LAST_HF or {}).get("finish_reason"),
                   seconds=round(time.time() - t0, 1), head=None if valid else text.strip()[:300])
        with open(calls_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return text

    llm.ask_llm = ask
    only = set(a.ids.split(",")) if a.ids else None
    stopped = None
    for name, text, exp in design_cases.CASES:
        cid = name.split()[0]
        if (only and cid not in only) or cid in done:
            continue
        used = hf_lines() - start
        if used + MAX_CALLS_PER_CASE > a.budget:
            stopped = f"stopped before {cid}: {used} HF calls used, budget {a.budget}"
            print(stopped, flush=True)
            break
        current["id"] = cid
        design.LAST_DESIGN = {}
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                row = benchmark_design.run_case(name, text, exp, "hf", False, "en")
        except Exception as err:
            row = {"id": cid, "name": name, "outcome": "ERROR", "correct": False,
                   "error": f"{type(err).__name__}: {err}"}
        row["attempts"] = (design.LAST_DESIGN or {}).get("attempts")
        row["hf_calls_after"] = hf_lines() - start
        with open(rows_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
        print(f"{cid:5} {row.get('class', ''):9} {row['outcome']:12} correct={row['correct']} "
              f"HF calls so far {row['hf_calls_after']}", flush=True)

    rows = [json.loads(x) for x in open(rows_path, encoding="utf-8") if x.strip()]
    calls = [json.loads(x) for x in open(calls_path, encoding="utf-8") if x.strip()] if os.path.exists(calls_path) else []
    md = benchmark_design.report(rows, types.SimpleNamespace(backend="hf", explain=False, lang="en"))
    reads = [c for c in calls if c["schema"] in ("design", "design_modes") or c.get("retry_prompt")]
    first_bad = [c for c in reads if c["schema"] is not None and not c.get("valid_json")]
    retries = [c for c in reads if c.get("retry_prompt")]
    md = [md, "", "## Readings of the request (task 4a)", "",
          f"- HF calls of this run: {hf_lines() - start} (budget {a.budget})" + (f"; {stopped}" if stopped else ""),
          f"- readings: {len(reads)}; first reading not valid JSON (cut or broken): {len(first_bad)} "
          f"({', '.join(c['id'] for c in first_bad) or '-'})",
          f"- retries: {len(retries)}, sent without the JSON schema: "
          f"{sum(1 for c in retries if c['schema'] is None)}, valid JSON: "
          f"{sum(1 for c in retries if c.get('valid_json'))}", "",
          "| id | call | schema | valid JSON | chars (stripped) | finish | provider | HF calls |",
          "|---|---|---|---|---|---|---|---|"]
    for c in calls:
        what = "router" if c["schema"] == "router" else ("retry" if c.get("retry_prompt") else "reading")
        md.append(f"| {c['id']} | {what} | {c['schema'] or 'none'} | {c.get('valid_json', c.get('error', ''))} | "
                  f"{c.get('chars', '')} ({c.get('stripped_chars', '')}) | {c.get('finish', '')} | "
                  f"{c.get('provider', '')} | {c.get('hf_calls', '')} |")
    with open(os.path.join(OUT, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md[-(len(calls) + 8):]))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
