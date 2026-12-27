"""Lady Jane Grey: cold open, title, chapters 1-7, chapter cards, end screen, timeline, sound, music and the parallel render.

    python chapters.py timeline [W]              print every segment and cue (timestamp check, rule 11.6)
    python chapters.py still SEG T OUT [W]       one frame (SEG = ch0, title, card3, ch3, end)
    python chapters.py render OUT N W            full video: audio mix + N parallel workers + concat (W must be last)
    python chapters.py chunk I N CRF W           (one worker)
Shots start on phrases in the narration, timed from Whisper word times of the real voice (cedar + marin)."""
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
NAMES = {0: "0-cold-open", 1: "1-girl-who-read-plato", 2: "2-crown-nobody-asked-for", 3: "3-nine-days-or-thirteen", 4: "4-last-day",
         5: "5-frenchman-paints-england", 6: "6-what-the-painter-changed", 7: "7-lost-and-ending"}
TITLES = {1: "The Girl Who Read Plato", 2: "A Crown Nobody Asked For", 3: "Nine Days, or Thirteen", 4: "The Last Day",
          5: "A Frenchman Paints England", 6: "What the Painter Changed", 7: "Lost Under the Thames"}
CARD_DUR, TITLE_DUR, END_DUR, LEAD, TAIL, XF = 4.0, 6.5, 20.0, 0.5, 1.0, 0.5
MUSIC = [("ch0", "False Vacuum Decay - Density & Time.mp3", 10), ("card1", "AETHER - Density & Time.mp3", 20),
         ("card2", "EBB - Density & Time.mp3", 75), ("card3", "LEVEL - Density & Time.mp3", 0), ("card4", "Rapid Unscheduled Disassembly - Density & Time.mp3", 60),
         ("card5", "Frame-Dragging - Density & Time.mp3", 10), ("card6", "Laniakea - Density & Time.mp3", 50), ("card7", "Red Shift - Density & Time.mp3", 60)]
MUSIC_VOL, MXF = 0.073, 4.0
GAIN = {"shimmer": .8, "tick": 1.2, "low": .9, "wind": 1.0, "boom": .55, "swish": .8, "glide": .9, "swell": .9, "fire": 1.2, "type": .8}
AMB = set()



def narration():
    out, ch = {}, None
    for ln in open(os.path.join(ROOT, "narration.txt"), encoding="utf-8"):
        m = re.match(r"## (\d)\.", ln)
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
CH, CARD, ROW, FOCUS, RING, SPOT = K.CHIP, K.CARD, K.ROW, K.FOCUS, K.RING, K.SPOT
PB, CB, CV = K.paint_base, K.card_base, K.cover_base
fx = K.fx
CREDIT = lambda t0, t1, text, row=0: K.CHIP(t0, t1, text, y=s(110) + row * s(100), size=34)
BOT = H - s(95)                                            # a chip row just under picture cards

# points in the painting (fractions of width, height)
FACE, BLIND, HANDS, BLOCK = (.457, .40), (.457, .378), (.40, .66), (.45, .78)
COLLAPSED, WALLWOMAN, EXEC, BRYDGES, STRAW, CLOTHES = (.115, .55), (.225, .30), (.86, .30), (.535, .39), (.55, .885), (.12, .70)


def FADE_IN(d=1.2):
    def ov(fr, t, c):
        a = min(1.0, spring(t, d) * 1.02)
        return fr if a >= 1 else Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), fr, a)
    return ov


def SIDE(t0, t1, rows, cx=.70, cy=.42, sound="shimmer"):
    """A glass card beside a picture card."""
    fx(t0, sound)

    def ov(fr, t, c):
        K.lines_card(fr, life(t, t0, t1, .55, .45), rows, cx=W * cx, cy=H * cy, pad=120); return fr
    return ov


def SCALE(t0, t1):
    fx(t0, "low"); fx(t0 + .7, "tick"); fx(t0 + 1.7, "tick"); fx(t0 + 2.8, "shimmer")

    def ov(fr, t, c):
        return M.scale_scene(fr, t, t0, t1, off=(2.8, .7, 1.7))
    return ov


RW = lambda text, size=84, g=0, col=CREAM, kind="serif_semi": (text, kind, size, col, g)
RS = lambda text, size=44, g=14: (text, "sans_demi", size, WARM, g)


def plan0(c, dur):
    """Cold open: the painting looked at slowly, then its size, then the flood."""
    bl, hd, bh, fc, ax, b = c("S0.1", "A white cloth"), c("S0.1", "Her hands reach"), c("S0.1", "Behind her"), c("S0.1", "Another stands"), c("S0.1", "And on the right"), c("S0.2")
    sh = [(0, "paint", PB([(0, (.43, .55, .78), 0), (bl - .3, (.457, .40, .34), 1.6), (hd - .3, (.41, .62, .50), 1.6), (bh - .3, (.17, .52, .45), 1.7), (fc - .3, (.24, .31, .40), 1.5),
                           (ax - .3, (.80, .42, .45), 1.7), (b - .9, (.5, .5, 1.0), 2.2)]), [
        RING(BLIND, .035, bl + .2, hd - .3, "Blindfold"), RING(HANDS, .085, hd + .3, bh - .3, "Feeling for the block"),
        RING(COLLAPSED, .09, bh + .2, fc - .3, "Collapsed in grief"), RING(WALLWOMAN, .075, fc + .2, ax - .3, "Can’t watch"),
        RING(EXEC, .13, ax + .2, b - .6, "The executioner", "left")])]
    ng, bs, s3 = c("S0.2", "It hangs"), c("S0.2", "best-loved"), c("S0.3")
    sh.append((b - .3, "img", CB("delaroche_jane", s3 - b + .3, .5, .84, 11), [
        CH(ng, bs - .3, "National Gallery, London", y=BOT), CH(bs, s3 - .4, "One of Britain’s best-loved paintings", y=BOT)]))
    ef, ls, fr_, pn, ch_ = c("S0.3", "It is about eight feet"), c("S0.3", "It shows the last minutes"), c("S0.3", "But the painter was French"), c("S0.3", "he painted it nearly"), c("S0.3", "and he changed almost")
    s4 = c("S0.4")
    sh.append((s3 - .3, "paint", PB([(s3 - .3, (.5, .47, 1.0), 0)]), [SCALE(ef - .2, ls - .1)]))
    sh.append((ls - .3, "paint", PB([(ls - .3, (.457, .46, .55), 0), (ls + 1.5, (.46, .50, .45), 5.0)]), [
        ROW([(ls, "The last minutes"), (c("S0.3", "of a teenage queen"), "of a teenage queen")], fr_ - .4)]))
    sh.append((fr_ - .3, "paint", PB([(fr_ - .3, (.5, .5, 1.0), 0), (pn, (.5, .48, .95), 6.0)]), [
        CH(fr_ + .1, pn - .4, "The painter: Paul Delaroche, French"), FOCUS(pn + .2, ch_ - .3, "1833", "Painted nearly 300 years after the real scene", 150),
        CH(ch_, s4 - .4, "He changed almost everything")]))
    fy, bd = c("S0.4", "For about forty-five years"), c("S0.4", "believed to be destroyed")
    sh.append((s4 - .3, "paint", PB([(s4 - .3, (.5, .52, .9), 0), (fy, (.5, .56, .75), 5.0)]), [
        CH(s4 + .3, fy - .4, "Not even the strangest part"), FOCUS(fy + .2, c("S0.5") - .4, "About 45 years", "Believed destroyed", 120)]))
    s5, ba, cv = c("S0.5"), c("S0.5", "A basement"), c("S0.5", "And a canvas")
    sh.append((s5 - .3, "paint", PB([(s5 - .3, (.5, .6, .9), 0), (ba, (.5, .75, .6), 6.0)]), [
        D.FLOOD(s5, c("S0.6") - .3), ROW([(s5, "A flood"), (ba, "A basement"), (cv, "A canvas, rolled up and forgotten")], c("S0.6") - .5)]))
    s6, wy = c("S0.6"), c("S0.6", "And why did")
    sh.append((s6 - .3, "paint", PB([(s6 - .3, (.457, .45, .5), 0), (s6 + 1.0, (.457, .43, .34), 6.0)]), [
        CH(s6 + .2, wy - .4, "Who was she?", serif=True, size=64), CH(wy, c("S0.7") - .4, "Why would a French painter care about an English girl?")]))
    s7, gl = c("S0.7"), c("S0.7", "a girl who loved books")
    sh.append((s7 - .3, "paint", PB([(s7 - .3, (.457, .43, .34), 0), (s7 + .5, (.457, .43, .26), 6.0)]), [CH(gl, dur + 1.0, "A girl who loved books", serif=True, size=64)]))
    return sh


