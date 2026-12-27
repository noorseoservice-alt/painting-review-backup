"""Cut the one marin file into 12 parts (no time stretching), level to -20 LUFS, write narration.txt and work/words<N>.json."""
import glob, json, re, subprocess, difflib, os
FF = "/Users/noor/.venvs/whisper/lib/python3.9/site-packages/imageio_ffmpeg/binaries/ffmpeg-macos-aarch64-v7.1"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VO = ROOT + "/voiceover"; SRC = VO + "/p in twr.mp3"
tok = lambda t: re.findall(r"[a-z0-9']+", t.lower().replace("-", " ").replace("\u2019", "'"))
J = json.load(open(VO + "/words-all.json")); words = J["words"]; total = J["dur"]
files = sorted(glob.glob(VO + "/by part/*.txt"))
parts = [[l.split(":", 1)[1].strip() for l in open(f, encoding="utf-8") if l.strip()] for f in files]
st, part_of = [], []
for k, ps in enumerate(parts):
    for t in ps:
        for x in tok(t): st.append(x); part_of.append(k)
wt, wi = [], []
for i, x in enumerate(words):
    for y in tok(x[0]): wt.append(y); wi.append(i)
sm = difflib.SequenceMatcher(None, st, wt, autojunk=False)
first, last = [None] * len(parts), [None] * len(parts)
for a, b, n in sm.get_matching_blocks():
    for k in range(n):
        p = part_of[a + k]; i = wi[b + k]
        first[p] = i if first[p] is None else min(first[p], i); last[p] = i if last[p] is None else max(last[p], i)
r = subprocess.run([FF, "-hide_banner", "-i", SRC, "-af", "silencedetect=noise=-38dB:d=0.12", "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr
sil = list(zip([float(x) for x in re.findall(r"silence_start: (-?[0-9.]+)", r)], [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", r)]))
cuts = [0.0]
for p in range(len(parts) - 1):                       # the longest silence between the two parts
    e, n = words[last[p]][2], words[first[p + 1]][1]
    c = [(b - a, (a + b) / 2) for a, b in sil if a > words[last[p]][1] and b < words[first[p + 1]][2]]
    cuts.append(max(c)[1] if c else (e + n) / 2)
cuts.append(total)
r = subprocess.run([FF, "-hide_banner", "-i", SRC, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr
lufs = float(re.findall(r"I:\s+(-?[0-9.]+) LUFS", r)[-1]); gain = -20.0 - lufs
narr = []
for p, ps in enumerate(parts):
    lead = [b for a, b in sil if a <= cuts[p] + .05 and b >= cuts[p] - .05]
    a = max(cuts[p], min(lead[0] if lead else words[first[p]][1], words[first[p]][1] + .3) - .12)
    tail = [a_ for a_, b_ in sil if b_ >= cuts[p + 1] - .05 and a_ <= cuts[p + 1] + .05]
    b = min(cuts[p + 1], (tail[0] if tail else words[last[p]][2]) + .25)
    d = b - a
    subprocess.run([FF, "-y", "-v", "error", "-ss", f"{a:.3f}", "-t", f"{d:.3f}", "-i", SRC, "-af",
                    f"volume={gain:.2f}dB,alimiter=limit=0.89:level=false,afade=t=in:d=0.015,afade=t=out:st={d - .05:.3f}:d=0.05", "-ac", "1", "-ar", "44100", "-c:a", "pcm_s16le", f"{VO}/audio/{p:02d}.wav"], check=True)
    w = [{"w": t, "s": round(max(0, s - a), 2), "e": round(max(0, e - a), 2)} for t, s, e in words if cuts[p] <= (s + e) / 2 < cuts[p + 1]]
    json.dump(w, open(f"{ROOT}/work/words{p}.json", "w"))
    title = re.sub(r"^\d+ - |\.txt$", "", files[p].split("/")[-1])
    narr.append(f"## {p}. {title}\n" + "\n".join(f"S{p}.{i + 1}|{t}" for i, t in enumerate(ps)))
    print(f"part {p:2d}  {a:7.2f}-{b:7.2f}  {d:6.1f}s  {len(ps)} paragraphs  words {len(w)}  {title}")
open(ROOT + "/narration.txt", "w", encoding="utf-8").write("\n\n".join(narr) + "\n")
print("source", lufs, "LUFS, gain", round(gain, 2), "dB")
