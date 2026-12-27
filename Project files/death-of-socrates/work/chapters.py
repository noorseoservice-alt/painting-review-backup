"""The Death of Socrates: chapters 1-10 (plans in plans.py), chapter cards, end screen, timeline, sound, music and the parallel render.

    python chapters.py timeline [W]              print every segment and cue (timestamp check, rule 11.6)
    python chapters.py still SEG T OUT [W]       one frame (SEG = ch1, card3, ch3, end)
    python chapters.py render OUT N W            full video: audio mix + N parallel workers + concat (W must be last)
    python chapters.py chunk I N CRF W           (one worker)
Shots start on phrases in the narration, timed from Whisper word times of the real voice (Qwen woman + man)."""
import array, json, math, os, re, shutil, subprocess, sys, time, wave

ARGS = sys.argv[1:]
import make_video as M                                   # noqa: E402  (reads the width from argv)
import kit as K                                          # noqa: E402
import diagrams as D                                     # noqa: E402
from PIL import Image, ImageDraw                         # noqa: E402

S = M.S; W, H, FPS, s = S.W, S.H, S.FPS, S.s
spring, life, font, tracked, tlen, glass, smooth = K.spring, K.life, K.font, K.tracked, K.tlen, K.glass, K.smooth
CREAM, SUB, WARM, DARK, BROWN, ORANGE = K.CREAM, K.SUB, K.WARM, K.DARK, K.BROWN, K.ORANGE
ROOT = S.ROOT; WORK = S.HERE; AUDIO = os.path.join(ROOT, "voiceover", "audio")
NAMES = {int(f[:2]): f[:-4] for f in os.listdir(AUDIO) if re.match(r"\d\d-.*\.wav$", f)}
TITLES = {2: "The Hand and the Cup", 3: "The Man in Red", 4: "The Ankle", 5: "The Lyre", 6: "The Friend, and the Owl", 7: "The People on the Stairs", 8: "The Man Who Wasn't There", 9: "Two Letters", 10: "The Question"}
LAST = 10; LASTP = "S10.4"
CARD_DUR, TITLE_DUR, END_DUR, LEAD, TAIL, XF = 3.0, 0, 20.0, 0.3, 0.6, 0.5
MUSIC = [('ch1', 'False Vacuum Decay - Density & Time.mp3', 10), ('card2', 'EBB - Density & Time.mp3', 75), ('card3', 'Red Shift - Density & Time.mp3', 60), ('card5', 'Laniakea - Density & Time.mp3', 50), ('card6', 'Frame-Dragging - Density & Time.mp3', 10), ('card7', 'AETHER - Density & Time.mp3', 20), ('card8', 'LEVEL - Density & Time.mp3', 0), ('card9', 'Rapid Unscheduled Disassembly - Density & Time.mp3', 60), ('card10', 'False Vacuum Decay - Density & Time.mp3', 90)]
MUSIC_VOL, MXF = 0.049, 4.0      # 0.073 left the music only 16 dB under the voice; rule 9.3 asks 18-22
GAIN = {"shimmer": .8, "tick": 1.2, "low": .9, "wind": 1.0, "boom": .55, "swish": .8, "glide": .9, "swell": .9, "fire": 1.2, "type": .8}
AMB = set()



def narration():
    out, ch = {}, None
    for ln in open(os.path.join(ROOT, "narration.txt"), encoding="utf-8"):
        m = re.match(r"## (\d+)\.", ln)
        if m:
            ch = int(m.group(1)); out[ch] = []
        elif "|" in ln:
            pid, tx = ln.strip().split("|", 1); out[ch].append((pid, tx))
    return out


NARR = narration()


def sentences(tx):
    t2 = tx.replace("O. Roberts", "O\u2024 Roberts")
    parts = re.split(r'(?<=[.!?])["\u201d]?\s+(?=[A-Z"\u201c])', t2); out, pos = [], 0
    for p in parts:
        j = t2.find(p[:12], pos); out.append((j, j + len(p))); pos = j + len(p)
    return out


def ffmpeg():
    return S.B.ffmpeg()