def plan1(c, dur):
    a, gg, hs, ck, ed = c("S1.1"), c("S1.1", "She was a great-granddaughter"), c("S1.1", "King Henry the Seventh"), c("S1.1", "which made her a cousin"), c("S1.1", "Edward the Sixth")
    b, my, el, bf = c("S1.2"), c("S1.2", "Mary and Elizabeth"), c("S1.2", "Elizabeth, came"), c("S1.2", "came before her")
    s3, s4 = c("S1.3"), c("S1.4")
    sh = [(0, "img", CB("streatham_jane", gg - a + .3, .5, .72, 4), [
        CREDIT(.4, gg - .4, "Lady Jane Grey, the Streatham portrait, 1590s"), CH(a + .2, gg - .4, "Jane Grey, born around 1537", serif=True, size=60, y=BOT)])]
    tr = {"jg": gg + .3, "h7": hs, "mt": hs + .9, "fb": hs + 1.6, "h8": ck + .1, "ed": ed, "ma": my, "el": el}
    sh.append((gg - .3, "dia", D.tree_base(tr, [(my + .3, "ma", "Next in line"), (el + .3, "el", "Then"), (bf, "jg", "Then Jane")]), [
        CH(hs - .2, ck - .4, "Great-granddaughter of Henry VII", y=H - s(100)), CH(ck + .6, b - .4, "A cousin of the young king", y=H - s(100))]))
    sh.append((s3 - .3, "img", CB("streatham_jane", c("S1.7") - s3, .27, .82, 4), [
        CREDIT(s3, s4 + 4, "Lady Jane Grey, the Streatham portrait, 1590s"),
        SIDE(s3 + .1, s4 - .4, [RW("A noble girl"), RS("with a very good education", 46, 22)]),
        SIDE(s4 + .2, c("S1.4", "The family was out") + 4.0, [RW("Bradgate, 1550"), RS("Scholar Roger Ascham visits"), RS("He finds Jane alone,", 44, 6), RS("reading Plato in Greek", 44, 6)]),
        CH(c("S1.4", "The family was out"), c("S1.5") - .4, "The family was out hunting", x=W * .70, y=H * .80),
        CH(c("S1.5") + .1, c("S1.6") - .3, "Plato, instead of hunting?", x=W * .70, y=H * .80, serif=True, size=60),
        SIDE(c("S1.6") + .1, c("S1.6", "He wrote that she told") - .3, [RW("Ascham\u2019s own story")], cy=.38),
        CH(c("S1.6", "He wrote that she told"), c("S1.6", "He also wrote") - .3, "She loved her books more than any sport", x=W * .70, y=H * .80),
        SIDE(c("S1.6", "He also wrote"), c("S1.6", "That is one man") - .3, [RW("Her parents were harsh"), RS("says Ascham", 44, 22)], cy=.38),
        SIDE(c("S1.6", "That is one man"), c("S1.6", "it has shaped") - .3, [RW("One man\u2019s account"), RS("not a court record", 46, 22)], cy=.38),
        CH(c("S1.6", "it has shaped"), c("S1.7") - .3, "Yet it shapes how we picture her", x=W * .70, y=H * .80)]))
    s7, s8, hold = c("S1.7"), c("S1.8"), c("S1.8", "Hold on to that")
    sh.append((s7 - .3, "paint", PB([(s7 - .3, (.457, .44, .55), 0), (s8 - .2, (.457, .43, .40), 3.0), (hold, (.457, .43, .32), 5.0)]), [
        CH(s7 + .2, s8 - .4, "A girl in her early teens"),
        ROW([(s8 + .5, "A committed Protestant"), (c("S1.8", "in an England where"), "In an England where religion was life or death")], hold - .3),
        FOCUS(hold + .2, dur - .8, "Her faith", "will matter more than her crown", 140)]))
    return sh


