"""
brute.py - independent reference answers of the opt-modes objectives by enumeration (no count tuples, no dynamic
programming, no bounds): every one of the 4^L half laminates (L = N / 2, ply codes 0 = 0 deg, 1 = +45, 2 = -45,
3 = 90 from the outer surface to the mid-plane) is mirrored, checked with rules.check_rules (the ground-truth rule
check, one laminate at a time) and evaluated with the model of the optimisation (Evaluator.compute_plies, Ritz 8 x 8
buckling computed for EVERY design). The order of each objective is written again here from its definition in
optimization/modes.py and optimization/pareto.py. Practical for N <= 16 (65 536 strings).
"""
import itertools
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "python"))

from optimization.evaluate import Evaluator, main_load_direction  # noqa: E402
from optimization.rules import check_rules  # noqa: E402

RTOL = 1e-9


_VALID = {}


def valid_halves(rules, n):
    """Every half laminate of n plies whose mirrored laminate passes rules.check_rules (cached by the rules)."""
    from dataclasses import replace
    rules_n = replace(rules, n_min=n, n_max=n)
    key = repr(rules_n)
    if key not in _VALID:
        keep = []
        for h in itertools.product(range(4), repeat=n // 2):
            full = list(h) + list(h[::-1])
            if all(check_rules(full, rules_n).values()):
                keep.append(h)
        _VALID[key] = np.array(keep, dtype=np.int8)
    return _VALID[key], rules_n


def designs(problem, n=None):
    """Every valid half laminate of n plies (default: the fixed ply count of the problem) and its model values:
    {"halves" (P, L), "rs", "lam", "c", "D" (P, 3, 3)}."""
    from dataclasses import replace
    n = n or problem.rules.n_min
    H, rules_n = valid_halves(problem.rules, n)
    ev = Evaluator(replace(problem, rules=rules_n))
    ev.lazy = False
    out = {"halves": H, "rs": [], "lam": [], "c": [], "D": []}
    for i in range(0, len(H), 4096):
        r = ev.compute_plies(H[i:i + 4096], details=True)
        for k in ("rs", "lam", "c", "D"):
            out[k].append(r["rf_strength"] if k == "rs" else r[k])
    for k in ("rs", "lam", "c", "D"):
        out[k] = np.concatenate(out[k])
    return out


def _win(idx, vals):
    v = vals[idx]
    m = v.max()
    return idx[v >= m - RTOL * abs(m)]


def _lex_min(idx, H):
    return min(idx, key=lambda i: tuple(int(x) for x in H[i]))


def best(problem, mode, direction=None, data=None):
    """Reference answer of mode "min_compliance" or "max_bending" (direction 0 = D11, 1 = D22, 2 = D66):
    (half as a tuple, feasible, status) with status "optimal" or "infeasible"."""
    d = data or designs(problem)
    H, rs, lam, c, D = d["halves"], d["rs"], d["lam"], d["c"], d["D"]
    sf = problem.safety_factor
    if mode == "min_compliance":
        tie = D[:, main_load_direction(problem.loads), main_load_direction(problem.loads)]
        obj = -c
    else:
        tie = D[:, direction, direction]
        obj = tie
    feas = (rs >= sf) & (lam >= sf)
    strong = rs >= sf
    if feas.any():
        idx = np.where(feas)[0]
        idx = _win(idx, obj)
        idx = _win(idx, rs)
        idx = _win(idx, tie)
        status = "optimal"
    elif strong.any():             # buckling relaxed
        idx = np.where(strong)[0]
        idx = _win(idx, obj)
        idx = _win(idx, rs)
        idx = _win(idx, tie)
        status = "infeasible"
    else:                          # largest strength margin, then the bending stiffness, then the sequence
        idx = _win(np.arange(len(H)), rs)
        idx = _win(idx, tie)
        status = "infeasible"
    i = _lex_min(idx, H)
    return tuple(int(x) for x in H[i]), bool(feas[i]), status


def fewest_plies(problem, ns):
    """Reference answer of the lightest laminate: the smallest n of ns with a design meeting strength and buckling
    (strength margin and buckling factor >= safety factor), or None."""
    sf = problem.safety_factor
    for n in ns:
        d = designs(problem, n)
        if np.any((d["rs"] >= sf) & (d["lam"] >= sf)):
            return n
    return None


def pareto_front(points, keys):
    """Non-dominated set of the points (P, 2) to MINIMISE, by the definition: a point is removed when another point
    is better or equal in both objectives and better in one (equal: within a relative 1e-9). Each distinct vector
    appears once, with the smallest key (the sequence). Returns indices sorted by objective 1."""
    pts = np.asarray(points, dtype=float)
    tol = RTOL * np.maximum(np.abs(pts), 1e-300)
    keep = []
    for i in range(len(pts)):
        le = np.all(pts <= pts[i] + tol[i], axis=1)            # others at least as good in both
        lt = np.any(pts < pts[i] - tol[i], axis=1)             # ... and better in one
        if not np.any(le & lt):
            keep.append(i)
    groups = {}
    for i in keep:
        g = next((r for r in groups if _same(pts[r], pts[i])), None)
        if g is None:
            groups[i] = [i]
        else:
            groups[g].append(i)
    out = [min(v, key=lambda j: keys[j]) for v in groups.values()]
    return sorted(out, key=lambda j: tuple(pts[j]))


def _same(a, b):
    return all(abs(x - y) <= RTOL * max(abs(x), abs(y), 1e-300) for x, y in zip(a, b))


def pareto_reference(problem, pair, ns):
    """Exact Pareto set of the pair over every valid design of the ply counts ns, by enumeration: list of
    (half tuple, objective values as the user reads them [lambda, c or D, plies])."""
    H, F, keys, vals = [], [], [], []
    sf = problem.safety_factor
    for n in ns:
        d = designs(problem, n)
        feas = np.where((d["rs"] >= sf) & (d["lam"] >= sf))[0]
        for i in feas:
            v = {"lambda": d["lam"][i], "compliance": d["c"][i], "D11": d["D"][i, 0, 0], "D22": d["D"][i, 1, 1],
                 "plies": float(n)}
            sign = {"lambda": -1, "compliance": 1, "D11": -1, "D22": -1, "plies": 1}
            F.append([sign[o] * v[o] for o in pair])
            vals.append([v[o] for o in pair])
            h = tuple(int(x) for x in d["halves"][i])
            H.append(h)
            keys.append(h)
    if not F:
        return []
    idx = pareto_front(F, keys)
    return [(H[i], vals[i]) for i in idx]
