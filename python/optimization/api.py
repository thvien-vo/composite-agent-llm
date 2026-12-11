"""
api.py - entry point of Layer 1 (reused by Layer 2 / Layer 3).

    from optimization import optimize
    res = optimize({"Nx": -1e4, "Ny": -5e3, "Nxy": 0}, material="IM7/8552", method="ga", seed=1)
    print(res.summary())

method: "exhaustive" (exact; count-level enumeration when there is no buckling, else full enumeration within
time_limit), "ga" (single objective: fewest plies, then largest margin), "nsga2" (pymoo, plies vs margin).
Never returns a rule-violating or infeasible design silently: see OptimizationResult.status.
  method "exhaustive" (exact search):
    "proven_optimal"       the design meets the safety factor and is proven to be the best one;
    "feasible_not_proven"  the search stopped (time limit, arrangement cap) with a design that meets the safety factor:
                           the best design found, with the gap to the proven bound when there is one;
    "infeasible"           PROVEN: no design of the ply range meets the safety factor (the best one is returned);
    "timeout_no_design"    the search stopped before it found a design that meets the safety factor. Not a proof that
                           there is none; the best design found is returned (stacking_deg is empty if none was found).
  methods "ga" / "nsga2" (heuristics, they prove nothing): "feasible" or "no feasible design found".
The exact searches themselves (exhaustive.py, stiffness.py) and design_search keep their own status words ("optimal",
"unknown (time limit)", "incomplete", "best found", ...); OptimizationResult.search_status keeps that word.

objective: "min_plies" (default, fewest plies: the behaviour above), "max_margin" (largest safety margin for a
fixed ply count) or "max_stiffness" (fixed ply count, stiffest laminate: largest buckling factor, or smallest
in-plane compliance when the load cannot buckle the plate; see stiffness.py). fixed_plies = N fixes the ply count
of the last two; max_stiffness without it uses the smallest quasi-isotropic laminate [0/45/-45/90]_ks that meets the
constraints, else the fewest plies of the objective min_plies (stiffness.resolve_ply_count). For max_stiffness the
exact search may stop at the time limit: search_status "incomplete" with the gap to the open bound, never proven; it is
proven in the 8x8 Ritz model and the buckling factor reported is the 16 x 16 value (stiffness.solve_max_stiffness).
"""
from __future__ import annotations

import time
from dataclasses import asdict, dataclass, field
from typing import Dict, List, Mapping, Optional, Sequence, Tuple, Union

import numpy as np

from .evaluate import Plate, Problem, analyze_design
from .exhaustive import exact_full, exhaustive, strength_only_exact
from .ga import GAConfig, GeneticAlgorithm
from .material import DEFAULT_PLY_THICKNESS, Material, get_material
from .rules import ANGLES as ANGLES_, Rules, check_rules, full_laminate, notation


