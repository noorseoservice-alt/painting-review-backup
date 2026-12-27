"""Anne of Cleves: cold open, title, chapters 1-9, chapter cards, end screen, timeline, sound, music and the parallel render.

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
NAMES = {0: "0-cold-open", 1: "1-widower-and-a-map", 2: "2-painter-goes-to-duren", 3: "3-reading-the-portrait", 4: "4-rochester", 5: "5-who-tricked-whom",
         6: "6-the-unraveling", 7: "7-the-painting-itself", 8: "8-wife-who-walked-away", 9: "9-ending"}
TITLES = {1: "A Widower and a Map", 2: "The Painter Goes to Düren", 3: "Reading the Portrait", 4: "Rochester", 5: "Who Tricked Whom?",
          6: "The Unraveling", 7: "The Painting Itself", 8: "The Wife Who Walked Away", 9: "A Question for You"}
CARD_DUR, TITLE_DUR, END_DUR, LEAD, TAIL, XF = 4.0, 6.5, 20.0, 0.5, 1.0, 0.5
MUSIC = [("ch0", "False Vacuum Decay - Density & Time.mp3", 10), ("card1", "Frame-Dragging - Density & Time.mp3", 10), ("card2", "EBB - Density & Time.mp3", 75),
         ("card3", "AETHER - Density & Time.mp3", 20), ("card4", "LEVEL - Density & Time.mp3", 0), ("card5", "Rapid Unscheduled Disassembly - Density & Time.mp3", 60),
         ("card6", "Laniakea - Density & Time.mp3", 50), ("card7", "Red Shift - Density & Time.mp3", 60), ("card8", "EBB - Density & Time.mp3", 120),
         ("card9", "False Vacuum Decay - Density & Time.mp3", 90)]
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
FACE, HEADDRESS, BAND, BROOCH = (.49, .19), (.49, .12), (.485, .105), (.685, .19)
CROSS, BODICE, HANDS, RINGS, SLEEVE, BLUEBG = (.51, .375), (.5, .50), (.52, .775), (.535, .762), (.86, .50), (.09, .20)
ANNE_CREDIT = "Portrait of Anne of Cleves, by Hans Holbein the Younger, 1539 (Louvre)"
KIND = lambda *a, **k: None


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
    """Cold open: the accusation, the simple story, then the question."""
    s1, s2, s3, s4, s5, s6, s7 = [c(f"S0.{i}") for i in range(1, 8)]
    sf, nm, wy, so = c("S0.2", "so flattering"), c("S0.2", "he had never met"), c("S0.3", "Anne of Cleves"), c("S0.3", "within days")
    sh = [(0, "paint", PB([(0, (.49, .27, .95), 0), (s2 - .5, (.49, .20, .70), 3.5), (s3 - .6, (.49, .19, .62), 3.0)]), [
        CH(s1 + .5, s2 - .4, "Accused of deceiving a king", serif=True, size=60),
        CH(sf, nm - .3, "A portrait so flattering, the story goes"), CH(nm, s3 - .4, "A bride he had never met"),
        RING(FACE, .12, wy - .1, so - .3, "Anne of Cleves"), CH(so, s4 - .4, "Within days, the king wanted a way out")])]
    sh.append((s4 - .3, "paint", PB([(s4 - .3, (.49, .20, .62), 0), (s5, (.49, .17, .52), 4.0)]), [
        CARD(s4, s5 - .4, [("THE STORY", "sans_bold", 36, WARM, 0), ("A painter lied.", "serif_semi", 96, CREAM, 26), ("A king was fooled.", "serif_semi", 96, CREAM, 8)])]))
    vd = c("S0.5", "very different")
    sh.append((s5 - .3, "paint", PB([(s5 - .3, (.49, .17, .52), 0), (vd, (.49, .17, .36), 2.6), (s6 - .3, (.49, .19, .45), 4.0)]), [
        CH(s5 + .3, s6 - .4, "The surviving evidence tells a different story")]))
    wi = c("S0.6", "What if")
    sh.append((s6 - .3, "paint", PB([(s6 - .3, (.49, .19, .45), 0), (wi, (.49, .22, .78), 2.4), (s7 - .3, (.5, .30, 1.0), 4.0)]), [
        CH(s6 + .2, wi - .3, "A question that could change everything", serif=True, size=56),
        CARD(wi, s7 - .4, [("A QUESTION", "sans_bold", 36, WARM, 0), ("Was this the painting", "serif_semi", 88, CREAM, 26), ("Henry saw?", "serif_semi", 88, CREAM, 8)])]))
    sh.append((s7 - .3, "paint", PB([(s7 - .3, (.5, .30, 1.0), 0), (dur - .6, (.5, .58, 1.0), 9.0)]), [
        CH(s7 + .3, dur + 1.0, "We start with a widower", serif=True, size=60)]))
    return sh


def plan1(c, dur):
    """A widower and a map: Jane Seymour, the alliance, Cromwell, the Cleves sisters."""
    s1, s2, s3, s4, s5, s6 = [c(f"S1.{i}") for i in range(1, 7)]
    dj, sn = c("S1.1", "died in October"), c("S1.1", "the son he had wanted")
    sh = [(0, "img", CB("jane_seymour", s2 - .0 + .3, .30, .86, 21), [
        CREDIT(.4, s2 - .4, "Jane Seymour, by Hans Holbein the Younger, 1536-37 (Kunsthistorisches Museum, Vienna)"),
        CH(s1 + .3, dj - .3, "Henry VIII had already had three wives", x=W * .70, y=H * .50),
        SIDE(dj, sn - .3, [RW("October 1537"), RS("Jane Seymour dies", 46, 22)]),
        SIDE(sn, s2 - .4, [RW("Less than two weeks"), RS("after giving Henry his son", 46, 22)])])]
    wn, ng = c("S1.2", "He needed an ally"), s3
    sh.append((s2 - .3, "img", CB("henry_viii_1540", s3 - s2 + .3, .30, .86, 22), [
        CREDIT(s2 + .2, s3 - .4, "Henry VIII, replica after Holbein (Palazzo Barberini, Rome)"),
        CH(s2 + .3, wn - .3, "1539: Henry did not only need a wife", x=W * .70, y=H * .50),
        SIDE(wn, s3 - .4, [RW("He needed an ally", 90)])]))
    bk, fe, jn = c("S1.3", "Henry had broken"), c("S1.3", "he feared"), c("S1.3", "might join forces")
    s4c = s4
    sh.append((s3 - .3, "dia", D.nodes_base({
        "eng": (.22, .50, "ENGLAND", "Henry VIII, broken with Rome", s3 + .4), "fra": (.76, .27, "FRANCE", "Catholic", fe),
        "emp": (.76, .73, "THE EMPEROR", "Holy Roman Empire", fe + .8)},
        [("fra", "emp", jn, "might join forces", True), ("fra", "eng", jn + 1.2, None, False), ("emp", "eng", jn + 1.6, None, False)]), [
        CH(s3 + .2, bk - .3, "Because England felt alone", y=BOT), CH(bk, fe - .3, "Henry had broken with Rome", y=BOT),
        CH(fe, s4 - .4, "He feared France and the Emperor", y=BOT)]))
    cr, gp, lu = c("S1.4", "looked to the German"), c("S1.4", "And one family"), c("S1.4", "somewhere between")
    sh.append((s4 - .3, "img", CB("cromwell", s5 - s4 + .3, .30, .86, 23), [
        CREDIT(s4 + .2, s5 - .4, "Thomas Cromwell, after Hans Holbein the Younger, 16th century"),
        CH(s4 + .3, gp - .3, "Thomas Cromwell looks to the German Protestants", x=W * .70, y=H * .50),
        SIDE(gp, s5 - .4, [RW("The rulers of Cleves"), RS("a duchy in what is now", 44, 22), RS("western Germany", 44, 6)]),
        ]))
    sb, mt = c("S1.5", "two unmarried sisters"), c("S1.5", "Cromwell pushed")
    sh.append((s5 - .3, "dia", D.nodes_base({
        "duke": (.50, .27, "DUKE WILLIAM", "of Cleves", s5 + .3), "anne": (.28, .72, "ANNE", "Cromwell’s choice", sb + .3), "amalia": (.72, .72, "AMALIA", "her sister", sb + 1.0)},
        [("duke", "anne", sb + .6, None, False), ("duke", "amalia", sb + 1.2, None, False)]), [
        CH(s5 + .2, sb - .3, "Two unmarried sisters, Anne and Amalia", y=BOT), CH(mt, s6 - .4, "Cromwell pushed for a match with Anne", y=BOT)]))
    ph, ap = c("S1.6", "There were no photographs"), c("S1.6", "There was only a painter")
    sh.append((s6 - .3, "paint", PB([(s6 - .3, (.49, .20, .62), 0), (ap, (.49, .20, .52), 3.0), (dur - .3, (.49, .19, .45), 5.0)]), [
        CH(s6 + .2, ph - .3, "But Henry had never seen her"), CH(ph, ap - .3, "No photographs"), CH(ap, dur + 1.0, "Only a painter", serif=True, size=64)]))
    return sh


def plan2(c, dur):
    """The painter goes to Düren: Holbein, Chamberlain, Wotton's letter, the treaty."""
    s1, s2, s3, s4, s5, s6 = [c(f"S2.{i}") for i in range(1, 7)]
    am = c("S2.1", "The Ambassadors")
    sh = [(0, "img", CB("holbein_self", am - 0 + .3, .30, .86, 24), [
        CREDIT(.4, am - .4, "Hans Holbein the Younger, self-portrait (drawing), c. 1542-43"),
        CH(s1 + .3, am - .3, "Hans Holbein", x=W * .70, y=H * .50, serif=True, size=72)])]
    sh.append((am - .3, "img", CB("ambassadors", s2 - am + .3, .5, .80, 25), [
        CREDIT(am, s2 - .4, "The Ambassadors, by Hans Holbein the Younger, 1533 (National Gallery, London)"),
        CH(am + .1, s2 - .4, "He painted The Ambassadors", y=BOT)]))
    kg, bp, nt, ch_, fl, hon = c("S2.2", "By now he worked"), c("S2.2", "He asked for a portrait"), c("S2.2", "did not fully trust"), c("S2.2", "Arthur Chamberlain"), c("S2.2", "feared that pictures"), c("S2.2", "So he sent his own")
    sh.append((s2 - .3, "paint", PB([(s2 - .3, (.49, .20, .62), 0), (bp, (.49, .24, .78), 4.0), (hon, (.49, .19, .52), 3.0)]), [
        CH(kg, bp - .3, "By now, the king’s own painter"), CH(bp, ch_ - .3, "Henry asked for a portrait, but did not fully trust one"),
        CARD(ch_, fl - .2, [("ARTHUR CHAMBERLAIN, 1913", "sans_bold", 36, WARM, 0), ("Holbein’s biographer,", "serif_semi", 72, CREAM, 24), ("writing from the state papers", "serif_semi", 72, CREAM, 8)]),
        CH(fl, hon - .3, "Henry feared that pictures might flatter"), CH(hon, s3 - .4, "So he sent his own painter for an honest likeness")]))
    # S2.3 - S2.6 : the 1539 timeline, Wotton's quote, head-dresses, the treaty
    hv, ea, qt = c("S2.3", "Holbein went to"), c("S2.3", "wrote to the king"), c("S2.3", "Your Grace")
    TK = [(v, ("Aug 1539" if v == 0 else "Sep" if v == 31 else "Oct" if v == 61 else None), v in (0, 31, 61)) for v in range(0, 71, 10)] + [(31, "Sep", True), (61, "Oct", True)]
    TK = sorted(set(TK))
    ev = [(hv, 4, "Summer 1539", "Holbein paints Anne in Düren", 0, "c"), (ea, 10, "11 August 1539", "Wotton writes to the king", 1, "c")]
    sh.append((s3 - .3, "dia", D.tl_base(0, 70, TK, ev), [
        CH(s3 + .2, hv - .3, "Summer 1539: Holbein goes to Düren", y=BOT), CH(c("S2.3", "to paint Anne"), ea - .3, "To paint Anne and her sister Amalia", y=BOT)]))
    sh.append((qt - .3, "paint", PB([(qt - .3, (.49, .20, .62), 0), (s4 - .3, (.49, .19, .55), 5.0)]), [
        CARD(qt, s4 - .6, [("WOTTON, TO HENRY VIII, 11 AUGUST 1539", "sans_bold", 34, WARM, 0), ("“hath expressed their images", "serif_semi", 76, CREAM, 24), ("very lively”", "serif_semi", 76, CREAM, 8), ("spelling modernized", "sans_demi", 36, SUB, 24)])]))
    lf, nd, hc = c("S2.4", "lively\" meant"), c("S2.4", "Wotton also described"), c("S2.4", "She knew no French")
    sh.append((s4 - .3, "paint", PB([(s4 - .3, (.49, .19, .55), 0), (nd, (.49, .22, .62), 3.0), (hc, (.5, .50, .85), 3.5)]), [
        CH(s4 + .1, nd - .3, "“Lively” meant lifelike", y=BOT, serif=True, size=60),
        CH(nd, c("S2.4", "spent her time") - .3, "Raised close to her mother", y=BOT), CH(c("S2.4", "spent her time"), hc - .3, "A needle was her main pastime", y=BOT),
        CH(hc, s5 - .4, "No French, no Latin, no music", y=BOT)]))
    ad, hd2, rk = c("S2.5", "one more thing"), c("S2.5", "head-dresses"), c("S2.5", "remarkably cautious")
    sh.append((s5 - .3, "paint", PB([(s5 - .3, (.49, .20, .62), 0), (hd2 - .2, (.49, .12, .52), 2.0), (rk, (.49, .19, .62), 3.0)]), [
        CH(s5 + .1, hd2 - .3, "But Wotton admitted one more thing"), RING(HEADDRESS, .17, hd2, rk - .3, "Head-dresses hid their looks"),
        CH(rk, s6 - .4, "Chamberlain: a “remarkably cautious” report")]))
    ln, tr = c("S2.6", "He did not promise"), c("S2.6", "On the fourth of October")
    sh.append((s6 - .3, "paint", PB([(s6 - .3, (.49, .19, .62), 0), (tr, (.5, .35, .85), 3.5)]), [
        CH(s6 + .1, ln - .3, "Wotton called the portraits lifelike"), CH(ln, tr - .3, "He did not promise a beauty"),
        FOCUS(tr + .2, dur - .5, "4 Oct 1539", "The marriage treaty is signed", 130)]))
    return sh


