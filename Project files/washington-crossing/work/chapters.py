"""Washington Crossing the Delaware: chapters 1-7, chapter cards, end screen, timeline, sound, music and the parallel render.

    python chapters.py voices                    copy the mp3s from Downloads/Painting Review/Washington voice, report lengths
    python chapters.py timeline [W]              print every segment and cue (timestamp check, rule 11.6)
    python chapters.py still SEG T OUT [W]       one frame (SEG = p0, card3, ch3, end)
    python chapters.py render OUT N W            full video: audio mix + N parallel workers + concat (W must be last)
    python chapters.py chunk I N CRF W           (one worker)
Shots start on phrases in the narration. Until the voice exists, times are estimated (0.335 s a word)."""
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
DROP = os.path.expanduser("~/Downloads/Painting Review/Washington voice")
NAMES = {0: "00-cold-open", 1: "01-the-times-that-try-men-s-souls", 2: "02-crossing-in-the-dark", 3: "03-a-painter-between-two-countries",
         4: "04-the-painting-that-was-painted-twice", 5: "05-what-the-painting-gets-wrong", 6: "06-who-is-in-the-boat", 7: "07-still-crossing"}
TITLES = {1: "The Times That Try Men\u2019s Souls", 2: "Crossing in the Dark", 3: "A Painter Between Two Countries", 4: "The Painting That Was Painted Twice",
          5: "What the Painting Gets Wrong", 6: "Who Is in the Boat?", 7: "Still Crossing"}
P0_DUR, CARD_DUR, END_DUR, LEAD, TAIL, XF = 66.25, 4.0, 20.0, 0.5, 1.0, 0.5
MUSIC = [("p0", "Rapid Unscheduled Disassembly - Density & Time.mp3", 60), ("card1", "Frame-Dragging - Density & Time.mp3", 10),
         ("card2", "LEVEL - Density & Time.mp3", 0), ("card3", "AETHER - Density & Time.mp3", 20), ("card4", "False Vacuum Decay - Density & Time.mp3", 10),
         ("card5", "EBB - Density & Time.mp3", 75), ("card6", "Laniakea - Density & Time.mp3", 50), ("card7", "Red Shift - Density & Time.mp3", 100)]
MUSIC_VOL, MXF = 0.073, 4.0
GAIN = {"shimmer": .8, "tick": 1.2, "low": .9, "wind": 1.4, "boom": .55, "swish": .8, "glide": .9, "swell": .9, "fire": 1.2, "type": .8}
AMB = {0, 1, 2}                                           # chapters with the ice and wind bed under them


# ================================================================== narration and voice marks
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
NYC, TRENTON, PHILA, BALT, MCK = D.NYC, D.TRENTON, D.PHILA, D.BALT, D.MCK
CH, CARD, ROW, FOCUS, RING, HULL, SLEET = K.CHIP, K.CARD, K.ROW, K.FOCUS, K.RING, K.HULL, K.SLEET
PB, CB, CV = K.paint_base, K.card_base, K.cover_base
fx = K.fx
CREDIT = lambda t0, t1, text: K.CHIP(t0, t1, text, y=s(110), size=34)


