# Design benchmark - backend ollama - 2026-12-12 11:51

LLM: Ollama (gemma3:4b). Requests: 3 (3 to design, 0 to refuse).

| measure | result |
|---|---|
| classified as design (design requests) | 3/3 |
| specification read correctly | 3/3 |
| agent result = direct optimize(...) call | 3/3 |
| MATLAB re-check passed | 3/3 |
| refused as they should be | 0/0 |
| fully correct | 3/3 |
| explanation: LLM / after one retry / pre-built | 3 / 0 / 0 |

| id | outcome | design | plies | margin | status | MATLAB | direct call | time (s) | note |
|---|---|---|---|---|---|---|---|---|---|
| DS4 | designed | [-45_4/90/0_2/45_2/90/45_2]s | 24 | 1.518 | optimal | True | True | 22.8 |  |
| DS5 | designed | [90/0/-45/0/45/0_2]s | 14 | 1.702 | optimal | True | True | 10.2 |  |
| DS6 | designed | [-45/45_2/-45/45/-45_2/45/0_2/90_2]s | 24 | 0.2959 | infeasible | True | True | 9.8 |  |
