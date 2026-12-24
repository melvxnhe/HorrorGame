# Q7 result: the café, graphics round 3

Branch `fr/q7`, base ca9f8d26. DECISIONS FR-490 to FR-497. Pictures: `/home/user/fr_work/graphics/r3/Q7/` (`pv_*` = Blender: form only, no baked light, no gain; pairs `*_before_after.jpg` for closed, upper, title, siphon, globe, backbar, table). **No picture from Unity**: the lab run (night bake in three states, evening) waited longer than 20 minutes and was withdrawn; what it was to show stands under "Integrator looks at".

| Point | State | Cause | Change | Cost |
|---|---|---|---|---|
| R4L-1 body of the corridor's sensor lamp | done (FR-490) | `MotionLight` switched the light only; the dark `_Night` material has no emission a property block could raise | `MotionLight` swaps the material of one slot (`body`, `bodySlot`, `bodyLit`, `bodyDark`) with its light; `CafeSensorBodies` in the assembler wires it through `"fixture"` in `cafe.json`; assembler check; two rows in `GameplayTests` (café hours) | none |
| R4L-2 yard lamps glow by day | done (FR-491) | the day scene wears the evening's materials | `CafeDayLamps`: back door, meters and office window wear their dark state by day; assembler check (3 slots) | none |
| Black back yard of the closed café | done (FR-492) | P1 and P7 each left the lamp to the other | the lamp over the back door burns on at 0.26 (open 0.52, evening 0.8), body `IW_Cafe_LightBack`, bounce 2.0. The lamp table (40 of 40) is not touched, the lamp has no mirror image; Baked light: both night states keep one lightmap layout, no cost while playing. The back door is in the bake now, shut (`inBake`), or the lamp would have shone through the open doorway into the dark corridor (protected `in_corridor`) | one more bake light in the closed state |
| R4 light, unsure 1 | done (FR-497) | the switched lamps had the evening's intensity under the night's gain | closed night 0.52 / 0.81 / 0.715 instead of 0.8 / 1.25 / 1.1 | none |
| R4 light, unsure 2 (`_LAMPS`) | open, for the integrator | needs the merged material build | see "Integrator runs", step 3 | - |
| Critic 4: closed front | done (FR-493) | one sheet of 11.6 m; slats from 0.50 to 0.72 of white, 3.6 pixels high in `in_street` | three curtains of 3.80 m, four posts, each a prop with its own collider (`shutter_front_1..3`, `shutter_post_1..4`); 75 mm slats with a joint a fifth as bright; dents, dirt (corner colours), two bars that hang askew, lock plates, letter slot, closing notice; the painted name is a prop of its own (`shutter_name`, light from probes, not in the bake) | 1 000 triangles (was 68) in the closed state, 0 MB |
| Critic 4: upper floor | done (FR-494) | one tiled plane with two equal windows | `cafe_facade.py`: two downpipes, air-conditioner with bracket, duct and hose, cable bracket where the service wire ends, window rails, two vents, curtain, blind and cartons behind the panes, rain and rust runs (atlas `Bldg_WallMarks`, object `Ext_Decals`); 4 instead of 1 texel per metre of light on it | 1 350 triangles, 1 transparent draw, 0 MB |
| Critic 11: siphons, cups | done (FR-495) | 18 corners, one even emission; cups of 10 sides | glass balls with 22 to 24 sides, bright middle, brown rim (second ball seen from within), window reflection, coffee level; rims and reflections are the object `Small_Rims` in `Cafe_Props_Bar`, taken out of the bake by the assembler (or the balls behind them would come out black); cups and glasses 16 to 20 sides where the player sits or works, 12 elsewhere | 6 750 triangles in the room (lamps 1 900, the rest `Small_*`, which end at 5.6 m) |
| Critic 20: paper cups | done | five stacks 28 cm apart | two stacks together, one far off, one single cup | fewer triangles |
| Critic 20: pavement before the café | done (FR-496) | red stones 28 % darker than the grey ones, rows of 1 to 2 pixels from 8 m on | `town_road.py blocks()`: difference in hue, not in brightness. Standard deviation of the luma: mip 3 20.8 -> 15.4, mip 4 18.2 -> 12.2, mip 5 15.2 -> 9.2; mean colour equal (138.6 / 120.7 / 109.7) | 0 MB |

