"""Lady Jane Grey video: shared helpers (chips, focus cards, scale scene, title card). Adapted from the Washington Crossing video, in the approved Apple style (springs, frosted glass, dim to focus).

Built part by part as the voiceover arrives. Part 0 = cold open + title card.
    python make_video.py sample0 [W]     -> samples/washington-cold-open-sample-360p.mp4 (W defaults to 640)
    python make_video.py still0 T OUT [W] -> one frame
All times below are seconds in the part, taken from the real voice (silencedetect on voiceover/audio/00-cold-open.mp3).
"""
import math, os, random, subprocess, sys

ARGS = sys.argv[1:]
WIDTH = ARGS[-1] if ARGS and ARGS[-1].isdigit() else "640"
sys.argv = [sys.argv[0], WIDTH]                     # style_demo reads the frame width from argv
import style_demo as S                              # noqa: E402  (springs, glass, rings, notes, fonts, camera)
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter  # noqa: E402

W, H, FPS, s = S.W, S.H, S.FPS, S.s
spring, life, font, tracked, tlen, glass = S.spring, S.life, S.font, S.tracked, S.tlen, S.glass
CREAM, SUB, WARM, DARK = S.CREAM, S.SUB, S.WARM, S.DARK
ROOT = S.ROOT
AUDIO = os.path.join(ROOT, "voiceover", "audio")


# ------------------------------------------------------------------ shared helpers (all parts)
def dim(fr, dd):
    """Dim to focus: the frame steps back into a rounded, blurred, darker card on dark brown."""
    if dd <= .001:
        return fr
    base = ImageEnhance.Brightness(fr.convert("RGB").filter(ImageFilter.GaussianBlur(s(14) * dd))).enhance(1 - .5 * dd)
    k = 1 - .075 * dd; nw, nh = int(W * k), int(H * k)
    m = S.aa((nw, nh), lambda d, q: d.rounded_rectangle([0, 0, nw * q, nh * q], s(34) * dd * q, fill=(255, 255, 255, 255))).getchannel("A")
    bg = Image.new("RGBA", (W, H), DARK + (255,)); small = base.resize((nw, nh), Image.BICUBIC).convert("RGBA"); small.putalpha(m)
    bg.alpha_composite(small, ((W - nw) // 2, (H - nh) // 2)); return bg


def dd_of(t, t0, t1):
    return max(0.0, spring(t - t0, .7) - spring(t - t1, .6))


def focus_card(fr, t, t0, t1, big, small, big_size=150, small_size=46):
    """Big date or number in front of the dimmed painting, with one short line under it."""
    p = life(t, t0, t1, .55, .45)
    if p <= 0:
        return
    ft, fs = font("serif_semi", big_size), font("sans_demi", small_size); trt, trs = -.022 * s(big_size), .02 * s(small_size)
    pw = int(max(tlen(big, ft, trt), tlen(small, fs, trs)) + s(190)); ph = int(s(big_size * 1.05 + small_size + 150)); x0, y0 = (W - pw) // 2, (H - ph) // 2
    yb = s(70 + big_size * .78)

    def txt(d, w, h):
        tracked(d, (w / 2, yb), big, ft, trt, CREAM, "m"); tracked(d, (w / 2, yb + s(small_size + 34)), small, fs, trs, WARM, "m")
    glass(fr, (x0, y0, x0 + pw, y0 + ph), p, (W / 2, H / 2), txt, 36)


def chip(fr, p, text, cx, cy, size=48, origin=None, serif=False):
    """One-line frosted label centred on (cx, cy). Returns its box."""
    if p <= 0:
        return None
    f = font("serif_semi" if serif else "sans_demi", size); tr = (-.012 if serif else .02) * s(size)
    pw = int(tlen(text, f, tr) + s(76)); ph = int(s(size * 1.0 + 58)); x0, y0 = cx - pw / 2, cy - ph / 2
    base = s(29 + size * .78) if not serif else s(29 + size * .80)

    def txt(d, w, h):
        tracked(d, (w / 2, base), text, f, tr, CREAM, "m")
    glass(fr, (x0, y0, x0 + pw, y0 + ph), p, origin or (cx, y0 + ph), txt, 24, lift=s(30))
    return (x0, y0, x0 + pw, y0 + ph)


def chips_row(fr, t, items, t_out, cy, size=48):
    """Labels that land one by one in a centred row (each springs up from below), and leave together."""
    f = font("sans_demi", size); tr = .02 * s(size); gap = s(28)
    ws = [tlen(x, f, tr) + s(76) for _, x in items]; x = (W - sum(ws) - gap * (len(ws) - 1)) / 2
    for (t0, text), w in zip(items, ws):
        chip(fr, life(t, t0, t_out, .45, .4), text, x + w / 2, cy, size); x += w + gap


def side_label(fr, t, t0, t1, text, anchor, side, size=60):
    """A one-line note beside a ring, joined by the connector line."""
    p = life(t, t0, t1, .5, .4)
    if p <= 0:
        return
    f = font("serif_semi", size); pw = tlen(text, f, -.012 * s(size)) + s(76)
    cx = anchor[0] + s(90) + pw / 2 if side == "right" else anchor[0] - s(90) - pw / 2
    cx = min(max(cx, s(60) + pw / 2), W - s(60) - pw / 2)
    org = (cx - pw / 2 if side == "right" else cx + pw / 2, anchor[1])
    S.line(fr, anchor, org, spring(t - (t0 - .1), .4) * (1 - spring(t - t1, .35)), 1)
    chip(fr, p, text, cx, anchor[1], size, origin=org, serif=True)


def fade_black(fr, a):
    return fr if a >= 1 else Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), fr, max(0.0, a))


