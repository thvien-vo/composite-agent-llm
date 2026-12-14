"""
modes.py - two more objectives with a fixed ply count (round 3, branch opt-modes):

  "min_compliance"  the stiffest laminate IN THE PLANE: smallest in-plane compliance c = N^T A^-1 N  [N/m]
  "max_bending"     the largest bending stiffness D11 (bending along x), D22 (bending along y) or D66 (twisting) [N m]

Fixed, as in stiffness.py: material, ply thickness t, ply count N, simply supported a x b plate, load case (Nx, Ny, Nxy)
(+Nxy and -Nxy with shear_both_signs). Variables: the stacking sequence of 0, +45, -45, 90 plies under the design rules of
rules.py (symmetric, balanced, >= 10 % of the plies in each family 0 / +-45 / 90, <= 4 identical plies in a row on the
full laminate, the mid-plane run counted twice).
Constraints, as stiffness.py:
  (a) strength margin rs = min(RF Max Stress, RF Tsai-Wu) >= safety factor;
  (b) buckling factor lambda >= safety factor when the load can buckle the plate (stiffness.can_buckle: compression or
      shear), lambda of the Ritz model of the optimisation (problem.ritz_terms, 8 x 8 in the agent). The reported
      buckling factor is the 16 x 16 value with the polynomial check (stiffness.stiffness_record); a design whose 16 x 16
      value is below the safety factor is not reported as a proven optimum (api.result_status).

Order of the designs (best first; two values within a relative 1e-9 are equal, stiffness.RTOL):
  min_compliance: feasible first; the smallest c; then the larger strength margin; then the larger bending stiffness in
                  the main load direction (D11 / D22 / D66 of the largest |Nx|, |Ny|, |Nxy|); then the
                  lexicographically smallest sequence (ply codes 0, +45, -45, 90 from the outer surface to the mid-plane).
                  This is the order of stiffness.py for its compliance objective: with a load that cannot buckle the
                  plate the answer IS stiffness.exact_stiffness (objective max_stiffness then minimises c already).
  max_bending:    feasible first; the largest D_dd; then the larger strength margin; then the sequence.
Problems with no feasible design: if no design meets (a), the largest strength margin (then the objective's bending
stiffness, then the sequence); if designs meet (a) but none meets (b), constraint (b) is relaxed: the best design of the
objective among the designs that meet (a). The status is then "infeasible" (proven when the search finished).

Why the search is exact
  * c and rs depend on the ply counts only (A depends on the counts, B = 0, eps0 = A^-1 N is uniform), so min_compliance
    chooses a ply-count tuple; the stacking order changes D only (bending stiffness and lambda). The program says so in
    its answer: the in-plane stiffness fixes the proportion of the angles, the order is the tie-break.
  * D_dd = sum_k w_k Qbar_dd(s_k) (w_k > 0: weight of the mirrored ply pair at position k): for one tuple the largest
    D_dd of EVERY valid completion of a partial sequence is computed exactly by dynamic programming
    (stiffness.ArrangementDP: remaining counts, last ply, run length; the contiguity rule is part of the moves).
  * lambda <= the Rayleigh-quotient / rearrangement bound of stiffness.PrefixBound for every completion (the proof is in
    stiffness.exact_stiffness, points 1-4); a node whose bound is below the safety factor holds no feasible design.
  * Best-first search over partial sequences ordered by the exact upper bound of D_dd, nodes without a feasible
    completion skipped: the first complete sequence with lambda >= safety factor that leaves the queue has the largest
    D_dd among the feasible sequences (every node still queued has a bound <= its value). The lexicographically smallest
    feasible sequence of the tie window is then found by a depth-first search in ply-code order with the same bounds.
  If the time limit (or max_nodes, for tests) is reached first the result is "incomplete" and never called proven;
  mode_search then runs GA + local search (stiffness.stiffness_search does the same for max_stiffness).
"""
from __future__ import annotations

import heapq
import time
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

from .evaluate import DIRECTION_NAMES, Evaluator, Problem, main_load_direction
from .exhaustive import _count_tuples, _half_weights, _tuple_data, arrange
from .rules import PLY, full_laminate, notation, satisfies
from .stiffness import (RTOL, ArrangementDP, PrefixBound, _count_level, _exact_counts, _lam_nocache, _window,
                        can_buckle, check_problem, direction_values, evaluate_half, exact_stiffness, make_key)

