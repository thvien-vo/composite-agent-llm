"""
End-to-end requests of the four new modes through the Agent path: text -> router -> LLM fills the JSON form ->
Python checks it (unit_reader, text values win) -> search -> checks (MATLAB strength, polynomial Ritz) -> explanation
with the guardrail (one retry, else the pre-built text).

Each case is compared with the same request read by Python alone (an empty LLM form: every value from the text):
same mode, direction / pair, loads, ply count and restrictions, and, for min_compliance / max_bending, the same
sequence; for N <= 16 the sequence is also the enumeration answer of tests/opt_modes/brute.py.

Run (groups, so that Ollama can be stopped between them):
  venv\\Scripts\\python.exe tests\\opt_modes\\run_e2e.py --group min_compliance [--backend ollama|hf] [--no-matlab]
     [--out deliverables\\opt_modes\\e2e] [--hf-baseline 1079 --hf-max 60]
With --backend hf each case runs once; the run stops before a case if the HF calls of the round (lines of
logs/hf_calls.log after --hf-baseline) + 4 would pass --hf-max, and on a quota error (402 / 429).
"""
import argparse
import contextlib
import io
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "python"))
sys.path.insert(0, HERE)
HF_LOG = os.path.join(ROOT, "logs", "hf_calls.log")

# (id, group, text, expected mode or "refused:<words>" / "note")
CASES = [
    ("C1", "min_compliance", "Design the laminate with the highest in-plane stiffness, 16 plies, IM7/8552, "
                             "Nx = 500 N/mm", "min_compliance"),
    ("C2", "min_compliance", "Thiết kế tấm 24 lớp IM7/8552 cứng nhất trong mặt phẳng chịu Nx = 300 kN/m và "
                             "Nxy = 100 kN/m", "min_compliance"),
    ("C3", "min_compliance", "Minimise the in-plane compliance of a 16-ply IM7/8552 laminate under Nx = 200 kN/m and "
                             "Ny = -12 kN/m", "min_compliance"),
    ("C4", "min_compliance", "Tấm IM7/8552 16 lớp có độ cứng trong mặt phẳng lớn nhất, chịu cắt Nxy = 10 kN/m",
     "min_compliance"),
    ("B1", "max_bending", "Maximize the bending stiffness D11 of a 24-ply IM7/8552 laminate under Nx = -200 N/mm",
     "max_bending"),
    ("B2", "max_bending", "Tối đa hóa độ cứng xoắn của tấm IM7/8552 16 lớp chịu Nxy = 10 kN/m", "max_bending"),
    ("B3", "max_bending", "Design a 16-ply IM7/8552 laminate with the largest bending stiffness along y for "
                          "Ny = -12 kN/m and Nx = 100 kN/m", "max_bending"),
    ("B4", "max_bending", "Thiết kế tấm IM7/8552 24 lớp có độ cứng uốn lớn nhất chịu Nx = -20 kN/m",
     "refused:D11"),
    ("P1", "pareto", "Show the Pareto front of the buckling load factor and the bending stiffness D11 for a 16-ply "
                     "IM7/8552 laminate under Nxy = 10 kN/m", "pareto"),
    ("P2", "pareto", "Đánh đổi giữa số lớp và hệ số tải tới hạn mất ổn định của tấm IM7/8552 chịu Nxy = 3 kN/m, "
                     "từ 8 đến 16 lớp", "pareto"),
    ("P3", "pareto", "Pareto set of buckling load factor versus in-plane stiffness, 24-ply IM7/8552 laminate, "
                     "Nx = -100 kN/m and Nxy = 20 kN/m", "pareto"),
    ("P4", "pareto", "Tập Pareto giữa hệ số tải tới hạn và độ cứng uốn D22 của tấm IM7/8552 14 lớp chịu "
                     "Nx = -3 kN/m và Nxy = 2 kN/m", "pareto"),
    ("M1", "material_compare", "Which material gives the lightest laminate for Nx = -300 N/mm and Nxy = 50 N/mm?",
     "material_compare"),
    ("M2", "material_compare", "so sánh vật liệu nhẹ nhất cho tấm chịu cắt Nxy = 40 kN/m", "material_compare"),
    ("M3", "material_compare", "Compare IM7/8552, AS4/3501-6 and T1100GC/TC380 for Nx = -100 kN/m",
     "material_compare"),
    ("M4", "material_compare", "Vật liệu carbon/epoxy nào cho tấm nhẹ nhất chịu Nx = -100 kN/m, không dùng số liệu "
                               "datasheet?", "material_compare"),
]
GROUPS = ["min_compliance", "max_bending", "pareto", "material_compare"]


