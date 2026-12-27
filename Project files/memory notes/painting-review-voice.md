---
name: washington-voice-ai-studio
description: Washington Crossing voice is being made in Google AI Studio instead of waiting for Speechelo quota
metadata:
  type: project
---

On 2026-12-05 the user said to make the Washington Crossing voice in Google AI Studio now (as in their cycling project), picking a voice, instead of waiting until Dec 8. Model: Gemini 2.5 Flash Preview TTS (free, no billing). My pick: Algieba; cold-open sample generated, user approval still pending. All parts including the cold open need the same voice. The user presses the download button.
**Rule (2026-12-05):** always note which voice is used per video (rulebook 5.6).
- Test (2026-12-05): two-person dialogue about the painting, male Algieba + female Sulafat, 41 s, same model; test only, user opinion pending.
- DECIDED (2026-12-05): the whole Washington video is a two-person dialogue, Algieba (man) + Sulafat (woman). This replaces the single-narrator script and the Speechelo plan; dialogue script needs the user OK before generating.
- (2026-12-05) Dialogue script approved ("start making it"). Dual voice is a ONE-TIME trial for Washington only; later videos go back to a single voice.
- (2026-12-06) NEW, replaces the one-time-trial line: all future Painting Review videos use two voices, Algieba (man) + Sulafat (woman), Google AI Studio.
- (2026-12-08) CURRENT VOICE, replaces all earlier voice lines: cedar (man) + marin (woman) for every Painting Review video, made in the user's voiceover app (script parts start with "cedar:" / "marin:"; saves to ~/Downloads). Chosen by the user after hearing a sample. Washington was made with Algieba + Sulafat.
- (2026-12-25) Qwen3-TTS tested at the user's request for two-voice videos: works locally, free, Apache 2.0. Pair chosen (woman F1-2, man M2-1); setup and commands in `Project files/qwen-tts/README.md`, sample `Voice comparison/3 - Qwen woman + man.wav`. ACCEPTED by the user on 2026-12-25: this pair is now the voice for new videos and replaces marin alone (rule of 2026-12-22).
