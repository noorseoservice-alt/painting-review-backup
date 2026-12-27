"""Scene types for The Skating Minister video. All drawing is tracked to the picture, so it stays put while the camera moves."""
import math, os, random
from functools import lru_cache
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps
import build as B
import callouts as C

NAMES = ["Nicolaes Tulp", "Jacob Block", "Hartman Hartmansz", "Adriaen Slabberaen", "Jacob de Wit", "Matthijs Calkoen", "Jacob Colevelt", "Frans van Loenen"]
U = (5040.0, 6101.0)                      # painting positions are written in the painting's own pixels
TRIM = {}


@lru_cache(maxsize=16)
def src(name):
    im = Image.open(B.P("assets", "painting", "skating-minister.jpg") if name == "main" else B.P("assets", "footage", name + ".jpg")).convert("RGB")
    t = TRIM.get(name, 0)
    return im.crop((int(im.width * t), int(im.height * t), int(im.width * (1 - t)), int(im.height * (1 - t)))) if t else im


@lru_cache(maxsize=48)
def mip(name, lv):
    im = src(name)
    return im if lv == 0 else im.reduce(2 ** lv)


def camera(name, v, size=None):
    """Frame at camera v=(cx, cy, width), fractions of the picture. Returns frame and a mapper from fractions to pixels."""
    W, H = size or (B.W, B.H); im = src(name)
    vw = v[2] * im.width; vh = vw * H / W
    if vh > im.height:
        vh = im.height; vw = vh * W / H
    if vw > im.width:
        vw = im.width; vh = vw * H / W
    x0 = min(max(v[0] * im.width - vw / 2, 0), im.width - vw); y0 = min(max(v[1] * im.height - vh / 2, 0), im.height - vh)
    sc = vw / W; lv = max(0, min(4, int(math.log2(max(sc, 1)) + .35))); q = 2 ** lv; m = mip(name, lv)
    fr = m.transform((W, H), Image.AFFINE, (sc / q, 0, x0 / q, 0, sc / q, y0 / q), resample=Image.BICUBIC)
    iw, ih = im.size
    return fr, (lambda x, y: ((x * iw - x0) / sc, (y * ih - y0) / sc)), (iw / sc, ih / sc)


def unit(name):
    return U if name == "main" else (1.0, 1.0)


def aa(fr, box, fn):
    """Draw smooth shapes: fn(draw, scale, ox, oy) on a 2x layer covering box only."""
    x0, y0 = max(int(box[0]), 0), max(int(box[1]), 0); x1, y1 = min(int(box[2]) + 1, B.W), min(int(box[3]) + 1, B.H)
    if x1 <= x0 or y1 <= y0:
        return
    lay = Image.new("RGBA", ((x1 - x0) * 2, (y1 - y0) * 2), (0, 0, 0, 0)); fn(ImageDraw.Draw(lay), 2, x0, y0)
    fr.alpha_composite(lay.resize((x1 - x0, y1 - y0), Image.LANCZOS), (x0, y0))


def text(fr, xy, s, kind, size, a=1.0, anchor="la", col=None, shadow=True):
    d = ImageDraw.Draw(fr, "RGBA"); f = B.font(kind, size); lay = Image.new("RGBA", fr.size, (0, 0, 0, 0)); dd = ImageDraw.Draw(lay)
    if shadow:
        dd.text((xy[0] + B.s(2), xy[1] + B.s(2)), s, font=f, anchor=anchor, fill=(0, 0, 0, int(200 * a)))
    dd.text(xy, s, font=f, anchor=anchor, fill=(col or B.CREAM) + (int(255 * a),)); fr.alpha_composite(lay)


@lru_cache(maxsize=2)
def _band(W, H):
    n = B.s(190); g = Image.new("L", (1, n))
    for i in range(n):
        g.putpixel((0, i), int(185 * (i / (n - 1)) ** 1.1))
    lay = Image.new("RGBA", (W, n), (0, 0, 0, 255)); lay.putalpha(g.resize((W, n))); return lay


