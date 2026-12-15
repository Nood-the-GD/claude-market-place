"""Rigid (one part = one bone) rigging helpers for Blender 4.1+. Exec'ed inside Blender:

    SKILL="/abs/skill/dir/"; exec(open(SKILL+"scripts/rig.py").read())

audit() -> save_copy() -> build(spec) -> verify(spec) -> sweep(spec) / pose() -> finish() -> export_fbx()
The spec format is in references/rig-json.md. Nothing here edits the original .blend: build() only runs in a file
whose name ends in _rigged.blend, which save_copy() makes.
"""
import bpy, json, math, os
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

GEO = {'MESH', 'CURVE', 'SURFACE', 'FONT'}
AXES = {'X': Vector((1, 0, 0)), 'Y': Vector((0, 1, 0)), 'Z': Vector((0, 0, 1))}


def load(path):
    with open(path) as f:
        return json.load(f)


def _vec(v):
    """'-Y' or [x, y, z] -> Vector."""
    if isinstance(v, str):
        return AXES[v[-1].upper()] * (-1 if v[0] == '-' else 1)
    return Vector(v)


def _geo(spec=None):
    objs = [o for o in bpy.context.scene.objects if o.type in GEO]
    if spec and spec.get("root"):
        objs = [o for o in bpy.data.objects[spec["root"]].children_recursive if o.type in GEO]
    return [o for o in objs if o.name not in set((spec or {}).get("ignore", []))]


def _box(pts):
    return " ".join(f"{a}:{min(p[i] for p in pts):.3f}..{max(p[i] for p in pts):.3f}" for i, a in enumerate("xyz"))


def _crosses(xs, edges):
    """True if the mesh is connected across x=0, so it cannot be split into a left and a right half."""
    return any(xs[i] * xs[j] <= 1e-10 for i, j in edges)


# ---------------------------------------------------------------- inspect
def audit(spec=None):
    """Read-only. World-space box of every part (per side for mirrored pairs) and anything that blocks a build."""
    dg = bpy.context.evaluated_depsgraph_get()
    print(bpy.data.filepath or "(never saved)", "| unsaved changes:", bpy.data.is_dirty, "| mode:", bpy.context.mode)
    zmin, tris, notes = 1e9, 0, []
    for o in sorted(_geo(spec), key=lambda o: o.name):
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        if not me or not me.vertices:
            notes.append(f"{o.name}: no geometry")
            e.to_mesh_clear()
            continue
        pts = [o.matrix_world @ v.co for v in me.vertices]
        me.calc_loop_triangles()
        tris += len(me.loop_triangles)
        zmin = min(zmin, min(p.z for p in pts))
        left, right = [p for p in pts if p.x > 0], [p for p in pts if p.x < 0]
        pair = left and right and not _crosses([p.x for p in pts], [tuple(d.vertices) for d in me.edges])
        print(f"{o.name} [{o.type}] v={len(pts)} {_box(pts)}" + (f"\n    PAIR, left half: {_box(left)}" if pair else ""))
        if o.matrix_world.determinant() <= 0:
            notes.append(f"{o.name}: mirrored/zero scale - apply scale and recalculate normals first")
        if o.type == 'MESH' and o.data.shape_keys:
            notes.append(f"{o.name}: has shape keys - build() would lose them")
        if any(m.type == 'ARMATURE' for m in o.modifiers) or o.vertex_groups:
            notes.append(f"{o.name}: already has vertex groups or an armature modifier")
        e.to_mesh_clear()
    if any(o.type == 'ARMATURE' for o in bpy.context.scene.objects):
        notes.append("the scene already has an armature")
    if abs(zmin) > 1e-3:
        notes.append(f"lowest point is z={zmin:.3f}, not 0: the feet are not on the origin")
    print(f"TOTAL {tris} triangles, lowest z {zmin:.4f}")
    print("NOTES:", *(notes or ["none"]), sep="\n  ")


