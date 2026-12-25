# Asset quality, thread A: buildings

Owner's words (Melvin, 2026-12-25): "a huge asset quality update ... cooks up each to be the best and im actually talking the best in the entire world. if you think it is, try and disprove it each loop."
Shared workflow of the three threads: `/mnt/project-files/asset-quality/WORKFLOW.md`. Branch `claude/project-thread-99t1nk`. State of the loops: [LEDGER.md](LEDGER.md).

## What "best in the world" is measured against
A player walks at 1.4 m/s past these houses at 2 to 30 m distance, evening, night and day, through the game's soft and grainy filter. The bar is a photograph of a real street in Iwatsuki through the same filter,
and next to it the strongest Japanese streets in released games. A family passes when fresh sceptics, two rounds in a row, find no visible fault that survives checking. It is then reported as
"we could not disprove it", never as a fact.

## Families, by screen time x distance from the best

| # | Family | What it covers | Files its builder owns |
|---|---|---|---|
| F1 | House forms | types A: plan and massing (lower roofs, set-back upper floors, bays, porches), proportions, composition of a front, era and maker differences, yard walls and gates of the generator | `bldg/house.py`, `bldg/yard.py` |
| F2 | Walls | render, siding, tiles, panels, timber, concrete: textures, joints, trims, bases, ageing, wall marks | `bldg/walls.py`, `bldg/marks.py`, wall part of the textures, wall looks |
| F3 | Roofs | tiles, slate, metal, ridges, eaves, soffits, gutters, downpipes, flat roofs, roof things | `bldg/roofs.py`, roof textures |
| F4 | Windows | frames, screens, shutters and boxes, grilles, glass, curtains, rooms behind, light of lit windows | `bldg/windows.py`, `window_rims.py`, window textures, shaders IwWindow, IwWindowRim |
| F5 | Shops | types C and D, shop fronts, shutters, awnings, signs, doll shops, convenience store, rooms behind the glass | `bldg/shops.py`, `bldg/signs.py`, `shop_rooms.py`, shop and store textures, shaders IwShopRoom, IwShopPane |
| F6 | Blocks | types E and F: flats, offices, clinic, scaffolded block, their stairs, corridors, lobbies, pilotis | `bldg/blocks.py`, `bldg/scaffold.py` |
| F7 | Boxes and sheds | types B and J | `bldg/boxes.py`, `bldg/sheds.py` |
| F8 | Things on houses | doors, porches, balconies, laundry, air conditioners, meters, pipes, hoods, lamps, aerials | `entrances.py`, `bldg/balcony.py`, `bldg/fittings.py`, door textures |
| F9 | Far town and landmarks | backdrop ring, tower, station seen from the town, bell tower, hall, museum, canopy | `backdrop_kit.py`, `bldg/backdrop.py`, `bldg/landmarks.py`, facade textures |
| F10 | Café shell | front, upper floor, walls, floors, ceilings, windows, doors of the café | `cafe_facade.py`, wall and room parts of `cafe_geo.py` |
| F11 | Stations | walls, roofs, windows, halls, platforms' roofs of 岩槻 and 東岩槻 | station builders (C#), `Tools/world/station/station_surfaces.py`, `station_art.py` |

Not ours: plants (thread B); garden walls, fences, poles, kit props, café and station furniture, everything of `streets_*.py`, shared shaders, lighting, layout file, scenes and bakes (thread C).

## Steps
0. Module split of `buildings.py` with identical output, the house lab (quick pictures), research, a sceptic's list of today's faults. (parallel)
1. Round 1: one builder per family, own worktree, own files. Merge, whole-street pictures, technical review, disprovers, verifiers.
2. Rounds 2, 3, ...: only confirmed faults, worst first. Unity pictures as soon as the first families are ready (one sign-in by the owner).
3. A round on the whole street with everything merged, then the blind vote against `main`, then hand-over to thread C.

## Limits
- Look, filter, light numbers, map, collision, doors, walking routes: unchanged. No story content, no real brands, Japanese signs.
- Material: own work or CC0 / CC BY with a credit row. No paid generation, no image or model generators.
- Textures of the buildings: at most +45 MB in memory (thread C raises the town's limit from 290 to 420 MB). Draw calls of the fixed views not above `main`. Triangles at most +8 % on average over the fixed views: details end early (far versions), parts are merged.
- Houses stay in their footprint on the ground (`size` in the layout) and keep their door position and floor height, so that navigation, light fittings, wires and props stay right. Parts above 2.6 m may stand out like real eaves do.
- Not committed here: scenes, bakes, DECISIONS, CREDITS, HANDOVER. Decision rows AQ-A1 ... in [DECISIONS_A.md](DECISIONS_A.md), credits in [CREDITS_A.md](CREDITS_A.md).