def caption(fr, s, a, size=40):
    """Bottom line on a soft dark band, so it reads on any picture."""
    if a <= 0:
        return
    band = _band(B.W, B.H); fr.alpha_composite(B.with_alpha(band, a), (0, B.H - band.height))
    d = ImageDraw.Draw(fr)
    while size > 28 and d.textlength(s, font=B.font("sans", size)) > B.W * .88:   # long credit lines shrink to fit
        size -= 2
    text(fr, (B.W // 2, B.H - B.s(70)), s, "sans", size, a, "mm", (246, 240, 228))


def zoom(fr, z):
    """Whole frame pushed in slightly, so long cards are not still."""
    if z <= 1.0005:
        return fr
    W, H = fr.size; w, h = int(W * z), int(H * z); x, y = (w - W) // 2, (h - H) // 2
    return fr.resize((w, h), Image.BICUBIC).crop((x, y, x + W, y + H))


def shade(fr, a):
    return Image.blend(fr.convert("RGB"), Image.new("RGB", fr.size), a).convert("RGBA")


def pill(fr, xy, s, a, size=34):
    x, y = xy; tw = ImageDraw.Draw(fr).textlength(s, font=B.font("sans_demi", size)) / 2 + B.s(22); h = B.s(size * .88)
    aa(fr, (x - tw, y - h - 2, x + tw, y + h + 2), lambda d, k, ox, oy: d.rounded_rectangle([(x - tw - ox) * k, (y - h - oy) * k, (x + tw - ox) * k, (y + h - oy) * k], h * k, fill=(14, 10, 8, int(190 * a))))
    text(fr, (x, y), s, "sans_demi", size, a, "mm", shadow=False)


def ring(fr, cx, cy, rx, ry, sweep, a, width=5, dash=False):
    e = B.s(16); box = (cx - rx - e, cy - ry - e, cx + rx + e, cy + ry + e)

    def fn(d, k, ox, oy):
        b = [(cx - rx - ox) * k, (cy - ry - oy) * k, (cx + rx - ox) * k, (cy + ry - oy) * k]
        segs = [(i * 12 - 120, i * 12 - 113) for i in range(30) if i * 12 < sweep] if dash else [(-120, -120 + sweep)]
        for w, col in ((B.s(width) * k + 4 * k, (0, 0, 0, int(140 * a))), (B.s(width) * k, C.RING + (int(255 * a),))):
            for s0, s1 in segs:
                d.arc(b, s0, s1, fill=col, width=max(1, int(w)))
    aa(fr, box, fn)


def polyline(fr, pts, p, a, width=5, head=False, close=False):
    if p <= 0 or a <= 0:
        return
    pts = list(pts) + ([pts[0]] if close else []); seg = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]; left = sum(seg) * p; out = [pts[0]]
    for i, L in enumerate(seg):
        if left >= L:
            out.append(pts[i + 1]); left -= L
        else:
            t = left / max(L, 1e-6); out.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t)); break
    xs, ys = [q[0] for q in out], [q[1] for q in out]; e = B.s(30)

    def fn(d, k, ox, oy):
        q = [((x - ox) * k, (y - oy) * k) for x, y in out]
        for w, col in ((B.s(width) * k + 4 * k, (0, 0, 0, int(150 * a))), (B.s(width) * k, C.RING + (int(255 * a),))):
            d.line(q, fill=col, width=max(1, int(w)), joint="curve")
        if head and len(q) > 1:
            (x1, y1), (x2, y2) = q[-2], q[-1]; an = math.atan2(y2 - y1, x2 - x1); L = B.s(22) * k
            d.polygon([(x2 + L * .6 * math.cos(an), y2 + L * .6 * math.sin(an)), (x2 - L * math.cos(an - .5), y2 - L * math.sin(an - .5)), (x2 - L * math.cos(an + .5), y2 - L * math.sin(an + .5))], fill=C.RING + (int(255 * a),))
    aa(fr, (min(xs) - e, min(ys) - e, max(xs) + e, max(ys) + e), fn)


