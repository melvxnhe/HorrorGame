# c6cafe result: the café before the last bake (night critics)

Branch `fr/c6cafe`, decisions FR-641 .. FR-645 (FR-646 not used). Findings C6B-1, C6B-2, C6B-3, C6B-5 and `in_yard`.
**State**: done. `cafe_build.py` ends with 0 (clearance OK, faces OK), all 12 assemblies compile (no C# changed), `check_docs.py` 0 FAIL. **Not run: Unity** (no assembly, no bake, no picture out of the game). All brightness values below are calculated.

| Point | Cause | Change | Proof |
|---|---|---|---|
| C6B-1 black door to the staff room (FR-641) | confirmed: one leaf, one probe, 58 % of its light from the dark staff room | `Cafe_Door_Plain` (only this door uses it, the WC has its own kit) is two halves, `Side_In` a child of the other, as the back door; `probeSides` 0.2; probe columns at x 4.56 and 4.96; steel stops 24 mm wide on the corridor side, 8 mm clear of the lever | leaf about 5/16/6 of 255 beside a wall of 9/28/11 (before 2/2/1; wanted 5/13/6). Blender, camera of `in_corridor`: shut, it closes flush with the stops; half open, both halves and both levers turn together. The outer size is the same to 0.1 mm, so the box collider is too |
| the pale strip at its edge | it is the side of the opening, as the critic says, but its light is that of the **frame of the vestibule**: 3 texels beside it on the light page, 2.0 in the coarse bake | hidden by the stop; and the gap (below) | position on the page: lit neighbour over the lower 40 % of the strip, which is where the picture shows it |
| C6B-2 aisle behind the bar (FR-642) | confirmed | six probes at (1.25, 2.05 .. 9.3, 0.5) | hand at the bar: before, up to 100 % of its light from more than 2.5 m away; now under 30 % at all five places |
| C6B-3 exit sign (FR-643) | confirmed | `IW_Cafe_SignsAlways_Night`, emission 0.55, **with** the emission picture; holds for the open night café too (0.55 x 2.0 is a little under the evening's 1.0 x 1.3) | by calculation; registry differs by this one entry only |
| C6B-5 glowing sugar pot (FR-644) | the cause is another one: the pots **have** one strip each since FR-588. On the page the pot of the dark booth lies beside the pots on the window counter, which stand in the street lamp: 3 texels from edge to edge, 2.0 in the coarse bake, the rule of FR-613 is 2.5. The full bake of round 1 had it too, weaker (22/18/12 beside 3/2/2) | gap between all charts of the café 2 -> 3 texels (4 from edge to edge, 2.7 in a coarse bake) | neighbours listed before and after (`scratch/c6cafe/c6pot.py`) |
| `in_yard` (FR-645) | - | `BACK_LAMP_SHUT` 0.26 -> 0.38, about 1.5 times as bright in the picture | the night walks pass 29 m (walk2) and 203 m (walk) from the lamp, which reaches 4 m: their means do not move |

**New checks**, all fail on the old state: `cafe_faces.py` tests both faces of the staff-room and the back door and five places of a hand at the bar; `cafe_build.py` stops at a lit picture above 0.7 without a night state; `cafe_lightmap.py` stops at a gap below 2.5 texels in the coarse bake.
**Cost**: 3 boxes of triangles, 1 draw (second half of the door), light pages 779k -> 956k texels per bake (about 0.5 MB per state). Light probes of the café 210 -> 222: with the last count of the night town, 14,037, that is 14,049 before the new street lamps (limit 14,500). The budget line of `IwWorldBuilder` counts its own probes only, not the café's group.
**Unchanged**: 36 interactables, 57 props, 91 lights, all ids, places, prompts and sounds; the 210 old probes. The way through the staff-room door is 0.80 m instead of 0.85 (player 0.60).

**Why the door is not in the bake** (the back door is): baked shut, the light of the staff room's switch lamp would stay out of the corridor for good, also when the player opens the door.

`restore_cafe_ids.py --check` in this tree: evening 284 of 284, stations and trains PASS; night 0 of 246 and day 0 of 96 FAIL, as before this branch (c5cafe): these scenes have no bake here.

## What the integrator runs, in this order
1. Merge. `cafe.json` and `Tools/world/materials/cafe.json` are committed; no other branch writes them.
2. `Tools/world/cafe/cafe_build.py --skip-textures` (25 s, must end with 0): writes the chunks and kits (FBX are not committed). Look for `222 light probes`, `[faces] OK`, `[clearance] OK`.
3. Unity `Iwatsuki.EditorTools.IwMaterialBuilder.BuildBatch`: **needed**, it makes `IW_Cafe_SignsAlways_Night.mat`. Commit it with its .meta. Without it the sign stays as it was, and nothing reports that.
4. Town scenes: `IwWorldBuilder.BuildAllBatch`, then `GameAssembler.AssembleAllBatch`. Look for `cafe: each face of cafe_door_staffroom is lit from its own side (FR-585): PASS (1 front, 1 back, 0.20 m ...)` and the same line for `cafe_door_back`.
5. The full bakes, at once: every light page of the café is laid out anew, so between 4 and 5 **the whole café looks wrong**.
6. `python3 Tools/world/restore_cafe_ids.py --check` (now all scenes PASS), `GameplayTests.RunBatch`.

## What to look at after the full bake (night)
- `in_corridor`: door about 5/16/6, its panels just visible, no pale strip at x 288-299; exit sign: man and 非常口 readable, no halo on the left. `in_staff` as before.
- `in_booths` x 30-57, y 402-425: under 10 of 255. `in_behindbar` x 470-520, y 370-540: the fridge door no longer black beside its lit edge.
- `in_yard`: wall beside the lamp about 27 of 255 (18), far end still black. Too strong: `BACK_LAMP_SHUT` in `cafe_place.py`.

Pictures and scripts: `/home/user/fr_work/scratch/c6cafe`.
