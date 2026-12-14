"""
Checks of the modes min_compliance and max_bending (python/optimization/modes.py) against INDEPENDENT answers:
  A every valid sequence of N <= 16 enumerated (tests/opt_modes/brute.py: rules.check_rules on each laminate, the
    order of the objective written again from its definition) -> same sequence and same status, for 10 load cases x
    (min_compliance, D11, D22, D66); feasible, buckling-infeasible, no-buckling (tension) cases
  B larger N: the answer is a valid laminate, the objective is at least the best of 2 000 random valid laminates of the
    same N meeting the constraints, the status is one of the four statuses
  C timeout: node limit / tiny time limit -> exact search incomplete -> GA + local search, status not proven
  D missing data and refusals (no LLM: the form is filled by Python from the text): material with missing ply
    properties, max_bending without a direction, two directions, a ply range for a fixed-N mode
Run: venv\\Scripts\\python.exe tests\\opt_modes\\test_exact_modes.py
"""
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "python"))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import brute  # noqa: E402
from test_exact_modes_helpers import raw_empty  # noqa: E402
import dataset  # noqa: E402
import design  # noqa: E402
import design_modes  # noqa: E402
from optimization import modes  # noqa: E402
from optimization.api import make_problem  # noqa: E402
from optimization.evaluate import Evaluator  # noqa: E402
from optimization.material import get_material  # noqa: E402
from optimization.rules import Rules, check_rules  # noqa: E402

RESULTS = []
DIRS = ["D11", "D22", "D66"]


def check(ok, what):
    RESULTS.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + what, flush=True)


MAT = get_material("IM7/8552", verbose=False)


def problem(loads, n_min, n_max=None):
    return make_problem(loads, MAT, rules=Rules(n_min=n_min, n_max=n_max or n_min), ply_thickness=0.125e-3,
                        ritz_terms=8, shear_both_signs=bool(loads.get("Nxy")))


# ------------------------------------------------------------------------- A enumeration of every valid sequence
A = [({"Nx": -200e3}, 16),               # buckling infeasible for every laminate
     ({"Nx": 500e3}, 16),                # tension: no buckling constraint
     ({"Nxy": 80e3}, 12),                # strength / buckling infeasible
     ({"Nxy": 10e3}, 16),                # feasible, shear
     ({"Nx": -15e3, "Nxy": 8e3}, 16),
     ({"Nx": 300e3, "Nxy": 20e3}, 16),
     ({"Ny": -12e3, "Nx": 100e3}, 16),    # feasible, compression along y
     ({"Nxy": 6e3}, 16),
     ({"Nxy": 3e3}, 12),
     ({"Nx": -3e3, "Nxy": 2e3}, 14)]
n_cases = {"min_compliance": 0, "max_bending": 0}
statuses = set()
t0 = time.time()
for loads, n in A:
    p = problem(loads, n)
    data = brute.designs(p)
    for mode, dirs in (("min_compliance", [None]), ("max_bending", [0, 1, 2])):
        for d in dirs:
            ref = brute.best(p, mode, d, data)
            r = modes.solve(p, mode, DIRS[d] if d is not None else None, time_limit=60)
            n_cases[mode] += 1
            statuses.add(r["status"])
            check(tuple(r["half"]) == ref[0] and r["status"] == ref[2],
                  f"A {mode:14} {DIRS[d] if d is not None else '':3} {str(loads):30} N={n}: {r['notation']} "
                  f"{r['status']} (reference {ref[2]})")
print(f"   ({n_cases['min_compliance']} min_compliance and {n_cases['max_bending']} max_bending cases, "
      f"{time.time() - t0:.0f} s)")
check({"optimal", "infeasible"} <= statuses, "A both optimal and infeasible answers are among the cases")

# ------------------------------------------------------------------------- B larger N: random valid laminates
rng = np.random.default_rng(1)


