# Design benchmark - backend hf - 2026-12-09 14:04

LLM: Hugging Face (openai/gpt-oss-120b). Requests: 1 (1 to design, 0 to refuse).

| measure | result |
|---|---|
| classified as design (design requests) | 1/1 |
| specification read correctly | 1/1 |
| agent result = direct optimize(...) call | 1/1 |
| MATLAB re-check passed | 1/1 |
| refused as they should be | 0/0 |
| fully correct | 1/1 |
| explanation: LLM / after one retry / pre-built | 1 / 0 / 0 |

| id | outcome | design | plies | margin | status | MATLAB | direct call | time (s) | note |
|---|---|---|---|---|---|---|---|---|---|
| DS20 | designed | [90/-45/45/0]s | 8 | 1.76 | optimal | True | True | 10.2 |  |
