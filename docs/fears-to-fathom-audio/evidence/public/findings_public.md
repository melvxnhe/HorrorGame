# Findings from public sources (key P)

Draft by T2, finished by T3 (OPUS), 2026-12-05. Sources: `links.csv` (P001-P091; P092-P093 added by T3, see `credibility.md` section 2), claims `P-C-nn` in `claims.md` (P-C-58..64 in `credibility.md`), developer statements `D-nn` in `dev_statements.md`. Final labels and reasons per claim: `credibility.md` (it replaces the draft labels in `claims.md`). Labels: [C] confirmed, [C rec] confirmed from recordings only, [L] likely, [S] speculation (plan section 5).

Public sources are checked here against the Ep 1 files and code (keys F, K, M; build itch v1.1.2; KS§n = section n of `code/scripts_analysis.md`, K§n = `code/findings_code.md`). Ep 1 findings are not extended to Ep 2-6. When T3 wrote this, no recording had been measured, so no claim carries [C rec] here; T18 later checked several claims against recordings and in-game credits (RX§6-RX§9, RX§15), and those results supersede the labels below where they differ (noted inline by T22). Only about 40 percent of the planned board searches could be done (see the end).

## Summary in six lines
1. The developer says almost nothing about audio. First-party audio text is limited to: Ep 1 "Use microphone for enhanced experience", the "Player voice activity" feature in all six episodes, "Proximity Voice Chat" in Ep 6, the Steam language tables, and the achievement names "Loud" (Ep 1 "Alert NPCs", Ep 5 "Alert the hiker") (D-01 to D-08, P092, P093). [C]
2. The microphone is a gameplay input from Ep 1 on. In Ep 1 the players' "alert the NPC at the front door" is the same event as the code's window stare: crouch at the big ground-floor window 3 m from the front door while the figure stands outside, make a peak above -10 dBFS, the figure stares, achievement `ach_02` "Loud" unlocks (P-C-05, P-C-58) [C]. Ep 2-5 use the mic in hide/stealth sections, with a level meter in Ep 2, 3, 4 and 5 [L].
3. No in-game audio settings: [C] for Ep 1 (code), [L] for Ep 2-5 (several posts) (P-C-25).
4. The composer claim (Nathan Hall) rests on Wikipedia alone; its citation does not carry it, and Ep 1's clip names show third-party ambience and music sources (P-C-36, 37) [S].
5. No soundtrack release, cast list or demo for Ep 2-6 could be found or read [C as a negative search].
6. The most repeated audio complaints are the chewing loop that keeps playing (Ep 1 [C] by code, Ep 3 [L], Ep 4 opinions) and no sound while the game window is focused (Ep 1 [L], explained by the mic opening at gameplay start: P-C-08, 09, 62).

## P§1 Tech stack
- "Made with Unity" on all five itch pages (D-08, P-C-50) [C]. Store text names no engine, middleware or audio plugin. Ep 1 files: Unity 2018.4.14f1, built-in audio only, no FMOD Studio/Wwise, no spatializer, no mixer (F§1, F§2) [C, Ep 1]. Ep 2-6 middleware: no public statement, no files.
- Platform: Windows only on itch; Steam Ep 1 lists a Sound Card row, Ep 2-6 do not (P001-P006) [C]. Wikipedia lists PlayStation 5 (P084), not checked, not relevant here.
- Ep 1 sound-device behaviour: players hear sound in the menu but not once the episode starts, and hear it again when they alt-tab; Bluetooth-headset users fix it by switching output to the headset's hands-free device or disabling that endpoint (P-C-08, 09, 62; itch v1.1.1/1.1.2 and Steam, 2021-2025). Ep 1 code opens the mic at gameplay-scene load (not in the menu), stops it on focus loss and restarts it on focus gain (M§3, M§7). The timing match is [C]; that the headset's switch to its hands-free profile silences the stereo output is generic Windows behaviour, untested: overall [L].
- Ep 6: the developer says the code base was refactored after release (D-10, P-C-47) [C]. Ep 6 may share less with Ep 1 than Ep 2-5.

