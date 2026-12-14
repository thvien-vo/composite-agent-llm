r"""
run_checks.py - run every existing deterministic test of the repository and the two demo examples, one process at a
time, and write a summary that can be compared with the baseline (deliverables/autorun_20261209/baseline_tests.md).

  ..\venv\Scripts\python.exe tests\run_checks.py --out <folder> [--skip-demos] [--only name1,name2]

Each step writes its full output to <folder>/<name>.txt; <folder>/summary.json and summary.md hold one line per step
(exit code, PASS/FAIL markers found in the output, time). The demo examples use Ollama gemma3:4b (LLM_BACKEND=ollama,
temperature 0, seed 42 from llm.py).
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = os.path.join(ROOT, "venv", "Scripts", "python.exe")
PYDIR = os.path.join(ROOT, "python")

DEMO_ANALYSIS = "T300/5208 laminate [0/45/-45/90]s, 0.125 mm plies, Nx = 100 N/mm."
DEMO_DESIGN = "Design the lightest IM7/8552 laminate for a shear load Nxy = 40 kN/m."

STEPS = [  # (name, args relative to python/, kind)
    ("test_checks", ["test_checks.py"], "unit"),
    ("test_explain_checks", ["test_explain_checks.py"], "unit"),
    ("test_design_checks", ["test_design_checks.py"], "unit"),
    ("test_ml", ["test_ml.py"], "unit"),
    ("demo_reference", ["demo.py"], "unit"),
    ("pytest_optimization", ["-m", "optimization.run_tests", "-q", "-rs", "-p", "no:cacheprovider"], "unit"),
    ("demo_analysis", ["main.py", "--backend", "ollama", DEMO_ANALYSIS], "demo"),
    ("demo_design", ["design.py", "--backend", "ollama", DEMO_DESIGN], "demo"),
]
LLM_STEPS = [  # existing LLM benchmarks (gemma3:4b only); run with --llm; each writes its own file to
    # deliverables/benchmark/ (moved by this script into <out>/benchmark_files/)
    ("bench_llm_old28", ["benchmark_llm.py", "--set", "old28", "--versions", "current", "--backends", "ollama"], "llm"),
    ("bench_llm_new", ["benchmark_llm.py", "--set", "new", "--versions", "current", "--backends", "ollama"], "llm"),
    ("bench_rag_dev", ["benchmark_rag.py", "--set", "dev", "--backends", "ollama"], "llm"),
    ("bench_rag_holdout", ["benchmark_rag.py", "--set", "holdout", "--backends", "ollama"], "llm"),
    ("bench_design", ["benchmark_design.py", "--backend", "ollama", "--explain"], "llm"),
]
EXTRA = [  # suites added by the autorun of 2026-12-09 (absolute paths; run from python/ like the others)
    ("guardrail_compare", [os.path.join(ROOT, "tests", "guardrail", "run_compare_cases.py")], "unit"),
    ("guardrail_wiring", [os.path.join(ROOT, "tests", "guardrail", "test_wiring.py")], "unit"),       # fake LLM
    # quantities with units in the LLM answers ("150 um", "0.04 MN/m"), fake LLM
    ("unit_reader", [os.path.join(ROOT, "tests", "units", "test_unit_reader.py")], "unit"),
    ("rag_guarantee", [os.path.join(ROOT, "tests", "rag_no_guess", "test_guarantee.py")], "unit"),    # fake LLM
    # classical benchmarks of Le Riche & Haftka (task 5), without the 64-ply enumeration and the Ritz re-ranking
    ("benchmarks_classic", [os.path.join(ROOT, "tests", "benchmarks", "run_benchmarks.py"), "--quick"], "unit"),
    # FSDT plate mode (task 6): router / form / guardrail checks, and the FEM validation (meshes up to 32)
    ("fsdt_plate_mode", [os.path.join(ROOT, "tests", "fsdt", "test_plate_mode.py")], "unit"),
    ("fsdt_validation", [os.path.join(ROOT, "tests", "fsdt", "run_validation.py"), "--quick"], "unit"),
    # data v2 (2026-12-12): new rows, datasheet label, missing values refused, S definition, E2c, v1 switch; skipped
    # with COMPOSITE_DATA=v1
    ("data_v2", [os.path.join(ROOT, "tests", "data_switch", "test_data_v2.py")], "unit"),
    # opt-modes (round 3): min_compliance and max_bending against the enumeration of every valid sequence (N <= 16),
    # Pareto sets against the definition of dominance, the material comparison (needs data v2: with v1 only the
    # refusal is checked), mode words / router / guardrail of the explanations / RAG near names; no LLM
    ("opt_modes_exact", [os.path.join(ROOT, "tests", "opt_modes", "test_exact_modes.py")], "unit"),
    ("opt_modes_pareto", [os.path.join(ROOT, "tests", "opt_modes", "test_pareto.py")], "unit"),
    ("opt_modes_material_compare", [os.path.join(ROOT, "tests", "opt_modes", "test_material_compare.py")], "unit"),
    ("opt_modes_routing", [os.path.join(ROOT, "tests", "opt_modes", "test_routing_guardrail.py")], "unit"),
]
LLM_STEPS.append(  # RAG "no exact name, no number": 27 questions, 1 run each (the full 3-run test is run by hand)
    ("rag_no_guess", [os.path.join(ROOT, "tests", "rag_no_guess", "run_rag_no_guess.py"), "--label", "regression",
                      "--repeat", "1"], "llm"))
LLM_STEPS.append(  # stiffest-laminate mode end to end (task 4 of the autorun): 10 requests, gemma3:4b
    ("max_stiffness_e2e", [os.path.join(ROOT, "tests", "max_stiffness", "run_e2e.py"), "--backend", "ollama"], "llm"))
LLM_STEPS.append(  # FSDT plate mode end to end (task 6): 8 requests, gemma3:4b
    ("fsdt_e2e", [os.path.join(ROOT, "tests", "fsdt", "run_e2e.py"), "--backend", "ollama"], "llm"))
LLM_STEPS.append(  # opt-modes end to end (round 3): 16 requests EN / VI, 4 per mode, gemma3:4b, Ollama stopped per group
    ("opt_modes_e2e", [os.path.join(ROOT, "tests", "opt_modes", "run_e2e.py"), "--backend", "ollama",
                       "--stop-ollama"], "llm"))


def free_ram_gb():
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command",
                              "(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory"],
                             capture_output=True, text=True, timeout=60).stdout
        return int(out.strip()) / 1024 / 1024
    except Exception:
        return None


def wait_for_ram(min_gb=1.5, log=print):
    # at most 6 min: Ollama keeps gemma3 loaded for 5 min after the last call, then frees its memory
    for _ in range(12):
        g = free_ram_gb()
        if g is None or g >= min_gb:
            return g
        log(f"  free RAM {g:.2f} GB < {min_gb} GB: waiting 30 s")
        time.sleep(30)
    return free_ram_gb()


def summarize(name, text, code):
    low = text
    info = {"exit": code}
    m = re.findall(r"(\d+) passed", low)
    if m:
        info["passed"] = int(m[-1])
    m = re.findall(r"(\d+) failed", low)
    if m:
        info["failed"] = int(m[-1])
    m = re.findall(r"(\d+) skipped", low)
    if m:
        info["skipped"] = int(m[-1])
    info["ALL_PASS"] = "ALL PASS" in text
    info["PASS_marker"] = bool(re.search(r"->\s*PASS", text))
    scores = re.findall(r"\|\s*\*\*(\d+/\d+)\*\*", text)
    scores += re.findall(r"\|\s*fully correct\s*\|\s*(\d+/\d+)", text)         # benchmark_design.py
    scores += re.findall(r"\*\*Set [AB] [^*]*?(\d+/\d+) answers correct", text)   # rag_no_guess
    scores += re.findall(r"^(\d+/\d+) cases correct", text, flags=re.MULTILINE)   # max_stiffness e2e
    scores += re.findall(r"^(\d+/\d+) checks passed", text, flags=re.MULTILINE)   # classical benchmarks, FSDT
    scores += re.findall(r"^(\d+/\d+) requests passed", text, flags=re.MULTILINE)  # FSDT e2e
    if scores:
        info["scores"] = scores
    m = re.search(r"Saved (.+?)\.json\s*/\s*\.md", text) or re.search(r"Saved (.+?)\.md", text)
    if m:
        info["saved"] = m.group(1).strip()
    if name == "demo_analysis":
        for key, pat in [("max_FI", r"max failure index = ([0-9.eE+-]+)"),
                         ("ABD11", r"ABD\(1,1\)\s*= ([0-9.eE+-]+)"),
                         ("critical_ply", r"critical ply\s*= (\d+)"),
                         ("safety_factor", r"safety factor\s*= ([0-9.eE+-]+)")]:
            mm = re.search(pat, text)
            info[key] = mm.group(1) if mm else None
        info["explanation_source"] = ("prebuilt" if "pre-built by Python" in text else
                                      "llm" if "EXPLANATION (LLM)" in text else None)
        mm = re.search(r"\[guardrail\][^\n]*", text)
        info["guardrail"] = mm.group(0) if mm else None
    if name == "demo_design":
        for key, pat in [("sequence", r"stacking sequence[^\n]*?(\[[^\]]+\][^\s,;]*)"),
                         ("plies", r"(\d+) plies"),
                         ("status", r"(proven optimum|best design found)"),
                         ("matlab", r"MATLAB[^\n]*?(pass(?:ed)?|FAIL\w*)")]:
            mm = re.search(pat, text, re.I)
            info[key] = mm.group(1) if mm else None
        info["explanation_source"] = ("prebuilt" if re.search(r"pre-built", text, re.I) else
                                      "llm" if re.search(r"EXPLANATION \(LLM", text) else None)
    return info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--skip-demos", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--llm", action="store_true", help="also run the existing LLM benchmarks (gemma3:4b)")
    ap.add_argument("--llm-only", action="store_true", help="run only the LLM benchmarks")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", LLM_BACKEND="ollama", LLM_SEED="42")
    steps = STEPS + EXTRA + (LLM_STEPS if (args.llm or args.llm_only) else [])
    if args.llm_only:
        steps = LLM_STEPS
    if args.only:
        want = set(args.only.split(","))
        steps = [s for s in steps if s[0] in want]
    if args.skip_demos:
        steps = [s for s in steps if s[2] != "demo"]
    summary = {}
    for name, a, kind in steps:
        g = wait_for_ram()
        t = time.time()
        p = subprocess.run([PY] + a, cwd=PYDIR, env=env, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=3600)
        text = p.stdout + ("\n--- stderr ---\n" + p.stderr if p.stderr.strip() else "")
        with open(os.path.join(args.out, name + ".txt"), "w", encoding="utf-8") as f:
            f.write(f"$ python {' '.join(a)}\n(free RAM before: {g if g is None else round(g, 2)} GB)\n\n{text}")
        info = summarize(name, text, p.returncode)
        if info.get("saved"):  # move the benchmark's own files next to this summary
            dest = os.path.join(args.out, "benchmark_files")
            os.makedirs(dest, exist_ok=True)
            for ext in (".md", ".json"):
                src = info["saved"] + ext
                if os.path.exists(src):
                    os.replace(src, os.path.join(dest, os.path.basename(src)))
            info["saved"] = os.path.basename(info["saved"])
        info["seconds"] = round(time.time() - t, 1)
        info["kind"] = kind
        summary[name] = info
        print(f"{name:24} exit={p.returncode} {info.get('seconds')} s  "
              + " ".join(f"{k}={v}" for k, v in info.items() if k not in ("exit", "seconds", "kind")), flush=True)
        with open(os.path.join(args.out, "summary.json"), "w", encoding="utf-8") as f:
            json.dump({"when": f"{datetime.datetime.now():%Y-%m-%d %H:%M}", "steps": summary}, f, indent=1,
                      ensure_ascii=False)
    lines = [f"# Checks run {datetime.datetime.now():%Y-%m-%d %H:%M}", "", "| step | exit | result | s |",
             "|---|---|---|---|"]
    for name, info in summary.items():
        res = ", ".join(f"{k}={v}" for k, v in info.items() if k not in ("exit", "seconds", "kind"))
        lines.append(f"| {name} | {info['exit']} | {res} | {info['seconds']} |")
    with open(os.path.join(args.out, "summary.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
