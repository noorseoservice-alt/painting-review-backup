import json, re, difflib, glob
tok = lambda t: re.findall(r"[a-z0-9']+", t.lower().replace("-", " ").replace("\u2019", "'"))
w = json.load(open("words-all.json")); words = w["words"]
paras = []
for f in sorted(glob.glob("by part/*.txt")):
    for i, l in enumerate([x for x in open(f, encoding="utf-8") if x.strip()]):
        paras.append((f.split("/")[-1][:2], i, l.split(":", 1)[1].strip()))
st, pl = [], []
for k, (_, _, t) in enumerate(paras):
    for x in tok(t): st.append(x); pl.append(k)
wt, wi = [], []
for i, x in enumerate(words):
    for y in tok(x[0]): wt.append(y); wi.append(i)
sm = difflib.SequenceMatcher(None, st, wt, autojunk=False)
print("dur", round(w["dur"], 1), "match", round(sm.ratio(), 3), "script", len(st), "heard", len(wt))
for op, i1, i2, j1, j2 in sm.get_opcodes():
    if op != "equal":
        t = words[wi[min(j1, len(wi) - 1)]][1]
        print(f"{int(t//60)}:{t%60:04.1f} p{paras[pl[min(i1, len(pl)-1)]][0]} {op}: {' '.join(st[i1:i2])} -> {' '.join(wt[j1:j2])}")
# long silences
g = [(words[i][2], words[i+1][1] - words[i][2]) for i in range(len(words)-1)]
print("gaps >1.5 s:", [(round(a,1), round(b,1)) for a, b in g if b > 1.5])