MODES = ("min_compliance", "max_bending")
DIRECTIONS = {"D11": 0, "D22": 1, "D66": 2}
DIRECTION_MEANING = {"D11": "bending stiffness along x", "D22": "bending stiffness along y",
                     "D66": "twisting stiffness"}
LAM_PRUNE = 1e-9            # a node is skipped when its lambda bound is below sf (1 - 1e-9) (rounding of the bound)


class SearchStopped(Exception):
    """The time limit or the node limit was reached."""


def direction_index(direction) -> int:
    if isinstance(direction, (int, np.integer)):
        if int(direction) not in (0, 1, 2):
            raise ValueError("direction index must be 0 (D11), 1 (D22) or 2 (D66)")
        return int(direction)
    if direction not in DIRECTIONS:
        raise ValueError(f"direction must be one of {list(DIRECTIONS)}")
    return DIRECTIONS[direction]


def _tuples(problem: Problem, L: int) -> List[Tuple[int, ...]]:
    """Ply-count tuples (n0, n+45, n-45, n90) of the half laminate that meet balance and the 10 % rule and can be
    arranged within the contiguity rule (exhaustive.arrange, exact)."""
    out = [tuple(int(x) for x in c) for c in _count_tuples(problem, L) if arrange(problem, c) is not None]
    if not out:
        raise ValueError(f"no {2 * L}-ply count tuple meets the design rules")
    return out


class _Ctx:
    """State shared by the searches of one problem: deadline, counters, buckling bounds of every tuple."""

    def __init__(self, problem: Problem, time_limit: float, max_nodes: Optional[int]):
        self.p = problem
        self.sf = problem.safety_factor
        self.t0 = time.perf_counter()
        self.deadline = self.t0 + time_limit
        self.max_nodes = max_nodes
        self.n_nodes = self.n_leaves = self.n_eigen = 0
        self.L = check_problem(problem) // 2
        self.buckle = can_buckle(problem)
        self.ev = Evaluator(problem)
        self.fb, self.data = None, {}
        if self.buckle:
            self.fb, data = _tuple_data(problem, self.ev, self.L)
            self.data = {d["counts"]: d for d in data}

    def tick(self) -> None:
        self.n_nodes += 1
        if (self.n_nodes & 63) == 0 and time.perf_counter() > self.deadline:
            raise SearchStopped("time limit")
        if self.max_nodes is not None and self.n_nodes > self.max_nodes:
            raise SearchStopped("node limit")

    def lam(self, half: Sequence[int]) -> float:
        """Buckling factor of the optimisation model (8 x 8 Ritz, smaller value over +Nxy / -Nxy)."""
        self.n_eigen += 1
        dv = self.fb.dvec(np.asarray(half, dtype=np.int8)[None])
        return float(_lam_nocache(self.ev, dv)[0] / self.fb.factor)

    def modes(self, half: Sequence[int]) -> List[np.ndarray]:
        """Quotient vectors of the critical modes of a design (each one a valid upper bound of lambda for EVERY
        design, stiffness.exact_stiffness point 1): added to the bounds after an infeasible leaf."""
        return self.fb.modes(np.asarray(half, dtype=np.int8)[None])


class _LazyDP(ArrangementDP):
    """stiffness.ArrangementDP (exact largest V over the valid completions) computed only where it is asked, without
    the count of arrangements (for 64 plies the full table of every ply-count tuple takes minutes)."""

    def __init__(self, problem: Problem, counts: Sequence[int], values: Sequence[float], weights: Sequence[float]):
        from functools import lru_cache
        rl, el = problem.rules.run_limits(PLY)
        self.counts = tuple(int(x) for x in counts)
        self.L = L = int(sum(self.counts))
        self.rl = rl or L
        self.el = el if el is not None else self.rl
        self.v = [float(x) for x in values]
        self.w = [float(x) for x in weights]
        self._best = lru_cache(maxsize=None)(self._best_raw)
        self._vmax = None

    @property
    def vmax(self) -> float:
        if self._vmax is None:
            self._vmax = self._best(self.counts, -1, 0)
        return self._vmax


