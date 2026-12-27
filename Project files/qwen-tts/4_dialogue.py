"""Dialogue from a text file (lines 'woman: ...' / 'man: ...').
~/.venvs/busbo-tts/bin/python 4_dialogue.py TEXT OUTDIR [SEED] [line numbers to redo]
One wav per line, then OUTDIR/full.wav. Existing lines are kept unless redone."""
import sys,os; from tts_lib import *
T="Look at the dog. It is not looking at the two boys on the bed. It is staring at the door, and there is a light under it. So who is standing on the other side?"
src,out=sys.argv[1:3]; seed=int(sys.argv[3]) if len(sys.argv)>3 else 1; redo={int(x) for x in sys.argv[4:]}
os.makedirs(out,exist_ok=True)
L=[l.strip().split(':',1) for l in open(src) if l.strip()]
m=None; parts=[]; prev=None
def trim(a,th=.012,pad=1200):
    i=np.where(np.abs(a)>th)[0]; return a[max(0,i[0]-pad):i[-1]+pad*2] if len(i) else a
for n,(v,t) in enumerate(L,1):
    p=f'{out}/{n:03d}-{v}.wav'
    if n in redo or not os.path.exists(p):
        if m is None: m=load('Base-8bit')
        print(n,v,flush=True); save(p,say(m,t.strip(),seed,ref_audio=f'voices/{v}.wav',ref_text=T))
    a=trim(read(p)[0]); s=a[np.abs(a)>.02]; a=a*(.11/np.sqrt(np.mean(s**2)))   # same loudness per line
    a=np.tanh(a*1.0/.95)*.95
    if parts: parts.append(np.zeros(int(24000*(.5 if v!=prev else .65)),np.float32))
    parts.append(a); prev=v
save(f'{out}/full.wav',np.concatenate(parts)); print('full',round(sum(map(len,parts))/24000,1),'s')
