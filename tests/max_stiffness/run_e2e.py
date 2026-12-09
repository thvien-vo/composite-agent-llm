"""
End-to-end requests for the stiffest-laminate mode (objective max_stiffness): text -> router -> LLM reads the
request -> Python checks it -> exact search (30 s) else GA + local search -> 16 x 16 buckling factor, polynomial Ritz
check, strength margin (Python + MATLAB), quasi-isotropic laminate with the same ply count -> explanation with the
guardrail. Each case is compared with deliverables/optimization/stiffness_step2/results.csv (sequence and buckling
factor or compliance) and timed.

Run: venv\\Scripts\\python.exe tests\\max_stiffness\\run_e2e.py [--backend ollama|hf] [--only S1 S4] [--no-explain]
     [--no-matlab]
With --backend hf (gpt-oss-120b) each case runs once; a quota error (402 / 429) stops the run and is recorded.
     [--out deliverables\\autorun_20261209\\max_stiffness\\e2e]
"""
import argparse
import contextlib
import csv
import io
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "python"))
RESULTS = os.path.join(ROOT, "deliverables", "optimization", "stiffness_step2", "results.csv")

# (id, text, reference (case, t mm) in results.csv or None, expected mode, expected ply count source)
CASES = [
    ("S0", "Design the stiffest IM7/8552 laminate with 24 plies for Nxy = 40 kN/m", None, "max_stiffness", "given"),
    ("S1", "Design the stiffest IM7/8552 laminate with 24 plies for Nx = -10 kN/m.", ("C3", "0.125"),
     "max_stiffness", "given"),
    ("S2", "Thiết kế tấm IM7/8552 cứng nhất chịu nén Nx = -10 kN/m.", ("C3", "0.125"), "max_stiffness", "QI_ks"),
    ("S3", "Design the stiffest IM7/8552 laminate with 40 plies of 0.18288 mm for a shear load Nxy = 300 kN/m.",
     ("C5", "0.18288"), "max_stiffness", "given"),
    ("S4", "Thiết kế tấm IM7/8552 cứng nhất 32 lớp chịu Nx = 800 kN/m và Nxy = 300 kN/m.", ("C6", "0.125"),
     "max_stiffness", "given"),
    ("S5", "Find the stiffest IM7/8552 laminate with a fixed laminate thickness of 3 mm for Nx = -10 kN/m and "
           "Nxy = 5 kN/m.", ("C7", "0.125"), "max_stiffness", "given"),
    ("S6", "Design the stiffest IM7/8552 laminate with 24 plies of 0.18288 mm for Nx = -10 kN/m and Ny = -5 kN/m.",
     ("C4", "0.18288"), "max_stiffness", "given"),
    ("S7", "Design the stiffest IM7/8552 laminate with 24 plies of 0.18288 mm for Nx = 1000 kN/m and Ny = 500 kN/m.",
     ("C2", "0.18288"), "max_stiffness", "given"),
    ("S8", "Thiết kế tấm IM7/8552 cứng nhất 16 lớp dày 0,18288 mm mỗi lớp chịu Nx = -10 kN/m và Nxy = 5 kN/m.",
     ("C7", "0.18288"), "max_stiffness", "given"),
    # ambiguous: two objectives -> the default (lightest) is kept and the choice is printed
    ("S9", "Design the lightest and stiffest IM7/8552 laminate for Nx = -10 kN/m.", None, "min_plies", None),
]


