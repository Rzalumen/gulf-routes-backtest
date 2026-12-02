"""Atlantic Crossings card (brutalist military style). Usage: python3 make_card.py data.json out.png
data.json: {"title_period": "7 DAYS", "meta": "US MILITARY · 24 NOV 19:00 → 01 DEC 19:00 ET",
            "rows": [["C-17", 19, 6], ...]}   # [type, to Europe, to US]
"""
import json, sys, pathlib, html as H
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
F = HERE / "node_modules/@fontsource"

def font(fam, file, w):
    return f"@font-face{{font-family:'{fam}';src:url('file://{F}/{file}') format('woff2');font-weight:{w}}}"

CSS = "".join([
    font("BC", "barlow-condensed/files/barlow-condensed-latin-600-normal.woff2", 600),
    font("BC", "barlow-condensed/files/barlow-condensed-latin-800-normal.woff2", 800),
    font("PM", "ibm-plex-mono/files/ibm-plex-mono-latin-400-normal.woff2", 400),
    font("PM", "ibm-plex-mono/files/ibm-plex-mono-latin-600-normal.woff2", 600),
]) + """
*{margin:0;padding:0;box-sizing:border-box}
:root{--bg:#0d110e;--ink:#e9e6dc;--dim:#6f7a70;--rule:#253028;--acc:#f2a900}
body{width:1800px;height:1500px;background:var(--bg);color:var(--ink);font-family:'PM';overflow:hidden}
.top{position:absolute;left:90px;right:90px;top:70px;display:flex;justify-content:space-between;align-items:flex-end;padding-bottom:34px;border-bottom:3px solid var(--rule)}
.ttl{position:relative;padding-left:44px}
.bar{position:absolute;left:0;top:0;width:10px;height:150px;background:var(--acc)}
.kick{font:600 32px/1 'PM';letter-spacing:.18em;color:var(--acc)}
h1{font:800 150px/.9 'BC';letter-spacing:.005em;text-transform:uppercase;margin-top:18px;white-space:nowrap}
h1 .ar{color:var(--acc);font-family:'PM';font-weight:600;font-size:.6em;vertical-align:.14em;margin:0 .04em}
.sub{font:800 48px/1 'BC';letter-spacing:.02em;text-transform:uppercase;margin-top:16px}
.meta{font:400 28px/1 'PM';color:var(--dim);margin-top:18px;letter-spacing:.04em}
.stats{display:flex;gap:70px}
.stat{text-align:left}
.lab{font:800 40px/1 'BC';letter-spacing:.06em;color:var(--ink)}
.num{font:800 220px/.8 'BC';margin-top:14px}
.num.a{color:var(--acc)}
.tabs{position:absolute;left:90px;right:90px;top:520px;display:grid;grid-template-columns:1fr;column-gap:80px}
.tabs.two{grid-template-columns:1fr 1fr}
table{width:100%;border-collapse:collapse;align-self:start}
th{font:800 36px/1 'BC';letter-spacing:.06em;color:var(--acc);text-align:right;padding:0 0 16px;border-bottom:3px solid var(--acc)}
th:first-child{text-align:left}
td{font:600 42px/1 'BC';letter-spacing:.02em;padding:15px 0;border-top:2px solid var(--rule);text-align:right;white-space:nowrap}
td:first-child{text-align:left}
td.n{font:600 38px/1 'PM'}
td.z{color:var(--dim)}
.tag{font:800 .5em/1 'PM';letter-spacing:.1em;color:var(--bg);background:var(--acc);padding:.25em .45em .2em;vertical-align:.35em;margin-left:.35em}
tr:last-child td{border-bottom:2px solid var(--rule)}
.foot{position:absolute;left:90px;right:90px;bottom:44px;display:flex;justify-content:space-between;font:400 22px/1 'PM';letter-spacing:.12em;color:var(--dim)}
.foot b{font-weight:600;color:var(--ink)}
"""

def build(d):
    rows = sorted(d["rows"], key=lambda r: (-(r[1] + r[2]), -r[1], r[0]))
    TANKERS = ("KC-135R", "KC-46A")  # Reza 2 Dec 2026: only these two are grouped + tagged
    tk = [r for r in rows if r[0].upper() in TANKERS]
    if tk:  # tankers together, under the first (biggest) tanker
        i = rows.index(tk[0]); rest = [r for r in rows if r not in tk]
        rows = rest[:i] + tk + rest[i:]
    E = sum(r[1] for r in rows); W = sum(r[2] for r in rows)
    def cell(v):
        return '<td class="n z">—</td>' if not v else f'<td class="n">{v}</td>'
    def tr(r):
        tag = ' <span class="tag">TANKER</span>' if r[0].upper() in ("KC-135R", "KC-46A") else ''
        return f"<tr><td>{H.escape(r[0])}{tag}</td>{cell(r[1])}{cell(r[2])}</tr>"
    head = "<tr><th>AIRCRAFT</th><th>US → EUR</th><th>EUR → US</th></tr>"
    if not rows:
        halves = [[]]
    elif len(rows) <= 8:
        halves = [rows]
    else:
        k = (len(rows) + 1) // 2; halves = [rows[:k], rows[k:]]
    tabs = "".join(f'<table>{head}{"".join(tr(r) for r in h) or "<tr><td>NONE SEEN</td><td class=n>—</td><td class=n>—</td></tr>"}</table>' for h in halves)
    n = max(len(h) for h in halves)
    fs = 56 if n <= 6 else 50 if n <= 8 else 47 if n <= 10 else 42
    extra = f"td{{font-size:{fs}px}}td.n{{font-size:{fs-4}px}}"
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{CSS}{extra}</style></head><body>
<div class="top">
 <div class="ttl"><div class="bar"></div>
  <div class="kick">{H.escape(d['title_period'])}</div>
  <h1>US <span class="ar">⇄</span> Europe</h1>
  <div class="sub">US military flights across the Atlantic</div>
  <div class="meta">{H.escape(d['meta'].split(' · ', 1)[-1])}</div>
 </div>
 <div class="stats">
  <div class="stat"><div class="lab">US → EUROPE</div><div class="num a">{E}</div></div>
  <div class="stat"><div class="lab">EUROPE → US</div><div class="num">{W}</div></div>
 </div>
</div>
<div class="tabs{' two' if len(halves) > 1 else ''}">{tabs}</div>
<div class="foot"><span>SOURCE · GULF ALERTS MOVEMENT LOG · VISIBLE TRANSPONDERS ONLY</span><b>T.ME/GULFSITUATION</b></div>
</body></html>"""

if __name__ == "__main__":
    d = json.load(open(sys.argv[1]))
    page_html = build(d)
    (HERE / "card.html").write_text(page_html)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--allow-file-access-from-files"])
        pg = b.new_page(viewport={"width": 1800, "height": 1500}, device_scale_factor=2)
        pg.goto(f"file://{HERE}/card.html"); pg.wait_for_timeout(400)
        pg.screenshot(path=sys.argv[2]); b.close()
