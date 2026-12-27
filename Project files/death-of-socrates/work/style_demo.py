"""Apple-style motion test on Washington Crossing the Delaware (music and sound only, no voice).
Ideas taken from the apple-design skill and turned into video:
  - springs (critically damped) instead of fixed eases, so things arrive fast and settle softly
  - additive camera springs: each new camera target adds onto the motion already running, so speed carries over
  - notes are frosted glass that grows out of the circled object (blur and scale animate together), and leave the same way
  - "dim to focus": the painting is pushed back (smaller, blurred, darker, rounded) behind a glass card
  - motion blur only on the fast whip pan; size-specific letter spacing (tight big titles, open small caps)
  - every sound fires on the same frame as the thing it belongs to
usage: python style_demo.py OUT.mp4 [width]        python style_demo.py --still SECONDS OUT.jpg [width]"""
import array, math, os, random, subprocess, sys, wave
from functools import lru_cache
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); SHARED = os.path.dirname(ROOT)
SM = os.path.join(SHARED, "skating-minister", "work"); sys.path.insert(0, SM)
import build as B                                                   # fonts and ffmpeg only

args = sys.argv[1:]
W = int(args[-1]) if args[-1].isdigit() else 640; H = W * 9 // 16; FPS = 30; DUR = 30.0
s = lambda v: v * W / 2560
CREAM, BROWN, ORANGE = (251, 241, 229), (62, 36, 22), (196, 82, 15)        # channel colours
WARM = tuple(int(o * .60 + c * .40) for o, c in zip(ORANGE, CREAM))         # brand orange, lifted to read on dark glass
SUB, DARK = (240, 228, 212), (30, 18, 11)


@lru_cache(maxsize=32)
def font(kind, size):
    path, idx = (B._MAC_AVEN, 0) if kind == "sans_bold" else B.font_file(kind); return ImageFont.truetype(path, max(6, round(s(size))), index=idx)


def spring(t, resp=.4, zeta=1.0):
    """Step response of a spring: 0 -> 1. resp = Apple's 'response' in seconds. zeta 1 = no overshoot."""
    if t <= 0:
        return 0.0
    w = 2 * math.pi / resp
    if zeta >= 1:
        return 1 - (1 + w * t) * math.exp(-w * t)
    wd = w * math.sqrt(1 - zeta * zeta)
    return 1 - math.exp(-zeta * w * t) * (math.cos(wd * t) + zeta * w / wd * math.sin(wd * t))


def life(t, t0, t1, rin=.45, rout=.4):
    """In with a spring at t0, out along the same path at t1."""
    return max(0.0, spring(t - t0, rin) - spring(t - t1, rout))


# ------------------------------------------------------------------ painting and camera
IMG = Image.open(os.path.join(ROOT, "assets", "painting", "socrates_full.jpg")).convert("RGB"); IW, IH = IMG.size
MIPS = [IMG, IMG.reduce(2), IMG.reduce(4)]
# camera keys: (start time, target (cx, cy, width), response). Each key adds a spring of the change, so moves blend.
KEYS = [(0.0, (.49, .46, .86), 6.5), (4.6, (.36, .37, .32), 2.4), (10.9, (.56, .27, .33), .55), (11.6, (.565, .265, .33), 6.0),
        (16.8, (.50, .48, .95), 1.6), (22.6, (.52, .70, .62), 2.2), (24.6, (.53, .71, .57), 6.0)]
BASE = (.5, .47, 1.0)


def cam_at(t):
    c = [BASE[0], BASE[1], math.log(BASE[2])]; prev = [BASE[0], BASE[1], math.log(BASE[2])]
    for t0, (x, y, w), r in KEYS:
        tgt = [x, y, math.log(w)]; p = spring(t - t0, r)
        for i in range(3):
            c[i] += (tgt[i] - prev[i]) * p
        prev = tgt
    return c[0], c[1], math.exp(c[2])


