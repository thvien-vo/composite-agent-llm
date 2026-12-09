"""
Validation of the FSDT plate module (python/fsdt.py, task 6c).

  1 Navier (written for this project) against published FSDT values: [0/90/90/0] square plate, sinusoidal load,
    E1 = 25 E2, G12 = G13 = 0.5 E2, G23 = 0.2 E2, nu12 = 0.25: Reddy & Chao (1981), Nuclear Engineering and Design
    64:153-167, as tabulated in S. Natarajan, H. Nguyen-Xuan, A.J.M. Ferreira, E. Carrera, "Static bending and free
    vibration of cross ply laminated composite plates using NURBS based finite element method and unified
    formulation", arXiv:1312.4032v1 (14/12/2013), Table 2, rows "FSDT [29]" (a/h = 10 and 100). The Reddy & Chao
    paper itself was not read.
  2 CS-DSG3 FEM against Navier: a/h = 4, 10, 20, 100; meshes 4, 8, 16, 32, 64 cells per side; sinusoidal and
    uniform load; w, sigma_xx, sigma_yy, tau_xz (normalised as in 1). Nodal strains by patch recovery (fsdt.recover);
    the Navier reference for the uniform load uses odd m, n <= 3199 (tau_xz at the edge converges like 1/terms:
    estimated truncation <= 0.013 %).
  3 thin-plate limit: FSDT (Navier, FEM 64 x 64) -> classical plate theory with the project D matrix as a/h grows.
  4 other laminates: antisymmetric [0/90] (B != 0) against Navier; quasi-isotropic [0/45/-45/90]s (no Navier):
    mesh convergence only (meshes up to 128; the first run, meshes up to 64, changed 0.561 % from 32 to 64).
Tolerances (project rules): numerical result <= 0.5 % from the reference value; published table <= 1 %.
Run: venv\\Scripts\\python.exe tests\\fsdt\\run_validation.py [--out DIR] [--quick]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "python"))

import fsdt                                                            # noqa: E402

E2 = 1.0e9
PLY = fsdt.Ply(E1=25 * E2, E2=E2, G12=0.5 * E2, nu12=0.25, G13=0.5 * E2, G23=0.2 * E2)
A = B = 1.0
Q0 = 1.0e3
# Natarajan et al. (2013) Table 2, rows "FSDT [29]" (Reddy & Chao 1981): w, sxx(a/2,a/2,h/2), syy(a/2,a/2,h/4),
# txz(0,a/2,0); the a/h = 100 deflection is printed "04337" (read as 0.4337)
PUBLISHED = {10: (0.6628, 0.4989, 0.3615, 0.1667), 100: (0.4337, 0.5382, 0.2705, 0.1780)}
TOL_NUM, TOL_PUB = 0.005, 0.01
CHECKS = []


def check(ok, what):
    CHECKS.append({"ok": bool(ok), "what": what})
    print(("PASS " if ok else "FAIL ") + what, flush=True)


def lam_for(angles, ah):
    h = A / ah
    return fsdt.laminate(angles, [h / len(angles)] * len(angles), PLY)


def ply_of(lam, z):
    """Index of the ply that contains z; at an interface the ply nearer the mid-plane (Pagano's sigma_yy at z = h/4
    is in the inner 90 degree ply); z = +-h/2: the outer ply."""
    zi = z - 1e-9 * lam.h * np.sign(z)
    k = int(np.searchsorted(lam.z, zi, side="right")) - 1
    return min(max(k, 0), len(lam.angles) - 1)


def normalised(lam, f_center, f_edge):
    """w, sxx(h/2), syy(h/4), txz(z = 0, constitutive, no k) from the field values at (a/2, b/2) and (0, b/2)."""
    h = lam.h

    def s(f, z):
        k = ply_of(lam, z)
        return fsdt.qbar(lam.Q, lam.angles[k]) @ (np.asarray(f["eps0"]) + z * np.asarray(f["kappa"]))
    k0 = ply_of(lam, 0.0)
    txz = lam.Qs[k0][0] @ np.asarray(f_edge["gamma"])
    return np.array([100 * f_center["w"] * E2 * h ** 3 / (Q0 * A ** 4), s(f_center, h / 2)[0] * h ** 2 / (Q0 * A ** 2),
                     s(f_center, h / 4)[1] * h ** 2 / (Q0 * A ** 2), txz * h / (Q0 * A)])


def fem_fields(r, node):
    return {"w": r["U"][node, 2], "eps0": r["eps0"][node], "kappa": r["kappa"][node], "gamma": r["gamma"][node]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "tests" / "fsdt" / "out"))
    ap.add_argument("--quick", action="store_true", help="meshes 16, 32, 64 and a/h = 10, 100 only (the 0.5 % criteria apply to the 64 mesh)")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    t0 = time.perf_counter()
    meshes = (16, 32, 64) if args.quick else (4, 8, 16, 32, 64)
    ratios = (10, 100) if args.quick else (4, 10, 20, 100)
    names = ("w", "sxx", "syy", "txz")
    res = {"published": [], "fem_vs_navier": [], "clt_limit": [], "other": []}

    # 1 Navier vs published FSDT
    for ah, pub in PUBLISHED.items():
        lam = lam_for([0, 90, 90, 0], ah)
        F = fsdt.navier(lam, A, B, Q0, "sine")["fields"]
        nv = normalised(lam, F(A / 2, B / 2), F(0, B / 2))
        for nm, v, p in zip(names, nv, pub):
            d = abs(v) / p - 1
            res["published"].append({"a_h": ah, "quantity": nm, "navier": float(v), "published": p, "rel_diff": d})
            check(abs(d) <= TOL_PUB, f"1 a/h={ah} {nm}: Navier {abs(v):.4f} vs published {p} ({100 * d:+.3f} %)")

    # 2 FEM vs Navier
    for load in ("sine", "uniform"):
        for ah in ratios:
            lam = lam_for([0, 90, 90, 0], ah)
            F = fsdt.navier(lam, A, B, Q0, load, terms=3199)["fields"]   # edge shear series: truncation <= 0.013 %
            nv = normalised(lam, F(A / 2, B / 2), F(0, B / 2))
            for n in meshes:
                r = fsdt.fem(lam, A, B, Q0, load, nx=n)
                fv = normalised(lam, fem_fields(r, r["center"]), fem_fields(r, fsdt.nearest(r, 0, B / 2)))
                row = {"load": load, "a_h": ah, "mesh": n, "n_dof": r["n_dof"], "time_s": r["time_s"],
                       **{f"navier_{k}": float(v) for k, v in zip(names, nv)},
                       **{f"fem_{k}": float(v) for k, v in zip(names, fv)},
                       **{f"err_{k}": float(fv[i] / nv[i] - 1) for i, k in enumerate(names)}}
                res["fem_vs_navier"].append(row)
                print(f"  {load:7} a/h={ah:3} mesh {n:2}: " + "  ".join(f"{k} {100 * row['err_' + k]:+7.3f}%"
                                                                         for k in names), flush=True)
            last = res["fem_vs_navier"][-1]
            check(abs(last["err_w"]) <= TOL_NUM, f"2 {load} a/h={ah}: FEM {meshes[-1]}x{meshes[-1]} w within "
                  f"0.5 % of Navier ({100 * last['err_w']:+.3f} %)")
            for k in ("sxx", "syy", "txz"):
                check(abs(last["err_" + k]) <= TOL_NUM, f"2 {load} a/h={ah}: FEM {meshes[-1]}x{meshes[-1]} {k} within "
                      f"0.5 % of Navier ({100 * last['err_' + k]:+.3f} %)")
            errs = [abs(x["err_w"]) for x in res["fem_vs_navier"] if x["load"] == load and x["a_h"] == ah]
            check(all(e2 <= e1 for e1, e2 in zip(errs, errs[1:])),
                  f"2 {load} a/h={ah}: w error decreases with every mesh refinement")

    # 3 thin-plate limit
    for ah in (4, 10, 20, 50, 100, 1000, 10000):
        lam = lam_for([0, 90, 90, 0], ah)
        wn = fsdt.navier(lam, A, B, Q0, "sine")["w_center"]
        wc = fsdt.clt_plate(lam, A, B, Q0, "sine")["w_center"]
        row = {"a_h": ah, "navier_fsdt": wn, "clt": wc, "rel_diff": wn / wc - 1}
        if ah in (100, 1000, 10000) and not args.quick:
            r = fsdt.fem(lam, A, B, Q0, "sine", nx=meshes[-1])
            row.update(fem=r["w_center"], fem_vs_clt=r["w_center"] / wc - 1, fem_vs_navier=r["w_center"] / wn - 1)
            check(abs(row["fem_vs_navier"]) <= TOL_NUM, f"3 a/h={ah}: FEM {meshes[-1]}x{meshes[-1]} w within 0.5 % of "
                  f"Navier FSDT, no shear locking ({100 * row['fem_vs_navier']:+.3f} %)")
        res["clt_limit"].append(row)
        print(f"  CLT limit a/h={ah}: FSDT/CLT - 1 = {100 * row['rel_diff']:+.3f} %"
              + (f", FEM/CLT - 1 = {100 * row['fem_vs_clt']:+.3f} %" if "fem" in row else ""), flush=True)
    # the plate without transverse shear (fem(shear_scale=1e6), used by the agent) against classical plate theory
    for ah in (10, 25, 100):
        lam = lam_for([0, 90, 90, 0], ah)
        for load in ("sine", "uniform"):
            wc = fsdt.clt_plate(lam, A, B, Q0, load, terms=399)["w_center"]
            r = fsdt.fem(lam, A, B, Q0, load, nx=meshes[-1], shear_scale=1e6)
            e = r["w_center"] / wc - 1
            res["clt_limit"].append({"a_h": ah, "load": load, "fem_no_shear": r["w_center"], "clt": wc, "err": e})
            check(abs(e) <= TOL_NUM, f"3 a/h={ah} {load}: FEM {meshes[-1]}x{meshes[-1]} without transverse shear "
                  f"(shear_scale 1e6) within 0.5 % of classical plate theory ({100 * e:+.3f} %)")
    d = [x["rel_diff"] for x in res["clt_limit"] if "rel_diff" in x]
    check(all(x2 <= x1 for x1, x2 in zip(d, d[1:])) and d[-1] <= 1e-3,
          f"3 FSDT tends to CLT as a/h grows (a/h = 10000: {100 * d[-1]:+.5f} %)")

    # 4 other laminates
    lam = lam_for([0, 90], 10)
    F = fsdt.navier(lam, A, B, Q0, "uniform", terms=3199)["fields"]
    wn = F(A / 2, B / 2)["w"]
    for n in meshes:
        r = fsdt.fem(lam, A, B, Q0, "uniform", nx=n)
        res["other"].append({"laminate": "[0/90] antisymmetric", "a_h": 10, "mesh": n, "fem_w": r["w_center"],
                             "navier_w": wn, "err_w": r["w_center"] / wn - 1})
        print(f"  [0/90] a/h=10 uniform mesh {n}: w err {100 * (r['w_center'] / wn - 1):+.3f} %", flush=True)
    check(abs(res["other"][-1]["err_w"]) <= TOL_NUM, f"4 [0/90] (B != 0): FEM w within 0.5 % of Navier "
          f"({100 * res['other'][-1]['err_w']:+.3f} %)")
    lam = lam_for([0, 45, -45, 90, 90, -45, 45, 0], 20)
    ws = []
    qi_meshes = meshes + (128,)
    for n in qi_meshes:
        r = fsdt.fem(lam, A, B, Q0, "uniform", nx=n)
        ws.append(r["w_center"])
        res["other"].append({"laminate": "[0/45/-45/90]s", "a_h": 20, "mesh": n, "fem_w": r["w_center"]})
    ch = [abs(w2 / w1 - 1) for w1, w2 in zip(ws, ws[1:])]
    for x, c in zip(res["other"][-len(ws) + 1:], ch):
        x["change_from_previous_mesh"] = c
    print(f"  [0/45/-45/90]s a/h=20 uniform: w per mesh {['%.6e' % w for w in ws]}, changes "
          f"{['%.3f%%' % (100 * c) for c in ch]}", flush=True)
    check(ch[-1] <= TOL_NUM and all(c2 < c1 for c1, c2 in zip(ch, ch[1:])),
          f"4 [0/45/-45/90]s (no Navier): mesh convergence, last change {100 * ch[-1]:.3f} %")

    n_bad = sum(not c["ok"] for c in CHECKS)
    res.update(checks=CHECKS, n_checks=len(CHECKS), n_failed=n_bad, time_s=time.perf_counter() - t0,
               material="E1 = 25 E2, G12 = G13 = 0.5 E2, G23 = 0.2 E2, nu12 = 0.25, k = 5/6", quick=args.quick)
    name = "fsdt_validation_quick.json" if args.quick else "fsdt_validation.json"
    with open(os.path.join(args.out, name), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1, default=float)
    print(f"{len(CHECKS) - n_bad}/{len(CHECKS)} checks passed ({res['time_s']:.0f} s)")
    print("ALL PASS" if n_bad == 0 else f"FAILED: {n_bad} check(s)")
    return 1 if n_bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
