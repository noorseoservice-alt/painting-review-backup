"""Stills through the whole video: python sheetall.py OUTPREFIX STEP CH[,CH..] W(last). Labels = segment time."""
import sys
A=sys.argv[1:]
import chapters as C
from PIL import Image, ImageDraw
tl=C.timeline(); step=float(A[1]); want=A[2].split(','); TW=480; n=0
for x in tl:
    if x['id'] not in want: continue
    ts=[]; t=.9
    while t<x['dur']-.1: ts.append(t); t+=step
    cols=4; rows=-(-len(ts)//cols); sh=Image.new('RGB',(TW*cols,270*rows)); d=ImageDraw.Draw(sh)
    for i,t in enumerate(ts):
        f=C.frame_at(x,t).resize((TW,270)); p=((i%cols)*TW,(i//cols)*270); sh.paste(f,p); d.text((p[0]+4,p[1]+256),f"{x['id']} {t:.1f}",fill='yellow')
    sh.save(f"{A[0]}_{x['id']}.jpg",quality=85)
for l in C.FITLOG: print('FIT',l)