def plan3(c, dur):
    """Reading the portrait: what is visible, what the Louvre says, what we cannot tell."""
    s1, s2, s3, s4, s5 = [c(f"S3.{i}") for i in range(1, 6)]
    fc, gn, bl, ls = c("S3.1", "Anne stands facing"), c("S3.1", "in a red velvet gown"), c("S3.1", "set against a flat"), c("S3.1", "a little less than")
    sh = [(0, "img", CB("anne_painting", gn - 0 + .3, .30, .88, 26), [
        CREDIT(.4, gn - .4, ANNE_CREDIT), CH(s1 + .3, gn - .3, "Facing us, hands folded", x=W * .70, y=H * .50)])]
    sh.append((gn - .3, "paint", PB([(gn - .3, (.5, .52, .95), 0), (bl - .4, (.14, .52, .60), 2.8), (ls - .3, (.15, .20, .60), 2.2)]), [
        RING(SLEEVE if False else (.14, .60), .12, gn + .2, bl - .5, "Red velvet, gold, pearls"),
        RING(BLUEBG, .10, bl, ls - .3, "Flat blue background"), CH(ls, s2 - .4, "A little less than life-size", y=BOT)]))
    so, sf, tl_ = c("S3.2", "solemn expression"), c("S3.2", "stony-faced"), c("S3.2", "that restraint alone")
    sh.append((s2 - .3, "paint", PB([(s2 - .3, (.49, .19, .62), 0), (so, (.49, .20, .42), 2.4)]), [
        RING(FACE, .115, so - .2, sf - .3, "Solemn, formal pose"), CH(sf, tl_ - .3, "The Louvre: “stony-faced”"),
        CARD(tl_, s3 - .4, [("DID HOLBEIN IDEALIZE HER?", "sans_bold", 36, WARM, 0), ("That restraint alone", "serif_semi", 84, CREAM, 26), ("cannot tell us", "serif_semi", 84, CREAM, 8)])]))
    hb, mo, br = c("S3.3", "On her headband"), c("S3.3", "a motto the Louvre"), c("S3.3", "a small brooch")
    sh.append((s3 - .3, "paint", PB([(s3 - .3, (.49, .20, .62), 0), (hb - .2, (.49, .11, .46), 2.2), (br - .3, (.62, .15, .42), 2.0)]), [
        CH(s3 + .1, hb - .3, "What the picture does say: marriage", serif=True, size=58), RING((.485, .115), .06, hb, br - .4, "“A bon fine”"),
        CH(mo, br - .3, "A motto often found on bridal clothing (Louvre)", y=BOT, size=44), RING(BROOCH, .075, br, s4 - .3, "A couple facing each other")]))
    sh.append((s4 - .3, "paint", PB([(s4 - .3, (.62, .15, .46), 0), (s5 - .3, (.5, .22, .85), 3.5)]), [
        CARD(s4 + .1, s5 - .4, [("THE LOUVRE", "sans_bold", 36, WARM, 0), ("All these details allude", "serif_semi", 78, CREAM, 24), ("to the marriage of Anne and Henry", "serif_semi", 78, CREAM, 8)])]))
    fa, wd = c("S3.5", "It shows a face"), c("S3.5", "it announces a wedding")
    sh.append((s5 - .3, "paint", PB([(s5 - .3, (.5, .22, .85), 0), (fa, (.49, .19, .55), 2.0), (wd, (.5, .45, 1.0), 3.0)]), [
        CH(s5 + .1, fa - .3, "Two jobs at once", serif=True, size=62), ROW([(fa, "It shows a face"), (wd, "It announces a wedding")], dur + 1.0)]))
    return sh


