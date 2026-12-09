"""
r2_success.py - R2: success rate of the agent per expected branch (Task 7 benchmark, 85 requests locked before the
first run), gpt-oss-120b (main model, 1 run) and gemma3:4b (offline fallback, run 1).
Source: deliverables/autorun_20261209/agent_eval/run_hf_1_graded.json, run_ollama_1_graded.json (tests/agent_eval/
grade.py, locked) and *_audit_c5.json (tests/agent_eval/audit_grounding.py, written after the runs: C5 false alarms
of the locked grader, read by hand in the Task 7 report).
gemma3:4b runs at temperature 0 with a fixed seed: its 3 runs give the same graded result for every request (checked
in the Task 7 report), so the interval is computed over the requests of ONE run, not over 3 x the requests.
Bars: locked grade with the 95 % Wilson interval; open diamond: after removing the C5 false alarms.
"""
import json
import os

import figstyle as fs

DIR = os.path.join(fs.ROOT, "deliverables", "autorun_20261209", "agent_eval")
ROUTES = [("analysis", "analysis"), ("design", "design"), ("plate", "plate"), ("question", "question"),
          ("refuse", "refuse")]


def load(run):
    with open(os.path.join(DIR, f"run_{run}_graded.json"), encoding="utf-8") as f:
        g = json.load(f)
    audit = {}
    p = os.path.join(DIR, f"run_{run}_audit_c5.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            audit = {o["id"]: o["correct_after_audit"] for o in json.load(f)}
    out = {}
    for r in g["rows"]:
        k, n, ka = out.get(r["route_expected"], (0, 0, 0))
        ok = bool(r["correct"])
        out[r["route_expected"]] = (k + ok, n + 1, ka + (ok or audit.get(r["id"], False)))
    tot = (sum(v[0] for v in out.values()), sum(v[1] for v in out.values()), sum(v[2] for v in out.values()))
    out["all"] = tot
    return out


def main():
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    fs.use(8)
    models = [("hf_1", "gpt-oss-120b", fs.LLM), ("ollama_1", "gemma3:4b", fs.DATA_ML)]
    data = {m: load(m) for m, _, _ in models}
    routes = ROUTES + [("all", "all")]
    fig, ax = plt.subplots(figsize=(fs.W1, 5.4 * fs.CM))
    w = 0.38
    for j, (m, name, col) in enumerate(models):
        for i, (rk, _lab) in enumerate(routes):
            k, n, ka = data[m][rk]
            p, lo, hi = fs.wilson(k, n)
            x = i + (j - 0.5) * w
            ax.bar(x, 100 * p, w * 0.9, color=col, alpha=0.85, edgecolor=col, lw=1.2)
            ax.errorbar(x, 100 * p, yerr=[[max(0.0, 100 * (p - lo))], [max(0.0, 100 * (hi - p))]], color="black",
                        lw=0.8, capsize=2)
            if ka != k:
                ax.plot(x, 100 * ka / n, "D", ms=3.5, mfc="white", mec="black", mew=0.8, zorder=4)
            ax.text(x, 2, f"{k}/{n}", ha="center", va="bottom", rotation=90, color="white")
    ax.set_xticks(range(len(routes)))
    ax.set_xticklabels([r[1] for r in routes])
    ax.set_ylabel(r"correct (\%)")
    ax.set_ylim(0, 105)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.tick_params(axis="x", length=0)
    hand = [Patch(facecolor=c, alpha=0.85, edgecolor=c, label=n) for _, n, c in models]
    hand.append(Line2D([], [], ls="", marker="D", ms=3.5, mfc="white", mec="black", label="C5 audited"))
    ax.legend(handles=hand, loc="lower left", bbox_to_anchor=(-0.02, 1.0), ncol=3, handlelength=1.0,
              columnspacing=0.8, borderaxespad=0.2)
    fig.tight_layout(pad=0.3)
    print(fs.save(fig, "R2_success_per_branch"), {m: data[m] for m in data})


if __name__ == "__main__":
    main()