def rearrangement_bound(counts: Sequence[int], values: Sequence[float], weights: Sequence[float]) -> float:
    """Upper bound of V over EVERY arrangement of the counts, contiguity ignored (rearrangement inequality: the largest
    values on the largest weights); cheap, used to order the tuples before their exact table is built."""
    vals = np.sort(np.repeat(np.asarray(values, dtype=float), np.asarray(counts, dtype=int)))[::-1]
    return float(vals @ np.sort(np.asarray(weights, dtype=float))[::-1])


class _TupleSearch:
    """The arrangements of ONE ply-count tuple: V(s) = sum_k w_k v[s_k] (a bending stiffness) under the contiguity rule
    and, when the load can buckle the plate, lambda >= safety factor (see the module doc)."""

    EXTRA_VECTORS = 24        # quotient vectors of infeasible leaves kept in the bound (most recent)
    REBUILD_EVERY = 4         # the bound is rebuilt after this many new vectors

    def __init__(self, ctx: _Ctx, counts: Sequence[int], values: Sequence[float], weights: Sequence[float]):
        self.ctx = ctx
        self.counts = tuple(int(x) for x in counts)
        self.v = [float(x) for x in values]
        self.w = [float(x) for x in weights]
        self.dp = _LazyDP(ctx.p, self.counts, self.v, self.w)
        self.cheap_ub = rearrangement_bound(self.counts, self.v, self.w)
        self.pb, self.lam_ub, self.base, self.extra, self.pending, self.version = None, np.inf, [], [], 0, 0
        if ctx.buckle:
            d = ctx.data.get(self.counts)
            self.lam_ub = float(d["lam_ub"]) if d is not None else np.inf
            self.base = list(d["R"]) if d is not None else []
            if self.base:
                self.pb = PrefixBound(ctx.fb, self.base)

    def learn(self, half) -> None:
        """An infeasible leaf: its critical-mode vectors tighten the lambda bound of the nodes still to be explored."""
        if self.pb is None:
            return
        self.extra = (self.extra + self.ctx.modes(half))[-self.EXTRA_VECTORS:]
        self.pending += 1
        if self.pending >= self.REBUILD_EVERY:
            self.pb = PrefixBound(self.ctx.fb, self.base + self.extra)
            self.version += 1
            self.pending = 0

    def refresh(self, node):
        """A node built with an older bound: its partial sums for the current bound, or None if that bound proves
        that it holds no feasible design."""
        prefix, rem, last, run, vpre, S, ver = node
        if self.pb is None or ver == self.version:
            return node
        k = len(prefix)
        S = self.pb.partial(np.array([prefix], dtype=np.int16), k)[0] if k else np.zeros(self.pb.J)
        if float(self.pb.bound(S[None], np.array([rem]), k)[0]) < self.ctx.sf * (1 - LAM_PRUNE):
            return None
        return prefix, rem, last, run, vpre, S, self.version

    @property
    def may_be_feasible(self) -> bool:
        """False when the count-level bound of lambda already proves that no arrangement meets the safety factor."""
        return not self.ctx.buckle or self.lam_ub >= self.ctx.sf * (1 - LAM_PRUNE)

    def root(self):
        J = self.pb.J if self.pb is not None else 0
        return (), self.counts, -1, 0, 0.0, np.zeros(J), self.version

    def children(self, node):
        """Valid children (s, node, upper bound of V over its completions); nodes without a valid completion or whose
        lambda bound is below the safety factor are left out."""
        prefix, rem, last, run, vpre, S, _ = node
        k = len(prefix)
        out = []
        for s, nrem, nrun in self.dp._moves(rem, last, run):
            sub = self.dp._best(nrem, s, nrun)
            if sub == -np.inf:
                continue
            v2 = vpre + self.w[k] * self.v[s]
            S2 = S
            if self.pb is not None:
                S2 = S + self.w[k] * self.pb.G[s]
                lb = float(self.pb.bound(S2[None], np.array([nrem]), k + 1)[0])
                if lb < self.ctx.sf * (1 - LAM_PRUNE):
                    continue
            out.append((s, (prefix + (s,), nrem, s, nrun, v2, S2, self.version), v2 + sub))
        return out

    def feasible_leaf(self, prefix: Tuple[int, ...]) -> bool:
        self.ctx.n_leaves += 1
        if not self.ctx.buckle:
            return True
        ok = self.ctx.lam(prefix) >= self.ctx.sf
        if not ok:
            self.learn(prefix)
        return ok

    def lex_first(self, thr: float) -> Optional[np.ndarray]:
        """Lexicographically smallest feasible arrangement with V >= thr (None if there is none)."""
        if not self.ctx.buckle:
            return self.dp.lex_smallest(thr)
        L = len(self.w)

        def go(node):
            self.ctx.tick()
            node = self.refresh(node)
            if node is None:
                return None
            if len(node[0]) == L:
                return node[0] if self.feasible_leaf(node[0]) else None
            for s, child, bound in self.children(node):        # ply codes in increasing order
                if bound < thr:
                    continue
                r = go(child)
                if r is not None:
                    return r
            return None

        if self.dp.vmax < thr or not self.may_be_feasible:
            return None
        r = go(self.root())
        return None if r is None else np.array(r, dtype=np.int8)