def plan4(c, dur):
    """Rochester, 1 January 1540: Wriothesley's account, the later testimony, the wedding."""
    s1, s2, s3, s4, s5, s6, s7, s8 = [c(f"S4.{i}") for i in range(1, 9)]
    sea, nw = c("S4.1", "crossed the sea"), c("S4.1", "a court and a language")
    TK = [(v, f"{v} Jan" if v in (1, 6) else None, v in (1, 6)) for v in range(0, 10)]
    ny = c("S4.2", "On New Year's Day")
    sh = [(0, "dia", D.tl_base(0, 9, TK, [(ny, 1, "1 January 1540", "Rochester: Henry surprises Anne", 0, "c")]), [
        CH(s1 + .2, nw - .3, "Anne crosses the sea, in winter", y=BOT), CH(nw, s2 - .3, "A court and a language that were new to her", y=BOT),
        CH(s2 + .1, ny - .3, "Henry could not wait", y=BOT)])]
    dg, bb, wr = c("S4.3", "came in disguise"), c("S4.3", "Anne was at a window"), c("S4.3", "who lived through it")
    sh.append((s3 - .3, "paint", PB([(s3 - .3, (.5, .50, .95), 0), (bb, (.15, .58, .55), 3.5)]), [
        CARD(wr, dg - .3, [("WRIOTHESLEY’S CHRONICLE", "sans_bold", 36, WARM, 0), ("The king, with five men", "serif_semi", 76, CREAM, 24), ("of his privy chamber", "serif_semi", 76, CREAM, 8)]),
        ROW([(dg, "In disguise"), (c("S4.3", "marbled cloaks"), "Marbled cloaks and hoods"), (bb, "Anne at a window")], s4 - .4, y=BOT),
        CH(c("S4.3", "a bull-baiting"), s4 - .4, "Watching a bull-baiting", y=BOT - s(100))]))
    ks, gf, ab, tk = c("S4.4", "embraced her"), c("S4.4", "showed her a New Year"), c("S4.4", "abashed"), c("S4.4", "She thanked him")
    pv = c("S4.4", "put on a coat")
    sh.append((s4 - .3, "paint", PB([(s4 - .3, (.15, .58, .55), 0), (ab, (.49, .20, .55), 3.0), (pv, (.5, .55, .9), 3.0)]), [
        CH(s4 + .1, gf - .3, "The king embraced her and kissed her"), CH(gf, ab - .3, "He gave her a New Year’s gift"),
        CH(ab, tk - .3, "“abashed, not knowing who it was”", serif=True, size=56), CH(tk, pv - .3, "She thanked him, and kept looking out of the window"),
        CH(pv, s5 - .4, "Henry returned in purple velvet")]))
    lv = c("S4.5", "talked together")
    sh.append((s5 - .3, "paint", PB([(s5 - .3, (.5, .55, .9), 0), (lv, (.5, .30, .85), 3.0)]), [
        CH(s5 + .1, lv - .3, "In Wriothesley’s account, it ends well"), CH(lv, s6 - .4, "“talked together lovingly”", serif=True, size=60)]))
    ds, hq = c("S4.6", "Witnesses at the divorce"), c("S4.6", "He told Cromwell")
    sh.append((s6 - .3, "img", CB("cromwell", s7 - s6 + .3, .30, .86, 27), [
        CREDIT(s6 + .1, s7 - .4, "Thomas Cromwell, after Hans Holbein the Younger, 16th century"),
        CH(s6 + .2, ds - .3, "But the later testimony tells a different story", x=W * .70, y=H * .30, size=44),
        SIDE(ds, hq - .3, [RW("Divorce hearing, 1540"), RS("Witnesses said Henry", 46, 22), RS("was disappointed", 46, 6)], cy=.45),
        SIDE(hq, s7 - .4, [RW("Henry, to Cromwell", 70), RS("“If I had known as much before", 42, 22), RS("as I know now, she should never", 42, 6), RS("have come into the realm.", 42, 6), RS("But what remedy?”", 42, 6)], cy=.47)]))
    sh.append((s7 - .3, "paint", PB([(s7 - .3, (.49, .19, .62), 0), (s8 - .3, (.49, .19, .50), 3.0)]), [
        CH(s7 + .1, s8 - .3, "And yet he went ahead.", serif=True, size=72)]))
    wd, cr, rg = c("S4.8", "On the sixth of January"), c("S4.8", "Archbishop Cranmer"), c("S4.8", "The words engraved")
    sh.append((s8 - .3, "dia", D.tl_base(0, 9, TK, [(-9, 1, "1 January 1540", "Rochester: Henry surprises Anne", 1, "c"), (wd + .2, 6, "6 January 1540", "The wedding, at Greenwich", 0, "c")], [(wd + .8, 1, 6, "5 days later", 0)]), [
        CH(s8 + .1, wd - .3, "Henry went ahead", y=BOT)]))
    sh.append((cr - .3, "img", CB("cranmer", rg - cr + .3, .30, .86, 28), [
        CREDIT(cr, rg - .3, "Thomas Cranmer, by Gerlach Flicke, 1545 (National Portrait Gallery)"),
        CH(cr + .1, rg - .3, "Archbishop Cranmer officiated", x=W * .70, y=H * .50)]))
    sh.append((rg - .3, "paint", PB([(rg - .3, (.52, .75, .6), 0), (dur - .3, (.535, .762, .42), 4.0)]), [
        CARD(rg + .3, dur + 1.0, [("HER WEDDING RING", "sans_bold", 36, WARM, 0), ("“God send me well to keep”", "serif_semi", 84, CREAM, 26)])]))
    return sh


