# Fears to Fathom: the sound, measured (audio report)

**Signed off by the Lead (FABLE) on 2026-12-06; source of truth for audio, cited as A§n.** Version 2: draft v1 (T22) plus the answers to Reviewer A (33 issues), the helper and Reviewer B (23 issues); every issue and what it changed is in A§17, the criteria of the sign-off in A§17.5, what stays open in A§17.6.

Cite this report as **A§n** (the visual report is **§n**).

> **The sound in 5 lines**
> 1. **A quiet, low, steady bed carries every scene.** Bed centroid below 500 Hz in every episode; in Ep 1, 86-88 % of the bed energy lies below 250 Hz and the beds sit at about −36 LUFS (evening) and −45 LUFS (night) as built in their loud state, 12-14 dB lower in the quiet one.
> 2. **Scares are scarce, late and far above the bed.** 0.3-0.9 stings per 10 minutes in Ep 2-4 (3.3 per 10 min of the short Ep 1 recording), about 11-30 LU over the bed where the recording is not limited (Ep 3-4, medians 16-25 LU), and the beds are stopped 3.9-5.7 s before the big hit.
> 3. **Everything is dry, fixed and reused.** One-shots play at pitch 1.00 with their own baked tails. Ep 1 has no mixer, no reverb, no filter, no ducking and no randomisation of pitch or level; the same big sting and notification return in later episodes, and so does the menu hover sound (Ep 3-4).
> 4. **No voiced narration, dialogue or player speech in Ep 1, and no score.** The story is on-screen text; music is in the world (radio), in the menu and at the end, and the night opens with a once-only drone. Whether the Ep 1 radio and TV tracks carry speech was not checked. Voiced video screens appear in Ep 4 (likely already in Ep 3).
> 5. **The microphone is a "being noticed" input.** In Ep 1 one gated moment fires once when the mic peak exceeds −10 dBFS; a level bar is on screen from Ep 2; Ep 6 adds proximity voice chat.

## About this copy

- This is the audio counterpart of `docs/fears-to-fathom-visuals/README.md`. It has the same structure and the same labelling.
- Nothing from the game is in this repository (CLAUDE.md rule 5): no audio, no code beyond snippets of at most 15 lines in the evidence files, no dialogue text. Game files, extracted clips and downloaded recordings stay in `/home/user/ftf_audio_work` on the analysis machine (A§16.3).
- **Nobody listened.** No agent can hear, and no human loopback recording exists yet (HUMAN_TODO H9, optional). Every statement about sound is a measurement, a file fact or a code fact. Words like "dark" or "dry" stand for the numbers next to them. What only an ear can decide is listed in A§15.3.

## What this report rests on

- **Ep 1 files and code (the only file truth).** The itch.io build v1.1.2 of Episode 1 (Unity 2018.4.14f1, Mono) was unpacked locally: 91 AudioClips, 85 AudioSources, 10 AudioListeners, 3 scenes, the AudioManager settings and the decompiled game scripts. Evidence keys **F**, **K**, **KS**, **M**.
- **Public recordings of Ep 1-6** from archive.org (four clean longplays for Ep 1-4, commentary takes, 21 min of raw clips for Ep 6): 11 archive.org items (15 files), segmented, matched against the Ep 1 clips and measured. Evidence keys **R**, **RX**.
- **Public sources**: store pages, patch notes, forum threads, press, wiki pages (93 links). Evidence key **P**. They carry little audio information; most audio claims found there are [L] or [S].
- **One measuring tool**: `tools/audiometrics.py` v1.0.0 (33 self-tests pass). Every loudness, spectrum, onset and decay number in this report comes from it (EBU R 128 / ITU-R BS.1770 loudness, 48 kHz analysis rate).
- **Not available**: Ep 2-6 game files (not owned; later episodes are IL2CPP builds on Steam), a human loopback recording of Ep 1 (H9), the developer's project, any statement from the developer on how the audio was made (P§6: none found).

**Labels** (research plan section 5). [C] = CONFIRMED: seen in the Ep 1 files or code, or measured here with a script in this folder against the Ep 1 files, or stated first-hand by the developer (D-nn). [C rec] = CONFIRMED from recordings only (seen in at least two segments or two recordings). [L] = LIKELY (one source, or an inference with a stated reason). [S] = SPECULATION. Conflict rule: file > code > human loopback > public recording > developer statement > other public source; code that sets a value at run time beats the serialized value.

**Evidence pointers.** `F§1-8` = `evidence/files/findings_files.md`, `F§9-16` = `evidence/files/findings_assets.md`, `K§n` = `evidence/code/findings_code.md`, `KS§n` = `evidence/code/scripts_analysis.md`, `M§n` = `evidence/code/mic_system.md`, `R§n` = `evidence/recordings/findings_recordings.md`, `RX§n` = `evidence/recordings/episode_comparison.md`, `P§n` / `P-C-nn` / `D-nn` = `evidence/public/` (findings, claims, developer statements), `S§n` = `evidence/analysis/recreation_spec.md`, `X-nn` = `evidence/analysis/crosscheck.md`.

**Episodes.** 1 Home Alone (2021-07-02), 2 Norwood Hitchhike (2022-01-06), 3 Carson House (2023-01-09), 4 Ironbark Lookout (2023-10-20), 5 Woodbury Getaway (2024-09-12), 6 Scratch Creek (2026-06-10).

**Two loudness vocabularies used throughout.**
- **As built**: clip loudness × the volume the scene or the code sets, at the listener position where stated. Computed from files, no recording involved.
- **Design state vs as played** for scare ratios: *design state* = the ratio between a sting and the bed that the code leaves under it, taken from files (F§11); *as played* = the same file arithmetic against the bed state the longplay was actually in when the event fired (`scares.csv` `file_ratio_lu`, R§1). Both are file arithmetic and both are right; they answer different questions (conflict C3). The ratio *measured* in the limited upload is lower and is given next to it where used (A§8.2).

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
- A§17 Review log, sign-off, open items for Phase B

---

## A§1 Executive summary

| # | Finding | Label | Evidence |
|---|---|---|---|
| 1 | Ep 1 uses Unity's built-in audio with every project setting at default: no middleware, no AudioMixer, no filter, no reverb zone, no spatializer. The whole mix is per-source volume. | [C] | F§1, F§2, K§8 |
| 2 | The bed is a 2D stereo drone that is very quiet and very low: −36.1 LUFS (evening) and −44.6 LUFS (night) in its loud state, 86-88 % of energy below 250 Hz. It switches between two levels (+12 dB evening, +14 dB night) as an instant step at the upstairs doors. The step is reproduced in the longplay within 0.1 dB. | [C] | F§11, F§12, KS§4.2, R§1 |
| 3 | A scare is made by subtraction first: the code stops the beds at least 3 s before the big sting (5.7 s of quiet in the longplay); the sting then lands on near-silence, 0.2 s after the figure appears. The same quiet gap is in the Ep 3 and Ep 4 recordings (3.9 and 4.5 s). | [C] Ep 1; [C rec] as a series-level statement (one event each in Ep 3 and Ep 4, two independent recordings) | KS§5.2, R§1, R§3 |
| 4 | Stings sit 11-30 LU above the bed in the unlimited Ep 3-4 recordings (medians 25.2 / 16.3 LU) [C rec]; the "15-30 LU" summary of R§3 is [L]. Ep 1 file arithmetic: 15.6-36.5 LU against the bed present in R-E1-a, design state up to +45 LU over the loud night bed [C]. Stings are scarce: 3.3 per 10 min of R-E1-a (one full run plus a partial second run, 9 min 9 s), 0.3-0.9 in Ep 2-4, clustered late [C rec]. Apart from the doorbell loop after the shatter (every 12-23 s), Ep 1 has no random or timer-driven stinger [C]. | [C] / [C rec] / [L] as marked | F§11, KS§5.3, KS§5.7, R§3, RX§5 |
| 5 | Footsteps come from the head-bob phase, two per bob cycle: 0.74 s walking, about 0.61 s sprinting, 1.24 s crouched. Five clips per surface, uniform random with repeats, no pitch or level variation, 2D. Night steps are 10.4 dB lower than evening steps. | [C] | K§2, KS§2, R§1, R§4 |
| 6 | Nothing is processed at run time: unlimited one-shots decay like their clips (recording / clip decay 1.12-1.17 for the Ep 1 glass and doorbell, 0.98 for the Ep 4 `jumpScare1`), matched clips sit at pitch 1.00, and the radio's band-limit is baked into 8 kHz files. | [C] files, [C rec] | F§12, R§2, R§3 |
| 7 | Ep 1 has no voiced narration, dialogue or player speech [C] (K§5) and no score; its radio and TV tracks were not checked for speech. Player "voice" is a handful of non-verbal sounds. Later episodes: unvoiced text boxes in Ep 2 [C rec]; voiced videos in Ep 4 [C rec]; one voiced TV video in Ep 3 and voiced radio in Ep 4 [L]. Music is in-world, in the menu or at the end. | [C] Ep 1; [C rec] / [L] as marked | K§5, KS§6, RX§6, RX§7 |
| 8 | The microphone mechanic of Ep 1 is one check: the squared peak of the newest 128 samples per frame against a fixed threshold that equals a peak above −10 dBFS, armed only in one situation (night, crouched at a window, figure on screen). It fires once. There is no setting [C]. The meter Slider is inactive and no code activates it [C]; Ep 1 therefore never shows a meter [L]. | [C]; meter never shown [L] | M§1, M§3-M§5 |
| 9 | The Ep 1 assets have measurable defects that a recreation should not copy: clipped stings (sum peak +1.54 dBFS), loop gaps (6.7 s of silence every 7.3 min in the evening bed), 30 dual-mono "stereo" files, 334 MB of PCM decoded at load, silent floor surfaces. | [C] | F§9, F§12-F§14, KS§2.4 |
| 10 | For this project: a small `Assets/FtfAudio/` package, one mixer with groups and no effects, an absolute anchor of −30 LUFS integrated while walking in the evening (Ep 1 + 5 dB), and 44 targets (45 rows in S§11.3): 37 measured with `audiometrics.py` on offline renders or assets (the tool that measured the game), 4 from the event log, 3 by Unity tests and the existing checks. | [ours] | S§0-S§11, A§14, A§15 |

## A§2 Limits of this report

