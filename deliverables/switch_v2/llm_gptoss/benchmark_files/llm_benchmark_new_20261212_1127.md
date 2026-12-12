# LLM extraction benchmark (new set, 16 cases, repeat 1)
Run: 2026-12-12 11:27. HF model: openai/gpt-oss-120b; Ollama model: gemma3:4b.

'fully correct' = final CLT input of the agent (for the 'new' set also the source of the ply properties; 'must refuse' cases are correct only if the agent stops with a clear error). 'LLM alone' = first LLM answer without the Python checks against the text (v1 has no checks). Component columns count only the cases that must not be refused. 'source' = measured CSV row or ML group as expected (old sets: information only, not in 'fully correct').

| version | backend | fully correct | LLM alone | material | plies+angles | thickness | loads (6 each) | source | refused correctly | parse errors | mean s/case |
|---|---|---|---|---|---|---|---|---|---|---|---|
| current | hf | **15/16** | 7/16 | 13/14 | 13/14 | 13/14 | 78/84 | 13/14 | 2/2 | 1 | 3.6 |

## Failures

- current/hf rep0 **M4 name not in the database**: JSONDecodeError: Expecting ',' delimiter: line 9 column 6 (char 155)