def plan2(c, dur):
    a, b, ed, ml, ca = c("S2.1"), c("S2.2"), c("S2.2", "Edward the Sixth"), c("S2.2", "half-sister Mary"), c("S2.2", "a devout Catholic")
    sh = [(0, "paint", PB([(0, (.457, .43, .34), 0), (a + 1.0, (.457, .46, .5), 6.0)]), [CH(a + .3, b - .4, "A bookish girl, a queen?", serif=True, size=64)])]
    s3, s4 = c("S2.3"), c("S2.4")
    sh.append((b - .3, "img", D_split([("edward_vi", ed - .3, "Edward VI, aged 15, very sick"), ("mary_i", ml, "Mary: next in line, a devout Catholic")], s4 - b + .3), [
        CREDIT(ed, s4 - .4, "Edward VI, c. 1546, attributed to William Scrots"), CREDIT(ml, s4 - .4, "Mary I, by Antonis Mor, 1554", 1),
        CH(c("S2.3", "Protestants"), s4 - .4, "His advisers, Protestants, feared she would undo everything", y=BOT)]))
    f1, f2, f3 = c("S2.4", "It first left"), c("S2.4", "Then it was changed"), c("S2.4", "and Mary and Elizabeth")
    s5 = c("S2.5")
    sh.append((s4 - .3, "img", CB("devise", s5 - s4 + .3, .30, .86, 5), [
        CREDIT(s4 + .2, s5 - .4, "Edward VI’s “devise for the succession”, 1553 (Inner Temple)"),
        CH(s4 + .3, f1 - .3, "The “devise for the succession”", x=W * .70, y=H * .70, serif=True, size=60),
        SIDE(f1, f2 - .3, [RW("First draft"), RS("The crown to any sons", 46, 22), RS("of Jane’s mother", 46, 6)]),
        SIDE(f2, f3 - .3, [RW("Changed"), RS("The crown to Jane herself", 46, 22)]),
        SIDE(f3, s5 - .4, [RW("Cut out"), RS("Mary and Elizabeth,", 46, 22), RS("called illegitimate", 46, 6)])]))
    s6, ps, ot, ns = c("S2.6"), c("S2.6", "Some see a plot"), c("S2.6", "Others think"), c("S2.6", "We cannot be sure")
    s7, s8 = c("S2.7"), c("S2.8")
    sh.append((s5 - .3, "img", CB("northumberland", s8 - s5 + .3, .30, .84, 6), [
        CREDIT(s5 + .2, s8 - .4, "John Dudley, Duke of Northumberland (portrait at Knole)"),
        CH(s5 + .3, s6 - .3, "Whose idea was it?", x=W * .70, y=H * .50, serif=True, size=72),
        SIDE(ps, ot - .3, [RW("A plot by Dudley?"), RS("Duke of Northumberland, the most", 44, 22), RS("powerful man in the government", 44, 6)]),
        SIDE(ot, ns - .3, [RW("Or Edward’s own plan?"), RS("with Dudley carrying it out", 46, 22)]),
        SIDE(ns, s7 + 2.5, [RW("We cannot be sure")]),
        CH(s7 + .2, s8 - .4, "But we do know what Dudley did next", x=W * .70, y=H * .80)]))
    mm, ac, s9 = c("S2.8", "In late May"), c("S2.8", "Accounts differ"), c("S2.9")
    sh.append((s8 - .3, "dia", K.dark_base(9), [
        CARD(mm, ac - .3, [("LATE MAY 1553", "sans_bold", 36, WARM, 0), ("Jane marries", "serif_semi", 96, CREAM, 26), ("Guildford Dudley", "serif_semi", 96, CREAM, 8), ("Northumberland’s son", "sans_demi", 44, WARM, 22)], dim=False),
        CARD(ac, s9 - .4, [("Accounts differ on the date", "serif_semi", 80, CREAM, 0), ("Jane is thought to have opposed the match", "sans_demi", 44, WARM, 24)], dim=False)]))
    s6j, kt, tj = c("S2.10", "On the sixth of July"), c("S2.10", "His death was kept secret"), c("S2.10", "On the tenth of July")
    sh.append((s9 - .3, "dia", D.tl_base(1, 24, JULY_TICKS, [(s6j, 6, "6 July", "Edward VI dies", 0, "r"), (tj, 10, "10 July", "Jane is proclaimed queen", 1, "c")],
                                           [(kt, 6, 10, "Death kept secret", 0)]), [CH(c("S2.10", "Then Jane was told"), tj - .4, "Jane is told she is queen", y=BOT)]))
    return sh


JULY_TICKS = [(v, str(v) if v in (1, 6, 10, 15, 19, 24) else None, v in (1, 6, 10, 15, 19, 24)) for v in range(1, 25)]


def D_split(items, dur):
    return K.split_base(items, dur, .60, 2)


def plan3(c, dur):
    a, tn, nn, th = c("S3.1"), c("S3.2", "From her proclamation"), c("S3.2", "to the nineteenth"), c("S3.2", "Some historians count thirteen")
    s3 = c("S3.3")
    ev = [(-5, 6, "6 July", "Edward VI dies", 0, "r"), (-4.5, 10, "10 July", "Jane is proclaimed queen", 1, "c"), (nn, 19, "19 July", "Jane is deposed", 0, "r")]
    br = [(nn + .3, 10, 19, "9 days: the Nine Days’ Queen", 0), (th + .3, 6, 19, "13 days, counted from Edward’s death", 1)]
    sh = [(0, "dia", D.tl_base(1, 24, JULY_TICKS, ev, br), [CH(a + .2, tn - .4, "The Nine Days’ Queen", serif=True, size=72, y=BOT), CH(c("S3.2", "Both numbers are used"), s3 - .3, "Both numbers are used", y=BOT)])]
    s4, ml, pp, on, tl_ = c("S3.4"), c("S3.4", "Mary had left"), c("S3.4", "People saw her"), c("S3.4", "On the nineteenth"), c("S3.4", "Two days later")
    s5 = c("S3.5")
    sh.append((s3 - .3, "img", CB("mary_i", s5 - s3 + .3, .30, .84, 7), [
        CREDIT(s3 + .2, s5 - .4, "Mary I, by Antonis Mor, 1554"),
        CH(s3 + .3, s4 - .3, "What happened on 19 July?", x=W * .70, y=H * .50, serif=True, size=64),
        SIDE(ml, pp - .3, [RW("Mary raises support"), RS("across England", 46, 22)]),
        SIDE(pp, on - .3, [RW("Seen as the rightful heir"), RS("Jane’s own councillors switch sides", 44, 22)]),
        SIDE(on, tl_ - .3, [RW("19 July", 90), RS("The council proclaims Mary queen", 46, 18)]),
        SIDE(tl_, s5 - .4, [RW("21 July", 90), RS("Northumberland is arrested", 46, 18)])]))
    s6, pr, nv = c("S3.6"), c("S3.6", "This time as prisoners"), c("S3.6", "In November")
    s7 = c("S3.7")
    sh.append((s5 - .3, "img", CV("hollar_tower", (.5, .5, 1.0), (.56, .52, .78), s7 - s5 + .3), [
        CREDIT(s5 + .2, s7 - .4, "The Tower of London, by Wenceslaus Hollar (Cleveland Museum of Art)"),
        CH(s5 + .1, s6 + 1.0, "And Jane?", serif=True, size=72),
        CH(c("S3.6", "She and Guildford"), pr - .3, "Already inside the Tower of London"), CH(pr, nv - .3, "This time as prisoners, not royalty"),
        FOCUS(nv + .3, s7 - .4, "November 1553", "Tried for treason and sentenced to death", 130)]))
    s8, hl, mw, lv, s9 = c("S3.8"), c("S3.8", "The sentence was put on hold"), c("S3.8", "Many historians think"), c("S3.8", "Jane might have lived"), c("S3.9")
    sh.append((s7 - .3, "paint", PB([(s7 - .3, (.457, .45, .55), 0), (s8, (.457, .44, .40), 3.0), (lv, (.457, .43, .30), 5.0)]), [
        CH(s7 + .2, s8 - .4, "But she was not executed then"), CH(hl, mw - .3, "The sentence was put on hold"),
        CH(mw, lv - .3, "Mary may not have wanted to kill a teenage cousin"), CH(lv, s9 - .3, "Jane might have lived, quietly, for years"),
        CH(s9 + .1, dur + 1.0, "So what changed?", serif=True, size=72)]))
    return sh


