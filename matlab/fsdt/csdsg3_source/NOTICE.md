# NOTICE: CS-DSG3 element code

**Author:** Dr. Nguyễn Sỹ Ngọc (TS. Nguyễn Sỹ Ngọc), Ho Chi Minh City University of Technology (HCMUT), VNU-HCM.

The CS-DSG3 (cell-based smoothed discrete shear gap triangle) element code in this folder is the work of
Dr. Nguyễn Sỹ Ngọc. It is used in CompositeAgent with the author's permission.

## Terms

- This code is **not** covered by the licences of the CompositeAgent repository (`LICENSE`: MIT, `LICENSE-data`:
  CC BY 4.0). It remains the work of its author.
- To reuse, copy, modify or redistribute this code outside CompositeAgent, ask the author for permission first.

## Files copied from the original code

| file | state in this folder |
|---|---|
| `run_pinched_cylinder.m` | a refactoring of the original main file `main_Pinched_cylinder_CSDSG3.m` into a function |
| `cal_area.m` | copied unchanged |
| `cal_side.m` | copied unchanged |
| `feeldof.m` | copied unchanged |
| `fematiso.m` | copied unchanged |
| `fetransh_3node.m` | copied unchanged |

Only a one-line credit comment was added at the top of each file. The SHA-256 of each file without that line is
listed in `../README.md`. The original main file itself is not copied here.

## Files of CompositeAgent based on this code

| file | relation |
|---|---|
| `matlab/fsdt/csdsg3_laminate_plate.m` | laminated FSDT plate solver adapted from `run_pinched_cylinder.m` |
| `python/fsdt.py` | Python side of the FSDT plate mode: calls `csdsg3_laminate_plate.m` and recovers the stresses from its smoothed strains |

Both files carry the comment "Adapted from the CS-DSG3 code by Dr. Nguyễn Sỹ Ngọc (HCMUT, VNU-HCM), used with
permission." at the top. See `../README.md` for what was changed in the adaptation.
