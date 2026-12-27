"""Our own animated drawings: the map, the crossing clock, the Durham boat, the three versions, Leutze's two countries, the shrinking army.
Each is marked ILLUSTRATION on screen."""
import math, random
from functools import lru_cache
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps
import kit as K
import make_video as M

S = K.S; W, H, s = K.W, K.H, K.s
spring, life, font, tracked, tlen, glass, smooth = K.spring, K.life, K.font, K.tracked, K.tlen, K.glass, K.smooth
CREAM, SUB, WARM, DARK, BROWN, ORANGE = K.CREAM, K.SUB, K.WARM, K.DARK, K.BROWN, K.ORANGE


# ================================================================== map (lat, lon)
KX = math.cos(math.radians(40.2))
LAND, WATER, RIVER = (74, 47, 31), (27, 22, 22), (120, 128, 132)
OCEAN = [(40.90, -71.5), (40.86, -72.0), (40.75, -72.9), (40.62, -73.55), (40.58, -73.9), (40.55, -74.02), (40.50, -74.05), (40.47, -74.26),
         (40.42, -74.10), (40.46, -73.99), (40.30, -73.98), (40.10, -74.03), (39.90, -74.08), (39.70, -74.15), (39.50, -74.30), (39.36, -74.42),
         (39.20, -74.62), (39.00, -74.80), (38.93, -74.92), (39.05, -74.93), (39.20, -75.03), (39.30, -75.20), (39.38, -75.42), (39.48, -75.50),
         (39.58, -75.52), (39.66, -75.55), (39.60, -75.60), (39.45, -75.58), (39.30, -75.46), (39.15, -75.40), (39.00, -75.32), (38.85, -75.18),
         (38.78, -75.09), (38.50, -75.05), (38.0, -75.1), (38.0, -71.5)]
CHESAPEAKE = [(39.56, -76.08), (39.45, -76.22), (39.36, -76.38), (39.27, -76.45), (39.28, -76.60), (39.22, -76.48), (39.10, -76.42), (38.95, -76.45),
              (38.70, -76.52), (38.40, -76.40), (38.0, -76.3), (38.0, -76.0), (38.40, -76.25), (38.70, -76.30), (38.95, -76.25), (39.10, -76.20),
              (39.25, -76.18), (39.40, -76.05), (39.52, -75.98)]
DELAWARE = [(41.37, -74.69), (41.20, -74.87), (41.05, -75.03), (40.97, -75.14), (40.85, -75.09), (40.69, -75.20), (40.60, -75.19), (40.55, -75.09),
            (40.47, -75.06), (40.40, -75.03), (40.36, -74.95), (40.32, -74.90), (40.298, -74.873), (40.25, -74.81), (40.21, -74.775), (40.17, -74.74),
            (40.14, -74.72), (40.12, -74.78), (40.085, -74.86), (40.04, -74.94), (40.00, -75.02), (39.96, -75.09), (39.93, -75.135), (39.88, -75.20),
            (39.85, -75.33), (39.80, -75.42), (39.73, -75.53), (39.66, -75.55)]
HUDSON = [(41.40, -73.95), (41.0, -73.91), (40.85, -73.95), (40.70, -74.02), (40.62, -74.04), (40.56, -74.03)]
SUSQ = [(39.55, -76.08), (39.80, -76.22), (40.05, -76.52), (40.25, -76.88), (40.45, -76.95)]
BORDERS = [[(41.36, -74.69), (41.0, -73.91)], [(39.72, -75.79), (39.72, -77.6)], [(39.72, -75.79), (38.4, -75.79)]]
STATES = [("PENNSYLVANIA", (40.62, -75.85)), ("NEW JERSEY", (40.02, -74.42)), ("NEW YORK", (41.13, -74.28)), ("MARYLAND", (39.42, -76.95)),
          ("ATLANTIC OCEAN", (39.55, -73.62))]

NYC, TRENTON, PHILA, BALT, MCK = (40.71, -74.0), (40.222, -74.762), (39.952, -75.165), (39.29, -76.61), (40.297, -74.885)
RETREAT = [(40.71, -74.0), (40.85, -73.95), (40.85, -73.97), (40.886, -74.043), (40.735, -74.17), (40.486, -74.45), (40.35, -74.66), (40.222, -74.762),
           (40.215, -74.80), (40.27, -74.92)]