def probe(path):
    r = subprocess.run([ffmpeg(), "-hide_banner", "-i", path, "-af", "silencedetect=noise=-38dB:d=0.12", "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr
    dur = [float(a) * 3600 + float(b) * 60 + float(c) for a, b, c in re.findall(r"Duration: (\d+):(\d+):([\d.]+)", r)][0]
    st = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", r)]; en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r)]
    sil = [(max(0.0, a), en[i] if i < len(en) else dur) for i, a in enumerate(st)]
    return dur, sil


def align(cands, expect, lam):
    """Pick one silence per expected boundary, in order, trading silence length against distance from the estimate."""
    n, m = len(expect), len(cands)
    if n == 0:
        return []
    if m < n:
        return [None] * n
    NEG = -1e9; dp = [[NEG] * m for _ in range(n)]; bk = [[-1] * m for _ in range(n)]
    for k in range(n):
        for j in range(k, m - (n - 1 - k)):
            sc = (cands[j][1] - cands[j][0]) - lam * abs((cands[j][0] + cands[j][1]) / 2 - expect[k])
            if k == 0:
                dp[k][j] = sc
            else:
                best, bi = NEG, -1
                for i in range(j):
                    if dp[k - 1][i] > best:
                        best, bi = dp[k - 1][i], i
                if bi >= 0:
                    dp[k][j] = best + sc; bk[k][j] = bi
    j = max(range(m), key=lambda x: dp[n - 1][x]); out = []
    for k in range(n - 1, -1, -1):
        out.append(cands[j]); j = bk[k][j]
    return out[::-1]


def voice_path(ch):
    p = os.path.join(AUDIO, NAMES[ch] + ".wav"); return p if os.path.exists(p) else None


def marks(ch):
    """{'dur', 'para': {pid: (start, end)}, 'words': {pid: [(char, start, end)]}} in voice seconds, from Whisper word times."""
    import align_words
    return align_words.align(ch, NARR[ch], probe(voice_path(ch))[0])


class Cue:
    """c('S1.3') = paragraph start, c('S1.3', 'Washington orders') = the moment the phrase begins. Seconds in the chapter segment."""
    def __init__(self, ch):
        self.ch, self.mk, self.txt = ch, marks(ch), dict(NARR[ch]); self.used = []

    def __call__(self, pid, phrase=None):
        if phrase is None:
            v = self.mk["para"][pid][0]
        else:
            tx = self.txt[pid]; j = tx.find(phrase); assert j >= 0, (pid, phrase)
            v = next((a for pos, a, _ in self.mk["words"][pid] if pos >= j - 1), self.mk["para"][pid][1])
        self.used.append((pid, phrase, LEAD + v)); return LEAD + v

    def end(self, pid):
        return LEAD + self.mk["para"][pid][1]


# ================================================================== chapter plans: (start, kind, base, overlays)
CARD, ROW, FOCUS, RING, SPOT = K.CARD, K.ROW, K.FOCUS, K.RING, K.SPOT


class Timed:
    """A line of text whose times are fitted after the shot is planned (rule 8.2: fully readable for 1.5 s; rule 8.4: never two in one place)."""
    def __init__(self, t0, t1, slot, need, gap, make, text):
        self.t0, self.t1, self.slot, self.need, self.gap, self.make, self.text, self.ov = t0, t1, slot, need, gap, make, text, None
        self.said = t0

    def __call__(self, fr, t, c):
        return self.ov(fr, t, c)


def CH(t0, t1, text, y=None, x=None, size=48, serif=False, sound=None):
    return Timed(t0, t1, ("chip", y, x), 2.0, .25, lambda a, b: K.CHIP(a, b, text, y, x, size, serif, sound), text)


def fit(shots, dur, ch):
    for i, (start, _, _, ovs) in enumerate(shots):
        end = (shots[i + 1][0] if i + 1 < len(shots) else dur) - .02
        slots = {}
        for o in ovs:
            if isinstance(o, Timed):
                slots.setdefault(o.slot, []).append(o)
        for items in slots.values():
            items.sort(key=lambda o: o.t0)
            for o, nxt in zip(items, items[1:] + [None]):        # first take any free time after the line
                stop = min(end, nxt.t0 - o.gap) if nxt else end
                o.t1 = max(min(o.t1, stop), min(o.t0 + o.need, stop))
            limit = end
            for o in reversed(items):                            # then borrow from before
                o.t1 = min(o.t1, limit)
                if o.t1 - o.t0 < o.need:
                    o.t0 = o.t1 - o.need
                limit = o.t0 - o.gap
            lo = start
            for o in items:
                o.t0 = max(o.t0, lo); o.t1 = max(o.t1, min(o.t0 + o.need, end)); lo = o.t1 + o.gap
        for o in ovs:
            if isinstance(o, Timed):
                o.ov = o.make(o.t0, o.t1)
                if o.t1 - o.t0 < o.need - .05 or abs(o.t0 - o.said) > .6:
                    FITLOG.append((ch, o.text, round(o.said, 1), round(o.t0, 1), round(o.t1 - o.t0, 2)))


FITLOG = []
PB, CB, CV = K.paint_base, K.card_base, K.cover_base
fx = K.fx
BOT = H - s(95)                                            # a chip row just under picture cards
CREDIT = lambda t0, t1, text: CH(t0, t1, text, y=BOT, size=44)

def FADE_IN(d=1.2):
    def ov(fr, t, c):
        a = min(1.0, spring(t, d) * 1.02)
        return fr if a >= 1 else Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), fr, a)
    return ov


