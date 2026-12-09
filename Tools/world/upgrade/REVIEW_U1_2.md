# REVIEW U1, round 2 (independent reviewer, 2026-12-09, HEAD ea23a44)

**Verdict: NEEDS ROUND 3** (a short, targeted one). All six round-1 MUSTs are fixed, and I checked them myself. Most SHOULDs are
fixed too. One new MUST: about 24 leaning bicycles go through yard walls, porch steps and house walls. It is the same kind of
problem as the round-1 parked cars, but the car checker does not look at bicycles. The rest is SHOULD / NIT: an artificial
weeping willow at the plaza spawn, manholes with no lid, gutter runs overlapping at lane junctions, the Pref Rd 2 blue bicycle
arrows lying on the edge line, coplanar faces under eaves and on balcony edges, other props in walls, an inflated lower body on
the minivan and hatch, and a lead-tool bug (`preview.py` draws car LOD0 and LOD1 together).

| Owner | MUST | SHOULD | NIT |
|---|---|---|---|
| vehicles | 0 | 1 | 2 |
| buildings | 0 | 1 | 2 |
| streets | 0 | 3 | 3 |
| nature | 0 | 1 | 2 |
| layout (with buildings) | 1 | 1 | 0 |
| lead (integration / tools) | 0 | 1 | 2 |

## How this was checked

- Read PLAN.md, CREATOR_RULES.md, REVIEW_U1_1.md, the "Round 2" sections of the four owner reports and layout_U1.md. Looked at
  the `*_r2.png` renders, but every claim below comes from my own renders or my own geometry checks.