CONGRESS = [PHILA, (39.70, -75.75), (39.48, -76.20), BALT]
TOWNS = [("Princeton", (40.349, -74.659)), ("Bordentown", (40.146, -74.712)), ("Bristol", (40.100, -74.852)), ("Burlington", (40.071, -74.865)),
         ("New Hope", (40.364, -74.951)), ("Pennington", (40.328, -74.791)), ("New Brunswick", (40.486, -74.452)), ("Newark", (40.735, -74.172)),
         ("Trenton", TRENTON), ("Philadelphia", PHILA)]


def river_lon(lat):
    for (a0, o0), (a1, o1) in zip(DELAWARE, DELAWARE[1:]):
        if min(a0, a1) <= lat <= max(a0, a1) and a0 != a1:
            return o0 + (o1 - o0) * (lat - a0) / (a1 - a0)
    return -74.9


MARCH = [(40.300, -74.862), (40.29, -74.835), (40.272, -74.812), (40.25, -74.785), (40.226, -74.765)]


def mcam(keys, t):
    _, (la, lo, sp), _ = keys[0]; c = [la, lo, math.log(sp)]; prev = c[:]
    for tk, (la, lo, sp), r in keys[1:]:
        tgt = [la, lo, math.log(sp)]; p = spring(t - tk, r)
        for i in range(3):
            c[i] += (tgt[i] - prev[i]) * p
        prev = tgt
    c[2] -= .004 * (t - keys[0][0])
    return c[0], c[1], math.exp(c[2])


@lru_cache(maxsize=1)
def vignette():
    m = Image.new("L", (64, 36), 0); d = ImageDraw.Draw(m)
    for i in range(18):
        d.rectangle([i * 1.4, i * .8, 63 - i * 1.4, 35 - i * .8], fill=int(150 * (1 - i / 18) ** 2))
    v = Image.new("RGBA", (W, H), (8, 4, 2, 0)); v.putalpha(m.resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(s(40)))); return v


def label(fr, xy, text, a, kind="serif_semi", size=46, col=CREAM, anchor="l", track=None):
    if a <= 0:
        return
    f = font(kind, size); tr = track if track is not None else (-.01 if kind.startswith("serif") else .02) * s(size)
    if anchor == "r":
        xy = (xy[0] - tlen(text, f, tr), xy[1]); anchor = "l"
    lay = Image.new("RGBA", fr.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay); tracked(d, xy, text, f, tr, col, anchor)
    sh = lay.getchannel("A").filter(ImageFilter.GaussianBlur(s(6))); shadow = Image.new("RGBA", fr.size, (10, 5, 2, 0)); shadow.putalpha(Image.eval(sh, lambda v: int(v * .8 * a)))
    lay.putalpha(Image.eval(lay.getchannel("A"), lambda v: int(v * a))); fr.alpha_composite(shadow); fr.alpha_composite(lay)


