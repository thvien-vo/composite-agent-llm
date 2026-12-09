"""
build_all.py - rebuild every README figure from the stored data (venv_fig):
  schematics F1-F7 (f*_*.py -> build/v3/*.html, render_v3.py -> PDF + PNG, qa_v3.py),
  icon assets (write_assets_v3.py), data plots R1-R4 (r*_*.py, qa_r_v3.py).
The data scripts need the PROJECT venv (and Ollama / MATLAB) and are run separately, see ../SOURCES.md:
  venv\\Scripts\\python.exe docs\\figures\\src\\data_buckling.py      (F1, F5)
  venv\\Scripts\\python.exe docs\\figures\\src\\data_f1_read.py       (F1, Ollama gemma3:4b)
  venv\\Scripts\\python.exe docs\\figures\\src\\data_rag_scores.py    (F3, Ollama nomic-embed-text)
  venv\\Scripts\\python.exe docs\\figures\\src\\data_rf.py            (F6)
  venv\\Scripts\\python.exe docs\\figures\\src\\data_fsdt.py          (F7, MATLAB)
  venv\\Scripts\\python.exe docs\\figures\\src\\poster_scripts\\*.py  (F3 map, F5 GA run, F6 tree and LOOCV)
Run:  venv_fig\\Scripts\\python.exe docs\\figures\\src\\build_all.py
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FIGS = ["f1_overview.py", "f2_router.py", "f3_rag.py", "f4_guardrail.py", "f5_optimisation.py",
        "f6_random_forest.py", "f7_fsdt_fem.py"]
STEPS = ([[f] for f in FIGS] + [["render_v3.py"] + [f"F{i}" for i in range(1, 8)]]
         + [["qa_v3.py", f"F{i}"] for i in range(1, 8)] + [["write_assets_v3.py"]]
         + [[r] for r in ("r1_benchmarks.py", "r2_success.py", "r3_rag.py", "r4_stiffness.py")] + [["qa_r_v3.py"]])

if __name__ == "__main__":
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    bad = []
    for s in STEPS:
        r = subprocess.run([sys.executable, "-W", "ignore", os.path.join(HERE, s[0])] + s[1:], cwd=HERE,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
        print(f"{' '.join(s)}: exit {r.returncode}")
        for line in r.stdout.strip().splitlines():
            if "checks pass" in line or "FAIL" in line or line.startswith(("R", "F")):
                print("   ", line[:220])
        if r.returncode:
            bad.append(" ".join(s))
            print(r.stderr[-1500:])
    print("ALL OK" if not bad else f"FAILED: {bad}")
    sys.exit(1 if bad else 0)
