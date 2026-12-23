# Q1 result: houses, layout (graphics round 3 and repairs of review round 4)

Branch `fr/q1`. Pictures before | after: `/home/user/fr_work/graphics/r3/Q1/`. Decisions FR-430 .. FR-439.
**No Unity run was made** (four others were waiting for the Editor): the shader, the new lamps and the rims are compiled as C# only and judged on numpy pictures (finished picture of round 1 + computed light through a model of the smear).

| Point | State | Cause, repair | Proof |
|---|---|---|---|
| R4F-1 way over the roofs | done (FR-430) | the stair bay of the flats had no parapet; parapets and rails in `build_apartment`, and the invisible boundary `bnd_roofs_mlse` | `check_ways_back.py` (new; walks like the player, 5 cm grid): old state FAIL, 12 closed places, the yards of 15.0 / 13.1 / 10.8 m2 among them; boundary alone, parapets alone, both: PASS. Whole town, 17 windows: PASS, no closed place at any other outside stair, carport or low wall (largest rest 0.34 m2 on banks); all seven outside stairs lead up to the top corridor and back; whole lanes and stairs stay free |
| R4S-1 umbrella stand against the porch step | done (FR-431) | the kit stood twice in `kit_sizes.py`, the wrong size won; stand moved 0.45 m | `check_clearance.py`: 707 props, 44 lamps, 0 hits. Entries by id before and after: 18 `lamp_g2_*`, 20 `pr_p4_*`, 5 `v_g2_*`, estate agent, café all there |
| R4S-3 stretched lettering | done (FR-432) | one cell pulled over the pane / the wall; now side by side and repeated | widths in the generator: 0.9 m per sheet of 0.9 m, 1.76 m per row; no picture |
| R4S-4 shape behind the door glass | done (FR-433) | cupboard and wall corner drawn new | `door_glass_emission.jpg` |
| R4S-5 "closed for today" in the morning | done (FR-434) | 準備中 | `closed_notice.jpg` |
| R4S-6 car pad across the lane | done (FR-435) | pad cut at lane + gutter; `pr_keicar_032` taken out: it stood 2.6 m deep in the lane and there is no room beside it | `pads_cut 1` in the log (only `b_lal_00`); `check_clearance.py` 0 car hits |
| R4A-1 four silent air conditioners | done (FR-437) | `[::4]` in `build_emitters`; sound profile patched like the generator writes it | six `em_ac_*` in layout and profile |
| critic 1a light round lit windows | built, not seen in Unity (FR-436) | 794 lit windows, 211 within 25 m of the walks and facing them: 3,656 triangles, 7 objects | `rims_*_numpy.jpg`; view means +0.0 to +0.5 |
| critic 1b lamps | built, not seen in Unity (FR-438) | six `lamp_g2_wall_*`, all Baked | `lamps_*_numpy.jpg`; view means evening `spawn_origin` +2.2, `st_railroad` +1.5, `st_curve` +0.5, night `spawn_origin` +1.2, `li_home` +0.5; only the few walk pictures beside these walls get brighter |
| found on the way | done (FR-439) | `buildings.py` stopped at a second rebuild (`null` colliders in `Prop_Colliders.json`) | runs |

Cost: triangles +0.4 % of the houses, at most 7 + 6 draws in the whole town, textures 0 MB (two pictures changed, same size).

## What the integrator runs
1. `buildings.py`, `light_build.py` (step `lamp_fittings`), then materials, all town scenes and the town bake (evening, night, day): lamps and parapets are in the bake, the rims are not.
2. New step for `Tools/rebuild_all.sh` after `clearance`: `meshes|ways_back|run|$BPY Tools/world/layout/check_ways_back.py` (6 min on a free machine, 0.5 GB per job; Q8 owns the file). It must run after `buildings` and `streets`.
3. Do **not** run `build_layout.py` alone: `cafe_layout.py` belongs behind it. The committed JSON is the result of both, in the old order of entries.
4. Merge: layout JSON and `IwTownSoundProfile.asset` are touched here; `IwWorldBuilder.Lighting.cs` (two cases, one field) and `IwWorldBuilder.Fronts.cs` (rims) as well.

## What to look at
- Rims, evening `gr_junipers`, `st_railroad`, `spawn_west`, night `spawn_west`: must read as light on the wall. Knob: `_Strength` 24 of `IW_Window_LitRim` / `_Night` (`buildings.py`); by day nothing may be left of them (`_EmissionColor` black).
- Flicker of the rims against the wall at 30 to 60 m (5 mm + `Offset -1, -1`).
- Lamps, evening `spawn_origin`, `st_curve`, `st_railroad`, night `li_home`, `spawn_origin`; walk means 23.5 / 12.5.
- Hall of the flats `b_mlse_03`: parapet and rail at the top landing; estate agent and noodle shop windows from the pavement.

## Not happy with
- At night `li_home` gets nothing from the rims (its walls are black, and black stays black); there only the two lamps help.
- The numpy pictures leave out bounced light and use the mean colour of a wall.

## Checks (this branch)
`check_ways_back.py` PASS, `check_clearance.py` PASS (75 cars, 707 props, 44 lamps), `check_walkable.py` PASS, `check_lanes.py` PASS, `check_credits.py` OK, `check_secrets.py` OK, `wcompile.sh` ok. No external file, nothing for CREDITS.
