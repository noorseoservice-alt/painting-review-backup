---
name: deliver-videos-to-downloads
description: Put every finished Painting Review video and its YouTube upload doc in its own subfolder under ~/Downloads/Painting Review
metadata:
  node_type: memory
  type: feedback
  originSessionId: d42ad037-2321-405f-8b3b-d869049be9bd
  modified: 2026-12-01T03:34:00.441Z
---

Every finished Painting Review video gets its own folder inside `~/Downloads/Painting Review/`, named "<Painting> - Painting Review". Inside it go two files:
- "<Painting> - Painting Review.mp4"
- "<Painting> - YouTube upload.md"

The user set this up themselves on 2026-12-01 and said "ei rokom folder kore rakhbe". Before that they had said "ekhon theke ekhane output dibe".

Existing folders follow this pattern: The Ambassadors, The Raft of the Medusa and Judith Slaying Holofernes.

**Why:** The session's work folder sits under the hidden ~/Library folder, so the user couldn't find the videos with Finder search. They want one tidy folder per video.

**How to apply:**
- After the final checks pass, create the subfolder.
- Copy the final MP4 and the upload doc into it with `cp -n`. If a file with that name already exists, ask the user first.
- Check that each copy's size matches the original.
- Once the copy is verified, offer to move the original out of the session folder to Trash. Never delete permanently.
- Previews stay in the session folder.
- In the report, give the user the path: Downloads › Painting Review › <Painting> - Painting Review.

Related: [[painting-review-channel]], [[video-quality-and-bgm-checks]]

Shorts (from 2026-12-04) go in `~/Downloads/Painting Review/Shorts/` with one `Shorts - YouTube upload.md` (title, description, related video, post date for each). Built by `shorts/make_short.py SRC START END "HEAD|LINE" "CTA" OUT [640 for a 360p sample]`: blurred fill, 16:9 video in the middle, headline above, "Full story" box in the last 6 s. The source is the opening of the long video (end of the cold open). If the delivered mp4s are gone (the user moves them after upload), rebuild the source from `<project>/work/segments/ch00.mp4` + `<project>/work/mix.wav`. Post each Short only after its long video is public.