NOV_TICKS = [(0, "Nov 1553", True), (30, "Dec", True), (61, "Jan 1554", True), (92, "Feb", True)] + [(v, None, False) for v in range(0, 107, 10) if v not in (0, 30, 60, 90)]


def plan4(c, dur):
    s1, rb, wy = c("S4.1"), c("S4.1", "a rebellion broke out"), c("S4.1", "It is called")
    s2, s3 = c("S4.2"), c("S4.3")
    ol = c("S4.1", "And one of its leaders")
    sh = [(0, "dia", D.tl_base(0, 108, NOV_TICKS, [(s1 + .3, 12, "13 Nov 1553", "Jane sentenced to death", 0, "c"), (rb, 94, "Early Feb 1554", "Wyatt’s Rebellion", 0, "r")]),
                         [CH(rb, wy - .3, "Against Mary’s plan to marry a Spanish prince", y=BOT)])]
    sh.append((wy - .3, "img", CB("wyatt_junior", s3 - wy + .3, .30, .84, 8), [
        CREDIT(wy, s3 - .4, "Sir Thomas Wyatt the Younger, leader of the rebellion (portrait)"),
        SIDE(wy + .1, ol - .3, [RW("Wyatt’s Rebellion"), RS("Against Mary’s Spanish marriage", 44, 22)]),
        SIDE(ol, s2 - .2, [RW("One of its leaders"), RS("was Jane’s father", 46, 22)]),
        CH(s2 + .1, s3 - .3, "The daughter pays for what her father did", x=W * .70, y=H * .50, serif=True, size=56)]))
    fk, tr_, wr, dl, pr_, nw = c("S4.3", "Mary sent one"), c("S4.3", "He tried to bring"), c("S4.3", "the argument was written"), c("S4.3", "Her execution was put off"), c("S4.3", "Some accounts say"), c("S4.3", "Jane would not")
    s4, s5 = c("S4.4"), c("S4.5")
    sh.append((s3 - .3, "dia", K.dark_base(10), [
        CH(s3 + .3, fk - .4, "Jane is now too dangerous to keep alive", serif=True, size=60),
        CARD(fk, tr_ - .3, [("JOHN FECKENHAM", "sans_bold", 36, WARM, 0), ("Mary’s own chaplain", "serif_semi", 90, CREAM, 26), ("sent to Jane’s cell", "sans_demi", 44, WARM, 20)], dim=False),
        CARD(tr_, wr - .3, [("His mission", "serif_semi", 90, CREAM, 0), ("Bring Jane back to the Catholic faith", "sans_demi", 46, WARM, 22)], dim=False),
        CARD(wr, dl - .3, [("They argued", "serif_semi", 90, CREAM, 0), ("The argument was written down and printed after her death", "sans_demi", 42, WARM, 22)], dim=False),
        CARD(dl, nw - .3, [("Execution put off", "serif_semi", 90, CREAM, 0), ("a few days, so he could try", "sans_demi", 46, WARM, 22), ("Some accounts say her life was the price", "sans_demi", 40, SUB, 22)], dim=False),
        CARD(nw, s4 + 1.4, [("Jane would not", "serif_semi", 110, CREAM, 0)], dim=False)]))
    sh.append((s4 - .3, "img", CV("hollar_tower", (.45, .5, .8), (.35, .5, .6), s5 - s4 + 4), [
        CREDIT(s4 + .3, s5 + 3.5, "The Tower of London, by Wenceslaus Hollar (Cleveland Museum of Art)"),
        CH(s4 + .2, s5 - .3, "She chose her faith", serif=True, size=72), CH(s5 + .2, s5 + 3.5, "Morning of 12 February 1554", serif=True, size=60)]))
    gh, gs, ex, pt, wk, bk = c("S4.5", "her husband Guildford"), c("S4.5", "Jane was spared that"), c("S4.5", "Her execution took place"), c("S4.5", "a patch of grass"), c("S4.5", "She walked there"), c("S4.5", "One eyewitness chronicle")
    s6 = c("S4.6")
    sh.append((gh - .3, "dia", D.tower_base(c("S4.5", "beheaded on Tower Hill"), ex + .3, wk), [
        CH(gh, gs - .3, "12 February: Guildford is beheaded", y=BOT), CH(gs, ex - .3, "Jane was spared a public execution", y=BOT),
        CH(wk + .2, bk - .3, "With Feckenham and two of her women", y=BOT), CH(bk, s6 - .3, "One chronicle: she carried a book and prayed", y=BOT)]))
    bf, nf, wd, sg, ll = c("S4.7", "At the end"), c("S4.7", "And she could not find"), c("S4.7", "What shall I do"), c("S4.7", "Someone guided her"), c("S4.7", "Lord, into thy hands")
    s8 = c("S4.8")
    sh.append((s6 - .3, "paint", PB([(s6 - .3, (.47, .72, .55), 0), (bf - .3, (.457, .40, .32), 1.6), (nf - .3, (.42, .70, .48), 1.6), (wd - .2, (.46, .62, .55), 2.4),
                                     (ll - .3, (.457, .45, .45), 2.0)]), [
        CH(s6 + .1, bf - .3, "What happened at the block?", serif=True, size=60),
        CARD(wd, sg - .3, [("“What shall I do?", "serif_semi", 96, CREAM, 0), ("Where is the block?”", "serif_semi", 96, CREAM, 8), ("Her words, as given by the National Gallery", "sans_demi", 40, WARM, 28)]),
        CARD(ll, s8 - .4, [("“Lord, into thy hands", "serif_semi", 90, CREAM, 0), ("I commend my spirit.”", "serif_semi", 90, CREAM, 8), ("Her last words, according to the London Museum", "sans_demi", 40, WARM, 28)])]))
    s9, sx, el_ = c("S4.9"), c("S4.9", "Sixteen or seventeen"), c("S4.9", "Eleven days later")
    s10 = c("S4.10")
    sh.append((s8 - .3, "paint", PB([(s8 - .3, (.457, .45, .45), 0), (s9, (.457, .44, .36), 4.0)]), [
        CH(s8 + .1, sx - .3, "How old was she?", serif=True, size=64), FOCUS(sx, el_ - .3, "16 or 17", "Sources disagree", 160),
        CH(el_, s10 - .3, "11 days later: her father is executed")]))
    bl, hr, mo = c("S4.10", "the blindfold"), c("S4.10", "the hands reaching out"), c("S4.10", "is the moment")
    sh.append((s10 - .3, "paint", PB([(s10 - .3, (.457, .45, .45), 0), (bl - .3, (.457, .42, .34), 1.5), (hr - .3, (.41, .58, .45), 1.6), (mo - .2, (.5, .5, .85), 2.0)]), [
        RING(BLIND, .035, bl, hr - .2), RING(HANDS, .085, hr, mo - .1), CH(mo, dur + 1.0, "The moment the painter chose", serif=True, size=64)]))
    return sh


