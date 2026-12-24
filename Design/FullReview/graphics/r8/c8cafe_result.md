# c8cafe result: the café after the blind judges

Branch `fr/c8cafe`, decisions FR-720 .. FR-728 (FR-729 not used).
**State**: done. `cafe_build.py` ends with 0 (clearance OK, faces OK), all assemblies compile. **Not run: Unity.** Brightness values are calculated from the present evening lightmap and from a model of the lamps with the café's own meshes; shapes were looked at in Blender from the judges' cameras.

| Fault (judges) | Cause | Change | Proof | Light it moves |
|---|---|---|---|---|
| `in_booths` evening: blots on the floor (4 of 5) | the ceiling spots are baked as discs with a rim; where discs overlap the floor shows petals, the blots are the gaps (C5E-9) | soft rim for `down_*` and `aisle_*` (FR-720) | page of the floor: 0.20 inside, 0.10 outside within 30 cm; the model draws the same petals, and none with the new cones | middle floor 0.43 -> 0.40 as displayed; the same under a lamp. The shape of the baker's ramp is assumed (square, as in URP); if it is milder, the floor keeps about today's light |
| `in_front` evening: green on the floor (5) | mirror picture of the exit sign in the tile | only in the closed café (FR-721) | camera ray through the patch, mirrored, ends at (11.4, 2.2) under the sign (10.9, 1.95) | none in the bake |
| `in_queue` evening: arrows, sheen patches (5) | LED line 2.2; cream stickers; smoothness jumps at the joints | FR-722 | tile by tile from the texture: jump 0.063 -> 0.032; stickers now cut round and a shade darker than the tile, their print checked in the exported FBX | queue floor about -10 % |
| `in_behindbar` night: violet patch (5) | `night_pass` shone on the floor, hard edge = shadow of the sill; the real lamp would light the back bar, not that floor | light along the siphon bar (FR-723) | floor 0.0456 -> 0.0001 | the aisle floor is black now |
| the same: white box (3 + 3 evening) | coin changer without any detail to the staff | details, a third darker (FR-724) | Blender from the judges' camera | - |
| `in_booths` night: ceiling glow (3) | right: light of the street lamp from the floor patch just below the picture; but too strong | bounce 7 / 4.5 / 1.5 (FR-725) | form factors: ceiling 0.75, booth wall 0.93 | closed café only |
| `in_yard` night: half lamp (3) | half a bowl on a black plate, seen from the side | globe (FR-726) | Blender | shadow round the plate as before |
| `in_staff`: loose mark; no source | knobs of two 2 mm cords; the lamp is real, the ceiling panel 1 m ahead of the camera, above the picture | one cord (FR-728); light left as it is | cord 1.1 pixels wide from there | - |
| `in_kitchen`: pan burnt out (2, one more: steel too bright) | bright steel under the ceiling panel | dark iron (FR-728) | Blender | - |
| "cosy, evenly lit" (six views) | three equal lamps in a row | the pendant beside the staff door is dead (FR-727) | Blender: the row ends in the dark, the rest stays | wall and table of the first booth darker, all scenes |

Left alone: `in_staff` night (blue light wider than the screen: it is the one light of the room and gives its shape), `in_tables` menu text, `in_sofa` TV.

**Cost**: café chunks 71.9k -> 72.6k triangles (+0.9 %), no draw, no texture, no new material. Two baked lights less (91 -> 89). Light pages 956k -> 959k texels.
**Walk means**: the café front is in 0 % of the walk set and in 0.27 % of `walk2`; both means stay within 0.01.
**`cafe.json`** also gets the `day` values of FR-659 back: the committed file was older than its generator (the file in the main tree has them).

## What the integrator runs, in this order
1. Merge. Lines outside my files: `IwWorldBakeLights.cs` (`SoftRoomCone`, a comment), `GameAssembler.Cafe.cs` (`CafeSetLamp` sets the inner angle, `CafeKey` knows it).
2. `Tools/world/cafe/cafe_build.py --skip-textures` (30 s, must end with 0; look for `89 lights`). FBX are not committed.
3. `IwMaterialBuilder.BuildBatch`: **needed** for `IW_Cafe_TileGrey` and `IW_Cafe_LightBack_Night`.
4. Town scenes (`IwWorldBuilder.BuildAllBatch`), then `GameAssembler.AssembleAllBatch`. **The assembly must come before the bake**: it writes the inner angles. It reports `Light_booth_1` and `Light_booth_up_1` as removed and warns about changed lamps; both are right.
5. The full bakes of evening, night (both states) and day. Five café objects have new light pages: between 4 and 5 the café looks wrong.
6. `python3 Tools/world/restore_cafe_ids.py --check`, `GameplayTests.RunBatch`.

## What to look at after the bake
- `in_booths`, `in_tables`, `in_front` evening: no circles or petals on the floor. Too dark between the tables: `SOFT_CONE` 1.25 -> 1.4 in `cafe_place.py` (then the floor has nearly the old light).
- `in_booths`, `in_queue`: the dead lamp beside the staff door reads as a lamp that is out, not as a hole. If not wanted: `DEAD_BOOTH = None`.
- `in_behindbar` night: no violet on the floor, a violet glint on the siphons at the end of the bar.
- `in_booths` night: ceiling panel darker than the patch on the floor. `in_yard`: a round globe.

Pictures and scripts: `/home/user/fr_work/scratch/c8cafe` (`cmp_old.png` model beside the real page, `cmp_new.png`, `crops_new.png`, `s_booths.png`, `n1.png`).