def _best_first(searches: List[_TupleSearch], ctx: _Ctx) -> Optional[Tuple[int, float, np.ndarray]]:
    """Over the arrangements of several tuples: the feasible one with the largest V -> (index of its search, V, half),
    or None when none is feasible (proven). Best first by the exact upper bound of V."""
    heap, cnt = [], 0
    for i, s in enumerate(searches):
        if s.may_be_feasible:
            heap.append((-s.cheap_ub, cnt, i, s.root()))      # cheap bound first; the exact table when expanded
            cnt += 1
    heapq.heapify(heap)
    while heap:
        negb, _, i, node = heapq.heappop(heap)
        ctx.tick()
        s = searches[i]
        node = s.refresh(node)
        if node is None:
            continue
        if len(node[0]) == len(s.w):
            if s.feasible_leaf(node[0]):
                return i, node[4], np.array(node[0], dtype=np.int8)
            continue
        for _, child, bound in s.children(node):
            cnt += 1
            heapq.heappush(heap, (-bound, cnt, i, child))
    return None


def _value(half: Sequence[int], values: Sequence[float], weights: Sequence[float]) -> float:
    return float(sum(w * values[int(s)] for w, s in zip(weights, half)))


def _no_strength(problem: Problem, tuples, rs_t: np.ndarray, values, weights) -> Tuple[np.ndarray, Tuple[int, ...]]:
    """No design meets the strength constraint: the largest strength margin, then the largest V, then the sequence."""
    keep = _window(np.arange(len(tuples)), rs_t)
    dps = {int(i): ArrangementDP(problem, tuples[i], values, weights) for i in keep}
    vmax = max(dp.vmax for dp in dps.values())
    thr = vmax - RTOL * abs(vmax)
    arrs = {i: dp.lex_smallest(thr) for i, dp in dps.items() if dp.vmax >= thr}
    i_best = min(arrs, key=lambda i: tuple(arrs[i].tolist()))
    return arrs[i_best], tuples[i_best]


def _relaxed_bending(problem: Problem, tuples, rs_t: np.ndarray, values, weights) -> Tuple[np.ndarray, Tuple[int, ...]]:
    """The largest V among the designs that meet the strength constraint, lambda ignored: the answer of max_bending
    when the load cannot buckle the plate, and the design shown when no design meets the buckling constraint. Tuples
    in decreasing order of the cheap bound; the exact table of a tuple is built only while its bound can still reach
    the best value found (exact: the cheap bound is an upper bound)."""
    sf = problem.safety_factor
    idx = [int(i) for i in np.where(rs_t >= sf)[0]]
    ub = {i: rearrangement_bound(tuples[i], values, weights) for i in idx}
    dps, best = {}, -np.inf
    for i in sorted(idx, key=lambda i: -ub[i]):
        if ub[i] < best - RTOL * abs(best):
            break
        dps[i] = _LazyDP(problem, tuples[i], values, weights)
        best = max(best, dps[i].vmax)
    thr = best - RTOL * abs(best)
    cand = np.array([i for i, dp in dps.items() if dp.vmax >= thr])
    keep = _window(cand, rs_t[cand])
    arrs = {int(i): dps[int(i)].lex_smallest(thr) for i in keep}
    i_best = min(arrs, key=lambda i: tuple(arrs[i].tolist()))
    return arrs[i_best], tuples[i_best]


