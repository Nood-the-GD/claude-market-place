---
name: ui-mockup-implement
description: Use when the user gives a UI picture (mockup, design, concept art, screenshot of the layout they want) and wants it built in this Unity game so it looks like the picture - "implement this UI", "make the layout like this image", "match this mockup", "pixel perfect", "build this HUD". Builds it piece by piece; for each piece it first looks for suitable art already in the project, then slices it from imported sheets, cuts it from the mockup, or draws it; implements the piece (UI Toolkit or world sprites); captures the game and measures it against the picture until the piece is within tolerance (default 2px).
---

# Implement a UI mockup, piece by piece, measured

The user gives a picture; you deliver the same UI in the game, proven by numbers. The loop for every piece is:
**find art -> implement -> capture -> measure -> fix**, until the piece is within tolerance; then the next piece.
Never call a piece done from looking at it: measure both images with the same probe.

Files in this skill:
- `scripts/` (Python 3 + Pillow + numpy): `setup_ref.py`, `grid.py`, `find_art.py`, `match.py`, `palette.py`,
  `cut_from_mockup.py`, `draw_kit.py`, `decode.py`, `probe.py`, `ink.py`, `cmp.py`. Each prints its usage when run
  without arguments.
- `references/unity-snippets.md` - eval code: import settings, slicing sheets + borders + fileIDs, element bounds,
  world-to-screen, rebuilding baked world pieces, text tricks.
- `references/project-notes.md` - this project: file locations, panel scale, the exact capture loop, save backup,
  lessons from the first run. **Read it before the first capture.**
- `examples/draw_example.py` - a full drawing script from the first run.
- `examples/top-left-hud.spec.json` - the probe spec of the first run (top-left HUD only, wood style): copy its shape.
- `examples/navy-hud.spec.json` - the full-screen navy HUD spec (11 pieces: corner, nav, signs, calendar, top bar,
  STOCK panel, to-do note, AC tab, basement button, tooltip). It is the regression check for the current HUD.
The skill is for any mockup, whole screens included: every piece goes through the same loop.

Tooling setup (once per session, in the scratchpad):
`python3 -m venv $SCRATCH/venv && $SCRATCH/venv/bin/pip install -q pillow numpy` and run scripts with
`$SCRATCH/venv/bin/python -I <skill>/scripts/<script>.py`. Keep captures, crops and specs in `$SCRATCH/cmp/`.

## 0. Set up the reference

1. Find the game screen inside the mockup: mockups often have a frame or margin. `grid.py` on the corners shows
   where the screen starts. Note its rect.
2. `setup_ref.py mockup.png $SCRATCH/cmp/ref.png --screen x,y,w,h --size WxH` - pick the capture size equal to the
   screen rect when you can (1:1: art can be cut from it, no resampling). It prints the factors:
   **UI px = (mockup px - origin) x (panel width / screen width)**; with a 1280-wide screen and a 1920 panel that is
   x1.5. Every number you measure converts with this one factor.
3. Back up the save and learn the capture loop (`references/project-notes.md`), then take one capture of the current
   game in the mockup's state, so you know what is already there.

## 1. Analyse and list the pieces

Look at the picture zoomed (`grid.py`) and write a table for the user: piece, its box in reference px, what it shows
(static art / live text / button states), layer (UI Toolkit HUD or world sprite), and where its art will come from.
Order: back to front and big to small (a plank before the buttons on it); pieces that position others first.
Ask the user only what changes the build (HUD vs world, what live text goes in a slot, which state is "pressed",
what is out of scope); give a recommendation with each question and proceed on it if they don't answer.

## 2. Find the art for a piece - in this order

1. **Already in the project.** Run
   `find_art.py ref.png x0,y0,x1,y1 Assets/_Project/Art Assets/_Project/UI --top 12 --sheet $SCRATCH/cmp/cand.png`
   and look at the contact sheet. Also grep the USS for classes that already draw a similar frame
   (`grep -rn "background-image" Assets/_Project/UI/USS`). A 9-slice frame or a tileable strip can be right even with
   a poor stretched score: check the corners and the material, not the score.
2. **In a sheet the user imported but not sliced yet.** Find the object in the sheet (`grid.py` on the sheet), slice it
   and set its border (`references/unity-snippets.md`). Learn the sheet's scale vs the mockup with `match.py` (sheets
   drawn at mockup scale need `-unity-slice-scale` = the UI factor, e.g. 1.5px).
   Compare it with the mockup in detail: a sheet may hold the right object in a different style (brackets, colour).
