# Fears to Fathom: the sound, measured (audio report)

**Draft v1 — under review.** Written 2026-12-06 by the Lead (T22). Reviewer A (evidence) and Reviewer B (technical, recreation) have not read it yet; their issues and the answers go in A§17.

Cite this report as **A§n** (the visual report is **§n**).

> **The sound in 5 lines**
> 1. **A quiet, low, steady bed carries every scene.** Bed centroid below 500 Hz in every episode; in Ep 1, 86-88 % of the bed energy lies below 250 Hz and the beds sit at about −36 LUFS (evening) and −45 LUFS (night) as built.
> 2. **Scares are scarce, late and far above the bed.** 0.3-0.9 stings per 10 minutes in Ep 2-4 (3.3 in the short Ep 1), 15-30 LU over the bed as played, and the beds are cut to silence 3.9-5.7 s before the big hit.
> 3. **Everything is dry, fixed and reused.** One-shots play at pitch 1.00 with their own baked tails. Ep 1 has no mixer, no reverb, no filter, no ducking and no randomisation of pitch or level; the same big sting, notification and menu sounds return in later episodes.
> 4. **No speech and no score in Ep 1.** The story is on-screen text; music exists only in the world (radio) and at the end. Voiced video/phone screens appear from Ep 3.
> 5. **The microphone is a "being noticed" input.** In Ep 1 one gated moment fires once when the mic peak exceeds −10 dBFS; a level bar is on screen from Ep 2; Ep 6 adds proximity voice chat.

## About this copy

- This is the audio counterpart of `docs/fears-to-fathom-visuals/README.md`. It has the same structure and the same labelling.
- Nothing from the game is in this repository (CLAUDE.md rule 5): no audio, no code beyond snippets of at most 15 lines in the evidence files, no dialogue text. Game files, extracted clips and downloaded recordings stay in `/home/user/ftf_audio_work` on the analysis machine (A§16.3).
- **Nobody listened.** No agent can hear, and no human loopback recording exists yet (HUMAN_TODO H9, optional). Every statement about sound is a measurement, a file fact or a code fact. Words like "dark" or "dry" stand for the numbers next to them. What only an ear can decide is listed in A§15.3.

## What this report rests on

- **Ep 1 files and code (the only file truth).** The itch.io build v1.1.2 of Episode 1 (Unity 2018.4.14f1, Mono) was unpacked locally: 91 AudioClips, 85 AudioSources, 10 AudioListeners, 3 scenes, the AudioManager settings and the decompiled game scripts. Evidence keys **F**, **K**, **KS**, **M**.
- **Public recordings of Ep 1-6** from archive.org (four clean longplays for Ep 1-4, commentary takes, 22 min of raw clips for Ep 6): 11 archive.org items (15 files), segmented, matched against the Ep 1 clips and measured. Evidence keys **R**, **RX**.
- **Public sources**: store pages, patch notes, forum threads, press, wiki pages (93 links). Evidence key **P**. They carry little audio information; most audio claims found there are [L] or [S].
- **One measuring tool**: `tools/audiometrics.py` v1.0.0 (33 self-tests pass). Every loudness, spectrum, onset and decay number in this report comes from it (EBU R 128 / ITU-R BS.1770 loudness, 48 kHz analysis rate).
- **Not available**: Ep 2-6 game files (not owned; later episodes are IL2CPP builds on Steam), a human loopback recording of Ep 1 (H9), the developer's project, any statement from the developer on how the audio was made (P§6: none found).

**Labels.** [C] = CONFIRMED from Ep 1 files or code. [C rec] = CONFIRMED from recordings only (seen in at least two segments or two recordings). [L] = LIKELY (one source, or an inference with a stated reason). [S] = SPECULATION. Conflict rule: file > code > human loopback > public recording > developer statement > other public source; code that sets a value at run time beats the serialized value.

**Evidence pointers.** `F§1-8` = `evidence/files/findings_files.md`, `F§9-16` = `evidence/files/findings_assets.md`, `K§n` = `evidence/code/findings_code.md`, `KS§n` = `evidence/code/scripts_analysis.md`, `M§n` = `evidence/code/mic_system.md`, `R§n` = `evidence/recordings/findings_recordings.md`, `RX§n` = `evidence/recordings/episode_comparison.md`, `P§n` / `P-C-nn` / `D-nn` = `evidence/public/` (findings, claims, developer statements), `S§n` = `evidence/analysis/recreation_spec.md`, `X-nn` = `evidence/analysis/crosscheck.md`.

**Episodes.** 1 Home Alone (2021-07-02), 2 Norwood Hitchhike (2022-01-06), 3 Carson House (2023-01-09), 4 Ironbark Lookout (2023-10-20), 5 Woodbury Getaway (2024-09-12), 6 Scratch Creek (2026-06-10).

**Two loudness vocabularies used throughout.**
- **As built**: clip loudness × the volume the scene or the code sets, at the listener position where stated. Computed from files, no recording involved.
- **Design state vs as played** for scare ratios: *design state* = the ratio between a sting and the bed that the code leaves under it, taken from files (F§11); *as played* = the same ratio in the bed state the longplay was actually in when the event fired (`scares.csv`, R§1). Both are right; they answer different questions (conflict C3).

## Contents

- A§1 Executive summary
- A§2 Limits of this report
- A§3 Tech stack
- A§4 Mixer and signal flow
- A§5 Asset statistics
- A§6 Ambience per location
- A§7 Foley and footsteps
- A§8 Scare audio and timing
- A§9 Voice and narration
- A§10 Music
- A§11 Microphone mechanic
- A§12 Loudness and mix
- A§13 Per-episode comparison
- A§14 Recreation guide for this project
- A§15 Acceptance targets for Phase B
- A§16 Sources, files, tools; conflicts between sources
- A§17 Review log

---

## A§1 Executive summary

| # | Finding | Label | Evidence |
|---|---|---|---|
| 1 | Ep 1 uses Unity's built-in audio with every project setting at default: no middleware, no AudioMixer, no filter, no reverb zone, no spatializer. The whole mix is per-source volume. | [C] | F§1, F§2, K§8 |
| 2 | The bed is a 2D stereo drone that is very quiet and very low: −36.1 LUFS (evening) and −44.6 LUFS (night) in its loud state, 86-88 % of energy below 250 Hz. It switches between two levels (+12 dB evening, +14 dB night) as an instant step at the upstairs doors. The step is reproduced in the longplay within 0.1 dB. | [C] | F§11, F§12, KS§4.2, R§1 |
| 3 | A scare is made by subtraction first: the code stops the beds at least 3 s before the big sting (5.7 s in the longplay); the sting then lands on silence, 0.2 s after the figure appears. The same quiet gap is in the Ep 3 and Ep 4 recordings (3.9 and 4.5 s). | [C] Ep 1, [C rec] Ep 3-4 | KS§5.2, R§1, R§3 |
| 4 | Stings are 15-30 LU above the bed as played (Ep 1 big sting 36.5 LU; design state up to +45 LU). They are scarce: 3.3 per 10 min in the 9-minute Ep 1, 0.3-0.9 in Ep 2-4, clustered late. No random or timer-driven stinger exists in Ep 1. | [C] / [C rec] | F§11, KS§5.7, R§3, RX§5 |
| 5 | Footsteps come from the head-bob phase, two per bob cycle: 0.74 s walking, about 0.61 s sprinting, 1.24 s crouched. Five clips per surface, uniform random with repeats, no pitch or level variation, 2D. Night steps are 10.4 dB lower than evening steps. | [C] | K§2, KS§2, R§1, R§4 |
| 6 | Nothing is processed at run time: recorded sting tails equal the clip tails (ratio 0.98-1.17), matched clips sit at pitch 1.00, and the radio's band-limit is baked into 8 kHz files. | [C] files, [C rec] | F§12, R§2, R§3 |
| 7 | Ep 1 has no recorded speech and no score. Player "voice" is a handful of dry non-verbal sounds. Later episodes: unvoiced text boxes in Ep 2, voiced screens in Ep 3-4. Music is in-world or at the end. | [C] Ep 1, [C rec] Ep 2-4 | K§5, KS§6, RX§6, RX§7 |
| 8 | The microphone mechanic of Ep 1 is one check: the squared peak of the newest 128 samples per frame against a fixed threshold that equals a peak above −10 dBFS, armed only in one situation (night, crouched at a window, figure on screen). It fires once. There is no setting and no visible meter in Ep 1. | [C] | M§3-M§5 |
| 9 | The Ep 1 assets have measurable defects that a recreation should not copy: clipped stings (sum peak +1.54 dBFS), loop gaps (6.7 s of silence every 7.3 min in the evening bed), 30 dual-mono "stereo" files, 334 MB of PCM decoded at load, silent floor surfaces. | [C] | F§9, F§12-F§14, KS§2.4 |
| 10 | For this project: a small `Assets/FtfAudio/` package, one mixer with groups and no effects, an absolute anchor of −30 LUFS integrated while walking in the evening (Ep 1 + 5 dB), and 44 targets, 41 of them measured on offline renders or assets with the same tool that measured the game. | [ours] | S§0-S§11, A§14, A§15 |

