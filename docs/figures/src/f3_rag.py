"""
F3 RAG (figures_v3).
Question: how is a material answer tied to the data, and why does the agent not guess?

Real content and sources:
- question: deliverables/autorun_20261209/rag_no_guess/after.jsonl, set A, A1 = docs/figures/src/data/rag_scores.json
- scores: docs/figures/src/data/rag_scores.json (rag.search with the current code, 09/12/2026): T300/5208 1.207
  (cosine 0.707 + name 0.50), T300/BSL914C 0.906 (0.656 + 0.25), T40-800/5215 0.657 (0.657 + 0)
- name bonus: python/rag.py name_boost (0.25 per matching part of the name, at most 0.5); exact-name gate:
  rag.exact_materials(question) = [] for T3000/5208 (rag_scores.json "exact_materials")
- embedding map: docs/figures/src/data/rag_embedding.json (copied from the poster data; made by
  poster_scripts/data_rag_embedding.py from python/rag_index.json): PCA of the 25 L2-normalised vectors, 16.8 % and
  12.4 % of the variance; the question projected on the same axes
- gate note: python/rag.py line 555, "[N] The database has no material named {name}. Closest names: {close}."
- answer: after.jsonl, A1, gemma3:4b, all 3 runs: "The database does not contain it. The database has no material
  named T3000/5208 ..." (first sentence shown; property_numbers = [] in all 3 runs)
- strip: names not in the database, answers without a property number: rag.py at eb05e41 (the LLM alone decides)
  gemma3:4b 12/39, gpt-oss-120b 12/13; current code (Python name gate) 39/39 and 13/13.
  deliverables/autorun_20261209/02_rag_no_guess.md (table "mã / mô hình / bộ A"), rag_no_guess/before.jsonl,
  after.jsonl, before_gptoss.jsonl, after_gptoss.jsonl
"""
import json
import os

import numpy as np
from matplotlib.lines import Line2D

import insets_v3 as iv
from schem import Fig, ROLE, ROOT, rel

SRC = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(SRC, "data")
G, P, L = ROLE["data"][0], ROLE["py"][0], ROLE["llm"][0]


def pca_plot(emb, top3):
    fig = iv.start(46, 37)
    ax = fig.add_axes([0.17, 0.2, 0.8, 0.76])
    xy = np.array(emb["pca_xy"])
    names = emb["materials"]
    q = np.array(emb["pca_question"])
    top = [h["material"] for h in top3]
    rest = [i for i, n in enumerate(names) if n not in top]
    ax.scatter(xy[rest, 0], xy[rest, 1], s=9, facecolor="white", edgecolor=G, linewidth=0.7, zorder=2)
    for k, n in enumerate(top):
        i = names.index(n)
        ax.scatter(xy[i, 0], xy[i, 1], s=16, color=G, edgecolor=iv.TEXT, linewidth=0.4, zorder=3)
    ax.scatter([q[0]], [q[1]], marker="*", s=55, color=L, edgecolor=iv.TEXT, linewidth=0.3, zorder=4)
    ax.legend(handles=[Line2D([], [], ls="", marker="o", ms=3.6, color=G, mec=iv.TEXT, mew=0.4, label="top 3"),
                       Line2D([], [], ls="", marker="o", ms=3.0, mfc="white", mec=G, mew=0.7, label="other rows")],
              loc="upper right", fontsize=6.5, frameon=False, handletextpad=0.2, borderpad=0.2, labelspacing=0.3,
              borderaxespad=0.1)
    i0 = names.index(top[0])
    ax.annotate("T300/5208", xy[i0], xytext=(-0.115, 0.075), textcoords="data", fontsize=6.5, color=iv.TEXT,
                arrowprops=dict(arrowstyle="-", color=iv.TEXT2, lw=0.5, shrinkA=0.5, shrinkB=2))
    ax.annotate("question", q, xytext=(0.075, -0.075), textcoords="data", fontsize=6.5, color=L,
                arrowprops=dict(arrowstyle="-", color=L, lw=0.5, shrinkA=0.5, shrinkB=3))
    ev = emb["pca_explained_variance_ratio"]
    ax.set_xlabel(f"PC 1 ({100 * ev[0]:.1f} \\%)")
    ax.set_ylabel(f"PC 2 ({100 * ev[1]:.1f} \\%)")
    ax.tick_params(labelsize=6.5)
    return iv.svg(fig)


