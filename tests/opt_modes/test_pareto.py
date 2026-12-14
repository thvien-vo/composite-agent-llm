"""
Checks of the pareto mode (python/optimization/pareto.py, python/design_modes.py) against INDEPENDENT answers:
  A exact Pareto set of the program (enumerate_front) = Pareto set by the definition of dominance over every valid
    sequence (tests/opt_modes/brute.py), 11 cases: the 4 pairs, fixed N and ply-count range, infeasible cases
  B NSGA-II against the exact set: the comparison counts are consistent, every NSGA-II point meets the constraints and
    is either an exact point or dominated by one
  C time limit: NSGA-II stopped by the time limit; N > 16: no enumeration, the set is not proven
  D knee: synthetic sets (clear knee, straight line, two points)
  E refusals: loads that cannot buckle the plate, a ply range for a fixed-N pair, an unsupported pair, no direction
  F the whole mode without the LLM: table <= 10 rows, CSV / PDF / PNG written, status, the pre-built explanation
    passes the guardrail, a recommendation or a knee that does not exist is caught
Run: venv\\Scripts\\python.exe tests\\opt_modes\\test_pareto.py
"""
import os
import sys
import tempfile
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "python"))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import brute  # noqa: E402
import design  # noqa: E402
import design_modes  # noqa: E402
from optimization import pareto as po  # noqa: E402
from optimization.api import make_problem  # noqa: E402
from optimization.material import get_material  # noqa: E402
from optimization.rules import Rules  # noqa: E402
from test_exact_modes_helpers import raw_empty  # noqa: E402

RESULTS = []
n_cases = 0


def check(ok, what):
    RESULTS.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + what, flush=True)


MAT = get_material("IM7/8552", verbose=False)


def problem(loads, n_min, n_max=None):
    return make_problem(loads, MAT, rules=Rules(n_min=n_min, n_max=n_max or n_min), ply_thickness=0.125e-3,
                        ritz_terms=8, shear_both_signs=bool(loads.get("Nxy")))


def same_set(prog, ref):
    """prog: points of the program; ref: [(half, values)] of brute.pareto_reference."""
    if len(prog) != len(ref):
        return False
    for (h, v), p in zip(sorted(ref, key=lambda x: x[1]), sorted(prog, key=lambda p: p["values"])):
        if tuple(int(x) for x in p["half"]) != h or not po._same(p["values"], v):
            return False
    return True


# ------------------------------------------------------------------------- A exact set = definition
A = [(("lambda", "compliance"), {"Nxy": 10e3}, 16, None),
     (("lambda", "D11"), {"Nxy": 10e3}, 16, None),
     (("lambda", "D22"), {"Nx": -3e3, "Nxy": 2e3}, 14, None),
     (("lambda", "compliance"), {"Nx": -3e3, "Ny": -2e3}, 14, None),
     (("lambda", "D11"), {"Nx": -5e3}, 16, None),
     (("lambda", "D22"), {"Ny": -4e3}, 12, None),
     (("plies", "lambda"), {"Nxy": 3e3}, 8, 16),
     (("plies", "lambda"), {"Nx": -5e3}, 8, 14),
     (("lambda", "compliance"), {"Nxy": 80e3}, 12, None),            # infeasible: empty set
     (("plies", "lambda"), {"Nx": -200e3}, 8, 16),                   # infeasible: empty set
     (("lambda", "D11"), {"Nx": -15e3, "Nxy": 8e3}, 16, None)]       # infeasible: empty set
t0 = time.time()
for pair, loads, n1, n2 in A:
    p = problem(loads, n1, n2)
    ex = po.enumerate_front(p, pair)
    ns = list(range(n1, (n2 or n1) + 1, 2))
    ref = brute.pareto_reference(p, pair, ns)
    n_cases += 1
    check(same_set(ex["points"], ref), f"A {pair[0]:6}-{pair[1]:10} {str(loads):30} N={n1}{'-' + str(n2) if n2 else ''}"
                                       f": {len(ex['points'])} points (reference {len(ref)})")
print(f"   ({time.time() - t0:.0f} s)")

