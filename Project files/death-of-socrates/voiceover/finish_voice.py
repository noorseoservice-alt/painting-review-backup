"""After make_voice.sh: tempo 0.92, one level for all (-20 LUFS), then Whisper word times and a word check.
~/.venvs/whisper/bin/python finish_voice.py [chapter numbers]  -> audio/NN-*.wav, ../work/words<N>.json, check.txt"""
import difflib, glob, json, os, re, subprocess, sys, numpy as np, imageio_ffmpeg
from faster_whisper import WhisperModel
H = os.path.dirname(os.path.abspath(__file__)); W = os.path.join(os.path.dirname(H), "work"); FF = ["nice", "-n", "10", imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-y"]
want = {int(x) for x in sys.argv[1:]}; names = [os.path.basename(f)[:-4] for f in sorted(glob.glob(H + "/text/*.txt"))]
model = WhisperModel("small.en", device="cpu", compute_type="int8", cpu_threads=4); tot = 0; rep = []
norm = lambda s: [t for t in (re.sub(r"[^a-z0-9]", "", x.lower()) for x in s.replace("-", " ").split()) if t]
for n in names:
    k = int(n[:2]); src = f"{H}/lines/{n}/full.wav"; out = f"{H}/audio/{n}.wav"
    if (want and k not in want) or not os.path.exists(src): continue
    e = subprocess.run(FF + ["-i", src, "-af", "atempo=0.92,ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    g = -20 - float(re.findall(r"I:\s+(-?[\d.]+) LUFS", e)[-1])
    subprocess.run(FF + ["-v", "error", "-i", src, "-af", f"atempo=0.92,volume={g:.2f}dB", "-ar", "48000", "-ac", "1", out], check=True)
    pcm = np.frombuffer(subprocess.run(FF + ["-v", "error", "-i", out, "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).copy()
    segs, info = model.transcribe(pcm, word_timestamps=True, language="en", condition_on_previous_text=False, beam_size=5)
    ws = [{"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2)} for s in segs for w in s.words]
    json.dump(ws, open(f"{W}/words{k}.json", "w")); tot += info.duration
    a = norm(" ".join(l.split(":", 1)[1] for l in open(f"{H}/text/{n}.txt") if ":" in l)); b = norm(" ".join(w["w"] for w in ws))
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    rep.append(f"{n}: {info.duration:.1f}s, {len(a)/info.duration*60:.0f} wpm, match {sm.ratio():.3f}, last word ends {ws[-1]['e']}")
    rep += [f"   script [{' '.join(a[i:j])}] heard [{' '.join(b[x:y])}]" for t, i, j, x, y in sm.get_opcodes() if t != "equal"]
    print("\n".join(rep[-12:]) if len(rep) > 12 else rep[-1], flush=True)
rep.append(f"TOTAL {tot/60:.2f} min"); open(H + ("/check.txt" if not want else "/check_part.txt"), "w").write("\n".join(rep)); print("\n".join(rep))
