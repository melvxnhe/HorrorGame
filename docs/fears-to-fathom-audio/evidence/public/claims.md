# Public audio claims (T2, 2026-12-05)

One row per claim. Labels are drafts per plan section 5 (OPUS finalises in T3). Link ids refer to `links.csv`. Quotes of 25 words or fewer only where first-party. No transcript of game dialogue. A trailing `*` on a link id means the claim rests on a search-result snippet of that thread (thread page not opened).

Types: fact / opinion / bug report, with the speaker class in brackets. Community posts are by Steam users and itch commenters; none is by the developer.

| id | episode | claim | source links | quote (first-party, <=25 words) | type | draft label | topic |
|---|---|---|---|---|---|---|---|
| P-C-01 | all | Store and itch text describe each episode as a short story 'narrated by the ones who survived'; sets a narration framing | P001,P075 | "each episode unveils a short story narrated by the ones who survived" | fact (first-party) | CONFIRMED | A§9 |
| P-C-02 | 1 | Steam lists Sound Card required and a note recommending a microphone | P001 | "Use microphone for enhanced experience" | fact (first-party) | CONFIRMED | A§11 |
| P-C-03 | 1-6 | Every episode lists the feature 'Player voice activity' (store and itch); meaning not explained by the developer | P001-P006,P075-P079 | "Player voice activity" | fact (first-party) | CONFIRMED (that the text exists; meaning = see P-C-04) | A§11 |
| P-C-04 | 2 | A player answered 'what does Player voice activity mean' with: the game uses your mic when you hide in the closet (2022-01-10, three days after Ep2 release) | P049 |  | opinion (community, matches later reports) | LIKELY | A§11 |
| P-C-05 | 1 | Ep1 microphone is used to alert an NPC (intruder at the front door) and unlock the achievement named 'Loud'/'Alert NPCs'; shouting near the kitchen window works for players | P043,P041,P035 |  | fact (community, many independent posts 2021-2025) | LIKELY | A§11 |
| P-C-06 | 1 | Players report the Ep1 mic trigger needs raised Windows input volume; one reports making noise right into the mic; implies a level threshold, value unknown | P043,P041 |  | opinion (community) | SPECULATION (threshold exists: LIKELY; value unknown) | A§11 |
| P-C-07 | 1 | Ep1 reads the Windows default recording device; no in-game device selector reported; players fix by changing default input | P041,P072 |  | opinion (community) | LIKELY | A§11 |
| P-C-08 | 1 | On Ep1 itch builds v1.1.1/1.1.2 a Bluetooth headset user saw the Windows tray say the game uses the mic and lost sound unless output switched to the headset device; sound returned on alt-tab | P081,P044,P045 |  | bug report | LIKELY (mechanism: mic open switches headset to hands-free profile; not game-specific) | A§11 |
| P-C-09 | 1 | Ep1 bug reports of no sound while focused, sound on alt-tab, from 2021-08-03/04 (about one month after the 2021-07-02 release; corrected in T22, X-35, as in `credibility.md` #16) to 2025 | P045,P044,P081 |  | bug report | LIKELY | A§3 |
| P-C-10 | 1 | Ep1 'Big Buzzing sound': one loud ~1 s buzz after heating the lasagna, heard through speakers too; a second poster reports the same | P042 |  | bug report | SPECULATION (cause unknown; two reports) | A§8 |
| P-C-11 | 1 | Ep1 chewing/eating sound continues after the lasagna scene (reports 2021-2025) | P048,P081 |  | bug report | LIKELY (three independent posts across years; matches P-C-12) | A§7 |
| P-C-12 | 3 | Ep3 chewing sound continues if the pizza is not finished before standing | P058,P059 |  | bug report | LIKELY | A§7 |
| P-C-13 | 4 | Ep4 chewing sounds are prominent, 'egregious' to one player; another wants them louder | P064,P068 |  | opinion | SPECULATION (taste); shows chewing is a recurring motif | A§7 |
| P-C-14 | 4 | Eating noise present in Ep4 'in every game' per a commenter | P068 |  | opinion | SPECULATION | A§7 |
| P-C-15 | 2 | Mic level meter ('mic in closet goes up anytime I go in') exists in Ep2 closet hide | P050 |  | fact (community) | LIKELY | A§11 |
| P-C-16 | 2 | Ep2 closet hide uses the mic; noise makes the monster react (player kills reported) | P049,P051,P050 |  | opinion (community) | LIKELY | A§11 |
| P-C-17 | 2 | A player says the game uses the 'default communication device' | P050 |  | opinion (community) | SPECULATION (plausible given Unity default device; check in Ep1 code) | A§11 |
| P-C-18 | 3 | Ep3 has a visible 'sound meter' in the final hide sequence; it can read maxed without mic noise; one fix: mute the game because 'it was reading my speaker volume as mic volume' | P056 |  | bug report | LIKELY (meter exists); SPECULATION (speaker-as-mic cause) | A§11 |
| P-C-19 | 3 | Ep3 antagonist can hear the player's phone or voice on the mic | P057 |  | opinion (community) | LIKELY | A§11 |
| P-C-20 | 4 | Ep4: mic noise gets the player caught ('keep getting caught'); player asks to disconnect the mic | P066,P064 |  | opinion (community) | LIKELY | A§11 |
| P-C-21 | 4 | Ep4: the game 'will indicate with audio when it is safe to run again'; a calming music change marks the end of a chase | P038* |  | opinion (community) | SPECULATION | A§8 |
| P-C-22 | 5 | Ep5 has an on-screen mic level indicator on the right side of the screen during escape/hide sequences | P071,P070 |  | fact (community, two posts) | LIKELY | A§11 |
| P-C-23 | 5 | Ep5 mic indicator does not move for some players who cannot set the device; game uses system default mic; no selector | P070,P072 |  | bug report | LIKELY | A§11 |
| P-C-24 | 5 | Ep5: speaking quietly was still detected by the killer in the end hide; one player says mic volume high plus speaking loudly (not shouting) unlocks the achievement | P073 |  | opinion (community) | SPECULATION | A§11 |
| P-C-25 | 1-5 | Players state that the FtF games have no in-game audio settings and the only volume control is Windows | P063,P066,P060 |  | opinion (community) | LIKELY (Ep1 files can confirm for Ep1: T4/T6) | A§4 |
| P-C-26 | 4 | Ep4 audio 'way too loud' and music is loudest part; cannot mix music vs ambience vs effects | P063 |  | opinion (community) | LIKELY (no volume UI is a fact check target; 'too loud' is opinion) | A§4 |
| P-C-27 | 4 | Getting-caught scream is very loud on headphones; random high-pitched beeping in Ep4 unrelated to the radio beep | P064 |  | opinion (community) | SPECULATION (loudness only measurable from recordings) | A§8 |
| P-C-28 | 4 | A poster says jump scares in Ep4 'come in high volume' | P067 |  | opinion (community) | SPECULATION | A§8 |
| P-C-29 | 4 | Ep4 driving radio plays lyrical/rap music; clicking the radio switches the music off | P069,P064 |  | fact (community, 2 posts) | LIKELY | A§10 |
| P-C-30 | 2 | Ep2 radio songs are by a performer credited by a player as 'neb' (YouTube lyric videos 'Aging' and 'Fly Away', channel neb); another player names a different song by a different artist | P052,P086,P087 |  | opinion (community) | SPECULATION (not matched by listening; no developer statement) | A§10 |
| P-C-31 | 2 | Ep2 long road section has two looping sound beds (ominous music; distorted talking) with little else happening | P053 |  | opinion (community) | SPECULATION | A§6 |
| P-C-32 | 3 | Ep3 shows a startup splash saying all music tracks are copyright free; a player quotes the wording; the splash is first-party but known only second-hand | P055 | "all music tracks in this game is copyright free" (player paraphrase) | fact (second-hand) | LIKELY (needs file or recording check) | A§10 |
| P-C-33 | 3 | Ep3 music praised as the highlight; credits music praised in Ep5 | P077,P079 |  | opinion | SPECULATION | A§10 |
| P-C-34 | 3 | Player wants Ep3 musical themes (e.g. pizza-delivery character) separately; no soundtrack release found | P062 |  | opinion | SPECULATION; absence of release: see P-C-38 | A§10 |
| P-C-35 | 2 | An Ep2 trailer track was asked about in 2022; no answer in thread | P036* |  | opinion | SPECULATION | A§10 |
| P-C-36 | all | Wikipedia infobox lists composer Nathan Hall; text says RayllStudios 'consisted of him and the composer Nathan Hall'; soundtrack described as downtempo/chill-hop | P017,P084 |  | fact (wiki) | SPECULATION (single source; cited IGN India page text does not mention composer) | A§10 |
| P-C-37 | all | The IGN India interview page (cited by Wikipedia for the studio sentence) contains no composer, music or audio statement in its readable text | P085 |  | fact (our reading) | CONFIRMED (about the page text; interview video not watched) | A§10 |
| P-C-38 | all | No soundtrack release (Spotify, Bandcamp, YouTube Music) found for Fears to Fathom; no composer credit page found | (search only), blocked.md |  | fact (negative search) | CONFIRMED (search result, 2026-12-05; absence not proof) | A§10 |
| P-C-39 | 4 | Ep4 contains an in-game video ('Ron Ross') whose voice some players suspect is AI-generated; no credit given; replies say the video was made by a YouTuber who published an 'original audio' version and the developer replaced the voice-over in the final draft | P065 |  | opinion (community) | SPECULATION | A§9 |
| P-C-40 | 5 | Woodbury Getaway cast is mostly streamers/YouTubers (search snippet: LilyPichu as Nora; CaseOh and ImDontai as newscasters; Berleezy as Jeffery, also in Ep3) | blocked.md (dotesports 403) |  | fact (press snippet, page unread) | SPECULATION (unverified; page blocked) | A§9 |
| P-C-41 | 5 | Players ask the developer to hire them as voice actors for future games, implying voices are cast, not synthetic | P019,P079 |  | opinion | SPECULATION | A§9 |
| P-C-42 | 2-6 | Steam 'Full Audio' column is ticked for 6 (Ep2, Ep3), 9 (Ep4), 8 (Ep5) and 8 (Ep6) languages; Ep1 English only. Each ticked language would need its own dub | P002-P006,P001 | Full Audio + Subtitles ticks per language | fact (first-party) | CONFIRMED (that Steam says it); accuracy of ticks SPECULATION | A§9 |
| P-C-43 | 2-4 | Itch language lists differ from Steam: Ep2 on itch lists 5 languages incl. Chinese (Steam: 6 without Chinese); Ep5 itch lists Japanese and Russian | P076,P079,P002,P005 |  | fact (first-party, inconsistent) | CONFIRMED (inconsistency); cause unknown | A§9 |
| P-C-44 | 6 | Ep6 is online co-op only and lists 'Proximity Voice Chat' as a feature (first appearance in the series) | P006,P089 | "Proximity Voice Chat" | fact (first-party) | CONFIRMED | A§13 |
| P-C-45 | 6 | Ep6 solo play exists in a 2026-06-05 post for Woodbury readers: singleplayer update planned post-release | P011 | "singleplayer update is planned post-release" | fact (first-party) | CONFIRMED | A§13 |
| P-C-46 | 6 | Ep6 2026-06-14 patch fixed 'Lobby chat' and Portuguese, Spanish, Russian localization problems; no voice/mic fix stated | P012,P013,P034 | "Lobby chat fixes." | fact (first-party) | CONFIRMED | A§13 |
| P-C-47 | 6 | Ep6 developer says the whole codebase was refactored after release | P034 | "The whole codebase was refactored post-release" | fact (first-party) | CONFIRMED (limits what Ep6 shares with Ep1) | A§3 |
| P-C-48 | 6 | Proximity chat unreliable in a review-summary site; not read at source | (search result only) |  | opinion (AI-generated summary) | SPECULATION | A§13 |
| P-C-49 | 1-5 | Patch notes of Ep1 (2021-07-02/04/10) and Ep2 (2022-01-08/09) mention no audio change; Ep3-5 news posts are release notices | P029,P030,P031,P032,P033 |  | fact (first-party) | CONFIRMED | A§3 |
| P-C-50 | 1-5 | itch pages say all five episodes are 'Made with Unity'; store text states no engine | P075-P079 |  | fact (first-party) | CONFIRMED (engine); audio middleware unknown | A§3 |
| P-C-51 | 1-6 | Itch lists 'Accessibility: Subtitles' for Ep1-5; Steam ticks Subtitles in each language | P075-P079 |  | fact (first-party) | CONFIRMED | A§9 |
| P-C-52 | 1 | Ep1 'VHS film aesthetic' is a first-party feature phrase for all episodes; no audio equivalent (no 'binaural' or '3D audio' claim) found in any first-party text | P001-P006 |  | fact (negative) | CONFIRMED (search of store/itch text, 2026-12-05) | A§13 |
| P-C-53 | 1 | A commenter praises 'stellar sound design' of Ep1; another praises atmosphere and sounds; a third says Ep3 relies on dread, not jump scares | P081,P082,P083 |  | opinion | SPECULATION | A§6 |
| P-C-54 | 3 | Ep3 reports: audio cuts in the neighbourhood section; game goes mute after the dream | P059 |  | bug report | SPECULATION | A§6 |
| P-C-55 | 3 | Ep3 has no way to adjust audio (poster) | P060 |  | opinion | LIKELY (see P-C-25) | A§4 |
| P-C-56 | 3 | Ep3 phone text sound audible in the next room when the power returns (attention to spatial detail) | P037* |  | opinion | SPECULATION | A§6 |
| P-C-57 | 2 | Ep2 players describe the phone notification sound as a recognisable stock-like tone | P036* |  | opinion | SPECULATION | A§7 |

Total: 57 claims.

## Not done / open
- Steam board searches for Ep5 (q=audio, sound, voice, music, volume) and the whole Ep6 board were not read (HTTP 429 stop); Ep1-Ep4 boards were searched with six terms only (first results page).
- Only 9 thread pages were opened in full; the other threads are search-result snippets (`*`).
- Developer account replies: none found in any opened thread or news post (see dev_statements.md).
- Cast lists, composer credits and soundtrack releases are unconfirmed; blocked or absent (see blocked.md).
- itch.io comment sections were read for 4 of ~25 pages of Ep1 and only the first page of Ep2-5.
- Claim numbering starts at P-C-01; some rows carry a few merged statements, so counts of distinct statements are larger than the row count.