## A§2 Limits of this report

| Limit | Effect | Where it shows |
|---|---|---|
| Only Ep 1 was opened | Everything about the engine side of Ep 2-6 is from recordings: levels, spectra, timing and reuse can be measured; source settings, code and mixers cannot | A§13 |
| Nobody listened | Timbre, "feel", intelligibility and annoyance are not findings here | A§15.3 |
| Recordings are lossy and processed by the uploader | R-E1-a and R-E2-a are brick-wall limited at −10 dBFS, R-E6 is clipped at 0 dBFS; absolute levels of loud events are not usable from them; relative levels of quiet material are (bed steps and step gains match the files within 0.1 dB) | R§0, R§1 |
| One clean recording per episode | [C rec] needs two segments or recordings; several per-episode statements stay [L] | A§13 |
| Ep 5 and Ep 6 are poorly covered | Ep 5 has only commentary videos (76 s of usable bed); Ep 6 has 22 min of clips | RX§14 |
| YouTube was not fetched; Reddit, Fandom, MobyGames, IMDb and some press sites were blocked | Public evidence is thinner than the link list suggests | `evidence/public/blocked.md` |
| Rolloff law and mono pan law are engine behaviour | Read from recordings and Unity's documentation, not from Unity source: the 1/d law is [L]; the −2.95 dB mono-2D offset is [C rec], its cause (pan law) is [L] | F§9, R§1 |
| The Ep 1 credits roll was not read | The composer question stays open (conflict C9) | RX§7 |

---

## A§3 Tech stack (Ep 1)

| Item | Value | Label | Evidence |
|---|---|---|---|
| Engine | Unity 2018.4.14f1, Mono scripting backend | [C] | F§1 |
| Audio system | Unity built-in (FMOD-based core); no FMOD Studio, no Wwise, no audio plugin DLL in the build | [C] | F§1 |
| AudioManager | all defaults: speaker mode Stereo, DSP buffer 1024 samples, 32 real / 512 virtual voices, system sample rate 0 (device rate), volume 1, rolloff scale 1, Doppler factor 1 | [C] | F§2 |
| Spatializer / ambisonics | none | [C] | F§1, F§2 |
| AudioMixer assets | 0 | [C] | F§1 |
| Audio filters (low-pass, high-pass, echo, distortion, chorus, reverb filter) | 0 components | [C] | F§1 |
| Reverb zones | 0 | [C] | F§1 |
| Listeners | 10, one on each rig camera; only the active rig's camera is enabled, so the listener jumps with the viewpoint | [C] | F§7, F§9 |
| Scenes | 3: menu, evening ("Scene 1"), night ("Scene 1 Dark") | [C] | F§3, `scenes.md` |
| Audio code | plain `AudioSource.Play / PlayOneShot / Stop` and `volume =` in gameplay scripts; no audio manager class, no pooling, no event system | [C] | K§1, K§8 |
| Options | no volume slider, no audio settings, no pause | [C] | K§8 |
| Later episodes | "Made with Unity" on every itch page; no middleware named anywhere; Ep 6's code base was "refactored post-release" per the developer | [L] | D-08, D-10 |

## A§4 Mixer and signal flow (Ep 1)

![Signal flow in Ep 1](figures/fig_01_signal_flow.png)

There is no mixer. Each AudioSource goes straight to the listener; the only controls are the source's volume, its 2D/3D blend and distance rolloff.

| Item | Value | Label | Evidence |
|---|---|---|---|
| AudioSources | 85: 24 fully 2D, 57 fully 3D, 4 with a fractional blend; 35 have a clip assigned in the scene, the rest get clips from code | [C] | F§6 |
| Common values | pitch 1 on all; priority 128 on all; Doppler level 1 on all; spread 0; max distance 500 m; output group none | [C] | F§6 |
| Rolloff | Logarithmic on 84, Linear on 1 (the night drone); min distance 1.0 m on 70 of 85 (47 of the 3D ones); larger values on purpose-set sources: room tone 1.19 m, glass 2.37 m, doorbell 2.5 m, intruder 3.1 m, cars 6.6-7.7 m, night drone 11.97 m | [C] | F§6, F§9 |
| Distance law | gain = min / d beyond the min distance (−6 dB per doubling) | [L] | F§9 |
| Volumes | 58 of 85 sources at 1.0; the mix is made by the few that are not: beds 0.02-0.2, night drone 0.058, room tone 0.9 / 0.5, steps 0.9 / 0.272, menu drone 0.35 | [C] | F§6, F§11 |
| 2D vs 3D rule | "in the head" = 2D (beds, steps, stings, UI, player sounds); "in the house" = 3D (appliances, doors, TV, radio, cars, doorbell, glass, the chasing figure) | [C] | F§10 |
| Occlusion | none: walls do not change any sound; the fridge room tone is heard through floors by distance alone | [C] | F§9 |
| Ducking | none. The only level change under another sound is `Stop()` on whole beds before the big scares | [C] | K§8, KS§5 |
| Fades | one in the whole game: the alarm clock, 0 → 0.75 in steps of 0.005 every 0.1 s (15 s, linear in amplitude). Every other start and stop is instant | [C] | KS§9 |
| Scene load | hard cut of all audio | [C] | KS§9 |
| Screen fades and rig switches | no audio change; beds play through the black | [C] | KS§5.6 |
| Polyphony | about 4-8 sources audible at once in normal play | [L] | F§10 |
| Mono clip on a 2D source | reads 2.95 dB lower than a stereo clip at the same volume in the longplay | [C rec]; cause (pan law) [L] | R§1 |

![Rolloff curves of the purpose-set sources](figures/fig_09_rolloff_curves.png)

*Fig 9 uses nominal min distances (cars 6.0 / 7.7 m); the as-built car value of 7.66 m gives −0.4 dB at 8 m (X-42).*

## A§5 Asset statistics (Ep 1)

| Item | Value | Label | Evidence |
|---|---|---|---|
| Clips | 91, total 1929.8 s (32 min), 66.96 MB in the build | [C] | F§4 |
| Compression | Vorbis 86, PCM 5 | [C] | F§4 |
| Load type | Decompress On Load 87, Compressed In Memory 4; about 334 MB of PCM after load | [C] | F§4, F§14 |
| Channels | 61 stereo, 30 mono; 30 of the 61 stereo clips are dual-mono (identical channels) | [C] | F§4, F§14 |
| Sample rates | 44.1 kHz 46 clips, 48 kHz 36, 96 kHz 5, 8 kHz 2 (radio speech), 32 kHz 1, 22.05 kHz 1 | [C] | F§4, F§12 |
| Clip level (K-weighted, whole clip) | −48.6 … −2.7 LUFS, median −28.2: no loudness normalisation across the set | [C] | F§5 |
| Peaks | 7 clips peak at exactly 0.0 dBFS (11 within 0.1 dB); the big sting has 39 clipped runs and a true peak of +0.37 dBTP | [C] | F§5, F§12 |
| Clip references | 87 scene/prefab references to clips: 53 evening + 13 shared + 18 night + 3 menu | [C] | F§8, `scenes.md` |
| Unused or dead content | grass (4) and concrete (5) step sets are in the build but no collider maps to them; several sources have no clip and no code reference | [C] | KS§2.4, F§8 |
| Third-party sources recognisable from clip names | a "dark hallway" ambience upload, one Freesound id, a commercial library alarm, a known song, a named drone | [L] (names only, licences not checked) | F§15 |

![Clip loudness against length](figures/fig_03_clip_loudness_length.png)

![Spectrograms of the main clip classes](figures/fig_04_spectrograms.png)

## A§6 Ambience per location

### A§6.1 Ep 1 layers

