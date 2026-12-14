"""cmp.py <ref.png> <game.png> <x0> <y0> <x1> <y1> <zoom> <out.png>

REF | GAME | DIFF side by side for one region (in reference/capture px), zoomed, with a grid every 10 px
(cyan every 50). Use it to SEE what differs; use probe.py / ink.py to MEASURE it. Both images must be the same size.
"""
import sys
from PIL import Image, ImageDraw, ImageChops

if len(sys.argv) < 9:
    print(__doc__); sys.exit(1)
ref = Image.open(sys.argv[1]).convert('RGB')
g = Image.open(sys.argv[2]).convert('RGB')
if ref.size != g.size:
    sys.exit(f'size mismatch: ref {ref.size} game {g.size} (capture at the reference size)')
x0, y0, x1, y1, k = map(int, sys.argv[3:8])
a = ref.crop((x0, y0, x1, y1)); b = g.crop((x0, y0, x1, y1))
d = ImageChops.difference(a, b).point(lambda v: min(255, v * 2))
W, H = (x1 - x0) * k, (y1 - y0) * k
out = Image.new('RGB', (W * 3 + 20, H + 16), (255, 255, 255))
dr = ImageDraw.Draw(out)
for i, im in enumerate((a, b, d)):
    ox = i * (W + 10)
    out.paste(im.resize((W, H), Image.NEAREST), (ox, 16))
    for x in range((x0 // 10 + 1) * 10, x1, 10):
        X = ox + (x - x0) * k
        dr.line([(X, 16), (X, 16 + H)], fill=(255, 0, 255) if x % 50 else (0, 220, 255))
    for y in range((y0 // 10 + 1) * 10, y1, 10):
        Y = 16 + (y - y0) * k
        dr.line([(ox, Y), (ox + W, Y)], fill=(255, 0, 255) if y % 50 else (0, 220, 255))
    dr.text((ox + 2, 2), ['REF', 'GAME', 'DIFF'][i] + f'  ({x0},{y0})-({x1},{y1})', fill=(0, 0, 0))
out.save(sys.argv[8]); print('ok', sys.argv[8])
