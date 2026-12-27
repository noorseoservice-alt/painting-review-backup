"""Put the current work/mix.wav into an existing sample, without rendering the pictures again.
usage: python sample_remux.py IN.mp4 OUT.mp4 S0.1-S0.5 S2.3 ...   (the same parts the sample was made with)"""
import subprocess, sys
import build as B

tl = B.load_tl(); parts = []
for r in sys.argv[3:]:
    a, b = (r.split("-") + [r])[:2]; seg = next(x for x in tl if any(s["src"].split("/")[0] == a for s in x.get("shots", [])))
    ids = [s["src"].split("/")[0] for s in seg["shots"]]; i0, i1 = ids.index(a), len(ids) - 1 - ids[::-1].index(b); q = seg["shots"][i0:i1 + 1]
    t0, t1 = q[0]["start"], q[-1]["end"]; d = t1 - t0; fo = 1.0 if r == sys.argv[-1] else .3
    parts.append(f"[0:a]atrim={seg['start'] + t0:.3f}:{seg['start'] + t1:.3f},asetpts=PTS-STARTPTS,afade=in:d=0.15,afade=out:st={d - fo:.2f}:d={fo}[a{len(parts)}]")
fc = ";".join(parts) + ";" + "".join(f"[a{i}]" for i in range(len(parts))) + f"concat=n={len(parts)}:v=0:a=1[aout]"
subprocess.run([B.ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-i", B.P("work", "mix.wav"), "-i", sys.argv[1], "-filter_complex", fc,
                "-map", "1:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", sys.argv[2]], check=True)
print("wrote", sys.argv[2])