def plan5(c, dur):
    """Who tricked whom: Henry's own words, Chamberlain, the looks, Burnet's book, Cromwell, the open question."""
    p = [c(f"S5.{i}") for i in range(1, 11)]
    sh = [(0, "paint", PB([(0, (.49, .20, .62), 0), (p[1] - .6, (.49, .19, .5), 5.0)]), [
        CH(p[0] + .2, c("S5.1", "Start with") - .3, "Was the portrait a lie?", serif=True, size=72), CH(c("S5.1", "Start with"), p[1] - .4, "Start with Henry’s own words")])]
    ru, br, cm = c("S5.2", "To Admiral Russell"), c("S5.2", "To Sir Anthony"), c("S5.2", "And to Cromwell")
    sh.append((p[1] - .3, "img", CB("henry_viii_1540", p[2] - p[1] + .3, .30, .86, 29), [
        CREDIT(p[1] + .1, p[2] - .4, "Henry VIII, replica after Holbein (Palazzo Barberini, Rome)"),
        SIDE(ru, br - .3, [RW("To Admiral Russell", 66), RS("“I see no such thing in her", 42, 20), RS("as hath been showed me of her,", 42, 6), RS("and am ashamed that men hath", 42, 6), RS("praised her as they have done,", 42, 6), RS("and I like her not.”", 42, 6)], cy=.47),
        SIDE(br, cm - .3, [RW("To Sir Anthony Browne", 66), RS("“I marvel that wise men", 42, 20), RS("would make such report.”", 42, 6)], cy=.47),
        CH(c("S5.2", "and am ashamed"), c("S5.2", "and I like her not") - .3, "Ashamed that men praised her", y=BOT), CH(c("S5.2", "and I like her not"), br - .3, "“and I like her not”", y=BOT, serif=True, size=60),
        SIDE(cm, p[2] - .4, [RW("To Cromwell", 66), RS("“Nothing so well as", 42, 20), RS("she was spoken of.”", 42, 6)], cy=.47)]))
    nb, rp, np_ = c("S5.3", "Men. Reports"), c("S5.3", "Reports"), c("S5.3", "made no mention")
    sh.append((p[2] - .3, "paint", PB([(p[2] - .3, (.49, .19, .6), 0), (np_, (.49, .20, .5), 5.0)]), [
        CH(p[2] + .1, nb - .3, "Notice who he blames"), ROW([(nb, "Men"), (rp, "Reports")], np_ - .4, y=BOT),
        CH(c("S5.3", "Chamberlain, who read"), c("S5.3", "says Henry complained") - .3, "Chamberlain read the state papers", y=BOT),
        CH(c("S5.3", "says Henry complained"), np_ - .3, "Henry complained of ambassadors’ words", y=BOT), CH(np_, p[3] - .4, "Chamberlain: no mention of portraits", y=BOT)]))
    sh.append((p[3] - .3, "paint", PB([(p[3] - .3, (.49, .20, .55), 0), (p[4] - .3, (.5, .35, .8), 4.0)]), [
        CH(p[3] + .1, c("S5.4", "He went on being paid") + 0.0, "And Holbein?", serif=True, size=64), CH(c("S5.4", "He went on being paid"), c("S5.4", "Chamberlain concludes") - .3, "He went on being paid"),
        CH(c("S5.4", "Chamberlain concludes"), p[4] - .4, "Chamberlain: the painter suffered no disgrace")]))
    rs, nf, mr_, mb, hs = c("S5.5", "Admiral Russell said"), c("S5.5", "not fair"), c("S5.5", "Charles de Marillac"), c("S5.5", "of middling beauty"), c("S5.5", "Historians disagree")
    sh.append((p[4] - .3, "paint", PB([(p[4] - .3, (.5, .35, .8), 0), (mr_, (.49, .19, .6), 3.0), (hs, (.5, .45, .95), 3.0)]), [
        CH(p[4] + .1, rs - .3, "What about her looks? The reports were mixed", y=BOT, size=46), CH(rs, mr_ - .3, "Admiral Russell: not fair, but brown in complexion", y=BOT, size=44),
        CH(mr_, mb - .3, "French ambassador Marillac, secondhand", y=BOT), CH(mb, hs - .3, "“of middling beauty”", y=BOT, serif=True, size=60),
        CH(hs, p[5] - .4, "How much was looks, how much was language and manners?", y=BOT, size=42)]))
    sh.append((p[5] - .3, "paint", PB([(p[5] - .3, (.49, .19, .55), 0), (p[6] - .3, (.49, .19, .62), 5.0)]), [
        K.STRIKE(p[5] + .2, c("S5.6", "So where did") - .3, "Holbein deliberately deceived the king", c("S5.6", "does not establish") + .6, "Not established by the surviving evidence"),
        CH(c("S5.6", "So where did"), p[6] - .4, "So where did the lying-painter story come from?")]))
    bn, hr, fm = c("S5.7", "Bishop Gilbert Burnet"), c("S5.7", "published in sixteen"), c("S5.7", "common compliment")
    TK = [(v, str(v) if v in (1540, 1600, 1679) else None, v in (1540, 1600, 1679)) for v in range(1540, 1690, 20)] + [(1679, "1679", True)]
    sh.append((p[6] - .3, "dia", D.tl_base(1530, 1690, sorted(set(TK)), [(p[6] + .6, 1540, "1540", "The marriage", 0, "r"), (hr + .2, 1679, "1679", "Burnet’s History of the Reformation", 0, "r")], [(hr + .8, 1540, 1679, "139 years later", 0)]), [
        CH(p[6] + .1, bn - .3, "A book from more than a century later", y=BOT)]))
    sh.append((fm - .6, "paint", PB([(fm - .6, (.49, .19, .62), 0), (p[7] - .3, (.49, .20, .55), 5.0)]), [
        CARD(fm - .3, c("S5.7", "The king, Burnet") - .2, [("BISHOP BURNET, 1679", "sans_bold", 36, WARM, 0), ("Holbein gave her “the common compliment", "serif_semi", 64, CREAM, 24), ("of his art somewhat too liberally”", "serif_semi", 64, CREAM, 8)]),
        CH(c("S5.7", "The king, Burnet"), c("S5.7", "Flanders mare") - .3, "The king liked the picture better than the original", y=BOT, size=44),
        FOCUS(c("S5.7", "Flanders mare") - .2, p[7] - .4, "“Flanders mare”", "A nickname from Burnet’s book", 120)]))
    wl, nm_ = c("S5.8", "Horace Walpole"), c("S5.8", "But the nickname")
    sh.append((p[7] - .3, "paint", PB([(p[7] - .3, (.49, .20, .55), 0), (p[8] - .3, (.49, .19, .62), 5.0)]), [
        CH(p[7] + .1, nm_ - .3, "Later writers, like Horace Walpole, made it more dramatic"), CH(nm_, p[8] - .4, "The nickname comes from that book, not from Henry’s time", y=BOT, size=44)]))
    sh.append((p[8] - .3, "img", CB("cromwell", p[9] - p[8] + .3, .30, .86, 30), [
        CREDIT(p[8] + .1, p[9] - .4, "Thomas Cromwell, after Hans Holbein the Younger, 16th century"),
        CH(p[8] + .2, p[9] - .4, "If the marriage damaged anyone’s position: Cromwell’s", x=W * .70, y=H * .50, size=44)]))
    sh.append((p[9] - .3, "paint", PB([(p[9] - .3, (.5, .30, .95), 0), (dur - .3, (.49, .19, .6), 5.0)]), [
        CARD(p[9] + .2, c("S5.10", "Was the portrait") - .3, [("STILL OPEN", "sans_bold", 36, WARM, 0), ("Even if Holbein painted Anne honestly,", "serif_semi", 76, CREAM, 26), ("one question remains", "serif_semi", 76, CREAM, 8)]),
        CARD(c("S5.10", "Was the portrait"), dur + 1.0, [("THE QUESTION", "sans_bold", 36, WARM, 0), ("Was the Louvre portrait", "serif_semi", 84, CREAM, 26), ("the one Henry saw?", "serif_semi", 84, CREAM, 8)])]))
    return sh


