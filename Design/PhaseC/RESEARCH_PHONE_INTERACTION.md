# Research: phone, short-video app, map app, interaction, saving (Phase C, playable core)

UX research for the playable core of our first-person horror game (Iwatsuki, Saitama; the player character works at a café).
Written 2026-12-11. Status: research and recommendations only. Nothing here is decided until the human or the Lead accepts it in DECISIONS.md.

**Rule 5 (CLAUDE.md) applies to everything below:** we study other games and write our own designs, names, texts, sounds and art.
Nothing is copied from Fears to Fathom (FTF). The FTF facts quoted here come from our own report (`docs/fears-to-fathom-visuals/README.md`), which
was made to study FTF's *look*. The phone, video app and map app we build are new designs with invented names and no real branding.

## How to read the labels

| Label | Meaning |
|---|---|
| **[S]** | Read on the cited page during this research (WebFetch on 2026-12-11). The summary is ours; the page is the source. |
| **[R]** | From our own report `docs/fears-to-fathom-visuals/README.md` (§8.2 table and §9), where it is marked [C] (confirmed in the game files). |
| **[T]** | Only the search-result title was seen; the page was not read. Treat as a pointer, not as a fact. |
| **[U]** | Unverified: general knowledge or memory of the researcher, not checked on a source in this session. Check before relying on it. |
| **[P]** | Our own proposal (a number or rule we invent). Not a fact about any game. |
| **[Repo]** | Read from this repository (file path given). |

Research limit: the shared web-fetch budget (100 pages per hour for all agents) ran out several times during this session, so some leads stay at [T]
or [U]. They are listed in "Open questions and leads" at the end.

---

## 1. Phones in horror and narrative games

### 1.1 Findings per game