def map_base(keys, events, sleet=None, local=True):
    """events: dicts with 'k' in path / dot / x / shuttle / troops / text; times in the segment."""
    def base(t):
        la, lo, sp = mcam(keys, t); ww = sp * KX; z = W / ww

        def P2(p):                                          # to 2x pixels
            return ((p[1] * KX - lo * KX) * z + W / 2) * 2, ((la - p[0]) * z + H / 2) * 2
        img = Image.new("RGB", (W * 2, H * 2), LAND); d = ImageDraw.Draw(img, "RGBA")
        d.polygon([P2(p) for p in OCEAN], fill=WATER); d.polygon([P2(p) for p in CHESAPEAKE], fill=WATER)
        rw = max(s(9), .0042 / sp * W) * 2
        for line, wdt in ((DELAWARE, rw), (HUDSON, rw * 1.4), (SUSQ, rw * .8)):
            d.line([P2(p) for p in line], fill=WATER, width=int(wdt), joint="curve")
            d.line([P2(p) for p in line], fill=RIVER + (90,), width=max(1, int(s(2.5) * 2)), joint="curve")
        for b in BORDERS:
            a, c = P2(b[0]), P2(b[1]); n = int(math.dist(a, c) / (s(26) * 2)) + 1
            for i in range(0, n, 2):
                q0, q1 = i / n, min(1, (i + 1) / n); d.line([(a[0] + (c[0] - a[0]) * q0, a[1] + (c[1] - a[1]) * q0), (a[0] + (c[0] - a[0]) * q1, a[1] + (c[1] - a[1]) * q1)], fill=SUB + (70,), width=max(1, int(s(3) * 2)))
        for e in events:                                    # lines and marks drawn at 2x for smooth edges
            if e["k"] == "path":
                pr = spring(t - e["t0"], e.get("r", 1.6)); a = 1 - spring(t - e.get("t1", 9e9), .4)
                if pr > 0 and a > 0:
                    pts = [P2(p) for p in e["pts"]]; c = (e.get("col", CREAM)) + (int(240 * a),)
                    seg = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]; left = sum(seg) * pr; out = [pts[0]]
                    for i, L in enumerate(seg):
                        if left >= L:
                            out.append(pts[i + 1]); left -= L
                        else:
                            q = left / max(L, 1e-6); out.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * q, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * q)); break
                    wd = int(s(e.get("w", 7)) * 2)
                    if e.get("dash"):
                        acc = 0.0
                        for i in range(len(out) - 1):
                            L = math.dist(out[i], out[i + 1]); n = max(1, int(L / (s(22) * 2)))
                            for j in range(n):
                                if (int(acc / (s(22) * 2)) + j) % 2 == 0:
                                    q0, q1 = j / n, (j + 1) / n
                                    d.line([(out[i][0] + (out[i + 1][0] - out[i][0]) * q0, out[i][1] + (out[i + 1][1] - out[i][1]) * q0),
                                            (out[i][0] + (out[i + 1][0] - out[i][0]) * q1, out[i][1] + (out[i + 1][1] - out[i][1]) * q1)], fill=c, width=wd)
                            acc += L
                    else:
                        d.line(out, fill=(10, 5, 2, int(110 * a)), width=wd + int(s(5) * 2), joint="curve"); d.line(out, fill=c, width=wd, joint="curve")
                    if len(out) > 1 and e.get("arrow", True):
                        (x0, y0), (x1, y1) = out[-2], out[-1]; ang = math.atan2(y1 - y0, x1 - x0); L = s(30) * 2
                        d.polygon([(x1 + math.cos(ang) * L * .4, y1 + math.sin(ang) * L * .4), (x1 - math.cos(ang - .5) * L, y1 - math.sin(ang - .5) * L),
                                   (x1 - math.cos(ang + .5) * L, y1 - math.sin(ang + .5) * L)], fill=c)
            elif e["k"] == "x":
                p = spring(t - e["t0"], .45) * (1 - spring(t - e.get("t1", 9e9), .35))
                if p > 0:
                    x, y = P2(e["at"]); r = s(26) * 2 * (.6 + .4 * p); c = WARM + (int(255 * p),)
                    d.line([(x - r, y - r), (x + r, y + r)], fill=c, width=int(s(9) * 2)); d.line([(x - r, y + r), (x + r, y - r)], fill=c, width=int(s(9) * 2))
            elif e["k"] == "shuttle":
                a = max(0.0, spring(t - e["t0"], .6) - spring(t - e.get("t1", 9e9), .4))
                if a > 0:
                    A, B = P2(e["a"]), P2(e["b"]); ang = math.atan2(B[1] - A[1], B[0] - A[0])
                    for j in range(e.get("n", 3)):
                        ph = ((t - e["t0"]) / e.get("per", 3.2) + j / e.get("n", 3)) % 1; q = smooth(1 - abs(1 - 2 * ph)); off = (j - 1) * s(40) * 2
                        x = A[0] + (B[0] - A[0]) * q - math.sin(ang) * off; y = A[1] + (B[1] - A[1]) * q + math.cos(ang) * off
                        L, Wd = s(62) * 2, s(17) * 2; ca, sa = math.cos(ang), math.sin(ang)
                        d.polygon([(x - ca * L, y - sa * L), (x - sa * Wd, y + ca * Wd), (x + ca * L, y + sa * L), (x + sa * Wd, y - ca * Wd)], fill=CREAM + (int(235 * a),))
            elif e["k"] == "ice":                           # floes drifting down the river
                a = spring(t - e["t0"], .6)
                if a > 0:
                    A, B = P2(e["a"]), P2(e["b"]); L = math.dist(A, B); ux, uy = (B[0] - A[0]) / L, (B[1] - A[1]) / L; rnd = random.Random(3)
                    for j in range(e.get("n", 30)):
                        u = (rnd.random() * L + t * s(38) * 2 * (.7 + .6 * rnd.random())) % L; v = (rnd.random() - .5) * rw * .8; r = s(rnd.uniform(5, 13)) * 2
                        x, y = A[0] + ux * u - uy * v, A[1] + uy * u + ux * v; k = rnd.randint(5, 7); ph = rnd.random() * 6
                        d.polygon([(x + r * math.cos(ph + 6.283 * i / k) * (.7 + .3 * ((i * 7) % 3) / 2), y + r * math.sin(ph + 6.283 * i / k) * .8) for i in range(k)],
                                  fill=(205, 212, 214, int(150 * a)))
            elif e["k"] == "troops":
                p = spring(t - e["t0"], .5) * (1 - spring(t - e.get("t1", 9e9), .4))
                if p > 0:
                    x, y = P2(e["at"]); q = s(15) * 2
                    for i in range(4):
                        for j in range(3):
                            xx, yy = x + (i - 1.5) * q * 2.1, y + (j - 1) * q * 2.1 - q * 3.4
                            d.rectangle([xx - q * .8, yy - q * .8, xx + q * .8, yy + q * .8], fill=SUB + (int(200 * p),), outline=DARK + (int(200 * p),), width=max(1, int(s(2) * 2)))
        fr = img.reduce(2).convert("RGBA"); fr.alpha_composite(vignette())
        if sleet:
            fr = M.sleet(fr, max(0.0, spring(t - sleet[0], .9) - spring(t - sleet[1], .7)) * .75, t)
        to = lambda p: ((p[1] * KX - lo * KX) * z + W / 2, (la - p[0]) * z + H / 2)
        sa = spring(t - keys[0][0], .8)
        for name, p in STATES:
            x, y = to(p); label(fr, (x, y), name, .55 * sa, "sans_bold", 34, SUB, "m", .2 * s(34))
        x, y = to((40.78, -75.08)); label(fr, (x, y), "Delaware River", .7 * sa, "serif_semi", 40, SUB, "l")
        kla, klo, ksp = keys[-1][1]
        if local and ksp < 1.3:                           # state names beside the river, fixed to the shot's final view
            vh = ksp * KX * H / W; rl = river_lon(kla)
            pos = local if isinstance(local, dict) else {"PENNSYLVANIA": (kla + .22 * vh, rl - .26 * ksp), "NEW JERSEY": (kla - .22 * vh, rl + .26 * ksp)}
            for nm, p in pos.items():
                x, y = to(p); label(fr, (x, y), nm, .5 * sa, "sans_bold", 34, SUB, "m", .2 * s(34))
        if sp < 1.8:
            ta = sa * min(1, (1.8 - sp) / .5); dd2 = ImageDraw.Draw(fr, "RGBA")
            for nm, p in TOWNS:
                if any(e["k"] == "dot" and math.dist(e["at"], p) < .02 for e in events):
                    continue
                x, y = to(p)
                if -50 < x < W + 50 and -50 < y < H + 50:
                    r = s(6); dd2.ellipse([x - r, y - r, x + r, y + r], fill=SUB + (int(150 * ta),))
                    label(fr, (x + s(16), y + s(11)), nm, .62 * ta, "sans_demi", 32, SUB, "l")
        for e in events:
            if e["k"] == "dot":
                p = spring(t - e["t0"], .45) * (1 - spring(t - e.get("t1", 9e9), .35))
                if p > 0:
                    x, y = to(e["at"]); d2 = ImageDraw.Draw(fr, "RGBA"); r = s(12) * (.5 + .5 * p)
                    d2.ellipse([x - r, y - r, x + r, y + r], fill=ORANGE + (int(255 * p),), outline=CREAM + (int(240 * p),), width=max(1, int(s(3.5))))
                    side = e.get("side", "r"); off = s(30)
                    xy = {"r": (x + off, y + s(15)), "l": (x - off, y + s(15)), "t": (x, y - s(34)), "b": (x, y + s(64))}[side]
                    label(fr, (xy[0], xy[1] + s(10) * (1 - p)), e["label"], p, "serif_semi", e.get("size", 50), CREAM, {"r": "l", "l": "r", "t": "m", "b": "m"}[side])
                    if e.get("sub"):
                        label(fr, (xy[0], xy[1] + s(56)), e["sub"], p, "sans_demi", 38, WARM, {"r": "l", "l": "r", "t": "m", "b": "m"}[side])
            elif e["k"] == "text":
                p = life(t, e["t0"], e.get("t1", 9e9), .45, .4)
                if p > 0:
                    x, y = to(e["at"]); label(fr, (x, y + s(10) * (1 - p)), e["text"], p, e.get("kind", "sans_demi"), e.get("size", 42), e.get("col", WARM), e.get("anchor", "m"))
        K.tag(fr, "ILLUSTRATION  ·  MAP", sa)
        return fr, {}
    base.keys = [k[0] for k in keys] + [e[f] for e in events for f in ("t0", "t") if f in e and isinstance(e[f], (int, float))]; return base


