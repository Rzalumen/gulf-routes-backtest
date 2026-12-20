"""LAUNCH COUNT weekly card (dark channel style). python3 week.py data.json out.png"""
import json, sys, pathlib, base64
from playwright.sync_api import sync_playwright
HERE = pathlib.Path(__file__).resolve().parent
F = HERE / "node_modules/@fontsource"
LOGO = base64.b64encode((HERE / "logo.png").read_bytes()).decode()
def font(fam, f, w): return f"@font-face{{font-family:'{fam}';src:url('file://{F}/{f}') format('woff2');font-weight:{w}}}"
C = {"M": "#c0392b", "D": "#d4a017", "A": "#e9e6dc"}  # Reza 20 Dec: missiles red, drones gold, air defense white
ICO = {  # solid silhouettes, drawn by us (icons.md); A = air-defense launcher
 "M": ('0 0 40 90', '<path d="M14 26 L20 0 L26 26 Z"/><rect x="14" y="25" width="12" height="57"/><path d="M14 66 L2 86 L14 82 Z"/><path d="M26 66 L38 86 L26 82 Z"/>'),
 "D": ('50 32 100 100', '<path d="M100 36 Q105 39 105.5 50 L106 58 L146 110 L146 120 L106 120 L106 125 L94 125 L94 120 L54 120 L54 110 L94 58 L94.5 50 Q95 39 100 36 Z"/><rect x="51" y="96" width="4" height="28"/><rect x="145" y="96" width="4" height="28"/><rect x="87" y="127" width="26" height="3"/>'),
 "A": ('0 0 100 70', '<rect x="4" y="50" width="80" height="10" rx="2"/><circle cx="18" cy="64" r="6"/><circle cx="40" cy="64" r="6"/><circle cx="68" cy="64" r="6"/><path d="M30 50 L36 40 L50 40 L50 50 Z"/><g transform="rotate(-38 46 40)"><rect x="40" y="20" width="56" height="8" rx="2"/><rect x="40" y="30" width="56" height="8" rx="2"/></g><rect x="64" y="40" width="20" height="10"/>'),
}
def icon(k, h, col=None):
    vb, body = ICO[k]
    return f'<svg viewBox="{vb}" style="height:{h}px;fill:{col or C[k]};vertical-align:middle">{body}</svg>'
