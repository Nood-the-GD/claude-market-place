---
name: blender-rigid-rig
description: Use when the user wants bones / a skeleton / an armature on a model in Blender that is made of separate hard parts (robot, toy, mascot, armoured or blocky character) through the Blender MCP - "rig this model", "add bones", "how do I rig this", "make it animatable", "make it work with Mixamo / Unity Humanoid", "export the rigged model to Unity". Measures the parts, places the joints, weights each part 100% to one bone, joins to one skinned mesh in a separate _rigged copy, tests every joint and how far limbs move before clipping, and exports a clean FBX. Also for Unity problems after such an export (cameras in the FBX, extra root, pivot shown mid-body). Not for one continuous organic mesh, which needs blended weights.
---

# Rig a hard-part model: one part, one bone

Each separate part gets weight 1.0 on one bone, so nothing bends or warps. Automatic Weights is wrong here: it
blends weights across neighbouring parts.

**Check that it fits first.** Parts that overlap at the joints: use this. One continuous skin over the elbows and
knees: stop and tell the user it needs blended weights, which these scripts don't do or test.

Files (`SKILL` = this folder):
- `scripts/rig.py` - `audit`, `save_copy`, `build`, `verify`, `sweep`, `pose`, `finish`, `export_fbx`.
- `references/rig-json.md` - the spec format and how to place each joint. Read before step 2.
- `references/unity.md` - FBX import, Humanoid, Mixamo, and the root/pivot questions. Read before exporting.
- `examples/chefbot/rig.json` - a complete spec (48 parts, 24 bones) to copy the shape of.

Every Blender call starts with (the MCP namespace does not persist):
```python
SKILL="/abs/skill/dir/"; exec(open(SKILL+"scripts/rig.py").read()); spec=load("/abs/work/rig.json")
```

## 1. Analyse (changes nothing)
Run `audit()` and `look` from front, right, back and three-quarter. Settle:
- **Facing and pose.** The scripts assume the model faces -Y, is centred on x=0, and +X is its left. A T-pose suits
  Humanoid best.
- **Feet at z=0 and centred.** The rig's origin becomes the root in the game. If `audit` says otherwise, have it
  moved before measuring joints; re-run `audit` whenever the user moves something, never reuse old numbers.
- **Mirrored pairs.** Parts marked `PAIR` hold both sides in one mesh; they go on a sided bone (`"LowerArm."`).
- **Blockers** under `NOTES`: mirrored scale, shape keys, an existing rig.
- **Where the file is.** Warn the user if it sits in a temp folder or has unsaved changes.

If the user asked how to rig it, answer with the bone table, the steps and the expected limits, then ask before
building. If they asked for the rig, go on.

## 2. Write the spec
Write `rig.json` in your work directory: bones, pivots, parts, plus `sweeps` and `poses` for the tests. Every part
must be on exactly one bone; `build` refuses otherwise.

## 3. Build in a copy
`save_copy()` makes `<name>_rigged.blend` and continues there. It never overwrites; if the file exists, ask.
Then `build(spec)`. The triangle count must not change. Look at the result next to the original (shading too).

## 4. Test
- `verify(spec)` must print `VERIFY OK`: each bone moves exactly its own parts, with no stretch.
- `sweep(spec)` gives the angle where each limb starts cutting into clothes or body. Give `toward` (a direction in
  the world) for every movement: with a bare sign it is easy to test backward while believing it is forward.
- `pose(spec, name)` then `look`, for at least a walk and an arm pose. The sweep counts intersecting faces, some of
  them hidden inside the model, so confirm the limits by eye.

## 5. Finish
`finish(spec)` returns to the rest pose and saves the copy. Tell the user: the file, bone count, what was tested, the
movement limits, and what isn't there (IK controls, animation, Unity test). Export only when asked:
`export_fbx(spec, path)`, then follow `references/unity.md`.
