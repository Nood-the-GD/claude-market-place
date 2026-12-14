"""draw_kit.py - helpers to draw a missing pixel-art piece. Import it from a small script of your own:

    import sys; sys.path.insert(0, '<skill>/scripts')
    from draw_kit import *
    K = 3                                   # image px per art px: match the neighbouring art (measure its pixel size)
    P = {'o': hexc('#5a3722'), 'w': hexc('#b07a4a'), 'h': hexc('#d39a63')}   # from palette.py
    img = from_ascii(["oooooo",
                      "ohhhho",
                      "owwwwo",
                      "oooooo"], P)
    save(up(img, K), 'Assets/.../ui-layout-extra/thing.png')

Draw at the art's own pixel size and upscale with NEAREST so pixels stay square and match the sheet next to it.
For a stretchable piece draw only [left cap | one middle column | right cap] (and top/bottom rows for 9-slice) and set
the border to the caps: the middle repeats cleanly. See examples/draw_example.py for a full worked file (rope, ring,
notched paper tag, highlighted card recolour, clock board) from the first time this skill ran.
"""
from PIL import Image

__all__ = ['hexc', 'canvas', 'from_ascii', 'up', 'save', 'recolour', 'union_alpha']


def hexc(h, a=255):
    h = h.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def canvas(w, h):
    return Image.new('RGBA', (w, h), (0, 0, 0, 0))


def from_ascii(rows, cmap):
    """rows of equal length; each char a key of cmap (RGBA tuple); '.' or unknown = transparent."""
    img = canvas(len(rows[0]), len(rows))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in cmap:
                img.putpixel((x, y), cmap[ch])
    return img


def up(img, k):
    return img.resize((img.width * k, img.height * k), Image.NEAREST)


def save(img, path):
    img.save(path)
    print(path, f'{img.width}x{img.height}')


def recolour(img, pairs, tol=24):
    """Swap colours: pairs = [((r,g,b), (r,g,b)), ...]; pixels within tol (max channel diff) of a source get the target.
    Use it to make a variant of existing art (e.g. a selected state) instead of drawing it again."""
    out = img.copy().convert('RGBA'); px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            r, g, b, a = px[x, y]
            if not a:
                continue
            for src, dst in pairs:
                if max(abs(r - src[0]), abs(g - src[1]), abs(b - src[2])) <= tol:
                    px[x, y] = (*dst[:3], a); break
    return out


def union_alpha(*imgs):
    """Alpha-composite same-size layers bottom to top (e.g. a board shape plus its brackets)."""
    base = imgs[0].copy()
    for im in imgs[1:]:
        base.alpha_composite(im)
    return base
