"""Our own animated drawings for the Lady Jane Grey video: the family tree, timelines, the Tower plan, the flood, the rolled-up canvas.
Every one is marked ILLUSTRATION on screen (rule 6: our drawings are never mistaken for historical documents)."""
import math
from functools import lru_cache
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
import kit as K
import make_video as M

S = K.S; W, H, s = K.W, K.H, K.s
spring, life, font, tracked, tlen, glass, smooth = K.spring, K.life, K.font, K.tracked, K.tlen, K.glass, K.smooth
CREAM, SUB, WARM, DARK, BROWN, ORANGE = K.CREAM, K.SUB, K.WARM, K.DARK, K.BROWN, K.ORANGE


def fade_layer(lay, a):
    lay.putalpha(Image.eval(lay.getchannel("A"), lambda v: int(v * max(0.0, min(1.0, a))))); return lay


# ================================================================== family tree
COLX = [60, 700, 1340, 1980]; NW, NH = 520, 210
TREE = {
    "h7": (0, 845, "Henry VII", "King of England", "henry_vii"),
    "h8": (1, 575, "Henry VIII", "His son", "henry_viii"),
    "mt": (1, 1115, "Mary Tudor", "His younger daughter", None),
    "ed": (2, 305, "Edward VI", "Henry VIII’s son: the king", "edward_vi"),
    "ma": (2, 575, "Mary", "Edward’s half-sister", "mary_i"),
    "el": (2, 845, "Elizabeth", "Edward’s half-sister", "elizabeth_princess"),
    "fb": (2, 1115, "Frances Brandon", "Mary Tudor’s daughter", None),
    "jg": (3, 1115, "Jane Grey", "Frances’s daughter", "streatham_jane"),
}
EDGES = [("h7", "h8"), ("h7", "mt"), ("h8", "ed"), ("h8", "ma"), ("h8", "el"), ("mt", "fb"), ("fb", "jg")]


def _node_box(k):
    col, cy, *_ = TREE[k]; return (s(COLX[col]), s(cy - NH / 2), s(COLX[col] + NW), s(cy + NH / 2))


@lru_cache(maxsize=16)
def _thumb(name, hpx):
    im = K.asset(name); k = hpx / im.size[1]; im = im.resize((max(1, int(im.size[0] * k)), int(hpx)), Image.LANCZOS).convert("RGBA")
    m = S.aa(im.size, lambda d, q: d.rounded_rectangle([0, 0, im.size[0] * q, im.size[1] * q], s(14) * q, fill=(255, 255, 255, 255))).getchannel("A")
    im.putalpha(m); return im


def _edge_pts(a, b):
    ba, bb = _node_box(a), _node_box(b); x0, y0 = ba[2], (ba[1] + ba[3]) / 2; x1, y1 = bb[0], (bb[1] + bb[3]) / 2; xm = (x0 + x1) / 2
    return [(x0, y0), (xm, y0), (xm, y1), (x1, y1)]


def tree_base(appear, badges=(), seed=5):
    """appear: {node: seconds}. badges: [(seconds, node, text)]. A node's line draws as the node arrives."""
    for k, t in appear.items():
        K.fx(t, "tick")

    def base(t):
        fr = K.drift_bg(t, seed)
        for a, b in EDGES:
            if b in appear:
                pr = spring(t - appear[b] + .1, .7)
                if pr > .01:
                    S.polyline(fr, _edge_pts(a, b), min(1.0, pr), .9)
        for k, (col, cy, title, sub, img) in TREE.items():
            if k not in appear:
                continue
            p = spring(t - appear[k], .55)
            if p <= .01:
                continue
            x0, y0, x1, y1 = _node_box(k); par = next((a for a, b in EDGES if b == k), None)
            org = ((_node_box(par)[2], (_node_box(par)[1] + _node_box(par)[3]) / 2) if par else ((x0 + x1) / 2, y1))
            hl = k == "jg"; ft, fs = font("serif_semi", 52), font("sans_demi", 34); trt, trs = -.012 * s(52), .02 * s(34)

            def txt(d, w, h, img=img, title=title, sub=sub, hl=hl):
                tx = s(34)
                if img:
                    th = _thumb(img, int(h - s(36))); d._image.alpha_composite(th, (int(s(18)), int(s(18)))); tx = s(18) + th.size[0] + s(26)
                tracked(d, (tx, h / 2 - s(2)), title, ft, trt, CREAM); tracked(d, (tx, h / 2 + s(52)), sub, fs, trs, WARM if hl else SUB)
            glass(fr, (x0, y0, x1, y1), p, org, txt, 24, lift=s(20))
        for tb, k, text in badges:
            q = spring(t - tb, .45)
            if q > 0 and k in appear:
                x0, y0, x1, y1 = _node_box(k); M.chip(fr, q, text, x1 - s(110), y0 - s(8), 34, origin=(x1 - s(110), y0 + s(30)))
        K.tag(fr, "ILLUSTRATION", spring(t - base.t0, .6)); return fr, {}
    base.t0 = 0.0; return base


