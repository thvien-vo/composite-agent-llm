"""Viec 5: top-3 of the near-name suggestion (embedding search + name bonus) for questions that name a material that
is not in the data. Run with COMPOSITE_DATA=v1 or v2 (Ollama nomic-embed-text; keyword search if it is not running).
    python tests/opt_modes/rag_near_name.py > deliverables/opt_modes/rag_near_name/<before|after>_<v1|v2>.txt"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "python"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import dataset  # noqa: E402
import rag  # noqa: E402

QUESTIONS = ["What is the Young's modulus E1 of T3000/5208?",
             "What is the tensile strength Xt of AS4/8552-1?",
             "Mô-đun đàn hồi E1 của AS4/8552-1 là bao nhiêu?"]

if __name__ == "__main__":
    print(f"data {'v2' if dataset.V2 else 'v1'}")
    for q in QUESTIONS:
        print(f"\nQ: {q}")
        print(f"   name written in the question: {rag.asked_name(q)}; exact materials: {rag.exact_materials(q)}")
        for i, h in enumerate(rag.search(q, 3), 1):
            print(f"   {i}. {h['material'][:60]:60} score {h['score']:.3f} = similarity {h['cosine']:.3f} "
                  f"+ name {h['boost']:.2f} ({h['mode']})")
