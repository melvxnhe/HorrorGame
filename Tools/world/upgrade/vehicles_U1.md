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
