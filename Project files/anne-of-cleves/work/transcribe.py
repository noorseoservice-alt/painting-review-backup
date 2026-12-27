"""Whisper word times for the 8 voice parts -> work/words<N>.json. Run with ~/.venvs/whisper/bin/python."""
import json, os, subprocess, sys
import imageio_ffmpeg, numpy as np
from faster_whisper import WhisperModel
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(os.path.dirname(HERE), "voiceover", "audio")
NAMES = {0: "0-cold-open", 1: "1-widower-and-a-map", 2: "2-painter-goes-to-duren", 3: "3-reading-the-portrait", 4: "4-rochester", 5: "5-who-tricked-whom", 6: "6-the-unraveling", 7: "7-the-painting-itself", 8: "8-wife-who-walked-away", 9: "9-ending"}
model = WhisperModel("small.en", device="cpu", compute_type="int8")
for n in ([int(x) for x in sys.argv[1:]] or range(8)):
    raw = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i", f"{A}/{NAMES[n]}.wav", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    segs, info = model.transcribe(np.frombuffer(raw, np.float32).copy(), word_timestamps=True, language="en", condition_on_previous_text=False, beam_size=5)
    words = [{"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2)} for s in segs for w in s.words]
    while words and info.duration - words[-1]["e"] > 2.0:          # Whisper sometimes stops early: transcribe the rest on its own
        off = words[-1]["e"] + .1; raw2 = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-ss", f"{off}", "-i", f"{A}/{NAMES[n]}.wav", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
        s2, _ = model.transcribe(np.frombuffer(raw2, np.float32).copy(), word_timestamps=True, language="en", condition_on_previous_text=False, beam_size=5)
        more = [{"w": w.word.strip(), "s": round(w.start + off, 2), "e": round(w.end + off, 2)} for s in s2 for w in s.words]
        if not more: break
        words += more
    json.dump(words, open(f"{HERE}/words{n}.json", "w"))
    print(n, len(words), "words", round(info.duration, 1), "last", words[-1]["e"], flush=True)