| Layer | Source | Level as built | Behaviour | Label | Evidence |
|---|---|---|---|---|---|
| Evening bed (`INSOMNIA`, 440 s) | 2D stereo, loop | volume 0.05 ↔ 0.2: **−48.2 / −36.1 LUFS** | instant step at the upstairs doors (+12.0 dB) | [C] | F§11, KS§4.2 |
| Night bed (`darkScene`, 119 s) | 2D stereo, loop | 0.02 ↔ 0.1: **−58.6 / −44.6 LUFS** | starts 5.5 s after scene load; same door logic (+14.0 dB) | [C] | F§11, KS§4.2, KS§4.3 |
| Night opening drone (`horror builder`, 82 s) | blend 0.293, Linear rolloff, min 11.97 m ("almost 2D") | volume 0.058: −43.6 LUFS, p95 −36.6; last 20 s fade out | plays once at night scene start, not looped | [C] | F§9, F§11, KS§4.1 |
| Room tone (fridge) | 3D, min 1.19 m | 0.9 evening / 0.5 night: −42.1 / −47.2 LUFS at min distance | steady hum (LRA 0.6 LU), heard through the house by distance | [C] | F§9, F§11 |
| Cars | 3D, min 6.6-7.7 m, Doppler 1 | at the house: not mapped | evening only; 2 spawners, each waits a uniform 10-60 s, speed 4-15 m/s | [C]; level [L] | KS§3 |
| Menu drone | 2D | 0.35: −28.9 LUFS | its own scene | [C] | F§11 |
| Outdoor wind, insects, clock tick | none | | | [C] | F§10, KS§3 |

- **How the bed step works.** Four thin trigger strips on the floor at the two upstairs doors call a small script (`audioControl`) that sets the bed volume to its low or high value on the next physics step: no fade (KS§4.2 [C]). Which side of the door is "quiet" is read from the strip positions and the door state: door shut = quiet [L] (F§11). The serialized bed volume in the scene file (0.058) is overridden at run time by these values (conflict C5).
- **In the longplay** the evening bed steps up at about 115-116 s and down at about 232-234 s by +12.12 / −12 dB; the night bed by +14.08 dB (R§1 [C]; conflict C1).
- **Spectrum.** `INSOMNIA` 86.4 % and `darkScene` 87.8 % of power below 250 Hz; centroids 175 / 198 Hz; presence band (4-8 kHz) about −40 dB of total. All four looping beds average 82 % (menu drone 94.2 %, night drone 60.2 %) (F§12 [C]; conflict C4).
- **Stereo.** Evening bed correlation 0.84 (narrow); night bed 0.30 (wide) (F§12 [C]). In the longplay: 0.75-0.95 and 0.13-0.6 (R§2).
- **Loop defects.** The evening bed fades for about 25 s and is digitally silent for 6.66 s every 440 s; the night bed has a 10 s hole and a click every 119 s; the room tone 1.14 s of silence every 274 s (F§13 [C]).

![Band balance of beds, steps and stings](figures/fig_05_band_balance.png)

![Loop defects of the Ep 1 beds](figures/fig_08_loop_defects.png)

### A§6.2 Across episodes (recordings)

| Ep | Bed centroid (median) | Bass − mid | Stereo | Note | Label |
|---|---|---|---|---|---|
| 1 | 206 Hz indoor | +12.1 dB | evening narrow, night wide | widest in-episode bed range of the set (33 LU) | [C] + [C rec] |
| 2 | 74 Hz motel, 106 Hz car, 114 Hz outside | +11 to +16 dB | motel decorrelated (0.00), car near mono (0.96) | darkest beds of the series | [C rec] |
| 3 | 139 Hz indoor, 133 Hz outdoor | +14.5 to +19.8 dB | near mono (0.98-0.99) | black text cards carry a bed 21 LU below the scenes | [C rec] |
| 4 | 405 Hz indoor, 457 Hz outdoor, 205 Hz car | +4.7 to +7.9 dB | medium (0.58-0.63) | brightest beds; night forest has insect/wind energy at 4-8 kHz | [C rec] |
| 5 | 178 Hz | +10.6 dB | 0.64 | 76 s between commentary | [S] |
| 6 | 286 Hz (car) | +7.0 dB | 0.28-0.83 | above 8 kHz unusable (codec) | [C rec] |

Constant across the series: a steady bed (median movement 1.4-5.4 LU inside a bed group), centroid under 500 Hz, bass above mid by 5-20 dB. Not constant: stereo width and brightness. The Ep 1 beds are not reused in any later recording (RX§2 [C rec], with a working positive control).

![Long-term spectra by location](figures/fig_14_ltas_by_location.png)

## A§7 Foley and footsteps

### A§7.1 Ep 1 footstep system

| Item | Value | Label | Evidence |
|---|---|---|---|
| Trigger | head-bob phase driven by measured speed; **two steps per bob cycle**; no stride counter; steps stop the frame the body stops | [C] | K§2, KS§2.1 |
| Interval | walk **0.74 s** (ideal 0.725), sprint **0.60 / 0.62 s** alternating, crouch **1.24 s** | [C] | KS§2.3 |
| Interval in recordings | clusters at 0.62 s and 0.75-0.77 s in Ep 1; the same two clusters in Ep 2-4 | [C rec] | R§1, R§4 |
| Surface detection | ray down from the capsule centre; the collider's PhysicMaterial is looked up in per-surface lists | [C] | KS§2.1 |
| Surfaces that sound | wood (5 clips) and carpet (5 clips). Grass and concrete sets exist but nothing maps to them; an unmapped floor gives **no step sound** | [C] | KS§2.2, KS§2.4 |
| Selection | uniform random over the set, repeats allowed | [C] | KS§2.1 |
| Pitch / level variation | none in code; every matched step in the longplay sits at pitch 1.00, gain SD 0.13-0.24 dB inside one state | [C] | KS§2.1, R§1 |
| Playback | `PlayOneShot` on the player's 2D source | [C] | KS§2.2 |
| Gain | 0.9 in the evening scene, 0.272 in the night scene: **−10.4 dB** (recording: −10.37 / −10.41 dB) | [C] | KS§2.2, R§1 |
| Level against the bed (evening, loud state) | median K-weighted level of the wood set −4.4 LU from files; about −7.3 LU as heard after the mono-2D offset | [C] files; [C rec] offset | `clip_as_built.csv`, R§1, S§5.5 |
| Level spread inside the wood set | 10.6 LU (K-weighted level), 10.4 LU (momentary max): two of the five clips are much louder | [C] | F§11 |
| Sprint | same clips, same gain, shorter interval | [C] | KS§2.1 |
| Extra steps | losing and regaining ground contact (stairs) fires additional steps | [L] | KS§2.1 |

![Footstep timing from the code](figures/fig_07_footstep_timing.png)

![Footstep cadence in the recordings](figures/fig_15_footstep_cadence.png)

### A§7.2 Other foley in Ep 1

| Item | Value | Label | Evidence |
|---|---|---|---|
| Doors, drawers, appliances, switches | 3D one-shots on the object, volume mostly 1.0, min 1 m | [C] | F§10, KS§3 |
| Per-frame restart defects | a floor creak and the evening stare sting call `Play()` every frame while their condition holds | [C] | KS§2.5, KS§5.5 |
| Player body sounds | non-verbal vocalisations 2D at 0.2 (0.7 for the scared one), eating loop 0.12 | [C] | K§5, KS§6 |
| TV | the VideoClip's own audio track on a 3D source at 0.667, blend 0.956, min 1.56 m | [C] | K§7, F§9 |
| Radio | cycles 3 clips per switch-on on a 3D source: two 8 kHz mono speech files, then a song; the first clip clicks at its 9.6 s loop point | [C] | K§7, F§12, F§13 |

### A§7.3 Footsteps in later episodes

| Ep | Finding | Label | Evidence |
|---|---|---|---|
| 2 | one Ep 1 carpet clip matched once (score 0.922 at 273.6 s) | [L] | R§5, `match_tables/match_R-E2-a.csv` |
| 3 | Ep 1 wood clips matched in two separate runs (356 s and 2365 s); grass and concrete in one run each | wood [C rec]; grass/concrete [L] | R§5, `match_R-E3-a.csv` |
| 4 | Ep 1 carpet clips 01-04 matched (8 hits); one concrete hit; wood not matched (best 0.694) | carpet [C rec]; concrete [L] | R§5, `match_R-E4-a.csv` |
| 5 | three concrete-like steps in one stretch (2794-2809 s) | [L] | `match_tables/steps_R-E5-a.csv` |
| 2-4 | same two cadence clusters as Ep 1; no pitch spread on matched steps | [C rec] | R§4 |

## A§8 Scare audio and timing

### A§8.1 The Ep 1 scares, from the code

