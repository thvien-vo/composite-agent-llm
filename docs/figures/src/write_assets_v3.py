"""
write_assets_v3.py - copies every icon and logo used by F1-F7 (read from build/v3/F*.meta.json) to
docs/figures/assets/<set>/<name>.svg, unchanged (the SVG body of the Iconify JSON set, its own viewBox), and writes
docs/figures/assets/ATTRIBUTION.md (icon, set, licence, author, source, figures).
The licence texts in docs/figures/assets/LICENSES/ are the original files of the three source repositories
(downloaded on 10/12/2026 from microsoft/fluentui-emoji, gilbarbara/logos, tandpfun/skill-icons).
Usage: venv_fig\\Scripts\\python.exe write_assets_v3.py
"""
import glob
import json
import os
import shutil

from schem import ALLOWED_SPDX, BANNED_SETS, get_icon

SRC = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(os.path.dirname(SRC), "assets")
LIC = {"fluent-emoji": "LICENSES/MIT_fluentui-emoji.txt", "fluent-emoji-flat": "LICENSES/MIT_fluentui-emoji.txt",
       "logos": "LICENSES/CC0-1.0_gilbarbara-logos.txt", "skill-icons": "LICENSES/MIT_skill-icons.txt"}
SET_NAME = {"fluent-emoji": "Microsoft Fluent Emoji (3D style, vector)", "fluent-emoji-flat": "Microsoft Fluent Emoji (flat)",
            "logos": "SVG Logos (Gil Barbara)", "skill-icons": "Skill Icons (tandpfun)"}


def main():
    used = {}
    for p in sorted(glob.glob(os.path.join(SRC, "build", "v3", "F*.meta.json"))):
        with open(p, encoding="utf-8") as fh:
            m = json.load(fh)
        fig = m.get("out_name") or os.path.basename(p).split(".")[0]
        for k in ("icons", "logos"):
            for e in m.get(k, []):
                name = e.get("name") or e.get("icon")
                used.setdefault(name, {"e": e, "figs": set(), "logo": k == "logos"})["figs"].add(fig)
    for d in os.listdir(ASSETS) if os.path.isdir(ASSETS) else []:
        if d not in ("LICENSES",) and os.path.isdir(os.path.join(ASSETS, d)):
            shutil.rmtree(os.path.join(ASSETS, d))
    rows = []
    for name in sorted(used):
        u = used[name]
        prefix, icon = name.split(":")
        body, w, h, info = get_icon(name)
        spdx = info["license"]["spdx"]
        assert spdx in ALLOWED_SPDX and prefix not in BANNED_SETS, name
        os.makedirs(os.path.join(ASSETS, prefix), exist_ok=True)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
               f'viewBox="0 0 {w} {h}" width="{w}" height="{h}">{body}</svg>\n')
        with open(os.path.join(ASSETS, prefix, icon + ".svg"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(svg)
        rows.append(f"| `{prefix}/{icon}.svg` | {'logo' if prefix in ('logos', 'skill-icons') else 'icon'} | "
                    f"{SET_NAME[prefix]} | {spdx} ([text]({LIC[prefix]})) | {info['author']['name']} | "
                    f"{info['author']['url']} | {', '.join(sorted(u['figs']))} |")
    for f in LIC.values():
        assert os.path.exists(os.path.join(ASSETS, f)), f
    head = """# Icons and logos used in the figures F1-F7

Every file below is copied unchanged from the Iconify JSON package of its set (`tools/figures/package.json`) by
`src/write_assets_v3.py`; the figures embed the same SVG bodies. Only sets under MIT, Apache-2.0, ISC, CC0 or CC BY 4.0
are used (the SPDX id is read from each set's `info.json`); no icon comes from Flaticon, Storyset, Icons8 or unDraw.

Product logos (Python, Ollama, MATLAB) are trademarks of their respective owners and are used for identification
only, next to the tool they name, with their original colours and aspect ratio.

| file | kind | set | licence | author | source | used in |
|---|---|---|---|---|---|---|
"""
    with open(os.path.join(ASSETS, "ATTRIBUTION.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(head + "\n".join(rows) + "\n")
    print(len(rows), "files;", sorted({r.split("|")[3].strip() for r in rows}))


if __name__ == "__main__":
    main()
