# Painting Review: start here (for a new Claude chat)

Read first:
1. `~/Downloads/Painting Review/Painting Review - Rulebook.md` (master rules, always follow).
2. `memory notes/` in this folder: the user's preferences from the earlier chat (Bengali replies, short and simple; ask before publishing; pros and cons per option).

## CURRENT WORKFLOW (2026-12-23, replaces older notes below)
- Every video is made in 4 stages, one new session per stage (rulebook 1.9): 1 script, 2 voice + images, 3 video build + 360p sample, 4 final render + upload doc.
- In a new session, read the video's `Project files/<video>/HANDOVER.md` and do only the stage it names next. At the end of the stage, update that file, give the user a one-line message to paste into the next session, and stop.
- (2026-12-25) NEW VIDEO GUIDELINE from the user: read `New video guideline 2026-12-25.md` (main folder) and rulebook 0.3 before stage 1. 7-9 min, detail-by-detail walk through the painting, statement titles. It replaces the length line below. Death of Socrates script v1 was written before it.
- Length: no fixed length. In stage 1, Claude sets it per topic from competitor data (length vs views) and how much real story there is, and tells the user the number and why (rulebook 3.6). Older lengths below are out of date.

## Washington Crossing the Delaware (in progress, 2026-12-05)
- Everything is built and tested except the voice. Style, script v1, pronunciations and the cold open are approved.
- Code: `washington-crossing/work/`. Run with `~/.venvs/whisper/bin/python` from that folder (the old `.venv` is broken).
  - `chapters.py voices` copies the chapter mp3s (names start with 1–7) from `~/Downloads/Painting Review/Washington voice/`.
  - `tscheck.py OUT.txt` checks every timestamp (rule 11.6). `chapters.py still ch3 20 OUT.jpg 640` makes one frame.
  - `chapters.py render OUT.mp4 2 1920` renders the final video (1080p since 2026-12-22) (about 6 workers; 640 px takes about 10 min).
  - `upload_doc.py OUT.md VIDEO.mp4` writes the upload doc.
- Narration text: `washington-crossing/washington-voiceover-chapters-1-7.md`.
- Music: `assets/music/` (Density & Time, YouTube Audio Library).
- `~/Downloads/Painting Review` lives on the "Noor SSD" drive, so the drive must be connected.

