# Package D result: taxi, bus and car rides

Branch `fr/d`, on top of `fr/seam`. Decisions FR-40 to FR-49. Every commit compiled 12 x ok and passed `check_secrets.py`. **No Unity suite has been run** (not allowed here): the checks
named below compile, and the pure logic behind the ones marked (offline) ran for real in a dotnet harness on the committed lane graph and places.

## Findings

| Finding | State | How | Check |
|---|---|---|---|
| 05-12 | done | Test first: 8 starts x 6 targets on the real graph. Old rule 17 of 43 pairs without a ride, new rule 0 (2 answer "It's close enough to walk"). | TransitGameTests "reach: ..." (offline) |
| 05-2 | done | The pick-up is chosen for the place asked for; the eastbound corridor counts too; the list shows only places the taxi can drive to (FR-40). | "reach", "ride: corridor call: ...", "ride: every row of the list has a route" (offline: reach) |
| 05-3 | done | Spawn from 25 m, out of view, every candidate tried, impossible calls refused at once. Needs the `RequestRide` commit, see Asks E. | "reach", "corridor call ... comes, spawned out of view" |
| 05-4 | done | 1-2 min wait, minutes on the button, green pin and walking route on the map, the button calls it off, toasts for coming / here / left / cancelled (FR-41). | "ride: Call(null) ...", "on its way", "called off"; PhoneTests "map taxi: ..." |
| 05-5, 05-V1 | done | One rule `TaxiDirector.Offers` for button and list; the station switch looks for the real scene; a paid ride to the station ends inside it, +2 min (FR-42). Does not depend on the old route point. | "options: ..." (3), assembler check "the taxi drives to the station", PhoneTests "map taxi: the button is there for ..." |
| 05-6 | partly | Step 1: leaves 90 s after the player left its door (longer when the walk is longer), at any distance. Step 2 (cars pass a standing taxi) is in the shared sim: not done, Asks E. | "ride: it waits as long as the player is by its door ..." |
| 05-9 | done | Taxi, pick-up fee and bus receipts use `IwCalendar.DayIndex`. | "ride: paid at 00:30 ..." |
| 05-10, 01-13 | done | `TransitCommon` is the one fade, scripted mode, escape rule and put-down for car, taxi and bus; the car now also ends on a load (FR-45). | "ride: a get-in fade gives back ..."; CarRideTests "a stuck car ...", "a load during a ride's fade ..." |
| 05-13 (a) | done | Timetable plates at the four poles are readable, English transcript (FR-48). | "transit: every bus-stop pole has a readable timetable" (assembler), TransitGameTests plate checks |
| 13-8 (3) | done | "This bus ends here" (no key) at a bus at its last pole. | TransitGameTests bus ride block |
| 13-9 (a) | done | Bus takes yen from the IC card or coins, never keeps anyone, toast with what is left; taxi and scooter unchanged (FR-44). | "bus: the fare comes off ...", "bus: the player is told ..." (offline) |
| 13-12 | done | "Stop here" waits for the next good spot and says so; not offered too near the destination (FR-43). | "ride: Stop here ..." |
| 11-10 | done | Bus one-shots 0.5, chime 0.35, taxi door 0 dB, relay -8, fan -14 (FR-47). From clip loudness, not from a render. | "sound: taxi door 0 dB ...", IwTransitTests "bus sounds: ..." |
| 11-11 (my part) | done | `TransitAudio.Run`: loops start from silence and fade out over about 70 ms. | "sound: a loop starts from silence ..." |
| 11-15 (my part) | done | Taxi and car loops on Ambience > Positional (FR-49). | "sound: the ride loops go to ..." |

## The bus hour, 17:58 to 18:18 (gone through in the code)

- Only one bus is left for a new game: **18:17 from the museum stop** (300, 2), 390 m or about 4.5 minutes on foot from where a new game starts (570 m from home), then one minute to
  Honcho 3-chome (18:18), the last stop in town. The other direction ended at 17:45. Honcho 3-chome at 18:18 is set-down only.
- **It did not come for a player who waited for it.** The bus can start on only 77 m of road before the stop, and had to be more than 60 m away and out of view: whoever stood at the pole looking
  up the road, or at the museum's front, never got it. Fixed (FR-46): tried for earlier, then nearer but unseen, at the very end in view at the far end of the road. Check: IwTransitTests
  "schedule: the 18:17 comes for a player waiting ..." (two places).