@dataclass
class OptimizationResult:
    """Structured result of one optimization run (SI units; angles in degrees, ply 1 = bottom)."""
    method: str
    seed: Optional[int]
    status: str                             # see the module doc
    feasible: bool
    stacking_deg: List[float]               # empty (n_plies 0, margin None) when the search found no design at all
    notation: str
    n_plies: int
    thickness_mm: float
    margin: Optional[float]
    safety_factor: float
    rf: Dict[str, float]
    governing_criterion: str
    critical_ply: Optional[int]
    critical_angle: Optional[float]
    buckling_mode: Optional[Tuple[int, int]]
    buckling_ritz_with_shear: Optional[float]
    D16_over_D11: Optional[float]
    D26_over_D22: Optional[float]
    rules_check: Dict[str, bool]
    n_evaluations: int
    n_calls: int
    runtime_s: float
    history: List[Dict] = field(default_factory=list)
    pareto: List[Dict] = field(default_factory=list)
    per_n: List[Dict] = field(default_factory=list)
    hit_evals: Optional[int] = None
    matlab: Optional[Dict] = None
    warnings: List[str] = field(default_factory=list)
    problem: Dict = field(default_factory=dict)
    objective: str = "min_plies"
    stiffness: Optional[Dict] = None        # max_stiffness / max_margin with a fixed ply count: stiffness_record()
    search_status: str = ""                 # the status word of the search itself, with the reason it stopped
    n_lower_bound: Optional[int] = None     # min_plies, exact search not finished: proven lower bound of the ply count
    gap: Optional[float] = None             # exact search not finished: distance to the proven bound, in gap_unit
    gap_unit: str = ""                      # "plies" (min_plies) or "relative" ((bound - value) / |value|)

    def to_dict(self) -> Dict:
        return asdict(self)

    def summary(self) -> str:
        gap = ""
        if self.gap is not None:
            gap = f"   gap: {self.gap:g} plies" if self.gap_unit == "plies" else f"   gap: {100 * self.gap:.3g} %"
        head = (f"[{self.method}{'' if self.seed is None else f' seed {self.seed}'}] status: {self.status}"
                + (f" ({self.search_status})" if self.search_status.startswith("not proven") else "") + gap)
        if not self.stacking_deg:
            return "\n".join([head, "  no design found"] + [f"  [warning] {w}" for w in self.warnings])
        lines = [head,
                 f"  stacking : {self.notation}   ({self.n_plies} plies, {self.thickness_mm:.4g} mm)",
                 f"  margin   : {self.margin:.4f}  (required >= {self.safety_factor})  governed by "
                 f"{self.governing_criterion}" + (f", ply {self.critical_ply} ({self.critical_angle:g} deg)"
                                                  if self.critical_ply else "")
                 + (f", mode (m,n)={self.buckling_mode}" if self.governing_criterion == "buckling" else ""),
                 "  RF       : " + ", ".join(f"{k}={v:.4g}" for k, v in self.rf.items()),
                 f"  |D16|/D11={self.D16_over_D11:.3f}  |D26|/D22={self.D26_over_D22:.3f}  "
                 + ("(buckling: Ritz with D16, D26)" if self.problem.get("buckling_model") == "ritz_full"
                    else "(closed-form buckling ignores D16, D26)"),
                 f"  evaluations: {self.n_evaluations}  time: {self.runtime_s:.2f} s"]
        if self.stiffness is not None:
            s = self.stiffness
            qi = s.get("qi")
            lines.append(f"  objective: {self.objective}   N = {s['N']} plies   lambda = {s['lambda']:.6g}   "
                         f"c = {s['c_N_per_m']:.6g} N/m   strength margin = {s['strength_margin']:.6g}   "
                         f"proven: {s['proven']}" + (f"   gap: {100 * s['gap']:.3g} %" if s.get("gap") else ""))
            if qi:
                lines.append(f"  vs {qi['notation']}: lambda = {qi['lambda']:.6g}, c = {qi['c_N_per_m']:.6g} N/m"
                             + (f" -> {s['improvement_vs_qi_pct']:+.3g} % ({s['improvement_vs_qi_meaning']})"
                                if s.get("improvement_vs_qi_pct") is not None else ""))
        if self.matlab is not None:
            lines.append(f"  MATLAB check: {'PASS' if self.matlab['pass'] else 'FAIL'}  margin MATLAB = "
                         f"{self.matlab['margin_matlab']:.6g}")
        for w in self.warnings:
            lines.append(f"  [warning] {w}")
        return "\n".join(lines)


def _loads_tuple(loads) -> Tuple[float, float, float]:
    if isinstance(loads, Mapping):
        for k in ("Mx", "My", "Mxy"):
            if float(loads.get(k, 0.0)) != 0.0:
                raise ValueError("Layer 1 handles in-plane loads only (Mx = My = Mxy = 0)")
        return float(loads.get("Nx", 0.0)), float(loads.get("Ny", 0.0)), float(loads.get("Nxy", 0.0))
    t = tuple(float(x) for x in loads)
    if len(t) != 3:
        raise ValueError("loads = (Nx, Ny, Nxy) in N/m")
    return t


