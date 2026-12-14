"""
router.py - what does the user want? Three kinds of request, decided by Python rules first:
  "analysis" : a GIVEN laminate (stacking sequence in the text) under loads -> CLT agent (main.py, unchanged)
  "design"   : choose the stacking sequence (lightest / strongest for a ply count / stiffest laminate) -> design.py
               (optimiser); also the modes of round 3 (mode_words.py: in-plane stiffness, bending stiffness D11 / D22 /
               D66 with a word asking to optimise, Pareto set, material comparison), only when the text gives loads and
               no stacking sequence (so that "Which material is the stiffest?", "Compare Xt of IM7/8552 and AS4/8552"
               or "What is D11 of a 0/90/90/0 laminate under Nx = 1 kN/m?" keep their earlier route)
  "question" : a question about the material data -> RAG (rag.py)
  "plate"    : a GIVEN laminate as a plate under a transverse pressure, with FSDT words (thick plate, transverse shear,
               FSDT, deflection, tấm dày, độ võng...) -> FSDT finite elements (plate.py); only when the text also gives
               a pressure with its unit (Pa, kPa, MPa, psi) and a stacking sequence, so analysis texts without them
               are classified as before
The LLM is asked only when the rules see weak wording for a design ("I need a laminate that can carry ...") and
no other cue; its answer is accepted only if it confirms the design. Contradictory or unclear text is refused with
a hint, never guessed.
"""
import re

import mode_words
from layup import LayupError, expand_layup
from numwords import convert as numbers_from_words

GUIDE = ("Write it as one of: (1) an ANALYSIS of a given laminate, e.g. 'CFRP [0/90]s, 0.125 mm plies, "
         "Nx = 1 kN/m'; (2) a DESIGN request, e.g. 'Design the lightest IM7/8552 laminate for Nx = -50 kN/m'; "
         "(3) a QUESTION about material data, e.g. 'What is Xt of IM7/8552?'; (4) a THICK PLATE (FSDT) under "
         "pressure, e.g. 'Deflection of a CFRP [0/90]s plate, 2 mm plies, 200 mm x 200 mm, uniform pressure 0.5 MPa'")

# strong cues: the text asks the program to choose the stacking sequence
DESIGN_CUES = (
    r"\bdesign(?:ing)?\b|\boptimi[sz]|\boptimum\b|\boptimal\b|\blightest\b|\bfewest\b|\bthinnest\b|"
    r"\bminimum (?:number of )?plies\b|\bminimi[sz]e (?:the )?(?:weight|mass|thickness|number of plies)|"
    r"\bstrongest\b|\b(?:largest|highest|maximum|max) (?:safety )?margin|\bmaximi[sz]e (?:the )?(?:safety )?margin|"
    # stiffest laminate (objective max_stiffness): only with a laminate word ("which material is the stiffest?"
    # stays a material question)
    r"\bstiffest (?:[\w/\-]+ ){0,3}(?:laminate|layup|lay-up|stacking|plate|panel)s?\b|"
    r"\b(?:largest|highest|maximum|max|greatest) (?:bending |buckling )?stiffness (?:[\w/\-]+ ){0,2}"
    r"(?:laminate|layup|lay-up|stacking|plate|panel)s?\b|"
    r"\b(?:laminate|layup|lay-up|stacking|plate|panel)s? (?:[\w/\-]+ ){0,3}(?:with|of|for) (?:the )?"
    r"(?:largest|highest|maximum|max|greatest) (?:bending |buckling )?stiffness\b|"
    r"\bmaximi[sz]e (?:the )?(?:bending |buckling )?stiffness of (?:the |a |an )?(?:[\w/\-]+ ){0,2}"
    r"(?:laminate|layup|lay-up|plate|panel)\b|"
    r"\b(?:fixed|given|constant) (?:laminate |total )?thickness\b|"
    r"tấm(?: [\w/\-]+){0,3} cứng nhất|cứng nhất(?: [\w/\-]+){0,3} (?:lớp|tấm)\b|độ dày (?:tấm )?cố định|"
    r"\bbest (?:stacking|layup|lay-up|laminate)|\b(?:which|what) (?:stacking|layup|lay-up)|\bhow many plies|"
    r"\bfind (?:the |a )?(?:best |optimum |lightest )?(?:stacking|layup|lay-up|laminate)|"
    r"thiết kế|tối ưu|nhẹ nhất|ít lớp nhất|mỏng nhất|bền nhất|bao nhiêu lớp|"
    r"tìm (?:thứ tự|cách) xếp|chọn (?:thứ tự|cách) xếp|biên an toàn lớn nhất")
