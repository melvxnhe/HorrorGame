# Interpretation of the Episode 1 files (T9, key F)

Episode 1, free itch build v1.1.2 (Unity 2018.4.14f1). Written by T9 (OPUS), 2026-12-05; saved by the orchestrator (subagents may not create .md files in this session; approved by the human).
**Numbering:** this file continues the F numbering of `findings_files.md` (F§1-F§8, T4-T6 facts) with **F§9-F§16** (interpretation), so existing pointers such as "F§5" or "F§8" stay valid.

**Inputs.** `clips.csv`, `sources.csv`, `listeners.csv`, `clip_refs.csv`, `clip_measurements.csv`, `clip_as_built.csv`, `clip_contexts.csv`, `audio_settings.md`, `scenes.md`, `verification.md` (this folder); `../code/scripts_analysis.md` (cited as **KS§n**; K§n without the S is the one-page summary `findings_code.md`; convention fixed in T22, crosscheck X-04), `../code/mic_system.md` (M), `../public/findings_public.md` (P).
**New numbers** come from two helper scripts (run with `python -I`, venv, no game data inside):
- `tools/files/source_geometry.py "<Data folder>"`: world positions of every listener camera, AudioSource and `TRIGGERS/` box from the scene Transforms, distances and the distance gain of Unity's rolloff. Output quoted below as "geometry".
- `tools/files/assets_interpret.py <evidence/files> <WORK/clips> [<WORK/audio/video>]`: short-term/momentary statistics, fades, event rise/fall, voice noise floors, loop ends, asset totals, and the mix-as-built table. Output quoted below as "interpret".
- The two TV soundtracks are not AudioClips (KS§8). For this task they were cut out of `sharedassets1.resource` at the offsets the VideoClip objects give (`yash` 124.4 s, `Ass production` 53.0 s; both H.264 + AAC-LC stereo 48 kHz, 317 kbps) into `WORK/audio/video/` (local only) and measured like the clips.

**Labels** (plan section 5): CONFIRMED = read in the files/code or measured by a script here; LIKELY = follows from those plus Unity behaviour or a fitting mechanism, not observed at run time; SPECULATION = everything else. Nobody listened to anything (plan section 6): "audible" below always means "predicted from numbers", never heard.

**Level conventions.** Clip level = T8 `lufs_level` (LUFS-I for clips ≥ 3 s, else K-weighted ungated), or, where stated, short-term (3 s) p50 for beds and momentary (0.4 s) max for events. *As built* = clip level + 20·log10(source volume × PlayOneShot scale) + distance gain (plan section 4). AudioListener.volume is 1.0 and never changed (KS§9), so it adds 0 dB. These are file arithmetic, not measurements of the game output.

---

## F§9 Signal flow without a mixer

```
 AudioClip (91; Vorbis/PCM, decoded to PCM at scene load, F§5)
   │   clip level varies 46 LU (F§12), no normalisation
   ▼
 AudioSource (85; 3 scenes)  ── pitch 1.0 (never set by code), Doppler level 1 (moving sources only)
   │   volume 0.0-1.0 (58 of 85 at 1.0) × PlayOneShot scale (0.2-1.0)        [sources.csv volume; KS§9]
   │   spatialBlend: 0 = 2D (24) │ 1 = 3D (57) │ 0.29-0.96 (4)               [sources.csv spatial_blend]
   │      2D path: stereo clip passes as stereo, pan2d 0
   │      3D path: rolloff Logarithmic (84) / Linear (1), min 1.0-11.97 m (0.84 m only on the unused 2D `Stove/click`), max 500 m,
   │               spread 0 → every channel panned to one point; no occlusion; no HRTF (no spatializer)
   │   bypass flags false, reverbZoneMix 1.0, but: 0 filters, 0 reverb zones   [audio_settings.md]
   │   output group: none (0 AudioMixer)
   ▼
 FMOD master inside Unity ── AudioManager volume 1.0, AudioListener.volume 1.0 (never changed), no pause
   │   32 real / 512 virtual voices, priority 128 on all sources, DSP buffer 1024
   ▼
 the one active AudioListener (camera of the active viewpoint rig) ── no effects on the listener
   ▼
 stereo output at the device rate (sample rate 0 = device), OS volume only
```

