"""match.py <ref> <sprite.png> <sx> <sy> <sw> <sh> <rx0> <ry0> <rx1> <ry1> <scales csv>: find where (top-left x,y) and at what scale
a sprite crop fits best inside a ref region (alpha-weighted mean abs diff). Use it to learn the scale of an imported sheet
versus the mockup, and to place art exactly (a face, an icon) before setting USS left/top/width."""
import sys, numpy as np
from PIL import Image
ref = np.array(Image.open(sys.argv[1]).convert('RGB')).astype(float)
sp = Image.open(sys.argv[2]).convert('RGBA')
sx, sy, sw, sh, rx0, ry0, rx1, ry1 = map(int, sys.argv[3:11])
scales = [float(s) for s in sys.argv[11].split(',')]
crop = sp.crop((sx, sy, sx + sw, sy + sh))
best = []
for s in scales:
    w, h = max(1, round(sw * s)), max(1, round(sh * s))
    c = np.array(crop.resize((w, h), Image.BILINEAR)).astype(float)
    a = c[:, :, 3:] / 255.0; rgb = c[:, :, :3]
    for y in range(ry0, ry1 - h + 1):
        for x in range(rx0, rx1 - w + 1):
            r = ref[y:y + h, x:x + w]
            d = (np.abs(r - rgb) * a).sum() / (a.sum() * 3)
            best.append((d, x, y, w, h, s))
best.sort()
for b in best[:5]: print('diff %.1f  at x=%d y=%d  size %dx%d  scale %.3f' % b)
