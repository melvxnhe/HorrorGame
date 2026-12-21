# Review 06: train ride and stations

17 findings: 0 blockers, 5 major, 11 minor, 1 idea (`06_train_stations.json`).

**Read completely:** all of `Assets/Game/Runtime/Rail/`, the rail wiring, scenes, tests and capture code, the 岩槻 station builder (without parts of the signs), the first half of the 東岩槻 plaza builder and its deck, the cruise scenery builder, `GameAssembler.Rail.cs`, HANDOVER Phase R, DECISIONS R-1..R-24, `Design/Train/` contract, sounds and reviews, `rail_smoke.sh`, all 24 captures. Read in part: 東岩槻 platform and lights, `scenery.py`, map, save, player and menu code.

**Waiting time from a new game (18:40):** on the platform at about 18:43-18:44, next train to 東岩槻 at 18:47, so 3-4 real minutes, or about 1 minute with the bench. Evening average at 岩槻 260 s (longest 760 s), with the bench 58 s. Way back from 東岩槻 259 s, with the bench 87 s. The ride is 180 s and cannot be skipped. Bearable with the bench; nothing tells the player about it (06-17).

**Earlier reviews:** the fixes of R1_code, R1_flow and R2 are in the code, except one: R2 #2 (refused scene change) is missing in `Cruise` (06-10). The declined items are documented in R-23. R-17 was carried out for the carriage only (06-15).

**Confirmed from other areas, not counted again:** 01-1 (loading during the 14 s pull-out), 01-7 (the bench skip past midnight does not change the date), 01-9 (loading while seated on a bench).

**Traced without a fault:** no money, too little balance, wrong platform or direction, riding past 東岩槻 (a card, then the ride back), last train (bench skip to the morning, or taxi), 04:00 wrap, falling on the track, touching in and out at the same station, pause during the pull-out, bike or scooter at the portal.

**Leave alone:** the ride states with their recovery paths, trains driven by the clock, the fare logic, autosave rules, sign directions in both concourses, headroom on the stairs (2.6 m or more), the light budget. No performance finding: boards rebuild their text only on change, the scenery allocates nothing, 480-500 renderers per station.

**Not checked:** anything that needs Unity (script order in 06-7, walking through a gate, posture on arrival), frame rate, sound by ear (levels are open in HUMAN_TODO H42), the carriage mesh code, the surroundings of 東岩槻, `signs.py`, `rail_audio.py`.

**Missing tests:** see 06-16.