# ================================================================== generic horizontal timeline
AX0, AX1 = 220, 2340


def tl_base(v0, v1, ticks, events, brackets=(), y=760, seed=6, tag_text="ILLUSTRATION"):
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
        f = font("sans_demi", 34); lay2 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d2 = ImageDraw.Draw(lay2)
        for v, lab, major in ticks:
            if lab and pos(v) <= pos(v0) + (pos(v1) - pos(v0)) * g:
                tracked(d2, (pos(v), s(y) + s(98)), lab, f, .02 * s(34), SUB, "m")
        fr.alpha_composite(fade_layer(lay2, g))
        for (te, v, title, sub, lvl, anc) in events:
            p = spring(t - te, .55)
            if p <= .01:
                continue
            ft, fs = font("serif_semi", 54), font("sans_demi", 34); trt, trs = -.012 * s(54), .02 * s(34)
            bw = int(max(tlen(title, ft, trt), tlen(sub, fs, trs)) + s(84)); bh = int(s(54 + 34 + 92)); x = pos(v)
            bx = x - bw / 2 if anc == "c" else (x - bw + s(36) if anc == "r" else x - s(36))
            bx = min(max(bx, s(50)), W - s(50) - bw); by = s(y) - s(120) - bh - lvl * (bh + s(40))
            stem = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ds = ImageDraw.Draw(stem)
            top = by + bh; ds.line([(x, s(y)), (x, s(y) + (top - s(y)) * min(1, p * 1.2))], fill=WARM + (255,), width=max(2, int(s(5))))
            r = s(15) * (.6 + .4 * p); ds.ellipse([x - r, s(y) - r, x + r, s(y) + r], fill=ORANGE + (255,), outline=CREAM + (255,), width=max(2, int(s(4))))
            fr.alpha_composite(stem)

            def txt(dd, w, h, title=title, sub=sub):
                tracked(dd, (s(42), s(52) + s(40)), title, ft, trt, CREAM); tracked(dd, (s(42), s(52) + s(40) + s(54)), sub, fs, trs, WARM)
            glass(fr, (bx, by, bx + bw, by + bh), p, (x, top), txt, 22, lift=s(20))
        for (tb, va, vb, label, row) in brackets:
            q = spring(t - tb, .7)
            if q <= .01:
                continue
            yb = s(y) + s(190) + row * s(135); xa, xb = pos(va), pos(vb); xm = (xa + xb) / 2; xe = xm + (xb - xm) * q; xs = xm - (xm - xa) * q
            lay3 = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); d3 = ImageDraw.Draw(lay3); w3 = max(2, int(s(6) * 2))
            d3.line([(xs * 2, yb * 2), (xe * 2, yb * 2)], fill=ORANGE + (255,), width=w3)
            for xx in (xs, xe):
                d3.line([(xx * 2, (yb - s(22)) * 2), (xx * 2, (yb + s(22)) * 2)], fill=ORANGE + (255,), width=w3)
            fr.alpha_composite(lay3.resize((W, H), Image.LANCZOS))
            M.chip(fr, spring(t - tb - .15, .5), label, xm, yb + s(78), 44, origin=(xm, yb))
        K.tag(fr, tag_text, spring(t - t0, .6)); return fr, {}
    base.t0 = 0.0; return base


