"""Triangle budget planner (local Python 3, no deps). Run it on the part plan BEFORE building.

usage: budget.py plan.json [--limit 20000] [--headroom 0.9] [--cull 0.15]

--cull: share of triangles expected back from cull.py (faces buried inside other parts). 0.15-0.20 for blobby toys
built from overlapping spheres (chef robot: 18%), ~0.05 for clean hard-surface models, 0 if you will not cull.
Verdict: estimate x (1 - cull) must be <= limit x headroom; the raw total should still stay <= limit x 1.1.

plan.json: list of parts, each {"name":..., "type":..., "mirror": true|false, ...type params}
  sphere       seg, rings                    (UV sphere; bh.sph defaults 24 x 12)
  half_sphere  seg, rings                    (sphere cut by a plane, cap filled)
  cyl          verts, bevel_seg (0 = none)   (closed cylinder, bevel on both rims; bh.cyl defaults 32, 2)
  box          bevel_seg                     (rounded box; bh.rbox default 2)
  rhead        cuts, seg                     (bh.rhead subdivided rounded box: head / face plate)
  grid         nu, nv, closed, caps, solidify, bevel_seg   (bh.grid_mesh skirts, panels)
  curve        tris                          (give the measured number)
  fixed        tris                          (anything else, measured)
  count        n                             (optional: n copies, e.g. 6 hat puffs)

Formulas match bh.py output for sphere, half_sphere, cyl, box and grid (checked on the chef robot); rhead is
exact only when every bevel arc segment is longer than the 0.04 m subdivide threshold -- otherwise it can be ~40%
low, so measure the head after its step and enter it as "fixed". The number that counts is
bh.tri_count() in Blender after each build step; feed the measured numbers back here as "fixed" to re-plan.
"""
import sys, json, math


def tris(p):
    t = p['type']
    if t == 'sphere':
        n = 2 * p.get('seg', 24) * (p.get('rings', 12) - 1)
    elif t == 'half_sphere':
        s, r = p.get('seg', 24), p.get('rings', 12)
        n = s * (r + 1) + (s - 2)
    elif t == 'cyl':
        v, b = p.get('verts', 32), p.get('bevel_seg', 2)
        n = 4 * v - 4 + 4 * v * b
    elif t == 'box':
        b = p.get('bevel_seg', 2)
        n = 12 + 24 * b + 12 * b * b if b else 12
    elif t == 'rhead':
        c, s = p.get('cuts', 5), p.get('seg', 4)
        n = int(round(6 * 2 * (c + 1) ** 2 + 12 * 2 * s * (c + 1) + 8 * 1.5 * s * s))
    elif t == 'grid':
        nu, nv = p['nu'], p['nv']; closed = p.get('closed', False)
        quads = (nu if closed else nu - 1) * (nv - 1)
        n = 2 * quads
        if p.get('caps'):
            n += 2 * (nu - 2)
        if p.get('solidify'):
            rim = 2 * ((nu - 1) + (nv - 1)) if not closed else 2 * nu
            n = 2 * n + 2 * rim
        b = p.get('bevel_seg', 0)
        if b:
            edge_len = 2 * nu if closed else 2 * ((nu - 1) + (nv - 1))
            n += (4 * b * edge_len + 16 * b * b) if p.get('solidify') else 2 * b * edge_len
    elif t in ('curve', 'fixed'):
        n = p['tris']
    else:
        raise SystemExit(f"unknown type {t} in {p.get('name')}")
    return n * (2 if p.get('mirror') else 1) * p.get('count', 1)


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        print(__doc__); sys.exit(1)
    limit = int(a[a.index('--limit') + 1]) if '--limit' in a else 20000
    head = float(a[a.index('--headroom') + 1]) if '--headroom' in a else 0.9
    cull = float(a[a.index('--cull') + 1]) if '--cull' in a else 0.15
    plan = json.load(open(a[0]))
    rows = sorted(((tris(p), p) for p in plan), key=lambda x: -x[0])
    tot = sum(n for n, _ in rows)
    groups = {}
    for n, p in rows:
        g = p.get('group', '-'); groups[g] = groups.get(g, 0) + n
    print(f"{'part':18s} {'type':11s} {'tris':>7s} {'share':>6s}")
    for n, p in rows:
        print(f"{p['name']:18s} {p['type']:11s} {n:7d} {100*n/tot:5.1f}%")
    if len(groups) > 1:
        print('-- by group: ' + ', '.join(f"{g} {n}" for g, n in sorted(groups.items(), key=lambda x: -x[1])))
    fin = int(tot * (1 - cull)); tgt = int(limit * head)
    ok = fin <= tgt and tot <= limit * 1.1
    print(f"TOTAL {tot} before cull, ~{fin} after cull (-{int(cull*100)}%)  limit {limit}  target {tgt}  ->",
          'OK' if ok else f'OVER: lower the biggest rows first (need -{max(fin - tgt, int(tot - limit*1.1))})')
