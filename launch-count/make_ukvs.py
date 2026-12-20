"""Iran launches vs UKMTO reports, weekly (dark military card). python3 ukvs.py data.json out.png"""
import json, sys
from playwright.sync_api import sync_playwright
import week as W
R = "#b5523f"   # UKMTO: muted signal red
def chart(wk):
    Wd, H = 980, 470; x0, top, base = 64, 40, 330
    mx = max(m + d for _, m, d, u in wk); step = 100 if mx > 300 else 50
    ymax = -(-mx // step) * step; sc = (base - top) / ymax
    umax = max(u for *_, u in wk); usc = (base - top) / (-(-umax // 5) * 5)
    cw = (Wd - x0 - 50) / len(wk); bw = cw * .58
    s = [f'<svg width="{Wd}" height="{H}" xmlns="http://www.w3.org/2000/svg" font-family="PM">']
    for v in range(0, ymax + 1, step):
        y = base - v * sc
        s.append(f'<line x1="{x0}" x2="{Wd-50}" y1="{y:.1f}" y2="{y:.1f}" stroke="#253028" stroke-width="{2 if v==0 else 1}"/>')
        s.append(f'<text x="{x0-10}" y="{y+5:.1f}" font-size="14" fill="#6f7a70" text-anchor="end">{v}</text>')
    for v in range(0, -(-umax // 5) * 5 + 1, 5):
        s.append(f'<text x="{Wd-40}" y="{base - v*usc + 5:.1f}" font-size="14" fill="{R}">{v}</text>')
    pts = []
    rows = {"L": base + 78, "U": base + 124}
    s.append(f'<g transform="translate({x0-44},{rows["L"]-26}) scale(0.38)" fill="{W.C["M"]}"><path d="M14 26 L20 0 L26 26 Z"/><rect x="14" y="25" width="12" height="57"/><path d="M14 66 L2 86 L14 82 Z"/><path d="M26 66 L38 86 L26 82 Z"/></g>')
    s.append(f'<text x="{x0-30}" y="{rows["U"]+2}" font-family="BC" font-size="20" font-weight="800" fill="{R}" text-anchor="middle">UKMTO</text>')
    for k in rows: s.append(f'<line x1="{x0}" x2="{Wd-50}" y1="{rows[k]+16}" y2="{rows[k]+16}" stroke="#253028"/>')
    for i, (lab, m, d, u) in enumerate(wk):
        cx = x0 + cw * i + cw / 2; y = base
        for col, v in ((W.C["M"], m), (W.C["D"], d)):
            if not v: continue
            h = v * sc; y -= h
            s.append(f'<rect x="{cx-bw/2:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{h:.1f}" fill="{col}"/>')
        s.append(f'<text x="{cx:.1f}" y="{y-8:.1f}" font-family="BC" font-size="26" font-weight="800" fill="#e9e6dc" text-anchor="middle">{m+d}</text>')
        s.append(f'<text x="{cx:.1f}" y="{base+30}" font-family="BC" font-size="20" font-weight="800" fill="#c9c6bc" text-anchor="middle">{lab}</text>')
        s.append(f'<text x="{cx:.1f}" y="{rows["L"]+2}" font-size="22" font-weight="600" fill="{W.C["M"]}" text-anchor="middle">{m+d}</text>')
        s.append(f'<text x="{cx:.1f}" y="{rows["U"]+2}" font-size="22" font-weight="600" fill="{R}" text-anchor="middle">{u}</text>')
        pts.append((cx, base - u * usc))
    s.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x,y in pts)}" fill="none" stroke="{R}" stroke-width="4"/>')
    for x, y in pts: s.append(f'<rect x="{x-7:.1f}" y="{y-7:.1f}" width="14" height="14" fill="{R}" stroke="#0d110e" stroke-width="2"/>')
    s.append('</svg>'); return "".join(s)
def build(d):
    css = W.CSS + """.chart{position:absolute;left:40px;top:236px;width:980px;height:470px}
.k{display:flex;gap:26px;position:absolute;left:40px;bottom:52px;font:800 19px/1 'BC';letter-spacing:.04em}
.k i{display:inline-block;width:18px;height:18px;vertical-align:-3px;margin-right:7px}
.note2{position:absolute;right:40px;bottom:48px;width:430px;text-align:right;font:400 11.5px/1.4 'PM';color:#9aa39b}"""
    st = "".join(f'<div class="st"><div class="l" style="color:{c}">{l}</div><div class="n" style="color:{c};font-size:64px">{a}<span style="font-size:34px;color:#6f7a70;margin:0 10px">→</span>{b}</div><div style="font:400 12px/1 PM;color:#9aa39b;margin-top:6px;letter-spacing:.08em">OCT AVG → LAST 4 WEEKS</div></div>' for l, a, b, c in d["stats"])
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head><body>
<div class="top"><div><div class="brand"><img src="data:image/png;base64,{W.LOGO}">GULF SITUATION LIVE</div>
<h1 style="font-size:50px;white-space:nowrap">IRAN LAUNCHES vs UKMTO</h1><div class="when">{d['when']}<span>{d['span']}</span></div></div><div class="stats">{st}</div></div>
<div class="chart">{chart(d['weeks'])}</div>
<div class="k"><span style="color:{W.C['M']}"><i style="background:{W.C['M']}"></i>MISSILES</span><span style="color:{W.C['D']}"><i style="background:{W.C['D']}"></i>DRONES</span><span style="color:{R}"><i style="background:{R}"></i>UKMTO REPORTS (RIGHT SCALE)</span></div>
<div class="note2">{d['note']}</div>
<div class="foot"><span>WEEKS MON–SUN · UTC · COUNTS NOT CONFIRMED</span><b>T.ME/GULFSITUATION</b></div>
</body></html>"""
if __name__ == "__main__":
    d = json.load(open(sys.argv[1])); open("ukvs.html", "w").write(build(d))
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--allow-file-access-from-files"])
        pg = b.new_page(viewport={"width": 1056, "height": 816}, device_scale_factor=3)
        pg.goto(f"file://{W.HERE}/ukvs.html"); pg.wait_for_timeout(500); pg.screenshot(path=sys.argv[2]); b.close()
