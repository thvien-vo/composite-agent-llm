"""
F4 guardrail (figures_v3).
Question: what does Python catch that the LLM misses?

Real content and sources:
- "LLM alone" sentence: logs/demo_20261030_143623.log line 256 (gemma3:4b design demo, 30/10/2026), shown to the user
  as "EXPLANATION (LLM)" after the old guardrail ("every number in the explanation is one of the design data and is
  named as what it is"); the log folder is not in git, the sentence is kept in
  deliverables/autorun_20261209/guardrail/demo_log_sentences.txt line 40, with the flag of the new comparison rule:
  "the comparison '1.6988 ... less than ... 1.5' is false (1.6988 is larger than 1.5)". Same log, line 244 (Python):
  "margin : 1.699 (required 1.5) governed by buckling, shear -Nxy -> MEETS the safety factor".
- checks: python/llm.py explanation_issues (numbers <-> data, quantity names, safe / not safe) + the comparison rule
  python/compare_check.py (Task 3); report deliverables/autorun_20261209/03_guardrail.md, table 3f
- log excerpt: request A13 of the end-to-end evaluation, gemma3:4b run 1
  (deliverables/autorun_20261209/agent_eval/run_ollama_1.json, field "log"; explanation_source "prebuilt"); the
  issue line is printed with a 10-space indent, shown here with 4
- explanation sources (69 requests with an explanation): deliverables/autorun_20261209/agent_eval/tables.md
  "Explanation shown": gemma3:4b (runs 1-3 identical) 54 LLM first try / 5 LLM after retry / 10 Python text;
  gpt-oss-120b (hf_1) 50 / 4 / 15. 07_agent_eval.md lines 153-155.
- comparison rule counts (03_guardrail.md 3d): hand-written 22 wrong + 22 right sentences: missed 0/22, false alarms
  0/22; real LLM text: demo logs 50 sentences with a comparison, 1 wrong, caught 1/1, 0 false alarms; 104 saved design
  explanations (32 with a comparison), 0 wrong, 0 false alarms.
"""
import json
import os

from schem import Fig, ROLE, ROOT

RUN = "deliverables/autorun_20261209/agent_eval/run_ollama_1.json"
TABLES = "deliverables/autorun_20261209/agent_eval/tables.md"
SENT = "deliverables/autorun_20261209/guardrail/demo_log_sentences.txt"
REP3 = "deliverables/autorun_20261209/03_guardrail.md"


