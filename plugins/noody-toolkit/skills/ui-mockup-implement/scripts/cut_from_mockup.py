"""cut_from_mockup.py <mockup_or_ref.png> <out.png> --cols x0-x1,x0-x1,... [--rows y0-y1,...] [--clear SPEC] [--blank x0,y0,x1,y1 ...]

Cuts a piece of static art (a plank, a tag, a ring...) out of the user's mockup, leaving its text out, so it can be a
9-slice sprite. Column segments (and optional row segments) are pasted side by side in order: with 3 columns
[left cap, a text-free middle strip, right cap] the result is a horizontal 3-slice; add 3 row segments for a 9-slice.
Coordinates are inclusive-exclusive pixel ranges in the image given (cut from a 1:1 image: never from a resampled one).

  --clear sky               make sky-blue background transparent (b > r + 15 and b > 150)
  --clear rgb:R,G,B:TOL     make pixels within TOL (sum of |dRGB|) of a background colour transparent
  --blank x0,y0,x1,y1       (in output px) make a rectangle transparent: stray pixels of neighbouring art
Prints the size and the sprite border to set (L, B, R, T in Unity's order).

Find the middle strip with ink.py / a column scan: it must contain no text, icon or screw (stretching repeats it).
Only cut from a mockup the user made or supplied for this game; anything else is drawn instead.
"""
import sys, numpy as np
from PIL import Image

args = sys.argv[1:]
if len(args) < 3:
    print(__doc__); sys.exit(1)
src, out = args[0], args[1]
opts = {}; blanks = []
i = 2
while i < len(args):
    if args[i] == '--blank':
        blanks.append(tuple(map(int, args[i + 1].split(','))))
    else:
        opts[args[i]] = args[i + 1]
    i += 2
a = np.array(Image.open(src).convert('RGBA')).astype(int)
seg = lambda s: [tuple(map(int, p.split('-'))) for p in s.split(',')]
cols = seg(opts['--cols'])
rows = seg(opts['--rows']) if '--rows' in opts else [(0, a.shape[0])]
img = np.concatenate([np.concatenate([a[r0:r1, c0:c1] for c0, c1 in cols], axis=1) for r0, r1 in rows], axis=0).copy()
clear = opts.get('--clear')
if clear == 'sky':
    m = (img[..., 2] > img[..., 0] + 15) & (img[..., 2] > 150)
    img[m] = 0
elif clear and clear.startswith('rgb:'):
    _, rgb, t = clear.split(':')
    c = np.array(list(map(int, rgb.split(','))))
    img[np.abs(img[..., :3] - c).sum(-1) < int(t)] = 0
for x0, y0, x1, y1 in blanks:
    img[y0:y1, x0:x1] = 0
Image.fromarray(img.astype(np.uint8)).save(out)
L = cols[0][1] - cols[0][0] if len(cols) >= 3 else 0
R = cols[-1][1] - cols[-1][0] if len(cols) >= 3 else 0
T = rows[0][1] - rows[0][0] if len(rows) >= 3 else 0
B = rows[-1][1] - rows[-1][0] if len(rows) >= 3 else 0
print(f'{out}: {img.shape[1]}x{img.shape[0]}  border (L,B,R,T) = ({L}, {B}, {R}, {T})')
