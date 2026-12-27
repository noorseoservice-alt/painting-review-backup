---
name: painting-review-channel
description: "The user's YouTube channel Painting Review (@PaintingReview): format, branding, voice and tools for its long-form videos"
metadata:
  node_type: memory
  type: project
  originSessionId: d42ad037-2321-405f-8b3b-d869049be9bd
  modified: 2026-12-01T08:39:39.128Z
---

The user runs the YouTube channel "Painting Review" (@PaintingReview, channel UCYWWB4pUUE-lzKw1u7D27KA): faceless 15-min English videos telling the hidden story behind one famous painting. The user prefers to talk in Banglish (Bengali written in Latin letters).

- Branding: cream #FBF1E5, dark brown #3E2416, burnt orange #C4520F; "PR" monogram logo with a paintbrush; serif titles (Baskerville works); tagline "The stories behind the world's most famous paintings". Thumbnails use big bold white uppercase text with a glowing ring; the user makes their own thumbnails.
- Subscribe asks: earlier videos had one at the start and one at the end; Dr Tulp V2 (the user's brief, 2026-12-01) has only one, at the end.
- Voiceover: the user's Speechelo (Blaster Online) account (plan "SPEECHELO", not PRO, so PRO voices like Liam are locked). Videos 1–3 used "Arthur" (English, British). From The Slave Ship (2026-12-01) on: US English, voice "Nolan" (radio value en-US-AndrewMultilingualNeural), chosen by the user from samples of Nolan, Billy and Derek. Billy (Matthew) exports at only 48 kbps, so avoid it. 5,000-character limit per generation, so generate one chapter at a time. The user logs in themselves.
- Music: YouTube Audio Library (Studio there is signed in to the user's other channel; tracks are fine to use on any channel).
- Images: public domain or CC0 first (Wikimedia Commons, Met Open Access). CC BY is fine when credited in the description (Judith used Sailko CC BY 3.0 photos).
- Videos made: The Ambassadors (Holbein, 1080p) and The Raft of the Medusa (Géricault, 1440p), both 2026-11-29; Judith Slaying Holofernes (Artemisia, 1440p, 17:39, MUSIC_VOL 0.063) on 2026-12-01; The Slave Ship (Turner, 1440p, 16:08, Nolan voice, MUSIC_VOL 0.095) on 2026-12-01. The Skating Minister (Raeburn/Danloux, 1440p, 11:34, Nolan, MUSIC_VOL 0.073, seven Audio Library tracks, one per chapter) delivered 2026-12-05. Earlier videos on the channel: Seurat's La Grande Jatte, John Martin. Remaining low-competition topics from the 2026-11-30 gap research: Liberty Leading the People, Death of Sardanapalus, Anatomy Lesson of Dr Tulp, Third of May. Avoid (saturated): Garden of Earthly Delights, Las Meninas, Fallen Angel, Saturn, Ophelia.
- Speechelo tips: after each generation a "Voice Over has been created!" popup (swal2, OK button) blocks the next click until closed. Long texts may first show a "split your text" popup; click "Just generate my voiceover as it is!". US neural voices ignore blank lines, so put the pause tag `[sPause sec=0.6 ePause]` at the end of each paragraph (about 1 s of pause in all; `sec=0.4` between verse lines). The tags also make paragraph breaks easy to find with silencedetect (pauses of 0.93 s or more). The JS tool times out at 45 s: start the generation in one call, poll in another.
- Speechelo character quota: 500,000 characters in a ROLLING 30-day window, not a monthly reset. Each day's usage comes back 31 days later (the page's "View Usage" link opens a popup with an echarts daily chart; read it with `echarts.getInstanceByDom` on the `[_echarts_instance_]` element). On 2026-12-05 it read 498,543 used (1,457 left); expected refills: Dec 8 +3,745, Dec 12 +8,813, Dec 14 +3,416, Dec 17 +7,402, Dec 28 +11,740, then big ones Dec 29 to Jan 2 (+50k, +31k, +53k, +146k, +75k). The aviation videos share it. A video needs about 1,000-1,100 chars per minute with pause tags. Check the counter before each new voiceover.
- Skating Minister voiceover pipeline (2026-12-04): skating-minister/work/split_vo.py (auto year-to-words, name respellings), serve_tts.py on 127.0.0.1:8767, one JS loop generating 00–07, then vo_master.py; also a name-check mp3 of the paragraphs with respelled names for the user to hear.
- Speechelo shared account: another session (the user's aviation videos) can generate at the same time. Match each new mp3 to its row text before downloading it; the newest row may not be yours (it happened on 2026-12-03).
- Long renders: run detached (nohup) with per-segment resume, since a session restart kills background jobs.
- Windows PC (2026-12-01): the user also chats from a Windows PC over Remote Control and wants to make videos there.
  - I built a Windows-ready "Painting Review Toolkit": the patched scripts, a CLAUDE.md holding all these channel rules, setup.bat, tools/check_setup.py and tools/unpack_extras.py, with The Slave Ship as the example project.
  - The full zip is at ~/Downloads/Painting Review Toolkit.zip; the source is the session's toolkit/ folder.
  - Files sent to Remote Control are capped at 30 MiB, so it went as a main zip plus three "extra" zips; EBB is split in two and rejoined with a SHA-256 check.
  - Finished videos (1+ GB) can't be sent that way either.

Related: [[video-quality-and-bgm-checks]]

**Gap research 2026-12-04** (the user wants topics nobody covered well in the last 1–2 years; YouTube search, logged out, top ~20 results, long videos only). Best gaps (old demand / best video of the last 2 years): Death of Socrates (4.5M Nerdwriter 11y / ~10k), Third of May (603k Smarthistory 11y / ~2k), Lady Jane Grey painting (49k; history videos 557k / 32k), Bar at the Folies-Bergère (174k / 523), Execution of Maximilian (170k / 82), Oath of the Horatii (230k / 3.9k). Crowded now: Isle of the Dead, Hunters in the Snow, Hay Wain, Arnolfini, Night Watch, Tower of Babel (Bible channels). Script: scratchpad yt_gap.py (YouTube shows ages as "1y ago", "3mo ago").
Second pass (same day; the user wants zero videos in the last 2 years, seasonal welcome): The Skating Minister (BBC doc 206k, 7y; nothing in 2 years; winter fit) and The Fairy Feller's Master-Stroke (Dadd doc 306k, 5y; only tiny recent ones; Queen song shares the name) are the real gaps. Whistler's Mother's 251k was a horror film, not the painting. Christmas paintings (Mystic Nativity, Census at Bethlehem, Bruegel Adoration) show little demand. Always check that a big view count is really about the painting.

- Washington Crossing the Delaware (2026-12-05): style v3 and script v1 (2,064 words, ~13:45) approved. User then asked me to make it in Speechelo (Nolan = en-US-AndrewMultilingualNeural, AI Voice engine, normal tone; pause tag [sPause sec=0.6 ePause]). Done 2026-12-05: name-check + cold open (58 s) in washington-crossing/voiceover/audio. Quota then 267 left; Speechelo server date lags Dhaka by ~6 h. Plan: ch1+ch2 (3,913 chars) when Nov 7 usage returns (Dec 8), ch3-7 (8,147) when Nov 11 usage returns (Dec 12). Texts in voiceover/tts/*.txt. Next: build the full Apple-style pipeline, 360p sample, timestamp check (rule 11.6), render.
- Washington cold open (360p sample, real voice) approved 2026-12-05. Renderer: washington-crossing/work/make_video.py (imports style_demo; part 0 = cold open + title card; scale scene, sleet overlay, chips, focus cards). Add parts 1-7 there when voice arrives.
