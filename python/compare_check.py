"""
compare_check.py - guardrail rule for comparisons written by the LLM (English and Vietnamese).

A sentence that compares two numbers ("1.6988 ... less than ... 1.5", "the index 0.34 is below 1",
"hệ số an toàn 2,9 lớn hơn 1,5") must be true. comparison_issues(text) finds each comparison word, takes the number
written just before it (same sentence, same clause) and the number written just after it, and checks the relation.

  greater: greater/larger/higher/bigger than, more than, above, exceeds/exceeding/exceed, in excess of, at least (>=),
           not less/lower/smaller than (>=), lớn hơn, cao hơn, vượt quá, vượt, ít nhất (>=), không nhỏ hơn (>=), >, >=, ≥
  less:    less/lower/smaller than, below, at most (<=), no more than / not more than / not greater than (<=),
           does not exceed (<=), nhỏ hơn, thấp hơn, bé hơn, dưới, tối đa (<=), không vượt quá (<=), <, <=, ≤
Skipped (not a comparison of two quantities): an operand that is a percentage ("25 % fewer plies than ...", "10 %
higher than"), a ply number / ply count / angle ("in ply 4 the index is below 1": 4 is a ply), an operand separated
from the word by '=' or another number, or more than a few words away. When the number after the word is missing but
the words after it name the required safety factor ("below the required safety factor"), `threshold` is used.
Split form: "a higher tensile strength Xt (2212 MPa) than T300/5208 (1500 MPa)" (the last quantity between the
comparative and 'than', against the first one after 'than').

Returns a list of problems (empty = every comparison found is true). Used by the explanation checks of the analysis
(llm.explanation_issues), the design (design.design_explanation_issues) and the RAG answers (rag.answer).
"""
import re
import unicodedata

_NUM = r"[-+]?\d+(?:[.,]\d+)?(?:[eE][-+]?\d+)?"
# (regex, relation) - longest phrases first; relation: ">", ">=", "<", "<="
_OPS = [
    (r"not\s+(?:less|lower|smaller)\s+than|no\s+(?:less|lower|smaller)\s+than|không\s+(?:nhỏ|thấp|bé)\s+hơn", ">="),
    (r"not\s+(?:more|greater|higher|larger)\s+than|no\s+(?:more|greater|higher|larger)\s+than|"
     r"(?:does|do|did)\s+not\s+exceed|doesn['’]t\s+exceed|không\s+(?:lớn|cao)\s+hơn|không\s+vượt(?:\s+quá)?", "<="),
    (r"at\s+least|ít\s+nhất|tối\s+thiểu|≥|(?<![-=<])>=", ">="),
    (r"at\s+most|tối\s+đa|≤|<=(?![>=])", "<="),
    (r"(?:greater|larger|higher|bigger)\s+than|more\s+than|in\s+excess\s+of|above|exceeds|exceeding|exceeded|exceed|"
     r"well\s+above|lớn\s+hơn|cao\s+hơn|vượt\s+quá|vượt|(?<![-=<])>", ">"),   # not "->", "=>"
    (r"(?:less|lower|smaller)\s+than|below|well\s+below|nhỏ\s+hơn|thấp\s+hơn|bé\s+hơn|dưới|<(?![-=>])", "<"),   # not "<-"
]
_OP_RE = re.compile("|".join(f"(?P<g{i}>{p})" for i, (p, _) in enumerate(_OPS)), re.IGNORECASE)
# "a higher Xt (2212 MPa) than ...": the comparative and 'than' with a quantity between them (at most 60 characters)
_SPLIT_RE = re.compile(r"\b(?P<w>higher|greater|larger|bigger|lower|smaller)\s+"
                       r"(?P<mid>(?:(?!\bthan\b)(?:[^.;:]|(?<=\d)\.(?=\d))){1,60}?)\s+than\b", re.IGNORECASE)
_PLYISH_BEFORE = re.compile(r"(?:\bply|\bplies|\blayer|\blayers|\blớp|\bno\.|\bnumber|\bsố)\s*$", re.IGNORECASE)
_PLYISH_AFTER = re.compile(r"^\s*(?:°|º|deg\b|degrees?\b|độ\b(?!\s*(?:bền|cứng|dày))|-?ply\b|"
                           r"(?:[\w-]+\s+){0,2}(?:plies|ply|layers?|lớp)\b|times\b(?=\s+(?:the|more|higher|larger)))",
                           re.IGNORECASE)
_PERCENT_AFTER = re.compile(r"^\s*(?:%|percent\b|phần\s+trăm)", re.IGNORECASE)
_REQUIRED_WORDS = re.compile(r"required|requirement|safety\s+factor|target|yêu\s+cầu|hệ\s+số\s+an\s+toàn",
                             re.IGNORECASE)
_SENT_RE = re.compile(r"(?:[^.!?;\n]|\.(?=\d)|\.(?=\s*[a-z]))+")


def _to_float(tok):
    if re.fullmatch(r"[-+]?\d{1,3}(,\d{3})+", tok):
        tok = tok.replace(",", "")
    return float(tok.replace(",", "."))


