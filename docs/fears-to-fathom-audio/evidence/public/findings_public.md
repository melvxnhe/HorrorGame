# Findings from public sources (draft by T2; OPUS finalises in T3)

Key P. Date of research: 2026-12-05. Sources: `links.csv` (P001-P091), claims `P-C-nn` in `claims.md`, developer statements `D-nn` in `dev_statements.md`. Labels are drafts. Nothing here comes from game files; no recordings were listened to. Only about 40 percent of the board searches planned could be done (see end).

## Summary in six lines
1. The developer says almost nothing about audio. First-party audio text is limited to: Ep1 "Use microphone for enhanced experience", the "Player voice activity" feature in all six episodes, "Proximity Voice Chat" in Ep6, and the Steam language tables (D-01 to D-08).
2. The microphone is a gameplay input from Ep1 on (hide, or alert an NPC), reported by players for Ep1, Ep2, Ep3, Ep4 and Ep5, with an on-screen level meter in Ep2 (closet), Ep3 and Ep5 (P-C-04, 05, 15, 18, 22).
3. No in-game audio settings are reported for Ep1 to Ep4; players use Windows volume (P-C-25, 26).
4. The composer claim (Nathan Hall) rests on Wikipedia alone; its citation does not carry it (P-C-36, 37).
5. No soundtrack release, cast list or demo for Ep2-6 could be found or read.
6. Chewing sounds are the most repeated audio complaint across Ep1, Ep3, Ep4 (P-C-11 to 14).

## P§1 Tech stack
- "Made with Unity" on all five itch pages (D-08, P-C-50), CONFIRMED for engine only. Store text names no engine, middleware or audio plugin. Audio middleware: no public statement; check in files (T4).
- Platform: Windows only on itch; Steam Ep1 lists a Sound Card row, Ep2-6 do not (P001-P006). Wikipedia lists PlayStation 5 as a platform (P084), not checked and not relevant to the Windows build.
- Ep1 sound-device behaviour: no sound unless alt-tabbed on Ep1 v1.1.1/1.1.2 and later builds; Bluetooth headset explanation (P-C-08, 09). This points to a default-device or communication-profile interaction when the mic opens. LIKELY, mechanism is generic Windows behaviour, not proven for this game.
- Ep6: developer says the code base was refactored after release (D-10, P-C-47). Ep6 shares less with Ep1 than Ep2-5 might.

## P§2 Mixer, volume, settings
- Several players in Ep3 and Ep4 state there are no audio settings in the options menu (P-C-25, 26; P060, P063, P066). Ep4 poster wants separate music, ambience and effects control (P063). This agrees with the plan expectation of no mixer and master volume only through Windows. Check in Ep1 files and code (Ep1 only).
- No developer reply to either request in the opened threads (D section B).

## P§3 Ambience
- No first-party text. Community remarks are generic: "atmosphere" and "sound design" praise (P-C-53), two looping beds in Ep2's long road walk (P-C-31), audio cutting in Ep3's neighbourhood (P-C-54), outdoor storm and dog in Ep3 (P077 comment), a heater/wind article of unreliable origin (not used). SPECULATION throughout. Nothing about levels or layers.

## P§4 Foley, footsteps, props
- Chewing/eating sound is reported to continue after the lasagna (Ep1) and pizza (Ep3) events, and "egregious" in Ep4 (P-C-11 to 14). It looks like a recurring, state-driven loop that a player action ends. LIKELY for Ep1 and Ep3 (several independent reports); mechanism unknown. Check Ep1 code for a chewing loop (T12).
- Ep2 phone notification tone: a player wants it identified; no answer (P-C-57).
- Ep3: phone ding audible in the next room (P-C-56), a hint of positional (3D) props. SPECULATION.
- No source on footsteps.

## P§5 Scares and loud events
- Ep1 "Big Buzzing sound": one loud buzz after heating the lasagna, two reports (P-C-10). Ep4: loud "getting caught" scream, high-pitched beeping, "jumpscares come in high volume" (P-C-27, 28). All opinion; level measurements must come from files or recordings. SPECULATION for any number.
- Praise that Ep3 leans on dread more than jump scares (P-C-53) is opinion, not evidence of a scare rate.

## P§6 Voice, narration, localisation, dubbing
- Store framing "narrated by the ones who survived" (D-04). That is a story framing, not a statement that a narrator exists in game audio.
- Dubbing: Steam ticks Full Audio for 6 languages (Ep2, Ep3), 9 (Ep4), 8 (Ep5, Ep6); Ep1 English only (D-05, D-06, P-C-42). A nine-language full dub by a small studio is notable; no credit or method (human, synthetic) is stated anywhere readable. itch language lists differ from Steam (P-C-43). The accuracy of the Steam ticks is SPECULATION until checked on a build (not available for Ep2-6).
- Ep6 patch notes name Portuguese, Spanish and Russian "localization fixes" (D-09): it says localisation is text and maybe audio; not stated which.
- Ep4 in-game video: a player suspects an AI voice; replies attribute the video to a YouTuber and say the voice-over was replaced by the developer in the final draft (P-C-39). SPECULATION. No developer statement on AI voices.
- Cast: only a search snippet naming streamers for Woodbury (blocked page) and itch comments by fans who want to voice future games (P-C-40, 41). Unverified.
- Subtitles: first-party (itch Accessibility, Steam ticks) (P-C-51).