| Event | What the code does | Timing | Label | Evidence |
|---|---|---|---|---|
| Evening stare / window events | a tonal sting (`eerie strings`, 15 s, rise 0.6 s) or a low hit (`small jumpscare`, rise 24 ms, 87.5 % below 250 Hz) over the running bed | on the look condition | [C] | KS§5.1, F§12 |
| **Exit door (big scare)** | `Stop()` on 5 sources (beds, room tone, drone); later the figure appears; `jumpScare1` + a glitch layer start together | beds stopped ≥ 3 s before; sting 0.2 s after the figure; game quits 11.2 s after the figure (11.0 s after the sting) | [C] | KS§5.2 |
| Chase | a 3D sting on the figure; 7 sources stopped (incl. glass and doorbell); if caught: glitch + heartbeat, quit after 6 s | same frame as the picture effects | [C] | KS§5.3 |
| Hide in the room | 8 s of waiting, then a glass shatter at 11 s | fixed delays | [C] | KS§5.3 |
| Doorbell | first ring 10 s after its trigger, then one every 12-23 s (integer uniform) | the only repeating scare sound | [C] | KS§5.3 |
| Ending | 8 sources stopped; ending music at 0.7; quit after 35 s | | [C] | KS§5.4 |
| Random or timed ambient stingers | none | | [C] | KS§5.7 |

### A§8.2 Levels

| Ratio to the bed | Design state (files) | As played (R-E1-a) | Label | Evidence |
|---|---|---|---|---|
| `eerie strings` | +31.8 LU (over the quiet night bed) | 26.7 LU | [C] / [C rec] | F§11, `scares.csv` |
| `small jumpscare` | +21.6 LU | 15.6 LU | [C] / [C rec] | F§11, `scares.csv` |
| `jumpScare1` (big sting) | +45.3 LU over the loud night bed (+59 over the quiet one) | 36.5 LU (limited upload) | [C] / [C rec] | F§11, R§1 |
| Doorbell | +18 … +21.6 LU at an assumed 4.7-7 m | | [L] distances | F§11 |
| Glass | +27.3 LU over the quiet bed at 10.9 m | | [L] | F§11 |
| Notification | +14.8 LU over the loud evening bed | | [C] | F§11 |

- **Big sting asset**: rise (10-90 %) 81 ms, T20 3.95 s baked tail, centroid in the 1-3 kHz range, 39 clipped runs; with the glitch layer the sum peaks at +1.54 dBFS (F§9, F§12 [C]).
- **No added reverb**: the decay of stings in the recordings divided by the decay of the clip is 0.98-1.17 (R§2, R§3 [C rec]).
- **Quiet before the hit**: 5.7 s in R-E1-a (coded ≥ 3 s), 3.9 s in Ep 3, 4.5 s in Ep 4; Ep 2 has no such gap before its `jumpScare1` (R§3 [C rec]).
- **Rate**: 3.3 / 0.3 / 0.9 / 0.8 scare events per 10 min in Ep 1-4 (R§3 [C rec]). As-played ratios: Ep 3 median 25.2 LU [20.7-30.0], Ep 4 16.3 LU [11.5-25.3] (RX§5).

![Scare close-ups](figures/fig_12_scare_closeups.png)

![Scare-to-bed ratios](figures/fig_13_scare_to_bed.png)

## A§9 Voice and narration

| Item | Value | Label | Evidence |
|---|---|---|---|
| Recorded speech in Ep 1 | **none**. Story text is subtitles and typed cards with no voice and no typing sound | [C] | K§5, KS§6 |
| Player vocalisations (Ep 1) | a few non-verbal clips; dry, close, dual-mono, no processing; noise floor −47.5 … −62.6 dBFS (a home-recording floor) | [C] | F§12 |
| Radio voice (Ep 1) | 8 kHz mono files: nothing above 4 kHz. The "radio" band-limit is **in the file**, not a filter | [C] | F§12, KS§8 |
| TV voice (Ep 1) | the audio track of the video file, 3D at 0.667 | [C] | K§7 |
| Phone (Ep 1) | texting only; opening the phone makes no sound, does not pause and does not duck anything; the notification is a 2D clip at 1.0 on the frame the panel appears | [C] | KS§8 |
| Subtitle timing (Ep 1) | driven by timers (default hold 3 s), not by audio | [C] | KS§6 |
| Ep 2 | NPC dialogue is unvoiced text boxes (speech share 0.0-0.5 % in dialogue spans); the store's "Full Audio" tick in 6 languages is not reflected in the recording | [C rec] | RX§6, conflict C8 |
| Ep 3-4 | voiced screens (videos, phone/radio); credits list voice roles | [C rec] | RX§6 |
| Narrator | none in any recording, although every store page says the stories are "narrated" (D-04): the narration is text | [C rec] | RX§6 |
| How voices were made | no first-party statement; a community claim of AI voices in Ep 4 is not supported by the credits | [S] | P§6, P-C-39 |
| Processing chain | Ep 1: none at run time. Later episodes: not measurable beyond band-limits in recordings | [C] / [S] | F§12 |

## A§10 Music

| Item | Value | Label | Evidence |
|---|---|---|---|
| Score system in Ep 1 | none: no layers, no states, no transitions | [C] | K§6 |
| Music in Ep 1 | menu drone (2D, 0.35), a song on the radio (3D, in-world), an ending track at 0.7 | [C] | F§10, KS§5.4 |
| Under gameplay | no music in any episode's walking segments | [C] Ep 1, [C rec] Ep 2-4 | RX§7 |
| Credits song | the loudest stretch of each run: +1.7 to +4.6 LU over the run's integrated level in Ep 1-4 | [C rec] | RX§7 |
| In-world music later | radio songs (Ep 2, Ep 4), a dream track (Ep 3); credited to named artists in the credits rolls | [C rec] | RX§7 |
| Composer | the wiki names a composer and a chill-hop score; the Ep 2-4 credits show no composer role. The claim is **not supported, not contradicted** (a credited handle could be an alias; the Ep 1 credits were not read) | [S] | P-C-36, RX§7, conflict C9 |
| Menu drone reuse | Ep 1 menu drone found in Ep 2 and Ep 3 menus | [C rec] | R§5 |

## A§11 Microphone mechanic

![The Ep 1 microphone path](figures/fig_06_mic_mechanic.png)

| Item | Value | Label | Evidence |
|---|---|---|---|
| Capture | `Microphone.Start` on the first listed device, looping buffer of 999 s at 44.1 kHz | [C] | M§3 |
| Device bug | the recording starts on device index 0, but the read position is polled from the default device: if they differ, the level stays at zero with no error | [C] code; effect [L] | M§7 |
| Level | once per frame: the maximum of x² over the newest 128 samples (2.9 ms). At 60 fps this inspects 17 % of the signal | [C] | M§3 |
| "dB" in the game | `20·log10(level)` of the squared value = twice the peak level in dBFS | [C] | M§4 |
| Threshold | −20 < dB < 1 in game units ⇒ **peak above −10 dBFS**; one frame is enough; no hold, no hysteresis | [C] | M§5 |
| Gate | only in the night scene, at the large ground-floor window, while crouched, with the figure on screen and inside a "blind" trigger | [C] | M§5 |
| Effect | the figure turns to stare; the low hit plays; 0.2 s later a camera shake (0.03 m for 0.2 s) and a scared vocalisation at 0.7; a Steam achievement after 5.2 s. One-shot | [C] | M§6 |
| Meter | `(dB + 70) / 70`, slewed at 1.5 units per second; the Slider object is inactive: **Ep 1 never shows a meter** | [C] | M§3 |
| Settings | none: no device choice, no sensitivity, no off switch. Recording stops on focus loss | [C] | M§7 |
| Ep 2-4 | a slim vertical level bar at the right screen edge | [C rec] | RX§8 |
| Ep 5 | indicator "at the right" per a player | [L] | P§8 |
| Ep 6 | proximity voice chat between two players, plus "player voice activity" | [C rec] / developer | RX§11, D-03 |
| Store text | "Player voice activity" on every episode; "Use microphone for enhanced experience" for Ep 1 | developer | D-01, D-02 |
| Player complaint pattern | "no sound once the episode starts" in Ep 1 threads; fits a Bluetooth headset switching to hands-free when the mic opens | [L] | P§1 |

## A§12 Loudness and mix

![The Ep 1 mix as built](figures/fig_02_mix_as_built.png)