def plan1(c, dur):
    a = c("S1.1"); m0 = c("S1.1", "Since the summer") - .35; tch = c("S1.1", "It has been chased"); tcg = c("S1.1", "Congress has left"); tb = c("S1.1", "for Baltimore")
    sh = [(0, "paint", PB([(0, (.24, .80, .45), 0), (a, (.30, .62, .62), 7.0), (a + 4.2, (.42, .55, .70), 4.0)]), [
        SLEET(-4, m0 + 1, .5),
        FOCUS(a + .3, m0 - .25, "December 1776", "The Declaration of Independence is not yet six months old", 130)])]
    fx(tch, "glide"); fx(tb, "glide")
    sh.append((m0, "map", D.map_base([(m0, (40.66, -74.15, 1.3), 0), (tch - .3, (40.45, -74.55, 2.2), 2.6), (tcg - .3, (40.0, -75.3, 4.3), 2.2)], [
        dict(k="dot", at=NYC, t0=m0 + .5, label="New York", side="r", sub="Lost to the British"),
        dict(k="path", pts=D.RETREAT, t0=tch, r=3.6),
        dict(k="text", at=(40.60, -74.70), text="The retreat", t0=tch + 1.4, kind="serif_semi", size=48, col=CREAM),
        dict(k="dot", at=TRENTON, t0=c("S1.1", "over the Delaware"), label="Trenton", side="r"),
        dict(k="text", at=(40.40, -75.45), text="Washington\u2019s army", t0=c("S1.1", "into Pennsylvania"), size=40),
        dict(k="dot", at=PHILA, t0=tcg, label="Philadelphia", side="r"),
        dict(k="path", pts=D.CONGRESS, t0=tb, r=1.8, dash=True, w=6),
        dict(k="dot", at=BALT, t0=tb + 1.2, label="Baltimore", side="l", sub="Congress moves here")]), []))
    b = c("S1.2"); p2 = c("S1.2", "Many of those who stay") - .3; e31 = c("S1.2", "And on the last day"); few = c("S1.2", "In a few days")
    sh.append((b - .3, "dia", D.army_base(b - .3, c("S1.2", "Thousands of men"), p2 - .3), [
        CH(b, c("S1.2", "Thousands of men") - .2, "The army is melting away", y=s(210)),
        ROW([(c("S1.2", "killed or captured") - .2, "Killed or captured"), (c("S1.2", "simply gone home") - .2, "Gone home")], p2 - .2, y=s(210))]))
    sh.append((p2, "paint", PB([(p2, (.62, .66, .42), 0), (few - .2, (.335, .42, .36), 2.4)]), [
        CH(p2 + .5, e31 - .6, "Many had no shoes and no winter coats"),
        FOCUS(e31 + .1, few - .5, "December 31", "Most enlistments run out", 150),
        CH(few + .4, c("S1.3") - .4, "Soon, almost no army at all")]))
    d3 = c("S1.3"); q = c("S1.3", "It opens with"); wo = c("S1.3", "Washington orders")
    sh.append((d3 - .3, "img", CB("american_crisis_title", wo - d3 + .3, .5, .84, 21), [
        CH(d3 + .3, q - .3, "Thomas Paine, The American Crisis, December 1776", size=44),
        CARD(q + .4, wo - .4, [("\u201cThese are the times", "serif_semi", 96, CREAM, 0), ("that try men\u2019s souls.\u201d", "serif_semi", 96, CREAM, 10),
                               ("Thomas Paine", "sans_demi", 44, WARM, 34)])]))
    e = c("S1.4"); hs = c("S1.4", "They are Hessians"); rl = c("S1.4", "Their commander"); en = c("S1.4", "When his engineers"); f5 = c("S1.5")
    sh.append((wo - .3, "paint", PB([(wo - .3, (.66, .56, .55), 0), (wo + 1.5, (.60, .58, .48), 4.0)]), [CH(wo + .3, e - .4, "Read aloud to the troops")]))
    sh.append((e - .3, "map", D.map_base([(e - .3, (40.30, -74.95, 1.1), 0), (e + .4, (40.245, -74.81, .55), 2.4)], [
        dict(k="dot", at=TRENTON, t0=c("S1.4", "the town of Trenton"), label="Trenton", side="r"),
        dict(k="troops", at=TRENTON, t0=c("S1.4", "fifteen hundred")),
        dict(k="text", at=(40.192, -74.735), text="About 1,500 German soldiers", t0=c("S1.4", "fifteen hundred") + .2, size=44, anchor="l"),
        dict(k="dot", at=(40.27, -74.93), label="Washington\u2019s army", side="l", t0=e + .8)]), []))
    sh.append((hs - .3, "img", CV("trumbull_capture_hessians", (.5, .5, 1.0), (.36, .55, .62), f5 - hs + .3), [
        CREDIT(hs + .2, f5 - .4, "John Trumbull, The Capture of the Hessians at Trenton"),
        CH(hs + .2, rl - .3, "Hessians: professional German troops hired by Britain", size=44),
        CH(rl + .1, en - .3, "Colonel Johann Rall, their commander"),
        CH(en + .2, f5 - .4, "He said no to a small fort")]))
    pw = c("S1.5", "The password"); s6 = c("S1.6")
    sh.append((f5 - .3, "paint", PB([(f5 - .3, (.5, .47, 1.0), 0), (f5 + .3, (.335, .38, .34), 3.0), (s6 - .2, (.30, .84, .48), 2.6)]), [
        ROW([(c("S1.5", "He will cross"), "Christmas night: cross the river"), (c("S1.5", "attack Trenton at dawn"), "Dawn: attack Trenton")], pw - .5),
        FOCUS(pw + .3, s6 - .4, "Victory or Death", "The password for the attack", 130),
        SLEET(s6, 9e9, .55)]))
    return sh


