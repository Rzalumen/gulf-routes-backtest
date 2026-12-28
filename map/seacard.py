"""CUBA / CARIBBEAN MARITIME WATCH card (the owner 28 Dec 2026: "Visual, Map, And shortened message of the Og alert").
POST /seacard {key, title, place, level: red|orange, areas: [[[lat, lon], ...], ...], points: [[lat, lon], ...], rows: [[name, value], ...], foot, time} -> JPG 1280x720.
Same dark map as the aircraft alerts. Any failure = an error status: the sender then posts the text alone."""
import io, math, textwrap
import matplotlib.figure, matplotlib.patches, matplotlib.patheffects as pe

PW = 330


def draw(d, app):
    W, H, S = app.W, app.H, app.S
    col = '#ff4b3e' if d.get('level') == 'red' else '#ff9d2e'
    num = lambda q: (float(q[0]), float(q[1]))
    areas = [[num(q) for q in a][:60] for a in (d.get('areas') or [])[:12] if len(a) >= 3]
    pts = [num(q) for q in (d.get('points') or [])[:12]]
    allp = [app.merc_xy(lo, la) for a in areas for la, lo in a] + [app.merc_xy(lo, la) for la, lo in pts]
    if not allp:
        raise ValueError('no position')
    x, y = zip(*allp); cx, cy = (min(x) + max(x)) / 2, (min(y) + max(y)) / 2; asp = (W - PW) / H
    hw = max((max(x) - min(x)) * 2.3, (max(y) - min(y)) * 2.3 * asp, 6.0) / 2
    X0, X1, Y0, Y1 = app._widen_to_land(cx - hw, cx + hw, cy - hw / asp, cy + hw / asp, need=0.05, max_w=14)
    span = X1 - X0
    fig = matplotlib.figure.Figure(figsize=(W / 100, H / 100), dpi=100)
    ax = fig.add_axes([PW / W, 0, 1 - PW / W, 1]); fig.patch.set_facecolor(S['sea'])
    app._base_map(ax, X0, X1, Y0, Y1, span, labels=False)
    halo = [pe.withStroke(linewidth=3, foreground='#000000')]
    app._PLACED.clear(); ab = ax.get_window_extent()
    ap = [[app.merc_xy(lo, la) for la, lo in a] for a in areas]
    many = len(ap) > 1
    for i, a in enumerate(ap):   # danger areas: tint, hatch, bright edge, letter
        ax.add_patch(matplotlib.patches.Polygon(a, closed=True, facecolor=col, alpha=0.28, edgecolor='none', zorder=5))
        ax.add_patch(matplotlib.patches.Polygon(a, closed=True, fill=False, hatch='///', edgecolor=col, alpha=0.45, linewidth=0, zorder=5.1))
        ax.add_patch(matplotlib.patches.Polygon(a, closed=True, fill=False, edgecolor='#000000', alpha=0.5, linewidth=4.5, zorder=5.2))
        ax.add_patch(matplotlib.patches.Polygon(a, closed=True, fill=False, edgecolor=col, linewidth=2.4, zorder=5.3))
        px = [ax.transData.transform(q) for q in a]; app._PLACED.append((min(q[0] for q in px) - 4, min(q[1] for q in px) - 4, max(q[0] for q in px) + 4, max(q[1] for q in px) + 4))
        if many:
            ax.text(sum(q[0] for q in a) / len(a), sum(q[1] for q in a) / len(a), chr(65 + i), color='#111418', fontsize=11, fontweight='bold', ha='center', va='center', zorder=9,
                    bbox=dict(boxstyle='round,pad=0.25', facecolor='#ffffff', edgecolor=col, linewidth=1.6))
    tiny = [(sum(q[0] for q in a) / len(a), sum(q[1] for q in a) / len(a)) for a in ap if max(max(q[0] for q in a) - min(q[0] for q in a), max(q[1] for q in a) - min(q[1] for q in a)) < span * 0.02]
    for px_, py_ in [app.merc_xy(lo, la) for la, lo in pts] + ([] if many else tiny):   # an area too small to see gets the marker
        for ms, al in ((34, 0.22), (22, 0.35)):
            ax.plot(px_, py_, 'o', ms=ms, color=col, alpha=al, markeredgewidth=0, zorder=5)
        ax.plot(px_, py_, 'o', ms=11, color=col, markeredgecolor='#ffffff', markeredgewidth=2, zorder=8)
        q = ax.transData.transform((px_, py_)); app._PLACED.append((q[0] - 26, q[1] - 26, q[0] + 26, q[1] + 26))
    car = app._carib((X0 + X1) / 2, math.degrees(math.atan(math.sinh(math.radians(cy)))))
    for n, spots in [(k, v) for k, v in app.CARIB_NAMES] + [(c[0], [(c[1], c[2])]) for c in app.COUNTRIES if c[0] not in [k for k, _ in app.CARIB_NAMES]]:
        for x_, y_ in [app.merc_xy(*q) for q in spots] + ([] if car and n in [k for k, _ in app.CARIB_NAMES] and n != 'VENEZUELA' else app._name_spots(n, X0, X1, Y0, Y1)):
            qx, qy = ax.transData.transform((x_, y_)); w = len(n) * 9 + 8; b = (qx - w / 2, qy - 9, qx + w / 2, qy + 9)
            if b[0] < ab.x0 + 4 or b[2] > ab.x1 - 4 or qy < 60 or qy > H - 76 or any(not (b[2] < p[0] or b[0] > p[2] or b[3] < p[1] or b[1] > p[3]) for p in app._PLACED):
                continue
            app._PLACED.append(b); ax.text(x_, y_, n, color='#d1dce7', fontsize=app.LAND_FS, fontweight='bold', ha='center', va='center', zorder=6, path_effects=halo); break
    k = 0
    for n, lo, la, left in app.LABEL_PTS:
        if k >= 14:
            break
        x_, y_ = app.merc_xy(lo, la); qx, qy = ax.transData.transform((x_, y_)); w = len(n) * 6.5 + 12
        if not (X0 < x_ < X1 and 86 < qy < H - 76):
            continue
        left = False if left and qx - w < ab.x0 else True if not left and qx + w > ab.x1 else left
        if app._free(ax, x_, y_, n, left):
            k += 1; base = n in app.BASES
            ax.plot(x_, y_, '^' if base else 'o', ms=5 if base else 3.5, color='#9dbb6b' if base else S['label'], zorder=6)
            ax.text(x_ - span * 0.006 if left else x_ + span * 0.006, y_ + span * 0.006, n, color='#c5d9a5' if base else S['label'], fontsize=app.CITY_FS, ha='right' if left else 'left', zorder=6, path_effects=halo)
    # scale
    kmu = 111.32 * math.cos(math.atan(math.sinh(math.radians(cy)))); nice = min([10, 20, 50, 100, 200, 300, 500], key=lambda v: abs(v - span * 0.16 * kmu))
    a0 = X0 + span * 0.03; a1 = a0 + nice / kmu; yy = Y0 + (Y1 - Y0) * 0.075
    ax.plot([a0, a1], [yy, yy], color='#cfd6dd', lw=2, zorder=9); ax.text((a0 + a1) / 2, yy + (Y1 - Y0) * 0.012, '%d km' % nice, color='#cfd6dd', fontsize=9, ha='center', va='bottom', zorder=9, path_effects=halo)
    # bars and panel, as on the aircraft cards
    R = lambda x_, y_, w, h, c, z, al=1: fig.patches.append(matplotlib.patches.Rectangle((x_ / W, y_ / H), w / W, h / H, transform=fig.transFigure, color=c, alpha=al, zorder=z))
    T = lambda x_, y_, s, **kw: fig.text(x_ / W, y_ / H, s, **dict(dict(va='center', zorder=12), **kw))
    R(0, H - 58, W, 58, S['bar'], 10, 0.9); R(0, 0, W, 34, S['bar'], 10, 0.9); R(0, 34, PW, H - 92, '#11161b', 10); R(PW - 3, 34, 3, H - 92, col, 11)
    fig.figimage(app.LOGO, xo=14, yo=H - 54, zorder=12)
    T(76, H - 30, 'gulf situation', color='#7d8893', fontsize=11); T(180, H - 30, 'MARITIME WATCH', color='#e6ebef', fontsize=21, fontweight='bold')
    y_ = H - 84
    T(18, y_, 'DANGER AREA' if areas else 'POSITION', color='#111418', fontsize=10, fontweight='bold', bbox=dict(boxstyle='round,pad=0.35', facecolor=col, edgecolor='none'))
    y_ -= 40
    for ln in textwrap.wrap(str(d.get('title') or '').upper(), 16)[:3]:
        app._fit_text(fig, 18, y_, ln, PW - 26, color='#ffffff', fontsize=18, fontweight='bold', va='center', zorder=12); y_ -= 30
    y_ -= 2
    for ln in textwrap.wrap(str(d.get('place') or ''), 34)[:2]:
        T(18, y_, ln, color='#cfd6dd', fontsize=12); y_ -= 22
    y_ -= 4; R(18, y_, PW - 42, 2, '#39434d', 12); y_ -= 26
    for k_, v in (d.get('rows') or [])[:7]:
        T(18, y_, str(k_).upper(), color='#8d98a3', fontsize=9.5); y_ -= 23
        for ln in textwrap.wrap(str(v), 24)[:3]:
            app._fit_text(fig, 18, y_, ln, PW - 24, color='#ffffff', fontsize=13.5, fontweight='bold', va='center', zorder=12); y_ -= 23
        y_ -= 13
        if y_ < 70:
            break
    app._fit_text(fig, 20, 17, str(d.get('foot') or ''), 760, color=S['bar_text'], fontsize=11, va='center', zorder=12)
    T(W - 20, 17, str(d.get('time') or ''), color='#cfd6dd', fontsize=11, ha='right')
    b = io.BytesIO(); fig.savefig(b, format='jpg', dpi=100, facecolor=S['sea'], pil_kwargs={'quality': 90})
    return b.getvalue()
