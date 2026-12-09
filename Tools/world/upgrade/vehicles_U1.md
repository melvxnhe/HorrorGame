# Vehicles U1 (asset upgrade round 1, 2026-12-09), owner: vehicles

Files: `Tools/world/blender/streets_cars.py` (generator, hooks unchanged), `Tools/world/textures/streets_cars_textures.py` (new),
`Assets/Iwatsuki/Art/Kit/Prop_KeiCar*.fbx`, `Prop_Minivan*.fbx`, `Prop_Car_Hatch*.fbx`, `Assets/Iwatsuki/Art/Textures/Streets_CarDetail/`,
`Streets_CarLamps/`. Renders: `Captures/world/upgrade/vehicles_*`. Built by `streets_build.py --notex` (passes, budget check ok).
Textures: `/home/user/bpyvenv/bin/python Tools/world/textures/streets_cars_textures.py` (not called by streets_build; run it with the textures pass).

## Method (RESEARCH R1.7)

One parametric generator (`Car`) for all types. Body = loft of 27-point ring sections at 50-70 stations along the length:
side profile from three monotone curves (top, belt line, side bottom), plan view from corner radii and tumblehome, nose rake.
The wheel arches are in the rings: the side bottom follows the arch circle (radius tyre + 45 mm) and a black liner wall + top
closes the well, so the gap above the tyre is dark (R1.2). Regions of loft faces are then inset (bmesh `inset_region`):
bonnet and door shut lines (2 x 5 mm, 4 mm deep, dark), side glass set 13 mm in with a 16 mm rubber ring, windscreen with a
50 mm black frit band, rear glass 12 mm in. Lamps, grilles, plates, reflectors, shut lines and bumpers are wrapped on the
body outline at their own height (they follow the corner radius and rake). Bumpers: swept 7-point profile, 32 mm proud,
black lower lip. Wheels: lathed tyre (sidewall bulge 4-6 mm past the flange, 75 % flat tread, 6 mm contact flattening),
wheel face 20-45 mm inside the sidewall; hubcap dome, steel disc, or 6-spoke alloy with a dark barrel + brake disc behind.
Interior: floor, door cards, headliner, dashboard with instrument hood, seats with headrests, steering wheel on the RIGHT.
Shading: all faces smooth, edges sharp above 38 deg and at every material border (FBX exports normals; Unity imports them,
IwImportRules `importNormals = Import`). Checked: FBX round trip shades the same; Workbench render with backface culling
from 5 views shows no missing faces (Unity culls backfaces). End caps are horizontal strips, not ngons (an ngon is
non-planar under the nose rake and cut through the grille); wrapped pads get a row every 5 cm for the same reason.

## Types and kit names (dimensions R1.1, profiles R1.3, tyres R1.2)

| FBX | Type | L x W x H body (m) | Wheelbase / track | Tyre (dia) | Wheels / options | Tris |
|---|---|---|---|---|---|---|
| Prop_KeiCar | kei tall wagon, rear sliding doors, rail slot | 3.395 x 1.475 x 1.79 | 2.52 / 1.305 | 155/65R14 (0.557) | hubcap | 12 498 |
| Prop_KeiCar_T2 | same | same | same | same | alloy, mirrors folded, front wheels 12 deg | 12 722 |
| Prop_KeiCar_B | kei height wagon, 4 hinged doors, raked tailgate | 3.395 x 1.475 x 1.65 | 2.46 / 1.295 | 155/65R14 | hubcap | 12 124 |
| Prop_KeiCar_B2 | same | same | same | same | alloy, folded, -10 deg | 12 348 |
| Prop_KeiCar_Van | kei van, semi-cab-over, high roof, sliding doors | 3.395 x 1.475 x 1.88 | 2.43 / 1.305 | 145/80R12 (0.537) | silver steel, black bumpers | 12 628 |
| Prop_KeiCar_Truck | kei truck, cab-over, bed floor 0.65, drop sides 0.29, guard frame | 3.395 x 1.475 x 1.765 | 1.905 / 1.30 | 145/80R12 | silver steel, 8 deg | 9 064 |
| Prop_Minivan | mid minivan, 2 sliding doors, 3 seat rows | 4.695 x 1.73 x 1.895 | 2.85 / 1.50 | 205/60R16 (0.652) | alloy, folded | 14 230 |
| Prop_Minivan_2 | same | same | same | same | hubcap, -12 deg | 14 006 |
| Prop_Car_Hatch | 5-door compact | 3.95 x 1.695 x 1.495 | 2.55 / 1.49 | 185/60R15 (0.603) | hubcap | 12 852 |
| Prop_Car_Hatch2 | same | same | same | same | alloy, folded, 10 deg | 13 076 |

