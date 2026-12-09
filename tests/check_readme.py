r"""
check_readme.py - checks of README.md before it is published:
  1. every local link and image path exists (anchors and query strings are ignored; web links are listed, not fetched);
  2. no forbidden content: e-mail addresses, tokens, Windows user paths, wording that overclaims, the personal name
     configured in git (read at run time, not stored in this file), and the words of a local list of forbidden words
     (not stored in the repository: environment variable README_FORBIDDEN_WORDS, else the file
     tests/readme_forbidden_words.local.txt, which git ignores; without a list that check is skipped with a warning);
  3. every image is a PNG below 1 MB.

  venv\Scripts\python.exe tests\check_readme.py [README.md]
Exit code 0 when every check passes.
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

LINK = re.compile(r"(!?)\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
FORBIDDEN = [  # (label, pattern)
    ("e-mail address", r"[\w.+-]+@[\w-]+\.[\w.]+"),
    ("Hugging Face token", r"\bhf_[A-Za-z0-9]{10,}"),
    ("Windows user path", r"[A-Za-z]:\\Users\\|/Users/|\\AppData\\"),
    ("overclaiming", r"state[- ]of[- ]the[- ]art|eliminat\w* hallucination|high success rate|hallucination[- ]free|"
                     r"\bguarantee[sd]?\b|\bperfect(ly)?\b|\bflawless\b|\bunprecedented\b|\brevolutionary\b"),
    ("personal role line", r"^[ \t]*(author|supervisor|partner)[ \t]*:"),
    ("personal repository URL", r"github\.com/[\w.-]+/"),
]
LOCAL_WORDS_FILE = os.path.join(ROOT, "tests", "readme_forbidden_words.local.txt")  # listed in .git/info/exclude


def local_forbidden_words():
    """Words of the local list of forbidden words, which is not stored in the repository: the environment variable
    README_FORBIDDEN_WORDS, else LOCAL_WORDS_FILE. Words are separated by commas or new lines; '#' starts a comment."""
    raw = os.environ.get("README_FORBIDDEN_WORDS")
    if raw is None and os.path.exists(LOCAL_WORDS_FILE):
        with open(LOCAL_WORDS_FILE, encoding="utf-8") as f:
            raw = f.read()
    words = []
    for line in (raw or "").splitlines():
        words += [w.strip() for w in line.split("#")[0].split(",") if w.strip()]
    return words


def git_names():
    out = []
    for key in ("user.name",):
        try:
            v = subprocess.run(["git", "config", key], cwd=ROOT, capture_output=True, text=True,
                               encoding="utf-8").stdout.strip()
        except OSError:
            v = ""
        if v:
            out.append(v)
            # pairs of consecutive words of the name too ("Thanh Vien"); not single words: a common family name such
            # as "Nguyen" is also part of other people's names (the supervisors listed in the README)
            words = re.split(r"\s+", v)
            out += [" ".join(p) for p in zip(words, words[1:])]
    return out


def strip_accents(s):
    import unicodedata
    s = s.replace("Đ", "D").replace("đ", "d")
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def main(path):
    text = open(path, encoding="utf-8").read()
    base = os.path.dirname(os.path.abspath(path))
    bad, web, n_local, images = [], set(), 0, []
    for m in LINK.finditer(text):
        is_img, target = m.group(1) == "!", m.group(3)
        if re.match(r"^(https?|mailto):", target):
            web.add(target)
            continue
        if target.startswith("#"):
            continue
        local = target.split("#")[0].split("?")[0]
        full = os.path.normpath(os.path.join(base, local))
        n_local += 1
        if not os.path.exists(full):
            bad.append(f"missing path: {target}")
        elif is_img:
            images.append((target, full))
    for m in re.finditer(r"<img\s[^>]*src=\"([^\"]+)\"", text):  # HTML images (sized figures)
        target = m.group(1)
        full = os.path.normpath(os.path.join(base, target))
        n_local += 1
        if not os.path.exists(full):
            bad.append(f"missing image: {target}")
        else:
            images.append((target, full))
    # inline code paths written as `python/...` etc. are checked too (files and folders named in the text)
    for m in re.finditer(r"`((?:python|matlab|tests|docs|deliverables)/[\w./-]+)`", text):
        if not os.path.exists(os.path.join(base, m.group(1))):
            bad.append(f"missing path in code span: {m.group(1)}")
    for target, full in images:
        size = os.path.getsize(full)
        if not full.lower().endswith(".png") or size >= 1_000_000:
            bad.append(f"image not a PNG below 1 MB: {target} ({size} bytes)")
    flat = strip_accents(text)
    for label, pat in FORBIDDEN:
        for m in re.finditer(pat, text, flags=re.IGNORECASE | re.MULTILINE):
            bad.append(f"{label}: {m.group(0)!r} (line {text[:m.start()].count(chr(10)) + 1})")
    words = local_forbidden_words()
    if words:
        for m in re.finditer(r"\b(" + "|".join(re.escape(w) for w in words) + r")\b", text, flags=re.IGNORECASE):
            bad.append(f"word of the local forbidden list: {m.group(0)!r} (line {text[:m.start()].count(chr(10)) + 1})")
    else:
        print("WARNING: no local list of forbidden words (README_FORBIDDEN_WORDS or "
              "tests/readme_forbidden_words.local.txt); that check is skipped")
    for name in git_names():
        if strip_accents(name).lower() in flat.lower():
            bad.append("personal name configured in git appears in the text")
            break
    print(f"{path}: {n_local} local links and images checked, {len(images)} images, {len(web)} web links "
          f"(not fetched): {sorted(web)}")
    for b in bad:
        print("  FAIL", b)
    print("ALL PASS" if not bad else f"{len(bad)} problem(s)")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "README.md")))
