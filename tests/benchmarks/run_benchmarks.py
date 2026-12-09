"""
Classical stacking-sequence benchmarks of Le Riche & Haftka, reproduced with the project optimiser (Task 5).

Sources and problem data: python/optimization/leriche_haftka.py ([T] = Le Riche, PhD thesis, Virginia Tech 1994,
Chapters 3 and 4; Chapter 4 = Le Riche & Haftka, Composites Engineering 5(2):143-161, 1995). Model of the source:
closed-form buckling of a specially orthotropic plate (D16 = D26 = 0, m, n <= 5), max-strain criterion with
f = 1.5 on the strains, symmetric and balanced stacks 0_2 / +-45 / 90_2, at most 4 contiguous plies of the same
orientation (except the buckling-only case LH-A).

Parts
  A  published designs evaluated with the source model: lambda_b, lambda_cs, lambda_cr against the printed values;
  B  exact optimum of every fixed-thickness case by exhaustive enumeration, against the best published value;
  C  minimum-thickness load cases LC1-LC3 of [T] Chapter 4: fewest plies by exhaustive search, best lambda_cr per
     ply count, the optimal designs of [T] Table 4.2 evaluated with the same model;
  D  full Ritz model of the project (D16, D26 included; sine series of size 8 and 16) for every design of A-C;
     check: the same series with D16 = D26 = 0 must give the closed-form value;
  E  48-ply fixed-thickness cases: every valid design within 1 % of the closed-form optimum re-ranked with the full
     Ritz model (size 8, best confirmed with size 16). A re-ranking, NOT a proof that it is the optimum of the full
     model (a design outside the 1 % band could in principle rank higher; the band is reported).
  F  (--ga) the project GA, with and without local search, 20 seeds, 6000 analyses per run: hits of the exact
     optimum and of a practical optimum (within 0.1 %, the definition of [T]); reported, not checked;
Tolerances (project rules): numerical results <= 0.5 % from the printed value; benchmark optimum <= 1 %; larger
differences are reported separately with the reason.

Run: venv\\Scripts\\python.exe tests\\benchmarks\\run_benchmarks.py [--quick] [--ga] [--out DIR]
     --quick skips the 43 M-design enumeration of LH-A (64 plies, about 3 min) and part E.
Exit code 0 when every check passes.
"""
from __future__ import annotations

import argparse
import itertools
import json
import os
import sys
import time
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "python"))

from optimization import buckling                                  # noqa: E402
from optimization import leriche_haftka as LH                      # noqa: E402
from optimization.evaluate import Evaluator                        # noqa: E402
from optimization.exhaustive import _valid_mask, exhaustive        # noqa: E402
from optimization.rules import STACK, full_laminate                # noqa: E402

TOL_NUM = 0.005          # numerical result vs printed value
TOL_BENCH = 0.01         # optimum vs published optimum
BAND_E = 0.01            # part E: designs within 1 % of the closed-form optimum
CHECKS = []


def check(ok, what):
    CHECKS.append({"ok": bool(ok), "what": what})
    print(("PASS " if ok else "FAIL ") + what, flush=True)
    return ok


