"""Our own animated drawings for the Princes in the Tower video: the York family tree, timelines, node diagrams,
the four suspects board, "what a document shows / does not show" sheets, and the stair where the box was found.
Every one is marked ILLUSTRATION on screen (rule 6: our drawings are never mistaken for historical documents)."""
import math, os, random
from functools import lru_cache
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
import kit as K
import make_video as M

S = K.S; W, H, s = K.W, K.H, K.s
spring, life, font, tracked, tlen, glass, smooth = K.spring, K.life, K.font, K.tracked, K.tlen, K.glass, K.smooth
CREAM, SUB, WARM, DARK, BROWN, ORANGE = K.CREAM, K.SUB, K.WARM, K.DARK, K.BROWN, K.ORANGE


def fade_layer(lay, a):
    lay.putalpha(Image.eval(lay.getchannel("A"), lambda v: int(v * max(0.0, min(1.0, a))))); return lay


def note(fr, text, a, y=None, size=44, x=None):
    """Small plain line (credits for the portraits inside a drawing)."""
    if a <= .01:
        return
    lay = Image.new("RGBA", fr.size, (0, 0, 0, 0))
    tracked(ImageDraw.Draw(lay), (W / 2 if x is None else x, H - s(52) if y is None else y), text, font("sans_demi", size), .02 * s(size), SUB, "m")
    fr.alpha_composite(fade_layer(lay, a * .9))


@lru_cache(maxsize=16)
def _thumb(name, hpx):
    im = K.asset(name); k = hpx / im.size[1]; im = im.resize((max(1, int(im.size[0] * k)), int(hpx)), Image.LANCZOS).convert("RGBA")
    m = S.aa(im.size, lambda d, q: d.rounded_rectangle([0, 0, im.size[0] * q, im.size[1] * q], s(14) * q, fill=(255, 255, 255, 255))).getchannel("A")
    im.putalpha(m); return im


# ================================================================== the York family tree
NW, NH = 640, 240
TREE = {   # key: (centre x, centre y, name, line, portrait)
    "e4": (640, 360, "Edward IV", "The king", "edward_iv_rc"),
    "ew": (1380, 360, "Elizabeth", "His queen", "elizabeth_woodville"),
    "r3": (2150, 360, "Richard", "His brother", "richard_iii_c"),
    "ey": (440, 870, "Elizabeth", "Eldest daughter", "elizabeth_york"),
    "e5": (1280, 870, "Edward", "The elder son, 12", None),
    "ry": (2090, 870, "Richard", "The younger son, 9", None),
    "h7": (440, 1190, "Henry VII", "Marries her", "henry_vii_1505_c"),
}
TREE_CREDIT = "Portraits: 16th century, Royal Collection; Society of Antiquaries of London; National Portrait Gallery"


def _box(k):
    cx, cy = TREE[k][0], TREE[k][1]; return (s(cx - NW / 2), s(cy - NH / 2), s(cx + NW / 2), s(cy + NH / 2))


def _tree_paths(appear):
    """[(points, time)] of the family lines, each drawn when its child arrives."""
    P = lambda *a: [(s(x), s(y)) for x, y in a]; out = []
    if "ew" in appear:
        out.append((P((960, 360), (1060, 360)), appear["ew"]))
    for k in ("ey", "e5", "ry"):
        if k in appear:
            out.append((P((1010, 360), (1010, 615), (TREE[k][0], 615), (TREE[k][0], 750)), appear[k]))
    if "r3" in appear:
        out.append((P((640, 240), (640, 170), (2150, 170), (2150, 240)), appear["r3"]))
    if "h7" in appear:
        out.append((P((440, 990), (440, 1070)), appear["h7"]))
    return out


