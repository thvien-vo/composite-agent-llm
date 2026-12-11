"""
make_expected.py - computes the numbers of the answers of cases.py with Python / MATLAB from the HAND-WRITTEN input
data (never from an LLM, never from the agent's reading of the text) and writes expected.json.

  analysis : materials.ply_properties + MATLAB clt_engine.m (matlab_clt.run_clt) + llm.summarize on the hand-written
             laminate -> largest Max Stress failure index, critical ply, safe / fails
  question : the database CSV (materials.table): the value of the column, or the row with the largest value
  design   : benchmark_design.direct_optimize on the hand-written specification (exhaustive search; if it is not
             proven within the time limit, the GA + local search with seed 0 as well)
  plate    : plate.solve on the hand-written plate (FSDT CS-DSG3, MATLAB) -> largest deflection, failure index
Run once, before the first run of the benchmark: venv\\Scripts\\python.exe tests\\agent_eval\\make_expected.py
"""
import contextlib
import io
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "python"))
sys.path.insert(0, HERE)

import argparse  # noqa: E402
import importlib  # noqa: E402


def analysis(e):
    import llm
    from materials import ply_properties
    from matlab_clt import run_clt
    from schemas import CLTInput
    problem = CLTInput(material=e["material"], material_name=e["row"],
                       plies=[{"angle": a, "thickness": t} for a, t in zip(e["angles"], e["thickness"])],
                       loads=e["loads"])
    material, source, notes = ply_properties(problem)
    result = run_clt(problem, material)
    s = llm.summarize(problem, result, material)
    return {"max_failure_index": s["max_failure_index"], "critical_ply": s["critical_ply"],
            "critical_plies": s["plies_with_same_max_index"], "safe": bool(s["safe"]),
            "ABD11_N_per_m": s["ABD11_N_per_m"], "material_source": source}


def question(e):
    import materials
    t = materials.table()
    if e["kind"] == "value":
        r = t.set_index("material").loc[e["material"]]
        v = r[e["property"]]
        return {"value": None if (v is None or (isinstance(v, float) and math.isnan(v))) else float(v),
                "source": r["source"]}
    if e["kind"] == "ranking":
        d = t if not e["fiber_class"] else t[t["fiber_class"] == e["fiber_class"]]
        d = d[d[e["property"]].notna()]
        i = d[e["property"]].idxmax()
        top = d.loc[i]
        ties = d[d[e["property"]] == top[e["property"]]]["material"].tolist()
        return {"material": top["material"], "value": float(top[e["property"]]), "ties": ties}
    return {}


def design_case(e):
    sys.path.insert(0, os.path.join(ROOT, "python"))
    import benchmark_design
    out = {}
    t0 = time.time()
    d = benchmark_design.direct_optimize(e["spec"], True)
    out["exhaustive"] = {"notation": d.notation, "n": d.n_plies, "margin": d.margin, "status": d.status,
                         "seconds": round(time.time() - t0, 1)}
    best = d
    # the exact search stopped without a proof: the agent answers with the GA + local search, so that is expected too
    if e["spec"]["objective"] != "max_stiffness" and d.status in ("feasible_not_proven", "timeout_no_design"):
        t0 = time.time()
        g = benchmark_design.direct_optimize(e["spec"], False)
        out["ga"] = {"notation": g.notation, "n": g.n_plies, "margin": g.margin, "status": g.status,
                     "seconds": round(time.time() - t0, 1)}
        best = g
    out["feasible"] = bool(best.margin is not None and best.margin >= e["spec"]["safety_factor"]) \
        if e["spec"]["objective"] != "max_stiffness" else None
    return out


def plate_case(e):
    import plate
    from materials import ply_properties
    from schemas import CLTInput
    problem = CLTInput(material=e["material"], material_name=e["row"],
                       plies=[{"angle": a, "thickness": t} for a, t in zip(e["angles"], e["thickness"])],
                       loads={"Nx": 0, "Ny": 0, "Nxy": 0})
    material, source, _ = ply_properties(problem)
    g13 = e["G13"] if e["G13"] else material["G12"]
    g23 = e["G23"] if e["G23"] else material["E2"] / (2 * (1 + plate.NU23_ASSUMED))
    src = {"G13": "text" if e["G13"] else "assumed", "G23": "text" if e["G23"] else "assumed"}
    spec = {"problem": problem, "angles": e["angles"], "thicknesses": e["thickness"], "a": e["a"], "b": e["b"],
            "q0": e["q0"], "load": e["load"], "edges": "simply supported", "material": material,
            "material_source": source, "material_name": e["row"] or e["material"], "G13": g13, "G23": g23,
            "G_source": src, "notes": [], "defaults": [], "unused_numbers": []}
    r = plate.solve(spec)
    f = r["failure"]
    return {"w_max_mm": r["w_max"] * 1e3, "w_center_mm": r["w_center"] * 1e3, "fi": f["fi"], "ply": f["ply"],
            "safe": bool(r["safe"]), "check": {k: (bool(v) if k == "pass" else v) for k, v in r["check"].items()},
            "G13": g13, "G23": g23}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", default="cases", help="module with CASES (pilot_cases = old texts, harness test)")
    args = ap.parse_args()
    cases = importlib.import_module(args.cases)
    out = {"written": time.strftime("%Y-%m-%d %H:%M"), "cases": {}}
    for cid, group, lang, text, e in cases.CASES:
        t0 = time.time()
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            if e["route"] == "analysis":
                x = analysis(e)
            elif e["route"] == "question":
                x = question(e)
            elif e["route"] == "design":
                x = design_case(e)
            elif e["route"] == "plate":
                x = plate_case(e)
            else:
                x = {}
        out["cases"][cid] = x
        print(f"{cid} {e['route']:9} {time.time() - t0:6.1f} s  {json.dumps(x, default=str)[:150]}", flush=True)
    try:
        import matlab_clt
        matlab_clt.close_engine()
    except Exception:
        pass
    dst = os.path.join(HERE, "expected.json" if args.cases == "cases" else f"{args.cases}_expected.json")
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1, ensure_ascii=False, default=str)
    print("written", dst)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
