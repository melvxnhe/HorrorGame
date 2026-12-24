# Package J: result (phone)

Branch `fr/j`, base 8497e1b7. **No Unity test was run** (build brief): the batches below are the integrator's. Done here: compile check 12 x ok before every commit, key scan OK,
`Tools/game/map/test_build_map.py` 13 tests OK (against real pictures, too; three of them fail on the old map data), the pure part of the new PhoneTests run with dotnet 8 against
the compiled `Game.dll` (24 checks, 0 fail: station route, location, bus line, messenger rules), the label placement simulated in Python, a dry-run merge with a, b, c, d, e, f, g, h, i, k.

Checks: `Assets/Game/Editor/PhoneTests.cs`, region "the full pass" (names in the table), run by the existing batch; seven new pages in `UiStressTest` (region FR J). "Re-assembly" = visible only after
`AssembleAllBatch`; everything else works in today's scenes.

| Finding | State | How | Check |
|---|---|---|---|
| 03-2 | done, re-assembly | the boxes of the three counts and the four dock digits were lower than one line of the font: 22 units now | "screen: every text box is at least one line high"; F's `vanished` = 0 |
| 03-3 / 06-4 / 13-4 | done | `MapLocation` (new): in Iwatsuki station the dot stands on the station of the picture, in the train it runs along the railway, then only "x.y km to go"; Higashi-Iwatsuki: "Not on this map", "1 stop, 2.4 km". No false route; the destination is kept and routed again in the town (FR-102) | "location: ..." (8), "map: ..." (7) |
| 03-4 / 13-5 (1) (2) | done | the walk graph has the way past the hoarding to the station edge (118 m from P0), the station is routable (FR-100); on arrival "Walk on to the station" | "station: ..." (2), `test_build_map.py` (route, 0.8 m free) |
| 03-5 / 06-6 | done | place flags, beats, discovery, near clips run in the town scenes only | "places: ..." (2) |
| 03-7 | done | the thread with the newest message or reply is on top; the highlight stays on its thread (FR-104) | "messenger: the thread with ...", "the highlight stays ..." |
| 03-8 | done | an answer (or a lapsed question) drops the cancelled message with its dots at once | "messenger: an answer stops ..." (3) |
| 03-9 (a), messages | done | `GameState.Skipped` -> `MessengerModel.Skip`: due messages come 3 s, then 4 s apart, later ones that much sooner (FR-105). Reservations: package C | "messenger: after a skipped hour ..." (3), "GameState.SkipMinutes moves ..." |
| 03-10 | done | wheel past the last reply = Back, past the first = into the messages; the messages end above the reply sheet (FR-106) | "messenger: up from the first reply ...", "down returns ...", "the newest message ends above ..." |
| 03-11 | done | the list closes when the app or the phone goes away | "map: the destination list is closed ..." |
| 03-12 | partly, rest is an ask to F | arrow up / down work in the hand, raw keys, one step per press, not when Move is bound to them (FR-109). A keyboard key for "hold up" needs a binding | none: the project has no virtual keyboard in tests; tester |
| 03-13 / 13-16 | done | "Next bus 18:17 to Funai 1-chome", 16 units, one direction (FR-101) | "bus: ..." (5), page `phone_map_bus` |
| 03-14 (a) | done | upright English labels over the unchanged picture, destination first, never over each other (FR-103, changes C-52) | "labels: ..." (3), page `phone_inhand_map_south` |
| 03-16, 03-V1 | done, re-assembly, **look at the captures** | the screen is a rounded sprite (`ph_screen.png`, new) with a stencil Mask, inner masks 20 units wider (FR-108) | "screen: rounded sprite ...", pages `phone_inhand_lean_l / _r` |
| 03-17 | done, re-assembly | a scene holds only the map picture of its time of day (22 MB less) | assembler check "phone: map picture of the scene's time ..." |
| 03-18 (a) | done | bounce at both ends, resistance when dragged there, "2h" beside the handle (FR-107) | "feed: ..." (3) |
| 13-8 (1) (2) | done | the bus places lead to the pole where the bus takes passengers; the strip names only that direction | "bus: ... leads to a pole with boarding" (2), `test_build_map.py` |

