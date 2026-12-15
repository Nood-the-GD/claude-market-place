# Unity: import, Humanoid, Mixamo

## Export
`export_fbx` exports the selected rig and mesh only. By hand in File > Export > FBX: Selected Objects on, Object
Types Armature + Mesh, Apply Scalings FBX All, -Z Forward / Y Up, Apply Transform off (it can break rigs), Add Leaf
Bones off, Bake Animation off unless there are actions. Blender exports cameras and lights unless told not to.

## Import
- The top object is named after the FBX file. Blender writes the mesh beside the armature, not under it, so expect
  `<file>` > `<mesh>` and `<rig>` > `Root` > `Hips`. That top object is the root to move; it sits at the .blend origin.
- Children showing -90 X rotation are normal for a Blender FBX. Bake Axis Conversion (Model tab) should remove it;
  set it before building prefabs on the model.
- Rig tab: Humanoid, Create From This Model, Apply, then Configure and check the mapping.

## "The root is in the middle of the body"
Check before changing the model:
1. Blender: armature origin and lowest vertex both at z=0?
2. Unity: compare the root's Y with the lowest *baked* vertex (`SkinnedMeshRenderer.BakeMesh`). Renderer bounds are
   padded and can reach below the feet.
3. If both agree, the Scene view is in **Center** mode, which draws the handle mid-body. Switch to **Pivot** (key Z,
   `Tools.pivotMode = PivotMode.Pivot`). It affects only the editor.
If the origin really is off, move the mesh and bones in Blender so the feet are at z=0, and export again.

## Mixamo clips
They work through Humanoid retargeting, not directly on this skeleton. Download on a Mixamo character (Y Bot),
FBX for Unity, Without Skin, In Place if code moves the character; set each clip to Humanoid too. Don't send the model
through Mixamo's auto-rigger: it replaces this rig, probably with blended weights.

Expect on chunky characters:
- Arms are driven into the body or skirt. Reduce Arm Down-Up in the avatar's Muscles & Settings, using the `sweep`
  limits.
- Short legs slide: match the movement speed, try Foot IK.
- Sitting, kicks and wide steps clip through skirts unless the skirt gets its own bones.
- One bone for four fingers loses detailed finger motion.

Say what was tested and what is only expected.
