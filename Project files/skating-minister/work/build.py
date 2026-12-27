"""Painting Review: The Skating Minister (Raeburn or Danloux, about 1795). 1440p render pipeline.

Run from the project folder (the one holding assets/, voiceover/ and work/):
  Windows:  ..\\.venv\\Scripts\\python -X utf8 work\\build.py prep | timeline | sheet | audio | render [IDS] | final
  macOS:    ../.venv/bin/python work/build.py prep | timeline | sheet | audio | render [IDS] | final

Order for a new video: prep -> timeline -> sheet (look at work/preview_sheet.jpg) -> audio (read the
music checks) -> render (long; run it detached, it resumes per segment) -> final.
Set PR_JOBS to change how many segments render at once (default 4).
"""
import json, math, os, re, subprocess, sys
from functools import lru_cache
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import callouts

Image.MAX_IMAGE_PIXELS = None
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHARED = os.path.dirname(ROOT)
W, H, FPS = int(os.environ.get("PR_W", "2560")), int(os.environ.get("PR_W", "2560")) * 9 // 16, 30
S = W / 1920.0
CW, CH = 3840, 2160
XF = 0.7
CREAM, BROWN, ORANGE = (251, 241, 229), (62, 36, 22), (196, 82, 15)
RS = Image.BICUBIC
MUSIC_VOL = 0.073
MUSIC_DIPS = []
OUT_NAME = "The Skating Minister - Painting Review.mp4"


def s(v):
    return int(round(v * S))


def P(*a):
    return os.path.join(ROOT, *a)


_FF = None


def ffmpeg():
    global _FF
    if _FF is None:
        import imageio_ffmpeg
        _FF = imageio_ffmpeg.get_ffmpeg_exe()
    return _FF


