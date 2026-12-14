"""Measure the reference sheet (local Python 3 + numpy).

usage:
  measure.py WD overview                       per view: object bbox, height in px, suggested m_per_px
  measure.py WD classes VIEW [x0 x1 y0 y1]     bbox + pixel count of every colour class (optionally in a window)
  measure.py WD runs VIEW ROW [ROW2]           colour runs along rows (e.g. "c120-188 r189-240")
  measure.py WD cols VIEW COL [COL2]           colour runs down columns
  measure.py WD box VIEW CLASSES x0 x1 y0 y1   bbox of CLASSES (e.g. "cy") inside a window, in px and metres
  measure.py WD dump VIEW x0 x1 y0 y1 [step]   ASCII picture of the class map (one char per step px)

Coordinates are panel-local pixels (0,0 = panel top-left). Metres use ref.json camera + m_per_px:
front/back:  X = (col - cx) * s * f,  Z = HC + (horizon_row - row) * s * f,  f = (D + depth) / D
side views:  Y = (col - cx) * s * f   (same Z formula)   -- depth = distance of the part behind the X=0 / Y=0 plane
"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from refcls import load_cfg, ref_L, bb, runs, panel


def to_m(cfg, view, col, row, depth=0.0):
    s = cfg['m_per_px'][view]; cam = cfg['camera']; v = cam['views'][view]
    D = cam.get('D'); HC = cam.get('HC', 0.0)
    f = (D + depth) / D if D else 1.0
    horizon = v['ground_row'] - HC / s
    return (col - v['cx']) * s * f, HC + (horizon - row) * s * f


def main(a):
    wd, cmd = a[0], a[1]
    cfg = load_cfg(wd)
    if cmd == 'overview':
        for view in cfg['panels']:
            L = ref_L(wd, cfg, view)
            b = bb(L, [p[0] for p in cfg['palette']])
            if not b:
                print(view, 'empty'); continue
            h = b[3] - b[2] + 1
            print(f"{view:6s} bbox x {b[0]}-{b[1]}  y {b[2]}-{b[3]}  w {b[1]-b[0]+1}px h {h}px"
                  f"  -> m_per_px = {cfg['height_m']}/{h} = {cfg['height_m']/h:.6f}")
        return
    view = a[2]
    L = ref_L(wd, cfg, view)
    if cmd == 'classes':
        win = tuple(int(x) for x in a[3:7]) if len(a) >= 7 else None
        for p in cfg['palette']:
            b = bb(L, p[0], win, thr=1)
            sub = L if win is None else L[win[2]:win[3] + 1, win[0]:win[1] + 1]
            print(f"{p[0]} {p[1]:10s} bbox {b}  px {(sub == p[0]).sum()}")
    elif cmd in ('runs', 'cols'):
        i0 = int(a[3]); i1 = int(a[4]) if len(a) > 4 else i0
        for i in range(i0, i1 + 1):
            line = L[i] if cmd == 'runs' else L[:, i]
            print(f"{'row' if cmd=='runs' else 'col'} {i}: {' '.join(runs(line))}")
    elif cmd == 'box':
        cls = a[3]; win = tuple(int(x) for x in a[4:8])
        b = bb(L, cls, win)
        print('px', b)
        if b:
            xl, zt = to_m(cfg, view, b[0], b[2]); xr, zb = to_m(cfg, view, b[1] + 1, b[3] + 1)
            print(f"m (depth 0): horiz {xl:+.3f}..{xr:+.3f}  Z {zb:.3f}..{zt:.3f}  size {xr-xl:.3f} x {zt-zb:.3f}")
    elif cmd == 'dump':
        x0, x1, y0, y1 = (int(x) for x in a[3:7]); st = int(a[7]) if len(a) > 7 else 2
        for y in range(y0, y1 + 1, st):
            print(f"{y:4d} " + ''.join(L[y, x] for x in range(x0, x1 + 1, st)))
    else:
        print(__doc__)


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(1)
    main(sys.argv[1:])