def SIDE(t0, t1, rows, cx=.70, cy=.46, sound="shimmer"):
    """A glass card beside a picture card."""
    def make(a, b):
        fx(a, sound)

        def ov(fr, t, c):
            K.lines_card(fr, life(t, a, b - .35, .55, .35), rows, cx=W * cx, cy=H * cy, pad=120); return fr
        return ov
    return Timed(t0, t1, ("side",), 2.4, .45, make, " / ".join(r[0] for r in rows))


def LIST(t0, t1, title, rows, dim=True, cy=None):
    """A glass card whose lines arrive one by one, each when it is spoken. rows: [(t, text)]."""
    fx(t0 - .4, "low")
    for tr_, _ in rows:
        fx(tr_, "tick")

    def ov(fr, t, c):
        if dim:
            fr = M.dim(fr, M.dd_of(t, t0 - .4, t1 + .15))
        p = life(t, max(t0, rows[0][0] - .6), t1, .55, .45)
        if p <= 0:
            return fr
        ft, fr_ = font("sans_bold", 44), font("serif_semi", 66); trt, trr = .12 * s(44), -.014 * s(66)
        pw = int(max([tlen(title, ft, trt)] + [tlen(x, fr_, trr) for _, x in rows]) + s(190)); ph = int(s(190 + 112 * len(rows)))
        cy_ = H / 2 if cy is None else cy; x0, y0 = (W - pw) / 2, cy_ - ph / 2

        def txt(d, w, h):
            tracked(d, (w / 2, s(104)), title, ft, trt, WARM, "m")
            for i, (tr_, text) in enumerate(rows):
                q = spring(t - tr_, .5)
                if q > .01:
                    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
                    tracked(ImageDraw.Draw(lay), (w / 2, s(216 + 112 * i) + s(18) * (1 - q)), text, fr_, trr, CREAM, "m")
                    lay.putalpha(Image.eval(lay.getchannel("A"), lambda v: int(v * min(1, q)))); d._image.alpha_composite(lay)
        glass(fr, (x0, y0, x0 + pw, y0 + ph), p, (W / 2, cy_), txt, 36)
        return fr
    return ov


RW = lambda text, size=84, g=0, col=CREAM, kind="serif_semi": (text, kind, size, col, g)
RS = lambda text, size=44, g=16: (text, "sans_demi", size, WARM, g)
RL = lambda text, g=0: (text, "sans_bold", 44, WARM, g)


def paint(t0, keys, ovs):
    return (t0, "paint", PB(keys), ovs)


def IMG_RING(fx_, fy_, r, t0, t1):
    """A ring on a full-frame picture (the picture's own camera move is read back from the base)."""
    fx(t0 + .3, "tick")

    def ov(fr, t, c):
        if c.get("to"):
            x, y = c["to"](fx_, fy_); S.ring(fr, x, y, r * c["pw"], 360 * spring(t - t0, .6), 1 - spring(t - t1, .35))
        return fr
    return ov


def COLD(t0, t1):
    """The room gets colder: light and colour sink towards blue-grey."""
    fx(t0, "wind")

    def ov(fr, t, c):
        a = max(0.0, spring(t - t0, 3.0) - spring(t - t1, .6))
        if a <= .01:
            return fr
        g = K.ImageOps.grayscale(fr.convert("RGB")); cold = K.ImageOps.colorize(g, (4, 7, 12), (176, 192, 208)); return Image.blend(fr, K.ImageEnhance.Brightness(cold).enhance(.85).convert("RGBA"), .72 * a)
    return ov