def _record(problem: Problem, mode: str, half, counts, status: str, complete: bool, ctx_stats: Dict, t0: float,
            method: str, direction: str, max_rs: float, reason: Optional[str], extra: Optional[Dict] = None) -> Dict:
    """Common result of both modes (values of the optimisation model; stiffness_record adds the reported ones)."""
    half = np.asarray(half, dtype=np.int8)
    m = evaluate_half(problem, half)
    sf = problem.safety_factor
    full = full_laminate(half[None], True)[0]
    assert satisfies(full, problem.rules)
    d = DIRECTIONS[direction]
    feasible = bool(m["rf_strength"] >= sf and m["lam"] >= sf)
    value = m["c"] if mode == "min_compliance" else float(m["D"][d, d])
    out = {"mode": mode, "status": status, "complete": complete, "proven": complete, "feasible": feasible,
           "half": half.tolist(), "full": full.tolist(), "notation": notation(full, True), "counts": tuple(counts),
           "lam": m["lam"], "c": m["c"], "rf_strength": m["rf_strength"], "D": m["D"].tolist(),
           "D11": float(m["D"][0, 0]), "D22": float(m["D"][1, 1]), "D66": float(m["D"][2, 2]),
           "value": float(value), "value_meaning": "c [N/m]" if mode == "min_compliance" else f"{direction} [N m]",
           "direction": direction, "method": method, "max_rf_strength": float(max_rs),
           "infeasible_reason": None if feasible else reason, "time_s": time.perf_counter() - t0, **ctx_stats}
    if extra:
        out.update(extra)
    return out


def _stats(ctx: Optional[_Ctx]) -> Dict:
    if ctx is None:
        return {"n_nodes": 0, "n_leaves": 0, "n_eigen": 0}
    return {"n_nodes": ctx.n_nodes, "n_leaves": ctx.n_leaves, "n_eigen": ctx.n_eigen}


def _strength_reason(sf: float, max_rs: float) -> str:
    return f"no design meets the strength constraint: largest strength margin {max_rs:.4g} < {sf:g}"


BUCKLING_REASON = ("buckling: no design that meets the strength constraint reaches a buckling factor >= {sf:g} "
                   "(Ritz 8x8 model; proven by the exact search)")