Measured bounds: length over bumpers + plates = L + 23 mm (overhangs are compressed by the bumper thickness, wheelbase exact);
height = H + 35 mm roof antenna fin. Width incl. mirrors 1.89 (kei), 1.97 (minivan); folded 1.71. Budget 20 k max, target 6-15 k: all in.

## Layout mapping (`plan_instance`, deterministic by id hash + variant; layout colour always kept)

Prop_KeiCar (44): white -> kei truck (or van) about 2 in 3, silver -> kei van 1 in 3 (work vehicles white/silver, R1.4); the rest
tall wagon ~65 % / height wagon, half of each the alt variant. Prop_Minivan (16): 1 in 4 compact hatch, else minivan.
Result on today's layout: KeiCar 16, T2 14, B 5, B2 2, Truck 4, Van 3; Minivan 5, Minivan_2 7, Hatch 2, Hatch2 2.
No colour in the layout -> R1.4 weights (`KEI_MIX`, `WORK_MIX`, `VAN_MIX`); today every layout car has a colour.

## Materials (8 per car; registered from streets_cars.py via `streets_lib.reg`, override verified in streets.json)

| Name | What | Notes |
|---|---|---|
| IW_Car_Body (+ IW_Car_Body_<Colour>) | paint, swap slot unchanged | R1.4 values: pearl white (0.86,0.86,0.83) s0.75, black (0.04,0.04,0.045) s0.8, silver m0.6, ... (overrides streets_lib values) |
| IW_Car_Glass | windscreen, front side glass | **transparent 0.42**, tint (0.16,0.19,0.2), smoothness 0.95 |
| IW_Car_GlassPrivacy | rear side + rear glass (new) | **transparent 0.78**, near black (R1.3 privacy glass) |
| IW_Car_Trim | rubber, gaps, liners, under-body, pillars, tyres' black parts | (0.045,0.045,0.048) s0.3 (darker than before) |
| IW_Car_Detail (new) | atlas: wheels, tyre sidewall/tread, plates, grilles, lenses, chrome | Streets_CarDetail _Color + _Normal 1024 |
| IW_Car_Headlamp (new) | headlamp lenses | Streets_CarLamps _Color + _Normal 512; **emission off**; night pass can light this name |
| IW_Car_TailLamp (new) | tail lamps, third brake lamp | same texture, emission off |
| IW_Car_Interior (new) | seats, dash, cards, headliner | (0.12,0.12,0.125) s0.12 |

IW_Car_Parts and IW_Car_Wheel stay in the registry (streets_lib) but are no longer used by any car. Plates: 330 x 165 mm (R1.5),
yellow for kei, white/green text for the others, top line blank, bottom line "お ・・・7" (never-issued kana + dots), rear seal cap.

## Renders (Cycles, sun + flat sky, 32 samples; same cameras before/after: 3/4 front at 1.6 m, side, 3/4 rear, kerb row)

`Captures/world/upgrade/vehicles_{front34,side,rear34,row}_{before,after}.png` (Prop_KeiCar, Prop_KeiCar_B, Prop_Minivan),
`vehicles_newtypes_after.png` (van, truck, hatch), `vehicles_row_mixed_after.png` (5 mixed cars along a kerb, 960x540),
`vehicles_detail_after.png` (close 3/4 front of the alloy tall wagon). The "before" cars were built from the pre-upgrade code
(the committed FBX are LFS pointers here).

## Known gaps / for round 2

