"""probe.py <ref.png> <game.png> <spec.json> [--only piece] [--tol N]

Measures the same probes on the reference and on the capture and prints the differences. One spec file per screen;
group probes by piece so a piece can be checked alone. Exit code 1 when a probe is over tolerance or missing.

spec.json:
{
  "tolerance": 2,
  "preds": {                                   # named pixel tests: Python expressions on r, g, b (0..255)
    "sky":   "b > r + 15 and b > 150",
    "paper": "r > 215 and g > 190"
  },
  "pieces": {
    "slots sign": [
      {"name": "left y60",  "kind": "edge", "axis": "row", "at": 60,  "from": 180, "to": 300, "until": "not sky"},
      {"name": "right y60", "kind": "edge", "axis": "row", "at": 60,  "from": 400, "to": 480, "until": "sky"},
      {"name": "top x330",  "kind": "edge", "axis": "col", "at": 330, "from": 46,  "to": 70,  "until": "not sky"},
      {"name": "text",      "kind": "ink",  "box": [224, 62, 428, 84], "thr": 110},
      {"name": "ropes y48", "kind": "runs", "axis": "row", "at": 48, "from": 180, "to": 500, "where": "not sky"},
      {"name": "card",      "kind": "box",  "box": [0, 160, 110, 230], "where": "paper"}
    ]
  }
}

Kinds:
  edge  first pixel from "from" towards "to" (either direction) where "until" holds -> one number
  runs  runs of pixels where "where" holds along a row/col (runs shorter than "min", default 2, are dropped) ->
        start/end of every run; the counts must match
  ink   bounding box of pixels with mean RGB < thr inside "box" -> x0, x1, y0, y1
  box   bounding box of pixels where "where" holds inside "box" -> x0, x1, y0, y1
"until"/"where" is a pred name, "not <pred>", or a raw expression.
Probe where the background is plain and stable (sky, a flat panel): animated or time-of-day dependent backgrounds
break edge probes - freeze the game and restore the same save before every capture.
"""
import sys, json, numpy as np
from PIL import Image

args = sys.argv[1:]
if len(args) < 3:
    print(__doc__); sys.exit(1)
only = None; tol_override = None
if '--only' in args:
    i = args.index('--only'); only = args[i + 1]; del args[i:i + 2]
if '--tol' in args:
    i = args.index('--tol'); tol_override = float(args[i + 1]); del args[i:i + 2]
R = np.array(Image.open(args[0]).convert('RGB')).astype(int)
G = np.array(Image.open(args[1]).convert('RGB')).astype(int)
if R.shape != G.shape:
    sys.exit(f'size mismatch: ref {R.shape[1]}x{R.shape[0]} game {G.shape[1]}x{G.shape[0]}')
spec = json.load(open(args[2]))
tol = tol_override if tol_override is not None else spec.get('tolerance', 2)
preds = spec.get('preds', {})


def pred(expr):
    neg = False
    expr = expr.strip()
    if expr.startswith('not '):
        neg, expr = True, expr[4:].strip()
    code = compile(preds.get(expr, expr), expr, 'eval')
    def f(p):
        v = bool(eval(code, {}, {'r': int(p[0]), 'g': int(p[1]), 'b': int(p[2])}))
        return not v if neg else v
    return f


def line(im, pr):
    a, b = pr['from'], pr['to']
    step = 1 if b >= a else -1
    for t in range(a, b + step, step):
        if pr['axis'] == 'row':
            if 0 <= t < im.shape[1]: yield t, im[pr['at'], t]
        else:
            if 0 <= t < im.shape[0]: yield t, im[t, pr['at']]


def measure(im, pr):
    k = pr['kind']
    if k == 'edge':
        f = pred(pr['until'])
        for t, p in line(im, pr):
            if f(p): return (t,)
        return None
    if k == 'runs':
        f = pred(pr['where']); out = []; st = prev = None
        for t, p in line(im, pr):
            if f(p):
                if st is None: st = t
                prev = t
            elif st is not None:
                out.append((min(st, prev), max(st, prev))); st = None
        if st is not None: out.append((min(st, prev), max(st, prev)))
        m = pr.get('min', 2)
        return tuple(v for r in out if r[1] - r[0] + 1 >= m for v in r)
    if k in ('ink', 'box'):
        x0, y0, x1, y1 = pr['box']
        reg = im[y0:y1, x0:x1]
        if k == 'ink':
            mask = reg.mean(2) < pr.get('thr', 110)
        else:
            f = pred(pr['where'])
            mask = np.array([[f(p) for p in row] for row in reg])
        ys, xs = np.where(mask)
        if len(xs) == 0: return None
        return (x0 + xs.min(), x0 + xs.max(), y0 + ys.min(), y0 + ys.max())
    raise SystemExit('unknown kind ' + k)


worst = 0; bad = 0
for piece, probes in spec['pieces'].items():
    if only and piece != only: continue
    pw = 0
    print(f'== {piece}')
    for pr in probes:
        a, b = measure(R, pr), measure(G, pr)
        if a is None or b is None or len(a) != len(b):
            print(f'  {pr["name"]:24s} ref {a} game {b}  <-- MISSING / COUNT'); bad += 1; continue
        d = tuple(int(y) - int(x) for x, y in zip(a, b))
        w = max((abs(v) for v in d), default=0); pw = max(pw, w)
        flag = '' if w <= tol else '  <--'
        if w > tol: bad += 1
        print(f'  {pr["name"]:24s} ref {tuple(int(v) for v in a)} game {tuple(int(v) for v in b)} diff {d}{flag}')
    print(f'  worst {pw}')
    worst = max(worst, pw)
print(f'ALL worst {worst}  over-tolerance/missing {bad}  (tolerance {tol})')
sys.exit(1 if bad else 0)