def view(cx, cy, w):
    vw = w * IW; vh = vw * H / W
    if vh > IH:
        vh = IH; vw = vh * W / H
    x0 = min(max(cx * IW - vw / 2, 0), IW - vw); y0 = min(max(cy * IH - vh / 2, 0), IH - vh); sc = vw / W
    lv = max(0, min(2, int(math.log2(max(sc, 1)) + .35))); q = 2 ** lv
    fr = MIPS[lv].transform((W, H), Image.AFFINE, (sc / q, 0, x0 / q, 0, sc / q, y0 / q), resample=Image.BICUBIC)
    return fr, (lambda fx, fy: ((fx * IW - x0) / sc, (fy * IH - y0) / sc)), sc


def painting(t):
    a, b = cam_at(t), cam_at(t + 1 / FPS); speed = math.hypot(a[0] - b[0], a[1] - b[1]) / a[2] * W
    if speed < s(40):                                               # slow: one sharp frame
        return view(*a)
    n = 6; acc = None                                               # fast whip: average sub-frames (half-frame shutter)
    for i in range(n):
        f, _, _ = view(*cam_at(t + i / n * .5 / FPS)); acc = f if acc is None else Image.blend(acc, f, 1 / (i + 1))
    _, to, sc = view(*a); return acc, to, sc


# ------------------------------------------------------------------ drawing helpers
def aa(size, fn):
    lay = Image.new("RGBA", (size[0] * 2, size[1] * 2), (0, 0, 0, 0)); fn(ImageDraw.Draw(lay), 2); return lay.resize(size, Image.LANCZOS)


@lru_cache(maxsize=32)
def big(path, size, index):
    return ImageFont.truetype(path, size, index=index)


def tracked(d, xy, txt, f, track, fill, anchor="l"):
    """Text with letter spacing (track, in px), drawn 4x larger and scaled down so small sizes stay even. Keeps pair kerning."""
    k = 4; F = big(f.path, f.size * k, f.index)
    adv = [F.getlength(txt[i:i + 2]) - F.getlength(txt[i + 1]) if i + 1 < len(txt) else F.getlength(txt[i]) for i in range(len(txt))]
    tk = sum(adv) + track * k * (len(txt) - 1); asc, desc = F.getmetrics(); m = 2 * k
    lay = Image.new("RGBA", (int(tk + 2 * m), asc + desc + 2 * m), (0, 0, 0, 0)); dd = ImageDraw.Draw(lay); x = m
    for c, a in zip(txt, adv):
        dd.text((x, m + asc), c, font=F, fill=tuple(fill)[:3] + (255,), anchor="ls"); x += a + track * k
    small = lay.resize((max(1, round(lay.width / k)), max(1, round(lay.height / k))), Image.LANCZOS)
    X = xy[0] - (tk / k / 2 if anchor == "m" else 0) - m / k; Y = xy[1] - (m + asc) / k
    d._image.alpha_composite(small, (int(round(X)), int(round(Y))))
    return tk / k


def tlen(txt, f, track):
    return f.getlength(txt) + track * (len(txt) - 1)


def ring(fr, cx, cy, r, sweep, a):
    if a <= 0 or sweep <= 0:
        return
    e = s(14); box = (int(cx - r - e), int(cy - r - e)); size = (int(2 * (r + e)) + 2, int(2 * (r + e)) + 2)

    def fn(d, k):
        b = [e * k, e * k, (2 * r + e) * k, (2 * r + e) * k]
        d.arc(b, -110, -110 + sweep, fill=(0, 0, 0, int(120 * a)), width=max(1, int(s(9) * k)))
        d.arc(b, -110, -110 + sweep, fill=CREAM + (int(255 * a),), width=max(1, int(s(4.5) * k)))
    fr.alpha_composite(aa(size, fn), box)


def line(fr, p0, p1, prog, a):
    if prog <= 0 or a <= 0:
        return
    x1, y1 = p0[0] + (p1[0] - p0[0]) * prog, p0[1] + (p1[1] - p0[1]) * prog
    d = ImageDraw.Draw(fr, "RGBA"); d.line([p0, (x1, y1)], fill=(0, 0, 0, int(110 * a)), width=max(1, int(s(6))))
    d.line([p0, (x1, y1)], fill=CREAM + (int(235 * a),), width=max(1, int(s(3))))
    if prog > .97:
        r = s(7); d.ellipse([x1 - r, y1 - r, x1 + r, y1 + r], fill=ORANGE + (int(255 * a),), outline=CREAM + (int(220 * a),), width=max(1, int(s(2))))


