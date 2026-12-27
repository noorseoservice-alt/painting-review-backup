---
name: feedback-timestamp-check-before-render
description: "Before every final render, check the timeline timestamp by timestamp against the narration, fix errors, then render (user rule 2026-12-05)"
metadata:
  type: feedback
---

On 2026-12-05 the user said: before the final render, check the timestamps for any mistake, then render; write it into the rules. It is rule 11.6 in the rulebook ([[painting-review-rulebook]]).

**Why:** the user wants mistakes caught before an hour-long render, not after.

**How to apply:** after the 360p sample is approved and before `build.py render`, make a list of every shot: start time, the narration words at that moment, what is on screen, text/callout, SFX, music cue. Check picture vs words, text appearing exactly when its subject is spoken, no gaps/blank frames/overlapping text, chapter cards and music changes in place, upload-doc chapter times = card times. Fix, then render, and tell the user the result briefly. Related: [[sample-clip-before-render]], [[video-quality-and-bgm-checks]].
