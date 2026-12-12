r"""
snapshot.py - write the deterministic outputs of the material look-up and of the RAG helpers to one JSON file, so
that two code trees (or two data sets) can be compared line by line.

  venv\Scripts\python.exe tests\data_switch\snapshot.py <python folder> <out.json> [--no-embed]

<python folder> is the python/ folder of the code tree to import (e.g. a worktree of main). Run it once on main
before the data switch and once on the new branch with COMPOSITE_DATA=v1: the two files must be identical.
Uses only functions that exist on both sides (materials.resolve, materials.ply_properties, rag.* helpers,
optimization.material.get_material). The embedding search (rag.search) needs Ollama with nomic-embed-text;
--no-embed skips it. No LLM is called.
"""
import json
import os
import sys
import types


def main():
    pydir, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    embed = "--no-embed" not in sys.argv
    sys.path.insert(0, pydir)
    os.chdir(pydir)
    import materials
    import rag

    snap = {}

    # 1. name look-up (texts of materials.py's own self-test and of the demos, plus new names)
    pairs = [("IM7/8552", "IM7/8552 laminate"), ("Hexcel 8552 / IM7", "Hexcel 8552 / IM7 prepreg"),
             ("IM7", "IM7 carbon/epoxy"), ("T800S/3900-2", "T800S/3900-2 carbon/epoxy"),
             ("", "Cytec Cycom 5250-5 / T650 unitape"), ("T40-800/5215", "T40-800/5215 laminate"),
             ("AS4/3501-6", "AS4/3501-6, 6 plies"), ("Kevlar 49/epoxy", "Kevlar 49/epoxy laminate"),
             ("Kevlar/epoxy", "Kevlar/epoxy [0/90]s"), ("E-glass/epoxy", "E-glass/epoxy [0/90/0]"),
             ("S2-glass/epoxy", "S2-glass/epoxy"), ("S2-glass/BT250E-6", "S2-glass/BT250E-6, [0/90/0]"),
             ("IM7/8552", "IM8/8552 typo"), ("", "Carbon/epoxy laminate [0/45/-45/90]s"),
             ("T300/5208", "T300/5208 laminate [0/45/-45/90]s, 0.125 mm plies, Nx = 100 N/mm."),
             ("IM7/8552", "Design the lightest IM7/8552 laminate for a shear load Nxy = 40 kN/m."),
             ("AS4/8552", "AS4/8552 [0/90]s"), ("T700GC/TC1225", "T700GC/TC1225 [0/90]s"),
             ("T650/5250-5", "T650/5250-5 [0/90]s"), ("AS4/E7K8", "AS4/E7K8 [0/90]s"),
             ("T700G/2510", "T700G/2510 [0/90]s"), ("M46JB/2511", "M46JB/2511 [0/90]s"),
             ("AS4/LMPAEK", "AS4/LMPAEK [0/90]s"), ("IM6/APC-2", "IM6/APC-2 [0/90]s"),
             ("T300/976", "T300/976 [0/90]s"), ("", "T300 carbon/epoxy [0/90]s")]
    snap["resolve"] = [[nm, tx, list(materials.resolve(nm, tx))] for nm, tx in pairs]

    # 2. ply properties of every row (names of the table in use)
    props = {}
    for name in materials.table()["material"]:
        try:
            p, src, warn = materials.ply_properties(types.SimpleNamespace(material_name=name, material="CFRP"))
            props[name] = {"props": p, "source": src, "warnings": warn}
        except Exception as e:
            props[name] = {"error": f"{type(e).__name__}: {e}"}
    snap["ply_properties"] = props
    from optimization.material import get_material
    gm = {}
    for name in ["IM7/8552", "T300/5208", "AS4/8552", "T650/5250-5", "T40-800/5215", "Unobtainium/9999"]:
        try:
            m = get_material(name, verbose=False)
            gm[name] = m.to_dict()
        except Exception as e:
            gm[name] = {"error": f"{type(e).__name__}: {e}"}
    snap["get_material"] = gm

    # 3. RAG helpers (no LLM)
    df = rag.load_table()
    snap["row_to_text"] = [rag.row_to_text(r) for _, r in df.iterrows()]
    with open(os.path.join(os.path.dirname(pydir), "tests", "rag_no_guess", "cases.json"),
              encoding="utf-8") as f:
        cases = json.load(f)
    qs = [c["q"] for c in cases["A"] + cases["B"] if c.get("data") != "v2"]   # the questions of both code trees
    qs += ["Which material has the highest tensile strength?", "Which NCAMP material has the lowest E2?",
           "Which carbon fibre material has the highest S?", "Compare Xt of IM7/8552 and AS4/8552.",
           "What is the fibre volume fraction of IM7/8552?", "What is S of T650/5250-5?",
           "What is nu12 of T40-800/5215?", "Độ bền cắt S của AS4/8552 là bao nhiêu?"]
    rq = {}
    for q in qs:
        exact = rag.exact_materials(q)
        hits = [{"material": m, "score": 0.0, "cosine": 0.0, "boost": 1.0, "mode": "exact name",
                 "text": rag.row_to_text(df.set_index("material").loc[m].to_dict() | {"material": m})} for m in exact]
        rk = rag.ranking_block(q)
        fact = rag.fact_line(q, hits)
        rq[q] = {"exact": exact, "asked_name": rag.asked_name(q), "property": rag.detect_property(q),
                 "ranking": list(rk), "fact": list(fact) if fact else None,
                 "name_boost": {m: rag.name_boost(q, m) for m in df["material"]},
                 "prebuilt": rag.prebuilt_answer(q, hits or [{"material": m} for m in df["material"][:3]],
                                                 rk[0], fact, exact)}
    snap["rag_questions"] = rq
    answers = ["E1 of T300/5208 is 181 GPa (source: Tsai & Hahn (1980)).",
               "The database does not contain T3000/5208; T300/5208 has E1 = 181 GPa.",
               "IM7/8552 has Xt = 2212 MPa (NCAMP NCP-RP-2009-028 Rev B, p.37).",
               "S of AS4/8552 is 91.6 MPa; IM7/8552 has 91.1 MPa."]
    snap["property_number_issues"] = [[a, rag.property_number_issues(a, "q", v)]
                                      for a in answers for v in ([], ["T300/5208"], ["IM7/8552"], ["AS4/8552"])]
    snap["check_citations"] = [[a, rag.check_citations(a, ["IM7/8552"])] for a in answers]

    # 4. embedding search scores (the stored index of the data set in use)
    if embed:
        snap["search"] = {q: [{k: (round(h[k], 6) if isinstance(h[k], float) else h[k])
                               for k in ("material", "score", "cosine", "boost", "mode")} for h in rag.search(q, 5)]
                          for q in qs}
    with open(out, "w", encoding="utf-8") as f:
        json.dump(snap, f, indent=1, ensure_ascii=False, default=str)
    print(f"snapshot written: {out} ({len(props)} materials, {len(qs)} questions, embed={embed})")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