import plans                                             # noqa: E402
PLANS = plans.build(sys.modules[__name__])


_PLAN = {}


def plan(ch):
    if ch not in _PLAN:
        c = Cue(ch); mk = c.mk; dur = seg_dur(ch, mk); K.FX.clear()
        shots = PLANS[ch](c, dur); shots.sort(key=lambda x: x[0]); fit(shots, dur, ch); fxl = list(K.FX)
        for st, _, base, _ in shots:
            base.t0 = st                                   # pictures move from the moment their shot starts
        for (t0, k0, _, _), (t1, k1, _, _) in zip(shots, shots[1:]):
            fxl.append((t1 - .05, "swish"))
        top = [FADE_IN(1.2), K.FADE_OUT(dur)] if ch == 1 else ([] if ch == LAST else [K.FADE_OUT(dur)])
        _PLAN[ch] = {"shots": shots, "dur": dur, "fx": fxl, "cues": c.used, "top": top}
    return _PLAN[ch]


def seg_dur(ch, mk):
    if ch == LAST:                                           # the end screen starts with the last paragraph
        return round((LEAD + mk["para"][LASTP][0] - .25) * FPS) / FPS
    return round((LEAD + mk["dur"] + TAIL) * FPS) / FPS


# ================================================================== frames
def shot_frame(shots, i, t):
    _, _, base, ovs = shots[i]; fr, ctx = base(t)
    for ov in ovs:
        fr = ov(fr, t, ctx)
    return fr