## Next steps once the voice is in
1. Check the voice against the narration, cut extra parts, fix level and tone. Send the user one short voice sample only (no video sample this time).
2. Run `chapters.py voices`, then `tscheck.py`. Fix any "nothing new for over 8 s" warnings.
3. Run the audio checks: whole video -14 LUFS, music 18–22 dB under the voice, music-only cards -23 to -28.
4. Cross-check everything yourself, then do the final 1080p render.
5. Ask the publish date, then write the upload doc. Deliver to `~/Downloads/Painting Review/Washington Crossing the Delaware - Painting Review/`.
6. Make the Short with `shorts/make_short.py`.
- Washington Crossing voice (2026-12-05): Google AI Studio, Gemini 2.5 Flash Preview TTS, voice Algieba; cold open generated, final OK pending. Cold-open Scene prompt: calm warm documentary narrator, clear American English, unhurried.
- Dialogue style test (2026-12-05, test only): male Algieba + female Sulafat.
- DECIDED (2026-12-05): the whole Washington video is a two-person dialogue, Algieba (man) + Sulafat (woman). This replaces the single-narrator script and the Speechelo plan; dialogue script needs the user OK before generating.
- (2026-12-05) Dialogue script approved ("start making it"). Dual voice is a ONE-TIME trial for Washington only; later videos go back to a single voice.
- Cold open dialogue generated in AI Studio (Text mode, "Speaker 1:/Speaker 2:"), 59 s; waiting for user download. TTS texts: "Washington voice/tts-dialogue/0..7.txt"; save audio as "Washington voice/<n>.wav". Verify all parts once after the last download.
- (2026-12-05, night) FINAL DONE: 1440p video (12:42) and upload doc are in the "Washington Crossing the Delaware - Painting Review" folder. Nothing uploaded. Voices: Gemini 2.5 Flash Preview TTS, Algieba + Sulafat. Still open: user watches it (listen near 8:55, "lets him pack"), picks the publish date, then the Short. Fixed in code: audio mix now runs in separate ffmpeg steps (one big graph hung); rounding-gap crash in chunk(); `chapters.py render` has no true-peak limit, so limit before AAC (final peak -2.4 dBFS). `voices` command and upload_doc's ffprobe call are outdated.
- (2026-12-06) User: the video is very good; its style is now the universal standard for Painting Review videos (rulebook section 0). No Short needed for Washington. Publish date still to come.
- (2026-12-06) DECIDED: all future Painting Review videos use two voices (Algieba + Sulafat, AI Studio). This replaces the earlier one-time-trial note.
- (2026-12-08) CURRENT VOICE, replaces all earlier voice lines: cedar (man) + marin (woman) for every Painting Review video, made in the user's voiceover app (script parts start with "cedar:" / "marin:"; saves to ~/Downloads). Chosen by the user after hearing a sample. Washington was made with Algieba + Sulafat.
- (2026-12-12) NEXT VIDEO: The Execution of Lady Jane Grey (Delaroche). Washington and Skating Minister are being published by the user. Research notes: `lady-jane-grey/research notes.md`. Waiting for the user to pick the length (options sent 2026-12-12), then script (cedar:/marin:), then user OK, then voice. This Mac has no Python 3.13 (the .venv is broken); install it before rendering, ask the user first.
- (2026-12-12) Lady Jane Grey: length B (13-14 min) chosen. Script v1 written: `lady-jane-grey/Lady Jane Grey dialogue script v1.md` (cedar:/marin:). Waiting for the user's OK (rule 4.4) before any voice. Facts-to-check list is at the end of the script.
- (2026-12-12) Lady Jane Grey script v1 APPROVED by the user ("Thik ache, OK"). Fact checks done and the script fixed. Voice parts ready: `lady-jane-grey/voiceover/tts/0.txt` (cold open) to `8.txt` (ending), plus `name-check.txt` (generate first, listen for names). The user presses generate in the voiceover app (cedar + marin); files land in Downloads. Next: user sends the name-check, then parts; then build video from washington-crossing/work (needs Python 3.13 on this Mac first).
- (2026-12-12) User asked for the voice text split per voice. Done: `lady-jane-grey/voiceover/by-voice/cedar/<part>.txt` and `.../marin/<part>.txt` (parts 0-8 + name-check, one line per paragraph, no "cedar:" prefix). `by-voice/order.tsv` gives the true order (part, order, voice, line number in that voice's file). When the audio comes, cut each file at the paragraph pauses (count must match order.tsv) and interleave in order.
- (2026-12-12, correction) The user's voice app wants ONE script box with lines "name: text" (screenshot example "Rafi: ... / Mitu: ..."). So the right files are the combined ones: `lady-jane-grey/voiceover/PASTE into voice app/` (0-8 + name-check, lines start with cedar: / marin:). The by-voice folder is NOT needed; ignore it (ask before trashing).
- (2026-12-12) User then asked for marin's lines alone: `lady-jane-grey/voiceover/PASTE marin only/` and `PASTE cedar only/` (files 0-8 and name-check; each line keeps its "marin:" / "cedar:" prefix; one voice per file). Interleave by `by-voice/order.tsv`.
- (2026-12-12) All marin lines in one file: lady-jane-grey/voiceover/marin - ALL parts in one file.txt (41 lines, parts 0-8, blank line between parts).
- (2026-12-12) All cedar lines in one file: lady-jane-grey/voiceover/cedar - ALL parts in one file.txt (parts 0-8, blank line between parts).
- (2026-12-12) Voice DONE for Lady Jane Grey: the user generated "Cedar er sob.mp3" and "Marin er sob Voice .mp3" (in the main Painting Review folder). I cut them per line with Whisper word times (`~/.venvs/whisper/bin/python`, works on this Mac; scripts in the session scratchpad, copy in lady-jane-grey/voiceover/tools if needed), levelled both to -20 LUFS, joined in script order with 0.35 s between speakers. Parts: `lady-jane-grey/voiceover/audio/0-cold-open.wav` ... `8-ending.wav` (total about 12:11) + `Lady Jane Grey - full dialogue preview.mp3`. All 9 parts match the script (Whisper similarity 0.93-1.0). Still open: the user should listen for name pronunciations (Delaroche, Feckenham, Landseer, Ascham). Note: order.tsv column 4 is the line number WITHIN the part, not global. Voice peak after levelling is about -0.2 dBFS: limit in the final mix.

**2026-12-12 (Lady Jane Grey: video code ready, 360p sample made):** work folder `lady-jane-grey/work/` (Python: `~/.venvs/whisper/bin/python`). Files: `chapters.py` (plans for ch0-7 + engine), `diagrams.py` (family tree, timelines, Tower plan, flood, rolled canvas), `kit.py`, `make_video.py`, `narration.txt` is in `lady-jane-grey/`. Word times: `transcribe.py` (Whisper small.en, writes words0-7.json; part 7 = chapters 7 + ending merged in `voiceover/audio/7-lost-and-ending.wav`). Check: `python tscheck.py OUT.txt` (clean), stills: `python sheet.py ch3 OUT.jpg 960`. Sample: `python chapters.py render ../samples/lady-jane-grey-sample-360p.mp4 6 640` (4.6 min). Result: 12:43 total, mix -14.3 LUFS, music check OK, voice-music gap median 17.4 dB. Music = same 8 Density & Time tracks as Washington, new order (no new downloads). WAITING for the user's OK on the sample before the final 2560x1440 render (`... render OUT 6 2560`), then upload doc (ask publish date) and delivery to `Lady Jane Grey - Painting Review/`.

## 2026-12-12 (later): Lady Jane Grey FINAL RENDER DONE
- User OK'd the sample. Final 2560x1440, 12:43.43, -14.3 LUFS, true peak -1.1 dBFS, music check OK. Render took 63 min (6 workers).
- File: lady-jane-grey/final/lady-jane-grey-final.mp4, copied to "Lady Jane Grey - Painting Review/".
- TODO: ask user publish date (rule 16.2), write upload doc (adapt work/upload_doc.py), rule 12 checklist, image contact sheet (rule 6.4). Do NOT upload without OK.

## 2026-12-13: Jane checklist and title
- Checked on the final mp4: no blank frames (black only at start and two intended fades at 71.5 s and 77.9 s), no frozen frames over 4 s, end fade present, 20 image contact sheet looks clean.
- User chose title option 1 "A Flood Destroyed This Painting. Then Someone Unrolled It." + thumbnail "LOST 45 YEARS". Publish date still unknown. Next: ask for the date, then write the upload doc.

## 2026-12-13 (later): Jane upload doc done
- Upload doc: lady-jane-grey/final/Lady Jane Grey - YouTube upload.md (copied to "Lady Jane Grey - Painting Review/"). Script: work/upload_doc_jane.py (no ffprobe on this Mac, run it without the mp4 argument).
- User publishes Jane themselves on Sunday 2026-12-13. Next: pick next 2 topics (suggested Third of May + Execution of Maximilian), one video per chat.

## 2026-12-22: The Princes in the Tower FINAL RENDER DONE
- Work folder `princes-in-the-tower/work/` (main engine `chapters.py`; `plans_src.py` is stale). Final: 2560x1440, 20:14, -14.3 LUFS, true peak -1.2 dBFS, one voice (marin). Render took about 2 hours with 2 workers (free memory was 31% at start).
- Audio limiter in `build_audio` is now 0.76 (0.84 gave -0.7 dBTP after AAC).
- Delivered: `Princes in the Tower - Painting Review/` holds the mp4 only. No upload doc (the user asked to undo it on 2026-12-22); make one only if asked. Nothing uploaded.
- From the next video on, final render is 1920x1080.
- 2026-12-23: upload doc recreated on request (in the delivery folder).

## 2026-12-23: Death of Socrates, stage 1
- Script v1 written, waiting for the user's OK. See `death-of-socrates/HANDOVER.md`.
- (2026-12-25) Qwen3-TTS tested at the user's request for two-voice videos: works locally, free, Apache 2.0. Pair chosen (woman F1-2, man M2-1); setup and commands in `Project files/qwen-tts/README.md`, sample `Voice comparison/3 - Qwen woman + man.wav`. ACCEPTED by the user on 2026-12-25: this pair is now the voice for new videos and replaces marin alone (rule of 2026-12-22).
- (2026-12-25) Next video, Death of Socrates: script v2 (two voices, about 8 min, new guideline) was approved 2026-12-25; stage 2 (voice and images) is next. See `death-of-socrates/HANDOVER.md`. Note: `Project files/.venv` is broken ; build with `~/.venvs/whisper/bin/python` as Lady Jane Grey did. No install needed.
- (2026-12-25) Death of Socrates stage 2 DONE: Qwen voice (8.8 min), word times and 11 images with credits. Next: stage 3. See `death-of-socrates/HANDOVER.md`. `voiceover/make_voice.sh` there gives way to other renders by itself: reuse it for the next video (change the path).

- (2026-12-26) Death of Socrates stage 3 built: 360p sample ready (9:40), waiting for the user's OK. Then stage 4. Newest engine to copy for the next video: `death-of-socrates/work/` (plans.py is separate from the engine). See `death-of-socrates/HANDOVER.md`.

- (2026-12-26) Death of Socrates stage 4 DONE: final 1080p video (9:40) and upload doc are in `Death of Socrates - Painting Review/`. Nothing uploaded. Open: title, publish date, thumbnail (crops in `death-of-socrates/final/thumbnail/`). Next: a new video, stage 1, in a new session.

- (2026-12-26) Death of Socrates UPLOADED and SCHEDULED at the user's request: "The Man in This Painting Was Never There", https://youtu.be/NRLzoImX29k, public on Friday 2027-01-01 at 5:00 AM New York time (4 PM Dhaka). Thumbnail A, playlist "Stories Behind Famous Paintings", Education, AI use No, end screen (2 videos + subscribe) from 9:21. YouTube checks: no issues. Open: pin the comment after it goes public (text in the upload doc). Browser: Dolphin Anty profile "Painting Review" (channel UCYWWB4pUUE-lzKw1u7D27KA); the profile "Noor & Saiful" is another channel (Fit Cyclist), never upload there. app_* tools only reach that other window, so use full-screen control, and do not press Escape (it seems to stop Claude's control). End screen: YouTube keeps elements out of the lowest part of the frame, so the second drawn box sits about 4% too low; move both boxes up in the engine for the next video.

- (2026-12-26) GITHUB BACKUP: rules, scripts, code and the voice folder are in the PUBLIC repo (public at the user's request, 2026-12-26: anyone can read what a backup sends) https://github.com/noorseoservice-alt/painting-review-backup (no videos, music or pictures). Not automatic: when the user asks for a backup, run `zsh "Project files/backup/backup.sh"`. New computer: `SETUP - new computer.md`.