def stack_notation(full):
    """[90_2/(±45)_2/0_2]s style notation of the half laminate (stacks of two plies)."""
    half = list(full[: len(full) // 2])
    names = ["0" if half[i] == 0 else ("90" if half[i] == 3 else "±45") for i in range(0, len(half), 2)]
    out, i = [], 0
    while i < len(names):
        j = i
        while j + 1 < len(names) and names[j + 1] == names[i]:
            j += 1
        k, nm = j - i + 1, names[i]
        out.append(f"{nm}_{2 * k}" if nm in ("0", "90") else (f"(±45)_{k}" if k > 1 else "±45"))
        i = j + 1
    return "[" + "/".join(out) + "]s"


def both(p):
    """Same problem with the strain AND buckling criteria (strength column of buckling-only designs)."""
    return replace(p, criteria=("max_strain", "buckling"), rules=replace(p.rules, max_contiguous=None))


def evaluate(p, genes):
    """genes (P, n_genes) -> lambda_b (closed form), lambda_cs, lambda_cr, D (P, 3, 3), full laminates."""
    ev = Evaluator(both(p))
    plies = STACK.decode(np.atleast_2d(genes))
    r = ev.compute_plies(plies, details=True)
    lam_cs, lam_b = r["rf"][:, 0].astype(float), r["rf"][:, 1].astype(float)
    with_strain = "max_strain" in p.criteria
    lam_cr = np.minimum(lam_b, lam_cs) if with_strain else lam_b
    return lam_b, lam_cs, lam_cr, np.asarray(r["D"], dtype=float), full_laminate(plies, True)


def ritz(p, D, k, d16=True):
    a, b = p.plate.a, p.plate.b
    Nx, Ny, _ = p.loads
    D = np.array(D, dtype=float).reshape(-1, 3, 3)
    if not d16:
        D[:, 0, 2] = D[:, 2, 0] = D[:, 1, 2] = D[:, 2, 1] = 0.0
    return buckling.ritz_full(D, Nx, Ny, 0.0, a, b, *buckling.terms_for(k, a, b))


def design_row(p, stacks, n_genes, label, printed=None, with_ritz=True):
    g = LH.stacks_to_genes(stacks, n_genes)[None]
    lam_b, lam_cs, lam_cr, D, full = evaluate(p, g)
    row = {"label": label, "stacks": stacks, "notation": stack_notation(full[0]), "lambda_b": float(lam_b[0]),
           "lambda_cs": float(lam_cs[0]), "lambda_cr": float(lam_cr[0]),
           "D16_over_D11": float(D[0, 0, 2] / D[0, 0, 0]), "D26_over_D22": float(D[0, 1, 2] / D[0, 1, 1])}
    if printed:
        row.update({f"printed_{k}": v for k, v in printed.items()})
        for k, v in printed.items():
            if v == v and v is not None:
                row[f"rel_diff_{k}"] = (row[k] - v) / v
    if with_ritz:
        r8, r16 = float(ritz(p, D, 8)[0]), float(ritz(p, D, 16)[0])
        r16_0 = float(ritz(p, D, 16, d16=False)[0])
        with_strain = "max_strain" in p.criteria
        row.update({"lambda_b_ritz8": r8, "lambda_b_ritz16": r16, "lambda_b_ritz16_D16_0": r16_0,
                    "lambda_cr_ritz16": min(r16, row["lambda_cs"]) if with_strain else r16,
                    "ritz_vs_closed_form_pct": 100 * (r16 - row["lambda_b"]) / row["lambda_b"],
                    "ritz_D16_0_vs_closed_form_rel": (r16_0 - row["lambda_b"]) / row["lambda_b"]})
    return row


def part_a_d(cases_quick):
    rows = []
    for case in LH.CASES:
        p, n_genes = LH.problem(case), case.plies // 4
        for i, (stacks, lb, ls) in enumerate(case.paper_designs):
            printed = {"lambda_b": lb, "lambda_cs": ls} if lb == lb else {}
            if case.id == "LH-C":           # Fig. 3.12 gives lambda_cr only
                printed = {"lambda_cr": case.paper_lambda}
            rows.append(dict(design_row(p, stacks, n_genes, f"{case.id} {case.paper_ref.split('(')[0].strip()} "
                                                             f"row {i + 1}", printed), case=case.id))
        for cid, method, stacks, printed_not, lam in LH.FIG_3_12:
            if cid == case.id and stacks and case.id != "LH-C":   # LH-C GA design is already listed above
                rows.append(dict(design_row(p, stacks, n_genes, f"{case.id} [T] Fig. 3.12 {method}",
                                            {"lambda_cr": lam}), case=case.id))
    return rows


def part_b(quick):
    out = []
    for case in LH.CASES:
        p = LH.problem(case)
        if quick and case.plies == 64:
            print(f"[{case.id}] exhaustive skipped (--quick)")
            continue
        t0 = time.perf_counter()
        ex = exhaustive(p, objective="max_margin", time_limit=3600)
        b = ex["best"]
        row = {"case": case.id, "title": case.title, "valid_designs": b["n_valid"],
               "design_space": 3 ** (case.plies // 4), "lambda_opt": b["max_margin"], "n_optima": b["n_optima"],
               "design_opt": stack_notation(b["full"]), "full_opt": b["full"], "published_best": case.paper_lambda,
               "published_ref": case.paper_ref, "rel_diff_vs_published": (b["max_margin"] - case.paper_lambda)
               / case.paper_lambda, "time_s": time.perf_counter() - t0, "complete": ex["complete"]}
        # the source model's optimum must be at least every published design (else the enumeration is wrong)
        row["opt_ritz"] = design_row(p, " ".join({0: "0", 1: "±", 2: "90"}[int(c)] for c in
                                                 STACK_genes_of(b["full"])), case.plies // 4, f"{case.id} optimum")
        out.append(row)
        print(f"[{case.id}] lambda* = {b['max_margin']:.6f} ({b['n_optima']} optima, {row['time_s']:.1f} s) "
              f"published {case.paper_lambda} ({100 * row['rel_diff_vs_published']:+.5f} %)", flush=True)
    return out


def STACK_genes_of(full):
    """Full laminate ply codes (0 = 0, 1 = +45, 2 = -45, 3 = 90) -> stack genes 0 (0_2), 1 (+-45), 2 (90_2)."""
    half = list(full[: len(full) // 2])
    return [0 if half[i] == 0 else (2 if half[i] == 3 else 1) for i in range(0, len(half), 2)]


def part_c():
    out = []
    for (name, nx, ny), (lc, stacks, printed_not, mode, n_prac) in zip(LH.MIN_THICKNESS_CASES, LH.TABLE_4_2):
        assert name == lc
        p = LH.min_thickness_problem(nx, ny)
        t0 = time.perf_counter()
        ex = exhaustive(p, objective="min_plies", front_to_n=52, time_limit=900)
        per = {r["n"]: r["max_margin"] for r in ex["per_n"]}
        b = ex["best"]
        p48 = replace(p, rules=replace(p.rules, n_min=48, n_max=48))
        paper = design_row(p48, stacks, 12, f"{name} [T] Table 4.2", None)
        ours = design_row(p48, " ".join({0: "0", 1: "±", 2: "90"}[c] for c in STACK_genes_of(b["full"])), 12,
                          f"{name} optimum")
        row = {"case": name, "Nx_lbin": nx, "Ny_lbin": ny, "n_opt": b["n"], "lambda_opt": b["max_margin"],
               "n_optima_at_n_opt": b.get("n_optima"), "design_opt": stack_notation(b["full"]),
               "best_per_n": {int(k): v for k, v in per.items() if k in (44, 48, 52)},
               "table_4_2_design": printed_not, "table_4_2_failure_mode": mode, "table_4_2_practical_optima": n_prac,
               "table_4_2_lambda_cr_ours": paper["lambda_cr"], "table_4_2_rows": paper, "optimum_rows": ours,
               "same_sequence": paper["notation"] == ours["notation"],
               "table_design_is_optimum": abs(paper["lambda_cr"] - b["max_margin"]) <= 1e-9 * b["max_margin"],
               "time_s": time.perf_counter() - t0}
        if name == "LC1":
            row["printed_lc1"] = LH.P_LC1_LAMBDAS
        out.append(row)
        print(f"[{name}] n* = {b['n']}, lambda = {b['max_margin']:.6f}; Table 4.2 design lambda_cr = "
              f"{paper['lambda_cr']:.6f}; same sequence {row['same_sequence']}", flush=True)
    return out


def part_e(b_rows):
    out = []
    for case in LH.CASES:
        if case.plies != 48:
            continue
        p = LH.problem(case)
        lam_star = next(r["lambda_opt"] for r in b_rows if r["case"] == case.id)
        t0 = time.perf_counter()
        G = np.array(list(itertools.product(range(3), repeat=12)), dtype=np.int8)
        plies = STACK.decode(G)
        valid = _valid_mask(p, plies)
        G = G[valid]
        lam_cr = np.concatenate([evaluate(p, G[i:i + 50000])[2] for i in range(0, len(G), 50000)])
        top = np.where(lam_cr >= (1 - BAND_E) * lam_star)[0]
        lam_b, lam_cs, lcr, D, full = evaluate(p, G[top])
        r8 = np.concatenate([ritz(p, D[j:j + 500], 8) for j in range(0, len(top), 500)])
        cr8 = np.minimum(r8, lam_cs)
        order = np.argsort(-cr8, kind="stable")
        best = order[0]
        r16_best = float(ritz(p, D[best], 16)[0])
        opt_idx = int(np.argmax(lcr))
        out.append({"case": case.id, "valid_designs": int(len(G)), "max_closed_form": float(lam_cr.max()),
                    "band": BAND_E, "designs_in_band": int(len(top)),
                    "best_ritz8_lambda_cr": float(cr8[best]), "best_ritz16_lambda_cr": min(r16_best,
                                                                                          float(lam_cs[best])),
                    "best_ritz_design": stack_notation(full[best]),
                    "best_ritz_closed_form_lambda_cr": float(lcr[best]),
                    "closed_form_optimum_design": stack_notation(full[opt_idx]),
                    "closed_form_optimum_ritz8_lambda_cr": float(cr8[opt_idx]),
                    "same_design": bool(stack_notation(full[best]) == stack_notation(full[opt_idx])
                                        or abs(cr8[best] - cr8[opt_idx]) <= 1e-9 * cr8[best]),
                    "min_ritz_minus_closed_form_pct": float(100 * np.min((r8 - lam_b) / lam_b)),
                    "max_ritz_minus_closed_form_pct": float(100 * np.max((r8 - lam_b) / lam_b)),
                    "time_s": time.perf_counter() - t0})
        e = out[-1]
        print(f"[{case.id}] E: {e['designs_in_band']} designs within {100 * BAND_E:g} %; best by Ritz "
              f"{e['best_ritz_design']} lambda_cr {e['best_ritz8_lambda_cr']:.4f} (size 8) "
              f"{e['best_ritz16_lambda_cr']:.4f} (16); closed-form optimum {e['closed_form_optimum_design']} -> "
              f"{e['closed_form_optimum_ritz8_lambda_cr']:.4f}; same: {e['same_design']}", flush=True)
    return out


def part_f(b_rows, c_rows, seeds=20, budget=6000, workers=2):
    """GA of the project (with and without local search) on the same problems, 'seeds' runs each, 'budget'
    analyses per run (the 6000-analysis cap of [T] Chapter 4). Reported, not checked (a GA may miss)."""
    from concurrent.futures import ProcessPoolExecutor
    from optimization.experiments.leriche_haftka_exp import _ga_stats, ga_task
    jobs = []
    for case in LH.CASES:
        r = next((x for x in b_rows if x["case"] == case.id), None)
        if r is not None:
            jobs.append((case.id, LH.problem(case), (case.plies, r["lambda_opt"]), "max_margin"))
    for (name, nx, ny), r in zip(LH.MIN_THICKNESS_CASES, c_rows):
        jobs.append((name, LH.min_thickness_problem(nx, ny), (r["n_opt"], r["lambda_opt"]), "min_plies"))
    out = []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for name, p, tgt, obj in jobs:
            runs = list(pool.map(ga_task, [(p, sd, budget, tgt, obj, ls) for ls in (False, True)
                                           for sd in range(seeds)]))
            row = {"case": name, "objective": obj, "target": tgt, "budget": budget, "seeds": seeds}
            _ga_stats(row, runs)
            out.append(row)
            print(f"[{name}] F: GA exact {row['ga_exact_hits']}/{seeds} (within 0.1 %: {row['ga_practical_hits']}), "
                  f"GA+LS exact {row['ga_ls_exact_hits']}/{seeds} ({row['ga_ls_practical_hits']})", flush=True)
    return out


def checks(a_rows, b_rows, c_rows):
    for r in a_rows:
        for k in ("lambda_b", "lambda_cs", "lambda_cr"):
            if f"rel_diff_{k}" in r:
                check(abs(r[f"rel_diff_{k}"]) <= TOL_NUM, f"A {r['label']}: {k} {r[k]:.2f} vs printed "
                      f"{r[f'printed_{k}']} ({100 * r[f'rel_diff_{k}']:+.5f} %)")
        check(abs(r["ritz_D16_0_vs_closed_form_rel"]) <= 1e-9,
              f"D {r['label']}: Ritz 16 with D16 = D26 = 0 equals the closed form "
              f"({r['ritz_D16_0_vs_closed_form_rel']:+.1e})")
    for r in b_rows:
        check(r["complete"] and abs(r["rel_diff_vs_published"]) <= TOL_BENCH,
              f"B {r['case']}: exact optimum {r['lambda_opt']:.2f} vs published {r['published_best']} "
              f"({100 * r['rel_diff_vs_published']:+.5f} %)")
        o = r["opt_ritz"]["lambda_cr"]
        check(abs(o - r["lambda_opt"]) <= 1e-9 * r["lambda_opt"], f"B {r['case']}: optimum re-evaluated from its "
              f"sequence {r['design_opt']} gives the same lambda_cr ({o:.6f})")
        worse = [x for x in a_rows if x["case"] == r["case"] and x["lambda_cr"] > r["lambda_opt"] * (1 + 1e-9)]
        check(not worse, f"B {r['case']}: no published design above the exact optimum")
    for r in c_rows:
        check(r["n_opt"] == 48, f"C {r['case']}: fewest plies {r['n_opt']} (Table 4.2 designs have 48)")
        check(r["table_4_2_lambda_cr_ours"] >= 1.0, f"C {r['case']}: Table 4.2 design feasible in our model "
              f"(lambda_cr {r['table_4_2_lambda_cr_ours']:.6f})")
        check(r["table_design_is_optimum"] or r["table_4_2_lambda_cr_ours"] <= r["lambda_opt"],
              f"C {r['case']}: Table 4.2 design {'equals' if r['table_design_is_optimum'] else 'is below'}"
              f" the exact 48-ply optimum ({r['table_4_2_lambda_cr_ours']:.6f} vs {r['lambda_opt']:.6f})")
        if "printed_lc1" in r:
            for n in (44, 48):
                v, ref = r["best_per_n"][n], r["printed_lc1"][n]
                check(abs(v - ref) / ref <= TOL_BENCH, f"C LC1: best {n}-ply lambda_cr {v:.4f} vs printed {ref}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--ga", action="store_true", help="part F: GA hit rates (20 seeds, 2 processes)")
    ap.add_argument("--out", default=str(ROOT / "tests" / "benchmarks" / "out"))
    args = ap.parse_args()
    for v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ.setdefault(v, "1")
    os.makedirs(args.out, exist_ok=True)
    t0 = time.perf_counter()
    a = part_a_d(args.quick)
    b = part_b(args.quick)
    c = part_c()
    e = [] if args.quick else part_e(b)
    f = part_f(b, c) if args.ga else []
    checks(a, b, c)
    n_bad = sum(not x["ok"] for x in CHECKS)
    res = {"quick": args.quick, "tolerances": {"numerical": TOL_NUM, "benchmark": TOL_BENCH, "band_E": BAND_E},
           "published_designs": a, "exact_optima": b, "min_thickness": c, "ritz_rerank": e, "ga": f, "checks": CHECKS,
           "n_checks": len(CHECKS), "n_failed": n_bad, "time_s": time.perf_counter() - t0}
    name = "benchmarks_quick.json" if args.quick else "benchmarks.json"
    with open(os.path.join(args.out, name), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1, ensure_ascii=False, default=lambda o: o.tolist() if hasattr(o, "tolist")
                  else str(o))
    print(f"{len(CHECKS) - n_bad}/{len(CHECKS)} checks passed ({res['time_s']:.0f} s) -> {args.out}\\{name}")
    print("ALL PASS" if n_bad == 0 else f"FAILED: {n_bad} check(s)")
    return 1 if n_bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
