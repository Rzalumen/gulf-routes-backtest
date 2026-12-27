"""HEAT WATCH card (the owner 27 Dec 2026: "Yes but simpler without the bottom row").
POST /heatcard {key, title, place, lat, lon, sea, hot, total, first, last, passes, bright, conf, pts:[[lat,lon,modis,old]]} -> PNG 1600x900.
Satellite close-up with the hot pixels, location map, numbers. Any failure = an error status: the bot then posts the NASA picture as before."""
import io, math, os, urllib.parse, urllib.request
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1600, 900
BG, PANEL, LINE, CREAM, ORANGE, OLIVE, WHITE = '#12140d', '#1b1e13', '#5d5f35', '#ddd5be', '#e07330', '#a9a56c', '#ffffff'
RED, YELLOW, GREEN = '#ff3b1f', '#ffc83d', '#9dbb6b'
R = 20037508.342789
_F = {}


def font(sz, bold=False):
    k = (sz, bold)
    if k not in _F:
        _F[k] = ImageFont.truetype(os.path.join(HERE, 'fonts', 'BarlowCondensed-%s.ttf' % (800 if bold else 600)), sz)
    return _F[k]


def merc(lon, lat):
    return lon * R / 180, math.log(math.tan((90 + lat) * math.pi / 360)) / math.pi * R


def fit(s, sz, maxw, bold=False, lo=26):
    """Largest font up to sz at which s fits maxw; below lo the text is cut at a word."""
    while sz > lo and font(sz, bold).getlength(s) > maxw:
        sz -= 1
    while font(sz, bold).getlength(s) > maxw and ' ' in s:
        s = s.rsplit(' ', 1)[0]
    return s, font(sz, bold)


def satellite(x0, y0, x1, y1, w, h, timeout=9):
    q = urllib.parse.urlencode({'bbox': '%f,%f,%f,%f' % (x0, y0, x1, y1), 'bboxSR': 3857, 'imageSR': 3857,
                                'size': '%d,%d' % (w, h), 'format': 'jpg', 'f': 'image'})
    req = urllib.request.Request('https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export?' + q,
                                 headers={'User-Agent': 'GulfAlerts/1.0 (+https://t.me/gulfsituation)'})
    im = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=timeout).read())).convert('RGB')
    if im.size != (w, h):
        im = im.resize((w, h), Image.LANCZOS)
    return im


def closeup(d, w, h):
    lat, lon = float(d['lat']), float(d['lon'])
    pts = [(float(p[0]), float(p[1]), bool(p[2]), bool(p[3])) for p in (d.get('pts') or [])[:60]] or [(lat, lon, False, False)]
    k = 1 / math.cos(math.radians(lat))   # mercator metres per real metre
    xy = [merc(p[1], p[0]) for p in pts]
    cx, cy = (min(p[0] for p in xy) + max(p[0] for p in xy)) / 2, (min(p[1] for p in xy) + max(p[1] for p in xy)) / 2
    need = max(max(p[0] for p in xy) - min(p[0] for p in xy), (max(p[1] for p in xy) - min(p[1] for p in xy)) * w / h) * 1.7
    span = max(need, (18000 if d.get('sea') else 8000) * k)   # width of the picture; sea = wider so the coast shows
    s = w / span
    X0, Y1 = cx - span / 2, cy + h / s / 2
    im = satellite(X0, Y1 - h / s, X0 + span, Y1, w, h)
    im = Image.blend(im, Image.new('RGB', im.size, BG), 0.15)
    g = ImageDraw.Draw(im, 'RGBA')
    for p, (x, y) in sorted(zip(pts, xy), key=lambda q: not q[0][3]):   # older pixels first, so the new ones are on top
        r = max(8, (1000 if p[2] else 375) * k * s / 2)
        X, Y = (x - X0) * s, (Y1 - y) * s
        if p[2]:   # MODIS pixels are 1 km: outline only, so they don't look like a huge fire
            g.rectangle([X - r, Y - r, X + r, Y + r], outline=YELLOW if p[3] else RED, width=4)
        else:
            g.rectangle([X - r, Y - r, X + r, Y + r], fill=YELLOW if p[3] else RED)
    km = next((q for q in (20, 10, 5, 2, 1) if q * 1000 * k * s < w * 0.36), 1)
    L = km * 1000 * k * s
    g.rectangle([0, h - 74, L + 44, h], fill=(18, 20, 13, 190))
    g.rectangle([20, h - 22, 20 + L, h - 15], fill=WHITE)
    g.text((20, h - 70), '%d KM' % km, font=font(38), fill=WHITE)
    if any(p[3] for p in pts):
        g.rectangle([w - 208, 14, w - 14, 116], fill=(18, 20, 13, 205))
        for i, (c, t) in enumerate(((RED, 'LATEST'), (YELLOW, 'EARLIER'))):
            g.rectangle([w - 194, 28 + i * 46, w - 172, 50 + i * 46], fill=c)
            g.text((w - 160, 16 + i * 46), t, font=font(38), fill=WHITE)
    return im


