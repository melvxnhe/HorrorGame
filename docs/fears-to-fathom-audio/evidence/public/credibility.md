# Credibility of the public claims (T3)

Task T3 (OPUS), 2026-12-05. Key P. Inputs: `claims.md` (P-C-01..57), `dev_statements.md` (D-01..12), `links.csv` (P001-P091), the saved pages in `WORK/public_raw/` (re-read for the Ep 1 mic threads, the chewing, buzz and no-sound threads), and the Ep 1 evidence: files (F: `findings_files.md`, `audio_settings.md`, `scenes.md`, `clips.csv`, `sources.csv`), code (K: `scripts_analysis.md`; M: `mic_system.md`). Ep 1 build examined = itch **v1.1.2** (Unity 2018.4.14f1, file dates 2021-07-11).

The labels here replace the draft labels in `claims.md` and `findings_public.md`.

## 1. Rules applied (plan section 5)

| Label | Used when |
|---|---|
| [C] | First-party text (store, itch, Steam news, Steam achievement schema), or seen in the Ep 1 v1.1.2 files/code. The scope (episode, build) is stated |
| [C rec] | Measured in at least two recording segments. **Not given to any claim yet**: no recording has been measured (T16/T17 pending). Candidates are marked "T17" in the table |
| [L] | Two independent sources (e.g. two unrelated posters, or a post plus the visual report's frame observation), or one source plus a fitting mechanism in Ep 1 code |
| [S] | Everything else: a single community post, opinion, wiki only, a search snippet without a second source |

- Ep 1 code is **not** extended to Ep 2-6: a mechanism there is at most [L].
- Conflict rule (plan section 5): file > code > recordings > developer statement > other public. Developer statements win only on facts the files cannot show.
- Column "Ep 1 F/K": **confirms**, **contradicts**, **partly** (confirms one part, corrects another), **n/t** (cannot test: other episode, or nothing in the files bears on it).
- Community posts are paraphrased. Quotes only from first-party text.

## 2. New public evidence read by T3

Two pages were read once each (4-5 s apart, no retries, no circumvention). Proposed link ids, for the orchestrator to merge into `links.csv` (T3 does not edit T1/T2 files):

| id | url | type | ep | read | content |
|---|---|---|---|---|---|
| P092 | https://steamcommunity.com/stats/1671340/achievements (redirects to /achievements/1671340) | first-party (Steam achievement schema) | 1 | 2026-12-05, 200 | 3 achievements. `ach_01` "Curious" (Read the chats), 66.8 %; **`ach_02` "Loud" (Alert NPCs), 12.1 %**; `ach_03` "Survivor" (Survive through the first episode), 38.4 %. API names are in the page's embedded schema JSON |
| P093 | https://steamcommunity.com/stats/2961530/achievements | first-party (Steam achievement schema) | 5 | 2026-12-05, 200 | 10 achievements, among them `LOUD` "Loud" (Alert the hiker) |

Local copies: `WORK/public_raw/t2/steam_achievements_1671340.html`, `steam_achievements_2961530.html`.

Code match for P092 (CONFIRMED, K/M): `steamAch.Update` unlocks `ach_01` after 60 s of reading the phone chats; `openBlinds` unlocks `ach_02` only inside the mic-gated stare (M§3); `horrorEventsHandler.EndingText` unlocks `ach_03` 6 s into the escape ending. All three ids match their names and descriptions. `steamAch.UnlockAchievement` does nothing unless `SteamClient.IsValid`, so on the itch build without Steam running the achievement cannot unlock (LIKELY: code read, not run).

## 3. Resolution: Ep 1 mic "NPC alert at the front door" vs code "window blinds, night scene"

**Call: same event, described loosely. Not a version difference, not a misreport (one exception, below).**

Evidence:
1. **The "alert" is the mom's phone alert, not something the mic does.** The earliest account (P043, 2021-07-10, day 8 after release) says: play until mom alerts you of the intruder at the door, go downstairs, peek at him through the window, make a sound into the mic; he then looks at you and the achievement unlocks. A second poster in the same thread (2021-07-31) places the figure at the door and the player at the window next to the entrance door. Code: the figure `hello grandpa` is activated by the trigger `Call mum aleart` (`callMumNotificationAleart`) after the water is drunk (M§2). Same sequence.
2. **Position (computed by T3 from the night-scene transforms, level2, local script, nothing committed):** the front door (`useable props/exit door`) is at x = -1.9 m on the front wall (z ≈ 1.6 m); the figure stands outside it at (-2.3, 2.9); the only armed window (`blinds1 skeleton`, windowCode "Ground Window Big") is on the same wall at x = -4.9 m, **3.0 m from the door**. The kitchen (fridge x -9.3, stove x -9.7, kitchen chairs x -7..-9, a kitchen window at x -8.0) lies further along that wall; the windows on the other side (x +1.1 and +4.1) are near the sofa/TV area. So "the window next to the entrance door" and "the kitchen window closest to the door" (P041) are the same window; "the window near the TV did not work" (P041) matches an inert `openBlinds` instance. [C] for "one armed window" (code); [L] for the room names (positions vs. players' words).
3. **What the mic does:** a frame with a peak above -10 dBFS while the player crouches inside that window's trigger and the figure is on screen makes the figure stare; sting, shake, then `ach_02` after 5.2 s (M§3). Steam schema: `ach_02` = "Loud" / "Alert NPCs" (P092). So "alerting the NPC" = being noticed by the figure. [C]
4. **Players' "the game crashes if you then open the door" (P043)** = the designed exit-door jumpscare that ends with `Application.Quit()` (KS§5.2). [C] (code). Not a crash.
5. **Version:** the opened Ep 1 threads are on the Steam board; the code is itch v1.1.2. Steam news gives patch notes on 2021-07-02 ("2nd Patch"), 07-04 ("v1.3") and 07-10 ("v1.1.0"); the itch page lists v1.1.0-v1.1.2; the itch files are dated 2021-07-11. The version numbers are not monotonic, so the Steam build cannot be matched to an itch version by number, and later silent Steam depot updates cannot be excluded. But the Steam accounts from 2021-07-10 to 2025 all describe the same location, gate (peek, figure visible) and outcome (stare, achievement, door death) as the v1.1.2 code. The mic mechanism is therefore the same in outline on Steam [L]; the exact Steam build is unverified (open).
6. **The one misreport:** a Steam poster (P041, 2022-02-02) says no mic is needed: crouch at the window and look at the figure. In v1.1.2 crouching and looking plays the `eerie` sting once without the mic (M§3, "related but not mic-gated"), but `ach_02` is only reachable through the mic-gated branch. Call: the poster most likely took the eerie sting for the event, or their mic picked up a loud enough noise (a key press, a voice). Code wins for v1.1.2. [S] for the post.
7. **Why so many players fail** (P041, P043, search snippets): the bar is high (a peak above -10 dBFS within the newest 2.9 ms of a frame; posters report having to scream, max out Windows input volume, or hold the mic at the mouth), and the code records `Microphone.devices[0]` while reading the position of the default device (M§7), so a system whose first-listed device is not the default fails silently. This fits the mixed reports on whether changing the Windows default device helps, and one report that it worked at once on a Steam Deck (one built-in mic). [L] (code mechanism + several independent posts; nothing run).

## 4. Verdict per claim

| id | ep | claim (short) | label | reason (one line) | Ep 1 F/K |
|---|---|---|---|---|---|
| P-C-01 | all | Store: each episode is a story "narrated by the ones who survived" | [C] | First-party store text (D-04). It is a framing only | partly: Ep 1 has no narration or dialogue audio; all story text is on-screen (KS§6) |
| P-C-02 | 1 | Steam: Sound Card required; "Use microphone for enhanced experience" | [C] | First-party (D-01) | confirms: mic optional by design; game runs without one (M§1, M§7) |
| P-C-03 | 1-6 | Feature "Player voice activity" on every store/itch page | [C] | First-party text (D-02); meaning not explained by the developer | confirms for Ep 1: the only player-voice feature is the mic level check (M§1). For Ep 2-6 the meaning is [L] (P-C-04, 15, 16, 22) |
| P-C-04 | 2 | "Player voice activity" = mic used in the closet hide | [L] | One reply (P049, 2022-01-10, 4 days after Ep 2 release), matched by P050, P051 and the visual report's Ep 2 mic meter (§9, fig 12) | n/t |
| P-C-05 | 1 | Mic alerts the NPC at the front door; achievement "Loud"/"Alert NPCs"; works at the kitchen window | [C] | Ep 1 v1.1.2 code (M§3) + Steam schema `ach_02` "Loud"/"Alert NPCs" (P092). Location wording [L] (section 3) | confirms (same event, loosely described: section 3) |
| P-C-06 | 1 | Trigger needs high Windows input volume; implies a threshold, value unknown | [C] | Threshold now known from code: peak > -10 dBFS in a 2.9 ms window, once per frame, no hold (M§3, M§5) | confirms and adds the value |
| P-C-07 | 1 | Reads the Windows default recording device; no device selector; fix = change default input | [C] | No selector, no setting: code (M§3). Device logic corrected: records `devices[0]`, reads the write position of the default device (M§7). The fix works only when both are the same device: [L] | partly |
| P-C-08 | 1 | Bluetooth headset on itch v1.1.1/1.1.2: tray says game uses the mic; no sound unless output switched; sound on alt-tab | [L] | Two itch posters (P081) + same symptom on Steam (P044, P045). Code: the mic opens at gameplay-scene load (not in the menu), stops on focus loss and restarts on focus gain (M§3, M§7): the trigger half is [C]; the headset switching to its hands-free endpoint is generic Windows behaviour, not tested | confirms the mic-open timing; the OS part n/t |
| P-C-09 | 1 | No sound while focused, sound on alt-tab, 2021-2025 | [L] | Several independent reports; one poster hears sound in the menu and episode selection but not once the episode starts (P045 snippet, 2021-08-03): exactly when the code opens the mic. Correction: the first report is about one month after release, not two days | confirms the timing (M§3) |
| P-C-10 | 1 | One loud ~1 s "big buzzing" after heating the lasagna, through speakers too; a second poster had the same | [S] | Two posts, cause unknown. The second poster also describes a hang (could not exit, cut the power), which fits a stuck audio buffer during a freeze. Code offers one candidate for the first: the evening `eerie strings` sting is restarted every frame for up to 3 s while the figure in the parents' room is watched (KS§5.5), reachable between heating and eating. Unproven | n/t (candidate only; T16/T17 can check) |
| P-C-11 | 1 | Chewing sound continues after the lasagna scene | [C] | Ep 1 v1.1.2 code: the 2D `eating lasagna` loop (0.12) starts at the first bite and is destroyed only at the 4th; standing up (Space) after 1-3 bites leaves it running until the night-scene load cuts all audio (KS§3, `food`, `sofaSwitch`). Three independent posts 2021-2025 | confirms (correction: "rest of the game" = rest of the evening scene; the night eating source never plays, KS§5.1) |
| P-C-12 | 3 | Ep 3 chewing continues if the pizza is not finished before standing | [L] | Two posts (P058, P059) and the same pattern as Ep 1 code; Ep 1 code not extended | n/t |
| P-C-13 | 4 | Ep 4 chewing "egregious" to one, too quiet to another | [S] | Opinions that disagree. Chewing as a recurring motif across Ep 1, 3, 4: [L] | n/t |
| P-C-14 | 4 | Eating noise "in every game" | [S] | Single opinion | n/t |
| P-C-15 | 2 | Ep 2 closet mic meter rises on entering | [L] | P050 + visual report observes a vertical mic-level meter in Ep 2 frames (§9 table, fig 12) | n/t (Ep 1 has a meter in code but it is never shown: M§3) |
| P-C-16 | 2 | Ep 2 closet hide uses the mic; noise makes the monster react | [L] | Three community posts (P049, P050, P051) | n/t |
| P-C-17 | 2 | Game uses the "default communication device" | [S] | Single post. Ep 1 code polls the default device, not specifically the communication device (M§7); not extended to Ep 2 | n/t |
| P-C-18 | 3 | Ep 3 "sound meter" in the final hide; can read maxed; speaker volume read as mic | [L] meter / [S] cause | Meter: P056 thread with several posters across 2025-2026. Cause: one reply. A possible mechanism, if Ep 3 kept Ep 1's capture code: `devices[0]` is a loopback/"Stereo Mix" device, so the game hears its own output ([S]) | n/t |
| P-C-19 | 3 | Ep 3 antagonist hears the player's mic (or phone) | [L] mic / [S] phone | Mic: P057 + P056 (meter in the hide). Phone ring: one post | n/t |
| P-C-20 | 4 | Ep 4 mic noise gets the player caught | [L] | P066 + P064, plus the visual report's Ep 4 mic meter (§9 table) | n/t |
| P-C-21 | 4 | Ep 4 audio cue (calming music) marks the end of a chase | [S] | Search snippet only | n/t (T17 can check, Ep 4 recording) |
| P-C-22 | 5 | Ep 5 on-screen mic level indicator, right side, in escape/hide sequences | [L] | P070, P071 + visual report (Ep 5 mic meter, §9 table) | n/t |
| P-C-23 | 5 | Ep 5 meter does not move for some; system default mic; no selector | [L] | P070, P072 (two posters). Same symptom family as Ep 1 (M§7); not extended | n/t |
| P-C-24 | 5 | Ep 5 killer hears quiet speech; loud speech unlocks the achievement | [S] | Single posts; P093 confirms an Ep 5 "Loud" achievement exists ("Alert the hiker"), not how it triggers | n/t |
| P-C-25 | 1-5 | No in-game audio settings; only Windows volume | [C] Ep 1 / [L] Ep 2-5 | Ep 1 code: no settings menu, no volume key, `AudioListener.volume` never set, AudioManager volume 1.0 (KS§9, F§2). Ep 2-5: several posts. The visual report records an in-game graphics menu from Ep 2 (§9), so "no settings at all" is wrong for Ep 2+; "no audio settings" stays [L] | confirms for Ep 1 |
| P-C-26 | 4 | Ep 4 too loud, music loudest, no separate music/ambience/effects control | [L] no control / [S] loudness | No-control: P063 + P066. Loudness: opinion; any value must come from recordings (T17) | n/t |
| P-C-27 | 4 | Ep 4 caught-scream very loud on headphones; random high beeps | [S] | Single post | n/t (T17) |
| P-C-28 | 4 | Ep 4 jump scares at high volume | [S] | Single snippet | n/t (T17: scare-to-bed ratio) |
| P-C-29 | 4 | Ep 4 driving radio plays lyrical/rap music; clicking switches it off | [L] | Two posts (P064, P069) | n/t (Ep 1 radio: click toggles, three clips in order, KS§8) |
| P-C-30 | 2 | Ep 2 radio songs are by "neb" | [S] as a public claim; **resolved by RX§7: [C rec]** (T22, X-32) | One attribution, not matched by listening; another poster names a different song. T18: the Ep 2 in-game credits list radio tracks by two artists, one of them Neb (video frames) | n/t in files; recording frames support it |
| P-C-31 | 2 | Ep 2 long road: two looping beds (ominous music, distorted talking) | [S] | Single snippet | n/t |
| P-C-32 | 3 | Ep 3 startup splash: all music tracks copyright free | [S] | Lowered from draft [L]: a single second-hand quote of a first-party screen. Becomes [C] if the splash is seen in a recording (T16) | n/t (Ep 1 has no such splash in its scene list; not checked as an image) |
| P-C-33 | 3, 5 | Ep 3 music praised; Ep 5 credits music praised | [S] | Opinion | n/t |
| P-C-34 | 3 | Player wants Ep 3 themes separately | [S] | Opinion | n/t |
| P-C-35 | 2 | Ep 2 trailer track asked about; no answer | [S] | Snippet | n/t |
| P-C-36 | all | Wikipedia: composer Nathan Hall; downtempo/chill-hop soundtrack | [S] | Wiki only; the infobox entry has no reference and the cited IGN page does not carry it (P-C-37) | partly contradicts for Ep 1: Ep 1 clip names show third-party sources (a YouTube-ripped ambience, Freesound 370937, a sound-library siren, the song "Gloomy Sunday", two "placeholder" music tracks; F§8). Authorship of the other music is not shown in the files |
| P-C-37 | all | IGN India page text has no composer/music statement | [C] | Our reading of the page (P085); the interview video was not watched | n/t |
| P-C-38 | all | No soundtrack release found | [C] | Negative search on 2026-12-05; absence is not proof | n/t |
| P-C-39 | 4 | Ep 4 video voice suspected AI; replies say a YouTuber made it, voice replaced in the final draft | [S]; **superseded by RX§15 #5** (T22, X-33): the Ep 4 credits list human voice roles for both in-game videos [C rec]; an earlier synthetic version is not shown | Community speculation, no developer reply | n/t |
| P-C-40 | 5 | Woodbury cast mostly streamers | [S] | Search snippet of a blocked page | n/t |
| P-C-41 | 5 | Players ask to voice future games | [S] | Opinion; says nothing on how voices are made | n/t |
| P-C-42 | 1-6 | Steam "Full Audio" ticked: Ep 1 English; Ep 2-6 six to nine languages | [C] that Steam says it / [S] accuracy | First-party table (D-05, D-06); not checked in any Ep 2-6 build | partly contradicts for Ep 1: Ep 1 has no spoken dialogue or narration audio, only non-verbal vocalisations (KS§6); possible speech inside the TV videos and the 8 kHz radio clips is unchecked. The Ep 1 tick says nothing about voice acting |
| P-C-43 | 2, 5 | itch language lists differ from Steam | [C] | Both are first-party and disagree; cause unknown | n/t |
| P-C-44 | 6 | Ep 6 online co-op with "Proximity Voice Chat" | [C] | First-party (D-03), press agrees (P089) | n/t |
| P-C-45 | 6 | Singleplayer update planned post-release | [C] | First-party (D-11) | n/t |
| P-C-46 | 6 | 2026-06-14 patch: lobby chat and localisation fixes; no voice/mic fix named | [C] | First-party (D-09) | n/t |
| P-C-47 | 6 | Whole codebase refactored post-release | [C] | First-party (D-10) | n/t |
| P-C-48 | 6 | Proximity chat unreliable | [S] | AI-generated summary site, not read at source | n/t |
| P-C-49 | 1-5 | Ep 1 and Ep 2 patch notes name no audio change; Ep 3-5 posts are release notices | [C] | First-party news (P029-P033). Note: Ep 1 version numbers are not monotonic (section 3, item 5) | n/t |
| P-C-50 | 1-5 | itch: "Made with Unity"; no middleware named | [C] | First-party tag (D-08) | confirms for Ep 1: Unity 2018.4.14f1, built-in audio only, no FMOD Studio/Wwise, no spatializer, no mixer (F§1, F§2) |
| P-C-51 | 1-6 | Subtitles listed (itch accessibility, Steam ticks) | [C] | First-party | confirms for Ep 1: all story text is on-screen (KS§6) |
| P-C-52 | 1-6 | No "binaural", "3D audio" or "spatial audio" claim in first-party text | [C] | Negative search of store/itch text, 2026-12-05 | confirms for Ep 1: no spatializer/HRTF plugin; Unity default stereo panner (F§2) |
| P-C-53 | 1, 3 | "Stellar sound design"; Ep 3 relies on dread | [S] | Opinion | n/t |
| P-C-54 | 3 | Ep 3 audio cuts in the neighbourhood; mute after the dream | [S] | Single snippet | n/t |
| P-C-55 | 3 | Ep 3 has no way to adjust audio | [L] | Joins P-C-25 (several posters, Ep 3 and Ep 4) | n/t |
| P-C-56 | 3 | Ep 3 phone ding audible in the next room | [S] | Single snippet; hints at 3D props | n/t (Ep 1: notification sound is 2D, KS§8) |
| P-C-57 | 2 | Ep 2 phone notification is a stock-like tone | [S] | Snippet | n/t (Ep 1 `notif` clip, 3.25 s, exists: F) |

### T3 additions (claims found while re-reading the saved pages)

| id | ep | claim (short) | sources | label | reason | Ep 1 F/K |
|---|---|---|---|---|---|---|
| P-C-58 | 1 | Ep 1 has three achievements; `ach_02` = "Loud" / "Alert NPCs" (12.1 % of players) | P092 | [C] | First-party Steam schema with API names | confirms: ids and conditions match the code (section 2) |
| P-C-59 | 1 | "Loud" needs no mic: crouch and look at the figure | P041 (one poster, 2022-02-02) | [S] | Single post | contradicts: `ach_02` only in the mic-gated branch; crouch-look alone plays `eerie` (M§3) |
| P-C-60 | 1 | After the stare, opening the front door makes the figure jump at you and the game crashes | P043 (2021-07-10, repeated 2021-07-16 and 2025-07-30) | [C] | Code: designed exit-door jumpscare, then `Application.Quit()` (KS§5.2) | confirms the event; "crash" is a designed quit |
| P-C-61 | 1 | Only one window works (near the front door, kitchen side); the window near the TV does not | P041 (two posters) | [C] one window / [L] location | One armed `openBlinds` instance in the night scene (M§2); position 3 m from the front door (section 3) | confirms |
| P-C-62 | 1 | Sound in the menu and episode selection, silence once the episode starts, sound when tabbed out; Bluetooth users fix it by disabling the headset's hands-free endpoint | P045, P044 snippets (2021-08-03, 2023-04-24, 2023-10-27) | [L] | Several posters; code opens the mic only in gameplay scenes and closes it on focus loss (M§3) | confirms the timing |
| P-C-63 | 5 | Ep 5 also has a "Loud" achievement ("Alert the hiker") | P093 | [C] | First-party Steam schema | n/t. Same name as Ep 1's: posts must be read per board, not by achievement name |
| P-C-64 | 1 | The mic event worked at once on a Steam Deck but not on the poster's PC | P043 (2025-07-26) | [S] | Single post; fits the device-mismatch mechanism (M§7) | n/t |

## 5. Contradictions between sources

| # | topic | source A | source B | evidence | call |
|---|---|---|---|---|---|
| 1 | Ep 1 mic event: where and what | Players: mic "alerts the NPC at the front door" (P043, P041) | Code: mic check only at the blinds of "Ground Window Big", night scene, crouched, figure on screen (M§3) | Mom's phone alert activates the figure at the door; the armed window is 3.0 m from the front door on the same wall; Steam `ach_02` = "Loud"/"Alert NPCs" (P092) | Same event, loosely described. Code gives the mechanism [C]; the players' location words fit [L] |
| 2 | Ep 1 mic needed for "Loud"? | One poster: no mic needed (P041, 2022-02-02) | Many posters + code: mic needed (P043, P041, search snippets; M§3) | `ach_02` is called only after the mic test passes; a non-mic `eerie` sting plays at the same spot | Misreport. Code wins (v1.1.2) |
| 3 | Which window | "Kitchen window closest to the door" (P041) | "Window next to the entrance door" (P043); "tried every window" (P041) | One armed instance; kitchen further along the same wall (section 3) | Same window; failures at other windows are expected [C] |
| 4 | Ep 1 "game crash" | Players: opening the door after the stare crashes the game (P043) | Code: jumpscare then `Application.Quit()` (KS§5.2) | Quit is scripted 11.2 s after the figure appears, i.e. 11.0 s after the sting starts (KS§5.2; wording fixed in T22, X-37) | Designed ending, not a crash [C] |
| 5 | Ep 1 visible mic meter | Posters on the Ep 1 board mention a "mic bar"/"audio bar" (P046, P047) | Code: meter Slider exists but is inactive and never activated (M§3) | P046 speaks of hiding parts "in these games" (Ep 1 has no mic hide); P047 mentions OBS, so the "bar" may be the OS or OBS meter | Ep 1 v1.1.2 shows no meter [C]; the posts refer to later episodes or another meter [L] |
| 6 | Ep 1 default device | "Set it as the default mic and it works" (P041, snippet) | "Changed the default to several mics, nothing worked" (P041) | Code records `devices[0]` but polls the default device (M§7) | Both can be true: it works only when the first-listed device is also the default [L] |
| 7 | Ep 1 chewing duration | "Chewing for the rest of the game" (P048, P081) | Code: loop destroyed at the 4th bite; all audio cut at the night-scene load (KS§3, §5.1) | Standing up after 1-3 bites leaves the loop running | Loop outlives an unfinished meal [C]; "rest of the game" = rest of the evening |
| 8 | Ep 1 "Full Audio: English" | Steam language table (D-05) | Files/code: no spoken dialogue or narration audio (KS§6) | Only non-verbal vocalisations play; TV-video and radio-clip speech unchecked | The tick is a store field, not evidence of voice acting. Files win for Ep 1 |
| 9 | Ep 1 "narrated by the ones who survived" | Store framing (D-04) | Code: story told in on-screen text only (KS§6) | No narrator clip, no voice sync | Framing, not audio. No conflict once read as framing |
| 10 | Ep 1 Steam vs itch build | Steam patch notes: "2nd Patch" 07-02, "v1.3" 07-04, "v1.1.0" 07-10 (P029) | itch builds v1.1.0-v1.1.2, files dated 2021-07-11 (P075, F) | Version numbers not monotonic; no Steam patch note after 2021-07-10 | Steam build cannot be matched by number; its mic behaviour as described by players equals v1.1.2 [L]. Exact Steam build open |
| 11 | Composer | Wikipedia infobox: Nathan Hall; "scored" chill-hop/downtempo (P017, P084) | Cited IGN page has no such statement (P085); Ep 1 clip names show a YouTube-ripped ambience, Freesound and library sounds, a public song and "placeholder" music (F§8) | No credit list, no soundtrack release (P-C-38) | Composer credit [S]. For Ep 1, at least the ambience and some music are third-party [C, names]; who made the rest is unknown |
| 12 | Ep 2 radio songs | One player: artist "neb" (P052) | Another player: a different song/artist (P052); Wikipedia: scored by Hall; Ep 3 splash (second-hand): copyright-free tracks | Nobody listened; no file for Ep 2 | First claim resolved by RX§7/RX§15 #2: the in-game credits name Neb among the radio artists [C rec] (T22, X-32). The second song and the composer claim stay [S] |
| 13 | Languages | Steam Ep 2: 6 languages, no Chinese (P002) | itch Ep 2: 5 languages incl. Chinese (P076); Ep 5 itch adds Japanese, Russian (P079) | Both first-party | Inconsistency stands; cause unknown. Steam table used as the store's claim, accuracy [S] |
| 14 | Ep 4 chewing level | "Egregious" (P064) | Wants it louder (P068) | Opinions | Taste; no call. Ep 1 reference: eating loop at 0.12 (−18.4 dB) [C] |
| 15 | Ep 1 vs Ep 5 "Loud" | Ep 1 "Loud": figure at the front door (P092) | Ep 5 "Loud": "Alert the hiker", raise blinds, be seen at a window, speak (P093, P074) | Two different achievements with one name and a similar design | Not a conflict; posts must be assigned by board. The window-plus-mic design recurs in Ep 5 [L] |
| 16 | Dates in claims.md | P-C-09: first no-sound report "2 days after release"; P-C-04: reply "three days after" | Pages: P045 dated 2021-08-03 (Ep 1 released 2021-07-02); P049 reply 2022-01-10 (Ep 2 released 2022-01-06) | Saved pages | Corrected here: about one month, and four days |

Open: none of these rests on a measurement yet. Items 1, 2, 7 and 10 could also be checked in an Ep 1 recording (T16: stare sting after a voice peak at the window; chewing after the player stands).

## 6. Label counts

| Set | [C] | [C rec] | [L] | [S] | Total |
|---|---|---|---|---|---|
| P-C-01..57 (`claims.md`) | 20 | 0 | 14 | 23 | 57 |
| P-C-58..64 (T3 additions) | 4 | 0 | 1 | 2 | 7 |
| All | 24 | 0 | 15 | 25 | 64 |

Split labels are counted by their first label (e.g. P-C-25 [C] Ep 1 / [L] Ep 2-5 counts as [C]). Changes against the T2 drafts: raised P-C-05, 06, 11 (to [C], by Ep 1 code and P092) and P-C-07 (to [C] with a correction); lowered P-C-32 (to [S]: single second-hand source). Ep 1 files/code against all 64: confirm 15 (P-C-02, 03, 05, 06, 08, 09, 11, 25, 50, 51, 52, 58, 60, 61, 62; P-C-11 with a wording correction), partly confirm and correct 2 (P-C-01, 07), partly contradict 2 (P-C-36, 42), contradict 1 (P-C-59); 44 cannot be tested with Ep 1.

## Not done / open

- As of T3 (2026-12-05) no [C rec]: recordings were not measured yet. T18 has since checked P-C-30, 36, 39, 42 (RX§15); the rest of this list is still open. Recording checks proposed for P-C-10 (buzz), P-C-11 (chewing after standing), P-C-21, P-C-27, P-C-28 (Ep 4 loudness and cues), P-C-32 (Ep 3 splash).
- The Steam depot version of Ep 1 is not known; the code read is itch v1.1.2.
- Ep 1 positions in section 3 come from a local transform walk of level2 (T3 script in the session scratchpad, not committed); room names are inferred from object names, not from a floor plan.
- Not re-read: Steam boards Ep 5 (sound, voice, music, volume) and Ep 6, itch comment pages beyond those saved, developer Discord/X/YouTube (as in `blocked.md`).
- P092/P093 still need rows in `links.csv` (orchestrator).