def plan2(c, dur):
    a = c("S2.1")
    sh = [(0, "map", D.map_base([(0, (40.31, -74.92, .9), 0), (a, (40.285, -74.85, .5), 3.0)], [
        dict(k="dot", at=MCK, t0=c("S2.1", "McConkey's Ferry") - .1, label="McConkey\u2019s Ferry", side="l", sub="Pennsylvania side"),
        dict(k="dot", at=TRENTON, t0=a + 1.0, label="Trenton", side="r")]), [
        ROW([(c("S2.1", "about 2,400 men"), "About 2,400 men"), (c("S2.1", "eighteen cannons"), "18 cannons"), (c("S2.1", "across by midnight"), "Plan: all across by midnight")], c("S2.2") - .4)])]
    b = c("S2.2"); rv = c("S2.2", "The river is fast"); bt = c("S2.2", "And the boats"); du = c("S2.2", "Most of the men")
    sh.append((b - .3, "paint", PB([(b - .3, (.62, .22, .62), 0), (rv - .2, (.30, .86, .42), 2.4), (bt - .2, (.5, .64, .98), 2.2)]), [
        SLEET(b, bt + .5, .85),
        ROW([(c("S2.2", "Rain becomes"), "Rain"), (c("S2.2", "sleet, then"), "Sleet"), (c("S2.2", "then snow"), "Snow")], rv - .4),
        CH(rv + .3, bt - .4, "Fast water, full of floating ice"),
        HULL(bt + .4, du - .4), CH(bt + .5, du - .4, "Not a little rowboat")]))
    fx(c("S2.2", "forty to sixty"), "glide")
    sh.append((du - .3, "dia", D.boat_base(du - .3, c("S2.2", "forty to sixty"), ferry_at=c("S2.2", "Ferries carry")), []))
    g = c("S2.3"); dk = c("S2.3", "In the dark")
    sh.append((g - .3, "paint", PB([(g - .3, (.40, .64, .42), 0), (g + 1, (.46, .62, .5), 5.0)]), [
        CH(c("S2.3", "Colonel John Glover") - .1, dk - .4, "Colonel John Glover\u2019s Marblehead regiment"),
        CH(c("S2.3", "mostly fishermen"), dk - .4, "Fishermen and sailors", y=s(210))]))
    sh.append((dk - .3, "map", D.map_base([(dk - .3, (40.2985, -74.8736, .11), 0), (dk + 1, (40.2985, -74.8736, .07), 4)], [
        dict(k="ice", a=(40.306, -74.8828), b=(40.290, -74.8625), t0=dk - .3, n=34),
        dict(k="shuttle", a=(40.2972, -74.8754), b=(40.2998, -74.8718), t0=dk, n=3, per=2.8),
        dict(k="text", at=(40.2965, -74.8805), text="Pennsylvania", t0=dk + .3, size=44, col=SUB),
        dict(k="text", at=(40.3005, -74.866), text="New Jersey", t0=dk + .3, size=44, col=SUB)], sleet=(dk, 9e9), local=False), [
        CH(c("S2.3", "across, and back"), c("S2.4") - .4, "Across, back, and across again")]))
    h = c("S2.4"); lc = c("S2.4", "The last cannons"); mb = c("S2.4", "The march doesn't"); tn = c("S2.4", "Trenton is nine"); dl = c("S2.4", "will now come in daylight")
    th = c("S2.4", "until around three")
    fx(th, "tick"); fx(c("S2.4", "until about four"), "tick"); fx(dl, "shimmer")
    cues = dict(head=[(h - .3, 0.0), (h + .1, 6.4), (lc, 9.0), (mb, 10.0), (dl, 13.4)],
                labels=[(h - .1, 6, "Plan: all across", 0, "r"), (th, 9, "Last cannons across", 1, "r"), (c("S2.4", "until about four"), 10, "March begins", 0, "l"),
                        (dl + .2, 13.33, "Daylight", 1, "l")],
                late=th + 1.0, sunrise=dl - .3)
    sh.append((h - .3, "dia", D.clock_base(h - .3, cues), [CH(tn, c("S2.5") - .4, "Trenton is 9 miles away", y=H - s(120))]))
    k = c("S2.5"); ng = c("S2.5", "One never got over"); ol = c("S2.5", "The other landed"); on = c("S2.5", "Only Washington's"); ice = c("S2.5", "because of the ice")
    cb = c("S2.5", "then called them back"); two = c("S2.5", "two more crossings")
    EW = [(40.198, -74.800), (40.204, -74.782)]; CA = [(40.074, -74.885), (40.092, -74.852)]; CBK = [(40.090, -74.856), (40.076, -74.882)]; WA = [(40.293, -74.889), (40.302, -74.862)]
    fx(ng, "glide"); fx(ice, "tick"); fx(ol, "glide"); fx(on, "glide")
    sh.append((k - .3, "map", D.map_base([(k - .3, (40.26, -74.86, .7), 0), (k + .3, (40.185, -74.84, .72), 2.6)], [
        dict(k="dot", at=WA[0], t0=k, label="Washington", side="l", sub="McConkey\u2019s Ferry"),
        dict(k="dot", at=EW[0], t0=two, label="Ewing", side="l", sub="Trenton Ferry"),
        dict(k="dot", at=CA[0], t0=two + .5, label="Cadwalader", side="l", sub="Near Bristol"),
        dict(k="path", pts=EW, t0=ng, r=1.0, w=6), dict(k="x", at=EW[1], t0=ice),
        dict(k="text", at=(40.2005, -74.776), text="Stopped by the ice", t0=ice + .2, anchor="l", size=40),
        dict(k="path", pts=CA, t0=ol, r=1.0, w=6), dict(k="path", pts=CBK, t0=cb, r=1.0, w=6, dash=True),
        dict(k="text", at=(40.082, -74.80), text="Landed, then called back", t0=cb + .3, anchor="l", size=40),
        dict(k="path", pts=WA, t0=on, r=.9, w=8),
        dict(k="text", at=(40.31, -74.845), text="Made it across", t0=on + .4, anchor="l", size=40)]), []))
    m = c("S2.6"); tw = c("S2.6", "Two men die"); eb = c("S2.6", "At about eight")
    fx(m, "glide")
    sh.append((m - .3, "map", D.map_base([(m - .3, (40.27, -74.83, .45), 0), (m + 2, (40.262, -74.815, .36), 6)], [
        dict(k="dot", at=D.MARCH[0], t0=m - .3, label="Landing", side="l"),
        dict(k="path", pts=D.MARCH, t0=m, r=6.0, w=8),
        dict(k="text", at=(40.272, -74.795), text="9 miles", t0=m + 1.5, kind="serif_semi", size=54, col=CREAM, anchor="l"),
        dict(k="dot", at=TRENTON, t0=eb, label="Trenton", side="r", sub="About 8 in the morning")], sleet=(m - .3, 9e9),
        local={"PENNSYLVANIA": (40.232, -74.93), "NEW JERSEY": (40.30, -74.72)}), [
        CH(tw, eb - .3, "Two men died of the cold on the march")]))
    f = c("S2.7"); rr = c("S2.7", "Colonel Rall is"); tt = c("S2.7", "Twenty-two"); g8 = c("S2.8")
    sh.append((f - .3, "img", CV("trumbull_capture_hessians", (.62, .45, .75), (.40, .55, .55), g8 - f + .3), [
        CREDIT(f + .2, tt - .4, "John Trumbull, The Capture of the Hessians at Trenton"),
        CH(c("S2.7", "American cannons"), rr - .3, "American cannons fired straight down the streets"),
        CH(rr + .1, tt - .4, "Colonel Rall: mortally wounded"),
        K.STATS(tt, g8 - .4, [(tt, 22, "", "", "Hessians killed"), (c("S2.7", "close to nine hundred"), 900, "~", "", "Taken prisoner"),
                              (c("S2.7", "five men wounded"), 5, "", "", "Americans wounded")])]))
    nt = c("S2.8", "says there is no truth"); sw = c("S2.8", "The surprise worked"); n9 = c("S2.9"); sf = c("S2.9", "Seventy-five years later")
    sh.append((g8 - .3, "paint", PB([(g8 - .3, (.78, .47, .42), 0), (sw, (.6, .5, .7), 3.0), (n9, (.5, .47, 1.0), 3.0), (sf, (.42, .45, .80), 6.0)]), [
        K.STRIKE(g8 + .2, sw - .4, "\u201cThe Hessians were drunk\u201d", nt - .2, "No truth to it, says historian Edward Lengel"),
        ROW([(c("S2.8", "a storm that hid"), "A storm that hid the march"), (c("S2.8", "a plan nobody"), "A plan nobody expected"),
             (c("S2.8", "a commander who"), "A commander unprepared")], n9 - .3, size=42),
        CH(c("S2.9", "But many historians"), sf - .4, "Many historians: it saved the army, and the Revolution", size=44),
        CH(sf + .1, dur - .6, "75 years later: one picture, painted in Germany")]))
    return sh


