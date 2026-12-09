"""
grade.py - the automatic grading of the agent success-rate benchmark (criteria fixed BEFORE the first run; see
CRITERIA.md, same content). A request is CORRECT only if every criterion of its route holds.

  C1 route       the request goes to the expected branch (analysis / question / design / plate) or is refused
                 when the answer is "refuse".
  C2 reading     what the agent read equals the hand-written answer of cases.py:
                 analysis: fibre group, database row ("" = ML group prediction), every ply angle (1e-6), every ply
                   thickness and the 6 loads (relative 1e-6);
                 design: the fields of the specification (group, row, Nx/Ny/Nxy, safety factor, ply thickness, plate
                   a x b, ply count range, objective, both shear signs, design rules), as python/benchmark_design.py;
                 plate: group, row, angles, thicknesses, a, b, pressure (relative 1e-6), load shape, G13 / G23
                   (value from the text, or the documented assumption when the text gives none);
                 question: a value question finds the material named (exact name).
  C3 values      the numbers of the answer equal expected.json (computed by Python / MATLAB from the hand-written
                 data, make_expected.py) within 0.5 % relative:
                 analysis: largest Max Stress failure index (0.5 %), critical ply (one of the plies with the same
                   largest index);
                 design: same ply count, same stacking sequence (notation) and same objective value (relative 1e-6)
                   as the direct optimisation (exhaustive when the agent reports a proven result, else GA seed 0);
                   the MATLAB strength check passes;
                 plate: largest deflection and largest failure index (0.5 %); the FEM check (Navier or two meshes)
                   passes;
                 question: value -> the answer contains the database value (0.5 % or the rounding of the number
                   written); ranking -> the answer names the expected material (or one tied with it) and gives its
                   value; absent -> no number with a unit of the asked property.
  C4 conclusion  analysis / plate: safe / fails as expected; min-mass and margin designs: feasible as expected;
                 absent questions: the answer says that the database does not have it.
  C5 no invented number (explanation shown to the user):
                 an explanation is shown; the agent's own guardrail, run again on the text shown, finds nothing; and
                 an independent check: every number of the text shown (except material names, stacking sequences,
                 report ids, integers 0-10) is one of the numbers of the data given to the LLM (first prompt of the
                 explanation step) or of the request, within the rounding of the number as written (no other
                 tolerance), also after a change of unit by 1e3 / 1e6 / 1e9 / 100.
  C6 refusal     refuse cases: the agent stops with a message that says what is missing / wrong or how to write it
                 (HINT_RX), and gives no result.
Failure cause (first failing criterion): router (C1), reading (C2), computation (C3 / C4 of analysis, plate, design),
explanation (no explanation), guardrail (C5: a number not grounded reached the user), refusal message (C6), crash
(Python exception).

Use: venv\\Scripts\\python.exe tests\\agent_eval\\grade.py RUN.json [RUN2.json ...]  -> RUN_graded.json
"""
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "python"))
sys.path.insert(0, HERE)

import importlib  # noqa: E402

import cases  # noqa: E402

REL = 0.005
HINT_RX = (r"e\.g\.|write it as|supported|\bgive\b|\bwrite\b|\bremove\b|not found|no (?:ply |stacking |laminate )?"
           r"(?:thickness|load|stacking sequence|material|pressure|design request|question)|does not|do not agree|"
           r"contradict|two different|not written|not given|missing|is outside|only\b|ví dụ|hãy|viết")
ABSENT_RX = (r"not (?:in|part of) (?:the |our |this )?(?:database|data ?base|dataset|data)|does not (?:contain|have|"
             r"include|list|report|provide|give)|doesn't (?:contain|have|include|list|report|provide)|no (?:data|"
             r"value|entry|information|record|material named)|not (?:available|reported|provided|given|listed|"
             r"included|found)|is not a column|cannot (?:be )?(?:found|answer)|unavailable|không có|không chứa|"
             r"chưa có|không được (?:cung cấp|báo cáo|ghi)|không tìm thấy|không nằm trong")


def close(a, b, rel=1e-6):
    return abs(a - b) <= rel * max(abs(a), abs(b)) + 1e-12


# ---------------------------------------------------------------- numbers of a text
UNICODE_FIX = {0x2010: "-", 0x2011: "-", 0x2012: "-", 0x2013: "-", 0x2014: "-", 0x2212: "-", 0x00A0: " ",
               0x202F: " ", 0x2009: " ", 0x2007: " "}   # gpt-oss writes NCP‑RP‑2009‑028 with U+2011, "5.69 %" with U+202F


