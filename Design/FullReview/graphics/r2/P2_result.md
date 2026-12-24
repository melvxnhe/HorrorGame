# P2 result: ground (roads, paint, kerbs, lots, borders, ballast, plaza), graphics loop round 2

Branch `fr/p2`. Pictures: `/home/user/fr_work/graphics/r2/P2/`. Files that end in `_offline.jpg` are not from Unity: my own preview of the ground with the
real shader code, the real baked evening / night light of round 1 and the real filter maths (by day with a made-up sun). `_before` = round 1, `_after` = this package.
Pictures out of Unity (final state, old bake): `<view>_<time>_after.jpg`, six views at three times of day; `_before.jpg` = the integrated round 1.

## What was built

| Weak point | What it is now |
|---|---|
| Road looked like flat noise under the lamps | New own textures at 2 mm per texel (`Tools/world/textures/town_road.py`, folder `TownRoad/`): asphalt with laid stones, sealed and worn faces, pores; a fine new asphalt for trenches and patches; concrete, pavement slabs, red-grey pavers. The stones' faces shine one by one. |
| No lamp on the ground | The shader `IW/Town` gives the ground a highlight from the baked lamps (direction from the directional lightmap) and takes the same amount from the diffuse part, so the road does not get brighter as a whole. Wheel tracks are smoother and shine more. At a grazing angle the asphalt mirrors a little of the sky (a quarter of what I had first: in Unity the first value laid a pink veil over the plaza). |
| Hard flakes in the stop lines, long lines that break up regularly | Paint is no longer cut into chips. The paint texture holds the order in which the coat goes (first over high stones and along cracks), the wear map says how far it has gone: more in the wheel tracks, less at the edge. Road texts (止まれ) wear the same way. Paint has no side faces any more. |
| Lids, gutters | Gutter lids in four casts, turned at random; sewer lid with ring and pattern; small lids (仕切弁, 止水栓, 消火栓) every 7 to 16 m on the core roads. One atlas. |
| Crack sealer, trenches | Sealer is a cut-out band with an uneven edge; trenches have the finer asphalt and a ragged joint. |
| Border pieces flat from low angles | They are low heaps now (up to 35 mm, falling to nothing at the edge) with broken stone, soil, moss and leaves; 80 % of the borders instead of 60 %; tufts of grass 6 to 16 cm stand in them. Still no collider, none on paint. |
| Ballast | Broken stone with depth; the bed lies 3 cm under the top of the sleepers and is heaped for 40 m on both sides of the crossing. Sleepers, crossing panels and bare earth use the town shader. |
| Setts of the plaza lost | Sawn granite in four stones, every sett a little out of level, so some shine under the lamp and their neighbours do not. |

## Dropped or left

- Parallax or a second detail texture for the asphalt: over the shader budget.
- Lawn and field grass (`Nature_Grass`), `IW_Pave_RedBrown` and the wall half of the shader: not touched.
- Oil spots and tyre polish as decals: the wear map already carries them; the new gloss makes them visible.
- The old textures (`Streets_Asphalt` and others) stay in the repo. No look refers to them, so they are not in the build.

## Numbers

| | before | after |
|---|---|---|
| Triangles of the ground chunks (whole town) | 339 492 | 274 126 (-19 %); markings 91 400 -> 27 776, edges 17 674 -> 35 348, railway 26 498 -> 40 504 |
| Object x material pairs of the ground chunks (whole town, not culled; upper limit of the draws) | 592 | 620 (+9 markings, +18 railway, +1 edges) |
| Shader, base pass, D3D11 instructions: ground / asphalt / paint | 178 / 184 / 173 | 168 / 176 / 166 |
| Shader, pass of one lamp | - | 33 to 39 fewer; walls 194 / 195, unchanged |
| Texture reads per pixel | 5 | 5 (the sky is read per vertex) |
| Textures of the registries | about 282 MB | 275.4 MB |
| Mean of 37 fixed views, evening, preview without filter | 14.83 | 15.72 (+6 %) |
| Same, night | 5.31 | 5.33 (+0.4 %) |