# ================================================================== the crossing clock (6 pm -> 9 am)
def clock_base(t0, cues):
    """cues: head (list of (t, hour from 6 pm)), labels (t, hour, text, row), late (t), sunrise (t)."""
    def base(t):
        fr = K.drift_bg(t, 5); fr = M.sleet(fr, .55, t)
        p = spring(t - t0, .6); pw, ph = s(2200), s(640); x0, y0 = (W - pw) / 2, (H - ph) / 2 + s(30)
        head = cues["head"][0][1]
        for (ta, ha), (tb, hb) in zip(cues["head"], cues["head"][1:]):
            head += (hb - ha) * spring(t - tb, 1.1)
        sun = spring(t - cues["sunrise"], 1.4); late = spring(t - cues["late"], .6)
        fb, fs, fh = font("serif_semi", 56), font("sans_demi", 40), font("sans_demi", 34)

        def txt(d, w, h):
            a, b, yl = s(110), w - s(110), s(380); X = lambda hr: a + (b - a) * hr / 15
            if sun > 0:                                       # morning light from about 7 am
                g = Image.new("L", (256, 1)); [g.putpixel((i, 0), int(150 * sun * smooth((i / 255 - .0) * 1.6))) for i in range(256)]
                glow = Image.new("RGBA", (int(b - X(12.6)), int(s(70))), (245, 170, 90, 0)); glow.putalpha(g.resize(glow.size)); d._image.alpha_composite(glow, (int(X(12.6)), int(yl - s(35))))
            d.line([(a, yl), (b, yl)], fill=SUB + (110,), width=max(1, int(s(4))))
            for hr in range(16):
                tk = s(18) if hr % 3 == 0 else s(9); d.line([(X(hr), yl - tk), (X(hr), yl + tk)], fill=SUB + (150,), width=max(1, int(s(3))))
            for hr, nm in ((0, "6 PM"), (3, "9 PM"), (6, "MIDNIGHT"), (9, "3 AM"), (12, "6 AM"), (15, "9 AM")):
                tracked(d, (X(hr), yl + s(74)), nm, fh, .06 * s(34), SUB, "m")
            d.line([(a, yl), (X(head), yl)], fill=CREAM + (255,), width=max(1, int(s(9))))
            r = s(16); d.ellipse([X(head) - r, yl - r, X(head) + r, yl + r], fill=ORANGE + (255,), outline=CREAM + (255,), width=max(1, int(s(4))))
            for tl, hr, text, row, al in cues["labels"]:
                q = spring(t - tl, .45)
                if q <= 0:
                    continue
                yy = yl - (s(150) if row == 0 else s(250)); lay = Image.new("RGBA", (w, h), (0, 0, 0, 0)); dd = ImageDraw.Draw(lay)
                dd.line([(X(hr), yl - s(24)), (X(hr), yy - s(46))], fill=CREAM + (200,), width=max(1, int(s(3))))
                tx = X(hr) + s(16) if al == "l" else X(hr) - s(16) - tlen(text, fb, -.01 * s(56))
                tracked(dd, (tx, yy + s(4) * (1 - q)), text, fb, -.01 * s(56), CREAM, "l")
                lay.putalpha(Image.eval(lay.getchannel("A"), lambda v: int(v * q))); d._image.alpha_composite(lay)
            if late > 0:
                lay = Image.new("RGBA", (w, h), (0, 0, 0, 0)); dd = ImageDraw.Draw(lay); yb = yl + s(140)
                dd.line([(X(6), yb - s(16)), (X(6), yb), (X(9), yb), (X(9), yb - s(16))], fill=WARM + (255,), width=max(1, int(s(4))))
                tracked(dd, ((X(6) + X(9)) / 2, yb + s(60)), "3 hours late", fs, .02 * s(40), WARM, "m")
                lay.putalpha(Image.eval(lay.getchannel("A"), lambda v: int(v * late))); d._image.alpha_composite(lay)
        glass(fr, (x0, y0, x0 + pw, y0 + ph), p, (W / 2, H / 2), txt, 36)
        M.chip(fr, life(t, t0 + .3, 9e9, .45, .4), "The night of December 25 to 26, 1776", W / 2, y0 - s(80), 44)
        K.tag(fr, "ILLUSTRATION  ·  TIMELINE", p)
        return fr, {}
    return base


