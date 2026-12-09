# REVIEW U1, round 1 (independent reviewer, 2026-12-09, HEAD cd5d089)

**Verdict: NEEDS ROUND 2.** Six MUSTs: two vehicle generator bugs (every wheel inside-out, every lofted rear plate mirrored), the
toy-like headlamp pods on every car face, and three ways parked cars clash with the world (walls/gate posts, trees/pots, kerb).
Buildings, streets and nature are a clear step up and have no MUST. After the car fixes, one more review round should be enough.

## How this was checked

- Read PLAN.md, RESEARCH.md (sections 1-5) and the four `*_U1.md` reports. Looked at all 59 before/after renders in this folder.
- Own integrated renders: the whole world assembled with `preview.py`'s own functions (`build("evening")`, saved once to a .blend),
  Cycles, 960x540, 16 samples: the 5 spawns plus about 25 close-ups at eye height 1.6 m. A few close-ups use a day-like sun so the
  forms are easier to judge. **Note:** `preview.py` ignores the registry `"transparent"` field, so car glass, vending glass and
  `IW_Contact_Shadow` show as opaque (vending windows grey, wall-foot decals as black bands). I patched that in my render script
  (alpha = texture alpha x `transparent`). The black weed rectangles in `streets_u_wall2_after.png` and the black strip in front of
  the origin block wall disappear with the patch: they are preview artefacts, not asset bugs.
- Isolated car study: every car FBX imported into a scene, registry materials, back faces culled (as Unity Standard does),
  3/4 front, 3/4 rear, wheel and straight-rear views.
- Geometry checks with bpy/BVH: car boxes against `b_*` meshes, `Streets_Walls`, `Streets_Poles` and vegetation; wires and poles
  against buildings (also against the HEAD~1 FBX taken from LFS); a ray test of face winding on every wheel; triangles and surface
  areas per chunk; albedo means of the changed textures (old ones from HEAD~1).
- Kept renders: `Captures/world/upgrade/review1_*.png` (15 files).

---------------------------------------------------------------------------------------------------------------------

## Vehicles (owner: vehicles; `Tools/world/blender/streets_cars.py`)

1. **MUST: every wheel is inside-out. In Unity they will be culled to black holes.** In all 10 car FBX, all 40 wheels have the
   outer tyre sidewall and the wheel face (hubcap, steel disc, tread, and the dark back plate behind the alloy) wound facing the
   car. Seen from outside, these are back faces. The ray test from outside on each wheel disc finds front faces / back faces as
   follows: hubcap and steel types 0 / about 315; alloy types about 42 / 270 (only the spokes, which are made by `m.poly(..., out=)`,
   face the right way). Unity's Standard shader culls back faces. The result is black discs where the hubcap and steel wheels should
   be, and alloy spokes floating over a see-through drum. This is the most common wheel type in the layout (KeiCar, B, Van, Truck,
   Minivan_2 and Hatch use hubcap or steel).
   Evidence: `review1_car_wheels_culled.png` (top: KeiCar and Van 3/4 front, the wheels are black; bottom: hubcap close-ups, an
   empty black drum); `review1_car_keicar032_day.png` (in the world, front wheel black). The report says "Workbench render with
   backface culling ... shows no missing faces", but that is not what the culled renders show.
   Cause: `streets_cars.py:167` in `lathe()`: `want = radial.normalized() * (-dt) + ax.normalized() * dr` has the wrong sign.
   Fix: `want = radial.normalized() * dt - ax.normalized() * dr`. Then the tread faces +radial, the outer sidewall and the face
   +axis, and the inner sidewall -axis. Re-run the ray test (front faces >= 95 % on every wheel disc) and add it to
   `streets_build.py` as a check.
2. **MUST: the rear number plates are mirrored** on every lofted body (tall wagon, height wagon, van, minivan, hatch). The text
   reads "7・・・お" mirrored. Only the truck plate (`m.panel`) is right. Players walk past car rears all the time, and mirrored
   kana is an instant "game bug" read.
   Evidence: `review1_car_rearplate_mirrored.png` (KeiCar left, Minivan right).
   Cause: `plate()` (`streets_cars.py:715-718`) wraps the plate with the same s -> u mapping on both ends. Seen from behind, +s runs
   to the viewer's left. Fix: `flip_u=(end == "r")` on the plate pad. The tail lamps already do this. The seal cap at s = +0.105 is
   already on the viewer's left and can stay.