YEAR_TICKS = [(v, str(v) if v % 50 == 0 else None, v % 50 == 0) for v in range(1830, 1981, 10)]


def plan5(c, dur):
    s1, bn, fm = c("S5.1"), c("S5.1", "he was one of the most famous"), c("S5.1", "known for huge")
    s2, s3 = c("S5.2"), c("S5.3")
    sh = [(0, "img", CB("delaroche_self", s2 - s1 + .3, .5, .84, 9), [
        CREDIT(.4, s2 - .4, "Paul Delaroche, self-portrait"), CH(s1 + .2, bn - .3, "Paul Delaroche, born 1797", serif=True, size=60),
        CH(bn, fm - .3, "One of the most famous painters in France"), CH(fm, s2 - .3, "Huge, realistic pictures of famous scenes from history")])]
    jr, ch10, lx, ma = c("S5.3", "In eighteen thirty"), c("S5.3", "And not long before"), c("S5.3", "Louis the Sixteenth"), c("S5.3", "Marie Antoinette")
    s4 = c("S5.4")
    sh.append((s2 - .3, "dia", K.dark_base(11), [CH(s2 + .1, s3 - .3, "Why would a French painter care about English queens?", serif=True, size=60),
                                                   CH(s3 + .1, jr - .3, "Because of what had just happened in France")]))
    sh.append((jr - .3, "img", CB("liberty_delacroix", ch10 - jr + .3, .5, .84, 12), [
        CREDIT(jr, ch10 - .3, "Liberty Leading the People, by Delacroix, 1830"), CH(jr + .3, ch10 - .3, "1830: the July Revolution throws out King Charles X", y=BOT)]))
    sh.append((ch10 - .3, "img", CV("louis_xvi_exec", (.5, .5, 1.0), (.55, .52, .8), ma - ch10 + .6), [
        CREDIT(ch10, ma - .3, "The execution of Louis XVI, 1793 (print, Bibliothèque nationale de France)"), CH(ch10 + .2, ma - .3, "France had executed its own king, Louis XVI", y=BOT)]))
    sh.append((ma - .3, "img", CB("marie_antoinette_exec", s4 - ma + .3, .5, .84, 13), [
        CREDIT(ma, s4 - .3, "The execution of Marie Antoinette, 1793 (anonymous print)"), CH(ma + .2, s4 - .3, "And its queen, Marie Antoinette", y=BOT)]))
    s5, ng, mq, pr_, jf, dk = c("S5.5"), c("S5.5", "That is the argument"), c("S5.5", "Some writers see"), c("S5.5", "Delaroche had already painted"), c("S5.5", "Lady Jane Grey followed"), c("S5.5", "Dark rooms")
    s6 = c("S5.6")
    sh.append((s4 - .3, "paint", PB([(s4 - .3, (.457, .47, .55), 0), (s4 + .8, (.457, .50, .50), 5.0)]), [
        CH(s4 + .2, s5 - .3, "An English queen on a scaffold was really a French story", size=46), CH(s5 + .2, mq - .3, "The National Gallery’s own exhibition makes this argument", size=46)]))
    sh.append((mq - .3, "img", CB("marie_antoinette_exec", pr_ - mq + .3, .5, .84, 13), [
        CREDIT(mq, pr_ - .3, "The execution of Marie Antoinette, 1793 (anonymous print)"), CH(mq + .2, pr_ - .3, "Some writers see Marie Antoinette in the picture too", y=BOT)]))
    sh.append((pr_ - .3, "img", CB("princes_tower", jf - pr_ + .3, .5, .84, 14), [
        CREDIT(pr_, jf - .3, "The Princes in the Tower, by Delaroche, 1830"), CH(pr_ + .3, jf - .3, "First: the Princes in the Tower, 1831", y=BOT)]))
    sh.append((jf - .3, "dia", D.tl_base(1790, 1840, [(v, str(v) if v % 10 == 0 else None, v % 10 == 0) for v in range(1790, 1841, 5)] , [
        (-5, 1793, "1793", "The king and queen executed", 0, "l"), (-5, 1830, "1830", "July Revolution", 0, "r"), (jf - .1, 1831, "1831", "Princes in the Tower", 1, "c"), (jf + .5, 1833, "1833", "Lady Jane Grey", 0, "l")], []), [
        CH(jf + .2, dk - .3, "Then Lady Jane Grey, 1833", y=BOT), ROW([(dk, "Dark rooms"), (dk + .9, "Innocent victims"), (c("S5.5", "the Tower of London"), "The Tower of London")], s6 - .3, y=BOT)]))
    s7, dm = c("S5.7"), c("S5.7", "A Russian industrialist")
    s8 = c("S5.8")
    sh.append((s6 - .3, "img", CV("salon_heim", (.5, .5, 1.0), (.55, .55, .75), dm - s6 + .6), [
        CREDIT(s6, dm - .3, "Prize-giving at the Paris Salon of 1824, by François Joseph Heim"), CH(s6 + .1, s7 - .3, "And people loved it", serif=True, size=64, y=BOT),
        CH(s7 + .1, dm - .3, "Paris Salon, 1834: a huge success", y=BOT)]))
    sh.append((dm - .3, "img", CB("demidov", s8 - dm + .3, .5, .84, 15), [
        CREDIT(dm, s8 - .3, "Anatoly Demidov, portrait by Karl Bryullov, 1831-32"), CH(dm + .2, s8 - .3, "Bought by the Russian industrialist Anatoly Demidov", y=BOT)]))
    s9, us, nh, sto = c("S5.9"), c("S5.9", "He used historical sources"), c("S5.9", "But he was not a historian"), c("S5.9", "He was a storyteller")
    sh.append((s8 - .3, "paint", PB([(s8 - .3, (.5, .5, .9), 0), (us - .2, (.40, .55, .55), 3.0), (sto - .3, (.5, .5, .9), 3.0)]), [
        CH(s8 + .1, us - .3, "Did he try to get it right?", serif=True, size=60), ROW([(us, "Historical sources"), (c("S5.9", "he may have visited"), "Maybe a visit to the Tower")], nh - .3),
        CH(nh, sto - .3, "Not a historian"), CH(sto, dur + 1.0, "A storyteller with a brush", serif=True, size=64)]))
    return sh