def polyline(fr, pts, prog, a):
    seg = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]; left = sum(seg) * prog; out = [pts[0]]
    for i, L in enumerate(seg):
        if left >= L:
            out.append(pts[i + 1]); left -= L
        else:
            q = left / max(L, 1e-6); out.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * q, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * q)); break
    d = ImageDraw.Draw(fr, "RGBA"); d.line(out, fill=(0, 0, 0, int(120 * a)), width=max(1, int(s(11))), joint="curve")
    d.line(out, fill=CREAM + (int(240 * a),), width=max(1, int(s(5.5))), joint="curve")


def _lum(px):
    r, g, b = [(c / 255 / 12.92) if c <= 10.3 else ((c / 255 + .055) / 1.055) ** 2.4 for c in px[:3]]
    return .2126 * r + .7152 * g + .0722 * b


def calm(img, target=.035):
    """Context-aware material: over bright paint (sky, flag) the glass darkens, so every text colour keeps 4.5:1 or better."""
    ls = sorted(_lum(c) for th in [img.resize((48, 16))] for c in (th.getpixel((x, y)) for x in range(48) for y in range(16))); hi = ls[int(len(ls) * .9)]
    return ImageEnhance.Brightness(img).enhance((target / hi) ** (1 / 2.2)) if hi > target else img


