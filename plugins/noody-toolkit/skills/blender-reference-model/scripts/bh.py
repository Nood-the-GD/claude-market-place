# Blender helpers for building a model from a reference sheet, measured, on a triangle budget.
# Exec'ed inside Blender (the MCP namespace does not persist, so start EVERY execute_blender_code call with):
#     WD="/abs/work/dir/"; SKILL="/abs/skill/dir/"; exec(open(SKILL+"scripts/bh.py").read())
# WD must hold ref.json (references/ref-json.md); lod.json is optional (merged over LOD_DEFAULT below).
import bpy, bmesh, math, json, os, numpy as np
from mathutils import Vector, Matrix

CFG = json.load(open(WD + 'ref.json'))
COLL = CFG.get('collection', 'Model')
ROOT = CFG.get('root', COLL + '_Root')
PAL = {p[1]: p[2] for p in CFG['palette']}            # material name -> sRGB 0-255

# ---------- resolution / triangle budget (20k game profile) ----------
LOD_DEFAULT = dict(
    sph=[24, 12],        # UV sphere segments x rings  (528 tris)
    cyl_verts=32,        # cylinder verts around       (124 tris, +128 per bevel segment)
    bev_seg_max=2,       # cap on every bevel's segments (rounded box with 2 = 108 tris); 0 = remove bevels
    curve_res=4,         # bevel_resolution of tube curves (smile, wires); 0 = 4-sided tube
    curve_pts=17,        # points along short tube curves
    area_fix=False,      # low-poly: grow polygon radii so each section keeps the true circle's area (12 sides: +2.3%)
    sph_ovr={},          # name-prefix -> [seg, rings]   e.g. {"Eye": [24, 12], "HatCore": [16, 8]}
    cyl_ovr={},          # name-prefix -> verts
    bev_cap={},          # name-prefix -> max bevel segments (overrides bev_seg_max, up or down)
    cuts={}, rseg={},    # rhead: name -> subdivision cuts / bevel segments
    grid={},             # free-form per-script grid sizes, e.g. {"skirt": [48, 8]}
)
LOD = dict(LOD_DEFAULT)
if os.path.exists(WD + 'lod.json'):
    LOD.update(json.load(open(WD + 'lod.json')))


def _ovr(table, name):
    best = None
    for k, v in table.items():                      # longest matching prefix wins
        if name.startswith(k) and (best is None or len(k) > len(best[0])):
            best = (k, v)
    return None if best is None else best[1]


def area_k(n):
    """radius factor that gives an n-gon the area of the circle (silhouette stays true on average)"""
    return math.sqrt(2 * math.pi / (n * math.sin(2 * math.pi / n))) if LOD.get('area_fix') else 1.0


def bev_cap_for(name):
    c = _ovr(LOD['bev_cap'], name)
    return LOD['bev_seg_max'] if c is None else c


# ---------- basics ----------
def srgb2lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def coll():
    c = bpy.data.collections.get(COLL)
    if not c:
        c = bpy.data.collections.new(COLL); bpy.context.scene.collection.children.link(c)
    return c


def mat(name):
    """material M_<name>; base colour AND viewport colour = palette colour (the flat checker renders use the
    viewport colour, so never change diffuse_color away from the palette)."""
    m = bpy.data.materials.get('M_' + name)
    if m:
        return m
    m = bpy.data.materials.new('M_' + name); m.use_nodes = True
    lin = [srgb2lin(v) for v in PAL[name]]
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*lin, 1)
    b.inputs['Roughness'].default_value = 0.45
    m.diffuse_color = (*lin, 1)
    return m


def kill(name, prefix=False):
    """delete objects called `name` (exact). prefix=True deletes every name starting with it -- careful:
    kill('Cuff', prefix=True) also deletes 'CuffPatch'."""
    for o in list(bpy.data.objects):
        if o.name == name or (prefix and o.name.startswith(name)) or o.name.startswith(name + '.'):
            bpy.data.objects.remove(o, do_unlink=True)


def _finish(ob, m, bevel=0.0, seg=2, smooth=True, harden=True):
    coll().objects.link(ob)
    if m:
        ob.data.materials.append(mat(m))
    if bevel > 0 and bev_cap_for(ob.name) > 0:          # cap 0 = no bevel at all (hard low-poly edges)
        bm = ob.modifiers.new('Bevel', 'BEVEL'); bm.width = bevel
        bm.segments = max(1, min(seg, bev_cap_for(ob.name)))
        bm.limit_method = 'ANGLE'; bm.harden_normals = harden
    if smooth:
        for p in ob.data.polygons:
            p.use_smooth = True
    return ob