def make_problem(loads, material: Union[str, Material, None] = "IM7/8552", rules: Optional[Rules] = None,
                 safety_factor: float = 1.5, plate: Optional[Plate] = None,
                 ply_thickness: float = DEFAULT_PLY_THICKNESS, encoding: str = "ply",
                 criteria: Sequence[str] = ("max_stress", "tsai_wu", "buckling"), f12_star: float = -0.5,
                 buckling_model: str = "ritz_full", **kw) -> Problem:
    mat = get_material(material or "IM7/8552") if not isinstance(material, Material) else material
    return Problem(loads=_loads_tuple(loads), material=mat, rules=rules or Rules(), safety_factor=safety_factor,
                   plate=plate or Plate(), ply_thickness=ply_thickness, encoding=encoding,
                   criteria=tuple(criteria), f12_star=f12_star, buckling_model=buckling_model, **kw)


def warnings_for(problem: Problem) -> List[str]:
    Nx, Ny, Nxy = problem.loads
    w = list(problem.material.warnings)
    if "buckling" in problem.criteria and problem.buckling_model == "ritz_full":
        if not problem.has_compression:
            w.append("no compression and no shear -> buckling not checked")
        w.append("buckling: Rayleigh-Ritz double sine series with D16, D26 (upper bound; the series does not satisfy "
                 "the zero-moment edge condition when D16, D26 != 0, so it converges slowly)")
    if "buckling" in problem.criteria and problem.buckling_model == "closed_form":
        if Nx >= 0 and Ny >= 0:
            w.append("no compressive load -> buckling not checked (closed form needs Nx < 0 or Ny < 0)")
        if Nxy != 0:
            w.append("Nxy is not part of the closed-form buckling check (shear buckling ignored); "
                     "see buckling_ritz_with_shear for a Ritz estimate that includes Nxy")
    if not problem.rules.symmetric and "buckling" in problem.criteria:
        w.append("non-symmetric laminates: closed-form buckling uses D only (B coupling ignored)")
    if problem.both_signs:
        w.append("shear checked in both directions: strength and buckling for +Nxy and -Nxy, the smaller RF counts")
    return w


def result_status(search_status: str, feasible: bool) -> str:
    """Status of a result (module doc) from the status word of the search and from the design it returned (feasible:
    margin >= safety factor). "infeasible" is kept for a proof: a search that only stopped says nothing about it."""
    if search_status in ("feasible", "infeasible (heuristic)"):          # GA, NSGA-II
        return "feasible" if feasible else "no feasible design found"
    if search_status.startswith("infeasible"):
        return "infeasible"
    if search_status == "optimal" and feasible:
        return "proven_optimal"
    # the search stopped; or it ended, but the reported margin (16 x 16 buckling terms) of its design is below the
    # safety factor, which the search (8 x 8 terms) does not see: neither an optimum nor a proof that none exists
    return "feasible_not_proven" if feasible else "timeout_no_design"


def _no_design_result(problem: Problem, method: str, search_status: str, n_eval: int, runtime: float,
                      **extra) -> OptimizationResult:
    """Result of an exact search that has no design to show (stopped before the first one, or no design of the ply
    range meets the design rules)."""
    status = result_status(search_status, False)
    reason = ("no design of the ply range meets the design rules" if status == "infeasible"
              else f"search {search_status}: no design found yet; this is not a proof that there is none")
    return OptimizationResult(
        method=method, seed=None, status=status, feasible=False, stacking_deg=[], notation="", n_plies=0,
        thickness_mm=0.0, margin=None, safety_factor=problem.safety_factor, rf={}, governing_criterion="",
        critical_ply=None, critical_angle=None, buckling_mode=None, buckling_ritz_with_shear=None, D16_over_D11=None,
        D26_over_D22=None, rules_check={}, n_evaluations=int(n_eval), n_calls=int(n_eval), runtime_s=float(runtime),
        warnings=warnings_for(problem) + [reason], problem=problem.describe(), search_status=search_status, **extra)