def solve_min_compliance(problem: Problem, time_limit: float = 30.0, max_nodes: Optional[int] = None) -> Dict:
    """Exact search of the objective min_compliance (module doc). Returns {"status": "optimal" | "infeasible" |
    "incomplete", "complete", "proven", "feasible", "half", "full", "notation", "lam" (8x8), "c", "rf_strength", "D",
    "value", "counts", "method", ...}; "incomplete": the best design found so far ("half" None if there is none)."""
    t0 = time.perf_counter()
    n = check_problem(problem)
    L = n // 2
    sf = problem.safety_factor
    dname = DIRECTION_NAMES[main_load_direction(problem.loads)]
    if not can_buckle(problem):
        # no buckling constraint: the compliance objective of stiffness.py, the same answer
        ex = exact_stiffness(problem, time_limit=time_limit)
        out = _record(problem, "min_compliance", ex["half"], ex["counts"], ex["status"], True, _stats(None), t0,
                      ex["method"] + " (stiffness.exact_stiffness, compliance objective)", dname,
                      ex["max_rf_strength"], ex["infeasible_reason"])
        out.update(main_direction=dname, n_count_tuples=ex["n_count_tuples"], buckling_constraint=False)
        return out
    tuples = _tuples(problem, L)
    rs_t, c_t = _count_level(problem, tuples)
    max_rs = float(np.max(rs_t))
    d, vals, w = direction_values(problem)
    base = {"main_direction": dname, "n_count_tuples": len(tuples), "buckling_constraint": True,
            "n_tuples_strength_ok": int(np.sum(rs_t >= sf))}
    if not np.any(rs_t >= sf):
        ex = _exact_counts(problem, tuples, rs_t, c_t, "compliance", 1)
        return _record(problem, "min_compliance", ex["half"], ex["counts"], "infeasible", True, _stats(None), t0,
                       ex["method"], dname, max_rs, _strength_reason(sf, max_rs), base)
    ctx = None
    feas: List[Tuple[int, float, _TupleSearch, np.ndarray]] = []
    try:
        ctx = _Ctx(problem, max(0.0, time_limit - (time.perf_counter() - t0)), max_nodes)
        cstar = None
        for i in np.argsort(c_t, kind="stable"):
            if rs_t[i] < sf:
                continue
            if cstar is not None and c_t[i] > cstar + RTOL * abs(cstar):
                break
            srch = _TupleSearch(ctx, tuples[i], vals, w)
            if not srch.may_be_feasible:
                continue
            r = _best_first([srch], ctx)
            if r is None:
                continue
            feas.append((int(i), r[1], srch, r[2]))
            if cstar is None:
                cstar = float(c_t[i])
        if not feas:     # proven: no design meets both constraints -> buckling relaxed (smallest c meeting strength)
            ex = _exact_counts(problem, tuples, rs_t, c_t, "compliance", 1)
            return _record(problem, "min_compliance", ex["half"], ex["counts"], "infeasible", True, _stats(ctx), t0,
                           "exact search (count tuples by c, best-first over the arrangements); no feasible design: "
                           "buckling constraint relaxed", dname, max_rs, BUCKLING_REASON.format(sf=sf), base)
        ids = np.array([f[0] for f in feas])
        vb = np.array([f[1] for f in feas])
        pos = np.arange(len(feas))
        keep = _window(pos, rs_t[ids])
        keep = _window(keep, vb[keep])
        vmax = float(np.max(vb[keep]))
        thr = vmax - RTOL * abs(vmax)
        cands = []
        for j in keep:
            h = feas[j][2].lex_first(thr)
            if h is not None:
                cands.append((tuple(h.tolist()), feas[j][0]))
        h, i_best = min(cands)
        method = (f"exact: count tuples by c (c depends on the ply counts only); arrangements best-first by the exact "
                  f"bound of {dname} with proven lambda bounds; ties: strength margin, {dname} (main load direction), "
                  "sequence")
        return _record(problem, "min_compliance", h, tuples[i_best], "optimal", True, _stats(ctx), t0, method, dname,
                       max_rs, None, dict(base, n_tied_count_tuples=len(keep)))
    except SearchStopped as e:
        base.update(stop_reason=str(e))
        if feas:
            i, v, s, h = feas[0]
            return _record(problem, "min_compliance", h, tuples[i], "incomplete", False, _stats(ctx), t0,
                           "exact search stopped (" + str(e) + ")", dname, max_rs, None, base)
        out = {"mode": "min_compliance", "status": "incomplete", "complete": False, "proven": False, "feasible": False,
               "half": None, "full": None, "notation": "", "time_s": time.perf_counter() - t0,
               "method": "exact search stopped (" + str(e) + ") before a feasible design was found",
               "max_rf_strength": max_rs, "direction": dname, **_stats(ctx), **base}
        return out


