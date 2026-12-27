# Painting Review (YouTube channel): project instructions

Work in this folder = Painting Review videos. Everything lives here: rules, memory, code, assets, finished videos.

Read first, every session:
1. `Painting Review - Rulebook.md` (master rules; section 0 = the universal style, which is the Washington Crossing video; if an older section disagrees, section 0 wins).
2. `Project files/START HERE - for a new chat.md` (current state and how to run the pipeline).
3. `Project files/memory notes/MEMORY.md` (the user's saved preferences; read the files it lists).

Essentials:
- Talk to the user in Bengali/Banglish: short, simple, little technical talk; give pros and cons before recommending.
- Voice (since 2026-12-25): two voices in dialogue, a woman and a man, made on this Mac with Qwen3-TTS (`Project files/qwen-tts/README.md`). Script lines start with "woman:" or "man:". Claude makes the audio; the user does not need to generate anything. Replaces marin alone. Note the voice used per video.
- Start a new video from `Project files/washington-crossing/work/` (Python: `~/.venvs/whisper/bin/python`; the old `Project files/.venv` is broken). Final render 1920x1080 (1080p, user's rule of 2026-12-22; The Princes in the Tower was the last 1440p one). Run the timestamp check (`tscheck.py`) before rendering.
- Never upload or publish anything without the user's explicit OK each time. The user logs in; ask before downloading anything other than painting images; move files to Trash only after asking, never delete permanently.
- Deliver each video to `<Painting> - Painting Review/` here (mp4 + upload doc, copy with `cp -n`).
- When the user gives a new rule, add it to the rulebook with the date and to `Project files/memory notes/`.
- YouTube policy (rulebook section 17): before each upload doc, and at least monthly, open the official policy pages listed there, compare "last updated", and update section 17 (with the date) if anything changed. Tell the user.
