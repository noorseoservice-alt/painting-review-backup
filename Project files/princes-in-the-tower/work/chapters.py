"""The Princes in the Tower: cold open, title, chapters 1-11, chapter cards, end screen, timeline, sound, music and the parallel render.

    python chapters.py timeline [W]              print every segment and cue (timestamp check, rule 11.6)
    python chapters.py still SEG T OUT [W]       one frame (SEG = ch0, title, card3, ch3, end)
    python chapters.py render OUT N W            full video: audio mix + N parallel workers + concat (W must be last)
    python chapters.py chunk I N CRF W           (one worker)
Shots start on phrases in the narration, timed from Whisper word times of the real voice (marin)."""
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
NAMES = {i: f"{i:02d}" for i in range(12)}
TITLES = {1: "The Room", 2: "A King Dies Too Soon", 3: "The Uncle", 4: "The Last Sightings", 5: "The Boys He Never Showed", 6: "The Story Everyone Knows",
          7: "Who Had the Chance?", 8: "The Boys Who Came Back", 9: "What the New Papers Show", 10: "The Bones", 11: "In Front of the Door"}
CARD_DUR, TITLE_DUR, END_DUR, LEAD, TAIL, XF = 4.0, 6.5, 20.0, 0.5, 1.0, 0.5
MUSIC = [('ch0', 'False Vacuum Decay - Density & Time.mp3', 10), ('card1', 'Frame-Dragging - Density & Time.mp3', 10), ('card2', 'LEVEL - Density & Time.mp3', 0), ('card3', 'Rapid Unscheduled Disassembly - Density & Time.mp3', 60), ('card4', 'AETHER - Density & Time.mp3', 20), ('card5', 'Red Shift - Density & Time.mp3', 60), ('card6', 'EBB - Density & Time.mp3', 75), ('card7', 'Laniakea - Density & Time.mp3', 50), ('card8', 'Frame-Dragging - Density & Time.mp3', 90), ('card9', 'LEVEL - Density & Time.mp3', 80), ('card10', 'AETHER - Density & Time.mp3', 70), ('card11', 'False Vacuum Decay - Density & Time.mp3', 90)]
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
fx, DOOR = K.fx, D.DOOR
BOT = H - s(95)                                            # a chip row just under picture cards
CREDIT = lambda t0, t1, text: CH(t0, t1, text, y=BOT, size=44)

# points in the painting (fractions of width, height)
FAIR, BROWNB, FACES, BOOK = (.672, .245), (.598, .318), (.638, .285), (.665, .455)
GARTER, LETTER, DOG, LIGHT, PILLOW, CLOTHES = (.695, .573), (.782, .731), (.122, .825), (.055, .70), (.80, .565), (.60, .50)
WIDE = (.5, .50, 1.0)
P = lambda xy, w: (xy[0], xy[1], w)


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


def SCALE(t0, t1):
    fx(t0, "low"); fx(t0 + .7, "tick"); fx(t0 + 1.7, "tick"); fx(t0 + 2.8, "shimmer")

    def ov(fr, t, c):
        return M.scale_scene(fr, t, t0, t1, off=(2.4, .7, 1.5))
    return ov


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


