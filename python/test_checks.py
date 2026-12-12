"""
test_checks.py - tests of the deterministic checks in llm.build_problem (no LLM call).
For every benchmark problem (28 old + 16 new) three fake LLM answers are built from the known answer:
  perfect   : what a perfect LLM would write                -> must give the right input (or refuse if expected)
  no_loads  : the LLM forgot every load                     -> must recover the loads from the text, or refuse
  misplaced : the LLM put each load in the wrong slot       -> must recover, or refuse
A wrong result without an error ("silent") is never allowed.
Run:  python test_checks.py
"""
import sys

import llm
from benchmark_llm import NEW, SETS, compare

ROT = {"Nx": "Ny", "Ny": "Nxy", "Nxy": "Nx", "Mx": "My", "My": "Mxy", "Mxy": "Mx"}


def fake_raw(exp, loads_mode, text):
    t = exp["thickness"]
    same = all(abs(x - t[0]) < 1e-15 for x in t)
    total = same and any(w in text.lower() for w in llm.TOTAL_WORDS)  # the text gives only the total
    loads = [{"name": k, "value": v, "unit": "N/m" if k.startswith("N") else "N*m/m"}
             for k, v in exp["loads"].items() if v != 0]
    if loads_mode == "no_loads":
        loads = []
    elif loads_mode == "misplaced":
        loads = [dict(q, name=ROT[q["name"]]) for q in loads]
    return {"fibre_words": "", "material_name": "", "material": exp["material"],
            "layup": "/".join(f"{a:g}" for a in exp["angles"]),
            "ply_thickness": {"value": t[0] if same and not total else 0, "unit": "m"},
            "total_thickness": {"value": sum(t) if total else 0, "unit": "m"},
            "ply_thickness_list": [] if same else [{"value": x, "unit": "m"} for x in t], "loads": loads}


def bare_lengths(raw, as_string):
    """Lengths as a bare number in mm or a string "x mm" (a provider that does not enforce the JSON schema)."""
    def one(q):
        v = q["value"] * 1e3
        return (f"{v:g} mm" if as_string else v) if v else 0
    raw = dict(raw)
    for k in ("ply_thickness", "total_thickness"):
        raw[k] = one(raw[k])
    raw["ply_thickness_list"] = [one(q) for q in raw["ply_thickness_list"]]
    return raw


def json_retry():
    """parse_input: an answer that is not valid JSON (seen with gpt-oss-120b through the Hugging Face router,
    12/12/2026: the object broke off into whitespace up to the token limit) is asked again once, as in design.py;
    without the JSON schema (the cut replies came under the schema); twice -> a clear error. Fake LLM, no call.
    Returns the number of problems."""
    import json as _json
    name, text, exp = SETS["old28"][0]
    good = _json.dumps(fake_raw(exp, "perfect", text))
    cut = '{\n  "fibre_words": "",\n  "material": "CFRP",\n  "ply_thickness":' + " " * 3000
    real, bad = llm.ask_llm, 0
    try:
        replies, schemas = iter([cut, good]), []
        llm.ask_llm = lambda *a, **k: schemas.append(k.get("json_schema")) or next(replies)
        problem = llm.parse_input(text)
        if not compare(exp, problem)[0] or "invalid_json" not in llm.LAST_PARSE["attempts"][0]:
            bad += 1
            print("[json_retry] cut JSON then valid JSON: not read correctly")
        if not (schemas[0] is llm.EXTRACT_SCHEMA and schemas[1] is None):
            bad += 1
            print("[json_retry] the second request must be sent without the JSON schema")
        replies = iter([cut, "no json here"])
        llm.ask_llm = lambda *a, **k: next(replies)
        try:
            llm.parse_input(text)
            bad += 1
            print("[json_retry] invalid JSON twice: not refused")
        except ValueError as e:
            if "valid JSON twice" not in str(e):
                bad += 1
                print(f"[json_retry] invalid JSON twice: unclear error {e}")
    finally:
        llm.ask_llm = real
    print("json_retry  cut JSON asked again once, without the schema; twice -> error"
          + ("" if not bad else f": {bad} PROBLEMS"))
    return bad


def main():
    cases = SETS["old28"] + NEW
    bad = 0
    tally = {}
    for mode in ("perfect", "no_loads", "misplaced", "lengths_as_strings", "lengths_as_numbers"):
        for name, text, exp in cases:
            if mode in ("no_loads", "misplaced") and not any(exp["loads"].values()) and not exp.get("refuse"):
                continue
            raw = fake_raw(exp, mode, text)
            if mode.startswith("lengths_"):
                raw = bare_lengths(raw, mode == "lengths_as_strings")
            try:
                problem, warns = llm.build_problem(raw, text)
                err = None
            except ValueError as e:
                problem, err = None, str(e)
            if exp.get("refuse"):
                outcome = "refused (correct)" if problem is None else "NOT refused"
                ok = problem is None
            elif problem is None:
                outcome = "refused"
                ok = mode not in ("perfect", "lengths_as_strings")  # refusing: only when the LLM answer was bad
            else:
                good = compare(exp, problem)[0]
                outcome = "correct" if good else "SILENT WRONG"
                ok = good
            tally[(mode, outcome)] = tally.get((mode, outcome), 0) + 1
            if not ok:
                bad += 1
                print(f"[{mode:9}] {name}: {outcome}" + (f" - {err}" if err else
                      f" - got {problem.loads.model_dump()} row={problem.material_name!r}"))
    for (mode, outcome), k in sorted(tally.items()):
        print(f"{mode:10} {outcome:20} {k}")
    bad += json_retry()
    print("ALL PASS" if bad == 0 else f"{bad} PROBLEMS")
    return bad


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(1 if main() else 0)
