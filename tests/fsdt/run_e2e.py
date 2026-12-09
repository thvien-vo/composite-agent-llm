"""
End-to-end requests through the agent in FSDT plate mode (task 6e): router -> LLM form -> Python checks -> MATLAB
CS-DSG3 -> checks -> LLM explanation -> guardrail. One run per request and backend.
A request passes when: the router sends it to the right mode; every value read (stacking sequence, ply thickness,
plate size, pressure, load shape, material) equals the expected one; the finite element check passes; the
explanation shown passed the guardrail (LLM, LLM after one retry, or the pre-built text, which is reported apart).
A request that must be refused passes when it is refused.
Run: venv\\Scripts\\python.exe tests\\fsdt\\run_e2e.py --backend hf|ollama [--out DIR]
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "python"))

import llm      # noqa: E402
import plate    # noqa: E402
import router   # noqa: E402

REQUESTS = [
    {"id": "P1", "lang": "en", "kind": "plate",
     "text": "Thick plate: T300/5208 laminate [0/90]s with 2 mm plies, 200 mm x 200 mm, simply supported on all "
             "edges, uniform pressure 0.5 MPa. Find the deflection and the ply stresses (FSDT).",
     "expect": {"angles": [0, 90, 90, 0], "t": 2e-3, "a": 0.2, "b": 0.2, "q0": 5e5, "load": "uniform",
                "material": "T300/5208"}},
    {"id": "P2", "lang": "en", "kind": "plate",
     "text": "What is the deflection under pressure of an IM7/8552 [0/45/-45/90]s plate, ply thickness 0.125 mm, "
             "a = 150 mm, b = 100 mm, uniform pressure of 20 kPa?",
     "expect": {"angles": [0, 45, -45, 90, 90, -45, 45, 0], "t": 0.125e-3, "a": 0.15, "b": 0.1, "q0": 2e4,
                "load": "uniform", "material": "IM7/8552"}},
    {"id": "P3", "lang": "vi", "kind": "plate",
     "text": "Tấm dày Scotchply 1002 xếp lớp [0/90/0], mỗi lớp dày 3 mm, tấm vuông 120 mm x 120 mm, tựa đơn bốn "
             "cạnh, chịu áp suất phân bố đều 2 MPa. Tính độ võng và ứng suất trong các lớp.",
     "expect": {"angles": [0, 90, 0], "t": 3e-3, "a": 0.12, "b": 0.12, "q0": 2e6, "load": "uniform",
                "material": "Scotchply 1002"}},
    {"id": "P4", "lang": "en", "kind": "plate",
     "text": "Does transverse shear matter here? AS4/3501-6 plate [0/90/90/0], total thickness 10 mm, 100 mm x 100 mm,"
             " sinusoidal pressure with peak q0 = 1 MPa, all edges simply supported.",
     "expect": {"angles": [0, 90, 90, 0], "t": 2.5e-3, "a": 0.1, "b": 0.1, "q0": 1e6, "load": "sine",
                "material": "AS4/3501-6"}},
    {"id": "P5", "lang": "vi", "kind": "plate",
     "text": "Độ võng của tấm CFRP [45/-45]s, mỗi lớp 1 mm, kích thước 300 mm x 200 mm, áp suất đều 5 kPa, tựa đơn.",
     "expect": {"angles": [45, -45, -45, 45], "t": 1e-3, "a": 0.3, "b": 0.2, "q0": 5e3, "load": "uniform",
                "material": "CFRP"}},
    {"id": "R1", "lang": "en", "kind": "refused",
     "text": "Thick plate [0/90]s T300/5208, 1 mm plies, 200 mm x 200 mm with clamped edges, uniform pressure 0.2 MPa:"
             " deflection?"},
    {"id": "R2", "lang": "en", "kind": "refused",
     "text": "Deflection of a T300/5208 [0/90]s plate, 1 mm plies, 200 mm x 200 mm, under a point load at the centre "
             "and a pressure of 10 kPa."},
    {"id": "A1", "lang": "en", "kind": "analysis", "route_only": True,
     "text": "CFRP [0/90]s, 0.125 mm plies, Nx = 1 kN/m"},
]


def close(x, y, tol=1e-9):
    return abs(x - y) <= tol * max(abs(x), abs(y), 1e-30)


def hf_calls():
    try:
        with open(llm.HF_CALL_LOG, encoding="utf-8") as f:
            return sum(1 for _ in f)
    except OSError:
        return 0


def run_one(req, backend):
    row = {"id": req["id"], "lang": req["lang"], "expected_kind": req["kind"], "text": req["text"]}
    buf = io.StringIO()
    t0 = time.time()
    try:
        with contextlib.redirect_stdout(buf):
            try:
                kind, why = router.classify(req["text"], backend=backend)
            except router.UnclearRequest as e:
                kind, why = "refused", str(e)
            row.update(kind=kind, why=why)
            if kind == "plate" and not req.get("route_only"):
                try:
                    out = plate.main(req["text"], backend=backend, lang=req["lang"])
                    plate.print_explanation(out)
                except plate.PlateRefusal as e:
                    row.update(kind="refused", why=str(e))
                    out = None
                if out:
                    sp, r, info = out["spec"], out["result"], out["explanation"] or {}
                    e = req.get("expect", {})
                    got = {"angles": sp["angles"], "t": sp["thicknesses"][0], "a": sp["a"], "b": sp["b"],
                           "q0": sp["q0"], "load": sp["load"], "material": sp["material_name"]}
                    wrong = [k for k, v in e.items() if not (
                        [float(x) for x in got[k]] == [float(x) for x in v] if k == "angles" else
                        close(got[k], v) if isinstance(v, float) else got[k] == v)]
                    row.update(read=got, read_wrong=wrong, uniform_thickness=len(set(sp["thicknesses"])) == 1,
                               w_max_mm=r["w_max"] * 1e3, w_clt_mm=r["w_clt"] * 1e3, shear_pct=r["shear_pct"], shear_share_pct=r["shear_share_pct"],
                               check=r["check"], fi=r["failure"]["fi"], safe=r["safe"], a_h=r["a_h"],
                               g_sensitivity_pct=r["g_sensitivity_pct"], notes=sp["notes"], defaults=sp["defaults"],
                               llm_form=sp.get("raw"), form_attempts=len(sp.get("attempts", [])),
                               explanation=out["answer"], explanation_source=info.get("source"),
                               first_issues=info.get("first_issues"), final_issues=info.get("issues"),
                               prebuilt_self_check=info.get("prebuilt_self_check"), rejected=info.get("rejected"),
                               guardrail_now=plate.explanation_issues(out["answer"], r) if out["answer"] else None,
                               solve_s=r["time_s"])
    except Exception as ex:          # noqa: BLE001 - a failed request is a result
        row.update(error=f"{type(ex).__name__}: {ex}")
    row["log"] = buf.getvalue()
    row["time_s"] = time.time() - t0
    if req["kind"] == "refused":
        row["pass"] = row.get("kind") == "refused"
    elif req.get("route_only"):
        row["pass"] = row.get("kind") == req["kind"]
    else:
        row["pass"] = (row.get("kind") == "plate" and not row.get("error") and not row.get("read_wrong")
                       and row.get("check", {}).get("pass") is True and row.get("explanation") is not None
                       and not row.get("guardrail_now"))
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", required=True, choices=["hf", "ollama"])
    ap.add_argument("--out", default=str(ROOT / "tests" / "fsdt" / "out"))
    ap.add_argument("--only", nargs="*")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    rows, hf0 = [], hf_calls()
    for req in REQUESTS:
        if args.only and req["id"] not in args.only:
            continue
        row = run_one(req, args.backend)
        rows.append(row)
        print(f"{row['id']} {row['lang']} expected {row['expected_kind']:8} got {row.get('kind', '?'):8} "
              f"{'PASS' if row['pass'] else 'FAIL'}  {row['time_s']:.0f} s"
              + (f"  read_wrong={row['read_wrong']}" if row.get("read_wrong") else "")
              + (f"  explanation={row.get('explanation_source')}" if row.get("explanation_source") else "")
              + (f"  ERROR {row['error'][:200]}" if row.get("error") else ""), flush=True)
        if args.backend == "hf" and any(x in (row.get("error") or "") for x in ("402", "429")):
            print("HF quota error (402/429): stopping the gpt-oss part here", flush=True)
            break
    res = {"backend": args.backend, "model": llm.HF_MODEL if args.backend == "hf" else llm.MODEL,
           "n": len(rows), "n_pass": sum(r["pass"] for r in rows), "hf_calls": hf_calls() - hf0, "rows": rows}
    name = f"e2e_{args.backend}.json" if not args.only else f"e2e_{args.backend}_{'_'.join(args.only)}.json"
    with open(os.path.join(args.out, name), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1, ensure_ascii=False, default=str)
    print(f"{res['n_pass']}/{res['n']} requests passed ({args.backend}, {res['model']}); HF calls {res['hf_calls']}")
    try:
        from matlab_clt import close_engine
        close_engine()
    except Exception:          # noqa: BLE001
        pass


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
