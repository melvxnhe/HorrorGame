# Asset quality update: team workflow (2026-12-25)

Melvin's goal: "each to be the best and im actually talking the best in the entire world. if you think it is, try and disprove it each loop."
Written by the project coordinator. Melvin's words win over this file. Each thread adapts the details after reading the repository.

## Three threads, one owner per asset

| Thread | Owns |
|---|---|
| A Buildings | Houses, shops, station buildings, the cafe's shell and rooms: walls, roofs, eaves, gutters, windows, doors, balconies, signs and equipment fixed to a building, rooms seen through windows |
| B Plants | Grass, flowers, weeds, bushes, hedges, trees, potted plants, vegetable plots, fallen leaves, soil and ground cover, plant wind and plant shading |
| C Other assets | Everything else: roads, kerbs, garden and block walls, poles and wires, vending machines, street furniture, vehicles, trains, bikes, scooters, cafe furniture, props, items, hands and people |

- An asset on a border has one owner: whoever's generator makes it. Settle doubts with a message to the other thread.
- C also owns shared files (common shaders and materials, lighting, layout, scene builders). A and B ask C for a change there, and never edit them in parallel.
- Each thread works on its own branch from current main and commits generators, models and textures.
- Scenes and light bakes are generated binaries that cannot be merged. A and B use local scene builds for testing and do not commit them.
- When A and B are finished, C joins the three branches, rebuilds and bakes once, runs a last review of the whole picture, and opens one pull request.

## Team (Opus 5.6, xhigh effort, for every agent)

| Role | Job |
|---|---|
| Orchestrator (the thread itself) | Asset list, order, ledger, final call. Does not judge its own work |
| Researchers | Real reference for each asset family: how it is built, sizes, materials, ageing, in Iwatsuki / Saitama; plus the strongest examples of that asset in released games |
| Builders | One asset family each, separate files, so many can run at once |
| Technical reviewer | Mesh, UVs, texel density, LODs, collision, clipping, repeats, draw calls, memory |
| Disprovers (at least 3, fresh every round) | Told to prove "this is NOT the best in the world". Different angles: realism against reference, craft against the best games, a player's eye at walking distance |
| Verifiers | Check each claim against the picture or the file, and throw out claims that are wrong |
| Blind judges | See old and new without labels, in random order |

Run as many agents at once as the work allows. Melvin prefers reaching the usage limit to leaving usage unused. Keep every step resumable, because a limit or a machine restart can stop it.

## Before the first loop
1. List every asset family with its current pictures: close up, at walking distance, from afar; in day, evening and night.
2. Rank by screen time multiplied by distance from the best. Work top down.
3. Write the bar for each family: reference, what a sceptic would check, measurable limits.
4. Save the plan and ledger in the repository, then start. No need to wait for approval.

## The loop, per asset family
1. **Research** what separates the current version from the bar.
2. **Build** the largest improvement. Rebuild from scratch when polishing cannot reach the bar.
3. **Look** in fixed views. Blender is fine for early rounds; only pictures from the game engine count for passing.
4. **Technical review.** Any failure goes back to step 2.
5. **Disprove.** Each fresh disprover must name the strongest visible reasons why it is not the best, with the picture and the place, and the reference or game that does it better. "Looks good" is not an accepted answer; "I tried these things and could not break it" is, with the list.
6. **Verify** the claims. Confirmed ones go in the ledger, worst first.
7. **Blind vote**, old against new. If the new one does not clearly win, it does not replace the old one.
8. **Repeat** from step 1 with the confirmed faults.

## When a family is done
- Two rounds in a row, with entirely fresh disprovers, find no confirmed visible fault, and
- it wins the blind vote against the version on main, and
- it holds up in all three lights and in the whole street, not only alone, and
- the technical review passes.

If three rounds in a row bring no visible gain, write down the exact remaining weakness and what limits it, and move on. Report it as a limit, never as "best in the world". A passed loop means "we could not disprove it", and is reported in those words.

After all families: one round on the whole street, because assets that are each good can still clash. Faults go back into the loop.

## Limits
- Keep the game's look (found-footage indie horror, real Iwatsuki in mid-August), Japanese signs, and the repository's rules on asset sources. No story content.
- References are for comparison only. Do not copy other games' assets.
- No paid generation or purchases without Melvin's yes.
- The game must not get slower: measure draw calls, triangles and texture memory at the existing fixed views before and after. Pay for more detail with LODs, instancing and atlases.
- Do not break gameplay: collision, navigation, doors, traffic, trains, spawn points. The existing test suites must pass.
- Unity needs a sign-in by Melvin on each machine. Do all possible work first, then ask once, when the first families are ready to be judged in the engine.
- Read first: HANDOVER.md, Design/FullReview/ (GRAPHICS_LOOP.md, graphics/VISUAL_LOG.md), and project memory full-review.md for the traps.
