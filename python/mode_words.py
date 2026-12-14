"""
mode_words.py - the words (English and Vietnamese) that name the design modes of round 3. Python rules only; used by
router.py (is it a design request?) and design_modes.py (which mode, which direction, which pair of objectives).
Patterns are matched on the LOWER-CASE text. The modes of the earlier rounds (lightest, largest margin, stiffest for
buckling) keep their own words in design.py, unchanged.

  min_compliance    "highest in-plane stiffness", "stiffest in-plane", "minimum in-plane compliance",
                    "độ cứng trong mặt phẳng lớn nhất", "cứng nhất trong mặt phẳng"
  max_bending       "bending stiffness" (D11 along x, D22 along y), "twisting stiffness" (D66), "D11", "độ cứng uốn",
                    "độ cứng xoắn"
  pareto            "Pareto", "trade-off", "đánh đổi"
  material_compare  "which material", "compare materials", "so sánh vật liệu", "vật liệu nào", "kg/m2"
"""
import re

COMPLIANCE = (r"in[- ]?plane\s+(?:extensional\s+)?stiff(?:ness|est)|stiff(?:est|er)?\s+in[- ]?plane|"
              r"in[- ]?plane\s+compliance|(?:minimum|minimi[sz]e|smallest|lowest|least)\s+(?:the\s+)?(?:in[- ]?plane\s+)?"
              r"compliance|(?:highest|largest|maximum|max)\s+(?:extensional|membrane)\s+stiffness|"
              r"độ\s+cứng\s+(?:kéo\s+)?trong\s+mặt\s+phẳng|cứng\s+(?:nhất\s+)?trong\s+mặt\s+phẳng|"
              r"độ\s+mềm\s+(?:trong\s+mặt\s+phẳng\s+)?nhỏ\s+nhất")
_D = r"\bd\s*_?\s*\{?\s*"
DIRECTIONS = {
    "D11": (_D + r"11\s*\}?(?!\d)|(?:bending|flexural)\s+(?:stiffness|rigidity)\s+(?:along|in|about|around|for)\s+"
            r"(?:the\s+)?x\b|\bx[- ](?:direction|axis)\s+(?:bending|flexural)|uốn\s+(?:theo\s+)?(?:phương|hướng|trục)\s+"
            r"x\b|uốn\s+theo\s+x\b"),
    "D22": (_D + r"22\s*\}?(?!\d)|(?:bending|flexural)\s+(?:stiffness|rigidity)\s+(?:along|in|about|around|for)\s+"
            r"(?:the\s+)?y\b|\by[- ](?:direction|axis)\s+(?:bending|flexural)|uốn\s+(?:theo\s+)?(?:phương|hướng|trục)\s+"
            r"y\b|uốn\s+theo\s+y\b"),
    "D66": (_D + r"66\s*\}?(?!\d)|twisting\s+(?:stiffness|rigidity)|torsional\s+(?:stiffness|rigidity)|"
            r"độ\s+cứng\s+(?:chống\s+)?xoắn|cứng\s+(?:chống\s+)?xoắn"),
}
BENDING = (r"(?:bending|flexural)\s+(?:stiffness|rigidity)|twisting\s+(?:stiffness|rigidity)|torsional\s+"
           r"(?:stiffness|rigidity)|độ\s+cứng\s+(?:chống\s+)?uốn|độ\s+cứng\s+(?:chống\s+)?xoắn|cứng\s+(?:chống\s+)?xoắn|"
           + _D + r"(?:11|22|66)\s*\}?(?!\d)")
PARETO = r"\bpareto\b|trade[- ]?offs?\b|đánh\s+đổi"
COMPARE = (r"\b(?:which|what)\s+(?:[\w/-]+\s+){0,2}materials?\b|\bbest\s+materials?\b|\blightest\s+materials?\b|"
           r"\b(?:compare|comparing|comparison\s+of)\s+(?:the\s+|all\s+(?:the\s+)?)?(?:\w+\s+){0,2}materials\b|"
           r"\bmaterials?\s+comparison\b|so\s+sánh\s+(?:các\s+)?vật\s+liệu|vật\s+liệu\s+(?:[\w/-]+\s+){0,2}nào|chọn\s+vật\s+liệu|"
           r"\bkg\s*/\s*m(?:2|²|\^2)|mass\s+per\s+(?:unit\s+)?area|areal\s+(?:mass|weight)|"
           r"khối\s+lượng\s+(?:trên|mỗi|/)\s*(?:mét\s+vuông|m2|m²)")
COMPARE_VERB = r"\bcompar(?:e|ing|ison)\b|so\s+sánh"
# objectives of a Pareto pair
PAIR_WORDS = {
    "lambda": r"buckling|\blambda\b|λ|mất\s+ổn\s+định|tải\s+tới\s+hạn",
    "compliance": (r"in[- ]?plane\s+(?:extensional\s+)?(?:stiffness|compliance)|\bcompliance\b|"
                   r"độ\s+cứng\s+(?:kéo\s+)?trong\s+mặt\s+phẳng|độ\s+mềm"),
    "D11": DIRECTIONS["D11"],
    "D22": DIRECTIONS["D22"],
    "D66": DIRECTIONS["D66"],
    "plies": (r"number\s+of\s+plies|ply\s+count|fewest\s+plies|\bweight\b|\bmass\b|\blightest\b|số\s+lớp|"
              r"khối\s+lượng|nhẹ\s+nhất|ít\s+lớp"),
}
# words that ask for the bending stiffness without saying which one (used for the hint)
BENDING_ANY = r"(?:bending|flexural)\s+(?:stiffness|rigidity)|độ\s+cứng\s+(?:chống\s+)?uốn"


# a request to OPTIMISE (not to compute) the in-plane or bending stiffness: needed by the router for min_compliance and
# max_bending, so that "What is D11 of a 0/90/90/0 laminate under Nx = 1 kN/m?" stays an analysis
INTENT = (r"\b(?:maximi[sz](?:e|es|ing|ation)|minimi[sz](?:e|es|ing|ation)|maximum|minimum|max|min|highest|largest|"
          r"greatest|smallest|lowest|least|stiffest|optimal|optimum|optimi[sz]e|best)\b|lớn\s+nhất|cao\s+nhất|"
          r"nhỏ\s+nhất|tối\s+đa|tối\s+thiểu|cực\s+đại|cực\s+tiểu|cứng\s+nhất|tối\s+ưu")


def found(pattern, low):
    return [m.group(0) for m in re.finditer(pattern, low)]


def cues(text):
    """Words of the round-3 modes in the text (lower-cased): {mode: [words]} (only the modes that have some)."""
    low = text.lower()
    out = {"pareto": found(PARETO, low), "material_compare": found(COMPARE, low),
           "max_bending": found(BENDING, low), "min_compliance": found(COMPLIANCE, low)}
    return {k: v for k, v in out.items() if v}


def routing_cues(text):
    """cues() for the router: min_compliance and max_bending count only with a word asking to optimise."""
    c = cues(text)
    if not re.search(INTENT, text.lower()):
        c.pop("min_compliance", None)
        c.pop("max_bending", None)
    return c
