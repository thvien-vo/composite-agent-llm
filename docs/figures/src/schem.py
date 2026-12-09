"""
schem.py - builder for the schematic figures F1-F7 (figures_v3): one SVG page per figure, drawn in millimetres at print
size (17.5 cm wide), following docs/figures/FIGURE_STYLE.md. A figure script creates a Fig, places stage regions,
blocks, arrows, code / JSON boxes, math (KaTeX) and data insets (matplotlib SVG), then calls Fig.save(), which writes
  docs/figures/src/build/v3/<name>.html       page rendered by render_v3.py (Playwright -> PDF -> PNG)
  docs/figures/src/build/v3/<name>.meta.json  what the QA script (qa_v3.py) checks: blocks, regions, arrow kinds,
                                              real content and its source files, colours drawn by this code.
Icons come from the iconify JSON sets in tools/figures/node_modules (licence read from each set's info.json); every
icon used is also written to docs/figures/assets/ for the attribution list.
Run with venv_fig.
"""
import html
import json
import os
import re
import subprocess

from PIL import ImageFont

SRC = os.path.dirname(os.path.abspath(__file__))
DOCS_FIG = os.path.dirname(SRC)
ROOT = os.path.dirname(os.path.dirname(DOCS_FIG))
BUILD = os.path.join(SRC, "build", "v3")
ASSETS = os.path.join(DOCS_FIG, "assets")
NODE_MODULES = os.path.join(ROOT, "tools", "figures", "node_modules")
ICONIFY = os.path.join(NODE_MODULES, "@iconify-json")

PT = 25.4 / 72.0                     # 1 pt in mm
W_MM = 175.0                         # 17.5 cm = 496 pt

# --- colours (FIGURE_STYLE.md section 4): base, 12 %, 22 %, 35 % tints -------------------------------------------
ROLE = {
    "llm": ("#0047AB", "#E0E9F5", "#C7D7ED", "#A6BFE2"),
    "data": ("#009E73", "#E0F3EE", "#C7EAE0", "#A6DDCE"),
    "mech": ("#D55E00", "#FAECE0", "#F6DCC7", "#F0C7A6"),
    "py": ("#6A1B9A", "#EDE4F3", "#DECDE9", "#CBAFDC"),
    "err": ("#C2185B", "#F8E3EB", "#F2CCDB", "#EAAEC6"),
}
TEXT, TEXT2, ARROW, WHITE = "#1A1A1A", "#444444", "#333333", "#FFFFFF"
PLY = {0: "#0047AB", 45: "#D55E00", -45: "#009E73", 90: "#6A1B9A"}
NEUTRAL = {TEXT, TEXT2, ARROW, WHITE, "#000000"}
# Licences allowed by the brief; flat-color-icons is excluded (author Icons8, see PROGRESS_LOG)
ALLOWED_SPDX = {"MIT", "Apache-2.0", "ISC", "CC0-1.0", "CC-BY-4.0"}
BANNED_SETS = {"flat-color-icons"}
LOGO_SETS = {"logos", "skill-icons"}

_FONT_FILES = {
    ("sans", "bold", False): "arialbd.ttf", ("sans", "normal", False): "arial.ttf",
    ("sans", "bold", True): "arialbi.ttf", ("sans", "normal", True): "ariali.ttf",
    ("mono", "normal", False): "consola.ttf", ("mono", "bold", False): "consolab.ttf",
    ("mono", "normal", True): "consolai.ttf", ("mono", "bold", True): "consolaz.ttf",
}
_FONTS = {}


def text_width(s, size_pt, family="sans", weight="bold", italic=False):
    """Width in mm of a one-line string (measured with the Windows TrueType font that the PDF embeds)."""
    key = (family, weight, italic)
    if key not in _FONTS:
        _FONTS[key] = ImageFont.truetype(os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts",
                                                      _FONT_FILES[key]), 200)
    return _FONTS[key].getlength(s) / 200.0 * size_pt * PT


def esc(s):
    return html.escape(s, quote=True)


_SETS = {}


def icon_set(prefix):
    if prefix not in _SETS:
        if prefix in BANNED_SETS:
            raise ValueError(f"icon set {prefix} is not allowed")
        d = os.path.join(ICONIFY, prefix)
        with open(os.path.join(d, "icons.json"), encoding="utf-8") as f:
            data = json.load(f)
        with open(os.path.join(d, "info.json"), encoding="utf-8") as f:
            info = json.load(f)
        spdx = info["license"]["spdx"]
        if spdx not in ALLOWED_SPDX:
            raise ValueError(f"icon set {prefix}: licence {spdx} not allowed")
        _SETS[prefix] = (data, info)
    return _SETS[prefix]


def get_icon(name):
    """name = 'set:icon' -> (body, width, height, info)."""
    prefix, icon = name.split(":")
    data, info = icon_set(prefix)
    aliases = data.get("aliases", {})
    while icon not in data["icons"] and icon in aliases:
        icon = aliases[icon]["parent"]
    ic = data["icons"][icon]
    return ic["body"], ic.get("width", data.get("width", 16)), ic.get("height", data.get("height", 16)), info


