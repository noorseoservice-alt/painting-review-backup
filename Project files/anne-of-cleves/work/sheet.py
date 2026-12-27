"""Contact sheet of stills for one chapter: python sheet.py CH OUT.jpg [W]   (2 frames per shot)"""
import sys
ARGS = sys.argv[1:]
import chapters as C
from PIL import Image
ch = ARGS[0]; out = ARGS[1]; tl = C.timeline()
seg = next(x for x in tl if x["id"] == ch)
if seg["kind"] == "chapter":
    pl = C.plan(seg["ch"]); sh = [x[0] for x in pl["shots"]] + [pl["dur"]]
    times = []
    for a, b in zip(sh, sh[1:]):
        times += [a + min(1.6, (b - a) * .35), a + (b - a) * .72]
else:
    times = [seg["dur"] * f for f in (.2, .5, .8)]
frames = [C.frame_at(seg, t).resize((640, 360)) for t in times]
cols = 3; rows = (len(frames) + cols - 1) // cols
sheet = Image.new("RGB", (640 * cols, 360 * rows), (0, 0, 0))
for i, f in enumerate(frames):
    sheet.paste(f, ((i % cols) * 640, (i // cols) * 360))
sheet.save(out, quality=88); print(out, len(frames), [round(t, 1) for t in times])
