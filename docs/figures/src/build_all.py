"""
build_all.py - rebuild every paper figure from the stored data (venv_fig):
  insets f1/f3/f4/f5/f6/f7 (matplotlib) -> diagrams F1-F7 (TikZ, build_tikz.py) -> results R1-R4 (matplotlib).
The data scripts (data_*.py) need the PROJECT venv (and Ollama / MATLAB) and are run separately:
  venv\\Scripts\\python.exe docs\\figures\\src\\data_buckling.py     (F1, F5)
  venv\\Scripts\\python.exe docs\\figures\\src\\data_rag_scores.py   (F3, Ollama nomic-embed-text)
  venv\\Scripts\\python.exe docs\\figures\\src\\data_rf.py           (F6)
  venv\\Scripts\\python.exe docs\\figures\\src\\data_fsdt.py         (F7, MATLAB)
Run:  venv_fig\\Scripts\\python.exe docs\\figures\\src\\build_all.py
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STEPS = ["f1_inset.py", "f3_inset.py", "f4_inset.py", "f5_inset.py", "f6_inset.py", "f7_inset.py", "build_tikz.py",
         "r1_benchmarks.py", "r2_success.py", "r3_rag.py", "r4_stiffness.py"]

if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "build"), exist_ok=True)
    bad = []
    for s in STEPS:
        r = subprocess.run([sys.executable, os.path.join(HERE, s)], cwd=HERE, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        print(f"{s}: exit {r.returncode}")
        for line in r.stdout.strip().splitlines():
            if s == "build_tikz.py" or line.startswith(("F", "R", "D:", "/")):
                print("   ", line[:220])
        if r.returncode:
            bad.append(s)
            print(r.stderr[-800:])
    sys.exit(1 if bad else 0)