def solve_max_bending(problem: Problem, direction: str, time_limit: float = 30.0,
                      max_nodes: Optional[int] = None) -> Dict:
    """Exact search of the objective max_bending (module doc); direction "D11", "D22" or "D66". Same keys as
    solve_min_compliance."""
    t0 = time.perf_counter()
    n = check_problem(problem)
    L = n // 2
    sf = problem.safety_factor
    dname = direction if isinstance(direction, str) else DIRECTION_NAMES[direction_index(direction)]
    d = direction_index(dname)
    vals = Evaluator(problem).Qb[:, d, d].copy()
    w = _half_weights(L, problem.ply_thickness)
    tuples = _tuples(problem, L)
    rs_t, _ = _count_level(problem, tuples)
    max_rs = float(np.max(rs_t))
    base = {"n_count_tuples": len(tuples), "n_tuples_strength_ok": int(np.sum(rs_t >= sf))}
    if not np.any(rs_t >= sf):
        h, cnt = _no_strength(problem, tuples, rs_t, vals, w)
        base["buckling_constraint"] = can_buckle(problem)
        return _record(problem, "max_bending", h, cnt, "infeasible", True, _stats(None), t0,
                       f"count-level enumeration: largest strength margin, then {dname} (exact dynamic programming), "
                       "then the sequence", dname, max_rs, _strength_reason(sf, max_rs), base)
    if not can_buckle(problem):
        h, cnt = _relaxed_bending(problem, tuples, rs_t, vals, w)
        base["buckling_constraint"] = False
        return _record(problem, "max_bending", h, cnt, "optimal", True, _stats(None), t0,
                       f"exact: largest {dname} of every tuple by dynamic programming over its valid arrangements "
                       "(the load cannot buckle the plate)", dname, max_rs, None, base)
    base["buckling_constraint"] = True
    ctx = None
    try:
        ctx = _Ctx(problem, max(0.0, time_limit - (time.perf_counter() - t0)), max_nodes)
        idx = [int(i) for i in np.where(rs_t >= sf)[0]]
        searches = [_TupleSearch(ctx, tuples[i], vals, w) for i in idx]
        r = _best_first(searches, ctx)
        if r is None:
            h, cnt = _relaxed_bending(problem, tuples, rs_t, vals, w)
            return _record(problem, "max_bending", h, cnt, "infeasible", True, _stats(ctx), t0,
                           f"exact search (best-first by the exact bound of {dname}, proven lambda bounds); no feasible "
                           "design: buckling constraint relaxed", dname, max_rs, BUCKLING_REASON.format(sf=sf), base)
        vstar = float(r[1])
        thr = vstar - RTOL * abs(vstar)
        cands = []
        for j, s in enumerate(searches):
            if not s.may_be_feasible or s.cheap_ub < thr or s.dp.vmax < thr:
                continue
            h = s.lex_first(thr)
            if h is not None:
                cands.append((idx[j], h))
        ci = np.array([c[0] for c in cands])
        keep = _window(np.arange(len(cands)), rs_t[ci])
        h, i_best = min((tuple(cands[j][1].tolist()), cands[j][0]) for j in keep)
        return _record(problem, "max_bending", h, tuples[i_best], "optimal", True, _stats(ctx), t0,
                       f"exact: best-first over the arrangements of every ply-count tuple by the exact bound of {dname} "
                       "(dynamic programming), proven lambda bounds; ties: strength margin, sequence", dname, max_rs,
                       None, dict(base, n_tied_count_tuples=len(keep)))
    except SearchStopped as e:
        base.update(stop_reason=str(e))
        return {"mode": "max_bending", "status": "incomplete", "complete": False, "proven": False, "feasible": False,
                "half": None, "full": None, "notation": "", "time_s": time.perf_counter() - t0,
                "method": "exact search stopped (" + str(e) + ") before the best feasible design was proven",
                "max_rf_strength": max_rs, "direction": dname, **_stats(ctx), **base}


def solve(problem: Problem, mode: str, direction: Optional[str] = None, time_limit: float = 30.0,
          max_nodes: Optional[int] = None) -> Dict:
    if mode == "min_compliance":
        return solve_min_compliance(problem, time_limit=time_limit, max_nodes=max_nodes)
    if mode == "max_bending":
        if direction is None:
            raise ValueError("max_bending needs a direction: D11 (along x), D22 (along y) or D66 (twisting)")
        return solve_max_bending(problem, direction, time_limit=time_limit, max_nodes=max_nodes)
    raise ValueError(f"mode must be one of {MODES}")


def ga_kind(mode: str) -> str:
    """Kind of the GA order (stiffness.make_key / rank_order / select) of a mode."""
    return "compliance" if mode == "min_compliance" else "bending"


