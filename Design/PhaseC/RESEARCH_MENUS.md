# Menu research: main menu, pause menu, settings, saves and first launch (Phase C)

Research report and recommendation for the main menu, pause menu, settings, save model and first-launch flow of our
Iwatsuki horror game. Written 2026-12-11. Rule 5 holds: we study how other games work and write our own wording,
layout and art. Nothing here is to be copied: no logos, no menu texts, no sounds, no fonts taken from any of these games.

Our constraints come from CLAUDE.md: the menu is a 3D rig with its own camera (FOV 47.3, Menu preset: grain 0.033,
bleed 2.5 px, gain x1.36, menu-only tape/line/signal noise, no PPv2, so no AO and no bloom), a Screen Space - Camera
canvas bound at near + 0.04 so the menu text smears with the picture, a menu drone (`FtfMenu_Drone`) plus hover/click
sounds (`FtfUI_Hover`, `FtfUI_Click`) and the `Menu` mixer snapshot. "What not to add" stays in force: no vignette,
no grading/LUT, no DoF, no motion blur, no fog, no scanlines, no camcorder HUD, no tape noise in gameplay.

## Evidence tags

| Tag | Meaning |
|---|---|
| **[V]** | Verified: I opened the cited page in this session and it says this. |
| **[R]** | From our own research report in this repo (`docs/fears-to-fathom-visuals/README.md`, `docs/fears-to-fathom-audio/README.md`), which itself carries [C]/[L] labels; the § is given. |
| **[S]** | Search hit only: the result title supports the claim, the page was not opened. |
| **[U]** | Unverified: common knowledge or my memory of the game, not checked in this session. Treat as a hint, confirm before relying on it. |

**Limitation.** The shared web-fetch budget (100 pages per hour for all agents together) ran out early in this session,
and refills came one page at a time. About 25 pages were read. Many per-game details that are usually seen only in
gameplay videos (backgrounds, camera moves, item order) could not be checked and are marked [U]. Game UI Database and
Interface In Game were not reachable through search results. The recommendation (part C) does not rest on any [U]
item alone.

---

## A. Per-game findings

### A.1 Fears to Fathom (Rayll Studios), all episodes

Our closest reference: the same look family and the same scale (short episodic first-person walking horror).