random.seed(7)
FLAKES = [(random.random(), random.random(), .6 + .8 * random.random(), random.random()) for _ in range(170)]


def sleet(fr, a, t):
    """Night and sleet over the painting (an illustration of the real weather, not part of the picture)."""
    if a <= .001:
        return fr
    night = Image.new("RGBA", (W, H), (10, 14, 26, int(150 * a))); fr = fr.copy(); fr.alpha_composite(night)
    d = ImageDraw.Draw(fr, "RGBA")
    for x, y, v, ph in FLAKES:
        px = (x * W * 1.3 - t * s(170) * v) % (W * 1.3) - W * .15; py = (y * H + t * s(520) * v) % H; L = s(16) * v
        d.line([(px, py), (px - L * .35, py + L)], fill=(235, 240, 245, int(120 * a * (.5 + ph * .5))), width=max(1, int(s(2.2))))
    return fr


def person(d, x, base, h, a):
    """Simple standing figure for scale (drawn shape, about 6 ft)."""
    c = CREAM + (int(225 * a),); hr = h * .066
    d.ellipse([x - hr, base - h, x + hr, base - h + 2 * hr], fill=c)
    d.rounded_rectangle([x - h * .105, base - h * .835, x + h * .105, base - h * .45], radius=h * .05, fill=c)
    d.rounded_rectangle([x - h * .135, base - h * .82, x - h * .085, base - h * .5], radius=h * .025, fill=c)
    d.rounded_rectangle([x + h * .085, base - h * .82, x + h * .135, base - h * .5], radius=h * .025, fill=c)
    d.rounded_rectangle([x - h * .095, base - h * .47, x - h * .015, base], radius=h * .03, fill=c)
    d.rounded_rectangle([x + h * .015, base - h * .47, x + h * .095, base], radius=h * .03, fill=c)


def dims_line(d, p0, p1, prog, a):
    """Dimension line that grows from its middle, with end ticks."""
    if prog <= 0:
        return
    mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2; q0 = (mx + (p0[0] - mx) * prog, my + (p0[1] - my) * prog); q1 = (mx + (p1[0] - mx) * prog, my + (p1[1] - my) * prog)
    c = CREAM + (int(230 * a),); w = max(1, int(s(3)))
    d.line([q0, q1], fill=c, width=w)
    vx, vy = (p1[1] - p0[1]), -(p1[0] - p0[0]); n = math.hypot(vx, vy) or 1; vx, vy = vx / n * s(18), vy / n * s(18)
    for q in (q0, q1):
        d.line([(q[0] - vx, q[1] - vy), (q[0] + vx, q[1] + vy)], fill=c, width=w)