- Then: it stands, kneels, both doors open, "Get on", "Tap card" (with a card), ride, "Get off", fare toast, put down on the pavement, autosave. It waits at its last pole until the player is off.
- A player who does not know the stop: the map lists both stops with "Next bus 18:17 to ...", and now the plates can be read. Nothing in the game points to the bus unasked (story or message
  content is not in this package). The map still names the bus at Honcho 3-chome, where nobody can get on: Asks J.

## Batches for the integrator, in this order

1. `Iwatsuki.EditorTools.IwWorldBuilder.PatchTransitBatch` (new `IwBusSystem` fields and gains; the scenes hold the old 1.0 gains). No re-bake.
2. `Game.EditorTools.GameAssembler.AssembleAllBatch` (station switch, timetable plates, taxi and sound defaults).
3. `Game.EditorTools.TransitGameTests.RunBatch`, `Game.EditorTools.CarRideTests.RunBatch`, `Iwatsuki.EditorTools.IwTransitTests.RunBatch`, `Iwatsuki.EditorTools.IwTrafficTests.RunBatch`,
   `Game.EditorTools.PhoneTests.RunBatch`, `Game.EditorTools.UiStressTest.RunBatch` (the taxi button is 212 wide while a taxi comes).

## Asks

- **E** (IwTrafficSystem / IwTrafficSim): commit `d77a55aa` "ASK E: ..." changes `RequestRide` only: `dMin = req.spawnMin > 0 ? req.spawnMin : RideSpawnMin` (a request may now go below 50 m; the
  bus still sets 60, the car lift sets nothing), step 5 m instead of 20 m for a strict request, and one route plan per lane (metres = plan - way along the lane) so that
  the finer search plans no more routes than before. Please keep it when merging. Optional, 05-6 step 2: let cars pass a pinned vehicle standing at a kerb stop, with the full oncoming check.
- **A** (rail): `TaxiDirector.EnterStation` copies what `StationEdge` does (`townTime`, +2 min, spawn `fromtown`). If that rule changes, change it there too. A RailSmoke play check "taxi to the
  station ends on the plaza" would be the only real test of the load.
- **B** (IC card): `TransitMath.TakeBusFare` writes `IcCard.Rail.icBalance` / `cash` directly because `IcCard.Raise` is private and `Changed` has no listener. If B adds one, make `Raise` internal
  and call it there.
- **C**: BikeAudio / ShareAudio can use `TransitAudio.Run` and `TransitAudio.LoopGroup` for 11-11 / 11-15.
- **J** (MapApp, places.json): station route point (-56.5, -63.5); the strip at `bus_honcho3` should name only buses one can get on (dir 0 ends there; the pole to get on at is (143.7, -20.7));
  optional: the card's distance while the green taxi route is shown is still the destination's.

## What a tester should look at

1. New game, walk to the museum stop, read the plate, wait at the pole looking up the road: bus by 18:17, ride, fare toast. Again from the museum's front.
2. Map: call a taxi from home to the museum, from the museum to home, to the station; follow the green pin; call one off; walk away from one.
3. In the taxi: "Stop here" several times, also near the end; pay; save and load while one is on its way.
4. Pause and load during a get-in fade of the car, the taxi and the bus.
5. By ear: taxi door, relay, fan, bus chime; engine start and stop of taxi and car; the ambience slider now moves the cabin loops.

## Lines for the tracking files

- HANDOVER "Phase TX" traps, replace the line on the eastbound corridor: "**The eastbound corridor is a car trap** (TL-31): a full-size ride starts there only with `ownerRemoves`. Called taxis use
  it on purpose, it is the only way to the places in the east (FR-40); a taxi left there is taken away out of view."
- HANDOVER "Phase TX" open items: remove the one about the station destination (done, FR-42). Traps, add: "**The bus starts on only 77 m of road** before the museum stop; a player there sees
  all of it (FR-46)."
- HUMAN_TODO H44: taxi wait is 1-2 minutes, the map shows the pick-up, Station works, the bus takes real money. H45: levels changed (FR-47).
- AUDIO_LOG: no render was made for FR-47 / FR-49. A transit and a car ride render are due after the merge.

## Not run

All Unity suites and batches, every render and capture, the load into the station scene, the look of the green pin and of the plate in the inspect view.