**Shutter states.** Code knows two states (`CafeHours.Dress`: closed / open), no half one. Every part is its own object of the closed state, so any curtain can be up while others are down; posts stand only when the shop is closed (they are lifted out
when it opens). They stand in line with the mullions at x 4.05 and 7.95, the door is at 10.5 to 11.5: no post near it. A post reaches 9.5 cm out of the glass line, the pavement begins at 95 cm. From inside one sees the slats behind the glass
(`pv_closed_in_after.png`). The paper takes the place of the slats behind it, in their plane: a sheet in front of a wall came out of P7's bake with a black slab behind it.

## Not done
- Light under the bar "when somebody is inside": nobody is inside a closed café, no light belongs to it.
- Slats as geometry: they would shimmer (no anti-aliasing in the look, §10.5).

## Proof
| What | Result |
|---|---|
| `GameplayTests.RunBatch` in this worktree | 232 PASS, 0 FAIL; both R4L-1 rows pass (closed: body dark, 1.3 s after somebody enters lit, 20.5 s after he left dark; open: always lit). Two runs before that failed for a stale script cache in the copied Library (the walking rig had 5 missing scripts; q8 met the same); after deleting `Library/Bee` and `Library/ScriptAssemblies` it runs |
| `cafe_build.py --skip-textures` | clearance 0 failing checks, 49 wall-hung items 0 interpenetrations, faces 0 failing rooms, chunks 60 286 -> 68 640 triangles, kits 5 132 |
| `check_walkable.py` / `check_lanes.py` | PASS, 0 failing stations / PASS |
| `check_clearance.py` | 0 car hits; 2 hits on `pr_p4_020` (umbrella stand against `b_rrd_02`): this is R4S-1, not from here |
| Compile, `check_secrets.py`, `check_credits.py` | 12 assemblies ok, OK, OK |
| Costs per view (counted, not measured in Unity) | `in_siphon` at most +6.7 k of 512 k triangles (1.3 %); street views +3.3 k of 1.27 M (0.26 %) plus 1 000 for the closed front; 0 MB textures; 2 draws more for the rims, 1 for the wall marks |

**Never run in Unity**: the assembler's part (three curtains and posts, `CafeSensorBodies`, `CafeDayLamps`, `Small_Rims`) and every bake. They compile; their own checks report in `AssembleAllBatch`.

## Integrator runs
1. `cafe_build.py` (textures are committed; `textures/cafe.py` and, with scipy, `textures/town_road.py blocks` only if they are made again). Commit the new kit files with their metas: `Cafe_RollCurtain_1..3`, `Cafe_RollPost`, `Cafe_PaintedName`; `Cafe_Shutter_Front` is gone.
2. `IwMaterialBuilder.BuildBatch`, `IwWorldBuilder.BuildAllBatch`, `GameAssembler.AssembleAllBatch`. Checks to read: "cafe: no lamp body outside glows by day (R4L-2)", "cafe: the rims of the glass balls are outside the bake (FR-495)", the night dressing (3 curtains, 4 posts), the sensor lamp's body.
3. After the material build: `grep -l _LAMPS Assets/Iwatsuki/Materials/*.mat` (unsure 2). The registry asks for it in 29 café materials.
4. Full bake of evening, night (both café states) and day: chunks, lightmap pages, the back door in the bake and lamps have changed.
5. The lab for a quick look (temporary, outside the tree): `/home/user/fr_work/scratch/q7/` (`GameAssembler.Q7Lab.cs`, `IwWorldBuilder.Q7Lab.cs`, `run.sh`, views for closed / switched / open / evening).

## Integrator looks at
- **Title picture and `in_street`**, evening and night, closed and open: curtains, posts, slat lines under the street lamp; no dark slab behind the paper, the painted name or the wall marks; no blotches of light on the upper floor.
- `in_corridor` night: as dark as before (protected), and the sensor lamp's body lights with its light. `in_tables` evening: unchanged but for the globes.
- `in_yard`, café closed: the back lamp is a weak pool at the door, nothing shines through the shut door.
- Day: lamps at the back door, the meters and in the office window are dark.
- Closed café, `in_kitchen` and `in_staff` with the switches on (unsure 1, FR-497 is reasoned from the gain, not seen): bright parts under about 100 of 255.
- `in_siphon`: the balls glow in the middle and are not black in the upper half; the rim stays when one walks round them.
- Pavement before the café from 8 m on: no stripes. Walk means: the upper floor and the pavement are in many street views.

## Open
- Signs on the café's door say 7:00 to 21:00, the game closes it at 22:00 (`CafeHours`). Older than this package, not changed; the new paper on the shutter names no hours.
