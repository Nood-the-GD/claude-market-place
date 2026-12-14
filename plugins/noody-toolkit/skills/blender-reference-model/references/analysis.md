# Analysing a reference sheet

## Axes (fixed by bh.py)

The model faces **-Y**, up is +Z, **+X is the model's left** - in the FRONT view +X appears on the image's right.
Views and their cameras (`bh.VIEW_DIR`): `front` camera at -Y, `back` at +Y, `left` at +X (looking -X, the face is
on the image's left), `right` at -X. A sheet's "LEFT" panel normally shows the model's left side = camera at +X;
check by where the face points. Build one side (usually -X) and `mirror()` it.

## Panels and labels

Open the sheet with `look(image=path)` and read the panel boxes off it (panel borders, gutters). Panel boxes are
sheet pixels `[x0, x1, y0, y1]`; everything else in `ref.json` is panel-local. Put view labels ("FRONT") in
`exclude`, and keep `border` (default 4 px) to drop the frame line. `measure.py WD overview` must then give a clean
bbox per view: if a bbox reaches the panel edge, a label or frame is leaking in.

## Palette and rules

Flat checker renders use exact palette colours, so the work is in classifying the reference, which is shaded:
- Background: pixels with saturation <= `bg.sat` and brightness >= `bg.bright` (white/grey sheets). Raise `bright`
  if light parts vanish; lower it if the floor shadow counts as model.
- Start with nearest-colour classification. When shading breaks it (cream in shadow reads as dark grey, red
  highlights read as cream), switch to `"default": "<lightest key>"` plus `rule` expressions per colour, using
  `r, g, b, mean, mx, mn` (numpy arrays). The chef robot's rules: red `r-g>75`, yellow `(g-b>85)&(r-g<75)&(g>140)`,
  dark `(mean<120)&(r-g<45)`; everything else in the mask is cream.
- Check with `measure.py WD dump VIEW x0 x1 y0 y1 2` on a few parts: the ASCII map must show clean shapes.
Two materials may share a key (dark grey and black both `k`) when the classifier can't tell them apart.

## Scale

`m_per_px[view] = height_m / object height in px` (from `overview`). Front and side usually differ by 0.1-0.5%
(perspective and feet); use each view's own value. 1 cm at 2 m / 550 px is about 2.75 px - the tolerance is a few
pixels, so every px matters.

## Perspective (fit it before building)

Signs that the sheet is a perspective render: parts nearer the camera look bigger (feet/hands in the side view);
the top of a box head is visible in the front view; the side view's ground row differs from the front's.
Fit two numbers, shared by all views:
- **HC, eye height.** Horizontal edges at eye height show no top or bottom face. Features at the same height (ears
  and eyes, a belt) sit on the same row in front and side views only if the guess is right; parts above the eye show
  their bottom faces, parts below show their tops. The chef robot sheet was taken from eye level (HC 1.26 m of
  2.0 m); a first guess at the model's middle (0.755) was wrong and put every near part off by centimetres.
- **D, distance from the axis.** The ratio between near and far copies of the same size (left vs right ear in the
  side view, front vs back edge of a box) is (D + d_far) / (D - d_near). The chef robot: D = 4.3 m (lens ~68 mm).
- **cx** = column of the centre axis in each view (midpoint of a symmetric part, e.g. the head in the front view),
  **ground_row** = row of the floor contact under the centre plane (bottom of the feet for a part at depth 0).
Then `check()` on a first rough part (the head box) and confirm its four edges land within ~1 px in both views
before building anything else. Use `D: null` for orthographic sheets.

## Pixels -> metres

Front/back: `X = (col - cx) * s * f`, `Z = HC + (horizon - row) * s * f`, `horizon = ground_row - HC / s`,
`f = (D + depth) / D`, where `depth` = how far the part's silhouette edge is behind the X-Z centre plane (negative
when in front). Side views: the same with `Y` for `X` and depth measured along X toward the camera (f = (D - x)/D
for the left view). `measure.py WD box ...` prints the depth-0 version; correct by `f` once you know the depth from
the other view. Iterate: build with first estimates, then let `cmp.py` tell you which edge is off by how much.

## When the views disagree

AI-generated or hand-painted sheets are not consistent across views: the same ear can be 1-3 cm higher in the side
view than the front view allows, a button can sit on the top in one view and the front in another, a near-camera
part can look larger than any 3D shape explains. When a check cannot pass without breaking a passing check in
another view, prove it with numbers (the two views' measurements of the same edge in metres), keep the
authoritative view (front, unless the user says otherwise), and list it in the final report. On the chef robot
9 of 73 checks were such conflicts (ears 1.1-1.5 cm, eye side width 4.9 cm, forearm button 11 cm, wrist cuff side
3 cm, ankle patch side 7.9 cm).
