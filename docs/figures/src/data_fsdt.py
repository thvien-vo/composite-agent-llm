"""
data_fsdt.py - data of the F7 inset (thick plate, FSDT, CS-DSG3 finite elements in MATLAB).
Example = router.GUIDE example (4): CFRP [0/90]s, 2 mm plies, 200 mm x 200 mm, simply supported, uniform pressure
0.5 MPa. The specification is built by hand as tests/agent_eval/make_expected.py (plate_case) does: ply properties
of materials.ply_properties (CFRP -> random forest), G13 = G12 and G23 = E2 / (2 (1 + 0.45)) assumed (plate.py).
plate.solve gives the checked numbers (64-cell mesh, Navier check, plate without transverse shear); a separate
8 x 8 run of the same MATLAB function gives the triangles drawn in the inset.
Run with the PROJECT venv (MATLAB engine); MATLAB is closed at the end. Writes docs/figures/src/data/fsdt_plate.npz
and fsdt_plate.json.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "python"))
sys.dont_write_bytecode = True

import fsdt  # noqa: E402
import plate  # noqa: E402
from materials import ply_properties  # noqa: E402
from schemas import CLTInput  # noqa: E402


def main():
    angles, t = [0.0, 90.0, 90.0, 0.0], [0.002] * 4
    problem = CLTInput(material="CFRP", material_name="", plies=[{"angle": a, "thickness": x} for a, x in zip(angles, t)],
                       loads={"Nx": 0, "Ny": 0, "Nxy": 0})
    material, source, _ = ply_properties(problem)
    spec = {"problem": problem, "angles": angles, "thicknesses": t, "a": 0.2, "b": 0.2, "q0": 0.5e6,
            "load": "uniform", "edges": "simply supported", "material": material, "material_source": source,
            "material_name": "CFRP", "G13": material["G12"], "G23": material["E2"] / (2 * (1 + plate.NU23_ASSUMED)),
            "G_source": {"G13": "assumed", "G23": "assumed"}, "notes": [], "defaults": [], "unused_numbers": []}
    try:
        r = plate.solve(spec)
        lam = r["laminate"]
        nx, ny = r["mesh"]
        fine = fsdt.fem(lam, 0.2, 0.2, 0.5e6, "uniform", nx=nx, ny=ny, alstab=plate.ALPHA_STAB)
        import matlab
        eng = fsdt._engine()
        M = lambda x: matlab.double(np.asarray(x, dtype=float).tolist())   # noqa: E731
        c = eng.csdsg3_laminate_plate(0.2, 0.2, 8.0, 8.0, M(lam.A), M(lam.B), M(lam.D), M(lam.As), float(lam.h),
                                      "uniform", 0.5e6, "SS1", float(plate.ALPHA_STAB), nargout=1)
        cx, cy = np.asarray(c["x"], float).ravel(), np.asarray(c["y"], float).ravel()
        cel = np.asarray(c["elements"], float).astype(int) - 1
    finally:
        from matlab_clt import close_engine
        close_engine()
    np.savez_compressed(os.path.join(HERE, "data", "fsdt_plate.npz"), x=fine["x"], y=fine["y"], w=fine["U"][:, 2],
                        cx=cx, cy=cy, cel=cel)
    info = {"example": "CFRP [0/90]s, 2 mm plies, 200 mm x 200 mm, simply supported, uniform 0.5 MPa",
            "material_source": source, "G13_Pa": spec["G13"], "G23_Pa": spec["G23"], "a_h": r["a_h"],
            "mesh": list(r["mesh"]), "n_dof": r["n_dof"], "w_center_mm": r["w_center"] * 1e3,
            "w_max_mm": r["w_max"] * 1e3, "check": r["check"], "w_clt_mm": r["w_clt"] * 1e3,
            "shear_pct": r["shear_pct"], "shear_share_pct": r["shear_share_pct"],
            "g_sensitivity_pct": r["g_sensitivity_pct"], "mesh_change_pct": r["mesh_change_pct"],
            "fi": r["failure"]["fi"], "safe": r["safe"], "coarse_mesh_for_drawing": [8, 8],
            "n_triangles_drawn": int(len(cel))}
    with open(os.path.join(HERE, "data", "fsdt_plate.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(info, f, indent=1, default=float)
    print(json.dumps(info, indent=1, default=float))


if __name__ == "__main__":
    main()
