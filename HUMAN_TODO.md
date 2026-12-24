# HUMAN_TODO

What only the owner can do: play, listen, look, decide. Claude does everything else and ticks items here when told.
For each item one short line is enough: the number and "ok", or what felt wrong. The H-numbers stay the same as before, so older documents still fit.

- **First:** twelve questions and ten places. If you have little time, do only these two lists.
- **Part 1:** the whole playtest, in the order of a play session.
- **Part 2:** more about the twelve questions, then the small questions. Until you answer, the game stays as it is today.
- **Part 3:** other things only you can do. **Part 4:** optional. **Part 5:** done. **Part 6:** the listening table of the Look Lab (H10).

## Questions for you

"Yes" means: do what I recommend. A line such as "Q2 yes, Q9 no" is enough.

**You can answer these now:**

| No. | Question | I recommend | The game today |
|---|---|---|---|
| Q2 | The first messages on the phone name a door code, a shutter key and a light switch that sticks. Shall I build them, or change the messages? | Build the three small things: they are the first task a player will try | None of the three exists. The back door opens with a key from your locker, every switch works at the first press |
| Q1 | The papers in the café do not agree with the messages: different closing times, two names for the manager, wrong dates. Is any of that on purpose? | Let all papers follow the message "you lock up at 22:00" and give the manager one name | The café closes at 22:00. The papers still say 19:00 or 21:00 |
| Q3 | "Home" on the phone map is an empty plot of land. Shall I take it off the map until a house stands there? | Yes, also off the taxi's list. The shrine and the museum stay on the map as places to walk to | A taxi drives you to the empty plot, your bike is parked there. At the shrine and the museum there is nothing to do |
| Q18 | Only one ticket machine works in each station; the others are out of order or switched off. Do you like that? | Keep it, it makes the stations look used | Three machines at 岩槻 and two at 東岩槻, one of them works in each |
| Q22 | Shall the roads be damp after a summer shower, with long reflections of the lamps? It is the strongest change of the picture that is left, but it changes the weather of your story. | Not now | The roads are dry |
| Q9 | Shall the crickets at night go silent now and then for some seconds, in three dark places? Nothing else happens. | Leave it off, unless you like it: listen to it once (console `hush`, at night) | They never stop. The silence is built but switched off |
| Q5 | Who shall take money from the player? | Leave it until the player earns wages, then let everybody take it | Bus, train and the taxi at 東岩槻 take money. The taxi in the town only gives a receipt, the rental scooter only shows the price |
| Q14 | Five ideas: your bike and rental scooter on the map, scooters that other people take, one key to turn the bike round in a narrow lane, picture quality chosen by the graphics card, more sounds from houses late at night. Which do you want? | The bike and scooter on the map now, the rest later | None of them is built |
| Q4 | The clip app on the phone is called "Sukima". A real Japanese manga app has that name. Which name do you want instead? | Any other name before the game is published. Search the app stores for your favourite first | It is still called "Sukima" |

**You can answer these after you have played:**

| No. | Question | I recommend | The game today |
|---|---|---|---|
| Q19 | Does the town look right: brightness, lamps, night sky, the light round lit windows, the shine on the cars? | Leave it as it is, unless a place bothers you. Then name the place | The average brightness of evening and night is set to the numbers of the look report. No person has judged the new pictures yet |
| Q20 | Do the sounds sound right: insects, machines, station, bus, bike, café? | Leave them, and name only what is too loud, too quiet or wrong | The levels are computed. No person has judged them by ear yet |
| Q21 | Does it feel right in the hand: the phone while walking, the steering of bike and scooter, the view that turns back to the road, the leaning? | Leave it. For most of this there is already a switch under Options | As built, with calmer steering at speed |

The small questions are in part 2.

## Look at these first

Ten places. How to unzip and start the game: part 1, "Set-up". **On foot:** open the phone map in its large view (hold the right mouse button), choose the place as destination and follow the line. **Faster:** the console of the development build (key left of 1, or F1); the commands are in the last column.

