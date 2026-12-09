"""
ga_c5_hitrate.py - hit rate of GA + local search on the stiffest-laminate problem C5 (pure shear Nxy = 300 kN/m,
IM7/8552, both shear signs, 8x8 Ritz model) at N = 40 (t = 0.18288 mm, proven optimum) and N = 56 (t = 0.125 mm,
best known design, exact search incomplete), 20 seeds, budget 10 000 distinct designs per run.
A run "hits" when its final design reaches the target of stiffness_step2 (same order of stiffness.py: feasibility,
objective within 1e-9, then the tie-breaks).

Variants (all with the same budget of distinct designs):
  ga_ls     GA + local search as in the agent (GAConfig(local_search=True)) - the "before"
  ga_ls_ils GA + local search with iterated local search kicks (GAConfig(ils_kicks=k)): when the GA stops improving,
            the best design is perturbed by k random swaps and re-climbed, kept if better, until the budget is spent
  ms4       4 independent GA + local search starts of 2 500 designs each, the best of the 4
  ils_kK_pP iterated local search with K swaps per kick and a patience of P generations (ga_ls_ils = ils_k3_p40)

Run: venv\\Scripts\\python.exe python\\optimization\\experiments\\ga_c5_hitrate.py --variants ga_ls ga_ls_ils
     [--seeds 20] [--workers 2] [--out deliverables\\autorun_20261209\\max_stiffness\\ga_c5_hitrate.csv]
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))

from optimization import stiffness as st                           # noqa: E402
from optimization.experiments.stiffness_step1 import problem       # noqa: E402
from optimization.ga import GAConfig, GeneticAlgorithm             # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
STEP2 = os.path.join(ROOT, "deliverables", "optimization", "stiffness_step2", "problems.json")
PROBLEMS = [("C5", "t0183", 40), ("C5", "t0125", 56)]


def target_of(cid, tk, n):
    """Target of stiffness_step2 (the optimum of the 8x8 model, or the best known design when not proven)."""
    with open(STEP2, encoding="utf-8") as f:
        rows = json.load(f)
    r = next(x for x in rows if (x["case"], x["thickness"], x["N"]) == (cid, tk, n))
    s = r["max_stiffness"]
    half = s["half_8x8"] if s.get("half_8x8") else s["half"]
    p = problem(cid, tk, n)
    m = st.evaluate_half(p, half)
    assert s["kind"] == "lambda"     # C5 can buckle: the bending-stiffness tie-break (compliance only) is not used
    key = st.make_key(s["kind"], p.safety_factor, m["rf_strength"], m["lam"], m["c"], half)
    return key, list(half), s["proven"]


def run_one(args):
    cid, tk, n, variant, seed, budget = args
    p = problem(cid, tk, n)
    tkey, _, _ = target_of(cid, tk, n)
    t0 = time.perf_counter()
    if variant == "ms4":
        best = None
        for k in range(4):
            r = GeneticAlgorithm(p, GAConfig(budget=budget // 4, local_search=True, objective="max_stiffness"),
                                 seed * 4 + k).run()
            if best is None or st.key_better(r["key"], best["key"]):
                best = r
        r, evals = best, budget
    else:
        kicks, patience = (3, 40) if variant == "ga_ls_ils" else (0, 40)
        if variant.startswith("ils_k"):          # "ils_k2_p80": 2 swaps per kick, patience 80 generations
            kicks, patience = (int(x[1:]) for x in variant[4:].split("_"))
        cfg = GAConfig(budget=budget, local_search=True, objective="max_stiffness", ils_kicks=kicks,
                       ils_patience=patience)
        r = GeneticAlgorithm(p, cfg, seed).run()
        evals = r["n_evaluations"]
    key = r["key"]
    return {"case": cid, "thickness": tk, "N": n, "variant": variant, "seed": seed, "lambda_8x8": r["lam"],
            "strength_margin": r["rf_strength"], "feasible": bool(key.feasible), "hit": bool(st.reaches(key, tkey)),
            "target_lambda_8x8": tkey.primary, "evaluations": evals, "time_s": time.perf_counter() - t0}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variants", nargs="+", default=["ga_ls", "ga_ls_ils", "ms4"])
    ap.add_argument("--seeds", type=int, default=20)
    ap.add_argument("--budget", type=int, default=10000)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    items = [(c, t, n, v, s, a.budget) for v in a.variants for (c, t, n) in PROBLEMS for s in range(a.seeds)]
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        rows = list(ex.map(run_one, items))
    print(f"{'problem':>14} {'variant':>10} hits  mean time (s)")
    for v in a.variants:
        for c, t, n in PROBLEMS:
            rr = [r for r in rows if (r["variant"], r["case"], r["thickness"], r["N"]) == (v, c, t, n)]
            print(f"{c + ' N' + str(n) + ' ' + t:>14} {v:>10} {sum(r['hit'] for r in rr):2d}/{len(rr)}  "
                  f"{np.mean([r['time_s'] for r in rr]):.1f}")
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)


if __name__ == "__main__":
    main()