def _obj(name, bm, loc, rot):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); ob.location = loc
    ob.rotation_euler = [math.radians(a) for a in rot]
    return ob


# ---------- primitives ----------
def rbox(name, size, loc, m, bevel=0.02, seg=2, rot=(0, 0, 0), taper=None):
    """rounded box (size = full x,y,z). taper=(sx,sy) scales the bottom face."""
    kill(name); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]; v.co.y *= size[1]; v.co.z *= size[2]
        if taper and v.co.z < 0:
            v.co.x *= taper[0]; v.co.y *= taper[1]
    return _finish(_obj(name, bm, loc, rot), m, bevel, seg)


def cyl(name, r, depth, loc, m, rot=(0, 0, 0), bevel=0.01, seg=2, verts=None, r2=None, ry=None):
    """cylinder along local Z. r2: bottom radius (cone). ry: y radius (ellipse). verts default = LOD."""
    kill(name)
    verts = _ovr(LOD['cyl_ovr'], name) or verts or LOD['cyl_verts']
    bm = bmesh.new(); k = area_k(verts)
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=k * (r if r2 is None else r2), radius2=k * r,
                          depth=depth)
    if ry:
        for v in bm.verts:
            v.co.y *= ry / r
    ob = _finish(_obj(name, bm, loc, rot), m, bevel, seg)
    for md in ob.modifiers:          # bevel only the rims: with few sides the side edges pass the 30 deg limit
        if md.type == 'BEVEL':       # and get chamfered, which eats the silhouette (12 sides = exactly 30 deg)
            md.angle_limit = math.radians(max(30.0, 360.0 / verts + 5.0))
    return ob


def sph(name, rad, loc, m, rot=(0, 0, 0), seg=None, rings=None, cut_below=None):
    """ellipsoid with radii rad=(x,y,z). cut_below: cut at local z and cap (half dome / shoe)."""
    kill(name)
    o_ = _ovr(LOD['sph_ovr'], name)
    seg, rings = o_ if o_ else (seg or LOD['sph'][0], rings or LOD['sph'][1])
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0)
    kx, kz = area_k(seg), area_k(2 * rings)
    for v in bm.verts:
        v.co.x *= rad[0] * kx; v.co.y *= rad[1] * kx; v.co.z *= rad[2] * kz
    if cut_below is not None:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, cut_below),
                               plane_no=(0, 0, 1), clear_inner=True)
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary])
    return _finish(_obj(name, bm, loc, rot), m, 0)


def mirror(ob):
    """bake rotation+location into the mesh (origin -> world origin), then Mirror X first in the stack.
    (A Mirror modifier on a rotated object mirrors along the wrong axis -- always bake first.)"""
    ob.data.transform(ob.matrix_basis.copy()); ob.matrix_basis = Matrix.Identity(4)
    md = ob.modifiers.new('Mirror', 'MIRROR'); md.use_axis[0] = True; md.use_clip = False
    ob.modifiers.move(len(ob.modifiers) - 1, 0)
    return ob


def bulge_y(x, y, yc, half, c):
    t = max(0.0, min(1.0, (yc - y) / half)); t = t * t * (3 - 2 * t)
    return y + c * x * x * t


def rhead(name, size, loc, m, bev=0.1, seg=4, c=0.0, cuts=5, dome_t=0.0, dome_b=0.0, sback=0.0):
    """subdivided rounded box for heads / face plates.  c: front face convexity (y += c*x^2 toward the front),
    dome_t / dome_b: top / bottom bulge by x^2, sback: back of the top slopes down."""
    kill(name)
    cuts = LOD['cuts'].get(name, cuts); seg = LOD['rseg'].get(name, seg)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]; v.co.y *= size[1]; v.co.z *= size[2]
    bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=bev, segments=seg, profile=0.5, affect='EDGES',
                    clamp_overlap=True)
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > 0.04], cuts=cuts, use_grid_fill=True)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    hz = size[2] / 2
    for v in bm.verts:
        v.co.y = bulge_y(v.co.x, v.co.y, 0.0, size[1] / 2, c)
        t = max(0.0, v.co.z / hz); t = t * t * (3 - 2 * t)
        b = max(0.0, -v.co.z / hz); b = b * b * (3 - 2 * b)
        v.co.z += -dome_t * v.co.x * v.co.x * t + dome_b * v.co.x * v.co.x * b - sback * max(0.0, v.co.y) * t
    return _finish(_obj(name, bm, loc, (0, 0, 0)), m, 0)


