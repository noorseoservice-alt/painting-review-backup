---
name: sample-clip-before-render
description: Show a short 360p sample clip before the final render, and keep token use low
metadata:
  type: feedback
---

Before every final render, send a short sample clip at 360p (640x360) and wait for the user's OK.

**Why:** the user asked for it on 2026-12-03, to check the look early and to spend fewer tokens.

**How to apply:** use 360p for samples and previews; the final video is rendered at full quality at the size in [[final-render-1080p]] ([[video-quality-and-bgm-checks]]). Keep replies and image checks lean. Related: [[on-screen-text-style]]

**2026-12-05 (Washington):** the user said no more video samples for this video: send only a short sample of the cleaned-up voiceover, then cross-check everything myself (timestamps, music, frames) and do the final render without waiting for another OK.