# ================================================================== Durham boat, to scale with a 6 ft man
def _person(d, x, base, h, a, pole=False):
    M.person(d, x, base, h, a)
    if pole:
        d.line([(x + h * .12, base - h * .78), (x + h * .55, base + h * .55)], fill=CREAM + (int(200 * a),), width=max(1, int(h * .03)))


def boat_base(t0, t_stretch, compare_at=None, ferry_at=None):
    def base(t):
        fr = K.drift_bg(t, 6); p = spring(t - t0, .6)
        pw, ph = s(2240), s(640); x0 = (W - pw) / 2; y0 = s(330) if compare_at is None else s(170)
        Lft = 40 + 20 * smooth((t - t_stretch) / 2.2); fb, fs = font("serif_semi", 52), font("sans_demi", 40)

        def txt(d, w, h):
            ppf = (w - s(420)) / 60; bx = s(300); wl = h - s(200)
            L = Lft * ppf; dep = 3.6 * ppf
            hull = [(bx, wl - dep), (bx + 5 * ppf, wl), (bx + L - 5 * ppf, wl), (bx + L, wl - dep)]
            top = [(bx + L * i / 20, wl - dep + .35 * ppf * math.sin(math.pi * i / 20)) for i in range(20, -1, -1)]
            lay = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0)); dd = ImageDraw.Draw(lay)
            poly = [(x * 2, y * 2) for x, y in hull + top]
            dd.polygon(poly, fill=CREAM + (60,)); dd.line(poly + [poly[0]], fill=CREAM + (240,), width=int(s(5) * 2), joint="curve")
            for i in range(1, 5):                              # men at the poles, 6 ft, to scale
                _person(dd, (bx + L * i / 5.2) * 2, (wl - dep * .55) * 2, 6 * ppf * 2, .85, pole=True)
            _person(dd, (bx - s(120)) * 2, wl * 2, 6 * ppf * 2, 1.0)
            for k in range(0, int(w / s(60))):                # water line
                xx = k * s(60); dd.arc([xx * 2, (wl - s(8)) * 2, (xx + s(60)) * 2, (wl + s(8)) * 2], 0, 180, fill=SUB + (90,), width=int(s(3) * 2))
            K.M.dims_line(dd, (bx * 2, (wl + s(80)) * 2), ((bx + L) * 2, (wl + s(80)) * 2), 1.0, 1.0)
            d._image.alpha_composite(lay.resize((w, h), Image.LANCZOS))
            tracked(d, (bx + L / 2, wl + s(160)), f"{int(round(Lft))} feet" if t < t_stretch + 2.3 else "40 to 60 feet", fb, -.01 * s(52), CREAM, "m")
            tracked(d, (bx - s(120), wl + s(70)), "6 ft", fs, .02 * s(40), WARM, "m")
            tracked(d, (s(60), s(84)), "A Durham boat", fb, -.01 * s(52), CREAM)
            tracked(d, (s(60), s(140)), "Long, heavy freight boat with high sides", fs, .02 * s(40), WARM)
        glass(fr, (x0, y0, x0 + pw, y0 + ph), p, (W / 2, y0 + ph / 2), txt, 36)
        if compare_at is not None:
            q = spring(t - compare_at, .55)
            box = K.put_card(fr, "paint:.50,.66,.92,3.4", W / 2, s(1080), .27, q, 0)
            if box:
                M.chip(fr, life(t, compare_at + .3, 9e9, .45, .4), "In the painting: a small rowboat, low sides, packed with men", W / 2, box[3] + s(54), 40)
        if ferry_at is not None:
            M.chip(fr, life(t, ferry_at, 9e9, .45, .4), "Ferries carried the horses and the cannons", W / 2, y0 + ph + s(110), 46)
        K.tag(fr, "ILLUSTRATION  ·  TO SCALE", p)
        return fr, {}
    return base


