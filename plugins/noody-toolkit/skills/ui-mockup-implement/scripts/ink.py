"""ink.py <img> [--thr N] <name:x0,y0,x1,y1> ...

Bounding box of dark "ink" pixels (mean RGB < thr, default 110) in each region: the size and place of text and icons.
Run it on the reference and on the capture with the SAME regions and threshold, and compare the boxes.
--light: ink is LIGHT text on a dark background (mean RGB > thr, e.g. --light --thr 160).
Tips: keep regions tight (a paper curl or an outline inside the region pollutes the box); if the game's strokes are
lighter than the reference's, the box shrinks at low thresholds - try --thr 120 on both before changing the font.
"""
import sys, numpy as np
from PIL import Image

args = sys.argv[1:]
if not args:
    print(__doc__); sys.exit(1)
thr = 110
if '--thr' in args:
    i = args.index('--thr'); thr = int(args[i + 1]); del args[i:i + 2]
light = '--light' in args
if light: args.remove('--light')
im = np.array(Image.open(args[0]).convert('RGB')).astype(int)
for arg in args[1:]:
    name, box = arg.split(':'); x0, y0, x1, y1 = map(int, box.split(','))
    m = im[y0:y1, x0:x1].mean(2)
    ink = m > thr if light else m < thr
    ys, xs = np.where(ink)
    if len(xs) == 0:
        print(f'{name:12s} none'); continue
    print(f'{name:12s} x{x0 + xs.min()}..{x0 + xs.max()} y{y0 + ys.min()}..{y0 + ys.max()}  '
          f'({xs.max() - xs.min() + 1}x{ys.max() - ys.min() + 1})')
