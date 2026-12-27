# Qwen3-TTS (local, free, Apache 2.0): tested 2026-12-25
- Runs on this Mac (M1, 8 GB) with mlx-audio 0.6.13 in `~/.venvs/busbo-tts` (belongs to another project: use it, do not change it). Models are in `~/.cache/huggingface` (about 8.5 GB): 1.7B VoiceDesign-6bit, CustomVoice-6bit, Base-8bit.
- Chosen pair (designed from a text description, not copies of any real or OpenAI voice): `voices/woman.wav` (from samples/F1-2) and `voices/man.wav` (from samples/M2-1). Base-8bit speaks every line with one of these two files as its reference, so the voices stay the same.
- Make a dialogue: text file with `woman: ...` / `man: ...` lines, then `HF_HUB_OFFLINE=1 nice -n 10 ~/.venvs/busbo-tts/bin/python 4_dialogue.py TEXT OUTDIR [SEED] [lines to redo]`. Then ffmpeg `atempo=0.92,loudnorm=I=-16:TP=-1.5` (about 155 wpm). Check the words with `3_check_words.py` (whisper venv).
- Speed: about 3 seconds of work per second of speech, so 8 minutes of video takes about 25-30 min. Peak memory 7.9 GB: run nothing heavy beside it, and one model at a time.
- Respell hard names in the text (Crito = "Cry-toe"). No built-in English woman; Ryan and Aiden are the built-in English men.
- Measured against marin/cedar: pitch 202 vs 206 Hz and 109 vs 105 Hz; similarity 0.98 and 0.97, where two parts of the same voice give 0.996 and marin vs cedar 0.947. Same type of voice, not the same voice.
