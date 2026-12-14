"""Clean a sprite sheet and compute grouped slice rects.
Usage: slice.py <src.png> <out_clean.png> <out_rects.json> <out_preview.png> [group_px=3] [noise_alpha=16] [min_core=60] [pad=1]
- alpha < noise_alpha -> 0 (kills leftover background speckle)
- solid core = alpha >= 128; cores within group_px of each other form ONE sprite
  (keeps clock hands / chains / dashed outlines together)
- groups with < min_core solid pixels are deleted (specks, semi-transparent watermarks)
- rects.json = [[x, y, w, h], ...] TOP-LEFT origin, sorted in reading order (row bands of 40px, then x)
- preview = cleaned sheet on dark bg with numbered magenta boxes (index = rects.json index)"""
import sys, json
from PIL import Image, ImageDraw
import numpy as np
from scipy import ndimage as nd
src,out_png,out_json,out_prev=sys.argv[1:5]
arg=lambda i,d:int(sys.argv[i]) if len(sys.argv)>i else d
group_px,noise,min_core,pad=arg(5,3),arg(6,16),arg(7,60),arg(8,1)
a=np.array(Image.open(src).convert('RGBA')); al=a[...,3].copy(); H,W=al.shape
al[al<noise]=0
core=al>=128
grp,_=nd.label(nd.binary_dilation(core,iterations=group_px)) if group_px>0 else nd.label(core)
keep=np.zeros_like(core); boxes=[]
for i,sl in enumerate(nd.find_objects(grp),1):
    if sl is None: continue
    m=grp[sl]==i
    if (core[sl]&m).sum()<min_core: continue
    keep[sl]|=m; boxes.append(sl)
al[~keep]=0
a[...,3]=al; a[al==0,:3]=0
Image.fromarray(a).save(out_png)
rects=[]
for ys,xs in boxes:
    sub=al[ys,xs]>0
    yy=np.where(sub.any(1))[0]; xx=np.where(sub.any(0))[0]
    if len(yy)==0: continue
    y0,y1=ys.start+yy[0],ys.start+yy[-1]+1; x0,x1=xs.start+xx[0],xs.start+xx[-1]+1
    x0,y0=max(0,x0-pad),max(0,y0-pad); x1,y1=min(W,x1+pad),min(H,y1+pad)
    rects.append([int(x0),int(y0),int(x1-x0),int(y1-y0)])
rects.sort(key=lambda r:(r[1]//40,r[0]))
json.dump({'height':H,'rects':rects},open(out_json,'w'))
bg=Image.new('RGBA',(W,H),(60,60,70,255)); bg.alpha_composite(Image.fromarray(a))
d=ImageDraw.Draw(bg)
for k,(x,y,w,h) in enumerate(rects):
    d.rectangle([x,y,x+w-1,y+h-1],outline=(255,0,255,255)); d.text((x+2,y+1),str(k),fill=(255,255,0,255))
bg.save(out_prev); print(len(rects),'sprites')
