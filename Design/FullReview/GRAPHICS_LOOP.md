# Graphics loop (phase FR, stage 8)

Melvin, 2026-12-21: after the review and fix rounds "add another Loop that improves visuals [dramatically]. log what youre doing and do the best as you can it should be
the best graphics in this style of all time".

## Goal
The town, the café, the stations, the train and the vehicles look as good as they can **in this style**: a real Japanese small town in August, seen through the
report's soft, smeared, grainy picture. Better light, depth, surfaces, silhouettes, small things of daily life, nothing that looks like a placeholder.

## What may not change
- The filter and its numbers (`FtfRecipeLook`, post stack, grain, bleed, gain), "What not to add" of CLAUDE.md (no fog, no flashlight, no grading, no vignette, no DoF ...),
  walk means (evening 23.5 +- 0.5, night 12.5 +- 0.5 of 255), true blacks, max 4 overlapping Mixed lamps, Forward, Built-in, Gamma.
- The map, walking speed, what the player can do, collision and lanes (unless a model fix needs centimetres), signs' language, no story content or hint, no real brands.
- Own or free (CC0 / CC BY with credits) material only; every new external asset gets a CREDITS row.
- Speed: triangles, draw calls, shadow casters and texture memory per view not above the budget in `Captures/perf` / the render census after the speed fixes (+5 % per view at most,
  and only where the picture gains visibly).
A better picture that needs one of these rules broken is not built; it goes on the list of proposals for Melvin, with a picture if possible.

## One round
1. **Pictures.** The fixed views (`graphics/views/{ground,interior,light,streets}_{day,evening,night}.json`; stations and train through `RailCapture`, `graphics/views/rail_shots.txt`), evening, night, day, 960x540, same camera every round.
2. **Critics** (fresh, Opus 5.6 xHigh, one per field: streets and buildings; ground, plants, props, vehicles; light and mood; interiors, stations, train). Each looks at every
   picture of the field, scores it 1-10 on light, materials, form, density, composition, believability, and lists the changes with the largest gain, with the place in the
   generator or material that causes the weakness.
3. **Plan** (lead): the best changes over all fields, cut into packages that do not touch the same files.
4. **Builders** (one per package, own worktree): change generators, materials, lights; prove with a quick preview (Blender / offline) before the scenes are built.
5. **Build**: world, assembly, bakes, occlusion, census, the same pictures again.
6. **Judges** (fresh, blind): see each pair as A / B in random order, without knowing what changed or which one is new; vote A, B or equal, and say what looks wrong.
7. **Keep or drop**: a package stays when its views win clearly (at least 2 of 3 judges) and nothing got worse; else it is repaired once or removed.
8. **Log**: one row per change in `VISUAL_LOG.md` with before / after pictures, votes, cost in triangles and draw calls, kept or dropped.

The loop ends after two rounds in a row without a clear gain, or when the critics' remaining points all break a rule above.