| Topic | Finding | Tag / source |
|---|---|---|
| Ep 1 main menu | Live 3D exterior behind right-aligned Inter Bold entries: Episodes, Discord, Credits, Exit; a pink hand-lettered title logo; camera glides between two poses; **no options page**. | [R] visuals §8.2 table, `docs/fears-to-fathom-visuals/README.md` l. 436 |
| Ep 1 menu render path | No PPv2 on the menu camera; VHS filter with tape noise, line noise, signal noise and floating lines **only in the menu**; grain 0.033, bleed 2.5; gain x1.36; menu canvas Screen Space - Camera (plane 0.34, near 0.3), so title and entries are smeared (~25 px red trail behind the logo). Mean luma about 23/255. | [R] visuals §4.1, §8.2, §10.5, §10.12, fig 5 |
| Ep 1 settings | "Nothing is adjustable in game": no settings menu; resolution and quality come from Unity's launcher dialog. No volume slider, no audio settings, **no pause**. | [R] visuals summary #17; audio README "Options" row (K§8) |
| Ep 1 mouse sensitivity | A Steam thread: a player could not find any sensitivity setting and found the mouse "so damn slow"; the only reply says the developer did not include one and suggests changing the OS pointer speed. | [V] [Steam discussion](https://steamcommunity.com/app/1671340/discussions/0/4035851135388007808) |
| Ep 2 (Norwood Hitchhike) | First in-game graphics menu: quality slider ("Ultra"), "Texture Full Res", "AA: Off", V Sync, Windowed, Back; drawn inside the filter (a glitch line runs through it). | [R] visuals §9, fig 22 |
| Ep 3-4 (Carson House, Ironbark Lookout) | Menus still inside the filter; Ep 4 adds a **gamma calibration** slider with the hint "Suggested 0.9 - 1.3" and native ultrawide. Menu hover sound reused Ep 3-4. Audio settings: players report none. | [R] visuals §9 (fig 22), FX§4.2; audio README rows "Menu hover reused", "Audio settings" |
| Ep 1-3 menu music | The Ep 1 menu drone (2D, volume 0.35, about -28.9 LUFS) is reused in the Ep 2 and Ep 3 menus. | [R] audio README "Menu drone reuse" |
| Ep 4 (Ironbark Lookout) store page | Subtitles in 9 languages; features "VHS film aesthetic", texts from NPCs, "Player voice activity". No save, settings or accessibility info on the page. | [V] [Steam 2506160](https://store.steampowered.com/app/2506160?l=english) |
| Ep 4 options database entry | Only languages, subtitles (10 languages), mouse and keyboard only, Steam Deck "Playable". No graphics, audio or accessibility options recorded. | [V] [GOFDB Ironbark Lookout](https://gofdb.com/game/fears-to-fathom-ironbark-lookout-pc) |
| Ep 5 (Woodbury Getaway) store page | Same pattern: subtitles in 8 languages, "VHS film aesthetic", voice activity; no save or settings info; no content descriptors. | [V] [Steam 2961530](https://store.steampowered.com/app/2961530/Fears_to_Fathom__Woodbury_Getaway/) |
| Ep 5-6 menus | No menu frames were available to our earlier research; Ep 6 has a "redesigned UI". | [R] visuals FX§4.2, §9 caveats |
| Saves | Episodes are 1-2 h; how progress is saved in Ep 2-6 (checkpoints, day select) was not found. | [U] |

**Praise and complaints.** Reviewers and players praise the atmosphere, not the menus. The recurring complaint is the
missing basics: no mouse sensitivity (above), no audio sliders. The settings grew slowly from nothing (Ep 1) to a graphics page
(Ep 2) to gamma (Ep 4).

### A.2 Chilla's Art (The Convenience Store, Night Delivery, The Closing Shift)

The closest Japanese reference: short first-person J-horror walking games with a VHS/CRT filter.

| Topic | Finding | Tag / source |
|---|---|---|
| Filter can be switched off | Every store page says "VHS effects can be turned off in the options menu" (CRT phosphor trails, tape noise, interlacing, jitter). | [V] [The Closing Shift](https://store.steampowered.com/app/1843090/The_Closing_Shift), [Night Delivery](https://store.steampowered.com/app/1611490/Night_Delivery/?l=english), [The Convenience Store](https://store.steampowered.com/app/1228520/The_Convenience_Store/) |
| Saves | The Closing Shift: "Autosaves every checkpoint". The others do not say. | [V] [The Closing Shift](https://store.steampowered.com/app/1843090/The_Closing_Shift) |
| Headphones | The Convenience Store system requirements: "Wear headphone". Night Delivery advises headphones and playing in the dark. | [V] same pages |
| Content warning | Night Delivery: "Please note that there are shocking scenes" plus descriptors (suicide, gore, violence, psychological fear). | [V] [Night Delivery](https://store.steampowered.com/app/1611490/Night_Delivery/?l=english) |
| Languages | Interface and subtitles in English, Japanese, Korean (+ Chinese, Vietnamese, German, Russian in later titles); full audio Japanese only (Convenience Store). | [V] same pages |
| Menu look | A title over a still or slowly moving scene with the game's VHS filter; settings in a plain list (graphics, VHS, sensitivity, volume). | [U] |

### A.3 The Exit 8 (Kotake Create)

| Topic | Finding | Tag / source |
|---|---|---|
| Motion-sickness settings named on the store page | "If you are easily intoxicated, changing the following settings may help": **Camera Shake** (0.0 disables the walk/run shake), **Camera Acceleration** (30.0 = no movement delay), **Camera Sensitivity** (default 1), **Motion Blur** (disable at 30 FPS), **Preset** (Low for weak hardware). | [V] [Steam 2653790](https://store.steampowered.com/app/2653790/The_Exit_8/) |
| Length, saves | 15-60 minutes; no save information on the page. | [V] same |
| Languages | Store table lists 10 interface languages, but the description says Japanese and English only (inconsistent page); no subtitles listed. | [V] same |
| Menu | Very spare title over the corridor itself; the game starts in the space the menu shows. | [U] |

The lesson: a game built on walking and looking at a space publishes its camera-comfort options on the store page itself.

### A.4 Mouthwashing (Wrong Organ)

| Topic | Finding | Tag / source |
|---|---|---|
| Scrapped diegetic menu | An early main-menu blockout exists out of bounds: a diegetic system with vertical screens and medical equipment. It "was scrapped due to technical limitations, including the game's low resolution, which made text hard to read." | [V] [TCRF Mouthwashing](https://tcrf.net/Mouthwashing) |
| Chapter select | A developer mode opened from the main menu lets you start at any chapter (also L3 + R3 in game). | [V] same |
| Content descriptors | "Extreme violence, gore, mutilation and worse on PSX-style characters." Interface and subtitles in 16 languages. | [V] [Steam 2475490](https://store.steampowered.com/app/2475490) |

**Direct lesson for us:** our menu text goes through a 2.5 px bleed, grain and tape noise. A low-fi filter over menu
text is exactly where readability breaks. Keep smeared text to a few large words and put dense settings text where it stays readable.

### A.5 Inscryption (Daniel Mullins)

| Topic | Finding | Tag / source |
|---|---|---|
| Title screen changes with the story | "The main menu takes on slightly different colors reflecting the atmosphere of each act." | [V] [TV Tropes Inscryption](https://tvtropes.org/pmwiki/pmwiki.php/VideoGame/Inscryption) |
| Continue only at first | At first only "Continue" exists; "New Game" is missing and unlocked later, and it does not restart from scratch. | [V] same |
| Diegetic options in play | In-game options and stats are physical objects on the table. | [V] same |

### A.6 Resident Evil 7, RE2 remake, Village (Capcom)

| Topic | Finding | Tag / source |
|---|---|---|
| RE Village menu background | The time of day in the menu background changes as you progress (the story covers one day). | [V] [GameSpot](https://www.gamespot.com/articles/resident-evil-villages-main-menu-has-a-subtle-easter-egg/1100-6491260/) |
| RE Village first boot (PC demo) | Initial settings in order: voice and display language, subtitles (**off by default**), audio output device, then brightness and screen size. The reviewer found first boot "a bit troublesome" (launched windowed, brightness steps skipped by accident). | [V] [Can I Play That, RE Village demo deep dive](https://caniplaythat.com/2021/05/04/resident-evil-village-demo-accessibility-deep-dive/) |
| RE Village options | Controls (vibration, 4 presets, toggle/hold run, cursor lock, primary + secondary bindings; crouch forced toggle); Camera (camera/aim speed for mouse and pad, invert, **turn off camera wobble**); Game (aim assist, damage display intensity, tutorials, HUD, reticle); Audio (voice, background, effects, menu volumes; virtual surround; output device; dynamic range); Language. **No subtitle size, background or speaker labels** in the demo. | [V] same |
| Reviewer verdict | "it does feel as if Resident Evil Village is a bit bare with accessibility"; default mouse sensitivity too low. Capcom later announced subtitle improvements and closed captions (Oct 2022 update). | [V] same; [Can I Play That game page](https://caniplaythat.com/games/resident-evil-village/) |
| RE2 remake saves | Typewriters, reusable; autosave on easier modes with a small spinning icon top-left; **Hardcore**: no autosave, a typewriter needs an ink ribbon (found in twos or threes). | [V] [GameRevolution](https://www.gamerevolution.com/guides/485541-resident-evil-2-save-saving-ink-ribbons) |
| RE7 | Saves on cassette tape recorders in safe rooms, with autosaves; menu over a dark image of the house; brightness screen with a symbol to make "barely visible". | [U] |

### A.7 Silent Hill 2 remake (Bloober Team)

| Topic | Finding | Tag / source |
|---|---|---|
| Options | Subtitles and tutorial text visibility options; aim assist magnetism low/medium/high; **separate toggles for global and in-game motion blur**; reticle visibility. | [V] [TwistedVoxel](https://twistedvoxel.com/silent-hill-2-remake-accessibility-options-revealed/) |
| Accessibility review | Praise: adjustable subtitle size, speaker names, high-contrast mode. Criticism: "menus and inventory do not offer the possibility of adjustment, which can make reading difficult"; the game "is very dark". | [V] [MundoGamer review](https://mundogamer.community/en/articles/silent-hill-2-remake-accessibility-review) |
| Pausing | James can rest only in a safe room or when the player pauses; inventory use is real-time. | [V] [Game Developer](https://gamedeveloper.com/design/fog-of-woe-what-the-silent-hill-2-remake-gets-right-about-immersing-players-in-its-world) |
| Menu, saves | Fog-wrapped title screen; red-square save points with manual slots plus autosave. | [U] |

### A.8 Alien: Isolation (Creative Assembly)

| Topic | Finding | Tag / source |
|---|---|---|
| Save stations | Saving only at in-world terminals: insert the access card, wait while the machine warms up (three beeps); "We have no 'soft saves' or checkpoints in the game." "Saving became tense. Looking for a save became tense." Some players called it "punishing". | [V] [Game Developer deep dive](https://www.gamedeveloper.com/design/game-design-deep-dive-the-save-system-of-i-alien-isolation-i-) |
| Load menu | "Load Current Save", "Load Previous Save", "Load Mission Save"; a used save point is disabled for a short time. | [V] [Feral manual](https://www.feralinteractive.com/en/manual/alienisolation/latest/steam/) |
| Main menu | Play Game (Story / Survivor) and Options; Options holds Input Mapping and Control Scheme. | [V] same |
| Front end look | Retro-futurist CRT and VHS treatment of the whole front end (made with real tube TVs and VCRs, per developer interviews). | [S] [Engadget interview](https://www.engadget.com/2014-10-07-alien-isolation-launch-interview.html), [PC Gamer](https://pcgamer.com/alien-isolation-trailer-shows-highly-scientific-vhs-mangling-visual-techniques) |

### A.9 Amnesia: The Bunker (Frictional Games)

| Topic | Finding | Tag / source |
|---|---|---|
| Saves | Manual saves only at a lantern in the Administration Room (the safe room); the pause menu has **no Save option**; a "Progress Saved" message appears only two or three times after key events; lantern count varies with difficulty. | [V] [Prima Games](https://primagames.com/tips/does-amnesia-the-bunker-have-autosave-answered) |
| First launch (series) | The Dark Descent opens with a "how to play" card (play in the dark, with headphones, do not try to fight). | [U] |

### A.10 Signalis (rose-engine)

| Topic | Finding | Tag / source |
|---|---|---|
| Save points | Red-glowing TV sets in enemy-free rooms; a high whistle and the screen turns red; slot list whose text distorts as you move; "Continue Without Saving" shows a red warning "YOU'LL REGRET THIS LATER." The writer: "The save screen feels unstable." | [V] [Dread Central](https://www.dreadcentral.com/editorials/493266/signalis-sows-terror-through-clever-save-point-design/) |
| UI and immersion | No HUD while exploring; inventory and system screens styled for the android protagonist; puzzles use a pop-up instead of opening the inventory. | [V] [Glancing Signalis](https://steventus.substack.com/p/glancing-signalis-part-1-immersion) |
| Title screen | CRT-styled title with a slow, sparse sequence. | [U] |

### A.11 Iron Lung (David Szymanski)

| Topic | Finding | Tag / source |
|---|---|---|
| Saves | Autosaves; you can stop without reaching a save point; dying returns you to the last save point. | [V] [Family Gaming Database](https://www.familygamingdatabase.com/accessibility/Iron+Lung) |
| Readability, comfort | Minimal reading, high-contrast menu text, no screen shake, no busy backgrounds, "motion sickness friendly". No subtitle feature recorded. | [V] same |

### A.12 Phasmophobia (Kinetic Games)

| Topic | Finding | Tag / source |
|---|---|---|
| Diegetic pause | Options are reached through the journal: "Journal > Pause Menu > Options > Video". | [V] [GamersDecide](https://www.gamersdecide.com/articles/phasmophobia-settings-to-improve-gameplay) |
| Defaults | Brightness defaults to the minimum; FOV up to 90; voice input push-to-talk recommended; voice recognition engine choice (Vosk); cursor brightness. | [V] same |
| Mic | Voice recognition troubleshooting is a whole support category, i.e. mic setup is a frequent pain point. | [S] [Kinetic support](https://kineticgames.zendesk.com/hc/en-gb/articles/4744572652447-Voice-Recognition-Troubleshooting) |
| Pause | Multiplayer: the world does not freeze. | [U] |

### A.13 Dredge (Black Salt Games)

| Topic | Finding | Tag / source |
|---|---|---|
| Options | Full rebinding for keyboard and pad; invert X and Y; camera sensitivity; **Motion Smoothing slider**; **camera shake slider**; five volume sliders (Master, Music, SFX, UI, Character Voices); colour-blind text colours; chromatic-aberration toggle for the panic effect; popup duration and text speed; relaxed fishing mode. | [V] [GameGrin](https://gamegrin.com/articles/how-accessible-is-dredge) |

The lesson: a stylised horror game can offer a toggle for its own panic screen effect without losing its identity.

### A.14 Visage, MADiSON, Outlast, Puppet Combo, Lethal Company

| Game | Finding | Tag / source |
|---|---|---|
| Visage | "An incredibly punishing game"; chapters started from key items and cannot be left until done; inventory "cumbersome", "clunky control settings". | [V] [TheGamer](https://www.thegamer.com/things-to-know-before-starting-visage/) |
| MADiSON | After a death "the game will save your progress and you can pick up directly before you died". | [V] [TV Tropes](https://tvtropes.org/pmwiki/pmwiki.php/VideoGame/Madison2022) |
| Outlast | The main-menu theme is its own track ("Main Menu", Samuel Laflamme, 1:46, track 1 of the OST). Menu over the asylum at night. | [V] [Outlast wiki](https://outlast.fandom.com/wiki/Main_Menu); background [U] |
| Puppet Combo | VHS "press start" title screens, low-res text; few or no options. | [U] |
| Lethal Company | Pause does not stop the world (multiplayer). | [U] |

### A.15 Indie patch notes: what players ask for after launch

| Game | Finding | Tag / source |
|---|---|---|
| The Dark Mind | Patch adding brightness, sensitivity and volume: "Many of you mentioned that you missed having settings for brightness, mouse sensitivity, and volume." | [V] [SteamDB 16736817](https://steamdb.info/patchnotes/16736817) |
| Find Yourself | "Fixed the menu" patch: added invert X/Y, sensitivity, motion blur toggle, FOV; fixed settings that reset. | [V] [SteamDB 19051659](https://steamdb.info/patchnotes/19051659) |
| Bushside Rangers | "Main menu UI has been improved, and is now less cluttered"; save system "revamped massively"; Chapter Select "now doesn't affect save files"; font changed for readability. | [V] [SteamDB 18177003](https://steamdb.info/patchnotes/18177003) |
| Dead Take | Subtitle on/off toggle added to Settings; a new-game prompt about music removed ("music now defaults to on"). | [V] [SteamDB 19747113](https://steamdb.info/patchnotes/19747113) |
| Lost Records | Subtitle colour option and a **subtitle preview** in Settings; progress saved immediately on exit to main menu. | [V] [SteamDB 18342134](https://steamdb.info/patchnotes/18342134) |

These five notes say the same thing: sensitivity, brightness, volume, subtitles and a clean save model are what players
miss first, and they are cheap to ship at launch.

### A.16 General guidance

| Topic | Finding | Tag / source |
|---|---|---|
| Menu as first impression | Max Pears (designer): the opening menu is "the initial taste" of what's to come; it expresses tone and art style; menus must not slow players down. | [V] [GamesRadar](https://www.gamesradar.com/au/the-hidden-value-of-video-game-main-menus-and-the-design-secrets-that-compel-you-to-hit-play) |
| Subtitles | At least **46 px at 1080p**, size options; a black box with adjustable opacity (outlines/shadows can hurt dyslexic readers); max 2 lines (3 at most), **38 characters per line**; on by default (about 60 % of players use them); speaker names selectable; clear sans-serif option; caption important sounds; make everything customisable. | [V] [80.lv, 10 golden rules](https://80.lv/articles/10-golden-rules-on-subtitles-for-games) |
| Brightness sliders | PC Gamer staff split: most raise brightness a little above the "barely visible" target for comfort, a few keep it dark for mood; monitor quality and glare matter. | [V] [PC Gamer](https://www.pcgamer.com/be-honest-do-you-crank-up-the-brightness-slider-in-horror-games) |

---

## B. Synthesis

### B.1 Common patterns

1. **A live, slow, dark scene behind few words.** FtF (live 3D exterior, two-pose glide), RE Village (background
   changes with progress), Inscryption (title colours change per act), Outlast, SH2R. Static art is rarer in this group.
   [R], [V] as above.
2. **Short item lists.** FtF Ep 1 has four entries; Alien: Isolation's top level has two. Nobody praises a long menu;
   Bushside Rangers patched one to be "less cluttered".
3. **Saving is part of the fiction in the games praised for tension** (Alien terminals, Signalis TVs, RE typewriters,
   Amnesia lantern), almost always **backed by an autosave** (RE2 on easier modes, Iron Lung, Chilla's Art
   checkpoints, MADiSON on death). The pure-manual model (Alien, Amnesia Bunker, RE2 Hardcore) is called "punishing" by
   some players. Pause menus of manual-save games have no Save entry (Amnesia Bunker).
4. **Load menus are small and plain**: Alien's three entries (current / previous / mission save) are the model of "save
   rotation without slot management".
5. **Settings grow after launch when they were missing**: FtF Ep 1-4 (none, then graphics, then gamma), The Dark Mind,
   Find Yourself, Dead Take. The first wave is always sensitivity, brightness, volume, subtitles.
6. **Comfort options are now expected in first-person walking games**: camera shake/bob off (Exit 8, RE Village
   "camera wobble"), motion smoothing (Dredge), motion blur off (Exit 8, SH2R), FOV (Phasmophobia, Find Yourself).
7. **Stylised filters are switchable in the genre closest to ours** (Chilla's Art "VHS effects can be turned off"; Dredge
   chromatic aberration toggle). FtF never offered it.
8. **Brightness calibration is standard** ("barely visible" screens; FtF Ep 4's gamma page with a suggested range).
9. **Menus inside a low-fi filter hurt readability** (Mouthwashing scrapped its diegetic menu for that reason;
   SH2R criticised for unscalable menu text).

### B.2 What makes a horror main menu effective

- **It is a place, not a poster.** A live view of the game's own world at the game's own light level tells the player
  what they will walk through. FtF does this with the house exterior; RE Village and Inscryption let the place change
  with progress, so the menu also records how far you got.
- **Restraint.** Few words, slow or no camera motion, one sound bed, no music cue on hover. FtF Ep 1's drone sits at
  about -28.9 LUFS [R]; the menu is quiet and leaves room for the first scare.
- **Sound carries the mood.** A low drone plus a faint, dry hover/click; the menu cut (`Menu` snapshot) silences the
  world (our A-MENU check already requires the world beds to be 60 dB down within 20 ms of the swap).
- **The menu does not lie about the look.** FtF runs the menu through the same filter as play, even stronger (grain 0.033,
  bleed 2.5, tape noise). The menu is the one place the tape noise is allowed (§10.11; DECISIONS L8).
- **It stays fast.** One key to Continue. No press-any-key gate, no long logo chain (Pears: menus "should not slow
  players down").

### B.3 Accessibility must-haves (minimum for launch)

1. Mouse sensitivity (+ separate pad sensitivity), invert Y, full key rebinding, toggle/hold choices.
2. Brightness calibration that keeps true blacks.
3. Per-bus volume sliders.
4. Subtitles on by default, size choice with a live preview, optional background box, speaker names.
5. Camera comfort: head bob reduce/off, FOV range, no forced camera shake.
6. A way to reduce flashing/noise effects (photosensitivity).
7. Readable menus: large text, keyboard and pad navigation with a visible focus, nothing that relies on colour alone.
8. Pause at any time in single player, plus pause on focus loss.
9. Content and photosensitivity notice before play.
10. Microphone strictly opt-in, with a test meter.

---

## C. Recommendation for our game

Labels: **[ours]** = our design proposal. Lines that would deviate from CLAUDE.md or the report need a DECISIONS row
before they are built; they are marked **(needs DECISIONS row)**. Our own wording throughout, nothing copied.

### C.1 First launch (once; each step can be revisited later in Options)

Every step is a black card, white text, our title-card font (VT323) for headings and Inter for body text, on a Screen
Space - Overlay canvas (crisp, like the title card, §10.6). Fades use `FtfScreenFade` (1 s in, 1 s out). The menu drone
starts at step 1 at -40 dB and rises to its level over 3 s (as the bed fade-in, S§4.2).

1. **Notice card** (5 s minimum, then "Continue"): content notice (horror themes, death, sudden loud sounds, a
   flickering picture effect in menus and in one death sequence) and a photosensitivity notice. Our own text. Shown
   again under Extras > Notices.
2. **Language** (only when more than one language ships): English (default). In-world signs stay Japanese and are
   never translated (WORLD.md).
3. **Brightness**: a calibration card drawn *through the gameplay filter* on a dark Iwatsuki still (a night alley with
   three dark marks of rising value). Text: "Raise brightness until the middle mark is just visible and the left one is
   not." Slider range 0.8-1.5, default 1.0, applied as a multiplier on the preset gain in pass 2 (x1.3 / x2.0 / x1.36
   times the user value). A multiplier keeps true blacks and leaves the bleed and grain maths unchanged. FtF Ep 4 had a
   gamma page with a suggested range [R]. **(needs DECISIONS row: user brightness multiplies the §4.1 gains; luma
   targets are measured at 1.0.)**
4. **Subtitles**: on/off (default on), size with a live preview line in the real subtitle style, background box
   none/box. See C.5 for the values.
5. **Headphones and microphone**: "Best played with headphones." Then: "This game can react to your microphone. It
   stays off unless you turn it on." Buttons: Keep off (default focus) / Turn on (opens the mic page with a device
   list and a live meter, see C.5).
6. Fade into the main menu.

Store "first launch done" in the settings file, not the save file, so deleting saves does not repeat the flow. No
"press any key" screen. Unity splash: keep it as short as the licence allows. Whether Unity 6 Personal still requires
it was not checked here [U].

### C.2 Main menu

**Background scene: a slow view in our own Iwatsuki street world, inside the existing scenes, not a separate menu
scene.** This follows the LL21 pattern (menu rig inside the evening scene).

- **Default (before the story reaches its first night): dusk, 18:40, evening scene.** Camera on the pavement of 裏小路
  looking along the alley toward the 時の鐘 silhouette against the dusk sky, with a vending machine glow
  (`Prop_VendingMachine`) and one lit upper window in frame. People recognise the place: real public landmarks only
  (WORLD.md naming rules). Note that the menu camera has no PPv2, so **emissives will not bloom here**. Pick a framing
  whose mean luma with the canvas is about 23/255 (§10.12 item 4; LL21 measured 25.9 on the Look Lab menu).
- **After the first night: the café exterior at night, closed**, seen from across the station-front street: shutter
  half down, only the staff-room light on at the back, the espresso machine's standby light (see RESEARCH_CAFE.md 5.4).
  It uses the night scene with the Menu preset (x1.36). Measure luma: the night scene walks at 12.5 with x2.0, so a
  night menu at x1.36 will be darker than 23. Frame the lit café window large, or keep the dusk view. **Decide by
  capture.**
- Switching the backdrop with progress follows RE Village (time of day follows progress) and Inscryption (title colours
  follow the acts) [V]. It costs little because both scenes already exist.
- **Camera:** FOV 47.3 (§8.1). A two-pose glide like FtF Ep 1 [R]: pose A to pose B over 40 s, ease in/out
  (smoothstep), hold 5 s, back. Translation under 1.5 m, yaw under 8 degrees, no roll, no head bob. Unscaled time.
- **World life:** the existing seeded car spawner and the vending hum keep running (Positional/Vehicle3D are cut by
  the `Menu` snapshot, so they are silent; cars may still pass visually, which is fine).
- **Look:** the Menu preset as it is (no PPv2, grain 0.033, bleed 2.5, gain x1.36, menu noise layers on). Nothing added.

**Layout** (on `FtfMenuCanvas`, Screen Space - Camera, plane near + 0.04, so it smears, §10.6, U9):

- Our own title wordmark, top right, the saturated red of U9 (its red trail is part of the look). A text wordmark for
  now; a hand-made logo later is the human's call.
- Entries **right-aligned**, Inter Bold, 26 canvas units (about 62 px at 1080p; large enough to survive the 2.5 px
  bleed and grain, unlike Mouthwashing's scrapped low-res menu [V]), off-white (0.86).
- Order, and what shows when:

| # | Entry | Shown when | Action |
|---|---|---|---|
| 1 | **Continue** | any save exists | loads the newest save (autosave or manual). A second line under it, 13 units, grey: "8月15日 (金) 21:40 · Café staff room", the in-game date and place of that save |
| 2 | **New Game** | always | if any save exists: confirmation (C.4) |
| 3 | **Load** | two or more saves exist | load page (C.4) |
| 4 | **Options** | always | options (C.5) |
| 5 | **Extras** | always | Credits, Notices, (after the ending) Chapter select |
| 6 | **Quit** | always | quits at once from the title (nothing to lose); no confirmation |

  On first launch the menu has four entries: New Game, Options, Extras, Quit. Unavailable entries are **hidden, not
  greyed out**.
- **Focus and input:** mouse hover, keyboard arrows/WASD and pad. The focused entry brightens to white and moves 4
  units left (no underline, no box). Enter/Space/A confirms, Esc/B goes back. Default focus: Continue if present,
  otherwise New Game.
- **Sound:** the existing `FtfMenu_Drone` (ST p50 -23.9 ± 1), `FtfUI_Hover` on focus change, `FtfUI_Click` on
  confirm. Nothing else: no music sting on entry, no typing sounds (S§15).
- **Version label** bottom left, 10 units, grey ("v0.3.0"), as FtF shows its version [R].

### C.3 Transitions and loading

- **Menu to game (Continue, New Game, Load):** entries fade out 0.3 s; the camera glide keeps moving; `FtfScreenFade`
  out over 1 s; the menu drone fades to silence over that second; async scene load behind black.
- **Loading screen:** black, the existing title-card style: the in-game date and place typed at 0.05 s/char, white on
  black (§10.6), e.g. "8月15日 金曜日 21:38 / 岩槻 本町". No tips, no progress bar. A small static mark bottom right only
  if loading takes more than 3 s. `Play` snapshot at scene load (S§2.2). Fade in 1 s (rig-switch timing, §8.1).
- **New Game:** the notice card is not repeated. The opening title card is the first thing seen.
- **Game to menu (pause > Return to title):** confirmation, fade out 1 s, load the menu scene, `Menu` snapshot at the
  rig swap (A103), fade in.
- **Death or failure:** the existing death stack (X), then "Continue from last save" / "Return to title" on a black card.
  Continue loads the newest save, which is the autosave just before the event (C.4).

### C.4 Save model

**Diegetic save points backed by a rolling autosave, slots kept to a minimum.** Saving at the futon and in the café
staff room fits the fiction. Our game is about walking, looking and dread, not resource survival, so losing progress
adds nothing. The pure-manual model was called "punishing" even in Alien [V].

- **Save points (manual):** the futon at home and the café staff room (bench or locker). Prompt "Rest" / "Save" (our
  wording) opens a small slot picker. The save itself: a 1 s fade to black, a quiet dry sound (bedding rustle at the
  futon; locker click in the staff room; our own foley), and "Saved" in the corner for 2 s. Saving is **safe**: no
  enemy arrives while the picker is open, unlike Alien's exposed terminals [V]. A save point cannot be used during a
  scripted sequence (it shows nothing).
- **Manual slots: 3.** Each slot shows: a small thumbnail of the view, taken without the UI and through the filter; the in-game date
  and time ("8月15日 (金) 21:40"); the place ("Café staff room" / "Home, futon"); the chapter name; play time; the real
  date. Overwriting a filled slot asks "Overwrite this save?" with **No** focused.
- **Autosave: rolling, 2 entries** ("Autosave" and "Previous autosave"), Alien's current/previous model [V], written
  (a) after each scripted event or story beat, (b) when using a save point (the autosave mirrors it), (c) at chapter
  start. Not on quit, so quitting mid-scene costs at most the time since the last event. An autosave icon: a small
  static mark bottom right for 1.5 s, on the overlay canvas, not a camcorder REC dot (§10.11).
- **Continue** = newest of all saves by real time.
- **Load page:** Autosave, Previous autosave, Slot 1-3 in one list, newest first. Delete per slot, with confirmation.
- **New Game when saves exist:** "Start a new game? Your autosaves will be replaced when the new game saves. Your
  three save slots are kept." Buttons: Cancel (focused) / Start. Nothing is deleted until the new game writes its first
  autosave.
- **Chapter select** (Extras, after the first ending): starts a chapter **without touching the save files**. Bushside
  Rangers had to patch this [V]. It is a replay tool, like Mouthwashing's developer mode [V].
- **Storage:** one JSON per save under `Application.persistentDataPath/saves/`, a format version number, written to
  a temp file then renamed (atomic), with a `.bak` of the previous file. Settings live in a separate `settings.json`.
- **Pause has no Save entry** (Amnesia Bunker [V]); the pause menu shows "Last saved: 4 min ago (Autosave)".

### C.5 Options (settings list with defaults)

Options drawn **crisp on a Screen Space - Overlay canvas** over the live, filtered menu scene. Behind it sits a flat
black panel at 70 % opacity on the right 45 % of the screen: uniform, no gradient, no blur. Reason: many small labels,
sliders and the subtitle preview must stay readable (Mouthwashing [V], SH2R menu criticism [V], 80.lv [V]), and the
subtitle preview must look exactly like the in-game overlay. The main menu itself stays camera-space and smeared.
**(needs DECISIONS row: CLAUDE.md UI table says "Menu UI: Screen Space - Camera"; the options pages become overlay.)**
In the pause menu the same pages are used.

Changes apply live. A "Reset to defaults" button per page. Values are shown as numbers next to sliders.

**Display**

| Setting | Values | Default |
|---|---|---|
| Resolution | list of the display's modes | native |
| Window mode | Fullscreen window / Exclusive fullscreen / Windowed | Fullscreen window |
| V-Sync | On / Off | On |
| Frame-rate limit | 30 / 60 / 120 / 144 / Unlimited | 60 when V-Sync is off |
| Quality | Low / Medium / High: shadow resolution and distance, texture size, realtime shadow on the directional light | High. AO and bloom stay on at every level: they are part of the look (§4.1) |
| Brightness | slider 0.8-1.5 + "Calibrate..." (opens the C.1 card) | 1.0 (needs DECISIONS row, C.1) |

**Camera and comfort**

| Setting | Values | Default | Note |
|---|---|---|---|
| Field of view | 55-80, step 1 | **60** (§8.1) | Sprint keeps +5; seated and bed views keep their §8.1 values; menu stays 47.3. **(needs DECISIONS row)** |
| Head bob | Full / Reduced (50 %) / Off | Full (§8.1 values) | Footsteps must still fire from `FtfHeadBob.Stepped` when the bob amplitude is 0 (audio rule 4: drive the step clock independently of the amplitude). **(needs DECISIONS row)** |
| Sprint FOV change | On / Off | On | |
| Hold-to-zoom | Hold / Toggle | Hold | |
| Reduce screen effects | Off / On | Off | On = menu tape/line/signal noise off, death-stack glitch flash off, stretch tears off. Bleed, grain and gain stay. Photosensitivity option. **(needs DECISIONS row)** |
| Camcorder filter | not offered at launch | | Chilla's Art lets players turn its VHS look off [V]. For us the bleed and grain are the game's identity (§10). **Open question for the human** (C.8) |

Do not add toggles for effects the game does not have (motion blur, DoF, vignette, chromatic aberration in gameplay,
film grain as a separate effect). Their absence is a feature (§10.11).

**Controls**

| Setting | Values | Default |
|---|---|---|
| Mouse sensitivity | 0.10-3.00, step 0.05 | 1.00 (calibrate so 1.00 feels like a 2-3 degree turn per cm at 800 dpi; FtF Ep 1 shipped without this [V]) |
| Controller sensitivity X / Y | 0.10-3.00 each | 1.00 |
| Invert Y (mouse, pad separately) | On / Off | Off |
| Invert X | On / Off | Off |
| Mouse smoothing | Off / Low / High | Off |
| Sprint | Hold / Toggle | Hold |
| Crouch (if added) | Hold / Toggle | Toggle |
| Key bindings | Input System rebinding, primary + secondary, "Reset all" | Unity default actions |
| Controller vibration | On / Off | On |
| Interaction prompts | On / Off | On |
| Crosshair | Ring and dot / Dot only / Off | Ring and dot (§8.2) |

**Audio** (sliders drive the exposed mixer parents; 0-100 %, 100 % = 0 dB, the calibrated level; mapping
`dB = 20 log10(v)`, 0 % = -80 dB; snapshots never touch these parents)

| Setting | Mixer parameter | Default |
|---|---|---|
| Master | `MasterVol` | 100 % |
| Ambience | `AmbienceVol` | 100 % |
| Footsteps and effects | `FoleyVol` | 100 % |
| Voices | `VoiceVol` | 100 % |
| Scares | `StingersVol` | 100 % |
| Music | `MusicVol` | 100 % |
| Interface | `UIVol` | 100 % |
| Message sound (T1) | `incomingMessageSound` | On (A106) |
| Lower ambience during title cards (T1) | `titleCardBedFade` | On (A106) |
| Lower ambience on view change (T2) | `rigSwitchDuckDb` 0 / -12 | Off (A106) |
| Mono audio | On / Off | Off (helps single-sided hearing; implement as a downmix, check it does not break the A-checks at Off) |
| Mute when the window is not focused | On / Off | On |

The renders and A-checks run at defaults, so the sliders do not change any S§11.3 result. A separate "Scares" slider
lets a player soften stingers without losing ambience; RE Village's split is similar (voice, background, effects,
menu) [V].

**Subtitles and text**

| Setting | Values | Default |
|---|---|---|
| Subtitles | On / Off | **On** (80.lv: on by default [V]; RE Village shipped off and was criticised [V]) |
| Size | Original (33 px at 1080p, §8.2 / U3) / Large (46 px) / Extra large (60 px) | **Original**, to keep the §10.6 look. Offered on the first-launch card with a preview, because 46 px is the guideline minimum [V]. **Human decision** (C.8) |
| Background | None / Box (black, opacity 25-100 %) | None (§10.6: "no outline/shadow/box") |
| Font | Serif (Libre Baskerville) / Sans (Inter) | Serif (§10.6) |
| Colour | Yellow #F4E352 / White | Yellow (§10.6) |
| Speaker names (NPC and phone voice) | On / Off | On |
| Sound captions ("[knocking]") | On / Off | Off |
| Title-card text speed | Normal (0.05 s/char) / Fast / Instant | Normal (§10.6) |
| Preview | live line in the chosen style | |

Line rules for the writers: max 2 lines, about 38 characters per line in English [V].

**Microphone** (the mic exists: `FtfMicInput`, trigger at peak > -10 dBFS, meter `clamp01(1 + dBFS/35)`)

| Setting | Values | Default |
|---|---|---|
| Use microphone | Off / On | **Off** (opt-in, C.1 step 5) |
| Input device | system list | system default |
| Trigger threshold | -30 to -3 dBFS | -10 dBFS (S§8) |
| Test | live `FtfLevelMeter` + "Say something" | |

The mic is suspended while the Menu rig is active (A70). The test meter needs it open **only while the microphone page
is visible**. **(needs DECISIONS row as an exception to A70.)** Phasmophobia's support pages show mic setup is a common
problem [S], so a working test meter matters.

**Language:** Interface / subtitles: English (Japanese later). In-world signs: always Japanese (WORLD.md).

### C.6 Pause menu

- **Opens with Esc / Start**, and **automatically when the window loses focus**. Allowed at any time, including scripted
  sequences and phone texting (single player).
- **The world freezes:** `Time.timeScale = 0`; `AudioListener.pause = true` (world audio stops); the menu UI sources
  use `ignoreListenerPause` so hover/click still sound; no drone in pause, silence plus UI clicks. **Implementation
  check:** the big sting is scheduled on the DSP clock (`PlayScheduled`, +4.5 s, A61). Pausing must re-schedule pending
  DSP events by the paused duration, or the sting fires into the pause. `FtfHeadBob`, `FtfFovKick` and
  `FtfViewpointRig` advance on `Time.deltaTime` and stop by themselves. `FtfRigSwitcher` runs on **unscaled** time by
  design (C7; its header: a paused game must still finish its fade), so a switch already running finishes during pause.
  Either block the pause until that switch ends (at most 2.5 s), or accept it.
- **Picture:** the last gameplay frame stays rendered through the filter. `FtfRecipeLook` reads `Time.frameCount` (keeps
  counting in pause) and `Time.time` (stops at `timeScale` 0). Check which of the two drives the grain and the jitter
  seed: the grain should keep moving so the frame does not look like a broken still. The 70 % black flat panel on the
  right as in C.5. **No** blur, vignette or desaturation. **No** tape noise in pause (it is a gameplay state, §10.11).
- **Items** (overlay canvas, crisp, Inter Bold 20 units, left-aligned in the panel):

| # | Item | Action |
|---|---|---|
| 1 | Resume | also Esc |
| 2 | Options | the C.5 pages |
| 3 | Load | load page (C.4); confirmation "Unsaved progress since <time> will be lost." |
| 4 | Return to title | confirmation with the same line; **No** focused |
| 5 | Quit game | confirmation with the same line; **No** focused |

- Under the items, grey 11 units: "Last saved: 4 min ago (Autosave)" and the current chapter name.
- No Save entry (C.4). No map, no objectives page at this stage.

### C.7 What we deliberately leave out

- A "press any key" title gate, logo chains, menu music stings, hover animations beyond a brighten-and-nudge.
- A camcorder HUD in any menu (REC, battery, timecode) and tape noise outside the main menu (§10.11).
- Blur, vignette or darkening gradients behind menus. Only a flat uniform panel.
- Social links in the menu (FtF Ep 1 had a Discord entry [R]); Extras > Credits is enough.
- Settings for effects that do not exist (motion blur, DoF, etc.).
- Saving that exposes the player to danger (Alien terminal pattern): it does not fit a walking-horror game.

### C.8 Decisions for the human

1. **Camcorder filter off-switch** (Chilla's Art has one [V]; FtF never had one [R]). Proposal: not at launch; offer
   "Reduce screen effects" (noise, tears, glitch) instead. Bleed and grain stay.
2. **Default subtitle size**: Original 33 px (look fidelity, §10.6) vs Large 46 px (guideline minimum [V]). Proposal:
   Original by default, the choice shown on the first-launch card with a preview.
3. **Menu backdrop after the first night**: café exterior at night (needs a luma check at x1.36) or keep the dusk
   alley for the whole game.
4. **Options pages as overlay (crisp) instead of camera-space**: proposal yes (readability); the title and main entries
   stay smeared.
5. **FOV range and head-bob reduce/off**: proposal yes (comfort, cheap); defaults stay at the §8.1 values.

### C.9 DECISIONS rows this would need (when built)

User brightness multiplies the §4.1 gains (C.1). Options pages on an overlay canvas (C.5). FOV slider 55-80 (C.5).
Head bob Reduced/Off with the step clock independent of amplitude (C.5, audio rule 4). Reduce screen effects (C.5). Mic
open on the mic options page despite A70 (C.5). Pause re-schedules DSP-scheduled stings (C.6).

---

## D. Sources (opened in this session unless marked [S])

- Fears to Fathom Ep 1 Steam discussion (sensitivity): https://steamcommunity.com/app/1671340/discussions/0/4035851135388007808
- GOFDB, Fears to Fathom - Ironbark Lookout: https://gofdb.com/game/fears-to-fathom-ironbark-lookout-pc
- Steam, Fears to Fathom - Ironbark Lookout: https://store.steampowered.com/app/2506160?l=english
- Steam, Fears to Fathom - Woodbury Getaway: https://store.steampowered.com/app/2961530/Fears_to_Fathom__Woodbury_Getaway/
- Our report: `docs/fears-to-fathom-visuals/README.md` (§4.1, §8.2, §9, §10.5, §10.6, §10.11, §10.12, fig 5, fig 22) and `docs/fears-to-fathom-audio/README.md`
- Steam, The Closing Shift: https://store.steampowered.com/app/1843090/The_Closing_Shift
- Steam, Night Delivery: https://store.steampowered.com/app/1611490/Night_Delivery/?l=english
- Steam, The Convenience Store: https://store.steampowered.com/app/1228520/The_Convenience_Store/
- Steam, The Exit 8: https://store.steampowered.com/app/2653790/The_Exit_8/
- GOFDB, The Exit 8 (Switch): https://gofdb.com/game/the-exit-8-nswitch
- TCRF, Mouthwashing: https://tcrf.net/Mouthwashing
- Steam, Mouthwashing: https://store.steampowered.com/app/2475490
- TV Tropes, Inscryption: https://tvtropes.org/pmwiki/pmwiki.php/VideoGame/Inscryption
- GameSpot, RE Village menu easter egg: https://www.gamespot.com/articles/resident-evil-villages-main-menu-has-a-subtle-easter-egg/1100-6491260/
- Can I Play That, RE Village demo deep dive: https://caniplaythat.com/2021/05/04/resident-evil-village-demo-accessibility-deep-dive/
- Can I Play That, RE Village game page: https://caniplaythat.com/games/resident-evil-village/
- GameRevolution, RE2 remake saving: https://www.gamerevolution.com/guides/485541-resident-evil-2-save-saving-ink-ribbons
- TwistedVoxel, SH2 remake accessibility: https://twistedvoxel.com/silent-hill-2-remake-accessibility-options-revealed/
- MundoGamer, SH2 remake accessibility review: https://mundogamer.community/en/articles/silent-hill-2-remake-accessibility-review
- Game Developer, SH2 remake immersion: https://gamedeveloper.com/design/fog-of-woe-what-the-silent-hill-2-remake-gets-right-about-immersing-players-in-its-world
- Game Developer, Alien: Isolation save system: https://www.gamedeveloper.com/design/game-design-deep-dive-the-save-system-of-i-alien-isolation-i-
- Feral manual, Alien: Isolation: https://www.feralinteractive.com/en/manual/alienisolation/latest/steam/
- [S] Engadget, Alien: Isolation interview: https://www.engadget.com/2014-10-07-alien-isolation-launch-interview.html
- [S] PC Gamer, Alien: Isolation VHS techniques: https://pcgamer.com/alien-isolation-trailer-shows-highly-scientific-vhs-mangling-visual-techniques
- Prima Games, Amnesia: The Bunker saving: https://primagames.com/tips/does-amnesia-the-bunker-have-autosave-answered
- Dread Central, Signalis save points: https://www.dreadcentral.com/editorials/493266/signalis-sows-terror-through-clever-save-point-design/
- Glancing Signalis: https://steventus.substack.com/p/glancing-signalis-part-1-immersion
- Family Gaming Database, Iron Lung: https://www.familygamingdatabase.com/accessibility/Iron+Lung
- GamersDecide, Phasmophobia settings: https://www.gamersdecide.com/articles/phasmophobia-settings-to-improve-gameplay
- [S] Kinetic Games support, voice recognition: https://kineticgames.zendesk.com/hc/en-gb/articles/4744572652447-Voice-Recognition-Troubleshooting
- GameGrin, Dredge accessibility: https://gamegrin.com/articles/how-accessible-is-dredge
- TheGamer, Visage: https://www.thegamer.com/things-to-know-before-starting-visage/
- TV Tropes, MADiSON: https://tvtropes.org/pmwiki/pmwiki.php/VideoGame/Madison2022
- Outlast wiki, Main Menu (music): https://outlast.fandom.com/wiki/Main_Menu
- SteamDB patch notes: https://steamdb.info/patchnotes/16736817 (The Dark Mind), https://steamdb.info/patchnotes/19051659 (Find Yourself), https://steamdb.info/patchnotes/18177003 (Bushside Rangers), https://steamdb.info/patchnotes/19747113 (Dead Take), https://steamdb.info/patchnotes/18342134 (Lost Records)
- GamesRadar, main menu design (Max Pears): https://www.gamesradar.com/au/the-hidden-value-of-video-game-main-menus-and-the-design-secrets-that-compel-you-to-hit-play
- 80.lv, 10 golden rules on subtitles: https://80.lv/articles/10-golden-rules-on-subtitles-for-games
- PC Gamer, brightness sliders in horror games: https://www.pcgamer.com/be-honest-do-you-crank-up-the-brightness-slider-in-horror-games

Not reached (fetch budget): Game UI Database, Interface In Game, Xbox Accessibility Guidelines 104 (redirected),
gameplay videos of the menus of RE7, Outlast, SH2R, Signalis, Puppet Combo, Lethal Company, Exit 8 and Iron Lung.
A follow-up pass with video frames would turn the [U] rows into [V].