def plan6(c, dur):
    """The unraveling: why it faded, six months, June and July 1540, the settlement, Cromwell."""
    p = [c(f"S6.{i}") for i in range(1, 7)]
    sh = [(0, "paint", PB([(0, (.49, .22, .7), 0), (p[1], (.49, .30, .85), 3.0)]), [CH(p[0] + .2, p[1] - .4, "What happened to the marriage?", serif=True, size=66)])]
    fd, lu = c("S6.2", "was fading"), c("S6.2", "looked less useful")
    sh.append((p[1] - .3, "dia", D.nodes_base({
        "eng": (.22, .50, "ENGLAND", "the alliance with Cleves", p[1] + .3), "fra": (.76, .27, "FRANCE", "Catholic", fd - .5),
        "emp": (.76, .73, "THE EMPEROR", "Holy Roman Empire", fd + .2)},
        [("fra", "emp", fd + .6, "not joining forces", True)]), [
        CH(p[1] + .1, fd - .3, "By spring 1540, the reason was fading", y=BOT), CH(fd, p[2] - .4, "The Cleves alliance looked less useful", y=BOT)]))
    sx, ar = c("S6.3", "only six months"), c("S6.3", "Anne's response")
    sh.append((p[2] - .3, "paint", PB([(p[2] - .3, (.5, .30, .85), 0), (ar, (.49, .20, .6), 3.0)]), [
        FOCUS(sx - .2, ar - .4, "6 months", "The marriage lasted", 150), CH(ar, p[3] - .4, "But Anne’s response helped secure a different future")]))
    jn, jl, nc, bt = c("S6.4", "In June"), c("S6.4", "In July"), c("S6.4", "never consummated"), c("S6.4", "earlier betrothal")
    cs, ak = c("S6.6", "arrested in June"), c("S6.6", "beheaded")
    TK = [(0, "June 1540", True), (30, "July", True), (61, None, True)] + [(v, None, False) for v in range(5, 61, 5) if v != 30]
    sh.append((p[3] - .3, "dia", D.tl_base(0, 61, TK, [(cs + .2, 9, "10 June", "Cromwell is arrested", 0, "r"), (ak + .2, 57, "28 July 1540", "Cromwell is beheaded", 0, "r")],
                                           [(jn, 0, 30, "June: Anne told to leave the court", 0), (jl, 30, 61, "July: the marriage is annulled", 1)]), [
        CH(jn + .1, jl - .3, "In June, she was told to leave the court", y=BOT - s(60)), CH(jl, nc - .3, "In July, she agreed to an annulment", y=BOT - s(60)),
        CH(nc, bt - .3, "Never consummated", y=BOT - s(60)), CH(bt, p[4] - .4, "And an earlier betrothal, to the heir of Lorraine", y=BOT - s(60), size=44)]))
    hv = c("S6.5", "including Hever")
    sh.append((p[4] - .3, "paint", PB([(p[4] - .3, (.5, .65, .9), 0), (hv, (.5, .70, .85), 2.0), (p[5] - .3, (.5, .78, .8), 4.0)]), [
        CARD(p[4] + .2, p[5] - .4, [("HER SETTLEMENT", "sans_bold", 36, WARM, 0), ("Lands and houses,", "serif_semi", 84, CREAM, 26), ("including Hever Castle", "serif_semi", 84, CREAM, 8), ("once the Boleyn family home", "sans_demi", 44, WARM, 22)])]))
    sh.append((p[5] - .3, "dia", D.tl_base(0, 61, TK, [(-9, 9, "10 June", "Cromwell is arrested", 0, "r"), (-8, 57, "28 July 1540", "Cromwell is beheaded", 0, "r")], []), [
        CH(p[5] + .1, cs - .3, "Cromwell was less lucky", y=BOT), CH(cs, ak - .3, "Arrested in June", y=BOT), CH(ak, c("S6.6", "Some historians say") - .3, "Beheaded on 28 July 1540", y=BOT),
        CH(c("S6.6", "Some historians say"), dur + 1.0, "Some say the Cleves marriage helped bring him down", y=BOT, size=44)]))
    return sh