def result_from_design(problem: Problem, full: Sequence[int], method: str, seed: Optional[int], status: str,
                       n_eval: int, n_calls: int, runtime: float, verify_matlab: bool = False,
                       report_lambda: bool = False, **extra) -> OptimizationResult:
    """status: the status word of the search ("optimal", "infeasible" = proven, "feasible" = heuristic, anything else
    = not proven); the status of the result follows from it and from the margin of the design (result_status).
    report_lambda: rf["buckling"] and the margin use the reported 16 x 16 buckling factor (objective
    max_stiffness; see evaluate.analyze_design); False keeps the rule of the fewest-plies study."""
    det = analyze_design(problem, full, report_lambda=report_lambda)
    chk = check_rules(full, problem.rules)
    feasible = det["margin"] >= problem.safety_factor
    warns = warnings_for(problem)
    if not all(chk.values()):
        warns.append(f"DESIGN RULES VIOLATED: {chk}")
    final = result_status(status, bool(feasible))
    if not feasible:
        warns.append(("INFEASIBLE (proven)" if final == "infeasible" else "NOT PROVEN INFEASIBLE")
                     + f": no design with margin >= {problem.safety_factor} found in "
                     f"{problem.rules.n_min}-{problem.rules.n_max} plies; best design found is reported "
                     f"(margin {det['margin']:.4f})")
    res = OptimizationResult(
        method=method, seed=seed, status=final, search_status=status,
        feasible=bool(feasible), stacking_deg=det["angles"], notation=notation(full, problem.rules.symmetric),
        n_plies=det["n_plies"], thickness_mm=det["thickness_mm"], margin=det["margin"],
        safety_factor=problem.safety_factor, rf=det["rf"], governing_criterion=det["governing"],
        critical_ply=det["critical_ply"], critical_angle=det["critical_angle"],
        buckling_mode=det["buckling_mode_mn"], buckling_ritz_with_shear=det["buckling_ritz_with_shear"],
        D16_over_D11=det["D16_over_D11"], D26_over_D22=det["D26_over_D22"], rules_check=chk,
        n_evaluations=int(n_eval), n_calls=int(n_calls), runtime_s=float(runtime), warnings=warns,
        problem=problem.describe(), **extra)
    if verify_matlab:
        from .matlab_check import verify_design
        res.matlab = verify_design(problem, full, det)
    return res