def save_copy(dst=None):
    """Save as <name>_rigged.blend and continue there. Never overwrites."""
    src = bpy.data.filepath
    dst = dst or os.path.splitext(src)[0] + "_rigged.blend"
    if not src and not os.path.isabs(dst):
        raise RuntimeError("the file was never saved: pass an absolute path")
    if not dst.endswith("_rigged.blend"):
        raise RuntimeError("the copy's name must end in _rigged.blend")
    if os.path.exists(dst):
        raise RuntimeError(f"{dst} exists: ask the user, or pass another name")
    if bpy.data.is_dirty:
        print("NOTE: Blender reports unsaved changes; any there are go into the copy, not the original on disk")
    bpy.ops.wm.save_as_mainfile(filepath=dst)
    print("now open:", dst)


# ---------------------------------------------------------------- build
def _sides(name):
    return (("L", 1), ("R", -1)) if name.endswith(".") else (("", 1),)


def check_spec(spec):
    errs, names, used = [], [b["name"] for b in spec["bones"]], []
    for i, b in enumerate(spec["bones"]):
        if b.get("parent") and b["parent"] not in names[:i]:
            errs.append(f"{b['name']}: parent {b['parent']} must be listed before it")
        if b.get("parent", "") and b["parent"].endswith(".") and not b["name"].endswith("."):
            errs.append(f"{b['name']}: a centre bone cannot have a sided parent")
        if (_vec(b["tail"]) - _vec(b["head"])).length < 1e-4:
            errs.append(f"{b['name']}: zero length, Blender would delete it")
        used += b.get("parts", [])
    geo = {o.name: o for o in _geo(spec)}
    errs += [f"part in two bones: {p}" for p in sorted({p for p in used if used.count(p) > 1})]
    errs += [f"part not in the scene: {p}" for p in sorted(set(used) - set(geo))]
    errs += [f"part has no bone: {p}" for p in sorted(set(geo) - set(used))]
    for n, o in geo.items():
        if o.matrix_world.determinant() <= 0:
            errs.append(f"{n}: mirrored/zero scale, apply it first")
        if o.type == 'MESH' and o.data.shape_keys:
            errs.append(f"{n}: has shape keys, build() would lose them")
    dg = bpy.context.evaluated_depsgraph_get()
    for b in spec["bones"]:
        for pn in (b.get("parts", []) if b["name"].endswith(".") else []):
            if pn in geo:
                e = geo[pn].evaluated_get(dg)
                me = e.to_mesh()
                if _crosses([(geo[pn].matrix_world @ v.co).x for v in me.vertices], [tuple(d.vertices) for d in me.edges]):
                    errs.append(f"{pn}: one piece across x=0, it cannot go on the sided bone {b['name']}")
                e.to_mesh_clear()
    for n in (spec["rig_name"], spec["mesh_name"]):
        if n in bpy.data.objects:
            errs.append(f"object {n} already exists")
    if errs:
        raise RuntimeError("spec problems:\n  " + "\n  ".join(errs))