| Item | Value | Label | Evidence |
|---|---|---|---|
| Loudest sustained layer in normal play | the loud evening bed at −36.1 LUFS; the game is very quiet between events | [C] | F§11 |
| Dynamic range designed in | from the quiet night bed (−58.6 LUFS) to the big sting near full scale: about 59 LU | [C] | F§11 |
| Whole-run LRA, R-E1-a | 21 LU | [C rec] | R§0 |
| LRA of walking segments, R-E1-a | 1.4-6.6 LU in 8 of 10 evening segments | [C rec] | `measurements.csv` |
| Recording chain offset, R-E1-a | recording = files + 8.3 dB for 2D stereo material | [C rec] | R§1 |
| File arithmetic check | bed steps +12.12 / +14.08 dB (files 12.0 / 14.0), night − evening steps −10.37 / −10.41 dB (files −10.4), pre-cut 5.7 s (code ≥ 3 s) | [C] | R§1, `ep1_file_check.csv` |
| Uploader limiting | R-E1-a and R-E2-a: brick wall at −10 dBFS; loud events are flattened | [C rec] | R§0 |
| Clipping in the game itself | exit-door sum +1.54 dBFS: the game clips its own output on the big scare | [C] | F§9 |
| Loudness normalisation of assets | none (clip levels span 46 LU) | [C] | F§5 |

![Ep 1 longplay loudness over time](figures/fig_10_ep1_loudness.png)

*Amber lines: the bed steps at about 115.5 s and 233 s. The marks at 69 s and 98 s of earlier versions were not bed steps (conflict C1).*

![File arithmetic against the recording](figures/fig_16_ep1_file_arithmetic.png)

![Loudness over time, Ep 2-4 longplays](figures/fig_11_longplay_loudness.png)

## A§13 Per-episode comparison

| Topic | Ep 1 | Ep 2 | Ep 3 | Ep 4 | Ep 5 | Ep 6 |
|---|---|---|---|---|---|---|
| Evidence | files, code, 2 recordings | 2 recordings | 2 recordings | 2 recordings | 2 commentary videos | 22 min of clips |
| Bed centroid | 206 Hz | 74-114 Hz | 133-139 Hz | 405-457 Hz | 178 Hz [S] | 286 Hz |
| Scares per 10 min | 3.3 | 0.3 | 0.9 | 0.8 | not measurable | not measurable |
| Sting over bed, as played | 15.6-36.5 LU | one event | median 25.2 LU | median 16.3 LU | | |
| Quiet before the big sting | 5.7 s | none | 3.9 s | 4.5 s | | |
| `jumpScare1` reused | yes (source) | yes (0.967) | yes | yes | not found | not found |
| Notification reused | source | yes | yes | [L] | [L] | [L] |
| Menu hover / click reused | source | yes | yes | yes | | |
| Menu drone reused | source | yes | yes | no | | |
| Ep 1 step clips | wood, carpet | carpet once [L] | wood [C rec] | carpet [C rec] | concrete [L] | |
| Speech | none | unvoiced text | voiced screens | voiced screens | commentary hides it | player voice chat |
| Mic meter on screen | no | yes | yes | yes | [L] | chat UI |
| Audio settings | none (code) | none seen in the menu | players report none [L] | players report none [L] | | |

Labels: Ep 1 column [C]; Ep 2-4 [C rec] unless marked; Ep 5-6 [L] or [S] unless marked (RX§1-RX§12). The `jumpScare1` reuse is a series-level [C rec]: one event per episode in three independent recordings (scores 0.94-0.97), not two events inside one episode (X-28).

![Clip reuse across episodes](figures/fig_17_reuse_matrix.png)

**Evolution.** The method stays; the material changes. Each later episode has its own beds, brighter from Ep 4. Scares get rarer as episodes get longer. Voice arrives in steps (text → voiced screens → player voice chat). The mic meter becomes visible. Nothing in the recordings shows added run-time processing in Ep 2-4: tails still equal clip tails where an Ep 1 clip is reused (RX§12).

---

## A§14 Recreation guide for this project

This section is the condensed, implementable form of `evidence/analysis/recreation_spec.md` (S). Where a line is tagged **[Ep1]** it copies a confirmed Ep 1 value; **[ours]** marks a decision of this project with its reason. Phase B implements from S; if S and this section differ, S§ wins until the next report revision.

### A§14.1 Principles

