# RESEARCH: real-world reference for the asset upgrade (depth, quality, cars)

Role: research. Written 2026-12-09 for the modelling agents of phase W (streets, buildings, nature owners).
Goal of the human: "add depth to the assets, improve asset quality overall, make more realistic cars".

Labels: **[V]** verified from the cited source (URL under the block). **[I]** inferred (arithmetic on [V] numbers,
photo knowledge, trade practice); check against photos if it matters. All lengths in **metres** unless marked mm.
Contract rules stay in force (WORLD.md, CLAUDE.md): no brands, no logos, no real plate numbers, free assets only,
every external asset in CREDITS.md, nothing from Fears to Fathom.

Current state that this document is measured against (read from `Tools/world/blender/streets_README.md`, 2026-12-09):
`Prop_KeiCar` 442 tris, `Prop_Minivan` 442, `Prop_VendingMachine` 30, `Prop_ACUnit` 66, `Prop_WaterHeater` 46,
`Streets_Poles` 53 poles in 11.9 k tris. Windows in `buildings.py`: frame proud of wall 5 cm, glass recessed in the frame.
World budget (WORLD.md): whole world under about 1.5 M tris, one chunk FBX under 150 k.

---------------------------------------------------------------------------------------------------------------------

## 0. The one-paragraph brief for modellers

The camera filter kills texture detail (240-row grain, 20-40 px colour smear) but keeps **silhouette, light/dark
breaks and contact shadows**. Every upgrade below therefore prefers: (1) correct overall proportions, (2) real
recesses and overhangs at the 2-20 cm scale (they cast the small shadows SSAO radius 0.25 cannot invent),
(3) bevels of 5-20 mm on every exposed hard edge so the low dusk sun draws a highlight line, (4) dark cavities
(wheel arches, under-body, grilles, panel gaps, gutters) modelled as geometry with near-black material.
Exaggerate sub-centimetre features about 2x (panel gaps 6-10 mm instead of 3-5 mm) so they survive the filter. [I]

---------------------------------------------------------------------------------------------------------------------

## 1. Cars

### 1.1 Dimension table (generic types; real models only cited for numbers)

Kei legal envelope since 1998: L <= 3.40, W <= 1.48, H <= 2.00, 660 cc. [V]
Source: https://en.wikipedia.org/wiki/Kei_truck

| Generic type (model used for numbers) | L | W | H | Wheelbase | Track F / R | Ground cl. | Tyre (std) | Label |
|---|---|---|---|---|---|---|---|---|
| Kei tall wagon, "super-height" (N-BOX 2023, FF) | 3.395 | 1.475 | 1.790 (4WD 1.815) | 2.520 | 1.305 / 1.305 | 0.145 | 155/65R14 (turbo 165/55R15) | [V] |
| Kei height wagon (Wagon R 2017 FA) | 3.395 | 1.475 | 1.650 | 2.460 | 1.295 / 1.300 | 0.150 | 155/65R14 | [V] dims; tyre [I] |
| Kei hatch (Alto 2021 L) | 3.395 | 1.475 | 1.525 | 2.460 | 1.295 / 1.300 | 0.150 | 155/65R14 | [V] |
| Kei truck, cab-over (Carry KC 2017) | 3.395 | 1.475 | 1.765 | 1.905 | 1.305 / 1.290 | 0.160 | 145/80R12 LT (older 145R12 6PR) | [V] |
| Kei van, semi-cab-over (Every Join Turbo high roof) | 3.395 | 1.475 | 1.895 | 2.430 | 1.310 / 1.290 | 0.145 | 145/80R12 LT | [V] dims; tyre [V] for Hijet Cargo |
| Kei van (Hijet Cargo Cruise Turbo high roof) | 3.395 | 1.475 | 1.875 | 2.450 | 1.305 / 1.300 | 0.160 | 145/80R12 80/78N LT, 12x4J | [V] |
| 5-door compact (Yaris Hybrid X 2WD) | 3.950 | 1.695 | 1.495 | 2.550 | 1.490 / 1.485 | 0.140 | 185/55R16 (other grades 175/70R14, 185/60R15 [I]) | [V] |
| Small minivan, 2 sliding doors (Freed AIR FF 2024) | 4.310 | 1.695 | 1.755 | 2.740 | 1.480 / 1.485 | 0.135 | 185/65R15 | [V] |
| Mid minivan, 2 sliding doors (Voxy 2022 S-G) | 4.695 | 1.730 | 1.895 | 2.850 | 1.500 / 1.515 | ~0.13-0.16 [I] | 205/60R16 | [V] |
| Mid minivan (Serena 2023-24) | 4.765 | 1.715 | 1.870 | ~2.86 [I] | - | - | 205/65R16 or 205/50R17 [I] | [V] L/W/H |

Sources:
- N-BOX spec sheet: https://www.honda.co.jp/Nbox/common/pdf/nbox_spec_list.pdf
- Wagon R: https://www.tc-v.com/specifications/suzuki/wagon+r/fa_mt_0.66/140763/
- Alto: https://carview.yahoo.co.jp/ncar/catalog/suzuki/alto/gradeid/156715/
- Carry truck: https://www.tc-v.com/specifications/suzuki/carry+truck/kc_mt_0.66/142163/ ; bed: https://www.suzuki.co.jp/car/carry/capacity/
- Every: https://www.tc-v.com/specifications/suzuki/every/join_turbo_high_roof_at_0.66/129413/
- Hijet Cargo: https://www.tc-v.com/specifications/daihatsu/hijet_cargo/cruise_turbo_sa_iii_high_roof_at_0.66/146238/ ; tyres: https://cobby.jp/hijet-tire.html
- Yaris: https://toyota.jp/pages/contents/yaris/001_p_001/pdf/yaris_spec_202604.pdf
- Freed: https://www.honda.co.jp/FREED/common/pdf/freed_spec_list.pdf
- Voxy: https://car.motor-fan.jp/catalog/TOYOTA/10102047/10141628
- Serena: https://www.carsales.com.au/research/nissan/serena/2024/

### 1.2 Tyres and wheels (outer diameter = rim x 25.4 + 2 x width x aspect) [I, arithmetic on [V] sizes]

| Tyre | Section width | Sidewall | Rim dia | **Outer dia** | Used on |
|---|---|---|---|---|---|
| 145/80R12 | 0.145 | 0.116 | 0.305 | **0.537** | kei truck, kei van (steel 12x4J) |
| 155/65R14 | 0.155 | 0.101 | 0.356 | **0.557** | all kei passenger types |
| 165/55R15 | 0.165 | 0.091 | 0.381 | **0.563** | kei turbo / custom grades |
| 185/55R16 | 0.185 | 0.102 | 0.406 | **0.610** | compact hatch (top grade) |
| 185/65R15 | 0.185 | 0.120 | 0.381 | **0.622** | small minivan |
| 205/60R16 | 0.205 | 0.123 | 0.406 | **0.652** | mid minivan |

Wheel modelling rules [I]:
- Tyre = lathe of a rounded-rectangle profile: tread flat 75-80 % of section width, sidewall bulge 5-8 mm past the rim
  flange, shoulder radius about 15-20 mm. 24-32 radial segments at LOD0 is enough under the filter.
- Wheel face sits 15-30 mm **inside** the tyre sidewall plane (dish); spokes another 10-30 mm deeper towards the
  centre. The dark gap between spokes must show a darker disc/hub behind (brake disc 0.22-0.25 m dia on kei, drum on
  kei truck/van rear). Without that cavity the wheel reads as a painted disc.
- Kei vans and trucks: black or silver **steel wheels** (4 lug nuts, 4x100 PCD [I]) with a small centre cap or a full
  plastic hubcap; passenger kei: hubcap on lower grades, 14-15" alloy (5-8 spokes) on higher grades.
- Wheel arch: arch radius = tyre radius + 35-60 mm; visible gap tyre-top to arch lip 25-60 mm (kei 4WD more).
  The arch liner inside is black plastic; model it as a dark half-cylinder so the gap above the tyre is black.
- Tyre centre height = outer radius (0.27-0.33 m). Tyres slightly flattened at the contact patch (5-8 mm) look heavier.
- Front wheels on parked cars are often turned 5-20 degrees (one easy realism cue). [I]

