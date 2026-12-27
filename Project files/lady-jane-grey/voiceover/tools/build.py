import json, re, subprocess, difflib, os, sys
FF = "/Volumes/Noor SSD/01 Clients/Painting Review/Project files/.venv/lib/python3.13/site-packages/imageio_ffmpeg/binaries/ffmpeg-macos-aarch64-v9.0"
ROOT = "/Volumes/Noor SSD/01 Clients/Painting Review"
VO = ROOT + "/Project files/lady-jane-grey/voiceover"
S = "/private/tmp/claude-501/s/388610569954/scratchpad/lj"
SRC = {"marin": ROOT + "/Marin er sob Voice .mp3", "cedar": ROOT + "/Cedar er sob.mp3"}
RATE = 44100

def toks(t):
    t = t.lower().replace("-", " ").replace("\u2019", "'")
    return re.findall(r"[a-z0-9']+", t)

# order.tsv: part, order, voice, line_in_voice, text
rows = []
for ln in open(VO + "/by-voice/order.tsv", encoding="utf-8"):
    p = ln.rstrip("\n").split("\t")
    if p[0] != "name-check":
        rows.append((p[0], int(p[1]), p[2], int(p[3])))
# full text per voice line (from the combined voice files)
texts = {}
for v in ("marin", "cedar"):
    lines = [l.rstrip("\n") for l in open(VO + "/%s - ALL parts in one file.txt" % v, encoding="utf-8") if l.strip()]
    texts[v] = [re.sub(r"^%s:\s*" % v, "", l) for l in lines]

def gain_db(path):
    r = subprocess.run([FF, "-hide_banner", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr
    m = re.findall(r"I:\s+(-?[0-9.]+) LUFS", r)
    return -20.0 - float(m[-1]), float(m[-1])

clips = {}   # (voice, idx) -> wav path
report = {}
for v in ("marin", "cedar"):
    w = json.load(open("%s/%s.json" % (S, v)))
    words = w["words"]
    tw = [toks(x[0]) for x in words]
    wt, wi = [], []
    for i, t in enumerate(tw):
        for k in t:
            wt.append(k); wi.append(i)
    st, line_of = [], []
    for li, t in enumerate(texts[v]):
        for k in toks(t):
            st.append(k); line_of.append(li)
    sm = difflib.SequenceMatcher(None, st, wt, autojunk=False)
    match = {}
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            match[a + k] = wi[b + k]
    nlines = len(texts[v])
    first = [None] * nlines; last = [None] * nlines; cnt = [0] * nlines; hit = [0] * nlines
    for si, li in enumerate(line_of):
        cnt[li] += 1
        if si in match:
            hit[li] += 1
            if first[li] is None: first[li] = match[si]
            last[li] = match[si]
    bad = [li for li in range(nlines) if first[li] is None]
    ratio = sum(hit) / float(len(st))
    report[v] = {"lines": nlines, "token_match": round(ratio, 3), "lines_without_match": bad,
                 "low_match_lines": [li for li in range(nlines) if cnt[li] and hit[li] / float(cnt[li]) < 0.8]}
    if bad:
        continue
    gdb, lufs = gain_db(SRC[v])
    report[v]["lufs_before"] = lufs
    se = []
    for li in range(nlines):
        se.append((words[first[li]][1], words[last[li]][2]))
    # check order & overlap
    report[v]["order_ok"] = all(se[i][1] <= se[i + 1][0] + 0.05 for i in range(nlines - 1))
    report[v]["secs"] = [(round(a, 2), round(b, 2), round(b - a, 2), cnt[i]) for i, (a, b) in enumerate(se)]
    os.makedirs(S + "/clips", exist_ok=True)
    # silences in the source (start,end)
    r = subprocess.run([FF, "-hide_banner", "-i", SRC[v], "-af", "silencedetect=noise=-38dB:d=0.12", "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr
    ss = [float(x) for x in re.findall(r"silence_start: (-?[0-9.]+)", r)]
    sn = [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", r)]
    sil_iv = list(zip(ss, sn))
    cuts = []
    for li in range(nlines - 1):
        e, nxt = se[li][1], se[li + 1][0]
        c = None
        for a_, b_ in sil_iv:
            if b_ > e and a_ < nxt + 0.05 and (b_ - max(a_, e)) >= 0.12:
                c = (max(a_, e) + b_) / 2.0
                break
        cuts.append(c if c is not None and c < nxt + 0.3 else (e + nxt) / 2.0)
    for li in range(nlines):
        a2 = cuts[li - 1] if li else max(0.0, se[li][0] - 0.3)
        b2 = cuts[li] if li < nlines - 1 else min(w["dur"], se[li][1] + 0.5)
        out = "%s/clips/%s-%02d.wav" % (S, v, li)
        trim = "silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.08,areverse,silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.12,areverse"
        fade = "afade=t=in:d=0.015,areverse,afade=t=in:d=0.04,areverse"
        subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error", "-ss", "%.3f" % a2, "-to", "%.3f" % b2, "-i", SRC[v],
                        "-af", "volume=%.2fdB,%s,%s" % (gdb, trim, fade),
                        "-ac", "1", "-ar", str(RATE), "-c:a", "pcm_s16le", out], check=True)
        clips[(v, li)] = out
json.dump(report, open(S + "/report.json", "w"))
print(json.dumps({k: {x: y for x, y in r.items() if x != "secs"} for k, r in report.items()}, indent=1))
if len(clips) != len(texts["marin"]) + len(texts["cedar"]):
    sys.exit("alignment failed for some lines")

# assemble parts
os.makedirs(VO + "/audio", exist_ok=True)
names = {"0": "0-cold-open", "1": "1-girl-who-read-plato", "2": "2-crown-nobody-asked-for", "3": "3-nine-days-or-thirteen", "4": "4-last-day",
         "5": "5-frenchman-paints-england", "6": "6-what-the-painter-changed", "7": "7-lost-under-the-thames", "8": "8-ending"}
def sil(sec, path):
    subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=%d:cl=mono" % RATE, "-t", "%.2f" % sec, "-c:a", "pcm_s16le", path], check=True)
sil(0.35, S + "/gap_turn.wav"); sil(0.55, S + "/gap_same.wav")
parts = {}
off = {"marin": 0, "cedar": 0}
for part in sorted({r[0] for r in rows}, key=int):
    prow = sorted([r for r in rows if r[0] == part], key=lambda r: r[1])
    base = dict(off)
    for _, order, voice, li in prow:
        parts.setdefault(part, []).append((voice, base[voice] + li - 1))
    for _, order, voice, li in prow:
        off[voice] += 1
assert off["marin"] == len(texts["marin"]) and off["cedar"] == len(texts["cedar"]), off
for part, seq in parts.items():
    lst = []
    prev = None
    for voice, idx in seq:
        if prev is not None:
            lst.append(S + ("/gap_same.wav" if prev == voice else "/gap_turn.wav"))
        lst.append(clips[(voice, idx)])
        prev = voice
    lf = "%s/list_%s.txt" % (S, part)
    open(lf, "w").write("".join("file '%s'\n" % p for p in lst))
    subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lf, "-c:a", "pcm_s16le", "%s/audio/%s.wav" % (VO, names[part])], check=True)
print("parts built:", sorted(parts))
