# Result: the bench (offline renderer for plants)

Files: `Tools/world/plants/bench.py` (its head is the manual), `bench_gl.py` (renderer), `bench_world.py` (`--world`). No Unity, no Blender: an own FBX reader, Mesa in software, two cores.

## What is the game's own
- Leaves: `IW/Foliage` line by line in GLSL, with wind and push; for `--ref main` the maths of main's shader. Other materials: Unity's Standard formula in Gamma, without the painted wear of `IW/Town`.
- Light: the baked light probes, read from `LightingData.asset` of the three scenes. The presets are the probes at typical plants (the median place of about 900) and at lamps; `evening@x,z` reads any place.
- By day the sun of `IwWorldConfig` with shadow maps. Evening and night have no sun or moon at run time; only seven lamps shine there (layout `mixed`), `--world` has them.
- Then Post Processing 3.5.4 (Stop NaN, ambient obscurance, bloom) as in the package, and `Tools/ftf_reference.py` as the picture filter.
- Pictures with the import sizes of the project; `Plant_*` at up to 4096 with mips that keep their coverage.

## How it was calibrated
`bench.py --world all --light day,evening,night --ref main --engine --msaa 0` puts the camera of every committed `gr_*` picture into main's town and compares the same pixels of the same plant (eroded mask, filter on).
Plants whose pattern does not match the engine's (correlation under 0.35: a bicycle in front, too few pixels) are left out: 2 of 51.

| Time | Plants | Brightness here / engine, median | Middle half | Within 10 % |
|---|---|---|---|---|
| day | 10 | 0.98 | 0.93 to 0.99 | 9 |
| evening | 32 | 1.02 | 0.98 to 1.05 | 29 |
| night | 7 | 0.98 | 0.97 to 0.98 | 7 |

The furthest off: a juniper at 1.22 and one at 0.84 (evening, beside a lit door), a flat grass patch at 0.86 (day). Colour: the channel that differs most is 2 levels (of 255) off in the median and at most 5, except for that grass patch (11, too little blue).
Nothing was tuned for evening and night. By day one thing was fitted: resolution and bias of the shadow map (before that, tall weeds were 12 to 18 % too bright), on the same ten plants, so the day is a fit and not an independent proof.

## Limits
- Ground and walls take probes instead of lightmaps: pools of lamps are softer, cracks and tone of the roads are missing. Judge plants here, not roads. The dark patch under a single plant is my own approximation.
- Panes and window rims are not drawn; people, traffic and small life are missing; the run-time lamps throw no shadows.
- 4 samples per pixel, the game has 2, the captures none (`--msaa 0`). The smear is 43 pixels long at every size: judge at `--res 1920x1080` what a player sees.
- Probes come from the last bake. A new plant that shades others, or stands where no probe is, will look different after the next bake.

## The leaf shader (read against Unity's includes, and measured)
No mistake in its maths, also not in the repaired version (636c16a4). With the old materials it gives the same picture as main's. Three things to know:
1. **Gloss burns by day.** `_Gloss` x gloss of the picture: up to 0.4 fine, from 0.5 first white pixels, at 0.72 2.3 % of a vine wall is white and blooms. Keep the product at 0.4 or lower, or put a ceiling on `Sheen`.
2. **Relief and gloss hardly show in the evening.** With relief 1 and an effective gloss of 0.18 the fine contrast of a hedge under the lane lamp goes from 0.150 to 0.153. Probe light is wide, and the gamma step at the end swallows a sheen under 0.0008. Form that must be seen in the evening belongs into the colour picture; or raise the 0.10 in `LightingIwFoliage_GI`.
3. Dust lies more thickly where the gloss is high (`0.35 + 0.65 * s.a`) and takes 70 % of it away: fine if meant.

Speed: about 0.5 s a tile, a whole call about 1.5 s with a warm cache; a view of the town 1 to 6 s. Memory 1.4 GB for all views, 2.1 GB with `--ref main`.
