"""
f3_inset.py - inset of F3: the 5 best retrieval scores (cosine of nomic-embed-text vectors + name boost, rag.search)
for "What is the Young's modulus E1 of T3000/5208?". Data: data/rag_scores.json (data_rag_scores.py).
Writes build/f3_inset.pdf (included by f3_rag.tex). Width 3.3 cm, text 8 pt.
"""
import json
import os

import figstyle as fs


def main():
    import matplotlib.pyplot as plt
    fs.use(8)
    with open(os.path.join(fs.DATA, "rag_scores.json"), encoding="utf-8") as f:
        d = json.load(f)
    hits = d["hits"][:5]
    fig, ax = plt.subplots(figsize=(4.55 * fs.CM, 2.75 * fs.CM))
    y = range(len(hits))
    cos = [h["cosine"] for h in hits]
    boost = [h["boost"] for h in hits]
    ax.barh(y, cos, 0.7, color=fs.DATA_ML, alpha=0.45, edgecolor=fs.DATA_ML, lw=0.8)
    ax.barh(y, boost, 0.7, left=cos, color=fs.PY, alpha=0.45, edgecolor=fs.PY, lw=0.8)
    for i, h in enumerate(hits):
        ax.text(h["score"] + 0.03, i, f"{h['score']:.2f}", va="center")
    ax.set_yticks(list(y))
    ax.set_yticklabels([h["material"] for h in hits])
    ax.invert_yaxis()
    ax.set_xlim(0, 1.62)
    ax.set_xticks([0, 0.5, 1.0])
    ax.set_xticklabels(["0", "0.5", "1"])
    ax.tick_params(axis="y", length=0)
    ax.set_xlabel("score")
    fig.tight_layout(pad=0.1)
    os.makedirs(os.path.join(fs.SRC, "build"), exist_ok=True)
    fig.savefig(os.path.join(fs.SRC, "build", "f3_inset.pdf"))
    plt.close(fig)
    print([(h["material"], round(h["cosine"], 3), h["boost"]) for h in hits])


if __name__ == "__main__":
    main()