# ================================================================== three versions of the painting
@lru_cache(maxsize=4)
def thumb(kind, wpx):
    im = S.MIPS[2]; hpx = int(wpx * S.IH / S.IW); im = im.resize((wpx, hpx), Image.LANCZOS)
    if kind != "real":
        im = ImageEnhance.Brightness(ImageOps.grayscale(im).convert("RGB")).enhance(.55)
    im = im.convert("RGBA"); m = S.aa(im.size, lambda d, q: d.rounded_rectangle([0, 0, im.size[0] * q, im.size[1] * q], s(18) * q, fill=(255, 255, 255, 255))).getchannel("A")
    im.putalpha(m); return im


def versions_base(slots):
    """slots: dict(t_in, title, year, kind real|lost|small, lines=[(t, text)], dead=t or None)."""
    def base(t):
        fr = K.drift_bg(t, 7); sw, sh, gap = s(700), s(800), s(64); y0 = (H - sh) / 2 + s(40)
        fy, fb, fl = font("sans_bold", 34), font("serif_semi", 66), font("sans_demi", 38)
        lay_x = lambda n, i: (W - n * sw - (n - 1) * gap) / 2 + i * (sw + gap)
        for i, sl in enumerate(slots):
            x = lay_x(i + 1, i)
            for j in range(i + 1, len(slots)):              # slide left as later slots arrive
                x += (lay_x(j + 1, i) - lay_x(j, i)) * spring(t - slots[j]["t_in"], .6)
            p = life(t, sl["t_in"], sl.get("t_out", 9e9), .55, .45)
            if p > 0:
                dead = spring(t - sl["dead"], .8) if sl.get("dead") else 0.0
                cur = [tx for tt, tx in sl["lines"] if t >= tt]; tl = max([tt for tt, _ in sl["lines"] if t >= tt] or [0]); fresh = spring(t - tl, .45)

                def txt(d, w, h, sl=sl, cur=cur, dead=dead, fresh=fresh):
                    tw = int(w - s(80) if sl["kind"] != "small" else (w - s(80)) * .62); im = thumb("real" if sl["kind"] != "lost" else "lost", tw)
                    if sl["kind"] == "lost" and dead > 0:
                        im = im.copy(); im.alpha_composite(Image.new("RGBA", im.size, (0, 0, 0, int(150 * dead))))
                    d._image.alpha_composite(im, (int((w - im.size[0]) / 2), int(s(40) + (s(380) - im.size[1]) / 2)))
                    tracked(d, (w / 2, s(500)), sl["title"], fy, .14 * s(34), WARM, "m"); tracked(d, (w / 2, s(586)), sl["year"], fb, -.015 * s(66), CREAM, "m")
                    for i, tx in enumerate(cur[-2:]):
                        a = fresh if i == len(cur[-2:]) - 1 else 1.0
                        lay = Image.new("RGBA", (w, h), (0, 0, 0, 0)); tracked(ImageDraw.Draw(lay), (w / 2, s(664 + 56 * i)), tx, fl, .02 * s(38), SUB, "m")
                        lay.putalpha(Image.eval(lay.getchannel("A"), lambda v, a=a: int(v * a))); d._image.alpha_composite(lay)
                    if dead > 0:
                        r = s(90) * (.7 + .3 * dead); cx, cy = w / 2, s(230)
                        d.line([(cx - r, cy - r * .62), (cx + r, cy + r * .62)], fill=WARM + (int(255 * dead),), width=max(1, int(s(10))))
                        d.line([(cx - r, cy + r * .62), (cx + r, cy - r * .62)], fill=WARM + (int(255 * dead),), width=max(1, int(s(10))))
                glass(fr, (x, y0, x + sw, y0 + sh), p, (x + sw / 2, y0 + sh), txt, 34, lift=s(50))
        M.chip(fr, life(t, slots[0]["t_in"] + .2, 9e9, .45, .4), "One scene, three canvases", W / 2, s(150), 46)
        K.tag(fr, "ILLUSTRATION", spring(t - slots[0]["t_in"], .6))
        return fr, {}
    return base