def chapter_frame(ch, t):
    pl = plan(ch); shots = pl["shots"]; i = 0
    for j, sh in enumerate(shots):
        if sh[0] <= t:
            i = j
    fr = shot_frame(shots, i, t); st = shots[i][0]
    if i > 0 and t < st + XF:                             # the new shot materialises: slight scale-down, the old one blurs and darkens
        a = smooth((t - st) / XF); k = 1.03 - .03 * a
        if k > 1.001:
            big = fr.resize((int(W * k), int(H * k)), K.Image.BICUBIC); fr = big.crop(((big.size[0] - W) // 2, (big.size[1] - H) // 2, (big.size[0] - W) // 2 + W, (big.size[1] - H) // 2 + H))
        old = shot_frame(shots, i - 1, t).filter(K.ImageFilter.GaussianBlur(max(.1, s(18) * a)))
        old = K.ImageEnhance.Brightness(old).enhance(1 - .35 * a); fr = Image.blend(old, fr, a)
    for ov in pl["top"]:
        fr = ov(fr, t, {})
    return fr


CARD_CAM = {2: (.51, .43, .36), 3: (.40, .50, .50), 4: (.52, .62, .40), 5: (.50, .57, .36), 6: (.74, .52, .46), 7: (.24, .42, .46), 8: (.27, .56, .50), 9: (.25, .70, .42), 10: (.5, .5, .95)}


def card_frame(ch, t):
    """Chapter card over a slowly moving detail of the painting; it opens onto the chapter's first shot."""
    pl = plan(ch); first = pl["shots"][0]; tc = t - CARD_DUR
    fr = K.paint_base([(0, CARD_CAM[ch], 0)])(tc)[0] if first[1] != "paint" or t < CARD_DUR - XF else shot_frame(pl["shots"], 0, tc)
    if first[1] != "paint" and t > CARD_DUR - XF:          # glide into a map or picture that opens the chapter
        a = smooth((t - (CARD_DUR - XF)) / XF); old = fr.filter(K.ImageFilter.GaussianBlur(max(.1, s(18) * a)))
        fr = Image.blend(K.ImageEnhance.Brightness(old).enhance(1 - .35 * a), shot_frame(pl["shots"], 0, tc), a)
    fr = M.dim(fr, 1 - spring(t - (CARD_DUR - .8), .6))
    p = life(t, .15, CARD_DUR - .75, .45, .45)
    K.lines_card(fr, p, [(f"DETAIL {ch - 1}" if ch < LAST else "ONE LAST LOOK", "sans_bold", 44, WARM, 0), (TITLES[ch], "serif_semi", 96, CREAM, 26)], pad=230)
    a = smooth(t / .3)
    return fr if a >= 1 else Image.blend(Image.new("RGBA", (W, H), DARK + (255,)), fr, a)


def logo(size):
    im = Image.open(os.path.join(S.SHARED, "assets", "brand", "avatar.jpg")).convert("RGB").resize((size, size), Image.LANCZOS)
    m = S.aa((size, size), lambda d, q: d.ellipse([0, 0, size * q, size * q], fill=(255, 255, 255, 255))).getchannel("A"); out = im.convert("RGBA"); out.putalpha(m); return out


END_BOXES = [(1093, 333), (1093, 853)]                    # YouTube end-screen video slots (2560-wide frame), 854 x 480 each


def end_frame(t, ch7_dur):
    fr = K.drift_bg(t, 12); fr = Image.blend(fr, Image.new("RGBA", (W, H), DARK + (255,)), .25)
    p = life(t, .3, 9e9, .55, .45)
    if p > 0:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        tracked(d, (s(150), s(250) + s(20) * (1 - p)), "Thank you for watching", font("serif_semi", 84), -.015 * s(84), CREAM)
        for i, ln in enumerate(("Was Socrates right to stay?", "Tell us what you think.")):
            tracked(d, (s(152), s(352 + 62 * i) + s(20) * (1 - p)), ln, font("sans_demi", 46), .02 * s(46), WARM)
        lay.putalpha(K.Image.eval(lay.getchannel("A"), lambda v: int(v * min(1, p)))); fr.alpha_composite(lay)
    for i, (x, y) in enumerate(END_BOXES):
        q = life(t, .6 + .25 * i, 9e9, .55, .45)
        glass(fr, (s(x), s(y), s(x + 854), s(y + 480)), q, (s(x + 427), s(y + 480)), lambda d, w, h: None, 24, lift=s(40))
        if q > 0:
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); tracked(ImageDraw.Draw(lay), (s(x + 900), s(y + 252)), ("Watch next", "More stories")[i], font("sans_demi", 44), .02 * s(44), SUB)
            lay.putalpha(K.Image.eval(lay.getchannel("A"), lambda v: int(v * q))); fr.alpha_composite(lay)
    q = spring(t - 1.0, .55)
    if q > 0:
        lg = logo(int(s(250))); a = min(1, q); x0, y0 = s(150), s(830) + s(40) * (1 - q)
        lg.putalpha(K.Image.eval(lg.getchannel("A"), lambda v: int(v * a))); fr.alpha_composite(lg, (int(x0), int(y0)))
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        tracked(d, (x0 + s(290), y0 + s(90)), "Painting Review", font("serif_semi", 60), -.012 * s(60), CREAM)
        clicked = t >= 3.0; pop = 1 + .06 * math.sin(min(1, max(0, (t - 3.0) / .3)) * math.pi)
        label = "SUBSCRIBED" if clicked else "SUBSCRIBE"; f = font("sans_bold", 34); tw = tlen(label, f, .1 * s(34))
        bw, bh = (tw + s(90)) * pop, s(76) * pop; bx, by = x0 + s(290), y0 + s(130)
        d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=bh / 2, fill=((120, 104, 92) if clicked else ORANGE) + (255,))
        tracked(d, (bx + bw / 2, by + bh / 2 + s(12)), label, f, .1 * s(34), (255, 255, 255), "m")
        lay.putalpha(K.Image.eval(lay.getchannel("A"), lambda v: int(v * a))); fr.alpha_composite(lay)
    if t < .7:                                            # glide in from the last picture of chapter 7
        fr = Image.blend(chapter_frame(LAST, ch7_dur + t), fr, smooth(t / .7))
    return M.fade_black(fr, (END_DUR - t) / 1.5)


# ================================================================== timeline
def timeline():
    segs = []; t = 0.0
    for ch in range(1, LAST + 1):
        if ch > 1:
            segs.append({"id": f"card{ch}", "kind": "card", "ch": ch, "start": t, "dur": CARD_DUR}); t += CARD_DUR
        mk = marks(ch); d = seg_dur(ch, mk)
        segs.append({"id": f"ch{ch}", "kind": "chapter", "ch": ch, "start": t, "dur": d, "voice": voice_path(ch), "voice_at": t + LEAD, "est": mk["est"]}); t += d
    segs.append({"id": "end", "kind": "end", "start": t, "dur": END_DUR, "ch7": segs[-1]["dur"]})
    for x in segs:
        x["f0"] = round(x["start"] * FPS); x["n"] = round(x["dur"] * FPS)
    return segs