def plan7(c, dur):
    """The painting itself: layers, the sketch question, the restoration, the lecture, what is unknown."""
    p = [c(f"S7.{i}") for i in range(1, 9)]
    sh = [(0, "paint", PB([(0, (.5, .45, .95), 0), (p[1], (.5, .55, .8), 3.0)]), [CH(p[0] + .2, p[1] - .4, "What is it, exactly?", serif=True, size=66)])]
    ov, vl, cv = c("S7.2", "Oil paint on vellum"), c("S7.2", "a fine animal skin"), c("S7.2", "glued to canvas")
    ht, sd, ch_ = c("S7.2", "Vellum is light"), c("S7.2", "so it was long assumed"), c("S7.2", "Even Chamberlain")
    sh.append((p[1] - .3, "dia", D.layers_base(ov, vl, cv), [
        CH(ht, sd - .3, "Light and easy to carry", y=BOT), CH(sd, ch_ - .3, "So: painted at Düren, then sent to Henry?", y=BOT),
        CH(ch_, p[2] - .4, "Even Chamberlain, in 1913, thought so", y=BOT)]))
    lv, sk = c("S7.3", "the Louvre says"), c("S7.3", "painted from a sketch")
    sh.append((p[2] - .3, "dia", D.nodes_base({
        "dur": (.24, .45, "DÜREN", "summer 1539: the sketch?", p[2] + .4), "lon": (.76, .45, "LONDON", "Holbein’s workshop", sk - .6)},
        [("dur", "lon", sk, "painted from a sketch", False)]), [
        CH(p[2] + .1, lv - .3, "But the Louvre says…", y=BOT), CH(lv, p[3] - .4, "Probably painted in London, from a sketch", y=BOT)]))
    rs, vr, cl = c("S7.4", "decided to restore"), c("S7.4", "The old varnish"), c("S7.4", "cleaned it")
    sh.append((p[3] - .3, "paint", PB([(p[3] - .3, (.5, .30, .95), 0), (vr, (.5, .45, .9), 3.0), (cl, (.49, .20, .55), 3.0)]), [
        K.VARNISH(vr - .2, cl, c("S7.4", "the colors came back")), CH(rs - .0, vr - .3, "2021: the Louvre decides to restore it", y=BOT),
        CH(vr, cl - .3, "The old varnish had darkened and yellowed", y=BOT), CH(cl, p[4] - .4, "Cleaned: the colors came back", y=BOT)]))
    rv, jn, en, mg = c("S7.5", "revealed details"), c("S7.5", "In June twenty"), c("S7.5", "an engagement portrait"), c("S7.5", "a marriage portrait")
    TK = [(v, str(v) if v in (2021, 2023, 2025) else None, v in (2021, 2023, 2025)) for v in range(2020, 2027)]
    sh.append((p[4] - .3, "dia", D.tl_base(2020, 2026.5, TK, [(p[4] + .5, 2021, "2021", "The decision to restore", 0, "c"), (jn + .2, 2025.45, "June 2025", "A Louvre lecture", 0, "r")], []), [
        CH(rv, jn - .3, "The restoration raised questions", y=BOT), CH(jn, en - .3, "A curator asks: engagement portrait or marriage portrait?", y=BOT, size=44)]))
    sh.append((en - .3, "paint", PB([(en - .3, (.49, .19, .6), 0), (p[5] - .3, (.5, .30, .8), 4.0)]), [
        CARD(en, mg - .1, [("AN ENGAGEMENT PORTRAIT", "sans_bold", 36, WARM, 0), ("Painted at Düren", "serif_semi", 96, CREAM, 26)]),
        CARD(mg, p[5] - .2, [("OR A MARRIAGE PORTRAIT", "sans_bold", 36, WARM, 0), ("Made in England", "serif_semi", 96, CREAM, 26)])]))
    op, ar_, lx = c("S7.6", "leaves that question open"), c("S7.6", "Earl of Arundel"), c("S7.6", "Louis the Fourteenth")
    sh.append((p[5] - .3, "paint", PB([(p[5] - .3, (.5, .30, .8), 0), (ar_, (.5, .55, .9), 4.0)]), [
        CH(p[5] + .1, op - .3, "What did the Louvre conclude?", serif=True, size=60), CH(op, ar_ - .3, "Its published discussion leaves the question open"),
        CH(ar_, lx + 1.5, "Chamberlain: its history is unknown before the Earl of Arundel", size=44), CH(lx, p[6] - .4, "Later, King Louis XIV", y=BOT - s(110))]))
    sh.append((p[6] - .3, "paint", PB([(p[6] - .3, (.5, .55, .9), 0), (p[7] - .3, (.49, .19, .55), 4.0)]), [
        FOCUS(p[6] + .3, p[7] - .5, "May not be", "the one the king saw", 130)]))
    sk2, nb = c("S7.8", "A sketch, or another"), c("S7.8", "nobody knows")
    sh.append((p[7] - .3, "paint", PB([(p[7] - .3, (.49, .19, .55), 0), (nb, (.5, .35, .85), 4.0), (dur - .3, (.5, .45, 1.0), 5.0)]), [
        CH(sk2, nb - .3, "A sketch, or another version, could be what Henry saw"), CH(nb, dur + 1.0, "As far as our sources go, nobody knows", serif=True, size=56)]))
    return sh


