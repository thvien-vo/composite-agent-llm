# LLM extraction benchmark (old28 set, 28 cases, repeat 1)
Run: 2026-12-12 11:26. HF model: openai/gpt-oss-120b; Ollama model: gemma3:4b.

'fully correct' = final CLT input of the agent (for the 'new' set also the source of the ply properties; 'must refuse' cases are correct only if the agent stops with a clear error). 'LLM alone' = first LLM answer without the Python checks against the text (v1 has no checks). Component columns count only the cases that must not be refused. 'source' = measured CSV row or ML group as expected (old sets: information only, not in 'fully correct').

| version | backend | fully correct | LLM alone | material | plies+angles | thickness | loads (6 each) | source | refused correctly | parse errors | mean s/case |
|---|---|---|---|---|---|---|---|---|---|---|---|
| current | hf | **21/28** | 21/28 | 21/28 | 21/28 | 21/28 | 126/168 | 21/28 | 0/0 | 7 | 7.0 |

## Failures

- current/hf rep0 **D3 en, [..]2s, kN/m, negative load**: JSONDecodeError: Expecting ',' delimiter: line 14 column 6 (char 225)
- current/hf rep0 **D5 vi, [0/±45]s, decimal comma, moment**: JSONDecodeError: Expecting ',' delimiter: line 19 column 6 (char 300)
- current/hf rep0 **D7 en, different ply thickness, µm, pure bending**: JSONDecodeError: Expecting ',' delimiter: line 19 column 6 (char 287)
- current/hf rep0 **H2 vi, Kevlar, total thickness 0,8 mm**: JSONDecodeError: Expecting ',' delimiter: line 14 column 6 (char 220)
- current/hf rep0 **H6 en, fiberglass 5 plies different thickness**: JSONDecodeError: Expecting ',' delimiter: line 14 column 6 (char 224)
- current/hf rep0 **T2 vi, [0/90/±45]s, kN/m + moment**: ValueError: LLM did not return JSON:
{
  "fibre_words": "CFRP",
  "material_name": "",
  "material": "CFRP",
  "layup": "[0/90/±45]s",
  "ply_thickness":  

  

  

  

  

  

  

  

  

  

  

  

  

  

  

  

  

  

  

  

  

  

  

  

  

  

  

  

  

  

  

  


- current/hf rep0 **T6 en, 'Nx = Ny = 1.2 kN/m'**: JSONDecodeError: Expecting ',' delimiter: line 14 column 6 (char 220)
