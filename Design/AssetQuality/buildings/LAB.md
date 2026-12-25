# The house lab: pictures of buildings without Unity

`Tools/world/blender/bldg_lab.py` builds the houses with the generator **of the worktree it is started from**, puts them into the committed town and draws them with the game's own shaders in software OpenGL.
Lamps, lit windows, evening sky and sun are traced per picture. Day and evening pictures of the engine's views agree with the engine almost exactly (mean brightness within 1 of 255). First picture after 7 to 25 s, every further one 1 to 6 s.

## Copy one of these (from your worktree's root)

```
L="/home/user/bpyvenv/bin/python Tools/world/blender/bldg_lab.py"
$L --ids=b_r122s_00 --time=day,evening                      # one house, 11 automatic cameras (front quarter walk back side roofedge door window eaves base fittings)
$L --ids=b_r122s_00,b_mlse_01 --shots=walk,quarter,door --time=day --both       # chosen cameras; --both = clean and through the game's filter (_f)
$L --family=F3 --time=day --draft                           # prepared houses and cameras of a family, half size: the quick look while you work
$L --cam=10,1.6,-4,120,-5,60 --time=evening --filter        # own camera: x, y, z, yaw (from north to east), pitch (+ = down), fov; may be repeated
$L --view=spawn_origin,st_lane_corner --time=evening --filter --engine          # the engine's cameras with the engine's picture beside them; --view=? lists them
$L --ids=b_r122s_00 --time=day --pair=git:bq-base           # before | after with the same cameras; add --blind=7 for A / B shuffled, key in key/
$L --same-as=<out>/shots.json --time=day                    # exactly the cameras of an earlier run
$L --near=60,100,25 --limit=6 --time=day --shots=walk       # houses within 25 m of a place
$L --family=F2 --clay        forms only      --texel  sharpness of the pictures (red < 100 texels per metre, green 400, blue 800)      --wire  triangles
```

Pictures go to `/home/user/bq/out/<worktree>/lab/`: single ones, one contact sheet per time (`sheet_<time>.png`, `_f` = filter) and `shots.json` (the cameras). `--out=`, `--name=`, `--res=1920x1080`, `--sheet-only`, `--columns=`.
**Look at the single pictures at full size**; the sheet is only an overview. Judge the form in the clean picture, the result in the filtered one.

- The tool takes one of the machine's three slots by itself (`slot.sh` around it is harmless) and gives it back at the end. Ask for all cameras in one call instead of one call per camera.
- Houses are kept in a cache under the content of the generator's files: a second call without code changes starts at once. `--freeze=<name>` keeps a copy of today's generator **with** its pictures for a later `--pair=<name>`.
- Texture changes count at once (the PNG in your worktree); new materials come from `M(...)` in your module and from `Tools/world/materials/looks/*.json`; you need no registry run.
- `--module-dir=` (and `--pair=`) take a worktree, a folder with `buildings.py`, a `--freeze` name or `git:<commit>`.

## What it shows differently from the engine

- **Night is only roughly right**: lamps and lit windows sit where they are, but the balance of the baked light is off by up to a few steps of brightness. Judge night by comparison (`--pair`, `--engine`), not by its absolute value.
- Baked light is traced per picture (one bounce, 0.4 m texels everywhere). The engine has 2.5 / 1.25 / 0.6 texels per metre, seams, and pieces under 0.18 m that borrow light from the sheet next to them. Thin parts look cleaner here.
- No light probes: small props get traced light. No cascade edges of the sun's shadow. No LOD switch by screen size (props change at 28 m), nothing moves (cloth, plants, trains, people, cars that drive are missing).
- The far version of a house (LOD) is not drawn; the café interior is only as good as its FBX (its props are in, its own lamps are not all there).
- Shaders are ports in GLSL. **When you change or add a shader in `Assets/Iwatsuki/Shaders`, port it too** (below), else you judge the old one or plain Standard.
- Judged numbers (draw calls, frame rate, memory) do not come from here.

## A new or changed shader

One file per shader is being set up right now (`Tools/world/lab/shaders/<name>.glsl` with a few header lines; no other file to touch). Finish your shader first and look here again; this section is filled within the hour.