def grid_mesh(name, P, nu, nv, m=None, closed_u=False, cap=None):
    """surface from a point grid P[i][j] (i along u: nu, j along v: nv). closed_u wraps u; cap=[0, nv-1] fills
    the end rings (closed shells like skirts)."""
    kill(name); bm = bmesh.new()
    V = [[bm.verts.new(P[i][j]) for j in range(nv)] for i in range(nu)]
    for i in range(nu if closed_u else nu - 1):
        i2 = (i + 1) % nu
        for j in range(nv - 1):
            bm.faces.new((V[i][j], V[i2][j], V[i2][j + 1], V[i][j + 1]))
    for j in (cap or []):
        bm.faces.new([V[i][j] for i in range(nu)] if j == 0 else [V[i][j] for i in reversed(range(nu))])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return _finish(_obj(name, bm, (0, 0, 0), (0, 0, 0)), m, 0)


def add_bevel(ob, width, seg=2, angle=None):
    if bev_cap_for(ob.name) <= 0:
        return None
    md = ob.modifiers.new('Bevel', 'BEVEL'); md.width = width; md.segments = max(1, min(seg, bev_cap_for(ob.name)))
    md.limit_method = 'ANGLE'
    if angle:
        md.angle_limit = math.radians(angle)
    return md


# ---------- model root, counts, rebuild ----------
def root():
    rt = bpy.data.objects.get(ROOT)
    if not rt:
        rt = bpy.data.objects.new(ROOT, None); coll().objects.link(rt); rt.empty_display_type = 'PLAIN_AXES'
    return rt


def finalize():
    """parent loose parts to the root (identity inverse, so build coordinates stay valid) and cap every bevel."""
    rt = root()
    for o in coll().objects:
        if o is not rt and o.parent is None:
            o.parent = rt; o.matrix_parent_inverse = Matrix.Identity(4)
    for o in coll().all_objects:
        for md in list(o.modifiers):
            if md.type == 'BEVEL':
                if bev_cap_for(o.name) <= 0:
                    o.modifiers.remove(md)
                else:
                    md.segments = max(1, min(md.segments, bev_cap_for(o.name)))
    bpy.context.view_layer.update()


def rebuild(steps):
    """re-run build step scripts from WD in order (each kills and recreates its parts), then finalize()."""
    ns = dict(globals())          # own namespace: step scripts' variables (a, b, i ...) must not clobber the caller's
    for f in steps:
        exec(open(WD + f).read(), ns)
    finalize()


def _eval_world(o, dg):
    ev = o.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles()
    return ev, me


def tri_count(objs=None):
    dg = bpy.context.evaluated_depsgraph_get(); out = {}
    for o in (objs or coll().all_objects):
        if o.type not in ('MESH', 'CURVE'):
            continue
        ev, me = _eval_world(o, dg); out[o.name] = len(me.loop_triangles); ev.to_mesh_clear()
    return out


def tri_report(limit=20000, top=10, allow=None):
    """print total vs limit and the heaviest parts. allow: {name-prefix: allowance} from the budget plan."""
    tc = tri_count(); tot = sum(tc.values())
    print(f"TRIS {tot} / {limit} ({100*tot/limit:.0f}%)")
    for n, v in sorted(tc.items(), key=lambda x: -x[1])[:top]:
        a = _ovr(allow, n) if allow else None
        print(f"  {n:18s} {v:6d}" + (f"  allowance {a}" + ('  OVER' if v > a else '') if a else ''))
    return tot


def snapshot():
    """{name: [tris, world bbox]} -- compare before/after rebuild() to prove the scripts reproduce the scene."""
    dg = bpy.context.evaluated_depsgraph_get(); out = {}
    for o in coll().all_objects:
        if o.type not in ('MESH', 'CURVE'):
            continue
        ev, me = _eval_world(o, dg)
        ws = [o.matrix_world @ v.co for v in me.vertices]
        out[o.name] = [len(me.loop_triangles), [round(min(w[i] for w in ws), 4) for i in range(3)] +
                       [round(max(w[i] for w in ws), 4) for i in range(3)]]
        ev.to_mesh_clear()
    return out


