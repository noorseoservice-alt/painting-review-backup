"""Building blocks for chapters 1-7 (same Apple style as the approved cold open).
Base shots (painting camera, pictures, map, diagrams) and overlays (chips, rings, focus cards, sleet, fire ...).
Every overlay is a function (fr, t, ctx) -> fr. Times are seconds inside the chapter segment."""
import math, os, random
from functools import lru_cache
import make_video as M
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

S = M.S
W, H, FPS, s = S.W, S.H, S.FPS, S.s
spring, life, font, tracked, tlen, glass = S.spring, S.life, S.font, S.tracked, S.tlen, S.glass
CREAM, SUB, WARM, DARK, BROWN, ORANGE = S.CREAM, S.SUB, S.WARM, S.DARK, S.BROWN, S.ORANGE
IMGS = os.path.join(S.ROOT, "assets", "images", "clean")
FX = []                                    # (time in segment, sound) collected while a chapter plan is built


def fx(t, k):
    FX.append((round(t, 3), k))


def smooth(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


# ------------------------------------------------------------------ backgrounds
@lru_cache(maxsize=1)
def blur_paint():
    bw = int(W * 1.3); bh = int(bw * S.IH / S.IW)
    im = S.MIPS[1].resize((bw, bh), Image.BICUBIC).filter(ImageFilter.GaussianBlur(s(34)))
    return Image.blend(ImageEnhance.Brightness(im).enhance(.42), Image.new("RGB", im.size, BROWN), .35)


def drift_bg(t, seed=0, src=None):
    """Blurred, dark painting that keeps drifting slowly (rule 7.3: the background behind a card moves too)."""
    im = src or blur_paint(); mx, my = im.size[0] - W, im.size[1] - H; r = random.Random(seed)
    x0, y0 = r.uniform(.15, .85) * mx, r.uniform(.2, .8) * my; dx = (1 if r.random() < .5 else -1) * s(16)
    x = min(max(x0 + dx * t, 0), mx); y = min(max(y0 - s(5) * t, 0), my)
    return im.crop((int(x), int(y), int(x) + W, int(y) + H)).convert("RGBA")


# ------------------------------------------------------------------ painting camera
def pcam(keys, t):
    _, (x, y, w), _ = keys[0]; c = [x, y, math.log(w)]; prev = c[:]
    for tk, (x, y, w), r in keys[1:]:
        tgt = [x, y, math.log(w)]; p = spring(t - tk, r)
        for i in range(3):
            c[i] += (tgt[i] - prev[i]) * p
        prev = tgt
    c[2] -= .0045 * (t - keys[0][0])                       # a slow push-in, so the frame never freezes
    return c[0], c[1], math.exp(c[2])


def paint_base(keys):
    def base(t):
        a, b = pcam(keys, t), pcam(keys, t + 1 / FPS); speed = math.hypot(a[0] - b[0], a[1] - b[1]) / a[2] * W
        if speed < s(40):
            fr, to, sc = S.view(*a)
        else:                                              # fast glide: half-frame shutter blur
            acc = None
            for i in range(6):
                f, _, _ = S.view(*pcam(keys, t + i / 6 * .5 / FPS)); acc = f if acc is None else Image.blend(acc, f, 1 / (i + 1))
            _, to, sc = S.view(*a); fr = acc
        return fr.convert("RGBA"), {"to": to, "sc": sc}
    base.keys = [k[0] for k in keys]; return base


# ------------------------------------------------------------------ pictures
@lru_cache(maxsize=4)
def asset(name):
    if name.startswith("paint:"):                          # a crop of the painting: paint:cx,cy,w,aspect
        cx, cy, w, asp = [float(v) for v in name[6:].split(",")]; cw = w * S.IW; ch = cw / asp
        box = (int(cx * S.IW - cw / 2), int(cy * S.IH - ch / 2), int(cx * S.IW + cw / 2), int(cy * S.IH + ch / 2)); return S.IMG.crop(box)
    if name.startswith("crop:"):                           # a crop of any picture: crop:file:cx,cy,w,aspect
        _, fn, spec = name.split(":"); cx, cy, w, asp = [float(v) for v in spec.split(",")]
        im = asset(fn); iw, ih = im.size; cw = w * iw; ch = cw / asp
        return im.crop((int(cx * iw - cw / 2), int(cy * ih - ch / 2), int(cx * iw + cw / 2), int(cy * ih + ch / 2)))
    return Image.open(os.path.join(IMGS, name + ".jpg")).convert("RGB")


def cover_base(name, a, b, dur, seed=0):
    """Full-frame picture with a slow Ken Burns move from a=(cx, cy, w) to b. w = fraction of picture width."""
    def base(t):
        im = asset(name); iw, ih = im.size; x = (t - base.t0) / max(dur, .1); p = .25 * x + .75 * smooth(x)
        cx, cy, w = [u + (v - u) * p for u, v in zip(a, b)]
        vw = w * iw; vh = vw * H / W
        if vh > ih:
            vh = ih; vw = vh * W / H
        x0 = min(max(cx * iw - vw / 2, 0), iw - vw); y0 = min(max(cy * ih - vh / 2, 0), ih - vh)
        return im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + vw, y0 + vh)).convert("RGBA"), {"to": (lambda fx, fy: ((fx * iw - x0) * W / vw, (fy * ih - y0) * W / vw)), "pw": iw * W / vw}
    base.t0 = 0.0; return base