| | Place | What to look at | On foot | Console |
|---|---|---|---|---|
| 1 | Route 122, the start | Light on the walls round the lit windows, shine and dirt on the cars, people in the cars. Too dark, too bright? | A new game starts here | `spawn start` |
| 2 | The café | First from across the street: front and upper floor. Then inside: bar, kitchen, back yard | Map: Yotaka Coffee | |
| 3 | The square in front of the doll museum | The telephone box, the willow with its lamp, the glass hall, the benches, leaves on the ground | Map: Iwatsuki Ningyo Museum | `spawn plaza` |
| 4 | The shrine and the road by the railway | The steps and the wood of the shrine; the long wall with pipes, ivy and a torn poster; the damaged fence; the tracks behind it | Map: Atago Shrine, then the road between the hill and the railway | `spawn mound` |
| 5 | The level crossing | Barriers, bell, the passing train | From place 4 along the railway to the north-east | `spawn crossing`, then `train east` |
| 6 | The train | The view from the window on both sides, once in the evening and once at night. Does it look like a real ride? | Map: Iwatsuki Station; charge your card at the machine that works | |
| 7 | 東岩槻 station | Platform, and the square on the north side: shops, trees, bicycles | One stop with the train | |
| 8 | Bike and rental scooter | Look down at your arms and hands, then turn the bar as far as it goes | Bike: "Home" on the map. Scooter: phone, key 4 | `bike tp` for the bike, `share tp a` for the scooter |
| 9 | The bus | A seat at the window: posts, passengers, lamps, the street outside | One of the two bus stops on the map. The last bus leaves the museum at 18:17: go there first, right after New Game | first `clock 18:10`, then `bus next`: it moves the clock to two minutes before the bus (after 18:14 it only says "no more buses today") |
| 10 | The night | The sky, the lanes, the square; after 22:00 the café with its roller curtains down | Play on after 19:20 and walk into 岩槻 station and back | `clock 19:25`, then into the station and back; at the café `cafe closed` |

## Part 1: the playtest, in the order of a play session

> `PLACEHOLDER(FR-final)`: name and place of the zip files of phase FR (made with `Game.EditorTools.GameBuild.BuildWindows`, once without and once with `-ftfDev`, then `python3 Tools/unity/zip_split.py`). Until then the builds in the project's `builds` folder are older than this list.

**Set-up.** Take the development build (it has the dev console: key left of 1, or F1). Unzip all parts into one folder, start `Iwatsuki.exe`, choose New Game. The game starts at 17:58 on Friday 15 August.
One game minute is one real minute. With the console you can jump: type `clock 21:55`. **The light changes only at a load:** walk into the station and back to the town, or load a save.
More detail for single parts: `Design/Bike/PLAYTEST.md`, `Design/Scooter/PLAYTEST.md`, `Design/CarRides/PLAYTEST.md`, `Design/TownLife/PLAYTEST.md`.
You can do it in four sittings: A (20 minutes), B (one evening, about 90 minutes), C (one trip, 20 minutes), D (one night, 20 minutes).

### A. The PC and the menus

| No. | Do this | Tell me |
|---|---|---|
| A1 (H20) | Start the game on your PC, look at the title picture, open all option pages and the phone once | Does it start? Do texts or buttons overlap? Frame rate? |
| A2 | Options > Display: window mode "Windowed" with resolution "Native", then back. Alt+Tab away and back, Alt+Enter on a menu row | Is the title bar visible, is nothing under the taskbar? No phone comes up and no row is chosen by these keys? |
| A3 | Options > Audio: "Mute when the window is not focused" on, load a save, change to another window at once. Later, in the evening town, in the main menu and in the station hall: pull the headphones out and put them back in | Silent until you come back? Do street, hum and music go on after the headphones? |
| A4 | Quality Low, Medium, High, one after another, in a street with lamps | Does Low still look right? Do small things (pots, bottles, weeds) appear in front of you while you walk? |
| A5 | Use a gamepad for ten minutes | Do the hints name the right buttons? Is the left stick good on the bike and scooter, or does it push too early? |
| A6 | First start of a new player: the three cards at the start | Clear? Too much to read? |

### B. One evening (17:58 to 19:20)