# ------------------------------------------------------------------------- B NSGA-II against the exact set


def dominated_or_equal(f, exact):
    return any(np.all(np.asarray(q["f"]) <= np.asarray(f) + 1e-9 * np.abs(f)) for q in exact)


for pair, loads, n1, n2 in [(("lambda", "D11"), {"Nxy": 10e3}, 16, None),
                            (("lambda", "D22"), {"Nx": -3e3, "Nxy": 2e3}, 14, None),
                            (("plies", "lambda"), {"Nxy": 3e3}, 8, 16)]:
    p = problem(loads, n1, n2)
    r = po.solve_pareto(p, pair, seed=0, budget=4000, time_limit=60)
    e = r["enumeration"]
    sf = p.safety_factor
    ok_constraints = all(q["rs"] >= sf and q["lam"] >= sf for q in r["points"])
    ok_dom = all(dominated_or_equal(q["f"], e["exact_points"]) for q in r["points"])
    consistent = (e["n_matched"] + e["n_missing"] == e["n_exact"] and r["verified"] == (e["n_missing"] == 0 and
                                                                                         e["n_extra"] == 0))
    n_cases += 1
    check(ok_constraints and ok_dom and consistent,
          f"B NSGA-II {pair[0]}-{pair[1]} {loads} N={n1}{'-' + str(n2) if n2 else ''}: found {e['n_matched']} of "
          f"{e['n_exact']}, missed {e['n_missing']}, extra {e['n_extra']}, verified {r['verified']}")

# ------------------------------------------------------------------------- C time limit, no enumeration
p = problem({"Nxy": 10e3}, 16)
r = po.solve_pareto(p, ("lambda", "D11"), seed=0, budget=8000, time_limit=0.3)
n_cases += 1
check(r["stopped_by"] != "budget" and r["n_evaluations"] < 8000,
      f"C time limit 0.3 s: stopped by {r['stopped_by']} after {r['n_evaluations']} designs; verified "
      f"{r['verified']} (missed {r['enumeration']['n_missing']})")
p = problem({"Nxy": 40e3}, 24)
r = po.solve_pareto(p, ("lambda", "compliance"), seed=0, budget=2000, time_limit=60)
n_cases += 1
check(r["enumeration"] is None and not r["verified"], f"C N = 24: no enumeration, not verified "
                                                      f"({len(r['points'])} NSGA-II points)")

# ------------------------------------------------------------------------- D knee
k, d = po.knee_index(np.array([[0, 1.0], [0.1, 0.2], [0.2, 0.1], [1.0, 0.0]]))
check(k == 1 or k == 2, f"D clear knee: index {k}, distance {d:.3f}")
k, d = po.knee_index(np.array([[0, 1.0], [0.25, 0.75], [0.5, 0.5], [1.0, 0.0]]))
check(k is None, f"D straight line: no knee (distance {d:.3f})")
k, d = po.knee_index(np.array([[0, 1.0], [1.0, 0.0]]))
check(k is None, "D two points: no knee")
check(po.table_rows(28, 13) == sorted(set(po.table_rows(28, 13))) and 13 in po.table_rows(28, 13)
      and len(po.table_rows(28, 13)) <= 10 and po.table_rows(28, 13)[0] == 0 and po.table_rows(28, 13)[-1] == 27,
      f"D table rows of 28 points with the knee 13: {po.table_rows(28, 13)}")

# ------------------------------------------------------------------------- E refusals


def raises(f):
    try:
        f()
        return False
    except (ValueError, design.DesignRefusal):
        return True


n_cases += 1
check(raises(lambda: po.check_pair(problem({"Nx": 300e3}, 16), ("lambda", "D11"))),
      "E tension only: no buckling -> refused")
n_cases += 1
check(raises(lambda: po.check_pair(problem({"Nxy": 10e3}, 8, 16), ("lambda", "D11"))),
      "E fixed-N pair with a ply-count range -> refused")
n_cases += 1
check(raises(lambda: po.normalise_pair(("D66", "compliance"))), "E unsupported pair (D66, compliance) -> refused")