def frame_at(seg, t):
    if seg["kind"] == "card":
        return card_frame(seg["ch"], t).convert("RGB")
    if seg["kind"] == "chapter":
        return chapter_frame(seg["ch"], t).convert("RGB")
    return end_frame(t, seg["ch7"]).convert("RGB")


def fmt(x):
    return f"{int(x // 60)}:{x % 60:05.2f}"


def print_timeline():
    tl = timeline()
    for x in tl:
        print(f"{fmt(x['start'])}  {x['id']:<6} {x['dur']:6.1f}s" + ("  (estimated voice)" if x.get("est") else ""))
        if x["kind"] == "chapter":
            pl = plan(x["ch"])
            for st, kind, _, _ in pl["shots"]:
                print(f"      shot {fmt(x['start'] + st)}  {kind}")
    print("total", fmt(tl[-1]["start"] + tl[-1]["dur"]))


# ================================================================== sound effects and music
def build_sfx(tl, path):
    src = open(os.path.join(S.SM, "sfx.py"), encoding="utf-8").read(); src = src[:src.index("AMB = ")]; g = {"__file__": os.path.join(S.SM, "sfx.py")}; exec(src, g)
    R = g["R"]; total = tl[-1]["start"] + tl[-1]["dur"]; buf = array.array("f", bytes(4 * int(total * R))); ev = []
    for x in tl:
        if x["kind"] == "title":
            ev += [(x["start"] + .4, "swell"), (x["start"] + 1.2, "shimmer")]
        elif x["kind"] == "card":
            ev.append((x["start"] + .3, "swell"))
        elif x["kind"] == "chapter":
            ev += [(x["start"] + a, k) for a, k in plan(x["ch"])["fx"] if 0 <= a < x["dur"] + .5]
        else:
            ev += [(x["start"] + 1.0, "shimmer"), (x["start"] + 3.0, "tick")]
    for t0, k in ev:
        o = int(t0 * R); gn = GAIN.get(k, 1.0) * (.45 if k == "swell" and any(c["kind"] == "card" and abs(t0 - c["start"] - .3) < .01 for c in tl) else 1.0)   # card whoosh stays soft
        if any(c["kind"] == "title" and c["start"] <= t0 < c["start"] + c["dur"] for c in tl):
            gn *= .5
        for j, v in enumerate(g["make"](k)):
            if 0 <= o + j < len(buf):
                buf[o + j] += v * gn
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(R)
        w.writeframes(array.array("h", (int(max(-1.0, min(1.0, v)) * 32000) for v in buf)).tobytes())
    return ev


