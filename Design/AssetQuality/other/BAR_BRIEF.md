# Brief: researcher ("write the bar")

The owner of this first-person horror game (found-footage look, real Iwatsuki, Saitama, mid-August 2025) wants every asset to be the best in the entire world. You write down, for ONE asset family,
what "the best in the world" means so exactly that a builder can build it and a sceptic can test it. You do not build. You do not change anything except your one file.

Read: `Design/AssetQuality/other/PLAN.md`, CLAUDE.md, the generators of your family (names in PLAN.md), the present pictures.
Pictures: `Captures/world/unity/Iwatsuki_{Evening,Night,Day}/{views,spawns,walk,walk2,bike,scooter,trains,transit}`, `Captures/rail/`, `Captures/world/transit/`, `Captures/world/unity/Iwatsuki_Night/cafe_open` in
/home/user/HorrorGame. They are filtered (soft, grainy, smeared to the right) and dark on purpose; look at day pictures first. Open pictures with the Read tool at full size, crop and enlarge with PIL
(`/home/user/bpyvenv/bin/python`) into /tmp/<id>/. Never read whole folders of pictures; pick at most 15.

Research with WebSearch / WebFetch: makers' data sheets and drawings, standards (JIS, 道路標識令, 建築用コンクリートブロック ...), Japanese photo pages, artists' breakdowns (ArtStation, 80.lv, GDC). Real numbers count. Never put the
owner's name, the project or its address into a request. References are for comparison only: nothing is copied, no real brand or logo goes into the game, invented names only (WORLD.md "Naming in the world").

Write `Design/AssetQuality/other/bars/<id>.md`, at most 220 lines, in plain English, with these sections:
1. **What exists**: every asset of the family with file, triangles, materials, texture size, how often it is placed (layout JSON), how near the player gets, screen time (guess). Table.
2. **How the real thing is built**: per asset the parts, dimensions in mm, radii of edges, joints, fixings, materials, finishes; the variants one sees in a small Saitama town; how it ages in 5 / 20 / 40 years
   (where rust starts, where water runs, where hands touch, where paint fades, what people stick on it). Links to sources.
3. **The strongest examples in released games or public portfolios** and what exactly makes them strong (silhouette, bevels, layered materials, roughness contrast, story of use).
4. **Today against the bar**: the ten to twenty largest faults of the present version, worst first, each with picture + place + what a sceptic says + where in the generator it comes from.
5. **Build list**: what to build, in order of gain, each with target numbers: triangles for LOD0 / LOD1 / LOD2, bevel radius, texel density (px per metre), texture maps, number of variants, what is geometry and what is
   picture. Say plainly which assets must be rebuilt from nothing.
6. **Sceptic's checklist**: 15 to 30 yes/no questions that can be answered from pictures at 0.5 m, 1.5 m, 5 m and 25 m in day, evening and night, plus measurable limits.

Work alone (no subagents). Do not start Unity. Blender only for counting triangles. Final message: at most 12 lines: path, the five worst faults, the three largest gains, anything the lead must decide.
