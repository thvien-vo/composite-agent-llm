"""
f4_inset.py - inset of F4: which text was shown in the Task 7 benchmark (requests with an explanation): the LLM text
at the first try, the LLM text after one retry with the issue list, or the text written by Python.
Data: deliverables/autorun_20261209/agent_eval/run_hf_1_graded.json and run_ollama_1_graded.json (field
"explanation_source"); gemma3:4b runs 2 and 3 give the same counts. Writes build/f4_inset.pdf.
"""
import json
import os
from collections import Counter

import figstyle as fs

DIR = os.path.join(fs.ROOT, "deliverables", "autorun_20261209", "agent_eval")


def main():
    import matplotlib.pyplot as plt
    fs.use(8)
    rows = []
    for run, name in (("hf_1", "gpt-oss-120b"), ("ollama_1", "gemma3:4b")):
        with open(os.path.join(DIR, f"run_{run}_graded.json"), encoding="utf-8") as f:
            c = Counter(r.get("explanation_source") for r in json.load(f)["rows"] if r.get("explanation_source"))
        rows.append((name, c["llm"], c["llm-retry"], c["prebuilt"]))
    fig, ax = plt.subplots(figsize=(7.4 * fs.CM, 2.3 * fs.CM))
    parts = [("LLM, first try", fs.DATA_ML), ("LLM, retry", fs.ERR), ("Python text", fs.PY)]
    for i, (name, *vals) in enumerate(rows):
        left = 0
        for v, (lab, col) in zip(vals, parts):
            ax.barh(i, v, 0.62, left=left, color=col, alpha=0.4, edgecolor=col, lw=1.0, label=lab if i == 0 else None)
            ax.text(left + v / 2, i, str(v), ha="center", va="center")
            left += v
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows])
    ax.invert_yaxis()
    ax.set_xlim(0, 70)
    ax.set_xlabel("requests with an explanation (Task 7)", labelpad=1)
    ax.tick_params(axis="y", length=0)
    fig.legend(loc="upper center", ncol=3, handlelength=0.9, columnspacing=0.8, borderaxespad=0.1,
               handletextpad=0.3)
    fig.tight_layout(pad=0.1, rect=(0, 0, 1, 0.78))
    fig.savefig(os.path.join(fs.SRC, "build", "f4_inset.pdf"))
    plt.close(fig)
    print(rows)


if __name__ == "__main__":
    main()
