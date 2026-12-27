"""Check the Speechelo clips and build the review master.

- reads voiceover/audio/NN-name.mp3 (made from voiceover/tts/*.txt with pause tags)
- finds the paragraph breaks (the long pauses from the [sPause] tags) and checks
  their count matches the text; writes voiceover/breaks.json for the video build
- writes voiceover/skating-minister-voiceover-full.mp3 (clips joined, 1.5 s apart)
"""
import json, re, subprocess, glob, os
import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VO = os.path.join(ROOT, "voiceover")
PARA_MIN = 0.93   # paragraph pause (0.6 s tag + natural pause) vs verse-line pause
GAP = 1.5


def analyse(path):
    out = subprocess.run([FF, "-hide_banner", "-i", path, "-af", "silencedetect=noise=-40dB:d=0.25,volumedetect",
                          "-f", "null", "-"], capture_output=True, text=True,
                         encoding="utf-8", errors="replace").stderr
    d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", out)
    dur = int(d[1]) * 3600 + int(d[2]) * 60 + float(d[3])
    st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", out)]
    en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", out)]
    sil = [(s, e) for s, e in zip(st, en) if s > 0.05 and e < dur - 0.05]
    mean = float(re.search(r"mean_volume: ([-\d.]+)", out)[1])
    return dur, sil, mean


def main():
    breaks, ok = {}, True
    names = []
    for mp3 in sorted(glob.glob(os.path.join(VO, "audio", "*.mp3"))):
        name = os.path.basename(mp3)[:-4]
        names.append(name)
        text = open(os.path.join(VO, "text", name + ".txt"), encoding="utf-8").read()
        paras = [p for p in text.split("\n\n") if p.strip()]
        words = len(text.split())
        dur, sil, mean = analyse(mp3)
        long = [(s, e) for s, e in sil if e - s >= PARA_MIN]
        starts = [0.0] + [round((s + e) / 2, 3) for s, e in long]
        match = len(long) == len(paras) - 1
        ok &= match
        breaks[name] = {"duration": round(dur, 3), "para_starts": starts}
        print(f"{name:28s} {dur:7.2f}s {words:4d}w {words / dur * 60:4.0f}wpm mean {mean:5.1f}dB "
              f"paragraphs {len(paras):2d} breaks found {len(long):2d} {'OK' if match else 'MISMATCH'} "
              f"longest pause {max([e - s for s, e in sil] or [0]):.2f}s")
    json.dump(breaks, open(os.path.join(VO, "breaks.json"), "w", encoding="utf-8"), indent=1)
    # master: decode each clip to wav first (mp3 concat drops audio), then join with gaps
    tmpdir = os.path.join(VO, "_tmp"); os.makedirs(tmpdir, exist_ok=True)
    lst = []
    for i, name in enumerate(names):
        w = os.path.join(tmpdir, name + ".wav")
        pad = f",apad=pad_dur={GAP}" if i < len(names) - 1 else ""
        subprocess.run([FF, "-v", "error", "-y", "-i", os.path.join(VO, "audio", name + ".mp3"),
                        "-af", f"aresample=48000{pad}", "-ac", "2", w], check=True)
        lst.append("file '" + w.replace("\\", "/").replace("'", "'\\''") + "'")
    open(os.path.join(tmpdir, "list.txt"), "w", encoding="utf-8").write("\n".join(lst))
    dst = os.path.join(VO, "skating-minister-voiceover-full.mp3")
    subprocess.run([FF, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(tmpdir, "list.txt"),
                    "-c:a", "libmp3lame", "-b:a", "192k", dst], check=True)
    for f in glob.glob(os.path.join(tmpdir, "*")): os.remove(f)
    os.rmdir(tmpdir)
    total = sum(b["duration"] for b in breaks.values()) + GAP * (len(names) - 1)
    print(f"master {total / 60:.2f} min -> {dst}  all breaks OK: {ok}")


if __name__ == "__main__":
    main()