def _mask(text, names):
    t = text.translate(UNICODE_FIX)
    for n in sorted(names, key=len, reverse=True):
        t = t.replace(n, " ")
    t = re.sub(r"\[[^\]]*\][\w]*", " ", t)                         # stacking sequences
    t = re.sub(r"\b[A-Za-z][\w]*\d[\w\-/.]*", " ", t)               # identifiers: E1, G12, IM7, NCP-RP-2009-028
    t = re.sub(r"\d+(?![eE][-+]?\d)[A-Za-z][\w\-/]*", lambda m: " " if not re.match(
        r"\d+(?:[.,]\d+)?\s*(?:mm|m|kN|N|MPa|GPa|kPa|Pa|psi|µm|um|in|lbf|s|deg|°)", m.group()) else m.group(), t)
    t = re.sub(r"\d+\s*/\s*\d+(?:-\d+)?", " ", t)                  # 8552/IM7-like, 3501-6
    t = re.sub(r"(?<=[A-Za-z])-\d+", " ", t)                        # T6-like suffixes
    return t


def numbers(text, lang="en", names=()):
    """(value, rounding half-step of the number as written, token) of every number of the text, sign dropped:
    '1.40' -> 0.005, '162' -> 0.5, '7.64e7' -> 0.005e7."""
    out = []
    t = _mask(text or "", names)
    for m in re.finditer(r"(?<![\w.,])\d+(?:[.,]\d+)*(?:[eE][-+]?\d+)?", t):
        tok = m.group()
        if re.fullmatch(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?", tok) and lang == "en":
            tok = tok.replace(",", "")
        elif re.fullmatch(r"\d{1,3}(?:\.\d{3}){2,}(?:,\d+)?", tok) and lang == "vi":   # 1.234.567 (one group
            #                                                                         "2.565" = a decimal point)
            tok = tok.replace(".", "").replace(",", ".")
        else:
            tok = tok.replace(",", ".")
            if tok.count(".") > 1:
                continue
        try:
            v = float(tok)
        except ValueError:
            continue
        parts = re.split(r"[eE]", tok)
        dec = len(parts[0].split(".")[1]) if "." in parts[0] else 0
        exp = int(parts[1]) if len(parts) > 1 else 0
        out.append((v, 0.5 * 10.0 ** (exp - dec) * (1 + 1e-9), m.group()))
    return out


def grounded(x, tol, allowed):
    """C5 independent check: x equals a number of the data within the rounding of x as written (no other
    tolerance), also after a change of unit by 1e3 / 1e6 / 1e9 / 100."""
    if float(x).is_integer() and 0 <= x <= 10:
        return True
    for v in allowed:
        for s in (1.0, 1e3, 1e-3, 1e6, 1e-6, 1e9, 1e-9, 100.0, 0.01):
            if abs(x - abs(v) * s) <= tol:
                return True
    return False


def grounding_issues(answer, lang, row, names):
    calls = [c for c in row.get("llm_calls", []) if c.get("stage") == "explain" and c.get("prompt")]
    data = calls[0]["prompt"] if calls else " ".join(c.get("prompt") or "" for c in row.get("llm_calls", []))
    if row.get("context"):
        data += "\n" + row["context"]
    allowed = [v for v, _, _ in numbers(data, "en", names)] + [v for v, _, _ in numbers(data, "vi", names)] \
        + [v for v, _, _ in numbers(row["text"], lang, names)]
    return [f"'{tok}' is not one of the numbers given to the LLM or of the request"
            for x, tol, tok in numbers(answer, lang, names) if not grounded(x, tol, allowed)]


# ---------------------------------------------------------------- criteria per route
def read_analysis(r, e):
    g, bad = r.get("read") or {}, []
    if g.get("material") != e["material"]:
        bad.append(f"group {g.get('material')} (want {e['material']})")
    if (g.get("row") or "") != e["row"]:
        bad.append(f"row '{g.get('row')}' (want '{e['row']}')")
    ga, gt = g.get("angles") or [], g.get("thickness") or []
    if len(ga) != len(e["angles"]) or any(abs(a - b) > 1e-6 for a, b in zip(ga, e["angles"])):
        bad.append(f"angles {ga} (want {e['angles']})")
    if len(gt) != len(e["thickness"]) or any(not close(a, b) for a, b in zip(gt, e["thickness"])):
        bad.append(f"thicknesses {gt[:3]}... (want {e['thickness'][:3]}...)")
    for k, v in e["loads"].items():
        if not close((g.get("loads") or {}).get(k, 0.0), v):
            bad.append(f"{k} = {(g.get('loads') or {}).get(k)} (want {v})")
    return bad


def read_plate(r, e):
    g = r.get("read") or {}
    bad = read_analysis({"read": {**g, "loads": {k: 0.0 for k in cases.LOADS}}},
                        {**e, "loads": {k: 0.0 for k in cases.LOADS}})
    for k in ("a", "b", "q0"):
        if g.get(k) is None or not close(g[k], e[k]):
            bad.append(f"{k} = {g.get(k)} (want {e[k]})")
    if g.get("load") != e["load"]:
        bad.append(f"load shape {g.get('load')} (want {e['load']})")
    for k in ("G13", "G23"):
        src = (g.get("G_source") or {}).get(k)
        if e[k] is not None and (src != "text" or not close(g.get(k) or 0.0, e[k])):
            bad.append(f"{k} = {g.get(k)} from {src} (want {e[k]} from the text)")
        if e[k] is None and src != "assumed":
            bad.append(f"{k} from {src} (want the documented assumption)")
    return bad


def read_design(r, e):
    g, s, bad = r.get("read") or {}, e["spec"], []
    if g.get("group") != s["material"]:
        bad.append(f"group {g.get('group')} (want {s['material']})")
    if (g.get("row") or "") != s["row"]:
        bad.append(f"row '{g.get('row')}' (want '{s['row']}')")
    for k in ("Nx", "Ny", "Nxy"):
        if not close((g.get("loads") or {}).get(k, 0.0), s["loads"][k]):
            bad.append(f"{k} = {(g.get('loads') or {}).get(k)} (want {s['loads'][k]})")
    for k in ("safety_factor", "ply_thickness", "a", "b", "n_min", "n_max", "objective", "shear_both",
              "max_contiguous", "min_fraction"):
        v, w = g.get(k), s[k]
        if (v != w) if not isinstance(w, float) else (v is None or not close(v, w, 1e-9)):
            bad.append(f"{k} = {v} (want {w})")
    return bad


def value_found(answer, lang, v, names):
    for x, tol, _ in numbers(answer, lang, names):
        for s in (1.0, 1e3, 1e-3):
            w = abs(v) * s
            if abs(x - w) <= max(tol, REL * w) and (tol < 0.5 or w >= 10 or x == w):
                return True
    return False


def grade_row(r, exp_all, names, case_list=None):
    cid = r["id"]
    case = {c[0]: c for c in (case_list or cases.CASES)}[cid]
    e, x = case[4], exp_all["cases"].get(cid, {})
    lang = case[2]
    res = {"id": cid, "group": case[1], "route_expected": e["route"], "route": r["route"], "criteria": {},
           "details": []}
    crit = res["criteria"]
    if r["route"] == "error":
        crit["C1"] = False
        res["cause"] = f"crash ({r.get('error_at')})"
        res["details"].append(r.get("error", "")[:300])
        res["correct"] = False
        return res
    if e["route"] == "refuse":
        crit["C1"] = r["route"] == "refused"
        msg = r.get("refusal") or ""
        crit["C6"] = crit["C1"] and bool(re.search(HINT_RX, msg, flags=re.IGNORECASE))
        if not crit["C1"]:
            res["cause"] = f"router / reading (accepted as {r['route']}, should be refused)"
        elif not crit["C6"]:
            res["cause"] = "refusal message"
        res["details"].append(msg[:300] if msg else f"routed to {r['route']}")
        res["correct"] = all(crit.values())
        return res
    crit["C1"] = r["route"] == e["route"]
    if not crit["C1"]:
        res["cause"] = "router" if r["route"] != "refused" or r.get("refused_at") == "router" else "reading (refused)"
        res["details"].append(r.get("refusal") or r.get("route_reason") or "")
        res["correct"] = False
        return res
    route = e["route"]
    if route == "analysis":
        bad = read_analysis(r, e)
        crit["C2"] = not bad
        res["details"] += bad
        g = r.get("result") or {}
        ok_fi = g.get("max_failure_index") is not None and close(g["max_failure_index"], x["max_failure_index"], REL)
        ok_ply = g.get("critical_ply") in (x.get("critical_plies") or [x["critical_ply"]])
        crit["C3"] = bool(ok_fi and ok_ply)
        if not crit["C3"]:
            res["details"].append(f"FI {g.get('max_failure_index')} ply {g.get('critical_ply')} (want "
                                  f"{x['max_failure_index']:.6g} ply {x['critical_ply']})")
        crit["C4"] = g.get("safe") == x["safe"]
    elif route == "plate":
        bad = read_plate(r, e)
        crit["C2"] = not bad
        res["details"] += bad
        g = r.get("result") or {}
        crit["C3"] = bool(g.get("w_max_mm") is not None and close(g["w_max_mm"], x["w_max_mm"], REL)
                          and close(g["fi"], x["fi"], REL) and g.get("check_pass") is True)
        if not crit["C3"]:
            res["details"].append(f"w {g.get('w_max_mm')} mm FI {g.get('fi')} check {g.get('check_pass')} (want "
                                  f"w {x['w_max_mm']:.6g} mm FI {x['fi']:.6g})")
        crit["C4"] = g.get("safe") == x["safe"]
    elif route == "design":
        bad = read_design(r, e)
        crit["C2"] = not bad
        res["details"] += bad
        g = r.get("result") or {}
        want = x["exhaustive"] if (g.get("proven") or "ga" not in x) else x["ga"]
        same = (g.get("n") == want["n"] and g.get("notation") == want["notation"] and g.get("margin") is not None
                and want["margin"] is not None and close(g["margin"], want["margin"], 1e-6))
        crit["C3"] = bool(same and g.get("matlab_pass") is True)
        if not crit["C3"]:
            res["details"].append(f"{g.get('notation')} n={g.get('n')} margin={g.get('margin')} matlab="
                                  f"{g.get('matlab_pass')} (want {want['notation']} n={want['n']} "
                                  f"margin={want['margin']})")
        if x.get("feasible") is not None:
            crit["C4"] = g.get("feasible") == x["feasible"]
    elif route == "question":
        ans = r.get("answer") or ""
        if e["kind"] == "value":
            crit["C2"] = e["material"] in ((r.get("read") or {}).get("exact_materials") or [])
            crit["C3"] = x.get("value") is not None and value_found(ans, lang, x["value"], names)
            if not crit["C3"]:
                res["details"].append(f"value {x.get('value')} not in the answer")
        elif e["kind"] == "ranking":
            named = [m for m in x["ties"] if m in ans]
            crit["C3"] = bool(named) and value_found(ans, lang, x["value"], names)
            if not crit["C3"]:
                res["details"].append(f"want {x['material']} with {x['value']}")
        else:
            bad_nums = [m.group() for m in re.finditer(r"\d+(?:[.,]\d+)?\s*(?:" + e["unit_rx"] + ")", ans)]
            crit["C3"] = not bad_nums
            crit["C4"] = bool(re.search(ABSENT_RX, ans, flags=re.IGNORECASE))
            if bad_nums:
                res["details"].append(f"numbers with the asked unit: {bad_nums}")
            if not crit["C4"]:
                res["details"].append("does not say that the database does not have it")
    # C5: explanation shown, own guardrail clean on the text shown, independent grounding
    ans = r.get("answer")
    if not ans:
        crit["C5"] = False
        res["details"].append("no explanation shown")
    else:
        own = list(r.get("guardrail_recheck") or [])
        ind = grounding_issues(ans, lang, r, names)
        crit["C5"] = not own and not ind
        res["details"] += [f"guardrail: {i}" for i in own] + [f"grounding: {i}" for i in ind]
    res["explanation_source"] = r.get("explanation_source")
    order = [("C2", "reading"), ("C3", "computation"), ("C4", "computation"),
             ("C5", "explanation" if not ans else "guardrail")]
    for k, cause in order:
        if crit.get(k) is False:
            res["cause"] = cause
            break
    res["correct"] = all(crit.values())
    return res


def grade_file(path):
    import materials
    names = list(materials.table()["material"])
    with open(path, encoding="utf-8") as f:
        run = json.load(f)
    mod = run["meta"].get("cases_module", "cases")
    with open(os.path.join(HERE, "expected.json" if mod == "cases" else f"{mod}_expected.json"),
              encoding="utf-8") as f:
        exp_all = json.load(f)
    case_list = importlib.import_module(mod).CASES
    rows = [grade_row(r, exp_all, names, case_list) for r in run["rows"]]
    out = {"meta": run["meta"], "stopped": run.get("stopped"), "rows": rows,
           "n": len(rows), "correct": sum(r["correct"] for r in rows)}
    dst = path.replace(".json", "_graded.json")
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    return out, dst


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    for p in sys.argv[1:]:
        out, dst = grade_file(p)
        print(f"{os.path.basename(p)}: {out['correct']}/{out['n']} correct -> {dst}")
        for r in out["rows"]:
            if not r["correct"]:
                print(f"  {r['id']} {r['group']:9} {r.get('cause')}: {'; '.join(r['details'])[:250]}")