def prefix_ids(svg, prefix):
    """Make the ids of an inlined SVG unique (icons with gradients, matplotlib glyph definitions)."""
    ids = set(re.findall(r'\bid="([^"]+)"', svg))
    for i in sorted(ids, key=len, reverse=True):
        new = f"{prefix}{i}"
        svg = svg.replace(f'id="{i}"', f'id="{new}"')
        svg = svg.replace(f"url(#{i})", f"url(#{new})")
        svg = svg.replace(f'href="#{i}"', f'href="#{new}"')
    return svg


def fmt(v):
    return f"{v:.3f}".rstrip("0").rstrip(".")


class Box:
    def __init__(self, x, y, w, h, role=None, label=None):
        self.x, self.y, self.w, self.h, self.role, self.label = x, y, w, h, role, label

    @property
    def cx(self):
        return self.x + self.w / 2

    @property
    def cy(self):
        return self.y + self.h / 2

    def anchor(self, side, t=0.5):
        """Edge point: side n/s/e/w; t = position along the edge (0..1)."""
        if side == "e":
            return (self.x + self.w, self.y + t * self.h)
        if side == "w":
            return (self.x, self.y + t * self.h)
        if side == "n":
            return (self.x + t * self.w, self.y)
        if side == "s":
            return (self.x + t * self.w, self.y + self.h)
        raise ValueError(side)