### 1.3 Proportions per type (side view; x measured from the front bumper) [I unless marked]

Overhangs: total = L - wheelbase. Front-engine FF kei: front overhang larger than rear.

| Type | Front OH | Rear OH | Bonnet: length / top height | Windscreen base -> top (height) | Windscreen angle from horizontal | Belt line height | Side-glass height | Roof |
|---|---|---|---|---|---|---|---|---|
| Kei tall wagon | ~0.53 | ~0.35 | 0.55-0.65 / 0.95-1.05 | 1.00 -> 1.68 | ~45-50 deg (very upright) | ~1.00-1.05 | 0.60-0.68 | flat, 1.79, tiny spoiler at rear |
| Kei height wagon | ~0.55 | ~0.38 | 0.60-0.70 / 0.90-0.95 | 0.95 -> 1.55 | ~38-42 deg | ~0.95 | 0.50-0.55 | flat, 1.65 |
| Kei hatch | ~0.55 | ~0.38 | 0.65-0.75 / 0.85 | 0.88 -> 1.45 | ~32-36 deg | ~0.90 | 0.45-0.50 | slight crown, 1.525 |
| Kei van (semi-cab-over) | ~0.55 | ~0.42 | stub nose 0.30-0.40 / 0.85-0.95 | 0.95 -> 1.75 | ~55-60 deg | ~1.05 | 0.60-0.70 | flat, high roof 1.88-1.90 |
| Kei truck (cab-over) | ~0.50 (wheel under seat) | ~0.99 | none, flat face | 0.95 -> 1.65 | ~70-75 deg | ~1.00 | 0.55-0.60 | cab only, 1.765 |
| Compact hatch | ~0.80 | ~0.60 | 0.90-1.00 / 0.85-0.90 | 0.90 -> 1.38 | ~28-32 deg | ~0.90 | 0.40-0.45 | crowned, 1.495 |
| Mid minivan | ~0.95 | ~0.90 | 0.75-0.90 / 1.00-1.05 | 1.05 -> 1.80 | ~35-40 deg | ~1.05 | 0.55-0.65 | flat, 1.87-1.90 |

Plan view: kei bodies are near-rectangular boxes with 30-60 mm tumblehome (glasshouse narrower than body each side)
and corners rounded R 0.15-0.30 m in plan; roof slightly narrower (1.30-1.35 m). [I]
Kei truck bed: inner length 1.94, inner width 1.41, side gates (アオリ) 0.29 high, **bed floor 0.65 m above ground**;
cab length about 1.40 incl. bumper (3.395 - 1.975 floor length). Behind the cab a steel guard frame (鳥居) rises to
roughly roof height, often with a ladder rack. [V] bed numbers https://www.suzuki.co.jp/car/carry/capacity/ ; cab [I]

Doors [I]:
- Kei tall wagon: hinged front doors; **rear sliding doors on both sides** on the N-BOX/Spacia/Tanto class (Tanto:
  pillar built into the left-side doors, "Miracle Open Door", wide opening without a B-pillar). Sliding-door rail
  visible as a horizontal dark slot along the rear quarter at belt-line height, about 15-25 mm high, 0.6-0.8 m long.
  Source for Tanto pillar-in-door: https://en.wikipedia.org/wiki/Daihatsu_Tanto [V]
- Kei height wagon / hatch: 4 hinged doors + tailgate.
- Minivans: 2 power sliding rear doors, rail slot at belt line on the rear quarter panel. Voxy/Freed/Serena [I].
- Kei van: sliding rear doors both sides, top-hinged tailgate. Kei truck: 2 hinged doors only.

Glass and light units [I]:
- Large near-vertical rear glass on kei wagons; rear side windows are dark **privacy glass** on most mid/high
  grades (makes interiors read dark: use ~15 % transmission tint on rear, clear-ish front).
- Headlamps: kei tall wagons have tall rounded-rectangle or round-ish lamps set high at the corners (top at about
  0.95-1.05 m), height 0.18-0.25 m, width 0.30-0.40 m; recessed lens 10-20 mm behind the body surface with a visible
  reflector/projector cup and a chrome or black inner bezel. Older kei trucks: round or square lamps in a flat face
  at about 0.75-0.85 m.
- Tail lamps on kei wagons are **vertical strips in the D-pillars** beside the tailgate, about 0.5-0.7 m tall,
  top near the belt line; a third brake lamp (thin red strip) in the roof spoiler above the tailgate.
- Licence plate lamp: two small clear lenses in the recess above the rear plate.
- Rear reflectors: two small red reflex reflectors low in the rear bumper corners.

### 1.4 Body colours (pick weights for the layout) [V where marked]

- N-BOX sample (sales / used): black pearl 44 %, white pearl 34 %, silver 6 %, others 1-5 % each; used-market data
  on the same page: white 30.8 %, black 29.6 %, blue 10.3 %, brown 8.2 %, grey 5.6 %. [V]
  https://ant-llc.co.jp/car/nbox/color
- Global: white about 38 % of production (Axalta). [V] https://www.kurumaerabi.com/ranking/body_color/
- Recommended mix for kei cars in the street (dusk/night readable) [I]: pearl white 35 %, black 20 %, silver/grey
  15 %, pastel beige/cream 8 %, pastel mint/green 6 %, light blue 5 %, brown/khaki 5 %, red/pink 3 %, two-tone
  (white roof on pastel body) 3 %. Kei trucks and vans: **white 80 %+**, silver rest. Minivans: white pearl and black
  ~45 / 40 %. The brief already asks for a pale-green and a cream kei car on the mound lane (W§3).
- Paint values for the Standard shader (sRGB) [I]: pearl white (0.86, 0.86, 0.83) smoothness 0.75; black
  (0.04, 0.04, 0.045) smoothness 0.8; silver (0.62, 0.63, 0.64) metallic 0.6; pastel beige (0.80, 0.73, 0.60);
  mint (0.66, 0.80, 0.72); khaki (0.55, 0.50, 0.38). Dirt: lower 0.3 m of the body 10-15 % darker (vertex colour
  or a second material on sills/bumpers).

### 1.5 Number plates

Facts [V]:
- Medium plate (all ordinary cars incl. kei) **330 x 165 mm**; large plate 440 x 220 (big trucks/buses); motorcycle
  plates smaller. https://www.mlit.go.jp/common/001461030.pdf
- Colours: private ordinary = **white plate, green text**; commercial ordinary = **green plate, white text**;
  kei private = **yellow plate, black text**; kei commercial = **black plate, yellow text**.
- Layout: top line = issuing office name (kanji) + class number (2-3 digits); bottom line = one hiragana at the
  left, then the serial "##-##" in large digits; leading zeros replaced by centred dots (・).
- Hiragana never issued: お, し, へ, ん (and ゐ ゑ, voiced kana).
- Rear plate: one top bolt is covered by the prefecture's aluminium seal (封印), a cap of about 30 mm. [V] concept;
  size [I]. Source for colours/layout/kana: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Japan
- Mounting (cars from April 2021): front plate tilt up 10 / down 10 deg; rear plate with top edge <= 1.2 m: up to
  45 deg back-tilt; frames max 10 mm top, 18.5 mm sides, 13.5 mm bottom; bolt covers <= 28 mm dia.
  https://www.mlit.go.jp/common/001114812.pdf
- Many kei cars since 2017 carry **white plates with a thin yellow border** (special-event / 図柄 plates) instead of
  yellow ones. [I]

Typical placement [I]: front plate centred in the bumper, bottom edge 0.30-0.45 m above ground; rear plate on kei
wagons in a recess of the tailgate (centre 0.70-0.85 m) or in the bumper (0.40-0.55 m) on hatchbacks/minivans;
kei truck rear plate at the left of the tail gate, about 0.6 m.

Text zones on the 330 x 165 plate, approximate [I]: border/emboss 6-8 mm; top band 0-55 mm from the top (office name
left-centre, class number right-centre, characters about 35-40 mm tall); bottom band 60-155 mm (hiragana at x 15-55 mm,
about 35 mm tall; serial digits about 80-90 mm tall across x 70-315 mm). Bolt holes 2 at the top, about 210 mm apart.

