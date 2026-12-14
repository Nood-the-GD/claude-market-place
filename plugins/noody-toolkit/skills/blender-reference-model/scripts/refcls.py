"""Shared reference/render classification (local Python 3 + numpy only).

The work dir WD holds:
  ref.json        - sheet config (see references/ref-json.md)
  ref.npy         - the sheet pixels, top-down rows, uint8 RGBA (written by bh.import_ref() in Blender)
  render_<view>.npy - flat checker renders (written by bh.render_view())
  state.json      - {"scale": root scale} written by bh.fit_height(); optional

Classification gives one letter per pixel: '.' = background, else the palette key.
"""
import json, os, numpy as np


def load_cfg(wd):
    cfg = json.load(open(os.path.join(wd, 'ref.json')))
    st = os.path.join(wd, 'state.json')
    cfg['_scale'] = json.load(open(st)).get('scale', 1.0) if os.path.exists(st) else 1.0
    return cfg


def _rules_env(s):
    s = s.astype(int)
    return dict(r=s[..., 0], g=s[..., 1], b=s[..., 2], mean=s.mean(2), mx=s.max(2), mn=s.min(2), np=np)


def classify(cfg, rgb, m):
    """rgb: HxWx3 uint8, m: HxW bool (object mask). Returns HxW array of '<U1'."""
    pal = cfg['palette']                       # [[key, material_name, [r,g,b], optional rule], ...]
    L = np.full(m.shape, '.', dtype='<U1')
    if cfg.get('default'):
        L[m] = cfg['default']
    else:                                       # nearest palette colour
        cols = np.array([p[2] for p in pal], float)
        d = ((rgb[..., None, :3].astype(float) - cols[None, None]) ** 2).sum(-1)
        keys = np.array([p[0] for p in pal])
        L[m] = keys[d.argmin(-1)][m]
    env = _rules_env(rgb[..., :3])
    for p in pal:                               # rules override, in palette order
        if len(p) > 3 and p[3]:
            L[m & eval(p[3], {}, env)] = p[0]
    return L


def panel(cfg, view):
    x0, x1, y0, y1 = cfg['panels'][view]
    return x0, x1, y0, y1


def ref_mask(cfg, a, view):
    x0, x1, y0, y1 = panel(cfg, view)
    s = a[y0:y1, x0:x1, :3]
    bg = cfg.get('bg', {'sat': 14, 'bright': 215})
    s_ = s.astype(int)
    m = ((s_.max(2) - s_.min(2)) > bg['sat']) | (s_.mean(2) < bg['bright'])
    b = cfg.get('border', 4)
    if b:
        m[:b, :] = m[-b:, :] = False; m[:, :b] = m[:, -b:] = False
    for ex in cfg.get('exclude', {}).get(view, []):   # panel-local [x0,x1,y0,y1], e.g. the view label
        m[ex[2]:ex[3], ex[0]:ex[1]] = False
    return s, m


def ref_L(wd, cfg, view, _cache={}):
    key = (wd, view)
    if key not in _cache:
        a = np.load(os.path.join(wd, 'ref.npy'))
        s, m = ref_mask(cfg, a, view)
        _cache[key] = classify(cfg, s, m)
    return _cache[key]


def ren_L(wd, cfg, view):
    a = np.load(os.path.join(wd, f'render_{view}.npy'))
    x0, x1, y0, y1 = panel(cfg, view)
    a = a[:y1 - y0, :x1 - x0]
    return classify(cfg, a[..., :3], a[..., 3] > 127)


def bb(L, cls, win=None, thr=2):
    """bbox (x0,x1,y0,y1) of pixels whose class is in cls, inside window win (inclusive).
    A row/column counts only with >= thr such pixels (kills stray anti-alias pixels)."""
    if win is None:
        win = (0, L.shape[1] - 1, 0, L.shape[0] - 1)
    x0, x1, y0, y1 = win
    sub = np.isin(L[y0:y1 + 1, x0:x1 + 1], list(cls))
    cols = np.nonzero(sub.sum(0) >= thr)[0]; rows = np.nonzero(sub.sum(1) >= thr)[0]
    if len(cols) == 0 or len(rows) == 0:
        return None
    return (int(x0 + cols.min()), int(x0 + cols.max()), int(y0 + rows.min()), int(y0 + rows.max()))


def cm_per_px(cfg, view):
    return 100.0 * cfg['m_per_px'][view] * cfg.get('_scale', 1.0)


def runs(row):
    out = []; start = 0
    for i in range(1, len(row) + 1):
        if i == len(row) or row[i] != row[start]:
            if row[start] != '.':
                out.append(f"{row[start]}{start}-{i - 1}")
            start = i
    return out
