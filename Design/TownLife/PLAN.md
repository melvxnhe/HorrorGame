# Living Iwatsuki: phone on the go, town life and traffic

Dec 14, 2026 · @Melvin

Walking through Iwatsuki should never feel like dead time: the phone turns the walk into story time, the town reacts with small everyday moments, and real traffic and Tobu trains move on the real streets and track. Walk speed and the map stay exactly as they are. Nothing in this plan writes story; every line of content is a flagged placeholder until Melvin decides it.

## At a glance

&#91;embedded content: how the three systems fit together\]

All three systems read the same game clock and player state, and all three talk to the story only through hooks that carry no content yet.

## What top games do, and what we take

The best games never stop the player to tell the story: they hand it over while the player moves, and they make the world react to the player's route. Each row below is one lesson this plan builds in.

| Game | What it does | What we take |
| --- | --- | --- |
| Firewatch (Campo Santo, 2016) | Most of the story is radio talk while you hike. The player can interrupt at any time; a conversation cut short restarts later ([GDC 2017 talk](https://gdcvault.com/play/1024000/Do-You-Copy-Dialog-System)). | Story arrives during walks, triggered by place and time, and survives interruptions. |
| Oxenfree (Night School, 2016) | Reply bubbles appear while you walk; they expire, and saying nothing is a valid choice ([GamesRadar](https://gamesradar.com/interrupt-dialogue-in-oxenfree-makes-conversations-feel-natural)). | Replies can be picked while walking. Whether a reply can time out is a per-message story setting. |
| God of War (Santa Monica, 2018) | A story is paused when the scene changes and resumed later with a one-line recap ([Vice](https://www.vice.com/en/article/god-of-war-smartly-fixes-the-very-bad-way-most-games-handle-dialogue)). | Messages that arrive while you are busy wait, and the thread shows where you left off. |
| GTA V and Watch Dogs 2 | The phone is used in hand while walking; the camera stays free and apps are driven by keys, not a cursor. | Phone up does not stop walking or looking. The cursor is only needed for a deliberate focus mode. |
| GTA V pedestrians and RDR2 | Ambient lines come from pools by NPC type and zone; reactions fire when the player gets close ([Game Developer](https://gamedeveloper.com/design/breaking-down-gta-v-s-pedestrian-dialogue-system-an-analysis-with-speculative-examples)). Traffic is spawned in a bubble around the player and removed out of view. | Beats come from pools tied to places, with cooldowns. Vehicles live only near the player, spawned and removed where nobody sees it. |
| Cyberpunk 2077 | Ships a traffic and crowd density setting, because life in the streets is the costliest system ([Tom's Hardware](https://www.tomshardware.com/news/cyberpunk-deletes-idling-cars-scared-crowds)). | A "Town life" quality option (Low, Medium, High) scales density, distances and lights. |

The common thread: life is authored as rules plus data (places, times, pools, cooldowns), not as hand-placed scripts, so it stays fresh on the tenth walk and stays cheap.

## Pillar 1: the phone on the go

The phone becomes something you carry and use while you walk, not a menu that stops the game. Today a Tab tap stops you and frees the cursor (Use), and holding Tab shows a small read-only phone at 70 % walking speed (Peek). The new default adds an in-hand mode between the two.

**Three phone states**

| State | How you get there | Size and place | You can | Movement |
| --- | --- | --- | --- | --- |
| Down | Tab while up, or sprint | hidden; banners still show | read banners | normal |
| In hand (new) | tap Tab | lower right, about 55 % of screen height | read and scroll, switch apps, pick replies, scroll スキマ, follow the map | walk at the normal 1.5 m/s, mouse still looks, no sprint |
| Focus (today's Use) | hold right mouse while in hand | centred, 80 % of height, cursor free | everything: comments, map panning, settings | stops while held |

**Controls while in hand** (keyboard and mouse; the gamepad gets the same set)

- Mouse wheel scrolls the open thread or list, or steps to the next スキマ clip.
- 1, 2, 3 switch apps, as today.
- When a message offers replies, the wheel moves a highlight over them and left mouse sends; Enter also works.
- Tab within 4 s of a notification banner opens that thread directly.
- The map turns heading-up and follows you, with the route line and the remaining metres, like real phone navigation.

**Feel**

- The phone sways a few pixels with each footstep (driven by the existing head-bob step event) and leans slightly when you turn. It scales with the head-bob setting, so "Off" keeps it still.
- It stays a crisp overlay, as the look report requires for the phone (CLAUDE.md UI table). No blur, no vignette, no world dimming in hand mode.
- The world keeps full sound while you read. There is no ducking (audio rule 8), so a car that brakes beside you is heard.

**Story time while walking (systems only, no content)**

- A message can carry `prefer: walking`: it waits until you have walked outdoors for 5 s, then the typing dots start. A maximum wait keeps the story moving if you never walk.
- Place triggers fire `beat:place_<id>` on the existing `FireBeat` hook, so a message can be tied to arriving at the crossing or the café.
- スキマ clips can carry a `nearPlace`: the feed moves them to the top when you are near that place.
- A reply can carry an optional `expiresAfter`. Whether any reply times out is a story decision.

**Safety rules**

- Sprint lowers the phone; climbing stairs or crouching keeps it.
- Cars brake for you whatever you are doing (Pillar 3), so reading never becomes a trap unless the story wants it.

## Pillar 2: place beats

Small everyday moments happen at real spots on your route, at believable times, and rarely the same way twice. A beat is data: a place, a time window, a pool of variations and rules for when it may play. One director decides which beat plays, so the town never piles three moments on top of each other.

**First beat set (all story-neutral placeholders)**

| Beat | Where | When (game clock) | What you notice | Content |
| --- | --- | --- | --- | --- |
| Neighbours talking | a kitchen window or a balcony on the back lanes | 18:00-21:30 | murmured voices, dishes, a laugh; words never clear | indistinct walla, pre-muffled |
| TV through a window | 3-4 houses on Route 122 and the lanes | 18:00-23:30 | muffled TV through the glass; at night a blue flicker on the curtain | generic TV noise: crowd, brass band, presenter murmur, no real programme |
| Train passing | the line and the crossing at P6 | timetable, about 05:00-00:30 | the bell starts, barriers drop, a five or six-car train passes, rail clatter | real system (Pillar 3) |
| Bicycle bell or a scooter starting | lanes near houses | 18:00-22:00 | a short sound from round a corner | one-shot pool |

**Optional candidates for Melvin to pick** (each fits a mid-August evening in Japan): a 風鈴 wind chime on a veranda; a dog behind a gate that barks once as you pass; kids with hand fireworks in a yard (Obon week); a shop shutter rolling down at closing time; bath or dinner sounds from a kitchen window around 19:00; a convenience store door chime.

**How the director works**

1. Each beat has trigger zones (a box or a radius) with an optional facing rule, for example "you walk toward the window".
2. A beat may fire when its zone is entered, its time window is open, its cooldown has passed and its chance roll succeeds.
3. The director allows at most one beat per 20-40 s, never two of the same category in a row, and picks the variation used longest ago.
4. Beats stay quiet while the town bell, the 17:00 chime or a story stinger plays, and while a story scene locks them.
5. Every fired beat raises an event (`BeatFired`, place id) and can set a flag, so the story can react later.

**Sound rules it must keep**: no runtime occlusion, reverb or ducking (audio rule 8). "Through a wall" is baked into the clip itself. Levels are calibrated like the town audio, written to a JSON, and every render goes in AUDIO\_LOG. Voices come from a small shared pool (at most 3 beat voices at once).

**Visual touches**: the TV flicker is an emissive curtain quad with a slowly changing colour, not a real light, so it costs no lighting pass and needs no re-bake.

## Pillar 3: traffic and trains

Vehicles drive on the real streets of the layout, on the left, obey the two signals and the level crossing, and react to you. Trains run on the real double track past the crossing at P6 on a timetable that follows the game clock. Everything is pooled and only exists near the player.

**Where vehicles drive**

| Road (layout id) | Traffic | Speed |
| --- | --- | --- |
| Route 122 (`r122`, `r122_w`) | two-way main flow, all vehicle types, signals at P1 and P7 | 40 km/h limit; cars 35-45 km/h |
| Pref. Road 2 (`pref2`, `bd_bell`) | two-way, steady flow toward the bell tower | 40 km/h limit |
| Railway road (`rail_road`) | two-way, lighter; feeds the crossing | about 30 km/h |
| Crossing lane (`p6_cross`) | occasional cars, scooters and bikes through the level crossing | 20-30 km/h |
| Back lanes (`lane_mound`, `lane_a`, `lane_b`) | rare: a kei car, a scooter, cyclists; one vehicle at a time on single-lane parts | 15-20 km/h |
| Backdrop roads (`bd_*`, `p1_south`) | where vehicles enter and leave, seen at a distance | as above |

**Vehicle mix** (reusing the six U1 car bodies, which already have LOD0 and LOD1): kei cars, compacts and minivans; kei vans and white delivery vans with no logos; kei trucks; 50 cc scooters; mamachari bicycles with a basket. Bicycles and scooters need riders, so a small set of free low-poly people with a pedalling and riding loop has to be sourced. Car drivers are simple seated silhouettes behind tinted glass.

**Driving rules**

- Lanes are built offline from the layout's road polylines (keep left, lane centre about 2 m from the centre line on Route 122), with turn curves at each junction. A checker proves no lane passes through a parked car, pole or prop.
- Car following uses the Intelligent Driver Model, the standard traffic-research model: smooth gaps, braking and queues without physics.
- Signals at P1 and P7 get a real cycle (green, 3 s amber, all red, pedestrian lights) by swapping lens materials, like the crossing lamps already do.
- Every vehicle stops before the level crossing and checks before crossing, as Japanese law requires ([Road Traffic Act art. 33](https://jafmate.jp/safety/traffic_rules_quiz_20230123.html)), and waits while the barriers are down.
- Right turns yield to oncoming traffic; indicators blink before turns.
- **The player**: each vehicle sweeps the road ahead for the player's capsule and brakes. If you stand in the way for a few seconds, a short horn tap. Vehicles have solid colliders, so you cannot walk through them. Whether a car can ever hit you is a choice below.

**Trains and the crossing**

- Two train types: a 6-car set and a 5-car set, silver with the line's blue and green bands, no operator name or logo (W§5a). The 5-car type matches the new trains running since March 2025 ([Mynavi](https://news.mynavi.jp/article/20250212-tobu80000/DETAIL/)).
- Trains run on the left track, stop at Iwatsuki station at the south-west end of the line (all trains stop there), so near P6 they are accelerating away or braking in, at about 40-60 km/h.
- Crossing sequence on Japan's standard timings: bell and lamps start about 35 s before the train, barriers fully down 15 s after the bell starts and 20 s before the train ([Norimono News](https://trafficnews.jp/post/659208)). A direction arrow shows which way the train comes; if a second train is due, the barriers stay down.
- At night: lit carriage windows sliding past, head and tail lights, and an occasional blue spark at the pantograph.
- The crossing raises events (bell on, barriers down, train passed) so the story can use them later. Nothing story-like happens on its own.

**Night lighting without real lights**: headlights, tail lights, brake lights and indicators are emissive parts plus a soft additive beam and a faint road glow, not Unity lights. In Forward rendering every real light adds a draw pass to everything it touches, so this keeps night traffic cheap and needs no re-bake.

**Sound**: engine and tyre loops per vehicle type, scooter buzz, bicycle freewheel, EMU motor whine and rail clatter, the crossing bell. Only the nearest few vehicles play at once. The old invisible car pass-by spawner stays off.

## Real Iwatsuki facts it rests on

The game's evening is Friday 15 August, in the middle of Obon week, sunset about 18:30. These facts set the numbers above; the ones marked approximate get checked against a real timetable before the train schedule is fixed.

| Fact | Value used | Status |
| --- | --- | --- |
| Crossing: bell start to train | about 35 s (gated crossings: 15 s to barriers down, then 20 s) | sourced ([Norimono News](https://trafficnews.jp/post/659208)) |
| Crossing minimums | barrier down at least 15 s before the train, bell at least 20 s ([Norimono News](https://trafficnews.jp/post/95880/2)) | sourced |
| Vehicles at crossings | stop just before, check, then cross; a signal-controlled crossing is the exception (art. 33) | sourced ([JAF Mate](https://jafmate.jp/safety/traffic_rules_quiz_20230123.html)) |
| New 5-car trains | in service from 8 March 2025; blue and bright green bands like the older 6-car sets; LED interior lights | sourced ([Mynavi](https://news.mynavi.jp/article/20250212-tobu80000/DETAIL/)) |
| Line moving from 6 to 5 cars | older sets being shortened, first 5-car one from November 2025, so in August 2025 both lengths run | sourced ([Norimono News](https://trafficnews.jp/post/615136)) |
| Station | Iwatsuki station about 250 m west-south-west of the start point; all trains stop | from the world design prompt |
| Train frequency, evening | about every 6-8 min each way until about 21:00, thinning to 10-15 min, last trains around 00:30 | approximate, to be checked |
| TV in mid-August | the summer high-school baseball tournament runs from 5 August for 18 days, so it is on TV that week | sourced ([Baseball Channel](https://www.baseballchannel.jp/etc/224161/)) |
| Obon week | many commuters are off, so evening traffic is a bit lighter than a normal Friday | general knowledge, used as a 0.8 factor |
| Left-hand traffic, right-hand drive | cars keep left; turning right crosses oncoming traffic | general knowledge |

## Performance budget

The rule is simple: with "Town life" on Medium, Melvin's frame rate on the walk route must not drop measurably against today's build. Because performance is already weak, every system gets a hard budget, a counter that proves it, and a quality option that can turn it down.

| Budget (peak, Medium) | Limit | How it is kept |
| --- | --- | --- |
| Main-thread CPU, all new systems together | 1.0 ms per frame | traffic 0.6, trains 0.1, beats 0.05, phone in hand 0.2; no physics, vehicles move along lanes in code |
| Garbage per frame | 0 bytes in steady play | pools for every vehicle, rider, train and sound; no LINQ, no string building per frame |
| Live vehicles | 16 near the player, 24 on High, 8 on Low | spawned out of sight, removed beyond about 200 m or out of view |
| Simulation tiers | full update within 120 m, 10 Hz beyond, point-only and invisible past 250 m | keeps queues correct without paying for far cars |
| Draw calls added | at most 60 at the busiest moment | LOD0 within about 30 m, LOD1 beyond, a box LOD for far ones; GPU instancing on vehicle materials; shadows only from vehicles within 40 m |
| New realtime lights | 0 | emissive lamps and additive beams only |
| New audio voices | at most 8 at once (vehicles 5, beats 3) | nearest wins; the project budget is 32 real voices |
| Memory added | about 60 MB (models, textures, sounds) | compressed audio, shared atlases, no new lightmaps |
| Re-bake needed | none planned | everything new is dynamic and lit by light probes |

**How it is measured**

1. Before any feature work, a development build gets a small performance overlay (frame time, CPU time per system, draw calls, garbage) and an automatic "perf walk" along the existing walk routes that writes a report.
2. That baseline is recorded from today's game. Frame rate can only be judged on a real PC, so Melvin runs the perf walk once on his PC (one command, a few minutes); the cloud measures CPU cost and allocations.
3. Every milestone repeats the perf walk and compares. A milestone that breaks the budget is not finished.

## Milestones

The work runs in six stages on one branch, one pull request per stage, and a stage only counts as done when its gate check passes. The phone comes first because it is pure code on top of what exists and pays off on every walk; traffic is the biggest stage and is gated on the performance budget.

&#91;embedded content: build roadmap · 6 stages, 6 gates\]

M0 must come first: without a baseline nobody can prove the town got richer without getting slower. M1 and M2 need no new models; M3 and M4 need the Blender work (wheel and barrier splits, the two trains) and the rider sourcing, which can start in parallel with M1.

## Choices for Melvin

These change how the game feels, so they are yours. Each has a recommendation the build will use unless you say otherwise.

| Decision | Options | Recommended |
| --- | --- | --- |
| Can a car hit you? | never (cars brake and honk) / knocked down, fade, wake up nearby / lethal | never: a horror game should not end on a traffic accident by mistake, and a braking car with a horn is tense enough |
| Walking speed with the phone up | normal 1.5 m/s / slower 1.05 m/s as today | normal: the goal is that walks stop feeling slow; sprint still lowers the phone |
| Tab tap | phone in hand, keep walking (right mouse = focus) / today's stop-and-use | in hand: that is the whole point of the feature |
| Traffic density | quiet / realistic for an Obon Friday / busy | realistic, then tune by eye in your playtest |
| Train frequency | real timetable / sparser for mood | real timetable, thinning late at night as in reality |
| Bicycle and scooter riders | source free low-poly riders / skip two-wheelers for now | source riders: mamachari bicycles are everywhere in Iwatsuki |
| Extra place beats | pick any from the optional list in Pillar 2 | wind chime, dog behind a gate, shop shutter: cheap and very August |

## Story content needed

The build ships with flagged placeholders only. These questions go to the "Visualize the existing story" thread for Melvin to decide.

- [ ] Which messages arrive during walks, and which of them wait for a walk (`prefer: walking`)?
- [ ] Which places fire a story beat when you arrive (the crossing, the café, the mound, the convenience store, others)?
- [ ] Can any reply time out, Oxenfree style, or do all replies wait for you?
- [ ] Which スキマ clips are tied to a place and surface when you are near it?
- [ ] Overheard neighbours: stay indistinct murmur, or real lines (and in which language, given that spoken lines are English)?
- [ ] What is on the TVs: stay generic, or is something specific on one screen?
- [ ] Is the level crossing a story place (a train at an odd hour, an empty train, someone waiting on the other side)? The system can force or hold a train when the story asks.
- [ ] Does any vehicle mean something (a car parked outside at night, a delivery van that keeps passing)?
- [ ] Obon week: do bon-odori music, hand fireworks or the 16 August fireworks appear in the world, and when?

## Risks and fallbacks

| Risk | Effect | Fallback |
| --- | --- | --- |
| Today's frame rate on Melvin's PC is unknown | the budget has no anchor | the perf walk on his PC comes first (M0); until then the cloud CPU numbers are the guard |
| No Unity in a fresh cloud container | every Unity step waits for install (about 9 GB) and Melvin's sign-in link | start the build thread in the "HorrorGame" environment; do all offline work (lanes, models, sounds, code, tests) before asking for the sign-in |
| Car wheels and the crossing barrier arm are not separate parts in the current models | wheels cannot spin, barriers cannot move | add a split option to the Blender generators (cars, barrier); re-export only those kits |
| Missing or sparse light probes along the roads | moving cars look too dark or too bright | check the probe layout first; add a probe line along each road if needed (probes bake fast, no full re-bake) |
| Crank lanes and odd junctions in the layout | cars cut corners or clip props | offline lane checker must report 0 hits, like the existing clearance check |
| Riders look out of place next to the world's style | cyclists break the look | judge them in a capture first; fallback: bicycles only at a distance or parked |
| No runtime occlusion allowed | a TV heard through a wall sounds wrong | bake the muffling into each clip and keep sources small and close to the window |
| Too many sounds at once on Route 122 | mush, no space for story | voice caps per system and the beat director's quiet rules |
| Phone in hand hides the road | players walk into traffic | cars always brake for the player (recommended), the in-hand phone sits low right, and the world keeps full sound |

## Sources

- [Firewatch "Do You Copy?" dialog system, GDC 2017](https://gdcvault.com/play/1024000/Do-You-Copy-Dialog-System)
- [Why interrupting dialogue in Oxenfree feels natural, GamesRadar](https://gamesradar.com/interrupt-dialogue-in-oxenfree-makes-conversations-feel-natural)
- [God of War fixes the way games handle dialogue, Vice](https://www.vice.com/en/article/god-of-war-smartly-fixes-the-very-bad-way-most-games-handle-dialogue)
- [Breaking down GTA V's pedestrian dialogue system, Game Developer](https://gamedeveloper.com/design/breaking-down-gta-v-s-pedestrian-dialogue-system-an-analysis-with-speculative-examples)
- [Cyberpunk deletes idling cars, Tom's Hardware](https://www.tomshardware.com/news/cyberpunk-deletes-idling-cars-scared-crowds)
- [Crossing timings, the "35 seconds" rule, Norimono News](https://trafficnews.jp/post/659208)
- [How crossing open and close times are set, Norimono News](https://trafficnews.jp/post/95880/2)
- [Stopping at railway crossings, JAF Mate](https://jafmate.jp/safety/traffic_rules_quiz_20230123.html)
- [New 5-car trains on the Urban Park Line, Mynavi](https://news.mynavi.jp/article/20250212-tobu80000/DETAIL/)
- [Six cars to five on the Noda Line, Norimono News](https://trafficnews.jp/post/615136)
- [Summer Koshien 2025 schedule, Baseball Channel](https://www.baseballchannel.jp/etc/224161/)
- Project files: HANDOVER.md, WORLD.md, the world design prompt, Design/PhaseC, Design/TownAudio, `iwatsuki_layout.json`
