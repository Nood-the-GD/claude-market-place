# WD/ref.json and WD/lod.json

## ref.json

```json
{
  "image": "/abs/path/sheet.webp",          // any format Blender can load
  "height_m": 2.0,                           // real height of the model
  "collection": "ChefBot", "root": "ChefBot_Root",   // model collection + parent empty (bh.root())
  "panels": {"front": [x0, x1, y0, y1], "left": [...], "back": [...], "top": [...]},   // sheet px
  "exclude": {"front": [[x0, x1, y0, y1]]},  // panel-local boxes to ignore (view labels, logos)
  "border": 4,                               // px trimmed at every panel edge
  "bg": {"sat": 14, "bright": 215},          // background = saturation <= sat AND brightness >= bright
  "default": "c",                            // optional: start every model pixel as this key (else nearest colour)
  "palette": [                               // [key, material name, sRGB, optional rule]
    ["c", "cream",  [250, 232, 214]],
    ["r", "red",    [228, 82, 66],  "r-g>75"],
    ["k", "dark",   [86, 60, 53],   "(mean<120)&(r-g<45)"]
  ],
  "m_per_px": {"front": 0.0036364, "left": 0.0036232},
  "camera": {
    "D": 4.3, "HC": 1.26,                    // null D = orthographic
    "views": {"front": {"cx": 313.5, "ground_row": 555.5}, "left": {"cx": 314.0, "ground_row": 560.5}}
  }
}
```
(JSON has no comments: drop them.) Only views listed in `camera.views` get checker cameras; `top` is usually for
looking only. Rules are numpy expressions over `r g b mean mx mn`, applied in palette order (later wins).
Material names are what build scripts pass to the primitives (`'cream'`); `mat()` creates `M_<name>`.

Files the scripts write into WD: `ref.npy`, `REF_<view>.png`, `render_<view>.png/.npy`, `state.json`
(root scale for cm), `chk_<name>.json` (`cmp.py --save`), `overlay.png`, `compare.png`, `final_<view>.png`.

## lod.json (all optional; defaults = the 20k profile in bh.py)

```json
{
  "sph": [24, 12],                 // default UV sphere segments x rings
  "cyl_verts": 32,                 // default cylinder verts
  "bev_seg_max": 2,                // cap for every bevel (primitive bevels and Bevel modifiers in finalize())
  "sph_ovr": {"Eye": [24, 12], "Hat": [20, 10], "BowSide": [16, 8]},   // name prefix -> seg, rings
  "cyl_ovr": {"PadDot": 16},       // name prefix -> verts
  "bev_cap": {"Torso": 3},         // name prefix -> bevel segment cap (longest prefix wins)
  "cuts": {"Head": 5}, "rseg": {"Head": 4},   // rhead overrides by exact name
  "grid": {"skirt": [48, 8]}       // free-form, read by your own step scripts: LOD['grid'].get('skirt', [48, 8])
}
```
Explicit `seg=` / `verts=` in a step script are used as given (bevel segments are still capped); prefer leaving
them out so `lod.json` controls resolution in one place.

## plan.json (budget.py)

A list of `{"name", "group", "type", <type params>, "mirror", "count"}` - see `budget.py` for the types. Keep it in
step with the build: when a step is done, replace estimated rows with `{"type": "fixed", "tris": measured}`.
