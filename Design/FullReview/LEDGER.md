# Ledger of the full pass (phase FR)

Written by `Tools/fr_ledger.py` from `findings/`, `verify/`, `packages/` and `ledger_notes.json`. Do not edit by hand.

| Id | Sev | Verdict | Same as | What | Package | State / reason |
|---|---|---|---|---|---|---|
| 01-1 | 2 | confirmed |  | Loading a save or returning to the title during the train's 14 s pull-out is hijacked by the ride | A |  |
| 01-2 | 2 | confirmed | 11-4 | Doors, drawers, light switches, the locked rattle, pickups and inspecting are completely silent | G |  |
| 01-3 | 2 | confirmed |  | A hinged door that opens toward the player stops after a few degrees, claims to be open, and never continues | G |  |
| 01-4 | 2 | question | 13-2 | The night and day town (and the closed night cafe) cannot be reached in the game, and the light never follows the clock | A, G |  |
| 01-5 | 3 | confirmed |  | The bike refuses to be mounted without a word while the prompt says 'Ride'; the scooter gives the wrong reason | C |  |
| 01-6 | 3 | confirmed |  | Sprinting down the station stairs loses footsteps, head bob and sprint FOV, more so at high frame rates | G |  |
| 01-7 | 3 | confirmed | 14-5 | After midnight the save header, loading card and receipts show the wrong date | G |  |
| 01-8 | 4 | question | 13-17 | The pockets hold 6 items, 7 exist, and nothing can ever be put down | G |  |
| 01-9 | 3 | confirmed | 13-14 | Loading a save while sitting on a platform bench leaves the player stuck in the sitting state | A |  |
| 01-10 | 3 | confirmed |  | Nothing tells the player that the bike and the scooters need a held key | G |  |
| 01-11 | 3 | confirmed |  | Losing window focus during a loading card or a fade is forgotten; the game then runs unattended | F |  |
| 01-12 | 3 | confirmed |  | A save that cannot be read, or comes from a newer version, is shown as 'Empty' and overwritten without a question | G |  |
| 01-13 | 3 | confirmed |  | Taxi and bus end any Scripted mode, also one they did not start | D |  |
| 01-14 | 3 | needs_unity |  | The timed autosave does all its work in one frame (extra camera render, GPU read-back, PNG, two save files) | G |  |
| 01-15 | 3 | confirmed |  | Fail-safe for black screens: one exception during a save or a load leaves the game black and locked | G |  |
| 02-1 | 1 | confirmed | 14-1 | The shipped builds contain CC BY recordings without any credit, and the in-game credits page points to a file that is not there. | F |  |
| 02-2 | 2 | confirmed |  | The six station and carriage scenes were not rebuilt after the scooter phase: their phone has three apps, not four, and their options lack three rows. | H |  |
| 02-3 | 2 | confirmed |  | When a menu page is opened again, two rows are highlighted at the same time. | F |  |
| 02-4 | 2 | confirmed |  | The mouse wheel barely scrolls long option pages while the pointer rests on the list. | F |  |
| 02-5 | 2 | confirmed |  | The options 'Speaker names' and 'Sound captions' do nothing. | F |  |
| 02-6 | 2 | confirmed |  | Prompts always show keyboard and mouse keys, also when the player uses a gamepad, and no page lists the pad buttons. | G |  |
| 02-7 | 2 | confirmed |  | Changing the resolution needs a confirmation for every single step through the list. | F |  |
| 02-8 | 3 | confirmed |  | Every player is asked at first launch to allow the microphone, but nothing in the game uses it. | F |  |
| 02-9 | 4 | confirmed_changed |  | 'Reduce screen effects' does not cover the death effect, although the photosensitivity notice says it turns the flicker off. | F |  |
| 02-10 | 3 | confirmed |  | A key can be given to two actions that work at the same time, because conflicts are checked only inside one key group. | F |  |
| 02-11 | 3 | confirmed |  | Once 'Phone focus' is moved off the right mouse button it cannot be set back to it, and the notice shows internal names. | F |  |
| 02-12 | 3 | confirmed |  | 'Reset to defaults' on the Display page changes the screen mode without the Keep / Revert box and leaves the page half updated. | F |  |
| 02-13 | 3 | needs_unity |  | 'Windowed' with the resolution 'Native' opens a window as large as the whole desktop. | F |  |
| 02-14 | 3 | confirmed |  | Train announcements ignore the subtitle box for the Japanese line, and long ones overlap at 'Extra large'. | B |  |
| 02-15 | 3 | confirmed_changed |  | Some control options work on foot but not while riding. | G |  |
| 02-16 | 3 | confirmed |  | Nothing on the Load page tells a mouse player how to delete a save. | F |  |
| 02-17 | 3 | needs_unity |  | There is no picture of the real main menu over the town, only over a flat grey test background. |  | round 2: capture of the real menu after the scenes are rebuilt |
| 02-18 | 4 | question |  | The menu still looks like a prototype in three places. | F |  |
| 02-19 | 4 | confirmed |  | The gamepad has no settings of its own. | F |  |
| 03-1 | 2 | confirmed |  | Scooter port C stands behind the invisible world boundary and cannot be reached | C |  |
| 03-2 | 2 | confirmed |  | Like, comment and share counts in Sukima and the key digits 1-4 under the dock are never drawn | J |  |
| 03-3 | 2 | confirmed |  | In the station and carriage scenes the map shows the player in the middle of the town with false routes | J |  |
| 03-4 | 2 | confirmed |  | The map says 'No walking route: road works' for Iwatsuki Station, but the station is open and is reached on foot | J |  |
| 03-5 | 3 | confirmed |  | Place triggers and discovered places fire in the rail scenes with station coordinates | J |  |
| 03-6 | 3 | confirmed |  | Noriba 'Route' to the station port gives a 300 m walk to the hoarding and never arrives | C |  |
| 03-7 | 3 | confirmed |  | The thread list is not sorted by the newest message | J |  |
| 03-8 | 3 | confirmed |  | Typing dots appear for a message that will be cancelled | J |  |
| 03-9 | 3 | question |  | Time skips do not move messages, reservations or the scooter meter | A, J |  |
| 03-10 | 3 | confirmed |  | Phone in hand: an open question blocks scrolling and the way back to the list | J |  |
| 03-11 | 3 | confirmed |  | The destination picker stays open in hand, where it cannot be used | J |  |
| 03-12 | 3 | confirmed_changed |  | Without a mouse the phone is only half usable since the in-hand default | J |  |
| 03-13 | 3 | confirmed |  | Next-bus strip: Japanese destinations and 14-unit text | J |  |
| 03-14 | 3 | question |  | Map labels are Japanese, tiny and turn upside down in hand | J |  |
| 03-15 | 3 | confirmed |  | The UI stress test skips exactly those texts that TextMesh Pro has dropped | F |  |
| 03-16 | 3 | needs_unity |  | The phone screen is clipped straight while the phone leans | J |  |
| 03-17 | 3 | confirmed |  | Both map pictures are loaded uncompressed although a scene uses one | J |  |
| 03-18 | 4 | question |  | Sukima: what is missing for a believable video feed | J |  |
| 03-19 | 4 | question |  | 'Home' on the map leads to an empty lot |  | question for Melvin, stays as it is until then |
| 03-V1 | 3 | confirmed |  | Every phone text and icon under a stencil Mask gets a stencil material variant; check that the RectMask2D of the nested lists still clips. | J |  |
| 04-1 | 2 | confirmed |  | Getting off in a port slot whose left neighbour is occupied puts the player on top of that scooter, 1.05 m above the ground. | C |  |
| 04-2 | 2 | confirmed |  | After renting, the throttle does nothing: scooters dock nose-in and the front probe sees the port rail, and nothing says that you must back out with S. | C |  |
| 04-3 | 2 | confirmed | 04-1 | Getting off next to a low wall, fence, planter or parked bicycle can put the player on top of it, and from there into a closed yard. | C |  |
| 04-4 | 2 | confirmed |  | The port signs do not work: the text is mirrored for the arriving player, the post runs through the plate, and the letters shine through walls and in the dark. | C |  |
| 04-5 | 2 | confirmed |  | Parking a rental in a slot snaps the view and the scooter round by up to 40 degrees in a single frame. | C |  |
| 04-6 | 3 | confirmed |  | Holding W against a wall or car makes the vehicle creep forward into it, and rolling back has no check behind the rear wheel. | C |  |
| 04-7 | 3 | confirmed |  | The mouse-steering option depends on the frame rate and lets go of the bar as soon as the mouse stops. | C |  |
| 04-8 | 3 | confirmed |  | Kerb jolt, basket rattle and the scooter's slow-down on kerbs depend on frame rate and vanish at high fps or low speed. | C |  |
| 04-9 | 3 | confirmed |  | Loading a save charges every docked scooter by the whole play time. | C |  |
| 04-10 | 3 | confirmed |  | The scooter's handlebar always swings fully, no matter how little you steer. | C |  |
| 04-11 | 3 | question |  | Turning is much sharper and quicker than on a real bicycle: up to 0.6 g and 76-87 degrees per second with one key tap. | C |  |
| 04-12 | 3 | confirmed |  | Pushing a broken bike: it can be let go behind a fence, and it is dragged along when you board a taxi, bus or car. | C |  |
| 04-13 | 3 | confirmed |  | Getting off a rental away from a port never says that the meter keeps running, and riding never shows its keys. | C |  |
| 04-14 | 3 | confirmed_changed |  | Locked scooters show a key prompt for something you cannot do: 'E  Sign up in Noriba first', 'E  In use'. | C, G |  |
| 04-15 | 3 | question | 03-9 | Receipts can contradict themselves: the clock times jump with skipped time, the minutes and the fare do not. | C |  |
| 04-16 | 3 | confirmed |  | Bell and horn can be hammered without pause, and three small touches of the bike plan were never built. | C |  |
| 04-17 | 3 | confirmed |  | No capture shows anyone riding, so hands, legs, lamp glow and camera on the move were never looked at in the engine. | C |  |
| 04-18 | 4 | question |  | Idea: show where your bike and your rental stand on the map. |  | idea, offered |
| 04-19 | 4 | question |  | Idea: reserving a scooter has no purpose, because nobody else ever takes one. |  | idea, offered |
| 04-20 | 4 | question |  | Idea: one-key back out and turn round for tight lanes. |  | idea, offered |
| 04-V1 | 3 | confirmed |  | After the decision on port C's place (03-1); together with the new captures of 04-4. | C |  |
| 05-1 | 2 | question | 13-1 | The community bus can never be ridden, or even seen, in the shipped game: every new game starts after the last bus and the next service is about 61 real hours away. |  | done with 13-1 |
| 05-2 | 2 | confirmed |  | The taxi only works westwards: no called taxi can ever take the player to the museum, almost none to the café, and from home every destination says 'No route there'. | D |  |
| 05-3 | 2 | confirmed |  | A taxi called from the museum, the bell tower or the east road never comes: after 3-8 minutes the game says 'No taxi available', every time. | D |  |
| 05-4 | 2 | confirmed_changed |  | A called taxi takes 3-8 real minutes with no waiting time shown, stops up to 86 m away with nothing marking the spot, and leaves without a word. | D |  |
| 05-5 | 2 | confirmed_changed |  | The map offers 'Call a taxi' for Iwatsuki Station and the bell tower, but the taxi then has neither of them in its list; the station switch looks for a scene file that do | D |  |
| 05-6 | 3 | confirmed_changed |  | All cars stop behind a waiting taxi and never pass it, so R122 westbound jams for as long as the taxi stands there. | D |  |
| 05-7 | 3 | question | 13-9 | Taxi and bus take no money while the train does: 'Tap card' on the bus beeps with the same IC card but its balance never changes. | B, D |  |
| 05-8 | 3 | question |  | The taxi meter never moves: every possible ride in the town is shorter than the start distance, so the fare is always 500 yen hailed or 1,000 yen called. |  | kept: real tariff (recommended option) |
| 05-9 | 3 | confirmed | 14-5 | After midnight the taxi receipt prints yesterday's date, while the bus calendar already counts the new day. | D, G |  |
| 05-10 | 3 | confirmed |  | The lift and the taxi / bus use two copies of the same get-in / get-out code, and each copy lacks fixes the other one has. | D |  |
| 05-11 | 3 | question |  | Question for Melvin: no player action starts a car lift, both lifts are disabled placeholders; which events should start one, or should the lift stay out of the game for  |  | story: left to Melvin |
| 05-12 | 3 | confirmed |  | No test asks whether a taxi can actually be used: the station check always passes, and nothing covers reach, spawn places or pick-up distance per place. | D |  |
| 05-13 | 4 | question |  | Let the player read the timetable on the bus poles: it is the only thing the stops offer in the evening, and it is too dark to read. | D |  |
| 05-V1 | 3 | confirmed |  | New. Solved by the same line as 05-5. | D |  |
| 06-1 | 2 | confirmed |  | On every departure board in both stations the destination is printed over the last digit of the departure time, so the time cannot be read | B |  |
| 06-2 | 2 | confirmed |  | All station lamps, LED ceiling panels, lit windows and gate / machine screens are dark: their emission is switched off in the material files | B |  |
| 06-3 | 2 | confirmed_changed |  | The ride shows the same 128 m of scenery 24 times, with the same level crossing every 5.8 seconds | A |  |
| 06-4 | 2 | confirmed | 03-3 | In the stations and in the carriage the phone map shows the player at a wrong place in the middle of town and plans routes from there | J |  |
| 06-5 | 2 | confirmed |  | A player who stays seated until the train arrives stands up as a crouching figure and walks on at 0.9 m/s until C is pressed | A |  |
| 06-6 | 3 | confirmed | 03-5 | Place triggers and 'discovered' places of the town fire inside the station scenes | J |  |
| 06-7 | 3 | confirmed |  | After 'Wait for the next train' the arrival chime and announcement can be missing | A |  |
| 06-8 | 3 | confirmed_changed |  | At 東岩槻 the bench skip stops at a train in the wrong direction in 40 % of cases | A |  |
| 06-9 | 3 | confirmed |  | A gate shuts again after a paid tap when the player takes a small step back, and the card then counts as inside | B |  |
| 06-10 | 3 | confirmed_changed |  | If the scene change at the end of the ride is refused, the player stays in the carriage for good | A |  |
| 06-11 | 3 | confirmed |  | The middle handrail of the wide street stairs is not solid; at 岩槻 it stands exactly on the player's straight way in | B |  |
| 06-12 | 3 | confirmed |  | Between the roof and the side walls of all four street stairs there is an open wedge, up to 0.28 m high, through which the sky shows | B |  |
| 06-13 | 3 | confirmed |  | The 岩槻 forecourt is nearly black and has no lit station name, so an arriving player does not see where the entrance is | B |  |
| 06-14 | 3 | confirmed_changed |  | Turning back at once after arriving on the 岩槻 forecourt does nothing at the town edge | A |  |
| 06-15 | 3 | confirmed_changed |  | Platforms are as bright at night as in the evening, or brighter | B |  |
| 06-16 | 3 | confirmed |  | No test uses a gate, a door, the bench skip, a seat or a board the way a player does | A, B |  |
| 06-17 | 4 | confirmed_changed |  | Nothing tells the player that the wait can be skipped | A |  |
| 07-1 | 2 | confirmed |  | New Game starts the player in the middle of the westbound lane of Route 122; cars stop and honk within half a minute | E, I |  |
| 07-2 | 2 | confirmed |  | All westbound traffic ends as a standing queue at the closed level crossing; whoever looks at it collects the whole town's cars there (TL-31 only fixed this out of sight) | E |  |
| 07-3 | 2 | confirmed |  | Cars at the closed crossing vanish in plain view: the 'hidden' test is one single ray, and a pole or sign in front of it is enough | E |  |
| 07-4 | 2 | confirmed |  | No normal-size car, minivan or taxi ever drives east on Route 122 or Prefectural Road 2 | E |  |
| 07-5 | 2 | question | 13-2 | The town's clock and its light drift apart for good: traffic, headlights, cicadas and trains follow the clock, the light, the sky and the café do not | A, G |  |
| 07-6 | 3 | confirmed |  | At both signal junctions the stop lines are painted on the wrong half of the road | I |  |
| 07-7 | 3 | confirmed |  | Three of the ten place beats sit in houses behind the street; the shutter can never be heard from any street | E |  |
| 07-8 | 3 | confirmed |  | The street is empty after New Game and after a load, and the main menu picture never has a car | E |  |
| 07-9 | 3 | confirmed |  | Place beats block themselves: an entry during a pause is used up, and the same kind of beat can never play twice in a row, however long ago it was | E |  |
| 07-10 | 3 | question |  | After 23:30 only two of the ten beats can play, and nine of ten have a single recording |  | after the crickets of 11-16, offered |
| 07-11 | 3 | confirmed |  | One car that wants to turn right into the narrow lane_a holds up all eastbound traffic for up to two minutes | E |  |
| 07-12 | 3 | confirmed |  | Cars twitch by up to 5 degrees when they come out of a turn | E |  |
| 07-13 | 3 | confirmed |  | No test runs the real spawn and removal code with a viewer, and the busy-town test removes waiting cars at once | E |  |
| 07-14 | 4 | question |  | The rail road and lane_a are empty about three quarters of the time |  | measured again after 07-2 |
| 07-15 | 4 | question |  | The temple bell and the 17:00 chime never ring in a normal game |  | done with 13-1 |
| 07-16 | 3 | confirmed |  | The playtest list asks Melvin to stand on the track, but the player cannot get there |  | documents, at the end |
| 11-1 | 1 | confirmed | 14-1 | CC BY cicada recordings ship without any attribution; the credits page says all sounds are our own synthesis and points to a file that no build contains | F, K |  |
| 11-2 | 2 | confirmed |  | Ticket gate alarm is louder than the big jump scare, and the normal gate beep is 17 dB over the evening bed | A |  |
| 11-3 | 2 | confirmed_changed |  | A passing train at the level crossing goes over full scale (up to +2.6 dBTP) and is 18-20 dB over the bed | E |  |
| 11-4 | 2 | confirmed |  | All doors, sliding doors, drawers, light switches and pickups are silent; the event for the sounds has no listener | G, K |  |
| 11-5 | 2 | confirmed |  | Inside the cafe the full outdoor bed and street traffic play on, and there is no room tone, fridge or machine sound | E, K |  |
| 11-6 | 2 | confirmed |  | In the train carriage the rolling noise and the motor come from one point in the middle of the car: on a bench they sit almost completely in one ear | A |  |
| 11-7 | 3 | confirmed |  | The station concourse has no indoor sound: concourse_room and platform_hum are made, credited and wired but never played | A |  |
| 11-8 | 3 | confirmed |  | 40 clips of taxi, bus and station have no import rule: they load and decode on the main thread at first use | K |  |
| 11-9 | 3 | confirmed | 14-13 | 44 own-synthesis clips (bike 12, share 9, transit 23) have no CREDITS.md row | K |  |
| 11-10 | 3 | confirmed_changed |  | Same action, very different level: taxi door 11 dB quieter than the car door, taxi indicator nearly inaudible, bus doors at R_E+19 | D |  |
| 11-11 | 3 | confirmed |  | Train motor sound jumps by 12-14 dB in one frame when the acceleration ends and is cut off just before standstill | A, C, D, E |  |
| 11-12 | 4 | rejected |  | The scooter plays its lock beep on every dismount and again when the rental ends |  | rejected: planned behaviour |
| 11-13 | 3 | confirmed | 07-9 | A place beat is lost when the player enters its zone during the pause between beats | E |  |
| 11-14 | 3 | question |  | The phone is silent except for the notification | K |  |
| 11-15 | 4 | confirmed_changed |  | Engine, road, bike, scooter and radio loops keep playing in the PreScare and Death snapshots | C, D |  |
| 11-16 | 4 | question |  | Night town without insects: add a seeded cricket bed for 19:30 to 04:30 | E, K |  |
| 11-17 | 4 | confirmed |  | One committed level table and mix check for the whole game instead of six separate checkers | K |  |
| 12-1 | 2 | confirmed_changed |  | Twenty town-wide meshes are drawn completely in every view, every shadow cascade and every lamp shadow map | I |  |
| 12-2 | 2 | confirmed |  | The LOD setting is a leftover 0.3 from Unity's 'Very Low' preset, so riders vanish at about 30 m and cars turn into a 20-triangle box at 15 m | H |  |
| 12-3 | 2 | confirmed |  | Nothing is culled behind houses: no occlusion data exists, although only about a tenth of what is submitted can be seen | H |  |
| 12-4 | 2 | confirmed_changed |  | 1,918 small props and plants have no draw distance: weeds and flower pots are drawn, with sun shadows, up to 1000 m and 150 m away | H |  |
| 12-5 | 3 | needs_unity |  | The town uses 424 materials and nearly five material slots per object, and the repeated props can neither be instanced nor batched well |  | decided by the draw-call count of 12-6 |
| 12-6 | 3 | confirmed |  | Rendering cost has never been measured: every stored performance run has 0 draw calls, and the owner's script cannot count them in a release build | H |  |
| 12-7 | 3 | confirmed_changed |  | Flat things on the ground cast sun and lamp shadows: road markings, gratings, ground decals and lots | H |  |
| 12-8 | 3 | confirmed_changed |  | The graphics options hardly reach the expensive parts: 'Low' saves triangles by only 18 percent, and the costly effects cannot be turned off | F |  |
| 12-9 | 3 | confirmed |  | Each of the eight parked rental scooters is 16 to 18 separate moving objects with no simpler version for distance | C |  |
| 12-10 | 3 | confirmed_changed |  | The 1.24 GB build stores the whole town once per time of day, uncompressed, and nobody has broken the size down | H |  |
| 12-11 | 4 | confirmed_changed |  | Evening and night use eleven reflection probes with strength zero, which cost texture reads and split batches for no visible effect | H |  |
| 12-12 | 4 | question |  | Idea: choose the graphics level on the first start from the graphics card, and show the frame rate in the options |  | idea, offered |
| 12-V1 | 2 | confirmed | 15-1 | Any frame-rate report from the builds of 2026-12-20 measures this defect, not the town. | H |  |
| 13-1 | 2 | question |  | The community bus can never be ridden in the release build: every new game starts 22 minutes after the last bus, on a Friday, and the clock runs in real time |  | done: FR-1, new game starts at 17:58 (Melvin) |
| 13-2 | 2 | question |  | The night town and the day town, and everything that only happens there, cannot be reached in the release build, and the light never follows the clock | A, G |  |
| 13-3 | 2 | confirmed_changed |  | Sitting on a platform bench, any click in the phone or E in the pockets also starts 'wait for the next train' and jumps the clock | A |  |
| 13-4 | 2 | confirmed | 03-3 | In the stations and on the train the phone map treats station coordinates as town coordinates and shows the player somewhere in town | J |  |
| 13-5 | 2 | confirmed |  | The station and the whole train ride are hidden: the way in is a side gap round a building-site fence, and the phone tells the player there is no way | I, J |  |
| 13-6 | 2 | confirmed_changed |  | The game never tells a new player a single control or what to do first | F, G |  |
| 13-7 | 3 | confirmed_changed |  | A player who runs out of money at Higashi-Iwatsuki cannot leave it any more | B |  |
| 13-8 | 3 | confirmed_changed |  | At two of the four bus poles the bus stops, opens its doors and does not let the player on, without a word; the map leads exactly to one of them | D, J |  |
| 13-9 | 3 | question |  | Three systems treat money in three ways: the train and the Higashi taxi take it, the town taxi, the bus and the scooter only pretend to | B, D |  |
| 13-10 | 3 | confirmed |  | Every on-screen notice stays 2.2 seconds, whatever its length; the station staff's sentences cannot be read in that time | A, G |  |
| 13-11 | 3 | confirmed_changed |  | Ride prompts such as 'E  Pay' stay on screen while the phone is in the hand, but E is ignored | G |  |
| 13-12 | 3 | confirmed |  | 'Stop here' in the taxi can do nothing and say nothing | D |  |
| 13-13 | 3 | confirmed | 05-4 | A called taxi takes 3 to 8 real minutes, shows no time, and is dropped without a word when the player walks away | D |  |
| 13-14 | 3 | confirmed | 01-9 | Loading a save in the same scene while sitting on a bench leaves the player 'seated' at the new place | A |  |
| 13-15 | 3 | confirmed |  | The timed autosave stores no place: its row in the load list names none, and the loading card then says 'Honcho' even for a save made in a station | G |  |
| 13-16 | 3 | confirmed | 03-13 | The English map shows the bus destinations only in Japanese | J |  |
| 13-17 | 3 | confirmed_changed | 01-8 | The pockets hold six things, seven can already be taken, and nothing can be put away | G |  |
| 13-18 | 3 | confirmed_changed |  | No test plays two systems at once, which is where the bugs above are |  | round 2: seam tests |
| 13-19 | 4 | question |  | Three map destinations have nothing to do there, and home is an empty lot: what is the player meant to find? |  | question for Melvin |
| 13-20 | 4 | question | 13-2 | A way to let time pass | A, G |  |
| 14-1 | 1 | confirmed |  | The delivered game contains CC BY recordings and OFL fonts but names no CC BY author and ships no licence text, and the credits page points to a file that is not there | F, H, K |  |
| 14-2 | 2 | confirmed |  | 七里 station is romanised 'Shichiri'; the real station is Nanasato, and the kana beside it already says ななさと | B |  |
| 14-3 | 2 | confirmed |  | The café's rota, wall calendar, newspaper and festival poster use the weekdays of August 2026; the game is set on Friday 15 August 2025 | I |  |
| 14-4 | 2 | confirmed_changed |  | Developer notes '(placeholder)' and '[placeholder: team names]' are shown to the player | G |  |
| 14-5 | 3 | confirmed | 01-7 | After midnight the save line, load page, loading card and taxi or bus receipt show the new time with the old date | G |  |
| 14-6 | 3 | confirmed_changed |  | The allergy table in the café is cut off, overprinted and wrong (toast without wheat, pudding without milk) | I |  |
| 14-7 | 3 | confirmed |  | The rubbish point sign does not use Saitama City's words | I |  |
| 14-8 | 3 | question |  | 'Sukima' is the name of an existing Japanese manga app |  | question for Melvin |
| 14-9 | 3 | confirmed |  | The seal shop sign 石田印房 is the name of a real shop in Saitama prefecture | I |  |
| 14-10 | 4 | confirmed_changed |  | The same shop names repeat within sight: 鍵の岡本 three times, seven others twice | I |  |
| 14-11 | 4 | confirmed_changed |  | Small Japanese corrections on signs, papers and one announcement | I |  |
| 14-12 | 3 | confirmed |  | TextMesh Pro's EmojiOne sample sprites are in every build and not in CREDITS.md | H |  |
| 14-13 | 3 | confirmed |  | CREDITS.md has no rows for the bike, scooter, bus and taxi, map and phone files | K |  |
| 14-14 | 4 | confirmed |  | English prompts: the same IC card action has two names, and one message is not English | B |  |
| 14-15 | 3 | question |  | The café's papers and messages contradict each other; Melvin has to say what is meant |  | story data: question for Melvin |
| 15-1 | 2 | confirmed_changed |  | The café's baked lights, reflection probes and night shutters lost their bake on 2026-12-20 in all three town scenes, because the re-assembly for the bike, scooter and ta | H |  |
| 15-2 | 3 | confirmed |  | No test plays the assembled town from the menu, so New Game, Continue, loading across scenes, the real café, the taxi, the bus and the scooter are never run the way a pla |  | round 2: town smoke run |
| 15-3 | 3 | confirmed_changed |  | A run that throws exceptions still counts as passed: neither the log guard nor any test driver looks for them. | H |  |
| 15-4 | 3 | confirmed_changed |  | The game build succeeds when scenes are missing, not assembled or not baked. | H |  |
| 15-5 | 3 | confirmed |  | There is no command that rebuilds or checks everything, and the rebuild order is spread over eight hand-over sections that contradict each other. | H |  |
| 15-6 | 3 | confirmed |  | Every build is 'v0.1' with Unity's default icon, so a report from a playtest cannot be matched to a build. | H |  |
| 15-7 | 3 | confirmed |  | The README, which is the first thing seen on GitHub, says there is no game. |  | documents, at the end |
| 15-8 | 3 | confirmed |  | HANDOVER and the world readmes state things that are no longer true, at the places a new session reads first. |  | documents, at the end |
| 15-9 | 3 | question |  | CLAUDE.md spends its 25 KB on finished branches and Look Lab numbers and does not say how to rebuild or check the game. |  | question for Melvin |
| 15-10 | 3 | confirmed |  | The task list for Melvin is broken: from H20 on the columns do not match, and H26-H46 stand in the listening table. |  | documents, at the end |
| 15-11 | 3 | confirmed |  | The café clearance check cannot run in the documented Python environment, and the café build only prints a warning about it. | H |  |
| 15-12 | 3 | confirmed_changed |  | A few checks cannot fail or test their own copy of the code. | H |  |
| 15-13 | 3 | confirmed |  | An older build script still makes an incomplete game, and the hand-over names it as the player build. | H |  |
| 15-14 | 3 | question |  | The repository is 6.6 GB plus a 5.8 GB checkout, and half of that is superseded audio test renders. |  | question for Melvin |
| 15-15 | 3 | confirmed_changed |  | There are four offline compile checks, three of them stale; the one that works is not the one the hand-over recommends. | H |  |
| 15-16 | 4 | confirmed |  | The test suites copy the same helpers and scene bench, and every phase added its own patch batch with the same open / replace / save code. |  | round 2, only where tests are touched anyway |