def snapshot_diff(a, b, tol=0.0005):
    d = []
    for k in sorted(set(a) | set(b)):
        if k not in a or k not in b:
            d.append((k, 'missing')); continue
        e = max(abs(x - y) for x, y in zip(a[k][1], b[k][1]))
        if a[k][0] != b[k][0] or e > tol:
            d.append((k, a[k][0], b[k][0], round(e, 4)))
    return d


def world_bounds():
    dg = bpy.context.evaluated_depsgraph_get(); lo = [1e9] * 3; hi = [-1e9] * 3
    for o in coll().all_objects:
        if o.type not in ('MESH', 'CURVE'):
            continue
        ev, me = _eval_world(o, dg)
        for v in me.vertices:
            w = o.matrix_world @ v.co
            for i in range(3):
                lo[i] = min(lo[i], w[i]); hi[i] = max(hi[i], w[i])
        ev.to_mesh_clear()
    return lo, hi


def fit_height(height=None, ground=True):
    """scale the root so the model is `height` tall (None = keep scale) and/or move it so its lowest point is Z=0.
    Writes WD/state.json {"scale"} so cmp.py converts px to cm correctly. Cameras follow the root."""
    rt = root(); bpy.context.view_layer.update()
    lo, hi = world_bounds()
    if height:
        k = height / (hi[2] - lo[2]); rt.scale = [s * k for s in rt.scale]
        rt.location.z = rt.location.z * k
        bpy.context.view_layer.update(); lo, hi = world_bounds()
    if ground:
        rt.location.z -= lo[2]; bpy.context.view_layer.update()
    json.dump({'scale': rt.scale[0]}, open(WD + 'state.json', 'w'))
    return rt.scale[0], rt.location.z


# ---------- reference + checker cameras ----------
def import_ref():
    """load the sheet into Blender, save WD/ref.npy (top-down uint8 RGBA) and one REF_<view> image per panel."""
    src = bpy.data.images.get('REF_sheet') or bpy.data.images.load(CFG['image']); src.name = 'REF_sheet'
    w, h = src.size; a = np.array(src.pixels[:]).reshape(h, w, 4)[::-1]
    np.save(WD + 'ref.npy', (a * 255 + 0.5).astype(np.uint8))
    for view in CFG['panels']:
        panel_img(view, a)
    return w, h


def panel_img(view, a=None):
    name = 'REF_' + view
    im = bpy.data.images.get(name)
    if im:
        return im
    if a is None:
        src = bpy.data.images.get('REF_sheet') or bpy.data.images.load(CFG['image'])
        w, h = src.size; a = np.array(src.pixels[:]).reshape(h, w, 4)[::-1]
    x0, x1, y0, y1 = CFG['panels'][view]
    sub = a[y0:y1, x0:x1][::-1].copy()
    im = bpy.data.images.new(name, sub.shape[1], sub.shape[0], alpha=True)
    im.pixels[:] = sub.ravel(); im.filepath_raw = WD + name + '.png'; im.file_format = 'PNG'; im.save()
    return im


# camera position (unit direction from the model) and rotation per view; the model faces -Y, +X is its left
VIEW_DIR = {'front': ((0, -1), (90, 0, 0)), 'back': ((0, 1), (90, 0, 180)),
            'left': ((1, 0), (90, 0, 90)), 'right': ((-1, 0), (90, 0, -90))}


