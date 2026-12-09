"""
F2 router (figures_v3).
Question: on what does the router base its choice of branch?

Real content and sources:
- rules and their order: python/router.py, classify() (lines 116-152); code excerpt = lines 134-141 with the long
  string arguments shown as "…" and the 4-space indent of the function body removed
- cue on each arrow = the reason the router gave for a real request of the end-to-end evaluation (gemma3:4b run 1,
  deliverables/autorun_20261209/agent_eval/run_ollama_1.json, field route_reason):
    H03 "plate words: thick plate; pressure 50 psi"      -> "thick plate · 50 psi"
    H10 "stacking sequence in the text: [0/90]s"          -> "[0/90]s"
    Q06 "a question without loads or stacking sequence"   -> "What is E2 of …?"  (request "What is E2 of HTS40/MTM45-1?")
    H04 "design words: design, lightest"                  -> "design, lightest"
    E13 "wording 'i need' + loads, design confirmed by the LLM (Ollama (gemma3:4b))" -> "“I need” + loads"
- route table: expected_route x route of the 85 requests, run_ollama_1.json; run_hf_1.json (gpt-oss-120b) gives the
  same 85 routes; 82/85 on the diagonal. Report: deliverables/autorun_20261209/07_agent_eval.md (C1)
"""
import collections
import json
import os

from schem import Fig, ROLE, ROOT, mix

RUN = "deliverables/autorun_20261209/agent_eval/run_ollama_1.json"
RUN_HF = "deliverables/autorun_20261209/agent_eval/run_hf_1.json"


