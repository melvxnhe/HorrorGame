# Picture studio

Pictures of single assets and of the town with the materials, light and filter of the game, without Unity (Blender's Cycles). For looking at your own work and for blind comparisons. The engine has the last word: see "How faithful it is".

## Commands

Run from the checkout whose models you want to see. Rendering goes through `slot.sh`; `pairs.py` and `sheet.py` do not need it. Runs over 8 minutes: in the background.

```
P=/home/user/bpyvenv/bin/python; SLOT=/home/user/aq_work/slot.sh; OLD=/home/user/aq_work/old          # OLD: untouched main, for the before pictures
$SLOT $P Tools/world/studio/studio.py --shots Prop_Bench --cams near,threeq --lights day,clay --raw --res 640x360 --out /tmp/look        # quick look by model name
$SLOT $P Tools/world/studio/studio.py --shots Tools/world/studio/shots/<id>.json --out <out> --tag new --res 960x540                     # after
$SLOT $P Tools/world/studio/studio.py --shots Tools/world/studio/shots/<id>.json --out <out> --tag old --res 960x540 --root $OLD         # before, same cameras
$SLOT $P Tools/world/studio/world.py --view "79,-12.5,38,4" --lights evening --out <out>                                                 # in the town: x,z,heading,pitch (down +)[,fov]
$SLOT $P Tools/world/studio/world.py --views Design/FullReview/graphics/views/ground_day.json --only "gr_parked*" --lights day --out <out>
python3 Tools/world/studio/sheet.py <out>/old <out>/new --by-name --match "*.game.png" --out both.png                                    # contact sheet, old beside new
python3 Tools/world/studio/pairs.py --old <out>/old --new <out>/new --out <out>/vote --match "*.game.png"                                # blind pairs; key: <out>/vote.key.json
python3 Tools/world/studio/pairs.py --count v1.json v2.json v3.json --key <out>/vote.key.json                                            # votes as in VOTE_BRIEF.md
```

Files: `<shot>.<camera>.<light>.raw.png` (before the filter) and `.game.png` (as the player sees it), `studio.json` (triangles per LOD, size, materials, cameras).
Options of `studio.py`: `--only "a*,b"` shots, `--cams`, `--lights`, `--raw` / `--filter` (one of the two pictures), `--res`, `--samples`, `--root`, `--tag`. `world.py` has the same without `--cams`, and `--reach 45` (metres with full textures and lamps).

## Shot file

```
{"defaults": {"lights": ["day", "evening", "night"]},
 "shots": [
  {"name": "bench", "assets": ["Prop_Bench"], "cameras": ["near", "close", "threeq"], "wall": "block", "floor": "pavement"},
  {"name": "corner", "assets": [{"fbx": "Prop_Bench", "pos": [0, 0, 0], "facing": 170}, {"prop": "pr_vendingmachine_001", "pos": [1.4, 0, 0]}], "post": true},
  {"name": "seat", "assets": ["Prop_Bench"], "place": "train", "wall": true, "cameras": ["close", "aisle"]},
  {"name": "key", "assets": [{"fbx": "Items", "hide": ["*"], "show": ["back_door_key"]}], "place": "hand", "in": "cafe"},
  {"name": "bike", "assets": ["PlayerBike"], "cameras": ["saddle", {"name": "bar", "seat": "saddle", "pitch": -45}]}]}
```

- Asset: `fbx` (name, or path in the checkout) or `prop` (id in Prop_Instances.json), `pos` (x east, y up, z north), `facing` (180 = to the camera), `pitch`, `roll`, `scale`, `lod`, `swap` {slot: material}, `hide` / `show` (mesh names, `*` allowed), `frame: false` (not counted for the cameras).
- Shot: `place` `street` (default), `cafe` (default for `Cafe_*`), `train`, `hand`; `floor` asphalt lane pavement redpave plaza concrete gravel cafe wood none; `wall` true, mortar concrete block siding cafe or a material; `wall_gap`; `post` (a 1.7 m man's height); `lamp_at`, `lamp`, `window: false`, `lamps` [{kind, pos, color, intensity, range}]; `size` [w, h, d] fixes the box for the cameras.
- Cameras (metres to the front face, eye 1.6 m): `near` 0.5, `close` 1.5, `mid` 5, `far` 25, `threeq`, `threeq_back`, `front`, `side`, `back`; train `aisle`; hand `held` 0.40, `held_near` 0.22, `held_turn`, `held_back`, `held_flat`; or `{"name", "pos", "target" | "heading" + "pitch", "fov"}`.
- Seats: `saddle`, `seat:front_left`, `seat:bus_4` take the eye point from the JSON beside the FBX (PlayerBike, ShareScooter, Veh_KeiTall_Ride, Veh_Bus); object form with `yaw`, `pitch`, `fov`, `asset`. A wrong name lists the right ones. `seat:driver` is inside the driver's head: `"hide": ["Driver*"]`; the bus also has `Passenger_*`.
- Lights: `day`, `evening`, `night`; `clay` (grey, raking light: shape and bevels); `uv` (texel density).
- `hand` = inspect view: the thing is scaled to 9 cm radius as `InspectView.cs` does (`"true_size": true` leaves it), the scene behind is dark; `in` says whose light it gets (cafe, street, train).

## Times and limits

One core per run, 4 runs on the machine: 35-70 s per 960x540 picture, 20-35 s at 640x360 (both files; the first of a new light or place up to 1 min more); town view 2-3.5 min per picture. Memory 0.7 GB (studio), 2.6 GB (town). Textures and mirrors are cached in `~/.cache/aq_studio` (`AQ_STUDIO_CACHE`), may be deleted.

## How faithful it is

Same as the game: registry and looks (later rule wins), the shader maths of `Assets/Iwatsuki/Shaders`, gamma-space day, lamps and numbers of `IwWorldConfig.cs`, light probes (things of the kit, vehicles) or baked light (ground, walls), the filter (`Tools/ftf_reference.py`). Judge shape, texture, wear, colour and texel density here. Known differences:

- Brightness against the engine's captures (mean of 255, with filter, two town views at three times): day 73 against 68, evening 30-33 against 26-28, night 26-36 against 19-22. By night lit places are too bright and dark ones not black enough. Compare studio with studio, never studio with an engine picture; no brightness targets (§10.12) from here.
- Train about 15 % darker than the engine's carriage, inspect view not compared with an engine picture.
- No SSAO; no light bake errors (seams, leaks), no texture compression, no mip shimmer, no LOD cross-fade: only Unity shows them.
- The street stage has one lamp, one window and a ring of plain houses, so a thing is lit cleaner than at its place in the town. For that use `world.py`.
- Train: a plain carriage (floor, wall, ceiling, two light strips) with the lamps of `CarriageBuilder.Cruise.cs`; no seats, no moving light from outside.
- From the saddle the arms are there and the legs are not (the game adds them at run time); inside a car there is no shade from the roof on things lit by probes, as in the game; lit parts that a script switches on (display, lock lamp) are off.
- `.game` pictures put a pale ghost to the RIGHT of bright edges (§10.12): that is the filter. Look at `.raw` before you call an outline a fault of the model.
- Parked `Prop_KeiCar*` have a folded silver sun shade behind the windscreen (`car_dress.py`): the wavy bright band is the model.
- World pieces with `_LOD0/1/2` show the level for their distance (rows in `IwWorldBuilder.Lods.cs`); `_COL` meshes are never drawn.
