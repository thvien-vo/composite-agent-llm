"""
pareto.py - two objectives at once (round 3, objective "pareto"): the Pareto set found by NSGA-II (pymoo, with the
operators and the repair of nsga2.py / ga.py, so every design meets the design rules) for the supported pairs, and the
exact Pareto set by enumeration of every valid design for small ply counts (N <= ENUM_MAX_N).

Pairs (objective 1, objective 2), both written to be MINIMISED internally:
  ("lambda", "compliance")   N fixed: largest buckling factor lambda, smallest in-plane compliance c = N^T A^-1 N
  ("lambda", "D11"), ("lambda", "D22")   N fixed: largest lambda, largest bending stiffness D11 (along x) / D22 (along y)
  ("plies", "lambda")        N free in [n_min, n_max]: fewest plies, largest lambda
Design rules: those of rules.py (symmetric, balanced, >= 10 % of the plies in each family 0 / +-45 / 90, <= 4 identical
plies in a row on the full laminate; angles 0, +45, -45, 90). Constraints, as the other fixed-thickness objectives:
strength margin >= safety factor, and lambda >= safety factor. Every pair contains lambda, so the load must be able to
buckle the plate (stiffness.can_buckle); otherwise lambda is infinite for every laminate and the pair has no meaning
(ValueError). Values are those of the optimisation model (Ritz 8 x 8 buckling, as the search of every objective).

The Pareto set: the feasible designs that no other feasible design dominates (better or equal in both objectives,
better in one); objective vectors within a relative 1e-9 are the same point, shown with the lexicographically smallest
sequence (ply codes 0, +45, -45, 90 from the outer surface to the mid-plane). NSGA-II keeps every design it analysed:
its Pareto set is taken from all of them, not only from the last population. It is a heuristic: its set is not proven.
For N <= ENUM_MAX_N (or a ply range up to it) enumerate_front lists EVERY valid design and gives the exact set;
compare_fronts says how many exact points NSGA-II found, missed, and how many of its points are not exact.

Knee: with the two objectives scaled to [0, 1] over the set, the point farthest from the straight line between the two
end points, on the side of the ideal point, if it is at least KNEE_MIN_DISTANCE away (else there is no clear knee).
The program names the knee; it does not choose a design for the user.
"""
from __future__ import annotations

import time
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

from .evaluate import Evaluator, Problem
from .exhaustive import _digits, _valid_mask
from .rules import EMPTY, full_laminate, notation
from .stiffness import RTOL, can_buckle, fixed_problem

PAIRS = (("lambda", "compliance"), ("lambda", "D11"), ("lambda", "D22"), ("plies", "lambda"))
OBJECTIVE_NAMES = {"lambda": "buckling load factor", "compliance": "in-plane compliance",
                   "D11": "bending stiffness D11", "D22": "bending stiffness D22", "plies": "number of plies"}
OBJECTIVE_SENSE = {"lambda": "max", "compliance": "min", "D11": "max", "D22": "max", "plies": "min"}
OBJECTIVE_UNITS = {"lambda": "", "compliance": "N/m", "D11": "N m", "D22": "N m", "plies": "plies"}
ENUM_MAX_N = 16
KNEE_MIN_DISTANCE = 0.05
TABLE_ROWS = 10


def normalise_pair(pair: Sequence[str]) -> Tuple[str, str]:
    """The supported order of a pair ("compliance", "lambda") -> ("lambda", "compliance"); ValueError otherwise."""
    a, b = pair
    for p in PAIRS:
        if (a, b) == p or (b, a) == p:
            return p
    raise ValueError(f"pair {pair} is not supported; supported pairs: {', '.join(f'({x}, {y})' for x, y in PAIRS)}")


def objective_values(pair: Tuple[str, str], n: np.ndarray, lam: np.ndarray, c: np.ndarray, D: np.ndarray
                     ) -> np.ndarray:
    """(P, 2) objective values to MINIMISE (lambda and D negated)."""
    cols = []
    for o in pair:
        if o == "lambda":
            cols.append(-np.asarray(lam, dtype=float))
        elif o == "compliance":
            cols.append(np.asarray(c, dtype=float))
        elif o == "D11":
            cols.append(-np.asarray(D)[:, 0, 0])
        elif o == "D22":
            cols.append(-np.asarray(D)[:, 1, 1])
        elif o == "plies":
            cols.append(np.asarray(n, dtype=float))
    return np.stack(cols, axis=1)


def shown_value(objective: str, f: float) -> float:
    """Objective value as the user reads it (lambda and D positive)."""
    return -f if OBJECTIVE_SENSE[objective] == "max" else f


def _same(a, b) -> bool:
    return all(abs(x - y) <= RTOL * max(abs(x), abs(y), 1e-300) for x, y in zip(a, b))


