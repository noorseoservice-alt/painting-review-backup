"""Qwen3-TTS helpers. Run with ~/.venvs/busbo-tts/bin/python (used read-only)."""
import wave, time, numpy as np, mlx.core as mx
from mlx_audio.tts.utils import load_model
mx.set_cache_limit(300_000_000)
R='mlx-community/Qwen3-TTS-12Hz-1.7B-'
def load(k): return load_model(R+k)
def save(p,a,sr=24000):
    a=np.clip(np.asarray(a,dtype=np.float32),-1,1)
    with wave.open(str(p),'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((a*32767).astype('<i2').tobytes())
def read(p):
    with wave.open(str(p)) as w:
        return np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(np.float32)/32768, w.getframerate()
def say(m,text,seed=1,**k):
    mx.random.seed(seed); t=time.time()
    a=np.concatenate([np.array(r.audio.astype(mx.float32)) for r in m.generate(text=text,lang_code='english',**k)])
    mx.clear_cache(); print(f'  {len(a)/24000:.1f}s audio in {time.time()-t:.0f}s, peak {mx.get_peak_memory()/1e9:.1f} GB',flush=True)
    return a