def build(spec):
    """Bake every part, weight it 1.0 to its bone, join, make the armature and bind."""
    if not bpy.data.filepath.endswith("_rigged.blend"):
        raise RuntimeError("run save_copy() first: build() replaces the separate parts")
    if bpy.context.mode != 'OBJECT':
        raise RuntimeError("switch Blender to Object Mode first")
    check_spec(spec)
    dg = bpy.context.evaluated_depsgraph_get()
    col = bpy.data.collections.new(spec["rig_name"])
    bpy.context.scene.collection.children.link(col)
    new, old, tris = [], [], 0
    for b in spec["bones"]:
        for pn in b.get("parts", []):
            o = bpy.data.objects[pn]
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
            # read shading normals before moving anything, so bevels and flat faces keep their look after the join
            nm = o.matrix_world.to_3x3().inverted().transposed()
            normals = [(nm @ c.vector).normalized() for c in me.corner_normals]
            me.transform(o.matrix_world)
            me.update()
            me.normals_split_custom_set(normals)
            tris += sum(len(p.vertices) - 2 for p in me.polygons)
            n = bpy.data.objects.new(f"__{pn}", me)
            col.objects.link(n)
            if b["name"].endswith("."):
                for side, s in _sides(b["name"]):
                    idx = [v.index for v in me.vertices if v.co.x * s > 0]
                    if idx:
                        n.vertex_groups.new(name=b["name"] + side).add(idx, 1.0, 'REPLACE')
            else:
                n.vertex_groups.new(name=b["name"]).add(range(len(me.vertices)), 1.0, 'REPLACE')
            new.append(n)
            old.append(o)
    for o in old + [bpy.data.objects[n] for n in spec.get("remove", [])]:
        bpy.data.objects.remove(o)
    for o in bpy.context.selected_objects:
        o.select_set(False)
    body = new[0]
    with bpy.context.temp_override(active_object=body, object=body, selected_objects=new, selected_editable_objects=new):
        bpy.ops.object.join()
    body.name = body.data.name = spec["mesh_name"]

    arm = bpy.data.armatures.new(spec["rig_name"])
    rig = bpy.data.objects.new(spec["rig_name"], arm)
    col.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for b in spec["bones"]:
        for side, s in _sides(b["name"]):
            e = arm.edit_bones.new(b["name"] + side)
            h, t = b["head"], b["tail"]
            e.head, e.tail = (h[0] * s, h[1], h[2]), (t[0] * s, t[1], t[2])
            e.align_roll(_vec(b.get("roll_z", "Z")))
            e.use_deform = bool(b.get("parts"))
            if b.get("parent"):
                e.parent = arm.edit_bones[b["parent"] + (side if b["parent"].endswith(".") else "")]
                e.use_connect = (e.parent.tail - e.head).length < 1e-5
    bpy.ops.object.mode_set(mode='OBJECT')
    body.parent = rig
    body.modifiers.new("Armature", 'ARMATURE').object = rig
    rig.show_in_front = True
    got = sum(len(p.vertices) - 2 for p in body.data.polygons)
    print(f"built {len(arm.bones)} bones, {len(body.data.vertices)} verts, {got} tris (parts had {tris})",
          "" if got == tris else "<-- TRIANGLES CHANGED")


# ---------------------------------------------------------------- pose and test
def _pair(spec):
    return bpy.data.objects[spec["rig_name"]], bpy.data.objects[spec["mesh_name"]]


def reset(spec):
    for p in _pair(spec)[0].pose.bones:
        p.matrix_basis = Matrix()
    bpy.context.view_layer.update()


def turn(spec, bone, axis, deg, toward=None):
    """Rotate a bone about a world axis (as seen in the rest pose). `toward` picks the sign: the bone's tail moves
    that way. Without it the sign is yours to get right, and a wrong one tests the opposite movement."""
    rig = _pair(spec)[0]
    b = rig.data.bones[bone]
    ax = _vec(axis)
    if toward is not None:
        d = ax.cross(b.tail_local - b.head_local).dot(_vec(toward))
        if abs(d) < 1e-4:
            raise RuntimeError(f"{bone}: turning about {axis} does not move its tail toward {toward}")
        deg = abs(deg) * (1 if d > 0 else -1)
    r = b.matrix_local.to_3x3()
    p = rig.pose.bones[bone]
    p.matrix_basis = (r.inverted() @ Matrix.Rotation(math.radians(deg), 3, ax) @ r).to_4x4() @ p.matrix_basis


def pose(spec, name):
    """Apply one of spec['poses'] from a clean rest pose, then look at it."""
    reset(spec)
    for bone, axis, deg, toward in spec["poses"][name]:
        turn(spec, bone, axis, deg, toward)
    bpy.context.view_layer.update()


def _coords(body):
    bpy.context.view_layer.update()
    return [v.co.copy() for v in body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices]


def _owner(body):
    names = {g.index: g.name for g in body.vertex_groups}
    return [names[v.groups[0].group] if len(v.groups) == 1 else None for v in body.data.vertices]


