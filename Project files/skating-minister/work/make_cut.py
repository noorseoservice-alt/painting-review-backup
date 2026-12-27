"""Build the 10-11 min cut from the full V1 voiceover, paragraph by paragraph (no new voice except the new lines).

reads  voiceover_full_v1/{audio,breaks.json}, voiceover_full_v1/extra/<id>.mp3, narration.md, work/cut_v2.json
writes narration_v2.md, voiceover/{audio,text}/NN-slug.*  (then run work/vo_master.py for checks + master)
"""
import json, os, re, subprocess
import imageio_ffmpeg
FF = imageio_ffmpeg.get_ffmpeg_exe()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "voiceover_full_v1")
PAUSE, TAIL = 1.0, 0.6
TRIM = "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05"

br = json.load(open(os.path.join(SRC, "breaks.json")))
cut = json.load(open(os.path.join(ROOT, "work", "cut_v2.json")))
text = "\n" + open(os.path.join(ROOT, "narration.md"), encoding="utf-8").read()
parts = re.split(r"\n## (\d+)\. [^\n]+\n", text)
para, seg = dict(cut["new"]), {}
names = list(br)
for i in range(1, len(parts), 2):
    n = int(parts[i]); found = re.findall(r"`\[(S[\d.]+)\]`\n([^\n]+)", parts[i + 1])
    st = br[names[n]]["para_starts"] + [br[names[n]]["duration"]]
    for k, (pid, t) in enumerate(found):
        para[pid] = t
        seg[pid] = (os.path.join(SRC, "audio", names[n] + ".mp3"), st[k], st[k + 1] - st[k])
for pid in cut["new"]:
    seg[pid] = (os.path.join(SRC, "extra", pid + ".mp3"), 0.0, None)

for d in ("audio", "text"):
    os.makedirs(os.path.join(ROOT, "voiceover", d), exist_ok=True)
md = []
for c, (title, ids) in enumerate(cut["chapters"]):
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    name = f"{c:02d}-{slug}"
    cmd, fc = [FF, "-y", "-hide_banner", "-loglevel", "error"], []
    for k, pid in enumerate(ids):
        f, s, d = seg[pid]
        cmd += ["-ss", f"{s:.3f}"] + (["-t", f"{d:.3f}"] if d else []) + ["-i", f]
        pad = TAIL if k == len(ids) - 1 else PAUSE
        fc.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=mono,{TRIM},areverse,{TRIM},areverse,apad=pad_dur={pad}[a{k}]")
    fc.append("".join(f"[a{k}]" for k in range(len(ids))) + f"concat=n={len(ids)}:v=0:a=1[o]")
    subprocess.run(cmd + ["-filter_complex", ";".join(fc), "-map", "[o]", "-c:a", "libmp3lame", "-b:a", "192k",
                          os.path.join(ROOT, "voiceover", "audio", name + ".mp3")], check=True)
    open(os.path.join(ROOT, "voiceover", "text", name + ".txt"), "w", encoding="utf-8").write(
        "\n\n".join(para[p] for p in ids) + "\n")
    md.append(f"## {c}. {title}\n\n" + "\n\n".join(f"`[{p}]`\n{para[p]}" for p in ids))
    print(name, len(ids), "paragraphs")
open(os.path.join(ROOT, "narration_v2.md"), "w", encoding="utf-8").write("\n\n---\n\n".join(md) + "\n")