3. **Cut it from the mockup** when the piece is static art in the user's own mockup and nothing in the project
   matches: `cut_from_mockup.py` with [left cap | a text-free middle strip | right cap] (rows too for 9-slice),
   `--clear` the background, `--blank` stray neighbour pixels. Check the result zoomed on magenta. Cut from a 1:1 image only.
4. **Draw it.** Take the palette from a neighbour of the same material (`palette.py`), measure the art pixel size of
   the neighbouring art, draw at that size with `draw_kit.py` and upscale with NEAREST. Draw stretchable pieces as
   caps + one middle column. Make variants (selected/pressed) by recolouring existing art (`draw_kit.recolour`).

Put new art in its own folder (`Art/Imported/<sheet>-extra/`), never over user art (`Art/Skin`). Import as Sprite,
Point filter, no mipmaps, uncompressed, border set (snippet). Record GUID + fileID for USS.

## 3. Implement the piece

- **UI Toolkit:** put the rules in a dedicated USS imported last in `app.uss`; edit UXML for structure. Convert
  every measured px with the UI factor. Prefer `position: absolute` with left/top/width/height for decorative
  pieces; keep flow layout for lists (nav buttons) and set margins from measured pitch. Use 9-slice
  (`-unity-slice-scale`) so frames keep drawn thickness at any size. Decorative overlays get `picking-mode="Ignore"`.
- **World sprites:** constants in the layout class (design units), build in the shared build method, rebuild the baked
  scene piece (snippet). Find `screen = design x k + offset` from two measured features, then convert targets.
- **Live text:** set font asset, size, letter-spacing and weight to hit the reference **ink box** (cap height and
  width). Before changing Unity, compare fonts offline: render the string with PIL at the reference cap height and
  check width; for condensed lettering squeeze horizontally rather than crushing letter-spacing.
- Wire states in code only where the mockup shows behaviour (pressed speed button, red "Paused", over-capacity text);
  keep the old fallback working when art is missing.

## 4. Capture

Follow `references/project-notes.md`: restore save -> play -> same state as the mockup -> freeze time -> `game_view`
at the reference size -> `decode.py`. USS edits only need a Refresh in play mode; C# needs stop/recompile/restart.
Look at the capture once before measuring: a moved camera, a different time of day or a walking customer ruins probes.

## 5. Measure (numbers, not eyes)

- **Edges:** write probes for the piece in a spec JSON and run `probe.py ref.png game.png spec.json --only "<piece>"`.
  Probe on plain backgrounds (sky, flat panel), at 2-3 positions per edge (rounded corners differ from straight edges).
  Probe outer edges, inner frame edges, pitch of repeated items (buttons, cards) and ropes/lines.
- **Text and icons:** `ink.py` with the same tight regions on both images; if game strokes are lighter, compare at
  `--thr 120` too. Fix size first (height), then spacing (width), then weight (darkness).
- **Placement of art:** `match.py` gives exact position/scale of a sprite inside the reference.
- **Look at the difference:** `cmp.py ref.png game.png x0 y0 x1 y1 4 out.png` (REF | GAME | DIFF, grid) to see what a
  number means, and catch what probes don't cover (wrong art style, missing screws, colour).
- Convert each diff back to UI px / design units, change the value, capture, measure again. Change one thing at a time
  when two fixes could interact.

A piece is done when every probe is within tolerance and the zoomed comparison shows the same art. Keep its probes in
the spec: run the **whole** spec after every later piece, because fixing one piece can move another.

## 6. Report

Give the user a table: piece | worst diff (px) | notes; list what still differs and why (out of scope, live content
such as clock time, art the user should provide), the art you cut or drew and where it is, files changed, art made
unused, and anything left undone. Don't commit unless asked.

## Pitfalls

- Probes polluted by neighbouring art (a paper curl, an icon, a customer) give large false diffs: tighten the region and
  check with `cmp.py` before "fixing" a correct piece.
- Same probe, same threshold, same state on both images - otherwise the numbers mean nothing.
- Text that looks right but measures thin: the reference is usually heavier (Bold + outline) than you'd guess.
- Authored UXML text vs localization bindings, pause reasons, and other project traps: `references/project-notes.md`.
- Baked world objects don't change when build code changes: rebuild and save the scene in edit mode.
- Never regenerate user art, never full-regenerate tuned config, no builds unless asked (project memory rules).
