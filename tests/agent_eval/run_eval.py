"""
run_eval.py - runs the agent on every request of cases.py the way the demo does ("a = let the program decide":
router.classify, then the branch) and saves everything the grading needs (grade.py). The agent's code is not changed;
the only additions are wrappers that RECORD the LLM calls (prompt, reply, backend, stage "read" / "explain").

Run:  venv\\Scripts\\python.exe tests\\agent_eval\\run_eval.py --backend ollama --run 1 [--ids A01,Q02] [--out DIR]
      --backend hf : gpt-oss-120b (Hugging Face). A 402 / 429 error stops the run (the requests done are kept).
Output: DIR/run_<backend>_<run>.json (+ the console log if redirected).
"""
import argparse
import contextlib
import io
import json
import os
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "python"))
sys.path.insert(0, HERE)

import importlib  # noqa: E402

CALLS = []
STAGE = {"now": "read"}


def install_recorders():
    """Wrap llm.ask_llm (and the copy imported by rag.py) and the explanation functions, to record the calls."""
    import design
    import llm
    import main as agent
    import plate
    import rag
    original = llm.ask_llm

    def recorded(prompt, json_schema=None, backend=None):
        t0 = time.time()
        try:
            reply = original(prompt, json_schema=json_schema, backend=backend)
        except Exception as e:
            CALLS.append({"stage": STAGE["now"], "backend": None, "prompt": prompt, "reply": None,
                          "error": f"{type(e).__name__}: {e}", "seconds": round(time.time() - t0, 1)})
            raise
        CALLS.append({"stage": STAGE["now"], "backend": llm.LAST_BACKEND, "prompt": prompt, "reply": reply,
                      "seconds": round(time.time() - t0, 1)})
        return reply

    llm.ask_llm = recorded
    rag.ask_llm = recorded

    def staged(fn):
        def wrapper(*a, **k):
            STAGE["now"] = "explain"
            return fn(*a, **k)
        return wrapper

    agent.explain_checked = staged(agent.explain_checked)
    design.explain_design = staged(design.explain_design)
    plate.explain_checked = staged(plate.explain_checked)