def front_indices(F: np.ndarray, keys: Optional[Sequence[Tuple[int, ...]]] = None) -> List[int]:
    """Indices of the non-dominated points of F (P, 2), to minimise, sorted by objective 1; one index per distinct
    vector (within a relative 1e-9): the one whose key (the sequence) is the smallest."""
    F = np.asarray(F, dtype=float)
    if len(F) == 0:
        return []
    keys = keys if keys is not None else [()] * len(F)
    order = sorted(range(len(F)), key=lambda i: (F[i, 0], F[i, 1], keys[i]))
    out, best2 = [], np.inf
    for i in order:
        if out and _same(F[out[-1]], F[i]):
            continue                    # same point: the first one (smallest key) is kept
        if not np.isfinite(best2) or F[i, 1] < best2 - RTOL * abs(best2):
            if out and abs(F[i, 0] - F[out[-1], 0]) <= RTOL * max(abs(F[i, 0]), 1e-300):
                out[-1] = i             # objective 1 equal within 1e-9, objective 2 better: it replaces the last
            else:
                out.append(i)
            best2 = F[i, 1]
    # the point of each kept vector: the smallest key among every vector equal to it within 1e-9 (the sort above
    # uses the exact values, so a vector smaller by rounding only could have come first)
    tol = RTOL * np.maximum(np.abs(F), 1e-300)
    res = []
    for i in out:
        same = np.where(np.all(np.abs(F - F[i]) <= np.maximum(tol, tol[i]), axis=1))[0]
        res.append(int(min(same, key=lambda j: keys[j])))
    return res


def knee_index(F: np.ndarray) -> Tuple[Optional[int], float]:
    """(index in F of the knee or None, its scaled distance to the chord); F is a Pareto set sorted by objective 1."""
    F = np.asarray(F, dtype=float)
    if len(F) < 3:
        return None, 0.0
    lo, hi = F.min(axis=0), F.max(axis=0)
    if np.any(hi - lo <= 0):
        return None, 0.0
    G = (F - lo) / (hi - lo)
    a, b = G[0], G[-1]
    d = b - a
    nrm = np.hypot(*d)
    # signed distance, positive on the side of the ideal point (0, 0)
    normal = np.array([d[1], -d[0]]) / nrm
    if normal @ (np.zeros(2) - a) < 0:
        normal = -normal
    dist = (G - a) @ normal
    dist[[0, -1]] = -np.inf
    i = int(np.argmax(dist))
    return (i, float(dist[i])) if dist[i] >= KNEE_MIN_DISTANCE else (None, float(max(dist[i], 0.0)))


def table_rows(n_points: int, knee: Optional[int], k: int = TABLE_ROWS) -> List[int]:
    """At most k indices of a Pareto set of n_points (sorted): every point if n_points <= k, else k points evenly
    spread from one end to the other, the knee included."""
    if n_points <= k:
        return list(range(n_points))
    idx = sorted({int(round(x)) for x in np.linspace(0, n_points - 1, k)})
    if knee is not None and knee not in idx:
        j = min(range(1, len(idx) - 1), key=lambda j: abs(idx[j] - knee))
        idx[j] = knee
    return sorted(set(idx))


class _Archive:
    """Every design analysed: genes -> (n, rs, lam, c, D)."""

    def __init__(self, problem: Problem, ev: Evaluator, enc_decode):
        self.p, self.ev, self.decode = problem, ev, enc_decode
        self.data: Dict[bytes, Tuple] = {}
        self.n_calls = 0

    def evaluate(self, genes: np.ndarray) -> Dict[str, np.ndarray]:
        g = np.atleast_2d(np.asarray(genes, dtype=np.int8))
        self.n_calls += len(g)
        keys = [r.tobytes() for r in g]
        todo = sorted({i for i, k in enumerate(keys) if k not in self.data}, key=lambda i: keys[i])
        seen = set()
        todo = [i for i in todo if not (keys[i] in seen or seen.add(keys[i]))]
        if todo:
            r = self.ev.compute_plies(self.decode(g[todo]), details=True)
            for j, i in enumerate(todo):
                self.data[keys[i]] = (int(r["n_plies"][j]), float(r["rf_strength"][j]), float(r["lam"][j]),
                                      float(r["c"][j]), r["D"][j].copy(), g[i].copy())
        rows = [self.data[k] for k in keys]
        return {"n": np.array([x[0] for x in rows]), "rs": np.array([x[1] for x in rows]),
                "lam": np.array([x[2] for x in rows]), "c": np.array([x[3] for x in rows]),
                "D": np.array([x[4] for x in rows])}

    @property
    def n_unique(self) -> int:
        return len(self.data)