def tree_base(appear, names=None, lines=None, gone=(), t_gone=9e9, hot=(), t_hot=9e9, credit=True, seed=5):
    """appear: {node: seconds}. names/lines: {node: [(t, text)]} changes. gone: nodes that fade at t_gone."""
    for t in appear.values():
        K.fx(t, "tick")

    def base(t):
        fr = K.drift_bg(t, seed)
        for pts, ta in _tree_paths(appear):
            pr = spring(t - ta + .1, .8)
            if pr > .01:
                S.polyline(fr, pts, min(1.0, pr), .9)
        for k, (cx, cy, name, line_, img) in TREE.items():
            if k not in appear:
                continue
            p = spring(t - appear[k], .55)
            if p <= .01:
                continue
            for tc, txt_ in (names or {}).get(k, []):
                if t >= tc:
                    name = txt_
            for tc, txt_ in (lines or {}).get(k, []):
                if t >= tc:
                    line_ = txt_
            x0, y0, x1, y1 = _box(k); hl = k in hot and t >= t_hot
            ft, fs = font("serif_semi", 62), font("sans_demi", 44); trt, trs = -.012 * s(62), .02 * s(44)

            def txt(d, w, h, img=img, name=name, line_=line_, hl=hl):
                tx = s(36)
                if img:
                    th = _thumb(img, int(h - s(36))); d._image.alpha_composite(th, (int(s(18)), int(s(18)))); tx = s(18) + th.size[0] + s(30)
                tracked(d, (tx, h / 2 - s(8)), name, ft, trt, CREAM); tracked(d, (tx, h / 2 + s(62)), line_, fs, trs, WARM if hl else SUB)
            glass(fr, (x0, y0, x1, y1), p, ((x0 + x1) / 2, y1), txt, 24, lift=s(20))
            if k in gone:
                a = max(0.0, spring(t - t_gone, 1.6))
                if a > .01:                                     # the node sinks into shadow
                    sh = Image.new("RGBA", fr.size, (0, 0, 0, 0))
                    ImageDraw.Draw(sh).rounded_rectangle([x0, y0, x1, y1], s(24), fill=(14, 8, 4, int(185 * a)))
                    fr.alpha_composite(sh)
        K.tag(fr, "ILLUSTRATION", spring(t - base.t0, .6))
        if credit:
            note(fr, TREE_CREDIT, spring(t - base.t0 - .3, .6))
        return fr, {}
    base.t0 = 0.0; return base


# ================================================================== generic horizontal timeline
AX0, AX1 = 220, 2340


def tl_base(v0, v1, ticks, events, brackets=(), y=780, seed=6, tag_text="ILLUSTRATION"):
    """ticks: [(value, label or None, major)]. events: (t, value, title, sub, level, anchor). brackets: (t, va, vb, label, row)."""
    pos = lambda v: s(AX0 + (v - v0) / (v1 - v0) * (AX1 - AX0))
    for ev in events:
        K.fx(ev[0], "tick"); K.fx(ev[0], "shimmer")
    for br in brackets:
        K.fx(br[0], "glide")

    def base(t):
        fr = K.drift_bg(t, seed); t0 = base.t0
        g = spring(t - t0, .9)
        lay = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); yy = s(y) * 2
        x_end = (pos(v0) + (pos(v1) - pos(v0)) * g) * 2
        d.line([(pos(v0) * 2, yy), (x_end, yy)], fill=CREAM + (235,), width=max(2, int(s(7) * 2)))
        for v, lab, major in ticks:
            if pos(v) * 2 <= x_end:
                h = s(34 if major else 18) * 2; d.line([(pos(v) * 2, yy - h), (pos(v) * 2, yy + h)], fill=CREAM + (200,), width=max(2, int(s(4) * 2)))
        fr.alpha_composite(lay.resize((W, H), Image.LANCZOS))
        f = font("sans_demi", 44); lay2 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d2 = ImageDraw.Draw(lay2)
        for v, lab, major in ticks:
            if lab and pos(v) <= pos(v0) + (pos(v1) - pos(v0)) * g:
                tracked(d2, (pos(v), s(y) + s(108)), lab, f, .02 * s(44), SUB, "m")
        fr.alpha_composite(fade_layer(lay2, g))
        for (te, v, title, sub, lvl, anc) in events:
            p = spring(t - te, .55)
            if p <= .01:
                continue
            ft, fs = font("serif_semi", 62), font("sans_demi", 44); trt, trs = -.012 * s(62), .02 * s(44)
            bw = int(max(tlen(title, ft, trt), tlen(sub, fs, trs)) + s(84)); bh = int(s(62 + 44 + 96)); x = pos(v)
            bx = x - bw / 2 if anc == "c" else (x - bw + s(36) if anc == "r" else x - s(36))
            bx = min(max(bx, s(50)), W - s(50) - bw); by = s(y) - s(120) - bh - lvl * (bh + s(40))
            stem = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ds = ImageDraw.Draw(stem)
            top = by + bh; ds.line([(x, s(y)), (x, s(y) + (top - s(y)) * min(1, p * 1.2))], fill=WARM + (255,), width=max(2, int(s(5))))
            r = s(15) * (.6 + .4 * p); ds.ellipse([x - r, s(y) - r, x + r, s(y) + r], fill=ORANGE + (255,), outline=CREAM + (255,), width=max(2, int(s(4))))
            fr.alpha_composite(stem)

            def txt(dd, w, h, title=title, sub=sub):
                tracked(dd, (s(42), s(92)), title, ft, trt, CREAM); tracked(dd, (s(42), s(158)), sub, fs, trs, WARM)
            glass(fr, (bx, by, bx + bw, by + bh), p, (x, top), txt, 22, lift=s(20))
        for (tb, va, vb, label, row) in brackets:
            q = spring(t - tb, .7)
            if q <= .01:
                continue
            yb = s(y) + s(200) + row * s(150); xa, xb = pos(va), pos(vb); xm = (xa + xb) / 2; xe = xm + (xb - xm) * q; xs = xm - (xm - xa) * q
            lay3 = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); d3 = ImageDraw.Draw(lay3); w3 = max(2, int(s(6) * 2))
            d3.line([(xs * 2, yb * 2), (xe * 2, yb * 2)], fill=ORANGE + (255,), width=w3)
            for xx in (xs, xe):
                d3.line([(xx * 2, (yb - s(22)) * 2), (xx * 2, (yb + s(22)) * 2)], fill=ORANGE + (255,), width=w3)
            fr.alpha_composite(lay3.resize((W, H), Image.LANCZOS))
            M.chip(fr, spring(t - tb - .15, .5), label, xm, yb + s(82), 48, origin=(xm, yb))
        K.tag(fr, tag_text, spring(t - t0, .6)); return fr, {}
    base.t0 = 0.0; return base