# ================================================================== the Tower of London (schematic, not to scale)
def tower_base(t_hill, t_green, t_walk, seed=7):
    K.fx(t_hill, "shimmer"); K.fx(t_green, "shimmer"); K.fx(t_walk, "glide")
    C0 = (74, 47, 31); WALL = (190, 170, 140); GREEN = (84, 120, 70); RIVER = (58, 78, 92)

    def base(t):
        fr = K.drift_bg(t, seed); lay = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); k = 2
        P = lambda x, y: (s(x) * k, s(y) * k)
        d.rectangle([P(0, 1110)[0], P(0, 1110)[1], P(2560, 1440)[0], P(2560, 1440)[1]], fill=RIVER + (235,))
        d.rounded_rectangle([*P(900, 330), *P(2300, 1060)], radius=s(30) * k, fill=C0 + (255,), outline=WALL + (255,), width=int(s(12) * k))   # outer wall
        d.rounded_rectangle([*P(1000, 420), *P(2200, 980)], radius=s(20) * k, fill=(96, 64, 44, 255), outline=WALL + (230,), width=int(s(7) * k))  # inner ward
        d.rectangle([*P(1560, 560), *P(1860, 820)], fill=(214, 196, 166, 255), outline=CREAM + (255,), width=int(s(5) * k))                    # White Tower
        d.ellipse([*P(1060, 600), *P(1400, 860)], fill=GREEN + (255,), outline=(120, 160, 100, 255), width=int(s(5) * k))                      # Tower Green
        d.ellipse([*P(180, 380), *P(720, 760)], fill=(110, 92, 62, 255), outline=(150, 128, 92, 255), width=int(s(5) * k))                     # Tower Hill, outside the walls
        fr.alpha_composite(lay.resize((W, H), Image.LANCZOS))
        f = font("sans_demi", 34)
        for txt, x, y_ in (("The Tower", 1600, 392), ("White Tower", 1710, 700), ("River Thames", 520, 1290)):
            lab = Image.new("RGBA", (W, H), (0, 0, 0, 0)); tracked(ImageDraw.Draw(lab), (s(x), s(y_)), txt, f, .03 * s(34), CREAM, "m"); fr.alpha_composite(fade_layer(lab, .8))
        ph = spring(t - t_hill, .55)
        if ph > .01:
            M.chip(fr, ph, "Tower Hill: outside the walls", s(450), s(300), 44, origin=(s(450), s(560)))
            M.chip(fr, spring(t - t_hill - .5, .5), "Guildford, in front of a crowd", s(450), s(850), 40, origin=(s(450), s(760)))
        pg = spring(t - t_green, .55)
        if pg > .01:
            M.chip(fr, pg, "Tower Green: inside", s(1230), s(1040) + s(20), 44, origin=(s(1230), s(860)))
            M.chip(fr, spring(t - t_green - .5, .5), "Jane", s(1230), s(770), 48, origin=(s(1230), s(800)), serif=True)
        pw = spring(t - t_walk, 1.4)
        if pw > .01:
            S.polyline(fr, [(s(1000), s(470)), (s(1110), s(540)), (s(1180), s(650))], pw, 1.0)
        K.tag(fr, "ILLUSTRATION: NOT TO SCALE", spring(t - base.t0, .6)); return fr, {}
    base.t0 = 0.0; return base


# ================================================================== the flood (overlay) and the rolled canvas (shot)
def FLOOD(t0, t1, lvl=.64):
    K.fx(t0, "low"); K.fx(t0 + .6, "wind")

    def ov(fr, t, c):
        a = spring(t - t0, 1.0) * (1 - spring(t - t1, .6))
        if a <= .01:
            return fr
        h = H * lvl * spring(t - t0, 1.7); lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        pts = [(x, H - h + math.sin(x / s(120) + t * 1.8) * s(9) + math.sin(x / s(47) - t * 2.6) * s(4)) for x in range(0, W + 16, 16)]
        d.polygon(pts + [(W, H), (0, H)], fill=(24, 46, 58, int(170 * a)))
        d.line(pts, fill=(150, 190, 205, int(150 * a)), width=max(1, int(s(4))))
        fr = fr.copy(); fr.alpha_composite(lay); K.tag(fr, "ILLUSTRATION", a); return fr
    return ov


def roll_base(name, t_roll, t_unroll, dur, seed=8):
    """The canvas card narrows into a roll (cylinder shading), waits in the dark, then opens again."""
    hpx = int(H * .80)

    def base(t):
        fr = K.drift_bg(t, seed, K.blur_of(name)); f = 1.0
        f -= .94 * smooth((t - t_roll) / 1.8); f += .94 * smooth((t - t_unroll) / 1.8)
        im, _ = K.card_img(name, hpx); w = max(10, int(im.size[0] * f)); sm = im.resize((w, im.size[1]), Image.BICUBIC)
        if f < .9:                                              # cylinder shading grows as it rolls
            q = (1 - f) / .94; prof = [int(255 * (1 - q * (.55 + .45 * (abs(x / max(1, w - 1) - .5) * 2) ** 2))) for x in range(w)]
            shade = Image.new("L", (w, 1)); shade.putdata(prof); shade = shade.resize((w, im.size[1]))
            rgb = Image.composite(sm.convert("RGB"), Image.new("RGB", sm.size, (10, 6, 4)), shade); rgb.putalpha(sm.getchannel("A")); sm = rgb
        x0 = (W - w) / 2; y0 = (H - sm.size[1]) / 2; fr.alpha_composite(sm, (int(x0), int(y0)))
        K.tag(fr, "ILLUSTRATION", .0 if abs(f - 1) < .02 else 1.0); return fr, {}
    base.t0 = 0.0; return base


