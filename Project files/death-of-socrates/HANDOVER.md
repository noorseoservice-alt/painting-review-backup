# Death of Socrates: handover

**ALL DONE. Death of Socrates UPLOADED and SCHEDULED at the user's request: "The Man in This Painting Was Never There", https://youtu.be/NRLzoImX29k, public on Friday 2027-01-01 at 5:00 AM New York time (4 PM Dhaka). Thumbnail A, playlist "Stories Behind Famous Paintings", Education, AI use No, end screen (2 videos + subscribe) from 9:21. YouTube checks: no issues. Open: pin the comment after it goes public (text in the upload doc).** End screen: YouTube keeps elements out of the lowest part of the frame, so the second drawn box sits about 4% too low; move both boxes up in the engine for the next video.

## Stage 4: done
- The user approved the 360p sample on 2026-12-26.
- Final: `final/death-of-socrates-final.mp4`, 1920x1080, 30 fps, 9:40, 403 MB, -14.0 LUFS, true peak -2.2 dBFS. Render took 34 min with 2 workers.
- Checked on the final file: decodes without errors, black only in the first 0.1 s, no freeze over 3 s, no silence over 1.5 s, music check OK, voice-music gap median 20.3 dB (min 11.9), end fade present, frame sheet looks right. Not listened to by a person.
- Seen: at 8:15 the change from David's portrait to Trudaine's briefly shows both (a short dissolve, same as in the sample).
- Delivered to `Death of Socrates - Painting Review/` (main folder): mp4 (byte-identical) + upload doc.
- Thumbnail crops: `final/thumbnail/` (A is suggested). Policy check logged as rulebook 17.9.

## Stage 3: done
- Sample: `samples/death-of-socrates-sample-360p.mp4`, 9:40 (voice 8.8 min + 9 short chapter cards + 20 s end screen). -14.0 LUFS, true peak -2.2 dBFS, music check OK, voice-music gap median 20.3 dB, no black or frozen frames, timestamp check clean (`work/ts1.txt`).
- Code in `work/`: `plans.py` (all shots), `chapters.py` (engine), `diagrams.py` (our drawings), `kit.py`. `sheetall.py` makes contact sheets, `remux.py` puts new sound on a finished picture without rendering again.
- Final render: from `work/`, `nice -n 10 ~/.venvs/whisper/bin/python chapters.py render ABSOLUTE_OUT.mp4 2 1920` (in the background; resumes if stopped, but any change to the code files starts a new chunk folder). The 640 px render took 9 min; 1080p will take much longer.
- Labelled on screen as ours: first arm, hidden mother and child, round window, lyre music, vanishing point (exact spot is estimated). Dark details are labelled "brightened"; the stairs and iron ring are lifted without a label.
- On-screen names, "Plato, if I am not mistaken, was ill" and the jailer's "noblest and gentlest": checked against Phaedo (Jowett, Gutenberg 1658) on 2026-12-26, all correct.
- The user said "ok, start" on 2026-12-26 after being asked about the names in the voice.

## Before that
Script v2 (`Death of Socrates script v2.md`) and the Qwen voice pair are approved. The user has the name-check and preview mp3s; ask if any name sounded wrong before building.

## Stage 2: done
- Images: `assets/images/clean/` (mounts and frames cut off), credits and where to use them in `assets/images/CREDITS.md`, links in `credits.tsv`. All public domain or CC0.
- The Met's scan pictures must NOT be used (no Open Access mark; commercial use forbidden by their terms). Our own outline of the hidden mother and child: `assets/drawn/hidden_*.png`, made by `work/hidden_outline.py`; label "our illustration, not the real scan".
- Where each detail is in the painting: `assets/painting/DETAILS.md`.
- Voice text per chapter: `voiceover/text/01..10`.

## Voice (Qwen3-TTS, woman + man)
- `voiceover/audio/01-*.wav` ... `10-*.wav`: 48 kHz mono, -20 LUFS each, 8.8 min in all without gaps between chapters. Peaks reach -2.4 dBFS: limit in the final mix.
- Word times: `work/words1.json` ... `words10.json` (Whisper; `work/align_words.py` matches them to the script). Whisper writes lyre as "liar", Crito as "Kryto", Trudaine as "Trudane", numbers as digits: that is spelling, the sound is right. For timing use the words around them.
- Checked: every line is there and matches the script (`voiceover/check.txt`), no odd pauses, both voices steady (`check_sound.py`). No person has listened to it yet.
- Four lines sounded rushed and were redone or slowed (01-1, 06-7, 08-14, 10-2); first versions are in `voiceover/first-takes/`.
- To redo a line: from `qwen-tts/`, `4_dialogue.py TEXT OUTDIR SEED LINE`, then `finish_voice.py CHAPTER`, then `check_sound.py`.
- To hear: `voiceover/Death of Socrates - name check.mp3` and `... - full voice preview.mp3`.

## Still open
Pin the comment once the video is public.

## Notes for stage 3
- Python for the video: `~/.venvs/whisper/bin/python`. The old `Project files/.venv` is broken; no install needed.
- `trudaine_suvee` is only 487x600: small card, never full screen.
- The round window can be seen in David's own study (`david_study_1786`, CC0).
