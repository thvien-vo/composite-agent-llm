"""
data_rag_scores.py - data of the inset of F3: retrieval scores of the RAG search for the question of the Task 2 bug
("What is the Young's modulus E1 of T3000/5208?"), and what the exact-name gate gives for it.
Run with the PROJECT venv (needs Ollama with nomic-embed-text); reads python/rag_index.json, never writes it.
Writes docs/figures/src/data/rag_scores.json.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "python"))
sys.dont_write_bytecode = True

import rag  # noqa: E402

QUESTION = "What is the Young's modulus E1 of T3000/5208?"


def main():
    hits = rag.search(QUESTION, k=25)
    out = {"question": QUESTION, "embedding_model": "nomic-embed-text", "top_k_used_by_rag": rag.TOP_K,
           "hits": [{"material": h["material"], "score": h["score"], "cosine": h["cosine"], "boost": h["boost"]}
                    for h in hits],
           "exact_materials": rag.exact_materials(QUESTION)}
    os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
    with open(os.path.join(HERE, "data", "rag_scores.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    print(out["exact_materials"], [(h["material"], round(h["score"], 3)) for h in out["hits"][:5]])


if __name__ == "__main__":
    main()
