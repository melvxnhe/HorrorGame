# Decisions of the plants thread (rows for DECISIONS.md)

| Id | Date | Decision | Reason |
|---|---|---|---|
| AQ-B1 | 2026-12-25 | Leaves are modelled in 3D and photographed into atlases (colour + coverage; relief, light through, gloss); near the eye they are real geometry, further away cards with the same picture | painted 512-pixel cells had no veins, relief or thickness; report 10.1 route B (own work only) stays |
| AQ-B2 | 2026-12-25 | `IW/Foliage` second version: `_SurfTex`, gloss, dust, underside, gusts that travel, plants give way to the player's legs (`_IwPush`) | one shader for all leaves; no new pass, one texture read more |
| AQ-B3 | 2026-12-25 | `IW/Foliage` third version: the shader reads one lamp out of the light probe (`IwPlantLight.cs`, `_IwProbe`) and lights relief, gloss, shade inside the plant and thin leaves with it; real geometry is lit by its own face (u + 1 marks it) | dusk and night have no light at run time (report 10.3: baked), and "Remove Ringing" in the probe bake leaves only 59 % of a lamp's direction: a plant beside a lamp was one flat tone. The mean light of the probe is kept; +240 to 270 operations a pixel, no texture read |
| AQ-B4 | 2026-12-25 | Levels change leaf after leaf within half a second, no dither pattern | report 10.11 excludes ordered dithering |
| AQ-B5 | 2026-12-25 | Wind of a calm evening: still air between slow gusts, single leaves twitch, no constant wobble | mid-August evening, light air; the constant sine read as seaweed |
| AQ-B6 | 2026-12-25 | Sky through a summer crown 4-8 % (zelkova, camphor, cherry), 15-25 % only for pruned and thin-leaved trees | measured on photographs (research/trees_shrubs.md); the general value of 15-30 % in craft.md is for spring crowns |
| AQ-B7 | 2026-12-25 | Green leaves take less red from a warm lamp (red x (R/G of the light)^-0.75, only where the leaf is greener than red) | leaves beside the orange lanterns looked like autumn gold in the bench; real chlorophyll absorbs 620 to 680 nm, where most of the red of a 1,900 K lamp lies |
