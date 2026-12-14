"""Worked example from the first run of this skill (Supermarket HUD, 2026-12): draws the pieces the imported sheets lacked,
in their palette and pixel size (1 art px = 3 image px). Read it for technique; do not run it as is.
Original header:
Usage: python draw_extra.py <sheet ui-layout-items.png> <out dir>"""
import sys, os
from PIL import Image

SHEET, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
K = 3  # image px per art px, like the sheets

def hexc(h, a=255):
    h = h.lstrip('#'); return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)

OUTLINE = hexc('#5a3722')
ROPE = [hexc('#c9a26c'), hexc('#b78f5c'), hexc('#966d45'), hexc('#70472c')]
PAPER_HI, PAPER, PAPER_SH, PAPER_EDGE, PAPER_LINE = (hexc('#fceccc'), hexc('#f5e4c4'), hexc('#e4cca8'),
                                                    hexc('#c9ab86'), hexc('#80573e'))
STEEL = [hexc('#3b3330'), hexc('#6f6a66'), hexc('#a9a39c'), hexc('#d6d0c8')]

def canvas(w, h): return Image.new('RGBA', (w, h), (0, 0, 0, 0))
def up(img): return img.resize((img.width * K, img.height * K), Image.NEAREST)
def save(img, name): up(img).save(os.path.join(OUT, name)); print(name, img.width * K, 'x', img.height * K)

# 1. rope: a vertical twisted rope that tiles on y (repeat-y). 6 art px wide (outline + 4 strand + outline), 4 tall.
r = canvas(6, 4)
for y in range(4):
    r.putpixel((0, y), OUTLINE); r.putpixel((5, y), OUTLINE)
    for x in range(1, 5):
        r.putpixel((x, y), ROPE[(x + y) % 4])
save(r, 'rope.png')

# 2. rope ring: the steel loop a rope ends in, sitting on a sign's top edge. 7x6 art px.
ring = canvas(7, 6)
shape = ["..ooo..",
         ".o232o.",
         "o2...1o",
         "o1...1o",
         ".o111o.",
         "..ooo.."]
cmap = {'o': STEEL[0], '1': STEEL[1], '2': STEEL[2], '3': STEEL[3]}
for y, row in enumerate(shape):
    for x, ch in enumerate(row):
        if ch in cmap: ring.putpixel((x, y), cmap[ch])
save(ring, 'rope_ring.png')

# 3. paper tag: the "Open · closes 20:00" chip, a cream label with a swallowtail notch in its left end and a dog-eared
# bottom-right corner. Hand-drawn caps + one middle column repeated; 9-slice horizontally (left 24, right 18 image px).
LEFT = ["oooooooo",
        "ohhhhhhh",
        ".oeppppp",
        "..oepppp",
        "...oeppp",
        "....oepp",
        "....oepp",
        "...oeppp",
        "..oepppp",
        ".oesssss",
        "osssssss",
        "oooooooo"]
MID = "ohpppppppsso"
RIGHT = ["ooooo.",
         "hhhhho",
         "pppppo",
         "pppppo",
         "pppppo",
         "pppppo",
         "pppppo",
         "pppppo",
         "pppoo.",
         "ssoeo.",
         "soeeo.",
         "ooooo."]
TAG_MID = 30
tmap = {'o': PAPER_LINE, 'h': PAPER_HI, 'p': PAPER, 's': PAPER_SH, 'e': PAPER_EDGE}
rows = [LEFT[y] + MID[y] * TAG_MID + RIGHT[y] for y in range(12)]
t = canvas(len(rows[0]), 12)
for y, row in enumerate(rows):
    for x, ch in enumerate(row):
        if ch in tmap: t.putpixel((x, y), tmap[ch])
save(t, 'paper_tag.png')

