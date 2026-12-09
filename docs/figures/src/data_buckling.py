r"""
data_buckling.py - data of the F1 / F5 insets (copy of the poster script data_laminate_buckling.py; project venv).

  venv\Scripts\python.exe docs\figures\src\data_buckling.py

Rebuilds the demo design problem exactly as design.py does (IM7/8552, Nxy = 40 kN/m checked for +Nxy and -Nxy,
0.5 m x 0.5 m simply supported plate, 0.125 mm plies, design rules and Ritz terms of design.py), re-runs the search of
the design agent (design_search) to confirm the stacking sequence, and computes the first buckling mode of the
optimum and of the quasi-isotropic laminate of the same problem with buckling.RitzModel.lam(..., vectors=True)
(16 x 16 sine terms, the reported size). Writes docs/figures/src/data/laminate_buckling.json and buckling_modes.npz;
nothing else is written.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data")
PROJ = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "python")
sys.path.insert(0, PROJ)
sys.dont_write_bytecode = True

import design  # noqa: E402
from optimization import buckling  # noqa: E402
from optimization.api import design_search, quasi_isotropic  # noqa: E402
from optimization.evaluate import REPORT_TERMS, analyze_design  # noqa: E402
from optimization.rules import ANGLES, notation  # noqa: E402

TEXT = "[-45/45_2/-45/45/-45_2/45/90/0_2/90]s"
HALF_DEG = [-45, 45, 45, -45, 45, -45, -45, 45, 90, 0, 0, 90]
CODE = {0: 0, 45: 1, -45: 2, 90: 3}


def mode_of(D, loads, a, b, M):
    """Critical (smallest) lambda over the load cases and its mode shape w(x, y) on a grid."""
    best = None
    for Nx, Ny, Nxy in loads:
        rm = buckling.RitzModel(a, b, Nx, Ny, Nxy, M, M)
        lam, crit = rm.lam(buckling.d_vector(D), vectors=True)
        if best is None or lam[0] < best[0]:
            best = (float(lam[0]), crit[0], rm, (Nx, Ny, Nxy))
    lam, (bi, A), rm, lc = best
    blk = rm.blocks[bi]
    x = np.linspace(0.0, a, 121)
    y = np.linspace(0.0, b, 121)
    X, Y = np.meshgrid(x, y, indexing="xy")
    W = np.zeros_like(X)
    for amn, m, n in zip(A, blk["m"], blk["n"]):      # w = sum A_mn sin(m pi x / a) sin(n pi y / b)
        W += amn * np.sin(m * np.pi * X / a) * np.sin(n * np.pi * Y / b)
    W = W / W.flat[np.argmax(np.abs(W))]                # normalised: largest deflection = +1
    dom = int(np.argmax(np.abs(A)))
    return {"lambda": lam, "load_case": lc, "block": int(bi), "X": X, "Y": Y, "W": W,
            "dominant_mn": (int(blk["m"][dom]), int(blk["n"][dom])), "n_terms": int(len(A))}


def main():
    spec = design.DesignSpec(group="CFRP", row="IM7/8552", loads={"Nx": 0.0, "Ny": 0.0, "Nxy": 40000.0},
                             shear_both=True)
    mat = design.material_of(spec)
    p = design.problem_of(spec, mat)
    full_given = [CODE[a] for a in HALF_DEG + HALF_DEG[::-1]]
    assert notation(full_given, True) == TEXT, notation(full_given, True)

    search = design_search(p, objective="min_plies", time_limit=design.EXACT_TIME_LIMIT)
    same = search["full"] == full_given
    det = analyze_design(p, full_given)
    qi = quasi_isotropic(p, n_min=spec.n_min)
    det_qi = analyze_design(p, qi["full"])
    qi24 = [CODE[a] for a in [0, 45, -45, 90] * 3]
    qi24 = qi24 + qi24[::-1]
    det_qi24 = analyze_design(p, qi24)

    a, b = spec.a, spec.b
    M = buckling.terms_for(REPORT_TERMS, a, b)[0]
    D_opt = det["ABD"][3:, 3:]
    D_qi = det_qi["ABD"][3:, 3:]
    m_opt = mode_of(D_opt, p.load_cases(), a, b, M)
    m_qi = mode_of(D_qi, p.load_cases(), a, b, M)
    D_qi24 = det_qi24["ABD"][3:, 3:]
    m_qi24 = mode_of(D_qi24, p.load_cases(), a, b, M)

    info = {
        "problem": {"material": mat.name, "material_source": mat.source, "loads_N_per_m": p.loads,
                    "load_cases": p.load_cases(), "a_m": a, "b_m": b, "ply_thickness_m": spec.ply_thickness,
                    "safety_factor": p.safety_factor, "ritz_terms_optimisation": p.ritz_terms,
                    "ritz_terms_mode": [M, M],
                    "material_props": {k: getattr(mat, k) for k in ("E1", "E2", "G12", "nu12")}},
        "optimum": {"notation": TEXT, "angles_full_ply1_first": [float(ANGLES[c]) for c in full_given],
                    "n_plies": len(full_given), "design_search_status": search["status"],
                    "design_search_same_design": bool(same), "design_search_notation": notation(search["full"], True),
                    "margin": det["margin"], "governing": det["governing"],
                    "governing_shear_sign": det.get("governing_shear_sign"), "rf": det["rf"],
                    "lambda_16x16": det["lambda_16x16"], "lambda_8x8": det["lambda_8x8"],
                    "mode_lambda": m_opt["lambda"], "mode_load_case": m_opt["load_case"],
                    "mode_dominant_mn": m_opt["dominant_mn"], "D_Nm": D_opt.tolist()},
        "quasi_isotropic": {"notation": qi["notation"], "n_plies": qi["n"], "margin": qi["margin"],
                            "angles_full_ply1_first": [float(ANGLES[c]) for c in qi["full"]],
                            "lambda_16x16": det_qi["lambda_16x16"], "lambda_8x8": det_qi["lambda_8x8"],
                            "rf": det_qi["rf"], "governing_shear_sign": det_qi.get("governing_shear_sign"),
                            "mode_lambda": m_qi["lambda"], "mode_load_case": m_qi["load_case"],
                            "mode_dominant_mn": m_qi["dominant_mn"], "D_Nm": D_qi.tolist()},
        "quasi_isotropic_24_same_thickness": {"notation": "[0/45/-45/90]_3s", "margin": det_qi24["margin"],
                                              "lambda_16x16": det_qi24["lambda_16x16"], "rf": det_qi24["rf"],
                                              "lambda_8x8": det_qi24["lambda_8x8"],
                                              "governing_shear_sign": det_qi24.get("governing_shear_sign"),
                                              "mode_lambda": m_qi24["lambda"], "mode_load_case": m_qi24["load_case"],
                                              "mode_dominant_mn": m_qi24["dominant_mn"], "D_Nm": D_qi24.tolist()},
    }
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "laminate_buckling.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, indent=1, default=float)
    np.savez_compressed(os.path.join(OUT, "buckling_modes.npz"), X=m_opt["X"], Y=m_opt["Y"], W_opt=m_opt["W"],
                        W_qi=m_qi["W"], W_qi24=m_qi24["W"])
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk not in ("D_Nm", "angles_full_ply1_first")}
                      for k, v in info.items()}, indent=1, default=float))


if __name__ == "__main__":
    main()