def random_valid(p, n, k):
    """k random valid halves of n plies (rules.check_rules), drawn by rejection."""
    from dataclasses import replace
    rules = replace(p.rules, n_min=n, n_max=n)
    out = []
    while len(out) < k:
        h = rng.integers(0, 4, n // 2)
        if all(check_rules(list(h) + list(h[::-1]), rules).values()):
            out.append(h)
    return np.array(out, dtype=np.int8)


for loads, n in (({"Nxy": 40e3}, 24), ({"Nx": -60e3}, 32)):
    p = problem(loads, n)
    ev = Evaluator(p)
    ev.lazy = False
    H = random_valid(p, n, 2000)
    rr = ev.compute_plies(H, details=True)
    ok = (rr["rf_strength"] >= 1.5) & (rr["lam"] >= 1.5)
    for mode, d in (("min_compliance", None), ("max_bending", 0), ("max_bending", 2)):
        s = modes.mode_search(p, mode, DIRS[d] if d is not None else None, time_limit=30)
        full = s["full"]
        half = full[:n // 2]
        one = ev.compute_plies(np.array([half], dtype=np.int8), details=True)
        val = -one["c"][0] if mode == "min_compliance" else one["D"][0, d, d]
        ref = (-rr["c"] if mode == "min_compliance" else rr["D"][:, d, d])[ok]
        st4 = modes.status4(s["status"], s["proven"], bool(one["rf_strength"][0] >= 1.5 and one["lam"][0] >= 1.5))
        good = all(check_rules(full, p.rules).values()) and (len(ref) == 0 or val >= ref.max() - 1e-9 * abs(ref.max())) \
            and st4 in modes.STATUS4
        n_cases[mode] += 1
        check(good, f"B {mode:14} {DIRS[d] if d is not None else '':3} {str(loads):18} N={n}: {s['status']} / {st4},"
                    f" objective {abs(val):.6g} vs best random {abs(ref.max()) if len(ref) else float('nan'):.6g} "
                    f"({ok.sum()} of 2000 random laminates feasible)")

# ------------------------------------------------------------------------- C timeout -> GA + local search
for mode, d in (("min_compliance", None), ("max_bending", "D22")):
    p = problem({"Nx": -200e3, "Ny": -100e3}, 64)
    r = modes.solve(p, mode, d, time_limit=30, max_nodes=200)
    check(r["status"] == "incomplete", f"C {mode} {d or ''} N=64, node limit 200: exact search {r['status']}")
    s = modes.mode_search(p, mode, d, time_limit=0.05, budget=3000)
    full = s["full"]
    feas = None
    if full is not None:
        det = Evaluator(p).compute_plies(np.array([full[:32]], dtype=np.int8), details=True)
        feas = bool(det["rf_strength"][0] >= 1.5 and det["lam"][0] >= 1.5)
    st4 = modes.status4(s["status"], s["proven"], bool(feas))
    n_cases[mode] += 1
    check(s["ga"] is not None and not s["proven"] and st4 in ("feasible_not_proven", "timeout_no_design"),
          f"C {mode} {d or ''} N=64, time limit 0.05 s: GA used, status {s['status']} -> {st4}")

# ------------------------------------------------------------------------- D missing data and refusals


def refused(text, words):
    info = design_modes.detect(text)
    try:
        spec = design_modes.build_mode_spec(raw_empty(), text, info)
        if not spec.row and not spec.group:
            return False, "no material"
        design_modes.solve(spec, check_matlab=False)
        return False, "not refused"
    except design.DesignRefusal as e:
        return all(w in str(e) for w in words), str(e)[:150]


D = [("Maximize the bending stiffness of a 24-ply IM7/8552 laminate under Nx = -200 N/mm", ["D11", "D22", "D66"],
      "max_bending"),
     ("Thiết kế tấm IM7/8552 16 lớp có độ cứng uốn lớn nhất chịu Nx = -20 kN/m", ["D11"], "max_bending"),
     ("Maximize D11 and D22 of a 16-ply IM7/8552 laminate under Nx = -20 kN/m", ["D11", "D22"], "max_bending"),
     ("Design the IM7/8552 laminate with the highest in-plane stiffness, 16 to 24 plies, Nx = 500 N/mm",
      ["ply"], "min_compliance"),
     ("Maximize the bending stiffness D11 of a 24-ply IM7/8552 laminate, 8 to 24 plies, under Nx = -200 N/mm",
      ["ply"], "max_bending")]
if dataset.V2:   # a material of data v2 with an empty cell (missing S) is refused, never filled
    D.append(("Design the T650/5250-5 laminate with the highest in-plane stiffness, 16 plies, Nx = 500 N/mm",
              ["S"], "min_compliance"))
    D.append(("Maximize the bending stiffness D11 of a 16-ply M46JB/2511 laminate under Nx = -20 kN/m",
              ["E2"], "max_bending"))
for text, words, mode in D:
    ok, msg = refused(text, words)
    n_cases[mode] += 1
    check(ok, f"D refused '{text[:70]}...': {msg}")

n_ok = sum(RESULTS)
print(f"\ncases: min_compliance {n_cases['min_compliance']}, max_bending {n_cases['max_bending']}")
print(f"{n_ok}/{len(RESULTS)} checks passed")
print("ALL PASS" if n_ok == len(RESULTS) else f"FAILED: {len(RESULTS) - n_ok} check(s)")
sys.exit(0 if n_ok == len(RESULTS) else 1)