| No. | Do this | Tell me |
|---|---|---|
| B1 (H19) | Walk along Route 122 from the start place, look at doors, shop windows, signs, drinks machines, the people in the cars | Does it read as Iwatsuki? Lamp colours, sky, faces and hands: right or strange? The light round lit windows and the line of light on the cars: right or too strong? |
| B2 (H25) | Stay outside at 18:00 (bell), and stand still for a moment at 18:40, 19:15 and 19:30 | The bell rings far away? Does one kind of insect hand over to the next without a gap? Is one of them too loud? |
| B3 (H31) | Tab: phone in the hand while walking; hold the right mouse button for the large view; read and answer the messages, watch clips, open the map | Natural? Can you still see the road? Does "puts the phone away" at a door or a car make sense? Its own sounds (up, down, tap): question Q10 |
| B4 (H44, H45, H46) | Be at the bus stop of the doll museum (岩槻人形博物館, the map shows it) before 18:17, ride to 本町三丁目: tap the card, press a stop button, get off | Does the bus appear out of nothing? Stop, bus and signs: look right? Sound: like sitting in a diesel bus? Gears, brake, doors, chime, coins, rattle; is the street quiet enough inside? |
| B5 (H32, H33) | Ride the bike from home to the café and back | Steering is calmer now at speed: too calm, right, or still nervous? Lean and wider view: comfortable? Your arms and hands when you look down and when you turn the bar? Tyre, chain, ticks, wind, brakes, bell: do they start and stop softly? |
| B6 (H21) | The café in the evening: every room, behind the bar, kitchen, yard, back door. Open doors and drawers, use switches, take a thing, look at it close, read a notice | Does it look like a real café that is used? Light, glass, doors that swing. Sounds and room tone (fridge, fan): too loud, too quiet, wrong? |
| B7 | Sit on the staff room bench, "Rest and save", then load the save | Is the picture of the save right? Does the game stop for a moment when it saves by itself? Does the sound go out and come back softly at the load? |
| B8 (H38, H39) | Rental scooter: phone, key 4, sign up, rent at port A (coin park, Route 122 west), ride to the port in the coin park on Prefectural Road 2, return it, photo, receipt | Is the app easy? Speed, steering, kerbs? Your arms and hands? Motor, beeps, horn, stand: right level? |
| B9 (H44) | Call a taxi on the map: it comes in 1 to 2 minutes, a green pin shows where. Ride, "Stop here", pay, receipt. Also stop one in the street with E when 空車 is lit | Anything confusing? Is the street quiet enough inside? |
| B10 (H29) | Stand at the signal of Route 122 for some minutes; stand in the road; try Options > Display > Town traffic Low and High | Cars believable? Horn after about 6 s fair? |
| B11 (H28) | Walk past the houses. Console `beats` lists the sounds, `beat <id>` plays one | Neighbours, TV, kitchen, dog, wind chime, shutter: believable, right level? Some stand at other houses now |
| B12 | Look closely for five minutes: the shrine; the doll shops on Prefectural Road 2; the convenience store; the lane by the mound, where you stand a minute under its lamp (midges, an old tube that stutters); the drinks machines (moths, a gecko); the scaffold on the station road; the noodle shop; the telephone box at the museum (the telephone is only a model, you cannot use it) | Does anything flicker, look like a glitch, or draw the eye too much? Are holes in fences and leaves and their shadows clean? |

### C. One trip by train (any time before the last train)

| No. | Do this | Tell me |
|---|---|---|
| C1 (H41) | Walk west into 岩槻 station, charge the card, touch in, find the platform, sit and wait, ride to 東岩槻, look out of the window on both sides, touch out, come back. Two of the three ticket machines at 岩槻 and one of the two at 東岩槻 are out of order or switched off on purpose | Anything confusing or stuck? The view from the window: like a real ride, or does it repeat? Both stations: bright enough, too bright, strange colours? The area map in each hall: does it show where you stand? |
| C2 (H42) | Listen on the way: plaza against street, hall, gates (three beeps), platform hum, drinks machines, brakes, chime, melody, inside the car | Too loud, too soft, wrong? Do the rail joints still sound like one line? |
| C3 | Once more after the last train: the taxi at 東岩槻 | Does it bring you home? |

### D. One night (from 19:20)

| No. | Do this | Tell me |
|---|---|---|
| D1 (H21) | Set `clock 19:25`, load the town again, look at the café from across the street, then go in | It is open until 22:00. Bright enough or too bright? |
| D2 (H19) | Walk both main streets, the shrine and the lanes; turn quickly at house corners | Too dark, too bright, or right? Name the places. The clouds in the night sky: real? Does anything vanish or appear at the edge of a wall? |
| D3 (H25) | Stand still in a dark lane, then go near a drinks machine | Night crickets: question Q9. The machine hums at arm's length and is gone after about ten steps? |
| D4 (H21) | `clock 21:55`, walk far away from the café, wait until 22:00, come back | Now it is closed and dark; only the lamp over the back door burns on. The front with its roller curtains and the upper floor: do they look real? Did you see it change? (You should not) |

