# r5rail: result (branch fr/r5rail, review round 5, rail and stations)

| Finding | Status | Cause | Change | Check that fails on the old state |
|---|---|---|---|---|
| R5R-1 bicycles at the café of 東岩槻 | done (FR-525) | Picture cards without a collider; no test for it. | One box for the row (`StationBuilder.Higashi.Plaza.cs`). | RailTests "the player cannot walk through anything he sees" |
| R5R-2 東岩槻 hangs the maps of 岩槻 | done (FR-526) | `HBuildFurniture` used the pictures `areamap` and `routemap`; there were no others. | `h_areamap`, `h_routemap` in `station_art.py`; `art.json` names the station of each map (`here`). | RailTests "maps and timetable of its own station"; `station_art.py --check` (4 map lines) |
| R5A-3 silent drinks machines | done (FR-527) | The town layer of the stations ran without machines (FR-415). | `StationRoom.Machines` finds `TownKits/Vending_*` and gives the places to `IwTownHums` (two voices, level of the street; the hall's machine -8 dB through its walls). | RailTests "every drinks machine hums, one of them in the hall", "two voices for the machines" (was "no machines"), "station machines: as loud as in the street ..." |
| Polish: train display | done (FR-528) | Nine eastbound trains end before 柏. | 大宮 ↔ 柏方面. | - |

Also: the drinks-machine pictures `vend_a/b/c` left the atlas (no reader since FR-483; it was 99 % full with the new maps, now 71 % of the same 2048 x 2048).

## Proof

- Run: `wcompile.sh`: 12 assemblies ok, after the last C# change too. `station_art.py --check`: 8 PASS; with the old `art.json` the four map lines FAIL.
  Key scan OK.
- Other things without a collider: a Python twin of the new test row, on the scenes built **before round 3**. Final rule, both night scenes: nothing open;
  the three bicycles, put in by hand without a collider, are found. The two evening scenes had only earlier versions of the rule; left over were a
  handrail tip of `Stair_West` and, in one version, the edge of the timetable box on bus pole 1 of 岩槻 (about 30 cm beyond its pole). Both left as they are.
  What round 3 added (plazas of 東岩槻, kits, machines) was checked only by reading the code.
- Old meshes of the 東岩槻 hall: the texture coordinates of `areamap` and `routemap` are there, so the new map row would fail on them.
- Pictures looked at in the size of a 1080p screen at 1.5 m and 3 m: `/home/user/fr_work/graphics/r3/R5R/` (`before_maps`, `maps_2x`, `reading_1.5m`,
  `reading_3.0m`, `train_display`). Drawn flat, not in the game's light or with its grain.
- **Not run: RailTests (the new rows are compiled only), Unity, any scene build, any sound render. Nobody has heard the hum in a station.**

## The integrator does, in this order

1. Merge. Take `StationArt.png`, `StationArt_Emission.png`, `CarArt.png` and `art.json` **together** with the code, as real LFS files
   (`git lfs checkout`), and let Unity import them. Positions in the station atlas moved: old meshes with the new atlas show wrong pictures.
2. Build **all** rail scenes, not only 東岩槻: `Game.EditorTools.RailScenes.BuildAllBatch` (evening and night), or `SeqBatch` as planned. The step `car`
   (or the train build) writes the car atlas from `CarArt.png`, for the display.
3. Bake as planned. These changes need no extra bake: same sizes and glow of the maps, the hum is run-time code.
4. `Game.EditorTools.RailTests.RunBatch`: 0 FAIL. If "cannot walk through" names a thing, it is one that round 3 added: give it a collider
   (the row has no list of exceptions). The row walks about 45,000 places per scene; its time in Unity is not known.
5. Captures: hall of 東岩槻 at the two maps. A sound render at a platform machine and at the hall machine; by ear it is the human's (H10).

Unity writes: station meshes, station and car materials, `Materials/Car/Car_Atlas*.png`, the six rail scenes, lightmaps. Town scenes: nothing.

## What a tester should look at

- 東岩槻, hall: 現在地 on the area map is where one stands, 当駅 on the route map is 東岩槻.
- Walk against the bicycles in front of the café from three sides: is one stopped at the bicycles, not in the air beside them?
- Stand at a drinks machine on a platform and in the hall; go out of the hall: the hum gets quieter and does not jump.