- Compact hatch is the weakest silhouette: thick body-colour C-pillar, no rear quarter glass, rear end a bit bulbous.
- Headlamp lenses are textured pads 8 mm proud with a dark bezel, not a recessed lens with a modelled reflector; in shade they read dark.
- No LOD1/LOD2 (R1.7 suggests 2-3 k / 400-800 tris); the old 442-tri boxes would make a LOD2 if the unity owner wants LOD groups.
- Glass is single-sided (far-side glass seen from inside the car is culled); transparent submesh per car = 60 transparent draws.
- No dirt gradient on lower body (R1.4 dirt), no fuel flap, no roof rails/carriers, no two-tone roofs.
- Truck: no ladder rack, plain bed (no load); bed gates are body colour (typical), guard frame bars are boxes.
- streets_cars_textures.py is not called by streets_build.py (streets owner's file); the lead's texture pass must run it, or the
  streets owner can add `import streets_cars_textures; streets_cars_textures.main()` next to `streets_textures.main()`.

## Round 2 (2026-12-09, fixes for REVIEW_U1_1 "Vehicles" and "Integration" 1(a))

Built by the full `streets_build.py` (textures + kit + world, exit 0, budget check ok). Renders from the exported FBX (LOD0 unless
noted), Cycles 24-32 samples, back faces culled, registry transparency applied. The round-1 render script was not kept; the cameras
were rebuilt to match the round-1 framing (same car, same side, kerb on the car's left).

| Review item | Fix |
|---|---|
| MUST 1 wheels inside-out | `CarMB.lathe` normal sign fixed (`want = radial * dt - axis * dr`). New `wheel_winding()` ray test (axial outer side, inner sidewall band, radial tread; faces of each wheel cylinder isolated) runs on LOD0 and LOD1 of every car inside `CarKit.to_objects`, so every `streets_build` checks it and stops (`SystemExit`) below 0.95. Result on the exported FBX: 40/40 wheels LOD0 and LOD1, front-face fraction 1.000 on all straight wheels, worst 0.976 (steered front wheels: rays grazing the flattened contact patch). Sanity: the same test on a fully flipped mesh gives 0.000. |
| MUST 2 rear plates mirrored | `plate()` flips u at the rear. `vehicles_rears_r2.png`: tall wagon, minivan, hatch read "お ・・・7", seal cap on the viewer's left bolt. |
| MUST 3 headlamps | Real recesses: the body loft is cut with an exact boolean (`Car.cut`, cutters wrapped on the body outline, `cut_specs`). Headlamp: 16 mm deep recess whose top follows the bonnet edge and wraps 90-140 mm round the corner; lens 12 mm inside the body surface, 7 mm dark gap all round (floor and lens sides), no proud frame; a modelled projector unit (chrome barrel, lens disc, atlas cell `proj`) at the painted cup. Tall wagon: nose raised (bonnet 1.02-1.07, R1.3), lamp top 0.985 inner / 0.95 outer, 0.20 tall. Height wagon: new horizontal wrapping lamp 0.12 tall (`head_wide` atlas cell: projector cup + fluted horizontal reflector + amber), so its face differs from the tall wagon (NIT 9). Grille: an opening 22-28 mm deep with the grille texture on its floor (no pad). Tail lamps: 12 mm recess, lens 5 mm in, 6 mm gap (were 10 mm proud). Rear plate: 22 mm recess in the tailgate, plate lamp in its top. |
| SHOULD 4 hatch nose | The ripple was the roof clamp `T = max(top, belt + 0.06)` at the nose: profiles now keep top >= belt + 0.062 everywhere. Bonnet 0.95 m long, 0.85-0.90 high, front face straight down to the bumper (rake 0.06); slim upper grille slot; lower grille 0.90 x 0.18 m, 28 mm deep, in the bumper (rectangular, not trapezoid); plate on a black plinth in front of it; rear quarter glass (privacy) behind the rear door. |
| SHOULD 5 rear bumper / arch, tyre inset | Bumper sweep ends per profile row 30 mm before the wheel-arch circle at that height (front and rear), so the side end follows the arch; the end caps' lowest strip under the bumpers is under-body black (was a white apron). Tyre outer face 22 mm inside the body side: visual track `min(track, W - 0.052 - tyre width)` = kei 1.268 (catalogue 1.305), minivan 1.473 (1.50), hatch 1.458 (1.49): **deviation from R1.1 for the look, lead to log in DECISIONS**. Arch liner wall moved in to stay clear of the steered tyre. |
| SHOULD 6 minivan front | Bonnet 0.99-1.05, flat to the cowl; grille is a 28 mm deep opening with a dark honeycomb floor and three chrome bars inside the opening. |
| SHOULD 7 performance | LOD1 per car (`<name>_LOD1`, exported with `<name>_LOD0` in the same FBX through the lead's `to_objects` hook): coarse loft (~45 stations, 9-point half ring), flush opaque glass `IW_Car_GlassLOD` (new, registry), flush lamp/grille decals, 12-sided wheels with one face disc, no interior, handles, wipers, under-body parts. `IW_Car_Trim` and `IW_Car_Interior` faces are folded into the `IW_Car_Detail` atlas (flat swatches `black`, new `interior`): LOD0 6 materials (truck 5), LOD1 5 materials, LOD1 has no transparent material. Kept names: IW_Car_Body (swap slot), IW_Car_Glass, IW_Car_GlassPrivacy, IW_Car_Headlamp, IW_Car_TailLamp. |
| NIT 8 collider width | `CarKit.collider` holds the body box (body width + 0.05, mirrors ignored, height clipped at 2.2, Unity kit frame) - e.g. kei 1.525 x 1.825 x 3.418. **Needs the lead/streets owner:** `streets_kit.build` still calls `footprint_collider(LOD0)` (mirror-wide, 1.89 m); one line there, `colliders[name] = getattr(m, "collider", None) or footprint_collider(ob)`, applies it. |
| NIT dirt band, truck ladder rack | Not done (a dirt band needs a second body material or vertex colours; the colour swap slot stays one material). |
| Integration 1(a) | `plan_instance`: `FIT_HATCH` = pr_minivan_007-010 (reviewer-tested) plus a general deterministic rule: a minivan whose 4.73 x 1.83 m body rectangle overlaps a layout building footprint while the hatch's does not becomes a hatch (`car_clashes`, SAT test on `layout.buildings`). On the layout as nudged by the layout owner at build time the rule itself fires only for 010 (on the earlier positions also for 006, 012, 013); the list covers 007-010 regardless. Kit mix now: KeiCar 16, T2 14, B 5, B2 2, Truck 4, Van 3; Minivan 5, Minivan_2 3, Hatch 2, Hatch2 6. No kei car overlaps a building rectangle. Yard walls / gate posts are not in the layout, so the lead's clearance check (review 1(b)) is still needed. |

Triangles (LOD0 / LOD1), budget 20 k: KeiCar 13 402 / 2 294, KeiCar_T2 13 626 / 2 294, KeiCar_B 12 882 / 2 184, KeiCar_B2 13 106 / 2 184,
KeiCar_Van 13 188 / 2 108, KeiCar_Truck 9 082 / 1 570, Minivan 15 160 / 2 642, Minivan_2 14 936 / 2 642, Car_Hatch 13 646 / 2 472,
Car_Hatch2 13 870 / 2 472. (The boolean recesses cost ~1.5 k; paid back by 14 instead of 18 arch stations, 0.18 m loft spacing,
coarser bumper sweeps and one bench per rear seat row.)

Textures (`streets_cars_textures.py`, run by `streets_build`): CarLamps atlas re-packed (head_round 128 px, new `head_wide`, `proj`);
CarDetail gets an `interior` swatch. Small-part atlases only, no big-surface albedo involved.

Note for the lead (Unity): `IwWorldConfig.KitLod0ScreenHeight = 0.22` switches a 1.8 m kei car to LOD1 at about 7 m (FOV 60). LOD1
has flush lamps and no interior; 0.10-0.12 (13-15 m) would hide the switch better.

Renders: `Captures/world/upgrade/vehicles_{front34,side,rear34}_r2.png` (KeiCar, KeiCar_B, Minivan; 3 x 480 x 270),
`vehicles_row_r2.png`, `vehicles_row_mixed_r2.png` (960 x 540), `vehicles_wheels_r2.png` (hubcap / steel / alloy close-ups),
`vehicles_rears_r2.png` (straight rear close-ups, readable plates), `vehicles_fronts_r2.png` (all six faces), `vehicles_lod1_r2.png`.

Known gaps after round 2: the hatch is still an upright, slightly 1990s silhouette (tall glasshouse at real 1.495 m height); lower
grilles are rectangles, not trapezoids; no dirt band, fuel flap, ladder rack; glass single-sided (unchanged).
