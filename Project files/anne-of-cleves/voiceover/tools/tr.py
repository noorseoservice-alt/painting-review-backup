import sys, json, subprocess, numpy as np
from faster_whisper import WhisperModel
ff = "/Users/noor/.venvs/whisper/lib/python3.9/site-packages/imageio_ffmpeg/binaries/ffmpeg-macos-aarch64-v7.1"
src, out = sys.argv[1], sys.argv[2]
raw = subprocess.run([ff, "-hide_banner", "-loglevel", "error", "-i", src, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True).stdout
model = WhisperModel("small.en", device="cpu", compute_type="int8", cpu_threads=4)
segs, info = model.transcribe(np.frombuffer(raw, np.float32).copy(), word_timestamps=True, language="en", condition_on_previous_text=False, beam_size=5)
words = [[w.word.strip(), round(w.start, 3), round(w.end, 3)] for s in segs for w in s.words]
json.dump({"dur": len(raw) / 4 / 16000, "words": words}, open(out, "w"))
print(src, len(words), "words")
