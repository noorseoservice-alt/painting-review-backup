"""Whisper check of samples. Run with ~/.venvs/whisper/bin/python 3_check_words.py FILES"""
import sys; from faster_whisper import WhisperModel
w=WhisperModel('small.en',compute_type='int8',cpu_threads=4)
for f in sys.argv[1:]:
    s,i=w.transcribe(f,word_timestamps=True); s=list(s); W=[x for y in s for x in y.words]
    d=W[-1].end-W[0].start; print(f.split('/')[-1],f'{len(W)/d*60:.0f} wpm |',' '.join(y.text.strip() for y in s))
