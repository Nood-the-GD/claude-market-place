---
name: sprite-sheet-slice
description: Use when a sprite sheet / UI atlas PNG in a Unity project is sliced badly by Unity's automatic Sprite Editor slicing (junk tiny sprites, huge boxes swallowing neighbours, multi-part items split apart, a watermark cut as a sprite, generic names like sheet_0, sheet_1). Diagnoses the alpha channel, cleans leftover background noise, groups nearby parts into one sprite, writes named rects into the importer through unity-editor-mcp, and verifies from the saved .meta. Trigger on "the sheet is cut messy", "fix sprite slicing", "re-slice this atlas", "auto slice is wrong".
---

# Sprite sheet slice fix

Unity's *Automatic* slice treats **every pixel with alpha > 0** as content. AI-generated or background-removed sheets
almost always carry faint leftover noise, soft halos and watermarks, so auto-slice produces junk.
This skill replaces it with a clean, grouped, named slice set.

Scripts live in `scripts/` under this skill's base directory (call them by full path; S below = that dir).
Requires `python3` and, for the apply step, a connected Unity Editor through `unity-editor-mcp`.
Work files go in the session scratchpad (`$SP`).

## 0. Setup (once per session)
```sh
python3 -m venv $SP/venv && $SP/venv/bin/pip install -q pillow numpy scipy
```
Run every script as `$SP/venv/bin/python -I S/<script>.py ...`.

## 1. Look and diagnose
- `Read` the PNG to see it. Read the `.meta`: count sprites, note odd rects (tiny 6×12 pieces, boxes far bigger than any item).
- `grep -rl <guid> Assets` (cs/asset/unity/prefab/uss/uxml) to see whether anything references the current sprites.
  If something does, renaming changes sub-asset IDs → warn the user before re-slicing (references will break).
- `analyze.py <png> $SP/alpha.png` and `Read` the mask. Typical causes:
  | Symptom in analysis | Cause |
  |---|---|
  | thousands of components at thr 1, few at thr 10 | faint background noise (alpha 1–15) |
  | red-only blob with no white core | semi-transparent watermark (e.g. AI sparkle ✦) |
  | red ring around every item | soft drop shadow / halo — keep it, it's part of the art |
  | one item = several white islands | multi-part art (clock hands, chains, dashed outline, icon+bar) |
  | `hasAlpha` no / all 255 | opaque background — needs background removal first (not covered; ask) |

## 2. Clean + compute rects
```sh
slice.py <png> $SP/clean.png $SP/rects.json $SP/preview.png [group_px=3] [noise_alpha=16] [min_core=60] [pad=1]
```
`Read` `preview.png` (numbered magenta boxes). Tune and re-run until every box = exactly one item:
- two items in one box → lower `group_px` (e.g. 5 merged buttons 6px apart where 3 did not).
- one item split in several boxes → raise `group_px`.
- real small item deleted (a dot, a pin) → lower `min_core`.
- noise still boxed → raise `noise_alpha`.
Try several values in one script (e.g. 2,3,4) and compare counts + previews.
If a single pair can't be fixed by parameters, edit `rects.json` by hand (split/merge entries) rather than over-tuning.

## 3. Name the sprites
Write `$SP/names.txt`: one snake_case name per line in **preview index order**, by type prefix:
`btn_`, `icon_`, `panel_`, `bar_`, `card_`, `sign_`, `clock_` … (e.g. `btn_pause`, `icon_coin`, `panel_dark_tall`).
Rects are sorted in 40px row bands then x — read indices off the preview, don't assume visual rows.
The generator asserts count match and no duplicates. Prefix (default `ui_`) is added automatically.

## 4. Apply
1. Back up: `mkdir -p $SP/backup && cp <png> <png>.meta $SP/backup/` — always, before overwriting.
2. `cp $SP/clean.png <png>` (cleaned pixels; keeps original size so rects stay valid).
3. `gen_apply_cs.py <asset path> $SP/rects.json $SP/names.txt $SP/apply.cs`
4. Run via `tools['mcp__unity-editor-mcp__eval_file']({file: '$SP/apply.cs', timeout: 120})`.
   Note: the eval wraps code in a method — **no `using` lines**, fully-qualify Unity types (the generator already does).
   `TextureImporter.spritesheet` is obsolete-but-working; fine for this.

## 5. Verify
- Eval returns `sprites: N`; N must equal the rect count.
- `contact_sheet.py <png> <png>.meta $SP/sheet.png` and `Read` it: every cell shows one whole item with the right name.
- Report: before/after counts, causes found, backup path (full absolute path).

## 6. Follow-ups to offer (don't do unasked)
- Compression: pixel art should be `TextureImporterCompression.Uncompressed` (Compressed bands colours); filter Point.
- 9-slice borders (`SpriteMetaData.border`) for stretchable panels/buttons used in UI Toolkit.
- Follow the project's own rules about art assets and builds.

## Restore
`cp $SP/backup/<name>.png $SP/backup/<name>.png.meta <dir>/` then reimport (`AssetDatabase.ImportAsset`).
