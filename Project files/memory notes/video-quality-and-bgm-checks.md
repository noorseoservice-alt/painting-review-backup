---
name: video-quality-and-bgm-checks
description: "For the user's long-form painting videos, keep background music audible the whole way through and render at maximum quality"
metadata:
  node_type: memory
  type: feedback
  originSessionId: d42ad037-2321-405f-8b3b-d869049be9bd
  modified: 2026-12-01T06:51:42.724Z
---

The user noticed background music was missing after ~14 min in the first Painting Review video (The Ambassadors, 2026-11-29) and asked that video quality be "100%" next time.

**Why:** The music bus faded out with EBB's soft ending and AETHER's very quiet intro (crossfade at 870s), and heavy sidechain ducking (ratio 10) then buried it. I only spot-checked a few timestamps, so I missed it.

**How to apply:**
- Before the final mux, measure the music bus every ~15s across the whole timeline; no stretch should drop below about -30 dB.
- When joining tracks, trim quiet intros/outros and crossfade where both are at full level. Do not put the join under a chapter card.
- Music level: the user found music only ~10 dB under the voice too loud ("ear a lagche") in video 2. Aim for a median gap of about 18 dB under narration (at least 12 dB at the worst moment), and about -23 to -25 dB music-only on cards in the final file. Settings that worked: music volume 0.075 before the mix (Arthur voice; the louder US voice Nolan needed 0.095 to reach a ~20 dB median gap), sidechaincompress threshold 0.015, ratio 5, then loudnorm I=-14. Always re-measure the gap after changing the voice. Low-gap 5 s blocks right at chapter ends/cards are fine (voice stops, music-only). Measure the voice-to-music gap in 5 s blocks before the final.
- Video: render with LANCZOS/bicubic (not bilinear) sampling, x264 CRF 16-17 preset slow, and consider a 4K export so YouTube serves a higher bitrate. Check the full output, not just sample frames.
- Footage scans: museum and library scans (for example RMG and the National Library of Wales) often include Kodak or ColorChecker strips, grey mounts, tape and catalogue numbers. Before rendering, make a contact sheet of every footage canvas and crop that clutter off the source (keep the originals in assets/footage_orig). In The Slave Ship, the Brookes and Granville Sharp scans slipped through and ch03 had to be re-rendered (2026-12-01).

Related: [[painting-review-channel]]

**2026-12-03 (Dr Tulp sample):** the user said the music was slightly too loud at MUSIC_VOL 0.095 and asked to lower it a little. Now 0.073 (about 2.3 dB lower); start from there on the next video.

**2026-12-05 (Skating Minister final, one Audio Library track per chapter):** chapter cards came out at -30 to -33 dB because each new track's soft opening sat under its card. Measure every card in the final file (1.5 s astats); `CARD_LIFT` in skating-minister/work/build.py lifts the music only on chosen cards (dB per card id), which brought them to -25 to -28 with no re-render (audio + final only).

**2026-12-05 (Washington, track start points):** EBB is near-silent for its first ~25 s (start it at 75 s or later). Red Shift is only 4:00 long, builds at 150-225 s and fades after 230 s, so the offset plus the chapter's length must end before ~225 s. The music-bus check flagged both; always re-run it after the voice changes chapter lengths.