def main():
    with open(os.path.join(ROOT, RUN), encoding="utf-8") as f:
        a13 = [r for r in json.load(f)["rows"] if r["id"] == "A13"][0]
    log = a13["log"][a13["log"].index("[4/4]"):].splitlines()
    assert log[0] == "[4/4] LLM explains the result ..."
    assert log[1] == "  [check] the explanation has 1 problem(s) -> asking the LLM again (once):"
    assert log[2] == "          - the comparison '38.04 ... less than ... 1' is false (38.04 is larger than 1)"
    assert log[3] == "  (Ollama (gemma3:4b), 7.4 s)" and a13["explanation_source"] == "prebuilt"
    with open(os.path.join(ROOT, SENT), encoding="utf-8") as f:
        sent = f.read()
    assert ("the safety margin is 1.6988, which is less than the required safety factor of 1.5." in sent
            and "the comparison '1.6988 ... less than ... 1.5' is false (1.6988 is larger than 1.5)" in sent)
    with open(os.path.join(ROOT, TABLES), encoding="utf-8") as f:
        tab = f.read()
    assert "| hf_1 | 50 | 4 | 15 |" in tab and "| ollama_1 | 54 | 5 | 10 |" in tab
    with open(os.path.join(ROOT, REP3), encoding="utf-8") as f:
        rep = f.read()
    assert "báo nhầm 0/22, bỏ sót 0/22" in rep and "| 104 | 32 | 0 | – | 0 |" in rep and "| – | 50 | 1 (" in rep

    f = Fig("F4", 85.0, "What does Python catch that the LLM misses?", out_name="F4_guardrail")

    # 1 LLM alone --------------------------------------------------------------------------------------------------
    f.region(2, 2, 54, 59, "err", 1, "LLM alone")
    llm0 = f.block(5, 10.5, 48, 15.0, "llm", "fluent-emoji:robot", "LLM explains", sub="design, gemma3:4b",
                   layout="left", icon_h=12.0)
    q = f.quote(5, 30.0, 48, ["“…the safety margin is 1.6988, which is less",
                              "than the required safety factor of 1.5.”"], size=6.5, role="err",
                source=SENT, desc="wrong comparison written by the LLM (design demo, 30/10/2026)")
    f.flow([llm0.anchor("s"), (llm0.cx, q.y)])
    f.icon("fluent-emoji-flat:warning", 5.5, q.y + q.h + 3.2, 5.0)
    f.text(12.0, q.y + q.h + 4.6, "shown to the user", 7, color=ROLE["err"][0], tag="err")
    f.text(12.0, q.y + q.h + 7.6, "old checks had no comparison rule", 6.5, color="#444444", weight="normal")
    f.math(29.0, q.y + q.h + 13.6, r"1.6988 > 1.5\ \Rightarrow\ \text{meets the factor}", size=8.0,
           source=SENT, desc="Python line of the same run: margin 1.699 (required 1.5) -> MEETS")

    # 2 LLM + Python checks -------------------------------------------------------------------------------------------
    f.region(62, 2, 111, 59, "py", 2, "LLM + Python checks")
    llm = f.block(65, 12.0, 22, 21.0, "llm", "fluent-emoji:robot", "LLM", sub="explains", layout="top",
                  icon_h=11.0)
    gr = f.container(92, 10.5, 49, 25.5, "py", "fluent-emoji-flat:shield", "Guardrail", sub_lines=["4 checks"],
                     logo="logos:python", left_w=16.5, icon_h=9.0)
    rules = [("fluent-emoji-flat:input-numbers", "Numbers ↔ data"), ("fluent-emoji-flat:label", "Quantity names"),
             ("fluent-emoji-flat:chequered-flag", "Safe / not safe"), ("fluent-emoji-flat:balance-scale", "Comparisons")]
    for k, (ic, txt) in enumerate(rules):
        f.tag(108.5, 12.0 + k * 5.95, 31.0, 5.0, "py", ic, txt, size=7.0)
    f.flow([llm.anchor("e"), (gr.x, llm.cy)])
    ok = f.block(147, 10.5, 23, 11.0, "data", "fluent-emoji-flat:speech-balloon", "LLM text", layout="left",
                 icon_h=6.0)
    pb = f.block(147, 25.0, 23, 13.0, "py", "fluent-emoji-flat:page-facing-up", "Python text",
                 sub="after 2nd fail", layout="top", icon_h=5.0)
    y_ok = ok.cy
    f.flow([(gr.x + gr.w, y_ok), ok.anchor("w")])
    f.mark(144.0, y_ok - 3.0, 3.0, True)
    f.flow([(gr.x + gr.w, pb.cy), pb.anchor("w")])
    f.mark(144.0, pb.cy - 3.0, 3.0, False)
    f.retry((gr.x + 9.0, gr.y + gr.h), (llm.cx, llm.y + llm.h), bend=(0.0, 7.0), label="retry once",
            label_at=(80.0, 40.2))
    f.code(65, 44.0, 105.0, [log[0], log[1], "    " + log[2].lstrip(), log[3]], kind="text", size=6.2, role="py",
           title="agent log, request A13, gemma3:4b", source=RUN, desc="guardrail log of request A13",
           real_kind="code")

    # strip: explanation sources (Task 7) + comparison rule counts (Task 3) ---------------------------------------
    y0, h = 64.0, 19.5
    f.rect(2, y0, 171, h, "#FFFFFF", "#444444", 0.5, r=1.8, tag="strip")
    f.text(4.0, y0 + 3.4, "Explanation shown, 69 requests", 7.5, tag="strip")
    keys = [("LLM, first try", ROLE["data"][0]), ("after retry", ROLE["llm"][0]), ("Python text", ROLE["py"][0])]
    kx = 4.0
    for lab, col in keys:
        f.rect(kx, y0 + 6.0, 2.6, 2.6, col, tag="strip")
        kx += 3.6
        kx += f.text(kx, y0 + 7.3, lab, 6.5, color="#444444", weight="normal", tag="strip") + 3.0
    data = [("gemma3:4b", (54, 5, 10)), ("gpt-oss-120b", (50, 4, 15))]
    for r, (model, (a, b, c)) in enumerate(data):
        yc = y0 + 11.6 + r * 4.6
        f.text(4.0, yc, model, 6.5, color="#444444", weight="normal", tag="strip")
        bx, bw, tot = 23.0, 58.0, a + b + c
        x = bx
        for n, (_, col) in zip((a, b, c), keys):
            w = bw * n / tot
            f.rect(x, yc - 1.6, w, 3.2, col, tag="strip")
            f.text(x + w / 2, yc, str(n), 6.5, color="#FFFFFF", anchor="middle", tag="strip")
            x += w
    f.real("count", "explanation shown: LLM first try / after retry / Python text, two LLMs", [TABLES])

    tx = 90.0
    f.rect(tx - 2.7, y0 + 1.5, 0.15, h - 3.0, "#444444", tag="strip")
    f.text(tx, y0 + 3.4, "Comparison rule, Task 3", 7.5, tag="strip")
    cols = [tx + 48.0, tx + 66.0]
    f.text(cols[0], y0 + 7.3, "wrong caught", 6.5, color="#444444", weight="normal", anchor="middle", tag="strip")
    f.text(cols[1], y0 + 7.3, "false alarms", 6.5, color="#444444", weight="normal", anchor="middle", tag="strip")
    rows = [("hand-written, 44 sentences", "22/22", "0/22"),
            ("demo logs, 50 comparisons", "1/1", "0"),
            ("design texts, 32 comparisons", "0 wrong", "0")]
    for r, (lab, c1, c2) in enumerate(rows):
        yc = y0 + 11.0 + r * 3.4
        f.text(tx, yc, lab, 6.5, weight="normal", tag="strip")
        f.text(cols[0], yc, c1, 6.5, anchor="middle", tag="strip", weight="normal" if "wrong" in c1 else "bold")
        f.text(cols[1], yc, c2, 6.5, anchor="middle", tag="strip")
    f.real("count", "comparison rule: wrong sentences caught / false alarms", [REP3])
    f.save()


if __name__ == "__main__":
    main()
