# Captures/world

Review images of the Iwatsuki street world (WORLD.md). None of these is the look check.

| Files | Written by | What it is |
|---|---|---|
| `map_topdown.png`, `map_world.png` | `Tools/world/layout/draw_map.py` | 2D plan of the layout |
| `streets_*.png`, `bldg_*.png`, `nature_*.png` | each owner's preview script | the owner's self-check views |
| `preview_<spawn>_<evening\|night>.png` | `Tools/world/blender/preview.py` (lead) | the WHOLE world assembled like the Unity builder, at the layout spawns (`origin`, `west`, `mound`, `plaza`, `crossing`) and one high oblique `overview` |
| `unity/` (later) | `Iwatsuki.EditorTools.IwWorldCapture.CaptureBatch` | real Unity captures: these are the ones `look_check.py` / `walk_mean.py` judge |

## The `preview_*` images are composition previews

- Rendered in Blender (Cycles CPU, 24 samples, denoised, 1280 x 720) from the exported FBX files, re-imported, with the Unity builder's
  placement rules (Prop_Instances.json variants and material swaps, nature kind_to_kit and baked ids, ground snap, axis convention).
- **No FtfLook post stack**: no 240-row grain, no colour bleed, no bloom, no gain. That look exists only in Unity.
- **Lighting is an approximation**: sun / moon colour and direction and the flat ambient from `IwWorldConfig`, lamps from `layout.lamps`
  (on in both scenes), but no lightmaps, Cycles light falloff instead of Unity's, a preview lamp power chosen so the pools read, and a
  preview exposure (+2.2 / +2.6 stops) so the composition is visible. Brightness and colour here say nothing about the §10.12 targets
  (mean luma 23-24 evening, about 12.5 night).
- Judge them for layout, scale, orientation, missing or misplaced pieces and materials, against the brief's acceptance views (W§10, W§3).

Rebuild: `/home/user/bpyvenv/bin/python Tools/world/blender/preview.py` (all 12 images, about 10-15 min on 4 cores);
`--only origin,overview --time night --samples 8 --res 640x360 --out /tmp/pv` for a quick look.