1. Copy the method (quiet low bed, hard cuts before the big hit, dry fixed one-shots, no run-time effects), not the assets (rule 5) and not the defects (clipping, loop gaps, silent floors, dual-mono files, per-frame restarts).
2. One absolute anchor, everything else relative: **AR-E-walk integrated loudness −30.0 ± 1.5 LUFS** = Ep 1 as built + **G = 5 dB**; evening loud bed R_E = −31.1 LUFS, night loud bed R_N = −39.6 LUFS (S§0) [ours: Ep 1's own level is very low for a modern title; the offset keeps every ratio].
3. Package `Assets/FtfAudio/` (Runtime, Editor, Mixer, Profiles); FtfAudio may reference FtfLook, never the other way round, and never `Assets/LookLab/` (rule 8). Demo wiring lives in the Look Lab assembler (S§1, S§10).
4. Everything is generated by code (builder + assembler), as in phase 1.

### A§14.2 Mixer layout (S§2)

```
Master
├─ Ambience   → Beds, Positional
├─ Foley      → Footsteps, Props
├─ Voice      → Narration, Diegetic, Body
├─ Stingers   → Stings2D, Located3D
├─ UI
└─ Music      → MenuMusic, Score
```

- **No effect on any group** [Ep1]: no reverb, EQ, compressor, duck or send. No master limiter [ours]: the cause of Ep 1's overs (clipped assets, summed stings) is removed instead; every render must stay ≤ −1.0 dBTP.
- Parents carry the exposed volumes (`MasterVol`, `AmbienceVol`, ...) for a later options menu and for stem renders; leaves are driven by snapshots [ours].
- Snapshots reproduce Ep 1's hard cuts only: `Play`; `PreScare` (Beds, Positional, Located3D to −80 dB in **0.02 s**); `Death` (as PreScare plus Footsteps); `Menu` (all but MenuMusic and UI, 0 s). No snapshot for screen fades or rig switches [Ep1].
- If the mixer cannot be built by code in Unity 6000.3 (internal API), the fallback `FtfAudioBus` implements the same names as volume multipliers (S§2.3).

### A§14.3 AudioSource presets (S§3)

| Preset | Use | Blend | Rolloff | Min (m) | Doppler | Priority |
|---|---|---|---|---|---|---|
| `Bed2D` | beds, menu and ending music | 0 | | | 0 | 32 |
| `Underscore` | night opening drone | 0.29 | Linear | 12 | 0 | 32 |
| `Body2D` | footsteps, player sounds | 0 | | | 0 | 64 |
| `Sting2D` | 2D stings, death layers | 0 | | | 0 | 16 |
| `UI2D` | notification, menu, phone UI | 0 | | | 0 | 48 |
| `Narration2D` | narration, phone voice | 0 | | | 0 | 24 |
| `Prop3D` | appliances, doors, alarm | 1 | Log | 1.0 | 0 | 128 |
| `RoomHum3D` | room hum | 1 | Log | 1.2 | 0 | 64 |
| `Diegetic3D` | radio / TV | 0.95 | Log | 1.5 | 0 | 64 |
| `Located3D` | glass, knock, doorbell | 1 | Log | 2.5 | 0 (1 if moving) | 24 |
| `Vehicle3D` | cars | 1 | Log | 7.0 | 1 | 160 |

All: pitch 1, spread 0, max 500 m, no spatializer, 3D clips mono. Blend, rolloff and min distances are [Ep1]; Doppler 0 on static sources and the priorities are [ours] (Ep 1: Doppler 1 and priority 128 everywhere).

### A§14.4 Ambience layering in the Look Lab (S§4)

| Layer | Evening | Night | Notes |
|---|---|---|---|
| 2D bed, loud zone (living room, hall) | −31.1 LUFS short-term p50 | −39.6 | seamless stereo loop ≥ 120 s |
| 2D bed, quiet zone (bedroom) | −12.0 dB | −14.0 dB | [Ep1] steps; **ramp 0.75 s** linear in dB [ours; Ep 1 is instant] |
| Bed start | 3 s fade-in at load | starts at t = 5.5 s [Ep1], 3 s fade-in | |
| Night opening drone | | once at t = 0, 60-90 s, R_N + 1, own 15-20 s fade-out | `Underscore` |
| Room hum at (1.0, 0.9, 5.0) | R_E − 6.0 at min distance | 5.1 dB lower | mono loop ≥ 60 s |
| Cars on the street | 2 spawners, 10-60 s, 4-15 m/s | none | steady mono loop, Doppler does the pass-by |
| Wind, insects, clock tick | not added | not added | [Ep1] |

At most 5 sources in normal play. Zones test the listener position, so a switch to the Bed rig gives the quiet level under the black. Loop rules: `loop_seam` seamless, no silence run above 50 ms, no fades at the ends (S§4.5).

### A§14.5 Footstep system (S§5)

- `FtfHeadBob` gets a `Stepped` event raised at phase k + 0.75 of each vertical bob cycle; the bob maths is untouched and must stay bit-identical (golden test). Intervals follow our bob law: walk 0.725 s, sprint 0.599 s (Ep 1: 0.74 / 0.615 s coded; conflict C12).
- `FtfFootsteps`: ray down, first hit whose PhysicMaterial is in `FtfSurfaceMap` [Ep1 method]; no mapped hit → Wood, never silent [ours]. Rugs get trigger boxes with the carpet material.
- Clip sets: wood and carpet, at least 5 each, 8 preferred; level-matched within 3 LU.
- Selection: uniform random without immediate repeat, pitch 0.97-1.03, gain ±1 dB [ours]; switch `ep1Exact` restores Ep 1 behaviour (repeats, no jitter) for A/B.
- Levels on the render: evening step median **R_E − 7 ± 2 LU**; night gain **−10.4 dB** [Ep1]. The evening value was corrected in T22 (L-01, conflict C13).

### A§14.6 Stinger timing (S§6)

| Event (debug key) | Rule | Level |
|---|---|---|
| Big sting (K) | `PreScare` snapshot now, sting **4.5 s** later (Ep 1 coded ≥ 3 s; measured 5.7 / 3.9 / 4.5 s); in a real scene the picture leads by 0.2 s | momentary max −8 ± 1 LUFS; R_N + 28-34 LU |
| Soft sting (Y) | over the running bed, no cut | evening R_E + 13 ± 3; night low hit R_N + 22 ± 3, rise ≤ 30 ms |
| Located 3D event (U) | at an emitter outside the hall window | night +22 ± 3 LU, evening +12 ± 3 |
| Death stack (X) | `Death` snapshot + glitch + heartbeat on the frame of the picture stack | −9 ± 2 LUFS |
| Notification (F4) | starts on the frame the panel appears | R_E + 15 ± 2 |
| Title card, texting window | no sound | |
| Rig switch, screen fade | no audio change | |

Sting assets: rise 4-80 ms, baked tail T20 3-5 s, ≤ −1 dBTP, no clipping. No timer-driven stingers. Never restart a playing sound every frame.

### A§14.7 Microphone system (S§8)

- Keep the Ep 1 maths: peak of the inspected samples, trigger **peak > −10 dBFS**, one frame, one-shot per armed event; meter `clamp01(1 + peak_dBFS / 35)` with slew 1.5 per second.
- Fix the Ep 1 problems [ours]: one device name for start, position and stop; scan all new samples each frame (ring wrap handled); 1 s buffer; no allocation per frame; state `Unavailable` without exceptions when there is no mic; open the mic only when needed; sensitivity offset; `Inject(peakDbfs)` for tests.
- UI: `FtfLevelMeter`, a slim vertical overlay bar at the right edge with a tick at the trigger level, hidden by default.

### A§14.8 Voice chain (S§7)

| | Narration / NPC | Phone / radio voice | Player sounds |
|---|---|---|---|
| Source | ElevenLabs placeholder (creator plan, H8), our own wording | ElevenLabs or self-recorded | self-recorded or ElevenLabs |
| Processing, baked offline | trim, 80 Hz high-pass; no reverb, no compression | down-sample through 8 kHz + 300-3400 Hz band-pass (baked, as Ep 1) | none |
| Asset level | −23 ± 1 LUFS, ≤ −3 dBTP | −23 ± 1 LUFS | K-weighted −20 ± 2 |
| Render level | R_E + 8 ± 2 LU | by 3D preset | R_E + 3 ± 3 |
| Noise floor | ≤ −70 dBFS | ≤ −60 dBFS | ≤ −70 dBFS |

No ducking under speech [Ep1]. Subtitles appear on the clip's first frame.

### A§14.9 Import settings (S§9)

AudioManager: Unity defaults as Ep 1, except system sample rate 48000 [ours, for repeatable renders].

| Category | Channels | Load type | Compression |
|---|---|---|---|
| Beds, music (> 30 s) | stereo | Streaming | Vorbis 0.80 |
| 3D loops (hum, car) | mono | Compressed In Memory | Vorbis 0.70 |
| Footsteps, short props | mono | Decompress On Load | PCM |
| Props 1-10 s, located events | mono | Decompress On Load | Vorbis 0.80 |
| 2D stings | stereo or mono | Decompress On Load | Vorbis 0.90 |
| Voice | mono | Decompress On Load / Compressed In Memory | Vorbis 0.80 |

All 48 kHz. Dual-mono stereo files are rejected (correlation > 0.98).

### A§14.10 Free sounds (S§13, `evidence/analysis/free_sound_candidates.csv`)

- 24 needs (N01-N24) with duration, channels, loop and spectral requirements. Allowed: CC0 (preferred), CC-BY with credit, self-recorded; no NC, ND or Sampling+. Excluded: every source recognised in Ep 1 (F§15) and anything resembling the game's own notification, menu or sting sounds (rule 5).
- 79 candidate rows: Freesound 62 (+4 packs), ElevenLabs 6-7, Kenney 2, self-record 2, one rejected bundle. Verdicts: 4 use, 60 maybe, 15 reject.
- **The Freesound login problem.** Freesound serves original files only to a logged-in account. No account exists in the container, so **nothing was downloaded**: the candidates' spectra, loop seams and levels are unmeasured, and 23 licences are known only from search snippets. In Phase B either the human downloads the chosen files (HUMAN_TODO) or a Freesound API token is provided; each file is then measured against its need and logged in CREDITS.md with the licence read on the sound's own page.
- **ElevenLabs** (creator plan confirmed, H8) fills what free libraries do not: narration and NPC placeholders (N22, N24), one-off stings and glitch layers, and the gaps N03 (night opening drone) and N19 (window knock). N21 (menu music) has no candidate. Generated files are logged in CREDITS.md with tool, date and plan; they must not imitate Fears to Fathom sounds.

### A§14.11 What not to add (S§15)

Reverb zones or run-time reverb, spatializer or HRTF, occlusion, ducking or sidechain, run-time EQ or filters, audio on screen fades or rig switches, typing sounds, random or timer-driven stingers, constant tape noise or VHS tracking sound, a score under walking, pause or duck on the phone. Also none of Ep 1's defects.

---

## A§15 Acceptance targets for Phase B

### A§15.1 How they are measured

Offline renders of fixed scenarios (48 kHz float stereo WAV plus an event-log CSV) from the built Linux player, with stems by muting categories (S§11.1, render set AR-* in S§11.2). **Step 0** gates everything: a −20 dBFS 1 kHz tone must render at −20.0 ± 0.1 dBFS. All metrics come from `docs/fears-to-fathom-audio/tools/audiometrics.py`. Targets checked from the event log alone are marked "event log".

### A§15.2 Targets

| ID | What | Target ± tolerance | `audiometrics` function |
|---|---|---|---|
| A-ANCH | Evening walk, whole mix | −30.0 ± 1.5 LUFS | `integrated_loudness` |
| A-BED-E / A-BED-N | Loud beds (Ambience stem) | −31.1 ± 1.0 / −39.6 ± 1.0 LUFS (p50) | `short_term` |
| A-QUIET | Quiet beds | −43.1 / −53.6 ± 1.0 LUFS | `short_term` |
| A-STEP-BED | Bed level step | +12.0 ± 0.3 dB evening, +14.0 ± 0.3 dB night | `short_term` |
| A-RAMP | Bed ramp, 10-90 % | 0.6-0.9 s | `momentary` |
| A-DRONE | Night opening | drone p50 R_N + 1 ± 2; p95 − p50 5-9 LU; bed onset 5.5 ± 0.1 s | `short_term`, `detect_onsets` |
| A-HUM | Room hum at the walk start | R_E − 17.5 ± 2 LU | `short_term` |
| A-FEET-E | Evening step level, median | R_E − 7 ± 2 LU | `k_weighted_level` |
| A-FEET-N | Night − evening steps | −10.4 ± 0.3 dB | `k_weighted_level` |
| A-FEET-SET | Spread inside a clip set | ≤ 3 LU | `k_weighted_level` |
| A-CARPET | Carpet vs wood median | 0 ± 2 LU | `k_weighted_level` |
| A-INT | Step interval | walk 0.725 ± 0.02 s, sprint 0.599 ± 0.02 s, SD ≤ 0.03 s | `detect_onsets`, `footstep_stats` |
| A-2PC | Steps per lateral bob cycle | exactly 2 | event log |
| A-STILL | Standing or flying | 0 onsets | `detect_onsets` |
| A-REP | Immediate repeats | 0 | event log |
| A-UNIQ | Clips per surface | ≥ 5, all played in 60 steps | event log; `estimate_unique_samples` on the stem |
| A-JIT | Jitter range | pitch 0.97-1.03, gain ±1.0 dB; `ep1Exact`: none | event log; `match_pitch` |
| A-SURF | Right surface | 100 % | event log |
| A-PRE | Quiet before the big sting | 4.5 ± 0.1 s; pre-dip ≤ −20 LU | `momentary`, `scare_to_bed` |
| A-K | Big sting | 28-34 LU over the night bed (20-26 evening); max −8 ± 1 LUFS | `scare_to_bed` |
| A-Y | Soft sting | R_E + 13 ± 3 (rise 0.3-1.0 s); R_N + 22 ± 3 (rise ≤ 30 ms) | `scare_to_bed`, `event_features` |
| A-U | Located event | +22 ± 3 LU night, +12 ± 3 evening | `scare_to_bed` |
| A-X | Death stack | within 1 frame of the picture; −9 ± 2 LUFS | `momentary`, event log |
| A-RISE | Big sting attack | 4-80 ms | `event_features` |
| A-TAIL | No run-time reverb | render decay / asset decay 0.8-1.2 | `decay_on_bed`, `schroeder_decay` |
| A-TP | True peak of every render | ≤ −1.0 dBTP | `true_peak_dbtp` |
| A-LRA | Dynamics | ≤ 6 LU walking; ≥ 20 LU for the key tour | `loudness_range` |
| A-NOTIF | Notification | ≤ 20 ms after the panel; +15 ± 2 LU | `scare_to_bed`, `detect_onsets` |
| A-SILENT-UI | Title card and texting add nothing | 0 onsets; bed change < 0.5 LU | `detect_onsets`, `short_term` |
| A-MENU | Menu | game stems below −70 LUFS within 1 frame; drone −23.9 ± 1 | `momentary`, `short_term` |
| A-RIG | Rig switch | bed change < 0.5 LU; listener at the new camera | `short_term`, event log |
| A-ROLL | Distance law | −6.0 ± 0.3 dB per doubling | `rms_dbfs` |
| A-PAN | Mono 2D offset | −3.0 ± 0.3 dB | `rms_dbfs` |
| A-LOOP | Loops | seamless; no silence > 50 ms; p10 ≥ p50 − 6 LU | `loop_seam`, `silence_share`, `short_term` |
| A-SPEC | Bed spectrum | ≥ 80 % below 250 Hz; presence ≤ −30 dB; centroid 120-300 Hz | `band_energies`, `spectral_centroid` |
| A-WIDTH | Bed stereo correlation | evening 0.5-0.85, night 0.3-0.6 | `stereo_metrics` |
| A-SIL | No dropouts in the quiet night bed | < 2 % | `silence_share` |
| A-STING-SPEC | Sting spectrum | centroid 1.0-3.3 kHz; ≤ 15 % below 250 Hz (low hit, heartbeat ≥ 80 %) | `spectral_centroid`, `band_energies` |
| A-T20 | Sting tails | 3-5 s | `schroeder_decay` |
| A-ASSET | Asset hygiene | ≤ −1 dBTP stings, ≤ −3 beds and voice; 0 clipped runs; 48 kHz; correlation ≤ 0.98; voice floor ≤ −70 dBFS | `true_peak_dbtp`, `clipping`, `stereo_metrics`, `noise_floor_dbfs` |
| A-VOICE | Narration | asset −23 ± 1 LUFS; render R_E + 8 ± 2; bandwidth ≥ 12 kHz; phone voice ≤ −60 dB above 4 kHz | `integrated_loudness`, `hf_cutoff_hz`, `band_energies` |
| A-MIC | Mic maths on synthetic buffers | −9 dBFS fires, −10 does not; meter 0.429 at −20 dBFS; 0 → 1 in 0.667 s; wrap handled; no device → `Unavailable` | Unity edit-mode tests (no audio file) |
| A-LOOK | Picture unchanged | all phase-1 checks pass; bob samples bit-identical | existing look checks |
| A-LIST | Listeners | exactly 1 enabled | assembler check |

Level steps that Ep 1 makes exactly (+12, +14, −10.4 dB) get ±0.3 dB because they are gains; absolute levels get ±1.0-1.5 LU because the material moves. Bases and render IDs per target: S§11.3.

### A§15.3 By ear (human only)

1. Overall loudness at −30 LUFS walking; big sting and death stack not painful at that volume.
2. Night steps at −10.4 dB under the loud night bed: intended or too quiet.
3. Footstep repetition: default against `ep1Exact`; carpet clearly different from wood.
4. Bed character: low, steady, not musical; loop not noticeable over 5 minutes.
5. Bed ramp 0.75 s against Ep 1's instant switch.
6. Evening soft sting at +13 LU against Ep 1's +3.6 LU.
7. Pre-dip of 4.5 s: tension, or "something broke".
8. Sting tails natural; nothing resembles Fears to Fathom's own sounds (rule 5).
9. Cars: approach and Doppler; no glitch at rig switches.
10. Alarm fade-in shape.
11. Listener jump at a rig switch under black.
12. Placeholder voices: natural, close, dry; phone band-limit convincing.
13. Microphone with a real device: speech does not trigger, a raised voice does; keyboard clicks; Bluetooth headset behaviour.
14. Windows player audio (with H5).

---

## A§16 Sources, files, tools

### A§16.1 Evidence keys

| Key | File | Contents |
|---|---|---|
| F§1-8 | `evidence/files/findings_files.md` | build, settings, catalogue of clips, sources, listeners, scenes |
| F§9-16 | `evidence/files/findings_assets.md` | geometry, as-built levels, spectra, loops, import, origin hints, recommendations |
| K§1-9 | `evidence/code/findings_code.md` | audio code overview |
| KS§1-9 | `evidence/code/scripts_analysis.md` | script-by-script analysis: steps, ambience, scares, UI |
| M§1-9 | `evidence/code/mic_system.md` | microphone system |
| R§0-5 | `evidence/recordings/findings_recordings.md` | recordings: Ep 1 check, beds, scares, steps, reuse |
| RX§1-15 | `evidence/recordings/episode_comparison.md` | per-episode comparison |
| P, P-C, D | `evidence/public/` | findings, claims with credibility, developer statements, links, blocked sites |
| S§0-15 | `evidence/analysis/recreation_spec.md` | recreation spec and Phase B targets |
| X-01..48 | `evidence/analysis/crosscheck.md`, `crosscheck_resolution.md` | cross-check conflicts and the calls |
| H | (none) | human loopback recording, `tools/human/record_ep1.md` (H9, open) |

Data tables: `evidence/files/*.csv` (clips, sources, listeners, measurements, as-built levels), `evidence/recordings/*.csv` (segments, events, measurements, scares, footsteps, reuse, comparison), `evidence/recordings/match_tables/` (per-recording clip matches: times, scores and clip names only), `evidence/analysis/free_sound_candidates.csv`, `figures/figures_index.csv`.

### A§16.2 Recordings

| ID | Ep | Source | Length | Quality | Use |
|---|---|---|---|---|---|
| R-E1-a | 1 | archive.org longplay | 9 min 9 s | AAC 192 kbps; limited at −10 dBFS | primary |
| R-E1-b | 1 | archive.org re-upload | 24 min 43 s | 128 kbps, commentary | quiet segments |
| R-E2-a, R-E3-a, R-E4-a | 2-4 | archive.org longplays | 34 / 42 / 62 min | AAC 191-193 kbps (R-E2-a limited) | primary |
| R-E2-b, R-E3-b, R-E4-b | 2-4 | archive.org re-uploads | 68 / 96 / 113 min | 128 kbps, commentary | second take |
| R-E5-a, R-E5-b | 5 | archive.org re-uploads | 76 / 142 min | 128 kbps, commentary | gaps between speech |
| R-E6-a1..a5 | 6 | archive.org raw clips | 21 min 48 s | 192 kbps, clipped at 0 dBFS | only Ep 6 source |

Item names, hashes and fetch results: `evidence/recordings/sources.md`. YouTube was not fetched.

### A§16.3 What stays local and why

`/home/user/ftf_audio_work` (not in the repository, CLAUDE.md rule 5 and the research plan): the Ep 1 build and its unpacked assets, the 91 extracted clips, the decompiled scripts, all downloaded recordings and their decoded WAVs, cut segments, the Python environment. The repository holds only our own measurements, tables, figures drawn from measurements, paraphrased findings and code snippets of at most 15 lines. No evidence file contains audio or dialogue text.

### A§16.4 Tools

| Tool | Purpose |
|---|---|
| `tools/audiometrics.py` (+ `test_audiometrics.py`, 33 tests) | all measurements; functions: `integrated_loudness`, `momentary`, `short_term`, `loudness_range`, `k_weighted_level`, `true_peak_dbtp`, `sample_peak_dbfs`, `rms_dbfs`, `crest_factor_db`, `noise_floor_dbfs`, `clipping`, `band_energies`, `spectral_centroid`, `spectral_rolloff`, `hf_cutoff_hz`, `ltas`, `third_octave_levels`, `stereo_metrics`, `silence_share`, `loop_seam`, `detect_onsets`, `event_features`, `footstep_stats`, `match_pitch`, `estimate_unique_samples`, `scare_to_bed`, `events_per_10min`, `schroeder_decay`, `decay_on_bed`, `measure`, `loudness_stream` |
| `tools/files/` | catalogue and measure the Ep 1 clips and sources |
| `tools/code/` | script field dumps, step timing |
| `tools/recordings/` | fetch, segment, match, measure, compare |
| `tools/human/record_ep1.md`, `.ps1` | instructions for the optional human loopback recording (H9) |
| `evidence/analysis/fig_NN_*.py` | one script per figure |

### A§16.5 Conflicts between sources and the call made on each

| # | Conflict | Sources | Call | Why |
|---|---|---|---|---|
| C1 | When the evening bed steps in R-E1-a: figure 10 marked 69 s and 98 s; the segment notes said 118 / 228 s; the cross-check 114-116 / 231-233 s | fig 10, T16 notes, X-01, X-02 | **about 115-116 s up, 232-234 s down**; 69 s and 98 s are not bed steps | gain tracking of the matched bed clip against the recording (Lead, T22): up at 115.9 s, down at 233.5 s; figure regenerated |
| C2 | Per-class level offsets in the first segment notes against one chain offset | T16 notes, R§0-R§1, X-05, X-06, X-27 | one chain offset (+8.3 dB) plus the uploader's limiter at −10 dBFS [C rec] plus −2.95 dB for mono clips on 2D sources ([C rec]; cause [L]) | explains all classes with two mechanisms; the limiter is visible as a flat ceiling in two recordings |
| C3 | "File arithmetic" for scare ratios gave two sets of numbers (+31.8 / +21.6 / +45.3 against 26.7 / 15.6 / 36.5) | F§11, `scares.csv`, X-03 | both kept under two names: **design state** and **as played** | different bed state under the event; neither is wrong |
| C4 | Share of bed energy below 250 Hz: 82 %, 85 %, 87 % | F§12, fig 5, S, RX, X-10..12 | **86-88 %** for the two gameplay beds (86.4, 87.8); 82 % is the mean of four looping beds | per-clip values recomputed from `clip_measurements.csv` |
| C5 | Bed volume 0.058 in the scene file against 0.05 / 0.2 in code | `sources.csv`, KS§4.2, X-14 | run-time values win; 0.058 is kept as "serialized" | conflict rule: code that sets a value at run time beats the serialized value |
| C6 | Two files were both cited as "K§" | F, P, S, X-04 | `K§` = `findings_code.md`, `KS§` = `scripts_analysis.md`, applied in every file | one pointer, one target |
| C7 | Footstep clip reuse in later episodes was labelled [C rec] throughout | R§5, RX§4, S§5.3, X-07..09 | per episode and surface: Ep 3 wood and Ep 4 carpet [C rec]; every single-hit or single-run case [L] | [C rec] needs two segments; match tables copied to `match_tables/` |
| C8 | Ep 2 "Full Audio" in six languages on the store against unvoiced dialogue in the recording | D-06, RX§6, X-30 | Ep 2 NPC dialogue is unvoiced [C rec]; dubbing is "not checkable" | public recording > developer statement; what the store tick covers is unknown |
| C9 | Composer: named on the wiki, no composer role in the Ep 2-4 credits | P-C-36, RX§7, X-31 | **not supported, not contradicted**; stays [S] | a negative in three credits rolls; a credited handle may be an alias; Ep 1 credits not read |
| C10 | Counts that differed between files: sources with min 1.0 m (70 / 71), clips at 0 dBFS (7 / 11), clip references (85 / 87), clip level range | F§5, F§6, F§8, `scenes.md`, S, X-13, X-15..17 | 70 of 85; 7 at exactly 0.0 dBFS (11 within 0.1 dB); 87 = 53 + 13 + 18 + 3; −48.6 … −2.7 LUFS | recounted from the CSVs |
| C11 | Steps "−41.7 LUFS" in the spec could not be reproduced; "−4" against "−4.4" relative to the bed | S§0, S§5.5, X-18 | −41.6 = energy of the step set averaged over the 0.74 s cycle; −4.4 LU is the median K-level of single steps | two different, both valid quantities; now named |
| C12 | Spec step intervals 0.725 / 0.599 s tagged as Ep 1 values | S§5.1, S§11.3, KS§2.3, X-21 | tagged [ours] (our bob law); Ep 1 is 0.74 / 0.615 s coded, 0.75 / 0.62 s recorded | the visual report fixes the bob frequencies; audio follows the picture |
| C13 | Spec evening step target R_E − 4 LU left out the mono-2D offset that its own anchor included (found by the Lead, L-01) | S§0, S§5.5, R§1 | **R_E − 7 ± 2 LU**, measured with `k_weighted_level` per step | −4.4 (files) − 2.95 (recording) = −7.3 as heard |
| C14 | Basis tags in the spec presets and targets claimed [Ep1 C] for values that are ours (Doppler 0, priorities, located-event levels) | S§3, S§6.1, S§11.3, X-19, X-20, X-24..26, X-46 | split tags: geometry [Ep1 C]; Doppler, priority and several levels [ours] or [L] | Ep 1 has Doppler 1 and priority 128 on all 85 sources |
| C15 | Public claims against measurements: quit delay after the big scare (11 s / 11.2 s), `jumpScare1` score in Ep 2, Ep 3 median ratio, P-C-09 date | credibility.md, R, RX, X-29, X-35, X-37, X-45 | 11.2 s after the figure (11.0 s after the sting); 0.967; 25.2 LU; "about one month after release" | code and recomputed tables |
| C16 | Ep 2 radio artist: two players name different songs | P052, RX§15 | the in-game credits support the first; second artist not checked | credits frame |
| C17 | Ep 3 "copyright-free music" splash, known second-hand only | P-C-32, RX§15 | unresolved [S] | not in the recording, which starts at the menu |
| C18 | Ep 4 video voice "AI" per community against credited voice roles | P-C-39, RX§15 | a credited voice role exists [C rec]; an earlier synthetic version is not shown [S] | credits frames |

Every cross-check row X-01..X-48 with the file changed: `evidence/analysis/crosscheck_resolution.md`.

### A§16.6 Open items

- Human loopback recording of Ep 1 (H9, optional): would confirm absolute levels of loud events, which the limited upload cannot.
- Ep 1 credits roll not read (C9). Ep 5 has no clip-match table, only a step table.
- `footsteps.csv` segment labels were corrected by lookup, not by a full re-run of `measure_footsteps.py` (X-44).
- R-E1-b night bed reads 2.1 dB above the file arithmetic; unexplained.
- Which side of each `audioControl` strip is the quiet one is [L].
- Free-sound candidates are not downloaded or measured (A§14.10).
- Crouch interval (Ep 1 1.24 s; our bob law 1.45 s) is open until a crouch exists.
- Engine checks for Phase B step 0: audio rendering without a device, the internal mixer API, pan law and rolloff in Unity 6 (S§14 R1-R5).

---

## A§17 Review log

### Reviewer A (evidence) — issues and the Lead's answer

| # | Sev. | Issue | Resolution |
|---|---|---|---|
| | | | |

### Reviewer B (technical, recreation) — issues and the Lead's answer

| # | Sev. | Issue | Resolution |
|---|---|---|---|
| | | | |