def optimize(loads, material: Union[str, Material, None] = "IM7/8552", rules: Optional[Rules] = None,
             safety_factor: float = 1.5, plate: Optional[Plate] = None, method: str = "ga", seed: int = 0,
             ply_thickness: float = DEFAULT_PLY_THICKNESS, encoding: str = "ply",
             criteria: Sequence[str] = ("max_stress", "tsai_wu", "buckling"), f12_star: float = -0.5,
             buckling_model: str = "ritz_full", budget: int = 10000, pop_size: Optional[int] = None,
             ga_config: Optional[GAConfig] = None, time_limit: float = 600.0, verify_matlab: bool = False,
             target: Optional[Tuple[int, float]] = None, problem: Optional[Problem] = None,
             verbose: bool = False, shear_both_signs: bool = False, objective: str = "min_plies",
             fixed_plies: Optional[int] = None) -> OptimizationResult:
    """Optimise the stacking sequence (fewest plies with safety margin >= safety_factor).

    loads: {"Nx", "Ny", "Nxy"} (N/m, tension +) or a tuple. material: name (measured CSV row / ML group) or
    Material. rules: Rules(...) (symmetric, balanced, 10 % rule, max 4 contiguous, 8-64 plies by default).
    plate: Plate(a, b) simply supported (default 0.5 x 0.5 m). seed: random seed (ga / nsga2).
    budget: distinct designs analysed (ga / nsga2). target: known optimum (n, margin) to record hit_evals.
    buckling_model: "ritz_full" (default: Rayleigh-Ritz with D16, D26 and Nxy, checked whenever there is
    compression or shear), "closed_form" (Nx, Ny only, D16 = D26 = 0; used for the Le Riche & Haftka benchmark)
    or "ritz" (Nxy, D16 = D26 = 0).
    shear_both_signs: also check every design for -Nxy (a shear load that may reverse); off by default.
    objective: "min_plies" (default, unchanged), "max_margin" or "max_stiffness" (fixed ply count; see the module
    doc). fixed_plies: the ply count N (even, 8-64) of the fixed-thickness objectives; max_stiffness without it uses
    the default N of stiffness.default_ply_count (raises stiffness.NoFeasiblePlyCount when there is none).
    """
    if objective not in OBJECTIVES:
        raise ValueError(f"objective must be one of {OBJECTIVES}")
    t0 = time.perf_counter()
    if objective != "min_plies" or fixed_plies is not None:
        if objective == "min_plies":
            raise ValueError("objective 'min_plies' searches the ply count; fixed_plies needs objective 'max_margin' "
                             "or 'max_stiffness'")
        p = problem or make_problem(loads, material, rules, safety_factor, plate, ply_thickness, encoding, criteria,
                                    f12_star, buckling_model, shear_both_signs=shear_both_signs)
        return _optimize_fixed(p, objective, fixed_plies, method, seed, budget, pop_size, ga_config, time_limit,
                               verify_matlab, target, verbose, t0)
    p = problem or make_problem(loads, material, rules, safety_factor, plate, ply_thickness, encoding, criteria,
                                f12_star, buckling_model, shear_both_signs=shear_both_signs)
    if method == "exhaustive":
        no_buckling = not ("buckling" in p.criteria and p.has_compression)
        if no_buckling and p.rules.symmetric:
            r = strength_only_exact(p)
        elif p.buckling_model == "ritz_full":
            r = exact_full(p, time_limit=time_limit, verbose=verbose)
        else:
            r = exhaustive(p, time_limit=time_limit, verbose=verbose)
        full, status = _best_of_search(p, r), _search_status(r)
        extra = {"per_n": [{k: v for k, v in x.items() if k != "full"} for x in r["per_n"]]}
        if status.startswith("not proven"):
            extra["n_lower_bound"] = _open_ply_count(p, r)
        n_eval, runtime = r.get("n_evaluated", 0), time.perf_counter() - t0
        if full is None:
            return _no_design_result(p, method, status, n_eval, runtime, **extra)
        res = result_from_design(p, full, method, None, status, n_eval, n_eval, runtime, verify_matlab, **extra)
        if res.status == "feasible_not_proven" and res.n_lower_bound is not None:
            res.gap, res.gap_unit = res.n_plies - res.n_lower_bound, "plies"
        return res
    if method == "ga":
        cfg = ga_config or GAConfig(budget=budget, pop_size=pop_size or GAConfig.pop_size)
        r = GeneticAlgorithm(p, cfg, seed).run(target=target, verbose=verbose)
        pareto = []
    elif method == "nsga2":
        from .nsga2 import run_nsga2
        r = run_nsga2(p, seed=seed, pop_size=pop_size or 40, budget=budget, ga_config=ga_config, target=target,
                      verbose=verbose)
        pareto = [{"n": q["n"], "margin": q["margin"],
                   "notation": notation(full_laminate(p.enc.decode(q["genes"][None]), p.rules.symmetric)[0],
                                        p.rules.symmetric)} for q in r["pareto"]]
    else:
        raise ValueError("method must be 'exhaustive', 'ga' or 'nsga2'")
    full = full_laminate(p.enc.decode(r["best_genes"][None]), p.rules.symmetric)[0]
    status = "feasible" if r["feasible"] else "infeasible (heuristic)"
    return result_from_design(p, full, method, seed, status, r["n_evaluations"], r["n_calls"],
                              time.perf_counter() - t0, verify_matlab, history=r["history"], pareto=pareto,
                              hit_evals=r["hit_evals"])


OBJECTIVES = ("min_plies", "max_margin", "max_stiffness")


def _search_status(r: Dict) -> str:
    """Status word of an exact search: "optimal", "infeasible" (both proven) or "not proven (<why it stopped>)"."""
    if r["status"] in ("optimal", "infeasible"):
        return r["status"]
    return f"not proven ({r.get('stop_reason') or r['status']})"


