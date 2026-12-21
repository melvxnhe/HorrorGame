# 03 Phone: Kotozute, Sukima, Michishirube, Noriba

Findings: `03_phone.json` (0 blocker, 4 major, 13 minor, 2 ideas).

## Read completely
All of `Assets/Game/Runtime/Phone/`, `Runtime/Share/` (app, system, model, content), the five content files and `place_triggers.json`, `GameAssembler.Phone.cs`, `GameAssembler.Rail.cs`, `PhoneTests.cs`, `PhoneImportRules.cs`, `build_map.py`, game root, input, clock, state and save data, `RailTravel`, `StationEdge`. In part: `GamePlayer`, `BenchWait`, `TaxiDirector`, `UiStressTest`, `ShareTests`, the handover phases C, TL, SC, TX, R and their decisions.

## Calculated
- A* as in `WalkGraph.cs` for all pairs of 5 spawns, 9 places and 4 ports: every pair has a route. Against a flood fill of the real walkable ground the routes are sensible; the larger detours (crossing to cafe 454 m, straight 349 m) are cuts through gardens the map rightly ignores. Bad targets: port C (03-1), the station (03-4), the station port (03-6).
- Every phone text box in the evening scene against the line height of its font: exactly 7 are too low (03-2).

## Not checked, and why
- Nothing ran in Unity: real garbage per frame, canvas rebuild cost and the lean clipping (03-16) are read from code only.
- Pictures: the 1080p phone pages of `tx2`, the feed page of `r8`, and the Noriba pages only as small cells of the `sc4` contact sheet. The next-bus strip has no capture at all.
- `Tools/game/clips/` and `PhoneClipRender.cs`: header only (never used for the shipped feed).
- Gamepad: bindings and code paths, no device.

## Latent, no player sees it today
- A reply is sent to `choiceMsg` as it is when typing ends (`MessengerApp.cs:234`). If a second question arrives, or the first expires, while the reply is being typed, it is lost or goes to the wrong message. No thread has two questions yet: store the message with the choice.
- `nearPlace` clips lose their new position on the next raise (`FeedApp.RefreshVisible`). No clip uses it.
- A route to a port (`SetDestinationPoint`) is not saved, so it is gone after loading or a scene change.

## Good, leave alone
The way out of every phone state (Tab, Escape, Q, sprint, pause, seat changes), the pause and resume handling, expiry that starts only when the question was seen, the unread count, the save round trip in the middle of a conversation, the nested canvases per app, and the stranded-rental handling.

## Missing tests
1. Every port and routable place reachable on foot from the spawn (flood fill or capsule path); ports within 25 m of the walk graph.
2. Phone in a rail scene: no town position, no place trigger, no discovery.
3. Thread order after a delivery and after a reply; no typing dots for a cancelled message.
4. Non-empty text with zero drawn characters = fail (03-15).
5. App switch with the picker open; in-hand scrolling with an open question.
6. A UI page for the next-bus strip on a weekday afternoon.
7. A clock skip with a pending message, a reservation and a running rental.