def plan6(c, dur):
    s1, s2, ou, dk, ng = c("S6.1"), c("S6.2"), c("S6.2", "The real execution"), c("S6.2", "Delaroche put it"), c("S6.2", "The National Gallery says")
    s3, s4 = c("S6.3"), c("S6.4")
    sh = [(0, "paint", PB([(0, (.457, .45, .4), 0), (s2 - .3, (.5, .5, 1.0), 2.0), (dk - .3, (.55, .22, .55), 2.2), (ng - .3, (.5, .5, 1.0), 2.0)]), [
        CH(s1 + .1, ou - .3, "So what did he change?", serif=True, size=64), CH(ou, dk - .3, "The real thing: outdoors, in daylight, on Tower Green"),
        RING((.55, .22), .13, dk + .6, ng - .3, "Heavy Norman arches", "left"), CH(ng, s3 - .3, "Theatrical light, life-size figures", y=BOT)])]
    pl, fr_, ps = c("S6.4", "A raised wooden platform"), c("S6.4", "Some writers point out"), c("S6.4", "Again, a French painter")
    s5 = c("S6.5")
    sh.append((s3 - .3, "paint", PB([(s3 - .3, (.5, .5, .9), 0), (pl - .2, (.62, .84, .75), 2.4), (fr_, (.62, .80, .70), 5.0)]), [
        CH(s3 + .1, s4 - .3, "And the scaffold?", serif=True, size=64), CH(pl, fr_ - .3, "A raised platform draped in black cloth"),
        CH(fr_, ps - .3, "It looks more like the French Revolution than Tudor England", size=44), CH(ps, s5 - .3, "A French painter, thinking French thoughts")]))
    s6, ds, oc, sw, kn = c("S6.6"), c("S6.6", "Her dress and her blindfold"), c("S6.6", "Her outer clothing"), c("S6.6", "The clean straw"), c("S6.6", "According to Ghislaine Kenyon")
    s7 = c("S6.7")
    sh.append((s5 - .3, "paint", PB([(s5 - .3, (.5, .5, .9), 0), (s6, (.42, .58, .62), 2.4), (oc - .3, (.20, .62, .55), 2.0), (sw - .3, (.52, .80, .6), 2.0), (kn - .3, (.46, .55, .85), 2.4)]), [
        CH(s5 + .1, s6 - .3, "What about the white?", serif=True, size=64), SPOT((.42, .58), s6 + .2, oc - .3),
        CH(s6 + .3, oc - .3, "She is the brightest thing in the picture"), RING(CLOTHES, .09, oc, sw - .3, "Her outer clothing, already gone", "right"),
        RING(STRAW, .12, sw, kn - .2, "Clean straw, to soak up blood", "left"),
        CH(kn, c("S6.6", "make us imagine") - .3, "Ghislaine Kenyon, National Gallery", y=BOT), CH(c("S6.6", "make us imagine"), s7 - .3, "These details make us imagine what happens next", y=BOT)]))
    s8, br, sl, ex = c("S6.8"), c("S6.8", "The Lieutenant of the Tower"), c("S6.8", "One lady has slumped"), c("S6.8", "Even the executioner")
    s9 = c("S6.9")
    sh.append((s7 - .3, "paint", PB([(s7 - .3, (.5, .5, .9), 0), (s8, (.5, .40, .5), 2.4), (br - .3, (.52, .40, .40), 2.0), (sl - .3, (.20, .45, .55), 2.2), (ex - .3, (.80, .40, .50), 2.2)]), [
        CH(s7 + .1, s8 - .3, "And the other people?", serif=True, size=64), CH(s8 + .2, br - .3, "Each one plays a part, like an actor"),
        RING(BRYDGES, .07, br, sl - .3, "The Lieutenant of the Tower", "right"), RING(COLLAPSED, .09, sl, c("S6.8", "The other faces") - .2, "Slumped to the floor", "right"),
        RING(WALLWOMAN, .075, c("S6.8", "The other faces"), ex - .3, "Faces the wall", "right"), RING(EXEC, .13, ex, s9 - .3, "Does not want to be there", "left")]))
    s10, tt, bk_, wm, of_, qn = c("S6.10"), c("S6.10", "More than you might think"), c("S6.10", "The blindfold"), c("S6.10", "her two women"), c("S6.10", "an officer of the Tower"), c("S6.10", "Even her desperate question")
    s11 = c("S6.11")
    sh.append((s9 - .3, "paint", PB([(s9 - .3, (.5, .5, .95), 0), (bk_ - .3, (.457, .40, .34), 1.6), (wm - .3, (.20, .50, .65), 2.0), (of_ - .3, (.5, .45, .70), 2.0), (qn - .2, (.457, .60, .62), 2.2)]), [
        CH(s9 + .1, s10 - .3, "Is anything in it true?", serif=True, size=64), CH(tt, bk_ - .3, "More than you might think"),
        RING(BLIND, .035, bk_, wm - .3, "The blindfold"), RING(BLOCK, .08, bk_ + 1.0, wm - .3, "The block", "left"), RING(COLLAPSED, .09, wm, of_ - .3, "Two women", "right"),
        RING(BRYDGES, .07, of_, qn - .3, "An officer of the Tower", "right"), CH(qn, s11 - .3, "Even her desperate question comes from the old accounts", size=44, y=BOT)]))
    s12, fk, nt = c("S6.12"), c("S6.12", "Feckenham, the priest"), c("S6.12", "Delaroche took people away")
    s13 = c("S6.13")
    sh.append((s11 - .3, "paint", PB([(s11 - .3, (.5, .5, .95), 0), (fk, (.62, .5, .9), 6.0), (nt, (.457, .45, .5), 2.2)]), [
        CH(s11 + .1, fk - .3, "And what’s missing?", serif=True, size=64),
        FOCUS(fk + .2, nt - .3, "Missing: Feckenham", "The priest who really walked with her", 120), CH(nt, s13 - .3, "One blindfolded girl fills the whole canvas")]))
    s14, ls, fl = c("S6.14"), c("S6.13", "So it’s less") if False else c("S6.13"), c("S6.14", "he painted the feeling")
    sh.append((s13 - .3, "paint", PB([(s13 - .3, (.457, .45, .5), 0), (s14, (.5, .5, .9), 3.0), (fl, (.457, .45, .45), 3.0)]), [
        CARD(s13 + .1, s14 - .4, [("Less a record", "serif_semi", 100, CREAM, 0), ("than a feeling", "serif_semi", 100, CREAM, 6)]),
        CH(s14 + .1, fl - .3, "He painted the feeling so well…"), CH(fl, dur + 1.0, "…it became the way Jane died", serif=True, size=60)]))
    return sh