# weak cues: a need for a laminate, without asking for a design in so many words (LLM must confirm)
WEAK_DESIGN_CUES = (
    r"\b(?:i|we) (?:need|want|require|am looking for|are looking for)\b|\bsuggest|\brecommend|\bsuitable\b|"
    r"\bwhich laminate\b|\bwhat laminate\b|\bthat can (?:carry|withstand|take|resist)|"
    r"tôi cần|chúng tôi cần|cần một tấm|đề xuất|gợi ý|nên dùng|phù hợp")
# FSDT plate mode (plate.py): words about a plate that bends under a transverse pressure
PLATE_CUES = (r"\bthick (?:composite |laminated? |cfrp |gfrp )?(?:plate|panel)s?\b|\btransverse shear\b|\bfsdt\b|"
              r"\bfirst[- ]order shear|\bmindlin|\breissner|\bdeflect(?:ion|ions|s|ed)?\b|"
              r"\bdeflection under (?:a |the )?pressure|tấm dày|độ võng|\bvõng\b|(?:biến dạng|ứng suất) cắt ngang")
QUESTION_CUES = (
    r"\?\s*$|^\s*(?:what|which|give|list|tell me|show me|is there|cho biết|cho tôi biết|liệt kê)\b|"
    r"là bao nhiêu|là gì\b|\bnào\b")
_LAYUP = r"\[[^\[\]]+\](?:_?\d+)?(?:_?(?:sym(?:metric)?|[sSTt])(?![A-Za-z]))?"
_LOAD_SYMBOL_VALUE = r"(?<![A-Za-z])[NM]\s*_?\{?\s*(?:xy|yx|x|y)\}?\s*(?:=|:|\bof\b|\bis\b|là|bằng)\s*[-+]?\d"


def _bracket_layups(text):
    out = []
    for cand in re.findall(_LAYUP, text):
        try:
            if len(expand_layup(cand)) >= 2:      # "[1]" is a citation, not a stacking sequence
                out.append(cand)
        except LayupError:
            pass
    return out


def signals(text):
    """The cues the rules look at (also printed when a request is refused)."""
    import llm
    t = numbers_from_words(text.strip())[0]
    low = t.lower()
    return {
        "layup": _bracket_layups(t),
        "angle_list": llm._angles_from_text(t),
        "loads": bool(llm._load_quantities(t)) or bool(re.search(_LOAD_SYMBOL_VALUE, t)),
        "design": [m.group(0) for m in re.finditer(DESIGN_CUES, low)],
        "weak_design": [m.group(0) for m in re.finditer(WEAK_DESIGN_CUES, low)],
        "question": bool(re.search(QUESTION_CUES, low)),
        "plate": [m.group(0) for m in re.finditer(PLATE_CUES, low)],
        "mode": [w for ws in mode_words.routing_cues(t).values() for w in ws],
    }


CONFIRM_PROMPT = """Does this request ask a program to CHOOSE (design) the stacking sequence of a composite laminate
for the given loads? Answer "design" if it does, "analysis" if it gives a laminate to be checked, "question" if it
asks about material data, "unclear" otherwise.

REQUEST:
{text}

Answer only with JSON."""
CONFIRM_SCHEMA = {"type": "object", "properties": {"kind": {"type": "string",
                                                            "enum": ["design", "analysis", "question", "unclear"]}},
                  "required": ["kind"]}


