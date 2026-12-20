"""LAUNCH COUNT weekly card (dark channel style). python3 week.py data.json out.png"""
import json, sys, pathlib, base64
from playwright.sync_api import sync_playwright
HERE = pathlib.Path(__file__).resolve().parent
F = HERE / "node_modules/@fontsource"
LOGO = base64.b64encode((HERE / "logo.png").read_bytes()).decode()
def font(fam, f, w): return f"@font-face{{font-family:'{fam}';src:url('file://{F}/{f}') format('woff2');font-weight:{w}}}"
C = {"M": "#e5484d", "D": "#f2a900", "A": "#4ea8de"}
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
.top{position:absolute;left:40px;right:40px;top:30px;height:150px;border-bottom:2px solid #253028;display:flex;justify-content:space-between}
.brand{display:flex;align-items:center;gap:10px;font:600 13px/1 'PM';letter-spacing:.2em;color:#9aa39b}
.brand img{width:34px;height:34px;border:1px solid #253028}
.kick{font:600 15px/1 'PM';letter-spacing:.16em;color:#f2a900;margin-top:14px}
h1{font:800 64px/.95 'BC';margin-top:8px;letter-spacing:.01em}
.stats{display:flex;gap:26px;align-items:flex-end;padding-bottom:16px}
.st .l{font:800 17px/1 'BC';letter-spacing:.06em;display:flex;align-items:center;gap:7px}
.st .n{font:800 78px/.85 'BC';margin-top:8px}
.chart{position:absolute;left:40px;top:205px;width:640px;height:545px}
.side{position:absolute;left:715px;top:205px;width:301px}
.side h2{font:800 20px/1 'BC';letter-spacing:.08em;color:#f2a900;border-bottom:2px solid #f2a900;padding-bottom:8px;display:flex;gap:8px;align-items:center}
.row{display:flex;justify-content:space-between;font:600 24px/1 'BC';padding:9px 0;border-bottom:1px solid #253028}
.row b{font:600 21px/1 'PM'}
.row.dim{color:#7d877e}
.note{font:400 12px/1.45 'PM';color:#7d877e;margin-top:16px}
.foot{position:absolute;left:40px;right:40px;bottom:22px;display:flex;justify-content:space-between;font:400 11px/1 'PM';letter-spacing:.12em;color:#6f7a70}
.foot b{font-weight:600;color:#e9e6dc}
"""
def chart(days):
    W, H = 640, 545
    x0, top, base = 62, 34, 365           # plot area; numbers table below base
    mx = max(sum(d[1:]) for d in days)
    step = 50 if mx > 150 else 25
    ymax = -(-mx // step) * step
    sc = (base - top) / ymax
    cw = (W - x0) / len(days); bw = cw * .56
    s = [f'<svg width="{W}" height="{H}" xmlns="http://www.w3.org/2000/svg" font-family="PM">']
    for v in range(0, ymax + 1, step):
        y = base - v * sc
        s.append(f'<line x1="{x0}" x2="{W}" y1="{y:.1f}" y2="{y:.1f}" stroke="#253028" stroke-width="{2 if v==0 else 1}"/>')
        s.append(f'<text x="{x0-10}" y="{y+4:.1f}" font-size="12" fill="#6f7a70" text-anchor="end">{v}</text>')
    rows_y = {"M": base + 70, "D": base + 112, "A": base + 154}
    for k, y in rows_y.items():
        vb, body = ICO[k]; a, b, w, h = map(float, vb.split()); z = 26 / h
        s.append(f'<g transform="translate({x0-48 - w*z/2:.1f},{y-20}) scale({z:.3f}) translate({-a},{-b})" fill="{C[k]}">{body}</g>')
        s.append(f'<line x1="{x0}" x2="{W}" y1="{y+14}" y2="{y+14}" stroke="#253028"/>')
    for i, (lab, m, d, a) in enumerate(days):
        cx = x0 + cw * i + cw / 2; y = base
        for k, v in (("M", m), ("D", d), ("A", a)):
            if not v: continue
            h = v * sc; y -= h
            s.append(f'<rect x="{cx-bw/2:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{h:.1f}" fill="{C[k]}"/>')
            if h >= 17:
                s.append(f'<text x="{cx:.1f}" y="{y+h/2+5.5:.1f}" font-size="15" font-weight="600" fill="#0d110e" text-anchor="middle">{v}</text>')
        s.append(f'<text x="{cx:.1f}" y="{y-9:.1f}" font-family="BC" font-size="30" font-weight="800" fill="#e9e6dc" text-anchor="middle">{m+d+a}</text>')
        s.append(f'<text x="{cx:.1f}" y="{base+28}" font-family="BC" font-size="19" font-weight="800" fill="#9aa39b" text-anchor="middle" letter-spacing="1">{lab}</text>')
        for k, v in (("M", m), ("D", d), ("A", a)):
            s.append(f'<text x="{cx:.1f}" y="{rows_y[k]+2}" font-size="20" font-weight="600" fill="{C[k] if v else "#4a544b"}" text-anchor="middle">{v}</text>')
    s.append('</svg>')
    return "".join(s)
def build(d):
    t = [sum(x[i] for x in d["days"]) for i in (1, 2, 3)]
    st = "".join(f'<div class="st"><div class="l" style="color:{C[k]}">{icon(k,20)}{lab}</div><div class="n" style="color:{C[k]}">{t[i]}</div></div>'
                 for i, (k, lab) in enumerate((("M","MISSILES"),("D","DRONES"),("A","AIR DEFENSE"))))
    sites = "".join(f'<div class="row{" dim" if p.startswith("(") else ""}"><span>{p.strip("()").upper()}</span><b>{n}</b></div>' for p, n in d["sites"])
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>
<div class="top"><div><div class="brand"><img src="data:image/png;base64,{LOGO}">GULF SITUATION LIVE</div>
<div class="kick">{d['kick']}</div><h1>IRAN LAUNCH COUNT</h1></div><div class="stats">{st}</div></div>
<div class="chart">{chart(d['days'])}</div>
<div class="side"><h2>{icon('M',18,'#f2a900')}MISSILES BY PLACE</h2>{sites}
<div class="note">{d['note']}</div></div>
<div class="foot"><span>REPORTED LAUNCHES · COUNTS NOT CONFIRMED · DAYS IN UTC</span><b>T.ME/GULFSITUATION</b></div>
</body></html>"""
if __name__ == "__main__":
    d = json.load(open(sys.argv[1])); (HERE / "week.html").write_text(build(d))
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--allow-file-access-from-files"])
        pg = b.new_page(viewport={"width": 1056, "height": 816}, device_scale_factor=3)
        pg.goto(f"file://{HERE}/week.html"); pg.wait_for_timeout(500); pg.screenshot(path=sys.argv[2]); b.close()
