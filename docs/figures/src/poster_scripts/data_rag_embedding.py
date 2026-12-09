r"""
data_rag_embedding.py - data of figure 3 (run with the project venv; Ollama with nomic-embed-text must be running).

Reads the 25 stored document vectors of rag_index.json (never rebuilds or writes the index: the fingerprint is checked
first), embeds the question with rag.embed(..., "search_query") exactly as rag.search() does, scores every row with
rag._cosine + rag.name_boost (the score of rag.search) and checks the top 3 against rag.search() itself.
PCA (numpy SVD) of the 25 unit-length document vectors; the question is projected on the same two axes.
Writes ..\data\rag_embedding.json. Nothing in D:\CompositeAgent is written.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "data")
PROJ = r"D:\CompositeAgent\python"
sys.path.insert(0, PROJ)
sys.dont_write_bytecode = True

import rag  # noqa: E402

QUESTION = "What is the Young's modulus E1 of T3000/5208?"   # the question of the demo log 2026-11-01 (scores 1.207, 0.906, 0.657)
QUESTION_LONG = "What is the longitudinal Young's modulus E1 of T3000/5208?"   # wording of the request: same top 3, scores 1.221, 0.925, 0.678


def main():
    with open(rag.INDEX_PATH, encoding="utf-8") as f:
        idx = json.load(f)
    fp_ok = idx.get("fingerprint") == rag._fingerprint()
    if not fp_ok:
        raise SystemExit("rag_index.json is out of date: rag.search() would rebuild it; stopped (nothing written)")
    mats, vecs = idx["materials"], np.array(idx["vectors"], dtype=float)
    q = rag.embed([QUESTION], "search_query")[0]
    cos = [rag._cosine(q, v) for v in idx["vectors"]]
    boost = [rag.name_boost(QUESTION, m) for m in mats]
    score = [c + b for c, b in zip(cos, boost)]
    order = list(np.argsort(score)[::-1])
    top3 = [{"material": mats[i], "score": score[i], "cosine": cos[i], "boost": boost[i]} for i in order[:3]]
    hits = rag.search(QUESTION)          # the function of the agent (index is current, so it is only read)
    same = [h["material"] for h in hits] == [t["material"] for t in top3] and all(
        abs(h["score"] - t["score"]) < 1e-12 for h, t in zip(hits, top3))

    df = rag.load_table().set_index("material")
    fibre = [str(df.loc[m, "fiber_class"]) for m in mats]
    U = vecs / np.linalg.norm(vecs, axis=1, keepdims=True)
    qu = np.array(q) / np.linalg.norm(q)
    mu = U.mean(axis=0)
    _, S, Vt = np.linalg.svd(U - mu, full_matrices=False)
    var = S ** 2 / np.sum(S ** 2)
    P = (U - mu) @ Vt[:2].T
    Pq = (qu - mu) @ Vt[:2].T
    out = {"question": QUESTION, "model": idx["model"], "index_fingerprint_current": fp_ok,
           "n_documents": len(mats), "dim": int(vecs.shape[1]),
           "materials": mats, "fiber_class": fibre, "cosine": cos, "name_boost": boost, "score": score,
           "top3": top3, "rag_search_top3": [{k: h[k] for k in ("material", "score", "cosine", "boost")} for h in hits],
           "rag_search_matches": bool(same), "pca_xy": P.tolist(), "pca_question": Pq.tolist(),
           "pca_explained_variance_ratio": var[:5].tolist(),
           "pca_note": "PCA of the 25 L2-normalised document vectors (numpy SVD, centred); question projected"}
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "rag_embedding.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    ql = rag.embed([QUESTION_LONG], "search_query")[0]
    sl = sorted(((rag._cosine(ql, v) + rag.name_boost(QUESTION_LONG, m), m) for m, v in zip(mats, idx["vectors"])),
                reverse=True)[:3]
    out["question_long_top3"] = [{"material": m, "score": s} for s, m in sl]
    with open(os.path.join(OUT, "rag_embedding.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    print("long wording top3:", [(m, round(s, 3)) for s, m in sl])
    print("top3:", [(t["material"], round(t["score"], 3), round(t["cosine"], 3), t["boost"]) for t in top3])
    print("rag.search same:", same, " PCA variance:", [round(v, 4) for v in var[:3]])


if __name__ == "__main__":
    main()
