# Stage SC2: the phone app

Dec 20, 2026 · BUILD_PROMPT section 7. Commit 32e0ba69 (App helper), fixes in this stage's SC4 commit.

## What was built

- `ShareApp` (Noriba, fourth dock icon, lettermark N since the merge of the English phone, SC-13; first built as のりば / の, key 4 through `PhoneController.OpenAppAt(3)`): Unavailable (no service in the scene), Sign-up (age tap, 6-question rules quiz one per screen, result with the wrong numbers and Retry; option "Scooter rental rules quiz": Ask / Skip), Ports (distance, free scooters, free slots, battery bars), Port (scooters with battery, Reserve / Cancel, Route, Rent within 6 m), Ride (minutes, fare, battery, mode, nearest free slot, Temporary stop / Resume, End ride when parked in a free slot), Return (photo, then the receipt), Receipts (last 5).
- `MapApp.SetDestinationPoint(Vector2, label)`; `PhoneUiBuilder` dock of four; `GameAssembler.Phone.cs` builds four apps.
- `PhoneTests.CheckShareApp` (17 checks).

## Gate SC2

| Check | Result |
|---|---|
| `PhoneTests.RunBatch` | 66 PASS, 0 FAIL |
| `MenuTests.RunBatch` (rebind rows App4, RideMode; option row) | 57 PASS, 0 FAIL |
| `Tools/game/ui_stress.sh sc1` (74 pages incl. 9 new のりば pages, 9 resolutions) | `FTF-UI total: 0 issues` (report `Captures/ui_stress/sc1/`) |

The first stress round found a real bug: on the Ports page the info line was cut after the distance and the battery bars did not show at all (the rows were 20 units high and the fallback font's line for "·" did not fit). Rows are now 24 high, the separators single-spaced, the row text 16 units; the ride page puts the nearest port's name on its own line.