**Safe made-up plate (recommendation)** [I]:
- Keep the plate geometry (embossed rim 2-3 mm, 2 bolt heads, the seal cap on the rear) and the correct colour
  scheme; that is what reads at 5-15 m.
- Top line: **blank** or a band of indistinct low-contrast strokes (no real office name; "岩槻" is a real place and
  would look like a real plate).
- Bottom line: hiragana **お** or **し** (never issued, so it cannot match a real car) + digits made only of centred
  dots with at most one digit, e.g. "お ・・・7". Or fully dotted "・・-・・".
- Never use a pattern that can match a real registration (two-digit class number + issued kana + 4 digits).
- Ethically/legally sensitive: real plate numbers are linked to real owners (privacy); reproducing a valid plate
  could be read as a forged plate; real office names on a fake plate invite that reading. The repo already ships
  blank plates (streets README): keep blank or use the お-dot pattern above.

### 1.6 Details that make a car read as real at 5-15 m (geometry targets) [I]

Priority = how much it changes the read under grain + smear.

| # | Detail | Model as | Size (real) / model size |
|---|---|---|---|
| 1 | Correct silhouette and proportions (1.1, 1.3) | body cage | - |
| 2 | Dark wheel arches + tyre sidewall + recessed wheel face | geometry, near-black liner | arch gap 25-60 mm |
| 3 | Under-body darkness | black plane at 0.10-0.14 m, inset 0.10 m from the body sides; dark sills | - |
| 4 | Glass as recessed planes with black rubber/frit borders | glass 10-20 mm in from body surface; black ceramic frit band 40-80 mm around the windscreen | rubber 10-15 mm |
| 5 | Interior silhouettes through glass | seat backs + headrests (box 0.5 x 0.15 x 0.7, headrest 0.25 x 0.12 x 0.2 at 1.05-1.25 m), dashboard slab, **steering wheel on the right** (RHD), 0.37 m dia ring tilted 25-30 deg | 300-800 tris total |
| 6 | Panel gaps (doors, bonnet, tailgate, fuel flap) | inset groove 6-10 mm wide, 5-8 mm deep, dark | real 3-5 mm |
| 7 | Door mirrors on the doors (not the A-pillar base on older kei) | housing 0.20 x 0.10 x 0.12 on a 0.06 stalk, at 1.00-1.10 m; often **folded** when parked (Japanese mirrors power-fold on lock) | - |
| 8 | Door handles | horizontal pull 0.16-0.19 x 0.03-0.04, proud 15-20 mm with a dark recess behind, at 0.90-1.00 m | - |
| 9 | Headlamp inner structure | lens set back, reflector cup / projector cylinder, black or chrome bezel | - |
| 10 | Wipers | 2 dark blades + arms parked on the cowl; 1 rear wiper on the tailgate glass | front 0.40-0.55 long |
| 11 | B-pillar black-out | black material on B/C pillars between glass | - |
| 12 | Bumpers as separate volumes | 20-40 mm proud of the body, lower grille opening 30-60 mm deep | - |
| 13 | Plates, plate lamp, reflectors, third brake lamp | 1.5 | - |
| 14 | Roof rails | **rare** on tall wagons; only on SUV-styled kei (crossover/"outdoor" grades) and some kei vans (roof carrier) | 15 % max |
| 15 | Antenna | short shark fin or 0.2 m rod at the roof rear | - |
| 16 | Exhaust tip | 50 mm pipe end under the rear bumper (left side), dark | - |

### 1.7 Polygon budget and modelling method

Budget [I] (background/parked cars seen at 5-15 m, many instances, world budget 1.5 M):
- LOD0 6-12 k tris per car (tyres+wheels about 25 % of that), LOD1 2-3 k (no interior, merged panels),
  LOD2 400-800 (current 442-tri boxes are a usable LOD2). 1-3 hero cars near spawn/scripted spots: up to 20 k.
- Reference points: free "realistic" game cars on Sketchfab land at 19-60 k tris (e.g. 19.0 k Prius 2012, 55.6 k
  "Real Car 8"); PS1-style cars are 1-4 k. https://sketchfab.com/3d-models/real-car-8-29bedf78c9784a1080625c3d72fce8ab
  (counts read from the Sketchfab API on 2026-12-09) [V counts]
- Fewer materials beats fewer tris: aim for 3-5 materials per car (body paint, black trim/rubber/under-body,
  glass, lamps (emissive variants), chrome/wheel). Transparent glass: use opaque dark glass with smoothness 0.9 on
  LOD1+ to avoid sorting cost.
- Microsoft/Simplygon guidance for vehicle LODs: keep the silhouette, bake distant cars into a simple proxy material,
  and count draw calls and transparent materials, not only polygons.
  https://developer.microsoft.com/en-us/games/articles/2025/12/level-of-detail-vehicle-models-simplygon/ [V]

Method that works in bpy without hand modelling [I]:
1. **Profile loft**: define the side profile (polyline from 1.3), plan outline (rounded rectangle with tumblehome)
   and 5-8 cross-sections; skin into a quad cage of about 300-600 faces with edge loops at: belt line, wheel-arch
   centres, bumper splits, door cut lines, glass edges.
2. Mark sharp/crease edges at the belt line, window frames, bumper edges; apply **Subdivision level 1** (cage x4)
   then a **Bevel** modifier (width 8-15 mm, 2 segments, limit by angle 30 deg) on the base cage. Result about 4-8 k.
3. Cut **wheel arches** as boolean cylinders (radius tyre+0.05) before subdividing, add an inner liner shell.
4. Panel gaps: inset the door/bonnet faces on the cage (inset 6 mm, extrude -6 mm) before subdivision; or
   separate door panels with a 6 mm gap over a black inner body.
5. Glass: inset the window faces 10-20 mm, separate them to the glass material, add a 10-15 mm black rubber ring.
6. Normals: shade smooth + auto-smooth 35-40 deg (Blender 5: "Smooth by Angle" modifier), so bevels catch light.
7. Normal maps: optional; under the look filter real geometry bevels beat normal-map bevels. Use a 512^2 normal map
   only for grille mesh, tread pattern, lamp interiors. [I]
8. One parametric generator per type with the numbers in 1.1/1.3 as inputs; variants by colour, wheel type (hubcap /
   alloy / steel), mirror folded, front wheels turned, roof carrier, privacy glass.

---------------------------------------------------------------------------------------------------------------------

## 2. Japanese suburban houses and small commercial buildings (1970s-2010s)

### 2.1 Aluminium sash windows

Size code (JSMA): 5 digits = 3-digit inner width (mm, last digit dropped) + 2-digit inner height (last 2 digits
dropped). Outer frame for 半外付け (semi-external) sashes in timber houses: **W = w + 40, H = h + 70 (h <= 1500),
H = h + 30 (h >= 1800)**. Lower frame face (見付) 40 mm (45 variant). [V]
https://www.jsma.or.jp/Portals/0/images/useful/houreikijun/kikakusunpo(20210426).pdf

| Code | Inner w x h | **Outer W x H** | Typical use |
|---|---|---|---|
| 06003 | 600 x 300 | 640 x 370 | toilet / stair slot window |
| 07405 | 740 x 500 | 780 x 570 [I] | bathroom (frosted) |
| 11907 | 1195 x 700 | 1235 x 770 | kitchen, bathroom |
| 11911 | 1195 x 1100 | 1235 x 1170 [I] | small room |
| 16511 | 1650 x 1100 | **1690 x 1170** [I by rule] | standard room window (腰窓, sill at 0.9 m) |
| 16513 | 1650 x 1300 | 1690 x 1370 | room window |
| 16520 | 1650 x 2000 | 1690 x 2030 | sweep window (掃き出し) to balcony / garden |

Depth (the key fact for "depth") [I]:
- Timber houses (almost all detached houses) use 半外付け sashes: the frame flange sits **on the outside face of the
  frame structure**, so the outer frame face is only **10-30 mm proud of the finished wall** on siding and roughly
  flush to 10 mm proud on mortar. Do NOT recess house windows like masonry; depth comes from the parts below.
- Frame depth (見込) 70-100 mm; glass panes in two sliding sashes, outer pane 35-50 mm behind the outer frame face,
  inner pane another 25-35 mm behind it (visible overlap at the meeting stiles, 30-40 mm wide vertical bar).
