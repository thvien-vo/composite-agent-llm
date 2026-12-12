# LLM extraction benchmark (old28 set, 28 cases, repeat 1)
Run: 2026-12-12 19:25. HF model: openai/gpt-oss-120b; Ollama model: gemma3:4b.

'fully correct' = final CLT input of the agent (for the 'new' set also the source of the ply properties; 'must refuse' cases are correct only if the agent stops with a clear error). 'LLM alone' = first LLM answer without the Python checks against the text (v1 has no checks). Component columns count only the cases that must not be refused. 'source' = measured CSV row or ML group as expected (old sets: information only, not in 'fully correct').

| version | backend | fully correct | LLM alone | material | plies+angles | thickness | loads (6 each) | source | refused correctly | parse errors | mean s/case |
|---|---|---|---|---|---|---|---|---|---|---|---|
| current | hf | **22/28** | 20/28 | 22/28 | 22/28 | 22/28 | 132/168 | 22/28 | 0/0 | 6 | 14.6 |

## Failures

- current/hf rep0 **D2 en, [..]s 8 plies (= demo.py case)**: ValueError: the LLM did not answer with valid JSON twice: Expecting ',' delimiter: line 1 column 186 (char 185)
- current/hf rep0 **D3 en, [..]2s, kN/m, negative load**: ValueError: the LLM did not answer with valid JSON twice: LLM did not return JSON:
{
  "fibre_words": "Glass fibre / epoxy",
  "material_name": "",
  "material": "GFRP",
  "layup": "[0/90]2s",
  "ply_thickness":  

  

  

  

  

  

  

  

  

  
- current/hf rep0 **D8 en, T300/5208, [±30]2s, negative shear**: ValueError: the LLM did not answer with valid JSON twice: Expecting ',' delimiter: line 9 column 6 (char 154)
- current/hf rep0 **H3 en, imperial units (in, lbf/in)**: ValueError: the LLM did not answer with valid JSON twice: Expecting ',' delimiter: line 9 column 6 (char 147)
- current/hf rep0 **N1 en, [..]T notation, kN/m**: ValueError: the LLM did not answer with valid JSON twice: LLM did not return JSON:
{
  "fibre_words": "E-glass/epoxy",
  "material_name": "E-glass/epoxy",
  "material": "GFRP",
  "layup": "[0/90/0/90]T",
  "ply_thickness":  

  

  

  

  

  

  

  
- current/hf rep0 **T4 en, imperial thickness + lbf·in/in moment**: ValueError: the LLM did not answer with valid JSON twice: LLM did not return JSON:
{
  "fibre_words": "IM7/8552 tape",
  "material_name": "IM7/8552",
  "material": "CFRP",
  "layup": "[0/45/90/-45]s",
  "ply_thickness": 

  

  

  

  

  

  

  

 