### E. With the console only

| No. | Do this | Tell me |
|---|---|---|
| E1 (H30) | `spawn crossing`, then `train east` or `train west 5` | Bell, barriers, arrows, passing train: right look, right level near and at 100 m? (You cannot get onto the track; that is right) |
| E2 (H35, H36) | `ride here`: a car stops for you. Get in, belt, window, radio, get out | Seat view, fades, sounds |
| E3 (H25) | `clock 16:59`, wait for the chime at 17:00; `clock 10:00` for the day cicadas | Do they sound far away and real? |

### F. Measure (leave mouse and keyboard alone while it runs)

| No. | Do this | Send me |
|---|---|---|
| F1 | Copy `render_census.bat` (it lies beside the zip files; in the project: `Tools/game/`) next to `Iwatsuki.exe` of the **development** build, double-click (4 minutes) | the folder `perf_results` |
| F2 (H26) | Copy `perf_walk.bat` (it lies beside the zip files too) next to `Iwatsuki.exe` of the **release** build, double-click (12 minutes) | the folder `perf_results` |

## Part 2: questions

### More about the twelve questions

- **Q1, the café's papers** (finding 14-15, R5D-5). What does not agree today:
  - Closing time: the message says 22:00. The door and the window say 7:00-21:00 (last order 20:30). The notice for 13 to 16 August says 10:00-19:00, and the notice for the staff says 19:00 too.
  - The staff plan gives the new worker the 15th off; that is the first day of the game. The late shift ends at 21:45.
  - "Manager Saeki" stands on the papers, "Sugiura (manager)" writes the messages. Mori is called sick in a message, but is not on the plan.
  - Dates: the picture of the security camera is from 11 August, the last line of the fridge list from the 12th. The game begins on the 15th.

  With a "yes" I write: door and window 7:00-22:00 (last order 21:30), notices "open until 22:00", the new worker on duty on the 15th, one manager's name, Mori on the plan, camera 15 August, fridge list up to the evening of the 14th. It is a change of pictures and their English texts, the light need not be baked again. Which name shall the manager have?
- **Q2, the first messages** (R2P-4). The door code is 2-0-8-6; the shutter key lies "in the staff room locker, top shelf"; the switch "by the staff door sticks, press it twice". Building the three is code. Changing the messages is only text.
- **Q3, "Home"** (03-19, 13-19). Your bike stands on that plot. It can stay there, or move, for example to the coin park on Route 122.
- **Q4, the clip app** (14-8). The name stands in the app and in a few of its texts; it is changed in one step.
- **Q5, money** (13-9, H43). What you own at the start is a placeholder too: 1,240 yen on the card and 3,000 yen in cash.
- **Q9, crickets** (R3A-9, FR-418). They are new: from about 18:45, full from 19:25, until 04:30. The silence would last 8 to 20 seconds.
- **Q14, ideas** (04-18, 04-19, 04-20, 12-12, 07-10).
- **Q18, ticket machines** (FR-488). The dead ones say so on their screens and give no prompt.
- **Q22, damp road:** `Design/FullReview/graphics/VISUAL_LOG.md`, "Proposals that need the owner".

### Small ones