@lru_cache(maxsize=12)
def card_img(name, hpx, rad=26):
    im = asset(name); k = hpx / im.size[1]; im = im.resize((max(1, int(im.size[0] * k)), int(hpx)), Image.LANCZOS).convert("RGBA")
    m = S.aa(im.size, lambda d, q: d.rounded_rectangle([0, 0, im.size[0] * q, im.size[1] * q], s(rad) * q, fill=(255, 255, 255, 255))).getchannel("A")
    im.putalpha(m)
    sh = Image.new("RGBA", (im.size[0] + int(s(120)), im.size[1] + int(s(120))), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([s(60), s(76), s(60) + im.size[0], s(76) + im.size[1]], s(rad), fill=(20, 10, 5, 150))
    return im, sh.filter(ImageFilter.GaussianBlur(s(26)))


@lru_cache(maxsize=3)
def blur_of(name):
    im = asset(name); bw = int(W * 1.25); bh = int(bw * im.size[1] / im.size[0])
    if bh < H * 1.15:
        bh = int(H * 1.25); bw = int(bh * im.size[0] / im.size[1])
    im = im.resize((bw, bh), Image.BICUBIC).filter(ImageFilter.GaussianBlur(s(40)))
    return Image.blend(ImageEnhance.Brightness(im).enhance(.38), Image.new("RGB", im.size, BROWN), .3)


def put_card(fr, name, cx, cy, hfrac, p, grow):
    if p <= 0:
        return None
    im, sh = card_img(name, int(H * hfrac)); k = (1 + .035 * grow) * (.94 + .06 * p)
    nw, nh = max(1, int(im.size[0] * k)), max(1, int(im.size[1] * k)); x0, y0 = cx - nw / 2, cy - nh / 2 + s(40) * (1 - p)
    a = min(1, p * 1.1)
    shr = sh.resize((max(1, int(sh.size[0] * k)), max(1, int(sh.size[1] * k))))
    if a < 1:
        shr.putalpha(Image.eval(shr.getchannel("A"), lambda v: int(v * a)))
    fr.alpha_composite(shr, (int(x0 - s(60) * k), int(y0 - s(60) * k)))
    imr = im.resize((nw, nh), Image.BICUBIC)
    if a < 1:
        imr.putalpha(Image.eval(imr.getchannel("A"), lambda v: int(v * a)))
    fr.alpha_composite(imr, (int(x0), int(y0)))
    return (x0, y0, x0 + nw, y0 + nh)


def cover_keys(name, keys):
    """A full-frame picture with the painting camera's springs, so two parts of one picture are joined by a glide (rule 7.6)."""
    def base(t):
        im = asset(name); iw, ih = im.size; cx, cy, w = pcam(keys, t); vw = w * iw; vh = vw * H / W
        x0 = min(max(cx * iw - vw / 2, 0), iw - vw); y0 = min(max(cy * ih - vh / 2, 0), ih - vh)
        return im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + vw, y0 + vh)).convert("RGBA"), {}
    base.keys = [k[0] for k in keys]; return base


