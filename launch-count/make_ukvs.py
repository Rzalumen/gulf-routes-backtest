"""Iran launches vs UKMTO reports, weekly (dark military card). python3 ukvs.py data.json out.png"""
import json, sys
from playwright.sync_api import sync_playwright
import week as W
R = "#3d8bfd"   # UKMTO: blue (Reza 20 Dec)
def chart(wk):
    Wd, H = 980, 500; x0, top, base = 64, 34, 250
    mx = max(m + d + a for _, m, d, a, u in wk); step = 250 if mx > 1000 else (200 if mx > 400 else (100 if mx > 200 else 50))
    ymax = -(-int(mx * 1.18) // step) * step; sc = (base - top) / ymax
    ut, ub = 312, 380; umax = max(w[-1] for w in wk); usc = (ub - ut) / umax
    cw = (Wd - x0 - 10) / len(wk); bw = cw * .58
    rows = {"M": 420, "D": 456, "A": 492}
    s = [f'<svg width="{Wd}" height="{H}" xmlns="http://www.w3.org/2000/svg" font-family="PM">']
    for v in range(0, ymax + 1, step):
        y = base - v * sc
        s.append(f'<line x1="{x0}" x2="{Wd-10}" y1="{y:.1f}" y2="{y:.1f}" stroke="#253028" stroke-width="{2 if v==0 else 1}"/>')
        s.append(f'<text x="{x0-10}" y="{y+5:.1f}" font-size="17" fill="#c9c6bc" text-anchor="end">{v}</text>')
    s.append(f'<text x="{x0-8}" y="{ub-20}" font-family="BC" font-size="19" font-weight="800" fill="{R}" text-anchor="end">UKMTO</text>')
    s.append(f'<line x1="{x0}" x2="{Wd-10}" y1="{ub+8}" y2="{ub+8}" stroke="#253028"/>')
    s.append(f'<g transform="translate({x0-38},{rows["M"]-24}) scale(0.3)" fill="{W.C["M"]}">{W.ICO["M"][1]}</g>')
    s.append(f'<g transform="translate({x0-48},{rows["D"]-22}) scale(0.26) translate(-50,-32)" fill="{W.C["D"]}">{W.ICO["D"][1]}</g>')
    s.append(f'<line x1="{x0}" x2="{Wd-10}" y1="{rows["M"]+12}" y2="{rows["M"]+12}" stroke="#253028"/>')
    s.append(f'<line x1="{x0}" x2="{Wd-10}" y1="{rows["D"]+12}" y2="{rows["D"]+12}" stroke="#253028"/>')
    s.append(f'<g transform="translate({x0-50},{rows["A"]-19}) scale(0.26)" fill="{W.C["A"]}">{W.ICO["A"][1]}</g>')
    pts = []
    for i, (lab, m, d, a, u) in enumerate(wk):
        cx = x0 + cw * i + cw / 2; y = base; above = []
        for col, v in ((W.C["M"], m), (W.C["D"], d), (W.C["A"], a)):
            if not v: continue
            h = v * sc; y -= h
            s.append(f'<rect x="{cx-bw/2:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{h:.1f}" fill="{col}"/>')
            if h >= 30: s.append(f'<text x="{cx:.1f}" y="{y+h/2+8:.1f}" font-size="24" font-weight="600" fill="#0d110e" text-anchor="middle">{v}</text>')
            else: above.append((col, v))
        ty = y - 7
        for col, v in above:
            s.append(f'<text x="{cx:.1f}" y="{ty:.1f}" font-size="23" font-weight="700" fill="{col}" text-anchor="middle">{v}</text>'); ty -= 25
        s.append(f'<text x="{cx:.1f}" y="{base+27}" font-family="BC" font-size="19" font-weight="800" fill="#c9c6bc" text-anchor="middle">{lab}</text>')
        s.append(f'<text x="{cx:.1f}" y="{rows["M"]+2}" font-size="29" font-weight="700" fill="{W.C["M"]}" text-anchor="middle">{m}</text>')
        s.append(f'<text x="{cx:.1f}" y="{rows["D"]+2}" font-size="29" font-weight="700" fill="{W.C["D"]}" text-anchor="middle">{d}</text>')
        s.append(f'<text x="{cx:.1f}" y="{rows["A"]+2}" font-size="29" font-weight="700" fill="{W.C["A"]}" text-anchor="middle">{a}</text>')
        pts.append((cx, ub - u * usc, u))
    s.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x,y,_ in pts)}" fill="none" stroke="{R}" stroke-width="3"/>')
    for x, y, u in pts:
        s.append(f'<rect x="{x-6:.1f}" y="{y-6:.1f}" width="12" height="12" fill="{R}" stroke="#0d110e" stroke-width="2"/>')
        s.append(f'<text x="{x:.1f}" y="{y-12:.1f}" font-size="24" font-weight="700" fill="{R}" text-anchor="middle">{u}</text>')
    s.append('</svg>'); return "".join(s)
def build(d):
    css = W.CSS + """.chart{position:absolute;left:40px;top:222px;width:980px;height:500px}
.k{display:flex;gap:22px;position:absolute;left:40px;bottom:56px;font:800 19px/1 'BC';letter-spacing:.04em}
.k i{display:inline-block;width:18px;height:18px;vertical-align:-3px;margin-right:7px}
.note2{position:absolute;right:40px;bottom:44px;width:470px;text-align:right;font:400 14px/1.35 'PM';color:#d8d5cb}
.foot{font-size:15px!important;color:#c9c6bc!important}
.when span{color:#d8d5cb!important;font-size:20px!important}
.brand{color:#d8d5cb!important}"""
    st = "".join(f'<div class="st"><div class="l" style="color:{c}">{l}</div><div class="n" style="color:{c};font-size:64px">{a}<span style="font-size:34px;color:#6f7a70;margin:0 10px">→</span>{b}</div><div style="font:600 15px/1 PM;color:#d8d5cb;margin-top:8px;letter-spacing:.06em">{d.get('statsub','OCT AVG → LAST 4 WEEKS')}</div></div>' for l, a, b, c in d["stats"])
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head><body>
<div class="top"><div><div class="brand"><img src="data:image/png;base64,{W.LOGO}">GULF SITUATION LIVE</div>
<h1 style="font-size:50px;white-space:nowrap">IRAN LAUNCHES vs UKMTO</h1><div class="when">{d['when']}<span>{d['span']}</span></div></div><div class="stats">{st}</div></div>
<div class="chart">{chart(d['weeks'])}</div>
<div class="k"><span style="color:{W.C['M']}"><i style="background:{W.C['M']}"></i>MISSILES</span><span style="color:{W.C['D']}"><i style="background:{W.C['D']}"></i>DRONES</span><span style="color:{W.C['A']}"><i style="background:{W.C['A']}"></i>AIR DEFENSE</span><span style="color:{R}"><i style="background:{R}"></i>UKMTO REPORTS</span></div>
<div class="note2">{d['note']}</div>
<div class="foot"><span>{d.get('foot','WEEKS MON–SUN · UTC · COUNTS NOT CONFIRMED')}</span><b>T.ME/GULFSITUATION</b></div>
</body></html>"""
if __name__ == "__main__":
    d = json.load(open(sys.argv[1])); open("ukvs.html", "w").write(build(d))
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--allow-file-access-from-files"])
        pg = b.new_page(viewport={"width": 1056, "height": 816}, device_scale_factor=3)
        pg.goto(f"file://{W.HERE}/ukvs.html"); pg.wait_for_timeout(500); pg.screenshot(path=sys.argv[2]); b.close()
