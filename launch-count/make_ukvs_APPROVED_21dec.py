"""APPROVED STYLE (Reza 21 Dec 2026 13:01 ET, version B2): black, muted colours, smaller type, big icons, UKMTO line over the bars, bases panel when d["bases"] is given. Iran launches vs UKMTO reports. python3 ukvs.py data.json out.png"""
import json, sys
from playwright.sync_api import sync_playwright
import week as W
W.C = {"M": "#a5463c", "D": "#b48f38", "A": "#bdb9ad"}
R = "#6a96cf"   # UKMTO: blue (Reza 20 Dec)
def chart(wk, Wd=980):
    H = 500; x0, top, base = 64, 34, 350
    mx = max(m + d + a for _, m, d, a, u in wk); step = 250 if mx > 1000 else (200 if mx > 400 else (100 if mx > 200 else 50))
    ymax = -(-int(mx * 1.18) // step) * step; sc = (base - top) / ymax
    umax = max(w[-1] for w in wk) or 1; utop = top + 64; usc = (base - utop) / umax
    cw = (Wd - x0 - 10) / len(wk); bw = cw * .5 if cw * .5 >= 36 else min(cw * .7, 36)
    rows = {"M": 420, "D": 456, "A": 492}
    s = [f'<svg width="{Wd}" height="{H}" xmlns="http://www.w3.org/2000/svg" font-family="PM">']
    for v in range(0, ymax + 1, step):
        y = base - v * sc
        s.append(f'<line x1="{x0}" x2="{Wd-34}" y1="{y:.1f}" y2="{y:.1f}" stroke="#253028" stroke-width="{2 if v==0 else 1}"/>')
        s.append(f'<text x="{x0-10}" y="{y+5:.1f}" font-size="13" fill="#8f978f" text-anchor="end">{v}</text>')
    s.append(f'<g transform="translate({x0-43},{rows["M"]-25}) scale(0.36)" fill="{W.C["M"]}">{W.ICO["M"][1]}</g>')
    s.append(f'<g transform="translate({x0-52},{rows["D"]-25}) scale(0.32) translate(-50,-32)" fill="{W.C["D"]}">{W.ICO["D"][1]}</g>')
    s.append(f'<line x1="{x0}" x2="{Wd-10}" y1="{rows["M"]+12}" y2="{rows["M"]+12}" stroke="#253028"/>')
    s.append(f'<line x1="{x0}" x2="{Wd-10}" y1="{rows["D"]+12}" y2="{rows["D"]+12}" stroke="#253028"/>')
    s.append(f'<g transform="translate({x0-57},{rows["A"]-23}) scale(0.42)" fill="{W.C["A"]}">{W.ICO["A"][1]}</g>')
    for v in range(0, umax + 1, max(1, umax // 4)):
        s.append(f'<text x="{Wd-4}" y="{base - v*usc + 6:.1f}" font-size="13" fill="{R}" text-anchor="end">{v}</text>')
    s.append(f'<text x="{Wd-4}" y="{top+12}" font-family="BC" font-size="14" font-weight="700" fill="{R}" text-anchor="end">UKMTO</text>')
    pts = []; occ = []; tl = []
    for i, (lab, m, d, a, u) in enumerate(wk):
        cx = x0 + cw * i + cw / 2; y = base; above = []
        for col, v in ((W.C["M"], m), (W.C["D"], d), (W.C["A"], a)):
            if not v: continue
            h = v * sc; y -= h
            s.append(f'<rect x="{cx-bw/2:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{h:.1f}" fill="{col}"/>'); occ.append((cx-bw/2, y, cx+bw/2, y+h))
            if h >= 22: tl.append(f'<text x="{cx:.1f}" y="{y+h/2+6:.1f}" font-size="{min(17, (bw-4)/(.6*len(str(v)))):.1f}" font-weight="600" fill="#000000" text-anchor="middle">{v}</text>')
            else: above.append((col, v))
        ty = y - 7
        for col, v in above:
            tl.append(f'<text x="{cx:.1f}" y="{ty:.1f}" font-size="17" font-weight="700" fill="{col}" stroke="#000000" stroke-width="4" paint-order="stroke" text-anchor="middle">{v}</text>'); occ.append((cx-15, ty-16, cx+15, ty+3)); ty -= 19
        s.append(f'<text x="{cx:.1f}" y="{base+27}" font-family="BC" font-size="15" font-weight="700" fill="#a9b0a8" text-anchor="middle">{lab}</text>')
        s.append(f'<text x="{cx:.1f}" y="{rows["M"]+2}" font-size="21" font-weight="700" fill="{W.C["M"]}" text-anchor="middle">{m}</text>')
        s.append(f'<text x="{cx:.1f}" y="{rows["D"]+2}" font-size="21" font-weight="700" fill="{W.C["D"]}" text-anchor="middle">{d}</text>')
        s.append(f'<text x="{cx:.1f}" y="{rows["A"]+2}" font-size="21" font-weight="700" fill="{W.C["A"]}" text-anchor="middle">{a}</text>')
        pts.append((cx, base - u * usc, u))
    s.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x,y,_ in pts)}" fill="none" stroke="#000000" stroke-width="6" stroke-linejoin="round"/><polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x,y,_ in pts)}" fill="none" stroke="{R}" stroke-width="2.5" stroke-linejoin="round"/>')
    for x, y, u in pts:
        s.append(f'<rect x="{x-4:.1f}" y="{y-4:.1f}" width="8" height="8" fill="{R}" stroke="#000000" stroke-width="2"/>')
        best = None
        for dx, dy in ((12, -34), (-46, -34), (12, 8), (-46, 8), (-17, -44), (-17, 14), (12, -64), (-46, -64)) + tuple((dx, -dy) for dy in range(80, 200, 12) for dx in (-13, 14, -40)):
            b = (x+dx, y+dy, x+dx+26, y+dy+20)
            hit = sum(1 for o in occ if b[0] < o[2] and o[0] < b[2] and b[1] < o[3] and o[1] < b[3])
            if b[3] > base: hit += 5
            if b[2] > Wd - 34 or b[1] < top + 16: hit += 5
            if best is None or hit < best[0]: best = (hit, b)
            if hit == 0: break
        bx, by = best[1][0], best[1][1]
        occ.append((bx-14, by-8, bx+40, by+28))
        if abs(by + 10 - y) > 50: s.append(f'<line x1="{x:.1f}" y1="{y-5:.1f}" x2="{bx+13:.1f}" y2="{by+20:.1f}" stroke="{R}" stroke-width="1.2" stroke-dasharray="3 3"/>')
        tl.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="26" height="20" rx="3" fill="#000000" stroke="{R}" stroke-width="2"/><text x="{bx+13:.1f}" y="{by+15:.1f}" font-size="14" font-weight="700" fill="{R}" text-anchor="middle">{u}</text>')
    s.extend(tl)
    s.append('</svg>'); return "".join(s)
def panel(d):
    C = W.C; z = lambda v, c: f'<b style="color:{c if v else "#4a544b"}">{v}</b>'
    rows = "".join(f'<div class="r"><span>{n}</span>{z(m, C["M"])}{z(dd, C["D"])}{z(a, C["A"])}</div>' for n, m, dd, a in d["bases"])
    return f'<div class="bp"><h3>{d.get("bases_title","BY BASE · 7 DAYS")}</h3><div class="r hd"><span></span><b style="color:{C["M"]}">MSL</b><b style="color:{C["D"]}">DRN</b><b style="color:{C["A"]}">AD</b></div>{rows}</div>'
def build(d):
    d = dict(d); d['stats'] = [[l, a, b, {'#c0392b': W.C['M'], '#3d8bfd': R}.get(c, c)] for l, a, b, c in d['stats']]
    css = W.CSS + """.chart{position:absolute;left:40px;top:222px;width:980px;height:500px}
.bp{position:absolute;left:770px;top:226px;width:246px}
.bp h3{font:700 16px/1 'BC';letter-spacing:.06em;color:#c9c6bc;margin:0 0 6px;padding-bottom:8px;border-bottom:2px solid #c0392b;display:flex;justify-content:space-between}
.bp .r{display:flex;align-items:baseline;border-bottom:1px solid #253028;height:26px;align-items:center}
.bp .r span{flex:1;font:500 17px/1 'BC';color:#d8d5cb;white-space:nowrap}
.bp .r b{width:42px;text-align:right;font:600 15px/1 'PM'}
.bp .hd b{font:800 14px/1 'BC';letter-spacing:.06em}
.k{display:flex;gap:22px;position:absolute;left:40px;bottom:56px;font:700 14px/1 'BC';letter-spacing:.04em}
.k i{display:inline-block;width:18px;height:18px;vertical-align:-3px;margin-right:7px}
.note2{position:absolute;right:40px;bottom:44px;width:470px;text-align:right;font:400 12px/1.35 'PM';color:#d8d5cb}
.st .l{font-size:15px!important}
.when{font-size:28px!important}
body{background:#000!important}
.st{text-align:center}
.st .l{justify-content:center}
.foot{font-size:13px!important;color:#c9c6bc!important}
.when span{color:#d8d5cb!important;font-size:15px!important}
.brand{color:#d8d5cb!important}"""
    st = "".join(f'<div class="st"><div class="l" style="color:{c}">{l}</div><div class="n" style="color:{c};font-size:42px">{a}<span style="font-size:22px;color:#6f7a70;margin:0 10px">→</span>{b}</div><div style="font:600 15px/1 PM;color:#d8d5cb;margin-top:8px;letter-spacing:.06em">{d.get('statsub','OCT AVG → LAST 4 WEEKS')}</div></div>' for l, a, b, c in d["stats"])
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head><body>
<div class="top"><div><div class="brand"><img src="data:image/png;base64,{W.LOGO}">GULF SITUATION LIVE</div>
<h1 style="font-size:38px;white-space:nowrap">IRAN LAUNCHES vs UKMTO</h1><div class="when">{d['when']}<span>{d['span']}</span></div></div><div class="stats">{st}</div></div>
<div class="chart">{chart(d['weeks'], 712 if d.get('bases') else 980)}</div>{panel(d) if d.get('bases') else ''}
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