- **One listener at a time.** CONFIRMED: 10 listeners, all component-enabled, each on a rig camera (`listeners.csv` `object_path`, `enabled`); only the active rig's camera is active in the hierarchy (`active_in_hierarchy`: Bed rig at load in both gameplay scenes). The rig scripts switch rigs in one frame, old rig off then new rig on (`bedSwitch.fadeWait`, `sleepCamRaycast`, `sofaSwitch`, `homeworkDesk`, `bedSwitchDark` in WORK/decompiled), during the black hold of the 1 s / 0.5 s / 1 s fade (visual report §8.1). So the listener **jumps** to the new camera under black: 2D beds do not change, every 3D source jumps in level and pan on that frame (geometry: alarm clock 0 dB at the Bed camera 0.9 m away, −6.9 dB from the walking start 2.2 m away). LIKELY: the jump is masked by the black screen and by the 2D bed carrying on.
- **What "no mixer" means** (CONFIRMED unless marked):
  - *Ducking:* none. Nothing lowers the bed under a sting, a notification or the TV. The only "ducking" in the game is code calling `Stop()` on whole beds: at the exit door ≥ 3 s before the sting (5 sources), at the chase sting (7), at the ending (8) (KS§5.2-5.4). It is a mute, not a dip, and it is never undone.
  - *Reverb:* none at run time (0 reverb zones, 0 `AudioReverbFilter`). Every room impression is whatever the clip carries (F§12). All rooms of the house sound the same apart from distance.
  - *EQ / filters:* none (0 low/high-pass, echo, chorus, distortion components). All tone shaping is baked into the clips (e.g. the 8 kHz radio files, F§12).
  - *Master volume:* AudioManager 1.0, no settings menu, no PlayerPrefs volume key (KS§9, P§2). The player has only the OS volume. There is no limiter on the master: summed sources can exceed full scale. At the exit-door scare `jumpScare1` (1.0) + `glitchBeforeQuit` (0.7) start together; their sum peaks at **+1.54 dBFS** (true peak +1.58 dBTP, 0.4 % of samples above full scale; ad-hoc sum of the two decoded clips). LIKELY clipped at the device if the path after Unity is fixed-point.
  - *Static mix:* only three things change a source volume at run time: `audioControl` (bed 0.05 ↔ 0.2 evening, 0.02 ↔ 0.1 night), `soundManager` (two upstairs doors forced to 0.05), `alarmSoundFadeIn` (alarm 0 → 0.75 over ≥ 15 s) (KS§4.2, KS§9). Everything else is the serialized volume.
- **Unity's default 3D rolloff at the actual min distances.** Model (LIKELY: Unity/FMOD inverse-distance rolloff as documented, rolloff scale 1 in AudioManager): gain = min/d for d > min, 1 inside min; max distance 500 m never reached in the house. Distance gain in dB (interpret, "rolloff"):

  | minDistance (m) | sources | 1 m | 2 m | 4 m | 8 m | example (`sources.csv` path_id) |
  |---|---|---|---|---|---|---|
  | 1.00 | 47 | 0 | −6.0 | −12.0 | −18.1 | doors, blinds, radio, alarm, fridge doors, Scene-1-Dark fridge tone 9770 |
  | 1.19 | 1 | 0 | −4.5 | −10.5 | −16.6 | evening fridge room tone 9043 |
  | 1.56 | 1 | 0 | −2.2 | −8.2 | −14.2 | TV video sound 9042 (blend 0.956) |
  | 2.05-2.50 | 4 | 0 | 0 | −4.1 to −5.8 | −10.1 to −11.8 | chase figure 9784, stove 9018, glass 9758, doorbell 9751 |
  | 3.10-3.44 | 2 | 0 | 0 | −1.3 / −2.2 | −7.3 / −8.2 | intruder footsteps 9779, dog bark 9026 |
  | 6.0-7.7 | 5 | 0 | 0 | 0 | −0.4 to −2.5 | cars 9019/9032/9034/9052, police siren 9786 |
  | 11.97, Linear | 1 | 0 | 0 | 0 | 0 | `horror builder` 9760 (−0.33 dB even at 30 m: gain = (500 − d)/(500 − 11.97); corrected from −0.09 after the T19 check) |

  Reading: with min 1 m, a prop 4 m away is 12 dB down and one in the next room (6-8 m) 16-18 dB down; there is no wall occlusion, so the fridge is heard through floors by distance alone. Sources with a larger min distance (scare props 2-3 m, cars/siren 6-8 m) were set to carry: `glass shatter`, `doorbell`, the intruder and the chase sting lose only 4-11 dB at 4-8 m. `horror builder` is effectively a 2D sound: inside its 11.97 m min distance everywhere in the house, so the linear rolloff never acts and only 29 % of it is panned (LIKELY a deliberate "almost 2D" setting).