| No. | Question | Recommendation |
|---|---|---|
| Q6 | **Quality "Low" without contact shadows and edge smoothing?** (FR-63) It would be faster and look flatter. | Yes, if your numbers from F1 show that Low is hardly faster than Medium. Otherwise leave it |
| Q7 | **Sound captions and speaker names:** the two options are hidden, because nothing uses them. | Build them together with the first spoken scene |
| Q8 | **Saving by hand after 22:00:** the save bench is inside the closed café; without the back door key only autosaves go on. | Keep it. It fits a night scene, and autosaves work |
| Q10 | **Quiet phone sounds** (up, down, tap) are new. | Keep them |
| Q11 | **Car lifts** (05-11) are finished, but no event in the game starts one. | Leave them off until the story needs one |
| Q12 | **The project's files are almost 8 GB,** 2.9 GB of it old sound tests (15-14). | Delete the folders `Captures/audio/am1` to `am4` from the current state. They stay in the history |
| Q13 | **CLAUDE.md** has thirteen long status paragraphs, and a few of its lines are out of date (15-9). | Take the shorter version in `Design/FullReview/CLAUDE_MD_PROPOSAL.md` |
| Q15 | **Icon, company and product name** are placeholders ("HorrorGame", version 0.2.0). | Needed only before you publish. The save folder has the company name in it, so change it before players have saves |
| Q16 (H23, H34, H37, H40, H43) | **The picks in force** from the plans of phone, bike, car, scooter and train (names, year 2025, laws, lamps, seated passengers, subtitles of announcements ...). Lists: `Design/PhaseC/PLAN.md` "Open questions", section 2 of `Design/Bike/BUILD_PROMPT.md`, `Design/CarRides/BUILD_PROMPT.md`, `Design/Scooter/BUILD_PROMPT.md`, `Design/Train/BUILD_PROMPT.md` | Keep them all; tell me only what you do not like while playing |
| Q17 (H43) | **Voices for the train announcements:** they need your OK on the lines first. | After the story lines, in one go |
| Q23 | **Where may the story begin?** Places, walks, the level crossing, the train and the televisions in the houses can start something. Nothing does now. Lists: `Design/TownLife/STORY_HOOKS.md`, `Design/Train/STORY_HOOKS.md` | No hurry. I do not invent story text |
| Q24 | **Two more ideas for the picture:** deeper dark between the lamps; real mirror images of the lanterns on the square of the museum (`VISUAL_LOG.md`, "Proposals"). | No. The first leaves the numbers of the look report, the second goes against an earlier decision (FR-86) |

## Part 3: other things only you can do

| No. | What | How |
|---|---|---|
| H22 | A Japanese native speaker reads the signs, menus and notices, and searches whether a real café is called よたか珈琲(店) or 喫茶よたか | `Assets/Iwatsuki/Art/Textures/Cafe_*`, `Assets/Game/Content/*.json`; Tabelog and Google Maps |
| New | Look over the 13 new invented names: 12 of FR-94 and the estate agent つきしろ不動産 (FR-311; the old name was a real company) | `Tools/world/layout/NAMES.md` |
| New | Before publishing or selling: the town was modelled by eye with Google Street View and map views as reference; no picture and no map data is in the game. Check the terms of the providers | Google Maps / Street View terms; ask a lawyer if you sell the game |
| H4 | Judge the look of the Look Lab against the report | `Captures/README.md`, figures in `docs/fears-to-fathom-visuals/figures/` |
| H5 | Run the Look Lab on Windows, picture not upside down, colour trails to the right | build with the menu `Tools/LookLab/Build Windows`; then `Tools\windows_capture.bat Builds\Windows\LookLab.exe` |
| H10 | Listen to the Look Lab sounds | table in part 6 |
| H11 | Microphone test in the Look Lab on Windows: key V shows the meter; a clap goes past the mark, normal speech does not. The game itself does not use the microphone now | Look Lab build |
| H12 | Sound in the Look Lab on Windows: nothing clips or crackles; how long does it hang at the start? | Look Lab build |
| H17 | The notification and the stings must not sound like those of Fears to Fathom | `Assets/FtfAudio/Audio/UI/FtfUI_Notification.wav`, `Assets/FtfAudio/Audio/Stingers/` |

## Part 4: optional

| No. | What |
|---|---|
| H6 | Install Unity Hub and Editor 6000.3.29f1 on your PC to open the project yourself |
| H7 | Accept Unity's "Editor Software Terms" for an Editor window in the cloud. Not needed: everything runs without a window |
| H9 | Record Episode 1 on Windows for exact sound levels: `docs/fears-to-fathom-audio/tools/human/record_ep1.md`, 2 to 3 hours |

## Part 5: done

| No. | What | When |
|---|---|---|
| H1 | Unity sign-in, licence Personal. **A new cloud container needs a new sign-in** (say "ready" and take the link) | 2026-12-02 |
| H2 | Push rights for Claude | 2026-12-02 |
| H3 | Missing rule numbers 4 and 5 confirmed (D5) | 2026-12-03 |
| H8, H15, H16 | ElevenLabs account "creator", the rule in A1, commercial use of the 18 files | 2026-12-05 to 12-07 |
| H13 | Defaults for T1 (on) and T2 (off): A106 | 2026-12-07 |
| H14 | Kenney sounds checked, not used: A20 | 2026-12-06 |
| H18 | First Unity run of the town | 2026-12-09 |
| H24 | Chime melody 夕やけこやけ | 2026-12-13 |
| H27 | Road works stay closed: TL-14 | 2026-12-14 |
| FR cards | New game at 17:58; the town follows the clock at loads (FR-1, FR-2) | 2026-12-21 |
| FR card | The café is open and lit until 22:00 at night (FR-260) | 2026-12-22 |