def free_ram_gb():
    import ctypes

    class MS(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
    m = MS()
    m.dwLength = ctypes.sizeof(MS)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.ullAvailPhys / 2 ** 30


def ram_guard(log, limit=4.0):
    """Free RAM below `limit` GB (rule of the autorun): unload the Ollama model (its server grows during long runs,
    13 GB on 09/12/2026), then wait until the RAM is back; every event is logged. The model is loaded again by the
    next request (temperature 0, fixed seed: same answers)."""
    import urllib.request
    free = free_ram_gb()
    if free >= limit:
        return
    log.append(f"{time.strftime('%H:%M:%S')} free RAM {free:.1f} GB < {limit} GB: unloading gemma3:4b")
    print(log[-1], flush=True)
    try:
        req = urllib.request.Request("http://localhost:11434/api/generate", method="POST",
                                     data=json.dumps({"model": "gemma3:4b", "keep_alive": 0}).encode())
        urllib.request.urlopen(req, timeout=60).read()
    except Exception as e:
        log.append(f"  unload failed: {e}")
    for _ in range(120):
        time.sleep(5)
        free = free_ram_gb()
        if free >= limit:
            break
    log.append(f"{time.strftime('%H:%M:%S')} free RAM {free:.1f} GB -> continue")
    print(log[-1], flush=True)


def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def run_case(cid, group, lang, text, exp, backend):
    import design
    import llm
    import main as agent
    import plate
    import rag
    import router
    CALLS.clear()
    STAGE["now"] = "read"
    row = {"id": cid, "group": group, "lang": lang, "text": text, "expected_route": exp["route"]}
    t0 = time.time()
    buf = io.StringIO()
    stage = "router"
    try:
        with contextlib.redirect_stdout(buf):
            kind, why = router.classify(text, backend=backend)
            row["route"], row["route_reason"] = kind, why
            stage = "reading"
            if kind == "analysis":
                out = agent.main(text, backend=backend, lang=lang)
                p, s = out["problem"], out["summary"]
                row["read"] = {"material": p.material, "row": getattr(p, "material_name", "") or "",
                               "angles": [x.angle for x in p.plies], "thickness": [x.thickness for x in p.plies],
                               "loads": p.loads.model_dump()}
                row["result"] = {"max_failure_index": s["max_failure_index"], "critical_ply": s["critical_ply"],
                                 "critical_plies": s["plies_with_same_max_index"], "safe": bool(s["safe"])}
                info = out.get("explanation") or {}
                row["answer"], row["explanation_source"] = out["answer"], info.get("source")
                row["guardrail_first"] = info.get("first_issues")
                row["guardrail_recheck"] = (llm.explanation_issues(out["answer"], p, out["result"], out["material"])
                                            if out["answer"] else None)
            elif kind == "question":
                STAGE["now"] = "explain"
                res = rag.answer(text, backend=backend, show_context=True)
                row["answer"], row["explanation_source"] = res["answer"], res["source"]
                row["guardrail_first"] = res["citation_issues"]
                row["guardrail_recheck"] = ([f"'{x}' is not in the context" for x in res["suspicious_numbers"]]
                                            + list(res["property_issues"] or []))
                row["read"] = {"exact_materials": res["exact_materials"], "asked_name": res["asked_name"],
                               "value_rows": list(res["value_rows"] or []), "ranking": bool(res["ranking"])}
                row["context"] = res["context"]
            elif kind == "design":
                out = design.main(text, backend=backend, lang=lang)
                sp, r = out["spec"], out["result"]
                row["read"] = {k: v for k, v in design.asdict(sp).items() if isinstance(v, (int, float, str, bool,
                                                                                            dict, list, type(None)))}
                row["result"] = {"notation": r["notation"], "n": r["n_plies"], "margin": r["margin"],
                                 "feasible": r.get("feasible"), "status": r["search"]["status"],
                                 "proven": r["search"]["proven"], "matlab_pass": (r.get("matlab") or {}).get("pass"),
                                 "objective": sp.objective}
                info = out.get("explanation") or {}
                row["answer"], row["explanation_source"] = out["answer"], info.get("source")
                row["guardrail_first"] = info.get("first_issues")
                row["guardrail_recheck"] = design.design_explanation_issues(out["answer"], r) if out["answer"] else None
            elif kind == "plate":
                out = plate.main(text, backend=backend, lang=lang)
                sp, r = out["spec"], out["result"]
                row["read"] = {"material": sp["problem"].material, "row": sp["problem"].material_name or "",
                               "angles": sp["angles"], "thickness": sp["thicknesses"], "a": sp["a"], "b": sp["b"],
                               "q0": sp["q0"], "load": sp["load"], "G13": sp["G13"], "G23": sp["G23"],
                               "G_source": sp["G_source"]}
                row["result"] = {"w_max_mm": r["w_max"] * 1e3, "fi": r["failure"]["fi"], "safe": bool(r["safe"]),
                                 "check_pass": bool(r["check"]["pass"]), "check": {k: (bool(v) if k == "pass" else v)
                                                                                   for k, v in r["check"].items()}}
                info = out.get("explanation") or {}
                row["answer"], row["explanation_source"] = out["answer"], info.get("source")
                row["guardrail_first"] = info.get("first_issues")
                row["guardrail_recheck"] = plate.explanation_issues(llm._normalize(out["answer"]), r) \
                    if out["answer"] else None
    except (router.UnclearRequest, design.DesignRefusal, plate.PlateRefusal, ValueError) as e:
        row["route"] = "refused"
        row["refused_at"] = stage
        row["refusal"] = f"{type(e).__name__}: {e}"
    except Exception as e:
        row["route"] = "error"
        row["error_at"] = stage
        row["error"] = f"{type(e).__name__}: {e}"
        row["traceback"] = traceback.format_exc()[-3000:]
    row["seconds"] = round(time.time() - t0, 1)
    row["llm_calls"] = list(CALLS)
    row["backends_used"] = sorted({c["backend"] for c in CALLS if c.get("backend")})
    row["log"] = buf.getvalue()[-20000:]
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", required=True, choices=["ollama", "hf"])
    ap.add_argument("--run", required=True)
    ap.add_argument("--ids", default="")
    ap.add_argument("--out", default=os.path.join(HERE, "out"))
    ap.add_argument("--cases", default="cases", help="module with CASES (pilot_cases = old texts, harness test)")
    args = ap.parse_args()
    cases = importlib.import_module(args.cases)
    os.makedirs(args.out, exist_ok=True)
    install_recorders()
    import llm
    ids = [x.strip() for x in args.ids.split(",") if x.strip()]
    todo = [c for c in cases.CASES if not ids or c[0] in ids]
    path = os.path.join(args.out, ("" if args.cases == "cases" else f"{args.cases}_")
                        + f"run_{args.backend}_{args.run}.json")
    rows, stopped = [], None
    meta = {"backend": args.backend, "run": args.run, "started": time.strftime("%Y-%m-%d %H:%M:%S"),
            "model": llm._NAME[args.backend](), "n_cases": len(todo), "cases_module": args.cases}
    ram_log = []
    meta["ram_log"] = ram_log
    for cid, group, lang, text, exp in todo:
        ram_guard(ram_log)
        row = run_case(cid, group, lang, text, exp, args.backend)
        rows.append(row)
        errs = " ".join(c.get("error") or "" for c in row["llm_calls"]) + " " + (row.get("error") or "")
        print(f"{cid} {group:9} expected {exp['route']:9} got {row['route']:9} {row['seconds']:6.1f} s "
              f"explanation={row.get('explanation_source')} calls={len(row['llm_calls'])} "
              f"backends={row['backends_used']}", flush=True)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            json.dump({"meta": meta, "rows": rows, "stopped": stopped}, f, indent=1, ensure_ascii=False, default=str)
        if args.backend == "hf" and ("402" in errs or "429" in errs):
            stopped = f"HTTP 402/429 at {cid} after {len(rows)} requests: stop the gpt-oss run (no retry)"
            print(stopped, flush=True)
            break
    meta["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    meta["llm_calls"] = sum(len(r["llm_calls"]) for r in rows)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"meta": meta, "rows": rows, "stopped": stopped}, f, indent=1, ensure_ascii=False, default=str)
    try:
        import matlab_clt
        matlab_clt.close_engine()
    except Exception:
        pass
    print(f"saved {path}; {len(rows)} requests; {meta['llm_calls']} LLM calls")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
