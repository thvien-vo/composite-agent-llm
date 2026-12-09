"""
audit_grounding.py - AUDIT of the C5 independent check of grade.py (written AFTER the first runs; it does NOT change
the locked grade.py and the locked scores are reported as they are).

Problem found in the first runs: grade._mask removes every "[...]" (meant for stacking sequences such as [0/90]s), so
it also removes the per-ply JSON list "[{"ply": 1, ..., "failure_index": 0.02741}, ...]" of the data given to the LLM;
a per-ply value quoted in the explanation is then reported as "not given to the LLM".
This audit repeats ONLY the independent check with one change: a bracket is removed only when it looks like a
stacking sequence (angles, '/', '±', '_', digits); every other part of grade.py is used as it is. For every request
whose C5 result changes, the flagged numbers are listed so that they can be read by hand in the report.

Run: venv\\Scripts\\python.exe tests\\agent_eval\\audit_grounding.py DIR/run_X_graded.json [...]
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "python"))
sys.path.insert(0, HERE)

import grade  # noqa: E402

_orig_mask = grade._mask


def mask_layups_only(text, names):
    t = text.translate(grade.UNICODE_FIX)
    t = re.sub(r"\[[\d\s/±+\-_.,°]+\][\w]*", " ", t)          # stacking sequences only
    t = t.replace("[", " ").replace("]", " ")
    return _orig_mask(t, names)


def audit(graded_path):
    import materials
    names = list(materials.table()["material"])
    with open(graded_path, encoding="utf-8") as f:
        g = json.load(f)
    with open(graded_path.replace("_graded.json", ".json"), encoding="utf-8") as f:
        run = {r["id"]: r for r in json.load(f)["rows"]}
    out = []
    for gr in g["rows"]:
        if gr["criteria"].get("C5") is not False:
            continue
        r = run[gr["id"]]
        lang = r["lang"]
        old = [d for d in gr["details"] if d.startswith("grounding:")]
        own = [d for d in gr["details"] if d.startswith("guardrail:")]
        grade._mask = mask_layups_only
        try:
            new = grade.grounding_issues(r.get("answer") or "", lang, r, names) if r.get("answer") else ["no answer"]
        finally:
            grade._mask = _orig_mask
        others_ok = all(v for k, v in gr["criteria"].items() if k != "C5")
        out.append({"id": gr["id"], "group": gr["group"], "old_grounding": old, "own_guardrail": own,
                    "new_grounding": new, "c5_after_audit": not new and not own and bool(r.get("answer")),
                    "correct_after_audit": others_ok and not new and not own and bool(r.get("answer"))})
    return g, out


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    for p in sys.argv[1:]:
        g, out = audit(p)
        flips = [o for o in out if o["correct_after_audit"]]
        print(f"{os.path.basename(p)}: locked {g['correct']}/{g['n']}; C5 failures {len(out)}; "
              f"correct after the audit of C5: {g['correct'] + len(flips)}/{g['n']}")
        for o in out:
            print(f"  {o['id']:4} {o['group']:9} C5 after audit: {o['c5_after_audit']}; still flagged: "
                  f"{o['new_grounding'] + o['own_guardrail']}")
        with open(p.replace("_graded.json", "_audit_c5.json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump(out, f, indent=1, ensure_ascii=False)