def card_base(name, dur, cx=.5, hfrac=.80, seed=1):
    """A picture that is not 16:9: a rounded card on a blurred, drifting copy of itself."""
    def base(t):
        fr = drift_bg(t, seed, blur_of(name)); put_card(fr, name, W * cx, H * .5, hfrac, 1.0, (t - base.t0) / max(dur, .1)); return fr, {}
    base.t0 = 0.0; return base


def split_base(items, dur, hfrac=.66, seed=2):
    """Pictures side by side. items: (name, t_in, caption)."""
    def base(t):
        fr = drift_bg(t, seed); n = len(items); gap = s(70)
        ws = [card_img(nm, int(H * hfrac))[0].size[0] for nm, _, _ in items]
        qs = [min(1.0, max(0.0, spring(t - t0, .7))) for _, t0, _ in items]   # shown pictures stay centred, slide aside for new ones
        x = (W - sum(q * (w + gap) for q, w in zip(qs, ws)) + gap * min(1.0, sum(qs))) / 2
        for (nm, t0, cap), w, q in zip(items, ws, qs):
            p = spring(t - t0, .55)
            box = put_card(fr, nm, x + w / 2, H * .45, hfrac, p, (t - base.t0) / max(dur, .1))
            if box and cap:
                M.chip(fr, life(t, t0 + .25, 9e9, .45, .4), cap, x + w / 2, box[3] + s(70), 44)
            x += q * (w + gap)
        return fr, {}
    base.t0 = 0.0; return base


def dark_base(seed=3):
    def base(t):
        return drift_bg(t, seed), {}
    return base


def tag(fr, text="ILLUSTRATION", a=1.0):
    """Small label so our drawings are never mistaken for historical documents."""
    if a <= 0:
        return
    f = font("sans_bold", 44); n = tlen(text, f, .14 * s(28)); sh = Image.new("L", (W, int(s(220))), 0)
    ImageDraw.Draw(sh).rounded_rectangle([s(66), s(52), s(126) + n, s(124)], s(30), fill=170); al = Image.new("L", fr.size, 0); al.paste(sh.filter(ImageFilter.GaussianBlur(max(1, s(14)))), (0, 0))
    lay = Image.new("RGBA", fr.size, (18, 10, 6, 0)); lay.putalpha(al); tracked(ImageDraw.Draw(lay), (s(96), s(104)), text, f, .14 * s(28), SUB)
    lay.putalpha(Image.eval(lay.getchannel("A"), lambda v: int(v * .78 * a))); fr.alpha_composite(lay)


# ------------------------------------------------------------------ overlays
def CHIP(t0, t1, text, y=None, x=None, size=48, serif=False, sound=None):
    if sound:
        fx(t0, sound)

    def ov(fr, t, c):
        M.chip(fr, life(t, t0, t1, .45, .4), text, W / 2 if x is None else x, H - s(170) if y is None else y, size, serif=serif); return fr
    return ov


def ROW(items, t_out, y=None, size=48, sound="tick"):
    for t0, _ in items:
        if sound:
            fx(t0, sound)

    def ov(fr, t, c):
        M.chips_row(fr, t, items, t_out, H - s(170) if y is None else y, size); return fr
    return ov


def FOCUS(t0, t1, big, small, big_size=150, sound="low"):
    if sound:
        fx(t0 - .4, sound)

    def ov(fr, t, c):
        fr = M.dim(fr, M.dd_of(t, t0 - .4, t1 + .15)); M.focus_card(fr, t, t0, t1, big, small, big_size); return fr
    return ov


