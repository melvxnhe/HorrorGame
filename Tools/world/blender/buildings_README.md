# Buildings of the Iwatsuki world (owner: buildings)

Procedural buildings for every item of `buildings` in `Assets/Iwatsuki/Layout/iwatsuki_layout.json` (789: 121 core,
the rest backdrop), built at their true world position (WORLD.md: Blender X east, Y north = layout z, Z up; front faces
compass bearing `facing`). Brief: `Tools/world/brief/iwatsuki-world-design-prompt.md` (W§3, W§4, W§5a, W§8).

## Run

```
/home/user/bpyvenv/bin/python Tools/world/blender/buildings.py              # textures + all chunks + materials json (~25 s)
/home/user/bpyvenv/bin/python Tools/world/blender/buildings.py --no-tex     # skip the texture script (~2 s)
/home/user/bpyvenv/bin/python Tools/world/blender/buildings.py --only=b_r122n_14,J,Bldg_Pref2   # some ids, types or chunks, nothing exported
/home/user/bpyvenv/bin/python Tools/world/blender/buildings.py --no-tex --no-export --preview --view=origin --view=pref2
                                                                            # self-check renders to /tmp/bldg_preview_<view>.png
```

Views (in `buildings_preview.py`): origin, west, south, pref2, plaza, mound, scaffold, bell, station, store, r122e, hall,
aerial. `--no-others` leaves out the Streets_/Nature_ chunks the preview otherwise imports for context.
Deterministic: every choice comes from `random.Random(md5(id:variant))`; two runs give byte-identical PNGs and json.

Files: `buildings.py` (entry point: chunk split, FBX export via `wlib.export_fbx`, registry), `bldg/` (the generator in modules),
`buildings_preview.py`, `Tools/world/textures/buildings_textures.py` (entry point of `bldg_tex/`: all textures and the sign atlases),
`Tools/world/materials/buildings.json`; `bldg_hash.py` (which objects did a change touch?), `bldg_budget.py` (what do they cost?).
Which module holds what, and what the modules rely on: `Design/AssetQuality/buildings/MODULES.md`.

## U1 asset upgrade (2026-12-09)

Eave boxes (fascia, soffit, half-round gutters on brackets, 60 mm downpipes with swan-necks), roofing by era (J-tile courses,
eave lips, noshi ridges and oni tiles; slate courses; zero-eave galvalume with standing seams), windows and doors in real wall
openings (two stepped panes, meeting stiles, sill flashing, shutter boxes with rails, bar grilles off the wall), bar railings,
laundry poles, real-size AC units / water heaters / meters / vent hoods, parapet coping caps, backdrop fascias. Small parts of
each core building are in a second object `<id>_detail` (no collider). Total 530 666 tris (was 75 616), largest chunk 121 k.
Details, tri table, albedo means and gaps: `Tools/world/upgrade/buildings_U1.md`. The table below is the state before U1.

## Outputs

| Chunk (`Assets/Iwatsuki/Art/World/`) | Buildings | Objects | Triangles |
|---|---|---|---|
| Bldg_R122_North | 23 | 23 | 10 778 |
| Bldg_R122_South | 18 | 18 | 10 288 |
| Bldg_RailRoad | 14 | 14 | 8 050 |
| Bldg_MoundLane | 15 | 15 | 6 886 |
| Bldg_BackLanes | 27 | 27 | 14 302 |
| Bldg_Pref2 | 22 | 22 | 10 962 |
| Bldg_Civic (hall P9, museum P10, canopy) | 3 | 3 | 918 |
| Bldg_Landmarks (condo tower, station, bell tower) | 3 | 3 | 1 844 |
| Bldg_Backdrop_West / North / South / East | 122 / 195 / 162 / 185 | 1 each (merged) | 2 088 / 3 562 / 2 834 / 3 356 |
| **Total** | 789 | | **75 868** |

