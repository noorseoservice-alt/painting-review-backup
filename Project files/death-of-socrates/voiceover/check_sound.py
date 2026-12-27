"""Per line: speed, longest inner silence, pitch; plus peaks. Then full preview and name check mp3."""
import glob, json, os, re, subprocess, numpy as np, wave, imageio_ffmpeg
FF = ["nice", "-n", "10", imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-y"]
def rd(p):
    with wave.open(p) as w: return np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32)/32768, w.getframerate()
def f0(a, sr):
    o = []
    for i in range(0, len(a)-1200, 1200):
        x = a[i:i+1200]
        if np.sqrt((x**2).mean()) < .03: continue
        x = x-x.mean(); r = np.correlate(x, x, "full")[1199:]; lo, hi = sr//330, sr//70; k = lo+int(np.argmax(r[lo:hi]))
        if r[k] > .5*r[0]: o.append(sr/k)
    return float(np.median(o)) if o else 0
R = []
for t in sorted(glob.glob("text/*.txt")):
    n = os.path.basename(t)[:-4]
    for i, l in enumerate(x for x in open(t) if x.strip()):
        v, s = l.strip().split(":", 1); a, sr = rd(f"lines/{n}/{i+1:03d}-{v}.wav"); on = np.where(np.abs(a) > .012)[0]; a = a[on[0]:on[-1]]
        w = 480; e = np.array([np.sqrt((a[k:k+w]**2).mean()) for k in range(0, len(a)-w, w)]); q = m = 0; at = 0
        for k, x in enumerate(e):
            q = q+1 if x < .006 else 0
            if q > m: m, at = q, k*w/sr
        R.append((n[:2], i+1, v, len(s.replace("-", " ").split())/(len(a)/sr)*60*.92, m*w/sr/.92, f0(a, sr), s.strip()[:60]))
for v in ("woman", "man"):
    p = np.array([r[5] for r in R if r[2] == v]); print(v, "pitch median %.0f, range %.0f-%.0f" % (np.median(p), p.min(), p.max()))
    M = np.median(p)
    for r in R:
        long = len(r[6].split()) > 5
        if r[2] == v and (r[4] > 1.0 or abs(r[5]/M-1) > .18 or (long and not 115 < r[3] < 200)): print("  look: ch%s line %d  %.0f wpm, silence %.2fs, pitch %.0f | %s" % (r[0], r[1], r[3], r[4], r[5], r[6]))
A = sorted(glob.glob("audio/[01]*.wav")); print("peaks", [round(20*np.log10(np.abs(rd(f)[0]).max()), 1) for f in A])
z, sr = np.zeros(48000*9//10, np.float32), 48000
def out(parts, p): subprocess.run(FF+["-f", "f32le", "-ar", "48000", "-ac", "1", "-i", "-", "-af", "volume=4dB,alimiter=limit=0.85:level=disabled", "-b:a", "160k", p], input=np.concatenate(parts).astype(np.float32).tobytes(), check=True)
P = []
for f in A: P += [rd(f)[0], z]
out(P, "Death of Socrates - full voice preview.mp3")
C = []
for k, words in ((2, ["socrates", "athens", "hemlock", "jacques"]), (5, ["liar"]), (6, ["kryto"]), (8, ["plato"]), (9, ["trudane", "robespierre"])):
    W = json.load(open(f"../work/words{k}.json")); a = rd(A[k-1])[0]
    for w in words:
        i = next((j for j, x in enumerate(W) if w in re.sub(r"[^a-z]", "", x["w"].lower())), None)
        if i is None: print("not found", k, w); continue
        s, e = max(0, W[max(0, i-3)]["s"]-.05), W[min(len(W)-1, i+3)]["e"]+.1; C += [a[int(s*sr):int(e*sr)], z]; print(k, w, "->", " ".join(x["w"] for x in W[max(0, i-3):i+4]))
out(C, "Death of Socrates - name check.mp3")