| Limit | Effect | Where it shows |
|---|---|---|
| Only Ep 1 was opened | Everything about the engine side of Ep 2-6 is from recordings: levels, spectra, timing and reuse can be measured; source settings, code and mixers cannot | A§13 |
| Nobody listened | Timbre, "feel", intelligibility and annoyance are not findings here | A§15.3 |
| Recordings are lossy and processed by the uploader | R-E1-a and R-E2-a are brick-wall limited at −10 dBFS, R-E6 is clipped at 0 dBFS; absolute levels of loud events are not usable from them; relative levels of quiet material are (bed steps and step gains match the files within 0.1 dB) | R§0, R§1 |
| One clean recording per episode | [C rec] needs two segments or recordings; several per-episode statements stay [L] | A§13 |
| Ep 5 and Ep 6 are poorly covered | Ep 5 has only commentary videos (76 s of usable bed); Ep 6 has 21 min of clips | RX§14 |
| YouTube was not fetched; Reddit, Fandom, MobyGames, IMDb and some press sites were blocked | Public evidence is thinner than the link list suggests | `evidence/public/blocked.md` |
| Rolloff law and mono pan law are engine behaviour | Read from recordings and Unity's documentation, not from Unity source: the 1/d law is [L]; the −2.95 dB per-channel offset of mono clips on 2D sources is [C rec], its cause (pan law) is [L]. In LUFS a mono 2D clip reads at its 1-channel file level (A§4) | F§9, R§1 |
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
| Audio code | plain `AudioSource.Play / PlayOneShot / Stop` and `volume =` in gameplay scripts; no central audio manager or service (the game's `soundManager` class only sets the bed and two door volumes at Start), no pooling, no event system | [C] | K§1, K§8, KS§4.2 |
| Options | no volume slider, no audio settings, no pause | [C] | K§8 |
| Later episodes | "Made with Unity" on every itch page (Ep 1-5) [C] (D-08); no middleware named anywhere [C as a negative: none found in the 93 links]; Ep 6's code base was "refactored post-release" per the developer [C] (D-10). What the audio stack of Ep 2-6 is beyond "Unity" is not known | [C] as marked | D-08, D-10, P§1 |

## A§4 Mixer and signal flow (Ep 1)

![Signal flow in Ep 1](figures/fig_01_signal_flow.png)

There is no mixer. Each AudioSource goes straight to the listener; the only controls are the source's volume, its 2D/3D blend and distance rolloff.

| Item | Value | Label | Evidence |
|---|---|---|---|
| AudioSources | 85: 24 fully 2D, 57 fully 3D, 4 with a fractional blend; 35 have a clip assigned in the scene, the rest get clips from code | [C] | F§6 |
| Common values | pitch 1 on all; priority 128 on all; Doppler level 1 on all; spread 0; max distance 500 m; output group none | [C] | F§6 |
| Rolloff | Logarithmic on 84, Linear on 1 (the night drone); min distance 1.0 m on 70 of 85 (45 of the 57 fully 3D ones, 47 counting the two water bottles at blend 0.91-0.94); larger values on purpose-set sources: room tone 1.19 m (evening; 1.0 m at night), glass 2.37 m, doorbell 2.5 m, intruder 3.1 m, cars 6.6-7.7 m, night drone 11.97 m | [C] | F§6, F§9, `sources.csv` |
| Distance law | gain = min / d beyond the min distance (−6 dB per doubling) | [L] | F§9 |
| Volumes | 58 of 85 sources at 1.0; the mix is made by the few that are not: beds 0.02-0.2, night drone 0.058, room tone 0.9 / 0.5, steps 0.9 / 0.272, menu drone 0.35 | [C] | F§6, F§11 |
| 2D vs 3D rule | "in the head" = 2D (beds, steps, stings, UI, player sounds); "in the house" = 3D (appliances, doors, TV, radio, cars, doorbell, glass, the chasing figure) | [C] | F§10 |
| Occlusion | none: walls do not change any sound; the fridge room tone is heard through floors by distance alone | [C] | F§9 |
| Ducking | none. The only level change under another sound is `Stop()` on whole beds before the big scares | [C] | K§8, KS§5 |
| Fades | one in the whole game: the alarm clock, 0 → 0.75 in steps of 0.005 every 0.1 s (15 s, linear in amplitude). Every other start and stop is instant | [C] | KS§9 |
| Scene load | hard cut of all audio | [C] | KS§9 |
| Screen fades and rig switches | no audio change; beds play through the black | [C] | KS§5.6 |
| Polyphony | about 4-8 sources audible at once in normal play | [L] | F§10 |
| Mono clip on a 2D source | **per channel** it reads 2.95 dB lower (amplitude gain against the mono mean of the recording) than a stereo clip at the same volume in the longplay. In LUFS (channel power sum) a mono 2D clip therefore reads at its 1-channel file level: no offset (−2.95 + 3.01 dB; checked with `k_weighted_level`: mono = −3 dB-panned stereo; review B-01) | [C rec] number; cause (pan law) [L] | R§1, `ep1_file_check.csv` |

![Rolloff curves of the purpose-set sources](figures/fig_09_rolloff_curves.png)

*Fig 9 draws the edges of the 6.0-7.7 m group (police siren 6.0 m, cars 6.6-7.7 m); the as-built car value of 7.66 m gives −0.4 dB at 8 m (X-42).*

## A§5 Asset statistics (Ep 1)

| Item | Value | Label | Evidence |
|---|---|---|---|
| Clips | 91, total 1929.8 s (32 min), 66.96 MB in the build | [C] | F§4 |
| Compression | Vorbis 86, PCM 5 | [C] | F§4 |
| Load type | Decompress On Load 87, Compressed In Memory 4; about 334 MB of PCM after load | [C] | F§4, F§14 |
| Channels | 61 stereo, 30 mono; 30 of the 61 stereo clips are dual-mono (identical channels) | [C] | F§4, F§14 |
| Sample rates | 44.1 kHz 46 clips, 48 kHz 36, 96 kHz 5, 8 kHz 2 (the radio clips; content not checked), 32 kHz 1, 22.05 kHz 1 | [C] | F§4, F§12 |
| Clip level (K-weighted, whole clip) | −48.6 … −2.7 LUFS, median −28.2: no loudness normalisation across the set | [C] | F§5 |
| Peaks | 7 clips peak at exactly 0.0 dBFS (11 within 0.1 dB); the big sting has 39 clipped runs and a true peak of +0.37 dBTP | [C] | F§5, F§12 |
| Clip references | 87 of the 91 clips are referenced (276 reference rows): 53 in both gameplay scenes + 13 evening only + 18 night only + 3 menu only | [C] | F§8, `clip_refs.csv`, `scenes.md` |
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
| Room tone (fridge) | 3D, min 1.19 m (evening) / 1.0 m (night) | 0.9 evening / 0.5 night: −42.1 / −47.2 LUFS at min distance | steady hum (LRA 0.6 LU), heard through the house by distance | [C] | F§9, F§11 |
| Cars | 3D, min 6.6-7.7 m, Doppler 1 | at the house: not mapped | evening only; 2 spawners, each waits a uniform 10-60 s, speed 4-15 m/s | [C]; level [L] | KS§3 |
| Menu drone | 2D | 0.35: −28.9 LUFS | its own scene | [C] | F§11 |
| Outdoor wind, insects, clock tick | none in the clip catalogue | | | [C] | F§5, `clips.csv` |

- **How the bed step works.** Four thin trigger strips on the floor at the two upstairs doors call a small script (`audioControl`) that sets the bed volume to its low or high value on the next physics step: no fade (KS§4.2 [C]). Which side of the door is "quiet" is read from the strip positions and the door state: door shut = quiet [L] (F§11). The serialized bed volume in the scene file (0.058) is overridden at run time by these values (conflict C5).
- **In the longplay** the evening bed steps up at about 115-116 s and down at about 232-234 s by +12.12 / −12 dB; the night bed by +14.08 dB (R§1 [C]; conflict C1).
- **Spectrum.** `INSOMNIA` 86.4 % and `darkScene` 87.8 % of power below 250 Hz; centroids 175 / 198 Hz; presence band (4-8 kHz) about −40 dB of total. The four beds and drones (`INSOMNIA`, `darkScene`, the menu drone 94.2 %, the non-looped night drone 60.2 %) average 82 % (F§12 [C]; conflict C4).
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
| Interval in recordings | Ep 1: clusters at 0.62 s and 0.75-0.77 s (R-E1-a, n 32) [C rec]. Ep 2-6: medians of unverified onset runs 0.48 s (Ep 2), 0.93 s (Ep 3), 0.58 s (Ep 4); not comparable with Ep 1 [L at best] | [C rec] Ep 1; [L] Ep 2-6 | R§1, R§4, RX§4 |
| Surface detection | ray down from the capsule centre; the collider's PhysicMaterial is looked up in per-surface lists | [C] | KS§2.1 |
| Surfaces that sound | wood (5 clips) and carpet (5 clips). Grass and concrete sets exist but nothing maps to them; an unmapped floor gives **no step sound** | [C] | KS§2.2, KS§2.4 |
| Selection | uniform random over the set, repeats allowed | [C] | KS§2.1 |
| Pitch / level variation | none in code; every matched step in the longplay sits at pitch 1.00, gain SD 0.13-0.24 dB inside one state | [C] | KS§2.1, R§1 |
| Playback | `PlayOneShot` on the player's 2D source | [C] | KS§2.2 |
| Gain | 0.9 in the evening scene, 0.272 in the night scene: **−10.4 dB** (recording: −10.37 / −10.41 dB) | [C] | KS§2.2, R§1 |
| Level against the bed (evening, loud state) | median K-weighted level of the wood set **−4.4 LU** from files; the same in LUFS as heard, because a mono 2D clip reads at its file level (A§4). The power mean of the set is −0.5 LU: the median of five clips in two level groups is a fragile number | [C] files | `clip_as_built.csv`, R§1, S§5.5 |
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
| Radio | cycles 3 clips per switch-on on a 3D source (blend 1, min 1 m): two 8 kHz mono files (content not checked for speech), then a song; the first clip has a non-seamless loop point every 9.6 s [C] (audible click [L]) | [C] | K§7, F§12, F§13 |

### A§7.3 Footsteps in later episodes

| Ep | Finding | Label | Evidence |
|---|---|---|---|
| 2 | one Ep 1 carpet clip matched once (score 0.922 at 273.6 s) | [L] | R§5, `match_tables/match_R-E2-a.csv` |
| 3 | Ep 1 wood clips matched in two separate runs (356 s and 2365 s); grass and concrete in one run each | wood [C rec]; grass/concrete [L] | R§5, `match_R-E3-a.csv` |
| 4 | Ep 1 carpet clips 01-04 matched (8 hits); one concrete hit; wood not matched (best 0.694) | carpet [C rec]; concrete [L] | R§5, `match_R-E4-a.csv` |
| 5 | three concrete-like steps in one stretch (2794-2809 s) | [L] | `match_tables/steps_R-E5-a.csv` |
| 2-4 | matched Ep 1 steps all sit at pitch 1.00 (Ep 3 wood [C rec], Ep 4 carpet [C rec], Ep 2 one hit [L]); cadence is not comparable with Ep 1 (unverified onset runs, fig 15) | [L] | R§4, R§5, RX§4 |

## A§8 Scare audio and timing

### A§8.1 The Ep 1 scares, from the code

| Event | What the code does | Timing | Label | Evidence |
|---|---|---|---|---|
| Evening stare | a tonal sting (`eerie strings`, 15 s, rise 0.6 s) over the running bed, restarted every frame for up to 3 s while the look condition holds | on the look condition | [C] | KS§5.1, KS§5.5, F§12 |
| Night window | crouch-look: `eerie` (3.5 s, rise 57 ms) at 0.7; mic stare: a low hit (`small jumpscare`, rise 24 ms, 87.5 % below 250 Hz); both over the running bed | on the look / mic condition | [C] | KS§5.1, M§6, F§12 |
| **Exit door (big scare)** | `Stop()` on 5 sources (beds, room tone, drone); later the figure appears; `jumpScare1` + a glitch layer start together | beds stopped ≥ 3 s before; sting 0.2 s after the figure; game quits 11.2 s after the figure (11.0 s after the sting) | [C] | KS§5.2 |
| Chase | a 3D sting on the figure; 7 sources stopped (incl. glass and doorbell); if caught: glitch + heartbeat, quit after 6 s | same frame as the picture effects | [C] | KS§5.3 |
| Hide in the room | lit windows after 8 s of waiting, glass shatter 11 s later (19 s after entering) | fixed delays | [C] | KS§5.3 |
| Doorbell | first ring 10 s after its trigger, then one every 12-23 s (integer uniform) | the only repeating, timer-driven scare sound | [C] | KS§5.3 |
| Ending | 8 sources stopped; ending music at 0.7; quit after 35 s | | [C] | KS§5.4 |
| Random or timed ambient stingers | none other than the doorbell loop above | | [C] | KS§5.7 |

### A§8.2 Levels

| Ratio to the bed | Design state (files) | As played: file arithmetic against the bed present in R-E1-a (measured value in the limited upload) | Label | Evidence |
|---|---|---|---|---|
| crouch-look `eerie` (night window) | +31.8 LU over the loud night bed (+45.8 over the quiet one) | 26.7 LU in the first run, 16.8 in the second (measured 16.4 / 6.6) | clip level [C]; bed state under the event [L]; as played [C] arithmetic, one event each | F§11, `scares.csv` |
| `eerie strings` (evening stare) | +3.6 LU over the loud evening bed (+15.6 over the quiet one) | not in R-E1-a | [C] | F§11 |
| `small jumpscare` (mic stare, night window) | +21.6 LU over the loud night bed | 15.6 LU (measured 13.3) | clip level [C]; bed state [L]; as played [C] arithmetic, one event | F§11, `scares.csv` |
| `jumpScare1` (big sting) | +45.3 LU over the loud night bed (+59 over the quiet one) | 36.5 LU (measured 18.3, held down by the upload's limiter) | [C]; as played [C] arithmetic, one event | F§11, R§1, `scares.csv` |
| Doorbell | +18 … +21.6 LU at an assumed 4.7-7 m | | [L] distances | F§11 |
| Glass | +27.3 LU over the quiet bed at 10.9 m | | [L] | F§11 |
| Notification | +14.8 LU over the loud evening bed | | [C] | F§11 |

- **Big sting asset**: rise (10-90 %) 81 ms, T20 3.95 s baked tail, centroid in the 1-3 kHz range, 39 clipped runs; with the glitch layer the sum peaks at +1.54 dBFS (F§9, F§12 [C]).
- **No added reverb**: where a one-shot can be measured alone and unlimited, its decay in the recording divided by the decay of the clip is 1.12 (Ep 1 glass), 1.12 / 1.17 (Ep 1 doorbells) and 0.98 (Ep 4 `jumpScare1`) (R§2, R§3 [C rec]). The other `jumpScare1` events read 4.49 (Ep 1), 1.66 (Ep 2) and 1.81 (Ep 3): an overlaid glitch layer lengthens them [L]; they neither show nor exclude added reverb.
- **Quiet before the hit**: 5.7 s in R-E1-a (coded ≥ 3 s; `quiet_before_s` = time below bed − 20 LU), 3.9 s in Ep 3, 4.5 s in Ep 4; Ep 2 has no such gap before its `jumpScare1` (R§3; [C rec] as a series-level statement, one event per episode). In R-E1-a the beds stop at 514.55 s, 5.5 s before the onset at 520.02 s; digital silence lasts until 516.45 s, then only the player's night carpet steps sound, with digital silence between them (50 ms RMS trace, review A-22).
- **Rate**: 3.3 / 0.3 / 0.9 / 0.8 scare events per 10 min of recording in Ep 1-4 (R§3 [C rec]). The Ep 1 figure counts 3 coded stings in the 9 min 9 s of R-E1-a, which holds one full run and a partial second run; the first run alone has 2. As-played ratios: Ep 3 median 25.2 LU [20.7-30.0], Ep 4 16.3 LU [11.5-25.3] (RX§5).

![Scare close-ups](figures/fig_12_scare_closeups.png)

![Scare-to-bed ratios](figures/fig_13_scare_to_bed.png)

## A§9 Voice and narration

| Item | Value | Label | Evidence |
|---|---|---|---|
| Recorded speech in Ep 1 | **no voiced narration, dialogue or player speech** [C]. Story text is subtitles and typed cards with no voice and no typing sound. The two radio clips and the TV video tracks were not checked for speech (nobody listened, no speech detector was run on them) | [C]; radio/TV content open | K§5, KS§6, RX§6 |
| Player vocalisations (Ep 1) | a few non-verbal clips: dual-mono, full band, noise floor −47.5 … −62.6 dBFS [C]; a dry, close, unprocessed home recording [L] | [C] / [L] | F§12 |
| Radio band-limit (Ep 1) | 8 kHz mono files: nothing above 4 kHz. The "radio" band-limit is **in the file**, not a filter | [C] | F§12, KS§8 |
| TV sound (Ep 1) | the audio track of the video file, 3D at 0.667 (content not checked for speech) | [C] | K§7 |
| Phone (Ep 1) | texting only; opening the phone makes no sound, does not pause and does not duck anything; the notification is a 2D clip at 1.0 on the frame the panel appears | [C] | KS§8 |
| Subtitle timing (Ep 1) | driven by timers (default hold 3 s), not by audio | [C] | KS§6 |
| Ep 2 | NPC dialogue is unvoiced text boxes (speech share 0.0-0.5 % in dialogue spans); the store's "Full Audio" tick in 6 languages is not reflected in the recording | [C rec] | RX§6, conflict C8 |
| Ep 3 | one credited voice role (an in-game TV show); the speech flag reads 0-4 % in the TV spans | [L] | RX§6 |
| Ep 4 | voiced training/interview videos (credits plus a 35 % speech span) [C rec]; radio/phone voice [L] (speech flag 1-5 % in most spans, one at 21.7 %) | [C rec] / [L] | RX§6, RX§15 |
| Narrator | none in any recording, although every store page says the stories are "narrated" (D-04): the narration is text | [C rec] | RX§6 |
| How voices were made | no first-party statement; a community claim of AI voices in Ep 4 is not supported by the credits | [S] | P§6, P-C-39 |
| Processing chain | Ep 1: none at run time. Later episodes: not measurable beyond band-limits in recordings | [C] / [S] | F§12 |

## A§10 Music

| Item | Value | Label | Evidence |
|---|---|---|---|
| Score system in Ep 1 | none: no layers, no states, no transitions | [C] | K§6 |
| Music in Ep 1 | menu drone (2D, 0.35), a song on the radio (3D, in-world), an ending track at 0.7 | [C] | F§10, KS§5.4 |
| Under gameplay | no score: none in the Ep 1 code apart from the once-only night opening drone and the in-world radio [C]; no gameplay score is credited in Ep 2-4 [C rec, credits frames]; the absence of music in the walking segments themselves was not measured [L] | [C] / [C rec] / [L] | K§6, KS§4.1, RX§7 |
| Credits / ending song | +1.7 to +4.6 LU over the run's integrated level in Ep 1-4: louder than every bed, but below the loudest scare segments of each run (+6 to +12 LU; in Ep 4 a tower interior at +6.0) | [C rec] | RX§7, `measurements.csv` |
| In-world music later | radio songs (Ep 2, Ep 4), a dream track (Ep 3); credited to named artists in the credits rolls | [C rec] | RX§7 |
| Composer | the wiki names a composer and a chill-hop score; the Ep 2-4 credits show no composer role. The claim is **not supported, not contradicted** (a credited handle could be an alias; the Ep 1 credits were not read) | [S] | P-C-36, RX§7, conflict C9 |
| Menu drone reuse | Ep 1 menu drone found in Ep 2 and Ep 3 menus | [C rec] | RX§7, RX§9, `episode_bed_reuse.csv` |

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
| Meter | `(dB + 70) / 70`, slewed at 1.5 units per second; the Slider object is inactive at load and no code activates it [C]; **Ep 1 therefore never shows a meter** [L] (animation bindings were not checked) | [C] / [L] | M§1, M§3 |
| Settings | none: no device choice, no sensitivity, no off switch. Recording stops on focus loss | [C] | M§7 |
| Ep 2-4 | a slim vertical level bar at the right screen edge | [C rec] | RX§8 |
| Ep 5 | indicator "at the right" per a player | [L] | P§8 |
| Ep 6 | proximity voice chat between two players [C rec], plus "player voice activity" in the store text [C] (D-03) | [C rec] / [C] | RX§11, D-03 |
| Store text | "Player voice activity" on every episode; "Use microphone for enhanced experience" for Ep 1 | [C] (first-party text) | D-01, D-02 |
| Player complaint pattern | "no sound once the episode starts" in Ep 1 threads; fits a Bluetooth headset switching to hands-free when the mic opens | [L] | P§1 |

## A§12 Loudness and mix

![The Ep 1 mix as built](figures/fig_02_mix_as_built.png)

| Item | Value | Label | Evidence |
|---|---|---|---|
| Loudest bed in normal play | the loud evening bed at −36.1 LUFS. Louder sustained layers come only from props in their room (TV on the sofa −29.8 at 4.7 m, alarm clock −13.7 at 0.9 m after its fade-in) and from the ending music (−20.3); the night opening drone reaches −36.6 at p95. The game is very quiet between events | [C] | F§11, `clip_as_built.csv` |
| Dynamic range designed in | from the quiet night bed (−58.6 LUFS) to the big sting near full scale: about 59 LU | [C] | F§11 |
| Whole-run LRA, R-E1-a | 21 LU | [C rec] | R§0 |
| LRA of walking segments, R-E1-a | 1.4-6.6 LU in 8 of 10 evening segments | [C rec] | `measurements.csv` |
| Recording chain offset, R-E1-a | recording = files + 8.3 dB for 2D stereo material | [C rec] | R§1 |
| File arithmetic check | bed steps +12.12 / +14.08 dB (files 12.0 / 14.0), night − evening steps −10.37 / −10.41 dB (files −10.4), beds stopped 5.5 s before the big sting (code ≥ 3 s) | [C] (measured here against the files) | R§1, `ep1_file_check.csv` |
| Uploader limiting | R-E1-a and R-E2-a: brick wall at −10 dBFS; loud events are flattened | [C rec] | R§0 |
| Clipping in the game itself | the summed exit-door layers reach +1.54 dBFS (48 kHz analysis; +1.47 at the clips' 44.1 kHz), over full scale with no limiter [C]; whether the output actually clips depends on the path after Unity [L] | [C] / [L] | F§9 |
| Loudness normalisation of assets | none (clip levels span 46 LU) | [C] | F§5 |

![Ep 1 longplay loudness over time](figures/fig_10_ep1_loudness.png)

*Amber lines: the bed steps at about 115.5 s and 233 s. The marks at 69 s and 98 s of earlier versions were not bed steps (conflict C1).*

![File arithmetic against the recording](figures/fig_16_ep1_file_arithmetic.png)

![Loudness over time, Ep 2-4 longplays](figures/fig_11_longplay_loudness.png)

## A§13 Per-episode comparison

| Topic | Ep 1 | Ep 2 | Ep 3 | Ep 4 | Ep 5 | Ep 6 |
|---|---|---|---|---|---|---|
| Evidence | files, code, 2 recordings | 2 recordings | 2 recordings | 2 recordings | 2 commentary videos | 21 min of clips |
| Bed centroid | 206 Hz | 74-114 Hz | 133-139 Hz | 405-457 Hz | 178 Hz [S] | 286 Hz |
| Scares per 10 min of recording | 3.3 (1.1 runs) | 0.3 | 0.9 | 0.8 | not measurable | not measurable |
| Sting over bed | 15.6-36.5 LU file arithmetic (measured 13.3-18.3, limited) | one event (16.3, limited) | median 25.2 LU | median 16.3 LU | | |
| Quiet before the big sting | 5.7 s (beds stopped 5.5 s) | none | 3.9 s | 4.5 s | | |
| `jumpScare1` reused | yes (source) | yes (0.967) | yes | yes | not found | not found |
| Notification reused | source | yes | yes | [L] | [L] | [L] |
| Menu hover reused | source | [L] | yes | yes | | |
| Menu click reused | source | [L] | [L] | [L] | | |
| Menu drone reused | source | yes | yes | no | | |
| Ep 1 step clips | wood, carpet | carpet once [L] | wood [C rec] | carpet [C rec] | concrete [L] | |
| Speech | no voiced narration or dialogue; radio/TV unchecked | unvoiced text | voiced TV video [L] | voiced videos; radio voice [L] | commentary hides it | player voice chat |
| Mic meter on screen | no [L] | yes | yes | yes | [L] | chat UI |
| Audio settings | none (code) | none seen in the menu | players report none [L] | players report none [L] | | |

Labels: Ep 1 column [C], except the cells that come from the recording (bed centroid, scares per 10 min, measured sting ratios, quiet before the sting): [C rec] R-E1-a; Ep 2-4 [C rec] unless marked; Ep 5-6 [L] or [S] unless marked (RX§1-RX§12). The `jumpScare1` reuse is a series-level [C rec]: one event per episode in three independent recordings (scores 0.94-0.97), not two events inside one episode (X-28); the same holds for the quiet gap before it (Ep 1, 3, 4). The menu click is [L] in every later episode: the clip is 0.55 s long and its time-reversed copy still scores 0.95 in R-E1-a, so the match is not specific; the hover match is strong in Ep 3-4 (0.998 / 1.000) (`episode_ui_reuse.csv`, `reuse.csv`).

![Clip reuse across episodes](figures/fig_17_reuse_matrix.png)

**Evolution.** The method stays; the material changes. Each later episode has its own beds, brighter from Ep 4. Ep 1 has by far the highest sting rate; in Ep 2-4 stings stay at 0.3-0.9 per 10 min, packed into the last part of each episode. Voice arrives in steps (text → voiced screens → player voice chat). The mic meter becomes visible. Nothing in the recordings shows added run-time processing in Ep 2-4: where a reused clip can be measured alone (Ep 4 `jumpScare1`) its tail equals the clip's; elsewhere an overlaid glitch layer lengthens it (RX§12).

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
├─ Ambience   → Beds, Underscore, Positional
├─ Foley      → Footsteps, Props
├─ Voice      → Narration, Diegetic, Body
├─ Stingers   → Stings2D, Located3D
├─ UI
└─ Music      → MenuMusic, Score
```

- **No effect on any group** [Ep1]: no reverb, EQ, compressor, duck or send. No master limiter [ours]: the cause of Ep 1's overs (clipped assets, summed stings) is removed instead; every render must stay ≤ −1.0 dBTP.
- Parents carry the exposed volumes (`MasterVol`, `AmbienceVol`, ...) for a later options menu; leaves are driven by snapshots [ours]. The night opening drone has its own leaf (`Underscore`) so that it can be measured apart from the bed (review B-03). Stems for the renders are made by muting sources, not by mixer volumes (A§15.1).
- Snapshots reproduce Ep 1's hard cuts only: `Play`; `PreScare` (Beds, Underscore, Positional, Located3D to −80 dB in **0.02 s**); `Death` (as PreScare plus Footsteps); `Menu` (all but MenuMusic and UI, 0 s). No snapshot for screen fades or rig switches [Ep1].
- `Menu` is applied from `FtfRigSwitcher.RigChanged` when the next rig is the menu rig (so key 5 and F7 behave alike), and `Play` is applied at every scene load, because the mixer state survives `LoadScene` (review B-15).
- A 20 ms cut of a bed with 86-88 % of its energy below 250 Hz is about one cycle at 50 Hz: it can still thump, as Ep 1's `Stop()` could click. It is kept because it is the Ep 1 hard cut; the envelope is recorded in AR-K and the cut is on the by-ear list (A§15.3 #16).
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

All: pitch 1, spread 0, max 500 m, no spatializer, 3D clips mono. Blend, rolloff and min distances are [Ep1]; Doppler 0 on static sources and the priorities are [ours] (Ep 1: Doppler 1 and priority 128 everywhere). Two exceptions: `Diegetic3D` copies the Ep 1 **TV** (blend 0.956, min 1.56 m); the Ep 1 radio was blend 1 with min 1 m, so using this preset for a radio is [ours]. `RoomHum3D` copies the evening room tone (1.19 m); Ep 1's night source had 1.0 m.

### A§14.4 Ambience layering in the Look Lab (S§4)

| Layer | Evening | Night | Notes |
|---|---|---|---|
| 2D bed, loud zone (living room, hall) | −31.1 LUFS short-term p50 | −39.6 | seamless stereo loop ≥ 120 s |
| 2D bed, quiet zone (bedroom) | −12.0 dB | −14.0 dB | [Ep1] steps; **ramp 0.75 s** linear in dB [ours; Ep 1 is instant] |
| Bed start | 3 s fade-in at load, linear in dB from −40 dB to 0 dB [ours] | starts at t = 5.5 s [Ep1], same 3 s fade-in | |
| Night opening drone | | once at t = 0, 60-90 s, R_N + 1, own 15-20 s fade-out | `Underscore` preset and leaf; source at the house centre (blend 0.29 pans 29 % of it) |
| Room hum at (1.0, 0.9, 5.0) | R_E − 6.0 at min distance | 5.1 dB lower | mono loop ≥ 60 s |
| Cars on the street | 2 spawners, 10-60 s, 4-15 m/s | none | steady mono loop, Doppler does the pass-by |
| Wind, insects, clock tick | not added | not added | [Ep1] |

At most 5 sources in normal play. Zones test the listener position, so a switch to the Bed rig gives the quiet level under the black; a listener outside both boxes (the Menu rig) counts as Loud. Loop rules: `loop_seam` seamless, no silence run above 50 ms, no fades at the ends (S§4.5).

### A§14.5 Footstep system (S§5)

- `FtfHeadBob` gets a `Stepped` event raised at phase k + 0.75 of each vertical bob cycle; the bob maths is untouched and must stay bit-identical (golden test). Intervals follow our bob law: walk 0.725 s, sprint 0.599 s (Ep 1: 0.74 / 0.615 s coded; conflict C12).
- `FtfFootsteps`: ray down, first hit whose PhysicMaterial is in `FtfSurfaceMap` [Ep1 method]; no mapped hit → Wood, never silent [ours]. Rugs get trigger boxes with the carpet material.
- Clip sets: wood and carpet, at least 5 each, 8 preferred; level-matched within 3 LU.
- Selection: uniform random without immediate repeat, pitch 0.97-1.03, gain ±1 dB [ours]; switch `ep1Exact` restores Ep 1 behaviour (repeats, no jitter) for A/B. Jittered steps play on a pooled AudioSource per voice with `Play()`, not `PlayOneShot` on one source: a per-step pitch change on a shared source would re-pitch the step that is still sounding. The event log records the pitch actually set (review B-14).
- Levels on the render: evening step median **R_E − 4.4 ± 2 LU** (about −35.5 LUFS); night gain **−10.4 dB** [Ep1], so night steps sit about 6.3 LU under the loud night bed. The T22 value R_E − 7 (L-01) double-counted the mono pan law and was reversed in review (B-01, conflict C13).
- Step clips are trimmed alike (start ≤ 5 ms before the onset, end where the envelope is 40 dB under the peak, length 0.15-0.40 s), so that the whole-clip K-weighted level compares like with like.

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

Sting assets: rise 4-80 ms, baked tail T20 3-5 s, ≤ −1 dBTP, no clipping; long enough (about 0.6 × T20 + 0.5 s) or faded to silence, so that the decay can be measured over 35 dB. No timer-driven stingers. Never restart a playing sound every frame.

### A§14.7 Microphone system (S§8)

- Keep the Ep 1 maths: peak of the inspected samples, trigger **peak > −10 dBFS**, one frame, one-shot per armed event; meter `clamp01(1 + peak_dBFS / 35)` with slew 1.5 per second.
- Fix the Ep 1 problems [ours]: one device name for start, position and stop; scan all new samples each frame (ring wrap handled; after a hitch above 0.5 s or a focus gain the scan is skipped and the position re-synced); 1 s buffer; no allocation per frame; state `Unavailable` without exceptions when there is no mic; open the mic only when needed; sensitivity offset; `Inject(peakDbfs)` for tests.
- UI: `FtfLevelMeter`, a slim vertical overlay bar at the right edge with a tick at the trigger level, hidden by default.

### A§14.8 Voice chain (S§7)

| | Narration / NPC | Phone / radio voice | Player sounds |
|---|---|---|---|
| Source | ElevenLabs placeholder (creator plan, H8), our own wording | ElevenLabs or self-recorded | self-recorded or ElevenLabs |
| Processing, baked offline | trim, 80 Hz high-pass; no reverb, no compression | down-sample through 8 kHz + 300-3400 Hz band-pass (baked, as Ep 1) | none |
| Asset level | −23 ± 1 LUFS, ≤ −3 dBTP | −23 ± 1 LUFS | K-weighted −20 ± 2 |
| Render level | R_E + 8 ± 2 LU | by 3D preset | R_E + 3 ± 3 |
| Noise floor (measured on a room-tone take of ≥ 0.5 s per session, not on the trimmed line) | ≤ −70 dBFS | ≤ −60 dBFS | ≤ −70 dBFS |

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

All 48 kHz: files delivered at another rate (Freesound and ElevenLabs often give 44.1 kHz) are resampled offline before import; the import override is only a safety net. Dual-mono stereo files are rejected (correlation > 0.98).

### A§14.10 Free sounds (S§13, `evidence/analysis/free_sound_candidates.csv`)

- 24 needs (N01-N24) with duration, channels, loop and spectral requirements. Allowed: CC0 (preferred), CC-BY with credit, self-recorded; no NC, ND or Sampling+. Excluded: every source recognised in Ep 1 (F§15) and anything resembling the game's own notification, menu or sting sounds (rule 5).
- 79 candidate rows: Freesound 62 (+4 packs), ElevenLabs 6-7, Kenney 2, self-record 2, one rejected bundle. Verdicts: 4 use, 60 maybe, 15 reject.
- **The Freesound login problem.** Freesound serves original files only to a logged-in account. No account exists in the container, so **nothing was downloaded**: the candidates' spectra, loop seams and levels are unmeasured, and 23 licences are known only from search snippets. In Phase B either the human downloads the chosen files (HUMAN_TODO) or a Freesound API token is provided; each file is then measured against its need and logged in CREDITS.md with the licence read on the sound's own page.
- **ElevenLabs** (creator plan confirmed, H8) fills what free libraries do not: narration and NPC placeholders (N22, N24), one-off stings and glitch layers, and the gaps N03 (night opening drone) and N19 (window knock). N21 (menu music) has no candidate. Generated files are logged in CREDITS.md with tool, date and plan; they must not imitate Fears to Fathom sounds.

### A§14.11 What not to add (S§15)

Reverb zones or run-time reverb, spatializer or HRTF, occlusion, ducking or sidechain, run-time EQ or filters, audio on screen fades or rig switches, typing sounds, random or timer-driven stingers, constant tape noise or VHS tracking sound, a score under walking, pause or duck on the phone. Also none of Ep 1's defects.

### A§14.12 Look Lab integration and render driver (S§10, S§11.1)

- **One listener, never reparented.** `LookLabRuntime/AudioListener` stays unparented and always active. `FtfListenerFollower` copies the pose of `switcher.Active` every `LateUpdate` (execution order +1000, after `FtfHeadBob`), also on `RigChanged`, and raises `ListenerTeleported` when the position jumps. Reason: `FtfRigSwitcher.Swap` deactivates the old rig before it raises `RigChanged`; a listener parented under a rig would be switched off with it (review B-05).
- **Surfaces.** The assembler sets the wood PhysicMaterial on the existing shell colliders on every run (they live outside `LookLabRuntime` and survive runs) and checks it; rug triggers are rebuilt (review B-17).
- **Walk renders** need a demo-side scripted-input seam in `LookLabViewer` (axis, sprint, yaw; bypasses the cursor-lock test) so that the route is walked through the real `Walk()` and the real bob. `LookLabPlayerCapture` only teleports in fly mode with the bob off and cannot drive them (review B-06).
- Keys: K, Y, U, R, 6, 7, 8, V, I are free and assigned in S§10.3.

---

## A§15 Acceptance targets for Phase B

### A§15.1 How they are measured

Offline renders of fixed scenarios (48 kHz float stereo WAV plus an event-log CSV) from the built Linux player (S§11.1, render set AR-* in S§11.2). All metrics come from `docs/fears-to-fathom-audio/tools/audiometrics.py`. Targets checked from the event log alone are marked "event log".

- **Step 0 gates everything.** A 1 kHz sine as a stereo (dual-mono) PCM clip at 48 kHz with sample peak −20.00 dBFS, on a `Bed2D` source at volume 1 with the mixer at 0 dB, must render with `sample_peak_dbfs` −20.0 ± 0.1 and `rms_dbfs` −23.0 ± 0.1 on both channels, at 48 000 Hz, with `silence_share` 0. The mono version of the clip is the first A-PAN data point. A rig switch must take 2.5 s of rendered audio.
- **Clock.** The event log's `t` is rendered samples / 48000 (the WAV clock), with the frame count next to it. Timing targets compare the audio with this log.
- **Stems.** Same scenario and seed; the capture script mutes every AudioSource whose output group is not the wanted leaf (or not under the wanted parent). Leaves used below: Beds, Underscore, Positional, Footsteps, Stings2D, Located3D.
- **Timeline.** t = 0 of a scenario is 5 s after scene load in the evening and 95 s after scene load at night (after the opening drone); AR-N-open starts at scene load. Event scenarios have at least 40 s of bed before the key. Cars are off in every render except AR-CARS and AR-TOUR.
- **Timing on envelopes, not on loudness windows.** A momentary value is a 400 ms window reported at its end, so cuts, swaps and onsets are timed on the 5 ms `rms_envelope` of the stem against the event log.
- **Walks** are driven through the scripted-input seam of A§14.12.

### A§15.2 Targets

| ID | What | Target ± tolerance | `audiometrics` function |
|---|---|---|---|
| A-ANCH | Evening walk, whole mix | −30.0 ± 1.5 LUFS | `integrated_loudness` |
| A-BED-E / A-BED-N | Loud beds (Beds stem) | −31.1 ± 1.0 / −39.6 ± 1.0 LUFS (p50) | `short_term` |
| A-QUIET | Quiet beds (Beds stem) | −43.1 / −53.6 ± 1.0 LUFS | `short_term` |
| A-STEP-BED | Bed level step | +12.0 ± 0.3 dB evening, +14.0 ± 0.3 dB night | `short_term` |
| A-RAMP | Bed ramp, 10-90 % of the dB change | 0.60 ± 0.08 s (= full ramp 0.75 ± 0.1 s) | `rms_envelope` (50 ms) |
| A-DRONE | Night opening | drone p50 R_N + 1 ± 2 and p95 − p50 5-9 LU (Underscore stem); bed `Play()` at 5.5 s ± 1 frame (event log), Beds stem silent before it | `short_term`, `rms_envelope`, event log |
| A-HUM | Room hum, standing at the walk start (first 10 s of AR-E-walk, Positional stem) | R_E − 17.5 ± 2 LU | `short_term` |
| A-FEET-E | Evening step level, median (Footsteps stem) | R_E − 4.4 ± 2 LU | `k_weighted_level` |
| A-FEET-N | Night − evening steps | −10.4 ± 0.3 dB | `k_weighted_level` |
| A-FEET-SET | Spread inside a clip set | ≤ 3 LU | `k_weighted_level` |
| A-CARPET | Carpet vs wood median | 0 ± 2 LU | `k_weighted_level` |
| A-INT | Step interval | walk 0.725 ± 0.02 s, sprint 0.599 ± 0.02 s, SD ≤ 0.03 s | `detect_onsets`, `footstep_stats` |
| A-2PC | Steps per lateral bob cycle | exactly 2 | event log |
| A-STILL | Standing or flying | 0 onsets | `detect_onsets` |
| A-REP | Immediate repeats | 0 | event log |
| A-UNIQ | Clips per surface | ≥ 5, all played in 60 steps | event log (`estimate_unique_samples` only as information: its threshold is not calibrated) |
| A-JIT | Jitter range | pitch 0.97-1.03, gain ±1.0 dB; `ep1Exact`: none | event log; `match_pitch` |
| A-SURF | Right surface | 100 % | event log |
| A-PRE | Quiet before the big sting | sting onset − bed cut = 4.5 ± 0.05 s (cut = first envelope sample of the Beds stem 40 dB under its median); pre-dip ≤ −20 LU | `rms_envelope`, event log, `scare_to_bed` |
| A-K | Big sting | 28-34 LU over the night bed (20-26 evening); max −8 ± 1 LUFS | `scare_to_bed` |
| A-Y | Soft sting | R_E + 13 ± 3 (rise 0.3-1.0 s); R_N + 22 ± 3 (rise ≤ 30 ms) | `scare_to_bed` (`ratio_lu`, `rise_ms`) |
| A-U | Located event | +22 ± 3 LU night, +12 ± 3 evening | `scare_to_bed` |
| A-X | Death stack | onset within 1 frame of the picture; −9 ± 2 LUFS | `rms_envelope`, event log, `momentary` |
| A-RISE | Big sting attack | 4-80 ms | `scare_to_bed` (`rise_ms`) |
| A-TAIL | No run-time reverb | T20 of the Stings2D / Located3D stem ÷ T20 of the asset = 0.8-1.2 | `schroeder_decay` |
| A-TP | True peak of every render | ≤ −1.0 dBTP | `true_peak_dbtp` |
| A-LRA | Dynamics | ≤ 6 LU walking; ≥ 20 LU for the key tour | `loudness_range` |
| A-NOTIF | Notification | ≤ 20 ms after the panel; +15 ± 2 LU | `scare_to_bed`, `detect_onsets` |
| A-SILENT-UI | Title card and texting add nothing | 0 onsets; bed change < 0.5 LU | `detect_onsets`, `short_term` |
| A-MENU | Menu | Ambience and Foley stems ≥ 60 dB down within 20 ms of the logged swap; drone −23.9 ± 1 | `rms_envelope`, event log, `short_term` |
| A-RIG | Rig switch | bed change < 0.5 LU (Beds stem, same zone); listener at the new camera from the swap frame on | `short_term`, event log |
| A-ROLL | Distance law | −6.0 ± 0.3 dB per doubling | `rms_dbfs` |
| A-PAN | Mono 2D pan law | mono vs dual-mono stereo clip on `Bed2D`: −3.0 ± 0.3 dB per channel; in LUFS the mono clip reads at its file level ± 0.3 | `rms_dbfs`, `k_weighted_level` |
| A-LOOP | Loops | seamless; no silence > 50 ms; p10 ≥ p50 − 6 LU | `loop_seam`, `silence_share`, `short_term` |
| A-SPEC | Bed spectrum | ≥ 80 % below 250 Hz; presence ≤ −30 dB; centroid 120-300 Hz | `band_energies`, `spectral_centroid` |
| A-WIDTH | Bed stereo correlation | evening 0.5-0.85, night 0.3-0.6 | `stereo_metrics` |
| A-SIL | No dropouts in the quiet night bed | < 2 % | `silence_share` |
| A-STING-SPEC | Sting spectrum | centroid 1.0-3.3 kHz; ≤ 15 % below 250 Hz (low hit, heartbeat ≥ 80 %) | `spectral_centroid`, `band_energies` |
| A-T20 | Sting tails (asset long enough or faded to silence: ≥ 35 dB of decay) | 3-5 s | `schroeder_decay` |
| A-ASSET | Asset hygiene | ≤ −1 dBTP stings, ≤ −3 beds and voice; 0 clipped runs; 48 kHz source files (resampled offline); correlation ≤ 0.98; voice floor ≤ −70 dBFS on the session's room-tone take | `true_peak_dbtp`, `clipping`, `stereo_metrics`, `noise_floor_dbfs` |
| A-VOICE | Narration | asset −23 ± 1 LUFS; render R_E + 8 ± 2; phone voice ≤ −60 dB above 4 kHz; advisory: no codec low-pass below 12 kHz | `integrated_loudness`, `band_energies`, `hf_cutoff_hz` |
| A-MIC | Mic maths on synthetic buffers | −9.9 dBFS fires, −10.1 does not; meter 0.429 at −20 dBFS; 0 → 1 in 0.667 s; wrap handled; re-sync after a hitch > 0.5 s; no device → `Unavailable` | Unity edit-mode tests (no audio file) |
| A-LOOK | Picture unchanged | all phase-1 checks pass; bob samples bit-identical | existing look checks |
| A-LIST | Listeners | exactly 1 enabled at all times, also across rig switches; never reparented | assembler check, play-mode test |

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
15. Footstep timing against the camera dip (the step at the trough of the bob is our choice) at walk and sprint.
16. The `PreScare` and `Menu` cuts: thump or click (A§14.2).
17. Located event and room hum through walls with no occlusion: direction plausible, hum not "in the wrong room".
18. The wide night bed (correlation about 0.3) folded to mono on laptop speakers.

---

## A§16 Sources, files, tools

### A§16.1 Evidence keys

| Key | File | Contents |
|---|---|---|
| F§1-8 | `evidence/files/findings_files.md` | build, settings, catalogue of clips, sources, listeners, scenes |
| F§9-16 | `evidence/files/findings_assets.md` | geometry, as-built levels, spectra, loops, import, origin hints, recommendations |
| K§1-9 | `evidence/code/findings_code.md` | audio code overview |
| KS§1-11 | `evidence/code/scripts_analysis.md` | script-by-script analysis: steps, ambience, scares, UI |
| M§1-9 | `evidence/code/mic_system.md` | microphone system |
| R§0-7 | `evidence/recordings/findings_recordings.md` | recordings: Ep 1 check, beds, scares, steps, reuse |
| RX§1-15 | `evidence/recordings/episode_comparison.md` | per-episode comparison |
| P, P-C, D | `evidence/public/` | findings, claims with credibility, developer statements, links, blocked sites |
| S§0-15 | `evidence/analysis/recreation_spec.md` | recreation spec and Phase B targets |
| X-01..48 | `evidence/analysis/crosscheck.md`, `crosscheck_resolution.md` | cross-check conflicts and the calls |
| H | (none) | human loopback recording, `tools/human/record_ep1.md` (H9, open) |

Data tables: `evidence/files/*.csv` (clips, sources, listeners, measurements, as-built levels), `evidence/recordings/*.csv` (segments, events, measurements, scares, footsteps, reuse, comparison), `evidence/recordings/match_tables/` (per-recording clip matches: times, scores and clip names only), `evidence/analysis/free_sound_candidates.csv`, `figures/figures_index.csv`. A CSV or script named in the text without a folder lives in the folder of the evidence key cited next to it (for example `scares.csv`, `measurements.csv`, `ep1_file_check.csv`, `footsteps.csv` in `evidence/recordings/`; `sources.csv`, `clip_as_built.csv`, `clip_measurements.csv`, `clip_refs.csv` in `evidence/files/`).

### A§16.2 Recordings

| ID | Ep | Source | Length | Quality | Use |
|---|---|---|---|---|---|
| R-E1-a | 1 | archive.org longplay | 9 min 9 s | AAC 192 kbps; limited at −10 dBFS | primary |
| R-E1-b | 1 | archive.org re-upload | 24 min 43 s | 128 kbps, commentary | quiet segments |
| R-E2-a, R-E3-a, R-E4-a | 2-4 | archive.org longplays | 34 / 42 / 62 min | AAC 191-193 kbps (R-E2-a limited) | primary |
| R-E2-b, R-E3-b, R-E4-b | 2-4 | archive.org re-uploads | 68 / 96 / 113 min | 128 kbps, commentary | second take |
| R-E5-a, R-E5-b | 5 | archive.org re-uploads | 76 / 142 min | 128 kbps, commentary | gaps between speech |
| R-E6-a1..a5 | 6 | archive.org raw clips | 21 min 9 s (1268.7 s) | 192 kbps, clipped at 0 dBFS | only Ep 6 source |

Item names, hashes and fetch results: `evidence/recordings/sources.md`. YouTube was not fetched.

### A§16.3 What stays local and why

`/home/user/ftf_audio_work` (not in the repository, CLAUDE.md rule 5 and the research plan): the Ep 1 build and its unpacked assets, the 91 extracted clips, the decompiled scripts, all downloaded recordings and their decoded WAVs, cut segments, the Python environment. The repository holds only our own measurements, tables, figures drawn from measurements, paraphrased findings and code snippets of at most 15 lines. No evidence file contains audio or dialogue text.

### A§16.4 Tools

| Tool | Purpose |
|---|---|
| `tools/audiometrics.py` (+ `test_audiometrics.py`, 33 tests) | all measurements; functions: `integrated_loudness`, `momentary`, `short_term`, `loudness_range`, `k_weighted_level`, `true_peak_dbtp`, `sample_peak_dbfs`, `rms_dbfs`, `crest_factor_db`, `noise_floor_dbfs`, `clipping`, `band_energies`, `spectral_centroid`, `spectral_rolloff`, `hf_cutoff_hz`, `ltas`, `third_octave_levels`, `stereo_metrics`, `silence_share`, `loop_seam`, `detect_onsets`, `event_features`, `footstep_stats`, `match_pitch`, `estimate_unique_samples`, `scare_to_bed`, `events_per_10min`, `schroeder_decay`, `decay_on_bed`, `rms_envelope`, `measure`, `loudness_stream` |
| `tools/files/` | catalogue and measure the Ep 1 clips and sources |
| `tools/code/` | script field dumps, step timing |
| `tools/recordings/` | fetch, segment, match, measure, compare |
| `tools/human/record_ep1.md`, `.ps1` | instructions for the optional human loopback recording (H9) |
| `evidence/analysis/fig_NN_*.py` | one script per figure |

### A§16.5 Conflicts between sources and the call made on each

| # | Conflict | Sources | Call | Why |
|---|---|---|---|---|
| C1 | When the evening bed steps in R-E1-a: figure 10 marked 69 s and 98 s; the segment notes said 118 / 228 s; the cross-check 114-116 / 231-233 s | fig 10, T16 notes, X-01, X-02 | **about 115-116 s up, 232-234 s down**; 69 s and 98 s are not bed steps | gain tracking of the matched bed clip against the recording (Lead, T22): up at 115.9 s, down at 233.5 s; figure regenerated |
| C2 | Per-class level offsets in the first segment notes against one chain offset | T16 notes, R§0-R§1, X-05, X-06, X-27 | one chain offset (+8.3 dB) plus the uploader's limiter at −10 dBFS [C rec] plus −2.95 dB **per channel** for mono clips on 2D sources ([C rec]; cause [L]) | explains all classes with two mechanisms; the limiter is visible as a flat ceiling in two recordings. The per-channel offset is not a loudness offset (C13) |
| C3 | "File arithmetic" for scare ratios gave two sets of numbers (+31.8 / +21.6 / +45.3 against 26.7 / 15.6 / 36.5) | F§11, `scares.csv`, X-03 | both kept under two names: **design state** and **as played**; both are file arithmetic, the ratios measured in the limited upload (16.4 / 13.3 / 18.3) are a third, lower set (review A-08) | different bed state under the event; neither is wrong |
| C4 | Share of bed energy below 250 Hz: 82 %, 85 %, 87 % | F§12, fig 5, S, RX, X-10..12 | **86-88 %** for the two gameplay beds (86.4, 87.8); 82 % is the mean of four looping beds | per-clip values recomputed from `clip_measurements.csv` |
| C5 | Bed volume 0.058 in the scene file against 0.05 / 0.2 in code | `sources.csv`, KS§4.2, X-14 | run-time values win; 0.058 is kept as "serialized" | conflict rule: code that sets a value at run time beats the serialized value |
| C6 | Two files were both cited as "K§" | F, P, S, X-04 | `K§` = `findings_code.md`, `KS§` = `scripts_analysis.md`, applied in every file | one pointer, one target |
| C7 | Footstep clip reuse in later episodes was labelled [C rec] throughout | R§5, RX§4, S§5.3, X-07..09 | per episode and surface: Ep 3 wood and Ep 4 carpet [C rec]; every single-hit or single-run case [L] | [C rec] needs two segments; match tables copied to `match_tables/` |
| C8 | Ep 2 "Full Audio" in six languages on the store against unvoiced dialogue in the recording | D-06, RX§6, X-30 | Ep 2 NPC dialogue is unvoiced [C rec]; dubbing is "not checkable" | public recording > developer statement; what the store tick covers is unknown |
| C9 | Composer: named on the wiki, no composer role in the Ep 2-4 credits | P-C-36, RX§7, X-31 | **not supported, not contradicted**; stays [S] | a negative in three credits rolls; a credited handle may be an alias; Ep 1 credits not read |
| C10 | Counts that differed between files: sources with min 1.0 m (70 / 71), clips at 0 dBFS (7 / 11), clip references (85 / 87), clip level range | F§5, F§6, F§8, `scenes.md`, S, X-13, X-15..17 | 70 of 85; 7 at exactly 0.0 dBFS (11 within 0.1 dB); 87 clips = 53 in both gameplay scenes + 13 evening only + 18 night only + 3 menu; −48.6 … −2.7 LUFS | recounted from the CSVs (the 53 / 13 wording was corrected in review, A-09) |
| C11 | Steps "−41.7 LUFS" in the spec could not be reproduced; "−4" against "−4.4" relative to the bed | S§0, S§5.5, X-18 | −41.6 = energy of the step set averaged over the 0.74 s cycle; −4.4 LU is the median K-level of single steps | two different, both valid quantities; now named |
| C12 | Spec step intervals 0.725 / 0.599 s tagged as Ep 1 values | S§5.1, S§11.3, KS§2.3, X-21 | tagged [ours] (our bob law); Ep 1 is 0.74 / 0.615 s coded, 0.75 / 0.62 s recorded | the visual report fixes the bob frequencies; audio follows the picture |
| C13 | Evening step target: the spec first said R_E − 4 LU; the Lead changed it in T22 to R_E − 7 (L-01) by subtracting the mono-2D offset; Reviewer B showed that this double-counts | S§0, S§5.5, R§1, `ep1_file_check.csv`, review B-01 | **R_E − 4.4 ± 2 LU**, measured with `k_weighted_level` per step; anchor arithmetic −34.9 LUFS (+5 dB = −29.9) | the −2.95 dB is a per-channel amplitude gain; BS.1770 loudness sums the channel powers, so a mono clip panned −3 dB to two channels reads at its 1-channel level (checked: mono −36.87, panned stereo −36.87, dual-mono −33.86 LUFS for the same noise) |
| C14 | Basis tags in the spec presets and targets claimed [Ep1 C] for values that are ours (Doppler 0, priorities, located-event levels) | S§3, S§6.1, S§11.3, X-19, X-20, X-24..26, X-46 | split tags: geometry [Ep1 C]; Doppler, priority and several levels [ours] or [L] | Ep 1 has Doppler 1 and priority 128 on all 85 sources |
| C15 | Public claims against measurements: quit delay after the big scare (11 s / 11.2 s), `jumpScare1` score in Ep 2, Ep 3 median ratio, P-C-09 date | credibility.md, R, RX, X-29, X-35, X-37, X-45 | 11.2 s after the figure (11.0 s after the sting); 0.967; 25.2 LU; "about one month after release" | code and recomputed tables |
| C16 | Ep 2 radio artist: two players name different songs | P052, RX§15 | the in-game credits support the first; second artist not checked | credits frame |
| C17 | Ep 3 "copyright-free music" splash, known second-hand only | P-C-32, RX§15 | unresolved [S] | not in the recording, which starts at the menu |
| C18 | Ep 4 video voice "AI" per community against credited voice roles | P-C-39, RX§15 | a credited voice role exists [C rec]; an earlier synthetic version is not shown [S] | credits frames |
| C19 | Credits song "the loudest stretch of each run" in RX§7 against the segment table | RX§7, RX§13, `measurements.csv`, review A-06 | credits are +1.7 to +4.6 LU over the run level, but a scare segment (Ep 4: a tower interior) is louder in every run | CSV > summary text; RX§7 and RX§13 corrected |
| C20 | "No speech in Ep 1" in the summaries against "unchecked" for the radio and TV tracks in K§5, RX§6, P§6 | K§5, RX§6, P§6, review A-04 | no voiced narration, dialogue or player speech [C]; radio/TV content open | the evidence never checked those tracks; nobody listened |

Every cross-check row X-01..X-48 with the file changed: `evidence/analysis/crosscheck_resolution.md`.

### A§16.6 Open items

Moved to A§17.6 ("Not done / open items for Phase B"), which is the single list.

---

## A§17 Review log

Draft v1 (frozen copy: `report/draft_v1_reviewed.md`, kept in the session drafts until the orchestrator copies it in) was read on 2026-12-06 by Reviewer A (evidence, `report/review_A.md`), Reviewer A's helper (existence and rule 5, `report/review_A_existence.md`) and Reviewer B (technical and recreation, `report/review_B.md`). Every issue is answered below; nothing is deleted from the reviews. Status: **fixed** (changed as asked or in an equivalent way), **partly** (part accepted, part rejected with the reason), **rebutted**, **open**.

### A§17.1 Reviewer A (evidence): 33 issues, 0 critical, 8 major, 25 minor

| # | Sev. | Issue | The Lead's answer and what changed | Status |
|---|---|---|---|---|
| A-01 | major | A§8.2 row "`eerie strings`" carried the numbers of the crouch-look `eerie`, over the wrong bed state; A§8.1 mixed the two clips | Accepted. Checked in `scares.csv` (`matched_clip = eerie`, 26.73 / 16.84). A§8.2: row renamed, "+31.8 LU over the loud night bed (+45.8 over the quiet one)", new row for `eerie strings` (+3.6 / +15.6); A§8.1 row split into "Evening stare" and "Night window" | fixed |
| A-02 | major | "15-30 LU over the bed as played" unlabelled in the box and [C rec] in A§1 #4; source label is [L] and the range is 11.5-30.0 | Accepted. Box line 2 and A§1 #4 now say 11-30 LU in the unlimited Ep 3-4 recordings (medians 25.2 / 16.3) [C rec]; "15-30" named as the [L] summary of R§3; Ep 1 values named as file arithmetic. R§3 and RX§5 / RX§13 worded the same way | fixed |
| A-03 | major | A§7.1 and A§7.3 claimed the Ep 1 cadence clusters for Ep 2-4 as [C rec]; the evidence says [L] at best with other medians | Accepted. A§7.1: Ep 1 clusters [C rec]; Ep 2-4 medians 0.48 / 0.93 / 0.58 s from unverified onset runs, not comparable [L]. A§7.3 last row: pitch 1.00 per episode with its own label; cadence not comparable | fixed |
| A-04 | major | "No speech in Ep 1" [C], although the radio clips and TV tracks were never checked; the report itself called the radio files "speech files" | Accepted. Box line 4, A§1 #7, A§9 row 1, A§13: "no voiced narration, dialogue or player speech [C]; radio and TV tracks not checked". A§5 and A§7.2: "8 kHz mono files (content not checked)"; A§9 row renamed "Radio band-limit". S§7 reworded. New conflict row C20 | fixed |
| A-05 | major | "Voiced screens from Ep 3" as [C rec]; Ep 3 and the Ep 4 radio voice are [L] in RX§6 | Accepted. Box: "voiced video screens appear in Ep 4 (likely already in Ep 3)". A§1 #7, A§9 (row split into Ep 3 [L] and Ep 4 [C rec] / [L]) and the A§13 Speech row follow RX§6 | fixed |
| A-06 | major | A§10 "credits song = the loudest stretch of each run"; refuted by `measurements.csv` in all four runs | Accepted. A§10 row: +1.7 to +4.6 LU over the run level, louder than every bed, below the loudest scare segments (+6 to +12 LU). RX§7 and RX§13 #6 corrected in the evidence file with a dated note. New conflict row C19 | fixed |
| A-07 | major | A§12 "loudest sustained layer = the evening bed"; the TV (−29.8), the alarm (−13.7) and the ending music (−20.3) are louder | Accepted. Checked in F§11. Row renamed "Loudest bed in normal play" and the louder layers listed | fixed |
| A-08 | major | A§8.2 column "As played (R-E1-a)" labelled [C rec]: the numbers are file arithmetic; measured values are lower; "(limited upload)" pointed the wrong way | Accepted. Column renamed "As played: file arithmetic against the bed present in R-E1-a (measured value in the limited upload)"; labels "[C] arithmetic, one event"; measured 16.4 / 6.6, 13.3 and 18.3 shown; the vocabulary paragraph at the top and conflict C3 say that both sets are file arithmetic | fixed |
| A-09 | minor | A§5 clip references: "evening" and "shared" swapped; 87 are clips, not references | Accepted (276 reference rows recounted in `clip_refs.csv`). A§5 row and conflict C10 reworded | fixed |
| A-10 | minor | "No random or timer-driven stinger" ignores the doorbell loop (12-23 s) | Accepted. A§1 #4, A§8.1 (doorbell row and last row) and S§6.3 name the doorbell as the one exception | fixed |
| A-11 | minor | "Ep 1 never shows a meter" [C]; M§1 says LIKELY (animation bindings not checked) | Accepted. A§1 #8, A§11 Meter row, A§13, S§8.5 and RX§8: Slider inactive and not activated by code [C]; never shown [L] | fixed |
| A-12 | minor | "The game clips its own output" [C]; only the sum over full scale is confirmed | Accepted. A§12: sum +1.54 dBFS (48 kHz analysis; +1.47 at 44.1 kHz) [C]; clipping at the output [L] | fixed |
| A-13 | minor | Tail ratio 0.98-1.17 presented as "sting tails"; it comes from glass, doorbell and one sting; other `jumpScare1` events read 1.66-4.49 | Accepted. A§1 #6, A§8.2 bullet and A§13 Evolution name the events and give the other ratios with the glitch-layer reading [L]; S§2.1 and S§6.2 reworded | fixed |
| A-14 | minor | Ep 6 clips: 21 min 48 s is an addition error; 1268.7 s = 21 min 9 s | Accepted. Recomputed from `recordings_log.csv` (1268.736 s). A§16.2 "21 min 9 s", "21 min" elsewhere; `sources.md` and RX corrected | fixed |
| A-15 | minor | "47 of the 3D ones" counts two sources with blend 0.91-0.94 | Accepted. A§4, S§3 and F§6: 45 of the 57 fully 3D sources, 47 with the two water bottles | fixed |
| A-16 | minor | "All four looping beds": one of the four is not looped | Accepted. A§6.1 bullet, fig 5 legend (script and PNG regenerated) and `figures_index.csv`: "4 beds and drones" | fixed |
| A-17 | minor | Fig 9 caption "cars 6.0 / 7.7 m": 6.0 m is the siren | Accepted. Caption corrected; the figure's own legend was already right | fixed |
| A-18 | minor | Five pointers wrong or too weak (menu-drone reuse, R and KS ranges, "no wind" basis, "no audio manager class") | Accepted. A§10 → RX§7 / RX§9 / `episode_bed_reuse.csv`; A§16.1 R§0-7 and KS§1-11; A§6.1 → F§5 / `clips.csv`; A§3 names `soundManager` and what it does | fixed |
| A-19 | minor | Menu click "reused" [C rec]: the match is not specific for a 0.55 s clip | Accepted. A§13: hover and click in separate rows (hover Ep 3-4 yes, Ep 2 [L]; click [L] everywhere) with the null scores in the note; box line 3 names only the hover | fixed |
| A-20 | minor | "Scares get rarer as episodes get longer": not monotonic | Accepted. Evolution paragraph reworded as proposed | fixed |
| A-21 | minor | "No music in walking segments" [C rec]: nothing measured it | Accepted. A§10 row split into [C] (code, with the night drone and radio as exceptions), [C rec] (credits) and [L] (not measured) | fixed |
| A-22 | minor | Quiet gap [C rec] without the one-event note; the 5.7 s is not continuous digital silence | Accepted. The Lead re-read a 50 ms RMS trace of R-E1-a: beds stop at 514.55 s, digital silence to 516.45 s, then steps, onset 520.02 s. A§1 #3 label, A§8.2 bullet, A§12, A§13, R§1 and fig 10 (annotation and caption, regenerated) corrected: "5.7 s of quiet (`quiet_before_s`), beds stopped 5.5 s" | fixed |
| A-23 | minor | "Made with Unity" labelled [L]; first-party text is [C] | Accepted. A§3 row split with labels | fixed |
| A-24 | minor | Vocalisations "dry, close, no processing" [C] | Accepted. Measures [C], reading [L] (A§9, S§7) | fixed |
| A-25 | minor | Radio "clicks" [C] | Accepted. Non-seamless loop point [C]; audible click [L] | fixed |
| A-26 | minor | "41 of 44 targets measured with the same tool" | Accepted, with the count after this review: 37 with `audiometrics.py`, 4 from the event log (A-UNIQ joined them, B-23), 3 by Unity tests and existing checks | fixed |
| A-27 | minor | `Diegetic3D` tagged [Ep1] for the radio; only the TV has these values | Accepted. Note under the A§14.3 table and in the S§3 row | fixed |
| A-28 | minor | Box line 1 gives the loud state only | Accepted. "… in their loud state, 12-14 dB lower in the quiet one" | fixed |
| A-29 | minor | Box line 4 leaves out the menu drone and the night opening drone | Accepted. Line 4 reworded | fixed |
| A-30 | minor | Glass shatter "at 11 s" | Accepted. "11 s later (19 s after entering)" | fixed |
| A-31 | minor | 3.3 per 10 min is a rate per recording time over 1.1 runs | Accepted. Box, A§1 #4, A§8.2 Rate bullet, A§13 and R§2 say so; the first run alone has 2 coded stings | fixed |
| A-32 | minor | README label definition narrower than plan section 5; developer text unlabelled | Accepted. Label line now carries the plan's definition; A§13 note marks the recording-derived Ep 1 cells [C rec] R-E1-a; A§11 store-text and Ep 6 rows labelled [C] (first-party) | fixed |
| A-33 | minor | Room tone min distance 1.19 m is the evening value; night is 1.0 m | Accepted. A§4, A§6.1, A§14.3 note, S§3 | fixed |

Reviewer A traced 87 claims: 69 held, 9 were wrong, 8 had a label that was too strong, 1 too weak. All 18 are in the table above.

### A§17.2 Reviewer A's helper (existence, rule 5): no broken item

| Note | The Lead's answer | Status |
|---|---|---|
| 65 paths, 107 evidence pointers, 44 A§ pointers, 40 row ids, 1 URL: all resolve; rule-5 check: 0 hits | Noted. The rule-5 file check was run again after the edits: prints nothing | no action |
| 21 bare file names resolve only inside sub-folders | Accepted as a wording point: A§16.1 now says that a CSV or script named without a folder lives in the folder of the evidence key next to it, with the common ones listed | fixed |
| `Assets/FtfAudio/` and `/home/user/ftf_audio_work` do not exist in the repository | By design: the first is the planned Phase B package, the second the local analysis folder (A§16.3) | no action |
| Four fenced blocks over 15 lines | Read: a folder tree, an ASCII diagram, our own pseudo-code and the plan's file listing. None is game code | no action |
| `figures/*.png` are normal git blobs, not LFS (CLAUDE.md rule 6) | Rebutted. `.gitattributes` line 65 (`docs/** !filter !diff !merge`) keeps everything under `docs/` out of LFS on purpose, as for the figures of the visual report; the comment above that line says so | rebutted |

### A§17.3 Reviewer B (technical, recreation): 23 issues, 0 critical, 9 major, 14 minor

| # | Sev. | Issue | The Lead's answer and what changed | Status |
|---|---|---|---|---|
| B-01 | major | Step target R_E − 7 double-counts the mono pan law: the −2.95 dB is a per-channel amplitude gain, not a loudness offset | Accepted; this reverses the Lead's own L-01 of T22. Checked: `event_gain` fits the clip onto the mono mean of the recording, and `k_weighted_level` gives −36.87 (mono), −36.87 (panned stereo), −33.86 (dual-mono) for the same noise. A-FEET-E = **R_E − 4.4 ± 2 LU**; night steps R_N − 6.3; anchor arithmetic −34.9 / −29.9; A§4, A§7.1, A§14.5, A§15.2, S§0, S§3, S§5.5, S§11.3, R§1, conflicts C2 and C13, `crosscheck_resolution.md` | fixed |
| B-02 | major | Night render scenarios overlap the opening drone and the bed fade-in; evening event scenarios have too little bed before the key | Accepted. Timeline zero = 5 s after load (evening) and 95 s after load (night), AR-N-open excepted; ≥ 40 s of bed before every key (S§11.1, S§11.2, A§15.1) | fixed |
| B-03 | major | Stems exist only per parent; drone and bed share a leaf; cars sit in the Positional stem; `detect_onsets` cannot time a fade | Accepted, solved in our own way: stems by muting sources per leaf (independent of mixer and snapshots, works with the fallback bus); a new `Underscore` leaf for the drone; cars off except in AR-CARS and AR-TOUR; A-DRONE bed start from the event log; A-HUM on a standing segment (S§2.1, S§11, A§14.2, A§15) | fixed |
| B-04 | major | A-PRE and A-MENU timed with 400 ms momentary windows: 0.4 s bias, fail by design | Accepted. Both are timed on the 5 ms `rms_envelope` of the stem against the event log (A-PRE 4.5 ± 0.05 s; A-MENU ≥ 60 dB down within 20 ms); `scare_to_bed` keeps the depth check. A-X onset moved to the envelope as well | fixed |
| B-05 | major | Listener parented under the rig is deactivated by `Swap` before `RigChanged`: zero listeners after the first switch | Accepted. Listener unparented and always active; follower copies the active rig's pose in `LateUpdate` (order +1000) and on `RigChanged` (S§10.1, S§10.2, new A§14.12, A-LIST) | fixed |
| B-06 | major | No driver exists for walk renders: `LookLabPlayerCapture` teleports in fly mode | Accepted. Scripted-input seam in `LookLabViewer`, waypoints through the real `Walk()`, per-frame log of position, speed, bob phase, surface (S§11.1, A§14.12) | fixed |
| B-07 | major | Step 0 "−20 dBFS tone at −20.0 ± 0.1 dBFS" ambiguous by 3-6 dB | Accepted. Exact definition: dual-mono stereo PCM clip, sample peak −20.00 dBFS, peak −20.0 ± 0.1 and RMS −23.0 ± 0.1 on both channels; mono variant as the first A-PAN point (S§11.1, A§15.1) | fixed |
| B-08 | major | A-RAMP window 0.6-0.9 s has the correct value (0.60 s) on its edge | Accepted. 0.60 ± 0.08 s on a 50 ms envelope | fixed |
| B-09 | major | A-TAIL with `decay_on_bed` reads short on a running bed | Accepted. T20 of the sting stem against T20 of the asset with `schroeder_decay` | fixed |
| B-10 | minor | Rise time is in `scare_to_bed`, not `event_features` | Accepted. A-RISE and A-Y function column | fixed |
| B-11 | minor | Target counts (44 / 45 rows; 38 with the tool) | Accepted; final count 37 + 4 + 3 = 44 (45 rows in S§11.3), see A-26 | fixed |
| B-12 | minor | 48 kHz rule against "override catches strays"; voice floor on trimmed lines; whole-clip step level depends on the tail; `hf_cutoff_hz` can fail a dull voice | Three parts accepted: offline resampling before import; noise floor on a room-tone take; `hf_cutoff_hz` advisory. One part rejected: a fixed 150 ms window for A-FEET-SET / A-FEET-E. Reason: the Ep 1 basis (−4.4 LU) is a whole-clip level, and on the Ep 1 wood set a fixed window moves the median by about 2 LU (−40.5 whole clip, −42.2 with a 0.25 s window; checked on the local clips). Instead the clips are trimmed alike (−40 dB end point, 0.15-0.40 s) | partly |
| B-13 | minor | A sample-peak ceiling at −1.0 dBFS does not guarantee −1.0 dBTP | Accepted. `FtfPeakGuard` ceiling −2.0 dBFS (still off by default) | fixed |
| B-14 | minor | Pitch jitter with `PlayOneShot` re-pitches the sounding step | Accepted. Pooled source per voice with `Play()`; log the pitch set; own cue code kept over `AudioRandomContainer` (S§5.4, A§14.5) | fixed |
| B-15 | minor | 20 ms cut can thump; `Menu` should follow the rig, `Play` at scene load | Accepted. S§2.2, A§14.2, by-ear #16 | fixed |
| B-16 | minor | Fade floor, drone position, zone outside both boxes unspecified | Accepted. −40 dB → 0 dB; drone at the house centre; outside = Loud (S§4.2, S§4.3, A§14.4) | fixed |
| B-17 | minor | Shell colliders survive assembler runs: material must be set every run | Accepted. S§5.2, A§14.12 | fixed |
| B-18 | minor | Unscaled-time scripts may not follow the capture clock | Accepted. Event log on the WAV clock; Step 0 checks a 2.5 s rig switch (S§11.1, R8) | fixed |
| B-19 | minor | Seeking a streaming Vorbis clip by `time` is imprecise | Accepted. `timeSamples`; asset-level `loop_seam` stays primary | fixed |
| B-20 | minor | Mic ring aliases after a hitch ≥ 1 s; test at exactly −10 dBFS is fragile | Accepted. Re-sync rule; tests at −9.9 / −10.1 dBFS (S§8.2, A-MIC) | fixed |
| B-21 | minor | Evidence that the device-less player still renders | Accepted. Added to risk R1; Step 0 logs the output sample rate and configuration | fixed |
| B-22 | minor | By-ear list incomplete (five points) | Four added as by-ear items 15-18; the sting-length rule is in S§6.2, N14 and A-T20. Not adopted: an automatic mono fold-down target ("mid-only ≥ stereo − 3 dB"): with the intended night-bed correlation of 0.3 the mid level is about 4.9 dB under the stereo level, so the proposed threshold would fail the Ep 1-like bed; it stays a by-ear item | partly |
| B-23 | minor | `estimate_unique_samples` is uncalibrated | Accepted. A-UNIQ from the event log only | fixed |

Reviewer B also verified without issue: the 33 self-tests, the loudness and decay methods, the mic maths, the bob phase and intervals, `RigChanged`, the free keys, the internal mixer API in 6000.3.29f1 and the Unity behaviour statements.

### A§17.4 Review rounds

| Round | Date | What happened |
|---|---|---|
| Cross-check before the draft | 2026-12-06 | 48 conflicts between evidence files (X-01..X-48) resolved by the Lead in T22, plus L-01 (`crosscheck_resolution.md`) |
| Round 1 | 2026-12-06 | Reviewer A: 33 issues (8 major). Helper: 0 broken items, 1 note on LFS. Reviewer B: 23 issues (9 major). No critical issue |
| Answers (this version) | 2026-12-06 | 56 issues: 54 fixed, 2 partly (B-12, B-22), 0 rejected outright, 0 open. Helper: 1 wording note fixed, 1 note rebutted. All 17 major issues fixed |

There was no second review round: the reviewers have not read the fixes. The Lead re-checked these contested numbers himself before changing them: the mono / panned / dual-mono loudness (B-01), the Ep 6 clip length (A-14), the `eerie` rows of `scares.csv` (A-01, A-08), the R-E1-a trace before the big sting (A-22), the Ep 1 wood-set levels with a fixed window (B-12). Other reviewer numbers were taken over from the reviews where the cited CSV or evidence section showed them (A-06, A-07, A-09, A-15, A-19).

The largest change is B-01: it reverses a correction the Lead made in T22. Three Phase B numbers moved (step level R_E − 4.4 instead of − 7; night steps R_N − 6.3; anchor arithmetic −29.9 instead of −30.4); the anchor target itself (−30.0 ± 1.5 LUFS) did not.

### A§17.5 Sign-off criteria (research plan section 7)

| Criterion | Result | Basis |
|---|---|---|
| All critical and major issues fixed, or rejected with a reason the reviewer's evidence does not contradict | **met** | 0 critical; 17 major, all fixed (A§17.1, A§17.3) |
| Every claim has a label and a key; no [S] inside A§14 values or A§15 targets | **met** | labels added where Reviewer A found them missing (A-32); A§14 and A§15 contain no [S] (searched) |
| All required sections present; summary at most 10 points; "5 lines" box present | **met** | A§1-A§17; 10 summary rows; box at the top |
| Every figure has its script and regenerates | **met** | all 17 `fig_NN_*.py` were run on 2026-12-06: 17 of 17 completed; 15 PNGs came out byte-identical, fig 5 and fig 10 changed as intended (A-16, A-22) |
| `tools/test_audiometrics.py` passes | **met** | 33 tests, OK (2026-12-06; `audiometrics.py` was not changed) |
| Rule-5 file check prints nothing; `docs/fears-to-fathom-visuals/` unchanged | **met** | the `git ls-files … grep` of plan section 2.1 prints nothing; `git diff --stat` and `git status` on the visual folder are empty |
| Limits stated plainly in A§2 | **met** | no listening, no live capture, Ep 2-6 from recordings only, lossy and limited uploads |
| `PROGRESS.md` complete; open items listed at the end of A§17 | **met** | rows T0-T26 DONE; A§17.6 |

**Decision: signed off.** One point of form: plan section 7.1 asks for the reviewed draft as `report/draft_v1_reviewed.md`. The copy exists in the session drafts and has to be copied into the repository by the orchestrator, like the changelog (`changelog.md`).

### A§17.6 Not done / open items for Phase B

None of these is an error in the report. They are what Phase A could not settle.

**Needs the human (HUMAN_TODO)**

| Item | Why it is open | Effect if it stays open |
|---|---|---|
| H9: loopback recording of Ep 1 on Windows (`tools/human/record_ep1.md`), optional | no agent can run the game or capture audio | absolute levels of loud Ep 1 events stay file arithmetic (the public upload is limited at −10 dBFS); the "+5 dB" anchor rests on beds and steps only |
| Freesound downloads (login or API token) | originals are served only to a logged-in account; nothing was downloaded | the 79 candidates are unmeasured; 23 licences known only from search snippets; each file must be measured against its need and logged in CREDITS.md |
| By-ear list A§15.3 (18 items) | nobody listened | loudness comfort, cuts, step timing, voices and the real microphone are unjudged |
| Windows player audio (with H5) | no Windows machine | device behaviour unknown |
| H8: ElevenLabs account and plan | confirmed as "creator plan"; generated files still need CREDITS.md rows | none for Phase A |

**Open questions of fact**

- Composer: named on the wiki, no composer role in the Ep 2-4 credits; the Ep 1 credits roll was not read (conflict C9) [S].
- Whether the Ep 1 radio clips and TV video tracks contain speech (conflict C20).
- Whether Ep 1 ever shows the mic meter through an animation binding (A§11) [L that it does not].
- Ep 5: only commentary recordings, 76 s of usable bed, no clip-match table; every Ep 5 statement is [L] or [S]. Ep 6: 21 min of clipped clips from the start of the episode.
- Ep 2-6 footstep cadence: onset runs were never verified; not comparable with Ep 1.
- Music under walking in Ep 2-4 was not measured (only "no score credited").
- Which side of each `audioControl` strip is the quiet one is [L]; R-E1-b's night bed reads 2.1 dB above the file arithmetic, unexplained.
- `footsteps.csv` segment labels were corrected by lookup, not by a full re-run of `measure_footsteps.py` (X-44).
- Car level at the house in Ep 1 was not mapped; our car level is [ours].

**Open design decisions**

- Crouch step interval: Ep 1 1.24 s, our bob law 1.45 s at 0.75 m/s; a visual decision first, when a crouch exists.
- Menu music (need N21) has no candidate; N03 (night opening drone) and N19 (window knock) depend on ElevenLabs or a new search.
- The step level basis (−4.4 LU) is the median of five Ep 1 clips in two level groups (power mean −0.5 LU): judge the final step level by ear (A§15.3 #2).

**Engine checks that Phase B step 0 must make (S§14 R1-R5)**

- Audio rendering without a device in the Linux player (likely fine, B-21); the exact Step 0 tone.
- The internal mixer API by reflection, else the `FtfAudioBus` fallback.
- Pan law (A-PAN) and rolloff (A-ROLL) in Unity 6; whether unscaled-time scripts follow the capture clock.
- New code named by the review and not yet written: `LookLabViewer.SetScriptedInput`, stem muting in `FtfAudioRenderCapture`, the unparented `FtfListenerFollower`, two measuring helpers (cut time from `rms_envelope`, step statistics from the event log).

**Not re-reviewed.** The fixes of this version were not read by the reviewers (A§17.4). Each minor [ours] value that changed here (fade floor, drone position, peak-guard ceiling, timeline offsets) gets its DECISIONS.md line from the Phase B task that implements it.
