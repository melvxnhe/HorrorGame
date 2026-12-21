# 12 Performance: what was checked

**Answer:** the C# code is not the brake (1.2-1.5 ms per frame on a slow server core). Drawing is: about 26,000 draw items and 15 M triangles
in a median evening view, up to 69,000 and 43 M at the worst spots, against roughly 3-5 thousand draw calls that D3D11 handles easily at
60 fps (rule of thumb). With 12-1, 12-3, 12-4 and 12-7 the model falls to about 13,000 items and 4 M triangles (ideal culling), without a
visible change. None of these numbers comes from a running Unity; they are an offline model with an expected error of about 30 %.

**Suggested order (gain per effort):** 12-6 census (the "before" numbers) -> 12-2 LOD setting -> 12-7 flat shadows -> 12-1 split the
town-wide meshes -> 12-4 props -> 12-3 occlusion -> 12-8, 12-9, 12-10, 12-11 -> 12-5 palette materials (largest work, last).

| Evening, 68 views | Draw items median / worst | M triangles median / worst |
|---|---|---|
| Today | 26.0k / 64.9k | 15.0 / 42.6 |
| Large meshes split (12-1) | 29.4k / 70.5k | 6.7 / 14.7 |
| + flat meshes without shadow (12-7) | 28.8k / 69.3k | 6.3 / 14.2 |
| + small props limited (12-4) | 22.1k / 53.2k | 5.3 / 12.5 |
| + ideal occlusion (12-3) | 13.1k / 29.1k | 4.0 / 7.7 |

The plaza looking west (68.9k items, 43.2 M) was modelled separately and is not one of the 68 views.

**Read completely:** the traffic system, the filter (`FtfRecipeLook`, `FtfLookCamera`, `FtfLookExtras`, its shader), quality, player and
time settings, the perf probe and overlay. By script: all renderers, lights, materials and LOD groups of the three town scenes and the
station / train scenes. All 83 per-frame methods were searched for lookups, string building and allocation; the interaction, HUD, phone map, taxi, bus,
share and rail ones were read.

**Not checked:** real draw calls, GPU time, load time and memory (no Unity process allowed; no `Library`, so the Post Processing source
could not be read: that its ambient occlusion requests a normals pass is from memory). Traffic, trains, the player and the cafe's movable
objects are not in the model. Why the build is 1.24 GB is only partly explained. Night was modelled only as a scene list; day views were run once.
**Rule broken:** one of my scripts (the ID pictures for 12-3) ran almost 10 minutes on 3 cores, although the brief allows about one minute.

**Good, leave alone**
- Traffic, trains, taxi, bus, phone and HUD code: pooled, throttled, almost no garbage. No C# optimisation pass is needed.
- The filter: 3 full-screen passes while walking, cheap; nothing to gain without touching its maths.
- The stations: about 72-82k triangles each, an order of magnitude lighter than the town. Textures and audio memory fit a 6 GB card.
- 4 pixel lights, 4 cascades, 150 m, MSAA 2x are the report's look (section 10.2); only the lower graphics levels should change them.
- No render-scale option is proposed: a low-resolution picture is on the "What not to add" list.

**Already reported by others, not repeated:** autosave hitch (01-14), uncompressed map pictures (03-17), audio decode at first use (11-8).

**Missing tests:** render census per spot with a limit; validator checks for lodBias, occlusion data and LOD groups on props; picture diff
before / after each optimisation; scene load time; build size per asset type.