For P1: single views that moved most in the evening (preview, of 255): n_start_kerb 45 -> 49, n_zebra 22 -> 26, n_pref2 18 -> 20, gr_parked_cars 8 -> 10, n_lane_a 35 -> 34. The preview was checked against Unity on the same views: the same picture, single spots of the ground differ by 4 to 18 of 255.
In Unity (with filter, old bake, round 1 -> now): evening gr_plaza_trees 15.2 -> 13.6, gr_parked_cars 24.5 -> 26.9, st_junction 29.6 -> 29.8, st_start 33.7 -> 33.1; night
gr_parked_cars 30.4 -> 31.1, st_junction 16.9 -> 16.1, st_start 18.3 -> 17.5; day gr_plaza_trees 114.8 -> 121.3, gr_parked_cars 60.9 -> 64.9, st_junction 95.0 -> 96.6,
st_start 64.3 -> 71.3 (about +6 %: the day is the one to look at). The round 1 pictures are not from quite the same scene state (window lights, people), so read them as a trend.

Checks: `check_clearance.py` PASS (0 hits), `check_walkable.py` PASS (0 failing), `check_lanes.py` PASS, `check_secrets.py` OK, shader compiles for D3D11 without error, registry PASS with 0 warnings. No C# was changed.

## What I am not happy with, and what is not tested

- No bake has been made with the new geometry. The heaps, tufts, markings and the ballast have new lightmap layouts; with the old bake the border pieces are black.
- Seen in Unity: 37 evening views before the last change of the shader (the sky mirror), then six views each in the evening, at night and by day with the final state.
  The rail and station scenes, which use the same ground materials, were not looked at.
- The ballast at the crossing was only judged in my preview, with extra light.
- Far from a lamp the evening ground is so dark that little of the new surface shows (plaza, lots, `st_curve`). That is the light, not the ground.
- The red-grey pavers repeat every 2 m; the figure is gone but a trained eye finds it by day.
- Draws and triangles were counted over the whole town, not per fixed view (`IwDrawCount` was not run). The +2 % limit is most at risk in the views along the railway (+14 k triangles, +18 pairs).
- Frame time cannot be measured here.

## What the integrator must run, in this order

1. Textures are committed. Only if someone changes them: `town_road.py`, then `town_edges.py`, then `streets_textures.py` (it reads the paint texture).
2. `Tools/world/blender/streets_build.py --notex`, then the generators of the other packages, then `Tools/world/blender/streets_edges.py` last (it is draped over the finished ground).
3. Unity: `Iwatsuki.EditorTools.IwImportRules.ReimportChunksBatch`, `IwMaterialBuilder.BuildBatch`, then the world build.
4. Full bakes of all town scenes (Evening, Night, Day) and of the rail and station scenes that show the town ground. Needed, see above.
5. P1 sets the walk means after this package is in.

## Lines for DECISIONS.md

Appended to the FR table on this branch: FR-300 to FR-305.

## Lines for LIGHTING.md (section 13, world)

- The ground takes a highlight from the baked lamps through the directional lightmap (FR-300). It only works with Directional mode; a non-directional bake makes the road flat again.
- `_SkySheen` on a ground material scales the sky it mirrors at a grazing angle (default 1; asphalt and paint take a quarter of the mirror, other ground an eighth). It uses `IwSky`: if P1 changes the strength of the evening mirror (`ReflDusk`), the road follows.

## Lines for CREDITS.md

No new file from outside. In the row "Town and café textures" (own work) add `Assets/Iwatsuki/Art/Textures/TownRoad/`; the letters on the lids are drawn with Noto Sans CJK like the signs.

## Lines for HANDOVER.md

- Ground textures: `Tools/world/textures/town_road.py [name ...]`; what uses them: `Tools/world/materials/looks/town.json`.
- Alpha of `TownRoad_Paint_Color`, and of the road texts above 0.5, is the order in which paint wears off, not opacity.

## Asks

- P1: walk means after the bakes (evening +6 %, night +0.4 % on the ground views).
- Whoever owns the vegetation: the tufts in the borders are 6 to 16 cm; larger weeds are yours.
