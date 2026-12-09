# Design benchmark - backend ollama - 2026-12-09 17:30

LLM: Ollama (gemma3:4b). Requests: 22 (16 to design, 6 to refuse).

| measure | result |
|---|---|
| classified as design (design requests) | 16/16 |
| specification read correctly | 16/16 |
| agent result = direct optimize(...) call | 16/16 |
| MATLAB re-check passed | 16/16 |
| refused as they should be | 6/6 |
| fully correct | 22/22 |
| explanation: LLM / after one retry / pre-built | 15 / 0 / 1 |

| id | outcome | design | plies | margin | status | MATLAB | direct call | time (s) | note |
|---|---|---|---|---|---|---|---|---|---|
| DS1 | designed | [90/-45/0/45/0_2]s | 12 | 1.644 | optimal | True | True | 17.4 |  |
| DS2 | designed | [90/45/90_2/-45/90/-45/45/-45_2/45/90/45_2/-45/90/0_2]s | 36 | 1.668 | best found | True | True | 50.8 |  |
| DS3 | designed | [45/-45_3/45_3/-45/45/-45/90/45_2/-45_2/0_2/90]s | 36 | 2.369 | best found | True | True | 23.3 |  |
| DS4 | designed | [-45_4/90/0_2/45_2/90/45_2]s | 24 | 1.518 | optimal | True | True | 8.4 |  |
| DS5 | designed | [90/0/-45/0/45/0_2]s | 14 | 1.702 | optimal | True | True | 7.5 |  |
| DS6 | designed | [-45/45_2/-45/45/-45_2/45/0_2/90_2]s | 24 | 0.2959 | infeasible | True | True | 8.1 |  |
| DS7 | designed | [-45/45_2/-45/45/-45/0/90]s | 16 | 0.2622 | infeasible | True | True | 10.1 |  |
| DS8 | designed | [-45/45_2/-45/45/-45_2/45/0_3/90_2]s | 26 | 1.64 | optimal | True | True | 15.5 |  |
| DS9 | designed | [90/-45/0/45/0/90/0_2]s | 16 | 4.771 | optimal | True | True | 6.7 |  |
| DS10 | designed | [-45/45_2/-45/45/-45/90/0]s | 16 | 1.618 | optimal | True | True | 7.6 |  |
| DS11 | designed | [90/-45/0/45/0/90/0_3/90/0_2]s | 24 | 0.9471 | infeasible | True | True | 7.4 | expected infeasible -> feasible = False |
| DS12 | designed | [-45/45/-45_2/45/-45_2/45_3/0_2/90_2]s | 28 | 2.501 | optimal | True | True | 18.4 |  |
| DS13 | designed | [90/-45/45/0]s | 8 | 1.887 | optimal | True | True | 6.7 |  |
| DS20 | designed | [90/-45/45/0]s | 8 | 1.76 | optimal | True | True | 7.0 |  |
| DS21 | designed | [90/-45/45/0_2]s | 10 | 2.08 | optimal | True | True | 8.1 |  |
| DS15 | designed | [0/45/-45/90]s | 8 | 4.23 | optimal | True | True | 6.5 |  |
| DS14 | refused |  |  |  |  |  |  | 3.6 | the request has moment(s) Mx; the optimisation handles in-plane loads Nx, Ny, Nxy only (supported: in-plane loads Nx, Ny |
| DS22 | refused |  |  |  |  |  |  | 3.8 | objective 'highest natural frequency' is not supported; supported: in-plane loads Nx, Ny, Nxy; objective 'lightest' (few |
| DS16 | refused |  |  |  |  |  |  | 4.1 | the text names no material or fibre type (e.g. 'IM7/8552', 'carbon/epoxy', 'glass/epoxy', 'Kevlar/epoxy'); the program d |
| DS17 | refused |  |  |  |  |  |  | 3.6 | the request is ambiguous: the text gives the load '100 kN/m' (in 'Design a carbon/epoxy laminate for a load of 100 kN/m' |
| DS18 | refused |  |  |  |  |  |  | 3.8 | ply angle(s) [30.0] deg: only 0, +45, -45 and 90 degree plies are supported |
| DS19 | refused |  |  |  |  |  |  | 0.0 | the text gives a stacking sequence ([0/90]2s) AND asks for a design ('optimis'): to check that laminate, remove the desi |
