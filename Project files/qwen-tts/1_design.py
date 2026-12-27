"""Make candidate voices: 5 designs x 2 seeds, then 4 built-in speakers. Skips files that exist."""
import os; from tts_lib import *
T="Look at the dog. It is not looking at the two boys on the bed. It is staring at the door, and there is a light under it. So who is standing on the other side?"
D={'F1':"A warm, natural American woman in her thirties, medium-low pitch, smooth and clear, calm and intimate documentary narrator, unhurried, conversational, quietly curious.",
'F2':"A friendly, composed adult female American voice, medium pitch, soft and slightly breathy, natural storytelling tone like a podcast host, relaxed pace, clear diction.",
'F3':"A confident, articulate American woman in her forties, rich low-mid voice, museum audio guide narrator, steady pace, subtle warmth, no theatrical acting.",
'M1':"A deep, warm American man in his forties, low resonant voice, calm documentary narrator, unhurried, natural and conversational, clear diction.",
'M2':"A mature American male voice, medium-low pitch, slightly gravelly, thoughtful and quiet storyteller, relaxed pace, natural podcast delivery."}
m=load('VoiceDesign-6bit')
for k,d in D.items():
    for s in (1,2):
        p=f'samples/{k}-{s}.wav'
        if not os.path.exists(p): print(p); save(p,say(m,T,s,instruct=d))
del m; mx.clear_cache()
m=load('CustomVoice-6bit')
for v in ('ryan','aiden','serena','vivian'):
    p=f'samples/built-in-{v}.wav'
    if not os.path.exists(p): print(p); save(p,say(m,T,1,voice=v,instruct="Calm, warm documentary narration, unhurried."))
