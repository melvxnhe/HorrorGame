# Round 2: repairs of what round 1's sceptics proved

Seven fresh reviewers looked at round 1 (`rounds/r1a` to `r1f`, `r1t`). Houses: forms and roofs nearly hold; walls, windows, doors and builder houses were beaten. A fault counts as confirmed when two reviewers found it independently, or when the integrator saw it in the proof picture. Single claims marked (check) are to be checked first by the builder: if it is not true, say so in the report instead of building something.

Every package: read [BRIEF.md](BRIEF.md), then this file, then the points of your families in the named `rounds/` files **with their proof pictures** (`/home/user/bq/out/r1*/`), then your modules in [MODULES.md](MODULES.md). Not more. Worst first. The part "Honestly good" of the reports must stay good.

**Rules of this round**
- Work in `/home/user/bq/wt/<package>` on branch `bq/<package>`; commit small, every commit builds the whole town. The generated files of round 1 lie there uncommitted: never commit PNG, FBX or `materials/*.json`.
- Edit only files of your package. When you need a line in another one's file, make the smallest possible edit and name it in your report.
- Prove every repair with a picture pair old / new from the same camera as the sceptic's, day **and** evening or night, in `/home/user/bq/out/<package>/`. Then look for the same fault in ten other buildings: the sceptics name examples, not the full list. Where a rule can find it (a ray, a distance, a count), write the rule into `check_houses.py` as a check of its own (own function, one line in the list), so that it never comes back.
- Cost: no more draw calls; triangles of the town may not grow by more than your package's number.
- Keep `/home/user/bq/out/<package>/PROGRESS.md` from the first minute: done, next, open. A usage limit can end you at any moment.
- Finish within about 60 minutes. Answer in at most 20 lines.

| Package | Families | Owns | Triangles |
|---|---|---|---|
| **w** walls | F2, wall parts of F7 | `walls.py wall_build.py wall_looks.py wall_stains.py marks.py shade.py`, `bldg_tex/` walls, `IwHouseWall.shader` + lab port | +0 |
| **g** glass | F4 | `windows.py`, `win_*.py`, `bldg_tex/windows.py`, `IwWindow.shader`, `IwWindowRooms.cginc` + ports, `looks/glass.json` | +0 |
| **d** doors, small parts | F8 | `entrances.py fittings.py balcony.py yard.py`, `door_textures.py`, `IwHousePart.shader` + port | +20,000 |
| **r** roofs and forms | F3, F1, bodies of F7 | `roof_*.py roofs.py form*.py house.py boxes.py boxkit.py sheds.py` | +20,000 |
| **e** edge of the town | F9, F1-1 of r1c | `backdrop.py far.py landmarks.py`, `backdrop_*.py`, `IwFarTown.shader` + port | +60,000 |
| **s** shops | F5 | `shop*.py machiya.py shophouses.py signs.py`, `shop_rooms.py`, shop textures | +0 |
| **k** pieces of thread C | coolers, heaters, meters, garden walls | `fittings.py` only the bodies of cooler, heater, meters; garden walls in `yard.py`; new `house_kit.py` | falls |

## w: walls
1. Rough render is camouflage in shade and lamp light (r1a F2-1, r1b F2-1: cause, measures and repair stand there). Goal: spread of tone 1.09 to 1.21 in shade as in the photograph; the sunlit wall stays as it is.
2. Moire on ribbed sheet (r1b F2-2, r1c F2-2, r1e F5-3): fade by the size on the screen in both directions (the smaller), to a flat tone of equal mean brightness.
3. Corner pieces: same boards, same tone, same height of joints, or a thin bead in the wall's colour (r1a F2-2, F7-4, r1b F7-2). Grooved siding: no random shift per board; lines run round the house.
4. Algae and mould need a cause (r1a F2-3, r1b F2-3); none on metal above 1 m, none under eaves.
5. Ribs cut and shifted halfway up b_r122s_05 (r1a F7-3); two materials in one plane without an edge (r1b F2-4); plastic front of b_lar_05 (r1c F2-1); concrete with formwork holes on floors of sheds (r1b F7-4) and as "mortar" on small shops (r1d): mortar is troweled or sprayed cement, tie holes only on real concrete buildings.

