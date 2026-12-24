# Brief: the café is open and lit until 22:00, also in the night town (package CN)

Melvin (owner) decided on 2026-12-22: **"Keep it open and lit until 22:00. I build a lit café for the night town too, so the late shift looks right. It goes dark and locked at 22:00."**
Today the night town scene (loaded at a loading screen between 19:20 and 04:49, `GameScenes.TimeForClock`, FR-2) always has the closed café: chairs on the tables, shutters
down, lamps off, doors locked, `_Night` materials, wet floor. The evening town has the open one.

## What must be true at the end
1. A load of the night town from 19:20 to 21:59 shows the café lit and with the evening's room (chairs down, no shutters, doors open as in the evening, room sound, warm window
   on the pavement). A load from 22:00 to 04:49 shows the closed café exactly as it is now.
2. At 22:00 while the player is in the night town: the café closes when nobody can see it happen (player outside, café out of view and some distance away; or at the next
   load). A player who is inside is never locked in and the room never changes around them: it stays until they have left. Dev console: a command to see both states.
3. Save and load: a save at 21:50 inside the open café, loaded later, works; object states of doors, switches and drawers never carry the open state into the closed café or
   back (FR-243 `NoteStartStates`); no key, prompt or door contradicts the state.
4. Evening and day scenes are unchanged. Item and message texts are unchanged (no story text at all).
5. Easy to switch back: one constant or one line of content (closing time; "closed all night").
6. Cost: no new runtime light with shadows, at most 4 overlapping Mixed lamps, no per-frame searches or garbage, at most about +45 MB in the build, no second town scene
   unless you can prove that the first way below fails.

## Suggested way (measure first, then decide)
Two light states of ONE night scene: the scene is baked twice (closed as now, then open), both with the same lightmap layout, and the second set of pages, probes and the
café's reflection probes are kept as assets beside the scene and swapped at load through `LightmapSettings.lightmaps`, `LightmapSettings.lightProbes` and the probes' custom textures.
Swapping needs identical pages and `lightmapScaleOffset` per renderer in both bakes (static batching writes the offset into the vertices, so it cannot be changed at run time):
let the same set of objects take part in both bakes; things that exist in one state only (shutters, chairs on tables, wet strips, used tables, the coat) are lit by probes or
sit on pages of their own (`LightmapParameters.bakedLightmapTag`). A check compares the two sets renderer by renderer and FAILS on a difference. The town pages differ too (window
light on the street), so all pages of the night are swapped; the shadowmask of both must match the Mixed lamps that are on.
Props, lamps, materials, sounds and interactables per state: extend `cafe.json` ("scenes" per entry) with a state for the night scene (for instance `"night"` = closed as now,
`"night_open"` = until 22:00) in the generator (`Tools/world/cafe/`), `GameAssembler.Cafe.cs` places both sets under two roots, a small runtime component picks one before the
first frame. The second bake is a step of `IwWorldBuilder.BakeNightBatch` (or its own batch) that the integrator runs; it must also work with `-iwBakeQuick`.
The town must fit too: the café's sign, A-board, window lamps, the pavement glow, the audio zone, the guests' beats and the traffic do not contradict the state.

## Rules
CLAUDE.md hard rules, `Design/FullReview/BUILD_BRIEF.md`, `/home/user/fr_work/graphics/BUILDER.md` (Unity in your worktree, slots, pictures). Look numbers and filter unchanged. Night walk
mean 12.5 +- 0.5 must hold in the CLOSED state (the measured walk passes the café: measure it in the open state too and report it; if it leaves the window, say so, do not dim
the town).
DECISIONS rows FR-260..FR-269. Tests for every point above in the existing suites; they must fail on the old behaviour where that makes sense.
Result: `Design/FullReview/packages/CN_result.md` (what the integrator runs, in order; pictures before / after under /home/user/fr_work/graphics/r1/CN/; what was not seen).