Core buildings are one object per building, named by layout id, origin at the footprint centre (vertices rotated,
object translated); backdrop chunks are one merged mesh in world coordinates. All far under the budgets (150 k per chunk,
~700 k for the set).

- Materials: 62 `IW_` names in `Tools/world/materials/buildings.json` (prefixes `IW_Bldg_*`, `IW_Window_*`, `IW_Roof_*`;
  no clash with streets/nature). Each entry also carries an optional `note` string (ignore it).
- Textures: 33 folders `Assets/Iwatsuki/Art/Textures/Bldg_*` (53 PNGs, 1024² or smaller, SignBand 2048²), all own
  procedural work; normals for siding, panel, brick, mosaic, timber, louvre, block, roof tile, roof seam, shutter, amado.
- Windows (2026-12-09, W§8 night = "a few lit windows"): 1 508 core windows; `IW_Window_LitWarm` / `LitCool` lit in evening and
  night (238 = 15.8 %), `IW_Window_LitWarmEve` / `LitCoolEve` lit in the evening only (193 = 12.8 %; their registry entries
  `<name>_Night` are dark glass, swapped in by IwNightEmissives / preview.py), `IW_Window_LitNight` (`night_only_emission: true`,
  117 = 7.8 %): evening 28.6 %, night 23.5 %. The rest `IW_Window_Dark` (2 x 2 variant atlas) or closed amado (115).
  Backdrop facades: `IW_Bldg_Facade<Tint>_Night` use `Bldg_Facade_EmissionNight.png` (40 % of the evening's lit bays, ~11 % of all).
  `buildings.json` lists a used material's `_Night` state too. Shop glass, the convenience store, the hall café, the station concourse and lit sign bands glow
  (`night_only_emission: false`). Backdrop facades carry their lit windows in an emission texture (~28 % of bays).
- Signs (W§5a): `Bldg_SignBand` (41 cells) and `Bldg_SignVert` (8 cells) atlases, Noto Sans/Serif CJK JP, index in
  `Assets/Iwatsuki/Art/Textures/Bldg_SignBand/Bldg_Signs_index.json`. Only the layout's invented names plus 岩槻駅 /
  いわつき Iwatsuki, 岩槻人形博物館, 時の鐘. No logos, house numbers, room numbers or nameplates. Text is never stretched:
  long sign boards show the text cell at its own 4:1 aspect on a board in the sign's background colour.
- Previews: `Captures/world/bldg_origin.png` (P0 heading 49), `bldg_pref2.png` (Pref Rd 2 from P7),
  `bldg_railroad_scaffold.png` (the 1980s block in scaffolding with the café).

## What each type gets (W§4)

A: base band, mortar/siding walls, hip/gable tile roof with gutters (hip_tile: ridge and hip caps, onigawara), sash
windows with amado boxes (grey or brown, some closed), grilles, an upper balcony with alu rail and laundry pole, entrance
door with canopy and steps, AC unit, gas + electricity meter, rain pipes, TV antenna on ~45 %, front block wall /
block + steel fence with gate posts, sliding gate and parking pad from the layout `front` field.
B: galvalume + white panel split facade, slit windows in black frames, flat (thin coping) or shed roof, deep door canopy.
C: ground-floor roll-up shutters (garage or shop) or glass shop front, sign band / vertical blade / roof-edge sign,
windows and an occasional balcony above. The P3 store: white box, lit glass front, flat canopy, lit fascia with the
invented chain's yellow-over-purple stripes (purple text on white; changed 2026-12-09 from teal / orange).
D: timber ground floor with glass shop front and timber posts, tiled lean-to hisashi (1.35 m), kanban board, lattice
windows, heavy hip tile roof (0.95 m eaves, caps).
E: external corridor with rows of identical doors, meter cabinets and barred kitchen windows, two-flight steel stair
with landing and rails, balconies with partitions / AC units / laundry poles on the other side (turned to the street
for most blocks), name plate on a low pier. `b_mound_apartment80s`: lit café front + sign, steel tube scaffolding with
plank decks and mesh sheets on part of the bays.
F: ribbon windows (cool-lit), pilotis car park with columns and a glazed entrance, rooftop plant box. The P2 clinic:
red-brick-tile ground floor, white panel upper floor with a rounded corner, pilotis floor with red pavers, bay lines,
arrows and bay numbers 25/26, red medical band with a white cross (lit) and a vertical blade.
G: hall: glass ground floor (café part lit), dark louvre band, shallow dark-metal hip roof with 1.8 m eaves;
museum: louvre walls, lit glazed entrance, hipped dark-metal perimeter roof around a flat centre with solar rows, name plate.
Canopy: 3.6 x 68 m flat steel roof on thin black posts every ~4 m.
Landmarks: condo tower (14 storeys, balcony slabs and parapet bands front and back, roof machine room, lit lobby,
name plate); station (columns between the tracks, glass passage deck at 7.2-12.6 m, central hall to 17 m, stair towers at
both ends inside the 45 m footprint, exit canopies, lit 岩槻駅 boards); bell tower (earth platform 2.1 m with stone kerb and
steps, four 25 cm posts on stone footings with tie beams, upper floor with railing, bronze bell, hipped clay-tile roof
with caps, total 10.5 m).
Backdrop: walls with the facade window atlas (u offset per building), hip/gable/shed/flat roof with soffit, blank or named
sign band for shops.

## Simplified

- Windows, doors, shutters are proud of the wall (no wall openings, no interiors); glass and shop interiors are textures.
- Stairs are sloped steel slabs (no individual treads); railings and fences are alpha-cutout quads.
- No gutters on flat roofs, no downpipes on the backdrop; backdrop windows are texture only.
- Station: simplified steel bridge building, no platforms or roofs over the platforms (railway owner's area).

## Deviations / notes for the lead (one line each, proposed DECISIONS rows)

- Previews are Cycles CPU renders with the real textures, not Workbench: the container has no EGL/GPU, Workbench cannot start.
- Front yard walls, gates and parking pads are built from each building's `front` field by the buildings owner (except where a layout `walls` item already runs along the yard, e.g. `w_origin_blockfence`).
- AC outdoor units, gas and electricity meters, meter cabinets and rain pipes are building geometry; the streets kit's `Prop_ACUnit` / `Prop_GasCylinder` placements are extra.
- E blocks: balconies face the street unless the corridor is chosen (35 %, always for `b_west_brown4`); the stair sits inside the footprint, so the corridor-side volume is 1.3 m behind the front line.
- P2 clinic: the rounded corner and the pilotis are on the west half (towards the origin) [I].
- The 1980s block's café sign and the scaffolding stand up to 1 m in front of the footprint (yard depth 1.0 m).
- Machiya hisashi (1.35 m) and vertical blade signs (~1.1 m) overhang the pavement above 2.9 m / 3.4 m.
- Bell tower platform 10.4 m square at the base, 7.2 m at the top [I]; roof plan slightly rectangular so the hip has a short ridge.
- Station name boards carry 岩槻駅 + いわつき Iwatsuki on white panels, no operator logo (W§5a); museum plate 岩槻人形博物館 on the building.
- Backdrop shops with `name_ja: null` get a blank coloured band (no text).
- Noto Sans/Serif CJK JP (SIL OFL 1.1) is baked into the sign atlases: needs the CREDITS.md row named in WORLD.md.

## Known gaps

- No Kit pieces (`Assets/Iwatsuki/Art/Kit/Bldg_*`): everything is in world chunks.
- Long side walls of some D/B buildings are plain; window density on side walls is deliberately low.
- Lit window choice is per window, not per room; curtains repeat from a 4-variant atlas.
- Not checked in Unity: material import, cutout sorting, lightmap UV generation on the thin window frames.
