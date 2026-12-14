"""find_art.py <ref.png> <x0,y0,x1,y1> <search dir> [<search dir> ...] [--top N] [--sheet out.png] [--min-px N]

Looks for project art that already looks like one piece of the mockup, before anything is drawn.
Every PNG under the search dirs is a candidate; in a sheet sliced as Multiple, every sprite slice is a candidate
(rects read from the .meta). Each candidate is scaled to the piece's box and scored:
  diff    alpha-weighted mean RGB difference to the piece (0 = identical)   - shape AND colour
  colour  difference of mean colours                                         - right palette, maybe wrong shape
  aspect  how far the aspect ratio is from the piece's (1.0 = same)          - a 9-slice frame can still fit if off
Prints the best N with the USS url of each sprite and writes a contact sheet (piece first, then candidates) to look at.
The scores only shortlist: always look at the contact sheet, and remember a 9-slice frame or a tileable strip can be
right even with a poor stretched score (check its corners). --min-px skips sprites smaller than N px on both sides
(default 6).
"""
import sys, os, re, numpy as np
from PIL import Image, ImageDraw

args = sys.argv[1:]
if len(args) < 3:
    print(__doc__); sys.exit(1)
opt = {}
for key in ('--top', '--sheet', '--min-px'):
    if key in args:
        i = args.index(key); opt[key] = args[i + 1]; del args[i:i + 2]
top = int(opt.get('--top', 12)); min_px = int(opt.get('--min-px', 6))
ref = Image.open(args[0]).convert('RGB')
x0, y0, x1, y1 = map(int, args[1].split(','))
piece = ref.crop((x0, y0, x1, y1)); pw, ph = piece.size
P = np.array(piece).astype(float)
p_mean = P.reshape(-1, 3).mean(0)


def meta_sprites(meta_path, tex_h):
    """[(name, (x, top, w, h), internalID)] for a Multiple-mode texture, else None."""
    try:
        t = open(meta_path, encoding='utf-8', errors='ignore').read()
    except OSError:
        return None, None
    g = re.search(r'^guid: (\w+)', t, re.M)
    guid = g.group(1) if g else '?'
    if not re.search(r'^\s*spriteMode: 2\s*$', t, re.M):
        return None, guid
    out = []
    sec = t.split('\n    sprites:', 1)
    if len(sec) < 2:
        return [], guid
    body = sec[1]
    for blk in re.split(r'\n    - serializedVersion: \d+\n', body)[1:]:
        n = re.search(r'^      name: (.+)$', blk, re.M)
        r = {k: re.search(rf'^        {k}: ([-\d.]+)$', blk, re.M) for k in ('x', 'y', 'width', 'height')}
        iid = re.search(r'^      internalID: (-?\d+)$', blk, re.M)
        if not n or not all(r.values()):
            continue
        x, y, w, h = (float(r[k].group(1)) for k in ('x', 'y', 'width', 'height'))
        out.append((n.group(1).strip(), (int(x), int(tex_h - y - h), int(w), int(h)), iid.group(1) if iid else '?'))
    return out, guid


cands = []
for root in args[2:]:
    for dp, _, files in os.walk(root):
        for f in files:
            if not f.lower().endswith('.png'):
                continue
            path = os.path.join(dp, f)
            try:
                tex = Image.open(path).convert('RGBA')
            except Exception:
                continue
            sprites, guid = meta_sprites(path + '.meta', tex.height)
            if sprites is None:
                sprites = [(os.path.splitext(f)[0], (0, 0, tex.width, tex.height), '21300000')]
            for name, (sx, sy, sw, sh), iid in sprites:
                if sw < min_px and sh < min_px:
                    continue
                c = tex.crop((sx, sy, sx + sw, sy + sh))
                C = np.array(c.resize((pw, ph), Image.BILINEAR)).astype(float)
                a = C[..., 3:] / 255.0
                if a.sum() < 1:
                    continue
                diff = (np.abs(P - C[..., :3]) * a).sum() / (a.sum() * 3)
                full = np.array(c).astype(float); fa = full[..., 3] > 0
                c_mean = full[..., :3][fa].mean(0) if fa.any() else np.zeros(3)
                colour = np.abs(c_mean - p_mean).mean()
                aspect = (sw / sh) / (pw / ph)
                aspect = aspect if aspect >= 1 else 1 / aspect
                score = diff + 25 * (aspect - 1)
                url = f'url("project://database/{path}?fileID={iid}&guid={guid}&type=3#{name}")'
                cands.append((score, diff, colour, aspect, path, name, (sx, sy, sw, sh), url, c))
cands.sort(key=lambda c: c[0])
print(f'piece {x0},{y0},{x1},{y1} ({pw}x{ph}), {len(cands)} candidates')
for s, d, col, asp, path, name, rect, url, _ in cands[:top]:
    print(f'diff {d:6.1f}  colour {col:5.1f}  aspect {asp:4.2f}  {path} :: {name} {rect}\n    {url}')
if '--sheet' in opt:
    cell = 140; shown = [('PIECE', piece.convert('RGBA'))] + [(f'{i + 1}', c[8]) for i, c in enumerate(cands[:top])]
    sheet = Image.new('RGB', (cell * min(len(shown), 7), (cell + 14) * ((len(shown) + 6) // 7)), (255, 0, 255))
    dr = ImageDraw.Draw(sheet)
    for i, (label, im) in enumerate(shown):
        k = min((cell - 4) / im.width, (cell - 4) / im.height)
        z = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.NEAREST)
        ox, oy = (i % 7) * cell, (i // 7) * (cell + 14)
        sheet.paste(z, (ox + 2, oy + 16), z)
        dr.text((ox + 2, oy + 2), label, fill=(255, 255, 255))
    sheet.save(opt['--sheet']); print('contact sheet', opt['--sheet'])