def _points(pair, problem: Problem, halves: List[np.ndarray], n, rs, lam, c, D) -> Dict:
    """Pareto set of the feasible designs among the given ones (halves: ply codes outer -> mid-plane, no EMPTY)."""
    sf = problem.safety_factor
    n, rs, lam, c, D = (np.asarray(x) for x in (n, rs, lam, c, D))
    feas = np.where((rs >= sf) & (lam >= sf))[0]
    F = objective_values(pair, n[feas], lam[feas], c[feas], D[feas]) if len(feas) else np.zeros((0, 2))
    keys = [tuple(int(x) for x in halves[i]) for i in feas]
    fi = front_indices(F, keys)
    pts = []
    for j in fi:
        i = feas[j]
        h = np.asarray(halves[i], dtype=np.int8)
        full = full_laminate(h[None], True)[0]
        pts.append({"half": h.tolist(), "notation": notation(full, True), "n": int(n[i]), "rs": float(rs[i]),
                    "lam": float(lam[i]), "c": float(c[i]), "D11": float(D[i][0, 0]), "D22": float(D[i][1, 1]),
                    "D66": float(D[i][2, 2]), "f": [float(F[j, 0]), float(F[j, 1])],
                    "values": [shown_value(pair[0], F[j, 0]), shown_value(pair[1], F[j, 1])]})
    return {"points": pts, "n_feasible": int(len(feas)), "n_designs": int(len(n))}


def check_pair(problem: Problem, pair) -> Tuple[str, str]:
    pair = normalise_pair(pair)
    if not can_buckle(problem):
        raise ValueError("the loads cannot make the plate buckle (no compression and no shear): the buckling load "
                         "factor is infinite for every laminate, so there is no trade-off with it")
    r = problem.rules
    if not (problem.encoding == "ply" and r.symmetric and r.balanced):
        raise ValueError("pareto: symmetric, balanced laminates with the ply encoding")
    if pair[0] != "plies" and r.n_min != r.n_max:
        raise ValueError(f"the pair {pair} needs a fixed ply count")
    return pair


def run_nsga2_pair(problem: Problem, pair, seed: int = 0, pop_size: int = 40, budget: int = 8000,
                   time_limit: float = 60.0, stall_generations: int = 100) -> Dict:
    """NSGA-II (pymoo, nsga2.py operators: random valid designs, two-point crossover, ga.py mutation, repair) on the
    pair; constraints strength margin >= sf and lambda >= sf (pymoo constraint domination). Returns {"pair",
    "points" (Pareto set of every design analysed, sorted by objective 1), "n_evaluations", "generations",
    "stopped_by", "time_s", ...}."""
    from pymoo.algorithms.moo.nsga2 import NSGA2
    from pymoo.core.problem import Problem as PymooProblem
    from pymoo.operators.survival.rank_and_crowding import RankAndCrowding
    from pymoo.operators.survival.rank_and_crowding.metrics import FunctionalDiversity, calc_crowding_distance
    from pymoo.termination.max_gen import MaximumGenerationTermination
    from .ga import GAConfig, GeneticAlgorithm
    from .nsga2 import _Crossover, _Mutation, _Repair, _Sampling
    t0 = time.perf_counter()
    pair = check_pair(problem, pair)
    sf = problem.safety_factor
    fixed = pair[0] != "plies"
    cfg = GAConfig(objective="max_stiffness") if fixed else GAConfig()
    helper = GeneticAlgorithm(problem, cfg, seed)
    helper.ev.lazy = False
    repairer = helper.repairer
    arch = _Archive(problem, helper.ev, problem.enc.decode)

    class _PairProblem(PymooProblem):
        def __init__(self):
            super().__init__(n_var=helper.n_genes, n_obj=2, n_ieq_constr=2, xl=-1, xu=problem.enc.n_symbols - 1,
                             vtype=int)

        def _evaluate(self, X, out, *args, **kwargs):
            r = arch.evaluate(np.asarray(X, dtype=np.int8))
            out["F"] = objective_values(pair, r["n"], r["lam"], r["c"], r["D"])
            out["G"] = np.column_stack([sf - r["rs"], sf - r["lam"]])

    pp = _PairProblem()
    survival = RankAndCrowding(crowding_func=FunctionalDiversity(calc_crowding_distance, filter_out_duplicates=True))
    algo = NSGA2(pop_size=pop_size, sampling=_Sampling(repairer), crossover=_Crossover(cfg.p_crossover),
                 mutation=_Mutation(helper), repair=_Repair(repairer, np.random.default_rng(seed + 10_000)),
                 survival=survival, eliminate_duplicates=True)
    algo.setup(pp, termination=MaximumGenerationTermination(100000), seed=seed, verbose=False)
    gen, stall, last, stopped = 0, 0, -1, "budget"
    while algo.has_next():
        infills = algo.ask()
        if infills is None or len(infills) == 0:
            stopped = "no new designs"
            break
        algo.evaluator.eval(pp, infills)
        algo.tell(infills=infills)
        gen += 1
        stall = stall + 1 if arch.n_unique == last else 0
        last = arch.n_unique
        if arch.n_unique >= budget:
            stopped = "budget"
            break
        if stall >= stall_generations:
            stopped = "stall"
            break
        if time.perf_counter() - t0 > time_limit:
            stopped = "time limit"
            break
    halves, n, rs, lam, c, D = [], [], [], [], [], []
    for key, (nn, r_s, lm, cc, DD, g) in arch.data.items():
        halves.append(np.array([x for x in problem.enc.decode(g[None])[0] if x != EMPTY], dtype=np.int8))
        n.append(nn)
        rs.append(r_s)
        lam.append(lm)
        c.append(cc)
        D.append(DD)
    res = _points(pair, problem, halves, n, rs, lam, c, D)
    res.update(pair=pair, method="NSGA-II (pymoo) with the GA operators and repair of this project, every analysed "
                                 "design kept", n_evaluations=arch.n_unique, n_calls=arch.n_calls, generations=gen,
               stopped_by=stopped, seed=seed, pop_size=pop_size, budget=budget, time_s=time.perf_counter() - t0)
    return res