# Fonts, in order of preference:
#   1. your own files in <toolkit>/fonts/: serif.ttf, serif_semi.ttf, serif_italic.ttf, sans.ttf, sans_demi.ttf
#   2. the macOS fonts the channel was designed with (Baskerville, Avenir Next)
#   3. fonts every Windows PC has (Palatino Linotype / Georgia, Segoe UI / Arial)
FONTS_DIR = os.path.join(SHARED, "fonts")
_MAC_BASK = "/System/Library/Fonts/Supplemental/Baskerville.ttc"
_MAC_AVEN = "/System/Library/Fonts/Avenir Next.ttc"
_WIN_DIRS = [os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts"),
             os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Windows", "Fonts")]


def _win(name):
    return [(os.path.join(d, name), 0) for d in _WIN_DIRS]


FONT_CHOICES = {
    "serif": [(_MAC_BASK, 0)] + _win("pala.ttf") + _win("georgia.ttf"),
    "serif_semi": [(_MAC_BASK, 4)] + _win("palab.ttf") + _win("georgiab.ttf"),
    "serif_italic": [(_MAC_BASK, 2)] + _win("palai.ttf") + _win("georgiai.ttf"),
    "sans": [(_MAC_AVEN, 7)] + _win("segoeui.ttf") + _win("arial.ttf"),
    "sans_demi": [(_MAC_AVEN, 2)] + _win("seguisb.ttf") + _win("segoeuib.ttf") + _win("arialbd.ttf"),
}


@lru_cache(maxsize=None)
def font_file(kind):
    own = [(os.path.join(FONTS_DIR, kind + ext), 0) for ext in (".ttf", ".otf")]
    for path, idx in own + FONT_CHOICES[kind]:
        if os.path.isfile(path):
            return path, idx
    raise FileNotFoundError(f"No font for '{kind}'. Put a {kind}.ttf file in {FONTS_DIR}")


@lru_cache(maxsize=64)
def font(kind, size):
    path, idx = font_file(kind)
    return ImageFont.truetype(path, s(size), index=idx)


# ------------------------------------------------------------------------------ prep
def upscale(img, w, h):
    """Lanczos resize; when enlarging a lot, add a gentle unsharp mask to keep brushwork crisp."""
    f = max(w / img.width, h / img.height)
    r = img.resize((w, h), Image.LANCZOS)
    if f > 2.0:
        r = r.filter(ImageFilter.UnsharpMask(radius=2.2, percent=45, threshold=2))
    return r


def fill_169(img):
    img = img.convert("RGB")
    sc = max(CW / img.width, CH / img.height)
    r = upscale(img, round(img.width * sc), round(img.height * sc))
    x, y = (r.width - CW) // 2, (r.height - CH) // 2
    return r.crop((x, y, x + CW, y + CH))


def fit_on_blur(img, hfrac=0.9, darken=0.3):
    img = img.convert("RGB")
    bg = fill_169(img).resize((CW // 8, CH // 8)).filter(ImageFilter.GaussianBlur(6)).resize((CW, CH), RS)
    bg = ImageEnhance.Brightness(bg).enhance(darken)
    sc = min(CH * hfrac / img.height, CW * 0.92 / img.width)
    fg = upscale(img, round(img.width * sc), round(img.height * sc))
    sh = Image.new("L", (fg.width + 120, fg.height + 120), 0)
    sh.paste(255, (60, 60, 60 + fg.width, 60 + fg.height))
    sh = sh.filter(ImageFilter.GaussianBlur(40))
    x, y = (CW - fg.width) // 2, (CH - fg.height) // 2
    bg.paste(Image.new("RGB", sh.size, 0), (x - 45, y - 36), sh.point(lambda v: int(v * 0.6)))
    bg.paste(fg, (x, y))
    return bg


def prep():
    out = P("work", "canvas"); os.makedirs(out, exist_ok=True)
    im = Image.open(P("assets", "painting", "skating-minister.jpg")).convert("RGB")
    fit_on_blur(im, 1.0, 0.25).save(os.path.join(out, "full.jpg"), quality=94)
    fill_169(im.crop((0, int(im.height * .20), im.width, int(im.height * .66)))).save(os.path.join(out, "center_wide.jpg"), quality=94)


# ------------------------------------------------------------------------------ plan
CHAPTERS = [f"{i:02d}" for i in range(7)]
CARD_TITLES = {"01": "The Man on the Ice", "02": "The Painter from Stockbridge", "03": "The Painting Nobody Knew",
               "04": "The Frenchman in Edinburgh", "05": "What the X-ray Showed", "06": "Alone on the Ice"}
TITLE = ("THE SKATING MINISTER", "Who painted the man on the ice?", "EDINBURGH  ·  ABOUT 1795")
Q = "quote"
CALLOUTS = {}
LEAD = {"00": 1.0}
TAIL = {"00": 0.8, "06": 12.0}
LAST = "06"
QUESTION = "Raeburn, or Danloux? Tell us in the comments."
CARD_DUR, TITLE_DUR = 3.4, 5.0
CUT = json.load(open(os.path.join(ROOT, "work", "cut_v2.json"), encoding="utf-8"))["chapters"]



def glob1(d, prefix):
    for f in sorted(os.listdir(d)):
        if f.startswith(prefix):
            return os.path.join(d, f)
    raise FileNotFoundError(prefix)


@lru_cache(maxsize=1)
def breaks():
    return json.load(open(P("voiceover", "breaks.json"), encoding="utf-8"))


def para_starts(ch):
    name = os.path.basename(glob1(P("voiceover", "audio"), ch))[:-4]
    b = breaks()[name]
    paras = [p for p in open(P("voiceover", "text", name + ".txt"), encoding="utf-8").read().split("\n\n") if p.strip()]
    assert len(b["para_starts"]) == len(paras), (ch, len(b["para_starts"]), len(paras))
    return b["duration"], b["para_starts"], paras


def narration():
    out, key = {}, None
    for ln in open(os.path.join(ROOT, "narration_v2.md"), encoding="utf-8"):
        k = re.match(r"`\[(S\d\.\d+)\]`", ln)
        if k:
            key = k.group(1)
        elif key and ln.strip() and not ln.startswith("`"):
            out[key] = ln.strip().replace("*", ""); key = None
    return out


def build_timeline():
    """Every shot starts on its phrase in the narration."""
    import plan, scenes
    text = narration(); segs, t, used = [], 0.0, set()
    for ch in CHAPTERS:
        if ch in CARD_TITLES:
            segs.append({"id": f"card{ch}", "kind": "card", "ch": ch, "start": t, "dur": CARD_DUR}); t += CARD_DUR
        dur, starts, paras = para_starts(ch)
        lead, tail = LEAD.get(ch, 0.5), TAIL.get(ch, 0.8); seg_dur = lead + dur + tail
        ids = CUT[int(ch)][1]; assert len(ids) == len(starts), (ch, len(ids), len(starts))
        bounds = [lead + x for x in starts] + [lead + dur + 0.6]; shots = []
        for i, pid in enumerate(ids):
            tx, a, span = text[pid], bounds[i], max(bounds[i + 1] - bounds[i] - 0.6, 1.0)

            def at(ph):
                j = tx.find(ph); assert j >= 0, (pid, ph); return a + span * j / len(tx)
            for j, d in enumerate(plan.P[pid]):
                st = (0.0 if i == 0 else a - 0.25) if j == 0 else at(d["on"]) - 0.25
                q = json.loads(json.dumps({k: v for k, v in d.items() if k not in ("on", "fx")}))
                for kk, vv in list(q.get("cue", {}).items()):
                    if isinstance(vv, str):
                        q["cue"][kk] = round(max(0.1, at(vv) - st - 0.1), 2)
                for o in q.get("o", []):
                    if isinstance(o[1], str):
                        o[1] = round(max(0.1, at(o[1]) - st - 0.2), 2)
                fx = [(round((at(x) - st) if isinstance(x, str) else x, 2), k) for x, k in d.get("fx", [])]
                shots.append({"src": pid + "/" + d["k"], "start": st, "sh": q, "fx": fx})
        for j, q in enumerate(shots):
            q["end"] = shots[j + 1]["start"] if j + 1 < len(shots) else seg_dur
        segs.append({"id": f"ch{ch}", "kind": "chapter", "ch": ch, "start": t, "dur": seg_dur, "voice_at": t + lead,
                     "voice": glob1(P("voiceover", "audio"), ch), "shots": shots})
        t += seg_dur
        if ch == "00":
            segs.append({"id": "title", "kind": "title", "start": t, "dur": TITLE_DUR}); t += TITLE_DUR
    return segs


# ------------------------------------------------------------------------------ imaging
@lru_cache(maxsize=20)
def canvas(name):
    return Image.open(P("work", "canvas", name + ".jpg")).convert("RGB")


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return 0.5 - 0.5 * math.cos(math.pi * x)


@lru_cache(maxsize=1)
def painting_full():
    """The whole painting at full size, for callouts."""
    return Image.open(max((os.path.join(P("assets", "painting"), f) for f in os.listdir(P("assets", "painting"))
                           if f.lower().endswith((".jpg", ".jpeg", ".png"))), key=os.path.getsize)).convert("RGB")


def view(img, x0, y0, vw, size=(W, H)):
    sc = vw / size[0]
    return img.transform(size, Image.AFFINE, (sc, 0, x0, 0, sc, y0), resample=RS)


def kenburns(img, move, p, size=(W, H)):
    e = ease(p)
    if move == "in":
        z, cx, cy = 1.0 + 0.12 * e, 0.5, 0.5
    elif move == "out":
        z, cx, cy = 1.12 - 0.12 * e, 0.5, 0.5
    elif move in ("left", "right"):
        z, cy = 1.13, 0.5
        cx = 0.5 + (0.5 - 0.5 / z) * ((-1 + 2 * e) if move == "right" else (1 - 2 * e))
    elif move in ("up", "down"):
        z, cx = 1.13, 0.5
        cy = 0.5 + (0.5 - 0.5 / z) * ((-1 + 2 * e) if move == "down" else (1 - 2 * e))
    else:
        z, cx, cy = 1.0, 0.5, 0.5
    vw = img.width / z; vh = vw * size[1] / size[0]
    if vh > img.height / z:
        vh = img.height / z; vw = vh * size[0] / size[1]
    x0 = min(max(cx * img.width - vw / 2, 0), img.width - vw)
    y0 = min(max(cy * img.height - vh / 2, 0), img.height - vh)
    return view(img, x0, y0, vw, size)


def fit_font(d, text, kind, size, maxw):
    while d.textlength(text, font=font(kind, size)) > maxw and size > 20:
        size -= 2
    return font(kind, size)


@lru_cache(maxsize=64)
def label_layer(text):
    """Small note beside a portrait or print: "Name|one short detail", add "|left" to move it. No line, no lower third."""
    parts = (text.split("|") + ["", ""])[:3]
    return callouts.side_note_layer(sys.modules[__name__], parts[0], parts[1], parts[2] or "right")


def wrap(d, text, f, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    return lines + [cur]


@lru_cache(maxsize=16)
def quote_layer(text):
    """Big centred quotation over a darkened frame."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 120))
    d = ImageDraw.Draw(lay)
    size = 96 if len(text) < 40 else 68
    f = font("serif_italic", size)
    lines = wrap(d, text, f, s(1450))
    lh = s(size * 1.32); y = (H - lh * len(lines)) // 2 - s(10)
    for ln in lines:
        tw = d.textlength(ln, font=f)
        d.text(((W - tw) / 2 + s(2), y + s(3)), ln, font=f, fill=(0, 0, 0, 170))
        d.text(((W - tw) / 2, y), ln, font=f, fill=CREAM + (255,))
        y += lh
    return lay


def with_alpha(layer, a):
    if a >= 0.999:
        return layer
    r, g, b, al = layer.split()
    return Image.merge("RGBA", (r, g, b, al.point(lambda v: int(v * a))))


def composite(frame, layer, a):
    if a <= 0.001:
        return frame
    base = frame.convert("RGBA"); base.alpha_composite(with_alpha(layer, a)); return base.convert("RGB")


@lru_cache(maxsize=6)
def logo(size):
    im = Image.open(os.path.join(SHARED, "assets", "brand", "avatar.jpg")).convert("RGB").resize((size, size), Image.LANCZOS)
    m = Image.new("L", (size * 4, size * 4), 0)
    ImageDraw.Draw(m).ellipse((0, 0, size * 4 - 1, size * 4 - 1), fill=255)
    out = im.convert("RGBA"); out.putalpha(m.resize((size, size), Image.LANCZOS)); return out


def subscribe_pill(img, t_in, t, clicked_at, x, y, dark_bg):
    if t < t_in:
        return img
    p = ease((t - t_in) / 0.6); yy = int(y + (1 - p) * s(60)); a = int(255 * p)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    lg = logo(s(96)); lay.paste(with_alpha(lg, p), (x, yy - s(8)), with_alpha(lg, p))
    d.text((x + s(116), yy - s(2)), "Painting Review", font=font("serif_semi", 40), fill=(CREAM if dark_bg else BROWN) + (a,))
    clicked = t >= clicked_at
    label = "SUBSCRIBED" if clicked else "SUBSCRIBE"
    fill = (120, 104, 92, a) if clicked else ORANGE + (a,)
    if clicked and t - clicked_at < 0.18:
        fill = (230, 120, 50, a)
    bx, by = x + s(116), yy + s(46)
    tw = d.textlength(label, font=font("sans_demi", 28))
    d.rounded_rectangle((bx, by, bx + tw + s(56), by + s(52)), radius=s(26), fill=fill)
    d.text((bx + s(28), by + s(9)), label, font=font("sans_demi", 28), fill=(255, 255, 255, a))
    out = img.convert("RGBA"); out.alpha_composite(lay); return out.convert("RGB")


@lru_cache(maxsize=1)
def end_bg():
    img = Image.new("RGB", (W, H), BROWN)
    ban = Image.open(os.path.join(SHARED, "assets", "brand", "banner.jpg")).convert("RGB")
    tex = ban.crop((0, 0, 330, 351)).resize((W, H)).filter(ImageFilter.GaussianBlur(s(30)))
    img = Image.blend(img, tex, 0.35); d = ImageDraw.Draw(img)
    lg = logo(s(300)); img.paste(lg, (s(210), s(300)), lg)
    d.text((s(140), s(120)), "Thank you for watching", font=font("serif", 64), fill=CREAM)
    if QUESTION:
        d.text((s(142), s(212)), QUESTION, font=font("sans_demi", 34), fill=(232, 146, 60))
    for i, (x, y) in enumerate([(820, 250), (820, 640)]):
        d.rectangle((s(x), s(y), s(x + 640), s(y + 360)), outline=CREAM, width=s(3))
        d.text((s(x + 680), s(y + 150)), "Watch next" if i == 0 else "More stories", font=font("sans_demi", 34), fill=CREAM)
    return img


def end_frame(t):
    img = subscribe_pill(end_bg().copy(), 0.8, t, 3.0, s(170), s(680), True)
    a = ease(t / 0.8)
    return img if a >= 1 else Image.blend(Image.new("RGB", (W, H)), img, a)


def fade_edges(img, t, dur, f):
    a = min(1.0, t / f, (dur - t) / f)
    return img if a >= 1 else Image.blend(Image.new("RGB", (W, H)), img, max(a, 0.0))


@lru_cache(maxsize=1)
def card_bg():
    tex = canvas("full").resize((W, H), RS).convert("L").filter(ImageFilter.GaussianBlur(3))
    tex = ImageEnhance.Brightness(Image.merge("RGB", (tex, tex, tex))).enhance(0.5)
    return Image.blend(Image.new("RGB", (W, H), BROWN), tex, 0.12)


def card_frame(ch, t, dur):
    img = card_bg().copy()
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    a = ease(t / 0.7)
    t1 = " ".join(f"CHAPTER {int(ch)}"); f1 = font("sans_demi", 32); tw = d.textlength(t1, font=f1)
    d.text(((W - tw) / 2, s(410)), t1, font=f1, fill=ORANGE + (int(255 * a),))
    title = CARD_TITLES[ch]
    f2 = fit_font(d, title, "serif", 92, s(1700)); tw2 = d.textlength(title, font=f2)
    d.text(((W - tw2) / 2, s(480) + int(s(18) * (1 - ease(t / 0.9)))), title, font=f2,
           fill=CREAM + (int(255 * ease((t - 0.2) / 0.8)),))
    img = img.convert("RGBA"); img.alpha_composite(lay)
    return fade_edges(img.convert("RGB"), t, dur, 0.45)


def title_frame(t, dur):
    base = ImageEnhance.Brightness(kenburns(canvas("center_wide"), "in", t / dur)).enhance(0.3)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    a = ease((t - 0.3) / 1.0)
    txt = " ".join(TITLE[0]).replace("   ", "  ")
    f = fit_font(d, txt, "serif", 120, s(1640)); tw = d.textlength(txt, font=f)
    d.text(((W - tw) / 2, s(400)), txt, font=f, fill=CREAM + (int(255 * a),))
    b = ease((t - 1.2) / 1.0)
    for txt2, fk, fs, y, col, al in ((TITLE[1], "serif_italic", 58, 568, CREAM, 240),
                                     (TITLE[2], "sans", 32, 672, ORANGE, 255)):
        ff = font(fk, fs); tw2 = d.textlength(txt2, font=ff)
        d.text(((W - tw2) / 2, s(y)), txt2, font=ff, fill=col + (int(al * b),))
    base = base.convert("RGBA"); base.alpha_composite(lay)
    return fade_edges(base.convert("RGB"), t, dur, 0.5)


def shot_frame(shot, t):
    import scenes
    return scenes.frame(shot["sh"], t - shot["start"], shot["end"] - shot["start"])


def chapter_frame(seg, t):
    shots = seg["shots"]; idx = 0
    for i, sh in enumerate(shots):
        if sh["start"] <= t:
            idx = i
    cur = shots[idx]
    glide = lambda a, b: a["sh"]["k"] == b["sh"]["k"] == "fit" and a["sh"]["im"] == b["sh"]["im"]
    if idx > 0 and glide(shots[idx - 1], cur):
        import scenes
        img = scenes.frame(dict(cur["sh"], mv=shots[idx - 1]["sh"]), t - cur["start"], cur["end"] - cur["start"])
    else:
        img = shot_frame(cur, t)
    if idx + 1 < len(shots) and not glide(cur, shots[idx + 1]):
        nxt = shots[idx + 1]
        if t > nxt["start"] - XF / 2:
            img = Image.blend(img, shot_frame(nxt, max(t, nxt["start"])), ease((t - (nxt["start"] - XF / 2)) / XF))
    if idx > 0 and t < cur["start"] + XF / 2 and not glide(shots[idx - 1], cur):
        prev = shots[idx - 1]
        img = Image.blend(shot_frame(prev, min(t, prev["end"] - 0.001)), img, ease((t - (cur["start"] - XF / 2)) / XF))
    fin = 1.0 if seg["ch"] == "00" else 0.45
    fout = 1.4 if seg["ch"] == LAST else 0.4
    a = min(1.0, t / fin, (seg["dur"] - t) / fout)
    return img if a >= 1 else Image.blend(Image.new("RGB", (W, H)), img, max(a, 0.0))


def frame_at(seg, t):
    if seg["kind"] == "card":
        return card_frame(seg["ch"], t, seg["dur"])
    if seg["kind"] == "title":
        return title_frame(t, seg["dur"])
    return chapter_frame(seg, t)


# ------------------------------------------------------------------------------ render / audio
def render_segment(seg):
    out = P("work", "segments", seg["id"] + ".mp4"); os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp = out[:-4] + ".part.mp4"; n = round(seg["dur"] * FPS)
    cmd = [ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-tune", "film",
           "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", tmp]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        pr.stdin.write(frame_at(seg, i / FPS).tobytes())
    pr.stdin.close(); pr.wait()
    if pr.returncode == 0:
        os.replace(tmp, out)
    return seg["id"], n, pr.returncode


def load_tl():
    return json.load(open(P("work", "timeline.json"), encoding="utf-8"))


def music_plan(tl):
    total = tl[-1]["start"] + tl[-1]["dur"]
    cards = [(x["start"], x["start"] + x["dur"]) for x in tl if x["kind"] in ("card", "title")]
    X = 420.0
    while any(a - 8 < X < b + 8 for a, b in cards):
        X += 2
    return total, X


def rms_blocks(path, block=15):
    r = subprocess.run([ffmpeg(), "-hide_banner", "-i", path, "-af",
                        f"aresample=8000,asetnsamples=n={8000 * block},astats=metadata=1:reset=1,"
                        "ametadata=print:key=lavfi.astats.Overall.RMS_level", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    return [float(x) if "inf" not in x else -120.0 for x in re.findall(r"RMS_level=(-?[\d.inf]+)", r)]


# Music changes with each chapter's mood: (segment where it starts, track file, start offset in s)
MUSIC = [("ch00", "AETHER - Density & Time.mp3", 20), ("card01", "Frame-Dragging - Density & Time.mp3", 10),
         ("card02", "Laniakea - Density & Time.mp3", 50), ("card03", "LEVEL - Density & Time.mp3", 0),
         ("card04", "Rapid Unscheduled Disassembly - Density & Time.mp3", 10), ("card05", "False Vacuum Decay - Density & Time.mp3", 10),
         ("card06", "Red Shift - Density & Time.mp3", 140)]
MXF = 4.0
CARD_LIFT = {"card01": 5, "card02": 6, "card05": 3, "card06": 5}   # dB, measured on the 2026-12-05 final


def track_rms(path, a, d):
    r = subprocess.run([ffmpeg(), "-hide_banner", "-ss", f"{a}", "-t", f"{d}", "-i", path, "-af", "astats=measure_perchannel=none", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    v = re.findall(r"RMS level dB: (-?[\d.]+)", r); return float(v[-1]) if v else -20.0


def build_audio(tl):
    total = tl[-1]["start"] + tl[-1]["dur"]; seg_at = {x["id"]: x["start"] for x in tl}
    ins, delays = [], []
    for x in tl:
        if x["kind"] == "chapter":
            ins += ["-i", x["voice"]]; delays.append(int(x["voice_at"] * 1000))
    n = len(delays)
    f = [f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={d}|{d}[v{i}]" for i, d in enumerate(delays)]
    f.append("".join(f"[v{i}]" for i in range(n)) + f"amix=inputs={n}:normalize=0,apad,atrim=0:{total:.3f}[voice]")
    cues = [(seg_at[sid], tr, off) for sid, tr, off in MUSIC]; ms = []
    for j, (t0, tr, off) in enumerate(cues):
        path = os.path.join(SHARED, "assets", "music", tr); t1 = cues[j + 1][0] if j + 1 < len(cues) else total
        a = max(0.0, t0 - (MXF / 2 if j else 0)); L = (t1 + (MXF / 2 if j + 1 < len(cues) else 0)) - a
        g = max(-10.0, min(8.0, -15.5 - track_rms(path, off, L)))
        ins += ["-stream_loop", "-1", "-i", path]; k = n + j
        fo = f",afade=t=out:st={L - MXF:.3f}:d={MXF}:curve=qsin" if j + 1 < len(cues) else ""
        f.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo,atrim={off}:{off + L:.3f},asetpts=PTS-STARTPTS,volume={g:.1f}dB,"
                 f"afade=t=in:d={MXF if j else 2.5}:curve=qsin{fo},adelay={int(a * 1000)}|{int(a * 1000)}[m{j}]")
        ms.append(f"[m{j}]"); print(f"music {tr[:-4]:<28} from {t0:7.1f}s  gain {g:+.1f} dB")
    ins += ["-i", P("work", "sfx.wav")]; nsfx = n + len(cues)
    # lift the music on chapter cards (music only there) where a track's soft start sits under the card
    lift = "+".join(f"{10 ** (db / 20) - 1:.3f}*clip((t-{x['start'] - .5:.2f})/0.5,0,1)*clip(({x['start'] + x['dur'] + .5:.2f}-t)/0.5,0,1)"
                    for x in tl if (db := CARD_LIFT.get(x["id"], 0)))
    lv = f"volume='1+{lift}':eval=frame," if lift else ""
    f.append("".join(ms) + f"amix=inputs={len(ms)}:normalize=0:duration=longest,apad,atrim=0:{total:.3f},"
             f"{lv}afade=t=out:st={total - 5:.3f}:d=5,volume={MUSIC_VOL},asplit=2[music][musicmon]")
    f.append("[voice]asplit=2[vk][vm]")
    f.append("[music][vk]sidechaincompress=threshold=0.015:ratio=5:attack=60:release=900:makeup=1,asplit=2[duck][duckmon]")
    f.append("[vm]asplit=2[vm1][voicemon]")
    f.append(f"[vm1][duck][{nsfx}:a]amix=inputs=3:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[out]")
    subprocess.run([ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", *ins, "-filter_complex", ";".join(f),
                    "-map", "[out]", "-ar", "48000", "-c:a", "pcm_s16le", P("work", "mix.wav"),
                    "-map", "[musicmon]", "-ar", "48000", "-c:a", "pcm_s16le", P("work", "music_bus.wav"),
                    "-map", "[duckmon]", "-ar", "48000", "-c:a", "pcm_s16le", P("work", "duck_bus.wav"),
                    "-map", "[voicemon]", "-ar", "48000", "-c:a", "pcm_s16le", P("work", "voice_bus.wav")], check=True)
    print(f"audio -> work/mix.wav  total {total:.1f}s, {len(cues)} music cues")
    mus = rms_blocks(P("work", "music_bus.wav"))
    print("music bus dB per 15s:", " ".join(f"{int(v)}" for v in mus))
    bad = [i * 15 for i, v in enumerate(mus[:-1]) if v < -42 + 20 * math.log10(MUSIC_VOL / 0.095)]
    print("MUSIC CHECK:", "OK, no quiet gaps" if not bad else f"QUIET at {bad}")
    vo = rms_blocks(P("work", "voice_bus.wav"), 5); du = rms_blocks(P("work", "duck_bus.wav"), 5)
    gaps = sorted(v - d for v, d in zip(vo, du) if v > -30)
    print(f"VOICE-MUSIC GAP (5s blocks): min {gaps[0]:.1f}, median {gaps[len(gaps)//2]:.1f}, max {gaps[-1]:.1f} dB")


def concat_path(p):
    """Path for an ffmpeg concat list: forward slashes (Windows too), single quotes escaped."""
    return p.replace("\\", "/").replace("'", "'\\''")


def final(tl):
    lst = P("work", "segments", "list.txt")
    with open(lst, "w", encoding="utf-8") as fh:
        for x in tl:
            fh.write(f"file '{concat_path(P('work', 'segments', x['id'] + '.mp4'))}'\n")
    os.makedirs(P("output"), exist_ok=True)
    out = P("output", OUT_NAME); tmp = P("output", "tmp_concat.mp4")
    subprocess.run([ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
                    "-i", P("work", "mix.wav"), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "256k", "-shortest", tmp], check=True)
    subprocess.run([ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-i", tmp, "-map", "0", "-c", "copy",
                    "-bsf:v", "h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1",
                    "-movflags", "+faststart", out], check=True)
    os.remove(tmp)
    print("final ->", out)


def main():
    cmd = sys.argv[1]
    if cmd == "prep":
        prep()
    elif cmd == "timeline":
        tl = build_timeline(); json.dump(tl, open(P("work", "timeline.json"), "w", encoding="utf-8"), indent=1)
        for x in tl:
            print(f"{x['id']:8s} start={x['start']:7.2f} dur={x['dur']:6.2f} shots={len(x.get('shots', []))}")
        print("TOTAL", round(tl[-1]["start"] + tl[-1]["dur"], 2))
        L = [(q["src"], round(q["end"] - q["start"], 1)) for x in tl for q in x.get("shots", [])]
        print(len(L), "shots; long:", [q for q in L if q[1] > 9], "short:", [q for q in L if q[1] < 2])
    elif cmd == "sheet":
        tiles = []
        for x in load_tl():
            for q in x.get("shots", []):
                if len(sys.argv) < 3 or q["src"][:2] in sys.argv[2:] or q["src"][:4] in sys.argv[2:]:
                    tiles.append((q["src"], shot_frame(q, q["start"] + (q["end"] - q["start"]) * 0.80 - 0.3)))
        n = (len(tiles) + 4) // 5; sh = Image.new("RGB", (400 * 5, 241 * n)); d = ImageDraw.Draw(sh)
        for i, (nm, im) in enumerate(tiles):
            sh.paste(im.resize((400, 225), Image.LANCZOS), ((i % 5) * 400, i // 5 * 241)); d.text(((i % 5) * 400 + 4, i // 5 * 241 + 227), nm, fill=(255, 255, 255))
        sh.save(P("work", "preview_sheet.jpg"), quality=84)
    elif cmd == "render":
        tl = load_tl(); ids = sys.argv[2:]
        todo = sorted([x for x in tl if (not ids or x["id"] in ids)
                       and not os.path.exists(P("work", "segments", x["id"] + ".mp4"))], key=lambda x: -x["dur"])
        print("to render:", [x["id"] for x in todo], flush=True)
        with Pool(int(os.environ.get("PR_JOBS", "4"))) as pool:
            for r in pool.imap_unordered(render_segment, todo):
                print("done", *r, flush=True)
    elif cmd == "audio":
        tl = load_tl()
        subprocess.run([sys.executable, P("work", "sfx.py")], check=True); build_audio(tl)
    elif cmd == "final":
        final(load_tl())


if __name__ == "__main__":
    main()
