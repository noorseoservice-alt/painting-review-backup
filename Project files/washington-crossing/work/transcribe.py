"""Whisper word times for the 8 dialogue clips -> work/words<N>.json. Run with ~/.venvs/whisper/bin/python."""
import json, os, subprocess
import imageio_ffmpeg, numpy as np
from faster_whisper import WhisperModel
HERE = os.path.dirname(os.path.abspath(__file__)); V = os.path.expanduser("~/Downloads/Painting Review/Washington voice")
model = WhisperModel("small.en" if os.environ.get("W_SMALL") else "base.en", device="cpu", compute_type="int8")
for n in range(8):
    raw = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i", f"{V}/{n}.wav", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    segs, info = model.transcribe(np.frombuffer(raw, np.float32).copy(), word_timestamps=True, language="en", condition_on_previous_text=False, beam_size=5)
    words = [{"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2)} for s in segs for w in s.words]
    json.dump(words, open(f"{HERE}/words{n}.json", "w"))
    print(n, len(words), "words", round(info.duration, 1), "last", words[-1]["e"], flush=True)