def spot(fr, ell, a):
    """Everything outside the ellipses gets dark."""
    q = 8; m = Image.new("L", (B.W // q, B.H // q), int(255 * a)); d = ImageDraw.Draw(m)
    for cx, cy, rx, ry in ell:
        d.ellipse([(cx - rx) / q, (cy - ry) / q, (cx + rx) / q, (cy + ry) / q], fill=0)
    m = m.filter(ImageFilter.GaussianBlur(B.s(40) / q)).resize((B.W, B.H), Image.BILINEAR)
    return Image.composite(Image.new("RGB", fr.size), fr.convert("RGB"), m).convert("RGBA")


def overlays(fr, sh, to, sc, lt, dur):
    ux, uy = unit(sh["im"]); out_a = B.ease((dur - lt) / .4)
    E = lambda e: (*to(e[0] / ux, e[1] / uy), e[2] / ux * sc[0], e[3] / uy * sc[1])
    for o in sh.get("o", []):
        k, t0 = o[0], o[1]
        if k in ("note", "tag", "foot", "badge"):
            t0 = min(t0, max(.05, dur - 2.5))          # every text stays readable for about 1.5 s
        elif k == "words":
            t0 = min(t0, max(.05, dur - 2.9))
        p = B.ease((lt - t0) / (.45 if k in ("note", "tag", "foot", "badge") else .7)); a = p * out_a
        if p <= 0:
            continue
        if k == "spot":
            fr = spot(fr, [E(e) for e in o[2]], a * o[3])
        elif k == "ring":
            ring(fr, *E(o[2]), 360 * p, out_a, 5, len(o) > 3 and o[3] == "dash")
        elif k == "line":
            polyline(fr, [to(x / ux, y / uy) for x, y in o[2]], B.ease((lt - t0) / o[3]), out_a, o[4] if len(o) > 4 else 5, head=len(o) > 5 and o[5] == "head", close=len(o) > 5 and o[5] == "close")
        elif k == "fold":
            e = B.ease((lt - t0 - .6) / o[4]); pts = [(a0[0] + (b0[0] - a0[0]) * e, a0[1] + (b0[1] - a0[1]) * e) for a0, b0 in zip(o[2], o[3])]
            polyline(fr, [to(x / ux, y / uy) for x, y in pts], B.ease((lt - t0) / .8), out_a, 6, close=e > .98)
        elif k == "half":                                  # light one side, darken the other; o[2] = x position, o[3] = side
            x = to(o[2] / ux, 0)[0]; m = Image.new("L", (B.W // 8, 1), 0); d = ImageDraw.Draw(m); xx = x / 8
            d.rectangle((0, 0, xx, 1) if o[3] == "right" else (xx, 0, B.W, 1), fill=int(165 * a))
            m = m.filter(ImageFilter.GaussianBlur(6)).resize((B.W, B.H), Image.BILINEAR); fr = Image.composite(Image.new("RGB", fr.size), fr.convert("RGB"), m).convert("RGBA")
        elif k == "tag":
            pill(fr, to(o[2][0] / ux, o[2][1] / uy), o[3], a)
        elif k == "note":
            side = o[4] if len(o) > 4 else "right"; fr.alpha_composite(B.with_alpha(C.side_note_layer(B, o[2], o[3], side), a))
        elif k == "words":
            fr = shade(fr, .55 * a); n = len(o[2]); step = min(o[3] if len(o) > 3 else 1.2, max(.3, (dur - t0 - 2.1) / max(n - 1, 1)))
            for i, w in enumerate(o[2]):
                pa = B.ease((lt - t0 - .3 - i * step) / .5) * out_a
                if pa > 0:
                    text(fr, (B.W // 2, B.H // 2 + int((i - (n - 1) / 2) * B.s(120))), w, "serif", 88, pa, "mm")
        elif k == "list":
            fr.alpha_composite(B.with_alpha(C.side_shade(B.W, B.H, "right"), a)); n = len(NAMES)
            for i, w in enumerate(NAMES):
                pa = B.ease((lt - t0 - i * .24) / .4) * out_a
                if pa > 0:
                    text(fr, (B.W - B.s(110), B.H // 2 + int((i - (n - 1) / 2) * B.s(72))), w, "serif", 46, pa, "rm")
        elif k == "badge":
            text(fr, (B.s(96), B.s(84)), o[2], "sans_demi", 34, a, "lm")
        elif k == "foot":
            caption(fr, o[2], a)
    return fr


def fit_bg(name):
    return _fit_bg(name, B.W, B.H)


@lru_cache(maxsize=24)
def _fit_bg(name, W, H):
    im = src(name).copy(); im.thumbnail((W, H)); k = max(W / im.width, H / im.height)
    bg = im.resize((int(im.width * k) + 1, int(im.height * k) + 1)).crop((0, 0, W, H)).filter(ImageFilter.GaussianBlur(W / 60))
    return ImageEnhance.Brightness(bg).enhance(.28)


def _fit_geom(sh):
    nt = any(o[0] == "note" for o in sh.get("o", []))
    return (.86 if nt else .95), (.53 if nt else .75), sh.get("cx", .34 if nt else .5)


def fit_frame(sh, lt, dur):
    """Whole portrait or print on a soft dark background, drifting slowly, with room for a side note."""
    im = src(sh["im"]); z = 1 + .10 * lt / dur; hf, mf, cf = _fit_geom(sh); cf += .012 * (lt / dur - .5)
    if sh.get("mv"):                                       # glide from where the last picture sat
        p = B.ease(lt / .8); h0, m0, c0 = _fit_geom(sh["mv"]); c0 += .006; z = 1.10 + (z - 1.10) * p
        hf, mf, cf = h0 + (hf - h0) * p, m0 + (mf - m0) * p, c0 + (cf - c0) * p
    h = B.H * hf * z; w = h * im.width / im.height; mx = B.W * mf * z
    if w > mx:
        h *= mx / w; w = mx
    cx = B.W * cf; lv = max(0, int(math.log2(max(im.width / w, 1)) + .35)); pic = mip(sh["im"], lv).resize((int(w), int(h)), Image.LANCZOS)
    fr = fit_bg(sh["im"]).copy(); x0, y0 = int(cx - w / 2), int(B.H / 2 - h / 2); fr.paste(pic, (x0, y0)); fr = fr.convert("RGBA")
    return overlays(fr, sh, lambda x, y: (x0 + x * w, y0 + y * h), (w, h), lt, dur)


@lru_cache(maxsize=2)
def dark(W, H):
    g = Image.new("RGB", (W, H), (22, 15, 11)); v = Image.new("L", (64, 36), 0); ImageDraw.Draw(v).ellipse((-6, -4, 70, 40), fill=255)
    return Image.composite(Image.new("RGB", (W, H), (44, 29, 20)), g, v.filter(ImageFilter.GaussianBlur(9)).resize((W, H), Image.BILINEAR))


def card_frame(sh, lt, dur):
    """Quote or fact on a dark page, with who said it. No lines."""
    fr = moving_bg(sh.get("text", "") + sh.get("who", ""), lt, dur).convert("RGBA"); out = B.ease((dur - lt) / .4); d = ImageDraw.Draw(fr); f = B.font("serif_italic" if sh.get("quote") else "serif", 78)
    lines = C._wrap(d, sh["text"], f, B.s(1350)); lh = B.s(104); y = B.H // 2 - lh * len(lines) // 2
    text(fr, (B.W // 2, y - B.s(90)), sh["who"], "sans_demi", 34, B.ease((lt - .1) / .5) * out, "mm", (226, 170, 110))
    for i, ln in enumerate(lines):
        text(fr, (B.W // 2, y + lh // 2 + i * lh), ln, "serif_italic" if sh.get("quote") else "serif", 78, B.ease((lt - .4 - i * .3) / .6) * out, "mm")
    if sh.get("foot"):
        text(fr, (B.W // 2, y + lh * len(lines) + B.s(70)), sh["foot"], "sans", 36, B.ease((lt - min(1.2, dur * .22)) / .5) * out, "mm")
    return zoom(fr, 1 + .07 * lt / dur)


def date_frame(sh, lt, dur):
    """Year card: the marker for moving to another time."""
    fr = ImageEnhance.Color(camera(sh["im"], [sh["v"][0] + .03 * (lt / dur - .5), sh["v"][1], sh["v"][2] * (1 - .12 * lt / dur)])[0]).enhance(.35)
    fr = shade(fr, .68); a = B.ease(lt / min(.5, dur * .2)) * B.ease((dur - lt) / .35); y0 = sh.get("year_from")
    yr = sh["year"] if not y0 else str(int(y0 + (int(sh["year"]) - y0) * B.ease(lt / 1.1)))
    text(fr, (B.W // 2, B.H // 2 - B.s(20)), yr, "serif", sh.get("year_size", 220), a, "mm")
    if sh.get("sub"):
        text(fr, (B.W // 2, B.H // 2 + B.s(130)), sh["sub"], "sans", 42, B.ease((lt - min(.6, dur * .12)) / min(.5, dur * .2)) * B.ease((dur - lt) / .35), "mm")
    return zoom(fr, 1 + .05 * lt / dur)


def split_frame(sh, lt, dur):
    fr = Image.new("RGBA", (B.W, B.H), (12, 9, 7, 255)); hw = B.W // 2 - B.s(4); z = 1 - .12 * lt / dur
    for i, (im, v, t) in enumerate(sh["parts"]):
        p, _, _ = camera(im, (v[0], v[1], v[2] * z), (hw, B.H)); a = B.ease((lt - .5 * i) / .7)
        fr.paste(Image.blend(Image.new("RGB", p.size, (12, 9, 7)), p, a), (i * (B.W - hw), 0))
        g = Image.new("L", (1, B.H), 0)
        for y in range(int(B.H * .74), B.H):
            g.putpixel((0, y), int(190 * (y / B.H - .74) / .26))
        fr.paste(Image.new("RGB", (hw, B.H)), (i * (B.W - hw), 0), g.resize((hw, B.H)))
        text(fr, (i * (B.W - hw) + hw // 2, B.H - B.s(90)), t, "serif_semi", 54, B.ease((lt - .9 - .4 * i) / .5), "mm")
    if sh.get("foot"):
        pill(fr, (B.W // 2, B.s(84)), sh["foot"], B.ease((lt - .9) / .5))
    return fr


# ---------------------------------------------------------------- X-ray look and drawn scenes
XV = (0.5, 2600 / U[1], 1.0)
FACE = (3610, 1800, 200, 240)
ILL = "Illustration based on Lloyd's description. Not the real X-ray."


def _noise(W, H, seed=4):
    rnd = random.Random(seed); no = Image.new("L", (W // 3, H // 3)); no.putdata([128 + int(rnd.gauss(0, 20)) for _ in range((W // 3) * (H // 3))])
    return no.resize((W, H), Image.BICUBIC)


def _tint(g, no):
    return ImageOps.colorize(ImageChops.add(g, no, 1, -128), (4, 8, 16), (206, 224, 238), (70, 98, 124))


@lru_cache(maxsize=2)
def xray(W, H):
    """Lead white in the ice, hills and sky (bright); none in the figure or the face (dark)."""
    fr, to, sc = camera("main", XV); g = ImageOps.autocontrast(fr.convert("L"), cutoff=1).filter(ImageFilter.GaussianBlur(B.s(1.6)))
    g = g.point(lambda v: min(255, int(40 + v * 1.05)) if v > 70 else int(v * .6))
    cx, cy = to(FACE[0] / U[0], FACE[1] / U[1]); rx, ry = FACE[2] / U[0] * sc[0], FACE[3] / U[1] * sc[1]
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=255)
    g = Image.composite(g.point(lambda v: int(v * .28)), g, m.filter(ImageFilter.GaussianBlur(B.s(34))))
    return fr, _tint(g, _noise(W, H)), to, sc


def xray_frame(sh, lt, dur):
    nat, xr, to, sc = xray(B.W, B.H); ph = sh["phase"]; W, H = B.W, B.H
    if ph == "tease":                                      # one scan line passes over the painting
        fr = nat.copy().convert("RGBA"); y = int(H * B.ease((lt - .3) / max(dur - .8, 1)))
        g = Image.new("RGBA", (W, B.s(80)), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
        for i in range(B.s(80)):
            d.line((0, i, W, i), fill=(170, 220, 255, int(140 * (1 - abs(i / B.s(40) - 1)) ** 2)))
        fr.alpha_composite(g, (0, max(0, min(y - B.s(40), H - B.s(80)))))
        return fr
    if ph == "scan":
        p = min(1.0, max(0.0, (lt - .4) / 2.6)); y = int(H * p); fr = Image.blend(nat, Image.new("RGB", (W, H), (6, 12, 22)), .35 * min(1, lt / .4))
        fr.paste(xr.crop((0, 0, W, max(y, 1))), (0, 0)); fr = fr.convert("RGBA")
        if 0 < p < 1:
            g = Image.new("RGBA", (W, B.s(80)), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
            for i in range(B.s(80)):
                d.line((0, i, W, i), fill=(170, 220, 255, int(150 * (1 - abs(i / B.s(40) - 1)) ** 2)))
            fr.alpha_composite(g, (0, max(0, min(y - B.s(40), H - B.s(80)))))
    else:                                                  # "hold"
        fr = xr.copy().convert("RGBA")
    for o in sh.get("o", []):
        if o[0] == "note":
            sd = C.side_shade(W, H, o[4] if len(o) > 4 else "right"); na = B.ease((lt - .2) / .5) * B.ease((dur - lt) / .4)
            fr.alpha_composite(B.with_alpha(sd, na)); fr.alpha_composite(B.with_alpha(sd, na))
    caption(fr, ILL, B.ease((lt - .6) / .5) * B.ease((dur - lt) / .4), 44)
    return overlays(fr, sh, to, sc, lt, dur)


def xglen_frame(sh, lt, dur):
    """Glengarry's face in an X-ray look: a lit, lead-white face glows."""
    v = (.38, .27, .55 * (1 - .03 * lt / dur)); nat, to, sc = camera("glengarry", v)
    g = ImageOps.autocontrast(nat.convert("L"), cutoff=1).point(lambda x: int(255 * (x / 255) ** 1.5)).filter(ImageFilter.GaussianBlur(B.s(1.4)))
    fr = Image.blend(nat, _tint(g, _noise(B.W, B.H, 9)), B.ease((lt - .3) / 1.2)).convert("RGBA")
    caption(fr, "Illustration of how a lead-white face shows up. Not a real X-ray.", B.ease((lt - .8) / .5) * B.ease((dur - lt) / .4), 44)
    return overlays(fr, sh, to, sc, lt, dur)


@lru_cache(maxsize=2)
def ice_bg(W, H):
    g = Image.new("RGB", (W, H)); d = ImageDraw.Draw(g)
    for y in range(H):
        t = y / H; d.line((0, y, W, y), fill=(int(34 + 50 * t), int(44 + 54 * t), int(54 + 56 * t)))
    rnd = random.Random(3); lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    for _ in range(26):
        x, y = rnd.uniform(0, W), rnd.uniform(H * .35, H); L = rnd.uniform(W * .08, W * .3); an = rnd.uniform(-.25, .25)
        dl.line((x, y, x + L * math.cos(an), y + L * math.sin(an)), fill=(220, 232, 240, 34), width=max(1, B.s(2)))
    g = g.convert("RGBA"); g.alpha_composite(lay); return g


def _stages(sh, kind):
    return [(o[1], o[2]) for o in sh.get("o", []) if o[0] == kind]


def hat(fr, cx, base, k, a):
    def fn(d, q, ox, oy):
        bw, bh, cw, ch = B.s(120) * k, B.s(16) * k, B.s(80) * k, B.s(96) * k
        X = lambda x: (x - ox) * q; Y = lambda y: (y - oy) * q
        d.rounded_rectangle([X(cx - cw), Y(base - bh - ch), X(cx + cw), Y(base - bh + 4)], B.s(10) * q, fill=(18, 14, 12, int(255 * a)), outline=C.RING + (int(220 * a),), width=max(1, int(B.s(3) * q)))
        d.ellipse([X(cx - bw), Y(base - bh * 2), X(cx + bw), Y(base)], fill=(18, 14, 12, int(255 * a)), outline=C.RING + (int(220 * a),), width=max(1, int(B.s(3) * q)))
    e = B.s(140); aa(fr, (cx - e, base - B.s(150), cx + e, base + B.s(20)), fn)


def hats_frame(sh, lt, dur):
    """The club's entry test: a circle on each foot, then one, two and three hats."""
    fr = ice_bg(B.W, B.H).copy(); W, H = B.W, B.H; out = B.ease((dur - lt) / .4)
    text(fr, (W // 2, B.s(100)), "THE ENTRY TEST", "sans_demi", 44, B.ease(lt / .5) * out, "mm", (232, 146, 60))
    text(fr, (W // 2, B.s(162)), "From a later account of the club's rules", "sans", 32, B.ease((lt - .3) / .5) * out, "mm")
    for t0, i in _stages(sh, "circle"):
        p = B.ease((lt - t0) / 1.0)
        if p > 0:
            cx, cy = W * (.20 + .17 * i), H * .58; ring(fr, cx, cy, B.s(150), B.s(62), 360 * p, out, 5)
            text(fr, (cx, cy + B.s(120)), ("Left foot", "Right foot")[i], "serif", 50, B.ease((lt - t0 - .3) / .5) * out, "mm")
    hs = _stages(sh, "hat"); n = sum(1 for t0, _ in hs if lt >= t0)
    if n:
        cur = max(k1 for t1, k1 in hs if lt >= t1); t_cur = max(t1 for t1, k1 in hs if lt >= t1)
        for j in range(cur):
            drop = 1.0 if j < cur - 1 else B.ease((lt - t_cur) / .5)
            hat(fr, W * .74, H * .80 - j * B.s(118) - (1 - drop) * B.s(120), 1.0, drop * out)
        text(fr, (W * .74, H * .80 + B.s(80)), f"{cur} hat" + ("s" if cur > 1 else ""), "serif", 64, out, "mm")
    return overlays(fr, sh, lambda x, y: (x, y), (1, 1), lt, dur)


def weave_frame(sh, lt, dur):
    """Plain weave (this painting) next to herringbone (Raeburn's usual canvas). A diagram."""
    fr = dark(B.W, B.H).copy().convert("RGBA"); out = B.ease((dur - lt) / .4); S = B.s(460); y0 = B.H // 2 - S // 2 + B.s(30)
    for i, (title, sub) in enumerate((("Plain weave", "This painting"), ("Herringbone", "Raeburn's usual canvas"))):
        a = B.ease((lt - .3 - i * 1.4) / .6) * out
        if a <= 0:
            continue
        x0 = B.W // 2 - B.s(80) - S if i == 0 else B.W // 2 + B.s(80); tile = Image.new("RGB", (S, S), (150, 124, 88)); d = ImageDraw.Draw(tile); n = 12; c = S / n
        for r in range(n):
            for q in range(n):
                if i == 0:
                    lit = (r + q) % 2 == 0
                else:
                    band = (q // 3) % 2; lit = ((r + (q if band == 0 else -q)) % 4) < 2
                d.rectangle((q * c + 2, r * c + 2, (q + 1) * c - 2, (r + 1) * c - 2), fill=(214, 190, 150) if lit else (168, 142, 104))
        fr.alpha_composite(B.with_alpha(tile.convert("RGBA"), a), (x0, y0))
        text(fr, (x0 + S // 2, y0 - B.s(110)), title, "serif_semi", 56, a, "mm"); text(fr, (x0 + S // 2, y0 - B.s(50)), sub, "sans", 34, a, "mm", (226, 170, 110))
    text(fr, (B.W // 2, B.H - B.s(64)), "Diagram", "sans", 34, B.ease((lt - .5) / .5) * out, "mm")
    return fr


TYPE_FONT = "/System/Library/Fonts/Supplemental/AmericanTypewriter.ttc"


def letter_frame(sh, lt, dur):
    """The family's typed note, summarised line by line."""
    fr = dark(B.W, B.H).copy().convert("RGBA"); out = B.ease((dur - lt) / .4); W, H = B.W, B.H
    x0, y0, x1, y1 = int(W * .24), int(H * .14), int(W * .76), int(H * .86)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rectangle((x0 + B.s(14), y0 + B.s(18), x1 + B.s(14), y1 + B.s(18)), fill=(0, 0, 0, int(120 * out)))
    d.rectangle((x0, y0, x1, y1), fill=(238, 228, 205, int(255 * out))); fr.alpha_composite(lay)
    try:
        f = ImageFont.truetype(TYPE_FONT, B.s(44))
    except OSError:
        f = B.font("serif", 44)
    ink = (40, 32, 26)
    hd = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dh = ImageDraw.Draw(hd)
    dh.text((x0 + B.s(70), y0 + B.s(70)), sh.get("head", ""), font=f, fill=ink + (int(150 * out),))
    for t0, i in _stages(sh, "typed"):
        a = B.ease((lt - t0) / .6) * out
        if a <= 0:
            continue
        y = y0 + B.s(210) + i * B.s(120); s_ = sh["lines"][i]
        dh.text((x0 + B.s(70), y), s_, font=f, fill=ink + (int(255 * a),))
        tw = dh.textlength(s_, font=f); u = B.ease((lt - t0 - .3) / .6)
        dh.line((x0 + B.s(70), y + B.s(62), x0 + B.s(70) + tw * u, y + B.s(62)), fill=B.ORANGE + (int(230 * a),), width=B.s(5))
    fr.alpha_composite(hd)
    return overlays(fr, sh, lambda x, y: (x, y), (1, 1), lt, dur)


def timeline_frame(sh, lt, dur):
    fr, to, sc = camera(sh["im"], sh["v"]); fr = shade(fr, .72); n = len(sh["pts"]); x0, x1, y = B.s(260), B.W - B.s(260), B.H // 2; ys = sh.get("ys", 72)
    xs = [x0 + (x1 - x0) * i / max(n - 1, 1) for i in range(n)]; polyline(fr, [(x0, y), (x1, y)], B.ease(lt / max(dur - 1.5, 1)), .8, 3)
    for i, (yr, lab) in enumerate(sh["pts"]):
        a = B.ease((lt - .2 - i * (dur - 2) / n) / .5)
        if a > 0:
            ring(fr, xs[i], y, B.s(11), B.s(11), 360, a, 6); text(fr, (xs[i], y - B.s(70)), yr, "serif", ys, a, "mm"); text(fr, (xs[i], y + B.s(64)), lab, "sans", 34, a, "mm")
    return overlays(fr, sh, to, sc, lt, dur)


@lru_cache(maxsize=4)
def _bg_small(name, cx, cy, w, W, H):
    return camera(name, (cx, cy, w), (W, H))[0]


def moving_bg(key, lt, dur):
    """Dark card page with the painting drifting, blurred, behind it."""
    W, H = B.W, B.H; h = sum(map(ord, key)) % 997 / 997; cx = .3 + .4 * h + .12 * (lt / dur - .5); cy = .25 + .5 * ((h * 7) % 1)
    sw, sh_ = W // 8, H // 8; bg = camera("main", (cx, cy, .55 - .06 * lt / dur), (sw, sh_))[0].filter(ImageFilter.GaussianBlur(2.2))
    bg = ImageEnhance.Brightness(ImageEnhance.Color(bg).enhance(.4)).enhance(.55).resize((W, H), Image.BILINEAR)
    return Image.blend(dark(W, H), bg, .5)


def _lab(fr, xy, s, a, size=34, anchor="mm", col=None, kind="sans"):
    if a > 0:
        text(fr, xy, s, kind, size, a, anchor, col)


def xdiag_frame(sh, lt, dur):
    """How an X-ray sees a painting: beams pass through most paint, lead white stops them, the film shows it bright."""
    W, H = B.W, B.H; fr = moving_bg("xray-diagram", lt, dur).convert("RGBA"); out = B.ease((dur - lt) / .4)
    T = dict(sh.get("cue", {})); tb, tl_, tf = T.get("beams", .6), T.get("lead", 3.0), T.get("film", 6.0)
    x0, x1 = int(W * .16), int(W * .84); yp, ph = int(H * .44), B.s(46); yc = yp + ph; ch_ = B.s(34); yf, fh = int(H * .76), B.s(54); ys = int(H * .22)
    lead = [(.22, .34), (.58, .66), (.78, .86)]; inlead = lambda u: any(a <= u <= b for a, b in lead)
    _lab(fr, (W // 2, B.s(96)), "HOW AN X-RAY SEES A PAINTING", B.ease(lt / .5) * out, 40, col=(232, 146, 60), kind="sans_demi")
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(g); grow = B.ease((lt - .1) / 1.0) * out
    xr = x0 + (x1 - x0) * grow
    d.rectangle((x0, yc, xr, yc + ch_), fill=(150, 112, 70, int(255 * out)))                       # canvas
    for u0 in [i / 40 for i in range(40)]:                                                         # paint: ordinary colours
        if x0 + (x1 - x0) * u0 > xr:
            break
        col = (92, 72, 58) if not inlead(u0 + .0125) else (236, 232, 222)
        if not inlead(u0 + .0125):
            col = [(96, 74, 60), (70, 84, 92), (120, 92, 62), (60, 58, 66)][int(u0 * 40) % 4]
        d.rectangle((x0 + (x1 - x0) * u0, yp, x0 + (x1 - x0) * (u0 + .025), yc), fill=tuple(col) + (int(255 * out),))
    fa = B.ease((lt - tb) / .6) * out                                                              # film
    d.rectangle((x0, yf, x1, yf + fh), fill=(30, 44, 58, int(255 * fa)))
    for i in range(26):                                                                            # beams from the top
        u = (i + .5) / 26; x = x0 + (x1 - x0) * u; stop = inlead(u); p = B.ease((lt - tb - i * .03) / 1.1)
        if p <= 0:
            continue
        yend = yp if stop else yf; y = ys + (yend - ys) * p
        d.line((x, ys, x, y), fill=(150, 210, 255, int(150 * out)), width=B.s(3))
        k = ((lt * 1.6 + i * .37) % 1.0); yy = ys + (y - ys) * k                                    # pulse travelling down
        d.ellipse((x - B.s(6), yy - B.s(6), x + B.s(6), yy + B.s(6)), fill=(200, 235, 255, int(200 * out)))
        if stop and p >= 1:
            gl = .5 + .5 * math.sin(lt * 6 + i); d.ellipse((x - B.s(12), yp - B.s(12), x + B.s(12), yp + B.s(4)), fill=(255, 240, 200, int(120 * gl * out)))
    br = B.ease((lt - tf) / .9) * out                                                              # bright patches on the film
    fr.alpha_composite(g)
    if br > 0:
        g2 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d2 = ImageDraw.Draw(g2)
        for a_, b_ in lead:
            d2.rectangle((x0 + (x1 - x0) * a_, yf, x0 + (x1 - x0) * b_, yf + fh), fill=(235, 240, 245, int(255 * br)))
        fr.alpha_composite(g2)
    _lab(fr, (x0 - B.s(24), yp + ph // 2), "Paint", grow, 34, "rm"); _lab(fr, (x0 - B.s(24), yc + ch_ // 2), "Canvas", grow, 34, "rm")
    _lab(fr, (x0 - B.s(24), ys), "X-rays", B.ease((lt - tb) / .5) * out, 34, "rm"); _lab(fr, (x0 - B.s(24), yf + fh // 2), "X-ray film", fa, 34, "rm")
    la = B.ease((lt - tl_) / .5) * out
    for a_, b_ in lead:
        if la > 0:
            ring(fr, x0 + (x1 - x0) * (a_ + b_) / 2, yp + ph / 2, (x1 - x0) * (b_ - a_) / 2 + B.s(18), ph, 360 * min(1, (lt - tl_) / .8), out, 4)
    _lab(fr, (x0 + (x1 - x0) * .28, yp - B.s(70)), "Lead white: stops the X-rays", la, 38, col=(255, 236, 200))
    _lab(fr, (W // 2, yf + fh + B.s(64)), "Lead white shows up bright", br, 44, kind="serif")
    return fr


def sizes_frame(sh, lt, dur):
    """This painting next to a full-length Raeburn, both to scale."""
    W, H = B.W, B.H; fr = moving_bg("sizes", lt, dur).convert("RGBA"); out = B.ease((dur - lt) / .4)
    _lab(fr, (W // 2, B.s(96)), sh.get("title", "LLOYD'S REASONS"), B.ease(lt / .5) * out, 40, col=(232, 146, 60), kind="sans_demi")
    base = int(H * .80); pxcm = H * .56 / 242
    for i, (im, hc, wc, lab, sub) in enumerate(sh["items"]):
        p = B.ease((lt - .3 - i * .9) / .9) * out
        if p <= 0:
            continue
        h, w = int(hc * pxcm * (.85 + .15 * p)), int(wc * pxcm * (.85 + .15 * p)); cx = int(W * (.36 if i == 0 else .64))
        pic = src(im).copy(); pic.thumbnail((w * 2, h * 2)); pic = ImageOps.fit(pic, (max(w, 1), max(h, 1)), Image.LANCZOS)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); lay.paste(pic, (cx - w // 2, base - h)); fr.alpha_composite(B.with_alpha(lay, p))
        _lab(fr, (cx, base + B.s(56)), lab, p, 40, kind="serif"); _lab(fr, (cx, base + B.s(108)), sub, p, 32)
    return fr


def frame(sh, lt, dur):
    k = sh["k"]
    if k == "cam":
        e = B.ease(lt / dur) if sh.get("ease") else lt / max(dur, .01); a_, b_ = list(sh["a"]), list(sh["b"])
        mz = max(.14, .024 * dur); r = math.log(b_[2] / a_[2]); pan = math.hypot(b_[0] - a_[0], b_[1] - a_[1]) / a_[2]
        if abs(r) < mz and pan < .12:                      # too little movement: push in further
            b_[2] = a_[2] * math.exp(-mz if r <= 0 or a_[2] * math.exp(mz) > 1 else mz)
        v = [a_[i] + (b_[i] - a_[i]) * e for i in range(3)]
        fr, to, sc = camera(sh["im"], v)
        if sh.get("lift"):
            g = sh["lift"]; fr = Image.blend(fr, fr.point([min(255, int((i / 255) ** g * 255 * 1.12)) for i in range(256)] * 3), B.ease((lt - .3) / .8))
        fr = overlays(fr.convert("RGBA"), sh, to, sc, lt, dur)
    elif k == "call":
        return C.callout_frame(CamB(sh["c"].get("im", "main")), src(sh["c"].get("im", "main")), sh["c"], lt, dur)
    elif k == "end":
        return B.end_frame(lt)
    else:
        fr = {"fit": fit_frame, "card": card_frame, "date": date_frame, "split": split_frame, "xray": xray_frame, "xglen": xglen_frame, "hats": hats_frame, "weave": weave_frame, "letter": letter_frame, "timeline": timeline_frame, "xdiag": xdiag_frame, "sizes": sizes_frame}[k](sh, lt, dur)
        fr = zoom(fr, 1 + {"hats": .05, "weave": .06, "letter": .06, "timeline": .06, "xray": .05, "xdiag": .04, "sizes": .05}.get(k, 0) * lt / dur)
    return fr.convert("RGB")


class CamB:
    """build.py's helpers, but with a smooth, shimmer-free view for callouts."""
    def __init__(self, name): self.name = name
    def __getattr__(self, n): return getattr(B, n)
    def view(self, img, x0, y0, vw, size=None):
        im = src(self.name); return camera(self.name, ((x0 + vw / 2) / im.width, (y0 + vw * B.H / B.W / 2) / im.height, vw / im.width))[0]
