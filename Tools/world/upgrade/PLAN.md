# Asset upgrade U1 (2026-12-09): depth, detail, realistic cars

Asked by the human (Melvin, 2026-12-09): "add depth to the assets, improve asset quality overall, make more realistic cars",
worked by a team in a loop: research -> plan -> create -> review -> fix, until the reviewer passes it.

- Research: [RESEARCH.md](RESEARCH.md) (real dimensions, sources, free CC0 assets, the top-15 list in its section 5).
- Plan: this file (lead).
- Create: four owners working in parallel in their own WORLD.md folders (table below).
- Review: an independent reviewer renders the result and writes `REVIEW_U1_<round>.md` here; creators fix; repeat.
- Then the lead: Unity rebuild + bake of the three scenes, validator, look checks, captures, Windows build.

## What does not change

- CLAUDE.md hard rules and WORLD.md contract (coordinates, kit origin and facing, FBX export only through `wlib.export_fbx`
  or `streets_lib.export`, material registry, owner folders, deterministic scripts, only the lead runs git).
- The look: FtfLook post stack, lighting values, no fog, no flashlight. Brightness targets are walk means
  (evening 23.5 ± 0.5, night about 12.5). **Big surfaces (asphalt, walls, roofs, pavements) keep their mean albedo within
  ±8 % of today's** (measure the old and new `_Color.png` means and write them in your README) so the walk means stay on target.
- Layout JSON positions (layout owner is not part of U1). Every layout id keeps working.
- Material names that scripts switch by name (night emissives, signal `_On/_Off`, lit windows) keep their names.
- Signs stay Japanese; no real brand, logo, plate number or house number (W§5a).

## Budgets (raised for U1; DECISIONS row U1-1)

| Item | Before | U1 |
|---|---|---|
| Car kit piece | 442 tris | 6-15 k tris (check in `streets_build.py`: 20 k max) |
| Other kit piece | 4 k max | 8 k max |
| World chunk FBX | 150 k | 300 k |
| Whole world | ~1.5 M | under ~4.5 M (PC target; the human plays on Windows) |

Detail meshes inside world chunks (sash frames, gutters, brackets, grilles, bolts) should be separate objects whose name contains
`detail` (lower case): the Unity builder gives them no MeshCollider (`IwWorldConfig.NoColliderTokens`). Walls, floors, roofs, kerbs
keep colliders. Lightmaps are 1.5 texels/m: small parts get shadow from geometry, not from the bake, so build real overhangs and gaps.

## Priorities (RESEARCH section 5) and owners

| # | Item | Owner |
|---|---|---|
| 1 | Cars: new body types from silhouette up, wheels/arches/underbody/glass/interior | vehicles |
| 2 | Eave edge: fascia, gutters with brackets, downpipes, J-tile eave row and ridge, slate courses, galvalume seams | buildings |
| 3 | Utility poles: taper, crossarms, insulators, transformers, step bolts, sleeves, guy wires | streets |
| 4 | Kerb blocks with joints and bevels, L-gutter apron, grates and covers with frames | streets |
| 5 | Window assemblies: proud frame, stepped glass, sills, grilles off the wall, shutter boxes | buildings |
| 6 | Block walls: module joints, capping, buttresses, base course | streets (walls) |
| 7 | Exterior equipment on walls: AC units with grille cavity, water heaters, meters, vent hoods, pipes | buildings |
| 8 | Balconies: thick slab edge, bar railings, laundry poles | buildings |
| 9 | Bevel pass on hard edges | all |
| 10 | Vending machines with recessed lit window, outlet, plinth, bins | streets |
| 11 | Road surface variety: patches, trench strips, cover rings | streets |
| 12 | Entrance clutter: canopies, steps, gate posts | buildings |
| 13 | Weeds/dirt at wall bases, kerb joints, pole bases | nature |
| 14 | Roofing by era | buildings |
| 15 | Contact darkness: under-car planes, dark gaps under gates and shutters | all |
| + | Trees: better crown silhouettes and leaf cards | nature |

## Loop

Round 1: every creator delivers, with before/after preview renders in `Captures/world/upgrade/<owner>_*.png` and a short
`Tools/world/upgrade/<owner>_U1.md` (what changed, tri counts, albedo means, known gaps). Reviewer round 1 -> issues list.
Round 2: fixes. Reviewer again. The loop stops when the reviewer has no "must fix" left, or after round 3 (the rest goes to
HUMAN_TODO / open items). Then Unity.

## Status (2026-12-09, end of U1)

- Rounds: 3 creation rounds, 2 full reviews. Review 1 MUSTs (inside-out wheels, mirrored rear plates, proud headlamps,
  cars through walls/plants/kerbs) fixed in round 2; review 2 MUST (bicycles through walls) fixed in round 3. No MUST left.
- Unity: rebuilt and baked (evening, night, day), validator 0 FAIL 0 WARN, `check_clearance.py` PASS.
- Look: look_check evening and night 100 % PASS (walks + spawns), day spawns 5/5 at 1080p. Walk means: evening walk 22.51
  (0.99 under), walk2 23.18; night walk 12.71, walk2 11.80 (0.70 under). Trims in DECISIONS U1-7; the rest is for the human's eye (H19).
- Windows build: `/mnt/project-files/builds/Iwatsuki_Windows.zip` (old one kept as `Iwatsuki_Windows_preU1.zip`).
- Before/after sheets: `/mnt/project-files/world-design/captures/upgrade/` (`models/` Blender close-ups, `unity/` in-game).
- Open: preview.py shows car LOD0 and LOD1 together (L1, preview only); the plaza willow has about 470 alpha cards,
  frame rate there is unmeasured (no GPU here).
