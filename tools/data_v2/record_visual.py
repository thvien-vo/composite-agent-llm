"""record_visual.py - record what the page image shows for values waiting on a visual check.

  venv_data\\Scripts\\python.exe -I tools\\data_v2\\record_visual.py <image stem> [material:]prop/pick=value ... [--note text]

The image stem is the name of a crop written by render_checks.py (work/img/checks/<stem>.png). Each key is resolved from
work/pending_visual.csv (material, property, pick, source, page) and appended to deliverables/data_v2/visual_checks.csv;
'absent' records a value that is not printed on the page. An optional 'material:' prefix picks one material when a
page carries several (e.g. AS4:Xt/first=2207)."""
import csv, datetime, os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
DV2 = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "deliverables", "data_v2")
stem, items = sys.argv[1], sys.argv[2:]
note = ""
if "--note" in items:
    i = items.index("--note"); note = " ".join(items[i + 1:]); items = items[:i]
pend = list(csv.DictReader(open(os.path.join(DV2, "work", "pending_visual.csv"), encoding="utf-8")))
page = int(stem.rsplit("_p", 1)[1])
pdfstem = stem.rsplit("_p", 1)[0]
cands = [p for p in pend if int(p["page"]) == page and os.path.splitext(os.path.basename(p["pdf"]))[0] == pdfstem]
path = os.path.join(DV2, "visual_checks.csv")
new = not os.path.exists(path)
now = datetime.datetime.now().isoformat(timespec="seconds")
with open(path, "a", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    if new:
        w.writerow(["key", "value_seen", "image", "checked_at", "note"])
    for it in items:
        k, v = it.split("=")
        mat = ""
        if ":" in k:
            mat, k = k.split(":")
        prop, pick = k.split("/")
        hits = [c for c in cands if c["property"] == prop and c["pick"] == pick and mat in c["key"].split("|")[0]]
        if not hits:
            print("NO PENDING KEY for", stem, it); continue
        for h in hits:
            w.writerow([h["key"], v, f"work/img/checks/{stem}.png", now, note])
            print("ok", h["key"], v, "(A=%s B=%s)" % (h["A"], h["B"]))