CSS = "".join([font("BC","barlow-condensed/files/barlow-condensed-latin-600-normal.woff2",600),
 font("BC","barlow-condensed/files/barlow-condensed-latin-800-normal.woff2",800),
 font("PM","ibm-plex-mono/files/ibm-plex-mono-latin-400-normal.woff2",400),
 font("PM","ibm-plex-mono/files/ibm-plex-mono-latin-600-normal.woff2",600)]) + """
*{margin:0;padding:0;box-sizing:border-box}
body{width:1056px;height:816px;background:#0d110e;color:#e9e6dc;font-family:'PM';overflow:hidden;position:relative}
.top{position:absolute;left:40px;right:40px;top:26px;height:178px;border-bottom:2px solid #253028;display:flex;justify-content:space-between}
.brand{display:flex;align-items:center;gap:12px;font:600 15px/1 'PM';letter-spacing:.18em;color:#9aa39b}
.brand img{width:46px;height:46px}
h1{font:800 54px/.95 'BC';margin-top:12px;letter-spacing:.01em}
.when{font:600 40px/1 'BC';color:#e9e6dc;margin-top:6px;letter-spacing:.02em}
.when span{font:600 18px/1 'PM';color:#9aa39b;letter-spacing:.12em;margin-left:12px;vertical-align:middle}
.stats{display:flex;gap:30px;align-items:flex-end;padding-bottom:16px}
.st .l{font:800 21px/1 'BC';letter-spacing:.05em;display:flex;align-items:center;gap:8px}
.st .n{font:800 84px/.85 'BC';margin-top:8px}
.chart{position:absolute;left:40px;top:222px;width:650px;height:540px}
.side{position:absolute;left:720px;top:222px;width:296px}
.side h2{font:800 23px/1 'BC';letter-spacing:.06em;color:#c0392b;border-bottom:2px solid #c0392b;padding-bottom:8px;display:flex;gap:8px;align-items:center}
.row{display:flex;justify-content:space-between;font:600 27px/1 'BC';padding:8px 0;border-bottom:1px solid #253028}
.row b{font:600 24px/1 'PM'}
.row.dim{color:#7d877e}
.note{font:400 14px/1.4 'PM';color:#9aa39b;margin-top:14px}
.foot{position:absolute;left:40px;right:40px;bottom:20px;display:flex;justify-content:space-between;font:400 13px/1 'PM';letter-spacing:.1em;color:#7d877e}
.foot b{font-weight:600;color:#e9e6dc;font-size:15px}
"""
def chart(days):
    W, H = 650, 540
    x0, top, base = 70, 40, 352           # plot area; numbers table below base
    mx = max(sum(d[1:]) for d in days)
    step = 50 if mx > 150 else 25
    ymax = -(-mx // step) * step
    sc = (base - top) / ymax
    cw = (W - x0) / len(days); bw = cw * .62
    s = [f'<svg width="{W}" height="{H}" xmlns="http://www.w3.org/2000/svg" font-family="PM">']
    for v in range(0, ymax + 1, step):
        y = base - v * sc
        s.append(f'<line x1="{x0}" x2="{W}" y1="{y:.1f}" y2="{y:.1f}" stroke="#253028" stroke-width="{2 if v==0 else 1}"/>')
        s.append(f'<text x="{x0-10}" y="{y+4:.1f}" font-size="14" fill="#6f7a70" text-anchor="end">{v}</text>')
    rows_y = {"M": base + 78, "D": base + 128, "A": base + 178}
    for k, y in rows_y.items():
        vb, body = ICO[k]; a, b, w, h = map(float, vb.split()); z = 34 / h
        s.append(f'<g transform="translate({x0-40 - w*z/2:.1f},{y-26}) scale({z:.3f}) translate({-a},{-b})" fill="{C[k]}">{body}</g>')
        s.append(f'<line x1="{x0}" x2="{W}" y1="{y+16}" y2="{y+16}" stroke="#253028"/>')
    for i, (lab, m, d, a) in enumerate(days):
        cx = x0 + cw * i + cw / 2; y = base; above = []
        for k, v in (("M", m), ("D", d), ("A", a)):
            if not v: continue
            h = v * sc; y -= h
            s.append(f'<rect x="{cx-bw/2:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{h:.1f}" fill="{C[k]}"/>')
            if h >= 24:
                s.append(f'<text x="{cx:.1f}" y="{y+h/2+7:.1f}" font-size="20" font-weight="600" fill="#0d110e" text-anchor="middle">{v}</text>')
            else: above.append((k, v))
        ty = y - 8
        for k, v in above:  # segments too thin: own number above the column, in its colour
            s.append(f'<text x="{cx:.1f}" y="{ty:.1f}" font-size="20" font-weight="600" fill="{C[k]}" text-anchor="middle">{v}</text>'); ty -= 22
        s.append(f'<text x="{cx:.1f}" y="{base+32}" font-family="BC" font-size="23" font-weight="800" fill="#c9c6bc" text-anchor="middle" letter-spacing="1">{lab}</text>')
        for k, v in (("M", m), ("D", d), ("A", a)):
            s.append(f'<text x="{cx:.1f}" y="{rows_y[k]+2}" font-size="26" font-weight="600" fill="{C[k] if v else "#4a544b"}" text-anchor="middle">{v}</text>')
    s.append('</svg>')
    return "".join(s)
def build(d):
    t = [sum(x[i] for x in d["days"]) for i in (1, 2, 3)]
    st = "".join(f'<div class="st"><div class="l" style="color:{C[k]}">{icon(k,30)}{lab}</div><div class="n" style="color:{C[k]}">{t[i]}</div></div>'
                 for i, (k, lab) in enumerate((("M","MISSILES"),("D","DRONES"),("A","AIR DEFENSE"))))
    sites = "".join(f'<div class="row{" dim" if p.startswith("(") else ""}"><span>{p.strip("()").upper()}</span><b>{n}</b></div>' for p, n in d["sites"])
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>
<div class="top"><div><div class="brand"><img src="data:image/png;base64,{LOGO}">GULF SITUATION LIVE</div>
<h1>IRAN LAUNCH COUNT</h1><div class="when">{d['when']}<span>{d['span']}</span></div></div><div class="stats">{st}</div></div>
<div class="chart">{chart(d['days'])}</div>
<div class="side"><h2>{icon('M',24,'#c0392b')}MISSILES BY PLACE</h2>{sites}
<div class="note">{d['note']}</div></div>
<div class="foot"><span>COUNTS NOT CONFIRMED · DAYS IN UTC</span><b>T.ME/GULFSITUATION</b></div>
</body></html>"""
if __name__ == "__main__":
    d = json.load(open(sys.argv[1])); (HERE / "week.html").write_text(build(d))
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--allow-file-access-from-files"])
        pg = b.new_page(viewport={"width": 1056, "height": 816}, device_scale_factor=3)
        pg.goto(f"file://{HERE}/week.html"); pg.wait_for_timeout(500); pg.screenshot(path=sys.argv[2]); b.close()