def setup_cams():
    """one CHK_<view> camera per view in ref.json camera.views, matching the sheet's perspective
    (camera.D = distance from the axis, camera.HC = eye height; D null = orthographic)."""
    cam_cfg = CFG['camera']; D = cam_cfg.get('D'); HC = cam_cfg.get('HC', 0.0)
    rt = bpy.data.objects.get(ROOT)
    for view, v in cam_cfg['views'].items():
        s = CFG['m_per_px'][view]; x0, x1, y0, y1 = CFG['panels'][view]; W = x1 - x0; H = y1 - y0
        name = 'CHK_' + view; cam = bpy.data.objects.get(name)
        if not cam:
            cam = bpy.data.objects.new(name, bpy.data.cameras.new(name)); bpy.context.scene.collection.objects.link(cam)
        c = cam.data; c.sensor_fit = 'HORIZONTAL'; c.sensor_width = 36
        (dx, dy), rot = VIEW_DIR[view]
        big = max(W, H)
        if D:
            c.type = 'PERSP'; c.lens = D * 36 / (W * s)
            loc = Vector((dx * D, dy * D, HC)); horizon = v['ground_row'] - HC / s
            c.shift_y = (horizon - H / 2) / big
        else:
            c.type = 'ORTHO'; c.ortho_scale = W * s
            zc = (v['ground_row'] - H / 2) * s
            loc = Vector((dx * 10, dy * 10, zc)); c.shift_y = 0
        c.shift_x = (W / 2 - v['cx']) / big
        cam.location = (rt.matrix_world @ loc) if rt else loc
        cam.rotation_euler = [math.radians(a) for a in rot]
        c.show_background_images = True; c.background_images.clear()
        bg = c.background_images.new(); bg.image = panel_img(view); bg.alpha = 0.5; bg.display_depth = 'FRONT'


def render_view(view):
    """flat Workbench render (material = viewport colour, no AA, Standard, exposure 0) at panel size through
    CHK_<view>; saves WD/render_<view>.npy for cmp.py. Restores every scene setting it touches."""
    sc = bpy.context.scene; x0, x1, y0, y1 = CFG['panels'][view]; W = x1 - x0; H = y1 - y0
    r = sc.render; vs = sc.view_settings; sh = sc.display.shading
    old = (r.engine, sc.camera, r.resolution_x, r.resolution_y, r.film_transparent, r.resolution_percentage,
           vs.view_transform, vs.exposure, vs.gamma, vs.look, sh.light, sh.color_type, r.filepath)
    r.engine = 'BLENDER_WORKBENCH'; sh.light = 'FLAT'; sh.color_type = 'MATERIAL'
    try:
        sc.display.render_aa = 'OFF'
    except Exception:
        pass
    vs.view_transform = 'Standard'; vs.exposure = 0.0; vs.gamma = 1.0; vs.look = 'None'
    r.film_transparent = True; sc.camera = bpy.data.objects['CHK_' + view]
    r.resolution_x = W; r.resolution_y = H; r.resolution_percentage = 100
    keep = set(o.name for o in coll().all_objects)
    hidden = [o for o in sc.objects if o.name not in keep and o.type in ('MESH', 'CURVE', 'LIGHT') and not o.hide_render]
    for o in hidden:
        o.hide_render = True
    p = WD + 'render_' + view + '.png'; r.filepath = p
    bpy.ops.render.render(write_still=True)
    for o in hidden:
        o.hide_render = False
    (r.engine, sc.camera, r.resolution_x, r.resolution_y, r.film_transparent, r.resolution_percentage,
     vs.view_transform, vs.exposure, vs.gamma, _, sh.light, sh.color_type, r.filepath) = old
    try:
        vs.look = old[9]
    except TypeError:
        pass
    im = bpy.data.images.load(p, check_existing=False); w, h = im.size
    a = (np.array(im.pixels[:]).reshape(h, w, 4)[::-1] * 255 + 0.5).astype(np.uint8)
    bpy.data.images.remove(im); np.save(WD + 'render_' + view + '.npy', a)
    return p


def check(views=None):
    """setup_cams + render_view for every view: then run cmp.py locally."""
    setup_cams()
    for v in (views or CFG['camera']['views']):
        render_view(v)


# ---------- pictures for the user ----------
def _save_png(img, path):
    name = os.path.basename(path)
    im = bpy.data.images.get(name)
    if im and tuple(im.size) != (img.shape[1], img.shape[0]):
        bpy.data.images.remove(im); im = None
    im = im or bpy.data.images.new(name, img.shape[1], img.shape[0], alpha=True)
    im.pixels[:] = img[::-1].ravel(); im.filepath_raw = path; im.file_format = 'PNG'; im.save()


def _ref_panel(view):
    a = np.load(WD + 'ref.npy').astype(float) / 255.0
    x0, x1, y0, y1 = CFG['panels'][view]
    return a[y0:y1, x0:x1]


