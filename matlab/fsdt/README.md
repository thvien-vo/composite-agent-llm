# FSDT plate finite elements (CS-DSG3) for laminated plates

`csdsg3_laminate_plate.m` solves a flat, rectangular, laminated plate (first-order shear deformation theory,
5 unknowns per node: u, v, w, phi_x, phi_y) with the cell-based smoothed discrete shear gap triangle **CS-DSG3**.

## Origin of the element code

The CS-DSG3 element code is by **Dr. Nguyễn Sỹ Ngọc** (Ho Chi Minh City University of Technology (HCMUT),
VNU-HCM) and is used in this project with the author's permission; see [`csdsg3_source/NOTICE.md`](csdsg3_source/NOTICE.md).

The element routine is adapted from this CS-DSG3 shell code, copied into `csdsg3_source/` (a one-line credit
comment added at the top of each file, nothing else changed):

| file | origin |
|---|---|
| `csdsg3_source/run_pinched_cylinder.m` | "Project A" of the project owner (`PinchedCylinderAgent/matlab/`), a refactoring of `main_Pinched_cylinder_CSDSG3.m` |
| `csdsg3_source/cal_area.m`, `cal_side.m`, `feeldof.m`, `fematiso.m`, `fetransh_3node.m` | same as the original package "Pinched cylinder CSDSG3" (byte-identical) |

- The original package says it was coded by Phung Van Phuc, FOSAT Group, HCMC, Vietnam (August 2011).
- Its main file `main_Pinched_cylinder_CSDSG3.m` (SHA-256
  `e1cf21cc418c9feea402d0f4a34fa0e658893602f2aad04bf8bfe4ed357b5e2a`) is not copied here, because its header
  contains a personal e-mail address.
- The package has no licence statement. The author has given permission to use the code in this project, and it is
  credited in `csdsg3_source/NOTICE.md` and at the top of each file. The code is not covered by the licences of this
  repository (`LICENSE`, `LICENSE-data`); reusing it elsewhere needs the author's permission.

SHA-256 of the copies without the credit line added at the top (identical to the files they were copied from on
09/12/2026):

```
b79dd279c7a69b8fe23d3f7c9c671510b8c3216633718232ad8163e1781bba04  run_pinched_cylinder.m
211c7600f9736dc25ea0962588477b1ebbb8c75a5150d9a5dd0e9dcd3e79e239  cal_area.m
ffd704d1eeb609a7d4b957b1f3b8399cc72bf218780539742352c5140b2ab70d  cal_side.m
0b2cd3231f0098e4459f52d4364f46ccf2207f73f761365dc7ab5f8290cb345d  feeldof.m
df020f37630f707efd6085a0abcee11614d83326eb5f2447c0bedb8213f1ac4d  fematiso.m
a921ac5f65100510d52a8918206eb809254ddb9505935af25efce709db730d07  fetransh_3node.m
```

## What was changed in the adaptation (`csdsg3_laminate_plate.m`)

- **Flat plate in the x-y plane.** No shell transformation (`fetransh_3node`), no drilling rotation. The element
  dofs are those the original code uses internally, after its re-ordering matrix `Tn`: u, v, w, beta_x, beta_y,
  with u(z) = u0 + z beta_x, gamma_xz = w,x + beta_x. They are named phi_x, phi_y here, as in FSDT texts.
- **Laminate stiffness.** The isotropic `Dm = E t / (1 - nu^2) ...`, `Db`, `Ds` are replaced by the laminate
  matrices A, B, D and As (transverse shear, shear correction factor included). The membrane-bending coupling B
  is added (`Bm' B Bb + Bb' B Bm`). The DSG3 stabilisation of the original, `ds = G k t^3 / (t^2 + alpha h_e^2)`,
  becomes `As t^2 / (t^2 + alpha h_e^2)` with the same alpha = 0.1.
- **Unchanged.** The cell-based smoothing over the three sub-triangles, and the smoothed membrane, bending and DSG3
  shear strain-displacement matrices (lines 64-103 of `run_pinched_cylinder.m`), are taken unchanged.
- **Sparse assembly**, structured mesh of a rectangle, simply supported edges (SS-1 of the Navier solution for
  cross-ply laminates, or all-rotation-free "hard" variants), uniform or sinusoidal pressure, consistent nodal
  loads.
- **Output.** Smoothed (constant per element) membrane strains, curvatures and transverse shear strains are
  returned for stress recovery in Python (`python/fsdt.py`).