## Part 6: H10 listening list (S§12, final set of the Look Lab)

Play on headphones and on speakers at one fixed, comfortable volume; say "ok" per item or what sounds wrong. No log says "sounds right" before this.
Renders: `Captures/audio/final/<name>.wav` (Git LFS; after a checkout run `git lfs checkout`). Keys: the Look Lab player or Editor (F1 shows them). A render name with `_Beds`, `_Stings2D` etc. is one mixer stem alone.

| S§12 | What to judge | Keys in the Look Lab | Render(s) |
|---|---|---|---|
| 1 | Overall loudness: -30 LUFS walking vs other games; K sting and X stack too loud at that volume? | walk (W A S D); K; N then X | `e-walk`, `e-k`, `n-k`, `n-x` |
| 2 | Night steps at -10.4 dB under the loud night bed: "creep quietly" or too quiet? | N, walk | `n-walk`, `n-feet_Footsteps` |
| 3 | Footstep repetition (no repeat, ±3 % pitch, ±1 dB) vs Ep 1 exact; carpet vs wood | walk over the living-room rug; 8 toggles Ep 1 exact | `e-feet_Footsteps` (30 s wood, 15 s rug, 15 s sprint) |
| 4 | Bed character (dark, low, not musical); loop repetition over 5 min | stand still 5 min (evening, then N) | `e-quiet_Beds`, `n-quiet_Beds`, `e-loop_Beds`, `n-loop_Beds`; 5 min only live (the longest render, `n-tour`, is night with events) |
| 5 | Bed level ramp 0.75 s vs an instant switch | 7 | `e-step_Beds`, `n-step_Beds` |
| 6 | Evening soft sting at +13 LU: enough? (now trimmed to rise in 0.84 s, DECISIONS A101) | Y (evening), N then Y (low hit) | `e-y`, `n-y` |
| 7 | 4.5 s pre-dip before the K sting: tension or "something broke"? | K | `e-k`, `n-k` |
| 8 | Sting tails natural; stingers fit the VHS look; the layered big sting's light saturation (A85) acceptable; nothing like Fears to Fathom (see also H17) | K, Y, U, X | `e-k`, `n-k`, `e-y`, `n-y`, `n-u_Located3D`, `n-x_Stings2D` |
| 9 | Cars: Doppler, approach, how often; no glitch at rig switches | 6 (one car now); 1-4 while a car passes | `e-cars_Positional`, `e-rigopt` (cars on) |
| 10 | Alarm fade-in (linear amplitude, 15 s) acceptable? | R (evening, Bed rig is nearest) | `e-alarm_Props` |
| 11 | Listener jump at a rig switch: audible jump of the room hum under the black? | 1 2 3 4 | `e-rig`, `e-rig_Positional` (hum step measured within 0.11 dB of the prediction, A105) |
| 12 | Narration placeholder voice natural, close, dry; phone band-limit convincing | `-` (Minus): next voice line with its subtitle (A99) | `e-voice` (all 9 lines; does the breath end abruptly?) |
| 13 | Microphone with a real mic | V, I | H11 (Windows build) |
| 14 | Windows player audio plays, no crackle | all | H12 (Windows build, with H5) |
| 15 | Footstep timing against the camera dip at walk and sprint | walk, Shift | `e-walk`, `e-feet_Footsteps` (the timing needs the picture: judge live) |
| 16 | PreScare and Menu cuts: thump or click on the low bed? (the Menu cut is again at the swap, A103) | K; 5 or F7 and back | `e-k_Beds`, `e-f7`, `e-f7_Beds` |
| 17 | Located event and room hum through walls: direction plausible; inside 5 m of the window the event does not change with distance (A84); the dog's softer attack (A102) | U from the hall, the bed and the sofa; walk to the hall window and press U | `e-u`, `n-u`, `e-unear`, `n-unear` |
| 18 | Mono fold-down of the wide night bed on laptop speakers | N, stand still, laptop speakers (or a mono output setting) | `n-quiet_Beds` played in mono (most players have a mono switch) |