def score_plot(hits):
    fig = iv.start(52, 25)
    ax = fig.add_axes([0.3, 0.27, 0.62, 0.7])
    names = [h["material"] for h in hits][::-1]
    cos = [h["cosine"] for h in hits][::-1]
    bon = [h["boost"] for h in hits][::-1]
    y = np.arange(3)
    ax.barh(y, cos, color=G, height=0.62, label="cosine")
    ax.barh(y, bon, left=cos, color=P, height=0.62, label="name bonus")
    for yi, c, b in zip(y, cos, bon):
        ax.text(c + b + 0.02, yi, f"{c + b:.3f}", va="center", fontsize=6.5)
    ax.set_yticks(y, [n.replace("/", "/") for n in names])
    ax.set_xlim(0, 1.45)
    ax.set_xticks([0, 0.5, 1.0])
    ax.set_xlabel("score")
    ax.tick_params(labelsize=6.5)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    return iv.svg(fig)


def main():
    with open(os.path.join(D, "rag_scores.json"), encoding="utf-8") as f:
        sc = json.load(f)
    with open(os.path.join(D, "rag_embedding.json"), encoding="utf-8") as f:
        emb = json.load(f)
    hits = sc["hits"][:3]
    assert [round(h["score"], 3) for h in hits] == [1.207, 0.906, 0.657]
    assert [h["material"] for h in hits] == [h["material"] for h in emb["top3"]]
    assert sc.get("exact_materials", []) == []
    with open(os.path.join(ROOT, "deliverables/autorun_20261209/rag_no_guess/after.jsonl"), encoding="utf-8") as f:
        a1 = [json.loads(ln) for ln in f if '"id": "A1"' in ln]
    assert all(r["answer"].startswith("The database does not contain it.") and r["property_numbers"] == []
               for r in a1) and len(a1) == 3

    f = Fig("F3", 85.0, "How is a material answer tied to the data, and why does the agent not guess?",
            out_name="F3_rag")

    # 1 Offline index ------------------------------------------------------------------------------------------
    f.region(2, 2, 50, 68, "data", 1, "Offline index")
    rows = f.stack(5, 12.5, 19, 14, "data", "fluent-emoji-flat:card-index", "25 rows", sub="CSV", layout="top",
                   icon_h=6.5)
    emb_b = f.block(27.5, 10.0, 21.5, 16.5, "data", "fluent-emoji-flat:input-numbers", "Embed", sub="768-d",
                    layout="top", icon_h=6.5, logo="logos:ollama")
    f.flow([rows.anchor("e"), (emb_b.x, rows.cy)])
    f.text(5.0, 30.6, "Vector index (PCA)", 7, color="#444444", weight="normal", italic=True)
    f.inset(pca_plot(emb, hits), 4.0, 32.0, 46.0, rel(os.path.join(D, "rag_embedding.json")),
            "embedding map of the 25 rows and the question (PCA)", min_pt=6.5)
    f.stage_arrow(52.0, 36.0, 58.0)

    # 2 Retrieve -----------------------------------------------------------------------------------------------
    f.region(58, 2, 58, 68, "data", 2, "Retrieve")
    f.quote(61.0, 9.4, 52.0, ["“What is the Young's modulus E1", "of T3000/5208?”"], size=7.0, role="data",
            source=rel(os.path.join(D, "rag_scores.json")), desc="question A1 (name not in the database)")
    eq = f.block(61, 20.6, 24.5, 12.6, "data", "fluent-emoji-flat:input-numbers", "Embed query", sub="same model",
                 layout="top", icon_h=5.2, logo="logos:ollama")
    sr = f.block(88.5, 20.6, 24.5, 12.6, "data", "fluent-emoji-flat:abacus", "Score rows", sub="top 3",
                 layout="top", icon_h=5.2)
    f.flow([eq.anchor("e"), sr.anchor("w")])
    f.math(87.0, 38.0, r"\text{score} = \textcolor{#009E73}{\cos(\mathbf{q},\mathbf{d})} + "
           r"\textcolor{#6A1B9A}{\text{name bonus}}\ (\le 0.5)", size=8.6,
           source="python/rag.py", desc="score = cosine + name bonus (rag.name_boost)")
    f.inset(score_plot(hits), 61.0, 42.0, 52.0, rel(os.path.join(D, "rag_scores.json")),
            "top-3 scores (cosine + name bonus)", min_pt=6.5)
    f.stage_arrow(116.0, 36.0, 122.0)

    # 3 Gate & answer ------------------------------------------------------------------------------------------
    f.region(122, 2, 51, 68, "py", 3, "Gate & answer")
    gate = f.block(125, 10.0, 45, 12.0, "py", "fluent-emoji-flat:locked", "Exact-name gate", sub="no exact match",
                   layout="left", icon_h=8.4, logo="logos:python")
    note = f.quote(125, 26.0, 45, ["[N] The database has no material named", "T3000/5208. Closest names: …"],
                   size=6.5, role="py", italic=False, color="#444444", source="python/rag.py",
                   desc="note [N] the gate adds to the LLM context (rag.py, line 555)")
    f.flow([gate.anchor("s"), (gate.cx, note.y)])
    llm = f.block(125, note.y + note.h + 4.0, 45, 12.6, "llm", "fluent-emoji:robot", "LLM answers", sub="gemma3:4b",
                  layout="left", icon_h=11.0)
    f.flow([(llm.cx, note.y + note.h), llm.anchor("n")])
    ans = f.quote(125, llm.y + llm.h + 4.0, 45, ["“The database does not contain it.”"], size=7.0, role="data",
                  source="deliverables/autorun_20261209/rag_no_guess/after.jsonl", desc="answer A1, gemma3:4b")
    f.flow([llm.anchor("s"), (llm.cx, ans.y)])
    f.mark(ans.x + 2.6, ans.y + ans.h + 3.4, 3.6, True)
    f.text(ans.x + 5.2, ans.y + ans.h + 3.4, "no property number, 3 of 3 runs", 7, color="#444444",
           weight="normal")

    # comparison strip -----------------------------------------------------------------------------------------
    y0, h = 72.6, 10.6
    f.rect(2, y0, 171, h, "#FFFFFF", "#444444", 0.5, r=1.8, tag="strip")
    f.text(4.0, y0 + 3.6, "Unknown material names", 7.5, tag="strip")
    f.text(4.0, y0 + 7.0, "answers with no number", 6.5, color="#444444", weight="normal", tag="strip")
    rows_s = [(False, "LLM alone", [("gemma3:4b", 12, 39), ("gpt-oss-120b", 12, 13)]),
              (True, "LLM + Python gate", [("gemma3:4b", 39, 39), ("gpt-oss-120b", 13, 13)])]
    for r, (ok, lab, data) in enumerate(rows_s):
        yc = y0 + 2.9 + r * 4.8
        f.mark(44.0, yc, 3.6, ok)
        f.text(46.6, yc, lab, 7, color=ROLE["data" if ok else "err"][0], tag="pass" if ok else "err")
        for k, (model, n, tot) in enumerate(data):
            x = 76.0 + k * 49.0
            f.text(x, yc, model, 6.5, color="#444444", weight="normal", tag="strip")
            bx, bw = x + 17.0, 20.0
            f.rect(bx, yc - 1.3, bw * n / tot, 2.6, G, tag="pass")
            if n < tot:
                f.rect(bx + bw * n / tot, yc - 1.3, bw * (tot - n) / tot, 2.6, ROLE["err"][0], tag="err")
            f.text(bx + bw + 1.4, yc, f"{n}/{tot}", 7, tag="strip")
    f.real("count", "names not in the database answered without a number, before / after, two LLMs",
           ["deliverables/autorun_20261209/02_rag_no_guess.md",
            "deliverables/autorun_20261209/rag_no_guess/before.jsonl",
            "deliverables/autorun_20261209/rag_no_guess/after.jsonl",
            "deliverables/autorun_20261209/rag_no_guess/before_gptoss.jsonl",
            "deliverables/autorun_20261209/rag_no_guess/after_gptoss.jsonl"])
    f.save()


if __name__ == "__main__":
    main()
