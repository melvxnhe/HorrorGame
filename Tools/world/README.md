# Tools/world: the Iwatsuki street world (phase W)

Generators for the outdoor game world around a real Street View spot on Route 122 in Iwatsuki, Saitama City. Contract and rules:
[WORLD.md](../../WORLD.md). Brief: [brief/iwatsuki-world-design-prompt.md](brief/iwatsuki-world-design-prompt.md) (W§). Decisions:
DECISIONS.md rows W1-W33, U1-*, U2-*, FR-*.

## Rebuild

`Tools/rebuild_all.sh` is the one order (stages `layout`, `data`, `meshes`, `models`); this is what its first stages run. No Unity needed, about 25 minutes.
Python: `bash Tools/setup_env.sh` makes `/home/user/bpyvenv` (Blender 5.3.1 as a module, numpy, scipy, Pillow). Japanese letters: `apt install fonts-noto-cjk`. Previews need `xvfb-run`.

```
PY=/home/user/bpyvenv/bin/python
$PY Tools/world/layout/build_layout.py            # layout JSON + validator + Captures/world/map_*.png
$PY Tools/world/cafe/cafe_layout.py                # puts the café into it: ALWAYS after build_layout.py
$PY Tools/world/layout/check_walkable.py           # must print PASS
$PY Tools/world/textures/town_wear.py              # worn ground, after a layout change   (not in rebuild_all.sh)
$PY Tools/world/blender/buildings.py               # textures + Bldg_* chunks + materials/buildings.json
$PY Tools/world/blender/streets_build.py           # textures + Prop_* kit + Streets_* chunks + materials/streets.json
$PY Tools/world/blender/nature_build.py            # textures + Tree_* kit + Nature_* chunks + materials/nature*.json
$PY Tools/world/blender/streets_edges.py           # soil and leaves over the borders of the ground: LAST   (not in rebuild_all.sh)
$PY Tools/world/cafe/cafe_build.py                 # the café: chunks, kit, textures, cafe.json
$PY Tools/world/upgrade/check_clearance.py         # must print PASS
```

Only when they change: `sky/make_skies.py` (skies), `cafe/cafe_items.py` + Unity `Game.EditorTools.ItemModelBuilder.BuildBatch` (close-up models of the pocket items),
`blender/streets_kit.py --instances` (after a change of the layout's props), `textures/town_ground.py`, `town_edges.py`, `shop_textures.py` (ground, border and shop-room pictures).
Looking without Unity: `$PY Tools/world/blender/preview.py` (composition only, about 5 minutes). Compiling without Unity: `bash Tools/world/unity/compile_check.sh`.

Text, JSON and PNG outputs are byte-identical on a re-run; FBX files differ in time stamps and object ids (W23). `blender/fbx_diff.py <old> <new>` says whether a mesh really changed.

| Folder | Owner | What |
|---|---|---|
| `layout/` | layout | `build_layout.py`, `validate_layout.py`, `draw_map.py`, `NAMES.md` (every invented name) |
| `blender/buildings*.py`, `backdrop_kit.py`, `shop_rooms.py` | buildings | 824 buildings, the outline of the far ones, rooms behind shop windows; `buildings_README.md` |
| `blender/streets*.py` | streets | roads, markings, lots, walls, railway, poles, 646 wires, lamps; 45+ kit props; `streets_README.md` |
| `blender/nature*.py` | nature | mound + retaining wall + shrine, trees, weeds, soft ground; 16 kit plants; `nature_README.md` |
| `blender/ground_uv2.py`, `blender/fbx_diff.py` | streets | lightmap UVs of flat ground; is a mesh really changed? |
| `blender/wlib.py`, `blender/preview.py` | lead | shared helpers; whole-world preview assembled exactly like the Unity builder |
| `textures/` | per owner | procedural textures and sign atlases |
| `materials/` | per owner | material registry (`IW_*` keys) merged by the Unity builder; `looks/*.json` = shader, dirt, mirror laid over it (FR-164); `nature_baked_ids.json` |
| `sky/` | light | the town's own skies |
| `cafe/`, `station/`, `traffic/`, `trains/`, `transit/`, `bike/`, `share/`, `car/` | their phases | café; stations and train; vehicles, bus, taxi, bike, scooter, ride car |
| `fill/`, `upgrade/` | history + checks | plans of the passes U2 and U1; `audit_empty.py`, `check_clearance.py` |
| `unity/` | unity | `compile_check.sh`, stubs, `axis_probe.py`, `README.md` = **the Unity run order** |

## In Unity

`Tools/rebuild_all.sh --from import`. What the builder makes of the files: [unity/README.md](unity/README.md).
