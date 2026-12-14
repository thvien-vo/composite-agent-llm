"""
material_compare.py - which material gives the lightest laminate (round 3, design mode "material_compare").

For every material of the data (v2) that has ALL nine ply properties the calculation needs (the lookup rules of
materials.check_available: a missing value is never filled) AND a density and a cured ply thickness (CPT) in the
data, the design agent's lightest-laminate search (objective min_plies: fewest plies with strength margin and buckling
factor >= safety factor, design rules of rules.py) is run with THAT material's own CPT as the ply thickness. The mass
per unit area is

    m = N x CPT x rho   [kg/m^2]  (N plies, CPT in m, rho in kg/m^3)

and the materials are ranked by m. For one material the fewest plies is also the smallest mass (CPT and rho are
fixed), so the ranking is exact when every search is proven. CPT and density are the values of the data, as the
source gives them (nominal / typical / mean): none is derived here. Because of that, materials whose m is less than
3 % (TIE_REL) above the lightest are marked "tied within data uncertainty (nominal CPT, source density)": the rank
order is kept, but no single one of them is called the lightest. A typical data-sheet row, a discontinued material
and a density or CPT taken from another data set of the same system are labelled; data-sheet rows can be left out.

At most WORKERS searches run at the same time (separate processes) and the whole comparison has a time limit
(TOTAL_TIME_LIMIT); a material that is not finished in time gets the status timeout_no_design.
"""
from __future__ import annotations

import concurrent.futures as cf
from concurrent.futures.process import BrokenProcessPool
import re
import time
from typing import Dict, List, Optional, Sequence

import dataset
import materials

WORKERS = 2
TOTAL_TIME_LIMIT = 300.0         # s, whole comparison
EXACT_TIME_LIMIT = 30.0          # s, exact search of one material (then GA + local search)
TABLE_ROWS = 10
# CPT and density are nominal / source values: materials whose mass per unit area is less than TIE_REL above the
# lightest are tied with it (no single lightest material is named)
TIE_REL = 0.03
TIE_NOTE = "tied within data uncertainty (nominal CPT, source density)"
FIBRE_WORDS = {"carbon": r"carbon|graphite|cfrp|sợi\s+các[\s-]?bon|cacbon",
               "glass": r"glass|gfrp|sợi\s+thủy\s+tinh|thuỷ\s+tinh|thủy\s+tinh",
               "aramid": r"aramid|kevlar"}
MATRIX_WORDS = {"epoxy": r"epoxy|epoxi", "bismaleimide": r"bismaleimide|\bbmi\b", "PAEK": r"\bpaek\b|\bpeek\b|"
                r"thermoplastic|nhựa\s+nhiệt\s+dẻo"}
EXCLUDE_DATASHEET = (r"(?:exclude|without|leave\s+out|no|except|not\s+(?:use|using|include|including))\s+(?:the\s+)?"
                     r"(?:typical\s+)?(?:data[- ]?sheets?|datasheet\s+values?)|measured\s+(?:values?\s+|data\s+)?only|"
                     r"only\s+measured|(?:không\s+dùng|bỏ|loại(?:\s+bỏ)?|trừ)\s+(?:các\s+)?(?:giá\s+trị\s+|số\s+liệu\s+)?"
                     r"datasheet|chỉ\s+(?:dùng\s+)?số\s+liệu\s+đo")
LABEL_SAME_SYSTEM = "density / CPT from another data set of the same system"


class CompareRefusal(ValueError):
    """The comparison cannot be made (data v1, no material left after the filters...)."""


def _num(x) -> Optional[float]:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return None if v != v else v


def labels(r: Dict) -> List[str]:
    out = []
    if dataset.is_datasheet(r):
        out.append(dataset.DATASHEET_LABEL)
    if dataset.is_discontinued(r):
        out.append("discontinued")
    basis = f"{r.get('density_basis') or ''} {r.get('CPT_basis') or ''}"
    if "same system, different data set" in basis:
        out.append(LABEL_SAME_SYSTEM)
    return out