class Fig:
    def __init__(self, name, height_mm, question, out_name=None):
        self.name, self.H, self.question = name, height_mm, question
        self.out_name = out_name or name
        self.svg, self.overlay, self.defs = [], [], []
        self.meta = {"name": name, "height_mm": height_mm, "question": question, "regions": [], "blocks": [],
                     "arrows": [], "legend": None, "real": [], "icons": [], "logos": [], "texts": [],
                     "colors": [], "math": [], "insets": [], "red_uses": [], "ply_drawings": []}
        self._n = 0

    # ------------------------------------------------------------------ low level
    def uid(self, p="e"):
        self._n += 1
        return f"{self.name}{p}{self._n}_"

    def col(self, c, tag):
        self.meta["colors"].append([c.upper(), tag])
        if c.upper() == ROLE["err"][0]:
            self.meta["red_uses"].append(tag)
        return c

    def add(self, s):
        self.svg.append(s)

    def rect(self, x, y, w, h, fill, stroke=None, sw_pt=0.0, r=0.0, tag="rect", dash=None, opacity=None):
        a = f'<rect x="{fmt(x)}" y="{fmt(y)}" width="{fmt(w)}" height="{fmt(h)}" rx="{fmt(r)}" '
        a += f'fill="{self.col(fill, tag) if fill != "none" else "none"}" '
        if opacity is not None:
            a += f'fill-opacity="{opacity}" '
        if stroke:
            a += f'stroke="{self.col(stroke, tag)}" stroke-width="{fmt(sw_pt * PT)}" '
            if dash:
                a += f'stroke-dasharray="{" ".join(fmt(d * PT) for d in dash)}" '
        self.add(a + "/>")

    def text(self, x, y, s, size, color=TEXT, weight="bold", anchor="start", family="sans", italic=False,
             tag="text", baseline="middle", owner=None):
        """One line of text; y is the vertical centre (baseline='middle') of the line."""
        fam = "Arial, Helvetica, sans-serif" if family == "sans" else "Consolas, monospace"
        w = text_width(s, size, family, weight, italic)
        x0 = x if anchor == "start" else (x - w / 2 if anchor == "middle" else x - w)
        hgt = size * PT
        # dominant-baseline is not used (PDF engines differ): shift the baseline by 0.35 em to centre the x-height
        yb = y + 0.35 * hgt if baseline == "middle" else y
        self.add(f'<text x="{fmt(x)}" y="{fmt(yb)}" font-family="{fam}" font-size="{fmt(hgt)}" '
                 f'font-weight="{weight}" {"font-style=\"italic\" " if italic else ""}'
                 f'text-anchor="{anchor}" fill="{self.col(color, tag)}">{esc(s)}</text>')
        self.meta["texts"].append({"s": s, "pt": size, "box": [x0, yb - 0.75 * hgt, x0 + w, yb + 0.22 * hgt],
                                   "owner": owner, "tag": tag})
        return w

    def lines(self, x, y, lines, size, gap=1.18, **kw):
        """Several centred lines around y."""
        n = len(lines)
        step = size * PT * gap
        y0 = y - (n - 1) * step / 2
        return max(self.text(x, y0 + i * step, s, size, **kw) for i, s in enumerate(lines))

    # ------------------------------------------------------------------ icons and logos
    def icon(self, name, x, y, h, w=None, tag="icon"):
        """Icon (or logo) of height h mm with its top-left corner at (x, y); aspect ratio kept. Returns its width."""
        body, iw, ih, info = get_icon(name)
        width = h * iw / ih if w is None else w
        if w is not None and abs(w / h - iw / ih) > 1e-6:
            raise ValueError("icons and logos are never stretched")
        body = prefix_ids(body, self.uid("i"))
        prefix = name.split(":")[0]
        kind = "logo" if prefix in LOGO_SETS else "icon"
        self.add(f'<g data-artwork="{kind}:{name}"><svg x="{fmt(x)}" y="{fmt(y)}" width="{fmt(width)}" '
                 f'height="{fmt(h)}" viewBox="0 0 {iw} {ih}" overflow="visible">{body}</svg></g>')
        rec = {"name": name, "set": prefix, "spdx": info["license"]["spdx"], "license": info["license"].get("title"),
               "author": info.get("author", {}).get("name"), "url": info.get("author", {}).get("url"),
               "height_mm": round(h, 2), "aspect_ok": True, "tag": tag}
        self.meta["logos" if kind == "logo" else "icons"].append(rec)
        return width

    def mark(self, x, y, h, ok):
        """Pass / fail mark (Fluent Emoji check-mark-button / cross-mark); (x, y) = centre."""
        name = "fluent-emoji-flat:check-mark-button" if ok else "fluent-emoji-flat:cross-mark"
        self.icon(name, x - h / 2, y - h / 2, h, tag="pass" if ok else "fail")

    # ------------------------------------------------------------------ layout elements
    def region(self, x, y, w, h, role, num, title):
        base, t12, t22, t35 = ROLE[role]
        tag = f"region:{role}"
        self.rect(x, y, w, h, t22, base, 1.5, r=3.0, tag=tag)
        hb = 6.0
        r = 3.0
        self.add(f'<path d="M{fmt(x)},{fmt(y + hb)} V{fmt(y + r)} A{r},{r} 0 0 1 {fmt(x + r)},{fmt(y)} '
                 f'H{fmt(x + w - r)} A{r},{r} 0 0 1 {fmt(x + w)},{fmt(y + r)} V{fmt(y + hb)} Z" '
                 f'fill="{self.col(base, tag)}" stroke="{base}" stroke-width="{fmt(1.5 * PT)}"/>')
        cx, cy = x + 2.0 + 2.5, y + hb / 2
        self.add(f'<circle cx="{fmt(cx)}" cy="{fmt(cy)}" r="2.5" fill="{self.col(WHITE, tag)}"/>')
        self.text(cx, cy, str(num), 9, color=base, anchor="middle", tag=tag, owner=f"region{num}")
        self.text(cx + 3.6, cy, title, 10, color=WHITE, tag=tag, owner=f"region{num}")
        self.meta["regions"].append({"role": role, "num": num, "title": title, "fill": t22, "border": base,
                                     "header": True, "number_circle": True, "box": [x, y, w, h]})
        return Box(x, y + hb, w, h - hb, role, title)

    def block(self, x, y, w, h, role, icon, label, sub=None, layout="left", icon_h=None, fill="white",
              shadow=True, logo=None, label_size=8.5, sub_lines=None, border_role=None):
        """Rounded block with an icon and a 1-3 word bold label (optional sub-label <= 4 words, 7 pt)."""
        base, t12, t22, t35 = ROLE[border_role or role]
        tag = f"block:{role}"
        if shadow:
            self.rect(x + 0.6, y + 0.6, w, h, "#000000", r=2.0, tag="shadow", opacity=0.15)
        self.rect(x, y, w, h, WHITE if fill == "white" else t12, base, 1.2, r=2.0, tag=tag)
        labels = label.split("\n")
        subs = sub_lines or ([sub] if sub else [])
        ih = icon_h or max(h / 3.0, min(11.0, h - 4.0))
        if layout == "left":
            iw = self.icon(icon, x + 1.6, y + (h - ih) / 2, ih)
            tx = x + 1.6 + iw + 1.6
            if logo:
                lh = min(5.0, h * 0.42)
                self.icon(logo, x + 1.6 + iw - lh * 0.55, y + h - lh - 0.6, lh)
                tx += lh * 0.5
            n = len(labels) + len(subs)
            step_l, step_s = label_size * PT * 1.18, 7 * PT * 1.2
            total = len(labels) * step_l + len(subs) * step_s
            yy = y + h / 2 - total / 2
            for s in labels:
                tw = self.text(tx, yy + step_l / 2, s, label_size, tag=tag, owner=label)
                assert tx + tw <= x + w - 0.8, f"block label wider than its block: {s}"
                yy += step_l
            for s in subs:
                tw = self.text(tx, yy + step_s / 2, s, 7, color=TEXT2, weight="normal", tag=tag, owner=label)
                assert tx + tw <= x + w - 0.8, f"block sub-label wider than its block: {s}"
                yy += step_s
            _ = n
        else:  # icon on top, label below (centred)
            step_l, step_s = label_size * PT * 1.18, 7 * PT * 1.2
            total = ih + 1.0 + len(labels) * step_l + len(subs) * step_s
            yy = y + (h - total) / 2
            iw_est = get_icon(icon)
            iw = ih * iw_est[1] / iw_est[2]
            if logo:  # logo beside the icon, bottoms aligned, never over the icon artwork
                lh = min(5.0, ih * 0.62)
                gx = x + w / 2 - (iw + 0.8 + lh) / 2
                self.icon(icon, gx, yy, ih)
                self.icon(logo, gx + iw + 0.8, yy + ih - lh, lh)
            else:
                self.icon(icon, x + w / 2 - iw / 2, yy, ih)
            yy += ih + 1.0
            for s in labels:
                tw = self.text(x + w / 2, yy + step_l / 2, s, label_size, anchor="middle", tag=tag, owner=label)
                assert tw <= w - 1.6, f"block label wider than its block: {s}"
                yy += step_l
            for s in subs:
                tw = self.text(x + w / 2, yy + step_s / 2, s, 7, color=TEXT2, weight="normal", anchor="middle",
                               tag=tag, owner=label)
                assert tw <= w - 1.6, f"block sub-label wider than its block: {s}"
                yy += step_s
        words = len(" ".join(labels).replace("/", " / ").split())
        sub_words = max([len(s.split()) for s in subs] or [0])
        self.meta["blocks"].append({"label": " ".join(labels), "sub": subs, "icon": icon, "logo": logo,
                                    "icon_h": round(ih, 2), "h": h, "words": words, "sub_words": sub_words,
                                    "role": role})
        return Box(x, y, w, h, role, label)

    def container(self, x, y, w, h, role, icon, label, sub_lines=(), logo=None, left_w=18.0, icon_h=10.0):
        """Block holding items (tags) on its right part; icon, label and sub-label in a left column of width left_w."""
        base = ROLE[role][0]
        tag = f"block:{role}"
        self.rect(x + 0.6, y + 0.6, w, h, "#000000", r=2.0, tag="shadow", opacity=0.15)
        self.rect(x, y, w, h, WHITE, base, 1.2, r=2.0, tag=tag)
        cx = x + left_w / 2
        step_l, step_s = 8.5 * PT * 1.18, 7 * PT * 1.2
        total = icon_h + 1.0 + step_l + len(sub_lines) * step_s
        yy = y + (h - total) / 2
        iw = self.icon(icon, cx - icon_h / 2, yy, icon_h)
        if logo:
            lh = icon_h * 0.5
            self.icon(logo, cx + iw / 2 - lh * 0.6, yy + icon_h - lh * 0.9, lh)
        yy += icon_h + 1.0
        self.text(cx, yy + step_l / 2, label, 8.5, anchor="middle", tag=tag, owner=label)
        yy += step_l
        for s in sub_lines:
            self.text(cx, yy + step_s / 2, s, 7, color=TEXT2, weight="normal", anchor="middle", tag=tag, owner=label)
            yy += step_s
        self.meta["blocks"].append({"label": label, "sub": list(sub_lines), "icon": icon, "logo": logo,
                                    "icon_h": icon_h, "h": h, "words": len(label.split()),
                                    "sub_words": max([len(s.split()) for s in sub_lines] or [0]), "role": role,
                                    "container": True})
        return Box(x, y, w, h, role, label)

    def tag(self, x, y, w, h, role, icon, text, size=7.5):
        """Small item inside a container block (like the tool pills of Trae Agent): tinted pill, icon, bold text."""
        base, t12 = ROLE[role][0], ROLE[role][1]
        self.rect(x, y, w, h, t12, base, 0.6, r=h / 2 if h < 7 else 1.5, tag=f"tag:{role}")
        ih = h * 0.72
        iw = self.icon(icon, x + 1.2, y + (h - ih) / 2, ih)
        self.text(x + 1.2 + iw + 1.2, y + h / 2, text, size, tag=f"tag:{role}", owner=text)
        assert len(text.split()) <= 4, text
        return Box(x, y, w, h, role, text)

    def stack(self, x, y, w, h, role, icon, label, sub=None, **kw):
        """'Many' = 3 stacked cards, offset 1.2 mm; the front card carries the icon and label."""
        base, t12, t22, t35 = ROLE[role]
        for k in (2, 1):
            self.rect(x + 1.2 * k, y - 1.2 * k, w, h, WHITE, base, 1.2, r=2.0, tag=f"block:{role}")
        return self.block(x, y, w, h, role, icon, label, sub, **kw)

    # ------------------------------------------------------------------ arrows
    def _head(self, x, y, ux, uy, length, width, color, tag):
        px, py = -uy, ux
        bx, by = x - ux * length, y - uy * length
        self.add(f'<path d="M{fmt(x)},{fmt(y)} L{fmt(bx + px * width / 2)},{fmt(by + py * width / 2)} '
                 f'L{fmt(bx - px * width / 2)},{fmt(by - py * width / 2)} Z" fill="{self.col(color, tag)}"/>')

    def _record_arrow(self, kind, pts, label_owner=None):
        self.meta["arrows"].append({"kind": kind, "pts": [[round(a, 2), round(b, 2)] for a, b in pts],
                                    "label_owner": label_owner})

    def stage_arrow(self, x1, y, x2, vertical=False):
        """Thick filled block arrow between stage regions: shaft 3 mm, head 6 mm."""
        tag = "arrow:stage"
        L = x2 - x1
        hl = min(3.6, abs(L) * 0.6)
        if not vertical:
            s = 1 if L > 0 else -1
            xs = x2 - s * hl
            d = (f"M{fmt(x1)},{fmt(y - 1.5)} H{fmt(xs)} V{fmt(y - 3)} L{fmt(x2)},{fmt(y)} L{fmt(xs)},{fmt(y + 3)} "
                 f"V{fmt(y + 1.5)} H{fmt(x1)} Z")
            pts = [(x1, y), (x2, y)]
        else:  # here x1 = x, y = y1, x2 = y2
            x, y1, y2 = x1, y, x2
            s = 1 if y2 > y1 else -1
            ys = y2 - s * hl
            d = (f"M{fmt(x - 1.5)},{fmt(y1)} V{fmt(ys)} H{fmt(x - 3)} L{fmt(x)},{fmt(y2)} L{fmt(x + 3)},{fmt(ys)} "
                 f"H{fmt(x + 1.5)} V{fmt(y1)} Z")
            pts = [(x, y1), (x, y2)]
        self.add(f'<path d="{d}" fill="{self.col(ARROW, tag)}"/>')
        self._record_arrow("stage", pts)

    def _poly(self, pts, color, sw_pt, dash=None, tag="arrow", head=2.5, round_r=1.2):
        """Orthogonal or straight polyline ending in a filled head of length `head` mm."""
        (xa, ya), (xb, yb) = pts[-2], pts[-1]
        L = ((xb - xa) ** 2 + (yb - ya) ** 2) ** 0.5
        ux, uy = (xb - xa) / L, (yb - ya) / L
        hl = head
        end = (xb - ux * hl * 0.9, yb - uy * hl * 0.9)
        p = list(pts[:-1]) + [end]
        d = f"M{fmt(p[0][0])},{fmt(p[0][1])}"
        for i in range(1, len(p)):
            if 0 < i < len(p) - 1 and round_r > 0:
                (x0, y0), (x1, y1), (x2, y2) = p[i - 1], p[i], p[i + 1]
                l1 = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
                l2 = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
                rr = min(round_r, l1 / 2, l2 / 2)
                a = (x1 - (x1 - x0) / l1 * rr, y1 - (y1 - y0) / l1 * rr)
                b = (x1 + (x2 - x1) / l2 * rr, y1 + (y2 - y1) / l2 * rr)
                d += f" L{fmt(a[0])},{fmt(a[1])} Q{fmt(x1)},{fmt(y1)} {fmt(b[0])},{fmt(b[1])}"
            else:
                d += f" L{fmt(p[i][0])},{fmt(p[i][1])}"
        da = f' stroke-dasharray="{fmt(dash[0] * PT)} {fmt(dash[1] * PT)}"' if dash else ""
        self.add(f'<path d="{d}" fill="none" stroke="{self.col(color, tag)}" stroke-width="{fmt(sw_pt * PT)}"'
                 f'{da} stroke-linejoin="round"/>')
        self._head(xb, yb, ux, uy, hl, hl * 0.8, color, tag)

    def flow(self, pts, label=None, at=None, mono=False, label_side=None):
        """Data flow inside a stage: solid 1.0 pt, filled head 2.5 mm, #333."""
        self._poly(pts, ARROW, 1.0, tag="arrow:flow")
        owner = self._arrow_label(pts, label, at, mono, ARROW) if label else None
        self._record_arrow("flow", pts, owner)

    def tool(self, pts, role, label=None, at=None, mono=False):
        """Tool call / optional path: dashed 1.0 pt (3 pt dash, 2 pt gap), coloured by the target."""
        c = ROLE[role][0]
        self._poly(pts, c, 1.0, dash=(3, 2), tag=f"arrow:tool:{role}")
        owner = self._arrow_label(pts, label, at, mono, c) if label else None
        self._record_arrow("tool", pts, owner)

    def retry(self, p0, p1, bend, label="retry", label_at=None):
        """Retry / error loop: curved 1.8 pt #C2185B with label 'retry'. bend = control point offset (dx, dy)."""
        c = ROLE["err"][0]
        tag = "arrow:retry"
        (x0, y0), (x1, y1) = p0, p1
        cx, cy = (x0 + x1) / 2 + bend[0], (y0 + y1) / 2 + bend[1]
        # end direction = from control point to p1
        L = ((x1 - cx) ** 2 + (y1 - cy) ** 2) ** 0.5
        ux, uy = (x1 - cx) / L, (y1 - cy) / L
        hl = 2.6
        ex, ey = x1 - ux * hl * 0.9, y1 - uy * hl * 0.9
        self.add(f'<path d="M{fmt(x0)},{fmt(y0)} Q{fmt(cx)},{fmt(cy)} {fmt(ex)},{fmt(ey)}" fill="none" '
                 f'stroke="{self.col(c, tag)}" stroke-width="{fmt(1.8 * PT)}"/>')
        self._head(x1, y1, ux, uy, hl, hl * 0.85, c, tag)
        pts = [(x0, y0)] + [((1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t * t * x1,
                             (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t * t * y1) for t in (0.25, 0.5, 0.75)] + [p1]
        owner = None
        if label:
            lx, ly = label_at or (0.25 * x0 + 0.5 * cx + 0.25 * x1, 0.25 * y0 + 0.5 * cy + 0.25 * y1)
            owner = self.pill(lx, ly, label, 7, color=c, italic=True, tag="arrow:retry")
        self._record_arrow("retry", pts, owner)

    def loop(self, p0, p1, bend, role, label=None, label_at=None):
        """Search / update loop: large curved 2.5 pt arrow, gradient stage colour -> its 40 % tint."""
        base = ROLE[role][0]
        gid = self.uid("g")
        (x0, y0), (x1, y1) = p0, p1
        cx, cy = (x0 + x1) / 2 + bend[0], (y0 + y1) / 2 + bend[1]
        light = mix(base, 0.40)
        self.defs.append(f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="{fmt(x0)}" y1="{fmt(y0)}" '
                         f'x2="{fmt(x1)}" y2="{fmt(y1)}"><stop offset="0" stop-color="{self.col(base, "arrow:loop")}"/>'
                         f'<stop offset="1" stop-color="{self.col(light, "arrow:loop")}"/></linearGradient>')
        L = ((x1 - cx) ** 2 + (y1 - cy) ** 2) ** 0.5
        ux, uy = (x1 - cx) / L, (y1 - cy) / L
        hl = 3.4
        ex, ey = x1 - ux * hl * 0.9, y1 - uy * hl * 0.9
        self.add(f'<path d="M{fmt(x0)},{fmt(y0)} Q{fmt(cx)},{fmt(cy)} {fmt(ex)},{fmt(ey)}" fill="none" '
                 f'stroke="url(#{gid})" stroke-width="{fmt(2.5 * PT)}" stroke-linecap="round"/>')
        self._head(x1, y1, ux, uy, hl, hl * 0.95, light, "arrow:loop")
        pts = [(x0, y0)] + [((1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t * t * x1,
                             (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t * t * y1) for t in (0.25, 0.5, 0.75)] + [p1]
        owner = None
        if label:
            lx, ly = label_at or (0.25 * x0 + 0.5 * cx + 0.25 * x1, 0.25 * y0 + 0.5 * cy + 0.25 * y1)
            owner = self.pill(lx, ly, label, 7, color=base, italic=True, tag="arrow:loop")
        self._record_arrow("loop", pts, owner)

    def _arrow_label(self, pts, label, at, mono, color):
        if at is None:
            (xa, ya), (xb, yb) = pts[0], pts[1]
            at = ((xa + xb) / 2, (ya + yb) / 2)
        return self.pill(at[0], at[1], label, 6.5 if mono else 7, color=color if color != ARROW else TEXT,
                         italic=not mono, mono=mono, tag="arrow:label")

    def pill(self, x, y, s, size=7, color=TEXT, italic=True, mono=False, tag="pill", border=None):
        """Arrow label on a white pill, centred at (x, y)."""
        fam = "mono" if mono else "sans"
        w = text_width(s, size, fam, "normal", italic)
        h = size * PT * 1.45
        self.rect(x - w / 2 - 1.0, y - h / 2, w + 2.0, h, WHITE, border, 0.5 if border else 0, r=h / 2, tag=tag)
        owner = f"pill:{s}"
        self.text(x, y, s, size, color=color, weight="normal", anchor="middle", family=fam, italic=italic, tag=tag,
                  owner=owner)
        return owner

    # ------------------------------------------------------------------ real content
    def code(self, x, y, w, lines, kind="json", size=6.2, title=None, role="py", source=None, desc=None,
             real_kind=None):
        """Real code / JSON / text, monospace, <= 8 lines. Returns the box."""
        assert len(lines) <= 8, "code and JSON insets have at most 8 lines"
        base = ROLE[role][0]
        lh = size * PT * 1.32
        top_pad = 1.0 + (size * PT * 1.5 if title else 0)
        h = top_pad + len(lines) * lh + 1.0
        tag = f"code:{role}"
        self.rect(x + 0.6, y + 0.6, w, h, "#000000", r=1.5, tag="shadow", opacity=0.15)
        self.rect(x, y, w, h, WHITE, base, 0.8, r=1.5, tag=tag)
        if title:
            tw = text_width(title, 6.5, "mono", "bold")
            self.rect(x, y, tw + 3.0, size * PT * 1.5 + 0.6, base, None, r=1.5, tag=tag)
            self.text(x + 1.5, y + (size * PT * 1.5 + 0.6) / 2, title, 6.5, color=WHITE, family="mono", tag=tag,
                      owner=f"code:{title}")
        for i, ln in enumerate(lines):
            yy = y + top_pad + (i + 0.5) * lh
            self._code_line(x + 1.5, yy, ln, size, kind, f"code:{title or id(lines)}")
        if source:
            self.real(real_kind or {"json": "json", "py": "code", "text": "query"}[kind], desc or title or "", source)
        return Box(x, y, w, h, role, title)

    def _code_line(self, x, y, ln, size, kind, owner):
        toks = []
        if kind == "json":
            pat = re.compile(r'("(?:[^"\\]|\\.)*")(\s*:)?|(-?\d+(?:\.\d+)?(?:e-?\d+)?)|\b(true|false|null)\b|([^"\d]+?)'
                             r'(?=["\d]|\btrue\b|\bfalse\b|\bnull\b|$)|(.)')
            for m in pat.finditer(ln):
                if m.group(1):
                    toks.append((m.group(1), TEXT if m.group(2) else ROLE["data"][0], "normal"))
                    if m.group(2):
                        toks.append((m.group(2), TEXT, "normal"))
                elif m.group(3):
                    toks.append((m.group(3), ROLE["mech"][0], "normal"))
                elif m.group(4):
                    toks.append((m.group(4), ROLE["py"][0], "normal"))
                else:
                    toks.append((m.group(0), TEXT, "normal"))
        elif kind == "py":
            kw = r"\b(def|return|if|elif|else|and|or|not|in|for|import|from|None|True|False)\b"
            pat = re.compile(r"(#.*$)|(\"[^\"]*\"|'[^']*')|" + kw + r"|(\b\d+(?:\.\d+)?\b)|(\s+|\w+|.)")
            for m in pat.finditer(ln):
                if m.group(1):
                    toks.append((m.group(1), TEXT2, "normal"))
                elif m.group(2):
                    toks.append((m.group(2), ROLE["data"][0], "normal"))
                elif m.group(3):
                    toks.append((m.group(3), ROLE["py"][0], "bold"))
                elif m.group(4):
                    toks.append((m.group(4), ROLE["mech"][0], "normal"))
                else:
                    toks.append((m.group(0), TEXT, "normal"))
        else:
            toks = [(ln, TEXT, "normal")]
        hgt = size * PT
        spans = "".join(f'<tspan fill="{self.col(c, "code")}" font-weight="{wt}">{esc(t)}</tspan>'
                        for t, c, wt in toks)
        self.add(f'<text x="{fmt(x)}" y="{fmt(y + 0.35 * hgt)}" font-family="Consolas, monospace" '
                 f'font-size="{fmt(hgt)}" xml:space="preserve">{spans}</text>')
        w = text_width(ln, size, "mono", "normal")
        self.meta["texts"].append({"s": ln, "pt": size, "box": [x, y - 0.4 * hgt, x + w, y + 0.4 * hgt],
                                   "owner": owner, "tag": "code"})

    def quote(self, x, y, w, lines, size=7.5, role="llm", source=None, desc=None, icon=None, color=TEXT,
              italic=True, border=True):
        """Real query / answer text (<= 2 lines), quoted, in a speech-box. Returns the box."""
        assert len(lines) <= 2
        lh = size * PT * 1.3
        h = len(lines) * lh + 2.2
        base = ROLE[role][0]
        if border:
            self.rect(x + 0.6, y + 0.6, w, h, "#000000", r=1.8, tag="shadow", opacity=0.15)
            self.rect(x, y, w, h, WHITE, base, 0.8, r=1.8, tag=f"quote:{role}")
        tx = x + 1.6
        if icon:
            ih = min(h - 1.2, 5.5)
            tx += self.icon(icon, x + 1.2, y + (h - ih) / 2, ih) + 0.6
        for i, s in enumerate(lines):
            tw = self.text(tx, y + 1.1 + (i + 0.5) * lh, s, size, color=color, weight="normal", italic=italic,
                           tag="quote", owner=f"quote:{lines[0]}")
            assert tx + tw <= x + w - 0.8, f"quote wider than its box: {s}"
        if source:
            self.real("query", desc or lines[0], source)
        return Box(x, y, w, h, role, lines[0])

    def math(self, x, y, latex, size=9, color=TEXT, anchor="middle", source=None, desc=None, tag="math"):
        """KaTeX formula placed as an HTML overlay; (x, y) = anchor point (vertical centre)."""
        tx = {"middle": "-50%", "start": "0", "end": "-100%"}[anchor]
        self.overlay.append({"x": x, "y": y, "tx": tx, "latex": latex, "size": size, "color": self.col(color, tag)})
        self.meta["math"].append({"latex": latex, "pt": size})
        if source:
            self.real("math", desc or latex, source)

    def inset(self, svg_text, x, y, w, source, desc, kind="plot", min_pt=None):
        """matplotlib SVG (fonts as paths) placed at (x, y), width w mm (aspect kept). Returns the box."""
        m = re.search(r'viewBox="([\d.\s-]+)"', svg_text)
        vb = [float(v) for v in m.group(1).split()]
        h = w * vb[3] / vb[2]
        inner = svg_text[svg_text.index(">", svg_text.index("<svg")) + 1: svg_text.rindex("</svg>")]
        inner = prefix_ids(inner, self.uid("p"))
        for c in re.findall(r"#[0-9a-fA-F]{6}\b", inner):
            self.col(c, f"inset:{desc}")
        self.add(f'<g data-inset="{esc(desc)}"><svg x="{fmt(x)}" y="{fmt(y)}" width="{fmt(w)}" height="{fmt(h)}" '
                 f'viewBox="{m.group(1)}" overflow="visible">{inner}</svg></g>')
        self.meta["insets"].append({"desc": desc, "box": [x, y, w, h], "w_cm": round(w / 10, 2),
                                    "h_cm": round(h / 10, 2), "min_pt": min_pt})
        self.real(kind, desc, source)
        return Box(x, y, w, h, None, desc)

    def real(self, kind, desc, source):
        srcs = source if isinstance(source, list) else [source]
        self.meta["real"].append({"kind": kind, "desc": desc, "sources": srcs})

    # ------------------------------------------------------------------ laminate
    def laminate(self, x, y, w, h, angles, label_every=False, vertical=False, gap=0.0, tag="ply", source=None):
        """Stacking sequence drawn as coloured plies (0 #0047AB, +45 #D55E00, -45 #009E73, 90 #6A1B9A)."""
        n = len(angles)
        for i, a in enumerate(angles):
            c = PLY[a]
            if vertical:   # plies as horizontal stripes, ply 1 at the bottom
                hh = h / n
                self.rect(x, y + h - (i + 1) * hh, w, hh - gap, c, tag=f"ply:{a}")
            else:          # plies as vertical stripes, ply 1 on the left
                ww = w / n
                self.rect(x + i * ww, y, ww - gap, h, c, tag=f"ply:{a}")
        self.meta["ply_drawings"].append({"angles": list(angles), "colors": {str(k): v for k, v in PLY.items()}})
        if source:
            self.real("laminate", f"stacking sequence ({n} plies)", source)

    def legend_arrows(self, x, y, kinds, labels, step=None):
        """Legend for arrow styles (needed when >= 3 styles are used)."""
        xx = x
        for k, lab in zip(kinds, labels):
            if k == "stage":
                self.add(f'<path d="M{fmt(xx)},{fmt(y - 0.9)} H{fmt(xx + 3.2)} V{fmt(y - 1.9)} L{fmt(xx + 5.6)},'
                         f'{fmt(y)} L{fmt(xx + 3.2)},{fmt(y + 1.9)} V{fmt(y + 0.9)} H{fmt(xx)} Z" '
                         f'fill="{self.col(ARROW, "legend")}"/>')
            elif k == "flow":
                self._poly([(xx, y), (xx + 6, y)], ARROW, 1.0, tag="legend", head=2.0)
            elif k.startswith("tool"):
                role = k.split(":")[1] if ":" in k else "py"
                self._poly([(xx, y), (xx + 6, y)], ROLE[role][0], 1.0, dash=(3, 2), tag="legend", head=2.0)
            elif k == "retry":
                c = ROLE["err"][0]
                self.add(f'<path d="M{fmt(xx)},{fmt(y + 0.8)} Q{fmt(xx + 3)},{fmt(y - 2.2)} {fmt(xx + 4.6)},'
                         f'{fmt(y + 0.2)}" fill="none" stroke="{self.col(c, "legend")}" '
                         f'stroke-width="{fmt(1.8 * PT)}"/>')
                self._head(xx + 6, y + 1.0, 0.8, 0.6, 2.0, 1.7, c, "legend")
            elif k.startswith("loop"):
                role = k.split(":")[1]
                self.add(f'<path d="M{fmt(xx)},{fmt(y + 0.8)} Q{fmt(xx + 3)},{fmt(y - 2.2)} {fmt(xx + 4.6)},'
                         f'{fmt(y + 0.2)}" fill="none" stroke="{self.col(ROLE[role][0], "legend")}" '
                         f'stroke-width="{fmt(2.5 * PT)}" stroke-linecap="round"/>')
                self._head(xx + 6, y + 1.0, 0.8, 0.6, 2.2, 2.0, self.col(mix(ROLE[role][0], 0.4), "legend"),
                           "legend")
            xx += 7.2
            w = self.text(xx, y, lab, 7, color=TEXT2, weight="normal", tag="legend", owner="legend")
            xx += w + (step or 4.0)
        old = self.meta["legend"] or {"kinds": [], "labels": []}
        self.meta["legend"] = {"kinds": old["kinds"] + list(kinds), "labels": old["labels"] + list(labels)}
        return xx

    # ------------------------------------------------------------------ output
    def save(self):
        os.makedirs(BUILD, exist_ok=True)
        math_html = render_katex([o["latex"] for o in self.overlay]) if self.overlay else []
        katex_css = os.path.join(NODE_MODULES, "katex", "dist", "katex.min.css").replace("\\", "/")
        ov = []
        for o, mh in zip(self.overlay, math_html):
            ov.append(f'<div class="m" style="left:{fmt(o["x"])}mm;top:{fmt(o["y"])}mm;font-size:{o["size"]}pt;'
                      f'color:{o["color"]};transform:translate({o["tx"]},-50%)">{mh}</div>')
        page = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8">
<!-- {esc(self.question)} -->
<link rel="stylesheet" href="file:///{katex_css}">
<style>
@page {{ size: 175mm {fmt(self.H)}mm; margin: 0; }}
html, body {{ margin: 0; padding: 0; width: 175mm; height: {fmt(self.H)}mm; background: #FFFFFF; overflow: hidden; }}
#fig {{ position: relative; width: 175mm; height: {fmt(self.H)}mm; }}
#fig > svg {{ position: absolute; left: 0; top: 0; }}
.m {{ position: absolute; white-space: nowrap; line-height: 1; }}
.m .katex {{ font-size: 1em; }}
</style></head>
<body><div id="fig">
<svg xmlns="http://www.w3.org/2000/svg" width="175mm" height="{fmt(self.H)}mm" viewBox="0 0 175 {fmt(self.H)}">
<defs>{"".join(self.defs)}</defs>
{chr(10).join(self.svg)}
</svg>
{chr(10).join(ov)}
</div></body></html>
"""
        with open(os.path.join(BUILD, self.name + ".html"), "w", encoding="utf-8", newline="\n") as f:
            f.write(page)
        self.meta["out_name"] = self.out_name
        with open(os.path.join(BUILD, self.name + ".meta.json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump(self.meta, f, indent=1, ensure_ascii=False)
        return os.path.join(BUILD, self.name + ".html")


def mix(hexcol, t):
    """Tint: t = share of the colour (0 = white, 1 = full colour)."""
    c = hexcol.lstrip("#")
    r, g, b = (int(c[i:i + 2], 16) for i in (0, 2, 4))
    f = lambda v: round(255 - t * (255 - v))  # noqa: E731
    return f"#{f(r):02X}{f(g):02X}{f(b):02X}"


def render_katex(latex_list):
    """KaTeX (tools/figures/node_modules/katex) -> HTML strings."""
    js = ("const katex=require(process.argv[1]);let s='';process.stdin.on('data',d=>s+=d);"
          "process.stdin.on('end',()=>{const a=JSON.parse(s);"
          "console.log(JSON.stringify(a.map(t=>katex.renderToString(t,{output:'html',throwOnError:true}))));});")
    out = subprocess.run(["node", "-e", js, os.path.join(NODE_MODULES, "katex")], input=json.dumps(latex_list),
                         capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(out.stdout)


def rel(path):
    """Repository-relative path of a source file (for the 'real content' records)."""
    return os.path.relpath(path, ROOT).replace("\\", "/")