- Frame face widths: head/jambs 25-35 mm, sill 40 mm, meeting stiles 30-40 mm. Colours: silver (1970s-90s),
  bronze/brown, black, white (2000s+). [I]
- Sill: aluminium or galvanised flashing (水切り) projecting 15-25 mm below the frame, 3-5 mm thick edge.
- RC apartment blocks / shops: 内付け or 外付け sashes set in concrete, recess 80-150 mm with a sloped
  concrete or aluminium sill; frosted glass common on corridor-side windows.
- Bathroom / toilet windows: **frosted (型板) glass** (bright diffuse at night), often with a grille.

Window grille (面格子) [I, pitch close to the LIXIL manual's P = 100/105 [V]]: vertical bars 10-20 mm wide at
100-105 mm pitch (or lattice), frame 25-40 mm, **projection 75-100 mm from the wall** (brackets), covering the whole
outer frame. On kitchen, bathroom, toilet and ground-floor road-side windows.
https://assets.lixil.com/content/dam/lixil-assets/manual/201906/MAJ-800E.pdf

Rain shutters [I]:
- Sliding amado with a **戸袋 (shutter pocket)** beside the window (1970s-90s): pocket width about half the window
  + 0.1 (0.85-0.95 for a 1.69 sash), depth 0.12-0.18 off the wall, height = window H + 0.05-0.10, often with a
  vertically ribbed face panel (鏡板); shutter track rail 40-60 mm proud along head and sill.
- Roll shutter (シャッター雨戸, 1990s+): **box above the window 0.20-0.26 high x 0.20-0.25 deep**, as wide as the
  outer frame + 50 mm; guide rails on both jambs 40-50 wide x 60-80 deep. Closed shutter slats about 40-50 mm pitch,
  slight ribbing.
- Closed amado at dusk/night on part of the houses (the builder already does this).

### 2.2 Roofs and eaves

Eave overhang [V]: **600-900 mm is typical**; over 1 m counts toward building area so is rare; modern box houses use
軒ゼロ (zero eave, roof edge flush with the wall). https://www.athome.co.jp/contents/custom/build-design/under-the-eaves/
Further [I]: verge (けらば) overhang on gables 300-450; galvalume shed roofs on 2010s houses 0-300 eave with a
deep (200-250) fascia; old hip tile roofs 600-750.

Roof build-up at the eave (the silhouette everyone sees against the dusk sky) [I]:
- Rafter tails hidden by a **fascia (鼻隠し) 150-210 mm tall**, 20-30 mm thick, white/grey/brown painted, its top
  flush with the roof plane; gable barge board (破風) 180-240 mm tall.
- Soffit (軒天) underside: flat board, light grey/white, with a ventilation slot strip (20-40 mm) near the wall.
- Eave gutter (軒樋): half-round **105 or 120 mm** (inner size), or box gutter 120-150 on newer houses, hung 20-40
  mm below the roof edge, held by brackets every 0.45-0.60 m. [V sizes] [I spacing]
- Downpipe (竪樋): **60 mm** typical (120 for big roofs) [V]; brackets every 0.9-1.2 m, 30-50 mm off the wall;
  offset swan-neck at the top; 1 downpipe per 8-10 m of gutter, at the building corners. [I]
  Sizes: https://www.komeri.com/contents/event/18_amadoi/index.html
- Roof pitch [I]: tile roofs 4-5 寸 (21.8-26.6 deg); slate 3-5 寸; galvalume 1-3 寸 (shed).

J-type clay/cement tile (J形桟瓦, the grey "いぶし"/glazed tiles of the brief) [I, trade standard 53A]:
- Piece about 0.305 x 0.325; **working size 0.265 wide x 0.235 down-slope**; about 53 per 3.3 m2.
- Profile: one S-wave per piece, wave height 40-55 mm; rows overlap so each course edge casts a 20-30 mm step.
- Eave tiles (軒瓦) with a rounded front lip 50-60 mm tall: this row is the visible scalloped edge at the eave.
- Ridge (棟): stack of 3-7 のし瓦 layers (each 25-35 mm, total 0.10-0.25) topped by a half-round 冠瓦
  (0.15-0.20 wide); total ridge 0.25-0.40 above the roof plane; **鬼瓦** end pieces 0.35-0.60 tall at hip/gable ends.
  Hip ridges (隅棟) the same, slightly lower.
- Geometry recommendation: real wave geometry only on the first 2-3 courses at the eave and along verges (the
  silhouette), the rest of the field as a normal-mapped plane with stepped courses every 0.235 m (simple sawtooth,
  25 mm step). Ridge stack as geometry everywhere.

Slate (コロニアル / カラーベスト, 1980s-2010s) [I]: pieces 910 x 414 x 5.2 mm, exposure (働き) 182 mm, laid in
staggered rows; course step 5-6 mm (texture + 182 mm stepped normal). Ridge: folded steel cap 0.15-0.20 wide,
40-60 tall. Texture candidate: ambientCG RoofingTiles013A (dark grey flat tiles) (section 4).

Galvalume / corrugated [I]: standing seam 0.30-0.45 pitch with 25 mm seams (shed roofs, siding of box houses);
corrugated (波板) 76 mm pitch, 18 mm depth on sheds, carports (polycarbonate), old factories.

### 2.3 Walls

- **Metal siding** (金属サイディング, e.g. KMEW "はる一番"): length 3030, thickness 16, **working width 400 mm** [V];
  horizontal or vertical. https://www.monotaro.com/g/06939791/
- Ceramic siding (窯業系サイディング) [I]: boards 455 x 3030 x 14-16 mm, horizontal, **sealant joints 10 mm every
  3.03 m** (vertical caulk lines are a strong real-world cue), brick/stone/stripe embossing 3-6 mm.
- Mortar (モルタル, 1970s-90s) [I]: sprayed or trowelled texture (リシン / スタッコ), beige/grey/cream; hairline
  cracks from window corners; corner beads sharp; dark rain streaks under sills (texture).
- Base (基礎) [I]: exposed concrete foundation 0.30-0.45 high, flush or 10-20 mm proud of the wall, with a steel
  drip strip (水切り) 20-30 mm proud at the top, and foundation vents (old houses) 0.3 x 0.15 every 4-5 m.
- **Concrete block walls (ブロック塀)** [V]: max height 2.2; min thickness 0.15 if over 2 m, 0.10 if <= 2 m;
  buttress (控壁) every 3.4 m when the wall is over 1.2 m, projecting >= 1/5 of the height; footing >= 0.35 deep
  when over 1.2 m. https://www.pref.yamanashi.jp/documents/86160/heinokijyun.pdf
  Block (JIS) [I]: 390 x 190 x 100/120/150, laid at **400 x 200** module with 10 mm mortar joints (joints recessed
  3-5 mm: model as grooves on hero walls, normal map elsewhere). Typical residential wall 0.6-1.2 (3-6 courses) on a
  0.1-0.2 concrete base, often with a **decorative pierced block row** (化粧ブロック) and a capping (笠木) block
  20-30 mm wider each side, 50-80 tall, or a steel fence on top.

### 2.4 Balconies, corridors, stairs

- Balcony depth 0.9-1.0 (detached houses; WORLD brief), 1.2-1.5 on apartments. [I]
- **Railing / parapet height >= 1.1 m** on balconies above the 2nd floor and roofs (Building Standard Law Enforcement
  Order art. 126). [I, widely cited rule; not fetched] Railing types: aluminium vertical bars 15-25 mm at ~0.11 pitch
  (gap < 0.11), top rail 40-60 x 40, posts every 1.5-1.8; or solid panel (FRP / siding-clad parapet) with a
  0.10-0.30 aluminium top rail. [I]
- Floor: FRP waterproofing, grey, with a drain at one corner and a 30-50 mm upstand; balcony slab underside visible
  as a thick edge 0.20-0.30 with a drip. [I]
- **Laundry poles**: pairs of hanger brackets (物干し金物) on the wall or the railing, poles at 1.4-1.6 height,
  aluminium 30-35 mm dia, 2.5-4 m long; often 2 poles. [I]
- Apartments (2-4 storey アパート / マンション) [I]: storey height 2.8-3.0; **external corridor** 1.0-1.2 wide with a
  1.1-1.2 parapet wall and a light on the ceiling every 3-4 m; open steel stair 0.75-0.9 wide (アパート) or an RC
  stair core 2.5 x 5.0; balcony partitions (隔て板) 0.8-1.0 wide x 1.8 tall, white with the emergency text; AC outdoor
  unit on every balcony floor; meter boxes by each door.

### 2.5 Entrances and gates [I]

- Door canopy (庇): 0.6-0.9 deep, door width + 0.4-0.8 wide, at 2.2-2.4 high, 0.05-0.10 thick slab with a drip, or
  an aluminium/polycarbonate canopy on brackets.
- Front door 0.85-0.92 x 2.0-2.3; recessed porch 0.1-0.6; 1-3 steps of **0.15-0.18 rise**, tread 0.30; tiled porch.
- Gate posts (門柱) 0.30-0.45 square (block/tile) or a 0.20-0.25 aluminium/stainless "機能門柱" post 1.2-1.4 tall
  carrying: intercom (0.10 x 0.15, centre at 1.35-1.45), mailbox (0.30 x 0.35 x 0.12), nameplate (**leave blank**:
  no 表札), small lamp.
- Parking pad: concrete, 2.5 x 5.0 per car, with 10-20 mm expansion joints (cut grooves) every 2-3 m and a dark
  oil stain in the middle; old houses: gravel. Carport: aluminium posts 60-80 mm, polycarbonate roof at 2.2-2.4.

### 2.6 Exterior equipment (the clutter that breaks flat walls)

| Item | H x W x D (m) | Label / source |
|---|---|---|
| AC outdoor unit, 6-8 mat room (2.2 kW) | **0.539 x 0.675 x 0.240** (+ valve cover, feet) | [V] https://panasonic.jp/aircon/products/CS-222DJR/spec.html |
| AC outdoor unit, large living room | 0.63-0.70 x 0.80-0.90 x 0.30 | [I] |
| AC indoor unit (seen through windows) | 0.285 x 0.780 x 0.239 | [V] same page |
| EcoCute tank (370 L) | **1.810 x 0.600 x 0.680** | [V] https://panasonic.jp/ecocute/products/HE-Y37LQV/spec.html |
| EcoCute heat-pump unit | **0.672 x 0.799 x 0.299** | [V] same page |
| Gas water heater 24号, wall-hung | **0.530 x 0.350 x 0.170** | [V] https://www.sunrefre.jp/gas/brand/rinnai/list-kabe/set/RUX-A2406W-E_MC-145V(A)/ |
| LP gas cylinder 50 kg (pairs, chained to wall) | 1.30-1.45 tall x 0.37 dia | [I] |
| Kerosene tank 90 L on legs | ~1.0-1.1 x 0.75 x 0.40 | [I] |
| Electric meter (smart) in a grey box | 0.20-0.25 x 0.15 x 0.12 at 1.5-1.8 | [I] |
| Gas meter | 0.25 x 0.20 x 0.15 at 0.6-1.2 | [I] |
| Range-hood / bath vent hood | 0.15-0.20 cube, louvred or hooded, at 1.8-2.2 | [I] |

Mounting cues [I]: AC units stand on two plastic blocks (0.1 tall) on the ground or hang on wall brackets; a
**60-80 mm insulated pipe duct** (white/ivory, square) runs from the unit up to a wall cap 0.08-0.10 dia under the
indoor unit; a grey drain hose drips to the ground. The fan grille is a dark circle 0.40-0.45 dia on the left 2/3 of
the front; the right 1/3 is a plain panel with a valve cover on the side. Water heater: two to four copper/insulated
pipes out of the bottom, a pipe cover.

### 2.7 Small shops [I]
Ground floor 3.0-3.5 storey height; roll-up steel shutter box 0.35-0.45 high and 0.35-0.45 deep above the opening
(the builder's shutters are 16 cm deep: increase); fabric awning 0.6-1.2 deep at 2.3-2.5; sign band (看板) 0.6-0.9
tall, 0.10-0.20 proud of the wall, sometimes internally lit; projecting vertical sign 0.4-0.6 wide, 0.15 deep.

### 2.8 Utility poles

Concrete pole dimensions (distribution poles, taper 1/75, embedment about 1/6 of length) [V]:

| Pole | Length | Top dia | Base dia (at butt) | Embedment | Visible height | Dia at ground [I] |
|---|---|---|---|---|---|---|
| 12-19-x | 12 | **0.190** | 0.350 | 2.0 | 10.0 | ~0.323 |
| 13-19-x | 13 | 0.190 | 0.363 | 2.2 | 10.8 | ~0.334 |
| 14-19-x | 14 | 0.190 | 0.377 | 2.4 | 11.6 | ~0.345 |
| 15-19-x | 15 | 0.190 | 0.390 | 2.5 | 12.5 | ~0.357 |
| 12-12 (light, telecom) | 12 | 0.120 | 0.280 | 2.0 | 10.0 | ~0.253 |

Source: https://www.hcic.co.jp/upload/files/catalog/catalog_00001.pdf (Hokkaido Electric section; the same JIS-style
designations are used nationwide [I]).

Heights and attachments [V, TEPCO]:
- Telecom / CATV attachments on crossarms at **6.4 m and 6.7 m**, TEPCO protection comms at 7.0 m; NTT lines at
  **<= 6.1 m**; PHS etc. 4.5-5.3 m; attachment points 0.20 apart; comms crossarm projection 0.9 or 1.4 (F-type);
  comms crossarm base standard ground height 6.4 m.
- Minimum line clearances: **5 m above the road**, 2.5 m above a pavement.
  https://www.tepco.co.jp/pg/consignment/pole/pdf/sank10-j.pdf ; https://www.tepco.co.jp/pg/consignment/pole/joint-pole.html
- Rest [I]: high-voltage (6.6 kV) crossarm (腕金, 75 x 75 steel angle, **1.8 or 2.4 long**) 0.3-0.6 below the pole
  top, with 3 pin/line-post insulators (white porcelain, 0.10-0.15 dia, 0.15-0.20 tall) and a second arm 0.6-1.0
  lower on dead-end/branch poles; diagonal braces (アームタイ) 0.7-0.9 long. Low-voltage (100/200 V) lines on a
  shorter arm or rack 1.5-2.5 below the HV arm. **Pole transformers** (grey cylinders): 0.45-0.65 dia x 0.7-1.1 tall,
  1-3 per pole, hung on a bracket band with top at about 1-2 m below the HV arm; cut-out switches (small grey boxes)
  and 2-3 bushings on the lid; fins on larger units.
  Shape fact [V]: usually cylindrical, larger units with external cooling fins:
  https://www2.panasonic.biz/jp/terasu/skill/dictionary/pole-mounted.html
- Step bolts (足場ボルト) [I]: start 1.8-2.6 above ground (out of children's reach), alternating left/right at about
  0.45 pitch to near the top; 16-20 mm bars projecting 0.18-0.25 with a bent tip; galvanised grey.
- Yellow-black guard sleeve (反射シート / 電柱巻き) [I]: from about 0.3 to 1.8-2.0 m on road-side poles; 45 deg
  stripes about 0.10-0.15 wide.
- Number plates [I]: 0.10 x 0.30-0.40 vertical plates at 1.8-2.5 (power company), smaller telecom tag above;
  blue address plate (住居表示) 0.15 x 0.45 at 1.8-2.0 (already in the kit).
- Cable bundles [I]: telecom cables 10-25 mm, bundled on a messenger with spiral hangers, 20-40 mm sag per metre of
  span; service drops 8-12 mm to each house at 3.5-5 m; extra coiled slack loops (1 m dia) on some poles;
  cable closures (grey cylinders 0.15 x 0.6) on the telecom line near poles. Spans 25-40 m (brief: 30-40 m).
- Support wire (支線) on end/corner poles [I]: steel guy from 6-8 m to an anchor 3-4 m out, with a **yellow plastic
  guard sleeve (支線ガード) 2 m long** at the bottom: a strong Japanese street cue.

---------------------------------------------------------------------------------------------------------------------

## 3. Streets

### 3.1 Pavements, kerbs, gutters

- Pavement-to-carriageway height difference **5 cm standard** (semi-flat), kerb top **>= 15 cm above the road** where
  a kerb protects pedestrians (25 cm on bridges; 5 cm where planting or fences protect). Pavement cross slope 2 %
  (1 % permeable). At crossings: 2 cm step, 1.5 m level section; at drive entries a 5 cm step with ramps of 0.75 m
  per 15 cm. [V] https://www.mlit.go.jp/kisha/kisha05/06/060203/03.pdf
- Kerb blocks (歩車道境界ブロック), top width / bottom width x height x length (mm) [V]:
  A 150/170 x 200 x 600; B 180/205 x 250 x 600 (also 1000, 2000); C 180/210 x 300 x 600 [I];
  edge blocks (地先境界ブロック) A 120 x 120 x 600, B 150 x 150 x 600. https://www.milcon.co.jp/data/pdf/product_2599.pdf
  Model: chamfer/round 10-20 mm on the road-side top edge, a joint line every 0.6 m (1-3 mm gap, dark).
- L-type gutter (L形側溝, types 250/300/350, unit length 0.6) [V types, length]
  https://www.pref.nagano.lg.jp/choken/jigyo/documents/02r7concrete2p.pdf
  Shape [I]: total width 0.50-0.60; flat dished apron 0.35-0.45 sloping 6-10 % down towards the kerb; the kerb
  part 0.15 wide rising 0.15-0.20 above the apron lip; concrete lighter than asphalt; joints every 0.6 m; the
  asphalt edge meets the apron with a 5-15 mm step and a dark sealant seam. Where the kerb is "cut down" at drive
  entries the kerb part drops to 0.05.
- Kerb-less lanes [I]: open U-gutter (U字溝) 0.30 inner width x 0.30 deep (outer ~0.42), covered by **concrete lids
  0.6 long with 2 slot holes** or steel gratings 0.995 long with bars at 30 mm (並目) or 15 mm (細目) pitch,
  20-25 mm proud frame; gratings every 5-10 m among concrete lids on residential lanes.
- Catch basins (集水桝) [I, sizes near the Nakano standard drawings]: 0.6 x 0.6 outer concrete collar, grating
  0.3-0.4 square, every 15-25 m along kerbed roads.

### 3.2 Manholes and utility covers

- Sewer manhole cover: **opening 600 mm** (nominal 呼び600), frame flange 820 (mostly buried; visible steel ring
  20-40 mm around the lid) [V cover, frame inferred from table]
  https://www.city.hiroshima.lg.jp/_res/projects/default_project/_page_/001/046/468/ippannyou.pdf
- Max spacing on straight sewers: **100 m** for pipes <= 600 mm [V]
  https://www.city.oita.oita.jp/o183/documents/manho-rukouzousetumeihyou1.pdf ; in practice one at every junction
  and lane intersection, typically every 30-60 m, near the lane centre. [I]
- Others [I]: water valve covers 0.20-0.30 (round or square, 仕切弁), fire hydrant covers 0.45-0.60 with a
  **yellow painted outline** and "消火栓" on the road, gas valve covers 0.15-0.25, NTT / power handholes 0.6 x 0.9
  rectangular on pavements. Covers sit 0-8 mm proud or sunken with an asphalt repair ring 0.15-0.30 around.
  Lid pattern: generic radial/diamond relief; **do not copy a city's design manhole** (Saitama City has its own
  design lids; a generic pattern is safer).

### 3.3 Road markings [V unless marked]

- Crosswalk: width >= 4 m (min 3); stripes **0.45 wide** [I standard width], gaps **0.45-0.90** (equal, +/- 0.10);
  stop line 1-5 m before a crosswalk. https://www.pref.shizuoka.jp/police/_res/projects/project_police/_page_/002/005/384/kijyun08.pdf
- Centre line 0.15 (0.20 with lanes); dashed 5 m line / 5 m gap. Edge line 0.10-0.20 (urban), 0.15 elsewhere.
  Pedestrian edge strip (路側帯) 0.5-1.5 wide; no-parking strip 1-3 m dashes. Bicycle lane >= 1.5 (1.0 if tight).
  (same source)
- Stop line width 0.30-0.45 [I]; 止まれ letters about 1.5-2.5 m long along the lane [I] (the repo uses 1.5 x 5.0).
- Bicycle arrow-feathers (矢羽根): **0.75 wide standard**, ratio fixed, spacing **10 m** on links and **2 m** at
  junctions, blue; pictograms every 30 m. [V] https://www.kkr.mlit.go.jp/osaka/anzen/jitensya/pdf/jitensya3.pdf
- Paint is a geometric layer [I]: thermoplastic markings are **1.5-3 mm thick** with slightly rounded edges and
  glass-bead sparkle; worn paint has broken edges and tyre-track wear bands. Model as decal planes 2-8 mm up
  (already done), add alpha-eroded edges.

### 3.4 Road surface realism [I]

- Patching: rectangular saw-cut patches (0.5-3 m) a slightly different darkness, edges sealed with 30-50 mm black
  bitumen strips; utility trench reinstatements along the road edge 0.4-0.8 wide, often the length of a block.
- Crack sealing: black meandering bands 20-40 mm wide (already as decals).
- Asphalt edge against gutters/walls: a 0.05-0.3 strip of grass/weeds where it meets block walls; moss in the
  gutter apron joints; dark wet stains around catch basins.
- Weeds in cracks (August): tufts 0.1-0.4 tall (メヒシバ crabgrass, ドクダミ, エノコログサ foxtail) at wall bases,
  pole bases, kerb joints; 1-3 cutout cards per tuft (cross quads), 1 tuft per 1-3 m along wall bases.
- Asphalt colour: aged asphalt is mid-grey (0.30-0.38 sRGB), not black; newer patches darker (0.18-0.22).

### 3.5 Vending machines [V dims]

| Selections | H | W | D |
|---|---|---|---|
| 20 | 1.830 | 1.030 | 0.660 |
| 30 | 1.830 | 1.030 | 0.738 |
| 36 | 1.830 | 1.185 | 0.746 |
| 42 | 1.830 | 1.321 | 0.837 |
Range 1.027-1.335 wide, 0.660-0.868 deep. https://www.suntory.co.jp/softdrink/jihanki/vending-machine/standard/index.html

Geometry [I]: plinth 0.05-0.08 set back 0.02; the **front door is a separate slab 0.08-0.12 thick** with the lit
display window (upper 55-60 %) recessed 20-40 mm behind a clear panel, 2-3 rows of dummy cans on a stepped shelf,
a row of buttons under each row; lower panel with coin slot/IC reader (0.15 x 0.25) at 1.0-1.2, a recessed
**dark product outlet 0.55-0.65 wide x 0.20 tall at 0.15-0.40**; side panels plain with 2-3 ventilation louvre
grilles low at the back; top header 0.10-0.15 lit; anti-tip bracket to the wall. Next to it: 1-2 **recycle bins**
(0.30-0.40 square x 0.80-0.90, two round holes) and often a second machine 0.05 apart. No real drink brands: use
colour fields (red, blue/white, white) and generic can art. [I]

---------------------------------------------------------------------------------------------------------------------

## 4. Free assets (checked 2026-12-09)

Default stays procedural. Downloads only where they clearly beat procedural. Every download -> CREDITS.md row
(name, URL, licence, author, date, path). "CC Attribution" on Sketchfab = **CC BY 4.0**.

### 4.1 Recommended (CC0)

| Asset | URL | Licence | Size / tris | Fit | Use |
|---|---|---|---|---|---|
| Covered Car (Poly Haven, MP) | https://polyhaven.com/a/covered_car | CC0 | 12.6 k tris; 4.38 x 1.79 x 1.41 | realistic; sedan under a dusty cover, no badges visible | 1-2 cars under a body cover (ボディカバー) in a carport/old house: very common in Japan, eerie at dusk. Scale ok for a 4.4 m sedan |
| Old Tyre (Poly Haven, MP) | https://polyhaven.com/a/old_tyre | CC0 | 2.9 k; 0.60 dia x 0.165 | realistic | stacked tyres by a kei truck / motorcycle shop / behind houses |
| Trashbag (Poly Haven, Benny Weimer) | https://polyhaven.com/a/trashbag | CC0 | 4.5 k; 0.53 x 0.46 x 0.57 | realistic, recolour to semi-clear white/blue (Japanese designated bags) | garbage point under the net (kit Prop_GarbageNet) |
| Plastic Crate 01 / 03 | https://polyhaven.com/a/plastic_crate_01 , https://polyhaven.com/a/plastic_crate_03 | CC0 | 18.3 k / 21.7 k | realistic, heavy: decimate to ~2 k | crates behind the shop / store |
| Cardboard Box 01 | https://polyhaven.com/a/cardboard_box_01 | CC0 | 17.0 k | realistic, decimate | shop backs, recycling day |
| Weed Plant 02 / Nettle Plant | https://polyhaven.com/a/weed_plant_02 , https://polyhaven.com/a/nettle_plant | CC0 | 17.1 k / 46.2 k | realistic but heavy; use as **texture source** (render to an atlas for cutout cards) | wall-base weeds |
| ambientCG Road012A / Road013A / Road014A / Road015A | https://ambientcg.com/a/Road012A (and 013A, 014A, 015A) | CC0 | 1-2 K PBR | realistic worn asphalt, cracked (013A), damaged (014A) | base asphalt variety vs the single Asphalt033 |
| ambientCG Asphalt026C | https://ambientcg.com/a/Asphalt026C | CC0 | PBR | cracked, damaged | back lanes, coin park |
| ambientCG RoofingTiles013A | https://ambientcg.com/a/RoofingTiles013A | CC0 | PBR | dark grey flat tiles | **slate (コロニアル) roofs**; keep the 182 mm course |
| ambientCG CorrugatedSteel009 | https://ambientcg.com/a/CorrugatedSteel009 | CC0 | PBR (photogrammetry) | grey ribbed steel | galvalume sheds, shutters, box-house siding |
| ambientCG CorrugatedSteel007A / 006A | https://ambientcg.com/a/CorrugatedSteel007A , https://ambientcg.com/a/CorrugatedSteel006A | CC0 | PBR | painted blue / green with rust | old sheds, garage walls |
| ambientCG Concrete046 / Concrete034 | https://ambientcg.com/a/Concrete046 , https://ambientcg.com/a/Concrete034 | CC0 | PBR | smooth grey/white plaster-concrete | mortar walls, gutters, kerbs |
| ambientCG Fence006 | https://ambientcg.com/a/Fence006 | CC0 | PBR cutout | wire mesh | chain-link fences of empty lots |
| ambientCG Rust004, PaintedMetal016 | https://ambientcg.com/a/Rust004 , https://ambientcg.com/a/PaintedMetal016 | CC0 | PBR | rust; yellow stripes with rust | rusty block-wall fences, old guard rails |

Licence pages: Poly Haven "CC0" badge on each asset page (checked on covered_car); ambientCG states CC0 1.0 for all
assets (already relied on in CREDITS.md). Poly counts and dimensions read from `https://api.polyhaven.com/assets?type=models`
and the ambientCG API v2 on 2026-12-09. [V]

### 4.2 Checked and not recommended

| Asset | URL | Licence | Why not |
|---|---|---|---|
| Poly Haven Exterior Aircon Unit | https://polyhaven.com/a/exterior_aircon_unit | CC0, 19 k | 1.80 m wide commercial unit, not a Japanese house unit (0.68-0.90 wide); procedural is better. Maybe one on a shop roof |
| Poly Haven Small LPG Tank / Propane Tank | https://polyhaven.com/a/small_lpg_tank | CC0 | 0.64 / 0.55 m tall camping bottles, not the 1.3-1.45 m 50 kg cylinders |
| Poly Haven Water Manhole Cover, Utility Box 01/02, Metal Trash Can, Street Lamp 01/02, Modular Electricity Poles, Fire Hydrant | polyhaven.com/a/<id> | CC0 | Western designs (US/EU); wrong for Japan |
| Poly Haven Modular Metal Gutter | https://polyhaven.com/a/modular_metal_gutter | CC0, 16.5 k | Western box gutter; Japanese half-round 105/120 is trivial to make procedurally |
| ambientCG RoofingTiles006/011A/012A/014A/015A | ambientcg.com/a/<id> | CC0 | European flat clay tiles (terracotta); J-tile waves need geometry |
| ambientCG Grate001 / Grate002 | ambientcg.com/a/<id> | CC0 | European street drains; Japanese gratings are long steel bar grates |
| Kenney Car Kit | https://kenney-assets.itch.io/car-kit | CC0 | stylised toy cars, wrong style |
| Quaternius car packs | https://quaternius.com | CC0 [I] | stylised low-poly, wrong style (not checked in detail) |
| Hiyama Games "Japanese Car Pack Vol 2" (5 kei cars incl. N-BOX/Tanto shapes, photogrammetry-based) | https://hiyamagames.itch.io/japanese-car-pack-vol2 | **paid** (USD 4 minimum), not CC0, no redistribution | violates "nothing paid"; also real-model shapes |
| Sketchfab "Vehicle Topology Kit CC0" | https://sketchfab.com/3d-models/vehicle-topology-kit-cc0-c13e54a5c560400cb343f2284e9961e4 | page says CC BY, text says CC0 (conflict) | licence unclear; 60.8 k tris; Western cars |
| Sketchfab real-brand kei/van models (Carry, Hijet, Every, Alto, Prius ...) | e.g. https://sketchfab.com/3d-models/suzuki-carry-kei-truck-1993-bf028ba79f854d7b80ec038a27894ad7 | CC BY | real makes and badges = brand/trade-dress risk against the "no car makers" rule; most 100 k-2.5 M tris |

### 4.3 Possible, only if procedural fails (CC BY 4.0, attribution required)

| Asset | URL | Licence | Tris | Notes | Attribution text |
|---|---|---|---|---|---|
| Japanese Traffic Assets (Erik Kinč) | https://sketchfab.com/3d-models/japanese-traffic-assets-1a4833770ace4df6aecfdabb76e36d60 | CC BY 4.0 | 29.5 k (set) | Unity-made set: vending machine, traffic lights, barrier walls, signs, bin; check textures for real logos | "Japanese Traffic Assets" by Erik Kinč (https://sketchfab.com/erikkinc), licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/); modified |
| Red Japanese Vending Machine (Watanuki_San) | https://sketchfab.com/3d-models/red-japanese-vending-machine-a8a6874f62da478f8572554959d3c62e | CC BY 4.0 | 39.7 k | heavy; likely real drink labels: retexture | "Red Japanese Vending Machine" by Watanuki_San (https://sketchfab.com/tokyo45otaku), licensed under CC BY 4.0; modified |
| Kei Truck (grs) | https://sketchfab.com/3d-models/kei-truck-13dc5e2aad2e4d00af57e8d99d7095e9 | CC BY 4.0 | 12.9 k | generic (modelled from a photo, no brand), author says real scale "about 3 m" (wrong: rescale to 3.395) | "Kei Truck" by grs (https://sketchfab.com/sgrosjean), licensed under CC BY 4.0; modified |

Recommendation: cars, poles, vending machines, AC units, gutters, windows, walls stay **procedural** (exact Japanese
proportions + no brand risk + matches the deterministic pipeline). Download only the CC0 items of 4.1.

---------------------------------------------------------------------------------------------------------------------

## 5. Top 15 changes for perceived realism and depth (first-person walk, eye 1.6 m), in priority order

1. **Cars from silhouette up (section 1).** Parked cars are the largest objects at eye level, 2-10 m away, on every
   street; 442-tri boxes are the weakest asset. Correct side profile per type (tall wagon / height wagon / kei van /
   kei truck / minivan), real tyre size and arch gap, dark arch liners and under-body, recessed glass with black
   borders, seats/headrests/steering wheel on the right, mirrors, handles. Target 6-12 k tris LOD0 + LODs.
2. **Eave edge assembly against the sky (2.2).** At dusk every roof edge is a silhouette against the bright sky:
   600-900 overhang, 150-210 fascia, half-round 105/120 gutter with brackets, 60 mm downpipes with swan-necks,
   scalloped J-tile eave row, ridge stacks with 鬼瓦. Highest "Japanese house" recognition per triangle.
3. **Utility poles and cables (2.8).** Also sky silhouettes: taper 0.19 -> 0.35, HV crossarm 1.8-2.4 with three
   insulators, 1-3 transformer cylinders, LV rack, telecom bundles with closures and slack coils, step bolts from
   2 m, yellow-black sleeve, guy wire with yellow guard. Japanese streets are recognised by this web.
4. **Kerb, L-gutter and pavement edge (3.1).** Always in the lower third of the frame while walking: 5 cm pavement
   step, kerb blocks with 0.6 m joints and rounded edges, dished L-gutter apron, lids/gratings with real frames,
   asphalt-to-concrete seam. Gives scale and the strongest small contact shadows.
5. **Window assemblies (2.1).** Every facade: frame proud 10-30 mm, two glass planes stepped 35-50 / 25-35 mm,
   meeting stiles, sill flashing, grilles 75-100 off the wall on wet-room windows, shutter boxes 0.2-0.26 or
   戸袋 pockets 0.12-0.18 deep. Shallow (not masonry-deep) is the realistic Japanese read.
6. **Block walls (2.3).** Eye-level along every lane: 400 x 200 module with recessed joints, pierced decorative row,
   capping 20-30 wider, buttresses every 3.4 m on tall walls, base course, staining at the foot.
7. **Exterior equipment at real size (2.6).** AC outdoor units (0.54 x 0.68 x 0.24, fan grille cavity, pipe duct
   to the wall), gas water heaters 0.53 x 0.35 x 0.17 with pipes, EcoCute pairs, meters, LP cylinders, vent hoods.
   Breaks flat walls and gives depth at 1-3 m from the player.
8. **Balconies (2.4).** 0.9-1.0 deep slabs with a thick edge, vertical-bar railings at 1.1 m (light passes through:
   shadow stripes), laundry poles on brackets, AC unit, partitions on apartments. Big cast shadows on facades.
9. **Bevel pass on all hard edges (0).** 5-20 mm bevels (2 segments) on walls, kerbs, sills, slabs, poles, cars,
   vending machines: the low dusk sun then draws highlight lines that survive the smear; cheap in triangles.
10. **Vending machines at 1.83 m with a recessed lit window (3.5).** The brightest objects at night; a deep front
    (lit window behind glass, dark outlet slot, plinth, side vents, recycle bins) makes the light read as
    coming from inside a real box.
11. **Road surface variety (3.4).** Two or three asphalt textures (Road012A-015A) + saw-cut patches with sealed
    edges + utility trench strips + raised/sunk covers with repair rings + worn thick paint. Large share of the
    screen; flat uniform asphalt is a typical "game" tell.
12. **Entrance clutter (2.5).** Door canopies 0.6-0.9 deep, 1-3 porch steps, gate posts with intercom/mailbox
    (blank nameplates), carport posts, parking pads with joints and oil stains, a covered car (Poly Haven CC0).
13. **Weeds and dirt at junctions (3.4).** August: tufts at wall bases, kerb joints, pole bases, gutters; moss in
    gutter joints; rain streaks under sills. Ties objects into the ground; cutout cards, about 1 per 1-3 m.
14. **Roofing materials by era (2.2).** J-tile waves on old houses, slate with stepped courses (RoofingTiles013A),
    standing-seam galvalume on 2010s box houses with 軒ゼロ: variety of roof edges reads as a real mixed street.
15. **Contact darkness (all).** SSAO (radius 0.25) is weak at this scale, so add geometry darkness: black under-car
    planes, dark gaps under gates and shutters, shadow strips at wall bases (baked lightmap AO helps; check the
    lightmap texel density on small parts like gutters and sills).

Reasoning order: 1 = largest and nearest objects, currently the lowest quality; 2-3 = sky silhouettes that the
dusk scene shows on every frame; 4-8 = eye-level and ground-level elements within 1-10 m; 9 = global multiplier;
10-15 = local quality and variety.

---------------------------------------------------------------------------------------------------------------------

## 6. Sources (all URLs used)

Cars: https://www.honda.co.jp/Nbox/common/pdf/nbox_spec_list.pdf ;
https://www.tc-v.com/specifications/suzuki/wagon+r/fa_mt_0.66/140763/ ;
https://carview.yahoo.co.jp/ncar/catalog/suzuki/alto/gradeid/156715/ ;
https://www.tc-v.com/specifications/suzuki/carry+truck/kc_mt_0.66/142163/ ; https://www.suzuki.co.jp/car/carry/capacity/ ;
https://www.tc-v.com/specifications/suzuki/every/join_turbo_high_roof_at_0.66/129413/ ;
https://www.tc-v.com/specifications/daihatsu/hijet_cargo/cruise_turbo_sa_iii_high_roof_at_0.66/146238/ ;
https://cobby.jp/hijet-tire.html ; https://toyota.jp/pages/contents/yaris/001_p_001/pdf/yaris_spec_202604.pdf ;
https://www.honda.co.jp/FREED/common/pdf/freed_spec_list.pdf ; https://car.motor-fan.jp/catalog/TOYOTA/10102047/10141628 ;
https://www.carsales.com.au/research/nissan/serena/2024/ ; https://en.wikipedia.org/wiki/Kei_truck ;
https://en.wikipedia.org/wiki/Daihatsu_Tanto ; https://ant-llc.co.jp/car/nbox/color ;
https://www.kurumaerabi.com/ranking/body_color/ ;
https://developer.microsoft.com/en-us/games/articles/2025/12/level-of-detail-vehicle-models-simplygon/
Plates: https://www.mlit.go.jp/common/001461030.pdf ; https://www.mlit.go.jp/common/001114812.pdf ;
https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Japan
Buildings: https://www.jsma.or.jp/Portals/0/images/useful/houreikijun/kikakusunpo(20210426).pdf ;
https://assets.lixil.com/content/dam/lixil-assets/manual/201906/MAJ-800E.pdf ;
https://www.athome.co.jp/contents/custom/build-design/under-the-eaves/ ;
https://www.komeri.com/contents/event/18_amadoi/index.html ; https://www.monotaro.com/g/06939791/ ;
https://www.pref.yamanashi.jp/documents/86160/heinokijyun.pdf ;
https://panasonic.jp/aircon/products/CS-222DJR/spec.html ; https://panasonic.jp/ecocute/products/HE-Y37LQV/spec.html ;
https://www.sunrefre.jp/gas/brand/rinnai/list-kabe/set/RUX-A2406W-E_MC-145V(A)/
Poles: https://www.hcic.co.jp/upload/files/catalog/catalog_00001.pdf ;
https://www.tepco.co.jp/pg/consignment/pole/pdf/sank10-j.pdf ; https://www.tepco.co.jp/pg/consignment/pole/joint-pole.html ;
https://www2.panasonic.biz/jp/terasu/skill/dictionary/pole-mounted.html
Streets: https://www.mlit.go.jp/kisha/kisha05/06/060203/03.pdf ; https://www.milcon.co.jp/data/pdf/product_2599.pdf ;
https://www.pref.nagano.lg.jp/choken/jigyo/documents/02r7concrete2p.pdf ;
https://www.city.hiroshima.lg.jp/_res/projects/default_project/_page_/001/046/468/ippannyou.pdf ;
https://www.city.oita.oita.jp/o183/documents/manho-rukouzousetumeihyou1.pdf ;
https://www.pref.shizuoka.jp/police/_res/projects/project_police/_page_/002/005/384/kijyun08.pdf ;
https://www.kkr.mlit.go.jp/osaka/anzen/jitensya/pdf/jitensya3.pdf ;
https://www.suntory.co.jp/softdrink/jihanki/vending-machine/standard/index.html
Assets: https://api.polyhaven.com/assets?type=models ; https://polyhaven.com/a/covered_car ; https://ambientcg.com (API v2) ;
https://kenney-assets.itch.io/car-kit ; https://hiyamagames.itch.io/japanese-car-pack-vol2 ;
https://api.sketchfab.com/v3/search (queries: vending machine, kei, kei truck, utility pole, ...) and the model pages in 4.2/4.3.

Gaps worth a photo check before modelling (not verified here): windscreen angles (1.3), J-tile 53A working size,
slate 910 x 414 x 5.2, step-bolt start height and pitch, transformer size, balcony railing rule text (令126条),
L-gutter cross-section of Saitama City's standard drawing.