def lufs(path, a, d):
    r = subprocess.run([ffmpeg(), "-hide_banner", "-ss", f"{a:.2f}", "-t", f"{d:.2f}", "-i", path, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr
    v = re.findall(r"I:\s+(-?[\d.]+) LUFS", r); return float(v[-1]) if v else -70.0


def lift_windows(tl):
    """Music-only stretches: title card, chapter cards, end screen after the last words."""
    out = []
    for x in tl:
        if x["kind"] == "title":
            out.append(("title", x["start"] + .3, x["start"] + x["dur"] - .3))
        if x["kind"] == "card":
            out.append((x["id"], x["start"] - .3, x["start"] + x["dur"] + .3))
        if x["kind"] == "end":
            mk = marks(LAST); after = x["start"] + .25 + (mk["dur"] - mk["para"][LASTP][0]) + .5
            out.append(("end", after, x["start"] + x["dur"]))
    return out


def build_audio(tl, out, lifts):
    total = tl[-1]["start"] + tl[-1]["dur"]; seg_at = {x["id"]: x["start"] for x in tl}; ins, f, n = [], [], 0
    for x in tl:
        if x.get("voice"):
            d = int(x["voice_at"] * 1000); ins += ["-i", x["voice"]]; f.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={d}|{d}[v{n}]"); n += 1
    if n:
        f.append("".join(f"[v{i}]" for i in range(n)) + f"amix=inputs={n}:normalize=0,apad,atrim=0:{total:.3f}[voice]")
    else:
        f.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{total:.3f}[voice]")
    ms = []
    for j, (sid, tr, off) in enumerate(MUSIC):
        path = os.path.join(S.SHARED, "assets", "music", tr); t0 = seg_at[sid]; t1 = seg_at[MUSIC[j + 1][0]] if j + 1 < len(MUSIC) else total
        a = max(0.0, t0 - (MXF / 2 if j else 0)); L = (t1 + (MXF / 2 if j + 1 < len(MUSIC) else 0)) - a
        g = max(-10.0, min(8.0, -15.5 - S.B.track_rms(path, off, min(L, 120))))
        ins += ["-stream_loop", "-1", "-t", f"{off + L + 1:.3f}", "-i", path]; k = n + j
        fo = f",afade=t=out:st={L - MXF:.3f}:d={MXF}:curve=qsin" if j + 1 < len(MUSIC) else ""
        f.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo,atrim={off}:{off + L:.3f},asetpts=PTS-STARTPTS,volume={g:.1f}dB,"
                 f"afade=t=in:d={MXF if j else 2.5}:curve=qsin{fo},adelay={int(a * 1000)}|{int(a * 1000)}[m{j}]")
        ms.append(f"[m{j}]")
    ins += ["-i", os.path.join(WORK, "sfx.wav")]; nsfx = n + len(MUSIC)
    lift = "+".join(f"{10 ** (db / 20) - 1:.3f}*clip((t-{a:.2f})/0.6,0,1)*clip(({b:.2f}-t)/0.6,0,1)" for (nm, a, b), db in zip(lift_windows(tl), lifts) if abs(db) > .05)
    lv = f"volume='1+{lift}':eval=frame," if lift else ""
    # One output per ffmpeg run: a single graph with four outputs deadlocked at random.
    vins, mins = ins[:2 * n], ins[2 * n:-2]
    shift = lambda g: re.sub(r"^\[(\d+):a\]", lambda m: f"[{int(m.group(1)) - n}:a]", g)
    vf = [g for g in f if "[voice]" in g or re.search(r"\[v\d+\]$", g)]
    mf = [shift(g) for g in f if re.search(r"\[m\d+\]$", g)]
    mf.append("".join(ms) + f"amix=inputs={len(ms)}:normalize=0:duration=longest,apad,atrim=0:{total:.3f},{lv}afade=t=out:st={total - 2.5:.3f}:d=2.5,volume={MUSIC_VOL}[music]")
    vb, mb, db_ = (os.path.join(WORK, x) for x in ("voice_bus.wav", "music_bus.wav", "duck_bus.wav"))

    def run(inputs, graph, label, dst):
        subprocess.run([ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", *inputs, "-filter_complex", graph,
                        "-map", label, "-t", f"{total:.3f}", "-ar", "48000", "-c:a", "pcm_s16le", dst], check=True, timeout=900)

    run(vins, ";".join(vf), "[voice]", vb)
    run(mins, ";".join(mf), "[music]", mb)
    run(["-i", mb, "-i", vb], "[0:a][1:a]sidechaincompress=threshold=0.07:ratio=2:attack=60:release=900:makeup=1[duck]", "[duck]", db_)
    run(["-i", vb, "-i", db_, "-i", os.path.join(WORK, "sfx.wav")],
        "[2:a]aresample=48000,aformat=channel_layouts=stereo[fx];[0:a][1:a][fx]amix=inputs=3:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,volume=0.1dB,alimiter=limit=0.76:level=false[out]", "[out]", out)


def make_audio(tl):
    out = os.path.join(WORK, "mix.wav"); build_sfx(tl, os.path.join(WORK, "sfx.wav")); wins = lift_windows(tl); lifts = [3.0] * len(wins)
    for it in range(5):
        build_audio(tl, out, lifts); lv = [lufs(out, a + .6, b - a - 1.2) for _, a, b in wins]
        print("music-only levels (LUFS):", " ".join(f"{nm}={v:.1f}" for (nm, _, _), v in zip(wins, lv)))
        if all(-27.5 <= v <= -23.5 for v in lv) or it == 4:
            break
        lifts = [max(-6, min(14, L + (-25.5 - v))) for L, v in zip(lifts, lv)]
    mus = S.B.rms_blocks(os.path.join(WORK, "music_bus.wav"))
    print("music bus dB per 15 s:", " ".join(str(int(v)) for v in mus))
    bad = [i * 15 for i, v in enumerate(mus[:-1]) if v < -42 + 20 * math.log10(MUSIC_VOL / 0.095)]
    print("MUSIC CHECK:", "OK, no quiet gaps" if not bad else f"QUIET at {bad}")
    if any(x.get("voice") for x in tl):
        vo = S.B.rms_blocks(os.path.join(WORK, "voice_bus.wav"), 5); du = S.B.rms_blocks(os.path.join(WORK, "duck_bus.wav"), 5)
        gaps = sorted(v - d for v, d in zip(vo, du) if v > -30)
        if gaps:
            print(f"VOICE-MUSIC GAP (5 s blocks): min {gaps[0]:.1f}, median {gaps[len(gaps) // 2]:.1f}, max {gaps[-1]:.1f} dB")
    print("whole mix:", f"{lufs(out, 0, 1e5):.1f} LUFS"); return out


# ================================================================== render
def chunk_dir():
    """One folder per version of the code, so frames from an older plan are never reused."""
    import hashlib
    h = hashlib.md5(b"".join(open(os.path.join(WORK, f), "rb").read() for f in ("chapters.py", "plans.py", "diagrams.py", "kit.py", "make_video.py", "style_demo.py"))).hexdigest()[:6]
    return os.path.join(WORK, f"chunks_{W}_{h}")


def chunk(i, n, crf):
    tl = timeline(); total = tl[-1]["f0"] + tl[-1]["n"]; a, b = total * i // n, total * (i + 1) // n
    out = os.path.join(chunk_dir(), f"c{i:02d}.mp4"); part = out[:-4] + ".part.mp4"; os.makedirs(chunk_dir(), exist_ok=True)
    preset = "slow" if W >= 1920 else "medium"
    p = subprocess.Popen([ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-threads", "2", "-preset", preset, "-crf", str(crf), "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709",
                          "-colorspace", "bt709", part], stdin=subprocess.PIPE)
    for g in range(a, b):
        seg = [x for x in tl if x["f0"] <= g][-1]; p.stdin.write(frame_at(seg, (g - seg["f0"]) / FPS).tobytes())
    p.stdin.close(); p.wait()
    if p.returncode:
        raise SystemExit(f"chunk {i}: ffmpeg failed ({p.returncode})")
    os.replace(part, out); print("chunk", i, "frames", a, b, "done", flush=True)


def render(out, n):
    """n = workers running at once (2 on this Mac). Finished chunks are kept and skipped on a restart."""
    tl = timeline(); json.dump(tl, open(os.path.join(WORK, "timeline.json"), "w"), indent=1)
    crf = 17 if W >= 1920 else 23; t0 = time.time(); total = tl[-1]["f0"] + tl[-1]["n"]; nc = 48
    have = lambda i: os.path.exists(os.path.join(chunk_dir(), f"c{i:02d}.mp4"))
    todo = [i for i in range(nc) if not have(i)]; running = {}; failed = []
    print(f"{nc - len(todo)} of {nc} chunks already done, {total} frames", flush=True)
    mix = make_audio(tl)
    while todo or running:
        while todo and len(running) < n:
            i = todo.pop(0); running[i] = subprocess.Popen([sys.executable, __file__, "chunk", str(i), str(nc), str(crf), str(W)], cwd=WORK)
        time.sleep(5)
        for i, p in list(running.items()):
            if p.poll() is not None:
                del running[i]
                if p.returncode or not have(i):
                    failed.append(i)
                print(f"progress: {sum(map(have, range(nc)))}/{nc} chunks, {(time.time() - t0) / 60:.0f} min", flush=True)
    if failed:
        raise SystemExit(f"chunks failed: {failed}")
    print(f"frames done in {(time.time() - t0) / 60:.1f} min")
    lst = os.path.join(chunk_dir(), "list.txt")
    with open(lst, "w") as fh:
        for i in range(nc):
            fh.write("file '" + os.path.join(chunk_dir(), f"c{i:02d}.mp4").replace("'", "'\\''") + "'\n")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.run([ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", mix, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", out], check=True)
    print("wrote", out)


if __name__ == "__main__":
    cmd = ARGS[0] if ARGS else ""
    if cmd == "timeline":
        print_timeline()
    elif cmd == "still":
        tl = timeline(); seg = next(x for x in tl if x["id"] == ARGS[1]); frame_at(seg, float(ARGS[2])).save(ARGS[3], quality=90); print("wrote", ARGS[3])
    elif cmd == "chunk":
        chunk(int(ARGS[1]), int(ARGS[2]), int(ARGS[3]))
    elif cmd == "render":
        render(ARGS[1], int(ARGS[2]))
