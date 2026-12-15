# Design benchmark - backend hf - 2026-12-15 22:45

LLM: Hugging Face (openai/gpt-oss-120b). Requests: 22 (16 to design, 6 to refuse).

| measure | result |
|---|---|
| classified as design (design requests) | 15/16 |
| specification read correctly | 15/16 |
| agent result = direct optimize(...) call | 15/16 |
| MATLAB re-check passed | 15/16 |
| refused as they should be | 6/6 |
| fully correct | 21/22 |

| id | outcome | design | plies | margin | status | MATLAB | direct call | time (s) | note |
|---|---|---|---|---|---|---|---|---|---|
| DS1 | designed | [90/-45/0/45/0_2]s | 12 | 1.644 | optimal | True | True | 10.9 |  |
| DS2 | designed | [90/45/90_2/-45/90/-45/45/-45_2/45/90/45_2/-45/90/0_2]s | 36 | 1.668 | best found | True | True | 49.2 |  |
| DS3 | designed | [45/-45_3/45_3/-45/45/-45/90/45_2/-45_2/0_2/90]s | 36 | 2.369 | best found | True | True | 56.9 |  |
| DS4 | designed | [-45_4/90/0_2/45_2/90/45_2]s | 24 | 1.518 | optimal | True | True | 7.2 |  |
| DS5 | designed | [90/0/-45/0/45/0_2]s | 14 | 1.702 | optimal | True | True | 10.7 |  |
| DS6 | designed | [-45/45_2/-45/45/-45_2/45/0_2/90_2]s | 24 | 0.2959 | infeasible | True | True | 6.0 |  |
| DS7 | designed | [-45/45_2/-45/45/-45/0/90]s | 16 | 0.2622 | infeasible | True | True | 4.3 |  |
| DS8 | designed | [-45/45_2/-45/45/-45_2/45/0_3/90_2]s | 26 | 1.64 | optimal | True | True | 29.4 |  |
| DS9 | designed | [90/-45/0/45/0/90/0_2]s | 16 | 4.771 | optimal | True | True | 3.0 |  |
| DS10 | designed | [-45/45_2/-45/45/-45/90/0]s | 16 | 1.618 | optimal | True | True | 6.1 |  |
| DS11 | designed | [90/-45/0/45/0/90/0_3/90/0_2]s | 24 | 0.9471 | infeasible | True | True | 40.5 | expected infeasible -> feasible = False |
| DS12 | designed | [-45/45/-45_2/45/-45_2/45_3/0_2/90_2]s | 28 | 2.501 | optimal | True | True | 21.5 |  |
| DS13 | designed | [90/-45/45/0]s | 8 | 1.887 | optimal | True | True | 6.4 |  |
| DS20 | refused |  |  |  |  |  |  | 4.2 | 'i need' could mean a design request, but the LLM read it as 'unclear'. Write it as one of: (1) an ANALYSIS of a given l |
| DS21 | designed | [90/-45/45/0_2]s | 10 | 2.08 | optimal | True | True | 27.3 |  |
| DS15 | designed | [0/45/-45/90]s | 8 | 4.23 | optimal | True | True | 4.0 |  |
| DS14 | refused |  |  |  |  |  |  | 4.2 | the request has moment(s) Mx; the optimisation handles in-plane loads Nx, Ny, Nxy only (supported: in-plane loads Nx, Ny |
| DS22 | refused |  |  |  |  |  |  | 5.3 | objective 'highest natural frequency' is not supported; supported: in-plane loads Nx, Ny, Nxy; objective 'lightest' (few |
| DS16 | refused |  |  |  |  |  |  | 2.8 | the text names no material or fibre type (e.g. 'IM7/8552', 'carbon/epoxy', 'glass/epoxy', 'Kevlar/epoxy'); the program d |
| DS17 | refused |  |  |  |  |  |  | 3.5 | the request is ambiguous: the text gives the load '100 kN/m' (in 'Design a carbon/epoxy laminate for a load of 100 kN/m' |
| DS18 | refused |  |  |  |  |  |  | 4.7 | ply angle(s) [30.0] deg: only 0, +45, -45 and 90 degree plies are supported |
| DS19 | refused |  |  |  |  |  |  | 0.0 | the text gives a stacking sequence ([0/90]2s) AND asks for a design ('optimis'): to check that laminate, remove the desi |


## Verdict (task 4a)

- Result: **21/22** (baseline 22/22, 2026-12-11).
- The one miss, **DS20** ("I need a laminate that can carry ...", no word "design"), is a variation of the LLM at the
  router step: the confirmation call of `router.py` (code unchanged by task 4a, its own schema) got valid JSON
  `"unclear"` from gpt-oss-120b, so the request was refused before the reading that task 4a changed (at the baseline
  the same call answered "design"). It is not a fault of the change; accepted by the user on 2026-12-15.
- Readings cut at the first call: **4/16** (DS3, DS8, DS11, DS21, `finish=length`). The one retry of each was sent
  **without the JSON schema** and **4/4 were read correctly** (valid JSON, specification correct, result = direct
  optimize call, MATLAB re-check passed).
- Hugging Face calls: 25 of the budget of 50.

## Readings of the request (task 4a)

- HF calls of this run: 25 (budget 50)
- readings: 24; first reading not valid JSON (cut or broken): 4 (DS3, DS8, DS11, DS21)
- retries: 4, sent without the JSON schema: 4, valid JSON: 4

| id | call | schema | valid JSON | chars (stripped) | finish | provider | HF calls |
|---|---|---|---|---|---|---|---|
| DS1 | reading | design | True | 500 (500) | stop | openrouter | 1 |
| DS2 | reading | design | True | 569 (569) | stop | openrouter | 1 |
| DS3 | reading | design | False | 7752 (210) | length | openrouter | 1 |
| DS3 | retry | none | True | 381 (381) | stop | openrouter | 1 |
| DS4 | reading | design | True | 520 (520) | stop | openrouter | 1 |
| DS5 | reading | design | True | 582 (582) | stop | openrouter | 1 |
| DS6 | reading | design | True | 579 (579) | stop | openrouter | 1 |
| DS7 | reading | design | True | 504 (504) | stop | openrouter | 1 |
| DS8 | reading | design | False | 5940 (284) | length | openrouter | 1 |
| DS8 | retry | none | True | 448 (448) | stop | openrouter | 1 |
| DS9 | reading | design | True | 581 (581) | stop | openrouter | 1 |
| DS10 | reading | design | True | 466 (466) | stop | openrouter | 1 |
| DS11 | reading | design | False | 3473 (286) | length | openrouter | 1 |
| DS11 | retry | none | True | 464 (464) | stop | openrouter | 1 |
| DS12 | reading | design | True | 582 (582) | stop | openrouter | 1 |
| DS13 | reading | design | True | 570 (570) | stop | openrouter | 1 |
| DS20 | router | router | True | 23 (23) | stop | openrouter | 1 |
| DS21 | reading | design | False | 4491 (332) | length | openrouter | 1 |
| DS21 | retry | none | True | 470 (470) | stop | openrouter | 1 |
| DS15 | reading | design | True | 490 (490) | stop | openrouter | 1 |
| DS14 | reading | design | True | 491 (491) | stop | openrouter | 1 |
| DS22 | reading | design | True | 507 (507) | stop | openrouter | 1 |
| DS16 | reading | design | True | 559 (559) | stop | openrouter | 1 |
| DS17 | reading | design | True | 407 (407) | stop | openrouter | 1 |
| DS18 | reading | design | True | 487 (487) | stop | openrouter | 1 |
