"""Verify the slices Unity actually saved. Usage: contact_sheet.py <png> <png.meta> <out_sheet.png>
Reads name+rect from the .meta (bottom-left origin), crops each sprite, lays them out in a grid with names."""
import sys,re
from PIL import Image, ImageDraw
m=open(sys.argv[2]).read()
items=re.findall(r'- serializedVersion: 2\n\s+name: (\S+)\n\s+rect:\n\s+serializedVersion: 2\n\s+x: ([\d.]+)\n\s+y: ([\d.]+)\n\s+width: ([\d.]+)\n\s+height: ([\d.]+)',m)
im=Image.open(sys.argv[1]).convert('RGBA'); H=im.size[1]
cw,ch,cols=168,120,8; rows=max(1,(len(items)+cols-1)//cols)
sheet=Image.new('RGBA',(cols*cw,rows*ch),(50,50,60,255)); d=ImageDraw.Draw(sheet)
for k,(n,x,y,w,h) in enumerate(items):
    x,y,w,h=(int(float(v)) for v in (x,y,w,h)); c=im.crop((x,H-y-h,x+w,H-y)); c.thumbnail((cw-8,ch-22))
    ox,oy=(k%cols)*cw,(k//cols)*ch; sheet.alpha_composite(c,(ox+4,oy+4)); d.text((ox+3,oy+ch-15),n,fill=(255,255,0,255))
sheet.save(sys.argv[3]); print(len(items),'sprites in meta')