def plan8(c, dur):
    """The wife who walked away: 1540 to 1557."""
    p = [c(f"S8.{i}") for i in range(1, 5)]
    TK = [(v, str(v) if v in (1540, 1545, 1550, 1555) else None, v in (1540, 1545, 1550, 1555)) for v in range(1540, 1559)]
    ou, di = c("S8.2", "She outlived Henry"), c("S8.2", "She died in July")
    sh = [(0, "dia", D.tl_base(1538, 1559, TK, [(p[0] + .5, 1540, "1540", "The marriage ends", 0, "c"), (di + .2, 1557, "July 1557", "Anne dies at Chelsea Old Manor", 0, "r")], [(p[0] + 1.5, 1540, 1557, "17 years", 0)]), [
        CH(p[0] + .1, c("S8.1", "lived to see") - .3, "She stayed in England, often at court", y=BOT), CH(c("S8.1", "lived to see"), ou - .3, "She saw Edward and Mary take the throne", y=BOT),
        CH(ou, di - .3, "She outlived Henry, and all his other wives", y=BOT), CH(di, p[2] - .4, "Died at Chelsea Old Manor, aged 41 or 42", y=BOT)])]
    sh.append((p[2] - .3, "paint", PB([(p[2] - .3, (.5, .30, .8), 0), (p[3] - .3, (.49, .19, .55), 4.0)]), [
        CH(p[2] + .1, p[3] - .4, "Buried in Westminster Abbey, by order of Queen Mary", y=BOT, size=44)]))
    sh.append((p[3] - .3, "paint", PB([(p[3] - .3, (.49, .19, .55), 0), (dur - .3, (.5, .35, .85), 4.0)]), [
        CARD(p[3] + .1, dur + 1.0, [("A queen for six months,", "serif_semi", 84, CREAM, 0), ("a friend of the family", "serif_semi", 84, CREAM, 8), ("for seventeen years", "serif_semi", 84, CREAM, 8)])]))
    return sh


