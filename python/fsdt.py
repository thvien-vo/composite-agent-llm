# Adapted from the CS-DSG3 code by Dr. Nguyễn Sỹ Ngọc (HCMUT, VNU-HCM), used with permission.
"""
fsdt.py - laminated plate under transverse pressure, first-order shear deformation theory (FSDT).

  laminate()   A, B, D (project CLT code, optimization/clt.py) and the transverse shear stiffness As (k = 5/6)
  fem()        CS-DSG3 finite elements, MATLAB matlab/fsdt/csdsg3_laminate_plate.m (adapted from the CS-DSG3 shell code
               of "Project A", see matlab/fsdt/README.md); stresses recovered here from the smoothed strains
  navier()     closed-form Navier solution of FSDT, simply supported (SS-1), cross-ply laminates (written separately
               from the FEM, used to check it)
  clt_plate()  classical plate theory (no transverse shear) Navier solution, symmetric cross-ply: thin-plate limit
  analyze()    FEM + the check that applies (Navier for cross-ply laminates, else a second, finer mesh)

Conventions: plate [0, a] x [0, b], mid-plane z = 0, ply 1 at the bottom (z = -h/2), as clt_engine.m; u(z) = u0 +
z phi_x; gamma_xz = w,x + phi_x; the pressure q acts along +z (w > 0). SS-1 edges: x = 0, a: v = w = phi_y = 0;
y = 0, b: u = w = phi_x = 0. Transverse shear stresses from the constitutive law (constant in each ply, FSDT).
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence

import numpy as np

from optimization.clt import abd_matrices, q_matrix, qbar, strain_to_material, z_coordinates

FSDT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "matlab", "fsdt")
K_SHEAR = 5.0 / 6.0


@dataclass
class Ply:
    E1: float
    E2: float
    G12: float
    nu12: float
    G13: float
    G23: float


@dataclass
class Laminate:
    angles: np.ndarray            # deg, ply 1 = bottom
    thicknesses: np.ndarray       # m
    ply: Ply
    A: np.ndarray = field(init=False)
    B: np.ndarray = field(init=False)
    D: np.ndarray = field(init=False)
    As: np.ndarray = field(init=False)   # 2 x 2, rows/columns (xz, yz), k = 5/6 included
    z: np.ndarray = field(init=False)
    h: float = field(init=False)
    k_shear: float = K_SHEAR

    def __post_init__(self):
        self.angles = np.asarray(self.angles, dtype=float)
        self.thicknesses = np.broadcast_to(np.asarray(self.thicknesses, dtype=float), self.angles.shape).copy()
        p = self.ply
        self.Q = q_matrix(p.E1, p.E2, p.G12, p.nu12)
        self.A, self.B, self.D = abd_matrices(self.angles, self.thicknesses, self.Q)
        self.z = z_coordinates(self.thicknesses)
        self.h = float(self.thicknesses.sum())
        self.Qs = np.array([shear_qbar(p, th) for th in self.angles])          # (n, 2, 2) (xz, yz)
        self.As = self.k_shear * (self.Qs * self.thicknesses[:, None, None]).sum(axis=0)

    @property
    def cross_ply(self) -> bool:
        return bool(np.all(np.isin(np.mod(self.angles, 180.0), (0.0, 90.0))))

    @property
    def symmetric(self) -> bool:
        return bool(np.allclose(self.angles, self.angles[::-1]) and np.allclose(self.thicknesses,
                                                                                 self.thicknesses[::-1]))


def shear_qbar(p: Ply, theta_deg: float) -> np.ndarray:
    """Transverse shear stiffness of a ply in laminate axes, rows/columns (xz, yz): Q55 = G13, Q44 = G23."""
    c, s = np.cos(np.radians(theta_deg)), np.sin(np.radians(theta_deg))
    q55 = p.G13 * c * c + p.G23 * s * s
    q44 = p.G13 * s * s + p.G23 * c * c
    q45 = (p.G13 - p.G23) * c * s
    return np.array([[q55, q45], [q45, q44]])


def laminate(angles: Sequence[float], thicknesses, ply: Ply) -> Laminate:
    return Laminate(np.asarray(angles, dtype=float), thicknesses, ply)


# ------------------------------------------------------------------------------------------------ Navier (FSDT)
def _modes(load: str, terms: int):
    """(m, n, load coefficient) arrays: sine load one term; uniform load 16 / (pi^2 m n), m, n odd <= terms."""
    if load == "sine":
        return np.array([1.0]), np.array([1.0]), np.array([1.0])
    if load != "uniform":
        raise ValueError(f"load must be 'uniform' or 'sine', not {load!r}")
    m, n = np.meshgrid(np.arange(1, terms + 1, 2, dtype=float), np.arange(1, terms + 1, 2, dtype=float), indexing="ij")
    m, n = m.ravel(), n.ravel()
    return m, n, 16.0 / (np.pi ** 2 * m * n)


def navier(lam: Laminate, a: float, b: float, q0: float, load: str = "sine", terms: int = 199,
           shear: bool = True) -> Dict:
    """Amplitudes of the Navier solution (cross-ply, SS-1) and a function giving u, v, w, strains at (x, y).
    Uniform load: double series over odd m, n <= terms. shear=False: transverse shear made rigid (As x 1e9)."""
    if not lam.cross_ply:
        raise ValueError("the Navier solution needs a cross-ply laminate (0 and 90 degree plies only)")
    A, B, D = lam.A, lam.B, lam.D
    As = lam.As * (1e9 if not shear else 1.0)
    A55, A44 = As[0, 0], As[1, 1]
    m, n, coef = _modes(load, terms)
    al, be = m * np.pi / a, n * np.pi / b
    s = np.zeros((len(m), 5, 5))
    s[:, 0, 0] = A[0, 0] * al ** 2 + A[2, 2] * be ** 2
    s[:, 0, 1] = (A[0, 1] + A[2, 2]) * al * be
    s[:, 0, 3] = B[0, 0] * al ** 2 + B[2, 2] * be ** 2
    s[:, 0, 4] = (B[0, 1] + B[2, 2]) * al * be
    s[:, 1, 1] = A[2, 2] * al ** 2 + A[1, 1] * be ** 2
    s[:, 1, 3] = s[:, 0, 4]
    s[:, 1, 4] = B[2, 2] * al ** 2 + B[1, 1] * be ** 2
    s[:, 2, 2] = A55 * al ** 2 + A44 * be ** 2
    s[:, 2, 3] = A55 * al
    s[:, 2, 4] = A44 * be
    s[:, 3, 3] = D[0, 0] * al ** 2 + D[2, 2] * be ** 2 + A55
    s[:, 3, 4] = (D[0, 1] + D[2, 2]) * al * be
    s[:, 4, 4] = D[2, 2] * al ** 2 + D[1, 1] * be ** 2 + A44
    s = s + np.triu(s, 1).transpose(0, 2, 1)
    rhs = np.zeros((len(m), 5, 1))
    rhs[:, 2, 0] = coef * q0
    U, V, W, X, Y = np.linalg.solve(s, rhs)[:, :, 0].T

    def fields(x, y):
        """u0, v0, w, phi_x, phi_y, eps0 (3), kappa (3), gamma (2) at the point (x, y)."""
        sx, cx, sy, cy = np.sin(al * x), np.cos(al * x), np.sin(be * y), np.cos(be * y)
        ss, cs, sc, cc = sx * sy, cx * sy, sx * cy, cx * cy
        return {"u": U @ cs, "v": V @ sc, "w": W @ ss, "phi_x": X @ cs, "phi_y": Y @ sc,
                "eps0": np.array([-(al * U) @ ss, -(be * V) @ ss, (be * U + al * V) @ cc]),
                "kappa": np.array([-(al * X) @ ss, -(be * Y) @ ss, (be * X + al * Y) @ cc]),
                "gamma": np.array([(al * W + X) @ cs, (be * W + Y) @ sc])}

    return {"fields": fields, "w_center": fields(a / 2, b / 2)["w"], "terms": len(m)}


def clt_plate(lam: Laminate, a: float, b: float, q0: float, load: str = "sine", terms: int = 199) -> Dict:
    """Classical plate theory, symmetric cross-ply (B = 0, D16 = D26 = 0), simply supported: w at the centre, with
    the project D matrix (optimization/clt.py)."""
    if not (lam.cross_ply and lam.symmetric):
        raise ValueError("the classical closed form here needs a symmetric cross-ply laminate")
    D = lam.D
    m, n, coef = _modes(load, terms)
    den = np.pi ** 4 * (D[0, 0] * (m / a) ** 4 + 2 * (D[0, 1] + 2 * D[2, 2]) * (m / a) ** 2 * (n / b) ** 2
                        + D[1, 1] * (n / b) ** 4)
    return {"w_center": float(np.sum(coef * q0 / den * np.sin(m * np.pi / 2) * np.sin(n * np.pi / 2)))}


# ------------------------------------------------------------------------------------------------ stresses
def ply_stresses(lam: Laminate, eps0, kappa, gamma) -> List[Dict]:
    """Stresses (Pa) at the bottom and top of every ply: laminate axes (sx, sy, txy, txz, tyz) and ply axes
    (s1, s2, t12). Transverse shear from the constitutive law (FSDT: constant in a ply)."""
    out = []
    for k, th in enumerate(lam.angles):
        Qb = qbar(lam.Q, th)
        tau = lam.Qs[k] @ np.asarray(gamma, dtype=float)
        for where, z in (("bottom", lam.z[k]), ("top", lam.z[k + 1])):
            e = np.asarray(eps0, dtype=float) + z * np.asarray(kappa, dtype=float)
            s = Qb @ e
            e12 = strain_to_material(e, th)
            s12 = lam.Q @ e12
            out.append({"ply": k + 1, "angle": float(th), "where": where, "z": float(z), "sx": float(s[0]),
                        "sy": float(s[1]), "txy": float(s[2]), "txz": float(tau[0]), "tyz": float(tau[1]),
                        "s1": float(s12[0]), "s2": float(s12[1]), "t12": float(s12[2])})
    return out


# ------------------------------------------------------------------------------------------------ FEM (MATLAB)
_ENG = None


def _engine():
    global _ENG
    if _ENG is None:
        from matlab_clt import _get_engine
        _ENG = _get_engine()
        _ENG.addpath(FSDT_DIR, os.path.join(FSDT_DIR, "csdsg3_source"), nargout=0)
    return _ENG


def fem(lam: Laminate, a: float, b: float, q0: float, load: str = "uniform", nx: int = 16, ny: Optional[int] = None,
        bc: str = "SS1", alstab: float = 0.1, recovery: str = "spr", shear_scale: float = 1.0) -> Dict:
    """CS-DSG3 solution. The smoothed strains are constant in each element; nodal values for the stresses come from
    recover() (recovery="spr", default) or from the area-weighted average of the elements around the node
    ("average", first-order accurate at the plate edges). The transverse shear strains are multiplied by the element
    stabilisation factor h^2 / (h^2 + alpha he^2), so that As * gamma is the shear force of the stabilised stiffness.
    shear_scale = s > 1: the plate without transverse shear deformation (classical plate theory) is approached as a
    very thin plate: As x s and h / sqrt(s) in the stabilisation (As x s alone would leave the element almost
    unstabilised, and it locks)."""
    import matlab
    ny = nx if ny is None else ny
    if nx % 2 or ny % 2:
        raise ValueError("use an even number of cells so that a node lies at the plate centre")
    eng = _engine()
    M = lambda x: matlab.double(np.asarray(x, dtype=float).tolist())   # noqa: E731
    t0 = time.perf_counter()
    r = eng.csdsg3_laminate_plate(float(a), float(b), float(nx), float(ny), M(lam.A), M(lam.B), M(lam.D),
                                  M(lam.As * shear_scale), float(lam.h / np.sqrt(shear_scale)), load, float(q0), bc,
                                  float(alstab), nargout=1)
    arr = {k: np.asarray(v, dtype=float) for k, v in r.items() if not isinstance(v, (str, float, int))}
    x, y = arr["x"].ravel(), arr["y"].ravel()
    U = arr["U"]
    el = arr["elements"].astype(int) - 1
    ar = arr["areas"].ravel()
    # shear strains times the DSG3 stabilisation factor: the shear forces As * gamma_eff are those of the stiffness
    gamma_eff = arr["gamma"] * arr["shear_factor"].reshape(-1, 1)
    vals = np.hstack([arr["eps0"], arr["kappa"], gamma_eff])
    nodal = recover(x, y, el, ar, vals, a, b) if recovery == "spr" else average(el, ar, vals, len(x))
    eps0, kappa, gamma = nodal[:, 0:3], nodal[:, 3:6], nodal[:, 6:8]
    ic = int(np.argmin((x - a / 2) ** 2 + (y - b / 2) ** 2))
    return {"x": x, "y": y, "U": U, "w_center": float(U[ic, 2]), "center": ic, "eps0": eps0, "kappa": kappa,
            "gamma": gamma, "n_dof": int(r["ndof"]), "n_elements": int(r["n_elements"]), "mesh": (nx, ny),
            "time_s": time.perf_counter() - t0, "matlab_time_s": float(r["time_s"])}


def average(el: np.ndarray, ar: np.ndarray, vals: np.ndarray, nn: int) -> np.ndarray:
    """Area-weighted average of the element values around each node."""
    wsum = np.bincount(el.ravel(), weights=np.repeat(ar, 3), minlength=nn)
    return np.stack([np.bincount(el.ravel(), weights=np.repeat(vals[:, c] * ar, 3), minlength=nn) / wsum
                     for c in range(vals.shape[1])], axis=1)


def recover(x, y, el, ar, vals, a, b) -> np.ndarray:
    """Nodal values by a least-squares linear fit through the element centroids of a patch (the idea of the
    superconvergent patch recovery of Zienkiewicz and Zhu): the elements around an interior node; for a node on an
    edge, the elements around it and around its neighbours (the fit then extrapolates to the edge). Falls back to the
    average when the patch does not span a plane."""
    nn = len(x)
    cx, cy = x[el].mean(axis=1), y[el].mean(axis=1)
    node_els = [[] for _ in range(nn)]
    for e, tri in enumerate(el):
        for v in tri:
            node_els[v].append(e)
    tol = 1e-9 * max(a, b)
    edge = (np.abs(x) < tol) | (np.abs(x - a) < tol) | (np.abs(y) < tol) | (np.abs(y - b) < tol)
    avg = average(el, ar, vals, nn)
    out = avg.copy()
    for i in range(nn):
        patch = set(node_els[i])
        if edge[i]:
            for e in list(patch):
                for v in el[e]:
                    patch.update(node_els[v])
        p = np.fromiter(patch, dtype=int)
        P = np.column_stack([np.ones(len(p)), cx[p] - x[i], cy[p] - y[i]])
        if len(p) < 3 or np.linalg.matrix_rank(P) < 3:
            continue
        coef = np.linalg.lstsq(P, vals[p], rcond=None)[0]
        out[i] = coef[0]
    return out


def nearest(res: Dict, x0: float, y0: float) -> int:
    return int(np.argmin((res["x"] - x0) ** 2 + (res["y"] - y0) ** 2))
