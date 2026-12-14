# Lessons from the first run (chef robot)

Blender / MCP
- The `execute_blender_code` namespace does not persist: start every call with `WD=...; SKILL=...; exec(bh.py)`.
- `rebuild()` runs step scripts in their own namespace; a step script that sets `a = ...` would otherwise
  overwrite the caller's variables (it did: a snapshot became a float).
- After moving or scaling the root, call `bpy.context.view_layer.update()` before reading `matrix_world`
  (`fit_height` / `setup_cams` do); otherwise cameras are placed from the old transform and every check fails.
- A Mirror modifier on a rotated object mirrors along the object's own axis: `mirror()` bakes the transform first.
- Name matching: delete parts by exact name. A prefix delete of `Cuff` also removed `CuffPatchF/S` from a later step.
- Material colour lives on the Principled node; the flat checker renders read `diffuse_color`. Keep the viewport
  colour equal to the palette even after you tune the final colours, or the classifier loses that part.
- Checker renders must reset colour management (Standard, exposure 0, look None): after `studio()` set exposure
  -1.1, every yellow part classified as something else and "went MISSING". `render_view` handles this.
- AgX (Blender 4 default) desaturates toy colours: use Standard + a negative exposure for the final look.
- Cameras: `lens = D*36/(W*s)` with horizontal sensor fit; `shift_x = (W/2 - cx)/W`,
  `shift_y = (horizon_row - H/2)/W` (signs matter: wrong signs put the horizon 120 px off).
- Background Blender (`Blender -b --factory-startup --python run.py`) runs the whole pipeline, Workbench renders
  included, without touching the user's open scene: use it to test scripts.

Matching
- Fit the camera (HC, D) on the first part. The first eye-height guess was off by 0.5 m and cost a full step.
- Tight check windows: a window that catches a neighbour of the same colour reports the neighbour's edge
  (cuff vs hand, bow vs skirt). Judge only edges that are free (edges = "LR" for a part whose top meets another).
- Use a soft shape where the reference is soft: a cylinder forearm could not match; a chunky rounded box did.
  A thin plate could not give the side-view depth of a shirt front; a ~7 cm block did.
- Profiles beat boxes for curved parts: a superellipse skirt front (exponent 2/1.6) let the apron wrap 10 cm in the
  side view while staying +-0.19 m wide in the front view; a convex face (`rhead c=1.7`) makes the eye visible from
  the side as in the reference.
- Wedges instead of tilts: tilting a whole hat moved its top 2 cm; a band with separate top/bottom slopes did not.
- Stop chasing a 1-3 cm error once the other view proves it impossible; report it.

Triangles
- Spheres were 55% of the first 77k build (48x24 = 2,208 tris each). 24x12 (528) is invisible at game distance;
  silhouette error at 24 segments is ~1-2 mm. Eyes needed 24x12 (16x8 made one eye 1 px narrow).
- Bevel segments multiply everything: cylinder rims at 5 segments were 1,148 tris per part; 2 segments is enough for
  small parts.
- Before changing resolution, prove the scripts rebuild the scene exactly (`snapshot` before/after, empty diff).
- Change one category at a time and run all checks after each; save `--save base` first.
- `cull.py` removed 10-20% (2.3k of 23.5k) - buried hat core, sphere halves inside bodies, ear caps in rings.
  It applies modifiers: save a copy first.
- The budget formulas in `budget.py` reproduced the measured chef total within 4 triangles (21,136 vs 21,132)
  once the head was entered as measured.