def RING(fxy, rfrac, t0, t1, label=None, side="right", size=56):
    fx(t0 + .3, "tick"); fx(t0 + .3, "shimmer") if label else None

    def ov(fr, t, c):
        to, sc = c.get("to"), c.get("sc")
        if not to:
            return fr
        cx, cy = to(*fxy); r = rfrac * S.IW / sc
        S.ring(fr, cx, cy, r, 360 * spring(t - t0, .5), 1 - spring(t - t1, .35))
        if label:
            M.side_label(fr, t, t0 + .3, t1 + .05, label, (cx + r if side == "right" else cx - r, cy), side, size)
        return fr
    return ov


def HULL(t0, t1):
    fx(t0, "glide")

    def ov(fr, t, c):
        to = c.get("to")
        if to and t0 - .1 < t < t1 + 1.5:
            hull = [to(x, y) for x, y in ((.105, .705), (.25, .748), (.45, .758), (.65, .758), (.80, .751), (.905, .734))]
            S.polyline(fr, hull, spring(t - t0, .9), 1 - spring(t - t1, .35))
        return fr
    return ov


def SLEET(t0, t1, k=.9, sound=True):
    if sound:
        fx(t0, "wind")

    def ov(fr, t, c):
        return M.sleet(fr, max(0.0, spring(t - t0, .9) - spring(t - t1, .7)) * k, t)
    return ov


@lru_cache(maxsize=1)
def _fire_grad():
    g = Image.new("L", (1, 256)); [g.putpixel((0, i), int(255 * (i / 255) ** 2.2)) for i in range(256)]; return g.resize((W, H))


random.seed(11)
EMBERS = [(random.random(), random.random(), .5 + random.random(), random.random()) for _ in range(70)]


def FIRE(t0, t1):
    fx(t0, "fire"); fx(t0 + 2.6, "fire")

    def ov(fr, t, c):
        a = max(0.0, spring(t - t0, .8) - spring(t - t1, .6))
        if a <= .01:
            return fr
        fl = .78 + .12 * math.sin(t * 7.1) + .1 * math.sin(t * 12.7 + 1)
        glow = Image.new("RGBA", (W, H), (235, 96, 24, 0)); glow.putalpha(Image.eval(_fire_grad(), lambda v: int(v * .62 * a * fl)))
        fr = fr.copy(); fr.alpha_composite(glow); d = ImageDraw.Draw(fr, "RGBA")
        for x, y, v, ph in EMBERS:
            py = H - ((y * H + t * s(240) * v) % (H * .8)); px = x * W + math.sin(t * 2 + ph * 6) * s(20); r = s(3.5) * v
            d.ellipse([px - r, py - r, px + r, py + r], fill=(255, 170, 70, int(200 * a * (py / H))))
        return fr
    return ov


@lru_cache(maxsize=1)
def _spot():
    m = Image.new("L", (W * 2, H * 2), 0); d = ImageDraw.Draw(m); R = int(H * .5)
    for i in range(40, 0, -1):
        rr = R * i / 40 * 1.6; d.ellipse([W - rr * .8, H - rr, W + rr * .8, H + rr], fill=int(255 * (1 - (i / 40) ** 1.6)))
    return m.filter(ImageFilter.GaussianBlur(s(30)))


def SPOT(fxy, t0, t1, k=.62):
    """Everything but one figure steps back into shadow."""
    def ov(fr, t, c):
        a = max(0.0, spring(t - t0, .8) - spring(t - t1, .6))
        if a <= .01 or not c.get("to"):
            return fr
        cx, cy = c["to"](*fxy); m = _spot().crop((int(W - cx), int(H - cy), int(W - cx) + W, int(H - cy) + H))
        dark = Image.new("RGBA", (W, H), (12, 7, 4, 0)); dark.putalpha(Image.eval(m, lambda v: int((255 - v) * k * a)))
        fr = fr.copy(); fr.alpha_composite(dark); return fr
    return ov


def TAG(text="ILLUSTRATION", t0=-9, t1=9e9):
    def ov(fr, t, c):
        tag(fr, text, life(t, t0, t1, .5, .4)); return fr
    return ov


