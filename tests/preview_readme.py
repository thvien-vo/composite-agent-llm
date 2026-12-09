r"""
preview_readme.py - render README.md as GitHub would (CommonMark + tables, markdown-it-py) into an HTML file and take
full-page screenshots with headless Chrome, split into parts that can be viewed one by one.

  venv_fig\Scripts\python.exe tests\preview_readme.py <output folder>
Needs markdown-it-py (installed in venv_fig) and Google Chrome.
"""
import os
import subprocess
import sys

from markdown_it import MarkdownIt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
CSS = """body{font-family:-apple-system,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif;max-width:880px;margin:24px auto;
line-height:1.5;color:#1f2328;font-size:16px;padding:0 24px} img{max-width:100%} table{border-collapse:collapse;margin:8px 0;
display:block;overflow:auto} th,td{border:1px solid #d0d7de;padding:6px 13px} tr:nth-child(2n){background:#f6f8fa}
pre{background:#f6f8fa;padding:16px;overflow:auto;font-size:13.5px;border-radius:6px} code{background:#eff1f3;padding:.2em .4em;
border-radius:6px;font-size:85%} pre code{background:none;padding:0} h1,h2{border-bottom:1px solid #d1d9e0;padding-bottom:.3em}"""


def main(out):
    os.makedirs(out, exist_ok=True)
    md = MarkdownIt("commonmark", {"html": True}).enable("table")
    body = md.render(open(os.path.join(ROOT, "README.md"), encoding="utf-8").read())
    html = os.path.join(ROOT, "_readme_preview.html")  # next to README.md so that relative paths resolve
    with open(html, "w", encoding="utf-8") as f:
        f.write(f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{body}</body></html>")
    shot = os.path.join(out, "full.png")
    try:
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--window-size=1000,20000",
                        f"--screenshot={shot}", "file:///" + html.replace("\\", "/")], capture_output=True, timeout=120)
        import shutil
        shutil.copy(html, os.path.join(out, "README.html"))
    finally:
        os.remove(html)
    import numpy as np
    from PIL import Image
    im = Image.open(shot)
    a = np.asarray(im.convert("L"))
    last = int(np.where(a.min(axis=1) < 250)[0].max()) + 20
    n = 0
    for y in range(0, last, 1900):
        im.crop((0, y, im.size[0], min(y + 1900, last))).save(os.path.join(out, f"part{n}.png"))
        n += 1
    print(f"{n} parts, page height {last} px -> {out}")


if __name__ == "__main__":
    main(sys.argv[1])