def _normalize(text):
    t = unicodedata.normalize("NFC", text)
    sup = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺", "0123456789-+")
    t = re.sub(r"\s*[x×·*]\s*10\s*\^?\s*\(?([-+⁻⁺−]?[0-9⁰¹²³⁴⁵⁶⁷⁸⁹]+)\)?",
               lambda m: "e" + m.group(1).translate(sup).replace("−", "-"), t)
    t = t.replace("−", "-").replace("‑", "-").replace("**", "")
    t = re.sub(r"\[[^\]]*\]\s*[a-zA-Z0-9_]*", " layup ", t)                    # [0/45/-45/90]s
    t = re.sub(r"\b(ABD|A|B|D|Q)\s*\(\s*(\d)\s*,\s*(\d)\s*\)", r"\1\2\3", t)    # ABD(1,1)
    t = re.sub(r"(?<![\w.])1\s*/\s*(?:FI|failure index)\b", " ", t, flags=re.IGNORECASE)
    # names with digits are not quantities: E1, G12, nu12, sigma2, tau12, T300/5208, IM7, NCP-RP-2009-028
    t = re.sub(r"NCP-RP-[\w-]+", " ", t)
    t = re.sub(r"\b(?=[\w-]*[A-Za-z])(?=[\w-]*\d)[A-Za-z][\w-]*(?:/[\w-]+)*", " ", t)
    return t


def _numbers(sent):
    out = []
    for m in re.finditer(r"(?<![\w.])" + _NUM, sent):
        try:
            out.append((m.start(), m.end(), _to_float(m.group()), m.group()))
        except ValueError:
            pass
    return out


def _operand_ok(sent, n):
    s0, e0 = n[0], n[1]
    if _PERCENT_AFTER.match(sent[e0:]):
        return False
    if _PLYISH_BEFORE.search(sent[max(0, s0 - 12):s0]) or _PLYISH_AFTER.match(sent[e0:e0 + 14]):
        return False
    return True


def comparison_issues(text, threshold=None, rel_tol=1e-9):
    """Problems of the comparisons written in text (see the module doc). threshold: the required value (e.g. the
    required safety factor) used when the words after the comparison name it without writing the number."""
    t = _normalize(text)
    issues = []
    for sm in _SENT_RE.finditer(t):
        sent = sm.group()
        nums = _numbers(sent)
        for om in _OP_RE.finditer(sent):
            rel = next(r for i, (_, r) in enumerate(_OPS) if om.group(f"g{i}") is not None)
            word = om.group().strip()
            if word.lower() in ("dưới",) and not re.match(r"\s*(?:mức\s+|ngưỡng\s+|giá\s+trị\s+)?" + _NUM,
                                                         sent[om.end():]):
                continue  # "phía dưới", "lớp dưới": a place, not a comparison
            # number after the word: within 40 characters, no '=' and no other number in between
            right = None
            for n in nums:
                if n[0] >= om.end():
                    gap = sent[om.end():n[0]]
                    if len(gap) <= 40 and not re.search(r"[;:]", gap) and (
                            "=" not in gap or re.fullmatch(r"[^=]*=\s*", gap)):   # "... the strength Yt = 40 MPa"
                        right = n
                    break
            if right is not None and not _operand_ok(sent, right):
                continue
            # number before the word: the closest one, within 80 characters, same clause, a quantity
            left = None
            for n in reversed(nums):     # the closest quantity before the word (ply numbers, angles skipped)
                if n[1] <= om.start():
                    gap = sent[n[1]:om.start()]
                    if len(gap) > 80 or re.search(r"[;:]", gap) or re.search(r"\b(?:and|while|whereas|but|còn|"
                                                                            r"trong khi)\b", gap):
                        break
                    if _PERCENT_AFTER.match(sent[n[1]:]):
                        break            # "25 % fewer plies than ...": a relative difference, not compared
                    if _operand_ok(sent, n):
                        left = n
                        break
            if left is None:
                continue
            if right is None:
                after = sent[om.end():om.end() + 60]
                if threshold is not None and _REQUIRED_WORDS.search(after):
                    rv, rtok = float(threshold), f"{threshold:g} (required)"
                else:
                    continue
            else:
                rv, rtok = right[2], right[3]
            lv = left[2]
            tol = rel_tol * max(abs(lv), abs(rv), 1e-300)
            true = {">": lv > rv + tol, ">=": lv >= rv - tol, "<": lv < rv - tol, "<=": lv <= rv + tol}[rel]
            if not true:
                issues.append(f"the comparison '{left[3]} ... {word} ... {rtok}' is false ({left[3]} is "
                              f"{'smaller' if lv < rv else 'larger' if lv > rv else 'equal to'} than {rtok.split()[0]})"
                              .replace("equal to than", "equal to"))
        # split form: "a higher tensile strength Xt (2212 MPa) than T300/5208 (1500 MPa)"
        for sp in _SPLIT_RE.finditer(sent):
            if re.search(r"\bnot\s*$|\bno\s*$", sent[:sp.start()]):
                continue
            inner = [n for n in nums if sp.start("mid") <= n[0] and n[1] <= sp.end("mid") and _operand_ok(sent, n)]
            after = [n for n in nums if n[0] >= sp.end()]
            if not inner or not after:
                continue
            left, right = inner[-1], after[0]
            gap = sent[sp.end():right[0]]
            if len(gap) > 40 or re.search(r"[;:]", gap) or not _operand_ok(sent, right) or (
                    "=" in gap and not re.fullmatch(r"[^=]*=\s*", gap)):
                continue
            greater = sp.group("w").lower() in ("higher", "greater", "larger", "bigger")
            lv, rv = left[2], right[2]
            tol = rel_tol * max(abs(lv), abs(rv), 1e-300)
            if (greater and not lv > rv + tol) or (not greater and not lv < rv - tol):
                issues.append(f"the comparison '{left[3]} ... {sp.group('w')} ... than ... {right[3]}' is false "
                              f"({left[3]} is {'smaller' if lv < rv else 'larger' if lv > rv else 'equal to'} than "
                              f"{right[3]})".replace("equal to than", "equal to"))
    return issues
