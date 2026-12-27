"""Our own animated drawings for The Death of Socrates: the arm before David moved it, the painted-out window, the hidden
mother and child, the lyre's music, the vanishing point and the "memory" light. All drawn over the painting in painting
pixels (socrates_full.jpg, 3896x2559), so they stay fixed to it while the camera moves. Anything about the scans is labelled."""
import json, math, os
from functools import lru_cache
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter
import kit as K

S = K.S; W, H, s = K.W, K.H, K.s
spring, life, smooth = K.spring, K.life, K.smooth
CREAM, WARM, DARK, ORANGE = K.CREAM, K.WARM, K.DARK, K.ORANGE
SCAN_TAG = "OUR ILLUSTRATION, NOT THE REAL SCAN"


def px(c, x, y):
    return c["to"](x / S.IW, y / S.IH)


def soft(pts, n=6):
    """Catmull-Rom curve through the points."""
    if len(pts) < 3:
        return pts
    P = [pts[0]] + list(pts) + [pts[-1]]; out = []
    for i in range(1, len(P) - 2):
        a, b, c_, d = P[i - 1:i + 3]
        for k in range(n):
            u = k / n; out.append(tuple(.5 * (2 * b[j] + (c_[j] - a[j]) * u + (2 * a[j] - 5 * b[j] + 4 * c_[j] - d[j]) * u * u + (3 * b[j] - a[j] - 3 * c_[j] + d[j]) * u ** 3) for j in (0, 1)))
    return out + [pts[-1]]


def part(pts, q):
    seg = [math.dist(a, b) for a, b in zip(pts, pts[1:])]; left = sum(seg) * q; out = [pts[0]]
    for i, L in enumerate(seg):
        if left >= L:
            out.append(pts[i + 1]); left -= L
        else:
            u = left / max(L, 1e-6); out.append(tuple(pts[i][j] + (pts[i + 1][j] - pts[i][j]) * u for j in (0, 1))); break
    return out


def glow_lines(fr, lines, a, width=6.5, glow=True):
    """lines: screen polylines. A cream line with a soft warm glow under it."""
    if a <= .01 or not lines:
        return fr
    lay = Image.new("RGBA", (W * 2, H * 2), CREAM + (0,)); d = ImageDraw.Draw(lay)
    for ln in lines:
        if len(ln) > 1:
            d.line([(x * 2, y * 2) for x, y in ln], fill=CREAM + (255,), width=max(2, int(s(width) * 2)), joint="curve")
    lay = lay.resize((W, H), Image.LANCZOS); al = lay.getchannel("A"); fr = fr.copy()
    if glow:
        g = Image.new("RGBA", (W, H), (255, 190, 110, 0)); g.putalpha(al.filter(ImageFilter.GaussianBlur(max(1, s(16)))).point(lambda v: int(min(255, v * 1.6) * a))); fr.alpha_composite(g)
    lay = Image.new("RGBA", (W, H), CREAM + (0,)); lay.putalpha(al.point(lambda v: int(v * a))); fr.alpha_composite(lay); return fr


def BRIGHT(t0, t1, k=.8, label="BRIGHTENED TO SHOW THE DETAIL"):
    """Lifts a very dark corner of the painting so it can be read on a phone (labelled)."""
    def ov(fr, t, c):
        a = max(0.0, spring(t - t0, 1.0) - spring(t - t1, .7))
        if a <= .01:
            return fr
        g = max(.02, 2.5 * k * a); lut = [int(255 * (1 - math.exp(-g * v / 255)) / (1 - math.exp(-g)) + .5) for v in range(256)]   # steeper in the shadows, soft in the highlights
        fr = fr.convert("RGB").point(lut * 3).convert("RGBA")
        if label:
            K.tag(fr, label, a)
        return fr
    return ov


