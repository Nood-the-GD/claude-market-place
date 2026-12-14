---
name: blender-reference-model
description: Use when the user gives a reference picture of a character or object (turnaround / model sheet / character sheet with FRONT, SIDE, BACK, TOP views, or a single concept image) and wants it modelled in Blender through the Blender MCP - "make this model in Blender", "build this character step by step", "model it like the reference", "match the reference within 1 cm", "keep it under 20k triangles", "reduce the triangle count". Analyses the sheet (panels, palette, scale, camera perspective), plans the part list against a triangle budget (default 20k) BEFORE building, builds part by part with parametric scripts, checks every part against the reference in cm after each step, then culls hidden faces, adds materials and lighting, and reports what could not match.
---

# Model from a reference sheet, measured, on a triangle budget

You build the model in the user's live Blender (MCP `execute_blender_code`), one body region per step. Every step
ends with numbers: each part's edges compared with the reference in cm (default tolerance **1 cm**) and the running
triangle count against the budget (default **20,000**). Never call a part done from looking at it.

Files in this skill (`SKILL` = this folder):
- `scripts/bh.py` - Blender helpers, exec'ed in every MCP call: primitives (`rbox`, `cyl`, `sph`, `rhead`,
  `grid_mesh`, `mirror`), the LOD / budget system (`lod.json`), `rebuild`, `tri_report`, `snapshot`, `fit_height`,
  reference import, checker cameras (`setup_cams`, `render_view`, `check`), user pictures (`overlay`,
  `side_by_side`) and `studio()` lighting.
- `scripts/cull.py` - bakes modifiers and deletes faces buried inside other parts (the last triangle step).
- `scripts/measure.py` - local: measures the reference (overview, class boxes, colour runs, ASCII dumps, px->m).
- `scripts/cmp.py` - local: per-part edge check in cm, `--save` / `--against` to catch regressions.
- `scripts/budget.py` - local: triangle estimate of a part plan (formulas match the `bh.py` primitives).
- `scripts/refcls.py` - shared classifier used by the local scripts.
- `references/analysis.md` - **read before step 1**: panels, palette rules, scale, perspective fitting, axes,
  px->metres with depth, inconsistent views.
- `references/ref-json.md` - every field of `ref.json` / `lod.json`.
- `references/lessons.md` - traps that cost time on the first run. Read it once.
- `examples/chefbot/` - the full first run (chef robot, 2 m, 17.3k triangles): `ref.json`, `lod.json`, `plan.json`,
  six build steps `s1_head.py` .. `s6_legs.py`, the check windows `parts_*.json`, and its README with results.

Setup once per session: `WD=$SCRATCH/<model>/` (work dir), local scripts run as `python3 -I SKILL/scripts/x.py WD ...`
(numpy only; images are decoded inside Blender, so no Pillow needed). Every Blender call starts with
```python
WD="/abs/work/dir/"; SKILL="/abs/skill/dir/"; exec(open(SKILL+"scripts/bh.py").read())
```
(the MCP namespace does not persist between calls). Start with `get_addon_status` / `get_scene_info`; don't delete
the user's objects - build in the model's own collection.

## Phase A - Analyse the reference

1. **Write `WD/ref.json`** (`references/ref-json.md`): image path, panel boxes per view, label boxes to exclude,
   the model's real height. Run `import_ref()` in Blender: it writes `WD/ref.npy` and one `REF_<view>` image each.
2. **Palette.** Sample the main colours (`measure.py WD classes front`, `dump`), write `palette` with one entry per
   material; add `rule` expressions where shading makes nearest-colour fail (shadowed cream turning grey). Re-run
   `classes` until every part lands in the right class.
3. **Scale.** `measure.py WD overview` gives each view's pixel height -> `m_per_px = height_m / px`.
4. **Perspective.** Most sheets are perspective renders, not orthographic. Fit `camera.D` (distance) and `camera.HC`
   (eye height) as in `references/analysis.md` (features at eye height sit on the same row in every view; near
   parts look bigger). Get `cx` (column of the centre axis) and `ground_row` per view. Wrong camera = every check
   off by centimetres, so settle it before building.
5. **Part list.** Split the model into parts, each one primitive: `sph` (blobs, puffs, pads), `cyl` (rings, limbs,
   cuffs), `rbox` (blocks, fingers, tags), `rhead` (a soft box with a curved face), `grid_mesh` (skirts, panels,
   shells). Mark mirrored pairs. Measure each part's box in every view (`measure.py WD box VIEW CLASSES x0 x1 y0 y1`)
   and convert to metres (`analysis.md` formulas, with the depth factor for parts off the centre plane).