def plan9(c, dur):
    """Ending: the distortion, the question, the comment prompt; the last two lines are the end screen."""
    p = [c(f"S9.{i}") for i in range(1, 9)]
    sh = [(0, "paint", PB([(0, (.49, .19, .6), 0), (p[1], (.5, .40, .9), 4.0)]), [
        CH(p[0] + .2, p[1] - .4, "Treated as evidence of a deception", serif=True, size=60)])]
    sh.append((p[1] - .3, "paint", PB([(p[1] - .3, (.5, .40, .9), 0), (p[2], (.49, .19, .55), 4.0)]), [
        CH(p[1] + .2, c("S9.2", "And we cannot") - .3, "The records do not prove that Holbein lied"), CH(c("S9.2", "And we cannot"), p[2] - .4, "And we cannot be sure this was the painting Henry saw", size=44)]))
    sh.append((p[2] - .3, "paint", PB([(p[2] - .3, (.49, .19, .55), 0), (p[4], (.5, .35, .8), 5.0)]), [
        CARD(p[2] + .1, p[3] - .3, [("PERHAPS THE GREATEST DISTORTION", "sans_bold", 34, WARM, 0), ("was never in Holbein’s portrait", "serif_semi", 84, CREAM, 26)]),
        CARD(p[3] + .1, p[4] - .3, [("PERHAPS IT WAS", "sans_bold", 34, WARM, 0), ("in the story told about it afterward", "serif_semi", 84, CREAM, 26)])]))
    sh.append((p[4] - .3, "paint", PB([(p[4] - .3, (.5, .35, .8), 0), (c("S9.5", "Not as the woman"), (.49, .19, .5), 2.5), (p[5], (.49, .19, .45), 4.0)]), [
        CH(p[4] + .1, c("S9.5", "Not as the woman") - .3, "Look at Anne again", serif=True, size=66), CH(c("S9.5", "Not as the woman"), c("S9.5", "but as a woman") - .3, "Not as the woman who fooled a king"),
        CH(c("S9.5", "but as a woman"), p[5] - .4, "But as a woman judged after his rejection")]))
    sh.append((p[5] - .3, "paint", PB([(p[5] - .3, (.49, .19, .45), 0), (dur - .3, (.5, .30, .9), 5.0)]), [
        CARD(p[5] + .1, c("S9.6", "Tell us") - .2, [("THE QUESTION", "sans_bold", 36, WARM, 0), ("Did Holbein deceive Henry,", "serif_semi", 84, CREAM, 26), ("or has history been unfair to Anne?", "serif_semi", 84, CREAM, 8)]),
        CH(c("S9.6", "Tell us"), dur + 1.0, "Tell us what you think in the comments", serif=True, size=56)]))
    return sh


PLANS = {0: plan0, 1: plan1, 2: plan2, 3: plan3, 4: plan4, 5: plan5, 6: plan6, 7: plan7, 8: plan8, 9: plan9}


_PLAN = {}


def plan(ch):
    if ch not in _PLAN:
        c = Cue(ch); mk = c.mk; dur = seg_dur(ch, mk); K.FX.clear()
        shots = PLANS[ch](c, dur); shots.sort(key=lambda x: x[0]); fxl = list(K.FX)
        for st, _, base, _ in shots:
            base.t0 = st                                   # pictures move from the moment their shot starts
        for (t0, k0, _, _), (t1, k1, _, _) in zip(shots, shots[1:]):
            fxl.append((t1 - .05, "swish"))
        top = [FADE_IN(1.2), K.FADE_OUT(dur)] if ch == 0 else ([] if ch == 9 else [K.FADE_OUT(dur)])
        _PLAN[ch] = {"shots": shots, "dur": dur, "fx": fxl, "cues": c.used, "top": top}
    return _PLAN[ch]


def seg_dur(ch, mk):
    if ch == 9:                                           # the end screen starts with the last two paragraphs (subscribe + signature line)
        return round((LEAD + mk["para"]["S9.7"][0] - .25) * FPS) / FPS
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


CARD_CAM = {1: (.5, .50, .9), 2: (.70, .17, .5), 3: (.5, .30, .6), 4: (.5, .75, .6), 5: (.2, .60, .5), 6: (.8, .55, .5), 7: (.5, .12, .7), 8: (.5, .60, .9), 9: (.5, .19, .6)}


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
        for i, ln in enumerate(("Did Holbein deceive Henry,", "or was Anne misjudged?")):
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
        fr = Image.blend(chapter_frame(9, ch7_dur + t), fr, smooth(t / .7))
    return M.fade_black(fr, (END_DUR - t) / 1.5)


# ================================================================== timeline
def timeline():
    segs = []; t = 0.0
    mk0 = marks(0); d0 = seg_dur(0, mk0); segs.append({"id": "ch0", "kind": "chapter", "ch": 0, "start": t, "dur": d0, "voice": voice_path(0), "voice_at": t + LEAD, "est": mk0["est"]}); t += d0
    segs.append({"id": "title", "kind": "title", "start": t, "dur": TITLE_DUR}); t += TITLE_DUR
    for ch in range(1, 10):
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
            mk = marks(9); after = x["start"] + .25 + (mk["dur"] - mk["para"]["S9.7"][0]) + .5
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