def main():
    with open(os.path.join(ROOT, RUN), encoding="utf-8") as f:
        rows = json.load(f)["rows"]
    with open(os.path.join(ROOT, RUN_HF), encoding="utf-8") as f:
        rows_hf = json.load(f)["rows"]
    reason = {r["id"]: r.get("route_reason") or "" for r in rows}
    assert reason["H03"].startswith("plate words: thick plate; pressure 50 psi")
    assert reason["H10"] == "stacking sequence in the text: [0/90]s"
    assert reason["Q06"] == "a question without loads or stacking sequence"
    assert reason["H04"] == "design words: design, lightest"
    assert reason["E13"].startswith("wording 'i need' + loads, design confirmed by the LLM")
    conf = collections.Counter((r["expected_route"], r["route"]) for r in rows)
    assert conf == collections.Counter((r["expected_route"], r["route"]) for r in rows_hf)

    f = Fig("F2", 85.0, "On what does the router base its choice of branch?", out_name="F2_router")

    # input
    f.icon("fluent-emoji-flat:technologist", 4.0, 23.0, 11.0)
    f.text(9.5, 38.0, "Request", 8.5, anchor="middle")
    f.text(9.5, 41.3, "EN / VI", 7, color="#444444", weight="normal", anchor="middle")

    # 1 Python rules -------------------------------------------------------------------------------------------
    f.region(20, 2, 101, 81, "py", 1, "Python rules")
    rt = f.container(23, 10, 61, 46.5, "py", "fluent-emoji-flat:shuffle-tracks-button", "Router",
                     sub_lines=["checked", "in order"], logo="logos:python", left_w=19.0, icon_h=15.6)
    f.flow([(18.0, rt.cy), rt.anchor("w")])
    rules = [("mech", "fluent-emoji-flat:triangular-ruler", "Plate + pressure?", "thick plate · 50 psi"),
             ("mech", "fluent-emoji-flat:bookmark-tabs", "Stacking sequence?", "[0/90]s"),
             ("data", "fluent-emoji-flat:red-question-mark", "Question, no loads?", "What is E2 of …?"),
             ("mech", "fluent-emoji-flat:magnifying-glass-tilted-right", "Design words?", "design, lightest"),
             ("llm", "fluent-emoji-flat:thinking-face", "Weak wording + loads?", None)]
    ys = [11.5 + 9.0 * k for k in range(5)]
    tags = [f.tag(44.5, y, 38.0, 6.0, "py", ic, txt) for (_, ic, txt, _), y in zip(rules, ys)]

    # 2 Branch -------------------------------------------------------------------------------------------------
    f.region(127, 2, 46, 81, "mech", 2, "Branch")
    branches = [("mech", "fluent-emoji-flat:triangular-ruler", "Plate (FSDT)"),
                ("mech", "fluent-emoji-flat:abacus", "Analysis (CLT)"),
                ("data", "fluent-emoji-flat:card-file-box", "Question (RAG)"),
                ("mech", "fluent-emoji-flat:magnifying-glass-tilted-right", "Design"),
                ("err", "fluent-emoji-flat:warning", "Refused + hint")]
    bl = [f.block(130, y, 40, 6.0, role, ic, lab, icon_h=4.6, shadow=True)
          for (role, ic, lab), y in zip(branches, ys)]

    # rule -> branch (tool-call style: dashed, coloured by the target), cue of a real request on the pill
    for k in range(4):
        role, _, _, cue = rules[k]
        f.tool([tags[k].anchor("e"), bl[k].anchor("w")], role, label=cue, at=(104.0, ys[k] + 3.0), mono=True)
    # weak wording -> LLM confirms -> design / refused
    llm = f.block(87.5, ys[4] - 1.0, 30.5, 8.0, "llm", "fluent-emoji:robot", "LLM", sub="confirms design",
                  layout="left", icon_h=6.4)
    f.tool([tags[4].anchor("e"), llm.anchor("w")], "llm")
    f.tool([llm.anchor("e", 0.25), (124.0, llm.anchor("e", 0.25)[1]), (124.0, bl[3].anchor("w", 0.8)[1]),
            bl[3].anchor("w", 0.8)], "mech")
    f.tool([llm.anchor("e", 0.8), (bl[4].x, llm.anchor("e", 0.8)[1])], "err")

    # real code (python/router.py, classify) ----------------------------------------------------------------------
    code = ['if s["layup"] or (s["angle_list"] and not s["design"]):',
            '    return "analysis", …',
            'if s["design"]:',
            '    return "design", f"design words: …"',
            'if s["question"] and not s["loads"]:',
            '    return "question", "a question without loads or stacking sequence"']
    f.code(23, 59.5, 95.0, code, kind="py", size=6.2, role="py",
           source="python/router.py", desc="rule order in classify() (excerpt)")

    # route table (expected x taken), drawn ---------------------------------------------------------------------
    names = ["plate", "analysis", "design", "question", "refuse"]
    taken = ["plate", "analysis", "design", "question", "refused"]
    x0, y0, lw, cw, ch = 130.0, 62.6, 12.4, 5.5, 3.0
    f.text(x0, 58.4, "Route, 85 requests", 7.5)
    f.text(x0, 61.3, "82 right, both LLMs", 6.5, color="#444444", weight="normal", tag="table")
    f.text(x0 + lw - 1.0, y0 + 1.4, "taken", 6, color="#444444", weight="normal", anchor="end", italic=True,
           tag="table")
    for j, n in enumerate(["P", "A", "D", "Q", "R"]):
        f.text(x0 + lw + (j + 0.5) * cw, y0 + 1.4, n, 6.5, anchor="middle", tag="table")
    for i, e in enumerate(names):
        yy = y0 + 2.9 + i * ch
        f.text(x0 + lw - 1.0, yy + ch / 2, e, 6.5, weight="normal", anchor="end", tag="table")
        for j, t in enumerate(taken):
            n = conf.get((e, t), 0)
            cx = x0 + lw + j * cw
            ok = i == j
            fill = ROLE["data"][2] if ok and n else (ROLE["err"][2] if n else "#FFFFFF")
            f.rect(cx + 0.15, yy + 0.15, cw - 0.3, ch - 0.3, fill, None, r=0.5,
                   tag="pass" if ok else ("err" if n else "table"))
            if n:
                f.text(cx + cw / 2, yy + ch / 2, str(n), 6.5, anchor="middle", weight="bold" if ok else "normal",
                       color="#1A1A1A", tag="table")
    f.real("count", "expected route x route taken, 85 requests (82 on the diagonal)", [RUN, RUN_HF])
    f.real("query", "router cues of real requests H03, H10, Q06, H04, E13", RUN)
    _ = mix
    f.save()


if __name__ == "__main__":
    main()
