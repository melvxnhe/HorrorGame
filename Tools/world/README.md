# Tools/world: the Iwatsuki street world (phase W)

Generators for the outdoor game world around a real Street View spot on Route 122 in Iwatsuki, Saitama City. Contract and rules:
[WORLD.md](../../WORLD.md). Brief: [brief/iwatsuki-world-design-prompt.md](brief/iwatsuki-world-design-prompt.md) (W§). Decisions:
DECISIONS.md rows W1-W23.

## Rebuild everything (about 2 minutes, no Unity needed)

Python with bpy 5.3.1 (Blender as a module), numpy, Pillow: `python3 -m venv /home/user/bpyvenv && /home/user/bpyvenv/bin/pip install bpy==5.3.1 numpy pillow`.
Japanese glyphs: `apt install fonts-noto-cjk`. Previews need `xvfb-run` (no EGL in the container).

```
PY=/home/user/bpyvenv/bin/python
$PY Tools/world/layout/build_layout.py            # layout JSON + validator + Captures/world/map_*.png
$PY Tools/world/blender/buildings.py               # textures + Bldg_* chunks + materials/buildings.json
$PY Tools/world/blender/streets_build.py           # textures + Prop_* kit + Streets_* chunks + materials/streets.json
$PY Tools/world/blender/nature_build.py            # textures + Tree_* kit + Nature_* chunks + materials/nature*.json
$PY Tools/world/unity/axis_probe.py                # IW_AxisProbe.fbx
$PY Tools/world/blender/preview.py                 # Captures/world/preview_*.png (composition only, ~5 min)
bash Tools/world/unity/compile_check.sh            # offline C# compile of FtfLook, FtfAudio, LookLab, Iwatsuki (+ shims)
```

Text, JSON and PNG outputs are byte-identical on a re-run; FBX files differ only in time stamps and object ids (W23).

| Folder | Owner | What |
|---|---|---|
| `layout/` | layout | `build_layout.py`, `validate_layout.py`, `draw_map.py`, `NAMES.md` (every invented name) |
| `blender/buildings*.py` | buildings | 789 buildings (121 core) in 12 chunks; `buildings_README.md` |
| `blender/streets*.py` | streets | roads, markings, lots, walls, railway, poles, 646 wires, lamps; 45+ kit props; `streets_README.md` |
| `blender/nature*.py` | nature | mound + retaining wall + shrine, trees, weeds, soft ground; 16 kit plants; `nature_README.md` |
| `blender/wlib.py`, `blender/preview.py` | lead | shared helpers; whole-world preview assembled exactly like the Unity builder |
| `textures/` | per owner | procedural textures and sign atlases |
| `materials/` | per owner | material registry (`IW_*` keys) merged by the Unity builder; `nature_baked_ids.json` |
| `unity/` | unity | `compile_check.sh`, stubs, `axis_probe.py`, `README.md` = **the Unity run order** |

## In Unity (not yet done, HUMAN_TODO H18)

Follow [unity/README.md](unity/README.md) "Run order": import rules, `IwMaterialBuilder.BuildBatch`, `IwWorldBuilder.BuildAllBatch`,
bakes, `IwWorldValidate.ValidateBatch`, `IwWorldCapture.CaptureBatch`, `look_check.py` / `walk_mean.py`, then commit the two scenes,
`Assets/Iwatsuki/Materials`, `Generated` and every new `.meta` file, and add a LOOK_LOG row.
