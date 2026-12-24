# Ledger of the full pass (phase FR)

Written by `Tools/fr_ledger.py` from `findings/`, `verify/`, `packages/` and `ledger_notes.json`. Do not edit by hand.

| Id | Sev | Verdict | Same as | What | Package | State / reason |
|---|---|---|---|---|---|---|
| 01-1 | 2 | confirmed |  | Loading a save or returning to the title during the train's 14 s pull-out is hijacked by the ride | A | A: done |
| 01-2 | 2 | confirmed | 11-4 | Doors, drawers, light switches, the locked rattle, pickups and inspecting are completely silent | G | G: done; G: done |
| 01-3 | 2 | confirmed |  | A hinged door that opens toward the player stops after a few degrees, claims to be open, and never continues | G | G: done |
| 01-4 | 2 | question | 13-2 | The night and day town (and the closed night cafe) cannot be reached in the game, and the light never follows the clock | A, G | A: done (rail, taxi and town loads); G: done in code; the load across scenes has not been run (G-C1) |
| 01-5 | 3 | confirmed |  | The bike refuses to be mounted without a word while the prompt says 'Ride'; the scooter gives the wrong reason | C | C: done |
| 01-6 | 3 | confirmed |  | Sprinting down the station stairs loses footsteps, head bob and sprint FOV, more so at high frame rates | G | G: done |
| 01-7 | 3 | confirmed | 14-5 | After midnight the save header, loading card and receipts show the wrong date | G | G: done; G: done |
| 01-8 | 4 | question | 13-17 | The pockets hold 6 items, 7 exist, and nothing can ever be put down | G | G: done (option 1); G: done (option 1) |
| 01-9 | 3 | confirmed | 13-14 | Loading a save while sitting on a platform bench leaves the player stuck in the sitting state | A | A: done; A: done (same as 01-9) |
| 01-10 | 3 | confirmed |  | Nothing tells the player that the bike and the scooters need a held key | G | G: done |
| 01-11 | 3 | confirmed |  | Losing window focus during a loading card or a fade is forgotten; the game then runs unattended | F | F: done: play that starts without window focus pauses after the load, a fade or a ride; not after Resume, not in tool runs |
| 01-12 | 3 | confirmed |  | A save that cannot be read, or comes from a newer version, is shown as 'Empty' and overwritten without a question | G | G: done for the manual slots (autosaves: G-C2) |
| 01-13 | 3 | confirmed |  | Taxi and bus end any Scripted mode, also one they did not start | D | D: done |
| 01-14 | 3 | needs_unity |  | The timed autosave does all its work in one frame (extra camera render, GPU read-back, PNG, two save files) | G | G: done in code; the hitch itself is not measured |
| 01-15 | 3 | confirmed |  | Fail-safe for black screens: one exception during a save or a load leaves the game black and locked | G | G: done |
| 02-1 | 1 | confirmed | 14-1 | The shipped builds contain CC BY recordings without any credit, and the in-game credits page points to a file that is not there. | F | done: F (credits page, texts file) and 14-1 |
| 02-2 | 2 | confirmed |  | The six station and carriage scenes were not rebuilt after the scooter phase: their phone has three apps, not four, and their options lack three rows. | H | H: partly: scenes made by an older GameAssembler, menu or phone code are refused, older train, station and world generator code is not noticed (H-C1) |
| 02-3 | 2 | confirmed |  | When a menu page is opened again, two rows are highlighted at the same time. | F | F: done |
| 02-4 | 2 | confirmed |  | The mouse wheel barely scrolls long option pages while the pointer rests on the list. | F | F: done |
| 02-5 | 2 | confirmed |  | The options 'Speaker names' and 'Sound captions' do nothing. | F | F: done |
| 02-6 | 2 | confirmed |  | Prompts always show keyboard and mouse keys, also when the player uses a gamepad, and no page lists the pad buttons. | G | G: done |
| 02-7 | 2 | confirmed |  | Changing the resolution needs a confirmation for every single step through the list. | F | F: done: applied 1 s after the last step or on leaving, asked once, reverts by itself; the file is written only once the mode is kept |
| 02-8 | 3 | confirmed |  | Every player is asked at first launch to allow the microphone, but nothing in the game uses it. | F | F: done: no microphone question, row or recording while MicInUse is false |
| 02-9 | 4 | confirmed_changed |  | 'Reduce screen effects' does not cover the death effect, although the photosensitivity notice says it turns the flicker off. | F | F: done (text only; the death effect itself is openly left to the story work, FR-67) |
| 02-10 | 3 | confirmed |  | A key can be given to two actions that work at the same time, because conflicts are checked only inside one key group. | F | F: done |
| 02-11 | 3 | confirmed |  | Once 'Phone focus' is moved off the right mouse button it cannot be set back to it, and the notice shows internal names. | F | F: done |
| 02-12 | 3 | confirmed |  | 'Reset to defaults' on the Display page changes the screen mode without the Keep / Revert box and leaves the page half updated. | F | F: done |
| 02-13 | 3 | needs_unity |  | 'Windowed' with the resolution 'Native' opens a window as large as the whole desktop. | F | F: done in code: the maths is right, not seen on a real desktop |
| 02-14 | 3 | confirmed |  | Train announcements ignore the subtitle box for the Japanese line, and long ones overlap at 'Extra large'. | B | B: done |
| 02-15 | 3 | confirmed_changed |  | Some control options work on foot but not while riding. | G | G: done for walking, car seats and held ride look (BikeRider and CarRideDirector are on package X's list) |
| 02-16 | 3 | confirmed |  | Nothing on the Load page tells a mouse player how to delete a save. | F | F: done |
| 02-17 | 3 | needs_unity |  | There is no picture of the real main menu over the town, only over a flat grey test background. |  | round 2: capture of the real menu after the scenes are rebuilt |
| 02-18 | 4 | question |  | The menu still looks like a prototype in three places. | F | F: done |
| 02-19 | 4 | confirmed |  | The gamepad has no settings of its own. | F | F: done with package X's line in GameInput.LookDegrees |
| 03-1 | 2 | confirmed |  | Scooter port C stands behind the invisible world boundary and cannot be reached | C | C: done: port C 12 m from the walk graph; assembler and ShareTests check it |
| 03-2 | 2 | confirmed |  | Like, comment and share counts in Sukima and the key digits 1-4 under the dock are never drawn | J | J: done (needs the re-assembly): boxes 22 high against a line of 18.2 |
| 03-3 | 2 | confirmed |  | In the station and carriage scenes the map shows the player in the middle of the town with false routes | J | J: done. Checked with the real MapLocation and walk graph: dot, bearing and railway are right, no route outside the town, the destination comes back. On the station plaza (arrival point) the dot lies up to 30 m below the picture's edge, on ground of the same colour: looks fine in a mock-up |
| 03-4 | 2 | confirmed |  | The map says 'No walking route: road works' for Iwatsuki Station, but the station is open and is reached on foot | J | J: done: 118 m from P0, 369 m from the station edge to the cafe, way free in the merged layout too (13 tests OK, package I's detour board is 2.3 m off the line); rebuilt data in the main tree identical to the committed one |
| 03-5 | 3 | confirmed |  | Place triggers and discovered places fire in the rail scenes with station coordinates | J | J: done |
| 03-6 | 3 | confirmed |  | Noriba 'Route' to the station port gives a 300 m walk to the hoarding and never arrives | C | C: done: in the merged tree the place 'station' is routable, so Route on the row gives a walking route |
| 03-7 | 3 | confirmed |  | The thread list is not sorted by the newest message | J | J: done |
| 03-8 | 3 | confirmed |  | Typing dots appear for a message that will be cancelled | J | J: done |
| 03-9 | 3 | question |  | Time skips do not move messages, reservations or the scooter meter | A, J | A: done (bench, taxi, train back); J: partly: messages follow the skipped time in the right order, but see J-C1 for a skip that ends in a scene change |
| 03-10 | 3 | confirmed |  | Phone in hand: an open question blocks scrolling and the way back to the list | J | J: done |
| 03-11 | 3 | confirmed |  | The destination picker stays open in hand, where it cannot be used | J | J: done |
| 03-12 | 3 | confirmed_changed |  | Without a mouse the phone is only half usable since the in-hand default | J | J: done in the merged tree except on the bike (J-C2): package F bound V to 'hold the phone up', so Tab, arrows, Enter and V + arrows reach everything. The rest J left open does not matter any more |
| 03-13 | 3 | confirmed |  | Next-bus strip: Japanese destinations and 14-unit text | J | J: done: 245 of 372 units at 16, one direction |
| 03-14 | 3 | question |  | Map labels are Japanese, tiny and turn upside down in hand | J | J: done (option a): the longest label is 209 units, names fit their card |
| 03-15 | 3 | confirmed |  | The UI stress test skips exactly those texts that TextMesh Pro has dropped | F | F: done (stress-test kind 'vanished') |
| 03-16 | 3 | needs_unity |  | The phone screen is clipped straight while the phone leans | J | J: done in code (needs the re-assembly and the lean captures) |
| 03-17 | 3 | confirmed |  | Both map pictures are loaded uncompressed although a scene uses one | J | J: done (needs the re-assembly) |
| 03-18 | 4 | question |  | Sukima: what is missing for a believable video feed | J | J: done (option a): the longest handle with its time is 196 of 322 units |
| 03-19 | 4 | question |  | 'Home' on the map leads to an empty lot |  | question for Melvin (HUMAN_TODO Q3), stays as it is until then |
| 03-V1 | 3 | confirmed |  | Every phone text and icon under a stencil Mask gets a stencil material variant; check that the RectMask2D of the nested lists still clips. | J | J: done in code, as 03-16; ph_screen.png imports with border 48 like its neighbours |
| 04-1 | 2 | confirmed |  | Getting off in a port slot whose left neighbour is occupied puts the player on top of that scooter, 1.05 m above the ground. | C | C: done |
| 04-2 | 2 | confirmed |  | After renting, the throttle does nothing: scooters dock nose-in and the front probe sees the port rail, and nothing says that you must back out with S. | C | C: done |
| 04-3 | 2 | confirmed | 04-1 | Getting off next to a low wall, fence, planter or parked bicycle can put the player on top of it, and from there into a closed yard. | C | C: done; C: done |
| 04-4 | 2 | confirmed |  | The port signs do not work: the text is mirrored for the arriving player, the post runs through the plate, and the letters shine through walls and in the dark. | C | C: done in code, atlas looked at (readable, all 3 ports and 8 numbers present); look in the scene not judged |
| 04-5 | 2 | confirmed |  | Parking a rental in a slot snaps the view and the scooter round by up to 40 degrees in a single frame. | C | C: done |
| 04-6 | 3 | confirmed |  | Holding W against a wall or car makes the vehicle creep forward into it, and rolling back has no check behind the rear wheel. | C | C: done |
| 04-7 | 3 | confirmed |  | The mouse-steering option depends on the frame rate and lets go of the bar as soon as the mouse stops. | C | C: done |
| 04-8 | 3 | confirmed |  | Kerb jolt, basket rattle and the scooter's slow-down on kerbs depend on frame rate and vanish at high fps or low speed. | C | C: done: rerun with the real RideKerb at 30/60/144 fps with 20 % frame-time jitter, 40 phases each: a 0.15 m kerb counts once up at 0.6-5.8 m/s and once down from 1.5 m/s on; ramps of 8-16 deg give at most one extra landing jolt, and only at 8.3 m/s |
| 04-9 | 3 | confirmed |  | Loading a save charges every docked scooter by the whole play time. | C | C: done |
| 04-10 | 3 | confirmed |  | The scooter's handlebar always swings fully, no matter how little you steer. | C | C: done |
| 04-11 | 3 | question |  | Turning is much sharper and quicker than on a real bicycle: up to 0.6 g and 76-87 degrees per second with one key tap. | C | C: done: rerun with the real RideMath: a 0.1-3 s steer tap at 1-5.8 m/s gives the same heading (within 0.2 deg) and at most 0.15 m difference to the side at 30, 60 and 144 fps; sideways force never above 3.3 m/s2 |
| 04-12 | 3 | confirmed |  | Pushing a broken bike: it can be let go behind a fence, and it is dragged along when you board a taxi, bus or car. | C | C: done (the car / taxi / bus case has no check, traced by reading) |
| 04-13 | 3 | confirmed |  | Getting off a rental away from a port never says that the meter keeps running, and riding never shows its keys. | C | C: done |
| 04-14 | 3 | confirmed_changed |  | Locked scooters show a key prompt for something you cannot do: 'E  Sign up in Noriba first', 'E  In use'. | C, G | C: done; G: done |
| 04-15 | 3 | question | 03-9 | Receipts can contradict themselves: the clock times jump with skipped time, the minutes and the fare do not. | C | C: done |
| 04-16 | 3 | confirmed |  | Bell and horn can be hammered without pause, and three small touches of the bike plan were never built. | C | C: done (the foot-down sound has no check) |
| 04-17 | 3 | confirmed |  | No capture shows anyone riding, so hands, legs, lamp glow and camera on the move were never looked at in the engine. | C, S | C: partly: shot files only, riding views need a play-mode capture |
| 04-18 | 4 | question |  | Idea: show where your bike and your rental stand on the map. |  | idea, offered |
| 04-19 | 4 | question |  | Idea: reserving a scooter has no purpose, because nobody else ever takes one. |  | idea, offered |
| 04-20 | 4 | question |  | Idea: one-key back out and turn round for tight lanes. |  | idea, offered |
| 04-V1 | 3 | confirmed |  | After the decision on port C's place (03-1); together with the new captures of 04-4. | C | C: done as shot files, not captured yet |
| 05-1 | 2 | question | 13-1 | The community bus can never be ridden, or even seen, in the shipped game: every new game starts after the last bus and the next service is about 61 real hours away. |  | done with 13-1 |
| 05-2 | 2 | confirmed |  | The taxi only works westwards: no called taxi can ever take the player to the museum, almost none to the café, and from home every destination says 'No route there'. | D | D: done: rerun on the merged lane graph and places: every pair of places has a ride or 'close enough to walk'; from 126 places along the roads 'No taxi available' only 2 times for the museum and 9 times for the museum bus stop |
| 05-3 | 2 | confirmed |  | A taxi called from the museum, the bell tower or the east road never comes: after 3-8 minutes the game says 'No taxi available', every time. | D | D: done: 184 simulated calls with traffic and a view that never moves: 168 started, nearest 26 m, none in view, all 168 reached the pick-up (median 17 s, longest 91 s); 16 found no hidden place in a minute of standing still and say 'No taxi available' |
| 05-4 | 2 | confirmed_changed |  | A called taxi takes 3-8 real minutes with no waiting time shown, stops up to 86 m away with nothing marking the spot, and leaves without a word. | D | D: done, except D-C3 |
| 05-5 | 2 | confirmed_changed |  | The map offers 'Call a taxi' for Iwatsuki Station and the bell tower, but the taxi then has neither of them in its list; the station switch looks for a scene file that do | D | D: done |
| 05-6 | 3 | confirmed_changed |  | All cars stop behind a waiting taxi and never pass it, so R122 westbound jams for as long as the taxi stands there. | D | D: partly: leaves after 90 s; cars still do not pass a standing taxi (said openly by D and E), see D-C1 |
| 05-7 | 3 | question | 13-9 | Taxi and bus take no money while the train does: 'Tap card' on the bus beeps with the same IC card but its balance never changes. | B, D | B: partly: the yen format helper only, as planned; who really takes money is a question for the human; D: done (option a): card short, card and coins short, nothing at all all let the player off |
| 05-8 | 3 | question |  | The taxi meter never moves: every possible ride in the town is shorter than the start distance, so the fare is always 500 yen hailed or 1,000 yen called. |  | kept: real tariff (recommended option) |
| 05-9 | 3 | confirmed | 14-5 | After midnight the taxi receipt prints yesterday's date, while the bus calendar already counts the new day. | D, G | D: done; G: done; G: done |
| 05-10 | 3 | confirmed |  | The lift and the taxi / bus use two copies of the same get-in / get-out code, and each copy lacks fixes the other one has. | D | D: done |
| 05-11 | 3 | question |  | Question for Melvin: no player action starts a car lift, both lifts are disabled placeholders; which events should start one, or should the lift stay out of the game for  |  | story: left to Melvin |
| 05-12 | 3 | confirmed |  | No test asks whether a taxi can actually be used: the station check always passes, and nothing covers reach, spawn places or pick-up distance per place. | D | D: done |
| 05-13 | 4 | question |  | Let the player read the timetable on the bus poles: it is the only thing the stops offer in the evening, and it is too dark to read. | D | D: done (option a) |
| 05-V1 | 3 | confirmed |  | New. Solved by the same line as 05-5. | D | D: done; the load into the station needs Unity |
| 06-1 | 2 | confirmed |  | On every departure board in both stations the destination is printed over the last digit of the departure time, so the time cannot be read | B | B: done |
| 06-2 | 2 | confirmed |  | All station lamps, LED ceiling panels, lit windows and gate / machine screens are dark: their emission is switched off in the material files | B | B: done in code; needs the station rebuild and bake |
| 06-3 | 2 | confirmed_changed |  | The ride shows the same 128 m of scenery 24 times, with the same level crossing every 5.8 seconds | A | A: done in code and pictures; the carriage scenes need RebuildTilesBatch or a full train build |
| 06-4 | 2 | confirmed | 03-3 | In the stations and in the carriage the phone map shows the player at a wrong place in the middle of town and plans routes from there | J | J: done, as 03-3; J: done. Checked with the real MapLocation and walk graph: dot, bearing and railway are right, no route outside the town, the destination comes back. On the station plaza (arrival point) the dot lies up to 30 m below the picture's edge, on ground of the same colour: looks fine in a mock-up |
| 06-5 | 2 | confirmed |  | A player who stays seated until the train arrives stands up as a crouching figure and walks on at 0.9 m/s until C is pressed | A | A: done |
| 06-6 | 3 | confirmed | 03-5 | Place triggers and 'discovered' places of the town fire inside the station scenes | J | J: done, as 03-5; J: done |
| 06-7 | 3 | confirmed |  | After 'Wait for the next train' the arrival chime and announcement can be missing | A | A: done |
| 06-8 | 3 | confirmed_changed |  | At 東岩槻 the bench skip stops at a train in the wrong direction in 40 % of cases | A | A: done |
| 06-9 | 3 | confirmed |  | A gate shuts again after a paid tap when the player takes a small step back, and the card then counts as inside | B | B: done |
| 06-10 | 3 | confirmed_changed |  | If the scene change at the end of the ride is refused, the player stays in the carriage for good | A | A: done |
| 06-11 | 3 | confirmed |  | The middle handrail of the wide street stairs is not solid; at 岩槻 it stands exactly on the player's straight way in | B | B: done in code; needs the rebuild |
| 06-12 | 3 | confirmed |  | Between the roof and the side walls of all four street stairs there is an open wedge, up to 0.28 m high, through which the sky shows | B | B: done in code; needs the rebuild and bake |
| 06-13 | 3 | confirmed |  | The 岩槻 forecourt is nearly black and has no lit station name, so an arriving player does not see where the entrance is | B | B: done in code; needs the rebuild and bake (no picture of it exists yet) |
| 06-14 | 3 | confirmed_changed |  | Turning back at once after arriving on the 岩槻 forecourt does nothing at the town edge | A | A: done |
| 06-15 | 3 | confirmed_changed |  | Platforms are as bright at night as in the evening, or brighter | B | B: done in code; needs the rebuild and bake |
| 06-16 | 3 | confirmed |  | No test uses a gate, a door, the bench skip, a seat or a board the way a player does | A, B | A: done as code (smoke part); the smoke run itself has not been run; B: done as code (edit-mode part); RailTests not run in the editor yet |
| 06-17 | 4 | confirmed_changed |  | Nothing tells the player that the wait can be skipped | A | A: done |
| 07-1 | 2 | confirmed |  | New Game starts the player in the middle of the westbound lane of Route 122; cars stop and honk within half a minute | E, I | I: done (Player in the built evening scene is on the pavement, 3.07 m from the nearest driving line; check gap in I-C3) |
| 07-2 | 2 | confirmed |  | All westbound traffic ends as a standing queue at the closed level crossing; whoever looks at it collects the whole town's cars there (TL-31 only fixed this out of sight) | E | E: done |
| 07-3 | 2 | confirmed |  | Cars at the closed crossing vanish in plain view: the 'hidden' test is one single ray, and a pole or sign in front of it is enough | E | E: partly: the pole and boundary cases are fixed, but standing cars still go after a glance (E-C1) and see-through fences count as hiding (E-C2) |
| 07-4 | 2 | confirmed |  | No normal-size car, minivan or taxi ever drives east on Route 122 or Prefectural Road 2 | E | E: done |
| 07-5 | 2 | question | 13-2 | The town's clock and its light drift apart for good: traffic, headlights, cicadas and trains follow the clock, the light, the sky and the café do not | A, G | A: done (rail, taxi and town loads); G: done in code; the load across scenes has not been run (G-C1) |
| 07-6 | 3 | confirmed |  | At both signal junctions the stop lines are painted on the wrong half of the road | I | I: done (all 7 stop lines at P1 and P7 on the arriving half, looked at; validate_layout.py fails with 14 errors on the old layout and passes on the new one) |
| 07-7 | 3 | confirmed |  | Three of the ten place beats sit in houses behind the street; the shutter can never be heard from any street | E | E: done |
| 07-8 | 3 | confirmed |  | The street is empty after New Game and after a load, and the main menu picture never has a car | E | E: done |
| 07-9 | 3 | confirmed |  | Place beats block themselves: an entry during a pause is used up, and the same kind of beat can never play twice in a row, however long ago it was | E | E: done |
| 07-10 | 3 | question |  | After 23:30 only two of the ten beats can play, and nine of ten have a single recording |  | after the crickets of 11-16, offered |
| 07-11 | 3 | confirmed |  | One car that wants to turn right into the narrow lane_a holds up all eastbound traffic for up to two minutes | E | E: done |
| 07-12 | 3 | confirmed |  | Cars twitch by up to 5 degrees when they come out of a turn | E | E: done |
| 07-13 | 3 | confirmed |  | No test runs the real spawn and removal code with a viewer, and the busy-town test removes waiting cars at once | E | E: done (the soak misses the two cases in E-C1 and E-C2) |
| 07-14 | 4 | question |  | The rail road and lane_a are empty about three quarters of the time |  | measured again after 07-2 |
| 07-15 | 4 | question |  | The temple bell and the 17:00 chime never ring in a normal game |  | done with 13-1 |
| 07-16 | 3 | confirmed |  | The playtest list asks Melvin to stand on the track, but the player cannot get there |  | done: HUMAN_TODO part 1 and TownLife/PLAYTEST.md |
| 11-1 | 1 | confirmed | 14-1 | CC BY cicada recordings ship without any attribution; the credits page says all sounds are our own synthesis and points to a file that no build contains | F, K | K: done (see 14-1); K: done (credits.txt names all 7 CC BY recordings with title, author, source, licence version and 'edited'; same as 11-1) |
| 11-2 | 2 | confirmed |  | Ticket gate alarm is louder than the big jump scare, and the normal gate beep is 17 dB over the evening bed | A | A: done (levels not rendered yet) |
| 11-3 | 2 | confirmed_changed |  | A passing train at the level crossing goes over full scale (up to +2.6 dBTP) and is 18-20 dB over the bed | E | E: done (computed levels; nobody has heard them) |
| 11-4 | 2 | confirmed |  | All doors, sliding doors, drawers, light switches and pickups are silent; the event for the sounds has no listener | G, K | G: done; K: done (clips) |
| 11-5 | 2 | confirmed |  | Inside the cafe the full outdoor bed and street traffic play on, and there is no room tone, fridge or machine sound | E, K | E: partly: the bus is not lowered (E-C3); K: done (clips) |
| 11-6 | 2 | confirmed |  | In the train carriage the rolling noise and the motor come from one point in the middle of the car: on a bench they sit almost completely in one ear | A | A: done (levels not rendered yet) |
| 11-7 | 3 | confirmed |  | The station concourse has no indoor sound: concourse_room and platform_hum are made, credited and wired but never played | A | A: done (levels not rendered yet) |
| 11-8 | 3 | confirmed |  | 40 clips of taxi, bus and station have no import rule: they load and decode on the main thread at first use | K | K: done (57 clips of the four folders match the import rule; 188 sounds, 0 with preload off) |
| 11-9 | 3 | confirmed | 14-13 | 44 own-synthesis clips (bike 12, share 9, transit 23) have no CREDITS.md row | K | K: done (see 14-13); K: done (same as 11-9; gap for future files in K-C2) |
| 11-10 | 3 | confirmed_changed |  | Same action, very different level: taxi door 11 dB quieter than the car door, taxi indicator nearly inaudible, bus doors at R_E+19 | D | D: done from clip loudness, no render |
| 11-11 | 3 | confirmed |  | Train motor sound jumps by 12-14 dB in one frame when the acceleration ends and is cut off just before standstill | A, C, D, E | A: done (platform trains and carriage); C: done (C part); D: done (D part); E: done (trains) |
| 11-12 | 4 | rejected |  | The scooter plays its lock beep on every dismount and again when the rental ends |  | rejected: planned behaviour |
| 11-13 | 3 | confirmed | 07-9 | A place beat is lost when the player enters its zone during the pause between beats | E | E: done |
| 11-14 | 3 | question |  | The phone is silent except for the notification | K, X | K: done (clips); X: done: one sound per raise, lower and press, none twice; silent in the messenger, menus, loads and fades; the three clips exist (peaks -4.5 to -10 dBFS, start and end at zero); the level by ear is a question for the human |
| 11-15 | 4 | confirmed_changed |  | Engine, road, bike, scooter and radio loops keep playing in the PreScare and Death snapshots | C, D | C: done (C part); D: done (D part) |
| 11-16 | 4 | question |  | Night town without insects: add a seeded cricket bed for 19:30 to 04:30 | E, K | E: done (computed; Melvin judges by ear); K: done (clips) |
| 11-17 | 4 | confirmed |  | One committed level table and mix check for the whole game instead of six separate checkers | K | K: partly: table, crossing mix and scene check work (62 lines pass, selftest 3 of 3), but the loudest station sounds have no row (K-C1) |
| 12-1 | 2 | confirmed_changed |  | Twenty town-wide meshes are drawn completely in every view, every shadow cascade and every lamp shadow map | I | I: done in the meshes (28 -> 334 meshes, 1.748 -> 1.751 million vertices, faces of the split meshes identical); the gain in the render census is not measured yet |
| 12-2 | 2 | confirmed |  | The LOD setting is a leftover 0.3 from Unity's 'Very Low' preset, so riders vanish at about 30 m and cars turn into a 20-triangle box at 15 m | H | H: done |
| 12-3 | 2 | confirmed |  | Nothing is culled behind houses: no occlusion data exists, although only about a tenth of what is submitted can be seen | H | H: done (code; occlusion data and the picture comparison need Unity) |
| 12-4 | 2 | confirmed_changed |  | 1,918 small props and plants have no draw distance: weeds and flower pots are drawn, with sun shadows, up to 1000 m and 150 m away | H | H: done (72 of 173 kits on layer 9 in the built prefabs; no signal, crossing part, street lamp, vending machine or stop pole among them) |
| 12-5 | 3 | needs_unity |  | The town uses 424 materials and nearly five material slots per object, and the repeated props can neither be instanced nor batched well |  | decided by the draw-call count of 12-6 |
| 12-6 | 3 | confirmed |  | Rendering cost has never been measured: every stored performance run has 0 draw calls, and the owner's script cannot count them in a release build | H | H: done (needs a build) |
| 12-7 | 3 | confirmed_changed |  | Flat things on the ground cast sun and lamp shadows: road markings, gratings, ground decals and lots | H | H: done (code) |
| 12-8 | 3 | confirmed_changed |  | The graphics options hardly reach the expensive parts: 'Low' saves triangles by only 18 percent, and the costly effects cannot be turned off | F | F: done in code: Low / Medium / High switch and switch back in play, small-prop distances are joined (X). Whether a built player keeps the shader variant for baked lamp shadows on Low can only be seen in the player |
| 12-9 | 3 | confirmed |  | Each of the eight parked rental scooters is 16 to 18 separate moving objects with no simpler version for distance | C | C: done in code; whether the change at 6 m can be seen is not judged |
| 12-10 | 3 | confirmed_changed |  | The 1.24 GB build stores the whole town once per time of day, uncompressed, and nobody has broken the size down | H | H: done (code; needs a build) |
| 12-11 | 4 | confirmed_changed |  | Evening and night use eleven reflection probes with strength zero, which cost texture reads and split batches for no visible effect | H | H: done (code) |
| 12-12 | 4 | question |  | Idea: choose the graphics level on the first start from the graphics card, and show the frame rate in the options |  | idea, offered |
| 12-V1 | 2 | confirmed | 15-1 | Any frame-rate report from the builds of 2026-12-20 measures this defect, not the town. | H | H: done (code; the proof is the second assembly in Unity) |
| 13-1 | 2 | question |  | The community bus can never be ridden in the release build: every new game starts 22 minutes after the last bus, on a Friday, and the clock runs in real time |  | done: FR-1, new game starts at 17:58 (Melvin) |
| 13-2 | 2 | question |  | The night town and the day town, and everything that only happens there, cannot be reached in the release build, and the light never follows the clock | A, G | A: done (rail, taxi and town loads); G: done in code; the load across scenes has not been run (G-C1) |
| 13-3 | 2 | confirmed_changed |  | Sitting on a platform bench, any click in the phone or E in the pockets also starts 'wait for the next train' and jumps the clock | A | A: done |
| 13-4 | 2 | confirmed | 03-3 | In the stations and on the train the phone map treats station coordinates as town coordinates and shows the player somewhere in town | J | J: done, as 03-3; J: done. Checked with the real MapLocation and walk graph: dot, bearing and railway are right, no route outside the town, the destination comes back. On the station plaza (arrival point) the dot lies up to 30 m below the picture's edge, on ground of the same colour: looks fine in a mock-up |
| 13-5 | 2 | confirmed |  | The station and the whole train ride are hidden: the way in is a side gap round a building-site fence, and the phone tells the player there is no way | I, J | I: done, part (3) (board stands at the gap, text upright, arrow points to the gap; does not narrow it); J: done (parts 1 and 2) |
| 13-6 | 2 | confirmed_changed |  | The game never tells a new player a single control or what to do first | F, G | F: done (menu part); G: done |
| 13-7 | 3 | confirmed_changed |  | A player who runs out of money at Higashi-Iwatsuki cannot leave it any more | B | B: done |
| 13-8 | 3 | confirmed_changed |  | At two of the four bus poles the bus stops, opens its doors and does not let the player on, without a word; the map leads exactly to one of them | D, J | D: done (part 3); J: done (parts 1 and 2) |
| 13-9 | 3 | question |  | Three systems treat money in three ways: the train and the Higashi taxi take it, the town taxi, the bus and the scooter only pretend to | B, D | B: partly: the yen format helper only, as planned; who really takes money is a question for the human; D: done (option a): card short, card and coins short, nothing at all all let the player off |
| 13-10 | 3 | confirmed |  | Every on-screen notice stays 2.2 seconds, whatever its length; the station staff's sentences cannot be read in that time | A, G | A: done (RailSpawn part); G: done |
| 13-11 | 3 | confirmed_changed |  | Ride prompts such as 'E  Pay' stay on screen while the phone is in the hand, but E is ignored | G | G: done |
| 13-12 | 3 | confirmed |  | 'Stop here' in the taxi can do nothing and say nothing | D | D: done |
| 13-13 | 3 | confirmed | 05-4 | A called taxi takes 3 to 8 real minutes, shows no time, and is dropped without a word when the player walks away | D | D: done, except D-C3 |
| 13-14 | 3 | confirmed | 01-9 | Loading a save in the same scene while sitting on a bench leaves the player 'seated' at the new place | A | A: done (same as 01-9); A: done |
| 13-15 | 3 | confirmed |  | The timed autosave stores no place: its row in the load list names none, and the loading card then says 'Honcho' even for a save made in a station | G | G: done |
| 13-16 | 3 | confirmed | 03-13 | The English map shows the bus destinations only in Japanese | J | J: done, as 03-13; J: done: 245 of 372 units at 16, one direction |
| 13-17 | 3 | confirmed_changed | 01-8 | The pockets hold six things, seven can already be taken, and nothing can be put away | G | G: done (option 1); G: done (option 1) |
| 13-18 | 3 | confirmed_changed |  | No test plays two systems at once, which is where the bugs above are | S | done: seam rows and smoke runs (built in S, first runs in T) |
| 13-19 | 4 | question |  | Three map destinations have nothing to do there, and home is an empty lot: what is the player meant to find? |  | question for Melvin |
| 13-20 | 4 | question | 13-2 | A way to let time pass | A, G | A: done (rail, taxi and town loads); G: done in code; the load across scenes has not been run (G-C1) |
| 14-1 | 1 | confirmed |  | The delivered game contains CC BY recordings and OFL fonts but names no CC BY author and ships no licence text, and the credits page points to a file that is not there | F, H, K | H: done (all seven OFL files hold the full text in the merged tree); K: done (credits.txt names all 7 CC BY recordings with title, author, source, licence version and 'edited'; same as 11-1) |
| 14-2 | 2 | confirmed |  | 七里 station is romanised 'Shichiri'; the real station is Nanasato, and the kana beside it already says ななさと | B | B: done |
| 14-3 | 2 | confirmed |  | The café's rota, wall calendar, newspaper and festival poster use the weekdays of August 2026; the game is set on Friday 15 August 2025 | I | I: done (rota, newspaper, festival, calendar and transcripts agree with August 2025) |
| 14-4 | 2 | confirmed_changed |  | Developer notes '(placeholder)' and '[placeholder: team names]' are shown to the player | G | G: done |
| 14-5 | 3 | confirmed | 01-7 | After midnight the save line, load page, loading card and taxi or bus receipt show the new time with the old date | G | G: done; G: done |
| 14-6 | 3 | confirmed_changed |  | The allergy table in the café is cut off, overprinted and wrong (toast without wheat, pudding without milk) | I | I: done (readable, no overlap) |
| 14-7 | 3 | confirmed |  | The rubbish point sign does not use Saitama City's words | I | I: done |
| 14-8 | 3 | question |  | 'Sukima' is the name of an existing Japanese manga app |  | question for Melvin |
| 14-9 | 3 | confirmed |  | The seal shop sign 石田印房 is the name of a real shop in Saitama prefecture | I | I: done (久禮田印房; I did not search the new names on the web, the builder's search was fuzzy: a person should look before a release) |
| 14-10 | 4 | confirmed_changed |  | The same shop names repeat within sight: 鍵の岡本 three times, seven others twice | I | I: done (no name stands twice) |
| 14-11 | 4 | confirmed_changed |  | Small Japanese corrections on signs, papers and one announcement | I | I: done (現地 under 売地 stays, as the verify entry says) |
| 14-12 | 3 | confirmed |  | TextMesh Pro's EmojiOne sample sprites are in every build and not in CREDITS.md | H | H: done |
| 14-13 | 3 | confirmed |  | CREDITS.md has no rows for the bike, scooter, bus and taxi, map and phone files | K | K: done (same as 11-9; gap for future files in K-C2) |
| 14-14 | 4 | confirmed |  | English prompts: the same IC card action has two names, and one message is not English | B | B: done |
| 14-15 | 3 | question |  | The café's papers and messages contradict each other; Melvin has to say what is meant |  | story data: question for Melvin |
| 15-1 | 2 | confirmed_changed |  | The café's baked lights, reflection probes and night shutters lost their bake on 2026-12-20 in all three town scenes, because the re-assembly for the bike, scooter and ta | H | H: done (code; the proof is the second assembly in Unity) |
| 15-2 | 3 | confirmed |  | No test plays the assembled town from the menu, so New Game, Continue, loading across scenes, the real café, the taxi, the bus and the scooter are never run the way a pla | S | done: town_smoke.sh (built in S, first runs in T) |
| 15-3 | 3 | confirmed_changed |  | A run that throws exceptions still counts as passed: neither the log guard nor any test driver looks for them. | H | H: done (rail_smoke is on X's list) |
| 15-4 | 3 | confirmed_changed |  | The game build succeeds when scenes are missing, not assembled or not baked. | H | H: done |
| 15-5 | 3 | confirmed |  | There is no command that rebuilds or checks everything, and the rebuild order is spread over eight hand-over sections that contradict each other. | H | H: done |
| 15-6 | 3 | confirmed |  | Every build is 'v0.1' with Unity's default icon, so a report from a playtest cannot be matched to a build. | H | H: done |
| 15-7 | 3 | confirmed |  | The README, which is the first thing seen on GitHub, says there is no game. |  | done: README.md |
| 15-8 | 3 | confirmed |  | HANDOVER and the world readmes state things that are no longer true, at the places a new session reads first. |  | done: HANDOVER.md, WORLD.md and the readmes |
| 15-9 | 3 | question |  | CLAUDE.md spends its 25 KB on finished branches and Look Lab numbers and does not say how to rebuild or check the game. |  | question for Melvin |
| 15-10 | 3 | confirmed |  | The task list for Melvin is broken: from H20 on the columns do not match, and H26-H46 stand in the listening table. |  | done: HUMAN_TODO.md is one list |
| 15-11 | 3 | confirmed |  | The café clearance check cannot run in the documented Python environment, and the café build only prints a warning about it. | H | H: done |
| 15-12 | 3 | confirmed_changed |  | A few checks cannot fail or test their own copy of the code. | H | H: done (the old rows are on X's list) |
| 15-13 | 3 | confirmed |  | An older build script still makes an incomplete game, and the hand-over names it as the player build. | H | H: done |
| 15-14 | 3 | question |  | The repository is 6.6 GB plus a 5.8 GB checkout, and half of that is superseded audio test renders. |  | question for Melvin |
| 15-15 | 3 | confirmed_changed |  | There are four offline compile checks, three of them stale; the one that works is not the one the hand-over recommends. | H | H: done |
| 15-16 | 4 | confirmed |  | The test suites copy the same helpers and scene bench, and every phase added its own patch batch with the same open / replace / save code. |  | round 2, only where tests are touched anyway |

## Later review rounds

| Id | Sev | What | State |
|---|---|---|---|
| C4E-1 | 2 | upper floor of the café, about 14 dark upright rectangles: x 282-329 y 0-47, 618-660 y 0-3: PROVEN. The run-off marks are drawn in Unity Standard 'Transparent' (premultiplied, _ALPHAPREMULTIPLY_ON, _M | fixed (FR-583) |
| C4E-2 | 2 | right half of the big fridge, x 525-642 y 139-487: a black sheet without a handle beside t: PROVEN. The static left door hangs inside out: the room sees the rubber gasket, steel and handle look into t | fixed (FR-584) |
| C4E-3 | 2 | stand sign by the door, x 363-391 y 290-341: a blank white box: Measured 255 / 254 / 240, standard deviation 2.5: no letter survives. The box is the brightest thing of the front. Emission picture: gro | fixed (FR-587) |
| C4E-4 | 3 | side window, x 540-805 y 204-216: the mirrored counter lamps are 4 to 6 pixels thick and b: The lamp body is a strip 9 cm wide and 1 mm thick (cafe_geo.py:796), seen from the side under one pixel high | fixed (FR-586) |
| C4E-5 | 2 | in_corridor: back door leaf and its frame, warm strip x 390-402 y 420-505, hairline x 568 : The inside of the back door was green from the exit sign and is now warm beige-grey: leaf 14.3/16.3/8.2 agai | fixed (FR-585) |
| C4E-6 | 3 | notice board x 517-640 y 183-271: a black rectangle on a lit wall: Measured board 2.1/3.4/5.3, wall left of it 19/26/37, above it 9/13/20. Its papers are light, so it gets almost no light. Likely: the | fixed (FR-585) |
| C4E-7 | 3 | pane of the staff door: in_booths x 392-407 y 210-266, in_tables x 272-294 y 258-297: a pa: 53/52/42 against about 4 around it (g1 51/50/41, r0 47/46/40). IW_Cafe_GlassRibbed is an opaque white materi | fixed (FR-587) |
| C4G-1 | 2 | the whole sky, the sun in it: PROVEN. The visible sun stands at bearing 183, light and shadows come from 245: 62 degrees apart. Assets/Iwatsuki/Shaders/IwSky.shader:35-37 turns the look-up direction b | fixed (FR-591) |
| C4G-2 | 3 | li_axis (75-105,372-392) (245-262,372-384) (320-410,368-388): black scraps on the pavement: The low weeds get no light: C4A-1 / C4C-6 / C4D-7 also holds by day. Measured in spawn_start 0/3/10 on groun | fixed (FR-550 to FR-552, FR-554: half of it was a capture error) |
| C4G-3 | 3 | (470-565,145-165), (600-800,95-142): two thick glowing tubes over the houses and the sky o: PROVEN. The painted mirror images of the café lamps have full evening strength by day: GameAssembler.CafeLam | fixed (FR-586) |
| C4G-4 | 3 | st_lane_corner (700-728,218-242): brown pane, burns in the evening: PROVEN. ApplyDayMaterials (IwWorldBuilder.cs:247ff) only switches the emission off. The copies IW_Window_Lit*_Day keep the colour at | fixed (FR-594) |
| C4G-5 | 3 | spawn_plaza (415-418,0-98), spawn_crossing (798-800,0-110): vertical hair line through clo: It lies exactly on an edge of the sky cube (bearing 284 = 135 + 149). The photograph is smooth there (read f | fixed (FR-597) |
| C4G-6 | 4 | (645-662,455-468), (672-728,492-513): two brown triangles between the drain and the entran: Hole in the ground strips: at (59.55,104.59), (59.6,104.7), (59.45,104.5) a ray meets only Streets_GroundBas | fixed (FR-574) |
| C4G-7 | 4 | doll shop boards (4 slots IW_Bldg_SignSpot): The boards keep the emission of the lamps above them (0.5, 0.4, 0.26; Tools/world/blender/buildings.py:242-244) although those lamps are off by day. | fixed (FR-594) |
| C4G-8 | 2 | (90-320,70-290): Day view of C4D-1: the garden tree swallows the pedestrian signal and stands between two poles; by day it is the first thing one sees. | fixed (FR-559) |
| C4C-1 | 2 | gr_rail_verge (0-440,225-340), spawn_mound (0-440,300-420), spawn_crossing (815-960,300-45: Measured RGB of the boards, round 1 -> now: gr_rail_verge 24/22/20 -> 6/5/4, spawn_mound 22/19/18 -> 5/4/3,  | improved (FR-612): no light was lost, the boards were near black; now silver-grey, still darker than in round 1 |
| C4C-2 | 2 | gr_willow (478-512,170-278): the foot of the willow burns orange-white like a flame, cut o: lamp_g2_plaza_willow stands 1.35 m from the trunk (339.962,0.34,8.816; trunk 338.77,9.45) with intensity 3.0 | fixed (FR-578) |
| C4C-3 | 2 | (415-527,184-279): leaf cards 0.6 to 1.1 m wide and twigs hang across the steps, 0.4 to 1.: Proven. Tools/world/blender/nature_mound.py clear_way() (line 381) and in_way() (377) measure the free heigh | fixed (FR-557) |
| C4C-4 | 3 | (900-960,90-110), garage house: the wall under the window sill is 166/115/52, the window i: window_rims.py lit_already() weakens a rim only beside layout lamps (LAMPS). The porch lamps come later in U | fixed (FR-562) |
| C4C-5 | 3 | gr_willow (195-228,205-247): pr_vendingmachine_008 is seen from BEHIND (front 325 degrees,: The machine is lit by ONE blended light probe at the middle of its bounds (no probeAnchor and no volume for  | partly: machines standing free a third darker, those at a wall as before (FR-553) |
| C4C-6 | 3 | (452,468) (468,476) (494,486) (577,493) (630,522) (680,525) (96,388): small black tufts (R: Tufts of 0.1 to 0.25 m in Nature_WeedsLow_c10_11 and Nature_Weeds_c10_11 (positions checked in the FBX; colo | fixed (FR-550 to FR-552, FR-554: half of it was a capture error) |
| C4C-7 | 3 | (845-875,285-330) and (935-960,355-385): tufts with white flowers stand on the lower bar o: Seen here in the evening too: C4F-1 (nature_ground.py Site.ground() starts its ray 0.45 m over the ground an | fixed (FR-555) |
| C4C-8 | 3 | (150-240,255-297): the stone foot of the upper lantern glows pale on a black block: The 0.26 m foot (Tools/world/blender/light_build.py:106, STONE) takes a light probe beside the lamp; the 0.44 m bloc | fixed (FR-581) |
| C4C-9 | 4 | (155-200,263-286): the orange notice on the shutter is 160/86/24, three times the shutter : Cell n_parking in shop_textures.py:1123 is close to pure orange, and the garage lamp shines on it. | fixed (FR-566) |
| C4D-1 | 2 | (95-320,80-310): garden tree v_g2_p1_south grows through the pedestrian signal pr_pedsigna: PROVEN. Tools/world/layout/plants_r2.py:21 p1_south at (-32.94, 1.44), height 4.4, crown radius 1.7; pr_peds | fixed (FR-559) |
| C4D-2 | 2 | st_lane_corner (0-120,185-262), (238-268,218-246), (305-345,230-250): Same as C4A-6 (evewalk): the aoki and yatsude cells of Nature_WildAtlas (nature_wild_textures.py:197). Measured 33/50/20 (max 75/7 | fixed (FR-558) |
| C4D-3 | 3 | (790-830,80-128): the small bathroom window has a halo as big as that of a large window: PROVEN in code. Tools/world/blender/window_rims.py:11 REACH (up 0.55, side 0.80, down 1.15) and the strength ar | fixed (FR-562) |
| C4D-4 | 3 | li_axis (430,245-290), li_junction (870,220-300), li_lamp (558,130-190): poles look cut in: streets_poles.py dress(): the anti-poster sheet (0.42-1.92 m) is as dark as the background: measured 18.6/16 | fixed (FR-565) |
| C4D-5 | 3 | st_railroad (685-790,95-310): the gable behind the scaffold and the bicycle shelter burns : Same lamp as C4A-8, seen from the walk line. Peak 242/243/217 on the wall, the pool of the street lamp reach | fixed (FR-576) |
| C4D-6 | 4 | li_gap (672,392): C4F-1 / C4C-7 (nature_ground.py Site.ground() starts its ray 0.45 m over the ground). Two more places. | fixed (FR-555) |
| C4D-7 | 3 | st_lane_dark (125-420,290-525): about 15 black scraps on lit ground: C4A-1 / C4C-6: weeds without light near the ground. st_lane_dark is the clearest place of all, because the new door lamp now lights | fixed (FR-550 to FR-552, FR-554: half of it was a capture error) |
| C4D-8 | 4 | (150-255,388-418): the hydrant lid is a blank yellow plate: no 消火栓, no pattern to be seen : Tools/world/textures/town_road.py:329: ground (0.60,0.45,0.13), wear 0.62; letters and studs have nearly the | fixed (FR-572) |
| C4D-9 | 2 | st_lane_dark (205-345,295-330): black saw-tooth edge on the ground right under the lit doo: PROVEN for st_r122_long, same shape in the other two. Tools/world/blender/streets_edges.py:107-110: the grou | fixed (FR-574) |
| C4D-W1 | 2 | pavement of Prefectural Road 2: FR-496, Tools/world/textures/town_road.py:196: red [0.555,0.408,0.358] against grey [0.583,0.556,0.508] is a hue difference, and under warm lamps hue disappears. Contra | fixed (FR-570, FR-571) |
| C4D-W2 | 2 | (170-260,175-250): the warm door lamp of house b_p6l_04 with its lit porch is gone: The rendered evening scene has 31 Src_Porch lamps, none on this house (nearest: (74.6,112.9) and (80.1,98.3)). Two d | fixed (c4lamps, pinned door lamps) |
| C4D-W3 | 4 | railway board fence, black instead of pale (C4C-1): NOT a fault to build for, it comes bac: PROVEN: it is the quick bake, not the mesh of Q3 and not P1's light (C4C-1 left this open). The same fence w | improved (FR-612): no light was lost, the boards were near black; now silver-grey, still darker than in round 1 |
| C4D-W4 | 3 | lamp pool on the retaining wall: Unlit wall beside the pool 16/17/16 -> 31/22/21 (wide baked sun), lit wall 34/38/34 -> 34/30/27; 99th percentile 84 -> 63. The ivy curtain (15/13/8) hangs in the middl | fixed (FR-624): the second light of the lamp got stronger |
| C4A-1 | 2 | Black scraps on lit ground: walk_001 (98-108,252-260) min 4 on ground 84/89/91: The plants get no light under baked-only lamps. Assets/Iwatsuki/Editor/IwWorldBuilder.Probes.cs:148-149, 166, 169, 218 s | fixed (FR-550 to FR-552, FR-554: half of it was a capture error) |
| C4A-2 | 2 | walk_016 (500-590,28-92) and walk_015 (590-615,100-125): back of the stop sign pr_signstop: Baked corner occlusion is wrong on every plate with a frame. Tools/world/blender/streets_ao.py:68 samples on | fixed (FR-563) |
| C4A-3 | 2 | (76-82,30-75): the strip of wall between two lit windows is 168/136/81, the windows themse: Tools/world/blender/window_rims.py: both windows' rims lie on the same piece of wall and the shader multipli | fixed (FR-562) |
| C4A-4 | 3 | walk_002 (525-560,48-85) and walk_003 (185-215,20-70): small cool window with a round GREE: Material IW_Window_LitRim has _EmissionColor (0.75, 1, 0.85), _Strength 14: the red reduction made for warm  | fixed (FR-562) |
| C4A-5 | 3 | (65-95,185-212) and (0-35,210-237): two single leaves hang like black rags on a pale block: Tools/world/blender/nature_border.py:238 shrubs(), the ivy branch 'if rng.random() < 0.40': only 4-7 cards o | fixed (FR-560) |
| C4A-6 | 3 | (0-50,115-155): shrub over the wall as a poster-green patch, 28/48/17 beside a wall of abo: The green is in the texture, not in the light (probes there are neutral): the aoki cell of Nature_WildAtlas  | fixed (FR-558) |
| C4A-7 | 3 | (593-624,143-172): lit house door of b_mlse_00 at (-8.62,1.45,11.67) is one blank pale rec: IW_Window_LitDoor is not in WHEN (window_rims.py:14), so the door is the only lit opening without light on i | fixed (FR-562) |
| C4A-8 | 3 | walk_004 (490-530,100-150), walk_003 (430-470,110-150): blank gable wall burnt out, 99th p: lamp_g2_wall_flats_gable, Tools/world/layout/lights_r2.py:35: wall_box, range 5.0, strength 1.6 on a pale wa | fixed (FR-576) |
| C4A-9 | 4 | Look again after the full bake: walk_012 (487-510,243-257) pale bar at the foot of the mou: Not proven; may be the coarse bake (the second one was there one step before too). | gone on the full bake (C7_nightwalk: walk_012, walk2_009) |
| C4A-W1 | 2 | pavement of Prefectural Road 2, lower half of about 12 pictures: The block pattern is gone: local contrast 0.056-0.082 (little more than the grain) against 0.13-0.17 before; a flat brown field where r | fixed (FR-570, FR-571) |
| C4A-W2 | 3 | wood at the foot of the mound: Mean 7, 99th percentile 22: the bamboo and trunks of FR-457 (EDGE, 2,200 triangles) cannot be seen in any walk picture; no lamp reaches them. | fixed (FR-577) |
| C4A-W3 | 2 | weeds: black now, dark green in round 0 | fixed (FR-550 to FR-552, FR-554: half of it was a capture error) |
| C4F-1 | 2 | q3 night st_mound_wall 810-855,425-515 (one tuft grows from the lower bar through the uppe: weed tufts float 0.42 m above the pavement: they were snapped onto the LOWER BAR of the pedestrian guard rai | fixed (FR-555) |
| C4F-2 | 2 | gr_vending evening 740-910,10-130 (crop scratch/c4_night/c5.png): a steel bracket with two: service cables are screwed to window panes and shop signs. streets_world.py drop_hooks() (2569) ray-casts th | fixed (FR-564) |
| C4F-3 | 3 | walk_019_640x360 0-320,140-360: a laundry pole with its foot plate stands at the edge of t: layout prop pr_laundrypole_006 at (61.32, 95.86) is on the lane side of the fence w_u2_175 (0.9 m outside of | fixed (c4lamps, PROP_GONE) |
| C4F-4 | 2 | st_pref2_long 780-958,195-315: a flat, even green area (18,24,7 against 9,5,3 of the garde: the new garden shrubs of nature_border.py shrubs() (line 238). (1) They are set only where a lamp reaches th | fixed (FR-556) |
| C4F-5 | 3 | li_lantern 220-640,330-540: the red and grey block paving is an even red-brown area: IW_Pave_RedGrey now takes TownRoad/TownRoad_Blocks_Color.png (looks/town.json:198), and FR-496 (commit 9b02b797) ma | fixed (FR-570, FR-571) |
| C4F-6 | 3 | spawn_west 890-955,95-120: wall under the lit garage window 207,103,54 (evening 140,99,48: IW_Window_LitRim_Night: _Strength 24 and emission (1,1,1) (buildings.py:205) against 14 and (0.75,1,0.85) in  | fixed (FR-562) |
| C4F-7 | 3 | 333-595,340-430 and 120-300,300-360: bumper and sills have the colour of the asphalt (12,1: new road dirt of Iwatsuki/Paint: _Dirt 0.85 for IW_Car_Body_Grey / PaleGreen / Silver and _DirtHeight 0.8 (m | fixed (FR-582) |
| C4F-8 | 3 | white patch behind the scaffold: up to 178 in st_start, 183-204 in the walk pictures, whil: lamp_g2_wall_flats_gable (lights_r2.py:35, wall_box, reach 5.0, strength 1.6) sits close to the light end wa | fixed (FR-576) |
| C4B-1 | 2 | broad-leaved shrubs behind garden walls (aoki / yatsude, nature_border.py shrubs()), chunk: Every shrub of a 60 m chunk cell gets ONE light: the probe value at the middle of the cell. The LightProbePr | fixed (FR-550, FR-551) |
| C4B-2 | 2 | horizon south-east of the station plaza: the sky comes down to the bare edge of the ground: No mesh stands there: from (333.7, 4.7) the skyline is below 0 degrees in almost every direction from 142 to | fixed (FR-595, FR-596) |
| C4B-3 | 3 | street tree v_street_tree_011 (dogwood) glows an even green (16,24,8) beside a black tree : Light with a cause that is out of the picture: the phone box (Src_Booth_00 at 355.5, 1.6, 31.7), 3.1 m from  | fixed (FR-560) |
| C4B-4 | 3 | town map pr_infoboard_002 at (359.9, 12.0): a black board on two legs in the middle of the: Nearest burning lamps are 10 and 11 m away (canopy_03, park_benches). In r0 the hard moon lit its face. | fixed (FR-579) |
| C4B-5 | 4 | pr_keicar_027, 5 m away: only the windscreen can be seen, a grey leaf shape floating in bl: parked in the unlit gap between lamp_g2_wall_flats_mlse and lamp_g2_wall_home_side; body as black as the wal | accepted: a dark car between two lamps |
| C5D-1 | 2 | board fence along the railway: st_curve x 40-590 y 255-300, li_gap x 0-330 y 260-330, gr_r: This is C4D-W3 / C4C-1. The ruling 'it comes back with the full bake' is WRONG: g3 is a full bake (log run_. | improved (FR-612) |
| C5D-2 | 3 | whole kitchen: The back rooms are over the level they were designed for, because the lamps were tuned on coarse bakes. cafe_place.py:41 names the evening targets: kitchen 74, staff room 45. Mean luma  | fixed (FR-629) |
| C5D-3 | 3 | retaining wall under the street lamp, x 600-940 y 120-300: This is C4D-W4, and the full bake does not cure it: wall in the pool 50/55/50 in g1, 32/28/26 in q3, 32/30/27 now; wall outside 17/18/17, 31/ | fixed (FR-624) |
| C5D-4 | 3 | sack of rice, x 272-340 y 376-460: a patchwork of hard rectangles, pink, green and grey, e: PROVEN by calculation: sack() (Tools/world/cafe/cafe_work.py:341-355) writes 5 x 6 facets per side without a | fixed (FR-631) |
| C5D-5 | 3 | grinders in_queue x 580-665 y 250-263: two black discs hang in the air over the machine: The glass between beans and lid cannot be seen: IW_Cafe_GlassSmall covers 13 % (cafe_materials.py:186) and thes | fixed (FR-632) |
| C5D-6 | 3 | wall clock behind the bar in_queue x 707-746 y 52-108: a round clock on a square card: Two faults. (a) sign_quad 0.28 x 0.28 m on a round case of radius 0.16 (cafe_geo.py:862-869): the corners lie 0.1 | fixed (FR-633, FR-634) |
| C5D-7 | 3 | menu boards over the bar, in_queue x 395-565 y 0-155: The boards cannot be read from where one orders, the coffee board least. menu_board() (textures/cafe.py:797) takes size = min(40, (h - 150) / rows | fixed (FR-635) |
| C5D-8 | 4 | floor x 490-545 y 440-490: a green patch with a hard diagonal edge on the cream tiles: 120/117/74 against 117/93/61 in g1; came with the glossier tile (IW_Cafe_TileGrey mirror 1.1, IN-2). LIKELY the w | accepted: a faint mirror of the exit sign |
| C5C-1 | 2 | board fence w_railfence_1 / _2 along the railway, e.g. gr_rail_verge (20-300,250-300), st_: PROVEN: it is not the quick bake (this is the full bake), not the plants and nothing in front of it (rays fr | improved (FR-612) |
| C5C-2 | 3 | (195-228,205-247) back of pr_vendingmachine_008: still a pale screen, p95 124 (sky beside : FR-553 split the light into two points in depth and says itself that the rest is direct light and what two p | fixed (FR-614) |
| C5C-3 | 3 | (105-200,297-370) squared stone under the upper lantern: a black box with straight edges (: nature_shrine.py:849, box 0.44 x 0.44 x 0.37 at height 4.35. Its front looks away from its own lantern (cosi | fixed (FR-636) |
| C5C-4 | 4 | (735-820,340-535) inner side of the right cheek of the steps: a grey-blue strip (12/11/9 t: Rays: the strip at (19.28,82.79,3.88) looks at the upper lantern (cosine 0.67, 3.2 m, way free) and should b | fixed (FR-640) |
| C5B-1 | 2 | railway board fence: st_curve (60-400,262-288), spawn_mound (0-230,315-360), st_backdrop_r: Mean 4-6 of 255 in the five views measured (st_curve, spawn_mound, st_mound_wall, li_lamp, st_backdrop_row;  | improved (FR-612) |
| C5B-2 | 3 | st_curve (892-914,480-494): black clump on the lit pavement: Projected into the pictures: these are the tufts of Streets_Edges_decal_c09_10 at (-33.1,46.6) and _c14_09 at (243.7,-42.1), Tools/world/bl | fixed (FR-637) |
| C5B-3 | 4 | (200-232,210-222): pale grey-blue box under the lit upper window of the doll shop (b_pref2: The new light round windows: glow 46/39/40 on a wall of 22/11/10, window itself cream 71/58/42. Colour in th | fixed (FR-620) |
| C5B-4 | 4 | (232-290,440-500): thin black line and a step in brightness (12 against 6) between two pie: Edge between a lot surface and the ground lower down beside it. New in this state; which of the two objects  | accepted: a thin dark edge |
| C5A-1 | 3 | (555-625,0-110), steel strap of the address plate on the pole at (19.5,105.5): Strap shows as a broken dashed line: a 10-sided ring cuts through the 14-sided shaft. Tools/world/blender/streets_world.p | fixed (FR-610) |
| C5A-2 | 4 | (455-470,221-228), ground at (27.0-27.8, 71.0-71.5), min 0.6 on ground of 28-60: Black wedge on the new ground strip Streets_Ground_Lots_strip_decal_c10_11 (y -0.08, C4D-9). The open slit is only 0.3- | fixed (FR-616: soil over the cracks) |
| C5A-3 | 4 | (424-470,245-272), ground at (324.0-324.6, 5.0-5.9): Pale strip up to 41 on ground of 16: one drift piece of Streets_Edges_decal_c15_10. Each piece has its whole light UV on one point, so one light va | fixed (FR-638) |
| C5A-4 | 4 | (540-640,68-90), back gable of garage b_u2_j_035 at (51.7,3.4,106.6): Cool pale strip under the roof edge (mean 12 -> 19, max 39). Probably light bleeding between lightmap charts from the lit front ga | fixed (FR-613: gap between the pieces of the light page) |
| C5E-1 | 2 | spawn_origin 185,20-300,95 and every other unlit window: Dark windows are blank grey-lilac sheets. The pane mirrors the sky so strongly that nothing of the curtain or room picture is left: pane 25.6 o | fixed (FR-618) |
| C5E-2 | 2 | st_mound_wall 720,0-960,400: The retaining wall looks like a stage curtain, not like concrete: wide soft vertical folds, repeated every 4 m over 66 m. The streaks come from linear noise with 8 nodes o | fixed (FR-621) |
| C5E-3 | 2 | gr_lane_lot 270,170-420,330: a round arch of light on the house wall: One lamp, both faults. lamp_g2_shrine_foot ends at its range of 5 m; it stands 2.3 m from the wall of b_mound_boxhouse, so its sph | fixed (FR-623) |
| C5E-4 | 2 | gr_plaza_trees 500,60-690,250: Every lit window has the same bright frame on its own wall, brightest where it touches the window, like a picture with LED strips behind it. A window cannot light the wa | fixed (FR-619) |
| C5E-5 | 3 | gr_plaza_trees lower half: mean 17 of 255, 95 % of the picture under 28: No lamp in the row of trees: the nearest are the town map behind the viewer (1.7 m) and park_benches 9.8 m to the left. | fixed (FR-626) |
| C5E-6 | 3 | st_junction 610,50-870,250: one blank grey side wall over a quarter of the width at the fi: b_west_pharmacy3 has a painted sign there (WALL_MARKS "sign_rent", buildings.py line 4180), but no light rea | fixed (FR-625) |
| C5E-7 | 3 | 130,150-420,540: the open pillar hall under b_r122s_10: Left half of the picture is one dark mass; no lamp stands within 15.7 m of the viewer. | fixed (FR-627) |
| C5E-8 | 3 | 630,20-960,330: tree and house are one black mass: The pinned gate lamp of b_p2se_10 has a range of 4.5 m like every door lamp and lights only the door, not the wall behind the tree. | accepted (FR-628): the wall belongs to the next house, the lamp cannot see it |
| C5E-9 | 4 | 560,350-720,470: dark tongue with a clear edge on the pale floor: Pools of the 60 degree ceiling spots: the bake hands inner angles over only for lights directly under Lighting/Lamps (IwWorldBakeLight | later: needs a round of its own for the café spots |
| C6C-1 | 3 | (100-300,400-520) sunlit setts 240/238/231, 16 % of them pure white, as bright as the clou: The reflection probes of the day hold the bare sun disc. Read from ReflectionProbe-0 to -14.exr of this bake | fixed (FR-657) |
| C6C-2 | 3 | (440-545,395-450), (515-560,345-362), (180-370,385-460): soft dark spots on the sunlit set: Proven: the painted spills of FR-573, Tools/world/textures/town_wear.py SPILLS ((361.5,15.7), (363.4,17.0),  | fixed (FR-658) |
| C6B-1 | 2 | door leaf to the staff room, x 15-288 y 0-540: 2/2/1, that is grain on nothing, on a WHITE: Leaf: calculated. Cafe_Door_Plain is one renderer with one probe point in the plane of the partition (local  | fixed (FR-641) |
| C6B-2 | 2 | milk fridge door x 470-520 y 370-540: face 11/11/12 in q3 -> 3/3/5, only its narrow end x : Side effect of FR-608, proven on the probe list: BURIED (cafe_place.py) took away all probes at x 0.6 and 2. | fixed (FR-642) |
| C6B-3 | 3 | exit sign x 427-530 y 123-159: doorway and running man are one white blob (234/255/251) wi: IW_Cafe_SignsAlways (cafe_materials.py:155) has emission 1.0 and no _Night entry. The night gain is 2.0, not | fixed (FR-643) |
| C6B-4 | 3 | sign band, field with the name x 540-798 y 103-165: a darker rectangle with two hard uprig: Both quads have the same colour and emission picture (checked row by row in the atlas). The field is darker  | fixed (FR-656) |
| C6B-5 | 3 | x 30-57 y 402-425: a warm bright box (95/75/44) floats in the black: It is the sugar pot of the third booth (local 8.59, 10.12). None of the café's night lamps I checked reaches it (the street cones p | fixed (FR-644): the pots lay too close to lit ones on the light page |
| C6B-6 | 4 | st_shop_doll shutter x 440-515 y 120-240: olive, green : red 0.67, below 0.58 (q3 0.53 to : One lamp lights each wall, so the hue should be one. The edge lies at a border between light map pieces and  | repaired, seen on the full bake (C7_nightviews) |
| C6A-1 | 2 | two pale pieces on the dark ground 3 to 5 m before the player: 22.9 and 24.8 of 255 beside: Light of a lit piece from another street that lies beside it on the light page. FR-638 repairs the right one | fixed (FR-647) |
| C6A-2 | 3 | dogwood v_street_tree_011 beside the phone box: crown 23.2 of 255 at the top, 21.0 in the : The crown is one renderer with one probe value, taken by a probe beside the box (C4B-3). `_Inside` 0.20 (FR- | fixed (FR-650) |
| C7B-1 | 3 | wall clock behind the bar x 705-748 y 56-105: Measured: face 37/25/12 in g3, 23/14/8 now, wall beside it 21/12/6; the left half of the face is 10 to 15, the hands about 9 to 12. It is a dark disc on a | accepted: a dark corner; the phone and three other clocks show the time |
| C7B-2 | 4 | sofa, top of the back x 300-410 y 290-320: a black wedge between back and cushion, looks l: Measured: slot 45/25/12 in g3, 26/14/6 now, darkest pixel 9.8 -> 1.0; strip 26/15/8 -> 58/38/21. PROVEN in t | accepted: two small spots, a bake costs hours |
| C7B-3 | 4 | front rail of the cold table under the worktop x 565-800 y 345-540: grey with visible air : Measured: 57/50/49 in g3, 22/18/22 now (g1 68/56/51). Same kind of place as C7B-2 (narrow strip under an ove | accepted, as C7B-2 |
| C7B-4 | 4 | thermometer on the fridge x 565-582 y 169-190: a round dial on a pale square card: The card is painted into the picture: textures/cafe.py, cell 'dial', d.rectangle(..., fill=(214, 212, 204)). In g3 it | fixed (FR-661) |
| C7J-1 | 3 | the open night café (19:20 to 22:00, the player's late shift) and the closed front from ac: A gap in the evidence, not a fault seen. chainH.sh never passes -cafeState open, and views_night.json has no | pictures taken after the last bake |
| C7J-2 | 4 | paper cup stack at the lower right edge x 902-938 y 462-540: violet, 21/21/28, beside a st: The violet lamp of the insect trap does not stand on this side; most likely its light map piece reads a neig | accepted: small, needs a new bake of hours |
| C7J-3 | 4 | table at the lower left, strip of table top between the two seats x 45-135 y 450-472: slig: narrow piece of the light map, same likely cause as C7B-2 | accepted: small, needs a new bake of hours |
| C7J-4 | 4 | milk fridge door x 462-520 y 370-540, rest of C6B-2: lit edge 10/11/10 beside a face of 5/: face lit by probes, edge by its own; both within 5 of 255 now | accepted: small, needs a new bake of hours |
| C7K-1 | 4 | black slot at the foot of the pavement end, right at the start point: 30 beside 61 (q4 39,: Proven with rays against the meshes: at world (-6.25,-1.62) to (-6.30,-1.75) one looks past the end of the g | accepted: a crack in the ground that reads as a drain |
| C7K-2 | 4 | (455-520,400-470): dark soft spot on the setts, 85 beside 131 to 138: Rest of C6C-2: spill ((361.5,15.7), strength 0.95) in SPILLS, Tools/world/textures/town_wear.py line 172. It projects to (507,464) | repaired (FR-736) |
| C7K-3 | 4 | (145-235,213-250): green curtain v_green_curtain_002 behind the garden wall, 116/148/62 in: The leaf colour of the goya curtain is (0.26, 0.41, 0.15) in Tools/world/textures/nature_fill_textures.py li | repaired (FR-734) |
| C7A-1 | 2 | gr_willow (195-210,205-247), spawn_plaza (194-210,250-274): back of pr_vendingmachine_008 : FR-614 puts the back of the cabinet on the atlas cell 'back' (Tools/world/blender/streets_vending.py:157, kb | fixed (FR-661) |
| C7A-2 | 3 | st_scaffold_cafe (410-960,85-190) and the thin line under the sign (600-960,195-240): pale: Front edge of the first balcony slab of b_mound_apartment80s, x -31.6, 2.8 to 3.2 m high. It faces the cool  | accepted: the light of the street lamp on a balcony slab |
| C7A-3 | 4 | (815-840,60-150) upper wall of b_r122n_05: 5 % of this wall burnt to white (g3 none): lamp_r122_L04 hangs 2.1 m before a white panel wall (layout). The hot spot was always there with a green tint (g1, | accepted: a small spot, a bake costs hours |
| C7A-4 | 4 | li_vending (235-345,440-500), gr_vending (255-345,385-405): straight edge between two piec: Two ground meshes with a light chart each; as C5B-4, but the other way round. Where the bluish light comes f | accepted: a small spot, a bake costs hours |
| C7A-5 | 4 | (885-912,0-445): the tube at the edge of the pavement was black, is now a pale line: Scaffold standard of b_mound_apartment80s at (-32.6, 47.2). Tubes are 5 cm wide, far under one texel, so each bake  | accepted: a small spot, a bake costs hours |
| C7E-1 | 2 | the houses 72-190 m away behind the tracks, objects Hi_Silhouettes_NW/SW/NE/SE: walls glow: Luma 46-48 (north_shops 36) against sky 18-21; near houses of the same material (SilWallB, lightmapped, 40 m | repaired (packages r7), seen on the new bake by C8 |
| C7E-2 | 2 | px 870-960 x 90-380, dark building wall on the other side of track 2 (Hi_DeckShell, z 10.6: The edge is a sphere of 10.56-10.61 m round Glow_Vending_Island_1 (31.35, 2.32, 0.87), measured at 9 heights | repaired (packages r7), seen on the new bake by C8 |
| C7E-3 | 3 | px 0-170 x 330-480: pavement slab beside the car park is a hard pale rectangle, 47.5 at ni: Hi_Roads is one probe-lit mesh of 406 x 520 m, bounds centre (-57, -0.2, 0): it reads the light of the islan | repaired (packages r7), seen on the new bake by C8 |
| C7E-4 | 3 | px 0-195 x 110-213 (blind) and 170-580 x 125-165 (window head): orange sheet 79/61/45 with: The six upper slats and the head frame of Hi_NorthRooms all have uv2 v = 0.8182, the last line of the ceilin | repaired (packages r7), seen on the new bake by C8 |
| C7E-5 | 3 | px 735-880 x 297-380: a tiled wedge stands free in the hall beside stairs B, 1.1 m high at: Assets/Game/Editor/Rail/StationBuilder.Higashi.Deck.cs:480 calls StairDado for Hi_Stair_B on both sides with | repaired (packages r7), seen on the new bake by C8 |
| C7E-6 | 3 | px 580-960 x 215-365: poster black, goods in the low display dark brown/black with orange : Baked light on the display front (z 77.54) jumps 45 to 1 along one shelf: 0.007 at x -3.90, 0.31/0.37/0.42 a | repaired (packages r7), seen on the new bake by C8 |
| C7E-7 | 4 | px 200-380 x 240-370: patch with a diagonal edge on the back wall (z 78.6), 0.027 against : Probably light of the plaza that falls in through the window (the diagonal is the edge of the opening), soft | accepted, as the critic says |
| C7E-8 | 3 | px 718-752 x 65-105: upper back windows of the station are the brightest thing of the nort: Flat emissive colour without texture: Assets/Game/Editor/Rail/StationBuilder.Kit.cs:461 WindowCool = E(0.85, | repaired (packages r7), seen on the new bake by C8 |
| C7E-9 | 4 | stair entrances: orange walls, no lamp to be seen: The fitting (WindowLit box, PlazaY + 3.40..3.58, StationBuilder.Deck.cs:695-707) is hidden behind the gutter of FR-367 (PlazaY + 3.14..3.44, StationB | repaired (packages r7), seen on the new bake by C8 |
| C7D-1 | 2 | p1_empty 430-740,365-415: hard dark band 2 m wide across the whole platform straight under: Proven by geometry and floor profile. The track signs hang at x -30 (StationBuilder.Track.cs:264, sy = Canop | repaired (packages r7), seen on the new bake by C8 |
| C7D-2 | 2 | all paving: slabs 1.2 x 0.6 m, even grey, thick black joints (plaza_vending 150-960,350-54: Proven. StationBuilder.Kit.cs:463 'Paving' takes Streets_PlazaStone with tile = 7.2; that picture holds 6 x  | repaired (packages r7), seen on the new bake by C8 |
| C7D-3 | 3 | 458-510,247-261: the station's name is a grey smudge from the arrival point (27 m): Board 4.2 m instead of the bigger one of g1, and the new picture is darker: signs.py sign_front, lit = 0.50 + 0.40 . | repaired in two steps (FR-673, FR-743) |
| C7D-4 | 3 | taxi_rank 0-385,290-335: about 45 bicycle racks at a commuter station at 7 pm, not one bic: StationBuilder.Plaza.cs, bike park: racks only. FR-484 gave bicycles, cars and trees to Higashi alone (BikeC | repaired (packages r7), seen on the new bake by C8 |
| C7D-5 | 3 | 245-740,400-540 and the frames: lower half of both machines 8-12 of 255, so the lit shelve: The kits take light probes. At night the nearest working lamps on platform 1 are at x -30 (blocked by the si | repaired (packages r7), seen on the new bake by C8 |
| C7D-6 | 4 | 660-860,205-330: under lit ceilings the back of the bike park is black (13-15 of 255) besi: StationBuilder.Lights.cs 'BikePark_': range 5 m, tubes 2.6 m behind the front, the white back wall is 6.2 m  | repaired (packages r7), seen on the new bake by C8 |
| C7D-7 | 4 | 640-715,295-318: the two lines of the idle text touch and read as one tangle from 2 m: FareMachine.IdleText: second line at 70 % with no extra space; the first line repeats the title of the page above | repaired (packages r7), seen on the new bake by C8 |
| C7D-8 | 4 | 300-465,130-455: the open door leaf stands behind the pane of the big side window: leaves travel 0.65 m between the skins (CarriageBuilder.DoorTravel), the window begins closer to the door than that.  | accepted, as the critic says |
| C7H-1 | 3 | 865-960, 312-320: front wall of b_origin_garage, horizontal line 0.95 m above the ground: Hard step of light, 33.8 -> 26.3 within 10 px (22 %; g1 24 %, q4 12 %, evening g4 19 %, by day 6 %: so light,  | accepted: small, needs a new bake of hours |
| C7H-2 | 3 | 725-770, 435-470: black joint between red paving and plaza paving, world (317.81, 9.63) to: Rest of FR-616: slits() in Tools/world/blender/streets_edges.py:191-224 lays pieces per 0.8 m, skips parts u | accepted: small, needs a new bake of hours |
| C7H-3 | 3 | 335-400, 400-472: grass tuft of v_grass_patch_001 at (29.8-30.1, 75.7), 2.8 m from the cam: Looks like a small hay bale: straight sides, straight cut foot. q_grass in Tools/world/textures/nature_textu | repaired (FR-697) |
| C7H-4 | 4 | 235-345, 440-500 (also gr_vending 255-345, 385-405): straight edge between two ground piec: L 17.4 beside 6.0 (q4 2.2). Same as C7A-4, already accepted. | accepted: small, needs a new bake of hours |
| C7H-5 | 4 | 505-535, 212-219: one short piece of a riser: L 7.7 (p5 2) beside 15. Cause not proven. | accepted: small, needs a new bake of hours |
| C7H-6 | 4 | 815-832, 70-140: white wall: L 115 -> 139, p95 189. Same as C7A-3, already accepted. | accepted: small, needs a new bake of hours |
| C7H-7 | 4 | 85-128, 145-172 (b_r122wl_00) and 806-814, 98-112 (b_west_pharmacy3): windows with curtain: 9.8 -> 24.1 and 21 -> 44 since q4; they read as weakly lit rooms. Probably FR-618, not proven. | accepted: small, needs a new bake of hours |
| C7G-1 | 3 | (543-557,95-155) and (548-565,0-50): two black bars on the lit pole. They are the white nu: The white plate has 2 of 255 beside concrete of 24. The plates are in the mesh of the small parts (Tools/wor | accepted: small, needs a new bake of hours |
| C7G-2 | 3 | (588-612,0-285): scaffold tube at (-32.6, 47.2) is a pale line from top to foot, 24 of 255: Same rule: the tube is 5 cm wide, has no texels, and all four sides read the chart of a scaffold net at (-32 | accepted: small, needs a new bake of hours |
| C7G-3 | 3 | (465-600,262-360): black strip 0.6 m wide and over 3 m long between pavement and the drive: Open crack down to Streets_Ground_Lots_strip at -0.08 (pavement +0.15, drive +0.02), near (269.3, -24.7) to  | accepted: small, needs a new bake of hours |
| C7G-4 | 4 | walk2_008 (485-515,290-315), 1 m long, 10 of 255 beside 23: Rests of the same crack between two pieces of washed-in soil of FR-616 at (318.5, 9.8) and (344.9, 28.6) | accepted: small, needs a new bake of hours |
| C7G-5 | 4 | (480-640,45-120): pale blue band over the warm sign of the cafe, new against the coarse ba: Edge of the balcony slab in the light of lamp_rail_road_R00; the light is right (proof in C7A-2) | accepted: small, needs a new bake of hours |
| C7F-1 | 2 | car at px x 0-78 against the car from x 123 on (hard step at the car joint): Proven. The body of a 20 m car takes its light from one probe point: Assets/Game/Editor/Rail/CarriageBuilder.cs:98-105 Ligh | repaired (packages r7), seen on the new bake by C8 |
| C7F-2 | 3 | dark band across platform 1 around px (509,408)-(518,379), x about -31..-29, under a burni: Proven. The same sign plate, 1.34 x 0.46 x 0.05 m, hangs 7 cm under the lamp at x -30 and in its plane. Floo | repaired (packages r7), seen on the new bake by C8 |
| C7F-3 | 3 | px (253-405, 97-140) and (562-718, 97-140), same at night: the dentist advert 歯の定期健診 twice: Proven. Assets/Game/Editor/Rail/CarriageBuilder.Mesh.cs WallAds has wall_dentist at index 1 and 6; the index | repaired (packages r7), seen on the new bake by C8 |
| C7F-4 | 3 | bench px (50-118, 140-172), n_door px (588-642, 190-222), n_seat about px (385-420, 28-55): Proven. Assets/Iwatsuki/Station/Scenery/scenery_far_night.png, texture x 176-247, y about 155-210: two house | repaired (packages r7), seen on the new bake by C8 |
| C7F-5 | 3 | strap rings, px (800-900, 230-320): Proven by geometry. Assets/Game/Editor/Rail/CarriageBuilder.Mesh.cs StrapMesh: ten straight cylinders (radius 0.009, ring radius 0.065) without mitre; each joint is | repaired (packages r7), seen on the new bake by C8 |
| C7F-6 | 4 | px (403-565, 150-215): the strap bar covers the first line ご乗車 of the screen above the doo: Assets/Game/Editor/Rail/CarriageBuilder.cs:143: LcdY F + 2.06, StrapBarY F + 1.98; seen from the far side of | repaired (packages r7), seen on the new bake by C8 |
| C8K-1 | 2 | everything that has only bounced light. Ceiling x 2.41 (in_queue 20-250,40-110: 25/17/9, e: PROVEN. The comment on LATE_BOUNCE says '0.1 of the bounce instead of 0.55, multiplied back', 0.55 / 0.1 = 5 | repaired (FR-750) |
| C8K-2 | 3 | FR-725, bounce of night_street_1..3 = 7.0 / 4.5 / 1.5 instead of 5 each: Same misreading: scratch/c8cafe/bounce.py adds the factors up linearly (old = 5 * sum(a), new = sum(k * a)). Real change agains | repaired (FR-751) |
| C8K-3 | 3 | big fridge x 415-640 y 140-500: 93/87/79 against 59/56/53 in the evening (x 1.56 to 1.74).: C8K-1: the doors are lit by light probes, and those hold almost only bounced light | comes with FR-750 |
| C8K-4 | 4 | back door x 410-560 y 175-500: cold grey between beige walls: probably the green exit lamp: its bounce (exit_back, 5.5) is raised by the same 7.7 and mixes with the warm light in the probe in front of | comes with FR-750 |
| C8J-1 | 3 | px 788-850 x 243-330: the drinks machine that is off for good shows a blank pale sheet ins: Assets/Game/Editor/Rail/StationBuilder.Higashi.Wear.cs:220 swaps only IW_Vend_Front* and IW_Vend_Kit* for IW | repaired (FR-746) |
| C8J-2 | 4 | px 628-642 x 412-424: a weed on the lit pavement before the store is a black blot, 36 / 29: Hi_Green_Feet is one mesh for the whole plaza and reads its light at (5, 1.6, 41.5), an unlit place (Assets/ | repaired (FR-744) |
| C8J-3 | 4 | px 0-47 x 184-235 (vending 865-897 x 207, north_plaza 870-896 x 232): thin light line alon: Window at x 7.14..9.26 in Hi_DeckShell has a chart of its own (uv2 0.935..0.959 x 0.744..0.764); its upper r | accepted: a light line two texels wide over one window, cause not proven |
| C8J-4 | 4 | E px 176-193 x 214-226: a small cream square at the end of the blind, 31 against 17-24, an: E: the lowest slats still read the thin chart at uv2 v 0.998 (0.08 to 0.10), the upper ones the ceiling (0.0 | accepted, as the critic says |
| C8J-5 | 4 | px 225-245 x 405-435, 303-332 x 405-440, 145-160 x 480-505: dry clumps at the fence look l: WDry (uv px 1538-2046 x 547-1023, wider than high) on two crossed cards 0.3 to 0.4 m high, at 7 m in this re | repaired (FR-744) |
| C8I-1 | 2 | 366-385,248-287: the white drinks machine in the hall is a black block (side 13/18/27 even: Proven from the baked data. BuildProbes sets probes at x -3.9 every 3 m from z -31.4 (StationBuilder.Lights. | repaired (FR-740) |
| C8I-2 | 3 | 360-490,395-540: yellow rectangle on the polished floor (101/97/67 beside 73/77/79), under: Calculated and equal to the picture: the hanging sign (HangingPair exit_east / exit_west, Deck.cs:512, z -16 | repaired (FR-741) |
| C8I-3 | 3 | 455-583,0-45: two black rectangles with a hard front edge on the ceiling (23 beside 54), b: Mixed_Island_StairFoot (x 35, y 4.10) stands 15 cm under the centre beam (underside 4.25). The light has Uni | repaired (FR-742) |
| C8I-4 | 3 | 581-604,303-317: the lit area map is the brightest thing of the arrival view (median 173 e: StandingCase(... 'areamap') in PlazaLife.cs:90 uses the shared material ArtLit with full emission; new with  | repaired (FR-743) |
| C8I-5 | 4 | 378-398,374-384 and 582-590,378-386: two tufts of weeds on the way through the island read: PlazaWeeds, 13 to 27 cm high, dark cards on the brightest ground of the view, 11 m away (PlazaLife.cs Weeds, | repaired (FR-744) |
| C8I-6 | 4 | 485-497,478-540: pale strip (58 of 255) in the 7 cm slot between the two machines, 13 to 1: The floor under and between the machines holds the light of the floor before them: the slot is narrower than | repaired (FR-745) |
| C8T-1 | 2 | whole room of a train that stands at the platform: Proven by measurement; not new (g4 had it, but no picture from inside a standing train existed). The same car is 1.7 to 3.7 times as bright (all but  | repaired (FR-747) |
| C8T-2 | 4 | road under the lamp over the level crossing, x 128-143, z -27 to -10.3: Proven in the new lightmap (Higashi_Station_Night, page 1; Evening the same page): road at the kerb under the lamp 0.43 at night | accepted: a strip of 12 pixels at most, from where a player can stand |
| C8T-3 | 4 | bench px (52-80, 143-170), n_door (593-612, 195-218), n_seat (357-378, 30-55): one house w: Proven. scenery_far_night.png x 141-166, y 170-200 (even 50-60). FR-693 took the three white walls only (tab | repaired (FR-748) |
| C8T-4 | 4 | px (150-230, 183-248): the ring in front of the player has ten corners, 0.7 m away: Proven. CarriageBuilder.Mesh.cs:669 StrapMesh(priority, fine): seg = fine ? 14 : 10, and StrapsAllMesh (line 683) ta | repaired (FR-745) |
| C9B-1 | 3 | x 253-298, y 432-449: the farther arrow sticker, local (3.1, 5.8): Olive green now, about (165,145,70), the nearer one (170,125,75); in g4 both cream. Not proven. Ruled out: vertex colour (all four st | kept: only on the evening's light page, not at night; not worth a bake |
| C9B-2 | 4 | x 526-600, y 445, local (6.6, 8.0): dark patch in the aisle with one straight lower edge: Luma 42 -> 61 over about 10 rows (g4: 54 -> 65). The edge was there before; it is stronger because the dead bo | kept: reads as the shadow of a bench |
| C9D-1 | 2 | x 690-740, y 208-296, repair patch on the retaining wall: Unity takes the queue back. IW_Bldg_WallMarks and IW_Cafe_WallMarks are Standard with _Mode 2 (Fade); the editor's check of Standard materials | repaired (FR-755) |
| C9D-2 | 3 | x 555-785, y 383-473, leaf drift lying free on the paving: The dark ground under the leaves (mould 0.40, 290 leaves) closes the cell; at 5 m the picture of the cell is averaged to one brown. Contrast  | repaired (FR-756) |
| C9D-3 | 4 | x 640-800, y 340-385, sunlit part of the counter: Sun on light oak under gain and bloom; the lamps were not the cause of this part. | kept: a sun patch on a counter may be white |
| C9A-1 | 3 | box (551,383)-(786,471), leaf drift lying free on the plaza (CRESCENT, middle (362.5, 15.5: FR-732 filled the drift cell with dark broken leaf down to its lower border: 75 % of the lowest texel row of | repaired (FR-753) |
| C9A-2 | 4 | (572,20)-(596,170), scaffold net under the lamp: some eight larger holes of the net are left as black dots; sheet still pale (81 of 255) because the lamp hangs 2.9 m from it | kept: a few dots on the net under a lamp |
| C9A-3 | 4 | (0,95)-(35,170), lettered board behind the net at the left edge: the net is dense now and covers the letters, only white fragments show through; before it was a dot screen, also unreadable | kept |
| C9A-4 | 4 | walk_020 (525,230)-(630,310) low things at the house foot: now nearly black, before faintly grey; probably another light probe since FR-710 and the new bake, not proven | kept |
| C9H-1 | 4 | px 28-125 x 235-295 (panes) and 165-193 x 232-330 (open door): the room of the standing tr: RoomGlow 0.45 (Assets/Game/Editor/Rail/CarriageBuilder.Materials.cs:92). FR-747 calculated a skin of 45 to 5 | repaired (FR-757) |
| C9H-2 | 4 | px 468-480 x 437-480, the slot between the red and the blue machine: a pale strip of about: FR-745 closed the slot of 7 cm (narrower than a light texel) only at Iwatsuki. Both pairs before Higashi sti | kept: with another bake move the machine in StationBuilder.Higashi.Plaza.cs by 6 cm (-1.8 to -1.86, -1.1 to -1.04) |
| C9I-1 | 4 | p1_empty 244-256,242-276: white side of the island machine 38 -> 99 while the bins before : not proven: probably the probes that are left stand before the lit fronts, so the side gets light of the fro | kept: one side of one machine at night |
| C9I-2 | 4 | 350-500,480-530: track before the head lamps only 22 of 255: strength of the lamps' light on the track (FR-748) | kept: HeadAtNight 3 is an option |
| C9N-1 | 4 | spawn_crossing (0,258)-(125,322) van: FR-709: door lamp ends before the middle of a parked car, so the car's one probe gets only sky light. Van 9.8 -> 3.5 of 255 | kept: parked cars belong in the dark, only the false orange is gone |
| C9N-2 | 4 | mean of 24 pictures: route 1 is 12.19 -> 11.62 (calculated -0.25, measured -0.57), so the soft check walk_night in Tools/rebuild_all.sh line 118 (12.5 +- 0.5, route 1 only) changes from PASS to FAIL.  | repaired (FR-754) |
| C9N-3 | 4 | (905,40)-(928,320), right side of the striped pole: fill of R02 is a cone now (FR-702), the side of the pole away from it gets no light | kept |
| C9O-1 | 4 | everything that lives on bounced light: ceilings, partition, aircon box, fridge, cupboards: probably the bounce of the lit materials (emission), which keeps the night's 0.1 and is not multiplied back; | kept: same place, 10 to 19 % darker; value for another night bake: LATE_BOUNCE 2.5 |
| C9O-2 | 3 | whole view: mean 6.3 -> 5.4, share below 6 of 255 59 -> 68 %. Shade of the middle lamp x 3: FR-751 takes light from the third cone's bounce, and shade and chairs lived on it too: chair x 0.8 as displa | kept: readable; value for another night bake: first street cone 7.0 |
| C9O-3 | 4 | x 936-960 y 477-505, right edge: handle of the hot-water tower (cafe_dress.py back_bar, tu: steel before (91/68/46), black now (30/18/11), in both light states, so not a lamp. Likely: Int_BarProps got | kept |
| C9O-4 | 4 | x 526-600, y about 445: the dark patch in the aisle with one straight lower edge (C9B-2): the same place as in the evening, step 28 -> 45 (evening 41 -> 61) | kept: the same as C9B-2 |
| C9T-1 | 4 | Higashi px (0-370, 200-340): row of windows of the standing train: Side effect of FR-747, measured. Window panes seen from the platform against the steel skin: Higashi evening 91 -> 66 beside 72-74, n | repaired (FR-757) |
| CL-1 | 2 | CN: after 22:00 the café goes dark while the player can still see it, in the first half second of a taxi fade | fixed (FIX5, FR-408) |
| CL-2 | 3 | CN: the sight test treats the invisible boundary boxes as walls, so the café can close in front of a player who looks at it from behind the south-west road works | fixed (FIX5, FR-408); the gap of about 3 m beside the road works in the south-west is still open |
| CL-3 | 3 | CN: a save made in the evening scene inside the café at 22:00 or later loads into the closed, dark, locked café | fixed (FIX5, FR-409) |
| CL-4 | 3 | CN: two rules for 'inside': the running game keeps the café open for a player on the threshold, a load of the same moment closes it | fixed (FIX5, FR-409) |
| CL-5 | 3 | LO: on Low graphics benches, bins, bicycle racks and wheel stops now vanish at 30 m (60 m before) | fixed (FIX7, FR-422) |
| CL-6 | 3 | LO: an incremental build can keep old shadow casters, because only a number somebody must remember to raise guards against it | fixed (FIX7, FR-421) |
| F34-1 | 3 | First card: a press of Enter, Space or A to skip the notice switches 'Reduce screen effects' on | fixed by the lead |
| F34-2 | 4 | Feed: 'last train already went by' is posted at 00:41, but the last train passes at 00:49 | fixed by the lead |
| J8-1 | 3 | gr_willow evening: The trunk of the willow is lit as a hard wedge above a black foot | repaired (FR-700) |
| J8-2 | 3 | gr_mound_foot evening: The grove is lit evenly green and no lamp is in the picture | repaired: the lamp hangs on the house front now and is seen (FR-701) |
| J8-3 | 3 | spawn_mound, li_lamp, st_lane_corner: The lamp light on the wall ends with a hard edge | repaired (FR-702, FR-703) |
| J8-4 | 3 | st_backdrop_row, spawn_crossing: Barrier and sign of the level crossing are lost in the dark | repaired (FR-704) |
| J8-5 | 3 | li_vending evening: The white upper wall down the street is burnt out | repaired (FR-705) |
| J8-6 | 4 | five evening views: A clump of weeds by the railway road glows | repaired: weaker lamp with a bowl one can see (FR-706) |
| J8-7 | 4 | st_shop_doll: The lamp light on the shutter stops hard; a bare bulb seems to hang behind the glass | repaired (FR-707, FR-717) |
| J8-8 | 3 | li_plaza night: Nothing can be read in the front of the picture | repaired: one post lamp by the bench (FR-708) |
| J8-9 | 3 | spawn_crossing night: The parked van is flat orange | repaired (FR-709) |
| J8-10 | 3 | gr_parked_cars night: The wheel stops glow like blue tubes | repaired (FR-710) |
| J8-11 | 3 | gr_shrine_gate evening: Stretched stone on risers and border, a loose handrail post, floating papers | repaired (FR-711) |
| J8-12 | 3 | gr_shrine_steps: The house wall is one large plain surface with a crude bright window frame | repaired (FR-712) |
| J8-13 | 3 | st_railroad evening: A tall sign is an unreadable speckle | repaired: it was the net of a scaffold (FR-713) |
| J8-14 | 4 | st_r122_long evening: A sign strip is an empty white bar | repaired (FR-714) |
| J8-15 | 4 | li_vending evening: The row of machines hovers over the kerb; a dark block stands before the red one | repaired (FR-715, FR-718) |
| J8-16 | 4 | st_scaffold_cafe evening: A bluish strip above the café sign without a light source | repaired (FR-716) |
| J8-17 | 4 | gr_vending night: The cans on the shelves flicker into stripes, specks hang above the machines | accepted: grain and smear of the fixed filter; the specks are the insects at the lamp |
| J8-18 | 3 | in_booths, in_tables evening: Blotchy shadows on the café floor that fit no furniture | repaired: soft rims of the ceiling spots (FR-720) |
| J8-19 | 3 | in_front evening: A green stain on the café floor | repaired: it was the mirrored exit sign (FR-721) |
| J8-20 | 4 | in_queue evening: Arrows and patches of sheen on the floor are too bright | repaired (FR-722) |
| J8-21 | 3 | in_behindbar night: A purple patch with a hard edge on the floor, a big white box without details | repaired (FR-723, FR-724) |
| J8-22 | 4 | in_booths night: The ceiling glows without a source | repaired (FR-725, FR-751) |
| J8-23 | 4 | in_yard night: The lamp is lit by half | repaired (FR-726) |
| J8-24 | 4 | in_kitchen, in_staff evening: Pan highlight burnt out, a loose mark under the fan | repaired (FR-728) |
| J8-25 | 4 | six café views evening: The café is cosy and evenly lit | one lamp by the staff door is dead now (FR-727); more would lose what the judges praise |
| J8-26 | 2 | spawn_mound, st_lane_corner day: A pale patch with a cut-out edge on the wall | repaired (FR-730, FR-731, FR-752) |
| J8-27 | 3 | gr_plaza_trees, spawn_plaza day: Leaf litter like a flat stippled sticker | repaired (FR-732) |
| J8-28 | 3 | li_axis, st_start, spawn_plaza, spawn_crossing day: White halo and burnt-out clouds | repaired (FR-733) |
| J8-29 | 4 | gr_lane_lot day: Weeds too yellow | repaired (FR-734) |
| J8-30 | 3 | in_window day: The counter top is burnt out | repaired as far as the lamps go (FR-735) |
| J8-31 | 4 | spawn_crossing day: The crossing signal is lost against the houses | accepted: seen against the sun |
| J8-32 | 4 | night views: Foregrounds sink into plain black | accepted: true blacks are wanted; li_plaza got a lamp |
| J8-33 | 4 | evening and night: Light pools on the road without a lamp in the picture | accepted: all have a real lamp just outside the picture (list in r8/c8light_result.md) |
| R10S-1 | 2 | Higashi: the lamp of the telephone box is baked from inside the box's ceiling, so it lights nothing | repaired (6f69e360) |
| R10S-2 | 3 | Higashi: the new rain pipe on the north wall runs down in front of a window | repaired (6f69e360) |
| R10S-3 | 4 | Iwatsuki: the lowest wire of the plaza's power line goes through the roof slab of the bike park | repaired (6f69e360) |
| R10S-4 | 4 | Higashi: the lamp over the level crossing lights a cut-out rectangle of road | accepted: see C8T-2 |
| R10T-1 | 3 | rebuild_all.sh --check fails, so verify_all.sh fails: the two new picture generators have no place in the rebuild order | repaired (6f69e360) |
| R11L-1 | 3 | The new broken-render mark has a dead straight vertical edge | repaired (FR-752) |
| R11L-2 | 3 | cafe.json does not hold FR-735: the window counter lamps still burn at 0.48 by day | done with the last rebuild: cafe.json is written again |
| R11L-3 | 4 | The estimate of the walk means was calculated on wrong inputs; corrected it gives the same result | numbers of the review used |
| R11T-1 | 3 | The merge into the main tree stops: three generated files are changed there and in the merge | done: the merge keeps a copy and takes the branch's file |
| R11T-2 | 3 | The committed cafe.json lacks FR-735: the three counter lamps at the window burn by day at 0.48 instead of 0.16 | done with the last rebuild |
| R11T-3 | 4 | Night: the lamp at the kitchen pass stands 2 cm in front of the fridge with a source of 5 cm radius | repaired (FR-751) |
| R2G-1 | 3 | Loading in place a save that has no object states for this time of day keeps the abandoned run's doors, locks, drawers and lights | fixed (FIX3) |
| R2G-2 | 3 | Rental scooter with an empty battery: the app says 'In a free slot at ' with no port and does not say that the ride can end here | fixed (FIX3) |
| R2X-1 | 2 | The lettering on the community bus is drawn as black boxes: its cut-out material was moved to a shader that has no cut-out | fixed (FIX4) |
| R2X-2 | 3 | Texture memory is 17 % higher in the materials of the registries, over the round's own limit of 5 %, and no decision row accepts it | reduced to +4.9 %, the rest accepted (FR-254, FIX4) |
| R2X-3 | 3 | The new wall calendars in the shops show August 2026, the game is set in August 2025 | fixed (FIX4) |
| R2X-4 | 3 | Estate agent's window: 10 of 19 cards have a price that cannot belong to them | fixed (FIX4) |
| R2X-5 | 4 | Contact shadows, signal light and lit doors are still renewed with EditorUtility.CopySerialized, which FR-227 dropped for meshes | fixed (FIX4) |
| R2X-6 | 4 | One look rule matches no material any more and warns in every build | fixed (FIX4) |
| R2P-1 | 2 | With the phone in the hand nothing in the world can be used, and nothing says so: no dot, no line, E is dead | fixed (FIX3) |
| R2P-2 | 2 | The timed autosave stands still while the phone is in the hand | fixed (FIX3) |
| R2P-3 | 2 | Quitting loses everything since the last save, and nothing tells the player where or how to save | fixed (FIX3) |
| R2P-4 | 2 | The first messages give a door code, a shutter key and a sticking switch; none of them exists, and after 19:20 the cafe is locked | café open and lit until 22:00 (Melvin 2026-12-22, package CN); door code, shutter key and switch: question for Melvin |
| R2P-5 | 2 | Pad: on the bike and scooter the left stick forward does nothing, and no line ever names the riding keys | fixed (FIX3) |
| R2P-6 | 3 | An order slip 'Written at 20:12' lies in the cafe at 18:05 | fixed (FIX3) |
| R2P-7 | 3 | The feed's 'posted ago' is fixed text, now visible, and contradicts the clock | fixed (FIX3) |
| R2P-8 | 3 | The map in the hand shows a button that does nothing | fixed (FIX3) |
| R2P-9 | 3 | The photosensitivity card points to an option that cannot be reached before the effect is on the screen | fixed (FIX3) |
| R2P-10 | 3 | Money and port names are written in several ways | fixed (FIX3) |
| R2P-11 | 3 | The quit box prints brackets inside brackets | fixed (FIX3) |
| R2P-12 | 3 | The town-life playtest paper no longer fits the game | fixed (FIX3) |
| R2P-13 | 4 | Play time has two formats | fixed (FIX3) |
| R3A-1 | 2 | Riding the community bus is silent: boarding mutes the bus's engine and road sound and nothing takes its place | fixed (FIX6, FR-410); levels computed, not heard yet |
| R3A-2 | 3 | In a closed car, taxi or bus the street bed and the traffic are as loud as outside | fixed (FIX6, FR-411); levels computed, not heard yet |
| R3A-3 | 3 | No insect at all from about 19:08 to 19:30, and species fall silent long before their planned end | fixed (FIX6, FR-412); levels computed, not heard yet |
| R3A-4 | 3 | The town's lit vending machines, air conditioners and pole transformers make no sound: their emitters stand in the layout but no code reads them | fixed (FIX6, FR-413); levels computed, not heard yet |
| R3A-5 | 3 | Every way out of play cuts the sound hard, and from the pause menu the old street plays again at full level on black | fixed (FIX6, FR-414) |
| R3A-6 | 3 | Stations have no insects: the crickets or cicadas stop at the scene border and come back when the player returns | fixed (FIX6, FR-415); levels computed, not heard yet |
| R3A-7 | 3 | The same rail-joint sample, same pitch and same level, about 190 times in a three-minute ride | fixed (FIX6, FR-416) |
| R3A-8 | 3 | The 82 s night drone starts again on every load into the night town | fixed (FIX6, FR-417) |
| R3A-9 | 4 | Idea: let the insects stop | built and switched off (FIX6, FR-418); the owner decides (HUMAN_TODO Q9) |
| R3F-1 | 2 | With Interact on a side button of the mouse no item can be taken: 'Keep' ignores every mouse button | fixed (FIX5, FR-400) |
| R3F-2 | 2 | Plugging in headphones (or any change of the output device) silences the town bed, the room hum and the menu drone until the next scene load (to confirm on Windows) | fixed (FIX5, FR-401); the owner checks it on Windows |
| R3F-3 | 3 | 'Mute when the window is not focused' does not hold when a scene loads in the background | fixed (FIX5, FR-402); the owner checks it on Windows |
| R3F-4 | 3 | Pausing while walking forward puts the cursor on 'Quit game' and lets it run through the list | fixed (FIX5, FR-403) |
| R3F-5 | 4 | Idea: a platform that is open over 04:00 gets no more trains | fixed (FIX5, FR-404) |
| R3F-6 | 4 | Idea: the scooter app writes '1,2 km' on a German Windows, every other text '1.2 km' | fixed (FIX5, FR-405) |
| R3F-7 | 4 | Idea: if the settings file cannot be written the player never learns it | fixed (FIX5, FR-406) |
| R3F-8 | 4 | Idea: Alt+Tab may raise the phone, Alt+Enter may press the focused menu row | fixed (FIX5, FR-407); the owner checks it on Windows |
| R4B-1 | 4 | IwMeshTrim's table says the window shader never reads tangents; it does (latent, no mesh is hit today) | fixed (Q8) |
| R4B-2 | 4 | In the player the texture coordinates of streets, kerbs and walls are rounded to 16 bits; far from the origin the textures shift and stretch, and no Editor picture shows it | fixed (Q8, FR-502) |
| R4F-1 | 2 | No way out: from the outside stairs of the flats on the mound lane the player walks onto the neighbours' roofs and drops into closed front yards | fixed (Q1, FR-430..439: parapets, boundary, check_ways_back.py) |
| R4L-1 | 3 | Closed café: the lamp body of the corridor's motion sensor stays black while its light burns | fixed (Q7) |
| R4L-2 | 4 | Day town: the two bulkhead lamps in the café's yard glow without giving light | fixed (Q7) |
| R4L-3 | 4 | A quick bake or a bake with trial values in the real evening or day town passes every gate and can be shipped | fixed (Q8) |
| R4V-1 | 2 | From the saddle the player sees his own arms as hollow stumps with a torn sleeve ring floating round them | fixed (Q4, FR-460..) |
| R4V-2 | 2 | The knees of the cyclist and of the player on the bicycle end in torn spikes | fixed (Q4) |
| R4V-3 | 3 | The bus passenger with the phone puts his elbow through the outer wall of the bus | fixed (Q4) |
| R4V-4 | 3 | The woman on the rear bus seat stands with her shins through the platform, the tips of her shoes come out of its front | fixed (Q4) |
| R4V-5 | 4 | Bats of the lane fly through houses | fixed (Q4) |
| R4V-6 | 2 | The shrine's timber is inside out: tie beam of the torii, posts, sills, rails, steps, roof edge of the hall and the frame of the offertory box are pitch black | fixed (Q3, FR-450; winding.py guards it) |
| R4R-1 | 2 | A glowing line of sky runs along the foot of both railway fences, over the whole line, in all four station scenes | fixed (Q6, FR-480..) |
| R4R-2 | 3 | Evening stations get the night pattern of the ceiling tubes: about half of the canopy tubes are dark (both times share one mesh file) | fixed (Q6) |
| R4R-3 | 3 | The printed timetables on the platforms and in the halls show invented times that contradict the boards and the trains | fixed (Q5; station_art.py --check) |
| R4R-4 | 4 | The new destination displays on the train always say 普通 Local, also on the four section express trains | fixed (Q5: the display shows the destination only) |
| R4M-1 | 3 | After a scene change the phone's dock marks Messages although another app is open | fixed (Q8) |
| R4M-2 | 4 | The Feed's dark top edge is never on the phone | fixed (Q8) |
| R4M-3 | 4 | The test of the 'Settings are not saved' line does not test a sub page | fixed (Q8) |
| R4A-1 | 4 | Four of the six air conditioner outdoor units are silent | fixed (Q1) |
| R4A-2 | 4 | The joints of a second train cut the faint tail of the departure melody at Iwatsuki station | fixed (Q8) |
| R4S-1 | 2 | The whole-town rebuild stops at the clearance check: umbrella stand pr_p4_020 (P4) against the new porch step of b_rrd_02 (P3) | fixed (Q1) |
| R4S-2 | 2 | P6's garden shrubs and ivy stand in the gates, on car pads and where there is no wall: P6 took a wall line without its openings | fixed (Q3, FR-451) |
| R4S-3 | 3 | Stretched lettering behind two shop windows | fixed (Q1) |
| R4S-4 | 4 | The hall behind lit door glass looks like a person | fixed (Q1) |
| R4S-5 | 4 | Notice 'today's business is over' hangs on shutters in the morning | fixed (Q1) |
| R4S-6 | 3 | A concrete car pad lies half across the lane at its bend | fixed (Q1) |
| R4T-1 | 3 | An oncoming car that swings out for a bicycle drives through the car that passes the standing bus | fixed (Q8) |
| R4T-2 | 4 | The soak rows about the timetable bus depend on the colour a traffic light has by chance | fixed (Q8) |
| R5C-1 | 4 | The corridor's sensor lamp of the closed café still burns at the evening's strength (FR-497 left it out) | fixed (FR-513) |
| R5C-2 | 4 | Lamp bodies and mirrored lamps in the closed café keep the evening's brightness when a wall switch is turned on | fixed (r5screens) |
| R5D-1 | 3 | HANDOVER.md is one graphics round behind the code | fixed (r5docs) |
| R5D-2 | 3 | VISUAL_LOG.md does not know graphics round 3 | fixed (r5docs) |
| R5D-3 | 3 | LIGHTING.md contradicts itself and the code after round 3 | fixed (r5docs) |
| R5D-4 | 4 | WORLD.md: layout schema, shader table and helper table lack the round 3 parts | fixed (r5docs) |
| R5D-5 | 3 | HUMAN_TODO Q1 leaves two of the cafe's own contradictions out | fixed (r5docs) |
| R5D-6 | 3 | HUMAN_TODO part 1 does not know round 3 | fixed (r5docs) |
| R5D-7 | 4 | CLAUDE_MD_PROPOSAL.md names a branch that is not on GitHub | fixed (r5docs) |
| R5D-8 | 4 | The number blocks at the head of the FR table end at P10 | fixed (r5docs) |
| R5D-9 | 4 | HANDOVER's order for the view from the train renders all 44 pictures again | fixed (r5docs) |
| R5D-10 | 4 | PLAN.md and GRAPHICS_LOOP.md name files that do not exist | fixed (r5docs) |
| R5G-1 | 3 | The moth of the phone box now hangs in the air in front of the door | fixed (FR-513) |
| R5G-2 | 4 | The place plate in the phone box names the station square, but the box stands at the museum | fixed (r5screens) |
| R5G-3 | 4 | Edges of the furniture in the glass hall fray when seen from close by | fixed (r5screens) |
| R5M-1 | 2 | The whole-game rebuild stops at its first step: the layout check refuses two of the new wall lamps | fixed (FR-512) |
| R5M-2 | 4 | The wear map of the town is still the one of the layout before this round | fixed (FR-512) |
| R5M-3 | 4 | The figure data files (.npz) are binaries outside Git LFS | fixed (FR-512) |
| R5V-1 | 3 | R4V-1 is cured only while the bar is straight: the whole arm up to the shoulder turns with the bar, so at a turned bar the outer arm ends as a white capsule in the open air at ordinary look angles | fixed (r5arms) |
| R5R-1 | 3 | The player walks through the three bicycles in front of the cafe on the north plaza of Higashi-Iwatsuki | fixed (r5rail) |
| R5R-2 | 3 | Higashi-Iwatsuki still hangs the maps of Iwatsuki: 'you are here' at 岩槻駅, and 当駅 on 岩槻 in the route map | fixed (r5rail) |
| R5H-1 | 2 | 13 binary .npz source meshes are plain git blobs, not Git LFS (hard rule 6) | fixed (FR-512) |
| R5H-2 | 4 | The build ships a machine path and the owner's first name | fixed (r5screens) |
| R5H-3 | 4 | The credits page in the game names works it does not use and leaves out two that it does | fixed (r5screens) |
| R5H-4 | 4 | Graphics round 3: the +2 % budget is exceeded at Higashi and no decision accepts it | fixed (r5docs) |
| R5H-5 | 4 | WORLD.md still states the old triangle budget | fixed (r5docs) |
| R5U-1 | 3 | The digits under the phone's app icons do not follow the player's keys | fixed (r5screens) |
| R5U-2 | 4 | Inspect view and taxi list keep the old key name after a rebind in the pause menu | fixed (r5screens) |
| R5U-3 | 4 | Two station prompts lose their end when Interact has a longer key name | fixed (r5screens) |
| R5U-4 | 4 | Two wrong spellings in English lines | fixed (r5screens) |
| R5A-1 | 3 | Grass, earth and fallen leaves sound like pavement: 29 % of the ground the player can reach plays the wrong footstep set | fixed (FR-510) |
| R5A-2 | 4 | The new outdoor unit on the café front (FR-494) is silent, while every other unit in the town now hums (FR-437) | fixed (FR-513) |
| R5A-3 | 4 | The drinks machines of both stations are now the street's machines (FR-483), but silent | fixed (r5rail) |
| R5A-4 | 4 | Committed town sound profile is not what the generator writes (nothing to hear) | fixed (generated files) |
| R5S-1 | 2 | The new lamp under the willow turns the flower ring into a ring of embers; the tree itself stays almost black | fixed (FR-509) |
| R5S-2 | 3 | Older, in no ledger: props stand inside each other, one of them beside the cafe: a bicycle right through a flower box; twin letter boxes; two sheds | fixed (FR-511, r5tools) |
| R6G-1 | 3 | LIGHTING.md 14.2 still gives the willow lamp and the lamp kinds of before c4lamps; check_docs passes all the same | fixed (LIGHTING.md, check_docs.py) |
| R6G-2 | 4 | check_houses.py (light round windows, black plates, cable hooks) runs only after the bakes | fixed (rebuild_all.sh) |
| R6M-1 | 4 | paper and climbing sign of one pole now in one plane | accepted: 140 cm² of paper and sign on one pole, millimetres apart |
| R6M-2 | 4 | a few leaves of the moved tree at the mound lane go through the balcony of b_mlse_08 | accepted: half of what it was at the old place |
| R7-1 | 3 | The generated light meshes go into git as plain text, not into LFS | fixed (.gitattributes) |
| R7-2 | 4 | 21 materials of the old bus passengers and the old taxi driver are left over | done: 25 unused materials and meshes and 55 old light files removed |
| R7-3 | 4 | Two project settings changed without a DECISIONS row | fixed (FR-87) |
| R7-4 | 4 | A save of main made in the café after 22:00 in the evening town wakes in the closed, dark café | fixed (FR-609) |
| R7-5 | 4 | An applied patch file is still in the papers | fixed |
| R7-6 | 4 | The owner's first name stands in three new code comments and in many papers | fixed in the new comments; the papers stay as they are in a private repository |
| R8-1 | 2 | The new light on the frame of a lit window (FR-619) is built once for EVERY wall that lies in the line of the window, not only for the one that holds it | fixed (FR-654, FR-655) |
| R8-2 | 2 | FR-613 makes the light on the electric poles coarser and does not give them the gap it promises | fixed (FR-648) |
| R8-3 | 3 | The check "a dark pane mirrors at most 0.6 of the sky head on" (FR-618) tests only the material's number | fixed (FR-649) |
| R8-4 | 4 | Two papers do not match the code | fixed |
| R8-5 | 4 | run() sets `fill` but never takes it away | fixed (FR-652) |
| R9A-1 | 4 | LIGHTING.md does not know three of the last changes to the day light | repaired (LIGHTING.md, DECISIONS.md) |
| R9P-1 | 3 | PR draft: the counts of rounds, areas, picture checks and packages are out of date | repaired (papers) |
| R9P-2 | 3 | HUMAN_TODO 'Look at these first', place 9: `bus next` finds no bus when the places are done in order | repaired (papers) |
| R9P-3 | 3 | HUMAN_TODO: the lists to do first do not say how to start the game | repaired (papers) |
| R9P-4 | 3 | HANDOVER: state, folders and row numbers are behind the merged state; the town-only rule is lost | repaired (papers) |
| R9P-5 | 3 | WORLD.md contradicts the shader and LIGHTING 14.3 on the light round windows; lamp fields and four checks are missing | repaired (papers) |
| R9P-6 | 3 | DECISIONS: 24 replaced or changed FR rows are not marked | repaired (papers) |
| R9P-7 | 4 | REVIEW_LOG and VISUAL_LOG lack the third picture check | repaired (papers) |
| R9P-8 | 3 | LOOK_LOG has no walk row of the merged town since graphics round 1 | repaired (papers) |
| R9P-9 | 3 | The owner's rule 'no story on your own' stands in no paper a new session must read | repaired (papers) |
| R9P-10 | 4 | README names the pad buttons Back / Start, the game shows View / Menu | repaired (papers) |
| R9P-11 | 4 | LIGHTING.md lacks FR-657, FR-659, FR-660 and has an old number of light probes | repaired (papers) |
| R9P-12 | 4 | Tools/README says seven unit-test suites (is eight, lightmap_uv is missing); Tools/world/README says 824 buildings (is 839, FR-596) | repaired (papers) |
| R9P-13 | 4 | CLAUDE_MD_PROPOSAL: no hard rule lost, but its table lacks four papers | repaired (papers) |
| R9P-14 | 4 | Design/FullReview/PLAN.md:31 'five were made' | repaired (papers) |
| R9P-15 | 4 | The owner has to fetch two .bat files out of the repository | repaired (papers) |
| R9W-1 | 3 | Town trains judder: their smoothed time is a float in seconds of the day, so in the evening and at night it moves only in whole 7.8 ms steps | repaired (FR-662) |
| R9W-2 | 3 | A locked save picture costs the whole save | repaired (FR-663) |
| R9W-3 | 4 | Touchpads and free-running wheels: every small scroll event counts as a whole notch | repaired (FR-664) |