def plan3(c, dur):
    a = c("S3.1"); bo = c("S3.1", "When he was a boy"); ac = c("S3.2", "to study at the art academy"); d = c("S3.3")
    sh = [(0, "img", CB("leutze_photo", bo + .3, .5, .82, 31), [CH(a + .2, bo - .4, "Emanuel Leutze, born 1816 in Germany"), CH(c("S3.1", "a small town"), bo - .4, "Born in Schw\u00e4bisch Gm\u00fcnd", y=s(210))])]
    steps = [(c("S3.1", "in Fredericksburg"), 1), (c("S3.1", "then in Philadelphia"), 2), (c("S3.2", "send him back"), 3)]
    for ts, _ in steps:
        fx(ts, "glide")
    sh.append((bo - .3, "dia", D.journey_base(bo - .3, steps), []))
    sh.append((ac - .3, "img", CV("achenbach_old_academy_duesseldorf", (.5, .55, 1.0), (.62, .6, .7), d - ac + .3), [
        CREDIT(ac + .1, d - .4, "Andreas Achenbach, The Old Academy in D\u00fcsseldorf"),
        CH(c("S3.2", "one of the most admired"), c("S3.2", "After some years") - .3, "One of Europe\u2019s most admired art schools"),
        CH(c("S3.2", "his home for fourteen"), d - .4, "D\u00fcsseldorf: his home for 14 years")]))
    hf = c("S3.3", "He found them"); e = c("S3.4")
    sh.append((d - .3, "img", CB("leutze_studio_litho", e - d + .3, .5, .80, 33), [
        CREDIT(d + .2, e - .4, "Leutze in his D\u00fcsseldorf studio (lithograph)"),
        CH(d + .2, hf - .3, "Young American painters came to D\u00fcsseldorf"),
        ROW([(c("S3.3", "places to live"), "Places to live and work"), (c("S3.3", "introduced them"), "Introductions"), (c("S3.3", "helped them with money"), "Sometimes money")], e - .4)]))
    pd = c("S3.4", "People demanded"); gs = c("S3.4", "In the German states"); ls = c("S3.4", "Leutze was on"); cr = c("S3.5"); tu = c("S3.5", "It was around then")
    sh.append((e - .3, "img", CV("berlin_barricades_1848", (.45, .55, .9), (.40, .45, .62), tu - e + .3), [
        FOCUS(e + .2, pd - .4, "1848", "Revolutions across Europe"),
        CREDIT(pd, tu - .4, "Berlin, March 1848 (print)"),
        ROW([(pd, "Constitutions"), (c("S3.4", "elected parliaments"), "Elected parliaments"), (c("S3.4", "basic rights"), "Basic rights")], gs - .3),
        CH(gs, ls - .3, "A dream of one united, free Germany"),
        CH(ls + .05, cr - .4, "Leutze was on their side"),
        K.DESAT(cr), CH(cr + .2, tu - .4, "Crushed within a year")]))
    ho = c("S3.5", "He hoped to encourage"); s6 = c("S3.6"); at = c("S3.6", "American tourists")
    sh.append((tu - .3, "img", CV("leutze_studies_1849_nga", (.55, .40, .80), (.62, .24, .46), ho - tu + .3), [
        CREDIT(tu + .1, ho - .4, "National Gallery of Art, Washington"), CH(tu + .2, ho - .4, "Leutze\u2019s studies for the painting, 1849")]))
    sh.append((ho - .3, "paint", PB([(ho - .3, (.5, .47, 1.0), 0), (ho + .5, (.45, .58, .62), 6.0)]), [
        CH(ho + .2, c("S3.5", "a beaten, ragged army") - .3, "To encourage Europe\u2019s reformers"),
        ROW([(c("S3.5", "a beaten, ragged army"), "A beaten, ragged army"), (c("S3.5", "refused to give up"), "that refused to give up")], s6 - .3),
        CH(s6 + .1, at - .4, "An American scene, made in a German studio")]))
    rv = c("S3.6", "And the river"); s7 = c("S3.7"); ds = c("S3.7", "disaster struck")
    sh.append((at - .3, "img", K.split_base([("whittredge_by_leutze_1861", at - .1, "Worthington Whittredge (Leutze, 1861)"),
                                             ("paint:.335,.47,.16,.62", c("S3.6", "stood in for Washington"), "Posed for Washington?")], rv - at + .3, .66), []))
    sh.append((rv - .3, "paint", PB([(rv - .3, (.5, .47, 1.0), 0), (rv + .2, (.16, .42, .42), 3.0), (s7, (.5, .47, 1.0), 3.0)]), [
        CH(rv + .6, s7 - .4, "Modeled on the Rhine, it is said"),
        FOCUS(s7 + .2, ds - .5, "1850", "The painting is finished", 150),
        K.FIRE(ds, 9e9)]))
    return sh