def hf_used(baseline):
    try:
        with open(HF_LOG, encoding="utf-8") as f:
            return sum(1 for _ in f) - baseline
    except OSError:
        return 0


def spec_key(s):
    return {"mode": s.mode, "direction": s.direction, "pair": list(s.pair) if s.pair else None, "loads": s.loads,
            "n": [s.n_min, s.n_max], "sf": s.safety_factor, "t": s.ply_thickness, "plate": [s.a, s.b],
            "row": s.row, "filters": {k: v for k, v in (s.filters or {}).items() if k != "unknown_names"},
            "shear_both": s.shear_both}


def brute_answer(spec):
    """Enumeration answer of a min_compliance / max_bending request with N <= 16 (tests/opt_modes/brute.py)."""
    import brute
    import design
    from optimization.rules import notation
    if spec.mode not in ("min_compliance", "max_bending") or spec.n_min != spec.n_max or spec.n_min > 16:
        return None
    p = design.problem_of(spec, design.material_of(spec))
    d = {"D11": 0, "D22": 1, "D66": 2}.get(spec.direction)
    half, feas, status = brute.best(p, spec.mode, d)
    full = list(half) + list(half[::-1])
    return notation(full, True)


def run_case(cid, text, expect, backend, matlab, explain):
    import design
    import design_modes
    import llm
    import router
    from test_exact_modes_helpers import raw_empty
    row = {"id": cid, "text": text, "expected": expect}
    t0 = time.time()
    buf = io.StringIO()
    checks = {}
    try:
        kind, why = router.classify(text, backend=backend)
        row["class"], row["why"] = kind, why
        checks["router"] = kind == "design"
        if kind != "design":
            return row
        info = design_modes.detect(text)
        ref_spec, ref_refusal = None, None
        if info and info.get("mode"):
            try:
                ref_spec = design_modes.build_mode_spec(raw_empty(), text, info)
            except design.DesignRefusal as e:
                ref_refusal = str(e)
        try:
            with contextlib.redirect_stdout(buf):
                spec = design.parse_design(text, backend=backend)
        except design.DesignRefusal as e:
            row["refusal"] = str(e)[:300]
            row["parse_backend"] = llm.LAST_BACKEND
            want = expect.split(":", 1)[1] if expect.startswith("refused:") else None
            checks["refused_as_expected"] = bool(want) and want in str(e) and ref_refusal is not None
            return row
        row["parse_backend"] = (design.LAST_DESIGN or {}).get("backend")
        row["mode"] = getattr(spec, "mode", spec.objective)
        row["spec"] = spec_key(spec)
        row["notes"] = list(spec.notes)
        checks["mode"] = row["mode"] == expect
        checks["same_form_as_python"] = ref_spec is not None and spec_key(ref_spec) == spec_key(spec)
        if not checks["same_form_as_python"] and ref_spec is not None:
            row["python_spec"] = spec_key(ref_spec)
        t1 = time.time()
        with contextlib.redirect_stdout(buf):
            r = design.solve(spec, check_matlab=matlab)
            design.print_result(r)
        row["solve_s"] = round(time.time() - t1, 1)
        row["status4"] = r.get("status4")
        if r["mode"] in ("min_compliance", "max_bending"):
            row.update(sequence=r["notation"], n=r["n_plies"], value=r["value"], value_name=r["value_name"],
                       lambda_16x16=r["lambda_16x16"], strength_margin=r["strength_margin"], feasible=r["feasible"],
                       matlab=(r["matlab"] or {}).get("pass"), vs_qi_pct=r["vs_qi_pct"])
            b = brute_answer(spec)
            if b:
                row["enumeration_sequence"] = b
                checks["same_as_enumeration"] = b == r["notation"]
            if matlab:
                checks["matlab"] = row["matlab"] is True
        elif r["mode"] == "pareto":
            e = r["enumeration"]
            row.update(n_points=len(r["points"]), knee=r["knee"], verified=r["verified"], files=r.get("files"),
                       enumeration={k: e[k] for k in ("n_exact", "n_matched", "n_missing", "n_extra")} if e else None,
                       table=[(x["notation"], x["values"], x["rs"]) for x in r["rows"]])
            checks["table_le_10"] = len(r["rows"]) <= 10
            if matlab:
                checks["matlab"] = all((x["matlab"] or {}).get("pass") for x in r["rows"])
        else:
            row.update(ranked=[(x["rank"], x["name"].split(" (")[0], x["n"], x["mass_kg_m2"], x["status"])
                               for x in r["ranked"][:10]],
                       n_included=r["compare"]["n_included"], n_excluded=len(r["excluded"]),
                       not_ranked=[(x["name"].split(" (")[0], x["status"]) for x in r["not_ranked"]],
                       compare_s=round(r["compare"]["time_s"], 1))
            checks["time_le_330s"] = r["compare"]["time_s"] <= 330
        if explain:
            with contextlib.redirect_stdout(buf):
                answer, inf = design.explain_design(r, backend=backend)
            row["explanation"] = {"source": inf["source"], "first_issues": inf["first_issues"],
                                  "issues": inf["issues"], "text": answer,
                                  "prebuilt_self_check": inf.get("prebuilt_self_check"),
                                  "rejected": inf.get("rejected")}
            row["explain_backend"] = llm.LAST_BACKEND
            checks["explanation_checked"] = not inf.get("prebuilt_self_check")
    except Exception as e:      # recorded, the case fails
        row["error"] = f"{type(e).__name__}: {str(e)[:300]}"
        checks["no_error"] = False
    finally:
        row["checks"] = checks
        row["correct"] = bool(checks) and all(checks.values())
        row["printed"] = buf.getvalue()[-5000:]
        row["total_s"] = round(time.time() - t0, 1)
    return row


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", nargs="*", default=GROUPS, choices=GROUPS)
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--backend", default="ollama", choices=["ollama", "hf"])
    ap.add_argument("--no-matlab", action="store_true")
    ap.add_argument("--no-explain", action="store_true")
    ap.add_argument("--out", default=None)
    ap.add_argument("--hf-baseline", type=int, default=None)
    ap.add_argument("--hf-max", type=int, default=60)
    ap.add_argument("--stop-ollama", action="store_true", help="ollama stop gemma3:4b after each group")
    a = ap.parse_args()
    rows = []
    stop = False
    for g in a.group:
        for cid, grp, text, expect in CASES:
            if grp != g or (a.only and cid not in a.only):
                continue
            if a.backend == "hf" and a.hf_baseline is not None and hf_used(a.hf_baseline) + 4 > a.hf_max:
                print(f"{cid}: STOP - HF calls of the round {hf_used(a.hf_baseline)} + 4 > {a.hf_max}", flush=True)
                stop = True
                break
            row = run_case(cid, text, expect, a.backend, not a.no_matlab, not a.no_explain)
            row["group"] = g
            if a.backend == "hf":
                row["hf_used_after"] = hf_used(a.hf_baseline or 0)
            rows.append(row)
            ex = row.get("explanation") or {}
            print(f"{cid}: {'PASS' if row['correct'] else 'FAIL'}  [{g}] mode={row.get('mode')} "
                  f"status={row.get('status4')} "
                  + (f"{row.get('sequence')} " if row.get("sequence") else "")
                  + (f"points={row.get('n_points')} enum={row.get('enumeration')} " if g == "pareto" else "")
                  + (f"top={row.get('ranked', [])[:3]} " if g == "material_compare" else "")
                  + (f"refusal='{row.get('refusal', '')[:80]}' " if row.get("refusal") else "")
                  + f"expl={ex.get('source')} first_issues={len(ex.get('first_issues') or [])} "
                  f"checks={ {k: v for k, v in row['checks'].items() if not v} or 'ok'} {row['total_s']} s"
                  + (f"  [{row['error']}]" if row.get("error") else ""), flush=True)
            if a.backend == "hf" and any(x in str(row.get("error", "")) for x in ("402", "429", "Payment",
                                                                                   "Too Many")):
                print(f"{cid}: STOP - quota error of the HF backend", flush=True)
                stop = True
                break
        if a.stop_ollama and a.backend == "ollama":
            subprocess.run(["ollama", "stop", "gemma3:4b"], capture_output=True)
            print(f"[group {g} done: ollama stop gemma3:4b]", flush=True)
        if stop:
            break
    n_ok = sum(1 for r in rows if r["correct"])
    print(f"\n{n_ok}/{len(rows)} cases correct")
    if a.backend == "hf" and a.hf_baseline is not None:
        print(f"HF calls of the round so far: {hf_used(a.hf_baseline)}")
    if a.out:
        os.makedirs(a.out, exist_ok=True)
        tag = "_".join(a.group) if len(a.group) < len(GROUPS) else "all"
        with open(os.path.join(a.out, f"e2e_{a.backend}_{tag}.json"), "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=1, default=str)
    print("ALL PASS" if n_ok == len(rows) else f"FAILED: {len(rows) - n_ok} case(s)")
    return 0 if n_ok == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