# ================================================================== between two countries
def journey_base(t0, steps):
    """steps: (t, node index) to draw the arc into that node. Nodes: Gmünd, Fredericksburg, Philadelphia, Düsseldorf."""
    nodes = [("Schwäbisch Gmünd", "Born 1816", .33, .40), ("Fredericksburg, Virginia", "First home in America", .67, .33),
             ("Philadelphia", "Where he grew up", .67, .62), ("Düsseldorf", "Back to Germany, 1840s", .33, .70)]

    def base(t):
        fr = K.drift_bg(t, 8); p = spring(t - t0, .6); d = ImageDraw.Draw(fr, "RGBA")
        for i, (nm, x) in enumerate((("GERMANY", .22), ("AMERICA", .78))):
            K.M.chip(fr, life(t, t0 + .15 * i, 9e9, .45, .4), nm, W * x, s(190), 40)
        label_x = W * .5
        q = life(t, t0 + .4, 9e9, .5, .4)
        if q > 0:
            for k in range(7):
                yy = H * (.30 + k * .075); d.arc([label_x - s(60), yy - s(14), label_x + s(60), yy + s(14)], 200, 340, fill=SUB + (int(70 * q),), width=max(1, int(s(3))))
            label(fr, (label_x, H * .9), "Atlantic Ocean", .7 * q, "serif_semi", 40, SUB, "m")
        shown = {0: t0 + .3}
        for ts, j in steps:
            if t >= ts - .01:
                shown[j] = ts
        for ts, j in steps:
            a = nodes[j - 1]; b = nodes[j]; pr = spring(t - ts, 1.1)
            if pr <= 0:
                continue
            A = (W * a[2], H * a[3]); B = (W * b[2], H * b[3]); bend = -s(150) if j == 1 else s(150)
            C = ((A[0] + B[0]) / 2, (A[1] + B[1]) / 2 + bend)
            if abs(A[0] - B[0]) < 1:
                C = (A[0] - s(170), (A[1] + B[1]) / 2)
            pts = [((1 - u) ** 2 * A[0] + 2 * (1 - u) * u * C[0] + u * u * B[0], (1 - u) ** 2 * A[1] + 2 * (1 - u) * u * C[1] + u * u * B[1]) for u in [i / 40 * pr for i in range(41)]]
            S.polyline(fr, pts, 1.0, 1.0)
        for j, ts in shown.items():
            nm, sub, x, y = nodes[j]; q = spring(t - ts - (.6 if j else 0), .45)
            if q > 0:
                r = s(14) * (.5 + .5 * q); d.ellipse([W * x - r, H * y - r, W * x + r, H * y + r], fill=ORANGE + (int(255 * q),), outline=CREAM + (int(255 * q),), width=max(1, int(s(4))))
                side, dx = ("r", -s(34)) if x < .5 else ("l", s(34))
                label(fr, (W * x + dx, H * y + s(8)), nm, q, "serif_semi", 56, CREAM, side); label(fr, (W * x + dx, H * y + s(66)), sub, q, "sans_demi", 38, WARM, side)
        K.tag(fr, "ILLUSTRATION", p)
        return fr, {}
    return base


# ================================================================== the army melting away
random.seed(5)
ORDER = list(range(90)); random.shuffle(ORDER)


def army_base(t0, t_a, t_b, keep=16):
    def base(t):
        fr = K.drift_bg(t, 9); lay = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        q = smooth((t - t_a) / max(.1, t_b - t_a)); gone = int(q * (90 - keep)); fade = q * (90 - keep) - gone
        hgt = s(118) * 2
        for n in range(90):
            i, j = n % 15, n // 15; x = (W / 2 + (i - 7) * s(128)) * 2; y = (s(400) + j * s(150)) * 2 + hgt
            rank = ORDER.index(n); a = spring(t - t0 - n * .006, .5)
            if rank < gone:
                a = 0
            elif rank == gone:
                a *= 1 - fade
            if a > 0:
                M.person(d, x, y, hgt, a * .95)
        fr.alpha_composite(lay.resize((W, H), Image.LANCZOS)); K.tag(fr, "ILLUSTRATION", spring(t - t0, .6))
        return fr, {}
    return base