## P§2 Mixer, volume, settings
- Ep 1: no settings menu, no volume key, `AudioListener.volume` never changed, AudioManager volume 1.0, no mixer (KS§9, F§2) [C].
- Ep 3 and Ep 4 players say there are no audio settings (P060, P063, P066) [L]; an Ep 4 poster wants separate music, ambience and effects control (P063). The visual report records an in-game graphics menu from Ep 2 (visual report §9), so later episodes have a settings menu without audio controls [L].
- No developer reply to these requests in the opened threads.

## P§3 Ambience
- No first-party text. Community remarks are generic: "atmosphere" and "sound design" praise (P-C-53), two looping beds in Ep 2's long road walk (P-C-31), audio cutting in Ep 3's neighbourhood (P-C-54), outdoor storm and dog in Ep 3 (P077 comment). All [S]. Nothing about levels or layers. Ep 1 beds come from the files (KS§4, F§8), not from public sources.

## P§4 Foley, footsteps, props
- Chewing loop: in Ep 1 the 2D `eating lasagna` loop starts with the first bite and is destroyed only at the 4th; a player who stands up earlier keeps hearing it until the night scene loads (KS§3, code `food`, `sofaSwitch`). The reports (P-C-11, three posters 2021-2025) are thus explained [C, Ep 1 v1.1.2]; "for the rest of the game" means the rest of the evening scene. Ep 3 shows the same pattern with the pizza (P-C-12) [L]; Ep 4 chewing is called too loud by one player and too quiet by another (P-C-13) [S]. Chewing as a recurring motif across episodes: [L].
- Ep 2 phone notification tone: a player wants it identified (P-C-57) [S].
- Ep 3: phone ding audible in the next room (P-C-56), a hint of 3D props [S]. (Ep 1's notification is 2D: KS§8.)
- No public source on footsteps.

## P§5 Scares and loud events
- Ep 1 "big buzzing sound": one loud ~1 s buzz after heating the lasagna, two posters, the second also describing a hang (P-C-10) [S]. Candidate in Ep 1 code, unproven: the evening `eerie strings` sting is restarted every frame for up to 3 s while the figure in the parents' room is watched (KS§5.5); T16/T17 can look for it.
- Ep 1 "the game crashes" after opening the front door once the figure has gone (P-C-60): the designed exit-door jumpscare that ends in `Application.Quit()` (KS§5.2) [C].
- Ep 4: loud "getting caught" scream, high-pitched beeps, "jump scares at high volume" (P-C-27, 28) [S]. Levels must come from recordings (T17: scare-to-bed ratio).
- Ep 3 leans on dread more than jump scares (P-C-53): opinion [S].

## P§6 Voice, narration, localisation, dubbing
- Store framing "narrated by the ones who survived" (D-04) [C as text]. In Ep 1 it is framing only: no narrator or dialogue audio exists; the story is on-screen text, and the only voice is non-verbal (hesitation, hmm/hah, burp, a scared breath, chewing) (KS§6) [C, Ep 1].
- Dubbing: Steam ticks Full Audio for 6 languages (Ep 2, Ep 3), 9 (Ep 4), 8 (Ep 5, Ep 6); Ep 1 English only (D-05, D-06, P-C-42) [C that Steam says it]. For Ep 1 the tick says nothing about voice acting (no speech clips; TV-video and radio speech unchecked). For Ep 2-6 the accuracy of the ticks is [S] until a build or recording is checked. No credit or method (human, synthetic) is stated anywhere readable. itch language lists differ from Steam (P-C-43) [C as an inconsistency].
- Ep 6 patch notes name Portuguese, Spanish and Russian "localization fixes" (D-09) [C]; text or audio is not stated.
- Ep 4 in-game video: a player suspects an AI voice; replies attribute the video to a YouTuber and say the voice-over was replaced in the final draft (P-C-39) [S]. No developer statement on AI voices.
- Cast: only a search snippet naming streamers for Woodbury (blocked page) and fans who want to voice future games (P-C-40, 41) [S].
- Subtitles: first-party (itch Accessibility, Steam ticks) (P-C-51) [C]; in Ep 1 all story text is on-screen [C].

## P§7 Music and composer
- Wikipedia: infobox composer Nathan Hall (no reference) and a soundtrack sentence ("downtempo and chill-hop"); the studio sentence is cited to the IGN India interview (2023-11-14) (P017, P084). The readable IGN text has no composer, music or audio statement (P085, P-C-37) [C]. The composer claim is single-source: [S].
- Ep 1 files show third-party sources: the main evening ambience is a YouTube-ripped file ("INSOMNIA - Dark Hallway"), a Freesound clip (ID 370937), a sound-library alarm, the song "Gloomy Sunday" on the radio, and two music tracks named "placeholder" (F§8) [C, from names]. This does not fit "all music scored by one composer" for Ep 1; who made the other Ep 1 music is not shown.
- Ep 2 radio: a player credits the artist "neb" and links two lyric videos (P052, P086, P087, P-C-30): supported by the Ep 2 in-game credits, which list radio tracks by two artists, one of them Neb [C rec, frames; RX§7] (T22, X-32); another player names a different song (not checked). The Ep 3 startup splash, known second-hand, says all music tracks are copyright free (P-C-32, D-12) [S]. Unresolved (`credibility.md` contradictions 11, 12).
- Ep 4: the driving radio plays lyrical music; clicking it switches it off (P-C-29) [L]. Ep 5: credits music praised (P-C-33) [S].
- No soundtrack release found on Spotify, Bandcamp or YouTube Music (P-C-38) [C as a negative search]. Players ask for isolated themes (P-C-34) [S].

## P§8 Microphone mechanic, history per episode
| Ep | what public sources say | label | claims |
|---|---|---|---|
| 1 | Store recommends a mic (optional). After mom's phone alert about the figure at the front door, the player peeks through the window next to the door (players: "the kitchen window closest to the door"), makes a loud sound; the figure looks at the player and "Loud" ("Alert NPCs", `ach_02`, 12.1 % of players) unlocks (first account 2021-07-10). Code: one armed window, 3 m from the front door, player crouched, figure on screen, one frame with a peak above -10 dBFS (M§3). Many fail: posters scream, max the Windows input, hold the mic at the mouth; the code records `devices[0]` but polls the default device (M§7). No device selector. One poster says no mic is needed: contradicted by code. No visible meter in Ep 1 (code: Slider inactive); "mic bar" posts on the Ep 1 board refer to later episodes or the OS meter. Worked at once on a Steam Deck for one player | [C] mechanism (v1.1.2 code + P092); [L] location words and failure causes | P-C-02, 05, 06, 07, 58, 59, 61, 64 |
| 2 | "Player voice activity" = mic in the closet hide; meter rises on entering the closet; "default communication device" guess | [L] mic + meter (posts + visual report fig 12); [S] device | P-C-04, 15, 16, 17 |
| 3 | Sound meter in the final hide; may read maxed without mic input; speaker volume read as mic (one report); antagonist reacts to the mic | [L] meter and mic; [S] cause and phone | P-C-18, 19 |
| 4 | Mic noise gets the player caught; some want to disable the mic; visual report sees a mic meter | [L] | P-C-20, 21 |
| 5 | On-screen mic level indicator at the right in escape/hide sequences; meter does not move for some; own "Loud" achievement ("Alert the hiker": raise the blinds, be seen at the window, speak); killer reacts to quiet speech in the end hide | [L] meter; [C] achievement exists; [S] trigger details | P-C-22, 23, 24, 63 |
| 6 | Proximity voice chat between two players (D-03); lobby chat patched 2026-06-14 (D-09); red mic icon (visual report §9). Whether the single-player mic mechanic remains is unknown | [C] voice chat; [S] rest | P-C-44 to 46 |

The window-plus-mic "Loud" idea appears in Ep 1 and again in Ep 5 [C as achievement names; L as a design pattern]. Thresholds for Ep 2-6 are unknown; only Ep 1 has a number (M§5). The Ep 1 question "front door vs window" is resolved in `credibility.md` section 3: same event, loosely described.

## P§9 Loudness and mix complaints
- Ep 4: "audio way too loud", music loudest, no sliders (P-C-26: [L] no control, [S] loudness). Ep 4: scream and beeps loud on headphones (P-C-27) [S]. Ep 4: jump scares at high volume (P-C-28) [S]. Ep 1: loud buzz (P-C-10) [S]. Chewing too loud for one Ep 4 player, too quiet for another (P-C-13) [S].
- All opinion. Targets use measured values (F, T17), not these remarks.

## P§10 Per-episode differences (public view)
- Ep 1: English only; mic recommended on the store; free; itch builds v1.1.0-1.1.2; Steam patch notes up to 2021-07-10 with non-monotonic version numbers, so the Steam build cannot be matched to an itch version by number [C]; players' descriptions of the mic event match v1.1.2 code [L].
- Ep 2-5: "Player voice activity"; multi-language Full Audio ticks; no mic note on the store; mic meter in hide sections [L].
- Ep 4: driving radio with switch-off [L]; beep and scream complaints [S].
- Ep 5: mic level indicator [L]; "Loud" achievement [C]; credits music praised [S].
- Ep 6: co-op; proximity voice chat; 8 languages ticked; singleplayer planned; code base refactored [C].
- No "binaural", "3D audio" or "spatial audio" claim in any first-party text (P-C-52) [C]; Ep 1 uses Unity's default stereo panner, no HRTF (F§2) [C].

## P§11 Credits
- No credits roll text found; no Behind The Voice Actors page found; IMDb and dotesports pages blocked or empty; MobyGames blocked (T1).
- Composer credit only from Wikipedia [S] (P-C-36). The developer's Steam publisher name changes from "Rayll" (Ep 1-3) to "Rayll Studios" (Ep 4+) (store pages) [C].
- Ep 1 asset names point to third-party sources (YouTube rip, Freesound 370937 by user inspectorj, a sound library, "Gloomy Sunday") without any credit in the public record [C as names]. Rule 5 of this project applies: none of these is reused.
- Free demos: Ep 1 is free; no demos for Ep 2-6 on Steam or itch [C as a negative check].

## Conflicts
All contradictions between sources, with the call made for each, are in `credibility.md` section 5 (16 rows). The Ep 1 mic question is resolved in `credibility.md` section 3: same event, loosely described; one poster's "no mic needed" is a misreport.

## What the public record cannot tell us
- **Any level, timing or spectrum.** No public source gives a loudness, a threshold (except via Ep 1 code), a fade time, a reverb, or a scare level. "Too loud" and "high volume" are opinions; numbers come from files (Ep 1) and recordings (T17).
- **Anything inside Ep 2-6.** There are no files for Ep 2-6, so their mixers, clip sets, footstep logic, mic thresholds and 2D/3D choices are unknown; public posts give only the existence of features (mic meter, hide checks, radio).
- **Who made the sounds and music.** No credits list, no composer confirmation, no soundtrack release, no voice cast (blocked or absent). Licensing of the third-party material in Ep 1 is not stated anywhere public.
- **The developer's intent.** No developer post explains the mic mechanic, the absence of audio settings, the chewing loop, or the sound design approach; the developer did not reply in any opened thread.
- **Whether the Steam build of Ep 1 equals itch v1.1.2.** Version numbers do not line up; no patch note after 2021-07-10 exists, but silent updates cannot be ruled out.
- **Whether the Steam "Full Audio" ticks are accurate** for Ep 2-6, and how dubs were made (human or synthetic).
- **How common a problem is.** Forum threads show that a problem exists, not how often. The only population number is the achievement rate (Ep 1 "Loud": 12.1 % of players), and it mixes players without a mic with players whose mic failed.

## Not done / open
- Steam searches: Ep 5 audio/sound/voice/music/volume and all Ep 6 board searches (429). Only the first result pages of the six terms for Ep 1-Ep 4.
- Developer social accounts, Discord, X, Instagram, YouTube channel and comments, Reddit threads (mirror 404) not read.
- Press: Sportskeeda (WAF), dotesports (403), IMDb (empty), MobyGames (403), Fandom (403). Only IGN India (no audio text) and Destructoid (proximity chat) read.
- itch.io comment pages: 3 of ~25 Ep 1 pages; Ep 2-5 first pages only.
- No credits roll, cast list, soundtrack listing or demo found.
- As of T3 no [C rec] label; done since by T18: P-C-30 (Ep 2 radio artist), P-C-36 (composer: not supported), P-C-39 (Ep 4 video voice), P-C-42 (Ep 2 "Full Audio"): RX§15. Still open: P-C-10 (buzz), P-C-11 (chewing after standing), P-C-21, P-C-27, P-C-28, P-C-32.
- P092 and P093 still need rows in `links.csv`.