def plan4(c, dur):
    a = c("S4.1"); fi = c("S4.1", "a fire in his studio"); rs = c("S4.1", "It was restored"); b2 = c("S4.2"); s5 = c("S4.2", "On September 5")
    slots = [dict(t_in=rs - .1, title="VERSION 1", year="1850", kind="lost", lines=[(rs - .1, "Damaged by fire, restored"), (c("S4.1", "Kunsthalle Bremen"), "Kunsthalle Bremen, Germany")],
                  dead=c("S4.2", "was destroyed")),
             dict(t_in=c("S4.3", "ordered a new version"), title="VERSION 2", year="1851", kind="real",
                  lines=[(c("S4.3", "ordered a new version"), "Ordered by Goupil")]),
             dict(t_in=c("S4.6"), title="VERSION 3", year="A smaller copy", kind="small",
                  lines=[(c("S4.6"), "Also by Leutze"), (c("S4.6", "White House"), "White House, 1979 to 2014"), (c("S4.6", "sold at Christie's"), "Sold in 2022")])]
    sh = [(0, "paint", PB([(0, (.5, .6, .8), 0), (a, (.45, .62, .6), 6.0)]), [K.FIRE(fi - .2, rs + .4), CH(fi, rs - .3, "A fire in his studio damaged the canvas")])]
    fx(slots[0]["dead"], "low"); fx(slots[1]["t_in"], "shimmer"); fx(slots[2]["t_in"], "shimmer")
    pa = c("S4.3", "He painted the scene again")
    sh.append((rs - .3, "dia", D.versions_base(slots), [CH(c("S4.3", "By then"), c("S4.3", "ordered a new version") - .3, "But there was already a second one", y=H - s(120)),
        FOCUS(s5 + .1, c("S4.2", "and the first") - .3, "September 5, 1942", "A bombing raid hits Bremen", 130, sound=None)]))
    fx(s5 - .3, "boom")
    s4 = c("S4.4"); fty = c("S4.4", "More than fifty"); rb = c("S4.4", "Then a businessman"); s45 = c("S4.5"); k97 = c("S4.5", "In 1897"); s6 = c("S4.6")
    sh.append((pa - .3, "img", CV("engraving_nypl", (.51, .53, .66), (.47, .52, .48), s4 - pa + .3), [
        CREDIT(pa, s4 - .4, "Engraving after Leutze\u2019s painting (New York Public Library)"),
        CH(c("S4.3", "that second painting"), s4 - .4, "The second version: the one we know today")]))
    sh.append((s4 - .3, "paint", PB([(s4 - .3, (.5, .47, 1.0), 0), (s45, (.44, .60, .45), 4.0)]), [
        FOCUS(s4 + .2, fty - .4, "October 1851", "On show in New York", 130),
        K.STATS(fty, rb - .4, [(fty, 50000, "", "+", "Visitors")]),
        FOCUS(rb + .3, s45 - .4, "$10,000", "Paid by businessman Marshall O. Roberts", 150),
        CH(c("S4.5", "the men are nearly"), k97 - .4, "The men are nearly life size")]))
    sh.append((k97 - .3, "img", CB("met_detail_DP245005", s6 - k97 + .3, .5, .84, 45), [
        CREDIT(k97, s6 - .4, "Detail of the painting (The Met)"),
        CH(k97 + .2, s6 - .4, "Given to the Met by John Stewart Kennedy, 1897")]))
    fm = c("S4.6", "forty-five million"); s7 = c("S4.7"); al = c("S4.7", "But look closely")
    fx(fm, "low")
    sh.append((s6 - .3, "dia", D.versions_base(slots), [FOCUS(fm + .1, s7 - .4, "$45 million", "Christie\u2019s, May 2022. Estimate: $15 to 20 million", 150, sound=None)]))
    sh.append((s7 - .3, "paint", PB([(s7 - .3, (.5, .47, 1.0), 0), (al, (.34, .38, .36), 4.0)]), [
        ROW([(c("S4.7", "fire,"), "Fire"), (c("S4.7", "war and"), "War"), (c("S4.7", "and time"), "Time")], al - .3),
        CH(c("S4.7", "almost nothing"), dur - .6, "Almost nothing in it is quite true")]))
    return sh


