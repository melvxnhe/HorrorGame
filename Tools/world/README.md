# Tools/world: the Iwatsuki street world (phase W)

Generators for the outdoor game world around a real Street View spot on Route 122 in Iwatsuki, Saitama City. Contract and rules:
[WORLD.md](../../WORLD.md). Brief: [brief/iwatsuki-world-design-prompt.md](brief/iwatsuki-world-design-prompt.md) (W§). Decisions:
DECISIONS.md rows W1-W33, U1-*, U2-*, FR-*.

## Rebuild

`Tools/rebuild_all.sh` is the one order; `--list` shows every stage and step with its command. The stages `layout`, `data`, `textures`, `meshes` and `models` run the generators of this
folder without Unity, about 30 minutes without `models` (vehicles, trains, stops: only when named). One generator alone: take its line from the list. Two rules hold in any order:
`cafe/cafe_layout.py` always after `layout/build_layout.py`, `blender/streets_edges.py` always last (it needs the finished ground).
Python: `bash Tools/setup_env.sh` makes `/home/user/bpyvenv` (Blender 5.3.1 as a module, numpy, scipy, Pillow). Japanese letters: `apt install fonts-noto-cjk`. Previews need `xvfb-run`.

Only when they change: `blender/streets_kit.py --instances` (after a change of the layout's props), `people/people_prepare.py` (new figures; needs the MakeHuman data, see `people/mhdata.py`),
`textures/shop_textures.py` (pictures of the shop rooms). Which helper belongs to which generator: WORLD.md "Pipeline".
Looking without Unity: `/home/user/bpyvenv/bin/python Tools/world/blender/preview.py` (composition only, about 5 minutes). Compiling without Unity: `bash Tools/world/unity/compile_check.sh`.

Text, JSON and PNG outputs are byte-identical on a re-run; FBX files differ in time stamps and object ids (W23). `blender/fbx_diff.py <old> <new>` says whether a mesh really changed.

| Folder | Owner | What |
|---|---|---|
| `layout/` | layout | `build_layout.py`, `validate_layout.py`, `draw_map.py`, `NAMES.md` (every invented name) |
| `blender/buildings*.py`, `backdrop_kit.py`, `shop_rooms.py`, `entrances.py` | buildings | 824 buildings, the outline of the far ones, rooms behind shop windows, doors and porches; `buildings_README.md` |
| `blender/streets*.py` | streets | roads, markings, lots, walls, railway, poles, wires, lamps; about 100 kit props; `streets_README.md` |
| `blender/nature*.py` | nature | mound + retaining wall + shrine, trees, weeds, soft ground; kit plants; `nature_README.md` |
| `blender/ground_uv2.py`, `blender/fbx_diff.py` | streets | lightmap UVs of flat ground; is a mesh really changed? |
| `blender/light_build.py` | light | fittings of the small lamps (`Light_Fittings.fbx`) |
| `blender/car_dress.py`, `blender/cabin_light.py`, `people/` | vehicles | small things on cars; light inside vehicles; the figures in them |
| `blender/wlib.py`, `blender/preview.py` | lead | shared helpers; whole-world preview assembled exactly like the Unity builder |
| `textures/` | per owner | procedural textures and sign atlases |
| `materials/` | per owner | material registry (`IW_*` keys) merged by the Unity builder; `looks/*.json` = shader, dirt, mirror laid over it (FR-164); `nature_baked_ids.json` |
| `sky/` | light | the town's own skies |
| `cafe/`, `station/`, `traffic/`, `trains/`, `transit/`, `bike/`, `share/`, `car/` | their phases | café; stations and train; vehicles, bus, taxi, bike, scooter, ride car |
| `fill/`, `upgrade/` | history + checks | plans of the passes U2 and U1; `audit_empty.py`, `check_clearance.py` |
| `unity/` | unity | `compile_check.sh`, stubs, `axis_probe.py`, `README.md` = **the Unity run order** |

## In Unity

`Tools/rebuild_all.sh --from import`. What the builder makes of the files: [unity/README.md](unity/README.md).