# ------------------------------------------------------------------ the arm
REAL = [[(2205, 1127), (2180, 1117), (2150, 1108), (2117, 1099), (2100, 1088), (2075, 1070), (2045, 1065), (2000, 1066), (1970, 1068), (1955, 1080), (1944, 1092), (1941, 1099), (1950, 1097), (1962, 1086), (1978, 1080), (1995, 1078)],
        [(1990, 1086), (1970, 1092), (1958, 1106), (1946, 1125), (1945, 1133), (1953, 1138), (1965, 1130), (1980, 1118), (2000, 1108)],
        [(2035, 1085), (2015, 1095), (2002, 1102), (2005, 1112), (2018, 1112), (2035, 1106)],
        [(2035, 1113), (2060, 1122), (2085, 1150), (2110, 1180), (2140, 1196), (2180, 1206), (2220, 1199)]]
DOWN = 20                                                       # our guess of "a little closer": the Met gives no number


def _ghost():
    g = [[(x, y + DOWN * min(1, max(0, (2205 - x) / 100))) for x, y in ln] for ln in REAL]
    g[0][8:16] = [(1966, 1092), (1945, 1097), (1922, 1104), (1912, 1110), (1922, 1113), (1946, 1108), (1970, 1103), (1995, 1099)]
    g[1] = [(1990, 1106), (1966, 1112), (1944, 1121), (1920, 1133), (1914, 1140), (1924, 1143), (1948, 1137), (1974, 1130), (2000, 1125)]
    return g


GHOST = _ghost()


def ARM(t0, t_fing, t_back, t_relax, t1):
    """The first arm as an outline, lower and with two fingers stretched; then it moves to the arm we see today."""
    K.fx(t0, "scan"); K.fx(t_fing, "tick"); K.fx(t_back, "glide")

    def ov(fr, t, c):
        a = 1 - spring(t - t1, .7); q = smooth((t - t0) / 1.5)
        if q <= 0 or a <= .01:
            return fr
        up, rel = smooth((t - t_back) / 1.2), smooth((t - t_relax) / 1.2); out = []
        for i, (gl, rl) in enumerate(zip(GHOST, REAL)):
            ln = []
            for j, ((gx, gy), (rx, ry)) in enumerate(zip(gl, rl)):
                fing = i == 1 or (i == 0 and j >= 8); base = (rx, ry + DOWN * min(1, max(0, (2205 - rx) / 100)))
                gx, gy = (gx + (base[0] - gx) * rel, gy + (base[1] - gy) * rel) if fing else (gx, gy)
                ln.append(px(c, gx, gy - DOWN * min(1, max(0, (2205 - rx) / 100)) * up))
            out.append(part(soft(ln), q))
        fr = glow_lines(fr, out, a * .95, 6)
        hot = max(0.0, spring(t - t_fing, .5) - spring(t - t_back, .5))
        if hot > .01:
            fr = glow_lines(fr, [out[0][-48:], out[1]], hot * a, 11)
        K.tag(fr, SCAN_TAG, min(q, a)); return fr
    return ov


# ------------------------------------------------------------------ the hidden mother and child
with open(os.path.join(S.ROOT, "assets", "drawn", "hidden.json")) as _f:
    HID = json.load(_f)


def HIDDEN(t_w, t_c, t_neck, t_reach, t_cover):
    """Strokes of hidden.json drawn one after another: the woman, then the child; the two arms light up; then paint covers them."""
    K.fx(t_w, "scan"); K.fx(t_c, "shimmer"); K.fx(t_cover, "brush"); bx, by = HID["box_in_socrates_full"][:2]

    def grp(name, c, t, t0, step, idx=None):
        out = []
        for i, st in enumerate(HID[name]):
            q = smooth((t - t0 - i * step) / .8)
            if q > 0 and (idx is None or i in idx):
                out.append(part([px(c, bx + x / 2, by + y / 2) for x, y in st], q))
        return out

    def ov(fr, t, c):
        a = 1 - smooth((t - t_cover) / 1.8)
        if t < t_w or a <= .01:
            return fr
        fr = glow_lines(fr, grp("woman", c, t, t_w, .22) + grp("child", c, t, t_c, .08), a * (.88 + .08 * math.sin(t * 2.2)), 7)
        for t0, idx in ((t_neck, (2, 3)), (t_reach, (4, 5, 6, 7, 8))):
            h = max(0.0, spring(t - t0, .5) - spring(t - t0 - 2.4, .8)) * a
            if h > .01:
                fr = glow_lines(fr, grp("child", c, t, -99, 0, idx), h, 13)
        K.tag(fr, SCAN_TAG, min(1, a * spring(t - t_w, .5))); return fr
    return ov