- **Spread 0 on stereo clips on 3D sources.** LIKELY (Unity: spread is the angle over which a multichannel clip's channels are spread; 0 puts all channels at the source position): stereo width is discarded and the clip becomes a point source panned by azimuth. It matters for the real-stereo clips played 3D: `kitchen_roomtone…` (corr 0.77, side/mid −8.6 dB), `car-drive` (0.75), `door_open_004` (0.77), `door_close_003` (0.89), `refrigerator open` (0.82), `dog bark long` (0.79), the TV soundtrack `yash` (0.25, blend 0.956) (`clip_measurements.csv` `stereo_corr`, `stereo_side_mid_db`; interpret "beds"). The other stereo files on 3D sources are dual-mono anyway (F§14). How Unity sums the two channels (sum or average) was not checked: level change 0 to +3 dB, SPECULATION. Practical effect: only the 2D beds and 2D stings are heard in stereo; the house itself is a set of mono points.

## F§10 2D vs 3D: the design rule

Count over the sources that actually play in v1.1.2 (KS§10 "no caller" list removed). CONFIRMED values (`sources.csv` `spatial_blend`, `clip_as_built.csv`), rule LIKELY (inferred from the pattern):

| 2D (spatialBlend 0): "in the head" | 3D (spatialBlend 1 or ≥ 0.9): "in the house" |
|---|---|
| beds: INSOMNIA (9050), darkScene (9778); menu music (5858); `horror builder` 0.29 is near-2D (F§9) | fridge room tone (9043/9770), cars (4), dog bark (9026), police siren (9786) |
| the player's body: footsteps and `little scared` on the player source (9055/9783), `hmm`/`hah` (book source 9046/9773, 2D), `burp` (9054), eating loop (9049) | appliances and props: alarm clock (9029), radio + click (9045/9047), TV on/off (9035) and TV video sound (9042, 0.956), stove/oven/ding (9018/9053), fridge doors (9025), water bottles (0.91-1.0), plate drop (9022/9787) |
| stings: `eerie strings` (9024), `small jumpscare` (9766), `eerie` + `glitchBeforeQuit` (9781), heartbeat (9769), exit-door `jumpScare1` (9768), ending music (9782) | doors (9036-9040, 9761-9764, exit door 9774), blinds (6 per scene) |
| UI and phone: notification (9020/9785), phone clicks (LeanPlaySound, default 2D), menu hover/click (5859/5860) | outside/house events of the scare chain: `glass shatter` (9758), `doorbell` (9751), intruder footsteps (9779), floor creak (9765), chase `jumpScare1` (9784) |
| odd one: `foodHereSound` at the sink (9023) is 2D | |

What this does to the picture (LIKELY, from the rule plus F§9):
- The **bed and the stings do not move** when the player turns or walks; they are the "score" layer. The **house** is a handful of mono points with 1/r level and simple stereo panning, no reverb, no occlusion, so localisation is left/right only and distance is level only.
- The **player's body is centred and close** (2D, dry, F§12): steps and breaths sit "in the head" like a first-person camera microphone.
- **Scares split in two kinds.** The two that should feel like "it is here" are 2D at full level (`jumpScare1` at the exit door, the window stare sting): they bypass distance and direction entirely. The events that should be located in the dark house are 3D with larger min distances (glass 2.37 m, doorbell 2.5 m, intruder 3.1 m, chase figure 2.05 m), so they carry through the house but still point somewhere. The chase sting is the only full-level scare that is 3D, and it gets louder as the figure runs at the player (−4.8 dB at the chase trigger 3.6 m away, 0 dB inside 2.05 m; geometry).
- **Few sources play at once.** In normal play at most about 4-8 sources sound together (bed, fridge, TV or radio, steps, one prop, one notification or sting); 32 real voices and priority 128 everywhere never come into play (LIKELY).

## F§11 The mix as built

**Distances assumed** (geometry, `source_geometry.py`): listener = the camera of the rig in use, or for the walking player an "ear" 1.41 m above the centre of the `TRIGGERS/` box where the event fires (box centres sit about 0.45 m above the floor; the walking camera is 1.86 m above it). Evening "quiet room" = on the `audioControl area 1` strip by the upstairs door (fridge 13.0 m away); "loud" = downstairs near the kitchen (fridge at an assumed 2-4 m); sofa camera to the TV video source 4.7 m; Bed camera to the alarm 0.9 m; night shatter heard from the HIDE-ROOM strip (glass 10.9 m); doorbell from the hide-room strip (7.0 m) or the `FootSteps is player here` trigger (4.7 m); intruder footsteps from their trigger (7.3 m); chase sting from the `Chase Trigger` (3.6 m). Bed = short-term p50, events = momentary max (interpret "mix").

| State | Bed (source volume → LUFS as built) | Fridge / room tone | Footsteps (wood, M max) | One-shots and stings (M max as built) | Ratio to bed (LU) |
|---|---|---|---|---|---|
| Menu | Drone 0.35 → **−28.9** | — | — | hover −27.3, click −21.4 | — |
| Evening start (Bed rig) | INSOMNIA 0.05 → **−48.2** (first 4.3 s of the clip are silent, F§13) | 13 m: −62.9 | — | alarm 0.75 at 0.9 m after the ≥ 15 s fade-in: **−13.7** (constant tone, 2-4 kHz) | alarm +34.5 |
| Evening, quiet room (door shut) | INSOMNIA 0.05 → **−48.2** | 13 m: −62.9 (inaudible) | 0.9: −45.7 … −35.3 | notification 1.0: −21.3 | steps +2.5 … +12.9; notif +26.8 |
| Evening, loud (door open / hall / downstairs) | INSOMNIA 0.2 → **−36.1** | 2 m: −46.6; 4 m: −52.6 | −45.7 … −35.3 | notif −21.3; downstairs doors 1.0 at 2-4 m: −24 … −32 | steps −9.6 … +0.8; notif +14.8 |
| Evening, sofa | INSOMNIA last value (0.2 if the player came through the hall: −36.1) | — | — | TV `yash` 0.667 at 4.7 m: **−29.8** (ST p50; `Ass production` −53.7, LRA 28); eating loop 0.12: −46.6 | TV +6.3 |
| Evening sting (`eerie strings`, 2D 1.0) | loud bed −36.1 (parents' room is reached through an open door) | — | — | **−32.5**, rise 0.6 s, peak at 1.4 s | **+3.6** (quiet bed: +15.6) |
| Night start (t < 82 s) | darkScene 0.02 → −58.6 from t = 5.5 s; `horror builder` 0.058 → **−43.6** (p95 −36.6, builds) | — | — | — | builder 15 LU over the night bed |
| Night, quiet (hide room) | darkScene 0.02 → **−58.6** | 13 m: −69.5 | 0.272: −56.1 … −45.7 | — | steps +2.5 … +12.9 |
| Night, loud | darkScene 0.1 → **−44.6** | 2 m: −53.2 | −56.1 … −45.7 | — | **steps −11.5 … −1.1** |
| Night window (mic stare / crouch look) | last value, LIKELY 0.1: −44.6 (the two ratios in this row rest on that LIKELY bed state) | — | (crouched, no steps) | `small jumpscare` 0.353: −23.0; `eerie` 0.7: −12.8; `little scared` 0.7: −26.0 | +21.6 / +31.8 |
| Night shatter (in the hide room) | 0.02: −58.6 | — | — | `glass shatter` 0.296 at 10.9 m: −31.3 | +27.3 |
| Doorbell (every 12-23 s after the shatter) | 0.1: −44.6 (0.02 in the hide room) | — | — | 7 m: −26.6; 4.7 m: −23.0 | +18.0 … +21.6 (quiet: +32) |
| Intruder steps / floor creak | 0.1: −44.6 | — | — | intruder at 7.3 m: −43.3; creak at 4.7 m: −49.2 | +1.3 / −4.6 |
| Exit-door scare | **cut** by `Stop()` ≥ 3 s before; only steps (night 0.272) and a running doorbell remain | cut | stop at the scare | `jumpScare1` 2D 1.0: **+0.7**; with glitch 0.7 (−17.5) sum +0.7, peak +1.54 dBFS | +45.3 over the loud bed it replaced (+59.2 over the quiet one) |
| Chase | **cut** at the sting (7 sources incl. doorbell) | cut | — | `jumpScare1` 3D at 3.6 m: **−4.1**, rising to +0.7 as the figure closes in | +40.5 … +45.3 over the bed that was cut |
| Caught | cut | cut | stopped | glitch 0.7: −17.5 (a 3 s swell); heartbeat 0.7: −13.2 | — |
| Ending | cut (8 sources incl. siren) | cut | — | ending music 0.7: ST p50 −20.3, M max −10.9 | — |

Interpretation:
- **Two-level bed with an instant jump.** CONFIRMED values: the bed switches between 0.05 and 0.2 (+12.0 dB) in the evening and 0.02 and 0.1 (+14.0 dB) at night, assigned on the next 0.02 s physics step, no ramp (KS§4.2). Geometry adds a detail: the four `audioControl` boxes are thin floor strips (1.16 × 2.94 m and 2.2-2.7 × 1.6-2.3 m, 0.1-0.17 m high) on the two sides of each upstairs door (player door at x 2.58 m, parents' door at z −4.28 m), not room volumes. The level is set only while the player stands on a strip and stays after leaving it. So the "quiet room" state needs the player to close the door while standing on the inner strip; closing it from further inside leaves the bed loud (LIKELY; which side is "inside" was not resolved from geometry and is left open). Expected sound: a whole-bed step of 12-14 dB, at the door, with no fade (LIKELY audible as a "switch").
- **The game is quiet in absolute terms.** As built, the evening bed sits at −48 / −36 LUFS, the night bed at −59 / −45 LUFS, footsteps at −36 to −56 LUFS momentary max. Only the alarm (−13.7), the TV (−29.8), the notification (−21.3) and the night stings (−23 to +0.7) come near common game loudness targets (EBU/ASWG around −23/−24 LUFS integrated). LIKELY the player sets a high OS volume and the big stings then arrive very loud. T17 (recordings, relative only) and the human loopback (key H) must check this; it is file arithmetic.
- **Scare-to-bed ratios from the files, design state** (event M max − bed ST p50, LU; interpret; the bed state is the one the design implies. R§1 and `scares.csv` `file_ratio_lu` give the *as-played* file arithmetic for the bed actually present in R-E1-a: eerie 26.7, small jumpscare 15.6, jumpScare1 36.5 LU; naming fixed in T22, X-03): evening sting +3.6 (loud bed) / +15.6 (quiet bed); mic-stare sting +21.6; crouch-look `eerie` +31.8; doorbell +18 to +22; shatter in the hide room +27.3; exit-door `jumpScare1` **+45** over the loud night bed that was cut 3 s before (+59 over the quiet one); chase +40 to +45. The night scare set is **20-45 LU over the bed**, the evening sting barely clears it. The biggest ratios come with a **pre-dip to silence by code** (beds stopped ≥ 3 s before the exit-door sting), CONFIRMED by code (KS§5.2).
- **Footsteps.** Evening steps (0.9) sit around the loud bed (−9.6 to +0.8 LU) and above the quiet bed. **Night steps (0.272, −10.4 dB vs evening) sit 1-12 LU under the loud night bed**, in the same band (wood steps and both beds have most energy in 60-250 Hz: wood centroid 206-291 Hz, night bed 198 Hz; `clip_measurements.csv` band columns). LIKELY masked in the loud night state, audible only in the quiet room. Whether this is a deliberate "creep quietly" choice is not stated anywhere (SPECULATION). The 5 wood clips themselves differ by 10.4 LU in momentary max (10.6 LU in K-weighted clip level, `clip_as_built.csv`) (FOOT 1/3 at −35, FOOT 4/6/7 at −43 to −45 momentary max; FOOT 1/3 also band-limited at 5.6/7.5 kHz vs ~20 kHz for 4/6/7, LIKELY two recording sources), so with uniform random choice 2 of 5 steps are much louder than the other 3 (CONFIRMED numbers; audible unevenness LIKELY).
- **Upstairs doors are nearly silent**: forced to 0.05 (−26 dB) by `soundManager`, so their one-shots land at about −45 to −48 LUFS before distance, below the quiet evening bed (`clip_as_built.csv` rows `door_open_004`/`door_close_003`, `volume_basis = script_override`). LIKELY a fix for door sounds being too loud next to the player's room; the result is that the doors that matter most in the scare chain (player and parents' doors) are the quietest props in the game.
- **The chewing loop** (2D, 0.12) sits at −46.6 LUFS: 10 LU under the loud evening bed but it does not stop when the player leaves the sofa (P§4, KS§3); in the quiet room it is at the bed's level.

## F§12 Baked processing in the clips

All measured by T8 (`clip_measurements.csv`) or by interpret ("events", "voice", "beds"). Nobody listened.

- **Player vocalisations (`hmm`, `hah`, `burp`, `hesitation1-7`, `little scared…`) are dry, close and unprocessed.** CONFIRMED measures: all are stereo files with identical channels (corr 1.000, side/mid −37 to −47 dB: dual-mono), 44.1 kHz; noise floor −47.5 to −62.6 dBFS, peak-to-floor 35-56 dB; full bandwidth (hf cutoff 12.6-21.7 kHz); no clipping; energy falls 20 dB within 0.09-0.43 s after the peak; Schroeder T20 not measurable for most (tail < 35 dB above the floor) and 0.09-0.71 s where it is. LIKELY: one mono, close-mic recording session with an audible noise floor, no reverb, no EQ, no gate, exported as stereo. 80-250 Hz holds most energy (−0.3 to −3 dB of total) for the voiced clips, < 80 Hz is −20 to −37 dB: no sign of heavy low-cut, no sign of rumble either.
- **The creature "hello" voices are band-limited and clipped** (unused in v1.1.2, KS§5.1): `HELLO DADA` hf cutoff 10.0 kHz, 40 clip runs, digital-silence gaps (floor −128 dBFS: edited); `creepy hello placeholder` cutoff 8.6 kHz; `hello grandpa jumpscare` cutoff 6.2 kHz, 221 clip runs, crest 10.9 dB, LUFS −7.1. LIKELY processed (low-passed, driven into clipping) before import.
- **Stings carry long baked tails and baked clipping.** `jumpScare1`: rise 81 ms, peak at 0.25 s, −20 dB after 2.0 s, −40 dB after 3.1 s, T20 3.95 s, 39 clip runs, true peak +0.37 dBTP, near-mono (corr 0.995), mid-centred (centroid 1.17 kHz, 1.6 % of energy below 250 Hz). `eerie`: rise 57 ms, T20 5.0 s, width corr 0.70. `small jumpscare`: rise 24 ms, T20 4.7 s, wide (corr 0.34), a low hit (87.5 % of energy below 250 Hz, centroid 129 Hz). `glass shatter`: rise 4 ms, T20 10.6 s (debris), true peak +2.15 dBTP. `doorbell`: rise 4 ms, T20 8.0 s. LIKELY: the tails (4-5 s T20 on 3-5 s clips) are reverb or designed decay baked into the assets; with no reverb at run time, these tails are the only "space" the scares have. Separating "reverb" from "designed decay" is not possible from the clip alone (T17 compares with recordings, plan section 4).
- **Slow stings.** `glitchBeforeQuit` (mono, cutoff 8.2 kHz) swells for 3.0 s to its peak at 3.7 s; `eerie strings` rises over 0.6 s and peaks at 1.4 s; heartbeat is sub-bass (centroid 49 Hz) peaking at 2.6 s. CONFIRMED.
- **Radio = baked telephone band.** `radio 1`/`radio 2` are 8 kHz mono files: nothing above 4 kHz (presence/air −138 dB), most energy 250 Hz-2 kHz; the band-limit lives in the asset, not in a filter (KS§8). `radio gloomy sunday rev` is a full-band, near-mono stereo song (corr 0.985) with 30 clip runs and LRA 17 LU; whether "rev" means reverb is unknown (SPECULATION).
- **Beds are real stereo, dark, and not dual-mono.** INSOMNIA corr 0.84 (side/mid −10.7 dB), darkScene corr 0.30 (−2.4 dB, very wide), menu Drone corr −0.14 (+1.0 dB, partly out of phase: a mono fold would cancel much of it; it is 2D, so it is never folded in the game), `horror builder` 0.54. Spectral balance (dB of total power, interpret "beds"): INSOMNIA sub −5.4, bass −2.4, presence −40, air −62, centroid 175 Hz, nothing above about 6 kHz within 40 dB of 1 kHz; darkScene centroid 198 Hz, bass −1.2. **86-88 % of the energy of the two gameplay beds is below 250 Hz** (INSOMNIA 86.4 %, darkScene 87.8 %; menu Drone 94.2 %, `horror builder` 60.2 %; mean of the four 82 %, the number in fig_05). Stings sit higher: share below 250 Hz `jumpScare1` 1.6 %, `eerie` < 0.1 %, `doorbell` 0.3 %, `glass shatter` 12 %, with centroids 1.0-3.3 kHz; exceptions are the low hit `small jumpscare` (87.5 %) and the heartbeat (sub). LIKELY effect: stings and props do not compete with the bed in frequency; the bed is felt as a low rumble rather than heard as detail.
- **Room tone and appliances.** Kitchen room tone: steady (LRA 0.6), corr 0.77, centroid 291 Hz. Alarm: steady tone, all energy at 2-4 kHz (upper-mid −0.2 dB), dual-mono. Police siren: mono 22.05 kHz, 0.5-2 kHz. CONFIRMED.
- **Loudness spread: no normalisation.** CONFIRMED: clip levels span −48.6 to −2.7 (all 91, SD 9.5 LU, median −28.2); within categories: footsteps 13.8 LU, scares 34.8, voice 34.7, ambience 30.0, foley 21.1. Peaks: 11 clips at ≥ −0.1 dBFS, 38 below −12 dBFS; 11 clips have true peak > 0 dBTP; 5 have clipping runs (`hello grandpa jumpscare` 221, `HELLO DADA` 40, `jumpScare1` 39, `radio gloomy sunday rev` 30, `horror builder` 1). Neither peak nor loudness normalisation was applied; source volumes do the mixing (F§11).

## F§13 Loop quality (sources with `loop = true` that play)

From `clip_measurements.csv` (`lead_silence_s`, `trail_silence_s`, `loop_seam_*`) and interpret ("loops", fades = time below p50 − 10 LU momentary at the ends):

| Loop (source, volume) | Defect at the wrap | Period | Predicted consequence |
|---|---|---|---|
| INSOMNIA evening bed (9050, 0.05/0.2) | **fade-out of about 25 s** (momentary −32 → −38 LUFS clip level, then to silence), **6.66 s of digital silence** (trail 2.37 + lead 4.29 s), fade-in about 2 s | every 440 s | the evening bed **drops out for about 30 s every 7.3 min**, with 6.7 s of true silence; also the first 4.3 s after scene start are silent. CONFIRMED in the file; LIKELY clearly noticed in the loud state, subtle in the quiet state |
| darkScene night bed (9778, 0.02/0.1) | last ≈ 10 s near silence (momentary −65 to −81 LUFS, one bump at −44), then restart at full level (first 50 ms −16 dBFS vs last 50 ms −87 dBFS; sample jump 0.156 FS; seam step 70.6 dB, jump_z 45) | every 119 s | a **10 s hole followed by a hard attack with a click** every 2 min; at volume 0.1 the step is about −36 dBFS. LIKELY audible as a recurring "event" in a quiet scene |
| kitchen room tone (9043 / 9770, 3D) | 0.5 s fade then **1.14 s digital silence** at the end | every 274 s | the fridge hum stops for about 1.6 s and restarts; LIKELY noticed only near the kitchen (−4.5 dB at 2 m), inaudible upstairs (−63 LUFS) |
| eating loop (9049, 0.12) | level step −3.6 dB, small jump (0.0025 FS) | every 121 s | mild bump in the chewing |
| radio 1 (9.6 s) / radio 2 (60.5 s) | radio 1: jump 0.0148 FS, slope break (seam not seamless); radio 2: seamless | 9.6 s / 60 s | radio 1 LIKELY clicks every 9.6 s |
| radio song (154 s) | ends at −67 dBFS, restarts at −53 dBFS | 154 s | a song restarting: expected, no defect |
| police siren (9786) | level step −4.6 dB, jump 0.044 FS, slope_z 14.8 | every 10 s | LIKELY a click per cycle, but 100 m away (−25 dB distance gain) |
| alarm loop (9029), menu Drone (5858) | seamless (`loop_seam_seamless = True`) | 67 s / 118 s | none |

Non-looped: `horror builder` (81.8 s, no loop flag) ends and is not restarted (KS§4.1): the night "music" stops at t ≈ 82 s, leaving the 0.02/0.1 bed alone. Its last 19.9 s fade out (interpret "beds" `out_s`).

## F§14 Asset stats (for the report section "Asset stats")

CONFIRMED (`clips.csv`, `findings_files.md` F§5, interpret "assets"):

| Item | Value |
|---|---|
| Clips | 91 (87 referenced: 53 in both gameplay scenes + 13 only in Scene 1 + 18 only in Scene 1 Dark + 3 only in the menu; 4 `generic*` in `resources.assets` unreferenced, FPE-kit defaults that never load, KS intro) |
| Total duration | 1929.8 s (32.2 min); 10 clips ≥ 60 s hold 79 % of it |
| Length histogram | < 0.5 s 29, 0.5-1 s 16, 1-3 s 12, 3-10 s 14, 10-60 s 10, ≥ 60 s 10 |
| Compressed size | 66.96 MB |
| Codecs | Vorbis 86, PCM 5 (Grass_01-04, Concrete-01, 96 kHz mono), ADPCM/MP3/AAC 0 |
| Vorbis bitrate (clips > 3 s) | median 311 kbps, 26-484 kbps (the 26 kbps are the 8 kHz radio files) |
| Load type | DecompressOnLoad 87, CompressedInMemory 4 (the unused `generic*`), Streaming 0; preload on all 91, load-in-background off on all 91 |
| Decoded PCM in RAM | **334 MB** if all DecompressOnLoad clips are decoded to 16-bit (Scene 1 file 230 MB, Scene 1 Dark 82 MB, menu 23 MB); the INSOMNIA bed alone 77.6 MB, kitchen room tone 52.6 MB |
| Sample rates | 44.1 kHz 46, 48 kHz 36, 96 kHz 5, 32 kHz 1, 22.05 kHz 1, 8 kHz 2 |
| Channels | stereo 61 (of which **30 dual-mono** and only 22 with corr < 0.9), mono 30 (all 19 footsteps, the 2 radio files, siren, glass, glitch, doorbell, intruder steps, alarm off, clicks 1-2, oven ding) |
| Categories (name-based) | ambience 6 / 548 s; music 7 / 794 s; voice 14 / 247 s; phone/TV/radio 5 / 226 s; foley 21 / 65 s; scare 8 / 37 s; footsteps 19 / 5.9 s; UI 11 / 6 s |
| Not in `clips.csv` | 2 TV soundtracks inside VideoClips (AAC stereo 48 kHz, 317 kbps; 124.4 s and 53.0 s) |
| Per-category mix of formats | footsteps: PCM 96 kHz and Vorbis 48 kHz inside one set (Concrete-01 vs 02-05); voice: all stereo dual-mono 44.1/48 kHz; ambience: 22.05/44.1/48 kHz; foley: 32/44.1/48 kHz |

Import-setting inconsistencies (CONFIRMED; consequences LIKELY):
- Long beds and music (440 s, 274 s, 154 s, 121 s, 118 s) are **DecompressOnLoad + preload, not Streaming**: about 334 MB of PCM decoded at scene load on the main thread (load in background off). Expected: long load hitches and high memory; no audible effect.
- **30 stereo files carry identical channels**: twice the memory for no width; on 3D sources the width is discarded anyway (F§9).
- **Six sample rates** and mixed codecs inside one footstep set; 96 kHz PCM for 0.29 s grass/concrete steps that can never play (no collider has those PhysicMaterials, KS§2.4).
- All clips keep the deprecated legacy 3D flag (default; no effect in 2018.4, LIKELY).
- Unused assets ship: 4 `generic*`, `creepy hello placeholder`, `HELLO DADA`, `hello grandpa jumpscare`, the Freesound tremolo (`g_father_fixed`, inactive), `Grandpa walking up` copy of `eerie strings`, the night `eating` loop, grass and concrete step sets, hesitation 1-7 (unreachable branch) (KS§5.1, KS§6).

## F§15 Third-party and placeholder content (facts from names)

CONFIRMED as names in `clips.csv` and VideoClip `m_OriginalPath`; origin beyond the name is not checked, and no judgement is made here. Our recreation must use its own licensed sounds (CLAUDE.md rule 5; credits in `CREDITS.md`).

| Asset | What the name shows | Plays in v1.1.2 |
|---|---|---|
| `y2mate.com - INSOMNIA - Dark Hallway (Horror Ambience…)_<YouTube video id>` | file saved through the y2mate YouTube downloader; a YouTube video title and id | yes: the evening bed (9050) |
| `370937__inspectorj__horror-violin-tremolo-cluster-b` | Freesound naming: sound id 370937, user inspectorj | no (inactive `g_father_fixed`, 9752) |
| `SW011_Alarms_Siren_High-Pitch_Constant-Tone_High-Rate_8` | sound-library catalogue naming | yes: alarm clock |
| `radio gloomy sunday rev` | the song title "Gloomy Sunday" | yes: 3rd radio switch-on |
| `kitchen_roomtone_with_refrigerator_002`, `door_open_004`, `door_close_003`, `WOOD FLOOR FOOT n` (1,3,4,6,7), `Carpet-0n`, `Grass_0n`, `Concrete-0n` | library or pack numbering (gaps in the wood numbers) | yes (room tone, doors, wood, carpet) |
| `Drone Fluttering Madness` | a track-style title | yes: menu music |
| `creepy hello placeholder`, `ending music placeholder` | "placeholder" in the name | ending music yes (ending); creepy hello no |
| `generic*` (4) | defaults of the FPE kit scripts (KS intro) | no |
| TV VideoClips `yash`, `Ass production` (paths under `Assets/Sounds/Scene 1/TV/`) | video files with their own soundtracks; content not checked | yes, when the TV is on |

## F§16 Implications for the recreation (input for T20)

Each line: **keep / improve / drop**, the value, and the reason. Values are Ep 1 file facts unless marked "our choice". Absolute levels are to be confirmed by T17/H before they become targets.

**Structure**
- **Keep** Unity built-in audio, no middleware, no spatializer plugin, stereo panning only (F§1, F§9). Reason: the character comes from simple 2D/3D panning and 1/r level; nothing in it needs HRTF.
- **Improve** a minimal AudioMixer with groups only for user volume (master, ambience, effects, music) and **no** snapshots, ducking or effects (our choice). Reason: Ep 1 has no volume control at all (F§9, P§2); the groups keep the static, unducked character while giving players a slider.
- **Keep** a static mix: per-source volumes, no dynamic ducking; beds are muted by hard `Stop()` only before the big scares (F§9, KS§5).
- **Keep** the 2D/3D rule (F§10): beds, player body (steps, breaths, eating), stings, phone/UI = 2D; props, appliances, doors and located scare events = 3D, Logarithmic rolloff, min distance 1 m for props, 2-3 m for located scare events (glass, doorbell, intruder, chase figure), 6-8 m for vehicles; max distance irrelevant. No reverb zones, no occlusion.
- **Keep** few simultaneous sources (about 4-8). Reason: the sparse picture is part of the dread; no voice management needed.

**Beds**
- **Keep** a quiet, dark, wide-stereo 2D bed: ≥ 85 % of energy below 250 Hz, little above 4-6 kHz, corr 0.3-0.85 (F§12).
- **Keep** the two-level bed tied to the player's room door: +12 dB evening (0.05 ↔ 0.2), +14 dB night (0.02 ↔ 0.1) (KS§4.2). **Improve** the instant step to a short ramp (our choice: 0.5-1.0 s) and use room volumes instead of floor strips, so closing the door anywhere in the room works (F§11).
- **Keep** the night-opening drone that plays once over the first 82 s (near-2D, 0.058, F§9) and then leaves the bare bed.
- **Drop** loop gaps and fades in loop assets: INSOMNIA's 6.66 s silence plus ~25 s fade every 440 s, darkScene's 10 s hole + click every 119 s, the room tone's 1.14 s silent tail (F§13). Target: seamless loops (seam check with `audiometrics.loop_seam`).

**Footsteps**
- **Keep** 2D steps on the player, 2 steps per head-bob cycle (walk 0.74 s, sprint ≈ 0.6 s, crouch 1.24 s; KS§2.3), 5 clips per surface, wood + carpet.
- **Improve** selection to no immediate repeat and level-match the set (Ep 1 wood clips span 10.4 LU, F§11); small random pitch/volume (our choice, e.g. ±3 % pitch, ±1.5 dB) only if the human judges the Ep 1 repetition too obvious.
- **Improve** night step level: Ep 1's 0.272 (−11.3 dB) puts steps 1-12 LU under the loud night bed in the same band (F§11). Choose by ear (human) whether steps stay barely audible on purpose; flag as a by-ear item for A§15.
- **Drop** unreachable surface sets and 96 kHz PCM steps; every walkable collider gets a surface (Ep 1 has silent carpets and outdoor ground, KS§2.4).

**Scares**
- **Keep** sparse 2D stings far above the bed: night ratios +20 to +45 LU (momentary max over bed short-term p50), exit-door sting +45 LU after a code-made silence of ≥ 3 s (F§11). Keep the pre-dip: stop the beds ≥ 3 s before the biggest sting.
- **Keep** fast attacks (rise 4-81 ms) and long baked tails (T20 4-5 s) in the sting assets, mid-band centred (centroid 1-3 kHz), so they cut through a low bed (F§12).
- **Keep** located 3D scare events (glass, doorbell every 12-23 s, intruder steps) with min distance 2-3 m.
- **Improve** the evening sting: Ep 1's `eerie strings` peaks only +3.6 LU over the loud evening bed (F§11); decide by ear whether that subtlety is wanted.
- **Drop** clipping: asset true peak ≤ −1 dBTP; final mix true peak ≤ −1 dBTP at the biggest sting (Ep 1: +1.54 dBFS sum at the exit door, F§9). A limiter on the master group is our choice; it does not change the static character.
- **Drop** per-frame `Play()` restarts (floor creak, evening sting; KS§2.5, KS§5.5).

**Voice and props**
- **Keep** dry, close, mono player vocalisations without reverb (F§12); **improve** the noise floor (Ep 1: −47 to −63 dBFS) to below −70 dBFS unless the human wants the "home mic" texture.
- **Keep** baked band-limits for radio/phone voices in the asset (Ep 1: 8 kHz files, nothing above 4 kHz), not a run-time filter.
- **Keep** the TV/radio as the loudest continuous sources in their rooms (TV about 6 LU over the bed on the sofa, F§11), 3D, mono point.
- **Keep** the alarm fade-in opening (Ep 1: linear amplitude 0 → 0.75 in ≥ 15 s, KS§9; at the bed it ends 34 LU over the quiet bed). **Improve** to a fade linear in dB if the first seconds jump too fast (by ear).
- **Improve** upstairs door one-shots: Ep 1 forces them to 0.05 (−26 dB), below the quiet bed (F§11); set door levels per door by distance instead.

**Assets**
- **Drop** third-party rips, unlicensed songs and placeholders (F§15): own recordings, CC0 or CC-BY with entries in `CREDITS.md`.
- **Improve** import settings: one rate (48 kHz), mono for every 3D source, footsteps and voice (no dual-mono stereo), real stereo only for 2D beds and music; long beds and music (> 30 s) Streaming or Compressed In Memory, short effects Decompress On Load; Vorbis quality high enough that the codec is inaudible (Ep 1 median 311 kbps).
- **Improve** loudness hygiene: level-match each category before import (Ep 1 spreads 14-35 LU per category, F§12), so source volumes express intent rather than repair.

---

## Not done / open
- **Room sides of the `audioControl` strips** were not resolved: geometry gives the strip positions on both sides of each upstairs door, but which side is the room (and how the Bed camera at x 0.12 m relates to the door at x 2.58 m) needs a floor plan or a recording (T16/T19). The "quiet room" reading stays LIKELY (KS§4.2).
- **Unity's stereo-to-mono summing for spread 0** (sum vs average, level change) and the exact 3D pan law were not tested (no editor run here); labelled LIKELY/SPECULATION.
- **Distances for the walking player** are trigger-box centres plus 1.41 m, or assumed 2-4 m for the kitchen; real positions vary. Each number in F§11 states its distance.
- **TV soundtracks** were extracted locally and measured for level/spectrum only; their content (speech, music) is unknown (nobody listened).
- **As-built levels are arithmetic**: clip measures + volume + rolloff model. They need checking against recordings (T17, relative only) and a loopback recording (H) for absolute values.
- Reverb vs designed decay in the sting tails cannot be separated from the clips alone (plan section 4: compare with recordings in T17).
