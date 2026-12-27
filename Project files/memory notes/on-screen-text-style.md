---
name: on-screen-text-style
description: No lower-third name with an orange line; circle the object, zoom in, and put a small note beside it
metadata:
  type: feedback
---

Don't use the old caption style (big name bottom-left, short orange line, subtitle). When the narration talks about an object, highlight or circle it, zoom to it, and write one short detail beside it.

**Why:** on 2026-12-03 the user sent a screenshot of the Judith "Holofernes" caption with the orange line boxed in red and said not to use this text style, then asked for circle/highlight + zoom + a small side note.

**How to apply:** use `callouts.py` (modes "ring" and "inset") and the `CALLOUTS` dict in the toolkit's `build.py`. The template already has the orange lines removed from captions, quotes, title and chapter cards, brand and end screens. The projects finished before this date keep the old style. Related: [[sample-clip-before-render]], [[painting-review-channel]]

**Check before the full render (learned on Dr Tulp, 2026-12-03):** every on-screen text must stay fully visible about 1.5 s; compute it from the timeline first, or chapters have to be rendered again. Before restarting a stopped render, make sure no old worker process is still writing to the same files. Shot engine for circles, spots, pyramids, maps, cards, X-ray: `anatomy-lesson/work/scenes.py` + `plan.py` (shots start on narration phrases).
