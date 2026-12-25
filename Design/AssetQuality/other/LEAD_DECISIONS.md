# Decisions of the lead (thread C), 2026-12-25

Answers to the open points of the sixteen bars. They win over the bars. Every builder reads "All families" and his own row.

## All families
- **Machine.** Heavy commands (Blender, bake, render) only through `/home/user/aq_work/slot.sh <command>` (four slots for everybody). No single run longer than about 5 minutes; work at small size, the final size at the end.
- **Textures.** Limit of the town 480 MB instead of 420 (all threads; now 282). A graphics card with 2 GB holds that easily and frame time does not depend on it. Net shares of thread C, old pictures that nothing uses any more are deleted and
  counted against the new ones: road 28, cars 13, walls 8, poles 8, signs 5, vend 7, yard 12, cycles 8, people 10, bus 9, train 6, front 12, bar 14, shrine 6 MB. `rail` and `items` do not count for the town (rail at most 32 MB in its scenes, items at most 3 MB
  while nothing is inspected).
- **Draw calls.** No fixed view may get more than main. Fewer materials and merged parts pay for triangles.
- **Layout JSON** is never edited or committed by a family. Changes go into `Tools/world/layout/aq_<id>.py` (patches the JSON by id, safe to run twice); the lead runs them at the join. To judge, run it in your own tree and do not commit the JSON.
- **C#.** A family may change the C# that places or drives its own assets, in small hunks. `bash Tools/world/unity/compile_check.sh` must pass; test numbers that change on purpose are changed in the test and named in the result file.
- **New shader files** instead of edits of shared ones. Owners: `IwTown.shader` road; `IwPaint.shader`, `IwPaintGlass.shader` cars; `IwCabin.shader` bus; `IwInterior*.shader` front; `IwPerson.shader` people; `IwProp.shader`, `IwAsset.shader` the tool builder (ask in "Asks").
- **[K] numbers** (own knowledge) are checked by the builder on two photographs or a data sheet. The web-fetch budget is shared and small: search first, open few pages, or fetch with curl. No brand, no logo, invented names; new words on signs only where named below.
- No story: no Obon things, no new texts on papers, no new messages.

## By family
| Id | Decision |
|---|---|
| road | Junction kit (kerb radii, dropped kerbs, tactile paving) yes, with walkable / lane / kerb checks run again. Stop lines move to at least 1 m, normally 2 m, before the zebra where the lane data allow it (patch script + `build_lanes.py`, `check_lanes.py`). Damp places: yes, few (water of AC units, two or three sprinkled shop fronts), as part of the wear map. Owner of the wear map and `IwTown.shader`: road. Wheel stops and lock plates: yard. Ballast, crossing deck and its ramp: train |
| cars | New file `cars_build.py`; LOD0 26,000 to 34,000 triangles with early switches; kit limit 36,000; `LightPools.AddCar` with real axle positions; a mask map in `Iwatsuki/Paint` and a dirt map in `Iwatsuki/Clear Glass` that `bus` uses too: build these two shader features first and commit them |
| walls | One wall kit as a module `wallkit.py` with a function that thread A's `buildings.py` can call for its garden walls. The 44 walls get their fence (1.06 m solid, bars above). Oya stone and precast planks welcome as looks. Own shader file `IwMasonry.shader` when IW/Town is not enough. Dead-end barriers: signs. The railing on the mound wall: walls |
| poles | New shader `Iwatsuki/Wire`; one object with LODs per pole; captures use the player's anti-aliasing; low telephone poles: no |
| signs | Signals turn to the far side of the junction with the pedestrian heads on the signal poles (patch script, glow and lenses follow). Mirrors with a baked view. 公安委員会, 本町三丁目, 道路管理者 allowed. M PLUS Rounded 1c allowed (OFL, credit row). `AddressPlate` belongs here. Crossing lamps and barrier: train |
| vend | Also owns bins, trash bins and cages. Post box as type 10 with one mouth, collider may grow. A second place plate for 東岩槻. Never-placed variants are deleted when no code asks for them |
| yard | Builds the one AC unit, heater and meters for the whole town; thread A places the AC unit in `buildings.py`. Layout changes of the bar allowed. Contact strips of wheel stops: leave out, checked in the engine |
| cycles | All C# changes of the bar allowed. Steering axis may move, the arms are checked again (`check_figures.py`). Sticker 防犯登録 with a number, no place, no police |
| people | Phone hand and player's hands first, then faces. Bus passengers 10,000 triangles each. No people in trains. No walking people |
| bus | Layout A (true to class). Names, seats, doors and tests follow in `Bus.json` and the code |
| train | One new outside for town and platform trains, also the station track. Livery: one blue and warm grey, own numbers. Barrier arm 6.2 m, car height 4.05 m |
| rail | Gate doors swing (runtime change allowed), small strap-sway script allowed, tests may be extended. Hall lamps and ceiling panels: rail |
| front | Owner of `IwInterior.shader`: sheen, liquid, instancing allowed. Small things lit by probes with contact shadows, together with `bar`. Repairs the chairs that stand in each other |
| bar | Machines lit by probes, a simple stand-in throws their shadow into the bake. The number of doors one can open stays |
| items | Words of `items.json` win on the café copies; newspaper only with words that exist. Own inspect light yes. Hand for the phone comes from `people` |
| shrine | Also the 献灯 lamps. Second handrail yes. No new texts. A pair of guardian stones allowed when the rest is finished. Triangles of the two shrine views up to +12 % |