# 4. selected nav card: the sheet's hanging card (ui-layout-items_24) with its paper warmed to amber, pegs and
# outline untouched, like the mockup's highlighted "Warehouse" card.
sheet = Image.open(SHEET).convert('RGBA')
card = sheet.crop((149, 240, 149 + 118, 240 + 79))  # ui-layout-items_24, top-down rect
ratio = (0.99, 0.83, 0.60)
px = card.load()
for y in range(card.height):
    for x in range(card.width):
        R, G, B, A = px[x, y]
        if A == 0: continue
        # paper-ish = bright and low-saturation; pegs and outline are dark brown and stay
        bright = (R + G + B) / 3
        if R > 170 and bright > 165:
            w = min(1.0, (bright - 165) / 40.0)
            nr = R * (1 - w) + R * ratio[0] * w
            ng = G * (1 - w) + G * ratio[1] * w
            nb = B * (1 - w) + B * ratio[2] * w
            px[x, y] = (int(nr), int(ng), int(nb), A)
card.save(os.path.join(OUT, 'nav_card_on.png')); print('nav_card_on.png', card.width, 'x', card.height)

# 4b. same, from the tight opaque rect of items_24 (117x71 at 149,241) so it lines up 1:1 with the "nav_card" slice.
card = sheet.crop((149, 241, 149 + 117, 241 + 71))
px = card.load()
for y in range(card.height):
    for x in range(card.width):
        R, G, B, A = px[x, y]
        if A == 0: continue
        bright = (R + G + B) / 3
        if R > 170 and bright > 165:
            w = min(1.0, (bright - 165) / 40.0)
            px[x, y] = (int(R * (1 - w) + R * ratio[0] * w), int(G * (1 - w) + G * ratio[1] * w), int(B * (1 - w) + B * ratio[2] * w), A)
card.save(os.path.join(OUT, 'nav_card_on.png')); print('nav_card_on.png (tight)', card.width, 'x', card.height)

# 5. clock board: the wood plate behind the clock in the screen's top-left corner. Its bottom-right follows a circle
# (the mockup's silhouette: radius 84.3 round the point 72.3,74 from the corner), the left part runs down into the nav
# plank. Drawn 1:1 with the mockup (1 px = 1 mockup px = 1.5 UI px). Wood is sampled from the sheet's nav plank,
# corner brackets are the plank's own.
import math
BW, BH = 158, 152
CX, CY, CR = 72.3, 74.0, 84.3
NAVW = 97  # nav plank width from the corner; below the plate it takes over
def inside(x, y):
    if x < 0 or y < 0 or x >= BW or y >= BH: return False
    if y <= CY: return True
    if math.hypot(x + 0.5 - CX, y + 0.5 - CY) <= CR: return True
    return x < NAVW
plank = sheet.crop((26, 239, 129, 729))           # nav_plank slice
wood = plank.crop((14, 60, 89, 430))               # plain grain, no brackets
board = canvas(BW, BH)
bp = board.load()
for y in range(BH):
    for x in range(BW):
        if not inside(x, y): continue
        c = wood.getpixel((x % wood.width, (y * 3 + x // wood.width * 37) % wood.height))
        bp[x, y] = c
OUT_D = hexc('#3a2314'); HI = hexc('#b07c4c')
edge = [[False] * BW for _ in range(BH)]
for y in range(BH):
    for x in range(BW):
        if not inside(x, y): continue
        n = [inside(x + dx, y + dy) or (x + dx < 0) or (y + dy < 0) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        if not all(n): edge[y][x] = True
for y in range(BH):
    for x in range(BW):
        if edge[y][x]:
            bp[x, y] = OUT_D
            for dx, dy in ((-1, 0), (0, -1), (-1, -1)):
                if 0 <= x + dx < BW and 0 <= y + dy < BH and inside(x + dx, y + dy) and not edge[y + dy][x + dx]:
                    bp[x + dx, y + dy] = OUT_D
# brackets: the nav plank's own corners (22x26), top-left, top-right (mirrored), bottom-left (flipped)
tl = plank.crop((0, 0, 22, 26))
board.alpha_composite(tl, (0, 0))
board.alpha_composite(tl.transpose(Image.FLIP_LEFT_RIGHT), (BW - 22, 0))
board.alpha_composite(tl.transpose(Image.FLIP_TOP_BOTTOM), (0, BH - 26))
# keep everything inside the silhouette
m = board.getchannel('A').load()
for y in range(BH):
    for x in range(BW):
        if not inside(x, y): bp[x, y] = (0, 0, 0, 0)
board.save(os.path.join(OUT, 'clock_board.png')); print('clock_board.png', BW, 'x', BH)
