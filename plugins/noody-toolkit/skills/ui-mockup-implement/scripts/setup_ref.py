"""setup_ref.py <mockup.png> <out_ref.png> [--screen x,y,w,h] [--size WxH] [--panel WxH]

Makes the reference image every other script compares against: the game-screen part of the mockup, at the size the
game is captured at. Prints the factors to turn reference px into UI px.

  --screen x,y,w,h   where the game screen sits inside the mockup (default: the whole image). Find it with grid.py:
                     mockups often have a frame, a device bezel or a margin around the screen.
  --size WxH         capture size used with game_view (default: the --screen size, so the reference stays 1:1 with
                     the mockup and art can be cut from it without resampling).
  --panel WxH        the PanelSettings reference resolution (default 1920x1080).
"""
import sys
from PIL import Image

args = sys.argv[1:]
if len(args) < 2:
    print(__doc__); sys.exit(1)
src, out = args[0], args[1]
opts = {args[i]: args[i + 1] for i in range(2, len(args) - 1, 2)}
im = Image.open(src).convert('RGB')
x, y, w, h = map(int, opts.get('--screen', f'0,0,{im.width},{im.height}').split(','))
cw, ch = map(int, opts.get('--size', f'{w}x{h}').split('x'))
pw, ph = map(int, opts.get('--panel', '1920x1080').split('x'))
ref = im.crop((x, y, x + w, y + h))
if (cw, ch) != (w, h):
    ref = ref.resize((cw, ch), Image.LANCZOS)
    print(f'note: resampled {w}x{h} -> {cw}x{ch}; cut art from the mockup itself, not from this file')
ref.save(out)
print(f'ref {out}: {cw}x{ch}')
print(f'mockup px -> ref px: (m - ({x},{y})) * {cw / w:.4f}')
print(f'ref px -> UI px (panel {pw}x{ph}): * {pw / cw:.4f} horizontally, * {ph / ch:.4f} vertically')
print(f'mockup px -> UI px: (m - ({x},{y})) * {pw / w:.4f}')
print(f'art drawn at mockup scale -> -unity-slice-scale: {pw / w:.4g}px')
