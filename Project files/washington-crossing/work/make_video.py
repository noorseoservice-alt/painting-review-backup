"""Washington Crossing the Delaware: the full video, in the approved Apple style (springs, frosted glass, dim to focus).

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


def scale_scene(fr, t, t0, t1):
    """The painting steps back into a card, a 6 ft figure appears beside it, then its height and width are measured."""
    dd = max(0.0, spring(t - t0, .8) - spring(t - t1, .6))
    if dd <= .001:
        return fr
    cw = W * .60; ch = cw * S.IH / S.IW; cx, cy = W * .585, H * .55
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
    ph = spring(t - (t0 + 1.0), .55)                         # figure, about 183 cm against a 647.7 cm wide canvas
    if ph > 0:
        h = cw * 182.9 / 647.7 * 2 * (.9 + .1 * ph); person(d, (tx0 - s(120)) * 2, (ty0 + ch) * 2, h, ph * a)
    dims_line(d, ((tx0 + cw + s(46)) * 2, ty0 * 2), ((tx0 + cw + s(46)) * 2, (ty0 + ch) * 2), spring(t - (t0 + 1.6), .6), a)
    dims_line(d, (tx0 * 2, (ty0 - s(46)) * 2), ((tx0 + cw) * 2, (ty0 - s(46)) * 2), spring(t - (t0 + 2.3), .6), a)
    out.alpha_composite(lay.resize((W, H), Image.LANCZOS))
    d = ImageDraw.Draw(out, "RGBA"); f = font("sans_demi", 46); tr = .02 * s(46)
    for t_in, txt, xy, anc in ((t0 + 1.25, "6 ft", (tx0 - s(120), ty0 + ch + s(52)), "m"),
                               (t0 + 1.9, "12 ft 5 in", (tx0 + cw + s(78), cy + s(16)), "l"),
                               (t0 + 2.6, "21 ft 3 in", (cx, ty0 - s(76)), "m")):
        q = spring(t - t_in, .45) * a
        if q > 0:
            lay2 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); tracked(ImageDraw.Draw(lay2), (xy[0], xy[1] + s(14) * (1 - q)), txt, f, tr, CREAM, anc)
            lay2.putalpha(Image.eval(lay2.getchannel("A"), lambda v: int(v * q))); out.alpha_composite(lay2)
    return out


def title_card(fr, t, t0, t1):
    p = life(t, t0, t1, .55, .5)
    if p <= 0:
        return
    ft, fs = font("serif_semi", 96), font("sans_bold", 44); a, b = "Washington Crossing the Delaware", "EMANUEL LEUTZE   ·   1851"
    trt, trs = -.018 * s(96), .1 * s(44); pw = int(max(tlen(a, ft, trt), tlen(b, fs, trs)) + s(170)); ph = int(s(290)); x0, y0 = (W - pw) // 2, (H - ph) // 2

    def txt(d, w, h):
        tracked(d, (w / 2, s(132)), a, ft, trt, CREAM, "m"); tracked(d, (w / 2, s(214)), b, fs, trs, WARM, "m")
    glass(fr, (x0, y0, x0 + pw, y0 + ph), p, (W / 2, y0 + ph), txt, 36, lift=s(50))


# ------------------------------------------------------------------ part 0: cold open + title card
# sentence starts in the voice: 0, 3.49, 5.02, 6.80 | 12.15, 14.96, 20.00, 23.70 (27.40 Met) | 31.20, 35.51, 39.38, 42.33, 44.59 | 50.15, 55.26 | voice ends 58.32
P0_DUR = 66.25
P0_KEYS = [(0.0, (.34, .82, .34), 3.0), (3.4, (.47, .66, .40), 1.6), (5.0, (.585, .27, .36), 1.4), (6.8, (.335, .365, .25), 3.2),
           (12.15, (.5, .47, 1.0), 2.4), (31.0, (.5, .47, .95), 3.0), (35.45, (.66, .26, .55), 1.5), (39.3, (.565, .262, .33), .9),
           (42.25, (.52, .70, .62), .9), (44.5, (.5, .47, 1.0), 1.6), (50.1, (.5, .5, .86), 6.0), (55.2, (.42, .88, .34), 2.6)]
P0_FX = [(0.2, "wind"), (3.45, "swish"), (5.0, "whoosh"), (6.9, "swell"), (12.15, "whoosh"),
         (20.15, "tick"), (21.45, "tick"), (22.4, "tick"), (24.0, "low"), (25.05, "shimmer"), (25.65, "swish"), (26.35, "swish"), (27.45, "tick"),
         (30.9, "low"), (35.45, "wind"), (39.3, "tick"), (39.35, "shimmer"), (42.25, "glide"), (44.4, "low"), (46.6, "boom"),
         (55.2, "whoosh"), (57.5, "low"), (58.4, "swell")]



# dialogue voice: old sentence times -> new ones; the scenes below keep their old clock
WARP = [(0, 0), (3.49, 3.16), (5.02, 5.0), (6.8, 6.96), (12.15, 11.88), (14.96, 16.28), (20.0, 21.46), (23.7, 25.58), (27.4, 29.34), (31.2, 35.96), (35.51, 39.72),
        (39.38, 43.46), (42.33, 45.94), (44.59, 47.9), (50.15, 52.36), (55.26, 56.76), (58.32, 59.55), (65.0, 66.25)]


def _interp(x, pts):
    for (a, b), (c, d) in zip(pts, pts[1:]):
        if x <= c:
            return b + (d - b) * (x - a) / (c - a)
    return pts[-1][1] + x - pts[-1][0]


def warp(old):
    return _interp(old, WARP)


def frame0(t):
    t = _interp(t, [(b, a) for a, b in WARP])
    S.KEYS = P0_KEYS
    fr, to, sc = S.painting(t); fr = fr.convert("RGBA")

    # 0.3: the real night: dark sky and sleet over the painting
    fr = sleet(fr, max(0.0, spring(t - 35.5, .9) - spring(t - 39.2, .6)) * .9, t)

    # 0.3: the flag that didn't exist yet
    fx, fy = to(.561, .228); r = .031 * S.IW / sc
    S.ring(fr, fx, fy, r, 360 * spring(t - 39.3, .5), 1 - spring(t - 42.1, .35))
    side_label(fr, t, 39.55, 42.15, "Didn't exist yet", (fx + r, fy), "right")

    # 0.3: the wrong kind of boat
    hull = [to(x, y) for x, y in ((.105, .705), (.25, .748), (.45, .758), (.65, .758), (.80, .751), (.905, .734))]
    if 42.2 < t < 45.4:                                   # PIL leaves a hairline at alpha 0
        S.polyline(fr, hull, spring(t - 42.25, .9), 1 - spring(t - 44.55, .35))
    chip(fr, life(t, 42.55, 44.65, .45, .4), "Wrong kind of boat", W / 2, H - s(190), 60, serif=True)

    # 0.3: night caption
    chip(fr, life(t, 35.9, 39.15, .45, .4), "The real crossing: night, sleet and snow", W / 2, H - s(170), 48)

    # 0.2: size, with a 6 ft figure for scale; then the museum
    fr = scale_scene(fr, t, 24.05, 30.75)
    chips_row(fr, t, [(20.2, "Schoolbooks"), (21.5, "A coin"), (22.45, "Classroom walls")], 24.25, H - s(170))   # on top while it steps back
    chip(fr, life(t, 27.45, 30.7, .45, .4), "The Metropolitan Museum of Art, New York", W * .585, H - s(84), 44)

    # 0.3: dates in front of the dimmed painting
    fr = dim(fr, dd_of(t, 30.95, 35.2)); focus_card(fr, t, 31.35, 35.05, "1851", "Painted in Germany, 75 years later")
    fr = dim(fr, dd_of(t, 44.45, 49.3)); focus_card(fr, t, 44.85, 49.15, "1942", "The first version: destroyed in a bombing raid")

    # title card after the voice
    fr = dim(fr, dd_of(t, 57.6, 70.0)); title_card(fr, t, 58.5, 64.2)

    fr = fade_black(fr, min(spring(t, 1.2) * 1.02, (65.0 - t) / 1.0))
    return fr.convert("RGB")


P0_FX = [(warp(a), k) for a, k in P0_FX]


# ------------------------------------------------------------------ audio + encode
MUSIC0 = ("Rapid Unscheduled Disassembly - Density & Time.mp3", 60.0)
MUSIC_VOL = 0.073


def render0(out):
    S.FX, S.DUR = P0_FX, P0_DUR; S.GAIN.update({"wind": 1.4, "boom": .55, "swish": .8, "glide": .9})
    sfx = os.path.join(S.HERE, "p0_sfx.wav"); S.make_sfx(sfx)
    mpath = os.path.join(S.SHARED, "assets", "music", MUSIC0[0]); g = max(-10.0, min(8.0, -15.5 - S.B.track_rms(mpath, MUSIC0[1], P0_DUR)))
    lift = f"{10 ** (6 / 20) - 1:.3f}*clip((t-57.8)/0.8,0,1)"                 # music comes up for the title card
    fc = (f"[1:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:{P0_DUR},asplit=2[vk][vm];"
          f"[2:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{P0_DUR},asetpts=PTS-STARTPTS,volume={g:.1f}dB,afade=t=in:d=2.5:curve=qsin,"
          f"volume='1+{lift}':eval=frame,afade=t=out:st={P0_DUR - 1.6}:d=1.6,volume={MUSIC_VOL}[m];"
          f"[m][vk]sidechaincompress=threshold=0.015:ratio=5:attack=60:release=900:makeup=1[duck];"
          f"[3:a]aresample=48000,aformat=channel_layouts=stereo[fx];"
          f"[vm][duck][fx]amix=inputs=3:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]")
    p = subprocess.Popen([S.B.ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", os.path.join(AUDIO, "00-cold-open.mp3"), "-ss", str(MUSIC0[1]), "-i", mpath, "-i", sfx,
                          "-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-crf", "20", "-preset", "medium", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", str(P0_DUR), "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for i in range(int(P0_DUR * FPS)):
        p.stdin.write(frame0(i / FPS).tobytes())
    p.stdin.close(); p.wait(); print("wrote", out, p.returncode)


if __name__ == "__main__":
    if ARGS[0] == "still0":
        frame0(float(ARGS[1])).save(ARGS[2], quality=92); print("wrote", ARGS[2])
    elif ARGS[0] == "sample0":
        render0(os.path.join(ROOT, "samples", "washington-cold-open-sample-360p.mp4"))
