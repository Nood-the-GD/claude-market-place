# Example: chef robot (first run)

Reference: a 1312x1199 AI-rendered turnaround sheet (FRONT, BACK, LEFT, TOP; cream/red/yellow toy robot with chef
hat, headphone ears, bow tie, vest, apron skirt, T-pose arms, red shoes). Model height 2.0 m, tolerance 1 cm.
Set `image` in `ref.json` to the sheet's path before use.

| file | what |
|---|---|
| `ref.json` | panels, label exclusion, palette with shading rules, scale, camera D 4.3 m / eye height 1.26 m |
| `lod.json` | the 20k resolution profile used |
| `lod_5k.json`, `plan_5k.json` | the low-poly profile: 5,160 before cull, 4,634 after, 60/71 checks |
| `plan.json` | budget plan (`budget.py`: 21,136 before cull, ~18k after; measured 21,132 -> 17,330) |
| `s1_head.py` | head (`rhead` with convex face), face plate, eyes, smile curve, ear rings + caps |
| `s2_hat.py` | wedge hat band, core + 6 puffs + top puff, all under a `Hat` empty |
| `s3_body.py` | neck, vest, shirt-front block, collar, name tag, bow tie, belt, shoulder pads + dots |
| `s4_skirt.py` | superellipse skirt shell, curved apron + pocket (solidify), strap tab, side bow |
| `s5_arms.py` | upper arm, chunky forearm + button, cuff, palm, 4 fingers, thumb |
| `s6_legs.py` | legs, ankle cuffs + yellow patches, half-dome shoes (the soles were removed by the user) |
| `parts_*.json` | 71 check windows (front + left views) |

Run all steps: `rebuild(['s1_head.py','s2_hat.py','s3_body.py','s4_skirt.py','s5_arms.py','s6_legs.py'])`, then
`check()` and `cmp.py WD parts_*.json`.

Result: 62/71 checks within 1 cm. The 9 others are reference conflicts between the front and left views
(ear ring/cap 1.1-1.5 cm, eye seen from the side 4.9 cm, forearm button 11 cm, wrist cuff side 3 cm, ankle patch side
7.9 cm); the front view was kept. Triangles: 77,356 in the first full-resolution build, 17,330 with this profile
after `cull.py`.