def plan7(c, dur):
    s1, s2, c92, c02 = c("S7.1"), c("S7.2"), c("S7.2", "In eighteen ninety-two"), c("S7.2", "In nineteen oh two")
    ls_, s3 = c("S7.2", "less than a quarter"), c("S7.3")
    sh = [(0, "paint", PB([(0, (.457, .45, .5), 0), (s1 + .5, (.5, .5, .9), 3.0)]), [K.DESAT(s1 + .3, 9e9, .8), CH(s1 + .1, s2 - .3, "And then it disappeared", serif=True, size=64)])]
    ticks = YEAR_TICKS
    sh.append((s2 - .3, "dia", D.tl_base(1825, 1980, ticks, [(-5, 1833, "1833", "Painted", 0, "l"), (c92, 1892, "1892", "Sold for \u00a31,575", 0, "r")], []), [
        CH(s2 + .2, c92 - .3, "After Delaroche: private collections", y=BOT)]))
    sh.append((ls_ - .3, "img", CB("landseer_monarch", c02 - ls_ + .3, .5, .82, 16), [
        CREDIT(ls_, c02 - .3, "The Monarch of the Glen, by Edwin Landseer"), CH(ls_ + .2, c02 - .3, "Less than a quarter of the price of a Landseer at the same sale", size=44, y=BOT)]))
    sh.append((c02 - .3, "dia", D.tl_base(1825, 1980, ticks, [(-5, 1833, "1833", "Painted", 0, "l"), (-5, 1892, "1892", "Sold for \u00a31,575", 0, "r"), (c02, 1902, "1902", "Left to the National Gallery", 1, "l")], []), []))
    s4, tt, fd, ep, ju = c("S7.4"), c("S7.4", "went into storage"), c("S7.4", "On the seventh of January"), c("S7.4", "According to the National Gallery"), c("S7.4", "The Delaroche was thought")
    s5 = c("S7.5")
    sh.append((s3 - .3, "paint", PB([(s3 - .3, (.5, .5, .9), 0), (tt, (.5, .55, .8), 6.0)]), [
        CH(s3 + .1, s4 - .3, "Then fashion changed", serif=True, size=64), CH(s4 + .2, tt - .2, "Realistic history painting falls out of favor"),
        CH(tt, fd - .3, "Into storage: the basement of the Tate Gallery"), D.FLOOD(fd - .2, ju + 1.0), FOCUS(fd + .2, ep - .3, "7 January 1928", "The River Thames floods the basement", 120),
        CH(ep, ju - .3, "18 paintings judged completely spoiled"), CH(ju, s5 - .3, "The Delaroche was thought to be one of them")]))
    f45, r73 = c("S7.5", "For forty-five years"), c("S7.6", "Until nineteen seventy-three")
    s6, jh, mr, rl = c("S7.6"), c("S7.6", "One account says"), c("S7.6", "hunting for a damaged"), c("S7.6", "found it rolled up inside")
    s7 = c("S7.7")
    sh.append((s5 - .3, "dia", D.roll_base("delaroche_jane", s5 - .1, 9e9, s7 - s5 + .3), [
        FOCUS(s5 + .1, s6 - .4, "45 years", "Lost and forgotten", 150),
        CH(r73 + .3, jh - .3, "1973: found rolled up and forgotten, almost perfect", y=BOT)]))
    sh.append((jh - .3, "img", CB("martin_pompeii", s7 - jh + 1.2, .5, .80, 17), [
        CREDIT(jh, s7 + 1.2, "The Destruction of Pompeii and Herculaneum, by John Martin, 1822"),
        CH(jh + .2, mr - .3, "Tate curator Christopher Johnstone", y=BOT), CH(mr, s7 - .3, "Looking for a damaged painting by John Martin", y=BOT),
        CH(s7 + .1, s7 + 1.2, "John Martin! We’ve covered him on this channel", y=BOT, size=44)]))
    s8, ft, nv, ey = c("S7.8"), c("S7.8", "he found two"), c("S7.8", "In nineteen seventy-five"), c("S7.8", "Today you can see it")
    s9 = c("S7.9")
    sh.append((s7 + 1.2, "dia", D.roll_base("delaroche_jane", -9, c("S7.8", "The Delaroche was in much better") - .3, s9 - s7, 18), [
        CH(c("S7.8", "Johnstone had been"), ft - .3, "Searching for one lost painting…", y=BOT), CH(ft, nv - .3, "…he found two", y=BOT, serif=True, size=60)]))
    sh.append((nv - .3, "img", CB("delaroche_jane", s9 - nv + .3, .5, .84, 19), [
        FOCUS(nv + .1, c("S7.8", "and it became popular") - .3, "1975", "Back on view at the National Gallery", 140), CH(c("S7.8", "and it became popular"), ey - .3, "Popular almost at once, especially with young visitors", y=BOT), CH(ey, s9 - .3, "Room 38, National Gallery, London", y=BOT)]))
    s10, s11, s12, v13 = c("S7.10"), c("S7.11"), c("S7.12"), c("S7.13")
    sh.append((s9 - .3, "paint", PB([(s9 - .3, (.5, .5, .95), 0), (s10, (.457, .45, .5), 3.0), (s11, (.5, .5, .9), 2.5), (s12, (.457, .43, .36), 3.0)]), [
        CH(s9 + .3, s10 - .3, "The girl dies. The painting is saved.", serif=True, size=60), CH(s10, s11 - .3, "By accident, and by a curator looking for something else"),
        CH(s11, s12 - .3, "What do we do with a painting that gets so much wrong?", size=46),
        CH(s12 + .3, c("S7.12", "loses her head") - .3, "A young woman, with no say in anything"), CH(c("S7.12", "loses her head"), c("S7.12", "That much is true") - .3, "Loses her head to other people’s politics"), CH(c("S7.12", "That much is true"), v13 - .3, "That much is true", serif=True, size=64)]))
    return sh


PLANS = {0: plan0, 1: plan1, 2: plan2, 3: plan3, 4: plan4, 5: plan5, 6: plan6, 7: plan7}


_PLAN = {}


