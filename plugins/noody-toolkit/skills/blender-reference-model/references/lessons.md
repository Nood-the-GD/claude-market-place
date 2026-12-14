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

Low-poly (5k version of the chef robot: 4,634 triangles, 60/71 checks)
- Profile: spheres 12x6 (10x6 hat puffs, 8x4 small bow blobs), cylinders 12 sides, bevels 1 segment (2 on the torso
  and forearm), no bevel on tiny parts, head rhead cuts 1 / seg 2, skirt grid 16x3, smile tube curve_res 0 with 7
  points: `examples/chefbot/lod_5k.json`.
- Set `area_fix: true`: an n-gon inscribed in the true circle shrinks every silhouette (12 sides: -3.4% at the flat
  sides); area_fix grows the radius so the polygon keeps the circle's area.
- With 12 sides the side edges meet at exactly 30 deg, so a Bevel modifier at the default 30 deg limit chamfered
  every side edge and ate the silhouette (1.4 cm on the cuffs); `cyl()` now raises the limit above 360/n.
- One-segment bevels on blocks expose what is behind them (more belt under the torso, more upper arm next to the
  forearm): keep 2 segments on blocks whose edges border a visible part. Bevel caps match by longest name prefix,
  so a cap for `Forearm` also hits `ForearmButton` unless that has its own entry.
- budget.py badly underestimates rhead at low cuts (432 measured vs 300 planned at cuts 1 / seg 2; 972 at cuts 2):
  measure the head right after its step.
- Expect a few checks to move by one pixel (0.4 cm): three borderline edges (neck top, bow tie top in the side view,
  head top-front corner in the side view) went from 0.7 to 1.1 cm and no head setting fixed them. Report them as
  low-poly facet errors.
- The cull gives back less on a low-poly build (5,160 -> 4,634, -10%): plan with `--cull 0.1`.
