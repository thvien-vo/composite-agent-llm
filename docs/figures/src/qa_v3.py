"""
qa_v3.py - the 10-point check of figures_v3 (PROMPT step 4) for the schematic figures, from the PDF, the PNG and the
build record (<name>.meta.json written by schem.Fig.save).

  venv_fig\\Scripts\\python.exe docs\\figures\\src\\qa_v3.py F1 [F2 ...]

Writes deliverables/figures_v3/QA_<out>.md. Points that need eyes (spelling, arrows over text at 200 %, comparison
with the reference figures) are kept in the section "## Visual check" of that file, which this script preserves.
"""
import json
import os
import re
import sys

import pymupdf

from schem import BUILD, NEUTRAL, PLY, ROLE, ROOT

OUT = os.path.join(ROOT, "deliverables", "figures_v3")
PALETTE = {c.upper() for v in ROLE.values() for c in v} | {c.upper() for c in NEUTRAL}
RED = ROLE["err"][0]
RED_OK = ("arrow:retry", "arrow:tool:err", "region:err", "block:err", "quote:err", "code:err", "err", "legend", "fail", "ply")


def hex2rgb(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def is_palette(c):
    c = c.upper()
    if c in PALETTE:
        return True
    r, g, b = hex2rgb(c)
    for v in ROLE.values():                      # tints = colours on the line white -> base colour
        br, bg, bb = hex2rgb(v[0])
        ts = [(255 - x) / (255 - y) for x, y in ((r, br), (g, bg), (b, bb)) if y != 255]
        if ts and max(ts) - min(ts) < 0.03 and 0 <= min(ts) <= 1.0:
            return True
    if r == g == b and c in {"#1A1A1A", "#333333", "#444444", "#FFFFFF", "#000000"}:
        return True
    return False


def seg_hits_box(p, q, box, pad=0.15):
    (x0, y0, x1, y1) = box
    x0, y0, x1, y1 = x0 - pad, y0 - pad, x1 + pad, y1 + pad
    n = 40
    for i in range(n + 1):
        t = i / n
        x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        if x0 < x < x1 and y0 < y < y1:
            return True
    return False


def seg_cross(a, b, c, d):
    def orient(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    o1, o2, o3, o4 = orient(a, b, c), orient(a, b, d), orient(c, d, a), orient(c, d, b)
    return o1 * o2 < 0 and o3 * o4 < 0


def check(name):
    with open(os.path.join(BUILD, name + ".meta.json"), encoding="utf-8") as f:
        m = json.load(f)
    out = m["out_name"]
    pdf = os.path.join(OUT, out + ".pdf")
    png = os.path.join(OUT, out + ".png")
    doc = pymupdf.open(pdf)
    pg = doc[0]
    res = []

    # 1 size
    w, h = pg.rect.width, pg.rect.height
    ok1 = abs(w - 496) <= 2 and 2.0 <= w / h <= 3.0 and len(doc) == 1
    res.append((1, ok1, f"PDF {w:.1f} × {h:.1f} pt ({w / 72 * 2.54:.2f} × {h / 72 * 2.54:.2f} cm), ratio "
                        f"{w / h:.2f}:1, {len(doc)} page"))

    # 2 text size and fonts
    sizes = []
    for b in pg.get_text("dict")["blocks"]:
        for ln in b.get("lines", []):
            for s in ln["spans"]:
                if s["text"].replace("​", "").strip():
                    sizes.append((round(s["size"], 2), s["text"]))
    fonts = pg.get_fonts(full=True)
    type3 = [f for f in fonts if f[2] == "Type3"]
    not_emb = [f for f in fonts if f[1] in ("n/a", "")]
    mn = min(sizes)[0] if sizes else None
    small = sorted({t for s, t in sizes if s < 6})
    inset_small = []
    for ins in m["insets"]:
        if (ins.get("min_pt") or 99) < 6:
            inset_small.append(ins["desc"])
    ok2 = mn is not None and mn >= 6 and not type3 and not not_emb and not inset_small
    res.append((2, ok2, f"smallest text {mn} pt ({len(sizes)} spans; KaTeX zero-width spacers ignored); "
                        f"{len(fonts)} fonts, all embedded: {not not_emb}; Type 3: {len(type3)} "
                        f"({', '.join(sorted({f[3].split('+')[-1] for f in fonts}))})"
                        + (f"; text < 6 pt: {small}" if small else "")
                        + (f"; inset text < 6 pt: {inset_small}" if inset_small else "")))

    # 3 colours drawn by the figure code (icon and logo artwork excluded: inserted unaltered)
    with open(os.path.join(BUILD, name + ".html"), encoding="utf-8") as f:
        page = f.read()
    stripped = re.sub(r'<g data-artwork="[^"]+"><svg.*?</svg></g>', "", page, flags=re.S)
    in_page = {c.upper() for c in re.findall(r"#[0-9a-fA-F]{6}\b", stripped)}
    in_meta = {c for c, _ in m["colors"]}
    bad = sorted(c for c in (in_page | in_meta) if not is_palette(c))
    ok3 = not bad
    res.append((3, ok3, f"{len(in_page | in_meta)} colours in the source, outside the palette and its tints: "
                        f"{bad or 'none'} (icon and logo artwork excluded, inserted unaltered)"))

    # 4 blocks
    bl = m["blocks"]
    no_icon = [b["label"] for b in bl if not b["icon"]]
    long_l = [b["label"] for b in bl if b["words"] > 4 or b["sub_words"] > 4 or re.search(r"[.!?]\s", b["label"])]
    small_icon = [b["label"] for b in bl if b["icon_h"] < b["h"] / 3 - 1e-6]
    ok4 = not no_icon and not long_l and not small_icon and bl
    res.append((4, ok4, f"{len(bl)} blocks; without icon: {no_icon or 'none'}; label > 4 words or sentence: "
                        f"{long_l or 'none'}; icon < 1/3 of block height: {small_icon or 'none'}; largest label "
                        f"{max(b['words'] for b in bl) if bl else 0} words"))

    # 5 regions
    rg = m["regions"]
    bad5 = [r["title"] for r in rg if r["fill"] != ROLE[r["role"]][2] or not r["header"] or not r["number_circle"]]
    ok5 = 2 <= len(rg) <= 4 and not bad5
    res.append((5, ok5, f"{len(rg)} stage regions ({', '.join(str(r['num']) + ' ' + r['title'] for r in rg)}); "
                        f"tint 22 %, header bar and number circle on each: {not bad5}"))

    # 6 arrows
    kinds = sorted({a["kind"] for a in m["arrows"]})
    need_legend = len(kinds) >= 3
    has_legend = m["legend"] is not None
    leg_ok = (not need_legend) or (has_legend and set(kinds) <= {k.split(":")[0] for k in m["legend"]["kinds"]})
    hits = []
    for a in m["arrows"]:
        pts = a["pts"]
        for t in m["texts"]:
            if t["owner"] and t["owner"] == a.get("label_owner"):
                continue
            for p, q in zip(pts[:-1], pts[1:]):
                if seg_hits_box(p, q, t["box"]):
                    hits.append(f"{a['kind']} arrow over '{t['s'][:30]}'")
                    break
    crossings = 0
    segs = [(i, p, q) for i, a in enumerate(m["arrows"]) for p, q in zip(a["pts"][:-1], a["pts"][1:])]
    for i in range(len(segs)):
        for j in range(i + 1, len(segs)):
            if segs[i][0] != segs[j][0] and seg_cross(segs[i][1], segs[i][2], segs[j][1], segs[j][2]):
                crossings += 1
    ok6 = leg_ok and not hits and crossings <= 1
    res.append((6, ok6, f"arrow styles {kinds} (one style = one meaning, drawn by one function each); legend needed: "
                        f"{need_legend}, present: {has_legend}; arrows over text: {hits or 'none'}; arrow crossings: "
                        f"{crossings}"))

    # 7 real content
    real = m["real"]
    missing = [s for r in real for s in r["sources"] if not os.path.exists(os.path.join(ROOT, s.split("::")[0]))]
    kinds7 = sorted({r["kind"] for r in real})
    ok7 = len(real) >= 2 and not missing
    res.append((7, ok7, f"{len(real)} real items ({', '.join(kinds7)}); source files missing: {missing or 'none'}"))

    # 8 red only for errors, green only for pass; ply colours
    red_bad = sorted({t for t in m["red_uses"] if not t.startswith(RED_OK)})
    ply_bad = [d for d in m["ply_drawings"] if d["colors"] != {str(k): v for k, v in PLY.items()}]
    ok8 = not red_bad and not ply_bad
    res.append((8, ok8, f"red (#C2185B) used for: {sorted(set(m['red_uses'])) or 'nothing'}; outside error meaning: "
                        f"{red_bad or 'none'}; pass marks: {sum(1 for i in m['icons'] if i['tag'] == 'pass')}, fail "
                        f"marks: {sum(1 for i in m['icons'] if i['tag'] == 'fail')}; ply drawings "
                        f"{len(m['ply_drawings'])}, colours as specified: {not ply_bad}"))

    # 9 logos unaltered + README credit line
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
        readme = f.read()
    flat = " ".join(readme.split())
    credit = "Product logos are trademarks of their respective owners" in flat and "Icons:" in flat
    logos = sorted({lg["name"] for lg in m["logos"]})
    ok9 = all(lg["aspect_ok"] for lg in m["logos"]) and credit
    res.append((9, ok9, f"logos {logos or 'none'}: inserted from the icon set unchanged, aspect ratio kept; README "
                        f"icon and trademark line: {credit}"))

    # 10 PNG
    from PIL import Image
    im = Image.open(png)
    dpi_x = im.size[0] / (w / 72)
    cut = [t["s"] for t in m["texts"] if t["box"][0] < 0 or t["box"][2] > 175 or t["box"][1] < 0
           or t["box"][3] > m["height_mm"]]
    ok10 = abs(dpi_x - 600) < 1 and not cut
    res.append((10, ok10, f"PNG {im.size[0]} × {im.size[1]} px = {dpi_x:.0f} dpi, made from the PDF by PyMuPDF; text "
                          f"outside the page: {cut or 'none'}; spelling: see visual check"))

    # overlaps between texts of different owners (warning)
    overl = []
    T = m["texts"]
    for i in range(len(T)):
        for j in range(i + 1, len(T)):
            a, b = T[i]["box"], T[j]["box"]
            if T[i]["owner"] != T[j]["owner"] and a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                overl.append(f"'{T[i]['s'][:20]}' / '{T[j]['s'][:20]}'")

    qa_md = os.path.join(OUT, f"QA_{out}.md")
    visual = ""
    if os.path.exists(qa_md):
        with open(qa_md, encoding="utf-8") as f:
            old = f.read()
        if "## Visual check" in old:
            visual = old[old.index("## Visual check"):]
    lines = [f"# QA {out}", "", f"Question: {m['question']}", "",
             "| # | check | result | detail |", "|---|---|---|---|"]
    names = {1: "size 496 ± 2 pt, ratio 2:1–3:1", 2: "text ≥ 6 pt, fonts embedded, no Type 3",
             3: "palette colours only", 4: "icon in every block, label ≤ 4 words", 5: "regions: tint, header, number",
             6: "arrow styles, legend, no arrow over text", 7: "≥ 2 real items, sources",
             8: "red = error, green = pass, ply colours", 9: "logos unaltered, credit line in README",
             10: "PNG 600 dpi from the PDF, no cut text"}
    for k, ok, d in res:
        lines.append(f"| {k} | {names[k]} | {'pass' if ok else 'FAIL'} | {d} |")
    lines += ["", f"Text boxes that touch (estimate, for the visual check): {overl or 'none'}", "",
              "Real content:", ""]
    for r in real:
        lines.append(f"- {r['kind']}: {r['desc']} — {', '.join('`' + s + '`' for s in r['sources'])}")
    lines += ["", "Icons: " + ", ".join(sorted({i['name'] + ' (' + i['spdx'] + ')' for i in m['icons']})),
              "", "Logos: " + (", ".join(sorted({i['name'] + ' (' + i['spdx'] + ')' for i in m['logos']})) or "none"),
              ""]
    with open(qa_md, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n" + (visual or "## Visual check\n\n(not done yet)\n"))
    n_ok = sum(1 for _, ok, _ in res if ok)
    print(f"{out}: {n_ok}/10 automatic checks pass")
    for k, ok, d in res:
        if not ok:
            print(f"  FAIL {k}: {d}")
    if overl:
        print(f"  touching text boxes: {overl[:12]}")
    return n_ok


if __name__ == "__main__":
    for n in sys.argv[1:]:
        check(n)
