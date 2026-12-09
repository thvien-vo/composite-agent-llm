"""run_guarded.py - run one heavy command and stop it safely when available RAM gets too low.

  venv_data\\Scripts\\python.exe -I tools\\data_v2\\run_guarded.py [--min-avail-gb 1.2] -- <command ...>

Polls the machine's available memory and the child's resident memory every 0.5 s. If available memory falls below
the threshold, the child (and its children) are terminated and the exit code is 99. Prints the peak resident memory
of the child tree and the lowest available memory seen. Torch / OpenMP threads are limited to 2.
"""
import argparse
import os
import subprocess
import sys
import time

import psutil


def tree_rss(proc):
    total = 0
    try:
        procs = [proc] + proc.children(recursive=True)
    except psutil.Error:
        return 0
    for p in procs:
        try:
            total += p.memory_info().rss
        except psutil.Error:
            pass
    return total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-avail-gb", type=float, default=1.2)
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    cmd = a.cmd[1:] if a.cmd and a.cmd[0] == "--" else a.cmd
    env = dict(os.environ, OMP_NUM_THREADS="2", MKL_NUM_THREADS="2", TORCH_NUM_THREADS="2",
               PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    start_avail = psutil.virtual_memory().available / 2**30
    child = subprocess.Popen(cmd, env=env)
    p = psutil.Process(child.pid)
    peak, low = 0, start_avail
    killed = False
    while child.poll() is None:
        peak = max(peak, tree_rss(p))
        avail = psutil.virtual_memory().available / 2**30
        low = min(low, avail)
        if avail < a.min_avail_gb:
            killed = True
            for q in p.children(recursive=True) + [p]:
                try:
                    q.terminate()
                except psutil.Error:
                    pass
            break
        time.sleep(0.5)
    code = child.wait()
    print(f"[run_guarded] available at start {start_avail:.2f} GB, lowest {low:.2f} GB, "
          f"child peak RSS {peak / 2**30:.2f} GB" + (" -> STOPPED: low memory" if killed else ""), file=sys.stderr)
    sys.exit(99 if killed else code)


if __name__ == "__main__":
    main()