## P§7 Music and composer
- Wikipedia: infobox composer Nathan Hall, and "soundtracks featured songs scored by composer Nathan Hall ... downtempo and chill-hop"; no citation on that sentence; the studio sentence is cited to the IGN India interview (2023-11-14) (P017, P084). The readable text of that page has no composer, music or audio statement (P085, P-C-37). The claim is single-source: SPECULATION.
- Ep2 radio: a player credits the artist "neb" and links two lyric videos (P052, P086, P087, P-C-30). Not verified by listening; SPECULATION. Another player cites a different title/artist. This conflicts with "scored by Hall" if the songs are licensed tracks; the Ep3 splash (second-hand) says all tracks are copyright free (P-C-32, D-12). Resolve with files for Ep1 (Ep1 may have no music) and recordings for Ep2+.
- Ep4: the driving radio plays lyrical music and clicking it switches it off (P-C-29); one player objects to the rap (P069). Ep5: "music you chose for your credits" praised (P-C-33).
- No soundtrack release found (Spotify, Bandcamp, YouTube Music) (P-C-38). Players ask for isolated themes (P-C-34).

## P§8 Microphone mechanic, history per episode
| Ep | what public sources say | claims |
|---|---|---|
| 1 | Store note recommends a mic. The mic unlocks one scene: a figure outside the front door; shout or speak while at the kitchen window by the door; the NPC looks at you and an achievement ("Loud"/"Alert NPCs") unlocks (first account 2021-07-10, day 8 after release). Fails for many players unless the Windows default recording device is correct and input volume is high; no device selector; works on Steam Deck for one player. A forum poster mentions an "audio bar" and another "mic bar" that does not show in hiding parts, which suggests a level meter at least in some scenes | P-C-02 to 07, 15, 23 |
| 2 | "Player voice activity" explained by a player: mic used in the closet hide; meter rises when entering the closet; "default communication device" guess; turning the mic off in Windows disables the check | P-C-04, 15, 16, 17 |
| 3 | A sound meter in the final hide; may read maxed without a mic; speaker volume read as mic (single report); antagonist reacts to phone or voice | P-C-18, 19 |
| 4 | Mic noise gets the player caught in a hide/stealth section; some want to disconnect the mic; "make no noise" advice | P-C-20, 21 |
| 5 | On-screen mic level indicator at the right of the screen in escape sequences; meter does not move for some; achievement "Loud" needs the hiker to see you at the window, then speech; killer reacts to speech in the end hide even when quiet | P-C-22 to 24 |
| 6 | Proximity voice chat between two players (D-03); lobby chat patched 2026-06-14 (D-09). Whether the single-player mic mechanic exists in Ep6 is unknown | P-C-44 to 46 |

All "mic bar" and "sound meter" statements are community remarks; they do not give size, position or thresholds. A mic-level meter in later episodes is LIKELY for Ep2, Ep3 and Ep5 (several independent mentions) and POSSIBLE for Ep1. Real mechanics must come from Ep1 code (M key).

## P§9 Loudness and mix complaints
- Ep4: "audio way too loud", music loudest, no sliders (P-C-26). Ep4: scream and beeps loud on headphones (P-C-27). Ep4: jump scares at high volume (P-C-28). Ep1: loud buzz (P-C-10). Chewing "excruciating", also "not loud enough" for one player (P-C-13).
- All opinion. For targets we use measured values, not these remarks.

## P§10 Per-episode differences (public view)
- Ep1: only English audio; mic recommended; no demo, free; itch builds v1.1.0 to 1.1.2.
- Ep2-5: "Player voice activity" feature; multi-language full audio; no mic note on the store.
- Ep4: driving radio with switch-off; beeps and scream complaints.
- Ep5: mic level indicator; credits music praised.
- Ep6: co-op; proximity voice chat; 8 languages ticked; singleplayer planned.
- No claim of "binaural", "3D audio" or "spatial audio" in any first-party text (P-C-52).

## P§11 Credits
- No credits roll text found; no Behind The Voice Actors page found; IMDb and dotesports pages blocked or empty; MobyGames blocked (earlier T1).
- Composer credit only from Wikipedia. Studio is described as the developer and the composer (P-C-36); the developer's own Steam publisher name changes from "Rayll" (Ep1-3) to "Rayll Studios" (Ep4+) (store pages).
- Free demos: Ep1 is itself free; no demos for Ep2-6 on Steam or itch (checked store pages and itch pages; Ep2-5 itch downloads are paid).

## Conflicts and gaps for T3
- Wikipedia composer claim vs cited source (P-C-36, 37).
- Steam vs itch language lists for Ep2 and Ep5 (P-C-43).
- Ep2 radio songs by "neb" (community) vs composer-scored music (Wikipedia) vs copyright-free splash (second-hand).
- Mic meter existence in Ep1: forum mentions of "audio bar" vs no first-party statement.

## Not done / open
- Steam searches: Ep5 audio/sound/voice/music/volume and all Ep6 board searches (429). Only first result pages of the six terms for Ep1-Ep4.
- Developer social accounts, Discord, X, Instagram, YouTube channel, YouTube comments, Reddit (mirror 404; main site HTML only partly read in T1) not read.
- Press: Sportskeeda (WAF), dotesports (403), IMDb (empty), MobyGames (403), Fandom (403). Only IGN India (no audio text) and Destructoid (proximity chat) read.
- itch.io comment pages: 3 of ~25 Ep1 pages; Ep2-5 first pages only.
- No credits roll, cast list, soundtrack listing or demo found.
- Nothing from files, code or recordings is used here.
