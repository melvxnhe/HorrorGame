# Graphics round 3 and the repairs of review round 4

Inputs: `Design/FullReview/checks/R4_*.json` (25 findings of ten fresh checkers) and `Design/FullReview/graphics/R3_CRITIC.md` (twenty points of the art critic, five pictures to protect, "look again" table).
Eight packages, one owner per file. A file of another package is changed only through a line in the result file ("Asks").

| Package | Does | Owns | DECISIONS |
|---|---|---|---|
| Q1 houses, layout | R4F-1 (way over the roofs), R4S-1, R4S-3, R4S-4, R4S-5, R4S-6, R4A-1; critic 1 (light rims round lit windows on the wall, 6 to 8 porch lamps) | `buildings.py`, `shop_rooms.py`, `door_textures.py`, `build_layout.py`, `lights_r2.py`, `fill_*.py`, layout JSON, `kit_sizes.py` | FR-430.. |
| Q2 glass, sky, goods | critic 6 (glass hall), 8 (night sky), 17 (store shelves), 19 (cat), 3 (telephone in the phone box) | `IwWindow.shader`, `win_things.py`, `store_textures.py`, `make_skies.py`, `streets_fill.py` | FR-440.. |
| Q3 mound, plants, plaza | R4S-2, R4V-6; critic 5 (railway wall and fence), 7 (plaza floor, willow), 14 (tufts on lids), 16 (edge of the wood) | `nature_*.py`, `streets_edges.py`, fence generator | FR-450.. |
| Q4 vehicles, people | R4V-1 to R4V-5; critic 15 (car paint), 18 (post beside the bus seat) | `Tools/world/people`, `traffic`, `transit`, `bike`, `share`, `car`, `IwPaint.shader`, `iwatsuki_smalllife.json` | FR-460.. |
| Q5 view from the train | critic 2 (evening scenery), 13 (name boards), 20 (ticket machine screens), R4R-3 (printed timetable), R4R-4 | `scenery.py`, `signs.py`, `station_art.py`, `station_surfaces.py` | FR-470.. |
| Q6 stations | R4R-1, R4R-2; critic 9 (evening sun of the rail scenes), 10 (drinks machines), 12 (Higashi plaza) | `Assets/Game/Editor/Rail/*`, `Assets/Game/Runtime/Rail/*` | FR-480.. |
| Q7 café | critic 4 (closed front, upper floor), 11 (siphons, cups), 20 (paper cups, pavement pattern); R4L-1, R4L-2; the café's black yard at night | `Tools/world/cafe/*`, `GameAssembler.Cafe*.cs`, `MotionLight.cs` | FR-490.. |
| Q8 code | R4M-1 to R4M-3, R4B-1, R4B-2 and its two unsure points, R4L-3, R4T-1, R4T-2 and its unsure point, R4A-2, the unsure row of R4_sound | `Assets/Game/Runtime/{Phone,Menu,Audio}`, `RailSounds.cs`, `Assets/Iwatsuki/Scripts/Traffic`, `IwMeshTrim`, `IwShadowMerge`, `GameBuild`, tools | FR-500.. |

Rules of round 2 stay (budgets: triangles and draws of a view +2 % at most, town textures 290 MB together, walk means, true blacks, at most four overlapping Mixed lamps).
Protect the critic's five strongest pictures. What they have in common: one or two light sources, black that may stay black, something small and exact inside the light.