Outside the owned list, nobody else's: `Tools/game/clips/make_icons.py` (one line) and `Assets/Game/Art/Phone/Icons/ph_screen.png` (made by it, own work, no credit needed).

## Batches for the integrator, in this order

1. After package I's layout is merged: `/home/user/bpyvenv/bin/python Tools/game/map/build_map.py`, then `python3 Tools/game/map/test_build_map.py` with real LFS pictures. It stops with a clear
   text when the station way is no longer free (`STATION_WAY`). `Tools/town_life/bus_timetable.py` first if the timetable changed. No layout change: nothing to run, the files are committed.
2. `Tools/unity/run_method.sh Game.EditorTools.GameAssembler.AssembleAllBatch` for the nine scenes (imports `ph_screen.png` on the way). No re-bake.
3. `Tools/unity/run_method.sh Game.EditorTools.PhoneTests.RunBatch`.
4. `Tools/game/ui_stress.sh <round>`; look at `phone_*` (rounded corners, nothing blank, no status text cut) and the seven new pages.

**Main risk:** the stencil Mask on `Screen`. If a page of the phone is blank in the captures, a nested canvas under it does not see the stencil: say so, do not work around it.
**Merge:** `DECISIONS.md` conflicts with every package that adds rows (keep all rows). MapApp.cs with D: no text conflict.

## Asks

- **F:** (1) `<Keyboard>/v` as a second binding of PhoneFocus (hold), and the key in the controls list: a laptop player has no other way to hold the phone up (03-12). (2) In `UiStressTest.Collect`,
  clip by an enabled `Mask` like by a `RectMask2D`: the phone's screen is one now.
- **C:** (1) 03-6: use `map.SetDestination("station")` for the station port. `SetDestinationPoint` more than 25 m from every street now says "No walking route" instead of a false one.
  (2) `MapApp.PlayerPose` gives the position on the town map in the rail scenes, too, and is false at Higashi-Iwatsuki and in a train beyond the picture. (3) Reservations through `GameState.Skipped`.
- **A:** nothing to do. `RailTravel.Go` on fr/a skips the time before the capture, which is what the phone needs: keep that order. The map's train uses your speed profile (the formula of
  `RailLayout.CruiseTop`, written out in `MapLocation.Travelled` because it is not on my branch): change both together.
- **D:** the station's route point is (-56.5, -63.5) as agreed. The taxi's kerb spots for it are the same as before (91 m away, search radius 120 m). `PlaceNameNear` now knows the station.
  `IwBusTimetable.TerminusEn` and `Boardable` are there for your texts.
- **I:** if the hoarding of P1's south leg or the station road changes, tell the integrator to run batch 1.

## For the tester

- Station and back: destination "Iwatsuki Station" at P0, follow the line round the hoarding; in the station, in the train and at Higashi-Iwatsuki open the map; come back, the old destination is routed again.
- Phone in the hand: turn round slowly (labels upright, none flickers), run and turn (no wedge at the screen's edge), arrow keys instead of the wheel.
- Messages in the hand with an open question: up to read, down to the replies, past the last one to Back. Wait an hour on a bench: the messages come one by one.
- Sukima: wheel past the last clip. Bus stop as destination at 18:00 and after 18:30, and on a Saturday.

## Lines for the tracking files

- HANDOVER: "Map: `MapLocation` turns every scene into a town position; use `MapApp.PlayerPose`, never the scene's x / z. Place content runs only where `GameScenes.IsTown`. `places.json` and `walkgraph.json`
  are generated: change `build_map.py`. A TMP text with ellipsis in a box lower than one line (1.21 x size) shows nothing."
- HANDOVER traps: "The phone's screen is a stencil Mask: a new list inside takes `RectMask2D` with `PhoneStyle.MaskSlop`, a full-screen view must not be clipped straight (the phone leans)."
- HUMAN_TODO: none. 'Home' stays on the map (03-19 open).
- CREDITS: none (own icon, map pictures unchanged).