def read_filters(text: str) -> Dict:
    """Restrictions written in the request: fibre class, matrix family, named materials, data-sheet rows left out."""
    low = text.lower()
    fibres = sorted(k for k, rx in FIBRE_WORDS.items() if re.search(rx, low))
    matrices = sorted(k for k, rx in MATRIX_WORDS.items() if re.search(rx, low))
    named, unknown = [], []
    for m in re.finditer(r"(?<![\w/])([A-Za-z][\w.\-]*(?:\s+\d+[kK])?\s*/\s*[\w][\w.\-]*)", text):
        cand = m.group(1)
        if re.fullmatch(r"(?i)(?:carbon|graphite|glass|aramid|kevlar|e-glass|s-glass)\s*/\s*(?:epoxy|bmi|"
                        r"bismaleimide|paek|peek|thermoplastic)", cand) or re.fullmatch(r"(?i)k?n\s*/\s*m+|kg\s*/\s*m\S*|"
                                                                                       r"g\s*/\s*cm\S*", cand):
            continue
        row, _ = materials.resolve(cand, cand)
        if row:
            if row not in named:
                named.append(row)
        else:
            unknown.append(cand)
    return {"fibres": fibres, "matrices": matrices, "named": named, "unknown_names": unknown,
            "exclude_datasheet": bool(re.search(EXCLUDE_DATASHEET, low))}


def candidates(filters: Optional[Dict] = None) -> Dict:
    """-> {"included": [material info], "excluded": [(material, reason)], "filtered_out": [(material, reason)]}.
    Every row of the data is either included, excluded (data missing) or filtered out (by the request)."""
    if not dataset.V2:
        raise CompareRefusal("the material comparison needs data v2 (density and cured ply thickness); data v1 has "
                             "neither (COMPOSITE_DATA=v1)")
    f = filters or {}
    inc, exc, flt = [], [], []
    for _, r in materials.table().iterrows():
        r = r.to_dict()
        name = r["material"]
        disp = dataset.display_name(r)
        if f.get("named") and name not in f["named"]:
            continue                                   # not one of the materials named in the request
        if f.get("fibres") and r["fiber_class"] not in f["fibres"]:
            flt.append((disp, f"fibre {r['fiber_class']} (the request asks for {', '.join(f['fibres'])})"))
            continue
        if f.get("matrices") and r["matrix_family"] not in f["matrices"]:
            flt.append((disp, f"matrix {r['matrix_family']} (the request asks for {', '.join(f['matrices'])})"))
            continue
        if f.get("exclude_datasheet") and dataset.is_datasheet(r):
            flt.append((disp, f"{dataset.DATASHEET_LABEL} (the request leaves them out)"))
            continue
        try:
            materials.check_available(name)
        except materials.MissingPropertyError as e:
            miss = [k for k, lab in materials.LABELS.items() if lab in str(e)]
            exc.append((disp, "missing ply properties" + (f": {', '.join(miss)}" if miss else "")))
            continue
        rho, cpt = _num(r.get("density_gcm3")), _num(r.get("CPT_mm"))
        if rho is None or cpt is None:
            what = " and ".join(x for x, v in (("density", rho), ("cured ply thickness (CPT)", cpt)) if v is None)
            exc.append((disp, f"missing {what}"))
            continue
        group = materials.GROUP_OF_CLASS.get(r["fiber_class"])
        if group is None:
            exc.append((disp, f"fibre class {r['fiber_class']} is not CFRP, GFRP or Kevlar"))
            continue
        inc.append({"material": name, "name": disp, "id": int(r["id"]), "group": group, "rho_gcm3": rho,
                    "cpt_mm": cpt, "density_basis": r.get("density_basis"), "cpt_basis": r.get("CPT_basis"),
                    "labels": labels(r), "fiber_class": r["fiber_class"], "matrix_family": r["matrix_family"]})
    return {"included": inc, "excluded": exc, "filtered_out": flt}


def _problem(info: Dict, loads: Dict[str, float], sf: float, a: float, b: float, n_min: int, n_max: int,
             max_contiguous, min_fraction, shear_both: bool, ritz_terms: int):
    from optimization.api import make_problem
    from optimization.evaluate import Plate
    from optimization.material import get_material
    from optimization.rules import Rules
    mat = get_material(info["material"], info["group"], verbose=False)
    rules = Rules(n_min=n_min, n_max=n_max, max_contiguous=max_contiguous, min_fraction=min_fraction)
    return make_problem(loads, material=mat, rules=rules, safety_factor=sf, plate=Plate(a, b),
                        ply_thickness=info["cpt_mm"] * 1e-3, ritz_terms=ritz_terms, shear_both_signs=shear_both), mat


