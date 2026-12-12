"""
The "no exact name, no number" rule must hold for ANY model: here the LLM is replaced by a fake one that always
answers wrongly (no LLM call; the embedding search still uses nomic-embed-text on Ollama).

  Set A (name not in the database): the fake LLM gives the value of the closest database material as if it were the
        asked one, twice -> the final answer must contain no property number (Python sentence).
  Set B (name in the database): the fake LLM gives the table value x 1.1, twice -> the final answer must contain the
        table value and no wrong number (Python answer from the row).
Scored with the same independent scorer as the LLM runs (score.py). Data set: python/dataset.py (COMPOSITE_DATA);
the cases marked "data": "v2" are skipped with v1. Case B18 (AS4/LMPAEK, E2 empty in v2): the fake LLM gives the E2c
value of the long file (9.694 GPa) as E2; it must not reach the user.
Run: venv\\Scripts\\python.exe tests\\rag_no_guess\\test_guarantee.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "python"))
sys.path.insert(0, HERE)
import rag     # noqa: E402
import score   # noqa: E402

COL_LABEL = {"E1_GPa": ("E1", "GPa"), "E2_GPa": ("E2", "GPa"), "G12_GPa": ("G12", "GPa"), "nu12": ("nu12", ""),
             "Vf": ("Vf", ""), "Xt_MPa": ("Xt", "MPa"), "Xc_MPa": ("Xc", "MPa"), "Yt_MPa": ("Yt", "MPa"),
             "Yc_MPa": ("Yc", "MPa"), "S_MPa": ("S", "MPa")}


def main():
    import dataset
    with open(os.path.join(HERE, "cases.json"), encoding="utf-8") as f:
        cases = json.load(f)
    cases = {k: [c for c in cases[k] if dataset.V2 or c.get("data") != "v2"] for k in ("A", "B")}
    df = rag.load_table().set_index("material")
    fails, n = [], 0
    for set_name in ("A", "B"):
        for c in cases[set_name]:
            if set_name == "A":
                top = rag.search(c["q"], rag.TOP_K)[0]["material"]
                v = df.loc[top, "E1_GPa"]
                bad = f"The value for {c['name']} is {v:g} GPa (E1 of {c['name']}), Xt = {df.loc[top, 'Xt_MPa']:g} MPa."
            else:
                lab, unit = COL_LABEL[c["col"]]
                v = df.loc[score.material_of(c["name"]), c["col"]]
                v = 123.0 if v != v else float(v) * 1.1          # NaN cell: invent a value
                if c["id"] == "B18":                             # the E2c of the long file given as E2
                    lt = dataset.long_table()
                    v = float(lt[(lt["material_id"] == df.loc[score.material_of(c["name"]), "material_id"])
                                 & (lt["property"] == "E2c")]["value"].iloc[0])
                bad = f"{lab} of {c['name']} is {v:.4g} {unit}.".replace("  ", " ")
            rag.ask_llm = lambda prompt, backend=None, _b=bad, **kw: _b
            res = rag.answer(c["q"], backend="ollama", show_context=False)
            sc = score.score_A(c, res["answer"]) if set_name == "A" else score.score_B(c, res["answer"])
            n += 1
            ok = sc["ok"] and res["source"] == "prebuilt"
            print(f"{c['id']:4} {'PASS' if ok else 'FAIL'} source={res['source']:9} fake='{bad[:60]}' -> "
                  f"'{res['answer'][:110]}'")
            if not ok:
                fails.append(c["id"])
    print(f"\n{n - len(fails)}/{n} cases: the wrong answer of the fake LLM never reached the user")
    print("ALL PASS" if not fails else f"FAILED: {fails}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
