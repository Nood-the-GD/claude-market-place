"""Diagnose why Unity auto-slicing is messy. Usage: analyze.py <png> <out_alpha_vis.png>
Prints alpha histogram + component counts per alpha threshold; writes a mask image
(white = alpha>=128 solid, red = faint 1..127 halo/noise)."""
import sys
from PIL import Image
import numpy as np
from scipy import ndimage as nd
a=np.array(Image.open(sys.argv[1]).convert('RGBA')); al=a[...,3]
print('size', al.shape[::-1])
h=np.histogram(al,bins=[0,1,10,50,128,200,250,256])[0]
print('alpha hist', dict(zip(['0','1-9','10-49','50-127','128-199','200-249','250+'],map(int,h))))
for t in [1,10,50,128]:
    lab,n=nd.label(al>=t); s=nd.sum(np.ones_like(al),lab,range(1,n+1))
    print(f'thr {t:3}: components {n:5}  >=200px {(s>=200).sum():4}  tiny<50px {(s<50).sum():5}')
vis=np.zeros_like(a); vis[...,3]=255
vis[al>0]=[255,0,0,255]; vis[al>=128]=[255,255,255,255]
Image.fromarray(vis).save(sys.argv[2])