def enumerate_front(problem: Problem, pair, max_n: int = ENUM_MAX_N) -> Dict:
    """Exact Pareto set: every valid design of every ply count of the pair (rules.n_min..n_max, all <= max_n) is
    analysed. Raises ValueError when a ply count is above max_n."""
    t0 = time.perf_counter()
    pair = check_pair(problem, pair)
    counts = problem.rules.allowed_ply_counts(problem.enc)
    if max(counts) > max_n:
        raise ValueError(f"enumeration is done for at most {max_n} plies")
    halves, n, rs, lam, c, D = [], [], [], [], [], []
    for N in counts:
        p = fixed_problem(problem, N)
        ev = Evaluator(p)
        ev.lazy = False
        L = N // 2
        H = _digits(0, 4 ** L, 4, L)
        H = H[_valid_mask(p, H)]
        for i in range(0, len(H), 4096):
            r = ev.compute_plies(H[i:i + 4096], details=True)
            halves += list(H[i:i + 4096])
            n += [N] * len(r["rf_strength"])
            rs += list(r["rf_strength"])
            lam += list(r["lam"])
            c += list(r["c"])
            D += list(r["D"])
    res = _points(pair, problem, halves, n, rs, lam, c, D)
    res.update(pair=pair, method="enumeration of every valid design", time_s=time.perf_counter() - t0)
    return res


def compare_fronts(found: List[Dict], exact: List[Dict]) -> Dict:
    """How many exact Pareto points the heuristic set contains (same objective vector within 1e-9), misses, and how
    many of its points are not exact (dominated by an exact point)."""
    def key_in(p, pts):
        return any(_same(p["f"], q["f"]) for q in pts)
    matched = [p for p in exact if key_in(p, found)]
    missing = [p for p in exact if not key_in(p, found)]
    extra = [p for p in found if not key_in(p, exact)]
    return {"n_exact": len(exact), "n_found": len(found), "n_matched": len(matched), "n_missing": len(missing),
            "n_extra": len(extra), "same_sequences": sum(1 for p in exact for q in found
                                                         if _same(p["f"], q["f"]) and p["half"] == q["half"]),
            "missing": [{"notation": p["notation"], "values": p["values"]} for p in missing],
            "extra": [{"notation": p["notation"], "values": p["values"]} for p in extra]}


def solve_pareto(problem: Problem, pair, seed: int = 0, budget: int = 8000, time_limit: float = 60.0,
                 enumerate_max_n: int = ENUM_MAX_N) -> Dict:
    """NSGA-II Pareto set of the pair, its knee, the rows of the table (<= TABLE_ROWS), and, when every ply count is
    <= enumerate_max_n, the exact set and the comparison. "verified": NSGA-II found every exact point and no other."""
    pair = check_pair(problem, pair)
    res = run_nsga2_pair(problem, pair, seed=seed, budget=budget, time_limit=time_limit)
    pts = res["points"]
    F = np.array([p["f"] for p in pts]) if pts else np.zeros((0, 2))
    knee, kd = knee_index(F)
    res.update(knee=knee, knee_distance=kd, table=table_rows(len(pts), knee))
    res["enumeration"] = None
    if max(problem.rules.allowed_ply_counts(problem.enc)) <= enumerate_max_n:
        ex = enumerate_front(problem, pair, max_n=enumerate_max_n)
        cmp_ = compare_fronts(pts, ex["points"])
        res["enumeration"] = dict(cmp_, n_designs=ex["n_designs"], n_feasible=ex["n_feasible"], time_s=ex["time_s"],
                                  exact_points=ex["points"])
    e = res["enumeration"]
    res["verified"] = bool(e and e["n_missing"] == 0 and e["n_extra"] == 0)
    return res