def verify(spec):
    """Weights are rigid, the rest pose is untouched, and each bone moves exactly its own parts without stretch."""
    rig, body = _pair(spec)
    bad, own = [], _owner(body)
    n = sum(1 for v in body.data.vertices if len(v.groups) != 1 or abs(v.groups[0].weight - 1) > 1e-6)
    if n:
        bad.append(f"{n} vertices are not 100% on one bone")
    bad += [f"group without bone: {g.name}" for g in body.vertex_groups if g.name not in rig.data.bones]
    bad += [f"deform bone without vertices: {b.name}" for b in rig.data.bones if b.use_deform and b.name not in own]
    reset(spec)
    rest = _coords(body)
    if max((a - v.co).length for a, v in zip(rest, body.data.vertices)) > 1e-5:
        bad.append("the rest pose moves the mesh")
    edges = [tuple(e.vertices) for e in body.data.edges]
    for b in rig.data.bones:
        reset(spec)
        turn(spec, b.name, 'X', 25)
        turn(spec, b.name, 'Y', 15)
        c = _coords(body)
        moved = {own[i] for i in range(len(c)) if (c[i] - rest[i]).length > 1e-5}
        want = ({b.name} | {x.name for x in b.children_recursive}) & set(own)
        if moved != want:
            bad.append(f"{b.name}: wrong parts move: {sorted(map(str, moved ^ want))}")
        if max(abs((c[i] - c[j]).length - (rest[i] - rest[j]).length) for i, j in edges) > 1e-4:
            bad.append(f"{b.name}: stretches the mesh")
    reset(spec)
    print("VERIFY", "OK" if not bad else "FAILED", f"({len(rig.data.bones)} bones)", *bad, sep="\n  ")
    return not bad


def sweep(spec, step=5):
    """How far each listed movement goes before the moving parts cut further into the others than at rest."""
    body = _pair(spec)[1]
    own = _owner(body)
    polys = [tuple(p.vertices) for p in body.data.polygons]
    for s in spec.get("sweeps", []):
        a = [p for p in polys if own[p[0]] in s["movers"]]
        b = [p for p in polys if own[p[0]] in s["against"]]
        if not a or not b:
            raise RuntimeError(f"sweep {s['name']}: movers/against match no vertices")
        hits = []
        for d in range(0, s.get("to", 90) + 1, step):
            reset(spec)
            turn(spec, s["bone"], s["axis"], d, s["toward"])
            c = _coords(body)
            hits.append((d, len(BVHTree.FromPolygons(c, a).overlap(BVHTree.FromPolygons(c, b)))))
        base = hits[0][1]
        limit = next((d for d, h in hits if h > base * 1.25 + 2), None)
        print(f"{s['name']}: " + (f"clean to ~{limit - step} deg" if limit else f"clean to {hits[-1][0]}+ deg"),
              "| overlaps", hits)
    reset(spec)


# ---------------------------------------------------------------- save and export
def finish(spec):
    """Back to the rest pose, rig selected, file saved."""
    reset(spec)
    rig = _pair(spec)[0]
    for o in bpy.context.selected_objects:
        o.select_set(False)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    if not bpy.data.filepath.endswith("_rigged.blend"):
        raise RuntimeError("not the _rigged copy: refusing to save")
    bpy.ops.wm.save_mainfile()
    print("saved", bpy.data.filepath)


def export_fbx(spec, path, overwrite=False):
    """Only the rig and its mesh: no cameras, lights, leaf bones or empty animation."""
    if os.path.exists(path) and not overwrite:
        raise RuntimeError(f"{path} exists")
    reset(spec)
    keep, active = list(bpy.context.selected_objects), bpy.context.view_layer.objects.active
    for o in keep:
        o.select_set(False)
    for o in _pair(spec):
        o.select_set(True)
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'ARMATURE', 'MESH'},
                             apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y',
                             bake_space_transform=False, add_leaf_bones=False, bake_anim=False)
    for o in _pair(spec):
        o.select_set(False)
    for o in keep:
        o.select_set(True)
    bpy.context.view_layer.objects.active = active
    print("exported", path, os.path.getsize(path), "bytes")
