"""
F1 overview (figures_v3).
Question: how does CompositeAgent turn a request written in words into a checked answer?

Real content and sources:
- request: README.md (design example) = docs/figures/src/data/f1_read.json "request"
- JSON: raw output of gemma3:4b for that request (excerpt: keys with value 0 or empty left out), written by
  data_f1_read.py with design.parse_design -> docs/figures/src/data/f1_read.json "raw"
- answer: optimum of that request, docs/figures/src/data/laminate_buckling.json "optimum" (notation, n_plies = 24,
  design_search_status "optimal", lambda_16x16 = 1.69798 -> 1.70); same result in
  deliverables/autorun_20261209/final/demo_design.txt line 23
- ABD relation: python/optimization/clt.py (abd_matrices) (A, B, D matrices of the laminate)
- strip: names not in the database, 13 questions x 3 runs, gemma3:4b: 12/39 before (rag.py at eb05e41, the LLM alone
  decides) and 39/39 after (Python name gate): deliverables/autorun_20261209/02_rag_no_guess.md line 108,
  rag_no_guess/before.jsonl, rag_no_guess/after.jsonl
"""
import json
import os

from schem import Fig, ROLE, rel

SRC = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(SRC, "data")


def main():
    with open(os.path.join(D, "f1_read.json"), encoding="utf-8") as f:
        read = json.load(f)
    with open(os.path.join(D, "laminate_buckling.json"), encoding="utf-8") as f:
        lam = json.load(f)["optimum"]
    raw = read["raw"]
    assert raw["loads"] == [{"name": "Nxy", "value": 40, "unit": "kN/m"}] and raw["objective_words"] == "lightest"
    assert lam["n_plies"] == 24 and lam["design_search_status"] == "optimal"

    f = Fig("F1", 85.0, "How does CompositeAgent turn a request written in words into a checked answer?",
            out_name="F1_overview")

    # legend (top right, outside the stage regions)
    f.legend_arrows(121.5, 6.0, ["stage", "flow"], ["next stage", "data flow"], step=5.0)
    f.legend_arrows(121.5, 12.5, ["tool:mech", "retry"], ["tool call", "retry"], step=5.0)

    # 1 Request ------------------------------------------------------------------------------------------------
    f.region(2, 2, 112, 15, "llm", 1, "Request")
    f.icon("fluent-emoji-flat:technologist", 5.0, 8.6, 7.6)
    f.quote(14.0, 9.4, 81.0, [f"“{read['request']}”"], size=7.0, role="llm",
            source=rel(os.path.join(D, "f1_read.json")), desc="design request (README example)")
    f.text(98.0, 12.1, "plain English", 7, color="#444444", weight="normal", italic=True)
    f.stage_arrow(26.0, 17.0, 23.0, vertical=True)

    # 2 Understand ---------------------------------------------------------------------------------------------
    f.region(2, 23, 50, 50, "py", 2, "Understand")
    rt = f.block(5, 31, 20, 21, "py", "fluent-emoji-flat:shuffle-tracks-button", "Router", sub="Python rules",
                 layout="top", icon_h=9, logo="logos:python")
    llm = f.block(28, 31, 21, 21, "llm", "fluent-emoji:robot", "LLM reads", layout="top", icon_h=16)
    f.flow([rt.anchor("e"), llm.anchor("w")])
    js = [f'{{"material_name": "{raw["material_name"]}",',
          f' "loads": [{{"name": "{raw["loads"][0]["name"]}",',
          f'   "value": {raw["loads"][0]["value"]}, "unit": "{raw["loads"][0]["unit"]}"}}],',
          f' "objective_words": "{raw["objective_words"]}",',
          f' "shear_direction": "{raw["shear_direction"]}"}}']
    jb = f.code(5.0, 55.5, 44.0, js, kind="json", size=6.2, role="llm",
                source=rel(os.path.join(D, "f1_read.json")), desc="JSON written by gemma3:4b (excerpt)")
    f.flow([llm.anchor("s"), (llm.cx, jb.y)])
    f.stage_arrow(52.0, 48.0, 58.0)

    # 3 Compute ------------------------------------------------------------------------------------------------
    f.region(58, 23, 56, 50, "mech", 3, "Compute")
    ds = f.block(61, 31, 23.5, 14.5, "mech", "fluent-emoji-flat:magnifying-glass-tilted-right", "Design search",
                 sub="exact / GA", layout="top", icon_h=6.5, fill="tint")
    clt = f.block(87.5, 31, 23.5, 14.5, "mech", "fluent-emoji-flat:abacus", "CLT", sub="strength", layout="top",
                  icon_h=6.5, logo="skill-icons:matlab-light")
    f.tool([ds.anchor("e"), clt.anchor("w")], "mech")
    f.block(61, 48.5, 23.5, 14.5, "mech", "fluent-emoji-flat:triangular-ruler", "FSDT plate", sub="CS-DSG3 FEM",
            layout="top", icon_h=6.5)
    f.block(87.5, 48.5, 23.5, 14.5, "data", "fluent-emoji-flat:card-file-box", "Material data", sub="RAG + RF",
            layout="top", icon_h=6.5)
    f.math(86.0, 68.0, r"\begin{bmatrix}\mathbf{N}\\ \mathbf{M}\end{bmatrix}=\begin{bmatrix}\mathbf{A}&\mathbf{B}\\ "
                       r"\mathbf{B}&\mathbf{D}\end{bmatrix}\begin{bmatrix}\boldsymbol{\varepsilon}^{0}\\ "
                       r"\boldsymbol{\kappa}\end{bmatrix}", size=8.6, source="python/optimization/clt.py",
           desc="laminate stiffness relation (ABD)")
    f.stage_arrow(114.0, 48.0, 120.0)

    # 4 Verify & explain ---------------------------------------------------------------------------------------
    f.region(120, 23, 53, 50, "py", 4, "Verify & explain")
    ex = f.block(123, 31, 22, 14.5, "llm", "fluent-emoji:robot", "LLM explains", layout="top", icon_h=8)
    gd = f.block(148, 31, 22, 14.5, "py", "fluent-emoji-flat:shield", "Guardrail", layout="top", icon_h=8,
                 logo="logos:python")
    f.flow([ex.anchor("e"), gd.anchor("w")])
    f.retry(gd.anchor("s", 0.25), ex.anchor("s", 0.75), (0, 7.0), label="retry")
    ans = f.block(123, 53.5, 47, 17, "py", "fluent-emoji-flat:page-facing-up", "Answer",
                  sub_lines=["24 plies", "proven optimum"], layout="left", icon_h=8)
    f.flow([gd.anchor("s", 0.75), (gd.anchor("s", 0.75)[0], ans.y)])
    f.mark(gd.anchor("s", 0.75)[0] + 3.6, 49.6, 3.8, True)
    angles = [int(a) for a in lam["angles_full_ply1_first"]]
    f.laminate(153.5, 55.6, 14.4, 8.6, angles, source=rel(os.path.join(D, "laminate_buckling.json")))
    f.text(160.7, 67.6, f"λ = {lam['lambda_16x16']:.2f}", 7, weight="normal", anchor="middle")

    # comparison strip -----------------------------------------------------------------------------------------
    y0, h = 75.6, 7.4
    f.rect(2, y0, 171, h, "#FFFFFF", "#444444", 0.5, r=1.8, tag="strip")
    yc = y0 + h / 2
    f.text(4.0, yc - 1.25, "Unknown material names", 7.5, tag="strip")
    f.text(4.0, yc + 1.75, "13 × 3 answers, gemma3:4b", 6.5, color="#444444", weight="normal", tag="strip")
    for x, ok, lab, n in ((39.0, False, "LLM alone", 12), (99.5, True, "LLM + Python checks", 39)):
        f.mark(x + 2.0, yc, 4.2, ok)
        w = f.text(x + 5.0, yc, lab, 7, color=ROLE["data" if ok else "err"][0], tag="pass" if ok else "err")
        bx = x + 5.0 + w + 2.0 if ok else x + 22.0
        bw = 28.0
        f.rect(bx, yc - 1.6, bw * n / 39, 3.2, ROLE["data"][0], tag="pass")
        if n < 39:
            f.rect(bx + bw * n / 39, yc - 1.6, bw * (39 - n) / 39, 3.2, ROLE["err"][0], tag="err")
        f.text(bx + bw + 1.5, yc, f"{n}/39", 7, tag="strip")
    f.real("count", "names not in the database answered without a number: 12/39 before, 39/39 after (gemma3:4b)",
           ["deliverables/autorun_20261209/02_rag_no_guess.md", "deliverables/autorun_20261209/rag_no_guess/before.jsonl",
            "deliverables/autorun_20261209/rag_no_guess/after.jsonl"])
    f.save()


if __name__ == "__main__":
    main()