## g: glass
1. The mirrored street is a toy, and the same everywhere (all three). A soft, darker mirror picture: sky, roof line, dark mass of the houses, a few blurred light windows; no ball trees, no cars, no red house; chosen by street side and place. At night only soft points and spots (r1c F4-1: orange patch with saw-tooth edge; r1a F4-3 white window at night).
2. Things in windows: the same bear, rabbit, vase, kettle, plants, painting, clock (all three). Toys in at most two windows of the town. At least twice as many things, order and place and colour by house, never the same next door; nothing on the floor behind garden doors, no paper cut-outs in front of lit rooms (mug handles), 4 or more paintings and clocks or none.
3. One leaf lace in the whole town (r1a, r1c): plain voile is the most frequent; leaf pattern half the size and contrast, one window in twenty; 5 or more weaves.
4. Lit frosted and patterned panes burn out to a white bar (r1b F4-3): lamp height, falloff, grain of the glass; under 200 of 255 before the filter's gain in evening and night. The amount of light in the street stays (light bake reads `FLAT_GLOW`).
5. Frames seen at an angle turn pale and flat (r1a F4-5; shader House Part: tell package d what you need); hairline through a pane (r1b F4-5).

## d: doors and small parts
1. Notices in mirror writing on every second steel door (r1a, r1d, r1e, r1f): the notice becomes a piece of its own that never flips; three wordings, and none on the only door of a bar.
2. The tiled roof over a front door is a flat plate with a photo (r1a F8-1): build it with the tile cover of the big roofs (`roof_cover`), edge tiles, wall flashing, small gutter.
3. Pipes: through hoods and canopies, in front of windows, ending in the air, pipe of the cooler in front of the glass (r1b F8-1, F8-6, F8-8, r1a F8-2, F8-5). One question for all: what is on this strip of wall. Rain hoods only where no roof lies within 1.2 m above.
4. Entrances: every older house has the same niche, lamp and door (r1a F8-4), every younger house the same boarded niche (r1a F7-5). At least three more forms, more lamps and doors; the path and the collision of the door place must stay valid (`check_ways_back.py`, `check_clearance.py`).
5. Address plates, name plates and bells in the air or over glass (r1b F8-2, F8-3); canopy bracket in the air (F8-4); cables with a free end (r1c F8-1); washing (r1a F8-3, r1b F8-5).

## r: roofs and forms
1. Holes one can see the sky through: eave boxes, waves under the ridge, corner of b_lar_05, slit between the storeys of b_p2se2_00, end walls of the merchant houses' lean-tos (tell s) (r1a F3-1, F3-2, F7-2, r1b F3-3, r1c F1-3, r1d). Write a rule: rays from inside every house outwards; whatever reaches the sky is a hole. Then close all of them.
2. All 93 houses have two storeys at the same heights (r1a, r1b). 6 to 8 one-storey houses among the A houses, 2 narrow three-storey builder houses, storey height ±0.25 m and plinth by house. Doors, hooks of the service wires, lamps and plates that other files place on the house must still fit (`check_houses.py` "hooks", "signs"); choose houses nobody else depends on. Write changes of the layout as a patch by id into `Tools/world/layout/` (thread C applies it), do not commit the layout.
3. Ends of pent roofs, verge tiles, ridge-end tiles (r1a F3-3, r1b F3-1); downpipe through lower tiles (r1b F3-2).
4. Twins b_mlse_06 and b_lar_05 (r1c F1-2). Hinges on shed doors (r1b F7-5).

## e: edge of the town
1. About fifteen far-town houses stand beside playable houses (r1c F1-1 names them). Every backdrop house whose front a player can see from less than 25 m without a hoarding between gets the walls, windows, entrance and edge of the core houses. Find them by rule (distance and sight, `backdrop_sight.py`), not from the list alone.
2. The white roof of b_eastr_02; the floating ridge of b_southr_02; the blurred tartan wall beside b_rrd_04; the pipe before the window of b_bd_int_001.
3. Then the usual loop on F9 from `sceptic` reports of round 1.

## s: shops
1. Panes with stacked strips of five windows (r1e F5-1, r1d): `_win_cell` and the other old places still address the old 4 x 4 picture; give them recipes of the window shader as `blocks._glass` does.
2. Shops say what they sell: ramen shop with a soba menu, the same slips three times (r1f F5-2, r1d); goods with the kind of thing written on them (r1d).
3. Roof through the sign of b_p2se_03; sky through the end walls of b_p2nw_11, b_pref2_dollshop3, b_p2se_08; torn awnings all alike, awnings like bent boards (r1e F5-4).
4. Then the other shops with a fresh eye: 16 shops are over 1.8 times their old triangles, p3_store 5.78 times. Bring them down where nobody sees it.

## k: pieces of thread C
See `/mnt/project-files/asset-quality/for-buildings/yard_names.md` and `walls_wallkit.md`. The pieces themselves arrive with thread C's branch at the join, so the generator must work with and without them: with the kit files there, the own body is left out and an instance is written; without them everything looks as today.