def _best_of_search(problem: Problem, r: Dict) -> Optional[List[int]]:
    """Design of an exact search of the fewest plies: its optimum; when it stopped, the best of the designs it found,
    those of an unfinished ply count included: fewest plies that meet the safety factor, else the largest margin."""
    if r["status"] == "optimal":
        return r["best"]["full"]
    found = [(x["n"], x["max_margin"] if x.get("max_margin") is not None else x["max_margin_lower"], x["full"])
             for x in r["per_n"] if x.get("full") is not None]
    if r.get("partial"):
        found.append((r["partial"]["n"], r["partial"]["margin"], r["partial"]["full"]))
    if not found:
        return None
    ok = [x for x in found if x[1] >= problem.safety_factor]
    return min(ok, key=lambda x: (x[0], -x[1]))[2] if ok else max(found, key=lambda x: x[1])[2]


def _open_ply_count(problem: Problem, r: Dict) -> Optional[int]:
    """Proven lower bound of the ply count when an exact search stopped: the first ply count that it did not prove
    infeasible (largest margin, or bound of the margin, below the safety factor; or no valid design)."""
    sf = problem.safety_factor
    out = {x["n"] for x in r["per_n"] if (x.get("max_margin") is not None and x["max_margin"] < sf)
           or x.get("n_valid") == 0 and x.get("complete", True) and x.get("full") is None}
    out |= {x["n"] for x in (r.get("bounds") or {}).get("per_n", []) if x["margin_upper_bound"] < sf}
    for n in problem.rules.allowed_ply_counts(problem.enc):
        if n not in out:
            return n
    return None