# ================================================================== Anne of Cleves: node-and-arrow drawings, layers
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


def nodes_base(nodes, arrows, seed=5, tag_text="ILLUSTRATION"):
    """nodes: {key: (cx, cy, title, sub, t_in)} (cx, cy as fractions of the frame). arrows: [(k0, k1, t_in, label or None, both_ways)]."""
    for k, (_, _, _, _, ti) in nodes.items():
        K.fx(ti, "shimmer")
    for a in arrows:
        K.fx(a[2], "glide")
    geo = {}
    for k, (fx_, fy_, title, sub, ti) in nodes.items():
        rows = [(title, "serif_semi", 66, CREAM, 0), (sub, "sans_demi", 38, WARM, 14)]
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
            M.chip(fr, p, label, mx, my, 40)
        K.tag(fr, tag_text, spring(t - base.t0, .6)); return fr, {}
    base.t0 = 0.0; return base


def layers_base(t_paint, t_vellum, t_canvas, seed=6):
    """Oil paint on vellum on canvas: three slabs that drop in one by one (not to scale)."""
    for ti in (t_paint, t_vellum, t_canvas):
        K.fx(ti, "shimmer")

    def base(t):
        fr = K.drift_bg(t, seed); cx = W * .36; w = s(1100); hh = s(150)
        specs = [(t_canvas, "canvas", (150, 122, 88), "Canvas", "the support it is glued to", 2), (t_vellum, "vellum", (236, 222, 190), "Vellum", "a fine animal skin", 1), (t_paint, "paint", None, "Oil paint", "Holbein’s portrait layer", 0)]
        for ti, nm, col, lab, sub, level in specs:
            p = spring(t - ti, .6)
            if p <= .01:
                continue
            y = H * .5 + (level - 1) * s(215) - s(120) * (1 - p) + s(20); a = min(1, p * 1.2)
            if nm == "paint":
                strip = K.asset("paint:.5,.45,1.0,%.3f" % (w / hh)).resize((int(w), int(hh)), Image.LANCZOS).convert("RGBA")
            else:
                strip = Image.new("RGBA", (int(w), int(hh)), col + (255,))
                if nm == "canvas":
                    dd = ImageDraw.Draw(strip)
                    for xx in range(0, int(w), int(s(14))):
                        dd.line([(xx, 0), (xx, hh)], fill=(120, 96, 66, 120), width=max(1, int(s(2))))
                    for yy in range(0, int(hh), int(s(14))):
                        dd.line([(0, yy), (w, yy)], fill=(120, 96, 66, 120), width=max(1, int(s(2))))
            m = S.aa(strip.size, lambda dr, q: dr.rounded_rectangle([0, 0, strip.size[0] * q, strip.size[1] * q], s(22) * q, fill=(255, 255, 255, 255))).getchannel("A")
            strip.putalpha(Image.eval(m, lambda v: int(v * a)))
            shadow = Image.new("RGBA", (int(w + s(120)), int(hh + s(120))), (0, 0, 0, 0)); ImageDraw.Draw(shadow).rounded_rectangle([s(60), s(76), s(60) + w, s(76) + hh], s(22), fill=(20, 10, 5, int(150 * a)))
            fr.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(s(24))), (int(cx - w / 2 - s(60)), int(y - hh / 2 - s(60)))); fr.alpha_composite(strip, (int(cx - w / 2), int(y - hh / 2)))
            M.chip(fr, spring(t - ti - .3, .5), lab + ":  " + sub, cx + w / 2 + s(300) + s(60), y, 44, origin=(cx + w / 2, y))
        K.tag(fr, "OUR ILLUSTRATION, NOT TO SCALE", spring(t - base.t0, .6)); return fr, {}
    base.t0 = 0.0; return base