def glass(fr, box, p, origin, draw_text, radius=28, lift=0.0):
    """Frosted panel that materialises: blur, scale and opacity rise together from the origin point."""
    if p <= .002:
        return
    x0, y0, x1, y1 = [int(v) for v in box]; pw, ph = x1 - x0, y1 - y0; rad = s(radius)
    back = fr.crop((x0, y0, x1, y1)).convert("RGB").filter(ImageFilter.GaussianBlur(max(.1, s(20) * p)))
    back = Image.blend(ImageEnhance.Brightness(ImageEnhance.Color(back).enhance(1.15)).enhance(.66), Image.new("RGB", back.size, BROWN), .42)
    back = calm(back)
    panel = back.convert("RGBA"); hl = aa((pw, ph), lambda d, k: d.rounded_rectangle([k, k, (pw - 1) * k, (ph - 1) * k], rad * k, outline=(255, 248, 236, 70), width=max(1, int(s(2) * k))))
    top = Image.new("L", (1, ph)); [top.putpixel((0, i), int(38 * max(0, 1 - i / (ph * .45)))) for i in range(ph)]
    panel.alpha_composite(Image.merge("RGBA", (*[Image.new("L", (pw, ph), 255)] * 3, top.resize((pw, ph)))))   # light falling on the top
    panel.alpha_composite(hl); draw_text(ImageDraw.Draw(panel), pw, ph)
    mask = aa((pw, ph), lambda d, k: d.rounded_rectangle([0, 0, pw * k, ph * k], rad * k, fill=(255, 255, 255, 255))).getchannel("A")
    panel.putalpha(Image.eval(mask, lambda v: int(v * min(1, p * 1.15))))
    sc = .86 + .14 * p; nw, nh = max(1, int(pw * sc)), max(1, int(ph * sc)); ox, oy = origin
    nx = ox + (x0 - ox) * sc; ny = oy + (y0 - oy) * sc + lift * (1 - p)
    sh = Image.new("RGBA", (nw + int(s(80)), nh + int(s(80))), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([s(40), s(52), s(40) + nw, s(52) + nh], rad, fill=(34, 18, 10, int(130 * p)))
    fr.alpha_composite(sh.filter(ImageFilter.GaussianBlur(s(22))), (int(nx - s(40)), int(ny - s(40))))
    fr.alpha_composite(panel.resize((nw, nh), Image.LANCZOS), (int(nx), int(ny)))


def note(fr, anchor, side, title, sub, p, y=None):
    ft, fs = font("serif_semi", 74), font("sans_demi", 44); trt, trs = -.012 * s(74), .025 * s(44)
    pw = int(max(tlen(title, ft, trt), tlen(sub, fs, trs)) + s(100)); ph = int(s(74 + 44 + 112))
    x0 = max(s(60), min(s(140), anchor[0] - s(90) - pw)) if side == "left" else min(W - s(60) - pw, max(W - s(140) - pw, anchor[0] + s(90))); yy = (anchor[1] - ph / 2) if y is None else y
    yy = min(max(yy, s(110)), H - s(110) - ph); box = (x0, yy, x0 + pw, yy + ph)
    gap = (anchor[0] - (x0 + pw)) if side == "left" else (x0 - anchor[0])
    if y is None and gap < s(40) and p > .9:   # notes with a fixed y sit above their line, not beside a ring
        print(f"WARNING note '{title}' is only {gap / s(1):.0f}px from its ring", file=sys.stderr)
    org = (x0 + pw if side == "left" else x0, min(max(anchor[1], yy), yy + ph))       # the edge facing the ring

    def txt(d, w, h):
        tracked(d, (s(50), s(50) + s(63)), title, ft, trt, CREAM); tracked(d, (s(50), s(50) + s(63) + s(72)), sub, fs, trs, SUB)
    glass(fr, box, p, org, txt)
    return org


# ------------------------------------------------------------------ the shots
def frame(t):
    fr, to, sc = painting(t); fr = fr.convert("RGBA")

    # 1. title card: rises from below, leaves the same way
    p = life(t, .7, 4.0, .55, .45)
    if p > 0:
        ft, fs = font("serif_semi", 80), font("sans_bold", 30); a, b = "Washington Crossing the Delaware", "EMANUEL LEUTZE   ·   1851   ·   THE METROPOLITAN MUSEUM OF ART"
        trt, trs = -.018 * s(80), .11 * s(30); pw = int(max(tlen(a, ft, trt), tlen(b, fs, trs)) + s(130)); ph = int(s(210)); x0 = (W - pw) // 2; y0 = H - s(120) - ph

        def txt(d, w, h):
            tracked(d, (w / 2, s(104)), a, ft, trt, CREAM, "m"); tracked(d, (w / 2, s(166)), b, fs, trs, WARM, "m")
        glass(fr, (x0, y0, x0 + pw, y0 + ph), p, (W / 2, y0 + ph), txt, 30, lift=s(60))

    # 2. Washington: ring, then a glass note grows out of it
    cx, cy = to(.331, .333); r = .017 * IW / sc
    ring(fr, cx, cy, r, 360 * spring(t - 6.15, .5), 1 - spring(t - 10.2, .35))
    pn = life(t, 6.55, 10.25, .5, .4)
    if pn > 0:
        org = note(fr, (cx - r, cy), "left", "George Washington", "He was only 44 that night", pn)
        line(fr, (cx - r, cy), org, spring(t - 6.45, .4) * (1 - spring(t - 10.2, .35)), 1)

    # 3. the flag (after the whip pan)
    fx, fy = to(.561, .228); r = .031 * IW / sc
    ring(fr, fx, fy, r, 360 * spring(t - 11.85, .5), 1 - spring(t - 16.5, .35))
    pn = life(t, 12.25, 16.55, .5, .4)
    if pn > 0:
        org = note(fr, (fx + r, fy), "right", "This flag", "Not adopted until June 1777", pn)
        line(fr, (fx + r, fy), org, spring(t - 12.15, .4) * (1 - spring(t - 16.5, .35)), 1)

    # 4. dim to focus: the painting steps back behind a glass card
    dd = max(0.0, spring(t - 17.3, .7) - spring(t - 22.0, .6))
    if dd > .001:
        base = ImageEnhance.Brightness(fr.convert("RGB").filter(ImageFilter.GaussianBlur(s(14) * dd))).enhance(1 - .5 * dd)
        k = 1 - .075 * dd; nw, nh = int(W * k), int(H * k); m = aa((nw, nh), lambda d, q: d.rounded_rectangle([0, 0, nw * q, nh * q], s(34) * dd * q, fill=(255, 255, 255, 255))).getchannel("A")
        bg = Image.new("RGBA", (W, H), DARK + (255,)); small = base.resize((nw, nh), Image.BICUBIC).convert("RGBA"); small.putalpha(m)
        bg.alpha_composite(small, ((W - nw) // 2, (H - nh) // 2)); fr = bg
    pc = life(t, 17.75, 21.75, .55, .45)
    if pc > 0:
        ft, fs = font("serif_semi", 112), font("sans_demi", 46); a, b = "Christmas night, 1776", "Sleet, snow and river ice"
        trt, trs = -.022 * s(112), .02 * s(46); pw = int(tlen(a, ft, trt) + s(170)); ph = int(s(300)); x0, y0 = (W - pw) // 2, (H - ph) // 2

        def txt(d, w, h):
            tracked(d, (w / 2, s(150)), a, ft, trt, CREAM, "m"); tracked(d, (w / 2, s(232)), b, fs, trs, WARM, "m")
        glass(fr, (x0, y0, x0 + pw, y0 + ph), pc, (W / 2, H / 2), txt, 36)

    # 5. the boat: the line runs along the hull, then the note
    hull = [to(x, y) for x, y in ((.105, .705), (.25, .748), (.45, .758), (.65, .758), (.80, .751), (.905, .734))]
    pl = spring(t - 23.75, 1.1) * (1 - spring(t - 28.4, .4))
    if pl > 0:
        polyline(fr, hull, spring(t - 23.75, 1.1), 1 - spring(t - 28.4, .4))
    pn = life(t, 25.0, 28.45, .5, .4)
    if pn > 0:
        note(fr, hull[1], "left", "The boat", "Real ones were 40 to 60 feet long", pn, y=s(170))

    fade = min(1.0, (DUR - t) / 1.2)
    if fade < 1:
        fr = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), fr, max(0.0, fade))
    return fr.convert("RGB")


# ------------------------------------------------------------------ sound, each on the frame it belongs to
FX = [(0.45, "swell"), (6.55, "tick"), (6.6, "shimmer"), (10.45, "whoosh"), (12.25, "tick"), (12.3, "shimmer"),
      (17.3, "low"), (21.75, "swish"), (22.6, "whoosh"), (23.75, "glide"), (25.0, "shimmer")]
GAIN = {"shimmer": .8, "tick": 1.2, "low": .9}


def make_sfx(path):
    src = open(os.path.join(SM, "sfx.py"), encoding="utf-8").read(); src = src[:src.index("AMB = ")]; g = {"__file__": os.path.join(SM, "sfx.py")}; exec(src, g)
    R = g["R"]; buf = array.array("f", bytes(4 * int(DUR * R))); amb = g["bed"](DUR, .05, 3)
    for i in range(len(buf)):
        buf[i] = amb[i]
    for t0, k in FX:
        o = int(t0 * R)
        for j, v in enumerate(g["make"](k)):
            if o + j < len(buf):
                buf[o + j] += v * GAIN.get(k, 1.0)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(R)
        w.writeframes(array.array("h", (int(max(-1, min(1, v)) * 32000) for v in buf)).tobytes())


def render(out):
    sfx = os.path.join(HERE, "style_sfx.wav"); make_sfx(sfx); music = os.path.join(SHARED, "assets", "music", "Rapid Unscheduled Disassembly - Density & Time.mp3")
    fc = (f"[1:a]volume=0.55,afade=t=in:d=1.5,afade=t=out:st={DUR - 2.2}:d=2.2[m];[2:a]aformat=channel_layouts=stereo[f];"
          f"[m][f]amix=inputs=2:normalize=0,loudnorm=I=-16:TP=-1.5[a]")
    p = subprocess.Popen([B.ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-ss", "60", "-t", str(DUR), "-i", music, "-i", sfx, "-filter_complex", fc, "-map", "0:v", "-map", "[a]",
                          "-c:v", "libx264", "-crf", "20", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                          "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)):
        p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close(); p.wait(); print("wrote", out, p.returncode)


if __name__ == "__main__":
    if args[0] == "--still":
        frame(float(args[1])).save(args[2], quality=92); print("wrote", args[2])
    else:
        render(args[0])