def spec_of(text):
    return design_modes.build_mode_spec(raw_empty(), text, design_modes.detect(text))


for text in ["Pareto front of the buckling load factor and the bending stiffness of a 16-ply IM7/8552 laminate under "
             "Nxy = 10 kN/m",
             "Show the trade-off between mass and strength of an IM7/8552 laminate under Nx = -50 kN/m",
             "Pareto set of buckling load factor and in-plane stiffness for IM7/8552 under Nx = 300 kN/m, 16 plies"]:
    def run(t=text):
        design_modes.solve_pareto(spec_of(t), check_matlab=False, out_dir=tempfile.mkdtemp())
    n_cases += 1
    check(raises(run), f"E refused: '{text[:80]}...'")

# ------------------------------------------------------------------------- F the whole mode (no LLM)
tmp = tempfile.mkdtemp()
text = ("Show the Pareto front of the buckling load factor and the bending stiffness D11 for a 16-ply IM7/8552 laminate"
        " under Nxy = 10 kN/m")
r = design_modes.solve_pareto(spec_of(text), check_matlab=False, out_dir=tmp)
files = r["files"]
check(len(r["rows"]) <= 10 and all(os.path.exists(files[k]) for k in ("csv", "pdf", "png")),
      f"F table {len(r['rows'])} rows, files {sorted(os.path.basename(files[k]) for k in ('csv', 'pdf', 'png'))}")
check(r["status4"] == ("proven_optimal" if r["verified"] else "feasible_not_proven"), f"F status {r['status4']}")
for lang in ("en", "vi"):
    pre, _ = design_modes.prebuilt_explanation(r, lang)
    iss = design_modes.explanation_issues(pre, r)
    check(not iss, f"F pre-built explanation ({lang}) passes the guardrail {iss}")
bad = [("We recommend the first design of the table.", "does not choose a design"),
       ("Design 3 is the best compromise between the two objectives.", "does not choose a design"),
       ("Nên chọn phương án 2.", "does not choose a design")]
if r["knee"] is None:
    bad.append(("The knee of the set is the third design.", "has no knee"))
for t, w in bad:
    iss = design_modes.explanation_issues(t, r)
    check(any(w in x for x in iss), f"F caught '{t}': {[x for x in iss if w in x]}")
row = r["rows"][0]
good = (f"The Pareto set has {len(r['points'])} designs; one end is {row['notation']} with a buckling load factor "
        f"of {row['values'][0]:.4f}.")
check(not design_modes.explanation_issues(good, r), f"F correct sentence passes: '{good[:80]}...'")
wrong = f"The Pareto set has {len(r['points']) + 7} designs."
check(design_modes.explanation_issues(wrong, r), f"F wrong number caught: '{wrong}'")
nr = len(r["rows"])
r3, r5 = r["rows"][2], r["rows"][4]
for t, w in [(f"Design {nr + 2} has the largest buckling load factor.", "has no design"),
             (f"Design 3 has a buckling load factor of {r5['values'][0]:.4f}.", "is not a value of design 3"),
             (f"The two ends of the set are design 1 and design 5.", "calls design 5 an end"),
             ("Design 3 is the knee of the set.", "the knee")]:
    iss = design_modes.explanation_issues(t, r)
    check(any(w in x for x in iss), f"F caught '{t}': {[x for x in iss if w in x]}")
t = (f"Design 3 has a buckling load factor of {r3['values'][0]:.4f}; the two ends of the set are design 1 and design "
     f"{nr}. Mọi thiết kế 16 lớp trong tập đều đạt hệ số an toàn.")
check(not design_modes.explanation_issues(t, r), f"F correct design references pass: '{t[:70]}...'")

n_ok = sum(RESULTS)
print(f"\ncases of the pareto mode: {n_cases}")
print(f"{n_ok}/{len(RESULTS)} checks passed")
print("ALL PASS" if n_ok == len(RESULTS) else f"FAILED: {len(RESULTS) - n_ok} check(s)")
sys.exit(0 if n_ok == len(RESULTS) else 1)