def mode_search(problem: Problem, mode: str, direction: Optional[str] = None, time_limit: float = 30.0, seed: int = 0,
                budget: int = 10000, max_nodes: Optional[int] = None) -> Dict:
    """Search used by the design agent (as stiffness.stiffness_search): the exact search within time_limit (proven when
    it finishes); otherwise GA + local search with a fixed seed, and the better of the two designs (never proven).
    Returns {"status": "optimal" | "infeasible" | "best found" | "no feasible design found", "proven", "full",
    "exact", "ga", "mode", "direction", "time_s"}."""
    from .ga import GAConfig, GeneticAlgorithm
    t0 = time.perf_counter()
    check_problem(problem)
    sf = problem.safety_factor
    ex = solve(problem, mode, direction, time_limit=time_limit, max_nodes=max_nodes)
    keys = ("status", "complete", "time_s", "method", "lam", "c", "value", "stop_reason", "n_nodes", "n_leaves",
            "n_eigen", "n_count_tuples", "infeasible_reason", "buckling_constraint")
    exs = {k: ex.get(k) for k in keys}
    dname = ex["direction"]
    if ex["complete"]:
        return {"status": ex["status"], "proven": True, "full": ex["full"], "exact": exs, "ga": None, "mode": mode,
                "direction": dname, "time_s": time.perf_counter() - t0}
    kind = ga_kind(mode)
    d = direction_index(dname)
    cfg = GAConfig(budget=budget, local_search=True, objective="max_stiffness", stiffness_kind=kind, direction=d)
    g = GeneticAlgorithm(problem, cfg, seed).run()
    gh = [int(x) for x in g["best_genes"] if x >= 0]
    kg = make_key(kind, sf, g["rf_strength"], g["lam"], g["c"], gh, g["ddir"])
    half = gh
    if ex.get("half") is not None:
        m = evaluate_half(problem, ex["half"])
        ke = make_key(kind, sf, m["rf_strength"], m["lam"], m["c"], ex["half"], float(m["D"][d, d]))
        from .stiffness import key_better
        if not key_better(kg, ke):
            half = ex["half"]
    full = full_laminate(np.array(half, dtype=np.int8)[None], True)[0]
    m = evaluate_half(problem, half)
    feasible = bool(m["rf_strength"] >= sf and m["lam"] >= sf)
    return {"status": "best found" if feasible else "no feasible design found", "proven": False,
            "full": full.tolist(), "exact": exs, "mode": mode, "direction": dname,
            "ga": {"lam": g["lam"], "c": g["c"], "rf_strength": g["rf_strength"], "feasible": g["feasible"],
                   "ddir": g["ddir"], "time_s": g["time_s"], "seed": seed, "budget": budget},
            "time_s": time.perf_counter() - t0}


STATUS4 = ("proven_optimal", "feasible_not_proven", "infeasible", "timeout_no_design")


def status4(search_status: str, proven: bool, feasible: bool) -> str:
    """The four result words of the opt-modes answers (api.result_status): proven_optimal, feasible_not_proven,
    infeasible (proven), timeout_no_design. feasible: the reported design meets the safety factor (strength margin and
    the REPORTED 16 x 16 buckling factor)."""
    if proven and search_status == "infeasible":
        return "infeasible"
    if proven and search_status == "optimal" and feasible:
        return "proven_optimal"
    return "feasible_not_proven" if feasible else "timeout_no_design"


def objective_value(mode: str, direction: Optional[str], c: float, D) -> float:
    """The quantity of the objective: c [N/m] (min_compliance) or D_dd [N m] (max_bending)."""
    if mode == "min_compliance":
        return float(c)
    d = direction_index(direction)
    return float(np.asarray(D)[d][d])


def mode_record(problem: Problem, half: Sequence[int], mode: str, direction: Optional[str], search: Dict) -> Dict:
    """Result line of a design of the new modes: the record of stiffness.stiffness_record (reported 16 x 16 buckling
    factor, polynomial Ritz p = 16 check, strength margin, D, quasi-isotropic laminate with the same N) plus the
    objective of the mode, its value for the quasi-isotropic laminate with the same N and the difference in %
    (positive = better: lower c, higher D_dd), and the four-word status."""
    from .stiffness import OBJECTIVE, stiffness_record
    rec = stiffness_record(problem, half, search["status"], search["proven"], search.get("time_s", 0.0),
                           objective=OBJECTIVE, poly=True)
    m = evaluate_half(problem, half)
    value = objective_value(mode, direction, m["c"], m["D"])
    rec.update(mode=mode, direction=direction, value=value,
               value_name="in-plane compliance" if mode == "min_compliance" else
               {"D11": "bending stiffness D11", "D22": "bending stiffness D22", "D66": "twisting stiffness D66"}[direction],
               value_unit="N/m" if mode == "min_compliance" else "N m")
    q = rec.get("qi")
    if q is not None:
        qv = q["c_N_per_m"] if mode == "min_compliance" else q[f"{direction}_Nm"]
        rec["qi_value"] = float(qv)
        rec["vs_qi_pct"] = (100.0 * (1.0 - value / qv) if mode == "min_compliance" else 100.0 * (value / qv - 1.0))
    else:
        rec["qi_value"] = None
        rec["vs_qi_pct"] = None
    rec["status4"] = status4(search["status"], search["proven"], bool(rec["feasible"]))
    return rec
