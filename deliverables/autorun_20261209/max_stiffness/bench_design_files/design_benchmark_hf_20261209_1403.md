# Design benchmark - backend hf - 2026-12-09 14:03

LLM: Hugging Face (openai/gpt-oss-120b). Requests: 22 (16 to design, 6 to refuse).

| measure | result |
|---|---|
| classified as design (design requests) | 15/16 |
| specification read correctly | 15/16 |
| agent result = direct optimize(...) call | 15/16 |
| MATLAB re-check passed | 15/16 |
| refused as they should be | 6/6 |
| fully correct | 21/22 |
| explanation: LLM / after one retry / pre-built | 15 / 0 / 0 |

| id | outcome | design | plies | margin | status | MATLAB | direct call | time (s) | note |
|---|---|---|---|---|---|---|---|---|---|
| DS1 | designed | [90/-45/0/45/0_2]s | 12 | 1.644 | optimal | True | True | 9.1 |  |
| DS2 | designed | [90/45/90_2/-45/90/-45/45/-45_2/45/90/45_2/-45/90/0_2]s | 36 | 1.668 | best found | True | True | 45.2 |  |
| DS3 | designed | [45/-45_3/45_3/-45/45/-45/90/45_2/-45_2/0_2/90]s | 36 | 2.369 | best found | True | True | 18.3 |  |
| DS4 | designed | [-45_4/90/0_2/45_2/90/45_2]s | 24 | 1.518 | optimal | True | True | 3.5 |  |
| DS5 | designed | [90/0/-45/0/45/0_2]s | 14 | 1.702 | optimal | True | True | 2.7 |  |
| DS6 | designed | [-45/45_2/-45/45/-45_2/45/0_2/90_2]s | 24 | 0.2959 | infeasible | True | True | 3.0 |  |
| DS7 | designed | [-45/45_2/-45/45/-45/0/90]s | 16 | 0.2622 | infeasible | True | True | 2.3 |  |
| DS8 | designed | [-45/45_2/-45/45/-45_2/45/0_3/90_2]s | 26 | 1.64 | optimal | True | True | 9.8 |  |
| DS9 | designed | [90/-45/0/45/0/90/0_2]s | 16 | 4.771 | optimal | True | True | 1.5 |  |
| DS10 | designed | [-45/45_2/-45/45/-45/90/0]s | 16 | 1.618 | optimal | True | True | 2.9 |  |
| DS11 | designed | [90/-45/0/45/0/90/0_3/90/0_2]s | 24 | 0.9471 | infeasible | True | True | 1.7 | expected infeasible -> feasible = False |
| DS12 | designed | [-45/45/-45_2/45/-45_2/45_3/0_2/90_2]s | 28 | 2.501 | optimal | True | True | 13.0 |  |
| DS13 | designed | [90/-45/45/0]s | 8 | 1.887 | optimal | True | True | 2.2 |  |
| DS20 | refused |  |  |  |  |  |  | 0.6 | 'i need' could mean a design request, but the LLM read it as 'None'. Write it as one of: (1) an ANALYSIS of a given lami |
| DS21 | designed | [90/-45/45/0_2]s | 10 | 2.08 | optimal | True | True | 2.7 |  |
| DS15 | designed | [0/45/-45/90]s | 8 | 4.23 | optimal | True | True | 4.7 |  |
| DS14 | refused |  |  |  |  |  |  | 0.9 | the request has moment(s) Mx; the optimisation handles in-plane loads Nx, Ny, Nxy only (supported: in-plane loads Nx, Ny |
| DS22 | refused |  |  |  |  |  |  | 0.8 | objective 'highest natural frequency' is not supported; supported: in-plane loads Nx, Ny, Nxy; objective 'lightest' (few |
| DS16 | refused |  |  |  |  |  |  | 0.7 | the text names no material or fibre type (e.g. 'IM7/8552', 'carbon/epoxy', 'glass/epoxy', 'Kevlar/epoxy'); the program d |
| DS17 | refused |  |  |  |  |  |  | 0.8 | the request is ambiguous: the text gives the load '100 kN/m' (in 'Design a carbon/epoxy laminate for a load of 100 kN/m' |
| DS18 | refused |  |  |  |  |  |  | 0.8 | ply angle(s) [30.0] deg: only 0, +45, -45 and 90 degree plies are supported |
| DS19 | refused |  |  |  |  |  |  | 0.0 | the text gives a stacking sequence ([0/90]2s) AND asks for a design ('optimis'): to check that laminate, remove the desi |
