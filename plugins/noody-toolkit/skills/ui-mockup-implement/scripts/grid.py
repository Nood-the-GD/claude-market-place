"""grid.py <img> <x0> <y0> <x1> <y1> <scale> <out> [step] : zoomed crop with grid lines every step px (labels in source px)."""
import sys
from PIL import Image, ImageDraw
src, x0, y0, x1, y1, k, out = sys.argv[1], *map(int, sys.argv[2:7]), sys.argv[7]
step = int(sys.argv[8]) if len(sys.argv) > 8 else 10
im = Image.open(src).convert('RGB').crop((x0, y0, x1, y1))
im = im.resize((im.width * k, im.height * k), Image.NEAREST)
pad = 28
c = Image.new('RGB', (im.width + pad, im.height + pad), (255, 255, 255)); c.paste(im, (pad, pad))
d = ImageDraw.Draw(c)
for x in range((x0 // step + 1) * step, x1, step):
    X = pad + (x - x0) * k; d.line([(X, pad), (X, c.height)], fill=(255, 0, 255) if x % 50 else (0, 200, 255), width=1)
    if x % (step * 2) == 0: d.text((X - 8, 2), str(x), fill=(0, 0, 0))
for y in range((y0 // step + 1) * step, y1, step):
    Y = pad + (y - y0) * k; d.line([(pad, Y), (c.width, Y)], fill=(255, 0, 255) if y % 50 else (0, 200, 255), width=1)
    if y % (step * 2) == 0: d.text((0, Y - 5), str(y), fill=(0, 0, 0))
c.save(out)
