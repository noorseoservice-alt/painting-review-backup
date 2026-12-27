"""360p sample with sound: python sample.py out.mp4 S0.1-S0.3 S1.2 ...  (parts of the timeline, joined with short fades)"""
import os, subprocess, sys
os.environ.setdefault("PR_W", "1280")
import build as B
from multiprocessing import Pool

def job(a):
    i, seg, t0, t1, qa, qb, fo = a; out = B.P("work", "segments", f"s360_{i}.mp4"); os.makedirs(os.path.dirname(out), exist_ok=True); d = t1 - t0
    pr = subprocess.Popen([B.ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{B.W}x{B.H}", "-r", "30", "-i", "-",
        "-ss", f"{seg['start'] + t0:.3f}", "-t", f"{d:.3f}", "-i", B.P("work", "mix.wav"), "-vf", f"scale=640:360:flags=lanczos,fade=in:0:8,fade=out:st={d - fo:.2f}:d={fo}", "-af", f"afade=in:d=0.15,afade=out:st={d - fo:.2f}:d={fo}",
        "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-shortest", out], stdin=subprocess.PIPE)
    for k in range(int(d * 30)):
        t = t0 + k / 30                                   # no dissolve from shots left out of the sample
        if qa and t < qa["start"] + B.XF / 2:
            fr = B.shot_frame(qa, max(t, qa["start"]))
        elif qb and t > qb["end"] - B.XF / 2:
            fr = B.shot_frame(qb, min(t, qb["end"] - .001))
        else:
            fr = B.frame_at(seg, t)
        pr.stdin.write(fr.tobytes())
    pr.stdin.close(); pr.wait(); return out

if __name__ == "__main__":
    tl = B.load_tl(); jobs = []
    for i, r in enumerate(sys.argv[2:]):
        a, b = (r.split("-") + [r])[:2]; seg = next(x for x in tl if any(s["src"].split("/")[0] == a for s in x.get("shots", [])))
        ids = [s["src"].split("/")[0] for s in seg["shots"]]; i0, i1 = ids.index(a), len(ids) - 1 - ids[::-1].index(b); q = seg["shots"][i0:i1 + 1]
        jobs.append((i, seg, q[0]["start"], q[-1]["end"], q[0] if i0 > 0 else None, q[-1] if i1 < len(ids) - 1 else None, 1.0 if r == sys.argv[-1] else .3))
    with Pool(4) as p:
        files = p.map(job, jobs)
    lst = B.P("work", "segments", "s360.txt"); open(lst, "w").write("".join(f"file '{f}'\n" for f in files))
    subprocess.run([B.ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags", "+faststart", sys.argv[1]], check=True)
    print(sys.argv[1], [round(j[3] - j[2], 1) for j in jobs])