- **Whole world**: `preview.build("evening")` and `preview.build("night")` imported from `Tools/world/blender/preview.py` (2 builds,
  saved as /tmp blends). Then Cycles 960x540, 14 samples, back faces transparent (preview's own material), registry `transparent`
  honoured: the 5 spawns (evening), 4 night views, and about 45 close-ups at eye height 1.6 m. Most car / yard / tree close-ups
  were rendered twice: in the evening light and with a day-like sun from behind the camera (`day`), so the forms can be read.
  **Car LOD1 hidden** in my renders, as Unity's LODGroup does (see lead L1: preview.py draws both). Scripts: `/tmp/review2/rv.py`
  (views by spawn, heading / pitch, or relative to a prop instance), not kept.
- **Geometry checks** (bpy + BVH, scripts in /tmp/review2):
  - `check_clearance.py`, run myself: `60 cars checked, 0 hits on 0 cars  PASS`.
  - `streets_preview.py wirecheck`, run myself: wires 0 building hits above 5.75 m (1 lower: `b_r122n_02` at 2.85 m, its own
    wall hook), pole detail 0, shafts only the buried butts.
  - Outside-in ray test of every kit FBX: 4000 rays from above ground into the piece; a back face hit first means a culled hole.
  - A coplanar-overlap finder on all 24 non-backdrop world chunks (1.25 M triangles). It looks for same-facing faces of different
    object or material within 0.4 mm of the same plane, whose overlap point is the first surface seen along the normal. These are
    real z-fighting candidates.
  - Weeds against car body boxes; non-car props against `b_*`, `Streets_Walls`, `Streets_Poles` (BVH overlap), with old FBX from LFS
    (`4a79e4b`, `cd5d089`) to tell regressions from inherited problems.
  - Triangle budgets per chunk, per kit piece and for the whole assembled world; materials (FBX slot names against the registries);
    albedo means against `4a79e4b`.
- Kept renders (13 sheets, 960x540): `Captures/world/upgrade/review2_*.png`.

---------------------------------------------------------------------------------------------------------------------

## Status of the round-1 items

| Round-1 item | Status | Evidence (mine) |
|---|---|---|
| V1 MUST wheels inside-out | **fixed** | Hubcap, steel and alloy wheels render solid with back faces transparent (`review2_car_wheels_lod.png`). The ray test finds 0 back-face first hits on the wheels of any car. |
| V2 MUST mirrored rear plates | **fixed** | Every rear reads "お ・・・7" the right way round (`review2_car_rears.png`; truck in `review2_yards_carports.png`). |
| V3 MUST goggle headlamps | **fixed** | Lamps are recessed with a thin dark gap, projector units sit inside, the grille is in an opening, and the height wagon has its own wide lamp (`review2_car_fronts.png`, `review2_yard_gate.png`). The round projector on a dark disc still reads a little "cute" on the tall wagon (NIT V-N1). |
| V4 SHOULD hatch nose | **fixed** | Bonnet falls straight to the bumper, there is a lower grille, the plate sits on a plinth, no ripple (`review2_car_fronts.png` bottom right). |
| V5 SHOULD bumper / arch, tyre inset | **fixed** | The tyre sits inside the arch lip, and the bumper ends clear of the arch (`review2_car_wheels_lod.png` top left). |
| V6 SHOULD minivan front | **fixed** | Bonnet flat to the cowl, grille is a recessed opening with bars inside (`review2_car_fronts.png` top right). |
| V7 SHOULD LOD / materials | **fixed** | `*_LOD0` / `*_LOD1` in all 10 car FBX, LOD1 2.1-2.6 k tris, 6 / 5 materials, no transparent material on LOD1. `IwWorldConfig.KitLod0ScreenHeight = 0.11` (`IwWorldConfig.cs:195`). Unity measures the LOD size from the bounds (about 3.4 m for a kei car), so the switch comes at about 25 m. |
| V8 NIT collider includes mirrors | **fixed** | `Prop_Colliders.json`: KeiCar 1.525 wide, Minivan 1.78, Hatch 1.745 (`streets_kit.py:1108`). |
| V9 NIT same face on both wagons | **fixed** | KeiCar_B has horizontal wrapping lamps. Dirt band and ladder rack are still missing (NIT V-N2). |
| B1 SHOULD front-yard block walls | **fixed** | Coursed walls with recessed joints, capping, footing, pierced rows with round openings, steel fences, buttresses (`review2_yards_carports.png`, `review2_yard_gate.png`). |
| B2 SHOULD pads fit the cars | **fixed** | Cars stand on their pads with cut joints and oil stains. The clearance checker passes. |
| B3 SHOULD shutter box vs pole | **fixed** | `wirecheck`: 0 pole-detail hits on any building. |
| B4 SHOULD entrance items | **fixed** | Pier with intercom, blank nameplate, mailbox and gate lamp; sliding gate; aluminium carports (`review2_yard_gate.png`, `review2_yards_carports.png`). |
| B5 SHOULD wall corners | **fixed (by code; not isolated in a render)** | `buildings.py` corner trims / `walls(bevel=0.012)`. Corners read clean in `review2_eave_pole_lamp.png`. |
| B6 NIT 戸袋, alpha stair rails, ACFront | **partly** | `IW_Bldg_ACFront` is gone from the registry, but `Assets/Iwatsuki/Materials/IW_Bldg_ACFront.mat` (+ .meta) is still on disk. No 戸袋, stairs unchanged. |
| S1 SHOULD wires through buildings | **fixed** | `wirecheck` above; no wire through a building in any of my views. |
| S2 SHOULD garage pole | **fixed** | (= B3) |
| S3 SHOULD flat road paint | **fixed** | Raised strips with worn edges and text with a side layer. Coplanar paint-on-paint overlaps remain (S-S2). |
| S4 NIT 1.5 mm decal steps | **not done** (stated) | CrackSeal / Patch / Trench are still 1.5 mm apart (873 + 137 face pairs at 1.5 mm). Check it in the Unity capture. |
| S5 NIT pierced ellipses (streets wall), gutter colliders | **not reported** | Not in the round-2 report. The buildings-owner walls have round openings. |
| N1 SHOULD juniper cardboard | **fixed** | Crossed, bent flame tufts with a dark core read as Kaizuka at 3 m (`review2_trees.png` top left). |
| N2 SHOULD young-looking ginkgo | **fixed** | Heavy low limbs, chichi, crown about 0.56 x height at 24 m (`review2_trees.png`). |
| N3 SHOULD weeds in cars | **fixed** | My test: 0 of 60 cars has a weed vertex inside its body box (0.15-1.2 m). |
| N4 NIT limb kinks | **not done** (stated) | |
| I1 MUST cars in buildings / walls | **fixed** | `check_clearance.py` PASS (mine). In the yard views the cars stand clear of piers and walls. |
| I2 MUST trees / pots in cars | **fixed** | The checker's `veg` kind: 0 hits. |
| I3 MUST vans astride the kerb | **fixed** | `pr_minivan_015` stands 0.6 m off the Pref Rd 2 kerb with all four wheels on the road (`review2_car_rears.png` bottom right). |
| I4 SHOULD preview transparency / detail token | **fixed** | `preview.py` honours `transparent`; `NO_COLLIDER_TOKENS` contains "detail". New preview bug: lead L1. |
| I5 SHOULD lightmap small parts | **open (lead, Unity bake running)** | Not checkable here. |
| I6 NIT .meta files, texture hook | **partly** | `streets_cars_textures.py` now runs in `streets_build` (vehicles report). The new FBX / texture `.meta` files are still untracked (`git status`: about 148 `??`, created by the running Unity import). The lead commits them. |

---------------------------------------------------------------------------------------------------------------------

## New issues

### Layout (with buildings)

1. **MUST: about 24 leaning bicycles go through yard walls, porch steps and house walls.** This is the same class of problem as the
   round-1 cars, but `check_clearance.py` only tests cars. A BVH overlap test of every `pr_bicycle_*` (LOD0, world position)
   against the `b_*` meshes finds 29 bicycles. Five of them only touch the `b_origin_white_office` wall (63-139 face pairs):
   leaning, fine. **About 24 go deep** (360-410 face pairs each): `pr_bicycle_009, 012, 013, 016, 018, 019, 021, 022, 023, 024,
   025, 026, 028, 030, 031, 032, 033, 035, 036, 037, 038, 039` (plus 029 / 034 at about 110). In the renders the rear wheel, or
   the whole rear half, is inside the yard-wall side return, and 030 stands through its porch step and the closed sliding gate
   (`review2_clash_bicycles.png`). These bikes stand in the front yards next to the gate, at 2-4 m from the lane, so a player sees
   them on every back lane.
   It is inherited: the same positions already clash with the pre-U1 (`4a79e4b`) and round-1 building FBX (29 bicycles both
   times). The new 1 966-triangle bicycle and the coursed walls make it obvious now.
   Fix:
   - Extend `check_clearance.py` to every prop with a `Prop_Colliders.json` box, or at least to bicycles, planters, gas cylinders,
     water heaters, garbage nets and curve mirrors. Bicycles can use their real mesh like the cars.
   - Add the bicycles to `fix_car_clearance()` (rename it), using the same `--suggest` raster search: smallest nudge, keep the
     facing so the bike still leans along the wall, 0.05 m off the wall face.
   - Alternatively, the buildings owner stops the side-return wall 0.6 m short of a layout bicycle, as is already done for poles.
2. SHOULD: **other props in walls and eaves** (same test; lower priority, most are small):
   - `pr_curvemirror_010`: its right mirror head goes through the `b_lar_07` door canopy (`review2_props_misc.png` top left).
     Curve mirrors stand at the lane edge, not in a yard.
   - `pr_trafficsignalarm_004`: the pole runs into the `b_r122wl_00` eave corner (117 face pairs, `review2_props_misc.png` top
     right).
   - `pr_garbagenet_004/005` (110-136 pairs, into `b_mlse_02/08`).
   - `pr_gascylinder_001/003/004` and `pr_waterheater_001-004` (48-123 pairs, into walls they should stand 2-5 cm in front of).
   - `pr_noticeboard_001`, `pr_bicycleshelter_002` (152 pairs, into `b_mound_apartment80s`).
   Fix: the extended checker above, then 0.05-0.3 m nudges.

### Vehicles

1. SHOULD: **the lower body of the minivan and the hatch is "inflated".** The rear bumper and the lower body corners are one
   large-radius roll, so from behind the car reads as a soap bar or a toy, not a pressed steel shell with a plastic bumper
   (`review2_car_rears.png` top right and bottom left; also the hatch front corners in `review2_car_fronts.png`). The kei cars are
   fine, because the bumper is shorter there. Real Serena / Voxy / Fit rears have a nearly flat tailgate, a 30-60 mm visible
   bumper parting line, and a bumper corner radius of about 0.10-0.15 m in plan.
   Fix in `streets_cars.py`:
   - Lower the corner radius of the rear and front bumper rows in the loft profiles by about half.
   - Add a 5 mm dark shut line where the bumper meets the body (a boolean slot like the lamp recesses: one ring of faces).
   - Put a flat lower valance with the reflectors in it under the bumper.
2. NIT V-N1: the tall-wagon face is a round projector on a dark disc inside the recess, which still reads a bit "big-eyed". A
   reflector shape that follows the recess outline (the atlas cell, no new geometry) would end it.
3. NIT V-N2 (from round 1): no lower-body dirt band, no fuel flap, no truck ladder rack. Prop_Minivan LOD0 is 15 160 tris, just
   over the 6-15 k guideline (20 k hard limit: fine).

### Buildings

1. SHOULD: **coplanar faces that will z-fight in Unity** (my coplanar finder, only overlaps that are the visible surface):
   - **Roof tile undersides**: `b_*` and `b_*_detail` both have `IW_Roof_TileDark/Grey` faces in the same plane, facing down at the
     eaves: 596 face pairs, e.g. `b_p1sl_01` at (-32.6, -24.6, 5.6 m), `b_origin_juniper_house` (15.5, 12.2, 5.6 m) at the origin
     spawn, `b_eastr_00`, `b_mlnw_01`, `b_r122n_02`. Both faces have the same material. If their UVs differ, the tile texture
     flickers under every eave the player looks up at.
   - **Balcony / frame edges**: `IW_Bldg_AluFrame` (detail) on `IW_Bldg_Concrete` at 2.9-3.2 m: 203 pairs (`b_eastr_00`,
     `b_p1sl_03`, `b_r122n_02`, `b_mlse_01`, `b_mound_apartment80s`).
   - **Fascia on tile / slate gable faces** (184 pairs, 6-7.4 m).
   - **Footing / capping on pier faces**: `IW_Bldg_WallCap` against BrickTile / PlasterWhite / MortarBeige / BlockWall at
     0.01-0.06 m and 1.3 m: 221 pairs.
   Fix: in the builders, either leave out the hidden duplicate face (the eave-row strip that lies on the roof underside) or step
   it 2-3 mm off the surface, as was done for the round-1 decals. Re-run the finder (method above, 0.4 mm). Most of these are
   small strips, so they are not a MUST, but the eave one is at the origin spawn.
2. NIT: `IW_Bldg_ACFront.mat` (+ .meta) is still in `Assets/Iwatsuki/Materials/`. Its registry entry is gone; delete it, or the
   lead's material builder should clear orphans.
3. NIT (stated as not done): no 戸袋, the apartment stairs still use alpha rails, the E-block fronts, and the carport roofs are not
   lit at night.

### Streets

1. SHOULD: **32 of 91 manholes have no visible lid.** `manhole()` in `streets_world.py` (`zl = z + rng.choice([0.0, 0.003, 0.011,
   0.014])`, line 446) puts the lid at road level in about a third of the cases, but the repair patch disc / square sits at
   z + 0.002 over the whole manhole. So the lid lies under the patch, and the player sees the steel frame ring with asphalt
   inside it, and no iron lid (`review2_road_decals.png` top left; manholes sit in the middle of every road).
   Fix: `zl = z + rng.choice([0.004, 0.006, 0.011, 0.014])` (always above the patch at +2 mm and the seal at +3 mm), or cut the
   patch into a ring.
2. SHOULD: **gutter runs overlap at lane junctions, and the grates z-fight with lids and kerbs.** At 11 lane sites and 8
   Pref Rd 2 sites, one U-gutter's lids lie across the other gutter's lids or grate, coplanar at -0.028 m: 144 + 94 grate faces,
   0.38 m². Sites include (-8, 37), (-4, 35), (-5, -21), (-2, -26), (72, -41), (174, -77), (239, -32), (321, 26), (178, -83).
   The crossing lids cut diagonally over a grating (`review2_road_decals.png` bottom left, at 2 m).
   Fix: at a junction, end the side gutter at the through gutter's wall and put one square catch basin with a grate at the
   corner, or at least drop the lids and grates of the shorter run inside the other run's footprint.
3. SHOULD: **the Pref Rd 2 blue bicycle arrows lie on the white edge line and on the gutter apron / grate, coplanar at +8 mm**
   (432 face pairs with `IW_Mark_White`, 81 with `IW_Grate_Steel`, 24 with `IW_Gutter_Apron`; e.g. (177.0, -83.2)). In Unity that
   is a white / blue flicker along the edge line, and an arrow painted over a catch-basin grate is wrong anyway
   (`review2_road_decals.png` top right). Pre-U1 had 16 such pairs, so the grate part is new.
   Fix: place the arrows in the lane, 0.15-0.3 m inside the edge line and clear of grates, or give each paint layer its own
   height (+8 / +9 / +10 mm).
4. NIT: paint over paint at crossings is still coplanar at +8 mm: Orange / White 41, Green / White 32, Ochre / White 22 face
   pairs. It is inherited (pre-U1 also), but now that paint is raised it costs one line: a crossing layer 1 mm higher.
5. NIT (inherited, not U1): `Prop_LockPlate`: the yellow / black stripe faces are inside-out (normal (0, -0.64, -0.77) on the
   upper slope; 72 % of the stripe hits from above are back faces, same in `2849cb0`). In Unity the flap's stripes will be
   missing. `Prop_BicycleShelter*` roofs are single-sided: from under the shelter you see the sky.
6. NIT: the 1.5 mm decal stack (round-1 NIT 4) is still to be judged in the Unity capture.

### Nature

1. SHOULD: **the weeping willow at the station plaza reads as tents or curtains on rails.** The 4-5 scaffold limbs are thin,
   straight, bare polylines high up, and the 360 strands hang from them in flat sheets. From the plaza the crown is three or
   four A-shaped curtains with straight top edges and sky between them, and no crown mass. The trunk is about 0.15 m for a
   6 m tree (`review2_willow.png`; the owner's own `nature_bamboo_r2.png` shows the same shapes). It is the one tree at a
   spawn view.
   Fix in `tree_willow`:
   - Trunk radius about 0.035 x H at the foot (0.2-0.25 m), with a short bole.
   - Many more second- and third-order arching twigs (20-40), so strands start at many heights; the scaffolds should not be the
     only hangers.
   - A low-alpha "crown" shell of short strand cards over the top, so the silhouette is a rounded dome.
   - Strands 1.5-3 m long with varied lengths; no strand starts on a straight bare segment longer than 0.5 m.
2. NIT: the bamboo kit (`nature_bamboo_r2.png`) has large, broadleaf-like leaf clusters. Japanese 孟宗竹 / 真竹 read as fine,
   feathery foliage high on bare culms. I could not get a clean in-world view of the mound bamboo (it is behind the retaining
   wall and the broadleaf edge), so this is from the kit render only.
3. NIT: 84 visible coplanar pairs of `IW_Nature_WeedAtlas` (flat moss strips / tufts) on `IW_Kerb_Concrete`, gutter lids and
   grates (the `Site.fix` snap puts flat cards exactly on the surface). Lift flat cards 2 mm.

### Lead (integration / tools)

1. SHOULD: **`preview.py` draws every car twice.** `Kit.__init__` (`preview.py:275`) keeps all mesh objects of a kit FBX, so each car
   is placed as LOD0 + LOD1 together. LOD1's flush, opaque `IW_Car_GlassLOD` then covers LOD0's inset transparent glass, and both
   shells z-fight in the preview. My renders hide `*_LOD1`. The lead's spawn previews made after round 2 misrepresent the cars.
   Fix: in `Kit`, keep only the `*_LOD0` mesh when a kit has `_LOD` meshes (Unity shows one LOD at a time). The clearance checker
   should be checked for the same thing (it measures the body box from the FBX; LOD1 is inside LOD0, so it is harmless there).
2. NIT: the new `.meta` files and the Unity-touched prefabs (`git status`) need committing after the import that is running now.
3. NIT (bake, round-1 I5): when the bake is done, check the small `*_detail` parts and the `*_decal` objects for lightmap seams.
   Contact shadow and oil-stain decals should be `ShadowCastingMode.Off` and probe-lit.

---------------------------------------------------------------------------------------------------------------------

## Numbers (my measurements)

- **Triangles**: world chunks 1 338 292 (largest `Nature_MoundTrees` 140 386, `Bldg_BackLanes` 138 516; all < 300 k). Assembled
  instances (LOD0) 1 057 076, of which cars 802 830. **Whole world 2.40 M** (< 4.5 M). LOD1 adds 137 624, but Unity never draws it
  together with LOD0.
- **Kit pieces**: cars 9 082-15 160 (< 20 k); largest non-car `Tree_Ginkgo` 7 792 (< 8 k).
- **Materials**: no kit or chunk slot is missing from the registries. The assembly logs no MAGENTA. `Prop_Instances.json` has
  140 entries, all FBX present, and no material swap misses its slot.
- **Albedo** (big surfaces, against `4a79e4b`): no `Bldg_*`, `Streets_Asphalt*`, pavement or wall `_Color.png` changed in round 2.
  `Bldg_RoofSlate` 0.5744 = `Bldg_RoofTile` 0.5744. `Streets_Asphalt2` 0.311 vs Asphalt 0.301 (+3 %). LeafAtlas luma (alpha > 0.5)
  0.237 -> 0.225 (-5.3 %), PlantAtlas 0.335 -> 0.338 (+0.8 %). All within ±8 %. Leaf coverage fell 0.44 -> 0.32 (airier crowns),
  which is not an albedo change, but watch the walk means.
- **Clearance**: `check_clearance.py` PASS (60 cars, 0 hits). Wires: 0 building hits above 5.75 m.
- **Back faces**: the only kit pieces with a real culled-face problem are `Prop_LockPlate` and the bicycle-shelter roof (both
  inherited). Car hits on `IW_Car_Detail` (3-8 %) are rays through the windows onto the inward-facing headliner and door cards:
  correct.

## What is genuinely good (keep it)

- **Cars**: the step from round 1 is large. Recessed lamps with projectors, grilles in real openings, plates that read right, tyres
  inside the arches, privacy glass, interiors through the glass, believable stance on the pads (`review2_car_fronts.png`,
  `review2_car_rears.png`). In a lane with a kei truck under a carport and a hatch on a jointed pad
  (`review2_yards_carports.png`), the cars no longer look like props.
- **Yards**: the coursed block walls with capping, pierced rows and steel fences; the gate pier with intercom, blank plate,
  mailbox and lamp; sliding gates; jointed pads with oil stains; aluminium carports. This is exactly the eye-level Japanese
  suburb texture RESEARCH asked for, and it is everywhere in the back lanes now (`review2_yard_gate.png`).
- **Streets**: wire routing is clean (no wire through a building), service drops end on wall hooks, the LED arm lamp and the
  lantern posts are real objects now, and the raised worn paint gives the road edge a lip (`review2_eave_pole_lamp.png`).
- **Nature**: the Kaizuka junipers finally read as junipers at 3 m. The ginkgo has the bulk and the chichi of an old shrine tree.
  The weeds stay out of cars and sit on the real surfaces.
- **Process**: the layout owner's `check_clearance.py`, the vehicles owner's in-build wheel-winding test and the streets owner's
  `wirecheck` turn the round-1 findings into checks that run on every rebuild. Extend the first one to all props (Layout 1).
