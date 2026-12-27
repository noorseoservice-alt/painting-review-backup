"""Quiet sound effects, made here from scratch, placed from the timeline -> work/sfx.wav"""
import array, json, math, os, random, wave
HERE = os.path.dirname(os.path.abspath(__file__)); R = 48000
rnd = random.Random(7)
def env(i, n, a=.01, p=3.0):
    t = i / n; return min(1, i / (a * R)) * (1 - t) ** p
def tone(d, fs, g, a=.005, p=3.0):
    n = int(d * R); return [g * env(i, n, a, p) * sum(math.sin(6.28318 * f * i / R) * w for f, w in fs) for i in range(n)]
def noise(d, g, lo, shape):
    n = int(d * R); y = 0.0; out = []
    for i in range(n):
        k = lo(i / n); y += k * (rnd.uniform(-1, 1) - y); out.append(g * y * shape(i / n))
    return out
bell = lambda t: math.sin(math.pi * t) ** 1.5
MAKE = {
 "tick": lambda: tone(.16, [(1250, .6), (2100, .25)], .05, .001, 5),
 "low": lambda: tone(2.6, [(58, 1), (87, .35), (116, .2)], .16, .08, 2),
 "hit": lambda: tone(2.2, [(46, 1), (69, .5), (92, .3)], .30, .004, 3),
 "paper": lambda: noise(.5, .16, lambda t: .35, lambda t: bell(t) * (.6 + .4 * math.sin(40 * t))),
 "scan": lambda: noise(2.8, .20, lambda t: .04 + .14 * t, bell),
 "brush": lambda: [v for _ in range(3) for v in noise(.55, .12, lambda t: .18, bell) + [0.0] * int(.2 * R)],
 "swell": lambda: [v * math.sin(math.pi * i / (2.4 * R)) for i, v in enumerate(tone(2.4, [(110, .6), (165, .4), (220, .3)], .12, .5, .01))],
 "fire": lambda: noise(3.0, .07, lambda t: .10, bell),
 "wind": lambda: noise(5.0, .10, lambda t: .03 + .03 * math.sin(3 * t), bell),
 "glide": lambda: noise(1.8, .09, lambda t: .25 - .18 * t, lambda t: min(1, t / .08) * (1 - t) ** 1.5),
 "whoosh": lambda: noise(.9, .07, lambda t: .03 + .30 * math.sin(math.pi * t) ** 2, lambda t: math.sin(math.pi * t) ** 2),
 "swish": lambda: noise(.6, .045, lambda t: .05 + .35 * t, lambda t: math.sin(math.pi * t) ** 2),
 "boom": lambda: [a + b for a, b in zip(tone(2.4, [(41, 1), (62, .45)], .22, .01, 3), noise(2.4, .05, lambda t: .02, lambda t: (1 - t) ** 4))],
 "shimmer": lambda: tone(1.8, [(1318, .3), (1760, .25), (2637, .15)], .03, .25, 2),
 "type": lambda: [v for j in range(9) for v in tone(.05, [(2400 + 300 * (j % 3), .5), (900, .4)], .07, .0005, 6) + [0.0] * int((.07 + .05 * (j % 2)) * R)],
 "skate": lambda: noise(1.4, .08, lambda t: .45 - .3 * t, lambda t: min(1, t / .05) * (1 - t) ** 1.2),
 "hum": lambda: [a + b for a, b in zip(tone(6.0, [(60, .6), (120, .3), (180, .1)], .012, 1.5, .01), noise(6.0, .012, lambda t: .3, lambda t: 1))],
}
_cache = {}
def make(k):
    if k not in _cache:
        _cache[k] = MAKE[k]()
    return _cache[k]
def bed(d, g, seed):                                      # ice and wind ambience, slowly breathing
    r2 = random.Random(seed); n = int(d * R); y = 0.0; out = array.array("f", bytes(4 * n)); ph = r2.uniform(0, 6)
    for i in range(n):
        t = i / R; k = .025 + .02 * math.sin(t * .31 + ph) ** 2; y += k * (r2.uniform(-1, 1) - y)
        out[i] = g * y * (.6 + .4 * math.sin(t * .17 + ph)) * min(1, t / 3, (d - t) / 3)
    return out
AMB = {"00", "01", "06"}                                  # chapters on the ice
GAIN = {"whoosh": 1.0, "swish": 1.0}
tl = json.load(open(os.path.join(HERE, "timeline.json"), encoding="utf-8"))
total = tl[-1]["start"] + tl[-1]["dur"]; buf = array.array("h", bytes(2 * int(total * R))); n = 0
def auto_fx(x):
    """Scene sounds added from what each shot shows."""
    out, sh_ = [], x.get("shots", [])
    for j, q in enumerate(sh_):
        k, has = q["sh"]["k"], {e for _, e in q.get("fx", [])}; d = q["end"] - q["start"]
        prev = sh_[j - 1]["sh"] if j else None
        if j and not (prev["k"] == k == "fit" and prev.get("im") == q["sh"].get("im")):
            out.append((-.45, "swish" if k in ("card", "letter", "sizes") else "whoosh", q))
        if k == "date" and not has & {"hit", "low", "boom"}:
            out.append((0, "boom", q))
        if k in ("xray", "xglen", "xdiag"):
            for t0 in range(0, int(d), 5):
                out.append((t0, "hum", q))
        if k == "letter":
            out += [(o[1], "type", q) for o in q["sh"].get("o", []) if o[0] == "typed" and "type" not in has]
        if k == "hats":
            out += [(o[1], "skate", q) for o in q["sh"].get("o", []) if o[0] == "circle"]
        if k == "call":
            out.append((.5, "shimmer", q))
    return out
for x in tl:
    if x.get("ch") in AMB and x["kind"] == "chapter":
        o = int(x["start"] * R); b_ = bed(x["dur"], .05, int(x["ch"]))
        for i in range(0, len(b_)):
            if o + i < len(buf):
                buf[o + i] = max(-32000, min(32000, buf[o + i] + int(b_[i] * 32767)))
    for dt, k, q in auto_fx(x):
        o = int((x["start"] + q["start"] + dt) * R); n += 1
        for i, v in enumerate(make(k)):
            if 0 <= o + i < len(buf):
                buf[o + i] = max(-32000, min(32000, buf[o + i] + int(v * 32767)))
for x in tl:
    for q in x.get("shots", []):
        for dt, k in q.get("fx", []):
            o = int((x["start"] + q["start"] + dt) * R); n += 1
            for i, v in enumerate(make(k)):
                if 0 <= o + i < len(buf):
                    buf[o + i] = max(-32000, min(32000, buf[o + i] + int(v * 32767)))
with wave.open(os.path.join(HERE, "sfx.wav"), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes(buf.tobytes())
print(n, "effects", round(total, 1), "s")