6. Show the user a short table of the analysis (views used, height, palette, camera, part list) before building.

## Phase B - Plan the triangle budget (default 20k) before building anything

7. Write `WD/plan.json` (one row per part, type + resolution, `mirror`, `count`) and run
   `budget.py WD/plan.json --limit 20000 --cull 0.15`. Defaults that fit 20k for a toy-like character:
   spheres 24x12 (528), small blobs 16x8 (224), cylinders 32 verts (16 for tiny dots), bevels 2 segments
   (3 only on big silhouette blocks), grids ~48x8 for a skirt, head `rhead` cuts 5 / seg 4.
   Allocate by screen size: big silhouette parts get resolution, small or buried parts get little; parts that hide
   inside others (hat core under puffs) cost little after the cull.
8. Lower the biggest rows until the verdict is OK (estimate after cull <= 90% of the limit, raw total <= 110%).
   Write the resolutions to `WD/lod.json`. Show the user the budget table by group.
   If the user names a different limit or "no limit", use that; for sprite-only renders the count barely matters.
   For a true low-poly target (~5k) start from `examples/chefbot/lod_5k.json` (12-sided primitives, 1-segment
   bevels, `area_fix`) and read the low-poly part of `references/lessons.md`.

## Phase C - Build, one region per step, check every step

For each region (typical order: head/face -> hat/hair -> torso/clothes -> lower clothes -> arms/hands -> legs/feet):

9. Write `WD/sN_<region>.py`: a parameter dict at the top (every measured number lives there), then primitive calls.
   Build one side and `mirror()` it. Use exact names; reuse helper functions for surfaces you place things on
   (e.g. `face_y(x)` for eyes on a curved face). Copy the shape of `examples/chefbot/s*.py`.
10. Run it: `rebuild([...all step files so far...])`, then `check()` (flat renders through cameras matching the
    sheet), then `tri_report(allow=...)`.
11. Write `WD/parts_<region>.json` check windows (`[name, view, classes, window, edges]`; tight windows, only edges
    that don't touch a same-coloured neighbour) and run `cmp.py WD parts_<region>.json`.
12. Fix parameters and repeat until every edge is within tolerance - or until you can show the reference itself is
    inconsistent (front and side views disagree by more than the tolerance; see `analysis.md`). Then pick the
    authoritative view (usually front), note the conflict with its numbers, and move on. Don't chase it.
13. Regression: `cmp.py WD parts_*.json --against base` (save `--save base` after each finished step) must show no
    newly failing check; the triangle total must stay within the step's allowance.
14. Tell the user the step's result in one line (checks OK/total, worst cm, triangles so far).

Every few steps send `overlay()` (blue model outlines over the reference) with SendUserFile.

## Phase D - Finish

15. Materials (Principled: roughness ~0.45, a little subsurface on soft plastic) - keep `diffuse_color` = palette
    so checks keep working. `studio()` lights; Standard view + exposure (AgX washes out saturated colours).
16. `fit_height(height_m)` - scales the root to the exact height and puts the lowest point on Z=0 (cameras follow,
    `state.json` keeps cm correct). If parts were removed on purpose (e.g. the user deleted the soles), use
    `fit_height(None)`: it only drops the model onto the ground. Re-run the checks.
17. Save a copy (`bpy.ops.wm.save_as_mainfile(filepath=WD+"precull.blend", copy=True)`), then
    `exec(open(SKILL+"scripts/cull.py").read())`; `check()` + `cmp.py --against base` (nothing may get worse) and
    look at close-ups from several angles (`look`, solid shading) for holes.
18. `side_by_side()` -> send the picture. Final report: triangles (before/after cull), checks OK/total, worst cm,
    each reference conflict with its numbers and the view you followed, where the backups are, what is not saved.
    Don't save over the user's .blend or export without asking.

## Reducing an existing model to a budget

Same tools, Phase B on an existing build: count per part (`tri_report(top=40)`), put the counts in `plan.json` as
`fixed`, decide the cuts, then change resolution one category at a time - spheres, cylinders + bevels, small boxes,
grids, head subdivision - with `lod.json` + `rebuild()`, and after each: `tri_report`, `check()`,
`cmp.py --against base`. Prove first that `rebuild()` reproduces the scene exactly (`snapshot()` before/after,
`snapshot_diff` empty). Cull last. On the chef robot: 77,356 -> 45k (spheres) -> 36k (cylinders) -> 32k (boxes) ->
25k (grids) -> 23.5k (head) -> 18.7k (cull), same checks passing, no check worse than +0.4 cm.