def BARS(t0, t1):
    """Soft shadows of window bars close over the picture (our effect, labelled)."""
    fx(t0, "low"); fx(t0 + 1.2, "wind")

    def ov(fr, t, c):
        a = max(0.0, spring(t - t0, 2.2) - spring(t - t1, .8))
        if a <= .01:
            return fr
        lay = Image.new("RGBA", (W // 4, H // 4), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for i in range(9):
            x = (i + .5) * W / 36 + s(26) * (t - t0) / 4 - W / 80
            d.rectangle([x - s(34) / 4, 0, x + s(34) / 4, H // 4], fill=(6, 3, 1, int(175 * a)))
        d.rectangle([0, H / 4 * .30, W // 4, H / 4 * .30 + s(46) / 4], fill=(6, 3, 1, int(175 * a)))
        lay = lay.filter(K.ImageFilter.GaussianBlur(max(1, s(18) / 4))).resize((W, H), Image.BICUBIC)
        fr = fr.copy(); fr.alpha_composite(lay); K.tag(fr, "OUR EFFECT", a); return fr
    return ov


RW = lambda text, size=84, g=0, col=CREAM, kind="serif_semi": (text, kind, size, col, g)
RS = lambda text, size=44, g=16: (text, "sans_demi", size, WARM, g)
RL = lambda text, g=0: (text, "sans_bold", 44, WARM, g)


def paint(t0, keys, ovs):
    return (t0, "paint", PB(keys), ovs)


def plan0(c, dur):
    """Cold open."""
    bk, dg, dr = c("S0.1", "An open book"), c("S0.1", "A small dog"), c("S0.1", "toward a door")
    s2, kg, nc, yr, nb = c("S0.2"), c("S0.2", "King of England"), c("S0.2", "He would never"), c("S0.2", "after the summer"), c("S0.2", "neither boy")
    sh = [paint(0, [(0, P(FACES, .42), 0), (bk - .15, P(BOOK, .30), .8), (dg - .15, P(DOG, .34), .8), (dr, (.16, .70, .46), 1.6), (s2 - .5, P(FACES, .50), 1.1), (nc, P(FACES, .40), 4.0)], [
        CH(kg, nc - .2, "Already King of England", serif=True, size=62), CH(nc, yr - .3, "He would never be crowned", serif=True, size=62),
        FOCUS(nb, c("S0.3") - .5, "1483", "Neither boy was seen again with certainty", 180)])]
    dl, th, nk, nw, na, li = c("S0.3", "Paul Delaroche"), c("S0.3", "more than three"), c("S0.3", "no killer"), c("S0.3", "no weapon"), c("S0.3", "no answer"), c("S0.3", "Only a thin")
    sh.append((c("S0.3") - .3, "img", CB("delaroche", li - c("S0.3") + 3, .5, .80, 3), [
        CH(dl, th - .2, "Paul Delaroche, 1830", y=BOT, serif=True, size=56), CH(th, nk - .3, "Imagined more than 300 years later", y=BOT),
        ROW([(nk, "No killer"), (nw, "No weapon"), (na, "No answer")], li + 1.5, y=BOT, size=52)]))
    s4, dc, two = c("S0.4"), c("S0.4", "But documents"), c("S0.4", "two completely")
    sh.append(paint(li + 1.6, [(li + 1.6, (.30, .62, .75), 0), (li + 1.9, (.16, .70, .42), 2.2), (s4 + .5, (.35, .55, .8), 3.0)], [
        DOOR(li + 1.7, s4 - .2, LIGHT, .72), CH(li + 1.8, s4 - .3, "Only a thin line of light"), CH(s4 + .3, dc - .3, "Most people were sure they knew what came through"),
        CARD(dc, c("S0.5") - .4, [RL("IN THE LAST FEW YEARS"), RW("New documents have been used", 72, 26), RW("to argue two opposite things", 72, 8)])]))
    s5, orr = c("S0.5"), c("S0.5", "Or did history")
    sh.append(paint(s5 - .3, [(s5 - .3, (.5, .45, .85), 0), (s5 + .2, P(FACES, .42), 3.0), (orr, (.50, .52, 1.0), 2.4)], [
        CH(s5, orr - .2, "Did someone come for these boys?", serif=True, size=64), CH(orr, dur + 1, "Or did history get their story wrong?", serif=True, size=64)]))
    return sh


def plan1(c, dur):
    """The room."""
    lv, big, sp, cald = c("S1.1", "hangs in the Louvre"), c("S1.1", "It is large"), c("S1.1", "so the boys"), c("S1.1", "It is usually")
    sh = [paint(0, [(0, (.5, .47, 1.0), 0)], [CH(lv, big - .3, "The Louvre, Paris"), SCALE(big, cald - .5), CH(cald, c("S1.2") - .3, "Usually called “The Children of Edward”", serif=True, size=58)])]
    s2, jg, met = c("S1.2"), c("S1.2", "if you watched"), c("S1.2", "you have met")
    sh.append(paint(s2 - .3, [(s2 - .3, (.5, .47, 1.0), 0), (s2, P(FACES, .62), 3.0)], [FOCUS(s2 + .15, jg - .3, "1830", "Painted by Paul Delaroche", 180)]))
    sh.append((jg - .25, "img", CB("delaroche_jane", c("S1.3") - jg + 1, .5, .78, 5), [
        CREDIT(jg, c("S1.3") - .3, "Paul Delaroche, The Execution of Lady Jane Grey, 1833 (National Gallery, London)"),
        CH(met, c("S1.3") - .3, "You have met him before", y=s(120), serif=True, size=54)]))
    s3, s4, pale, wh, eye, blk, mo, fa = c("S1.3"), c("S1.4"), c("S1.4", "They are pale"), c("S1.4", "behind them"), c("S1.4", "so your eye"), c("S1.4", "Their black"), c("S1.4", "It may suggest"), c("S1.4", "Their father")
    sh.append(paint(s3 - .3, [(s3 - .3, WIDE, 0), (s4 - .2, P(FACES, .46), 1.6)], [
        CH(s3, s4 - .3, "Notice where your eye goes", serif=True, size=64),
        RING(FACES, .07, s4 + .2, wh - .3, "Pale faces", "left"), RING(PILLOW, .06, wh, blk - .3, "White sheets and pillows", "left")]))
    sh.append(paint(blk - .35, [(blk - .35, P(FACES, .46), 0), (blk, P(CLOTHES, .55), 1.8), (fa, P(FACES, .50), 3.0)], [
        SPOT((.64, .50), blk, mo - .2, .55), CH(blk + .2, mo - .2, "Their black clothes make one dark shape"), CH(mo, fa - .2, "It may suggest mourning"), CH(fa, c("S1.5") - .3, "Their father has just died")]))
    s5, out, gar, gname, low, words = c("S1.5"), c("S1.5", "and looks out"), c("S1.5", "Around one leg"), c("S1.5", "the Garter"), c("S1.5", "Low on the"), c("S1.5", "you can make out")
    sh.append(paint(s5 - .3, [(s5 - .3, P(FACES, .50), 0), (s5, P(FAIR, .30), 1.4), (gar - .1, P(GARTER, .26), 1.3), (low - .1, P(LETTER, .28), 1.3)], [
        CH(s5 + .4, out - .2, "He rests his head against his brother"), CH(out, gar - .5, "He looks out toward us"),
        RING(GARTER, .026, gar + .3, low - .5, "The Garter", "left"), CH(gname, low - .5, "England's highest order of knighthood"),
        RING(LETTER, .05, words, c("S1.6") - .5, "“King Edward”", "left"), CH(low + .3, c("S1.6") - .5, "Thin gold lettering, low on the bed")]))
    s6, hn, turned = c("S1.6"), c("S1.6", "His hands"), c("S1.6", "But his face")
    sh.append(paint(s6 - .3, [(s6 - .3, P(LETTER, .28), 0), (s6, P(BROWNB, .32), 1.3), (hn, P(BOOK, .25), 1.2), (turned, (.585, .33, .34), 1.2)], [
        CH(s6 + .5, hn - .2, "The other boy is doing something different"), CH(hn + .2, turned - .2, "His hands are still on a prayer book"),
        CH(turned, c("S1.7") - .2, "But his face has turned to the left")]))
    s7, down, same = c("S1.7"), c("S1.7", "Down in the"), c("S1.7", "It is looking")
    sh.append(paint(s7 - .2, [(s7 - .2, (.585, .33, .34), 0), (s7 + .2, (.40, .55, .75), 1.0), (down, P(DOG, .34), 1.4)], [
        CH(s7, down - .2, "Follow his eyes", serif=True, size=64), RING(DOG, .075, down + .8, c("S1.8") - .4, "A small dog", "right"),
        CH(same, c("S1.8") - .3, "Looking the same way")]))
    s8, li, door = c("S1.8"), c("S1.8", "there is light"), c("S1.8", "where a door")
    sh.append(paint(s8 - .3, [(s8 - .3, P(DOG, .34), 0), (li - .3, (.14, .70, .40), 1.6)], [
        DOOR(li - .2, c("S1.9") - .2, LIGHT, .70), CH(li, c("S1.9") - .3, "Light along the floor, where a door must be")]))
    s9, tow, imag, betw, noth, other = c("S1.9"), c("S1.9", "toward the darkness"), c("S1.9", "inviting us"), c("S1.9", "Between the dog"), c("S1.9", "with nothing"), c("S1.9", "And what is")
    sh.append(paint(s9 - .3, [(s9 - .3, (.14, .70, .40), 0), (s9, (.55, .42, .80), 1.8), (tow - .6, (.28, .58, .75), 3.5), (betw, (.16, .58, .44), 2.0), (other, (.20, .66, .55), 4.0)], [
        CH(s9 + .3, imag - .2, "From the children, toward the darkness"), CH(imag, betw - .3, "What is waiting beyond the door?"),
        CH(betw + .2, noth - .2, "Between the dog and the bed"), CH(noth, other - .2, "A shadow with nothing in it"), CH(other, c("S1.10") - .3, "What is on the other side, he will not show")]))
    s10, lis = c("S1.10"), c("S1.10", "But this one")
    sh.append(paint(s10 - .3, [(s10 - .3, (.20, .66, .55), 0), (s10, P(DOG, .42), 3.0), (lis, (.45, .52, .95), 2.5)], [
        CARD(s10, lis - .15, [RW("A painting cannot make a noise.", 80)], dim=False), CARD(lis, c("S1.11") - .35, [RW("But this one makes you listen.", 80)], dim=False)]))
    s11, moved = c("S1.11"), c("S1.11", "people found")
    sh.append((s11 - .3, "img", CB("delaroche", c("S1.12") - s11 + 1, .5, .80, 7), [
        CH(s11, moved - .2, "Paris Salon, 1831", y=BOT, serif=True, size=56), CH(moved, c("S1.12") - .3, "People found it deeply moving", y=BOT)]))
    s12, fr_, old, say = c("S1.12"), c("S1.12", "In eighteen thirty"), c("S1.12", "and gave the crown"), c("S1.12", "We cannot say")
    sh.append((s12 - .3, "img", CB("liberty_delacroix", dur - s12 + 1, .5, .80, 9), [
        CREDIT(s12 + .2, dur + 1, "Eugène Delacroix, Liberty Leading the People, 1830 (Louvre)"),
        CH(s12 + .4, fr_ - .2, "It may also have touched a nerve", y=s(120), serif=True, size=56),
        CARD(fr_, say - .3, [RL("FRANCE, 1830"), RW("A child heir is passed over", 76, 26), RW("An older relative takes the crown", 76, 8)]),
        CH(say, dur + 1, "We cannot say Delaroche had this in mind", y=s(120))]))
    return sh


def plan2(c, dur):
    """A king dies too soon."""
    died, forty, left, elder, young = c("S2.1", "King Edward the Fourth"), c("S2.1", "He was only"), c("S2.1", "He left"), c("S2.1", "The elder"), c("S2.1", "The younger")
    sh = [(0, "img", CB("edward_iv_rc", left + 1, .31, .80, 11), [
        CREDIT(.5, left - .3, "Edward IV, British School, 16th century, painted after his death (Royal Collection)"),
        SIDE(.6, died - .2, [RW("April 1483", 110)]), SIDE(died, forty - .2, [RW("Edward IV dies", 92), RS("after a short illness")]), SIDE(forty, left - .3, [RW("He was only 40", 92)])])]
    s2, gov, s3, fam, stand, rich, prot, named = c("S2.2"), c("S2.2", "But the young"), c("S2.3"), c("S2.3", "had a large"), c("S2.3", "Standing against"), c("S2.3", "Richard, Duke"), c("S2.3", "according to"), c("S2.3", "had named")
    ap = {"e4": left - .2, "ey": left + .2, "e5": elder, "ry": young, "ew": s3 + .3, "r3": rich - .3}
    sh.append((left - .3, "dia", D.tree_base(ap, names={"e5": [(s2 + 1.2, "Edward V")]}, lines={"e5": [(s2 + 1.2, "King at 12")], "r3": [(prot, "Protector")]}, hot=("e5",), t_hot=s2 + 1.2), [
        CH(left + .3, elder - .2, "Daughters, and two sons"), CH(s2 + 1.0, gov - .2, "At twelve, the elder boy was now King Edward V"),
        CH(gov, s3 - .2, "But he could not govern alone"), CH(fam, stand - .2, "The queen's family: large, ambitious, resented"),
        CH(stand, prot - .2, "Against them: the boys' uncle, a proven soldier"), CH(prot, dur + 1, "Named Protector, according to one chronicle")]))
    return sh


def plan3(c, dur):
    """The uncle."""
    trav, met, dined, arr, took, plot = c("S3.1", "was traveling"), c("S3.1", "Their uncle met"), c("S3.1", "and dined"), c("S3.1", "he had him arrested"), c("S3.1", "and took charge"), c("S3.1", "He said he")
    n = {"q": (.22, .26, "The queen's brother", "travels with the boy", trav + .6), "r": (.78, .26, "Richard", "the other uncle", met), "k": (.50, .66, "The young king", "on the road to London", .3)}
    sh = [(0, "dia", D.nodes_base(n, [("q", "k", trav + 1.0, None, False), ("r", "q", dined, "a friendly dinner", True), ("r", "k", took, "takes charge", False)]), [
        CH(arr, took - .3, "Next morning: the queen's brother is arrested", y=BOT - s(40)), CH(plot, c("S3.2") - .3, "To protect the king from a plot, he said", y=BOT - s(40))])]
    s2, ch_ = c("S3.2"), c("S3.2", "where church")
    sh.append((s2 - .3, "img", CB("elizabeth_woodville", c("S3.3") - s2 + 1, .31, .80, 13), [
        CREDIT(s2, c("S3.3") - .3, "Elizabeth Woodville, British School, 16th century (Royal Collection)"),
        SIDE(s2 + .3, ch_ - .2, [RW("Sanctuary", 110), RS("Westminster Abbey, with her younger son and daughters")], cx=.69),
        SIDE(ch_, c("S3.3") - .3, [RW("Church custom", 86), RW("protected them", 86, 8)])]))
    s3, sinis, pal, crown = c("S3.3"), c("S3.3", "That sounds"), c("S3.3", "The Tower was"), c("S3.3", "kings often")
    s4, s5, has, exe = c("S3.4"), c("S3.5"), c("S3.5", "Lord Hastings"), c("S3.5", "Hastings was executed")
    sh.append((s3 - .3, "img", CV("hollar_tower", (.42, .52, .80), (.55, .50, .98), s5 - s3, 0), [
        CREDIT(s3 + .2, s4 - .5, "The Tower of London, etching by Wenceslaus Hollar, 17th century"),
        CH(s3 + .2, sinis - .2, "May: the young king moves to the Tower", y=s(120)), CH(sinis, pal - .2, "Sinister today. Not then.", y=s(120)),
        CH(pal, crown - .2, "The Tower was a royal palace", y=s(120)), CH(crown, s4 - .5, "Kings often stayed there before a coronation", y=s(120)),
        FOCUS(s4, s5 - .35, "June 1483", "Everything changes", 160)]))
    s6, armed, pers, nine, both = c("S3.6"), c("S3.6", "with armed men"), c("S3.6", "persuaded the queen"), c("S3.6", "The nine-year-old"), c("S3.6", "Now their uncle")
    sh.append((s5 - .3, "img", CB("richard_iii_c", s6 - s5 + 1, .31, .80, 15), [
        CREDIT(s5, s6 - .3, "Richard III, painted after his lifetime, about 1520 (Society of Antiquaries of London)"),
        SIDE(s5 + .3, has - .2, [RW("A council", 100), RS("in the Tower")], cx=.69), SIDE(has, exe - .2, [RW("Lord Hastings", 100), RS("loyal friend of the dead king: accused of treason")], cx=.69),
        SIDE(exe, s6 - .3, [RW("Executed", 120), RS("the same day, without a trial")], cx=.69, sound="boom")]))
    n2 = {"w": (.22, .45, "Sanctuary", "Westminster Abbey", s6 + .2), "t": (.78, .45, "The Tower", "his brother is there", s6 + .8)}
    sh.append((s6 - .3, "dia", D.nodes_base(n2, [("w", "t", nine, "the younger boy, 9", False)]), [
        CH(s6 + .3, armed - .2, "Three days later", y=BOT), CH(armed, pers - .2, "Armed men around the sanctuary", y=BOT), CH(pers, nine - .2, "The Archbishop of Canterbury persuades the queen", y=BOT),
        ]))
    sh.append(paint(both - .35, [(both - .35, (.5, .5, 1.0), 0), (both, P(FACES, .50), 3.0)], [CARD(both, c("S3.7") - .35, [RW("Now their uncle had them both.", 88)])]))
    s7, prom, bef, inval, illeg = c("S3.7"), c("S3.7", "had already promised"), c("S3.7", "before he married"), c("S3.7", "So the marriage"), c("S3.7", "the children were")
    n3 = {"o": (.23, .22, "Another woman", "an earlier promise?", prom), "e": (.50, .48, "Edward IV", "their father", s7 + .3), "m": (.77, .22, "Elizabeth", "their mother", bef), "b": (.50, .76, "The two boys", "declared illegitimate", illeg)}
    sh.append((s7 - .3, "dia", D.nodes_base(n3, [("e", "o", prom + .3, "promised first", True), ("e", "m", inval, "not valid", True), ("e", "b", illeg, None, False)]), [
        CH(s7 + .5, c("S3.7", "neither boy") - .2, "Within a week, a preacher speaks to Londoners", y=BOT), CH(c("S3.7", "neither boy"), prom - .3, "“Neither boy has a right to the throne”", y=BOT, serif=True, size=56)]))
    s8, think, susp, work, july = c("S3.8"), c("S3.8", "Some historians"), c("S3.8", "Many suspect"), c("S3.8", "Either way"), c("S3.8", "On the sixth")
    sh.append((s8 - .8, "img", CB("richard_iii_c", c("S3.9") - s8 + 1, .31, .80, 17), [
        CREDIT(s8, c("S3.9") - .3, "Richard III, about 1520 (Society of Antiquaries of London)"),
        SIDE(think, susp - .2, [RW("Some historians:", 76), RS("it cannot be ruled out")], cx=.69),
        SIDE(susp, work - .2, [RW("Many suspect:", 76), RS("it appeared because he needed it")], cx=.69), SIDE(work, july - .2, [RW("It worked", 110)], cx=.69),
        SIDE(july, c("S3.9") - .3, [RW("6 July 1483", 110), RS("Crowned King Richard III")], cx=.69, sound="boom")]))
    s9 = c("S3.9")
    sh.append(paint(s9 - .3, [(s9 - .3, (.45, .55, .9), 0), (s9 - .2, P(FACES, .40), 3.0)], [CH(s9, dur + 1, "And the two boys were still in the Tower", serif=True, size=60)]))
    return sh


def plan4(c, dur):
    """The last sightings."""
    wrote, rich, tud, lost, lille = c("S4.1", "He wrote"), c("S4.1", "while Richard"), c("S4.1", "long before"), c("S4.1", "Then it vanished"), c("S4.1", "until it turned")
    sh = [paint(0, [(0, (.55, .45, .9), 0), (.3, P(FACES, .55), 5.0)], [
        CARD(.6, wrote - .35, [RL("AN ITALIAN VISITOR"), RW("Dominic Mancini", 100, 26), RS("in England that summer", 46, 24)])])]
    TK = [(v, str(v) if v in (1500, 1600, 1700, 1800, 1900) else None, v % 100 == 0) for v in range(1500, 1901, 50)]
    sh.append((wrote - .3, "dia", D.tl_base(1440, 1980, TK, [(wrote + .4, 1483, "1483", "Mancini writes his report", 0, "l"), (lille + .4, 1934, "1930s", "Found in a library in Lille", 0, "r")], [(lost + .4, 1483, 1934, "Vanished for centuries", 0)]), [
        CH(rich, tud - .2, "While Richard is on the throne", y=s(150)), CH(tud, lost - .2, "Long before the Tudors could shape the story", y=s(150))]))
    s2, rare, stop = c("S4.2"), c("S4.2", "Day by day"), c("S4.2", "until they stopped")
    sh.append(paint(s2 - .3, [(s2 - .3, (.55, .45, .9), 0), (s2, P(FACES, .62), 3.0), (stop, (.55, .42, .80), 3.0)], [
        BARS(rare - .4, c("S4.3") - .4), K.DESAT(stop, c("S4.3") - .3, .7),
        CH(s2 + .3, rare - .2, "Taken into the inner rooms of the Tower"), CH(rare, stop - .2, "Seen more and more rarely, behind bars and windows"), CH(stop, c("S4.3") - .4, "Until they stopped appearing at all")]))
    s3, vic, pen, near = c("S4.3"), c("S4.3", "was like a victim"), c("S4.3", "He confessed"), c("S4.3", "because he believed")
    sh.append(paint(s3 - .3, [(s3 - .3, (.55, .42, .80), 0), (s3, P(BROWNB, .50), 3.0), (pen, P(BOOK, .42), 4.0)], [
        CH(s3 + .3, vic - .6, "A doctor who attended the young king"),
        CARD(vic, pen - .25, [RL("THE DOCTOR, AS MANCINI REPORTS IT"), RW("“like a victim prepared", 84, 26), RW("for sacrifice”", 84, 8)]),
        CH(pen, near - .2, "He confessed and did penance every day"), CH(near, c("S4.4") - .3, "He believed that death was near")]))
    s4, cannot, lost2, yet, wait = c("S4.4"), c("S4.4", "Delaroche could"), c("S4.4", "Mancini's report"), c("S4.4", "Yet he painted"), c("S4.4", "who seem to")
    sh.append(paint(s4 - .3, [(s4 - .3, P(BOOK, .42), 0), (s4, P(BOOK, .26), 1.4), (wait - .3, P(FACES, .45), 2.0)], [
        RING(BOOK, .055, s4 + .8, cannot - .2, "The prayer book", "left"), CH(cannot, lost2 - .2, "Delaroche could not have read these words"),
        CH(lost2, yet - .2, "Mancini's report was still lost"), CH(yet, c("S4.5") - .3, "Yet: a prayer book, and children who seem to wait")]))
    s5, notd, tells, afraid, noend = c("S4.5"), c("S4.5", "He says that"), c("S4.5", "His report tells"), c("S4.5", "and that the young"), c("S4.5", "It does not tell")
    sh.append((s5 - .3, "dia", D.doc_base("Mancini's report", "written in 1483", s5 + .2, tells, ["The boys were being shut away;", "the young king was afraid"], noend, ["How their story ended"]), [
        CH(notd, tells - .2, "He could not discover whether, or how", y=H - s(72), x=s(630))]))
    s6, app, fun, clo = c("S4.6"), c("S4.6", "No public"), c("S4.6", "No funeral"), c("S4.6", "The door closes")
    sh.append(paint(s6 - .3, [(s6 - .3, (.55, .45, .9), 0), (s6, P(FACES, .55), 3.0), (clo - .5, (.14, .68, .44), 1.8)], [
        CH(s6 + .2, app - .2, "After that summer: no certain sighting"), ROW([(app, "No public appearance"), (fun, "No funeral")], clo + 1.0, y=s(130), size=52),
        DOOR(clo - .4, dur + 2, LIGHT, .75), CH(clo + 1.2, dur + 1, "The door closes", serif=True, size=66)]))
    return sh


def plan5(c, dur):
    """The boys he never showed."""
    reb, rest, hen, why, chron, nob = c("S5.1", "rebellion broke"), c("S5.1", "Some rebels"), c("S5.1", "Then they backed"), c("S5.1", "Why, unless"), c("S5.1", "One chronicle"), c("S5.1", "though no one")
    sh = [(0, "img", CB("henry_vii_1505_c", why + 1, .31, .80, 19), [
        CREDIT(.5, why - .3, "Henry VII, painted in 1505 (National Portrait Gallery, London)"),
        SIDE(reb, rest - .2, [RW("Autumn 1483", 100), RS("rebellion in the south")], cx=.69), SIDE(rest, hen - .2, [RW("First:", 80), RS("restore the young king")], cx=.69),
        SIDE(hen, why - .3, [RW("Then: back", 80), RW("Henry Tudor", 100, 10), RS("living in exile")], cx=.69)])]
    sh.append(paint(why - .3, [(why - .3, (.45, .55, .9), 0), (why, P(FACES, .42), 3.0), (chron, (.55, .42, .8), 3.0)], [
        CH(why, chron - .3, "Why, unless they believed the boys were gone?", serif=True, size=58),
        CARD(chron, c("S5.2") - .35, [RL("ONE CHRONICLE"), RW("A rumor: Edward's sons had died", 72, 26), RW("a violent death", 72, 8), RS("though no one knew how", 46, 24)])]))
    s2, ally, caught = c("S5.2"), c("S5.2", "had been the"), c("S5.2", "He was caught")
    n = {"r": (.25, .45, "Richard III", "the new king", s2 + .3), "b": (.74, .45, "Duke of Buckingham", "leads the revolt", s2 + .9)}
    sh.append((s2 - .3, "dia", D.nodes_base(n, [("b", "r", ally, "once his closest ally", True)]), [
        CH(s2 + .2, ally - .2, "The revolt failed", y=BOT), CH(caught, c("S5.3") - .3, "Buckingham was caught and beheaded", y=BOT)]))
    s3, alive = c("S5.3"), c("S5.3", "Richard was still")
    sh.append(paint(s3 - .3, [(s3 - .3, (.55, .45, .9), 0), (s3, (.5, .52, 1.0), 4.0)], [
        FOCUS(s3 + .4, alive - .2, "January 1484", "France's Chancellor speaks of the children as killed", 150), CH(alive, c("S5.4") - .3, "Richard was still alive")]))
    s4, live, never, sil, proof = c("S5.4"), c("S5.4", "If the boys"), c("S5.4", "As far as"), c("S5.4", "That silence"), c("S5.4", "It is still")
    sh.append((s4 - .3, "img", CB("richard_iii_c", c("S5.5") - s4 + 1, .31, .80, 21), [
        CREDIT(s4, c("S5.5") - .3, "Richard III, about 1520 (Society of Antiquaries of London)"),
        SIDE(s4 + .2, live - .2, [RW("He could have", 80), RW("answered the rumors", 80, 8)], cx=.69), SIDE(live, never - .2, [RW("Show the boys", 92), RS("where people could see them")], cx=.69),
        SIDE(never, sil - .2, [RW("He never did", 100), RS("as far as we know")], cx=.69), SIDE(sil, proof - .2, [RW("A heavy silence", 92)], cx=.69), SIDE(proof, c("S5.5") - .3, [RW("Still not proof", 92), RS("of murder")], cx=.69)]))
    s5, left, swore, inno, dont = c("S5.5"), c("S5.5", "the boys' mother"), c("S5.5", "after he swore"), c("S5.5", "That does not"), c("S5.5", "We do not")
    sh.append((s5 - .3, "img", CB("elizabeth_woodville", c("S5.6") - s5 + 1, .31, .80, 23), [
        CREDIT(s5, c("S5.6") - .3, "Elizabeth Woodville, British School, 16th century (Royal Collection)"),
        SIDE(s5 + .2, left - .2, [RW("A puzzle on", 80), RW("the other side", 80, 8)], cx=.69), SIDE(left, swore - .2, [RW("March 1484", 100), RS("she leaves sanctuary with her daughters")], cx=.69),
        SIDE(swore, inno - .2, [RW("He swore publicly", 80), RS("they would not be harmed")], cx=.69), SIDE(inno, dont - .2, [RW("Not proof", 92), RS("that he was innocent")], cx=.69),
        SIDE(dont, c("S5.6") - .3, [RW("What did she believe?", 76), RW("What choice did she have?", 76, 14)], cx=.69)]))
    s6, died, hk, mar = c("S5.6"), c("S5.6", "Richard was killed"), c("S5.6", "Henry Tudor became"), c("S5.6", "and married")
    ap = {"e4": s6 - .2, "ew": s6, "r3": s6 + .2, "e5": s6 + .4, "ry": s6 + .6, "ey": s6 + .8, "h7": mar - .2}
    sh.append((s6 - .3, "dia", D.tree_base(ap, names={"e5": [(s6 - 1, "Edward V")]}, lines={"e5": [(s6 - 1, "Not seen since 1483")], "ry": [(s6 - 1, "Not seen since 1483")], "r3": [(died, "Killed, 1485")]}, gone=("r3",), t_gone=died + .2), [
        CH(s6 + .3, died - .2, "August 1485", x=s(1700), y=H - s(230)), CH(died, hk - .2, "Richard is killed at Bosworth", x=s(1700), y=H - s(230)),
        CH(hk, c("S5.7") - .3, "Henry VII marries the boys' eldest sister", x=s(1700), y=H - s(230))]))
    s7, acc, inf, nam, bod, fun = c("S5.7"), c("S5.7", "He accused"), c("S5.7", "of shedding"), c("S5.7", "did not name"), c("S5.7", "produce their"), c("S5.7", "or give them")
    sh.append((s7 - .3, "img", CV("hollar_tower", (.55, .48, .95), (.40, .52, .75), c("S5.8") - s7, 0), [
        CREDIT(s7 + .2, c("S5.8") - .3, "The Tower of London, etching by Wenceslaus Hollar, 17th century"),
        CH(s7 + .2, acc - .2, "Now the Tower belonged to Henry", y=s(120)),
        CARD(acc, nam - .25, [RL("HENRY'S ACCUSATION, IN ONE VAGUE PHRASE"), RW("shedding the blood of infants", 80, 26)]),
        ROW([(nam, "No names"), (bod, "No bodies"), (fun, "No funeral")], c("S5.8") - .3, y=s(130), size=54)]))
    s8, line_, obj, come = c("S5.8"), c("S5.8", "a line in an"), c("S5.8", "an object"), c("S5.8", "We will come")
    sh.append(paint(s8 - .3, [(s8 - .3, (.55, .45, .9), 0), (s8, (.66, .45, .55), 5.0)], [
        CARD(s8 + .2, obj - .2, [RL("MORE THAN FIVE CENTURIES LATER"), RW("One line in an old will", 84, 26)]),
        CARD(obj, dur + 1, [RL("IT ADDS"), RW("an object", 110, 26)])]))
    return sh


def plan6(c, dur):
    """The story everyone knows."""
    more, law, chan, door = c("S6.1", "Sir Thomas More"), c("S6.1", "More was a"), c("S6.1", "who would later"), c("S6.1", "And in his")
    sh = [(0, "img", CB("more", door + 1, .31, .80, 25), [
        CREDIT(.5, door - .3, "Hans Holbein the Younger, Sir Thomas More, 1527 (The Frick Collection)"),
        SIDE(.6, more - .1, [RW("About 30 years", 90), RS("after the boys vanished")], cx=.69),
        SIDE(more, law - .2, [RW("Sir Thomas More", 90), RS("begins a history of Richard III")], cx=.69), SIDE(law, chan - .2, [RW("A brilliant lawyer", 86)], cx=.69),
        SIDE(chan, door - .3, [RW("Later:", 70), RW("Lord Chancellor", 90, 10), RS("of England")], cx=.69)])]
    sh.append(paint(door - .3, [(door - .3, (.40, .55, .9), 0), (door, (.15, .68, .44), 2.0)], [
        DOOR(door - .2, c("S6.2") - .2, LIGHT, .75), CH(door, c("S6.2") - .3, "In his telling, the door opens at midnight", serif=True, size=60)]))
    s2, want, tyr, night, two, smo = c("S6.2"), c("S6.2", "wanted the boys"), c("S6.2", "Sir James Tyrrell"), c("S6.2", "Tyrrell took"), c("S6.2", "Two men"), c("S6.2", "and smothered")
    n = {"r": (.20, .26, "Richard III", "wants the boys dead", s2 + .3), "t": (.55, .50, "Sir James Tyrrell", "takes the Tower for one night", tyr), "m": (.78, .76, "Forest and Dighton", "go into the room", two)}
    sh.append((s2 - .3, "dia", D.nodes_base(n, [("r", "t", tyr + .4, "finds", False), ("t", "m", two + .5, None, False)]), [
        CH(s2 + .3, tyr - .3, "THE STORY, AS MORE TELLS IT", y=s(110), x=s(1800), size=44),
        CH(smo, c("S6.3") - .3, "More: the sleeping children are smothered", y=BOT, x=s(900))]))
    s3, anyone = c("S6.3"), c("S6.3", "Anyone who")
    sh.append(paint(s3 - .3, [(s3 - .3, (.6, .5, .8), 0), (s3, P(PILLOW, .40), 2.0), (anyone, (.62, .46, .70), 3.0)], [
        RING(PILLOW, .06, s3 + .8, anyone - .2, "Soft white pillows", "left"), CH(anyone, c("S6.4") - .3, "After More's story, they look very different")]))
    s4, stair, stones, years, conf = c("S6.4"), c("S6.4", "at the foot"), c("S6.4", "under a heap"), c("S6.4", "And years later"), c("S6.4", "Tyrrell and Dighton")
    sh.append(paint(s4 - .3, [(s4 - .3, (.62, .46, .70), 0), (s4, (.5, .6, .95), 4.0)], [
        LIST(s4 + .3, years - .3, "MORE SAYS THE BODIES WERE BURIED", [(stair, "at the foot of a stair,"), (stair + 1.6, "deep in the ground,"), (stones, "under a heap of stones")]),
        CARD(years, c("S6.5") - .35, [RL("MORE SAYS THAT, YEARS LATER,"), RW("Tyrrell and Dighton confessed", 80, 26)])]))
    s5, prob, five, never, norec = c("S6.5"), c("S6.5", "It also has"), c("S6.5", "More was five"), c("S6.5", "He never finished"), c("S6.5", "And no record")
    sh.append((s5 - .3, "img", CB("more", c("S6.6") - s5 + 1, .22, .80, 27), [
        CREDIT(s5, c("S6.6") - .3, "Hans Holbein the Younger, Sir Thomas More, 1527 (The Frick Collection)"),
        SIDE(s5 + .2, prob - .2, [RW("Vivid and precise", 90)], cx=.66), SIDE(prob, five - .2, [RW("But with real problems", 80)], cx=.66),
        SIDE(five, never - .2, [RW("More was 5", 110), RS("when the boys disappeared")], cx=.66), SIDE(never, norec - .2, [RW("Never finished,", 86), RW("never published", 86, 8)], cx=.66),
        SIDE(norec, c("S6.6") - .3, [RW("No record of the", 76), RW("confession has been found", 76, 8)], cx=.66)]))
    s6, says, hist, sons, court, could = c("S6.6"), c("S6.6", "More says openly"), c("S6.6", "And the historian"), c("S6.6", "two sons of"), c("S6.6", "served at"), c("S6.6", "where More")
    n2 = {"f": (.22, .28, "Miles Forest", "one of the accused", sons), "s": (.50, .60, "His two sons", "at the court of Henry VIII", court), "m": (.78, .28, "Thomas More", "heard it from people who knew", s6 + .5)}
    sh.append((s6 - .3, "dia", D.nodes_base(n2, [("f", "s", court + .3, "sons", False), ("m", "s", could, "could have known them", True)]), [
        CH(s6 + .2, says - .2, "Still, we should not throw him away", y=BOT), CH(hist, sons - .2, "Shown by the historian Tim Thornton", y=BOT)]))
    s7, s8, rich, priest, died = c("S6.7"), c("S6.8"), c("S6.8", "Richard did not"), c("S6.8", "So a priest"), c("S6.8", "and died without")
    sh.append((s7 - .3, "img", CB("richard_iii_c", s8 - s7 + 1, .31, .80, 29), [
        CREDIT(s7, s8 - .3, "Richard III, about 1520 (Society of Antiquaries of London)"), SIDE(s7 + .2, s8 - .3, [RW("Shakespeare made him", 76), RW("unforgettable", 110, 10)], cx=.69)]))
    sh.append(paint(s8 - .3, [(s8 - .3, (.5, .55, .95), 0), (s8, (.45, .5, .80), 6.0)], [
        CH(s8 + .2, rich - .2, "But More adds one strange detail", serif=True, size=60),
        LIST(rich, c("S6.9") - .35, "ACCORDING TO MORE", [(rich + .4, "Richard disliked the poor burial place"), (priest, "A priest moved the bodies"), (died, "and died without saying where")])]))
    s9, two_, bones = c("S6.9"), c("S6.9", "Because two"), c("S6.9", "bones turned")
    sh.append((s9 - .3, "dia", D.stair_base(two_, bones), [CH(s9 + .2, two_ - .2, "Keep that in mind", y=s(235), serif=True, size=62), CH(two_, dur + 1, "200 years later, bones turn up", y=s(235), serif=True, size=62)]))
    return sh


def plan7(c, dur):
    """Who had the chance? The four suspects."""
    s1, mot, held, acc, wit, lead = c("S7.1"), c("S7.1", "had both motive"), c("S7.1", "and his officers"), c("S7.1", "Accusations also"), c("S7.1", "But those"), c("S7.1", "Many leading")
    s2, blood, note_, access, hard, once, not_ = c("S7.2"), c("S7.2", "He had royal"), c("S7.2", "A note preserved"), c("S7.2", "The problem is"), c("S7.2", "It is hard"), c("S7.2", "And once"), c("S7.2", "He did not")
    s3, bro, noten, only = c("S7.3"), c("S7.3", "A living brother"), c("S7.3", "But Henry was"), c("S7.3", "He could only")
    s4, noc, s5 = c("S7.4"), c("S7.4", "But no convincing"), c("S7.5")
    cols = [("Richard III", "richard_iii_c", .4, [(mot, "Motive"), (held, "Access"), (acc, "Rumors, not witnesses")], s1, s2 - .3),
            ("Buckingham", None, s2 - .2, [(blood, "Royal blood"), (note_, "Named in one note"), (access, "Access: very hard")], s2, s3 - .3),
            ("Henry VII", "henry_vii_1505_c", s3 - .2, [(bro, "Motive"), (noten, "Away until 1485")], s3, s4 - .3),
            ("Margaret Beaufort", None, s4 - .2, [(noc, "No convincing evidence")], s4, s5 - .3)]
    sh = [(0, "dia", D.suspects_base(cols), [
        CH(lead, s2 - .3, "For many leading historians: by far the most likely", y=s(96)),
        CH(once, only - 20 if False else s3 - .3, "After his death, Richard could have blamed him", y=s(96)),
        CH(only, s4 - .3, "Only if the boys survived two silent years", y=s(96))])]
    unless, soon = c("S7.5", "Unless the question"), c("S7.5", "Because Henry")
    sh.append(paint(s5 - .3, [(s5 - .3, (.5, .52, 1.0), 0), (s5, P(FACES, .50), 3.0), (soon, (.40, .55, .9), 3.0)], [
        CH(s5 + .2, unless - .2, "Most roads lead back to the uncle"),
        CARD(unless, soon - .3, [RW("Unless the question itself is wrong", 80)]),
        CH(soon, dur + 1, "Soon young men appear, said to be the lost heirs", serif=True, size=58)]))
    return sh


def plan8(c, dur):
    """The boys who came back."""
    out_ = c("S8.1", "What if it was")
    sh = [paint(0, [(0, (.35, .60, .8), 0), (.3, (.14, .69, .42), 2.4), (out_, (.22, .66, .60), 4.0)], [
        DOOR(.4, c("S8.2") - .3, LIGHT, .72), CH(.5, out_ - .2, "What if the sound at the door was not a killer?", serif=True, size=58),
        CH(out_, c("S8.2") - .4, "What if it was someone coming to get them out?", serif=True, size=58)])]
    s2, crown, name, said, war, army, kit, theo = c("S8.2"), c("S8.2", "was crowned"), c("S8.2", "History calls"), c("S8.2", "His backers"), c("S8.2", "a cousin"), c("S8.2", "His army"), c("S8.2", "put him to"), c("S8.2", "one modern")
    n = {"b": (.50, .46, "A boy of about 10", "crowned king in Dublin, 1487", crown), "w": (.20, .22, "Earl of Warwick?", "what his backers said", said), "e": (.80, .22, "Edward V?", "one modern theory", theo)}
    sh.append((s2 - .3, "dia", D.nodes_base(n, [("w", "b", said + .4, None, False), ("e", "b", theo + .4, None, False)]), [
        CH(name, said - .2, "History calls him Lambert Simnel", y=BOT - s(230), serif=True, size=62), CH(war, army - .2, "A cousin of the princes", y=BOT - s(230)),
        CH(army, kit - .2, "His army was crushed", y=BOT - s(230)), CH(kit, theo - .3, "Henry put him to work in the royal kitchen", y=BOT - s(230))]))
    s3, cork, decl, bro, pity = c("S8.3"), c("S8.3", "a well-dressed"), c("S8.3", "Soon he was"), c("S8.3", "His brother"), c("S8.3", "But the killers")
    sh.append((s3 - .3, "img", CB("warbeck", c("S8.4") - s3 + 1, .31, .80, 31), [
        CREDIT(s3 + .3, c("S8.4") - .3, "Perkin Warbeck, drawing from the Recueil d'Arras, 16th century (Arras municipal library)"),
        SIDE(s3 + .2, cork - .2, [RW("1491", 130), RS("a far more dangerous figure")], cx=.69), SIDE(cork, decl - .2, [RW("Cork, Ireland", 92), RS("a well-dressed young man")], cx=.69),
        SIDE(decl, bro - .2, [RW("“I am Richard”", 92), RS("the younger prince")], cx=.69), SIDE(bro, pity - .2, [RS("His brother, he said,", 52, 0), RW("had been killed", 92, 14)], cx=.69),
        SIDE(pity, c("S8.4") - .3, [RS("But the killers took pity,", 52, 0), RW("and smuggled him away", 80, 14)], cx=.69)]))
    s4, aunt, left, some, weap = c("S8.4"), c("S8.4", "Margaret of Burgundy"), c("S8.4", "although she"), c("S8.4", "Some may have"), c("S8.4", "Some may simply")
    sh.append((s4 - .3, "img", CB("margaret_york_c", c("S8.5") - s4 + 1, .31, .80, 33), [
        CREDIT(s4 + .2, c("S8.5") - .3, "Margaret of York, unknown painter, 15th century (Louvre)"),
        SIDE(s4 + .2, aunt - .2, [RW("Powerful people", 86), RW("accepted him", 86, 8)], cx=.69), SIDE(aunt, left - .2, [RW("The boys' aunt", 92), RS("welcomes him as her nephew")], cx=.69),
        SIDE(left, some - .2, [RW("She had left England", 76), RS("before that nephew was born")], cx=.69), SIDE(some, weap - .2, [RW("Belief?", 110)], cx=.69),
        SIDE(weap, c("S8.5") - .3, [RW("Or a weapon", 92), RS("against Henry")], cx=.69)]))
    s5, conf, tour, know, notp, fam, hang = c("S8.5"), c("S8.5", "and he signed"), c("S8.5", "from Tournai"), c("S8.5", "We know him"), c("S8.5", "But a confession"), c("S8.5", "though the family"), c("S8.5", "Two years later")
    sh.append((s5 - .3, "img", CB("warbeck", c("S8.6") - s5 + 1, .31, .80, 35), [
        CREDIT(s5 + .2, c("S8.6") - .3, "Perkin Warbeck, drawing from the Recueil d'Arras, 16th century (Arras municipal library)"),
        SIDE(s5 + .2, conf - .2, [RW("1497", 130), RS("captured")], cx=.69), SIDE(conf, tour - .2, [RW("A signed confession", 80)], cx=.69),
        SIDE(tour, know - .2, [RS("son of a man from", 52, 0), RW("Tournai", 120, 14), RS("in what is now Belgium")], cx=.69), SIDE(know, notp - .2, [RW("Perkin Warbeck", 96)], cx=.69),
        SIDE(notp, fam - .2, [RS("A prisoner's confession", 52, 0), RW("is not proof", 96, 14)], cx=.69), SIDE(fam, hang - .2, [RS("but the family he named", 52, 0), RW("is in the town records", 76, 14)], cx=.69),
        SIDE(hang, c("S8.6") - .3, [RW("Hanged, 1499", 100)], cx=.69, sound="boom")]))
    s6, some2 = c("S8.6"), c("S8.6", "But some")
    sh.append(paint(s6 - .3, [(s6 - .3, (.55, .45, .9), 0), (s6, P(FACES, .55), 4.0)], [
        CH(s6 + .2, some2 - .2, "To most historians: an impostor"), CARD(some2, dur + 1, [RL("BUT SOME RESEARCHERS"), RW("have gone back to the archives", 76, 26), RW("and they disagree", 76, 8)])]))
    return sh


def plan9(c, dur):
    """What the new papers show."""
    grave, led, pub, may, both = c("S9.1", "helped to find"), c("S9.1", "She then led"), c("S9.1", "She published"), c("S9.1", "and in May"), c("S9.1", "both boys")
    TK = [(v, str(v) if v in (2012, 2023, 2025) else None, v in (2012, 2023, 2025)) for v in range(2012, 2027)]
    sh = [(0, "dia", D.tl_base(2011, 2027, TK, [(grave + .3, 2012.6, "2012", "Richard III's grave is found", 0, "l"), (pub + .3, 2023.8, "2023", "Findings published", 0, "r"), (may + .3, 2025.4, "May 2025", "Updated book", 1, "r")], []), [
        CH(.4, led - .2, "Philippa Langley: a grave under a car park in Leicester", y=BOT - s(150)), CH(led, pub - .2, "Then she led a search for the princes", y=BOT - s(150)),
        CH(both, c("S9.2") - .3, "Her conclusion: both boys survived", y=BOT - s(150), serif=True, size=60)])]
    s2, sh_, nsh = c("S9.2"), c("S9.2", "What does it show"), c("S9.2", "And what does")
    sh.append(paint(s2 - .3, [(s2 - .3, (.55, .45, .9), 0), (s2, (.5, .5, 1.0), 4.0)], [
        LIST(s2 + .3, c("S9.3") + .1, "WITH EACH DOCUMENT, ASK", [(sh_, "What does it show?"), (nsh, "What does it not show?")])]))
    s3, pike, lang, army, shows, cannot = c("S9.3"), c("S9.3", "It concerns"), c("S9.3", "Langley takes"), c("S9.3", "and leading"), c("S9.3", "What it shows"), c("S9.3", "What it cannot")
    sh.append((s3 + .15, "dia", D.doc_base("A receipt in Lille", "December 1487", s3 + .2, shows, ["The expedition was described", "as backing a son of King Edward"], cannot, ["Who the young man", "really was"], seed=8), [
        CH(pike, lang - .3, "400 pikes, for an invasion of England", y=H - s(72), x=s(630)), CH(lang, army - .2, "Langley: the young king, alive", y=H - s(72), x=s(630)),
        CH(army, shows - .3, "...leading the “Lambert Simnel” army", y=H - s(72), x=s(630))]))
    s4, part, head, clothes, abroad, sh4, not4 = c("S9.4"), c("S9.4", "It tells how"), c("S9.4", "how his head"), c("S9.4", "how he was dressed"), c("S9.4", "and taken secretly"), c("S9.4", "It shows that"), c("S9.4", "It does not show")
    sh.append((s4 - .3, "dia", D.doc_base("Held in the Netherlands", "written as Richard's own story", s4 + .2, sh4, ["Such an account", "of survival existed"], not4, ["That the man telling it", "was the prince"], seed=18), [
        CH(part, head - .2, "Parted from his brother", y=H - s(72), x=s(630)), CH(head, clothes - .2, "His head shaved", y=H - s(72), x=s(630)),
        CH(clothes, abroad - .2, "Dressed in poor clothes", y=H - s(72), x=s(630)), CH(abroad, sh4 - .3, "Taken secretly abroad", y=H - s(72), x=s(630))]))
    s5, docs, various, proof, hicks, short = c("S9.5"), c("S9.5", "The documents"), c("S9.5", "are open"), c("S9.5", "and are not"), c("S9.5", "The historian"), c("S9.5", "but fall short")
    sh.append(paint(s5 - .3, [(s5 - .3, (.45, .55, .9), 0), (s5, (.55, .45, .8), 6.0), (hicks, (.45, .52, .95), 6.0)], [
        CARD(s5 + .2, docs - .2, [RL("LATER"), RW("Three leading members of the", 72, 26), RW("Dutch team stepped back", 72, 8)]),
        LIST(docs, hicks - .35, "THE DOCUMENTS, THEY WROTE, ARE", [(various, "open to various interpretations,"), (proof, "and not irrefutable proof")]),
        CARD(hicks, c("S9.6") - .35, [RL("MICHAEL HICKS, HISTORIAN"), RW("They teach us about the impostors,", 68, 26), RW("but fall short of proving survival", 68, 8)])]))
    s6, untrue = c("S9.6"), c("S9.6", "and its story")
    sh.append(paint(s6 - .3, [(s6 - .3, (.45, .52, .95), 0), (s6, P(BOOK, .45), 3.0)], [
        CARD(s6, c("S9.7") - .35, [RW("A document can be truly old,", 80), RW("and its story still untrue.", 80, 14)], dim=False)]))
    s7, rep, widow, drawn, leaves, words = c("S9.7"), c("S9.7", "Tim Thornton"), c("S9.7", "Margaret Capell"), c("S9.7", "drawn up"), c("S9.7", "She leaves"), c("S9.7", "which, in")
    sh.append(paint(s7 - .3, [(s7 - .3, P(BOOK, .45), 0), (s7, (.62, .50, .70), 5.0)], [
        CH(s7 + .2, rep - .2, "Late 2024: a different kind of clue", serif=True, size=60), CH(rep, drawn - .2, "Reported by Tim Thornton: the will of Margaret Capell"),
        CH(drawn, leaves - .2, "A wealthy London widow, 1516"),
        CARD(leaves, c("S9.8") - .35, [RL("THE WILL, IN ITS OWN SPELLING"), RW("“his fadres Cheyne which was", 72, 26), RW("Yonge kynge Edward the Vth”", 72, 8), RS("his father's chain, which was young King Edward V's", 46, 28)])]))
    s8 = c("S9.8")
    n = {"m": (.22, .34, "Margaret Capell", "leaves the chain, 1516", s8), "a": (.55, .66, "Tyrrell's wife", "her half-sister", s8 + 1.2), "t": (.80, .34, "Sir James Tyrrell", "More's named organizer", s8 + 2.2)}
    sh.append((s8 - .3, "dia", D.nodes_base(n, [("m", "a", s8 + 1.4, "half-sisters", True), ("a", "t", s8 + 2.4, "married", True)]), []))
    s9, when, thorn, inno, smok, weight = c("S9.9"), c("S9.9", "But the will"), c("S9.9", "Thornton himself"), c("S9.9", "there could be"), c("S9.9", "and that this"), c("S9.9", "He believes")
    sh.append((s9 - .3, "dia", D.doc_base("Margaret Capell's will", "London, 1516", s9 + .2, s9 + .6, ["A chain linked to Edward V,", "in a family tied to Tyrrell"], when, ["When or how the chain", "changed hands"], seed=28), [
        CH(inno, smok - .2, "Thornton: there could be innocent explanations", y=H - s(72), x=s(630)), CH(smok, weight - .2, "“Not a smoking gun”", y=H - s(72), x=s(630), serif=True, size=60),
        CH(weight, c("S9.10") - .3, "He thinks it adds weight to More's story", y=H - s(72), x=s(630))]))
    s10, this, neither, test, thereis, abbey = c("S9.10"), c("S9.10", "This one"), c("S9.10", "Neither establishes"), c("S9.10", "Is there anything"), c("S9.10", "There is."), c("S9.10", "It rests")
    sh.append(paint(s10 - .3, [(s10 - .3, (.55, .45, .9), 0), (s10, (.45, .5, .95), 5.0), (test, P(FACES, .5), 3.0)], [
        LIST(s10 + .2, test - .3, "SO FAR", [(s10 + .4, "Some documents: read as survival"), (this, "This one: a link to Tyrrell"), (neither, "Neither shows what happened inside")]),
        CH(test, thereis - .2, "Is there anything we can physically test?", serif=True, size=60), CH(thereis, dur + 1, "There is.", serif=True, size=72)]))
    return sh


def plan10(c, dur):
    """The bones."""
    work, deep, box, bones = c("S10.1", "workmen at"), c("S10.1", "Deep beneath"), c("S10.1", "a wooden box"), c("S10.1", "with the bones")
    sh = [(0, "img", CV("hollar_tower", (.50, .50, .98), (.36, .40, .50), work + 2, 0), [
        CREDIT(.4, work + .3, "The Tower of London, etching by Wenceslaus Hollar, 17th century"), CH(.4, work + .3, "1674", y=s(120), serif=True, size=72)])]
    sh.append((work + .7, "dia", D.stair_base(deep, box), [
        CH(work + 1.0, deep - .2, "Workmen are removing a staircase", y=s(235)), CH(bones, c("S10.2") - .3, "Inside: the bones of two children", y=s(235), serif=True, size=62)]))
    s2, urn, wren, priest, more, under = c("S10.2"), c("S10.2", "in a marble"), c("S10.2", "designed by"), c("S10.2", "But remember"), c("S10.2", "More said"), c("S10.2", "These bones")
    sh.append(paint(s2 - .3, [(s2 - .3, (.5, .55, .95), 0), (s2, (.55, .45, .8), 6.0)], [
        CH(s2 + .2, urn - .2, "King Charles II accepted them as the princes"),
        CARD(urn, priest - .25, [RL("IN WESTMINSTER ABBEY"), RW("A marble urn", 100, 26), RS("designed by Sir Christopher Wren", 46, 24)]),
        LIST(priest, c("S10.3") - .35, "BUT REMEMBER THE PRIEST", [(more, "More: moved away from the stair"), (under, "These bones: still under one")])]))
    s3, judged, lost, anim, crit, idea, sex = c("S10.3"), c("S10.3", "The bones were"), c("S10.3", "But some had"), c("S10.3", "animal bones"), c("S10.3", "and the study"), c("S10.3", "It started"), c("S10.3", "It did not")
    sh.append(paint(s3 - .3, [(s3 - .3, (.55, .45, .8), 0), (s3, P(FACES, .55), 4.0), (lost, (.45, .55, .95), 5.0)], [
        FOCUS(s3 + .3, judged - .2, "1933", "The urn is opened", 180), CH(judged, lost - .3, "Judged: two children of about the right ages"),
        LIST(lost, c("S10.4") - .35, "BUT THE STUDY HAD PROBLEMS", [(lost + .2, "Some bones lost or given away"), (anim, "Animal bones mixed in"), (crit, "Sharply criticized since"), (idea, "It assumed these were the princes"), (sex, "It never established their sex")])]))
    s4, date, dna, cont, rel, right = c("S10.4"), c("S10.4", "Dating the"), c("S10.4", "DNA may"), c("S10.4", "and after so"), c("S10.4", "it could be compared"), c("S10.4", "and that might")
    sh.append((s4 - .3, "dia", D.stair_base(-9, -9), [
        LIST(s4 + .3, c("S10.5") - .35, "WHAT MODERN SCIENCE COULD TRY", [(date, "Dating: a range of years, not a night"), (dna, "DNA: it may not have survived"), (cont, "Or be contaminated by handling"), (rel, "Compare with relatives, even Richard III"), (right, "Are these the right children?")])]))
    s5, how = c("S10.5"), c("S10.5", "it might still")
    sh.append(paint(s5 - .3, [(s5 - .3, (.45, .55, .95), 0), (s5, P(FACES, .48), 3.0)], [
        CH(s5 + .2, how - .2, "Even if science confirmed who they were..."), CARD(how, c("S10.6") - .35, [RW("...it might still not tell us", 76), RW("how they died, or who did it", 76, 14)])]))
    s6, eliz, borm, charl, closed = c("S10.6"), c("S10.6", "Queen Elizabeth"), c("S10.6", "The historian Tracy"), c("S10.6", "believes King"), c("S10.6", "So far")
    sh.append(paint(s6 - .3, [(s6 - .3, P(FACES, .48), 0), (s6, (.4, .55, .9), 4.0), (closed, (.14, .69, .42), 2.6)], [
        CH(s6 + .2, eliz - .2, "No new examination has been allowed"), CH(eliz, borm - .2, "Queen Elizabeth II never approved one"), CH(borm, charl - .2, "Historian Tracy Borman believes..."),
        CH(charl, closed - .2, "...King Charles III may see it differently"), DOOR(closed - .2, dur + 2, LIGHT, .72), CH(closed, dur + 1, "So far, the urn remains closed", serif=True, size=62)]))
    return sh


def plan11(c, dur):
    """Ending: in front of the door (the last paragraph is the end screen)."""
    mill, stair, hold = c("S11.1", "John Everett Millais"), c("S11.1", "standing at"), c("S11.1", "holding hands")
    sh = [(0, "img", CB("millais", c("S11.2") + 1, .33, .82, 37), [
        CREDIT(.5, c("S11.2") - .3, "John Everett Millais, The Princes in the Tower, 1878 (Royal Holloway, University of London)"),
        SIDE(.6, mill - .1, [RW("Nearly 50 years", 90), RS("after Delaroche")], cx=.69), SIDE(mill, stair - .2, [RW("Millais", 120), RS("paints the same two boys")], cx=.69),
        SIDE(stair, hold - .2, [RW("At the foot of", 80), RW("a dark stair", 80, 8)], cx=.69), SIDE(hold, c("S11.2") - .3, [RW("Holding hands,", 80), RW("looking out at us", 80, 8)], cx=.69)])]
    s2, not_, before = c("S11.2"), c("S11.2", "He did not"), c("S11.2", "He showed us")
    sh.append((s2 - .3, "img", CB("delaroche", c("S11.3") - s2 + 1, .5, .80, 39), [
        CH(s2 + .2, not_ - .2, "Delaroche chose something harder", y=BOT, serif=True, size=56), CH(not_, before - .2, "He did not show what happened", y=BOT),
        CH(before, c("S11.3") - .3, "He showed the moment just before we would know", y=BOT)]))
    s3, book, boy, dog, wait = c("S11.3"), c("S11.3", "The book is"), c("S11.3", "The boy has"), c("S11.3", "The dog has"), c("S11.3", "And the two")
    sh.append(paint(s3 - .3, [(s3 - .3, WIDE, 0), (book - .1, P(BOOK, .28), 1.0), (boy - .1, P(BROWNB, .32), 1.0), (dog - .1, P(DOG, .36), 1.1), (wait - .1, P(FACES, .46), 1.4)], [
        CH(s3, book - .2, "Look one last time", serif=True, size=64), CH(book, boy - .15, "The book is still open"), CH(boy, dog - .15, "The boy has looked up"),
        CH(dog, wait - .15, "The dog has turned"), CH(wait, c("S11.4") + .2, "And the two of them are still waiting")]))
    s4, took, never, susp = c("S11.4"), c("S11.4", "He took them"), c("S11.4", "and they never"), c("S11.4", "But suspicion")
    sh.append((s4 + .25, "img", CB("richard_iii_c", c("S11.5") - s4 + 1, .31, .80, 41), [
        CREDIT(s4, c("S11.5") - .3, "Richard III, about 1520 (Society of Antiquaries of London)"),
        SIDE(s4 + .2, took - .2, [RW("The strongest", 92), RW("suspect", 92, 8)], cx=.69), SIDE(took, never - .2, [RW("He took them", 86), RS("into his keeping")], cx=.69),
        SIDE(never, susp - .2, [RS("and they never came out where", 52, 0), RW("anyone could be", 80, 14), RW("sure of seeing them", 80, 8)], cx=.69),
        SIDE(susp, c("S11.5") - .3, [RW("Suspicion", 110), RS("however strong, is not proof")], cx=.69)]))
    s5, until, front = c("S11.5"), c("S11.5", "Until then"), c("S11.5", "in front of")
    sh.append(paint(s5 - .3, [(s5 - .3, (.5, .52, 1.0), 0), (s5, (.55, .45, .85), 4.0), (until, (.14, .69, .42), 2.4)], [
        CH(s5 + .2, until - .2, "Perhaps one day a document, or a test, will tell us more"), DOOR(until - .2, dur + 3, LIGHT, .75),
        CH(until, front - .2, "Until then, Delaroche leaves us where history does"), CH(front, dur + 1, "In front of a closed door", serif=True, size=66)]))
    return sh


PLANS = {0: plan0, 1: plan1, 2: plan2, 3: plan3, 4: plan4, 5: plan5, 6: plan6, 7: plan7, 8: plan8, 9: plan9, 10: plan10, 11: plan11}


_PLAN = {}


def plan(ch):
    if ch not in _PLAN:
        c = Cue(ch); mk = c.mk; dur = seg_dur(ch, mk); K.FX.clear()
        shots = PLANS[ch](c, dur); shots.sort(key=lambda x: x[0]); fit(shots, dur, ch); fxl = list(K.FX)
        for st, _, base, _ in shots:
            base.t0 = st                                   # pictures move from the moment their shot starts
        for (t0, k0, _, _), (t1, k1, _, _) in zip(shots, shots[1:]):
            fxl.append((t1 - .05, "swish"))
        top = [FADE_IN(1.2), K.FADE_OUT(dur)] if ch == 0 else ([] if ch == 11 else [K.FADE_OUT(dur)])
        _PLAN[ch] = {"shots": shots, "dur": dur, "fx": fxl, "cues": c.used, "top": top}
    return _PLAN[ch]


def seg_dur(ch, mk):
    if ch == 11:                                           # the end screen starts with the last paragraph
        return round((LEAD + mk["para"]["S11.6"][0] - .25) * FPS) / FPS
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


CARD_CAM = {1: (.45, .50, 1.0), 2: (.66, .30, .50), 3: (.20, .35, .45), 4: (.66, .46, .40), 5: (.45, .55, .80), 6: (.78, .55, .45), 7: (.12, .78, .45), 8: (.10, .65, .45), 9: (.78, .73, .40), 10: (.35, .58, .60), 11: (.62, .32, .55)}


def card_frame(ch, t):
    """Chapter card over a slowly moving detail of the painting; it opens onto the chapter's first shot."""
    pl = plan(ch); first = pl["shots"][0]; tc = t - CARD_DUR
    fr = K.paint_base([(0, CARD_CAM[ch], 0)])(tc)[0] if first[1] != "paint" or t < CARD_DUR - XF else shot_frame(pl["shots"], 0, tc)
    if first[1] != "paint" and t > CARD_DUR - XF:          # glide into a map or picture that opens the chapter
        a = smooth((t - (CARD_DUR - XF)) / XF); old = fr.filter(K.ImageFilter.GaussianBlur(max(.1, s(18) * a)))
        fr = Image.blend(K.ImageEnhance.Brightness(old).enhance(1 - .35 * a), shot_frame(pl["shots"], 0, tc), a)
    fr = M.dim(fr, 1 - spring(t - (CARD_DUR - 1.0), .7))
    p = life(t, .35, CARD_DUR - 1.05, .55, .45)
    K.lines_card(fr, p, [(f"CHAPTER {ch}", "sans_bold", 36, WARM, 0), (TITLES[ch], "serif_semi", 96, CREAM, 26)], pad=230)
    a = smooth(t / .4)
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
        for i, ln in enumerate(("What do you think happened", "to the princes?")):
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
        fr = Image.blend(chapter_frame(11, ch7_dur + t), fr, smooth(t / .7))
    return M.fade_black(fr, (END_DUR - t) / 1.5)


# ================================================================== timeline
def timeline():
    segs = []; t = 0.0
    mk0 = marks(0); d0 = seg_dur(0, mk0); segs.append({"id": "ch0", "kind": "chapter", "ch": 0, "start": t, "dur": d0, "voice": voice_path(0), "voice_at": t + LEAD, "est": mk0["est"]}); t += d0
    segs.append({"id": "title", "kind": "title", "start": t, "dur": TITLE_DUR}); t += TITLE_DUR
    for ch in range(1, 12):
        segs.append({"id": f"card{ch}", "kind": "card", "ch": ch, "start": t, "dur": CARD_DUR}); t += CARD_DUR
        mk = marks(ch); d = seg_dur(ch, mk)
        segs.append({"id": f"ch{ch}", "kind": "chapter", "ch": ch, "start": t, "dur": d, "voice": voice_path(ch), "voice_at": t + LEAD, "est": mk["est"]}); t += d
    segs.append({"id": "end", "kind": "end", "start": t, "dur": END_DUR, "ch7": segs[-1]["dur"]})
    for x in segs:
        x["f0"] = round(x["start"] * FPS); x["n"] = round(x["dur"] * FPS)
    return segs


def title_frame(t):
    fr = K.paint_base([(0, (.5, .22, .9), 0), (.2, (.49, .20, .8), 6.0)])(t)[0]
    fr = M.dim(fr, M.dd_of(t, .2, 99.0)); M.title_card(fr, t, .8, TITLE_DUR - .9)
    return M.fade_black(fr, min(spring(t, .9) * 1.02, (TITLE_DUR - t) / .8))


def frame_at(seg, t):
    if seg["kind"] == "title":
        return title_frame(t).convert("RGB")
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
            mk = marks(11); after = x["start"] + .25 + (mk["dur"] - mk["para"]["S11.6"][0]) + .5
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
        "[2:a]aresample=48000,aformat=channel_layouts=stereo[fx];[0:a][1:a][fx]amix=inputs=3:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,volume=0.7dB,alimiter=limit=0.76:level=false[out]", "[out]", out)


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
    return os.path.join(WORK, f"chunks_{W}")


def chunk(i, n, crf):
    tl = timeline(); total = tl[-1]["f0"] + tl[-1]["n"]; a, b = total * i // n, total * (i + 1) // n
    out = os.path.join(chunk_dir(), f"c{i:02d}.mp4"); part = out[:-4] + ".part.mp4"; os.makedirs(chunk_dir(), exist_ok=True)
    preset = "slow" if W >= 2560 else "medium"
    p = subprocess.Popen([ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-threads", "4", "-preset", preset, "-crf", str(crf), "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709",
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
    crf = 17 if W >= 2560 else 23; t0 = time.time(); total = tl[-1]["f0"] + tl[-1]["n"]; nc = 48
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