# ------------------------------------------------------------------ the round window
WIN = (3180, 300, 225)


@lru_cache(maxsize=1)
def _window():
    R = 450; im = Image.new("RGBA", (2 * R, 2 * R), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i in range(2 * R):                                        # pale evening light, darker towards the sill
        u = i / (2 * R); d.line([(0, i), (2 * R, i)], fill=(int(176 - 60 * u), int(186 - 66 * u), int(188 - 74 * u), 255))
    for f in (.25, .5, .75):
        d.rectangle([2 * R * f - 13, 0, 2 * R * f + 13, 2 * R], fill=(26, 20, 17, 255)); d.rectangle([0, 2 * R * f - 9, 2 * R, 2 * R * f + 9], fill=(26, 20, 17, 255))
    d.ellipse([10, 10, 2 * R - 10, 2 * R - 10], outline=(48, 38, 31, 255), width=44)
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).ellipse([4, 4, 2 * R - 4, 2 * R - 4], fill=255); im.putalpha(m.filter(ImageFilter.GaussianBlur(3))); return im


def WINDOW(t0, t_cover):
    K.fx(t0, "shimmer"); K.fx(t_cover, "brush")

    def ov(fr, t, c):
        p = spring(t - t0, .9); w = smooth((t - t_cover) / 1.8)
        if p <= .01 or w >= 1:
            return fr
        x, y = px(c, WIN[0], WIN[1]); r = WIN[2] / c["sc"]; n = max(2, int(2 * r)); im = _window().resize((n, n), Image.LANCZOS); al = im.getchannel("A")
        if w > 0:                                                 # brush strokes: slanted bands wipe it away from left to right
            m = Image.new("L", (n, n), 0); d = ImageDraw.Draw(m); bands = 7
            for i in range(bands):
                x0 = n * smooth(w * 1.9 - i * .13) * 1.15; y0 = n * i / bands; d.polygon([(x0, y0), (n, y0), (n, y0 + n / bands + 1), (x0 - n * .06, y0 + n / bands + 1)], fill=255)
            al = ImageChops.multiply(al, m.filter(ImageFilter.GaussianBlur(max(1, s(10)))))
        im.putalpha(al.point(lambda v: int(v * min(1, p) * .96))); fr = fr.copy()
        g = Image.new("RGBA", (W, H), (190, 205, 210, 0)); m = Image.new("L", (W // 4, H // 4), 0)
        ImageDraw.Draw(m).ellipse([(x - 1.7 * r) / 4, (y - 1.7 * r) / 4, (x + 1.7 * r) / 4, (y + 1.7 * r) / 4], fill=int(60 * p * (1 - w))); g.putalpha(m.filter(ImageFilter.GaussianBlur(max(1, r / 7))).resize((W, H), Image.BICUBIC)); fr.alpha_composite(g)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); lay.paste(im, (int(x - r), int(y - r))); fr.alpha_composite(lay)
        K.tag(fr, SCAN_TAG, min(1, p) * (1 - w)); return fr
    return ov


# ------------------------------------------------------------------ the lyre's music
def MUSIC(t0, t_break, t1):
    K.fx(t0, "shimmer"); K.fx(t_break, "boom")

    def ov(fr, t, c):
        a = spring(t - t0, 1.2); b = smooth((t - t_break) / .9)
        if a <= .01 or b >= 1 or t > t1:
            return fr
        lines = []
        for i in range(5):
            x0, y0 = 1890 + 22 * i, 1462 + 5 * i; hmax = (300 + 24 * i) * min(1, a) * (1 - .75 * b); ln = []
            for k in range(41):
                u = k / 40; amp = (8 + 46 * u) * (1 - b)
                ln.append(px(c, x0 + (i - 2) * 26 * u + amp * math.sin(u * 7 - t * 3.1 + i * .8), y0 - hmax * u + 160 * b * u))
            lines.append(ln)
        fr = glow_lines(fr, lines, .78 * a * (1 - b), 4.5); K.tag(fr, "ILLUSTRATION", a * (1 - b)); return fr
    return ov


# ------------------------------------------------------------------ the point where the room's lines meet
VP = (1040, 1110)
RAYS = [(3230, 2559), (2690, 2559), (2140, 2559), (1600, 2559), (490, 2559), (0, 2150), (0, 620), (0, 60), (700, 0), (1500, 0), (3896, 300), (3896, 1750)]


def VANISH(t_hole, t_lines, t_out, t1):
    """A small dot over Plato's head; the room's lines run in to it, then light runs back out along them."""
    K.fx(t_hole, "tick"); K.fx(t_lines, "glide"); K.fx(t_out, "swell")

    def ov(fr, t, c):
        a = 1 - spring(t - t1, .6); q = smooth((t - t_lines) / 2.0); x, y = px(c, *VP)
        if t < t_hole or a <= .01:
            return fr
        rays = [(px(c, *r), (x, y)) for r in RAYS]
        if q > 0:
            fr = glow_lines(fr, [part([p0, p1], q) for p0, p1 in rays], .62 * a, 4, glow=False)
        if t > t_out:                                            # the pulse outwards
            for k in range(3):
                u = (t - t_out) / 1.7 - k * .30
                if 0 < u < 1:
                    seg = [[(x + (p0[0] - x) * v, y + (p0[1] - y) * v) for v in (smooth(u) * .9, min(1, smooth(u) * .9 + .12))] for p0, _ in rays]
                    fr = glow_lines(fr, seg, (1 - u) * a, 9)
        p = spring(t - t_hole, .5); d = ImageDraw.Draw(fr, "RGBA"); r = s(11) * p
        pulse = (t - t_hole) % 1.6 / 1.6; R = s(20 + 60 * pulse)
        d.ellipse([x - R, y - R, x + R, y + R], outline=CREAM + (int(190 * a * (1 - pulse)),), width=max(1, int(s(4))))
        d.ellipse([x - r, y - r, x + r, y + r], fill=ORANGE + (int(255 * a),), outline=CREAM + (int(255 * a),), width=max(1, int(s(4))))
        K.tag(fr, "OUR ILLUSTRATION", a * spring(t - t_hole, .5)); return fr
    return ov


# ------------------------------------------------------------------ the memory
def MEMORY(t0, t1):
    """Everything behind Plato loses colour and softens, as if remembered; Plato stays real."""
    K.fx(t0, "low")

    def ov(fr, t, c):
        a = max(0.0, spring(t - t0, 2.4) - spring(t - t1, 1.0))
        if a <= .01:
            return fr
        rgb = fr.convert("RGB"); g = rgb.convert("L").convert("RGB"); sep = Image.blend(g, Image.new("RGB", g.size, (150, 122, 92)), .22)
        b = 3 + 2.5 * math.sin(t * 1.5); sep = ImageEnhance.Brightness(Image.blend(sep, sep.filter(ImageFilter.GaussianBlur(s(9 + b))), .75)).enhance(1.12)
        m = Image.new("L", (W // 4, H // 4), 255); d = ImageDraw.Draw(m)
        body = [(930, 1160), (1010, 1120), (1130, 1150), (1180, 1290), (1300, 1430), (1390, 1560), (1290, 1640), (1240, 1900), (1190, 2130), (1130, 2250), (1080, 2380), (700, 2380), (190, 2230), (200, 2060), (480, 1960), (560, 1740), (740, 1600), (880, 1500), (950, 1330)]
        d.polygon([tuple(v / 4 for v in px(c, *p)) for p in body], fill=0)
        m = m.filter(ImageFilter.GaussianBlur(max(1, s(22) / 4))).resize((W, H), Image.BICUBIC).point(lambda v: int(v * min(1, a)))
        return Image.composite(sep, rgb, m).convert("RGBA")
    return ov