| Game | How the phone is raised / shown | Does the world pause? | Input | How messages arrive / are answered | Label and source |
|---|---|---|---|---|---|
| **Fears to Fathom** (Ep 1-5) | Opens **instantly on Esc**, no raise animation; drawn as draggable desktop-style messenger windows (title-bar dots, "Messages > contact") over a **blurred and darkened** game image; a photo pop-up card on a 72 % black dimmer | **No**: time-driven effects keep animating behind it | Mouse cursor on the windows (draggable) | Messages are **pre-made bubbles switched visible**; sent bubbles blue, received light grey; a notification banner slides in 1 s, holds 5 s, slides out 1 s | [R] report §8.2 table rows "Phone / texting" and "Notification"; §9 table |
| **Fears to Fathom** (Ep 6) | **Compact bottom-right panel with tabs** (a messages tab and a navigation app tab) | not stated | not stated | not stated | [R] report §9 ("Phone UI" row, figure 16) |
| **Fears to Fathom** (all) | Phone, subtitles, prompts, crosshair, notification are **Screen Space - Overlay** canvases drawn after the VHS filter (crisp); phone canvas 1024 x 768, match 0.956 | | | | [R] §8.2 "Canvas setup"; CLAUDE.md UI table |
| **Life is Strange** (2015) | Phone SMS lives inside the **journal**, opened with **Tab** (gamepad Select); a notification appears **bottom-right** when an SMS arrives; Tab reads it | Not stated in the manual; pause menu is separate (Esc / Start) | Keyboard/gamepad menu | Incoming only; messages stay in an SMS tab | [S] [Feral manual](https://www.feralinteractive.com/en/manual/lifeisstrange/latest/steam/) |
| **Cyberpunk 2077** | Messages and calls arrive via implants; calls **auto-answer** and cannot be declined | No | | Complaint: constant calls/texts, a call during a **timed** dialogue choice locked the writer out of answering; low-value offers flood the player. Lessons: let players decline/screen calls, never interrupt timed face-to-face dialogue, reserve calls for urgent moments | [S] [PC Gamer](https://pcgamer.com/seriously-cyberpunk-2077-stop-it-with-all-the-phone-calls-and-texts), [S] [Superjump](https://www.superjumpmagazine.com/the-phones-of-2077/) |
| **Mr. Robot: 1.51exfiltrati0n** (a phone-only chat game; the best documented texting design) | The whole game is a chat app | Real time | Tap a reply | **2-3 pre-written reply options** per text; choices stored as flags for later callbacks; **idles** (characters keep chatting while you decide) and **waits** (unanswered texts escalate, e.g. a character goes quiet "for several minutes" then pipes up); deliberately uneven gaps; filler messages (wrong numbers, spam, a dating-app ping) for texture; the team later said they would shorten long gaps | [S] [Game Developer deep dive](https://gamedeveloper.com/design/game-design-deep-dive-realistic-chat-in-i-mr-robot-1-51exfiltrati0n-i-) |
| **SIMULACRA / SIMULACRA 2** | The game is a found phone | | Touch / mouse | Each app is a "space" (chats = personal, email = work, a Twitter-like feed = public opinion); **badges** over contact photos act as quest markers; player replies are short, NPCs drive the talk ("the NPC drives the train, the player switches tracks"); key exposition is packed into an **image or video the player sends**; content gated by "deleted/corrupted" data | [S] [Game Developer deep dive](https://www.gamedeveloper.com/design/deep-dive-turning-phone-ux-into-game-mechanics-in-horror-game-i-simulacra-2-i-) |
| **Sara is Missing** | Found phone, starts on a bare lock screen | | Touch / mouse; tap-and-hold makes the assistant app "investigate" | Story in texts, emails, photos; **preset reply options** advance the story | [S] [148Apps review](https://www.148apps.com/reviews/sara-is-missing-review) |
| **Emily is Away** | Desktop chat client (early-2000s style) | | After choosing an option the player **presses any keys to "type" the chosen line**, then Enter to send | Typos made and corrected, lines typed then rephrased: emotion through the composing process | [S] [Game Developer](https://www.gamedeveloper.com/design/let-s-talk-about-emily-is-away-cibele); [S] [Wikipedia](https://en.wikipedia.org/wiki/Emily_Is_Away) (sequel "Emily is Away <3" is set on an invented social network "Facenook") |
| **Telling Lies** | A desktop with a video database | | Mouse scrubbing | Scrubbing is "always direct and active" (speed follows the pointer through a non-linear ramp); clip audio is dropped while scrubbing; subtitles stay readable at speed; search jumps into a clip at the spoken word | [S] [Game Developer deep dive](https://gamedeveloper.com/design/deep-dive-i-telling-lies-i---making-a-mechanic-out-of-scrubbing-video) |
| **Firewatch** (radio, the parallel case) | A physical walkie-talkie in hand; "Use the radio" is its own control | No (player keeps moving; [U] for exact behaviour) | Dedicated radio key; dialogue scroll up/down | You choose **when** to report something you see, or say nothing; skipping a reply or missing a question changes the relationship for the rest of the game; timed options [U] | [S] [Inverse](https://www.inverse.com/article/11478-firewatch-showcases-the-power-of-dialogue-in-video-games), [S] [GamePressure controls](https://www.gamepressure.com/firewatch/pc/z58526), GDC talk "Do You Copy?" [T] [GDC Vault](https://gdcvault.com/play/1024000/Do-You-Copy-Dialog-System) |
| **Chilla's Art "Parasocial"** | Story through **stream chat** and fan messages; one comment reveals the stalker knows private details | Real time | | Comments as the dread engine | [S] [GamesRadar](https://www.gamesradar.com/the-scariest-game-ive-played-all-year-is-a-japanese-horror-about-the-dangers-of-stalkers-and-online-fame) |
| **Like a Dragon: Infinite Wealth** | Smartphone menu with apps (email, taxi fast travel, playlist, photo, links/bonds) | [U] pauses (it is a menu) | Menu | Email from contacts | [S] [Samurai Gamers guide](https://samurai-gamers.com/like-a-dragon-infinite-wealth/smartphone-features-guide/) |
| **Watch Dogs 2** | iPhone-like phone, two pages of apps (up to 8 per page + 4 in a dock): maps, camera, gallery, contacts, a social photo app with followers | [U] world continues | | Notification buzz when near a landmark | [S] [Watch Dogs wiki: Smartphone](https://watchdogs.fandom.com/wiki/Smartphone) |
| **Persona 5** | Text chats from friends between days; bubble chat with portraits | [U] pauses | Advance with confirm | [U] group chats after story beats, short reply choices | [T] only (no source read) |
| **Night in the Woods** | Laptop chat at night (not a phone) | [U] | | [U] | [T] only |
| **Mouthwashing, The Exit 8, Phasmophobia** | No smartphone mechanic found. Phasmophobia has a **journal** on J instead | | | | [S] [Shacknews](https://www.shacknews.com/article/121082/how-to-play-phasmophobia) |

### 1.2 Patterns that matter for us

1. **Two families of phone UI.** (a) The phone *is* the game (SIMULACRA, Sara is Missing, Mr. Robot): rich apps, puzzles, the clock runs.
   (b) The phone is a *tool inside a 3D world* (FTF, Life is Strange, Watch Dogs, Firewatch's radio): it is raised for short moments and the world matters more.
   We are family (b) with three apps that carry story, so we borrow the *message pacing* of family (a) and the *quick open / world keeps running* of family (b).
2. **The world keeps running** in FTF [R] and Firewatch [U]. In horror this is a feature: reading a text while something moves behind you is the scare.
   Menus that pause (Yakuza, Persona) suit non-horror games.
3. **Reply by choice, not by free typing.** Every game read uses 2-3 pre-written replies [S Mr. Robot, Sara is Missing, SIMULACRA].
   Emily is Away adds the "press keys to type it out" ritual [S]; it adds presence but costs time.
4. **Pacing beats realism.** Uneven gaps and silence feel real, but long waits bore players; Mr. Robot's team would shorten them [S].
   Cyberpunk shows the cost of too many messages and of interrupting dialogue [S].
5. **Notifications are small and peripheral**: bottom-right in Life is Strange [S], a sliding banner in FTF [R]. Our look package already has
   `FtfNotificationBanner` [Repo `Assets/FtfLook/Runtime/UI/FtfNotificationBanner.cs`] and the audio package already has a message sound behind option T1
   [Repo CLAUDE.md "Options (A10, A106)"].
6. **Status bar details** (battery, time, signal) are used as tension tools in phone-only games: Cursed Shorts makes the **battery drain** the timer [S]
   ([Steam](https://store.steampowered.com/app/3686920/_/)); FTF added a signal icon from Ep 2 [R §9]. Use the status-bar clock as our in-game clock.
7. **Japan-specific messenger convention** [U, widely known]: the dominant Japanese messenger shows **既読 ("read")** next to a sent message once the other
   person has opened it; "既読スルー" (read, no reply) is a recognised social anxiety. This is a free, culturally exact horror device for an Iwatsuki story:
   a message marked 既読 by someone who should not be able to read it. We must invent our own app look and name (no green brand colour, no real logo).

---

## 2. In-game short-video apps and social feeds

### 2.1 Findings

| Game | What the feed is | How story hides in it | How content is made | Label and source |
|---|---|---|---|---|
| **Cursed Shorts** (2025, $0.99) | A phone short-video feed on a subway ride: **swipe up** = normal video, **swipe left** = abnormal; **tap pauses** to inspect; battery drains as the timer; 2 endings, 15-60 min | Anomalies inside the clips (an "Exit 8"-style spot-the-difference loop) | Some videos and textures are **AI-generated** (disclosed) | [S] [Steam page](https://store.steampowered.com/app/3686920/_/), [S] [Steambase](https://steambase.io/games/cursed-shorts/info) |
| **#Influenced** | An invented photo network "Instapix"; follower counts; DMs with a faceless contact who sets tasks | Escalating tasks; follower jumps reward each task; no choices, one ending, about 30 min | 2D art | [S] [Digital Trends](https://digitaltrends.com/gaming/influenced-indie-horror-visual-novel) |
| **Watch Dogs 2 "ScoutX"** | Photo/social app: framing a landmark gives followers; an activity feed with selfies, NPC comments, likes that grow with followers | Feed shows other characters' posts | In-engine photos | [S] [Watch Dogs wiki: ScoutX](https://watchdogs.fandom.com/wiki/ScoutX) |
| **SIMULACRA** | A Twitter-like feed as the "public opinion" space | Feed posts as clues | Live-action photos and video | [S] [Game Developer](https://www.gamedeveloper.com/design/deep-dive-turning-phone-ux-into-game-mechanics-in-horror-game-i-simulacra-2-i-) |
| **Hypnospace Outlaw** | An invented 1999 internet: zones of pages, a search engine for unlisted pages, passwords, secret communities | Cases solved by finding keywords; the reviewer kept a notebook of names and keywords; hint system | Hand-made pages; slow loading on purpose; GIFs, MIDIs | [S] [PC Gamer review](https://pcgamer.com/hypnospace-outlaw-review) |
| **Telling Lies** | Video database with keyword search | Search drops you mid-clip at the spoken word: you infer context | Live action | [S] [Game Developer](https://gamedeveloper.com/design/deep-dive-i-telling-lies-i---making-a-mechanic-out-of-scrubbing-video) |
| **Not For Broadcast** | Live TV control room: choose shots, censor words, pick ads and headlines | Branching broadcast | Each scene shot as **one continuous take** (some near 20 min), rehearsed like theatre; over 41 h of footage | [S] [Xbox Wire](https://news.xbox.com/en-us/2023/02/17/making-live-tv-for-not-for-broadcast/) |
| **Chilla's Art "Parasocial"** | Live stream chat | A comment proves the stalker watches | In-engine | [S] [GamesRadar](https://www.gamesradar.com/the-scariest-game-ive-played-all-year-is-a-japanese-horror-about-the-dangers-of-stalkers-and-online-fame) |
| **Emily is Away <3** | Invented social network "Facenook" | Profile, chat | 2D UI | [S] [Wikipedia](https://en.wikipedia.org/wiki/Emily_Is_Away) |
| **Cyberpunk 2077, Hypnospace, Watch Dogs** | All use **invented brand names** for in-world services (parody names) | | | [S] pages above |

### 2.2 Patterns

1. **Invented, parody-free names work.** Every game read invents its service names (Instapix, Facenook, ScoutX, Hypnospace). We do the same, and avoid
   anything that echoes the real app's name, logo (musical-note glyph), cyan/magenta split colours or its "For You" label.
2. **Feed = clue space with a filter.** The feed is only fun when the player is *looking for something*: an anomaly (Cursed Shorts), a keyword
   (Hypnospace, Telling Lies), a face in the background, a place they recognise. A feed of random clips is noise.
3. **The player's own location appearing in the feed** is the strongest horror beat available to us (a clip filmed at the café, or on the street the
   player just walked). The real-place setting (時の鐘, 岩槻駅, 愛宕神社; WORLD.md public names) makes this concrete.
4. **Cheap video.** Not For Broadcast is the expensive end (live action, one-take scenes) [S]. Cursed Shorts shows players accept rough, short, looping
   clips [S]. We need neither actors nor AI: we can render clips from our own Unity world.

### 2.3 How clips can be produced in Unity cheaply (technical facts)

- **Unity VideoPlayer to a RenderTexture** shown on a UI RawImage is the standard path. Unity 6.3 manual: match the RenderTexture size to the video,
  anti-aliasing none, colour format R8G8B8A8_UNORM (R16G16B16A16 if dark gradients band), no depth, no mipmaps unless scaled, clamp, `anisoLevel = 0` [S]
  ([Unity 6.3 manual: Render Texture target](https://docs.unity.com/en-us/engine/6000.3/manual/video/player/rendertexture)).
- **Codec: WebM (VP8 video + Vorbis audio).** It is the only format that the Unity Editor can play on Windows, macOS **and Linux** (Linux plays only
  .ogv, .vp8, .webm); H.264/.mp4 does not import on a Linux Editor. VP9/Opus only via StreamingAssets [S]
  ([Unity 6.3 manual: video file compatibility](https://docs.unity.com/en-us/engine/6000.3/manual/video/sources/file-compatibility)). Our build container is Linux, so **VP8 WebM is required**.
- **The Video module is not in our project yet.** `Packages/manifest.json` has no `com.unity.modules.video` [Repo]. Adding it is a one-line, free,
  built-in module; it must be added before any VideoPlayer code compiles.
- **No Recorder package is installed** [Repo]. We do not need it: the Look Lab already has a capture CLI and player capture
  [Repo CLAUDE.md folder layout: `Tools/unity/capture.sh`, `player_capture.sh`]. Clips can be rendered as PNG frame sequences in a batch player run and
  encoded to VP8 WebM with ffmpeg (free; [U] that ffmpeg with libvpx is installed in the container).

---

## 3. In-game map and GPS navigation apps

### 3.1 Findings

| Game / source | Map behaviour | Label and source |
|---|---|---|
| **GTA IV / V** | Waypoint set on the map; the **route is drawn on both the full map and the radar**; colours separate mission (yellow) from player routes (green in IV, purple in V); GPS plots the **shortest legal route**, ignores closed roads and alleys; overlapping roads (overpasses) give wrong routes; IV recalculates in 3-5 s ("Calculating route"), V recalculates automatically; IV's voice GPS only in luxury cars, with a chime before turns | [S] [GTA wiki: GPS](https://gta.fandom.com/wiki/GPS) |
| **GTA IV without minimap** | With the minimap off, players read landmarks and the voice GPS ("At the next intersection, turn right") became useful; looking at the world instead of the map is more immersive | [S] [Kotaku](https://kotaku.com/youve-been-playing-gta-iv-wrong-5828760) |
| **Firewatch** | **Paper map and compass**, no out-of-character guidance; the map has an optional **"You are here" beacon**; the last radio directive is written above the map; the studio released printable maps | [S] [Game Narrative Review PDF](https://media.gdcvault.com/gdc2018/GameNarrativeReview/Laks_GNR-James-Laks-Firewatch.pdf), [S] [CinemaBlend](https://www.cinemablend.com/games/Navigate-Firewatch-With-Your-Own-Printable-Game-Maps-121407.html) |
| **Yakuza: Like a Dragon** | The real Japanese map company **Zenrin** surveyed the in-game town on foot (in the game) and drew it in its real-map style, shared on social media; not an official deal | [S] [Twinfinite](https://twinfinite.net/news/yakuza-like-a-dragon-zenrin-map/) |
| **Like a Dragon open worlds** | Compact, dense Japanese street blocks make memorable small worlds | [T] [PC Gamer](https://www.pcgamer.com/games/action/a-unique-aspect-of-japanese-architecture-turned-out-to-be-a-key-reason-the-like-a-dragon-games-can-reuse-assets-so-effectively-and-deliver-more-compact-memorable-open-worlds-than-western-cities) |
| **FTF Ep 6** | A navigation app tab in a compact bottom-right phone panel | [R] §9. (Its name is FTF's; we must not reuse it.) |
| **Death Stranding, Mafia, Sleeping Dogs, Shenmue** | Not read in this session (budget). Death Stranding's route planning, Sleeping Dogs' Hong Kong phone, Shenmue's "ask a passer-by" are leads | [T] [Shacknews: plot a route](https://shacknews.com/article/114831/how-to-plot-a-route-on-the-map-in-death-stranding), [T] [Game Developer: Sleeping Dogs open world](https://gamedeveloper.com/design/how-i-sleeping-dogs-i-tackles-open-world-design) |
| **Real navigation design (Stamen)** | Keep the route line readable against the base map; **day and night styles** (dark mode cuts glare, route colour adapts); a custom position "puck" in the map's style; warn early before turns; zoom in near a turn; avoid jerky camera swings | [S] [Stamen route simulator](https://stamen.com/level-up-your-navigation-inside-stamen-designs-route-simulator/) |
| **A\* on a graph** | Standard path search on a graph with a distance heuristic | [T] [Red Blob Games: Introduction to A*](https://www.redblobgames.com/pathfinding/a-star/introduction.html) (the reference everyone uses; content [U] from memory, it is well known) |

### 3.2 Japanese map conventions

| Element | Convention | Label and source |
|---|---|---|
| Road colours (Japanese car navigation, Toyota manual) | Expressways/toll roads **orange**; **national routes (国道) pale yellow**; main, prefectural (都道府県道) and arterial roads **white**; water blue; green areas green; **station buildings and grounds (駅舎・敷地) pale brown** | [S] [Toyota navigation manual, map symbols](https://manual.toyota.jp/noah/2404/cv/ja_JP/contents/req1698825307238.php) |
| Facility symbols (GSI official) | 交番 police box **☓** (saltire); 郵便局 **〶**; 神社 **⛩** torii; 寺院 **卍**; 小・中学校 **文**; 高校 **文 in a circle**; 病院 cross in a shield | [S] [List of Japanese map symbols](https://wikiwand.com/en/articles/List_of_Japanese_map_symbols), [S] [GSI symbol list](https://www.gsi.go.jp/kohokocho/map-sign-tizukigou-2022-itiran.html) |
| Railways on GSI maps | GSI distinguishes **JR lines** and **non-JR lines** (single / double track) and JR vs non-JR stations | [S] GSI list (names only) |
| Railway line style | JR drawn as a **black-and-white alternating ("checkered") band**; non-JR as a **thin black line with short cross ticks**. Consumer web maps draw railways as a grey line with white dashes | [U] not confirmed on a page in this session (the GSI list page shows the symbols only as images) |
| Iwatsuki station | 岩槻駅 is on the Tobu Urban Park Line, i.e. a **private (non-JR) railway** | [T] [Wikipedia: Iwatsuki Station](https://en.wikipedia.org/wiki/Iwatsuki_Station_(Saitama)); [U] |
| Walking time | Japanese property and map listings count **徒歩1分 = 80 m** | [U] (industry rule, well known; not checked here) |
| Labels | Station names in a box or bold; place names in Japanese; chōme district labels (本町2丁目) | [U] |

### 3.3 What our repo already gives us [Repo]

`Assets/Iwatsuki/Layout/iwatsuki_layout.json` already holds `roads` (14, each with `polyline`, `width`, `name_ja`, `kind`, sidewalks), `junctions`
(9, with `roads` and `zebras`), `railway`, `buildings` (824), `lots` (1082), `walk_route`, `spawns` and `boundaries`. Coordinates: +X east, +Z north,
1 unit = 1 m (WORLD.md). `Tools/world/layout/build_layout.py` already writes a top-down plan `Captures/world/map_topdown.png`.
**So the road graph and the map picture can both be generated from the one source of truth, by a deterministic script, like the rest of phase W.**
The playable core is about 280 x 200 m (WORLD.md "Budgets"): the whole map fits on a phone screen at 2-3 zoom levels.

---

## 4. First-person interaction in narrative horror

### 4.1 Findings

| Topic | Finding | Label and source |
|---|---|---|
| FTF crosshair | White ring sprite (about 24 px at 1920) plus a grey dot over interactables; static | [R] §8.2; we already have `FtfCrosshair` [Repo] |
| FTF prompts | A prompt line is part of the Ep 1 UI sheet, overlay canvas, Inter font | [R] §8.2, figure 7 |
| Life is Strange | Object outline "sketched" when near; up to **four options** when close; mouse: hold LMB, move toward an option, release | [S] [Feral manual](https://www.feralinteractive.com/en/manual/lifeisstrange/latest/steam/) |
| SOMA / Amnesia (Frictional) | Doors, cupboards, cranks, switches are **click-and-drag** (LMB grab, move the mouse); released doors drift on momentum; objects lag the cursor to feel heavy; drawer contents rattle. Feels physical; harder to build than it looks; sometimes "like a lazy Jedi" | [S] [PC Gamer: SOMA's doors](https://www.pcgamer.com/au/the-weighty-doors-and-switches-of-soma) |
| Phasmophobia | **E** pick up, **G** drop, RMB use held item, **3-slot** inventory (4 in VR), **J** journal, **C** crouch, **Shift** sprint; doors and drawers: **hold LMB and move the mouse** | [S] [Shacknews](https://www.shacknews.com/article/121082/how-to-play-phasmophobia) |
| Mouthwashing | Puzzle loop is "find a key (code, chemical, gun) for a lock"; clicking used for close-up care actions | [S] [PC Gamer review](https://www.pcgamer.com/games/horror/mouthwashing-review). A guide page listing Mouthwashing PC controls ([ludo.guide](https://www.ludo.guide/guide/mouthwashing/getting-started/user-interface-and-controls)) lists actions that do not exist in that game; **treated as unreliable and not used** |
| Resident Evil 7 | Item examination: rotate items to find hidden details | [T] [GamingBolt](https://gamingbolt.com/resident-evil-7-item-examination-detailed) |
| Hold vs press | Holding buttons causes pain and fatigue; offer **toggles**, automatic actions, or a hold/toggle/auto setting; toggles are slightly slower, so give the choice | [S] [Game Accessibility Guidelines](https://gameaccessibilityguidelines.com/avoid-provide-alternatives-to-requiring-buttons-to-be-held-down/); Xbox guideline 107 [T] [Microsoft](https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/107) |

### 4.2 Patterns

1. **Press for most things, drag only when the physical act is the point.** Physics drag (SOMA, Phasmophobia) suits slow, careful horror where opening a
   door *is* the tension. It costs implementation time and tuning and can misbehave on narrow Japanese house doors and sliding doors.
2. **Japanese buildings need sliding doors (引き戸, 襖, 障子) and shutters**, not only hinged doors [U, common knowledge]. A press-to-toggle system with an
   animation per door type covers hinged, sliding and shutter doors with one component.
3. **Inventories in narrative horror are tiny or invisible.** Phasmophobia: 3 slots [S]. FTF shows no inventory grid on screen in the report's frames [R]
   (no inventory UI is listed in §8.2). Mouthwashing: keys found for locks [S].
4. **Accessibility costs little if planned**: remappable actions, hold/toggle options, subtitles always on by default.

---

## 5. Save systems in short narrative horror

| Game | Model | Label and source |
|---|---|---|
| **Mouthwashing** | **Autosave at checkpoints only, no manual save**; a short **datamosh effect** signals the save; one file `StoryProgress.dat`; progress since the last checkpoint is lost on quit | [S] [GamerBlurb](https://gamerblurb.com/articles/mouthwashing-how-to-save) |
| **Alien: Isolation** | **Only manual save stations**, no checkpoints: card into a terminal, warm-up, three lights / three beeps (a short, interruptible ritual). Chosen because an adaptive enemy breaks checkpoints. Players felt anxiety looking for terminals and relief at them; losing progress felt fair because it was their choice | [S] [Game Developer deep dive](https://gamedeveloper.com/design/game-design-deep-dive-the-save-system-of-i-alien-isolation-i-) |
| **Life is Strange** | **Checkpoints** (a journal icon bottom-left when one is reached); "Reload last checkpoint"; save slots; chapter replay from slots 2/3 without touching slot 1 | [S] [Feral manual](https://www.feralinteractive.com/en/manual/lifeisstrange/latest/steam/) |
| **Fears to Fathom** | Episodes are short (about one sitting); its save behaviour is not in our report | [U] (no source read) |
| **Signalis** | Save rooms as a tension device | [T] [Dread Central](https://www.dreadcentral.com/editorials/493266/signalis-sows-terror-through-clever-save-point-design/) |
| **Safe writing in Unity** | Write to a temp file, then replace; keep a backup; version the format and migrate | [T] [uhiyama-lab](https://uhiyama-lab.com/en/notes/unity/unity-save-data-versioning-migration/), [T] [dev.to](https://dev.to/gamedevtoollab/unity-save-data-writing-tips-make-local-saves-harder-to-break-and-easier-to-recover-5bi9); [U] standard practice |

Patterns: short narrative horror leans on **automatic checkpoints** (Mouthwashing, Life is Strange); **manual save points** add tension but only pay off when
there is a real threat (Alien: Isolation). The save indicator is small and brief (an icon, or a short effect in the game's own visual language).

---

## Recommendations for our game

Everything below is **[P]** (our proposal) unless a label says otherwise. Numbers are starting values for playtesting.

### R1. Controls (keyboard and mouse)

Uses the Input System (the project runs it only: `activeInputHandler: 1` [Repo ProjectSettings]) through an `.inputactions` asset so every action can be
rebound in the options (Input System rebinding API). Debug keys of the Look Lab and the Iwatsuki world (N, ` / F1, F1-F8, K, Y, U, X, 9, 0 ...
[Repo `Assets/LookLab/Scripts`, `Assets/Iwatsuki/Scripts`]) must be off in game builds, or kept away from game keys (F5 is a debug key today).

| Action | Key / mouse | Hold or press | Notes |
|---|---|---|---|
| Move | W A S D | hold | |
| Look | Mouse | | Sensitivity and invert Y in options |
| Sprint | Left Shift | hold (option: toggle) | FOV 65 eased 0.75 s already exists (CLAUDE.md camera table); **no stamina bar** in the core; add a hidden limit only if a chase needs it |
| Crouch | C (option: Left Ctrl) | toggle (option: hold) | Lowers eye 1.60 m to about 1.05 m over 0.25 s |
| Interact / pick up / open / talk | **E** or **left mouse** | press | Both bound by default: E for players from FTF-like games, LMB for mouse-only play |
| Inspect a held object | (automatic on pick-up of inspectable items) | | See R5 |
| Rotate in inspect | Hold LMB + move mouse (or W A S D) | | |
| Zoom in inspect | Mouse wheel | | |
| Read text on inspected item | R | press | Shows a crisp transcript (overlay) |
| Put back / close inspect | RMB or Esc or Q | press | |
| Keep item (from inspect) | E | press | |
| Phone up / down | **Tab** (alt: middle mouse) | press = use, hold = peek (see R2) | Option: "Tab always opens full phone" |
| Phone: switch app | 1 2 3 or click the dock | press | 1 Messages, 2 Video, 3 Map |
| Phone: answer choice | click, or 1-3 while the reply sheet is open | press | |
| Pockets (small inventory) | I | press | See R6 |
| Pause menu | Esc | press | Esc first closes phone / inspect, then pauses |
| Skip / hurry subtitle line | none | | Do not allow skipping in the core (horror timing) |
| Quick save / load | none | | See R7: no quick saves |

**Gamepad (later, optional):** left stick move, right stick look, **A / Cross** interact, **B / Circle** back / put down, **Y / Triangle** phone
(hold = peek), **X / Square** read text, **L3** sprint (toggle), **R3 or B outside menus** crouch, **D-pad left/right** switch phone app,
**Menu / Options** pause, **View / Touchpad** pockets. In inspect: right stick rotates, triggers zoom. UI must show the prompt glyphs of the active device.

### R2. Phone behaviour

- **Look:** our own design. Overlay canvas (Screen Space - Overlay, crisp, per CLAUDE.md UI table and §8.2 [R]). Portrait phone in the
  lower right quarter, about 38 % of screen height when "peeking", centred and about 80 % of screen height when "in use". A thin, plain bezel
  (no real brand, no notch copy of a real model). Status bar: **in-game time (24 h, e.g. 18:42)**, an invented carrier name, signal bars, battery %.
  The battery is a story lever (it can drop in later chapters), not a resource to manage in the core.
- **Raise:** 0.25 s slide-up with a slight ease (not instant like FTF, because ours is a hand-held device). Lower: 0.2 s.
  A soft "lift" foley is allowed; the audio rules forbid sound on *screen fades* only (CLAUDE.md audio rule 8).
- **Two modes:**
  - **Peek** (hold Tab): phone in the lower right, read-only, **player can walk and look** (sprint off, speed x0.7). Shows the last-used app:
    the newest message thread, the paused video frame, or the map with the route following the player. This is what makes walking navigation work.
  - **Use** (tap Tab): phone centred, **mouse cursor on the phone, movement and look stop**, the game image behind is darkened and blurred
    (we already have a backdrop blur shader in `Assets/FtfLook/Runtime/UI/Shaders/` [Repo]; FTF uses the same idea [R]).
- **Time does not stop** in either mode: NPCs, audio, scripted timers keep running (as in FTF [R]). Exceptions are set by the story script: a
  scripted beat may lock the phone or force it down. A scare is never placed less than 2 s after the phone is raised unless the beat is designed around it.
- **Messages app (invented name, e.g. "ことづて Kotozute" or "ツナグ Tsunagu"):**
  - Threads list with unread badges (SIMULACRA's badge-as-quest-marker [S]). Bubbles in our own colours (not FTF's #0980FF / #F3F3F3 pair).
  - Incoming: a typing indicator ("..." in a bubble) shown for `clamp(0.8 + 0.035 * characters, 1.0, 4.0)` s **[P]**, then the bubble; when the
    phone is down, the existing notification banner (slide 1 s, hold 5 s [R]) plus the T1 message sound [Repo] and a short vibration buzz.
  - **既読 read marks** under the player's sent messages; the story can use "read, no answer" and "read by someone impossible" beats [U convention].
  - **Replies by choice:** when a message needs an answer, a reply sheet with **2-3 short options** (Mr. Robot, Sara is Missing [S]). After the
    choice, the player's bubble is "typed" automatically at about 30 characters/s with an optional Emily-is-Away mode ("press any key to type") in
    accessibility/options **[P]**. No free typing.
  - Unanswered messages: at most one follow-up ("wait" in Mr. Robot's terms [S]) after 45-90 s of game time, never a stream. Story never blocks on
    an optional reply; it blocks only on replies the script marks `required`, and then the objective line says so.
  - Volume: no filler spam in the core; at most one texture message per scene (Mr. Robot's wrong-number idea [S]), and **no message ever arrives
    during an NPC conversation** (Cyberpunk lesson [S]). Calls are out of scope for the core.
- **Data model:** threads and messages are authored data (ScriptableObject or JSON) with ids; the story system "delivers" a message id; the phone stores
  delivered / read / answered(choiceId). This is what the save file records (R7).

### R3. Short-video app

- **Name ideas** (invented; a trademark check is a human task, add to HUMAN_TODO.md when chosen):
  1. **スキマ "Sukima"** ("gap": scrolling in the gaps of the day, スキマ時間; also the gap a thing watches you through). Strongest horror double meaning.
  2. **チラリ "Chirari"** ("a glimpse").
  3. **ミセル "Miseru"** ("to show").
  Colour: one warm accent (for example a coral or amber) on black; logo is a lettermark or a simple shape, never a note glyph or a cyan/magenta split.
- **Layout (9:16 inside the phone):** one clip fills the phone screen and loops; right column with the poster's avatar, a heart (like count), a
  comment bubble (count) and a share arrow; bottom: `@handle`, a one-line caption with hashtags and a **place tag** (e.g. 📍岩槻 本町). Top: two text
  tabs in our own words (e.g. "おすすめ / フォロー中" is generic Japanese UI wording [U], or English "Picks / Following").
- **Input:** in Use mode, **mouse wheel or drag up** = next clip, down = previous (snap with a 0.2 s ease); click = pause (Cursed Shorts' tap-to-pause
  [S]); double-click or the heart = like; comment icon opens a static comment sheet (pre-written comments, scrollable). In Peek mode the current clip
  keeps playing, muted unless the beat says otherwise.
- **Story in the feed:** a short, curated feed per chapter (8-15 clips, the story clips placed at fixed positions so every player meets them).
  Devices: a recurring account whose clips are filmed ever closer to the café; the same figure in the background of unrelated clips; place tags of real
  Iwatsuki public places (WORLD.md list); upload times that are *in the future* of the in-game clock; comments that answer the player's own messages;
  finally a clip filmed from where the player is standing. Likes or comments by the player can be story flags (saved).
- **Production in Unity, cheapest first:**
  1. **Pre-rendered from our own world (recommended).** A small "clip camera" script plays a scripted camera path (hand-held wobble, phone FOV about
     70 degrees, 9:16) in the Iwatsuki scenes; a batch player run writes a PNG sequence (reuse the capture tooling in `Tools/unity/`), ffmpeg encodes
     **540 x 960, 30 fps, VP8 + Vorbis WebM**, 4-15 s per clip [S codec facts; P sizes]. Bake a "phone camera" look into the clip (auto-exposure pump,
     slight sharpening, compression blocks) so it reads as a phone video, not as our VHS look. Audio from our own synth or the existing ambience beds.
  2. **Live in-engine render** of a second camera to a RenderTexture: no files, but it renders the scene twice every frame (costly on weak PCs) and
     is only needed for a "live" clip that must react to the player.
  3. **Still image + slow pan + captions** (Ken Burns) for filler clips: cheapest, still reads as a video on a small phone screen.
  Add `com.unity.modules.video` to the manifest before step 1 [Repo]. Every clip is ours (no stock footage, no AI video, unless the human decides
  otherwise and it is logged in CREDITS.md).

### R4. Map app

- **Name idea:** ミチシルベ "Michishirube" ("signpost") or "Yorimichi" (寄り道, "detour") [P]. Not FTF's navigation app name.
- **Style (Japanese map conventions):** pale warm-grey land (about #F1EEE8), buildings a slightly darker grey with thin outlines, **national route 122
  pale yellow** with a darker casing, **prefectural and local roads white** with grey casing [S Toyota conventions], narrow alleys thinner white,
  water blue, green for the shrine mound and parks, **station grounds pale brown** [S]. The Tobu line as a **grey line with white dashes** (private
  railway; consumer-map look [U]), station 岩槻 as a labelled box. GSI-style symbols for 交番 ☓, 郵便局 〶, 神社 ⛩, 寺 卍, 学校 文 [S]. Labels in
  Japanese (Noto Sans CJK JP, already used and credited in phase W [Repo WORLD.md]); the player's key places (home, café, station) carry a small English
  gloss: **human decision** (the world rule says in-world signs are Japanese and never translated; the phone is UI, so this is open).
  A night palette (dark grey land, dimmer roads, same route colour) for night scenes, as Stamen recommends [S].
- **Map picture:** generated offline by a deterministic Python script from `iwatsuki_layout.json` (like `build_layout.py`'s `map_topdown.png`
  [Repo]) at 4 px per metre for the 280 x 200 m core (1120 x 800 px plus margin), saved as a texture; two palettes. No in-game top-down camera needed.
- **Route drawing:**
  1. Build a **walking graph** from layout `roads` (centre polylines, offset to the sidewalk side where the road has one), `junctions` (with `zebras`
     as the legal crossing edges), plus hand-listed alleys and paths. Store it as JSON next to the layout, generated by the same script.
  2. **A\*** on that graph (edge cost = length; x1.5 for road segments without a sidewalk; crossings only at zebras or junctions; Euclidean
     heuristic). The graph is tiny (dozens of nodes), so A* runs in well under a millisecond.
  3. Snap the player and the destination to the nearest edge; the path is a polyline drawn on the map image as a **thick line with a white casing**
     (route colour a saturated blue, about #2D7FF9, readable on both palettes); the walked part fades out.
  4. **Off-route:** if the player is more than 8 m from the path for 2 s, recompute (GTA V style automatic recalculation [S]).
- **Player marker:** blue dot with white ring and a **heading cone** (60 degrees, translucent) from the camera yaw. Map is **north-up** by default
  with an option "heading-up". Pinch-like zoom via mouse wheel, 3 levels.
- **Text:** destination name, **残り 240 m · 徒歩 3分** (distance and walking minutes at **80 m per minute**, the Japanese listing rule [U]), next turn
  ("次の交差点を右" / "Turn right at the next junction", language per the UI-language decision).
- **In Peek mode** the map recentres on the player and follows the heading, so the player can walk with the phone up (R2).
  No world-space route markers, no floating waypoint arrows in the 3D world (the GTA IV lesson: look at the world [S]).

### R5. Interaction rules

1. **Crosshair:** keep `FtfCrosshair` (ring + grey dot over interactables [R]). The dot appears only when an interactable is within **2.0 m** and
   within a ray/sphere cast of radius 0.05 m from screen centre.
2. **Prompt:** one line under the crosshair, Inter, small, overlay: **"E  Open"** / "E  Take" / "E  Talk" (verb from the object, key glyph from the
   active device). English UI text [P; WORLD.md says spoken lines are English]. No outlines or glow on objects (keeps the look clean).
3. **Press by default.** Hold (0.6 s with a fill ring around the crosshair) only for consequential or irreversible acts (leave an area, hand over an
   item). An option turns all holds into presses [S accessibility guideline].
4. **Doors:** press-to-toggle with an animation per type: hinged (90 degrees in 0.6 s, ease-out), **sliding (引き戸 / 襖, 0.5 s)**, shutter (scripted).
   Locked doors rattle and show "Locked". Doors never trap or push the player through geometry (open away from the player when possible).
   Physics drag like SOMA [S] is **not** recommended for the core: high cost, little gain in a town-and-café game.
5. **Drawers and cupboards:** press-to-toggle, 0.35 s slide; contents are separate interactables.
6. **Light switches:** press-to-toggle with a click. **Lighting constraint [Repo CLAUDE.md lighting table]:** our scenes are baked (baked area lights,
   max 4 overlapping Mixed lamps, shadowmask). A switchable light must be a Mixed or Realtime light planned in the lighting setup, or a fake (emissive
   swap only). This is a level-design rule, not a code detail.
7. **Pick-up:** E on a takeable item; inspectable items open the inspect view first, plain items go straight to the pockets with a small text toast
   ("Took: 鍵 / key").
8. **Inspect view:** item lerps to 0.35 m in front of the camera in 0.25 s; background darkened and blurred (same backdrop as the phone); LMB drag
   rotates (yaw and pitch, pitch clamped 80 degrees); wheel zooms 0.22-0.5 m; **R reads** text on the item (crisp overlay transcript, so players never
   need to zoom to read Japanese handwriting); E keeps it, RMB/Esc puts it back. Time does not stop (same rule as the phone).
9. **Talk:** E on an NPC starts the conversation; the phone cannot be raised during it.

### R6. Inventory size

- **"Pockets", not a grid:** at most **6 key items** [P], no stacking, no consumables, no weight. Opened with **I** as a small list with item names
  and one line of text; selecting an item inspects it.
- **Context use:** items are used automatically when the player interacts with the matching target (key on its door, order slip at the counter).
  No "use item on" menus.
- The phone is not an inventory item; it is always carried.
- Rationale: FTF shows no inventory UI [R]; Phasmophobia keeps 3 slots [S]; narrative horror wants hands free and screen clean.

### R7. Save model and save data

- **Model:** **chapter autosave + save points**, matching the brief.
  - **Autosave** at the start of each chapter/scene and after major story beats (never during a scripted scare, never while the phone is in Use mode).
  - **Save points**: a few diegetic places where the player can save by choice, e.g. **the staff locker in the café back room and the player's
    apartment desk** [P]. Short ritual (about 1.5 s: locker clicks shut) in the spirit of Alien: Isolation's terminals [S], but without its threat
    model; no save points inside danger areas.
  - **No quick save / quick load** (protects scripted timing).
- **Slots:** one **profile** with **one rolling autosave** (written as two files, current + previous, so a crash mid-write never loses everything) and
  **three manual slots** written only at save points [P]. "Continue" loads the newest of all. After finishing, **chapter select** (Life is Strange
  model [S]) without overwriting the slots.
- **Indicator:** a small icon in the bottom-right corner (overlay, crisp), shown for at least 1.5 s per save: a phone outline with a filling bar, or a
  tiny 保存中 / "Saving" label [P]. Not a full-screen glitch (CLAUDE.md "what not to add": no tape noise or tracking bars in gameplay; Mouthwashing's
  datamosh [S] does not fit our rules).
- **Writing:** JSON via `JsonUtility` (or a small hand-written serializer) to `Application.persistentDataPath`, **write temp file, then replace,
  keep `.bak`**, `saveVersion` field with migrations [T sources above; U standard practice]. Settings in a separate file.
- **Save data list:**

| Group | Fields |
|---|---|
| Header | `saveVersion`, game build id, UTC timestamp, total play time, slot kind (auto / manual / chapter), chapter id, display name, thumbnail (small PNG, optional) |
| Scene and player | scene name, time-of-day state (evening / night, in-game clock minutes), player position, yaw, pitch, crouch state |
| Story | flag dictionary (string -> bool/int), current objective id, completed beat ids, NPC states (id -> state id, position only if free-roaming) |
| World objects | per persistent id: door open/closed/locked, drawer open, switch on/off, item picked up / placed, one-shot triggers fired |
| Pockets | ordered item ids (max 6), item ids already inspected |
| Phone: messages | per thread: delivered message ids, read flags, answered choice ids, unread count, pending (scheduled) messages with remaining delay |
| Phone: video app | unlocked clip ids, watched ids, liked ids, current feed position |
| Phone: map | discovered places, active destination id (or none), palette |
| Phone: status | battery % (if the story uses it), carrier/signal state (if the story uses it) |
| Audio state | which ambience profile is active; options T1/T2 live in settings, not here |
| Not saved | physics debris, NPC mid-animation (they restart at the beat), camera FOV/zoom, open UI state |

Every saveable object gets a stable **persistent id** (GUID string set in the editor, checked for duplicates by an editor validator), so saves survive
scene edits.

### R8. Cross-cutting checks for the implementation team

- All new UI on **Screen Space - Overlay** canvases with Canvas Scaler (CLAUDE.md UI table; §8.2 [R]); the phone canvas may reuse the FTF-derived
  1024 x 768, match 0.956 scaler values from the report, which are layout numbers, not assets.
- New assemblies must respect rule 8 (FtfLook never references the demo) and the audio rules (FtfLook never references FtfAudio).
- Story texts, clip captions, comments, app names: our own words (rule 5). Japanese copy should be reviewed by a native speaker (human task).
- Add `com.unity.modules.video` before video work; encode clips as VP8 WebM (Linux Editor) [S].
- Log any new free font, icon set or sound in CREDITS.md.

---

## Open questions and leads (not resolved in this session)

1. Railway line styles on GSI maps and on consumer Japanese maps: confirm with the GSI symbol detail pages (images) before drawing the Tobu line [U].
2. 徒歩1分 = 80 m: confirm the rule's source (Japanese real-estate fair-competition code) [U].
3. FTF's save behaviour per episode: not in our report [U].
4. Persona 5 phone chat, Night in the Woods chat, Sleeping Dogs phone, Death Stranding route planning, Shenmue, Mafia, RE7 inspection: only titles seen [T].
5. Firewatch radio: exact input (hold to raise?) and whether choices are timed [U].
6. Trademark check for the chosen app names (human; J-PlatPat).
7. UI language for map labels and prompts (Japanese, English or both): human decision.
8. Whether ffmpeg with libvpx is available in the build container [U].

## Sources (read in this session)

- Our report: `docs/fears-to-fathom-visuals/README.md` §8.2 (UI table), §9 (per-episode table), §10.6.
- https://www.gamedeveloper.com/design/deep-dive-turning-phone-ux-into-game-mechanics-in-horror-game-i-simulacra-2-i-
- https://gamedeveloper.com/design/game-design-deep-dive-realistic-chat-in-i-mr-robot-1-51exfiltrati0n-i-
- https://gamedeveloper.com/design/deep-dive-i-telling-lies-i---making-a-mechanic-out-of-scrubbing-video
- https://www.gamedeveloper.com/design/let-s-talk-about-emily-is-away-cibele
- https://en.wikipedia.org/wiki/Emily_Is_Away
- https://www.148apps.com/reviews/sara-is-missing-review
- https://www.feralinteractive.com/en/manual/lifeisstrange/latest/steam/
- https://pcgamer.com/seriously-cyberpunk-2077-stop-it-with-all-the-phone-calls-and-texts
- https://www.superjumpmagazine.com/the-phones-of-2077/
- https://www.inverse.com/article/11478-firewatch-showcases-the-power-of-dialogue-in-video-games
- https://media.gdcvault.com/gdc2018/GameNarrativeReview/Laks_GNR-James-Laks-Firewatch.pdf
- https://www.cinemablend.com/games/Navigate-Firewatch-With-Your-Own-Printable-Game-Maps-121407.html
- https://www.gamepressure.com/firewatch/pc/z58526
- https://gdconf.com/news/come-gdc-2017-hear-firewatchs-unique-dialog-system-works
- https://www.gamesradar.com/the-scariest-game-ive-played-all-year-is-a-japanese-horror-about-the-dangers-of-stalkers-and-online-fame
- https://samurai-gamers.com/like-a-dragon-infinite-wealth/smartphone-features-guide/
- https://watchdogs.fandom.com/wiki/Smartphone
- https://watchdogs.fandom.com/wiki/ScoutX
- https://store.steampowered.com/app/3686920/_/ and https://steambase.io/games/cursed-shorts/info
- https://digitaltrends.com/gaming/influenced-indie-horror-visual-novel
- https://pcgamer.com/hypnospace-outlaw-review
- https://news.xbox.com/en-us/2023/02/17/making-live-tv-for-not-for-broadcast/
- https://docs.unity.com/en-us/engine/6000.3/manual/video/player/rendertexture
- https://docs.unity.com/en-us/engine/6000.3/manual/video/sources/file-compatibility
- https://gta.fandom.com/wiki/GPS
- https://kotaku.com/youve-been-playing-gta-iv-wrong-5828760
- https://twinfinite.net/news/yakuza-like-a-dragon-zenrin-map/
- https://stamen.com/level-up-your-navigation-inside-stamen-designs-route-simulator/
- https://manual.toyota.jp/noah/2404/cv/ja_JP/contents/req1698825307238.php
- https://wikiwand.com/en/articles/List_of_Japanese_map_symbols
- https://www.gsi.go.jp/kohokocho/map-sign-tizukigou-2022-itiran.html
- https://www.pcgamer.com/au/the-weighty-doors-and-switches-of-soma
- https://www.shacknews.com/article/121082/how-to-play-phasmophobia
- https://www.pcgamer.com/games/horror/mouthwashing-review
- https://gameaccessibilityguidelines.com/avoid-provide-alternatives-to-requiring-buttons-to-be-held-down/
- https://gamerblurb.com/articles/mouthwashing-how-to-save
- https://gamedeveloper.com/design/game-design-deep-dive-the-save-system-of-i-alien-isolation-i-
- Fetched but unusable: https://fearstofathom.fandom.com/wiki/Fears_to_Fathom_-_Home_Alone (no controls or save info),
  https://itch.io/blog/533534/making-ui-come-to-life-study-of-persona-5 (no phone content),
  https://www.ludo.guide/guide/mouthwashing/getting-started/user-interface-and-controls (unreliable, contradicts the game).
