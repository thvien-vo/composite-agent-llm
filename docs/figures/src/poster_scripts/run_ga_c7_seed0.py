r"""
run_ga_c7_seed0.py - re-runs ONE GA run of the max_stiffness study with its population saved (run with the project
venv). The stored history (deliverables\optimization\stiffness_step2\ga_history.json) keeps only the best design at
each improvement, not the population, so the run is repeated: case C7 (compression + shear), ply thickness 0.125 mm,
N = 24 plies, plain GA (method "ga", no local search), seed 0, budget 10 000 distinct designs, built exactly as
optimization\experiments\stiffness_step2.task_ga() does. The project code is not changed: the GA class is
subclassed here only to keep a copy of each population passed to the evaluator (no random numbers are drawn, so
the run is identical). The run is checked against the stored history, the final design and the evaluation count.
Writes ..\data\ga_C7_t0125_N24_seed0.json and ..\data\ga_C7_t0125_N24_seed0_populations.npz.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "data")
PROJ = r"D:\CompositeAgent\python"
ROOT = r"D:\CompositeAgent"
sys.path.insert(0, PROJ)
sys.dont_write_bytecode = True

from optimization import stiffness as st  # noqa: E402
from optimization.experiments import stiffness_step1 as s1  # noqa: E402
from optimization.ga import GAConfig, GeneticAlgorithm  # noqa: E402
from optimization.rules import ANGLES, full_laminate, notation  # noqa: E402

CASE, TK, N, METHOD, SEED, BUDGET = "C7", "t0125", 24, "ga", 0, 10000


class RecordingGA(GeneticAlgorithm):
    """GeneticAlgorithm that keeps a copy of every population evaluated by run() (nothing else changes)."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.pops = []
        self.res = []
        self._in_ls = False
        orig = self.ev.evaluate

        def evaluate(genes):
            out = orig(genes)
            g = np.atleast_2d(genes)
            if not self._in_ls and g.shape[0] == self.cfg.pop_size:
                self.pops.append(g.copy())
                self.res.append({k: np.array(v).copy() for k, v in out.items()})
            return out
        self.ev.evaluate = evaluate

    def _local_search_stiff(self, g, key):       # not used by method "ga"; kept for safety
        self._in_ls = True
        try:
            return super()._local_search_stiff(g, key)
        finally:
            self._in_ls = False


def main():
    p = s1.problem(CASE, TK, N)
    stored = [r for r in json.load(open(os.path.join(ROOT, r"deliverables\optimization\stiffness_step2\ga_history.json")))
              if (r["case"], r["thickness"], r["N"], r["method"], r["seed"]) == (CASE, TK, N, METHOD, SEED)][0]
    runs = [r for r in json.load(open(os.path.join(ROOT, r"deliverables\optimization\stiffness_step2\ga_runs.json")))
            if (r["case"], r["thickness"], r["N"], r["method"], r["seed"]) == (CASE, TK, N, METHOD, SEED)][0]
    cfg = GAConfig(budget=BUDGET, local_search=(METHOD == "ga_ls"), objective="max_stiffness")
    ga = RecordingGA(p, cfg, SEED)
    r = ga.run()
    half = [int(x) for x in r["best_genes"] if x >= 0]
    design = notation(full_laminate(np.array([half], np.int8), True)[0], True)

    # best-so-far change points, as task_ga() keeps them, compared with the stored history
    hist, prev = [], None
    for h in r["history"]:
        if h["half"] != prev:
            hist.append(h)
            prev = h["half"]
    if r["history"] and hist[-1] is not r["history"][-1]:
        hist.append(r["history"][-1])
    same_hist = ([h["evals"] for h in hist] == stored["history"]["evals"]
                 and np.allclose([h["objective"] for h in hist], stored["history"]["objective_8x8"], rtol=0, atol=1e-12))
    checks = {"history_same_as_stored": bool(same_hist), "design_same_as_stored": design == runs["design"],
              "n_evaluations_same": r["n_evaluations"] == runs["n_evaluations"],
              "lambda_8x8_same": abs(r["lam"] - runs["lambda_8x8"]) < 1e-12,
              "stored_design": runs["design"], "stored_hit_evals": runs["hit_evals"],
              "stored_reaches_optimum": runs["reaches_optimum"], "stored_lambda_16x16": runs["lambda_16x16"]}
    assert len(ga.pops) == r["generations"] + 1, (len(ga.pops), r["generations"])

    gens = sorted({0, 5, 20, r["generations"]})
    snap = {}
    for g in gens:
        res = ga.res[g]
        order = ga._order(res)                     # GA ranking (best first)
        pop = ga.pops[g][order]
        snap[str(g)] = {"angles_half_outer_to_mid": [[float(ANGLES[c]) for c in row if c >= 0] for row in pop],
                        "lambda_8x8": res["lam"][order].tolist(), "strength_margin": res["rf_strength"][order].tolist(),
                        "feasible": res["feasible"][order].tolist()}
    best_by_gen = [{"gen": h["gen"], "evals": h["evals"], "lambda_8x8": h["objective"], "feasible": bool(h["feasible"]),
                    "tier": h["tier"]} for h in r["history"]]
    target = float(runs["lambda_8x8"]) if runs["same_values_as_exact"] else None
    first_opt = next((h["gen"] for h in r["history"] if target is not None and h["objective"] >= target * (1 - 1e-9)),
                     None)
    out = {"case": CASE, "loads_N_per_m": list(p.loads), "thickness": TK, "ply_thickness_m": p.ply_thickness, "N": N,
           "method": METHOD, "seed": SEED, "budget": BUDGET, "pop_size": cfg.pop_size, "kind": r["kind"],
           "generations": r["generations"], "n_evaluations": r["n_evaluations"], "final_design": design,
           "final_lambda_8x8": r["lam"], "optimum_lambda_8x8_exact": target, "first_generation_at_optimum": first_opt,
           "snapshots": snap, "best_by_generation": best_by_gen, "checks": checks,
           "note": "lambda_8x8: buckling factor of the optimisation model (Ritz 8x8 terms), the GA objective"}
    os.makedirs(OUT, exist_ok=True)
    json.dump(out, open(os.path.join(OUT, "ga_C7_t0125_N24_seed0.json"), "w"), indent=1)
    np.savez_compressed(os.path.join(OUT, "ga_C7_t0125_N24_seed0_populations.npz"), pops=np.array(ga.pops),
                        lam=np.array([x["lam"] for x in ga.res]))
    print("generations", r["generations"], "evals", r["n_evaluations"], "design", design, "lam", r["lam"])
    print("checks", checks, "first gen at optimum", first_opt)


if __name__ == "__main__":
    main()