def confirm_kind(reply):
    """The "kind" of the LLM answer. Providers that do not enforce the JSON schema may use another key (gpt-oss through
    the Hugging Face router, 09/12/2026: {"type": "design"}): then the one allowed value in the answer is used."""
    import llm
    obj = llm._extract_json(reply)
    allowed = CONFIRM_SCHEMA["properties"]["kind"]["enum"]
    if obj.get("kind") in allowed:
        return obj["kind"]
    found = {v for v in obj.values() if isinstance(v, str) and v in allowed}
    return found.pop() if len(found) == 1 else obj.get("kind")


class UnclearRequest(ValueError):
    """The request cannot be classified safely: the message says why and how to write it."""


def classify(text, backend=None, use_llm=True):
    """-> (kind, reason). kind in {"analysis", "design", "question", "plate"}; raises UnclearRequest otherwise."""
    s = signals(text)
    if s["plate"] and not s["design"] and (s["layup"] or s["angle_list"]):
        import plate
        t = numbers_from_words(text.strip())[0]
        tv = plate.read_text_values(t)
        if tv["pressures"]:
            if plate.has_inplane_loads(t, tv):
                raise UnclearRequest("the text asks for a plate under a transverse pressure (FSDT) AND gives in-plane "
                                     "loads: the FSDT mode takes the pressure only, the CLT analysis the in-plane loads"
                                     " only. " + GUIDE)
            return "plate", (f"plate words: {', '.join(dict.fromkeys(s['plate']))}; pressure "
                             f"{tv['pressures'][0][1]}; stacking sequence in the text")
    if s["design"] and s["layup"]:
        raise UnclearRequest(
            f"the text gives a stacking sequence ({s['layup'][0]}) AND asks for a design ('{s['design'][0]}'): "
            "to check that laminate, remove the design words; to design a new one, remove the stacking sequence. "
            + GUIDE)
    if s["layup"] or (s["angle_list"] and not s["design"]):
        return "analysis", ("stacking sequence in the text: " + (s["layup"][0] if s["layup"] else
                                                                 f"plies {s['angle_list']}"))
    if s["design"]:
        return "design", f"design words: {', '.join(dict.fromkeys(s['design']))}"
    if s["mode"] and s["loads"]:          # round 3: words of a design mode + loads
        return "design", f"design mode words: {', '.join(dict.fromkeys(s['mode']))} + loads"
    if s["loads"] and re.search(mode_words.COMPARE_VERB, text.lower()):
        import material_compare           # "compare IM7/8552, AS4/8552 and T700GC/TC1225 for Nx = ..."
        named = material_compare.read_filters(numbers_from_words(text.strip())[0])["named"]
        if len(named) >= 2:
            return "design", f"compare {len(named)} materials ({', '.join(named)}) + loads"
    if s["question"] and not s["loads"]:
        return "question", "a question without loads or stacking sequence"
    if s["weak_design"] and s["loads"] and use_llm:
        import llm
        ans = confirm_kind(llm.ask_llm(CONFIRM_PROMPT.format(text=text.strip()), json_schema=CONFIRM_SCHEMA,
                                       backend=backend))
        if ans == "design":
            return "design", (f"wording '{s['weak_design'][0]}' + loads, design confirmed by the LLM "
                              f"({llm.LAST_BACKEND})")
        raise UnclearRequest(f"'{s['weak_design'][0]}' could mean a design request, but the LLM read it as "
                             f"'{ans}'. " + GUIDE)
    if s["loads"]:
        raise UnclearRequest("the text gives loads but no stacking sequence and does not ask for a design. " + GUIDE)
    raise UnclearRequest("no stacking sequence, no design request and no question found. " + GUIDE)
