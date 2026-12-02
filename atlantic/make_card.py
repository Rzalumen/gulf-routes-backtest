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
body{width:1800px;height:1200px;background:var(--bg);color:var(--ink);font-family:'PM';overflow:hidden}
.wrap{position:absolute;inset:80px 90px 120px 90px;display:grid;grid-template-columns:690px 1fr;column-gap:90px}
.bar{position:absolute;left:0;top:0;width:10px;height:150px;background:var(--acc)}
.left{position:relative;padding-left:44px;display:flex;flex-direction:column}
.kick{font:600 30px/1 'PM';letter-spacing:.18em;color:var(--acc)}
h1{font:800 176px/.86 'BC';letter-spacing:.005em;text-transform:uppercase;margin-top:22px}
h1 .ar{color:var(--acc);font-family:'PM';font-weight:600;font-size:.62em;vertical-align:.12em;margin:0 .06em}
.sub{font:800 50px/1.05 'BC';letter-spacing:.02em;text-transform:uppercase;margin-top:22px}
.meta{font:400 26px/1.35 'PM';color:var(--dim);margin-top:26px;letter-spacing:.04em}
.stats{margin-top:auto;display:grid;grid-template-columns:1fr 1fr;border-top:2px solid var(--rule)}
.stat{padding-top:26px}
.stat+.stat{border-left:2px solid var(--rule);padding-left:40px}
.lab{font:800 40px/1 'BC';letter-spacing:.06em;color:var(--ink)}
.num{font:800 230px/.8 'BC';margin-top:16px}
.num.a{color:var(--acc)}
table{width:100%;border-collapse:collapse;align-self:start}
th{font:800 40px/1 'BC';letter-spacing:.06em;color:var(--acc);text-align:right;padding:0 0 18px;border-bottom:3px solid var(--acc)}
th:first-child{text-align:left}
td{font:600 44px/1 'BC';letter-spacing:.02em;padding:15px 0;border-top:2px solid var(--rule);text-align:right}
td:first-child{text-align:left}
td.n{font:600 40px/1 'PM'}
td.z{color:var(--dim)}
tr:last-child td{border-bottom:2px solid var(--rule)}
.foot{position:absolute;left:90px;right:90px;bottom:44px;display:flex;justify-content:space-between;font:400 22px/1 'PM';letter-spacing:.12em;color:var(--dim)}
.foot b{font-weight:600;color:var(--ink)}
"""

def build(d):
    rows = sorted(d["rows"], key=lambda r: (-(r[1] + r[2]), -r[1], r[0]))
    E = sum(r[1] for r in rows); W = sum(r[2] for r in rows)
    def cell(v):
        return f'<td class="n z">—</td>' if not v else f'<td class="n">{v}</td>'
    trs = "".join(f"<tr><td>{H.escape(r[0])}</td>{cell(r[1])}{cell(r[2])}</tr>" for r in rows) \
        or '<tr><td>NONE SEEN</td><td class="n z">—</td><td class="n z">—</td></tr>'
    comp = len(rows) > 13
    extra = "td{font-size:32px;padding:5px 0}td.n{font-size:29px}th{padding-bottom:12px;font-size:38px}.num{font-size:210px}" if comp else ""
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{CSS}{extra}</style></head><body>
<div class="wrap">
 <div class="left"><div class="bar"></div>
  <div class="kick">{H.escape(d['title_period'])}</div>
  <h1>US <span class="ar">⇄</span><br>Europe</h1>
  <div class="sub">US military flights<br>across the Atlantic</div>
  <div class="meta">{H.escape(d['meta'].split(' · ', 1)[-1])}</div>
  <div class="stats">
   <div class="stat"><div class="lab">US → EUROPE</div><div class="num a">{E}</div></div>
   <div class="stat"><div class="lab">EUROPE → US</div><div class="num">{W}</div></div>
  </div>
 </div>
 <table><tr><th>AIRCRAFT</th><th>US → EUROPE</th><th>EUROPE → US</th></tr>{trs}</table>
</div>
<div class="foot"><span>SOURCE · GULF ALERTS MOVEMENT LOG · VISIBLE TRANSPONDERS ONLY</span><b>T.ME/GULFSITUATION</b></div>
</body></html>"""

if __name__ == "__main__":
    d = json.load(open(sys.argv[1]))
    page_html = build(d)
    (HERE / "card.html").write_text(page_html)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--allow-file-access-from-files"])
        pg = b.new_page(viewport={"width": 1800, "height": 1200}, device_scale_factor=2)
        pg.goto(f"file://{HERE}/card.html"); pg.wait_for_timeout(400)
        pg.screenshot(path=sys.argv[2]); b.close()