def _optimize_fixed(p: Problem, objective: str, fixed_plies: Optional[int], method: str, seed: int, budget: int,
                    pop_size: Optional[int], ga_config: Optional[GAConfig], time_limit: float, verify_matlab: bool,
                    target, verbose: bool, t0: float) -> OptimizationResult:
    """optimize() for the fixed-ply-count objectives "max_margin" and "max_stiffness"."""
    from dataclasses import replace as _replace
    from .stiffness import fixed_problem, resolve_ply_count, solve_max_stiffness, stiffness_record
    sf = p.safety_factor
    if objective == "max_stiffness":
        p, n_info = resolve_ply_count(p, fixed_plies)
    else:
        if fixed_plies is not None:
            p = fixed_problem(p, fixed_plies)
        if p.rules.n_min != p.rules.n_max:
            raise ValueError("objective 'max_margin' needs a fixed ply count (fixed_plies)")
        n_info = {"source": "given", "n": p.rules.n_min}
    extra, kw = {"ply_count": n_info}, {}
    if method == "exhaustive":
        if objective == "max_stiffness":
            r = solve_max_stiffness(p, time_limit=time_limit, verbose=verbose)
            full, status, proven = r["full"], r["status"], r["proven"]
            gap, search_status = r.get("gap"), _search_status(dict(r, stop_reason="time limit"))
            # the largest reported (16 x 16) buckling factor is proven to be below the safety factor (k rule met)
            if status == "optimal" and r.get("k_rule_met") and r["lam16"] < sf:
                search_status = "infeasible"
            n_eval = r.get("n_eigen", r["n_count_tuples"])
            extra.update(gap=r.get("gap"), upper_bound=r.get("upper_bound"), exact_method=r["method"],
                         max_rf_strength=r["max_rf_strength"], infeasible_reason=r["infeasible_reason"],
                         k_final=r.get("k_final"), k_rule_met=r.get("k_rule_met"),
                         k_cap_reached=r.get("k_cap_reached"), best_differs_8x8_16x16=r.get("best_differs"),
                         design_8x8_best=r.get("half_8x8"), lambda_8x8_best=r.get("lam_8x8_best"))
        else:
            if not ("buckling" in p.criteria and p.has_compression) and p.rules.symmetric:
                ex = strength_only_exact(p)
            elif p.buckling_model == "ritz_full":
                ex = exact_full(p, time_limit=time_limit, verbose=verbose)
            else:
                ex = exhaustive(p, time_limit=time_limit, objective="max_margin", verbose=verbose)
            rec = ex["per_n"][0] if ex["per_n"] else None
            n_eval = ex.get("n_evaluated", 0)
            if (rec is None or rec.get("full") is None) and ex.get("partial"):      # exhaustive() stopped
                rec = {"max_margin_lower": ex["partial"]["margin"], "full": ex["partial"]["full"], "complete": False}
            if rec is None or rec.get("full") is None:
                return _no_design_result(p, method, "infeasible" if ex["complete"] else _search_status(ex), n_eval,
                                         time.perf_counter() - t0, objective=objective)
            proven = rec.get("max_margin") is not None and bool(rec.get("complete", True))
            m = rec["max_margin"] if proven else rec.get("max_margin_lower")
            stopped = ("time limit" if time.perf_counter() - t0 >= time_limit
                       else "arrangement cap of exact_full (a ply-count combination has > 3 000 000 arrangements)")
            status = ("optimal" if m >= sf else "infeasible") if proven else f"not proven ({stopped})"
            ub = rec.get("margin_upper_bound")
            gap = (ub - m) / abs(m) if not proven and ub is not None and m else None
            # not finished, but the bound of every design of this ply count is below the safety factor
            search_status = "infeasible" if not proven and ub is not None and ub < sf else status
            full = rec["full"]
        n_calls, run_seed = n_eval, None
    elif method == "ga":
        cfg = _replace(ga_config or GAConfig(budget=budget, pop_size=pop_size or GAConfig.pop_size),
                       objective=objective)
        r = GeneticAlgorithm(p, cfg, seed).run(target=target, verbose=verbose)
        full = full_laminate(p.enc.decode(r["best_genes"][None]), True)[0]
        status, proven = ("feasible" if r["feasible"] else "infeasible"), False
        search_status, gap = ("feasible" if r["feasible"] else "infeasible (heuristic)"), None
        n_eval, n_calls, run_seed = r["n_evaluations"], r["n_calls"], seed
        kw = {"history": r["history"], "hit_evals": r["hit_evals"]}
    else:
        raise ValueError("a fixed ply count needs method 'exhaustive' or 'ga'")
    full = [int(x) for x in full]
    runtime = time.perf_counter() - t0
    rec = stiffness_record(p, full[:len(full) // 2], status=status, proven=proven, runtime_s=runtime,
                           objective=objective, **extra)
    res = result_from_design(p, full, method, run_seed, search_status, n_eval, n_calls, runtime, verify_matlab,
                             report_lambda=objective == "max_stiffness", objective=objective, stiffness=rec, **kw)
    if gap is not None and search_status.startswith("not proven"):
        res.gap, res.gap_unit = float(gap), "relative"
    return res


def quasi_isotropic(problem: Problem, n_max: int = 128, n_min: int = 8) -> Dict:
    """Smallest [0/45/-45/90]_ns laminate (n = 8, 16, ...; n >= n_min) with margin >= safety factor (same criteria).
    Searched up to n_max plies (beyond the optimizer's 64-ply range, to quantify the comparison)."""
    from .evaluate import Evaluator
    from dataclasses import replace
    p = replace(problem, rules=replace(problem.rules, n_max=max(problem.rules.n_max, n_max)), encoding="ply")
    ev = Evaluator(p)
    rows = []
    for k in range(max(1, -(-n_min // 8)), n_max // 8 + 1):
        half = np.array([[0, 1, 2, 3] * k], dtype=np.int8)
        r = ev.compute_plies(half)
        rows.append({"n": 8 * k, "margin": float(r["margin"][0])})
        if r["margin"][0] >= problem.safety_factor:
            full = full_laminate(half, True)[0]
            return {"n": 8 * k, "margin": float(r["margin"][0]), "full": full.tolist(),
                    "notation": f"[0/45/-45/90]_{k}s", "found": True, "scan": rows}
    return {"n": None, "margin": rows[-1]["margin"], "found": False, "scan": rows}


def _lower_bound(problem: Problem, r: Dict) -> Optional[int]:
    """Proven lower bound of the ply count: the count-level bound, raised past every ply count that the search
    proved infeasible (best margin < safety factor), as long as those counts follow each other."""
    lb = (r.get("bounds") or {}).get("n_lower_bound")
    if lb is None:
        return None
    done = {x["n"]: x.get("max_margin") for x in r["per_n"] if x.get("max_margin") is not None}
    for n in problem.rules.allowed_ply_counts(problem.enc):
        if n >= lb and not (n in done and done[n] < problem.safety_factor):
            return n
    return None


def design_search(problem: Problem, objective: str = "min_plies", time_limit: float = 30.0, seed: int = 0,
                  budget: int = 10000) -> Dict:
    """Search used by the design agent: the exact search when it can finish within time_limit (proven optimum or
    proven infeasible), and GA + local search (fixed seed) always, as a cross-check and as the answer when the exact
    search cannot finish ("best found", with the proven lower bound of the ply count when there is one).
    objective: "min_plies" (fewest plies with margin >= safety factor) or "max_margin" (largest margin for the ply
    count rules.n_min == rules.n_max). Returns {"status", "proven", "full", "exact", "ga", "time_s"};
    status: "optimal" | "infeasible" (both proven) | "best found" | "no feasible design found" (GA, not proven).
    objective "max_stiffness" (fixed ply count): stiffness.stiffness_search (same keys, plus "kind" and "gap")."""
    if objective == "max_stiffness":
        from .stiffness import stiffness_search
        return stiffness_search(problem, time_limit=time_limit, seed=seed, budget=budget)
    if objective not in ("min_plies", "max_margin"):
        raise ValueError("objective must be 'min_plies' or 'max_margin'")
    if objective == "max_margin" and problem.rules.n_min != problem.rules.n_max:
        raise ValueError("objective 'max_margin' needs a fixed ply count (rules.n_min == rules.n_max)")
    t0 = time.perf_counter()
    sf = problem.safety_factor
    buckling_active = "buckling" in problem.criteria and problem.has_compression
    exact, ex = None, {"status": "not run", "complete": False, "n_lower_bound": None}
    if problem.rules.symmetric and not buckling_active:
        exact = strength_only_exact(problem)
    elif (problem.rules.symmetric and problem.rules.balanced and problem.encoding == "ply"
          and problem.buckling_model == "ritz_full"):
        exact = exact_full(problem, time_limit=time_limit)
    full, proven, status = None, False, None
    if exact is not None:
        ex = {"status": exact["status"], "complete": bool(exact.get("complete")), "time_s": exact["time_s"],
              "method": exact.get("method", ""), "n_lower_bound": _lower_bound(problem, exact)}
        if objective == "max_margin":
            rec = exact["per_n"][0] if exact["per_n"] else None
            if rec is not None and rec.get("max_margin") is not None and rec.get("complete", True):
                full, proven = rec["full"], True
                status = "optimal" if rec["max_margin"] >= sf else "infeasible"
        elif exact["status"] in ("optimal", "infeasible") and exact["best"] is not None:
            full, proven, status = exact["best"]["full"], True, exact["status"]
    ga, n_proven = None, proven
    if full is None:      # the exact search could not finish: GA + local search gives the answer
        cfg = GAConfig(budget=budget, local_search=True, objective=objective)
        g = optimize(None, problem=problem, method="ga", seed=seed, ga_config=cfg)
        full = [int(np.argmin(np.abs(ANGLES_ - a))) for a in g.stacking_deg]
        ga = {"n": g.n_plies, "margin": g.margin, "feasible": g.feasible, "time_s": g.runtime_s, "seed": seed,
              "budget": budget}
        status = "best found" if g.feasible else "no feasible design found"
        # fewest plies: a feasible design with as many plies as the proven lower bound has the optimal ply count
        n_proven = objective == "min_plies" and g.feasible and ex["n_lower_bound"] == g.n_plies
    return {"status": status, "proven": proven, "n_proven": bool(n_proven), "full": [int(x) for x in full],
            "exact": ex, "ga": ga, "objective": objective, "time_s": time.perf_counter() - t0}