def plan5(c, dur):
    rc = c("S5.1", "The real crossing"); lg = c("S5.1", "Leutze gives us"); hp = c("S5.1", "It is the hope")
    m = c("S5.2"); mr = c("S5.2", "He really was"); fl = c("S5.2", "But the flag he holds"); cg = c("S5.2", "Congress did not adopt")
    sh = [(0, "paint", PB([(0, (.30, .22, .6), 0), (lg - .1, (.66, .30, .55), 3.2), (m - .2, (.47, .34, .40), 2.4)]), [
        SLEET(rc - .2, lg - .2, .9), CH(rc + .1, lg - .4, "The real crossing: night, rain, sleet and snow"),
        CH(lg + .3, hp - .3, "Here the sky is starting to clear"), CH(c("S5.1", "with light breaking"), hp - .3, "Light breaks through behind the men", y=s(210)), CH(hp + .05, m - .4, "The hope of the morning after"),
        RING((.432, .375), .016, c("S5.2", "Lieutenant James Monroe") - .2, mr - .5, "James Monroe", "right")])]
    sh.append((mr - .3, "img", CB("monroe_1819", fl - mr + .3, .5, .82, 51), [
        CH(mr + .1, fl - .4, "James Monroe, the future president", size=46),
        CH(c("S5.2", "badly wounded"), fl - .4, "Wounded at Trenton, shot in the shoulder", y=s(210))]))
    sh.append((fl - .3, "paint", PB([(fl - .3, (.52, .28, .55), 0), (fl + .3, (.565, .25, .40), 2.0)]), [
        RING((.561, .228), .031, fl + .4, cg - .3, "An early Stars and Stripes", "right"),
        K.FLAGLINE(cg, c("S5.3") - .3, c("S5.2", "June 14, 1777"))]))
    b = c("S5.3"); lb = c("S5.3", "Leutze's boat is"); bs = c("S5.4", "But a small boat"); f4 = c("S5.4", "And Washington standing"); ln = c("S5.4", "But Leutze needs"); sh5 = c("S5.4", "Standing, he becomes"); f = c("S5.5")
    fx(lb, "shimmer")
    sh.append((b - .3, "dia", D.boat_base(b - .3, b - 6, compare_at=lb), []))
    sh.append((bs - .3, "paint", PB([(bs - .3, (.5, .62, .9), 0), (bs + .3, (.45, .58, .62), 3.5), (f4 - .2, (.34, .46, .44), 2.4)]), [
        HULL(bs, bs + 2.2), CH(bs + .3, f4 - .4, "A small boat brings every face close to us"),
        CH(f4 + .1, ln - .3, "Standing up in a small boat, in a storm?"),
        K.SPOT((.335, .47), ln, f - .2),
        CH(sh5, f - .4, "The one still point in all that motion")]))
    te = c("S5.5", "To our eyes"); pp = c("S5.5", "famous portraits"); g = c("S5.6")
    fx(f, "shimmer"); fx(te, "shimmer"); fx(pp, "shimmer")
    sh.append((f - .3, "img", K.split_base([("crop:peale_washington_1776:.48,.40,.55,.78", f - .1, "Peale, 1776: age 44"), ("paint:.333,.37,.10,.78", te, "Leutze, 1851"),
                                            ("crop:stuart_washington_athenaeum:.53,.42,.42,.78", pp, "Stuart, 1796: age 64")], g - f + .3, .62), []))
    lw = c("S5.6", "Leutze was not trying"); pi = c("S5.6", "He was painting an idea"); cl = c("S5.6", "And the clearest place")
    sh.append((g - .3, "paint", PB([(g - .3, (.5, .47, 1.0), 0), (cl, (.45, .52, .62), 3.0)]), [
        CH(g + .1, lw - .3, "So is it bad history?"), CH(lw + .1, pi - .4, "Leutze was not recording one night"),
        FOCUS(pi + .1, cl - .3, "An idea", "Painted, not recorded", 150),
        CH(cl + .2, dur - .6, "Look at the faces around Washington")]))
    return sh