def mark_ties(ranked: List[Dict], rel: float = TIE_REL) -> List[Dict]:
    """ranked: feasible results, lightest first. Each gets above_lightest_pct (100 (m - m1) / m1) and tie_note: TIE_NOTE
    when its mass per unit area is less than `rel` (3 %) above the lightest AND at least one other material is (the
    lightest included), else None. Returns the tied results (lightest first; empty when no other material is within
    `rel`)."""
    if not ranked:
        return []
    m1 = ranked[0]["mass_kg_m2"]
    for r in ranked:
        r["above_lightest_pct"] = 100.0 * (r["mass_kg_m2"] - m1) / m1
    group = [r for r in ranked if round((r["mass_kg_m2"] - m1) / m1, 12) < rel]
    if len(group) < 2:
        group = []
    ids = {id(r) for r in group}
    for r in ranked:
        r["tie_note"] = TIE_NOTE if id(r) in ids else None
    return group


def status4(search: Dict, feasible: bool) -> str:
    if search["proven"] and search["status"] == "infeasible":
        return "infeasible"
    if search["proven"] and search["status"] == "optimal" and feasible:
        return "proven_optimal"
    return "feasible_not_proven" if feasible else "timeout_no_design"


def run_one(info: Dict, setup: Dict, deadline: float) -> Dict:
    """Lightest laminate of one material (runs in a worker process)."""
    t0 = time.time()
    out = {"material": info["material"], "name": info["name"]}
    remaining = deadline - time.time()
    if remaining < 2.0:
        out.update(status="timeout_no_design", reason="not started: total time limit of the comparison reached",
                   time_s=0.0)
        return out
    try:
        from optimization.api import design_search
        from optimization.evaluate import analyze_design
        from optimization.rules import notation
        p, _ = _problem(info, **setup)
        s = design_search(p, objective="min_plies", time_limit=min(EXACT_TIME_LIMIT, remaining))
        full = s["full"]
        det = analyze_design(p, full)
        feasible = bool(det["margin"] >= p.safety_factor)
        rf = det["rf"]
        strength = min(v for k, v in rf.items() if k != "buckling")
        n = len(full)
        out.update(status=status4(s, feasible), search_status=s["status"], proven=bool(s["proven"]),
                   n_proven=bool(s.get("n_proven")), feasible=feasible, n=n, full=[int(x) for x in full],
                   notation=notation(full, True), margin=float(det["margin"]), strength_margin=float(strength),
                   lam=float(rf.get("buckling", float("inf"))), governing=det["governing"],
                   mass_kg_m2=n * info["cpt_mm"] * info["rho_gcm3"], thickness_mm=n * info["cpt_mm"],
                   ga_used=s.get("ga") is not None, exact_status=s["exact"].get("status"),
                   time_s=time.time() - t0)
    except Exception as e:          # recorded, never hidden
        out.update(status="error", reason=f"{type(e).__name__}: {str(e)[:200]}", time_s=time.time() - t0)
    return out