def scale_scene(fr, t, t0, t1, wcm=215.0, hcm=181.0, lab=("6 ft", "about 6 ft", "about 7 ft"), off=(1.0, 1.6, 2.3)):
    """The painting steps back into a card, a 6 ft figure appears beside it, then its height and width are measured."""
    dd = max(0.0, spring(t - t0, .8) - spring(t - t1, .6))
    if dd <= .001:
        return fr
    cw = W * .50; ch = cw * S.IH / S.IW; cx, cy = W * .58, H * .52
    tx0, ty0 = cx - cw / 2, cy - ch / 2
    x0, y0 = tx0 * dd, ty0 * dd; x1, y1 = W + (tx0 + cw - W) * dd, H + (ty0 + ch - H) * dd
    out = Image.new("RGBA", (W, H), DARK + (255,))
    # one image, its crop opening from the 16:9 camera view to the whole canvas (no cross-fade, so no double image)
    e = min(1.0, dd); src = S.MIPS[0 if W > 1600 else 1 if W > 800 else 2]; k = src.size[0] / S.IW
    vh = S.IW * H / W; vy0 = min(max(.47 * S.IH - vh / 2, 0), S.IH - vh)
    box = (0, vy0 * (1 - e) * k, src.size[0], ((vy0 + vh) * (1 - e) + S.IH * e) * k)
    card = src.resize((max(1, int(x1 - x0)), max(1, int(y1 - y0))), Image.BICUBIC, box=box).convert("RGBA")
    m = S.aa(card.size, lambda d, q: d.rounded_rectangle([0, 0, card.size[0] * q, card.size[1] * q], s(26) * dd * q, fill=(255, 255, 255, 255))).getchannel("A")
    card.putalpha(m); out.alpha_composite(card, (int(x0), int(y0)))
    a = 1 - spring(t - t1, .35)
    lay = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    ph = spring(t - (t0 + off[0]), .55)                         # figure, about 183 cm against a 647.7 cm wide canvas
    if ph > 0:
        h = cw * 182.9 / wcm * 2 * (.9 + .1 * ph); person(d, (tx0 - s(120)) * 2, (ty0 + ch) * 2, h, ph * a)
    dims_line(d, ((tx0 + cw + s(46)) * 2, ty0 * 2), ((tx0 + cw + s(46)) * 2, (ty0 + ch) * 2), spring(t - (t0 + off[1]), .6), a)
    dims_line(d, (tx0 * 2, (ty0 - s(46)) * 2), ((tx0 + cw) * 2, (ty0 - s(46)) * 2), spring(t - (t0 + off[2]), .6), a)
    out.alpha_composite(lay.resize((W, H), Image.LANCZOS))
    d = ImageDraw.Draw(out, "RGBA"); f = font("sans_demi", 46); tr = .02 * s(46)
    for t_in, txt, xy, anc in ((t0 + off[0] + .25, lab[0], (tx0 - s(120), ty0 + ch + s(52)), "m"),
                               (t0 + off[1] + .3, lab[1], (tx0 + cw + s(78), cy + s(16)), "l"),
                               (t0 + off[2] + .3, lab[2], (cx, ty0 - s(76)), "m")):
        q = spring(t - t_in, .45) * a
        if q > 0:
            lay2 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); tracked(ImageDraw.Draw(lay2), (xy[0], xy[1] + s(14) * (1 - q)), txt, f, tr, CREAM, anc)
            lay2.putalpha(Image.eval(lay2.getchannel("A"), lambda v: int(v * q))); out.alpha_composite(lay2)
    return out


def title_card(fr, t, t0, t1, a="The Princes in the Tower", b="PAUL DELAROCHE   ·   1830   ·   LOUVRE"):
    p = life(t, t0, t1, .55, .5)
    if p <= 0:
        return
    ft, fs = font("serif_semi", 96), font("sans_bold", 44)
    trt, trs = -.018 * s(96), .1 * s(44); pw = int(max(tlen(a, ft, trt), tlen(b, fs, trs)) + s(170)); ph = int(s(290)); x0, y0 = (W - pw) // 2, (H - ph) // 2

    def txt(d, w, h):
        tracked(d, (w / 2, s(132)), a, ft, trt, CREAM, "m"); tracked(d, (w / 2, s(214)), b, fs, trs, WARM, "m")
    glass(fr, (x0, y0, x0 + pw, y0 + ph), p, (W / 2, y0 + ph), txt, 36, lift=s(50))



MUSIC_VOL = 0.073
