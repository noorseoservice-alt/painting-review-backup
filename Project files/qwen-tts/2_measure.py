"""Compare samples with marin/cedar: voice similarity (speaker encoder), pitch, level."""
import glob,sys,os; from tts_lib import *
REF=sys.argv[1]; m=load('Base-8bit')
def emb(a):
    e=np.array(m.extract_speaker_embedding(mx.array(a)[None]).astype(mx.float32)).ravel(); return e/np.linalg.norm(e)
def f0(a,sr=24000):
    v=[]; n=1200
    g=np.sqrt(np.mean(a**2))
    for i in range(0,len(a)-n,480):
        x=a[i:i+n]
        if np.sqrt(np.mean(x**2))<g*.6: continue
        x=x-x.mean(); c=np.correlate(x,x,'full')[n-1:]; lo,hi=sr//320,sr//65
        k=lo+int(np.argmax(c[lo:hi]))
        if c[k]>.5*c[0]: v.append(sr/k)
    return np.percentile(v,[50,10,90]) if v else (0,0,0)
r={k:read(f'{REF}/{k}.wav')[0] for k in ('marin','cedar')}
half={k:(emb(a[:len(a)//2]),emb(a[len(a)//2:])) for k,a in r.items()}
E={k:emb(a) for k,a in r.items()}
print('same-voice baseline',{k:round(float(a@b),3) for k,(a,b) in half.items()},'marin vs cedar',round(float(E['marin']@E['cedar']),3))
print('ref pitch',{k:np.round(f0(a)).tolist() for k,a in r.items()})
for p in sorted(glob.glob(sys.argv[2])):
    a,_=read(p); e=emb(a); q=f0(a)
    print(f"{os.path.basename(p):24s} marin {e@E['marin']:.3f} cedar {e@E['cedar']:.3f} pitch {q[0]:.0f} ({q[1]:.0f}-{q[2]:.0f}) len {len(a)/24000:.1f}s peak {np.abs(a).max():.2f}")
