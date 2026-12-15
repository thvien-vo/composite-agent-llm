# Design benchmark - backend ollama - 2026-12-15 22:40

LLM: Ollama (gemma3:4b). Requests: 4 (4 to design, 0 to refuse).

| measure | result |
|---|---|
| classified as design (design requests) | 4/4 |
| specification read correctly | 4/4 |
| agent result = direct optimize(...) call | 4/4 |
| MATLAB re-check passed | 4/4 |
| refused as they should be | 0/0 |
| fully correct | 4/4 |
| explanation: LLM / after one retry / pre-built | 3 / 1 / 0 |

| id | outcome | design | plies | margin | status | MATLAB | direct call | time (s) | note |
|---|---|---|---|---|---|---|---|---|---|
| DS3 | designed | [45/-45_3/45_3/-45/45/-45/90/45_2/-45_2/0_2/90]s | 36 | 2.369 | best found | True | True | 35.8 |  |
| DS5 | designed | [90/0/-45/0/45/0_2]s | 14 | 1.702 | optimal | True | True | 7.6 |  |
| DS10 | designed | [-45/45_2/-45/45/-45/90/0]s | 16 | 1.618 | optimal | True | True | 8.8 |  |
| DS21 | designed | [90/-45/45/0_2]s | 10 | 2.08 | optimal | True | True | 7.1 |  |