3. **MUST: the headlamps are stuck-on "goggle" pods, not lamps in a body.** On every type the lens is a pad 10 mm proud of the body,
   inside a black bezel pad 12 mm larger all round and 4 mm proud (`front()`, `streets_cars.py:691-698`). With the slat-grille pad
   between them, every car face reads as a toy or 1990s cartoon. The human asked for "more realistic cars". Japanese drivers mostly
   reverse into home pads, so the face is exactly what the player sees from the lane.
   Evidence: `review1_car_fronts.png` (all six types), `vehicles_detail_after.png`.
   Fix (R1.3 "Glass and light units", R1.6 #9):
   - Recess the lens instead of raising it: inset the loft faces of the lamp area like the glass (lens 8-15 mm behind the body
     surface) with a thin dark gap of 6-8 mm (not a 12 mm black frame).
   - Let the lamp's top edge follow the bonnet shut line, and wrap 80-120 mm round the corner.
   - Tall wagon: lamp top at 0.95-1.0 m (now 0.905), lamp height 0.18-0.22 m (now 0.165).
   - Put the grille in an opening 20-30 mm deep, not on a proud pad.
   - Inside the recess, a reflector cup or projector cylinder (2 cylinders, 60 mm) is cheap and reads at 3 m.
4. **SHOULD: the hatch nose is a blob.** The bonnet has a visible ripple at its front edge, the lamp pods stick out of the bonnet
   corners, and there is no upper grille opening. The cabin over it is a tall box. Today there are 4 hatches; if the
   integration fix below moves 4 more minivan slots to the hatch, it becomes a common car. Evidence: `review1_car_fronts.png`
   bottom right; crop of the 3/4 front in the review notes (`/tmp/review/cars/crop_hatch_f34.png`, not kept).
   Fix: bonnet 0.9-1.0 m long, top 0.85-0.9 m, falling straight to the bumper; a trapezoid lower grille 0.9 x 0.18 m, 30 mm deep;
   rear quarter glass behind the C-pillar (the creator already noted the thick C-pillar).
5. **SHOULD: there is a clash at the rear bumper and rear arch, and the tyres are flush with the body.** On the tall and height
   wagons the wrapped rear bumper end makes a jagged dark notch where it meets the rear arch (`review1_car_rears.png`, first two
   tiles, low rear corner). The tyre's outer face is flush with the body side: track 1.305 + 0.155 tyre = 1.46 m, against a
   1.475 m body. Fix: end the bumper sweep 30 mm before the arch circle; set the tyre's outer face 15-25 mm inside the body side
   (R1.2: the face sits inside the arch lip).
6. **SHOULD: the minivan front.** The chrome grille is a proud "cage" pad, and the bonnet bulges up to the base of the windscreen,
   which reads as a 1990s van (`review1_car_fronts.png` bottom centre). Fix: grille recessed 20-30 mm with the bars inside the
   opening; bonnet top 1.0-1.05 m flat to the cowl (R1.3).
7. **SHOULD (with the lead): performance.** The 60 cars are 758 k of the world's 2.0 M triangles (38 %). Each car has 8 materials:
   480 draws, plus 120 transparent draws. Fix: a LOD1 of 2-3 k triangles (no interior, glass opaque dark, merged panels) and a
   LODGroup in `IwWorldBuilder.Kit` at about 25 % screen height; merge `IW_Car_Interior` into `IW_Car_Trim` (2 tones in the Detail
   atlas).
8. NIT: the `Prop_Colliders.json` car boxes include the unfolded mirrors (KeiCar 1.89 wide, Minivan_2 2.15, Hatch 2.10). That is an
   invisible wall about 0.2 m outside the body over the full height. Use the body width plus 0.05.
9. NIT: tall wagon and height wagon have the same face. Give the height wagon horizontal lamps (0.12 tall, wrapping) for variety.
   Other small items: no truck ladder rack, no lower-body dirt band (R1.4).

## Buildings (owner: buildings; `buildings.py`)

1. SHOULD: **the 500+ front-yard block walls are not upgraded.** Priority 6 was only delivered on the 2 layout walls. The walls the
   player actually walks past in every lane are still flat textured slabs (`IW_Bldg_BlockWall`) with no coursed joints, no capping
   overhang and no footing (`buildings_facade_after.png` bottom; `review1_clip_minivan012_yardwall.png` left). Fix: call the
   streets helper `block_wall` (or a copy at the same numbers) for the street faces of core-zone yard walls: 4 mm recessed bed
   joints every 0.2 m, capping 25 mm over each side and 60 mm tall, footing 50 mm proud, and the gate piers as 0.3-0.4 m block
   or tile piers with a cap.
2. SHOULD: **the parking pads do not fit the cars on them** (ties into integration 1). Pads behind gate piers are often 4.0-4.3 m
   deep, against a minivan of 4.72 m. Fix: when the layout has a car prop on a yard, make the pad depth at least the car length
   + 0.3 m, and leave out the gate pier and the yard wall segment on the drive side. Japanese pads are open to the lane: a wall
   across the pad is wrong anyway.
3. SHOULD: **window shutter box and rails against a pole at the origin spawn.** The `b_origin_garage` shutter box and guide rails
   at 4-6 m run into `pole_r122_L01` (0.4, 7.53). Overlap test: pole detail and garage detail between 2.2 and 5.5 m
   (`review1_pole_garage_shutterbox.png`). This is the Street View spawn. Fix: drop the shutter box and rails on a window whose
   opening is within 0.6 m of a layout pole (or ask streets to stand the pole 0.35 m further out).
4. SHOULD: R§2.5 entrance items are still missing: gate posts with intercom, mailbox and blank nameplate; carport posts; pad
   expansion joints and oil stain. These are eye-level clutter at every house.
5. SHOULD: wall corners are still sharp boxes. Add corner trims on siding houses (60-80 mm L-trim, 10 mm proud), or a 10 mm
   bevel on the wall corners: the low sun then draws the corner line.
6. NIT: there are no 戸袋 pockets (stated); the apartment stairs still use alpha rails; `IW_Bldg_ACFront.mat` is a leftover.

## Streets (owner: streets; `streets_world.py`, `streets_kit.py`)

1. SHOULD: **wires go through buildings.** 17 buildings are crossed by wire segments above 5.75 m (14 before U1, so mostly
   inherited). Examples: `b_rrd_00` at 10.1 m, `b_mound_apartment80s` at 12.0 m, `b_r122s_09` at 12.9 m, `b_r122n_06` at 7.9 m
   (through its new detail too). Fix: in `build_wires`, test every span against building footprints plus eave depth up to the
   roof height. A service drop ends at the wall, at 3.5-5 m; a through span that hits a building is re-routed over the ridge
   or dropped.
2. SHOULD: the garage pole at the origin spawn (see buildings 3): one of the two owners moves.
3. SHOULD: the road paint is still flat 8 mm planes with clean edges (stated). Stop lines and zebras want a 2-3 mm side face and
   an eroded alpha edge, because they are in the lower third of every frame.
4. NIT: the decal stack uses 1.5 mm steps (seal seams at +1.5 mm, trench at +3 mm, crack seal at +4.5 mm,
   `streets_world.py:530, 629, 631`). With the camera near plane at 0.1 m these may flicker beyond about 40 m. Check the Unity
   capture; if they flicker, use 4 mm steps.
5. NIT: the pierced-block circles are stretched into ellipses (stated). The open U-gutter troughs and catch-basin pits have no
   walking collider (the capsule dips about 5 cm).

## Nature (owner: nature; `nature_lib.py`, `nature_ground.py`)

1. SHOULD: **the Kaizuka juniper flame tufts read as flat cardboard triangles at 2-4 m** (`nature_wallbase2_after.png`; the five
   junipers along the origin lane). Fix: 3-4 crossed cards per tuft with 30-45 degrees of random tilt around the twist axis, tufts
   0.25-0.35 m (now larger), twice as many, and a darker core card so the gaps are dark, not sky.
2. SHOULD: **the 1896 ginkgo landmark looks like a young tree** (18.9 m, open crown, `nature_kit_after.png`). Fix: double the spur
   clumps on the lower two thirds, add 2-3 heavy low limbs at 3-5 m, crown width 0.55-0.6 x height.
3. SHOULD: keep weeds out of car footprints. 12 cars have weed clumps through their sills (overlap up to 0.42 m above the car
   base). Fix: `build_weeds` skips points inside layout car rectangles (Prop_KeiCar 1.5 x 3.4, Prop_Minivan 1.8 x 4.7) + 0.3 m.
4. NIT: some cherry and broadleaf limbs show sharp polyline kinks and bare stubs that end in the air (`nature_cherry_after.png`,
   left limb). Use 2-3 more segments per bowed branch.

## Integration (lead, with vehicles, nature and buildings)

1. **MUST: parked cars go through buildings, yard walls and gate posts.** The new detailed cars make this glaring. Box test of
   each car body (body width x length, 0.3-1.2 m above its base) against the `b_*` meshes. The depth is how much the box must
   shrink per side to clear.
   - Minivans: `pr_minivan_007` 0.30 m, `008` 0.35, `009` 0.30, `010` 0.35, `011` 0.70, `012` 0.85, `013` (hatch) 0.45.
   - Kei: `pr_keicar_025` 0.35, `018` 0.25, `035` 0.25, `021` 0.20, `040` 0.15.
   - Grazing, about 0.05 m: `017`, `020`, `026`, `038`, `039`, `043`.

   Most of this was already in the layout before U1: the old 4.7 m minivan clashes at the same spots.
   Evidence: `review1_clip_minivan012_yardwall.png` (pier through the bonnet), `review1_clip_minivan007_wall.png` (nose in the
   wall), `review1_clip_minivan010_gatepost_day.png` (gate post through the nose, rear in the house wall).
   Fix:
   - (a) vehicles: a fit rule in `plan_instance`. `minivan_007/008/009/010` clear completely as `Prop_Car_Hatch` (tested).
   - (b) A clearance check in `streets_build.py` that lists every car box hitting a `b_*`, `Streets_Walls` or `Streets_Poles`
     mesh, so this cannot come back.
   - (c) For the rest (`011`, `012`, `013`, `018`, `021`, `025`, `035`, `040`), the lead decides: a layout nudge (layout v3 edit,
     0.3-0.9 m along the car axis) or a per-instance offset in `Prop_Instances.json`. The offset would also need
     `IwWorldBuilder.Kit` and `preview.py` support.
2. **MUST: trees and pots grow through cars.** Pine niwaki inside `pr_keicar_019` (1.76 m high), `020` and `021`
   (`review1_clip_keicar019_pine.png`: pads through the doors); potted plants inside 10 cars (`v_potted_022, 024, 031, 032, 035,
   042, 044, 045, 076`). Fix: the layout or vegetation owner removes or moves vegetation whose trunk or pot lies within a car
   rectangle + 0.3 m. Alternatively, `place_vegetation` / `IwWorldBuilder.BuildVegetation` skips them and logs a warning.
3. **MUST: two minivans straddle the Pref Rd 2 kerb.** `pr_minivan_015` and `pr_minivan_016` snap to the road (y 0.006), but half
   of each car is over the 0.15 m pavement. The pavement-side wheels sink 14 cm into the paving and the kerb runs through the
   body (`review1_clip_minivan015_kerb.png`). Fix: move them 0.6-0.8 m off the kerb into the lane, or onto the pavement as a
   whole (both are real, but not half and half).
4. SHOULD: `preview.py` (the lead's tool) does not support the registry `transparent` field (`Materials._make`), so the lead's
   previews show opaque grey vending windows and black wall-foot bands. Add the alpha mix (alpha = texture alpha x
   `transparent`, combined with the back-face test). That is 10 lines; my version is in `/tmp/review/render.py` (not kept).
   Also add `"detail"` to `preview.py`'s `NO_COLLIDER_TOKENS` so the ground snap matches `IwWorldConfig`.
5. SHOULD (verify in the bake): every chunk object is lightmapped, including the new `*_detail` objects (thousands of gutters,
   bars and brackets as tiny charts at 1.5 texels/m) and the transparent `Streets_Walls_decal`. Total area only grew 8-10 % per
   building chunk, so lightmap space is fine. The risk is seam and leak blotches on small parts. If the bake shows them, make
   `*_detail` and `*decal*` objects probe-lit (`receiveGI = LightProbes`, keep Contribute GI) and give the decal
   `ShadowCastingMode.Off`.
6. NIT (Unity): the new FBX (`Prop_Car_Hatch*`, `Prop_KeiCar_B2/T2/Truck/Van`, `Prop_Minivan_2`, `Prop_VendingMachine_Bins*`) and
   the new texture folders have no `.meta` yet. Unity creates them, so commit them after the first import.
   `streets_cars_textures.py` is not called by `streets_build.py`; hook it in, or the textures can go stale.

### Checked and fine (no action)

- Materials: the integrated assembly reports no MAGENTA / missing registry names. Every `Prop_Instances.json` `fbx` exists, and no
  material swap misses its slot.
- Budgets: world chunks 1.107 M, kit instances 0.89 M, total 2.0 M (< 4.5 M). Largest chunk `Nature_MoundTrees` 128 k
  (< 300 k). Car pieces 9.1-14.2 k (< 20 k).
- Albedo (big surfaces): no building or wall texture changed. `Streets_Asphalt2` is 0.311, against 0.301 for Asphalt (+3 %).
  `Bldg_RoofSlate` = RoofTile 0.574. LeafAtlas luma 0.237 -> 0.225 (-5 %) and PlantAtlas 0.335 -> 0.338 (alpha > 0.5 texels).
  All within ±8 %.
- Car ground contact: every car's lowest point equals the ground under it. Nothing floats.
- Walkability: the kerb is 0.15 m against `stepOffset` 0.3 (`IwWalker.cs:56`). `detail` and `decal` are in
  `IwWorldConfig.NoColliderTokens`. Building glass and doors stay in the collider mesh.

## What is genuinely good (keep it)

- Cars: proportions and stance per type match RESEARCH 1.1/1.3. The tall wagon, van and kei truck read correctly by silhouette at
  10-30 m (`review1_spawn_crossing.png`, `vehicles_newtypes_after.png`).
- Cars: dark arch liners and underbody, inset glass with rubber, interiors with seats and a right-hand wheel through the
  transparent glass. Plates use a safe never-issued kana with dots only.
- Buildings: the eave assembly (fascia, soffit, half-round gutter with brackets, swan-neck downpipes, scalloped J-tile eave row,
  ridge stacks) is exactly the sky silhouette RESEARCH asked for (`buildings_roofedge_after.png`, `review1_spawn_origin.png`).
- Buildings: windows with real openings, stepped panes, sills, guide rails, and grilles 85 mm off the wall on brackets. The real
  bar balcony railings cast stripe shadows.
- Buildings: AC units with a fan cavity, pipe duct and feet; water heaters and meters at true size.
- Buildings: the determinism trick (`CTX.urng`) kept every lit window and closed amado identical.
- Streets: poles are the best upgrade in the set: taper, real L crossarms, insulators, transformers with cut-outs, LV rack, step
  bolts, sleeve, guy guards, and cables routed by category (`streets_u_pole2_after.png`).
- Streets: kerb blocks with joints and rounded edges, the dished L-gutter apron with catch basins, and the concrete U-gutter
  lids with a grating every 12th unit give the lower third of every frame real scale (`review1_kerb_r122.png`).
- Streets: the coursed block wall with capping, buttresses and pierced row, and the vending machines with a recessed display and
  outlet, are convincing at 3 m.
- Nature: crowns with sky gaps and visible limbs (cherry, zelkova, mound wood edge); the mound canopy over the retaining wall at
  the mound spawn.
- Nature: August weeds at wall feet, kerb joints and pole bases at a believable density, nothing floating or buried in the
  integrated views.
