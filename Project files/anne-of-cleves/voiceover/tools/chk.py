import glob, re, difflib, numpy as np, subprocess
from faster_whisper import WhisperModel
FF="/Users/noor/.venvs/whisper/lib/python3.9/site-packages/imageio_ffmpeg/binaries/ffmpeg-macos-aarch64-v7.1"
VO="/Volumes/Noor SSD/01 Clients/Painting Review/Project files/anne-of-cleves/voiceover"
m=WhisperModel("small.en",device="cpu",compute_type="int8",cpu_threads=4)
tok=lambda t:re.findall(r"[a-z0-9']+",t.lower().replace("-"," ").replace("’","'"))
for f in sorted(glob.glob(VO+"/audio/[0-9]-*.wav")):
    n=int(f.split("/")[-1][0])
    txt=open(glob.glob(VO+"/PASTE into voice app/%d - *.txt"%n)[0]).read()
    txt=re.sub(r"(?m)^(cedar|marin): ","",txt)
    raw=subprocess.run([FF,"-hide_banner","-loglevel","error","-i",f,"-ac","1","-ar","16000","-f","f32le","-"],capture_output=True).stdout
    segs,_=m.transcribe(np.frombuffer(raw,np.float32).copy(),language="en",beam_size=5,condition_on_previous_text=False)
    hyp=" ".join(s.text for s in segs)
    a,b=tok(txt),tok(hyp)
    sm=difflib.SequenceMatcher(None,a,b,autojunk=False)
    print(n,round(sm.ratio(),3),len(a),len(b))
    for op,i1,i2,j1,j2 in sm.get_opcodes():
        if op!="equal" and (i2-i1>2 or j2-j1>2): print("   ",op,a[i1:i2],"->",b[j1:j2])