# ================================================================== node-and-arrow drawings
def _rows_box(rows, pad=170):
    fs = [(font(k, z), (-.018 if k.startswith("serif") else (.12 if k == "sans_bold" else .02)) * s(z)) for _, k, z, _, _ in rows]
    pw = int(max(tlen(r[0], f, tr) for r, (f, tr) in zip(rows, fs)) + s(pad)); y = s(60)
    for (_, k, z, _, g) in rows:
        y += s(g) + s(z * .8) + s(z * .25)
    return pw, int(y + s(62))


def _clip(cx, cy, pw, ph, tx, ty):
    """Where the line from (cx, cy) towards (tx, ty) leaves the box."""
    dx, dy = tx - cx, ty - cy
    if dx == 0 and dy == 0:
        return cx, cy
    k = min((pw / 2 + s(14)) / abs(dx) if dx else 1e9, (ph / 2 + s(14)) / abs(dy) if dy else 1e9)
    return cx + dx * k, cy + dy * k


def nodes_base(nodes, arrows=(), seed=5, tag_text="ILLUSTRATION"):
    """nodes: {key: (cx, cy, title, sub, t_in)} (cx, cy as fractions). arrows: [(k0, k1, t_in, label or None, both_ways)]."""
    for k, (_, _, _, _, ti) in nodes.items():
        K.fx(ti, "shimmer")
    for a in arrows:
        K.fx(a[2], "glide")
    geo = {}
    for k, (fx_, fy_, title, sub, ti) in nodes.items():
        rows = [(title, "serif_semi", 72, CREAM, 0), (sub, "sans_demi", 44, WARM, 16)]
        pw, ph = _rows_box(rows, 120); geo[k] = (W * fx_, H * fy_, pw, ph, rows)

    def base(t):
        fr = K.drift_bg(t, seed); lay = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); labels = []
        for k0, k1, ti, label, both in arrows:
            q = spring(t - ti, .8)
            if q <= .01:
                continue
            a, b = geo[k0], geo[k1]; p0 = _clip(a[0], a[1], a[2], a[3], b[0], b[1]); p1 = _clip(b[0], b[1], b[2], b[3], a[0], a[1])
            xe, ye = p0[0] + (p1[0] - p0[0]) * q, p0[1] + (p1[1] - p0[1]) * q; w = max(3, int(s(8) * 2))
            d.line([(p0[0] * 2, p0[1] * 2), (xe * 2, ye * 2)], fill=WARM + (255,), width=w)
            for (px, py, qx, qy) in (((xe, ye, p0[0], p0[1]),) + (((p0[0], p0[1], xe, ye),) if both else ())):
                ang = math.atan2(py - qy, px - qx); L = s(34)
                for da in (2.6, -2.6):
                    d.line([(px * 2, py * 2), ((px + L * math.cos(ang + da)) * 2, (py + L * math.sin(ang + da)) * 2)], fill=WARM + (255,), width=w)
            if label and q > .6:
                labels.append((spring(t - ti - .5, .5), label, (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2))
        fr.alpha_composite(lay.resize((W, H), Image.LANCZOS))
        for k, (fx_, fy_, title, sub, ti) in nodes.items():
            cx, cy, pw, ph, rows = geo[k]; K.lines_card(fr, life(t, ti, 9e9, .55, .45), rows, cx=cx, cy=cy, pad=120)
        for p, label, mx, my in labels:
            M.chip(fr, p, label, mx, my, 44)
        K.tag(fr, tag_text, spring(t - base.t0, .6)); return fr, {}
    base.t0 = 0.0; return base


# ================================================================== who had the chance: four suspects
def _silhouette(w, h):
    im = Image.new("RGBA", (w, h), (52, 34, 24, 255)); d = ImageDraw.Draw(im); c = (132, 108, 90, 255)
    d.ellipse([w * .33, h * .16, w * .67, h * .46], fill=c); d.ellipse([w * .12, h * .52, w * .88, h * 1.3], fill=c)
    m = S.aa((w, h), lambda dr, q: dr.rounded_rectangle([0, 0, w * q, h * q], s(22) * q, fill=(255, 255, 255, 255))).getchannel("A"); im.putalpha(m); return im


def suspects_base(cols, seed=4):
    """cols: [(name, portrait or None, t_in, [(t, text)], t_focus or None, t_leave)]. The column being talked about lifts."""
    xs = [370, 977, 1583, 2190]; CW, TOP, PH = 540, 190, 640
    for name, img, ti, rows, tf, tl in cols:
        K.fx(ti, "shimmer")
        for tr_, _ in rows:
            K.fx(tr_, "tick")

    def base(t):
        fr = K.drift_bg(t, seed)
        for x, (name, img, ti, rows, tf, tl) in zip(xs, cols):
            p = spring(t - ti, .6)
            if p <= .01:
                continue
            foc = 0.0 if tf is None else max(0.0, spring(t - tf, .7) - spring(t - tl, .7))
            lift = s(34) * foc - s(60) * (1 - p)
            if img:
                th = _thumb(img, int(s(PH))); cw = int(s(CW)); th = th if th.size[0] >= cw else th.resize((cw, int(th.size[1] * cw / th.size[0])), Image.LANCZOS)
                th = th.crop(((th.size[0] - cw) // 2, 0, (th.size[0] - cw) // 2 + cw, int(s(PH))))
                m = S.aa(th.size, lambda dr, q: dr.rounded_rectangle([0, 0, th.size[0] * q, th.size[1] * q], s(22) * q, fill=(255, 255, 255, 255))).getchannel("A")
            else:
                th = _silhouette(int(s(CW)), int(s(PH))); m = th.getchannel("A")
            th = th.copy(); others = max([0.0] + [spring(t - c[4], .7) - spring(t - c[5], .7) for c in cols if c[4] is not None and c[0] != name])
            if others > .01:
                rgb = ImageEnhance.Brightness(th.convert("RGB")).enhance(1 - .5 * min(1, others)).convert("RGBA"); th = rgb
            th.putalpha(Image.eval(m, lambda v: int(v * min(1, p))))
            x0 = int(s(x) - th.size[0] / 2); y0 = int(s(TOP) - lift)
            sh = Image.new("RGBA", (th.size[0] + int(s(120)), th.size[1] + int(s(120))), (0, 0, 0, 0))
            ImageDraw.Draw(sh).rounded_rectangle([s(60), s(78), s(60) + th.size[0], s(78) + th.size[1]], s(22), fill=(16, 8, 4, int(150 * min(1, p))))
            fr.alpha_composite(sh.filter(ImageFilter.GaussianBlur(s(26))), (x0 - int(s(60)), y0 - int(s(60))))
            fr.alpha_composite(th, (x0, y0))
            M.chip(fr, spring(t - ti - .2, .5), name, s(x), y0 + s(PH) + s(20), 48, serif=True)
            yy = y0 + s(PH) + s(160)
            for tr_, text in rows:
                M.chip(fr, life(t, tr_, 9e9, .45, .4), text, s(x), yy, 44); yy += s(122)
        K.tag(fr, "ILLUSTRATION", spring(t - base.t0, .6))
        note(fr, "Portraits: Richard III (Society of Antiquaries of London); Henry VII, 1505 (National Portrait Gallery)", spring(t - base.t0 - .3, .6), y=H - s(40))
        return fr, {}
    base.t0 = 0.0; return base


# ================================================================== a document: what it shows, what it does not
def _sheet_img(w, h, seed=3):
    """A plain drawn sheet of old paper with scribbled lines (deliberately unreadable: not the real document)."""
    r = random.Random(seed); im = Image.new("RGB", (w, h), (222, 204, 166))
    n = Image.effect_noise((w // 4, h // 4), 26).resize((w, h), Image.BICUBIC).convert("L")
    im = Image.composite(Image.new("RGB", (w, h), (198, 172, 130)), im, n.point(lambda v: int(max(0, v - 128) * 2.2)))
    return im


def doc_base(title, sub, t_in, t_shows, shows, t_not, nots, seed=8, hi=None):
    """Left: our drawn sheet, its lines writing themselves. Right: two glass cards that arrive when spoken."""
    K.fx(t_in, "type"); K.fx(t_shows, "shimmer"); K.fx(t_not, "low")
    SW, SH = int(s(900)), int(s(1120)); paper = _sheet_img(SW, SH, seed)
    r = random.Random(seed + 1); strokes = []
    y = s(170)
    while y < SH - s(120):
        x = s(90); end = SW - s(90) - (r.random() * s(220) if r.random() < .25 else 0); line_ = []
        while x < end:
            wl = s(30 + r.random() * 90); pts = [(x + i * s(9), y + math.sin(i * (1.3 + r.random())) * s(8 + r.random() * 6)) for i in range(int(wl / s(9)) + 1)]
            line_.append(pts); x += wl + s(26)
        strokes.append(line_); y += s(62)

    def base(t):
        fr = K.drift_bg(t, seed); p = spring(t - base.t0, .7)
        sheet = paper.copy(); d = ImageDraw.Draw(sheet); done = max(0.0, (t - t_in) / .42)
        for i, ln in enumerate(strokes):
            q = min(1.0, max(0.0, done - i))
            if q <= 0:
                break
            for seg in ln[:max(1, int(len(ln) * q))]:
                if len(seg) > 1:
                    d.line(seg, fill=(74, 46, 28), width=max(1, int(s(5))), joint="curve")
        sheet = sheet.convert("RGBA")
        m = S.aa(sheet.size, lambda dr, q: dr.rounded_rectangle([0, 0, SW * q, SH * q], s(18) * q, fill=(255, 255, 255, 255))).getchannel("A"); sheet.putalpha(m)
        k = 1 + .025 * min(1.0, (t - base.t0) / 25); sheet = sheet.resize((int(SW * k), int(SH * k)), Image.BICUBIC)
        x0, y0 = int(s(180) - s(120) * (1 - p)), int((H - sheet.size[1]) / 2 + s(4))
        sh = Image.new("RGBA", (sheet.size[0] + int(s(120)), sheet.size[1] + int(s(120))), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([s(60), s(80), s(60) + sheet.size[0], s(80) + sheet.size[1]], s(18), fill=(12, 6, 3, 160))
        fr.alpha_composite(sh.filter(ImageFilter.GaussianBlur(s(28))), (x0 - int(s(60)), y0 - int(s(60)))); fr.alpha_composite(sheet, (x0, y0))
        cx = s(1830)
        K.lines_card(fr, life(t, base.t0 + .4, 9e9, .55, .45), [(title, "serif_semi", 76, CREAM, 0), (sub, "sans_demi", 44, WARM, 18)], cx=cx, cy=s(300), pad=120)
        K.lines_card(fr, life(t, t_shows, 9e9, .55, .45), [("WHAT IT SHOWS", "sans_bold", 40, WARM, 0)] + [(x, "serif_semi", 62, CREAM, 22 if i == 0 else 8) for i, x in enumerate(shows)], cx=cx, cy=s(700), pad=120)
        K.lines_card(fr, life(t, t_not, 9e9, .55, .45), [("WHAT IT DOES NOT SHOW", "sans_bold", 40, WARM, 0)] + [(x, "serif_semi", 62, CREAM, 22 if i == 0 else 8) for i, x in enumerate(nots)], cx=cx, cy=s(1110), pad=120)
        K.tag(fr, "OUR ILLUSTRATION, NOT THE REAL DOCUMENT", spring(t - base.t0, .6)); return fr, {}
    base.t0 = 0.0; return base


# ================================================================== the stair and the box
def stair_base(t_dig, t_box, seed=9):
    """A drawn stair; the ground under it opens and a plain wooden box appears. No remains are shown."""
    K.fx(t_dig, "glide"); K.fx(t_box, "boom")

    def base(t):
        fr = K.drift_bg(t, seed); lay = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        P = lambda x, y: (s(x) * 2, s(y) * 2); g = spring(t - base.t0, 1.0)
        d.rectangle([*P(300, 850), *P(2260, 1330)], fill=(66, 46, 32, 255))                    # ground
        for i in range(7):                                                                    # seven steps rising to the right
            if g * 7 < i:
                break
            x = 760 + i * 190; y = 850 - (i + 1) * 92
            d.rectangle([*P(x, y), *P(x + 190, 850)], fill=(150, 130, 108, 255), outline=(228, 210, 180, 255), width=int(s(6) * 2))
        dig = spring(t - t_dig, 1.5)
        if dig > .01:
            d.rounded_rectangle([*P(1100 - 260 * dig, 880), *P(1100 + 260 * dig, 880 + 360 * dig)], radius=s(30) * 2, fill=(28, 16, 9, 255))
        b = spring(t - t_box, .6)
        if b > .01:
            x0, y0, x1, y1 = 940, 1060 - 30 * (1 - b), 1260, 1190 - 30 * (1 - b)
            d.rounded_rectangle([*P(x0, y0), *P(x1, y1)], radius=s(14) * 2, fill=(128, 82, 46, int(255 * min(1, b))), outline=(232, 200, 150, int(255 * min(1, b))), width=int(s(7) * 2))
            for yy in (y0 + 42, y0 + 88):
                d.line([P(x0 + 12, yy), P(x1 - 12, yy)], fill=(92, 56, 30, int(255 * min(1, b))), width=int(s(6) * 2))
        d.line([P(300, 850), P(2260, 850)], fill=(228, 210, 180, 255), width=int(s(8) * 2))
        fr.alpha_composite(lay.resize((W, H), Image.LANCZOS))
        if t_dig >= 0:                                     # as a plain backdrop behind a card it carries no labels
            M.chip(fr, spring(t - base.t0 - .5, .5), "A stair at the White Tower", s(1700), s(1000), 48)
            M.chip(fr, spring(t - t_box - .4, .5), "A wooden box, deep beneath", s(1700), s(1130), 48, origin=(s(1280), s(1120)))
        K.tag(fr, "OUR ILLUSTRATION, NOT TO SCALE", spring(t - base.t0, .6)); return fr, {}
    base.t0 = 0.0; return base


# ================================================================== the door light (our effect on the real painting)
def DOOR(t0, t1, fxy=(.06, .71), k=.6):
    """Everything sinks into shadow except the thin line of light along the floor, which breathes slowly."""
    def ov(fr, t, c):
        a = max(0.0, spring(t - t0, 1.2) - spring(t - t1, .7))
        if a <= .01 or not c.get("to"):
            return fr
        cx, cy = c["to"](*fxy); br = 1 + .08 * math.sin((t - t0) * 2.1)
        m = Image.new("L", (W // 4, H // 4), 0); d = ImageDraw.Draw(m); rx, ry = s(520) * br / 4, s(230) * br / 4
        d.ellipse([cx / 4 - rx, cy / 4 - ry, cx / 4 + rx, cy / 4 + ry], fill=255)
        m = m.filter(ImageFilter.GaussianBlur(max(1, s(120) / 4))).resize((W, H), Image.BICUBIC)
        dark = Image.new("RGBA", (W, H), (8, 4, 2, 0)); dark.putalpha(Image.eval(m, lambda v: int((255 - v) * k * a)))
        fr = fr.copy(); fr.alpha_composite(dark); return fr
    return ov
