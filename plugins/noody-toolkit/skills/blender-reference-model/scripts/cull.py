# Last triangle step: bake every modifier into its mesh, then delete faces that sit fully inside another closed
# part (hat core under the puffs, sphere halves sunk in a body, ...). Exec AFTER bh.py:
#     exec(open(SKILL+"scripts/cull.py").read())
# Irreversible for the scene (modifiers are applied): save a copy first, e.g.
#     bpy.ops.wm.save_as_mainfile(filepath=WD+"precull.blend", copy=True)
# A face is deleted only when ALL its vertices are inside ONE other closed part by more than CULL_EPS, so the
# union surface keeps no holes. Open parts (planes, curves) never act as occluders.
import bpy, bmesh
from mathutils.bvhtree import BVHTree

CULL_EPS = globals().get('CULL_EPS', 0.001)
_objs = [o for o in coll().all_objects if o.type == 'MESH']
_dg = bpy.context.evaluated_depsgraph_get()
for o in _objs:
    if not o.modifiers:
        continue
    _ev = o.evaluated_get(_dg)
    _me = bpy.data.meshes.new_from_object(_ev, preserve_all_data_layers=True, depsgraph=_dg)
    _old = o.data; o.modifiers.clear(); o.data = _me; _me.name = _old.name
    if _old.users == 0:
        bpy.data.meshes.remove(_old)
bpy.context.view_layer.update()

_occ = []
for o in _objs:
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    if bm.faces and all(len(e.link_faces) == 2 for e in bm.edges):
        ws = [v.co.copy() for v in bm.verts]
        _occ.append((o, BVHTree.FromBMesh(bm), [min(w[i] for w in ws) for i in range(3)],
                     [max(w[i] for w in ws) for i in range(3)]))
    bm.free()


def _inside(p, tree):
    loc, nrm, idx, dist = tree.find_nearest(p)
    return loc is not None and dist > CULL_EPS and (p - loc).dot(nrm) < 0


cull_removed = {}
for o in _objs:
    me = o.data; wv = [o.matrix_world @ v.co for v in me.vertices]; ins = []
    for b, t, lo, hi in _occ:
        if b is o:
            continue
        s = {i for i, p in enumerate(wv)
             if all(lo[k] - CULL_EPS <= p[k] <= hi[k] + CULL_EPS for k in range(3)) and _inside(p, t)}
        if s:
            ins.append(s)
    dead = [p.index for p in me.polygons if any(all(v in s for v in p.vertices) for s in ins)]
    if not dead:
        continue
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in dead], context='FACES_ONLY')
    bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces], context='EDGES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(me); bm.free(); me.update()
    cull_removed[o.name] = len(dead)
print(f"cull: {len(_occ)}/{len(_objs)} closed occluders; removed {sum(cull_removed.values())} faces:",
      sorted(cull_removed.items(), key=lambda x: -x[1])[:10])