def lines_card(fr, p, rows, cx=None, cy=None, pad=170):
    """Glass card with several centred lines: rows = (text, kind, size, colour, gap_before)."""
    if p <= 0:
        return
    fs = [(font(k, z), (-.018 if k.startswith("serif") else (.12 if k == "sans_bold" else .02)) * s(z)) for _, k, z, _, _ in rows]
    pw = int(max(tlen(r[0], f, tr) for r, (f, tr) in zip(rows, fs)) + s(pad)); ys = []; y = s(60)
    for (txt, k, z, col, g) in rows:
        y += s(g) + s(z * .8); ys.append(y); y += s(z * .25)
    ph = int(y + s(62)); cx = W / 2 if cx is None else cx; cy = H / 2 if cy is None else cy; x0, y0 = cx - pw / 2, cy - ph / 2

    def txt(d, w, h):
        for (t_, k, z, col, g), (f, tr), yy in zip(rows, fs, ys):
            tracked(d, (w / 2, yy), t_, f, tr, col, "m")
    glass(fr, (x0, y0, x0 + pw, y0 + ph), p, (cx, cy), txt, 36)


def CARD(t0, t1, rows, dim=True, sound="low"):
    """Text card in front of the dimmed picture (for works we cannot show, quotes and versions)."""
    if sound:
        fx(t0 - .4, sound)

    def ov(fr, t, c):
        if dim:
            fr = M.dim(fr, M.dd_of(t, t0 - .4, t1 + .15))
        lines_card(fr, life(t, t0, t1, .55, .45), rows); return fr
    return ov


def STRIKE(t0, t1, text, t_strike, verdict):
    """A claim on glass, then a line through it and the verdict under it."""
    fx(t0 - .4, "low"); fx(t_strike, "swish")

    def ov(fr, t, c):
        fr = M.dim(fr, M.dd_of(t, t0 - .4, t1 + .15)); p = life(t, t0, t1, .55, .45)
        if p <= 0:
            return fr
        f = font("serif_semi", 92); tr = -.018 * s(92); tw = tlen(text, f, tr); pw = int(tw + s(190)); ph = int(s(330)); x0, y0 = (W - pw) / 2, (H - ph) / 2
        q = spring(t - t_strike, .5); v = life(t, t_strike + .35, t1, .45, .4)

        def txt(d, w, h):
            tracked(d, (w / 2, s(150)), text, f, tr, CREAM, "m")
            if q > 0:
                d.line([((w - tw) / 2 - s(10), s(122)), ((w - tw) / 2 - s(10) + (tw + s(20)) * q, s(122))], fill=WARM + (255,), width=max(1, int(s(7))))
            if v > 0:
                ff = font("sans_demi", 46); lay = Image.new("RGBA", (w, h), (0, 0, 0, 0)); tracked(ImageDraw.Draw(lay), (w / 2, s(246)), verdict, ff, .02 * s(46), WARM, "m")
                lay.putalpha(Image.eval(lay.getchannel("A"), lambda a: int(a * v))); d._image.alpha_composite(lay)
        glass(fr, (x0, y0, x0 + pw, y0 + ph), p, (W / 2, H / 2), txt, 36); return fr
    return ov


def STATS(t0, t1, items, y=None):
    """Numbers that count up on glass tiles. items: (t_in, value, prefix, suffix, label)."""
    for ti, *_ in items:
        fx(ti, "type")

    def ov(fr, t, c):
        fr = M.dim(fr, M.dd_of(t, t0 - .4, t1 + .15)); fb, fl = font("serif_semi", 130), font("sans_demi", 42)
        tw = s(600); gap = s(60); x = (W - len(items) * tw - (len(items) - 1) * gap) / 2; yy = H / 2 - s(170) if y is None else y
        for ti, val, pre, suf, lab in items:
            p = life(t, ti, t1, .55, .45)
            if p > 0:
                n = int(round(val * smooth((t - ti) / 1.3))); txtv = f"{pre}{n:,}{suf}"

                def txt(d, w, h, txtv=txtv, lab=lab):
                    tracked(d, (w / 2, s(170)), txtv, fb, -.02 * s(130), CREAM, "m"); tracked(d, (w / 2, s(262)), lab, fl, .02 * s(42), WARM, "m")
                glass(fr, (x, yy, x + tw, yy + s(340)), p, (x + tw / 2, yy + s(340)), txt, 32, lift=s(40))
            x += tw + gap
        return fr
    return ov


