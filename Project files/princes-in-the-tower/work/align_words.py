"""Word times for each paragraph: narration words matched to the Whisper words; unmatched words are interpolated."""
import difflib, json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
def toks(s):
    return [(m.start(), re.sub(r"[^a-z0-9]", "", m.group().lower())) for m in re.finditer(r"[A-Za-z0-9À-ɏ'’,]+", s) if re.sub(r"[^a-z0-9]", "", m.group().lower())]
def align(ch, paras, dur):
    heard = [(re.sub(r"[^a-z0-9]", "", w["w"].lower()), w["s"], w["e"]) for w in json.load(open(os.path.join(HERE, f"words{ch}.json")))]
    heard = [h for h in heard if h[0]]
    script = [(pid, pos, tok) for pid, tx in paras for pos, tok in toks(tx)]
    sm = difflib.SequenceMatcher(a=[t for *_, t in script], b=[h[0] for h in heard], autojunk=False)
    T = [None] * len(script)
    for a, b, n in sm.get_matching_blocks():
        for k in range(n): T[a + k] = (heard[b + k][1], heard[b + k][2])
    i = 0
    while i < len(script):
        if T[i] is None:
            j = i
            while j < len(script) and T[j] is None: j += 1
            lo = T[i - 1][1] if i else heard[0][1]; hi = T[j][0] if j < len(script) else heard[-1][2]; step = max(0, hi - lo) / (j - i)
            for k in range(i, j): T[k] = (lo + step * (k - i), lo + step * (k - i + 1))
            i = j
        else: i += 1
    para, words = {}, {}
    for pid, tx in paras:
        row = [(pos, T[i][0], T[i][1]) for i, (p, pos, _) in enumerate(script) if p == pid]
        words[pid] = row; para[pid] = (row[0][1], row[-1][2])
    return {"dur": dur, "est": False, "para": para, "words": words}
