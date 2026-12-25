# WORLD: the Iwatsuki street world (phase W)

Contract for everyone who builds the outdoor game world. Brief: `Tools/world/brief/iwatsuki-world-design-prompt.md` (a copy of the
project's world design prompt; "W§" = its sections, e.g. "W§3.5"). Labels [V] verified / [M] measured / [I] inferred are the brief's.
CLAUDE.md hard rules stay in force (Built-in, Gamma, Forward, FtfLook post stack unchanged, no fog, no flashlight, free assets only,
CREDITS.md for every external asset, nothing taken from Fears to Fathom). Deviations from the brief get a DECISIONS.md row `W<n>`.
Updated 2026-12-24 for phase FR (full review, graphics loop, repairs after three picture checks; DECISIONS FR rows). The order in which everything is built:
`Tools/rebuild_all.sh --list`; which steps it leaves out: HANDOVER.md "Rebuild".

## Decided by the human (2026-12-08)

- Openly set in the real Iwatsuki, Saitama City. Real public names (岩槻駅, 国道122号, 県道2号, 本町, 時の鐘, 愛宕神社, 岩槻人形博物館, 裏小路).
- No real business names or logos, no house nameplates (表札), no real house numbers. Private shops get made-up names (W§5a).
- In-world signs Japanese, never translated. Spoken lines English (not part of this phase).
- Mid-August, sunset about 18:30. Evening scene = dusk, light made for 18:40; night scene = same world, lamps on, cold moon; day scene.
- The game starts on Friday 15 August 2025 at 17:58 (FR-1). Dates and weekdays on papers, calendars and banners follow the year 2025 (FR-90).
- The story premise is NOT confirmed: the world stays story-neutral. No story props, no doll-horror dressing beyond what the real town has.

## Pipeline

```
Tools/world/layout/build_layout.py   -> Assets/Iwatsuki/Layout/iwatsuki_layout.json   (single source of truth for positions)
                                     -> Captures/world/map_topdown.png                   (2D plan for review)
Tools/world/cafe/cafe_layout.py      -> puts the café into that JSON; must follow every full run of build_layout.py
Tools/world/textures/*.py            -> Assets/Iwatsuki/Art/Textures/<Name>/<Name>_Color.png (+ _Normal, _Emission)  (procedural, own)
Tools/world/blender/*.py  (bpy 5.3)  -> Assets/Iwatsuki/Art/World/<Chunk>.fbx          (world chunks, built in world coordinates)
                                     -> Assets/Iwatsuki/Art/Kit/<Piece>.fbx            (reusable props placed by the layout)
Tools/world/textures/town_wear.py    -> where the ground is worn, dusty or mossy, painted from the layout and the lanes: again after a layout change
Tools/world/blender/streets_edges.py -> Streets_Edges.fbx: soil, moss and leaves over the borders of the ground; LAST, it needs the finished chunks
Tools/world/blender/light_build.py   -> Light_Fittings.fbx and materials/light.json: the fittings of the small lamps lamp_g2_* of the layout
Tools/world/people/people_prepare.py -> Tools/world/people/src/*.npz and Art/People/: the figures in cars, bus, taxi (from MakeHuman CC0 data; only for new figures)
Tools/world/sky/make_skies.py        -> Assets/Iwatsuki/Art/Skies/: the town's own dusk and night sky and what glass mirrors
Tools/world/materials/<owner>.json   -> material registry, merged by the Unity builder
Tools/world/materials/looks/*.json   -> looks laid over the registry (shader, dirt, mirror ...); no generator writes them, so they are never lost
Assets/Iwatsuki/Editor/  (C#)        -> builds Assets/Iwatsuki/Scenes/Iwatsuki_{Evening,Night,Day}.unity in a Unity session
Tools/world/blender/preview.py       -> Captures/world/*.png   (Blender previews of the assembled world; not the look check)
```

Run Blender scripts with the bpy venv: `/home/user/bpyvenv/bin/python Tools/world/blender/<script>.py` (bpy 5.3.1 = Blender 5.3 as a module).
Python texture/layout scripts: the same venv (numpy, Pillow). Japanese text: Noto Sans CJK JP / Noto Serif CJK JP from
`/usr/share/fonts/opentype/noto/` (SIL OFL 1.1; text is baked into PNG sign textures, one CREDITS.md row).
Every script is deterministic (fixed seeds) and idempotent: re-running it rewrites its own outputs only. FBX files get new time stamps:
`Tools/world/blender/fbx_diff.py <old> <new>` says whether a mesh really changed; restore the files that did not.

Helpers of the generators (phase FR; none of them runs alone unless it says so in its head):

| Called by | Helpers |
|---|---|
| `buildings.py` | `entrances.py` (doors, porches), `shop_rooms.py` (rooms behind shop windows, the store), `window_rims.py` (light of a lit window on the wall under and round it and on its frame, FR-562, FR-619), `backdrop_kit.py` (outline of far houses); pictures: `door_textures.py`, `store_textures.py`, `shop_textures.py`, `win_things.py` |
| `streets_build.py` | `streets_vending.py`, `streets_poles.py`, `streets_small.py`, `streets_ao.py` (corner shade for `Iwatsuki/Prop`), `car_dress.py`, `ground_uv2.py` (lightmap UVs of flat ground); picture of the phone box: `phone_box.py` (FR-440) |
| `nature_build.py` | `nature_trees.py`, `nature_mound.py`, `nature_shrine.py`, `nature_verge.py`, `nature_border.py`, `nature_ground.py`; picture: `nature_shrine_textures.py` |
| `nature_lib.py`, `streets_world.py`, `streets_edges.py` | `winding.py`: stops the generator when faces look the wrong way (FR-450). Unity does not draw such faces, a Blender preview does |
| vehicles, bus, taxi, ride body | `Tools/world/people/people.py` (puts a figure into a seat), `body_cut.py` (cuts arms and legs with closed ends, FR-460), `cabin_light.py` (light of the cabin lamps in the vertex colour) |
| `Tools/world/station/scenery.py` (view from the train) | `scenery_world.py`: the three lines of houses, fields and poles that are rendered |
| (run alone, stage `textures`) | `town_wear.py`, `town_ground.py`, `town_road.py`, `town_edges.py`, `street_things_textures.py`, `small_life.py` |
| café | `cafe_work.py` (kitchen, staff room, yard), `cafe_facade.py` (upper floor, FR-494), `item_paper.py` (paper of the pocket items) |

Checks (all with the bpy venv). The layout checks are steps of `Tools/rebuild_all.sh`; the figures and the view from the train are in `Tools/verify_all.sh`. After your own change run them by hand:

| After a change of | Run | It fails when |
|---|---|---|
| the layout | `Tools/world/layout/validate_layout.py` (`build_layout.py` runs it) | an id is there twice, houses overlap or stand in a road, a sign has a real name |
| the layout | `Tools/world/layout/check_walkable.py` | the player cannot get through on a route or a pavement |
| the layout | `Tools/world/upgrade/check_clearance.py` (`--pairs-only` for the last part alone) | a prop or a parked car sticks in a house, a wall or a pole, or a prop in another prop or in a small lamp (FR-542) |
| the layout, houses, walls | `Tools/world/layout/check_ways_back.py` (6 minutes; `--at x z` for one place) | the player can get or drop somewhere and has no way back (FR-430) |
| any model | `Tools/world/blender/winding.py <fbx>...` | faces look the wrong way |
| houses, signs, lit windows | `Tools/world/blender/check_houses.py` (a minute) | the light of windows is laid twice or adds up too high, a sign has two planes, a cable hooks on a window (FR-562, FR-655, FR-656) |
| the ground or its borders | `Tools/world/blender/streets_edges.py --check`, `Tools/world/textures/town_road.py --check` | there is a hole beside a house (FR-574), pieces lie too near on the light page (FR-638, FR-647), a paving loses its joints (FR-575) |
| the café | `Tools/world/cafe/cafe_faces.py` (`cafe_build.py` runs it) | one can see through a wall, or a thing takes its light from another room (FR-585, FR-608, FR-642) |
| people, bike, scooter, bus | `Tools/world/people/check_figures.py` (seconds) | one can look into an open arm or leg, also with the bar turned (FR-523), or a passenger sticks in the bus |
| the view from the train | `Tools/world/station/scenery_view.py --check` | pictures do not join, or their brightness is wrong. `--out DIR` shows the view as a passenger has it |

Small props the layout names: `streets_kit.py --instances` after every change of the layout's props. One part of the committed layout can be written alone, the rest
stays as it is (a full run of `build_layout.py` drops the café and needs `cafe_layout.py` after it): words on banners `build_layout.py --banners`, clutter at wall
feet `build_layout.py --small` (`fill_small.py`, ids `pr_p4_*`), small lamps `lights_r2.py` (`lamp_g2_*`), garden trees at lamps `plants_r2.py` (`v_g2_*`).

## Coordinates (one rule for everything)

- World grid of the brief: origin (0, 0) = the Street View spot P0, **+X east, +Z north, 1 unit = 1 m**, Y up. Bearings compass (0 = N, 90 = E).
- Layout JSON uses `[x, y, z]` in that grid (Unity axes).
- **Blender works in its natural frame with world X = east, Y = north, Z = up**, so layout `[x, y, z]` = Blender `(x, z, y)`.
- World chunks are modelled at their true world position in Blender. At export a mesh of 5,000 triangles or more that is wider than 120 m is cut
  into cells of 60 m (`wlib.split_wide`, FR-91): in Unity it is `Streets_Walls_c08_09`, not `Streets_Walls`. Kit pieces are modelled at their own origin: origin = centre of the
  footprint at ground level, **front (street side) facing Blender -Y**, metres, real-world size.
- Layout instances carry `facing` = compass bearing the front points to. Blender preview placement: `rotation_euler.z = radians(180 - facing)`.
- FBX export (only through `wlib.export_fbx`): Blender defaults `axis_forward='-Z', axis_up='Y'`, `apply_scale_options='FBX_SCALE_ALL'`,
  `bake_space_transform=False`, mesh only, no cameras/lights, no embedded textures. Unity imports with `bakeAxisConversion = false`, which maps
  Blender (x, y, z) to Unity (-x, z, -y). The Unity builder therefore parents every imported model under a wrapper with **local yaw 180**,
  giving Blender (x, y, z) -> Unity (x, z, y). World chunks: wrapper at the origin, yaw 180. Kit pieces: total yaw = `facing`.
  `Assets/Iwatsuki/Art/Kit/IW_AxisProbe.fbx` (an asymmetric marker, vertex tip at Blender (10, 20, 3)) is checked by the builder:
  `FTF-CHECK world axis mapping` must find the tip at Unity (10, 3, 20). If the first Unity run fails it, change the one constant in the builder.

## Materials

- Built-in pipeline. Standard shader, or one of our own in `Assets/Iwatsuki/Shaders/`. A material with holes needs a shader that can cut out (FR-250).

| Shader | For |
|---|---|
| `IW/Town` | roads, ground, walls (painted wear map, dirt, moss, highlight of baked lamps) |
| `IW/Foliage` | leaves, grass, trees |
| `Iwatsuki/Prop` | painted things that stand still: dirt by world position, so never on anything that moves (FR-322) |
| `Iwatsuki/Asset` | things with a texture set of their own, baked from a high-poly (phase AQ, `Tools/world/blender/assetlib.py`): `_Color`, `_Normal`, `_Mask` in the set's own folder under `Assets/Iwatsuki/Art/Textures/`, its name begins with `Asset_`; on moving things without `IW_DIRT_WORLD` |
| `Iwatsuki/Paint`, `Iwatsuki/Clear Glass` | car paint, chrome, lamps; glass one looks through |
| `Iwatsuki/Cabin`, `Iwatsuki/Person` | inside of vehicles; people in them (FR-331) |
| `Iwatsuki/Window`, `Iwatsuki/Shop Room`, `Iwatsuki/Shop Pane` | house windows with a room behind them, shop rooms, their panes |
| `IW/Interior`, `IW/InteriorGlass` | café: polished things and window glass, with the pictures of its lamps (FR-350) |
| `Iwatsuki/Sky`, `Iwatsuki/ContactShadow`, `Iwatsuki/LightPool`, `Iwatsuki/Road Glow` | sky; shadow and light on the ground |
| `Iwatsuki/Window Rim` | light of a lit window on the wall round it (FR-562, FR-619): added like the light of a lamp, so a dark wall takes it too |
| `Iwatsuki/Scenery` | the blended pictures behind the train's windows (FR-471) |
| `Iwatsuki/Cloth`, `Iwatsuki/Insects`, `Iwatsuki/Sitter`, `Iwatsuki/Birds`, `Iwatsuki/Drip`, `Iwatsuki/Rotor`, `Iwatsuki/Steam`, `Iwatsuki/TvGlow`, `Iwatsuki/LampDip` | small life (FR-380 on) |
| `Iwatsuki/Hidden` | a slot that draws nothing |

- Textures 1024² (2048² only for large surfaces; asset sets 512² to 2048² by their pixels per metre), bilinear, mipmaps, aniso forced (§10.3 step 3).
- One paint for the houses: a material of `buildings.py` that is only a colour becomes a cell of `IW_Bldg_Parts` (FR-316). To add one: an entry in the
  registry as usual; `write_parts()` paints it. A name that only C# asks for goes into `KEEP`, or the registry loses it.
- `looks/*.json`: one file per subject (`town`, `walls`, `props`, `vehicles`, `glass`, `metal`, `cloth`, `night`); later rules win.
- Blender material names = Unity material names, prefix `IW_` (e.g. `IW_Asphalt`, `IW_RoofTile_Grey`). Each owner lists its materials in
  `Tools/world/materials/<owner>.json`: `{"IW_Name": {"color": [r,g,b], "albedo": "Assets/.../X_Color.png" | null, "normal": ... | null,
  "smoothness": 0.1, "metallic": 0, "emission": [r,g,b] | null, "emissionTex": ... | null, "tiling": [1,1], "cutout": false, "night_only_emission": false}}`.
  Optional since phase AQ: `"mask"` (path, R metallic, G corners, B dirt, A smoothness; shader `Iwatsuki/Asset`). Since phase FR: `"shader"`, `"props"`, `"keywords"`, `"bumpScale"`, `"reflections"`, `"night_emission"` (the head of `IwMaterialBuilder.cs`
  explains each). Colours are sRGB 0-1 (Gamma project). A name is owned by exactly one file. Existing Look Lab textures (ambientCG, already in CREDITS.md,
  `Assets/LookLab/Art/Textures/`) may be referenced by path, e.g. Asphalt033, Grass004, Metal009, PaintedPlaster017.
- UVs in metres for tiling surfaces (1 UV unit = 1 m unless `tiling` says otherwise). Lightmap UVs: flat ground and café bring their own; buildings, walls, poles and stations get
  them from `IwLightmapUv` in the import; only the rest from Unity (FR-181, FR-186).
- Layers (`IwDrawDistance`): 8 Vehicle, 9 SmallProp (under 2 m), 10 LowProp (under 0.65 m, plants under 0.65 m too). LowProp is drawn half as far as SmallProp, but never
  less than 60 m: High 100 m, Medium and Low 60 m. The kit builder sets the layer; a thing that glows or has LODs stays on Default.
- Emission above about 0.5 blooms (vending machines, store sign, signal lenses, crossing lights, lit windows, W§8).

## Levels of detail in a chunk

For things that stand in a world chunk and are worth more triangles near than far: poles, wall sections, road pieces. One rule for all (`IwWorldBuilder.Lods.cs`, phase AQ; `assetlib.lod_group` makes it in Blender):

| Object in the FBX | What it is |
|---|---|
| `Streets_Poles_017` | an empty at the origin, **one per thing**; the name begins with the name of the chunk file |
| `Streets_Poles_017_LOD0` | under it: what one sees near. Only this level hides things behind it and is read for light sources, ground heights and cloth |
| `Streets_Poles_017_LOD1`, `_LOD2` | under it: fewer triangles, same place, the same materials or fewer. No level left out, at least two |
| `Streets_Poles_017_COL` | under it, may be missing: a low closed mesh to bump into, never drawn; its material gives the footstep sound. Without it LOD0 is the collider. A thing without levels may have one too: `X` and `X_COL` |

- Switch distances: `LodRows` in `IwWorldBuilder.Lods.cs`, by the beginning of the name, in metres from the edge of the thing to the eye: poles and lamps 16 / 45, walls 12 / 35, roads 10 / 28, others 14 / 40. Nothing ends
  unless the row says so. A family adds or changes its row. A thing may be at most about 2.3 times as long as its first distance (walls 25 m), or LOD1 comes too late.
- Import: nothing to set. Lightmap UVs come as for the rest of the file (`IwLightmapUv` for walls, poles and lamps, `ground_uv2.add` for roads: run it on every level, not on `_COL`). Every level has a lightmap of its own,
  LOD1 with half and LOD2 with a quarter of the texels per metre: about a third more light page. Unity bakes each level as if the others were not there.
- Things of one kind may share one mesh (objects with a transform): one mesh in memory, a lightmap place for each.
- `FTF-CHECK <chunk>: things with levels of detail` in the build and the same line in `IwWorldValidate` FAIL when two things lie under one parent (the importer would switch them together), a level is missing or a `_COL` is drawn.

## Folders and what writes them

The names of phase W, when five agents shared one tree. They still say which generator owns a file: never edit an output by hand, change its generator.

| Owner | Writes |
|---|---|
| layout | `Tools/world/layout/`, `Assets/Iwatsuki/Layout/`, `Captures/world/map_*` |
| streets (roads, markings, kerbs, gutters, poles, wires, lamps, signals, signs, railway, crossing, fences, furniture, cars) | `Tools/world/blender/streets*.py`, `Tools/world/textures/streets*.py`, `Tools/world/materials/streets.json`, `Assets/Iwatsuki/Art/World/Streets_*`, `Assets/Iwatsuki/Art/Kit/Prop_*`, `Assets/Iwatsuki/Art/Textures/Streets_*` |
| buildings (catalogue W§4, civic, bell tower, station and tower backdrop) | `Tools/world/blender/buildings*.py`, `Tools/world/textures/buildings*.py`, `Tools/world/materials/buildings.json`, `Assets/Iwatsuki/Art/World/Bldg_*`, `Assets/Iwatsuki/Art/Textures/Bldg_*` |
| nature (mound, retaining wall, trees, hedges, weeds, ground cover) | `Tools/world/blender/nature*.py`, `Tools/world/textures/nature*.py`, `Tools/world/materials/nature.json`, `Tools/world/materials/nature_baked_ids.json`, `Assets/Iwatsuki/Art/World/Nature_*`, `Assets/Iwatsuki/Art/Kit/Tree_*`, `Assets/Iwatsuki/Art/Textures/Nature_*` |
| unity (builder, import rules, player, lights, audio hookup, assembler fix, compile check) | `Assets/Iwatsuki/Editor/`, `Assets/Iwatsuki/Scripts/`, `Assets/Iwatsuki/Scenes/`, `Assets/Iwatsuki/Materials/`, `Assets/Iwatsuki/Generated/`, `Assets/LookLab/Editor/LookLabAssembler.cs` (build list only), `Tools/world/unity/` |
| lead (this contract, shared helpers, docs, git) | `WORLD.md`, `Tools/world/brief/`, `Captures/world/preview_*`, `Tools/world/blender/wlib.py`, `Tools/world/blender/preview.py`, `Tools/world/README.md`, DECISIONS/CREDITS/HUMAN_TODO/HANDOVER rows |

## Budgets

- Playable core about 280 x 200 m (W§2.3), backdrop ring low detail. Whole world under about 4.5 M triangles, one chunk FBX under 300 k (U1-1; it was 1.5 M and 150 k before). Counted by review
  round 5 on 2026-12-23: 1.85 M in all, the largest chunk 168 k.
- Chunks are split by area so lightmaps and culling stay sane (e.g. `Streets_R122`, `Bldg_R122_North`).
- Lightmap density: by chunk and by distance to the walk routes, pages 1024 (`IwWorldBuilder.LightmapScale.cs`, FR-182).
- All textures of the registries together stay under 480 MB (`IwMaterialBuilder` checks it; 290 before phase AQ, shares in `Design/AssetQuality/other/LEAD_DECISIONS.md`). The sum on 2026-12-24, everything merged: 281.4 MB
  (`Tools/unity/run_method.sh Iwatsuki.EditorTools.IwMaterialBuilder.BuildBatch`, log line "textures of the registries").
- A new chunk or prop must not make a fixed view more than 5 % heavier; graphics rounds 2 and 3 worked with 2 %; what went over it stands in VISUAL_LOG.md, "Accepted over the limit" (`IwDrawCount.CountBatch`, `Tools/game/render_census.sh`).
- Mixed lights: at most 4 overlapping anywhere (§10.3 step 6); street lamps Baked except the few the layout marks `mixed: true`.

## Naming in the world (W§5a), checked by the verifier

Allowed real text: 岩槻, 岩槻駅, Iwatsuki, 国道122号 / 122, 県道2号 / 2, 本町, さいたま市岩槻区本町 (district and chōme only), 時の鐘,
愛宕神社, 岩槻人形博物館, 裏小路, 止まれ, generic regulatory text. Forbidden: any real shop, chain, café, clinic, maker or rail-operator
name or logo (e.g. the real café or community-hall names, convenience-store chains, Tōbu logo), house numbers on a specific house, 表札.
Every made-up shop name is listed in `Tools/world/layout/NAMES.md` (written by the layout script) with a note that it is invented.

## Layout JSON schema (`Assets/Iwatsuki/Layout/iwatsuki_layout.json`, owner: layout)

All positions in the world grid (x east, z north, metres). 2D points are `[x, z]`; 3D are `[x, y, z]` (y up, 0 = street level; the
world is flat, W§1). `label` is "V", "M" or "I" from the brief. Every list item has a unique `id`. Unknown extra fields are allowed;
consumers ignore what they do not know. The layout owner may add fields, never rename or remove these.

```
meta        {origin_latlon, version, brief, notes}
bounds      {core: [xmin, zmin, xmax, zmax], world: [...]}                    playable core and backdrop ring
points      {"P0": [x, z], ... "P13": [...]}                                  the brief's key points W§2.1
roads       [{id, name_ja, kind: route122|pref2|railway_road|lane|backdrop, polyline: [[x,z],...], width (kerb to kerb),
              lanes, centre_line: orange|white|none, edge_lines: bool, strip: {side: left|right, color: green|ochre, width} | null,
              sidewalk_left / sidewalk_right: {width, paving: redgrey|concrete|asphalt, kerb_height} | null,
              markings: [{kind: stop_text|route_text|bike_arrow|zebra|stop_line, at: [x,z], facing, text?}], label}]
              left/right = seen walking along the polyline from its first point.
junctions   [{id, pos: [x,z], roads: [ids], signal: bool, zebras: [{a: [x,z], b: [x,z]}]}]
railway     {polyline, tracks: 2, gauge: 1.067, track_spacing, fence: [{polyline, side}], crossing: {id, pos, road, facing}}
mound       {id, outline: [[x,z],...], top_height, retaining_wall: {polyline, height}, shrine: {pos, facing}, memorial: {pos}}
lots        [{id, outline: [[x,z],...], use: building|coin_parking|empty_lot|vegetable_plot|plaza|car_park|garden|yard|parking_pad|railway_land}]
buildings   [{id, type: A|B|C|D|E|F|G|H|J|I_station|bell_tower|canopy|cafe, zone: core|backdrop, center: [x,z], size: [width_along_front, depth],
              facing, storeys, height, roof: hip|gable|flat|shed|hip_tile, roof_color, wall: mortar_beige|mortar_grey|siding_metal|
              galvalume_dark|white_panel|brick_tile|mosaic_white|timber_dark|concrete_white|plaster_white|none, ground: house|garage_shutter|
              shop_shutter|shop_glass|pilotis|lobby, front: {wall: block|block_fence|none, gate: slide|none, parking_pad: bool},
              shop: {name_ja, sign: band|vertical|roof|raised_letters|low_wall, colors} | null, variant (int seed), notes, label}]
walls       [{id, polyline, kind: block|block_fence|aluminium_fence|bamboo_fence|chainlink|board|guardrail|steel_fence|low_stone|hoarding, height, label}]
poles       [{id, pos: [x,z], height, crossarms, transformer: bool, lamp: lamp id | null, guard_sleeve: bool, plates: [text]}]
wires       [{id, from: pole id, to: pole id | [x,y,z] (service drop to a house), count, sag}]
lamps       [{id, pos: [x,y,z], kind: pole_arm|lantern3|security|port_post|votive|eave_bulb|canopy|canopy_eve|park_post|relay_mast|
              wall_arm|wall_box|board_arm|soffit_row|ground_spot, facing, color: cool|warm|green, mixed: bool, range, intensity, pole: pole id | null, bare?: true, fitting?: name, aim?: degrees up,
              fill?: factor of the second light alone (FR-624), throw?: {to: bearing, down: degrees under the horizon, cone, range, strength} a second soft cone (FR-702), reach?: metres from the wall (FR-576), size?: [w, d] and count?: panels of a soffit_row (FR-580)}]
              the kinds from votive on: one weak light in a fitting of its own (light_build.py). bare = the fitting belongs to somebody else;
              fitting = the fitting of another name than the kind (FR-456); aim = where a ground_spot points. Written by lights_r2.py; what each kind does: `LampKind` in IwWorldBuilder.Lighting.cs
props       [{id, kit: Prop_<Name>, pos: [x,y,z], facing, variant, text?, label}]   vending machines, signals, signs, mirrors,
              bicycles, cars, cones, bollards, post box, garbage point, AC units, gas cylinders, meters, planters, P sign, pay machine...
vegetation  [{id, kind: juniper_column|pine_niwaki|weeping_willow|ginkgo|cherry|broadleaf|bamboo|shrub|weeds|grass_patch|hedge|
              potted|potted_cluster|tall_weeds|flower_bed|garden_mix|garden_tree|street_tree|crape_myrtle|sunflower|crop_row|vine_wall|
              green_curtain, pos: [x,z], height, radius, facing, variant}]
emitters    [{id, kind: bell|crossing_bell|train_line|vending_hum|transformer_hum|ac_unit|traffic_line|cicadas|crows, pos: [x,y,z],
              polyline?}]            sound sources of W§7. Used: bell, crossing bell, cicadas, train line; vending_hum, transformer_hum and ac_unit by
              IwTownHums (FR-413). Not used: traffic_line (the cars have their own sound) and crows
spawns      [{id, pos: [x,y,z], facing, pitch, note}]   "start" = first position of a new game, on the south pavement of Route 122 (FR-93); "origin" (P0, facing 49),
              "west", "mound", "plaza", "crossing" are for pictures and tests
boundaries  [{id, polyline, kind: invisible|barrier|hoarding|crossing_closed|road_closed, height}]   keep the player in the core
walk_route  [[x,z], ...]    a walking route through the core for capture sets (W§10 step 1); walk_route_2: the second one
```

## Small life (`Assets/Iwatsuki/Layout/iwatsuki_smalllife.json`; graphics round 2, FR-380..FR-389)

What moves a little without being part of the story: cloth, insects at lamps, sitters on lit panes, drips, a kitchen fan, televisions behind curtains, an old
tube, bats. Written by hand, not by a generator; its `note` explains the fields. `IwWorldBuilder.SmallLife.cs` places it, the tests are `IwSmallLifeTests`. No sound.
Nearly all of it moves in the shaders on the clock of `IwWind.cs`; it stands still while the game is paused and in still captures. `IwSmallLife` only hides it behind
the menu picture and lets the old tube stutter (never with "Reduce screen effects").

Owner previews live in `Captures/world/<owner>_*.png` (bldg_, streets_, nature_); the lead's in `Captures/world/preview_*`.
