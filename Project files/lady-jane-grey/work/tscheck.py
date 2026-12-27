"""Timestamp check (rule 11.6): every shot, cue phrase, card and music change in video time, plus warnings.
Usage: python tscheck.py OUT.txt"""
import sys

sys.argv, ARGS = sys.argv[:1] + ["640"], sys.argv[1:]
import chapters as C

tl = C.timeline(); out, warn = [], []
fmt = lambda x: f"{int(x // 60)}:{x % 60:05.2f}"
music = {m[0]: m[1].split(" - ")[0] for m in C.MUSIC}
for x in tl:
    st = x["start"]
    out.append(f"\n== {fmt(st)}  {x['id']}  ({x['dur']:.1f}s){'  ESTIMATED VOICE' if x.get('est') else ''}"
               + (f"  music -> {music[x['id']]}" if x["id"] in music else ""))
    if x["kind"] != "chapter":
        continue
    pl = C.plan(x["ch"]); mk = C.marks(x["ch"]); ev = []
    for t, kind, _, _ in pl["shots"]:
        ev.append((t, f"SHOT  {kind}"))
    for pid, ph, t in pl["cues"]:
        ev.append((t, f"  cue {pid}: {ph or '(paragraph start)'}"))
    for pid, (a, b) in mk["para"].items():
        ev.append((C.LEAD + a, f"  VOICE {pid} starts")); ev.append((C.LEAD + b, f"  voice {pid} ends"))
    ev.sort(key=lambda e: e[0])
    shots = sorted(t for t, *_ in pl["shots"])
    for t, s in ev:
        out.append(f"{fmt(st + t)}  {s}")
    for a, b in zip(shots, shots[1:] + [pl["dur"]]):            # flash-short shots
        if b - a < 1.5:
            warn.append(f"{x['id']} shot at {fmt(st + a)} only {b - a:.1f}s")
    beats = set(shots) | {t for _, _, t in pl["cues"]}            # rule 7.2: something new (cut, camera move, note) every few seconds
    for sh_t, _, base, _ in pl["shots"]:
        beats |= {sh_t + k if k < sh_t - .01 else k for k in getattr(base, "keys", [])}
    beats = sorted(b for b in beats if 0 <= b <= pl["dur"]) + [pl["dur"]]
    for a, b in zip(beats, beats[1:]):
        if b - a > 8:
            warn.append(f"{x['id']} nothing new from {fmt(st + a)} for {b - a:.1f}s")
    for pid, ph, t in pl["cues"]:
        if t < 0 or t > pl["dur"]:
            warn.append(f"{x['id']} cue {pid} '{ph}' outside the segment ({t:.1f}s)")
total = tl[-1]["start"] + tl[-1]["dur"]
out.append(f"\nTOTAL {fmt(total)}\n\nWARNINGS\n" + ("\n".join(warn) if warn else "none"))
open(ARGS[0], "w").write("\n".join(out)); print("\n".join(out[-(len(warn) + 3):]))
