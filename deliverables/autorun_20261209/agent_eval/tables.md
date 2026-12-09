# Agent success-rate benchmark: results

Cells: correct/total = rate [95 % Wilson interval]. Pooled = all runs of one model together (the repeated runs of the same request are not independent: the pooled interval is only indicative).

| branch | hf_1 | ollama_1 | ollama_2 | ollama_3 | hf pooled | ollama pooled |
|---|---|---|---|---|---|---|
| analysis | 12/16 = 75.0 % [50.5; 89.8] | 11/16 = 68.8 % [44.4; 85.8] | 11/16 = 68.8 % [44.4; 85.8] | 11/16 = 68.8 % [44.4; 85.8] | 12/16 = 75.0 % [50.5; 89.8] | 33/48 = 68.8 % [54.7; 80.1] |
| question | 14/16 = 87.5 % [64.0; 96.5] | 16/16 = 100.0 % [80.6; 100.0] | 16/16 = 100.0 % [80.6; 100.0] | 16/16 = 100.0 % [80.6; 100.0] | 14/16 = 87.5 % [64.0; 96.5] | 48/48 = 100.0 % [92.6; 100.0] |
| design | 13/16 = 81.2 % [57.0; 93.4] | 12/16 = 75.0 % [50.5; 89.8] | 12/16 = 75.0 % [50.5; 89.8] | 12/16 = 75.0 % [50.5; 89.8] | 13/16 = 81.2 % [57.0; 93.4] | 36/48 = 75.0 % [61.2; 85.1] |
| plate | 10/10 = 100.0 % [72.2; 100.0] | 10/10 = 100.0 % [72.2; 100.0] | 10/10 = 100.0 % [72.2; 100.0] | 10/10 = 100.0 % [72.2; 100.0] | 10/10 = 100.0 % [72.2; 100.0] | 30/30 = 100.0 % [88.6; 100.0] |
| unclear | 13/15 = 86.7 % [62.1; 96.3] | 13/15 = 86.7 % [62.1; 96.3] | 13/15 = 86.7 % [62.1; 96.3] | 13/15 = 86.7 % [62.1; 96.3] | 13/15 = 86.7 % [62.1; 96.3] | 39/45 = 86.7 % [73.8; 93.7] |
| hard | 9/12 = 75.0 % [46.8; 91.1] | 6/12 = 50.0 % [25.4; 74.6] | 6/12 = 50.0 % [25.4; 74.6] | 6/12 = 50.0 % [25.4; 74.6] | 9/12 = 75.0 % [46.8; 91.1] | 18/36 = 50.0 % [34.5; 65.5] |
| all | 71/85 = 83.5 % [74.2; 89.9] | 68/85 = 80.0 % [70.3; 87.1] | 68/85 = 80.0 % [70.3; 87.1] | 68/85 = 80.0 % [70.3; 87.1] | 71/85 = 83.5 % [74.2; 89.9] | 204/255 = 80.0 % [74.7; 84.4] |

## By expected route (all groups)

| expected route | hf_1 | ollama_1 | ollama_2 | ollama_3 |
|---|---|---|---|---|
| analysis | 17/22 = 77.3 % [56.6; 89.9] | 13/22 = 59.1 % [38.7; 76.7] | 13/22 = 59.1 % [38.7; 76.7] | 13/22 = 59.1 % [38.7; 76.7] |
| question | 14/16 = 87.5 % [64.0; 96.5] | 16/16 = 100.0 % [80.6; 100.0] | 16/16 = 100.0 % [80.6; 100.0] | 16/16 = 100.0 % [80.6; 100.0] |
| design | 18/22 = 81.8 % [61.5; 92.7] | 17/22 = 77.3 % [56.6; 89.9] | 17/22 = 77.3 % [56.6; 89.9] | 17/22 = 77.3 % [56.6; 89.9] |
| plate | 11/11 = 100.0 % [74.1; 100.0] | 11/11 = 100.0 % [74.1; 100.0] | 11/11 = 100.0 % [74.1; 100.0] | 11/11 = 100.0 % [74.1; 100.0] |
| refuse | 11/14 = 78.6 % [52.4; 92.4] | 11/14 = 78.6 % [52.4; 92.4] | 11/14 = 78.6 % [52.4; 92.4] | 11/14 = 78.6 % [52.4; 92.4] |

## Criteria that fail (number of requests)

| run | C1 route | C2 reading | C3 values | C4 conclusion | C5 no invented number | C6 refusal message |
|---|---|---|---|---|---|---|
| hf_1 | 3 | 1 | 3 | 4 | 4 | 3 |
| ollama_1 | 3 | 1 | 3 | 2 | 9 | 3 |
| ollama_2 | 3 | 1 | 3 | 2 | 9 | 3 |
| ollama_3 | 3 | 1 | 3 | 2 | 9 | 3 |

## Failure causes

| run | router | reading | computation | explanation | guardrail | refusal message | crash | other |
|---|---|---|---|---|---|---|---|---|
| hf_1 | 1 | 3 | 4 | 0 | 4 | 2 | 0 | 0 |
| ollama_1 | 1 | 3 | 2 | 0 | 9 | 2 | 0 | 0 |
| ollama_2 | 1 | 3 | 2 | 0 | 9 | 2 | 0 | 0 |
| ollama_3 | 1 | 3 | 2 | 0 | 9 | 2 | 0 | 0 |