def reference(case, t):
    with open(RESULTS, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["case"] == case and r["t (mm)"] == t:
                return {"N": int(r["N (-)"]), "sequence": r["max_stiffness sequence"],
                        "lambda_16x16": float(r["lambda 16x16 (-)"]), "c": float(r["c (N/m)"]),
                        "strength_margin": float(r["strength margin (-)"]), "status": r["status"],
                        "vs_qi_1dp": r["vs QI 1 decimal (%)"], "objective": r["objective"]}
    raise KeyError((case, t))


def run_case(cid, text, ref_key, mode, nsrc, explain, matlab, backend=None):
    import design
    import llm
    import router
    row = {"id": cid, "text": text}
    t0 = time.time()
    buf = io.StringIO()
    try:
        kind, why = router.classify(text, backend=backend)
        row["class"] = kind
        if kind != "design":
            row.update(outcome=f"classified as {kind}", correct=False)
            return row
        with contextlib.redirect_stdout(buf):
            spec = design.parse_design(text, backend=backend)
        row["backend"] = design.LAST_DESIGN.get("backend")
        row["mode"] = spec.objective
        row["notes"] = list(spec.notes)
        row["ply_thickness_mm"] = spec.ply_thickness * 1e3
        row["n_fixed"] = spec.n_min if spec.n_min == spec.n_max else None
        t1 = time.time()
        with contextlib.redirect_stdout(buf):
            r = design.solve(spec, check_matlab=matlab)
            design.print_result(r)
        row["solve_s"] = round(time.time() - t1, 1)
        row["printed"] = buf.getvalue()[-4000:]
        if spec.objective != "max_stiffness":
            row.update(outcome=f"mode {spec.objective}", sequence=r["notation"], n=r["n_plies"],
                       correct=(spec.objective == mode and any("two objectives" in n for n in spec.notes)))
            return row
        rec = r["record"]
        row.update(n=r["n_plies"], n_source=r["n_source"]["source"], sequence=r["notation"], kind=r["kind"],
                   status=r["search"]["status"], proven=r["search"]["proven"], gap=r.get("gap"),
                   lambda_16x16=r["lambda_16x16"], lambda_poly16=r["lambda_poly16"], lambda_8x8=r["lambda_8x8"],
                   compliance=r["compliance"], strength_margin=r["strength_margin"],
                   matlab=(r["matlab"] or {}).get("pass"),
                   matlab_strength_margin=(r["matlab"] or {}).get("strength_margin"),
                   qi=(r["qi_same_n"] or {}).get("notation"), vs_qi_pct=r["vs_qi_pct"],
                   exact_status=r["search"]["exact"].get("status"), exact_time_s=r["search"]["exact"].get("time_s"),
                   k_final=r["search"]["exact"].get("k_final"), k_rule_met=r["search"]["exact"].get("k_rule_met"),
                   best_differs_8x8_16x16=r["search"]["exact"].get("best_differs"),
                   ga_used=r["search"].get("ga") is not None, search_s=round(r["search_time_s"], 1),
                   feasible=r["feasible"], margin=r["margin"])
        ok = [spec.objective == mode, r["n_source"]["source"] == nsrc]
        if ref_key:
            ref = reference(*ref_key)
            row["reference"] = ref
            same_seq = r["notation"] == ref["sequence"]
            if r["kind"] == "lambda":
                rel = abs(r["lambda_16x16"] - ref["lambda_16x16"]) / ref["lambda_16x16"]
            else:
                rel = abs(r["compliance"] - ref["c"]) / ref["c"]
            row.update(same_sequence=same_seq, rel_diff_objective=rel, same_n=r["n_plies"] == ref["N"],
                       vs_qi_1dp_ok=(f"{r['vs_qi_pct']:.1f}" == ref["vs_qi_1dp"]) if r["vs_qi_pct"] is not None
                       else None)
            ok += [same_seq, rel <= 1e-9, r["n_plies"] == ref["N"]]
        if matlab:
            ok.append(row["matlab"] is True)
        if explain:
            with contextlib.redirect_stdout(buf):
                answer, info = design.explain_design(r, backend=backend)
            row["explain_backend"] = llm.LAST_BACKEND
            row["explanation"] = {"source": info["source"], "first_issues": info["first_issues"],
                                  "issues": info["issues"], "text": answer,
                                  "prebuilt_self_check": info.get("prebuilt_self_check")}
            ok.append(not info.get("prebuilt_self_check"))
        row["correct"] = all(ok)
        row["checks"] = ok
    except Exception as e:     # a refusal or an error is a failed case, recorded
        row.update(outcome=f"{type(e).__name__}: {str(e)[:300]}", correct=False, printed=buf.getvalue()[-3000:])
    finally:
        row["total_s"] = round(time.time() - t0, 1)
    return row


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--no-explain", action="store_true")
    ap.add_argument("--no-matlab", action="store_true")
    ap.add_argument("--out", default=None)
    ap.add_argument("--backend", default="ollama", choices=["ollama", "hf"])
    a = ap.parse_args()
    rows = []
    for cid, text, ref, mode, nsrc in CASES:
        if a.only and cid not in a.only:
            continue
        row = run_case(cid, text, ref, mode, nsrc, not a.no_explain, not a.no_matlab, a.backend)
        if a.backend == "hf" and any(x in str(row.get("outcome", "")) for x in ("402", "429", "Payment", "Too Many")):
            rows.append(row)
            print(f"{cid}: STOP - quota error of the HF backend: {row['outcome'][:200]}", flush=True)
            break
        rows.append(row)
        lam = row.get("lambda_16x16")
        print(f"{cid}: {'PASS' if row.get('correct') else 'FAIL'}  mode={row.get('mode')} N={row.get('n')} "
              f"({row.get('n_source')})  {row.get('sequence')}  "
              + (f"lambda16={lam:.8g} " if isinstance(lam, float) and math.isfinite(lam) else
                 f"c={row.get('compliance')} " if row.get("kind") == "compliance" else "")
              + f"status={row.get('status')} same_seq={row.get('same_sequence')} "
              f"rel={row.get('rel_diff_objective')} matlab={row.get('matlab')} "
              f"expl={(row.get('explanation') or {}).get('source')}  {row['total_s']} s"
              + (f"  [{row['outcome']}]" if row.get("outcome") else ""), flush=True)
    n_ok = sum(1 for r in rows if r.get("correct"))
    print(f"\n{n_ok}/{len(rows)} cases correct")
    if a.out:
        os.makedirs(a.out, exist_ok=True)
        with open(os.path.join(a.out, f"e2e_{a.backend}.json"), "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=1, default=str)
    print("ALL PASS" if n_ok == len(rows) else f"FAILED: {len(rows) - n_ok} case(s)")
    return 0 if n_ok == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
