# The house lab: pictures of buildings without Unity

`Tools/world/blender/bldg_lab.py` builds the houses with the generator **of the worktree it is started from**, puts them into the committed town and draws them with the game's own shaders in software OpenGL.
Lamps, lit windows, evening sky and sun are traced per picture. Pictures of the engine's views agree with the engine's own almost exactly by day, in the evening and in the café (mean brightness within 1 to 3 of 255).
First picture after 6 to 25 s, every further one 1 to 6 s, 1 to 1.5 GB.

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
$L --near=60,100,25 --limit=6 --time=day --shots=walk       # the 6 houses nearest to a place, within 25 m
$L --family=F10 --time=evening,night                        # the café shell, from the FBX files as they lie in your worktree (run cafe_build.py first); --closed: closed at night
$L --family=F2 --clay        forms only      --texel  sharpness of the pictures (red < 100 texels per metre, green 400, blue 800)      --wire  triangles
```

Pictures go to `/home/user/bq/out/<worktree>/lab/`: single ones, one contact sheet per time (`sheet_<time>.png`, `_f` = filter) and `shots.json` (the cameras). `--out=`, `--name=`, `--res=1920x1080`, `--sheet-only`, `--columns=`.
**Look at the single pictures at full size**; the sheet is only an overview. Judge the form in the clean picture, the result in the filtered one.

- The tool takes one of the machine's three slots by itself (`slot.sh` around it is harmless) and gives it back at the end. Ask for all cameras in one call instead of one call per camera.
- Houses are kept in a cache under the content of the generator's files: a second call without code changes starts at once. `--freeze=<name>` keeps a copy of today's generator **with** its pictures for a later `--pair=<name>`.
- Texture changes count at once (the PNG in your worktree); new materials come from `M(...)` in your module and from `Tools/world/materials/looks/*.json`; you need no registry run.
- `--fbx`: nothing fresh, everything from the FBX files (with `--pair`: of both versions). `--fresh=300`: houses up to 300 m away from the generator (default 45 m with `--view` and `--cam`; `--ids` always fresh).
- `--module-dir=` (and `--pair=`) take a worktree, a folder with `buildings.py`, a `--freeze` name or `git:<commit>`.

## What it shows differently from the engine

- **Night in the street is only roughly right**: lamps and lit windows are where they are, but single surfaces can be a few steps of brightness off. Judge night by comparison (`--pair`, `--engine`), not by its absolute value.
- Lamp heads and bare tubes glow a little stronger, and poles beside a lamp are lighter than in the engine.
- The café: the mirrored room in polished stone and glass is one mean colour (the lamps in it are true); its lightmap is 0.1 m everywhere.
- Baked light is traced per picture (one bounce, 0.4 m texels everywhere). The engine has 2.5 / 1.25 / 0.6 texels per metre, seams, and pieces under 0.18 m that borrow light from the sheet next to them. Thin parts look cleaner here.
- No light probes: small props get traced light. No cascade edges of the sun's shadow. No LOD switch by screen size (props change at 28 m), nothing moves (cloth, plants, trains, people, cars that drive are missing).
- The far version of a house (LOD) is not drawn.
- Shaders are ports in GLSL. **When you change or add a shader in `Assets/Iwatsuki/Shaders`, port it too** (below), else you judge the old one or plain Standard.
- Judged numbers (draw calls, frame rate, memory) do not come from here.

## A new or changed shader

Every shader of the game that the lab draws truly has **one file in `Tools/world/lab/shaders/`**, with the same maths as the `.shader` file: `town standard paint window rim shoproom shoppane foliage interior interiorglass`. A new shader = a new file there, nothing else to edit
(so branches merge). Commit your port with your shader. Example, complete:

```glsl
// Assets/Iwatsuki/Shaders/IwHousePart.shader
//@ shader Iwatsuki/House Part
//@ keyword IW_RELIEF RELIEF
uniform sampler2D _FinishTex; uniform float _Wear;
void main()
{
    vec3 ng = normalize(vn), n = bump(ng), v = normalize(-rel); Light l = fetchLight(ng);
    vec3 c = texture(_MainTex, uv).rgb * _Color.rgb * mix(1.0, texture(_FinishTex, wp.xy).r * 2, _Wear);
    frag = vec4(standard(c, _Metallic, _Glossiness, n, v, l, baked(l, n, ng)) + emission(), 1);
}
```

- `//@ shader <name>` = the name in `Shader "..."`; the defaults of all numbers, colours and pictures are read from its Properties. Values of a material come from its registry or looks entry: `"shader": "Iwatsuki/House Part", "keywords": ["IW_RELIEF"], "props": {"_Wear": 0.4,
  "_FinishTex": "Assets/Iwatsuki/Art/Textures/..."}`. A uniform is filled when its name is that of a property; a picture that is missing is told once on the console.
- More head lines, each for the shader line above it: `//@ keyword UNITY_NAME DEFINE`; `//@ define NAME`; `//@ draw add` (Blend One One, light on a wall), `fade` (decal by alpha), `clear` (premultiplied glass, drawn last, does not block light); `//@ cutout never|always`; `//@ cull off`;
  `//@ uv own` (no tiling; the material's comes as `wallTiling`); `//@ textures full` (never load a smaller version from far away: for rooms and atlases read with other coordinates).
- Ready to use (`shaders.glsl`, part `common`): `rel` (place from the camera), `wp` (place in the world: x east, y up, z north), `vn`, `uv`, `uv1` (second UV layer), `vc` (vertex colour), `frame(T, B)` (metres per unit of `uv`), `bump(n)` (`_BumpMap`), `Light l = fetchLight(ng)`, `baked(l, n, ng)` (the lightmap with
  its direction), `l.sun`, `standard(...)` and `brdf1(...)` (Unity's Standard, Gamma), `mirrored(...)` (IwSkyMirror.cginc), `emission()`, `isDay`, `_IwSkyMirror`, `sunDir`, `sunCol`. Unity's `i.worldPos` = `wp`, `s.Smoothness` = `_Glossiness`, `lerp` = `mix`, `tex2D` = `texture`, `frac` = `fract`.
- `sampler2DArray` gives the 16 squares of a 4 x 4 sheet as layers (the first = top left), for what Unity imports as a texture array. A mesh with three UV layers: `uv1` is the third (the second is the lightmap's).
- Mistakes are shown with the line number of your file. A shader without a port is drawn as Standard; the console says so.
- Pictures that `core.write_parts()` writes under `REPO` (the paint atlas) are caught in the cache: write further ones there too and give their path in the material.
- `--pair=` and `--module-dir=` take shaders, looks and pictures of the other version with its houses.

The files of the lab in your worktree may be newer than your branch: improvements are copied in while nobody has changed the lab's code there. **Changed something in `Tools/world/lab/*.py`, `shaders.glsl` or `bldg_lab.py` yourself?** Then nothing is copied any more;
`python3 /home/user/bq/lab_sync.py --pull`, in your worktree, merges the newest lab into yours and keeps your changes. Commit only the ports you add or change (and own changes of the lab's code, named in your report); leave the rest uncommitted.
For the integrator: merge `bq/lab` first; where a port was changed by its owner (P4 `window rim`, P5 `shoproom shoppane`, P10 `interior`) take the owner's file.