def plan6(c, dur):
    lk = c("S6.1", "They look like"); b = c("S6.2"); bow = c("S6.2", "Right at the bow"); nb = c("S6.2", "Near the back"); st = c("S6.2", "And at the stern")
    bk = c("S6.2", "beside him a Black man"); bd = c("S6.2", "one with a bandage"); w = c("S6.3"); hi = c("S6.3", "Historians treat"); bs = c("S6.3", "But the figure itself")
    bl = c("S6.3", "Black soldiers did serve"); g = c("S6.4"); wn = c("S6.4", "Whether or not")
    keys = [(0, (.5, .5, .95), 0), (b - .2, (.25, .53, .42), 2.4), (nb - .2, (.74, .52, .42), 2.4), (st - .2, (.80, .50, .45), 1.8), (w - .2, (.27, .55, .40), 2.4)]
    sh = [(0, "paint", PB(keys), [
        CH(lk, b - .4, "A cross-section of the young country"),
        RING((.183, .602), .02, c("S6.2", "a Scottish bonnet") - .1, bk - .1, "Scottish bonnet", "right", 50),
        RING((.226, .540), .02, bk + .1, bow - .1, "Facing backward", "right", 50),
        RING((.155, .481), .022, bow + .1, nb - .3, "Western rifleman", "right", 50),
        RING((.682, .542), .018, nb + .2, bd - .1, "Broad-brimmed hat", "left", 50),
        RING((.733, .557), .018, bd + .1, st - .3, "Bandaged head", "right", 50),
        RING((.862, .51), .022, st + .2, w - .4, "Native American clothing?", "left", 50),
        RING((.226, .540), .02, w + .3, hi - .2, "Prince Whipple?", "right", 50),
        CH(hi + .1, bs - .3, "Historians: a legend, no good evidence he was there", size=44),
        CH(bl, g - .4, "Black soldiers did serve that winter, in Glover\u2019s regiment too", size=44)])]
    s5 = c("S6.5"); am = c("S6.5", "But America saw"); lo = c("S6.5", "took on a life")
    sh.append((g - .3, "img", CB("greene_peale", wn - g + .3, .5, .82, 61), [
        CREDIT(g + .1, wn - .4, "Charles Willson Peale, Nathanael Greene"),
        CH(g + .2, wn - .4, "General Nathanael Greene, named in the 1853 catalogue", size=44),
        CH(c("S6.4", "the man leaning"), wn - .4, "Said to be the man leaning over the side", y=s(210))]))
    sh.append((wn - .3, "paint", PB([(wn - .3, (.5, .52, .9), 0), (s5, (.5, .47, 1.0), 4.0)]), [
        CH(wn + .1, c("S6.4", "Farmers, sailors") - .3, "Portraits or not, the message is clear"),
        ROW([(c("S6.4", "Farmers"), "Farmers"), (c("S6.4", "sailors"), "Sailors"), (c("S6.4", "frontiersmen"), "Frontiersmen"), (c("S6.4", "newcomers"), "Newcomers")],
            c("S6.4", "all pulling") - .2),
        CH(c("S6.4", "all pulling"), s5 - .4, "All pulling the same way"),
        CH(s5 + .1, am - .3, "Leutze\u2019s message to Europe"),
        CH(am, lo - .3, "But America saw itself in it"),
        CH(lo, dur - .6, "A life of its own")]))
    return sh


def plan7(c, dur):
    th = c("S7.1", "Then, in 2007"); us = c("S7.1", "Using the photo"); b = c("S7.2"); r53 = c("S7.2", "In 1953"); ot = c("S7.2", "Others turned")
    r75 = c("S7.2", "In 1975"); q99 = c("S7.2", "And in 1999"); s3 = c("S7.3")
    sh = [(0, "img", CV("metfair_1864_gallery", (.55, .45, .95), (.80, .36, .42), b + .3), [
        CREDIT(.4, b - .4, "The painting at the Metropolitan Fair, New York, 1864 (National Archives)"),
        CH(c("S7.1") + .2, th - .3, "For a time, its first frame was lost"),
        CH(th, us - .3, "2007: an 1864 photo shows the first frame"),
        CH(c("S7.1", "turned up"), us - .3, "Found at the New-York Historical Society", y=s(210)),
        CH(us, b - .4, "Eli Wilner & Company built a copy of the frame")])]
    sh.append((b - .3, "paint", PB([(b - .3, (.5, .5, .75), 0), (b, (.5, .47, 1.0), 3.0)]), [CH(b + .2, r53 - .4, "Then the picture escaped the museum")]))
    sh.append((r53 - .3, "dia", K.dark_base(14), [
        CARD(r53, r75 - .4, [("Larry Rivers, 1953", "serif_semi", 90, CREAM, 0), ("His own loose, sketchy version. Museum of Modern Art", "sans_demi", 42, WARM, 30),
                             ("Not shown: still in copyright", "sans_demi", 34, SUB, 22)], dim=False),
        CH(ot, r75 - .4, "Others made it into jokes and protests"),
        CARD(r75, q99 - .4, [("Robert Colescott, 1975", "serif_semi", 90, CREAM, 0), ("George Washington Carver Crossing the Delaware", "sans_demi", 42, WARM, 30),
                             ("A parody. Not shown: still in copyright", "sans_demi", 34, SUB, 22)], dim=False)]))
    sh.append((q99 - .3, "img", CB("nj_quarter_1999", s3 - q99 + .3, .5, .72, 71), [CH(q99 + .2, s3 - .4, "New Jersey state quarter, 1999: in millions of pockets")]))
    er = c("S7.3", "everyone recognizes"); an = c("S7.3", "Almost nobody"); kb = c("S7.3", "knows this boat"); s4 = c("S7.4"); ph = c("S7.4", "A photograph")
    lp = c("S7.4", "Leutze painted what"); s5 = c("S7.5"); ie = c("S7.5", "It ended up"); mo = c("S7.5", "And more than 170"); sc = c("S7.5", "still crossing toward")
    sh.append((s3 - .3, "paint", PB([(s3 - .3, (.5, .47, 1.0), 0), (s3 + .5, (.5, .55, .85), 5.0), (ph, (.5, .62, .7), 4.0), (lp, (.5, .47, 1.0), 3.0),
                                     (s5, (.40, .40, .55), 4.0), (sc - .3, (.62, .30, .62), 6.0)]), [
        CH(er, an - .3, "Everyone recognizes it"), CH(an, kb - .3, "Few remember the real night"), HULL(kb, kb + 2.4),
        SLEET(ph - .2, lp - .2, 1.0), CH(ph + .3, lp - .4, "A photo would show dark water, sleet, cold men"),
        ROW([(c("S7.4", "Ordinary people"), "Ordinary people"), (c("S7.4", "in the worst weather"), "The worst weather"), (c("S7.4", "choosing to keep going"), "Choosing to keep going")], s5 - .3, size=44),
        CH(s5 + .1, ie - .3, "Painted for Europe, after its revolutions failed", size=44),
        CH(ie, mo - .3, "It told Americans who they wanted to be"),
        CH(mo + .3, dur + 1.0, "Still crossing")]))
    return sh


