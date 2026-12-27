---
name: final-render-1080p
description: From the video after The Princes in the Tower, render the final at 1080p (1920x1080), not 1440p
metadata:
  type: feedback
---

On 2026-12-22 the user said: from the next video on, render at 1080p. The Princes in the Tower stays 1440p (it was already rendering).

**Why:** the user's own decision; they gave no reason.
**How to apply:** final render 1920x1080, 30 fps, same quality settings (rulebook 11.3, 11.7). Run `chapters.py render OUT.mp4 2 1920`. Samples stay 360p ([[sample-clip-before-render]]).