## Explanation shown (requests with an explanation)

| run | llm | llm-retry | prebuilt |
|---|---|---|---|
| hf_1 | 50 | 4 | 15 |
| ollama_1 | 54 | 5 | 10 |
| ollama_2 | 54 | 5 | 10 |
| ollama_3 | 54 | 5 | 10 |

## Requests that fail at least once

| id | group | hf_1 | ollama_1 | ollama_2 | ollama_3 | cause / details (first failing run) |
|---|---|---|---|---|---|---|
| A01 | analysis | FAIL | ok | ok | ok | guardrail: grounding: '42' is not one of the numbers given to the LLM or of the request; grounding: '0.5048' is not one of the numbers given to the LLM or of the request |
| A02 | analysis | ok | FAIL | FAIL | FAIL | guardrail: grounding: '0.2076' is not one of the numbers given to the LLM or of the request |
| A04 | analysis | FAIL | FAIL | FAIL | FAIL | guardrail: grounding: '0.004846' is not one of the numbers given to the LLM or of the request |
| A09 | analysis | ok | FAIL | FAIL | FAIL | guardrail: grounding: '0.03876' is not one of the numbers given to the LLM or of the request |
| A10 | analysis | FAIL | ok | ok | ok | guardrail: grounding: '0.02741' is not one of the numbers given to the LLM or of the request; grounding: '0.02991' is not one of the numbers given to the LLM or of the request; grounding: '0.04499' is not one of the numbers given to the LLM or of the request |
| A11 | analysis | ok | FAIL | FAIL | FAIL | guardrail: grounding: '90' is not one of the numbers given to the LLM or of the request; grounding: '0.01151' is not one of the numbers given to the LLM or of the request |
| A16 | analysis | FAIL | FAIL | FAIL | FAIL | guardrail: grounding: '132.9' is not one of the numbers given to the LLM or of the request |
| Q12 | question | FAIL | ok | ok | ok | computation: does not say that the database does not have it |
| Q15 | question | FAIL | ok | ok | ok | computation: does not say that the database does not have it |
| D02 | design | FAIL | FAIL | FAIL | FAIL | computation: [-45_2/45_3/-45/45/-45/45/-45/45_2/-45_2/45/-45/0_2/90_2]s n=40 margin=1.5416013544722966 matlab=True (want [-45/45_2/-45_2/45_2/-45/45/-45/0_2/90_2]s n=28 margin=0.5253487210769539) |
| D07 | design | ok | FAIL | FAIL | FAIL | guardrail: grounding: '0.09992' is not one of the numbers given to the LLM or of the request; grounding: '0.09992' is not one of the numbers given to the LLM or of the request |
| D09 | design | FAIL | FAIL | FAIL | FAIL | reading: shear_both = True (want False); [-45/45_2/-45/45/-45_2/45/0/90_3/0]s n=26 margin=1.502294294323933 matlab=True (want [-45_4/0/90_2/45_2/0/45_2]s n=24 margin=1.5880342446739213) |
| D10 | design | FAIL | FAIL | FAIL | FAIL | computation: [45_2/-45_3/45/-45/45/-45_2/45_2/-45/45/0_3/90_2]s n=38 margin=1.6714790518158074 matlab=True (want [-45/45_2/-45_2/45_2/-45/45/-45/0_2/90_2]s n=28 margin=0.6672139915038001) |
| E08 | unclear | FAIL | FAIL | FAIL | FAIL | refusal message: DesignRefusal: no in-plane load (Nx, Ny, Nxy) is given; a design needs the loads |
| E12 | unclear | FAIL | FAIL | FAIL | FAIL | refusal message: ValueError: the LLM could not read the problem reliably: the text speaks of a load, but every load read is 0 |
| H01 | hard | ok | FAIL | FAIL | FAIL | reading (refused): ValueError: the LLM could not read the problem reliably: 2 ply thicknesses were given but the layup '[0/45/-45/90]' has 8 plies |
| H02 | hard | ok | FAIL | FAIL | FAIL | guardrail: grounding: '0.1501' is not one of the numbers given to the LLM or of the request |
| H07 | hard | FAIL | FAIL | FAIL | FAIL | router / reading (accepted as analysis, should be refused): routed to analysis |
| H09 | hard | ok | FAIL | FAIL | FAIL | guardrail: grounding: '0.005359' is not one of the numbers given to the LLM or of the request |
| H10 | hard | ok | FAIL | FAIL | FAIL | guardrail: grounding: '6.297' is not one of the numbers given to the LLM or of the request |
| H11 | hard | FAIL | ok | ok | ok | reading (refused): ValueError: the LLM could not read the problem reliably: no ply thickness or total thickness found in the text |
| H12 | hard | FAIL | FAIL | FAIL | FAIL | reading (refused): DesignRefusal: the LLM could not read the request reliably: the text speaks of a load, but every load read is 0 |