def FLAGLINE(t0, t1, t_line):
    """Timeline on glass: the crossing (Dec 1776) and the day the flag was adopted (June 1777)."""
    fx(t0, "shimmer"); fx(t_line, "glide")

    def ov(fr, t, c):
        p = life(t, t0, t1, .55, .45)
        if p <= 0:
            return fr
        pw, ph = s(1700), s(330); x0, y0 = (W - pw) / 2, H - s(110) - ph; q = spring(t - t_line, 1.2); g = life(t, t_line + 1.0, t1, .5, .4)
        fb, fs = font("serif_semi", 58), font("sans_demi", 40)

        def txt(d, w, h):
            a, b = s(170), w - s(170); yl = s(170)
            d.line([(a, yl), (a + (b - a) * q, yl)], fill=CREAM + (230,), width=max(1, int(s(5))))
            for xx, show in ((a, 1.0), (b, q)):
                if show > .97 or xx == a:
                    r = s(13); d.ellipse([xx - r, yl - r, xx + r, yl + r], fill=ORANGE + (255,), outline=CREAM + (230,), width=max(1, int(s(3))))
            tracked(d, (a, s(110)), "Dec 25, 1776", fb, -.012 * s(58), CREAM, "m"); tracked(d, (a, s(250)), "The crossing", fs, .02 * s(40), WARM, "m")
            if q > .9:
                tracked(d, (b, s(110)), "June 14, 1777", fb, -.012 * s(58), CREAM, "m"); tracked(d, (b, s(250)), "This flag adopted", fs, .02 * s(40), WARM, "m")
            if g > 0:
                lay = Image.new("RGBA", (w, h), (0, 0, 0, 0)); tracked(ImageDraw.Draw(lay), (w / 2, s(250)), "almost 6 months later", fs, .02 * s(40), SUB, "m")
                lay.putalpha(Image.eval(lay.getchannel("A"), lambda v: int(v * g))); d._image.alpha_composite(lay)
        glass(fr, (x0, y0, x0 + pw, y0 + ph), p, (W / 2, y0 + ph), txt, 32, lift=s(40)); return fr
    return ov


def FADE_OUT(t1, d=.45, k=.75):
    """End of a chapter: the picture sinks towards dark before the next chapter card."""
    def ov(fr, t, c):
        a = smooth((t - (t1 - d)) / d) * k
        if a <= 0:
            return fr
        return Image.blend(fr, Image.new("RGBA", (W, H), DARK + (255,)), a)
    return ov


def DESAT(t0, t1=9e9, k=.85):
    """The picture loses its colour and light (for revolutions that were crushed)."""
    def ov(fr, t, c):
        a = max(0.0, spring(t - t0, 1.2) - spring(t - t1, .6)) * k
        if a <= .01:
            return fr
        g = ImageEnhance.Brightness(ImageOps.grayscale(fr.convert("RGB")).convert("RGB")).enhance(.55).convert("RGBA"); return Image.blend(fr, g, a)
    return ov


def VARNISH(t0, t1, t_end):
    """Our own simulation of old, yellowed varnish: a brown-yellow veil over the picture that clears (not the real before-scan)."""
    fx(t0, "shimmer"); fx(t1, "glide")

    def ov(fr, t, c):
        a = max(0.0, spring(t - t0, .9) - spring(t - t1, 1.6))
        if a <= .01:
            return fr
        veil = Image.new("RGBA", (W, H), (176, 128, 52, int(150 * a))); fr = fr.copy(); fr.alpha_composite(veil)
        tag(fr, "OUR SIMULATION OF OLD VARNISH, NOT THE REAL BEFORE SCAN", a); return fr
    return ov
