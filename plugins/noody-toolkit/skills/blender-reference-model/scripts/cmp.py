"""Check model renders against the reference, part by part, in cm (local Python 3 + numpy).

usage:
  cmp.py WD parts_a.json [parts_b.json ...] [--tol 1.0] [--save NAME] [--against NAME] [--quiet]

parts file: JSON list of [name, view, classes, [x0,x1,y0,y1], edges]
  classes  - palette keys to measure together, e.g. "r" or "cy"
  window   - panel-local px, inclusive; make it tight so no other part of the same colour enters it
  edges    - which bbox edges to judge: any of "LRTB" (leave out an edge that touches a neighbour)
Needs WD/render_<view>.npy from bh.render_view(view) for every view used.

--save NAME     store this run as WD/chk_NAME.json (e.g. --save base before a risky change)
--against NAME  also print, per check, how much worse its worst edge got versus the saved run
Exit code 0 when every check is within --tol (MISSING counts as a failure).
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from refcls import load_cfg, ref_L, ren_L, bb, cm_per_px


def run(wd, files, tol=1.0, quiet=False):
    cfg = load_cfg(wd); res = {}; Ms = {}
    for f in files:
        for name, view, cls, win, edges in json.load(open(f)):
            if view not in Ms:
                Ms[view] = ren_L(wd, cfg, view)
            a = bb(ref_L(wd, cfg, view), cls, win); b = bb(Ms[view], cls, win)
            if a is None or b is None:
                res[name] = dict(view=view, ref=a, model=b, status='MISSING', worst=99.0, d={}); continue
            k = cm_per_px(cfg, view)
            d = {e: (b[i] - a[i]) * k for i, e in enumerate('LRTB') if e in edges}
            w = max(abs(v) for v in d.values())
            res[name] = dict(view=view, ref=a, model=b, d=d, worst=w, status='OK' if w <= tol else 'FAIL')
    if not quiet:
        for n, r in res.items():
            ds = ' '.join(f"{e}{v:+.1f}" for e, v in r['d'].items())
            print(f"{n:16s} {r['view']:6s} ref={r['ref']} model={r['model']}  cm: {ds}  {r['status']}")
    ok = sum(r['status'] == 'OK' for r in res.values())
    worst = max((r['worst'] for r in res.values()), default=0)
    fails = [n for n, r in res.items() if r['status'] != 'OK']
    print(f"OK {ok}/{len(res)}  worst {worst:.2f} cm" + (f"  not OK: {' '.join(fails)}" if fails else ''))
    return res


if __name__ == '__main__':
    args = sys.argv[1:]
    if len(args) < 2:
        print(__doc__); sys.exit(1)
    opt = lambda k, d=None: args[args.index(k) + 1] if k in args else d
    flags = {'--tol', '--save', '--against'}
    files = [x for i, x in enumerate(args[1:], 1) if not x.startswith('--') and args[i - 1] not in flags]
    res = run(args[0], files, float(opt('--tol', 1.0)), '--quiet' in args)
    if opt('--against'):
        base = json.load(open(os.path.join(args[0], f"chk_{opt('--against')}.json")))
        ch = sorted(((r['worst'] - base[n]['worst'], n) for n, r in res.items() if n in base), reverse=True)
        print('change vs ' + opt('--against') + ': ' + ', '.join(f"{n} {d:+.1f}" for d, n in ch[:5]))
        newf = [n for n, r in res.items() if r['status'] != 'OK' and base.get(n, {}).get('status') == 'OK']
        print('newly failing: ' + (' '.join(newf) if newf else 'none'))
    if opt('--save'):
        json.dump(res, open(os.path.join(args[0], f"chk_{opt('--save')}.json"), 'w'))
    sys.exit(0 if all(r['status'] == 'OK' for r in res.values()) else 2)