PLANS = {1: plan1, 2: plan2, 3: plan3, 4: plan4, 5: plan5, 6: plan6, 7: plan7}
_PLAN = {}


def plan(ch):
    if ch not in _PLAN:
        c = Cue(ch); mk = c.mk; dur = seg_dur(ch, mk); K.FX.clear()
        shots = PLANS[ch](c, dur); shots.sort(key=lambda x: x[0]); fxl = list(K.FX)
        for st, _, base, _ in shots:
            base.t0 = st                                   # pictures move from the moment their shot starts
        for (t0, k0, _, _), (t1, k1, _, _) in zip(shots, shots[1:]):
            fxl.append((t1 - .05, "swish"))
        _PLAN[ch] = {"shots": shots, "dur": dur, "fx": fxl, "cues": c.used, "top": [] if ch == 7 else [K.FADE_OUT(dur)]}
    return _PLAN[ch]


def seg_dur(ch, mk):
    if ch == 7:                                           # the end screen starts with the last paragraph (subscribe + question)
        return round((LEAD + mk["para"]["S7.6"][0] - .25) * FPS) / FPS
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


CARD_CAM = {1: (.24, .80, .45), 2: (.62, .30, .62), 3: (.16, .42, .45), 4: (.5, .6, .8), 5: (.30, .22, .6), 6: (.5, .5, .95), 7: (.5, .47, 1.0)}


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
        for i, ln in enumerate(("Should a history painting get", "the facts right, or the feeling?")):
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
    segs = [{"id": "p0", "kind": "p0", "start": 0.0, "dur": P0_DUR, "voice": voice_path(0), "voice_at": 0.0}]; t = P0_DUR
    for ch in range(1, 8):
        segs.append({"id": f"card{ch}", "kind": "card", "ch": ch, "start": t, "dur": CARD_DUR}); t += CARD_DUR
        mk = marks(ch); d = seg_dur(ch, mk)
        segs.append({"id": f"ch{ch}", "kind": "chapter", "ch": ch, "start": t, "dur": d, "voice": voice_path(ch), "voice_at": t + LEAD, "est": mk["est"]}); t += d
    segs.append({"id": "end", "kind": "end", "start": t, "dur": END_DUR, "ch7": segs[-1]["dur"]})
    for x in segs:
        x["f0"] = round(x["start"] * FPS); x["n"] = round(x["dur"] * FPS)
    return segs


def frame_at(seg, t):
    if seg["kind"] == "p0":
        return M.frame0(t)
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
        if x["kind"] == "p0":
            ev += [(x["start"] + a, k) for a, k in M.P0_FX]
        elif x["kind"] == "card":
            ev.append((x["start"] + .3, "swell"))
        elif x["kind"] == "chapter":
            ev += [(x["start"] + a, k) for a, k in plan(x["ch"])["fx"] if 0 <= a < x["dur"] + .5]
        else:
            ev += [(x["start"] + 1.0, "shimmer"), (x["start"] + 3.0, "tick")]
        ch = 0 if x["kind"] == "p0" else x.get("ch") if x["kind"] == "chapter" else None
        if ch in AMB:
            o = int(x["start"] * R); b_ = g["bed"](x["dur"], .05, 3 + ch)
            for i in range(len(b_)):
                if o + i < len(buf):
                    buf[o + i] += b_[i]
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
    out = [("title", M.warp(57.6), P0_DUR)]
    for x in tl:
        if x["kind"] == "card":
            out.append((x["id"], x["start"] - .3, x["start"] + x["dur"] + .3))
        if x["kind"] == "end":
            mk = marks(7); after = x["start"] + .25 + (mk["dur"] - mk["para"]["S7.6"][0]) + .5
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


def voices():
    os.makedirs(AUDIO, exist_ok=True); found = {}
    for fn in sorted(os.listdir(DROP)) if os.path.isdir(DROP) else []:
        m = re.match(r"\D*0?(\d)\D", fn)
        if fn.lower().endswith(".mp3") and m and 1 <= int(m.group(1)) <= 7:
            found[int(m.group(1))] = os.path.join(DROP, fn)
    for ch, src in sorted(found.items()):
        dst = os.path.join(AUDIO, NAMES[ch] + ".mp3"); shutil.copy2(src, dst); dur, _ = probe(dst)
        words = sum(len(tx.split()) for _, tx in NARR[ch]); print(f"ch{ch}: {os.path.basename(src)} -> {dur:.1f} s ({words / dur * 60:.0f} words/min)")
    print("missing:", [c for c in range(1, 8) if c not in found])


if __name__ == "__main__":
    cmd = ARGS[0] if ARGS else ""
    if cmd == "voices":
        voices()
    elif cmd == "timeline":
        print_timeline()
    elif cmd == "still":
        tl = timeline(); seg = next(x for x in tl if x["id"] == ARGS[1]); frame_at(seg, float(ARGS[2])).save(ARGS[3], quality=90); print("wrote", ARGS[3])
    elif cmd == "chunk":
        chunk(int(ARGS[1]), int(ARGS[2]), int(ARGS[3]))
    elif cmd == "render":
        render(ARGS[1], int(ARGS[2]))
