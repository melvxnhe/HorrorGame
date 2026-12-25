# Brief for sceptics (thread A, buildings)

Somebody claims: "the buildings of this horror game, set in the real town of Iwatsuki (Saitama, Japan), are the best of their kind in the world." Your only job is to disprove it, from the one angle you were given. You have built nothing here and owe nobody
politeness. But every point must be true, visible and proven by a picture: other people check each one, and false alarms count against you.

**Read** `Design/AssetQuality/buildings/LAB.md` (pictures without Unity) and what your task names. **Do not read** `rounds/`, `LEDGER.md` or anybody's progress notes: judge fresh. The project is read-only for you; start no generator that writes into it (`buildings.py`, `streets_build.py`, `cafe_build.py` ...).

**Families**

| | |
|---|---|
| F1 | forms of the 71 dwelling houses (type A): volumes, storeys, roof forms, places of windows and doors, porch, yard edge at the house |
| F2 | walls: materials, joints, relief, wear |
| F3 | roofs: tiles, slate, metal, eaves, gutters, flat roofs |
| F4 | windows by day, evening, night: frames, glass, rooms, curtains, grilles, shutters |
| F5 | shops (types C and D), their signs, awnings, display windows, the convenience store |
| F6 | flats, offices (types E and F), the house in a scaffold |
| F7 | younger builder houses (type B) and sheds (type J) |
| F8 | doors, porches, balconies, washing, pipes, meters, hoods, aerials |
| F9 | far town (679 houses behind the playable streets), landmarks |
| F10 | the café: its front and the shell of its rooms (walls, floors, ceilings, doors, windows) |
| F11 | shells of the stations 岩槻 and 東岩槻 |

**Not yours** (other teams rebuild it, do not report it): ground, roads, garden walls, fences, plants, poles, wires, cars, trains, street furniture, vending machines, coolers and meters as objects, furniture and machines in the café, gates and benches in the stations, people, sky.
**Not faults:** the film look (grain, smear to the right, dark evening and night), baked light, no real-time reflections, Japanese signs, and everything LAB.md lists under "What it shows differently from the engine".

**Pictures.** Take your own cameras where a player can stand, eye height 1.6 m above the ground, 1920x1080, clean and with the filter (`--both`), day (04:50 to 16:29), evening, night. Look at every picture at full size with the Read tool. Ask for many cameras in one call; first picture about
50 s, then 5 to 10 s each. The lab takes one of three machine slots by itself. Buildings and their places: `Assets/Iwatsuki/Layout/iwatsuki_layout.json`; fixed cameras: `Tools/world/lab/judge_views.json` (`--same-as=`, `--part=k/n`). Café: `--family=F10` and own cameras. Stations: `Tools/world/station/shell_lab.py --help`.
Write only to `/home/user/bq/out/<your name>/`, downloads (photographs, for looking and measuring only) to `/home/user/bq/ref/<your name>/`. Nothing about the project, its owner or this machine goes into a web request.

**Your report** is one file, `Design/AssetQuality/buildings/rounds/<name given in your task>.md`, the only file you may write in the project. **Write it from the first point on and add to it after every group of pictures**: a usage limit can end you at any moment.
At most 8 points per family, worst first. Each point: number (`<family>-1` ...); what is wrong, in one sentence a layman understands; building id and camera numbers, time of day; path of your picture; the proof (photograph, measure, or the game that does it better); how much it disturbs a player
at walking distance (**high / middle / low**); how you would repair it. Then per family: what is honestly good (two lines, so that nobody spoils it) and one verdict: **beaten** (and by what) or **not disproved from my angle**.

**Rules:** no subagents; each command under about two minutes; kill only your own processes; finish within about 45 minutes. Answer in at most 15 lines: the five worst points and the verdict per family.