def plan(ch):
    if ch not in _PLAN:
        c = Cue(ch); mk = c.mk; dur = seg_dur(ch, mk); K.FX.clear()
        shots = PLANS[ch](c, dur); shots.sort(key=lambda x: x[0]); fxl = list(K.FX)
        for st, _, base, _ in shots:
            base.t0 = st                                   # pictures move from the moment their shot starts
        for (t0, k0, _, _), (t1, k1, _, _) in zip(shots, shots[1:]):
            fxl.append((t1 - .05, "swish"))
        top = [FADE_IN(1.2), K.FADE_OUT(dur)] if ch == 0 else ([] if ch == 7 else [K.FADE_OUT(dur)])
        _PLAN[ch] = {"shots": shots, "dur": dur, "fx": fxl, "cues": c.used, "top": top}
    return _PLAN[ch]


def seg_dur(ch, mk):
    if ch == 7:                                           # the end screen starts with the last two paragraphs (question + subscribe)
        return round((LEAD + mk["para"]["S7.13"][0] - .25) * FPS) / FPS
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


CARD_CAM = {1: (.5, .18, .55), 2: (.85, .45, .5), 3: (.45, .85, .6), 4: (.5, .47, 1.0), 5: (.2, .4, .5), 6: (.5, .5, .95), 7: (.6, .2, .6)}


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
        for i, ln in enumerate(("Was Jane a victim,", "a martyr, or a pawn?")):
            tracked(d, (s(152), s(352 + 62 * i) + s(20) * (1 - p)), ln, font("sans_demi", 46), .02 * s(46), WARM)
        lay.putalpha(K.Image.eval(lay.getchannel("A"), lambda v: int(v * min(1, p)))); fr.alpha_composite(lay)
    for i, (x, y) in enumerate(END_BOXES):
        q = life(t, .6 + .25 * i, 9e9, .55, .45)
        glass(fr, (s(x), s(y), s(x + 854), s(y + 480)), q, (s(x + 427), s(y + 480)), lambda d, w, h: None, 24, lift=s(40))
        if q > 0:
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); tracked(ImageDraw.Draw(lay), (s(x + 900), s(y + 252)), ("Watch next", "More stories")[i], font("sans_demi", 40), .02 * s(40), SUB)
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
        fr = Image.blend(chapter_frame(7, ch7_dur + t), fr, smooth(t / .7))
    return M.fade_black(fr, (END_DUR - t) / 1.5)


# ================================================================== timeline
def timeline():
    segs = []; t = 0.0
    mk0 = marks(0); d0 = seg_dur(0, mk0); segs.append({"id": "ch0", "kind": "chapter", "ch": 0, "start": t, "dur": d0, "voice": voice_path(0), "voice_at": t + LEAD, "est": mk0["est"]}); t += d0
    segs.append({"id": "title", "kind": "title", "start": t, "dur": TITLE_DUR}); t += TITLE_DUR
    for ch in range(1, 8):
        segs.append({"id": f"card{ch}", "kind": "card", "ch": ch, "start": t, "dur": CARD_DUR}); t += CARD_DUR
        mk = marks(ch); d = seg_dur(ch, mk)
        segs.append({"id": f"ch{ch}", "kind": "chapter", "ch": ch, "start": t, "dur": d, "voice": voice_path(ch), "voice_at": t + LEAD, "est": mk["est"]}); t += d
    segs.append({"id": "end", "kind": "end", "start": t, "dur": END_DUR, "ch7": segs[-1]["dur"]})
    for x in segs:
        x["f0"] = round(x["start"] * FPS); x["n"] = round(x["dur"] * FPS)
    return segs


def title_frame(t):
    fr = K.paint_base([(0, (.5, .47, 1.0), 0), (.2, (.47, .50, .92), 6.0)])(t)[0]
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
            mk = marks(7); after = x["start"] + .25 + (mk["dur"] - mk["para"]["S7.13"][0]) + .5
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
        ins += ["-stream_loop", "-1", "-i", path]; k = n + j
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
                        "-map", label, "-ar", "48000", "-c:a", "pcm_s16le", dst], check=True, timeout=600)

    run(vins, ";".join(vf), "[voice]", vb)
    run(mins, ";".join(mf), "[music]", mb)
    run(["-i", mb, "-i", vb], "[0:a][1:a]sidechaincompress=threshold=0.07:ratio=2:attack=60:release=900:makeup=1[duck]", "[duck]", db_)
    run(["-i", vb, "-i", db_, "-i", os.path.join(WORK, "sfx.wav")],
        "[2:a]aresample=48000,aformat=channel_layouts=stereo[fx];[0:a][1:a][fx]amix=inputs=3:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[out]", "[out]", out)


def make_audio(tl):
    out = os.path.join(WORK, "mix.wav"); build_sfx(tl, os.path.join(WORK, "sfx.wav")); wins = lift_windows(tl); lifts = [3.0] * len(wins)
    for it in range(3):
        build_audio(tl, out, lifts); lv = [lufs(out, a + .6, b - a - 1.2) for _, a, b in wins]
        print("music-only levels (LUFS):", " ".join(f"{nm}={v:.1f}" for (nm, _, _), v in zip(wins, lv)))
        if all(-27.5 <= v <= -23.5 for v in lv) or it == 2:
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
def chunk(i, n, crf):
    tl = timeline(); total = tl[-1]["f0"] + tl[-1]["n"]; a, b = total * i // n, total * (i + 1) // n
    out = os.path.join(WORK, "chunks", f"c{i:02d}.mp4"); os.makedirs(os.path.dirname(out), exist_ok=True)
    p = subprocess.Popen([ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709",
                          "-colorspace", "bt709", out], stdin=subprocess.PIPE)
    for g in range(a, b):
        seg = [x for x in tl if x["f0"] <= g][-1]; p.stdin.write(frame_at(seg, (g - seg["f0"]) / FPS).tobytes())
    p.stdin.close(); p.wait(); print("chunk", i, "frames", a, b, "rc", p.returncode, flush=True)


def render(out, n):
    tl = timeline(); json.dump(tl, open(os.path.join(WORK, "timeline.json"), "w"), indent=1)
    crf = 17 if W >= 2560 else 23; t0 = time.time()
    procs = [subprocess.Popen([sys.executable, __file__, "chunk", str(i), str(n), str(crf), str(W)], cwd=WORK) for i in range(n)]
    mix = make_audio(tl)
    for p in procs:
        p.wait()
    print(f"frames done in {(time.time() - t0) / 60:.1f} min")
    lst = os.path.join(WORK, "chunks", "list.txt")
    with open(lst, "w") as fh:
        for i in range(n):
            fh.write("file '" + os.path.join(WORK, "chunks", f"c{i:02d}.mp4").replace("'", "'\\''") + "'\n")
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
