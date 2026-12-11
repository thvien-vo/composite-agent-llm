# LLM extraction benchmark (old28 set, 28 cases, repeat 1)
Run: 2026-12-11 18:39. HF model: openai/gpt-oss-120b; Ollama model: gemma3:4b.

'fully correct' = final CLT input of the agent (for the 'new' set also the source of the ply properties; 'must refuse' cases are correct only if the agent stops with a clear error). 'LLM alone' = first LLM answer without the Python checks against the text (v1 has no checks). Component columns count only the cases that must not be refused. 'source' = measured CSV row or ML group as expected (old sets: information only, not in 'fully correct').

| version | backend | fully correct | LLM alone | material | plies+angles | thickness | loads (6 each) | source | refused correctly | parse errors | mean s/case |
|---|---|---|---|---|---|---|---|---|---|---|---|
| current | hf | **27/28** | 26/28 | 27/28 | 27/28 | 27/28 | 162/168 | 27/28 | 0/0 | 1 | 5.3 |

## Failures

- current/hf rep0 **T1 en, S2-glass [90/0/90], kN/m mixed, Mxy**: ValueError: LLM did not return JSON:
{
  "fibre_words": "S2-glass/epoxy",
  "material_name": "S2-glass/epoxy",
  "material": "GFRP",
  "layup": "90/0/90",
  "ply_thickness":  

 

{
  "value": 
  0



  

 





, 





  





 









  









 





























 





 






