def locator(d, w, h, app):
    """Where it is: country names first (map design standard, 26 Dec 2026), then a few cities, the heat in the middle."""
    n = 2
    lat, lon = float(d['lat']), float(d['lon'])
    X, Y = app.merc_xy(lon, lat)
    best = None
    for span in (7.0, 9.0, 11.0, 14.0):   # wide enough to show land and a country name, never more than needed
        X0, Y1 = X - span / 2, Y + span * h / w / 2
        X1, Y0 = X0 + span, Y1 - span * h / w
        names = {c: sp for c in app.SHAPES for sp in [app._name_spots(c, X0, X1, Y0, Y1)] if len(sp) >= 12}
        if names:
            break
    s = w * n / span
    P = lambda x, y: ((x - X0) * s, (Y1 - y) * s)
    im = Image.new('RGB', (w * n, h * n), '#1c2b33')
    g = ImageDraw.Draw(im)
    for i in app._pick(app.POLYS10, X0, X1, Y0, Y1):
        g.polygon([P(*q) for q in app.POLYS10[i][4]], fill='#353723', outline='#8d8a58')
    for i in app._pick(app.HOLES10, X0, X1, Y0, Y1):
        g.polygon([P(*q) for q in app.HOLES10[i][4]], fill='#1c2b33')
    for i in app._pick(app.LINES10, X0, X1, Y0, Y1):
        g.line([P(*q) for q in app.LINES10[i][4]], fill='#a9a56c', width=2 * n)
    im = im.resize((w, h), Image.LANCZOS)
    g = ImageDraw.Draw(im, 'RGBA')
    s /= n
    hx, hy = (X - X0) * s, (Y1 - Y) * s
    taken = [(hx - 40, hy - 40, hx + 40, hy + 40)]

    def put(x, y, t, f, fill, dot=False):
        a = f.getbbox(t)
        for dx, dy in (((12, -22), (-a[2] - 12, -22), (-a[2] / 2, 8), (-a[2] / 2, -52)) if dot else ((-a[2] / 2, -a[3] / 2),)):
            b = (x + dx - 4, y + dy, x + dx + a[2] + 4, y + dy + a[3] + 4)
            if b[0] < 6 or b[1] < 6 or b[2] > w - 6 or b[3] > h - 6 or any(b[0] < q[2] and b[2] > q[0] and b[1] < q[3] and b[3] > q[1] for q in taken):
                continue
            taken.append(b)
            if dot:
                g.ellipse([x - 5, y - 5, x + 5, y + 5], fill=WHITE); taken.append((x - 7, y - 7, x + 7, y + 7))
            g.text((x + dx, y + dy), t, font=f, fill=fill, stroke_width=2, stroke_fill='#12140d')
            return True
        return False
    for c, sp in sorted(names.items(), key=lambda q: -len(q[1]))[:6]:
        f = font(46 if len(sp) > 60 else 36)
        any(put((x - X0) * s, (Y1 - y) * s, c, f, CREAM) for x, y in sp[::max(1, len(sp) // 40)])
    k = 0
    for nm, lo, la, _l in app.LABEL_PTS:
        if k >= 4:
            break
        x, y = app.merc_xy(lo, la)
        if X0 + span * .05 < x < X1 - span * .05 and Y0 + span * .05 < y < Y1 - span * .05 and nm.isascii() and nm.upper() not in names:
            k += put((x - X0) * s, (Y1 - y) * s, nm.upper(), font(34), WHITE, True)
    g.ellipse([hx - 32, hy - 32, hx + 32, hy + 32], fill=(255, 59, 31, 95))
    g.ellipse([hx - 13, hy - 13, hx + 13, hy + 13], fill=RED, outline=WHITE, width=3)
    return im


def draw(d, app):
    im = Image.new('RGB', (W, H), BG)
    g = ImageDraw.Draw(im)
    right = lambda x, y, t, f, c: g.text((x - f.getlength(t), y), t, font=f, fill=c)
    up = lambda k, n=60: str(d.get(k) or '').upper()[:n]
    right(1560, 26, 'HEAT WATCH', font(62, True), ORANGE)
    right(1560, 100, 'T.ME/GULFSITUATION', font(40), CREAM)
    g.rectangle([40, 38, 52, 156], fill=ORANGE)
    t, f = fit(up('title'), 88, 1130, True, 56)
    g.text((74, 66 - f.size * 0.6), t, font=f, fill=CREAM)
    t, f = fit(up('place', 90), 50, 1130, False, 32)
    g.text((76, 146 - f.size), t, font=f, fill=ORANGE)
    top, ph = 186, 640
    im.paste(closeup(d, 600, ph), (40, top))
    im.paste(locator(d, 420, ph, app), (656, top))
    x0, x1 = 1092, 1560
    g.rectangle([x0, top, x1, top + ph - 1], fill=PANEL, outline=LINE, width=2)
    g.text((x0 + 26, top + 112), 'HOTTEST SPOT', font=font(38), fill=CREAM)
    nums = ['%d MW' % round(float(d[k])) for k in ('hot', 'total')]
    f = font(min(fit(t, 88, 196, True)[1].size for t in nums), True)   # same size for both, never touching
    for t, x, c in zip(nums, (24, 250), (ORANGE, WHITE)):
        g.text((x0 + x, top + 108 - f.size * 1.08), t, font=f, fill=c)
    g.text((x0 + 252, top + 112), 'STRONGEST PASS', font=fit('STRONGEST PASS', 38, 200)[1], fill=CREAM)
    g.rectangle([x0 + 24, top + 172, x1 - 24, top + 175], fill=LINE)
    conf = up('conf', 8)
    rows = [('FIRST SEEN', up('first', 14), WHITE), ('LAST SEEN', up('last', 14), WHITE), ('PASSES', str(int(d.get('passes') or 1)), WHITE)]
    if d.get('bright'):
        rows.append(('BRIGHTNESS', '%d K' % round(float(d['bright'])), WHITE))
    rows.append(('CONFIDENCE', conf, {'HIGH': '#ff6a4a', 'MEDIUM': YELLOW}.get(conf, CREAM)))
    for i, (a, b, c) in enumerate(rows):
        y = top + 188 + i * 88
        g.text((x0 + 24, y), a, font=font(44), fill=OLIVE)
        right(x1 - 24, y, b, font(48), c)
    g.text((40, 842), 'NASA FIRMS · IMAGERY: ESRI · ALL TIMES UTC', font=font(36), fill=OLIVE)
    right(1560, 842, 'CAUSE UNKNOWN', font(36), CREAM)
    b = io.BytesIO(); im.save(b, 'PNG')
    return b.getvalue()