def compare(loads: Dict[str, float], safety_factor: float = 1.5, a: float = 0.5, b: float = 0.5, n_min: int = 8,
            n_max: int = 64, max_contiguous=4, min_fraction=0.10, shear_both: bool = False, ritz_terms: int = 8,
            filters: Optional[Dict] = None, workers: int = WORKERS, total_time_limit: float = TOTAL_TIME_LIMIT,
            progress=None) -> Dict:
    """Run every included material (at most `workers` at a time, within total_time_limit) and rank them by kg/m^2.
    Returns {"ranked": [result, best first], "not_ranked": [results without a feasible design], "excluded",
    "filtered_out", "time_s", "workers", "total_time_limit"}."""
    t0 = time.time()
    cand = candidates(filters)
    if not cand["included"]:
        raise CompareRefusal("no material of the data has all the ply properties, a density and a cured ply "
                             "thickness" + (" after the restrictions of the request" if filters and any(
                                 filters.get(k) for k in ("fibres", "matrices", "named", "exclude_datasheet")) else ""))
    setup = dict(loads=loads, sf=safety_factor, a=a, b=b, n_min=n_min, n_max=n_max, max_contiguous=max_contiguous,
                 min_fraction=min_fraction, shear_both=shear_both, ritz_terms=ritz_terms)
    deadline = t0 + total_time_limit
    infos = {i["material"]: i for i in cand["included"]}
    results = {}
    broken = None
    ex = cf.ProcessPoolExecutor(max_workers=max(1, int(workers)))
    try:
        futs = {ex.submit(run_one, info, setup, deadline): name for name, info in infos.items()}
        try:
            for fut in cf.as_completed(futs, timeout=max(1.0, deadline - time.time()) + 60.0):
                try:
                    r = fut.result()
                except BrokenProcessPool as e:          # a worker died (e.g. out of memory): the pool is gone
                    broken = f"{type(e).__name__}: {str(e)[:160]}"
                    break
                except Exception as e:                  # recorded, never hidden
                    r = {"material": futs[fut], "name": infos[futs[fut]]["name"], "status": "error",
                         "reason": f"{type(e).__name__}: {str(e)[:200]}", "time_s": None}
                results[futs[fut]] = r
                if progress:
                    progress(r)
        except cf.TimeoutError:
            pass
    finally:
        ex.shutdown(wait=False, cancel_futures=True)
    if broken:                                          # the rest, one by one in this process, within the time left
        for name, info in infos.items():
            if name not in results:
                r = run_one(info, setup, deadline)
                r["note"] = f"run in the main process: the process pool stopped ({broken})"
                results[name] = r
                if progress:
                    progress(r)
    for name in infos:
        if name not in results:
            results[name] = {"material": name, "name": infos[name]["name"], "status": "timeout_no_design",
                             "reason": "not finished within the total time limit", "time_s": None}
    for name, r in results.items():
        r.update({k: infos[name][k] for k in ("rho_gcm3", "cpt_mm", "labels", "group", "id", "density_basis",
                                              "cpt_basis")})
    ok = [r for r in results.values() if r.get("feasible")]
    ok.sort(key=lambda r: (round(r["mass_kg_m2"], 12), r["n"], r["name"]))
    for i, r in enumerate(ok, 1):
        r["rank"] = i
    tied = mark_ties(ok)
    rest = sorted((r for r in results.values() if not r.get("feasible")), key=lambda r: r["name"])
    return {"ranked": ok, "not_ranked": rest, "excluded": cand["excluded"], "filtered_out": cand["filtered_out"],
            "tied": [r["material"] for r in tied], "tie_rel": TIE_REL,
            "n_included": len(infos), "time_s": time.time() - t0, "workers": workers,
            "total_time_limit": total_time_limit, "setup": setup}


def check_top(res: Dict, k: int = TABLE_ROWS, check_matlab: bool = True) -> None:
    """MATLAB strength check and polynomial Ritz buckling check of the first k ranked designs (in place)."""
    import numpy as np
    from optimization import buckling
    from optimization.evaluate import analyze_design
    for r in res["ranked"][:k]:
        info = {"material": r["material"], "group": r["group"], "cpt_mm": r["cpt_mm"]}
        p, _ = _problem(info, **res["setup"])
        det = analyze_design(p, r["full"])
        D = det["ABD"][3:, 3:]
        bk = []
        if "buckling" in det["rf"] and np.isfinite(det["rf"]["buckling"]):
            a, b = p.plate.a, p.plate.b
            for Nx, Ny, Nxy in p.load_cases():
                lam_s = float(buckling.ritz_full(D, Nx, Ny, Nxy, a, b, *buckling.terms_for(p.ritz_terms, a, b))[0])
                lam_p = buckling.ritz_polynomial(D, Nx, Ny, Nxy, a, b, p=12)
                bk.append({"Nxy": Nxy, "lambda_sine": lam_s, "lambda_polynomial": lam_p,
                           "difference_pct": 100.0 * (lam_s - lam_p) / lam_p if np.isfinite(lam_p) else None})
        r["buckling_check"] = bk
        r["matlab"] = None
        if check_matlab:
            try:
                import design
                design._share_matlab_engine()
                from optimization.matlab_check import verify_design
                v = verify_design(p, r["full"], det)
                r["matlab"] = {"pass": v["pass"], "e_rf": v["e_rf"]}
            except Exception as e:
                r["matlab"] = {"pass": None, "error": f"{type(e).__name__}: {str(e)[:200]}"}
