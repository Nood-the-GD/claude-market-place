"""palette.py <img> <x0,y0,x1,y1> [N]

The N (default 12) main colours of a region, darkest first, with their share: the palette to draw a missing piece in,
taken from the mockup next to it (outline, shadow, base, highlight). Run it on a neighbour piece that has the same
material (wood, paper, metal) as the piece you draw.
"""
import sys
from PIL import Image

if len(sys.argv) < 3:
    print(__doc__); sys.exit(1)
x0, y0, x1, y1 = map(int, sys.argv[2].split(','))
n = int(sys.argv[3]) if len(sys.argv) > 3 else 12
im = Image.open(sys.argv[1]).convert('RGB').crop((x0, y0, x1, y1))
q = im.quantize(colors=n, method=Image.Quantize.MEDIANCUT)
pal = q.getpalette()[: n * 3]
counts = sorted(q.getcolors(), key=lambda c: -c[0])
total = sum(c for c, _ in counts)
rows = []
for c, idx in counts:
    r, g, b = pal[idx * 3: idx * 3 + 3]
    rows.append((0.299 * r + 0.587 * g + 0.114 * b, f'#{r:02x}{g:02x}{b:02x}', c / total))
for lum, hx, share in sorted(rows):
    print(f'{hx}  lum {lum:5.1f}  {share * 100:5.1f}%')
