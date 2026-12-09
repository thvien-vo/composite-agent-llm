"""
r3_rag.py - R3: RAG answers before / after the Task 2 fix ("no exact name, no number"), gemma3:4b, 3 runs each.
Counts are recomputed here from the raw records (field "ok" written by the Task 2 checker):
  deliverables/autorun_20261209/rag_no_guess/before.jsonl  (rag.py at commit eb05e41)
  deliverables/autorun_20261209/rag_no_guess/after.jsonl   (rag.py after the fix)
Set A: 13 names NOT in the database (correct = no property number); set B: 14 names in the database (correct =
the table value and no wrong number). Bars: share correct; whiskers: 95 % Wilson interval.
"""
import json
import os

import figstyle as fs

RUN = os.path.join(fs.ROOT, "deliverables", "autorun_20261209", "rag_no_guess")


def counts(path):
    out = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            k, n = out.get(r["set"], (0, 0))
            out[r["set"]] = (k + bool(r["ok"]), n + 1)
    return out


def main():
    import matplotlib.pyplot as plt
    fs.use(8)
    before, after = counts(os.path.join(RUN, "before.jsonl")), counts(os.path.join(RUN, "after.jsonl"))
    fig, ax = plt.subplots(figsize=(fs.W1, 4.6 * fs.CM))
    groups = [("A", "names not in the\ndatabase (13 names)"), ("B", "names in the\ndatabase (14 names)")]
    w = 0.34
    for i, (s, _lab) in enumerate(groups):
        for j, (data, col, name) in enumerate([(before, fs.ERR, "before the fix"), (after, fs.DATA_ML, "after the fix")]):
            k, n = data[s]
            p, lo, hi = fs.wilson(k, n)
            x = i + (j - 0.5) * w
            ax.bar(x, 100 * p, w * 0.92, color=col, alpha=0.35, edgecolor=col, linewidth=1.2,
                   label=name if i == 0 else None)
            ax.errorbar(x, 100 * p, yerr=[[max(0.0, 100 * (p - lo))], [max(0.0, 100 * (hi - p))]], color="black", lw=0.8, capsize=2.5)
            ax.text(x, 100 * hi + 2, f"{k}/{n}", ha="center", va="bottom")
    ax.set_xticks(range(len(groups)))
    ax.set_xticklabels([g[1] for g in groups])
    ax.set_ylabel(r"correct answers (\%)")
    ax.set_ylim(0, 118)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_xlim(-0.6, 1.6)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, handlelength=1.2, borderaxespad=0.2)
    fig.tight_layout(pad=0.3)
    print(fs.save(fig, "R3_rag_before_after"), before, after)


if __name__ == "__main__":
    main()