def overlay(views=None, out='overlay.png', scale=2):
    """outline the flat renders (render_<view>.npy, classified by nearest palette colour) in blue over the
    reference panels. Run check() first."""
    pal = np.array([p[2] for p in CFG['palette']], float); rows = []
    for v in (views or CFG['camera']['views']):
        ref = _ref_panel(v); H, W = ref.shape[:2]
        r = np.load(WD + f'render_{v}.npy')[:H, :W].astype(float)
        L = ((r[..., None, :3] - pal[None, None]) ** 2).sum(-1).argmin(-1) + 1
        L[r[..., 3] < 128] = 0
        e = np.zeros(L.shape, bool); e[:-1] |= L[:-1] != L[1:]; e[:, :-1] |= L[:, :-1] != L[:, 1:]
        o = ref * 0.85 + 0.15; o[..., 3] = 1; o[e] = [0, 0.45, 1, 1]; rows.append(o)
    h = min(x.shape[0] for x in rows); img = np.concatenate([x[:h] for x in rows], 1)
    img = np.repeat(np.repeat(img, scale, 0), scale, 1); _save_png(img, WD + out); return WD + out


def side_by_side(views=None, out='compare.png', samples=96):
    """render each CHK_<view> with the scene's engine (transparent) and put it next to the reference panel."""
    sc = sc_ = bpy.context.scene; r = sc.render
    old = (sc.camera, r.resolution_x, r.resolution_y, r.resolution_percentage, r.film_transparent, r.filepath)
    try:
        sc.cycles.samples = samples
    except Exception:
        pass
    rows = []
    for v in (views or CFG['camera']['views']):
        x0, x1, y0, y1 = CFG['panels'][v]
        sc.camera = bpy.data.objects['CHK_' + v]; r.resolution_x = x1 - x0; r.resolution_y = y1 - y0
        r.resolution_percentage = 100; r.film_transparent = True; r.filepath = WD + f'final_{v}.png'
        r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(WD + f'final_{v}.png', check_existing=False)
        A = np.array(im.pixels[:]).reshape(im.size[1], im.size[0], 4)[::-1]; bpy.data.images.remove(im)
        al = A[..., 3:4]; comp = np.concatenate([A[..., :3] * al + (1 - al) * 0.985, np.ones_like(al)], 2)
        ref = _ref_panel(v); h = min(ref.shape[0], comp.shape[0])
        rows.append(np.concatenate([ref[:h], np.ones((h, 8, 4)), comp[:h]], 1))
    (sc.camera, r.resolution_x, r.resolution_y, r.resolution_percentage, r.film_transparent, r.filepath) = old
    w = min(x.shape[1] for x in rows); parts = []
    for i, x in enumerate(rows):
        parts.append(x[:, :w])
        if i < len(rows) - 1:
            parts.append(np.ones((8, w, 4)))
    _save_png(np.concatenate(parts, 0), WD + out); return WD + out


def studio(key=700, fill=260, rim=400, exposure=-1.1, world=1.2, engine='CYCLES'):
    """3 area lights + light grey world, Standard view (AgX washes out saturated toy colours). Tune exposure."""
    st = bpy.data.collections.get('Studio') or bpy.data.collections.new('Studio')
    if st.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(st)
    for o in list(st.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    lo, hi = world_bounds(); cz = (lo[2] + hi[2]) / 2; hgt = hi[2] - lo[2]

    def area(n, loc, power, size, aim_z):
        ld = bpy.data.lights.new(n, 'AREA'); ld.size = size * hgt; ld.energy = power * (hgt / 2) ** 2
        o = bpy.data.objects.new(n, ld); st.objects.link(o); o.location = [c * hgt / 2 for c in loc]
        o.rotation_euler = (Vector((0, 0, aim_z)) - o.location).to_track_quat('-Z', 'Y').to_euler()
    area('KeyLight', (-2.6, -3.6, 3.6), key, 1.5, cz); area('FillLight', (3.2, -2.8, 1.8), fill, 1.75, cz)
    area('RimLight', (0.8, 3.8, 3.2), rim, 1.25, cz + hgt * 0.15)
    sc = bpy.context.scene
    w = sc.world or bpy.data.worlds.new('World'); sc.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (1, 1, 1, 1)
    bg.inputs[1].default_value = world
    try:
        sc.render.engine = engine
    except TypeError as e:
        print('engine:', e)
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = exposure
