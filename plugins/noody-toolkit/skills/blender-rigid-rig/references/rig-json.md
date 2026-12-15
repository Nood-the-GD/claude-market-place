# rig.json

| Field | Meaning |
|---|---|
| `rig_name`, `mesh_name` | Names of the armature and the joined mesh. Must not exist yet |
| `root` | Optional. Only parts under this object are used; leave out to use all scene geometry |
| `remove` | Empties to delete after the parts are baked |
| `ignore` | Geometry to leave alone (floor, reference planes) |
| `bones` | Parents before children. Metres, world space |
| `sweeps`, `poses` | Tests, see below |

A bone: `{"name", "parent", "head": [x,y,z], "tail": [x,y,z], "roll_z": "Z" or "-Y", "parts": [...]}`.
- `head` is the joint the part turns around. `tail` only sets length and direction; put it on the child's head.
- A name ending in `.` is sided: write the left (+X) one, and `.L` / `.R` are made, splitting its parts at x=0.
- `roll_z` is where the bone's Z axis points: `-Y` for upright bones, `Z` for arms and feet.
- A bone without parts (the root) is made non-deforming.

## Placing joints
Use the `audit` boxes; for pairs, the left half.

| Joint | Where |
|---|---|
| Root | 0,0,0 on the floor between the feet |
| Hips | inside the pelvis/skirt, a little below the waist |
| Spine, neck, head | centre of the gap or overlap between the two parts |
| Shoulder (clavicle) | inner edge of the shoulder pad |
| Upper arm | centre of the shoulder pad, so the arm turns inside the ball |
| Elbow, wrist, fingers | where the next part starts, at the centre of the limb's height and depth |
| Upper leg | near the top of the leg tube, hidden under clothes |
| Knee | just above the top of the shin/boot part |
| Ankle | top of the shoe |

Pivot on the centre line of the limb, not on the box centre of a part with one-sided details.

Bones Unity Humanoid needs (15): hips, spine, head, and left/right upper arm, lower arm, hand, upper leg, lower leg,
foot. Neck, shoulders and fingers are optional. Extras such as a hat are allowed; Humanoid clips don't move them.

Fingers modelled as separate straight blocks: one bone for all four plus a thumb is enough; they fold, not curl.

## Tests
Sweep: `{"name", "bone", "axis": "X", "toward": "-Y", "movers": [bones], "against": [bones], "to": 60}`.
Pose: `"walk": [["UpperLeg.L", "X", 25, "-Y"], ...]`, rows of bone, axis, degrees, toward.
`toward` is the world direction the bone's tail moves. Facing -Y: leg forward = X / `-Y`, knee bend = X / `Y`,
arm down = Y / `-Z`. Use full names with `.L` / `.R` here. Sweep both arms: a bow or tool on one side changes the limit.
