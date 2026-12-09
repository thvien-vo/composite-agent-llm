"""
data_f1_read.py - real LLM read of the demo design request, for the JSON inset of F1 (figures_v3).

Runs design.parse_design() of the project on the demo request with Ollama gemma3:4b (temperature 0, seed 42 from
llm.py) and stores the raw JSON the LLM wrote and the specification Python built from it.

  venv\\Scripts\\python.exe docs\\figures\\src\\data_f1_read.py

Output: docs/figures/src/data/f1_read.json. Needs Ollama with gemma3:4b; it makes no Hugging Face call.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "python"))

import design  # noqa: E402

REQUEST = "Design the lightest IM7/8552 laminate for a shear load Nxy = 40 kN/m."  # README.md, design example


def main():
    spec = design.parse_design(REQUEST, backend="ollama")
    last = design.LAST_DESIGN
    out = {"request": REQUEST, "backend": last.get("backend"), "raw": last.get("raw"),
           "attempts": len(last.get("attempts") or []),
           "spec": {k: v for k, v in last.get("spec", {}).items()} if last.get("spec") else None,
           "spec_loads": getattr(spec, "loads", None), "spec_objective": getattr(spec, "objective", None)}
    with open(os.path.join(HERE, "data", "f1_read.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    print(json.dumps(out["raw"], ensure_ascii=False))
    print("backend:", out["backend"], "attempts:", out["attempts"])


if __name__ == "__main__":
    main()
