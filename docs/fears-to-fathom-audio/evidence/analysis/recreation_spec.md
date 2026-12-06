# Recreation spec and Phase B acceptance targets (T20, key S)

Written 2026-12-06 by T20 (OPUS). Input for A§14 (recreation guide) and A§15 (acceptance targets).
Revised 2026-12-06 by T22 (Lead) after the cross-check: basis tags and metrics (X-16, X-18…X-21, X-24…X-26, X-46), the K/KS pointer
convention (X-04), and one target value: the evening step level in renders (S§5.5, A-FEET-E) now includes the mono pan law (L-01).
Revised 2026-12-06 by T26 (Lead) after the reviews (report A§17): B-01 reverses L-01 (steps R_E − 4.4, anchor arithmetic −34.9); B-02…B-09 change
S§2, S§10.2 and S§11 (leaf stems by muting, `Underscore` leaf, night timelines after the drone, envelope-based timing, unparented
listener, scripted walk input, exact Step 0); the minor issues B-10…B-23 and A-01, A-04, A-11, A-13, A-15, A-27, A-33 are folded in.
Target project: Unity 6000.3.29f1, Built-in pipeline, built-in Unity audio (FMOD inside Unity, no middleware), free assets only,
new reusable package `Assets/FtfAudio/`, demo integration into the existing Look Lab scenes through the generator code only.

**Evidence keys** (plan section 2.3): F = `evidence/files/findings_assets.md` (F§9-F§16) + `findings_files.md` (F§1-F§8) + the file
CSVs; K = `evidence/code/findings_code.md` (K§1-K§9), **KS§n(.m)** = section n(.m) of `scripts_analysis.md` (T22, X-04: one convention in every file); M = `evidence/code/mic_system.md`;
R = `evidence/recordings/findings_recordings.md` (+ `scares.csv`, `footsteps.csv`, `ep1_file_check.csv`, `measurements.csv`, `reuse.csv`);
P = `evidence/public/findings_public.md`. Project code is cited by file name.

**Value tags.** Every value carries one of:
- **[Ep1]** = as Episode 1 (itch v1.1.2), with its evidence key and the label from that evidence ([C] / [C rec] / [L]).
- **[ours]** = our own design choice, with the reason. No [S] value from the evidence is used as a target; where Ep 1 is uncertain, the value is ours.

**Level conventions.** Ep 1 levels are the file arithmetic of F§11 (clip level + 20·log10(volume) + distance gain), confirmed by the
recordings to within 0.1 dB for every measurable step (R§1). Beds = short-term (3 s) p50, events = momentary (400 ms) max, as in F§11 and
`audiometrics.scare_to_bed`. "LU over the bed" = event momentary max − bed short-term p50.

Sections: S§1 package and assemblies · S§2 mixer · S§3 source presets · S§4 ambience · S§5 footsteps · S§6 stings, scares, UI events ·
S§7 voice · S§8 microphone · S§9 import settings · S§10 Look Lab integration and keys · S§11 Phase B acceptance targets ·
S§12 by-ear list · S§13 free-sound needs (input for T21) · S§14 risks · S§15 what not to add · Not done / open.

---

## S§0 The absolute anchor (decided first, everything else is relative)

Ep 1 is quiet in absolute terms and has a very large range: evening bed −48 / −36 LUFS, night bed −59 / −45, footsteps −36 to −56, the
exit-door sting +0.7 LUFS momentary with a summed sample peak of +1.54 dBFS (F§9, F§11). The recordings confirm the arithmetic (R§1).
A whole R-E1-a playthrough is −21.0 LUFS in the upload, i.e. about −29.3 LUFS at file scale (chain offset +8.3 dB, R§1; a lower bound,
the upload's limiter held the stings down by up to 18 dB, R§0).

**Decision [ours]: master offset G = +5.0 dB over the Ep 1 file arithmetic, every relation inside the mix kept, the biggest sting capped by
the true-peak rule.**

| Anchor | Value | Why |
|---|---|---|
| Evening walk route render (loud bed zone, steps, room hum, no events, S§11 render AR-E-walk) | **LUFS-I −30.0 ± 1.5** | Ep 1 bed + steps + hum computes to −34.9 LUFS (F§11 numbers: bed −36.1; steps −41.6 = energy of the five evening wood clips as built averaged over the 0.74 s step cycle (power mean −36.6, `clip_as_built.csv`, × duty cycle 0.238 s / 0.74 s = −5.0 dB; T22, X-18); hum at 3 m about −50); +5 dB gives −29.9. No mono-2D correction: the −2.95 dB of R§1 is a per-channel amplitude gain, and in LUFS a mono clip panned −3 dB to both channels reads at its 1-channel file level (T26, review B-01) |
| Night loud bed R_N | −39.6 LUFS ST p50 | Ep 1 −44.6 (F§11) + 5 |
| Full-session integrated (a future game) | about −24 LUFS (estimate, not a Phase B target) | Ep 1 whole run −29.3 at file scale + 5; lands at the console guideline of −24 LKFS (ASWG-R001) without compressing anything |
| Biggest sting | momentary max −8 ± 1 LUFS, true peak ≤ −1.0 dBTP | the −1 dBTP rule (F§16 "drop clipping") is the hard ceiling; a designed sting with a peak-to-momentary ratio of ≥ 7 dB lands at −8 |

Why not Ep 1's absolute level (G = 0): the quietness is partly an artefact of a game with no master control and no normalisation
(F§9, K§8, P§2); players compensate with the OS volume (F§11 [L]). Why not −23 LUFS for walking: that is +11 dB, so the night stings would
have to lose 11 dB of their 20-45 LU ratio (F§11) or be crushed by a limiter. +5 dB keeps every ratio of Ep 1 except the very top one
(exit-door sting: Ep 1 +45 LU over the cut night bed; ours about +31.6), which is still inside the cross-episode measurements where nothing
was limited (Ep 3 20.7-30.0 LU, Ep 4 11.5-25.3 LU; R§3).

Reference levels used below: **R_E = −31.1 LUFS** (evening loud bed, ST p50), **R_N = −39.6 LUFS** (night loud bed, ST p50).

---

## S§1 Package, assemblies, folder layout

```
Assets/FtfAudio/                         reusable audio package (rule 8: never references Assets/LookLab/)
  Runtime/   FtfAudio.asmdef             refs: FtfLook (FtfHeadBob step event, FtfRigSwitcher, FtfViewpointRig); nothing else
    FtfAudioMath.cs                      pure maths (dB, ramps, mic law, no-repeat pick, step crossing): unit-testable outside Unity
    FtfAudioCue.cs                       ScriptableObject: clips[], mixer group, source preset, gainDb, pitch/gain jitter, noRepeat
    FtfAudioSourcePreset.cs              ScriptableObject: the S§3 values; Apply(AudioSource)
    FtfAudioPlayer.cs                    one-shot pool (2D and positioned), PlayCue(cue, pos?) -> handle; writes FtfAudioEventLog
    FtfAmbienceProfile.cs                ScriptableObject per time of day (S§4)
    FtfAmbienceController.cs             2D bed with two levels + ramp, night drone schedule, positional loops, snapshot calls
    FtfAudioZone.cs                      axis-aligned box -> bed level Quiet/Loud, tested against the LISTENER position (no physics)
    FtfVehicleSpawner.cs                 cars passing on a line (S§4.4)
    FtfFootsteps.cs, FtfFootstepSet.cs, FtfSurfaceMap.cs   (S§5)
    FtfStingDirector.cs                  pre-dip, sting, death stack, restore (S§6)
    FtfListenerFollower.cs               the one AudioListener follows the active rig (S§10.2)
    FtfMicInput.cs, FtfMicTrigger.cs     (S§8)
    FtfAudioEventLog.cs                  CSV log of every cue played (t, cue, clip, gainDb, pitch, position, group, surface)
    FtfAudioRenderCapture.cs             AudioRenderer -> 48 kHz float WAV, frame-locked (S§11.1)
  Editor/    FtfAudio.Editor.asmdef      refs: FtfAudio (+ FtfLook only if a builder needs it)
    FtfAudioSetup.cs                     AudioManager validator/setter (S§9.1), ValidateBatch like FtfProjectSetup
    FtfAudioMixerBuilder.cs              builds FtfAudioMixer.mixer (S§2, risk S§14 R5)
    FtfAudioImportRules.cs               AssetPostprocessor: import settings by folder (S§9)
    FtfAudioAssetCheck.cs                batch check of every clip against S§11.3 (calls nothing outside Unity; the WAV checks run in Python)
  Mixer/     FtfAudioMixer.mixer
  Presets/   source presets, cues, FtfAmbience_Evening/_Night, FtfSurfaceMap, PhysicMaterials FtfSurface_Wood/_Carpet/_Grass/_Paving
  Audio/     Ambience/, Foley/Footsteps/<Surface>/, Foley/Props/, Stingers/, UI/, Voice/, Music/   (LFS; every file in CREDITS.md)
  README.md                              how to reuse
```

- **One-way reference [ours]:** FtfAudio → FtfLook; FtfLook and FtfLook.UI never reference FtfAudio. The only FtfLook change is the step
  event in `FtfHeadBob` (S§5.1), a plain C# event with no audio type in it. FtfLook.UI gets one generic widget `FtfLevelMeter` (S§8.5)
  that takes a 0-1 value; it knows nothing about audio.
- **Demo glue** lives in `Assets/LookLab/` (assembly `LookLab` adds a reference to `FtfAudio`; `LookLab.Editor` too): key handling,
  the overlay's audio lines, the render scenarios. Rule 8 in assembly terms: `FtfAudio*` never references `LookLab*`.
- `.gitattributes`: `*.wav *.ogg *.flac *.mp3` are already LFS (checked). Add `*.mixer text eol=lf merge=unityyamlmerge` [ours: the mixer
  is Unity YAML like `.asset`].

---

## S§2 Mixer layout

Ep 1: zero AudioMixer, zero filters, zero reverb zones; mixing is per-source volume only; no ducking; the only "ducking" is `Stop()` on
whole beds before the big scares; scene loads cut everything (F§1, F§9, K§8, KS§9). [C]

**Decision [ours]:** one AudioMixer with groups for categories, **no effects anywhere**, and snapshots used only to reproduce Ep 1's hard
cuts (pre-scare `Stop()` lists, death, scene-load-like menu cut). Reasons: the groups give the human a familiar editing view, exposed
volumes for a later options menu (Ep 1 has none; Ep 3/4 players ask for sliders, P§2 [L]) and per-category stems for the Phase B renders
(S§11). Snapshots replace `Stop()` because the Look Lab must be able to undo a cut (debug keys); the cut itself stays a cut.

### S§2.1 Groups

```
Master                       exposed MasterVol (dB, default 0)
├─ Ambience                  exposed AmbienceVol      leaves: Beds (2D beds), Underscore (night opening drone), Positional (room hum, appliances, cars, outdoor)
├─ Foley                     exposed FoleyVol         leaves: Footsteps, Props
├─ Voice                     exposed VoiceVol         leaves: Narration (2D), Diegetic (phone / radio / TV voices), Body (player vocalisations)
├─ Stingers                  exposed StingersVol      leaves: Stings2D, Located3D (3D scare events: glass, knock, doorbell, intruder)
├─ UI                        exposed UIVol            (notification, menu hover/click, phone UI)
└─ Music                     exposed MusicVol         leaves: MenuMusic, Score (ending music)
```

- **Two levels per category [ours]:** the parent carries the exposed (user / test) volume and is never touched by a snapshot; the leaves
  are snapshot-controlled. Reason: in Unity an exposed parameter set from script leaves snapshot control, so user volume and snapshot
  volume must live on different groups.
- Effects per group: **none** [Ep1, F§9]. No reverb (reverb is baked in the assets: unlimited one-shots decay like their clips, ratio 0.98-1.17 for the Ep 1 glass and
  doorbell and the Ep 4 `jumpScare1`, R§2, R§3 [C rec]), no EQ, no compressor, no duck volume, no send/receive.
- **Master limiter: not added [ours].** Ep 1's overs come from clipped assets (`jumpScare1` 39 clip runs, +0.37 dBTP) summed with a second
  sting (F§9, F§12). We remove the cause instead: every asset ≤ −1 dBTP (S§11.3), stings that start together are one asset or staggered,
  and the worst-case renders must stay ≤ −1.0 dBTP (S§11 A-TP). Unity's mixer Compressor is not a true-peak limiter, so it would not
  guarantee the ceiling anyway. Fallback only if a render fails and gain cannot fix it: `FtfPeakGuard` (our code, `OnAudioFilterRead`
  on the listener object, ceiling **−2.0 dBFS** sample peak (a sample-peak ceiling at −1.0 would not guarantee −1.0 dBTP:
  inter-sample overs of 0.5-3 dB on transients; review B-13), 1.5 ms look-ahead, 150 ms release), off by default; while on, its gain
  reduction must read 0 dB in every render without a sting. Decision row in DECISIONS.md if it is ever switched on.

### S§2.2 Snapshots (leaf volumes in dB; unlisted leaves 0 dB)

| Snapshot | Leaves changed | Transition | Reproduces |
|---|---|---|---|
| `Play` (default) | none | — | normal play |
| `PreScare` | Beds −80, Underscore −80, Positional −80, Located3D −80 | **0.02 s** | Ep 1 `Stop()` on the beds, room tone, night drone (exit door: 5 sources; chase: 7 incl. glass and doorbell; ending: 8 incl. siren) (KS§5.2-5.4, KS§9) [C]. 0.02 s = Ep 1's next physics step (KS§4.2) [ours]. It is about one cycle at 50 Hz, so a bed with 86-88 % of its energy below 250 Hz can still thump (Ep 1's `Stop()` could click too): kept as the Ep 1 hard cut, envelope recorded in AR-K, on the by-ear list (S§12 #16; review B-15) |
| `Death` | as `PreScare` + Footsteps −80 | 0.02 s | Ep 1 death: beds cut, player frozen so steps stop on the same frame (KS§2.1 "Freeze", KS§5.3) [C] |
| `Menu` | all leaves −80 except MenuMusic 0 and UI 0 | 0 s, applied at the rig swap under black: triggered from `FtfRigSwitcher.RigChanged` when `next` is the menu rig (so key 5 and F7 behave alike), back to `Play` when it is left | Ep 1 menu is its own scene: the load is a hard cut (KS§5.6, KS§9) [C] |

- **`Play` is applied at every scene load** [ours]: the mixer state survives `LoadScene`, so key N after K would otherwise start the
  new scene muted (review B-15).
- **No snapshot for screen fades or rig switches** [Ep1]: Ep 1 keeps every bed playing through the 1 s / 0.5 s / 1 s black (KS§5.6) [C].
- **No evening/night snapshot** [ours]: the time-of-day differences are per-source values held in `FtfAmbienceProfile` (S§4), because
  evening and night are separate scenes in both Ep 1 and the Look Lab, and a base snapshot would conflict with `PreScare`/`Death`.
- Restore from `PreScare`/`Death` to `Play`: Ep 1 never undoes a cut (K§8). In the Look Lab (debug only) [ours]: 2.0 s transition,
  10 s after the sting onset or when the key is pressed again.

### S§2.3 Build route

`FtfAudioMixerBuilder` creates the asset by code (generator rule, as the rest of the project). Unity has no public API to author a mixer;
the builder uses the internal `UnityEditor.Audio.AudioMixerController` through reflection (create at path, create groups, add children,
clone snapshots, set leaf volume per snapshot, expose parameters) and a validator prints `FTF-CHECK` lines for every group, snapshot and
exposed name. If that API does not work in 6000.3.29f1 (risk R5), the fallback is `FtfAudioBus`: the same group, leaf, snapshot and
parameter names implemented in code as volume multipliers on the sources; nothing above it changes. Phase B step 0 decides by trying.

---

## S§3 AudioSource presets per category

Ep 1 values from `sources.csv` (F§6, F§9, F§10): pitch 1, priority 128 on all, Doppler level 1 on all, spread 0, max distance 500 m,
rolloff Logarithmic (84 of 85), min distance 1.0 m on 70 of 85 sources (45 of the 57 fully 3D ones, 47 with the two water bottles at blend 0.91-0.94, `sources.csv`), 2D for "in the head" layers and 3D for "in the house" [C].
Rolloff model: gain = min/d for d > min (Unity inverse-distance, rolloff scale 1) [L, F§9]; −6 dB per doubling (checked in S§11 A-ROLL).

| Preset | Used for | spatialBlend | Rolloff | min / max (m) | spread | Doppler | priority | volume | Basis |
|---|---|---|---|---|---|---|---|---|---|
| `Bed2D` | evening/night bed, menu music, ending music | 0 | — | — | 0 | 0 | **32** | from profile | 2D beds [Ep1 C, F§10]; priority [ours] (protect beds; Ep 1 128 everywhere, irrelevant at ≤ 8 voices, F§10 [L]) |
| `Underscore` | night opening drone | **0.29** | **Linear** | **12 / 500** | 0 | 0 | 32 | profile | [Ep1 C]: `horror builder` 0.293, linear, min 11.97 (F§9, KS§4.1): "almost 2D" Doppler 0 and priority [ours] (Ep 1: Doppler 1 and priority 128 on all 85 sources, F§6; static sources gain nothing from Doppler). |
| `Body2D` | footsteps, breaths, player vocalisations | 0 | — | — | 0 | 0 | 64 | 1.0 (gain in the cue) | [Ep1 C]: steps 2D on the player source (KS§2.2). Mono clip on a 2D source reads −2.95 dB **per channel** vs a stereo clip in R-E1-a (R§1 [C rec]; the pan-law cause is [L]); in LUFS it reads at its 1-channel file level (review B-01). Level matching is done on renders, not on assets alone. Doppler 0 and priority [ours] (Ep 1: Doppler 1 and priority 128 on all 85 sources, F§6; static sources gain nothing from Doppler). |
| `Sting2D` | 2D stings, death layers | 0 | — | — | 0 | 0 | **16** | cue | [Ep1 C] (F§10); priority [ours] |
| `UI2D` | notification, menu hover/click, phone UI | 0 | — | — | 0 | 0 | 48 | cue | [Ep1 C] (F§10); `ignoreListenerPause = true` [ours] (nothing in the game uses AudioListener.pause, as Ep 1, K§8); Doppler 0 and priority [ours] (Ep 1: Doppler 1 and priority 128 on all 85 sources, F§6; static sources gain nothing from Doppler). |
| `Narration2D` | narration, phone voice held to the ear | 0 | — | — | 0 | 0 | 24 | cue | [ours] (Ep 1 has no voiced narration or dialogue, K§5) |
| `Prop3D` | appliances, doors, alarm clock, radio/TV body | 1 | Logarithmic | **1.0** / 500 | 0 | **0** | 128 | cue | [Ep1 C] min 1 m (F§9 table); Doppler 0 [ours]: static props gain nothing from it, and it removes the pitch glitch on a listener jump (R6) |
| `RoomHum3D` | fridge / appliance room tone | 1 | Logarithmic | **1.2** / 500 | 0 | 0 | 64 | profile | [Ep1 C] min 1.19 m (evening source; the night source has 1.0 m, F§9); Doppler 0 and priority [ours] (Ep 1: Doppler 1 and priority 128 on all 85 sources, F§6; static sources gain nothing from Doppler). |
| `Diegetic3D` | radio/TV speech and music | **0.95** | Logarithmic | **1.5** / 500 | 0 | 0 | 64 | cue | [Ep1 C] for the TV: video sound 0.956, min 1.56 (F§9). The Ep 1 radio is blend 1.0, min 1.0 m (`sources.csv` 9045 / 9772): this preset on a radio is [ours] (review A-27). Doppler 0 and priority [ours] (Ep 1: Doppler 1 and priority 128 on all 85 sources, F§6; static sources gain nothing from Doppler). |
| `Located3D` | glass, knock, doorbell, intruder steps, chase figure | 1 | Logarithmic | **2.5** (2.0-3.0) / 500 | 0 | 0 static / 1 moving | 24 | cue | [Ep1 C] glass 2.37, doorbell 2.5, intruder 3.1, chase 2.05 (F§9, F§10); Doppler 0 and priority [ours] (Ep 1: Doppler 1 and priority 128 on all 85 sources, F§6; static sources gain nothing from Doppler). |
| `Vehicle3D` | passing cars | 1 | Logarithmic | **7.0** / 500 | 0 | **1** | 160 | cue | [Ep1 C] min 6.6-7.7 m, Doppler 1 (KS§3: about ±4 % at 15 m/s); priority [ours] (Ep 1: 128 on all 85 sources, F§6). |

All presets: `spatialize = false` (no spatializer plugin, F§1 [C]), `bypassEffects/ListenerEffects/ReverbZones = false`,
`reverbZoneMix = 1` (no zones exist), pitch 1.0 except where a cue applies jitter (S§5.4). 3D clips are mono (S§9), so spread 0 loses
nothing; Ep 1 played stereo clips on 3D sources with spread 0, collapsing their width (F§9 [L]) — we avoid that by importing them mono.

---

## S§4 Ambience per Look Lab room and time of day

### S§4.1 The Look Lab rooms (from `SetBuilder.cs` / `SetBuilderLayout.cs`)

| Room | Interior (m, x east, z north) | Floor | Rug (carpet) | Openings |
|---|---|---|---|---|
| Living room | x 0-6, z 0-4.5 | `Floor` = WoodFloor070 | x 2.1-4.7, z 1.85-3.65 | windows south (x 1.4-3.8) and west (z 1.4-3.0); open door east (z 1.8-2.7) to the hall |
| Hallway | x 6.2-12.2, z 1.55-2.95 | wood | runner x 6.6-11.8, z 1.85-2.65 | window south (x 10.2-11.2) |
| Bedroom | x 12.4-16.4, z 0-4 | wood | x 13.6-15.8, z 1.0-2.3 | window south (x 13.7-15.3); door west, leaf static, standing open 80° |
| Outside | lawn, paved path (z −3.9 to −2.7), street (z −17 to −11), neighbour houses | grass, paving (Asphalt033) | — | not reachable on foot (window sills 0.9 m, step offset 0.3 m) |

No kitchen, no fridge, no clock, no TV, no radio exists in the set. Rig cameras: Sofa (3.4, 1.05, 3.8), Desk (4.85, 1.2, 1.5),
Bed (14.7, 1.25, 3.1), WalkLiving start (0.5, 1.6, 0.6), Menu (3.0, 1.5, −4.0) outside (PoseDefs in `SetBuilderLayout.cs`).

### S§4.2 Layers and levels

Levels at our anchor (S§0). "rel." = relative to R_E (evening) or R_N (night).

| Layer | Evening | Night | Source / loop | Basis |
|---|---|---|---|---|
| **2D bed, loud zone** | **R_E = −31.1 LUFS** ST p50 | **R_N = −39.6** | `Bed2D`, seamless loop ≥ 120 s | [Ep1 C] −36.1 / −44.6 + G (F§11) |
| **2D bed, quiet zone** | −43.1 (**−12.0 dB**) | −53.6 (**−14.0 dB**) | same source, volume step | [Ep1 C] 0.05↔0.2, 0.02↔0.1 (KS§4.2); recordings +12.12 / +14.08 dB (R§1) |
| Bed level change | **ramp 0.75 s**, linear in dB | same | `FtfAmbienceController` | Ep 1: instant step on the next physics tick (KS§4.2 [C]); ramp [ours] inside F§16's 0.5-1.0 s, so a zone change is not a "switch" (F§11 [L]) |
| Bed start | scene load, **3.0 s fade-in** (linear in dB from −40 dB to 0 dB; below −40 the source is silent) | night bed starts at **t = 5.5 s**, 3.0 s fade-in | — | Ep 1 evening: the asset's own 4.3 s silent lead + about 2 s fade (F§13); night 5.5 s [Ep1 C] (KS§4.3). The 3 s matches the scene-start picture fade of 3 s (`FtfRigSwitcher.sceneStartFade`) [ours] |
| **Night opening drone** | — | t = 0, once, **60-90 s, no loop**, ends with its own 15-20 s fade; ST p50 −38.6 (R_N +1), p95 about −31.6 | `Underscore` preset on the `Underscore` leaf; source at the house centre (8.2, 1.5, 2.2) (blend 0.29 pans 29 % of it) | [Ep1 C] `horror builder` 81.8 s, not looped, 0.058 → −43.6 / p95 −36.6, last 19.9 s fade (F§11, F§13, KS§4.1) |
| **Room hum** ("fridge") | at min distance −37.1 (R_E −6.0) | −42.2 (−5.1 dB vs evening) | `RoomHum3D`, mono loop ≥ 60 s | [Ep1 C] room tone 0.9 / 0.5 at min 1.19 m: −42.1 / −47.2 as built (`clip_as_built.csv`) + G |
| **Cars** | 2 spawners, ST max at WalkLiving R_E 0 ± 3 | none | `Vehicle3D` (S§4.4) | [Ep1 C] cars in the evening scene only (KS§3, KS§3 table); level at the house [ours]: Ep 1 car positions were not mapped (KS§3 "not checked") |
| Alarm clock (key R, S§10.3) | Bed rig, after the fade M max R_E +22 ± 3 | off | `Prop3D`, loop | [Ep1 C] 0 → 0.75, +0.005 per 0.1 s (≥ 15 s, linear amplitude), −13.7 at 0.9 m = loud bed +22.4 (F§11, KS§9) |
| Ticking clock | **not added** | — | — | Ep 1 has none (F§10, KS§3) [ours: a 1 Hz transient would be the loudest event in the quiet zone] |
| Outdoor wind/insects bed | **not added** | — | — | Ep 1 has none; beds are 2D only (KS§3) [Ep1] |

Layer count in normal play: bed + hum + steps + at most one event (cars, one-shot): **≤ 5 sources** [Ep1 L: about 4-8, F§10].

### S§4.3 Zones and positions in the Look Lab [ours, adapting Ep 1]

- **Zones.** Ep 1 sets the bed level from four thin floor strips at the two upstairs doors, "door shut" = quiet (KS§4.2, F§11 [L]).
  The Look Lab has no door that closes. Mapping: **Bedroom = Quiet zone** (box x 12.2-16.4, z 0-4, y 0-2.6), **Hall + Living room =
  Loud zone** (everything else, including listener positions outside both boxes such as the Menu rig at z −4). `FtfAudioZone` tests the **listener** position each frame (no physics, so it works in edit-mode
  checks), so a switch to the Bed rig gives the quiet level and the ramp runs under the black hold. Debug key 7 forces the other level
  (to measure the step, S§11). Reason: closest analogue of "your own room is quiet" that this set allows.
- **Room hum source** at **(1.0, 0.9, 5.0)**: behind the living-room north wall, as if a kitchen were there (no occlusion, as Ep 1:
  "the fridge is heard through floors by distance alone", F§9). Distance gain with min 1.2 m: Sofa 2.7 m −7.1 dB, WalkLiving 4.5 m −11.5,
  Desk 5.2 m −12.8, hall centre 8.7 m −17.2, Bed rig 13.8 m −21.3. Ep 1: 2 m −4.5, 4 m −10.5, 13 m −20.8 (F§9) — same gradient.
- **Alarm clock** on `Nightstand_L` at **(13.5, 0.75, 3.77)**: 1.46 m from the Bed camera (−3.3 dB with min 1 m). Ep 1: 0.9 m (F§9).
- **Located-event emitter** at **(10.7, 1.2, 0.3)**, outside the hall window: hall centre 2.5 m (inside min, 0 dB), Bed rig 4.9 m, Sofa
  8.0 m, WalkLiving 10.2 m. Ep 1 doorbell heard at 4.7-7 m, glass at 10.9 m (F§11).
- **Car line** along the street at z −14, y 0.5, x −60 to +80; WalkLiving to the street ≈ 14.8 m (−6.5 dB at min 7 m).

### S§4.4 Cars [Ep1 C, KS§3]

Two spawners, each waits `Random.Range(10, 60)` s (uniform float), spawns one car with a random speed 4-15 m/s and a random direction,
destroys it at the end of the line; average one car every ~17.5 s over both [L]. Source: `Vehicle3D`, a **steady** mono drive loop (no
baked pass-by: the approach comes from rolloff and Doppler) [ours: Ep 1 used a 56 s drive clip on the moving source, KS§3]. Seeded RNG
(seed in the profile) so renders repeat. The listener-jump Doppler guard of R6 applies.

### S§4.5 Loop requirements (all looped assets) [ours, fixing F§13]

Ep 1 loop defects: evening bed drops out for ~30 s every 7.3 min (25 s fade + 6.66 s digital silence), night bed has a 10 s hole and a
click every 119 s, room tone 1.14 s of silence every 274 s, radio 1 clicks every 9.6 s (F§13 [C]). Requirements: `audiometrics.loop_seam`
seamless (level step ≤ 1.5 dB, jump_z ≤ 3, slope_z ≤ 4); no digital-silence run > 50 ms (|x| < 1e-5); short-term p10 ≥ p50 − 6 LU over the
whole loop (no dropouts); no fade at either end; minimum length: beds ≥ 120 s, room hum ≥ 60 s, car drive ≥ 10 s, alarm ≥ 2 s.

### S§4.6 Spectral and stereo character of beds [Ep1 C, F§12]

≥ 80 % of power below 250 Hz (Ep 1 86-88 %: INSOMNIA 86.4, darkScene 87.8), presence 4-8 kHz ≤ −30 dB of total (INSOMNIA −40), centroid 120-300 Hz (175 / 198 Hz),
no tonal melody, no events inside the bed. Stereo correlation: evening 0.5-0.85 (INSOMNIA 0.84), night 0.3-0.6 (darkScene 0.30, "very
wide") — R§2: night corridor beds 0.13-0.6 in the recordings. Room hum: steady (LRA ≤ 1 LU; Ep 1 0.6), centroid 200-400 Hz (291 Hz).

---

## S§5 Footsteps

### S§5.1 Step event from the head bob (FtfLook change, values unchanged)

Ep 1: steps come from the head-bob phase driven by measured speed, **two steps per bob cycle** (= one per vertical bounce), no stride
counter, steps stop the moment the body stops; intervals walk **0.74 s**, sprint **0.60/0.62 s**, crouch **1.24 s** at 1.5 / 2.0 / 0.75 m/s
(K§2, KS§2.1-2.3 [C]); recordings: clusters at 0.62 and 0.75-0.77 s (R§1, R§4 [C]).

Our `FtfHeadBob` already counts **vertical** cycles in `FtfBobState.phase` (wrapped at 2; lateral/roll at half rate), with VerticalHz
1.38 Hz at 1.5 m/s and 1.67 Hz at 2.0 m/s (`FtfCameraMath.cs`). Change [ours], bob values untouched:
- Add `public event Action<FtfStepEvent> Stepped;` with `struct FtfStepEvent { int index; int foot /*0 left, 1 right*/; float speed; bool sprinting; }`
  and store the `sprinting` flag that `SetMoveState` currently ignores.
- In `Advance`, around each `state.Step(...)`: remember the phase before, unwrap the phase after (+2 if it wrapped), and raise `Stepped`
  for every `k + stepPhase` (k integer) with `before < k + stepPhase ≤ after`. **`stepPhase = 0.75`** = the trough of the vertical bounce
  (y = −A), where heel strike is felt [ours; Ep 1's step phase is fixed but arbitrary, KS§2.1]. Foot = which half of the 0..2 phase.
- Steps only while the phase advances: speed > `minSpeed` (0.05 m/s) and `bobEnabled` (so fly mode is silent). Standing: no steps.
- Resulting intervals: walk 1/1.38 = **0.725 s**, sprint 1/1.67 = **0.599 s** (in `FixedStep50Hz` mode they alternate 0.72/0.74 s and
  0.60/0.58 s, means 0.725 / 0.599) — 0.015-0.016 s shorter than Ep 1's coded 0.74 / 0.615 s [C] (KS§2.3) and about 0.02-0.025 s shorter than the recorded 0.75 / 0.62 s [C rec] (R§4): a difference of our bob law, not an Ep 1 value (T22, X-21).
- Crouch: the Look Lab viewer has no crouch. Note for a future game: our bob law gives 0.69 Hz at 0.75 m/s → **1.45 s**, Ep 1 1.24 s;
  that is a camera-feel (visual) question for FtfHeadBobMath, left open here.
- Ep 1's extra take-off/landing steps on lost ground contact (stairs, KS§2.1 [L]) are **dropped** [ours]: no stairs in the set, and an
  artefact rather than a design.
- Checks: `CameraFeelCheck` 76/76 and `Tools/unity/tests/camera_feel` must pass unchanged; add a golden test that the bob samples over
  10 s of walking are bit-identical before and after the change, plus step tests (S§11 A-STEP).

### S§5.2 Surface detection — decided once: **PhysicMaterial**, as Ep 1

Ep 1: downward `Physics.Raycast` from the capsule centre, `hit.collider.sharedMaterial` matched against per-surface lists; no tags, no
terrain or renderer materials; unmapped colliders give **silent steps** (KS§2.1, KS§2.4 [C]).

Decision [Ep1 method + ours fix]: `FtfFootsteps` casts down from the feet object + 0.9 m (capsule centre), max 1.5 m, `RaycastAll` with
`QueryTriggerInteraction.Collide`, sorted by distance, takes the **first hit whose PhysicMaterial is in `FtfSurfaceMap`**; no mapped
hit → **`defaultSurface` = Wood** (never silent, F§16). Why PhysicMaterial and not tags: as Ep 1; tags need TagManager edits (project
settings) and are global strings, while PhysicMaterials are assets the package can ship; works with MeshCollider.

Look Lab wiring by the assembler (the set meshes have no PhysicMaterials; the assembler adds the MeshColliders, LookLabAssembler.cs):
- MeshColliders of `Shell_Living`, `Shell_Hall`, `Shell_Bedroom` → `FtfSurface_Wood`. These colliders live outside `LookLabRuntime` and
  survive assembler runs, so the step sets `sharedMaterial` on the existing colliders on **every** run (not only on new ones) and prints
  an FTF-CHECK line per collider; after a `SetBuilder` run they are gone until the assembler runs again (R9; review B-17). Exterior ground → `FtfSurface_Grass`, path/street
  → `FtfSurface_Paving` (unreachable today; set for reuse).
- The rugs are part of the combined `Furniture` mesh (one collider for rugs, bookcases, wardrobe), so a PhysicMaterial cannot tell them
  apart. The assembler adds **trigger BoxColliders** `LookLabRuntime/Audio/Surfaces/Rug_Living|Rug_Hall|Rug_Bedroom`, footprint = the
  three rug rectangles of S§4.1, y 0 to 0.05 m, `sharedMaterial = FtfSurface_Carpet`. Triggers do not block the CharacterController. The
  rug rectangles move from inline literals into a public `SetBuilder.Rugs` array (code move only: same numbers, no geometry change, no
  re-bake).

### S§5.3 Clip sets per Look Lab surface

| Surface | Where | Clips | Basis |
|---|---|---|---|
| Wood (default) | all floors of living room, hall, bedroom | **≥ 5, 8 preferred** | Ep 1 5 wood (KS§2.2) [C]; 8 [ours: with no-repeat, 5 makes a 4-cycle easier to hear] |
| Carpet | the three rugs | ≥ 5, 8 preferred | Ep 1 5 carpet [C] |
| Grass, Paving | outside (not reachable) | ≥ 5 each, optional, low priority | Ep 1 shipped dead grass/concrete sets (KS§2.4); later episodes use them (R§5 [L]: one run or hit per episode) |

### S§5.4 Selection and randomisation

- Ep 1: `Random.Range(0, n)` uniform **with repeats**, no pitch change, no volume change (KS§2.1); recordings: every NCC ≥ 0.9 step at
  pitch 1.00, gain SD 0.13-0.24 dB inside one state (R§1, R§4) [C].
- **Recommended default [ours]:** uniform random **excluding the last played clip** of that surface (never the same clip twice in a row);
  pitch uniform **0.97-1.03**; gain uniform **±1.0 dB**; seeded RNG for renders. Reason: Ep 1's wood set spans 10.4 LU between clips, so
  "2 of 5 steps much louder" is its main audible variation (F§11 [C numbers]); once the set is level-matched, a small jitter replaces that
  irregularity without the pumping. The values stay below the usual audibility of a deliberate pitch shift.
- **Playback of jittered cues [ours]:** a pooled AudioSource per voice with `Play()`, not `PlayOneShot` on one shared source (Ep 1's
  method): `PlayOneShot` uses the source's current pitch, and changing `source.pitch` per step would re-pitch the step that is still
  sounding. The event log records the pitch actually set. Unity 6's `AudioRandomContainer` offers no-repeat and pitch/volume
  randomisation but does not expose which clip played, so the cue code stays our own (one DECISIONS line in Phase B; review B-14).
- **`ep1Exact` switch** on `FtfFootsteps` (repeats allowed, no jitter) for the human's A/B by ear (debug key 8, S§10.3, S§12).

### S§5.5 Levels

| Item | Target | Basis |
|---|---|---|
| Level matching inside a set (asset) | K-weighted level over the clip, spread ≤ 3 LU (SD ≤ 1.5). Clips are trimmed alike first: start ≤ 5 ms before the onset, end where the envelope is 40 dB under the peak, length 0.15-0.40 s, so the tail kept does not move the level (review B-12) | Ep 1 wood 10.6 LU spread in K-weighted level (10.4 LU in momentary max, F§11), carpet 8.0 LU (`clip_as_built.csv`) → [ours, F§16 "level-match"] |
| Evening steps in render (Footsteps stem): K-weighted level of each step window, median | **R_E − 4.4 ± 2 LU** (≈ −35.5 LUFS) | Ep 1 median K-level of the wood set as built −40.46 = −4.4 LU vs the loud bed (file arithmetic, `clip_as_built.csv` [C]; power mean of the set −0.5 LU; momentary-max range −9.6 … +0.8, F§11). No mono-2D correction: the −2.95 dB of R§1 is a per-channel amplitude gain (least-squares gain onto the mono mean of the recording, `ep1_file_check.csv`: steps +5.35 against the +8.3 chain); a mono clip on a 2D source has two channels of half the power each, and BS.1770 loudness sums the channel powers, so it reads at the 1-channel file level (+5.35 + 3.01 = +8.36 ≈ the chain). History: first version R_E − 4; T22 L-01 changed it to R_E − 7 (double count); reversed in T26 after review B-01, checked with `k_weighted_level` (mono −36.87, −3 dB-panned stereo −36.87, dual-mono −33.86 LUFS for the same noise) |
| Carpet vs wood median | equal ± 2 LU | Ep 1 medians −40.6 / −40.5 as built (`clip_as_built.csv`) [C] |
| **Night step gain** | **−10.4 dB** vs evening (profile `stepGainDb` 0 / −10.4) | [Ep1 C] 0.9 vs 0.272 (KS§2.2); recordings −10.37 / −10.41 dB (R§1) |
| Night steps vs night loud bed | ≈ R_N − 6.3 LU | follows (−4.4 − 10.4 + 8.5); Ep 1 file arithmetic −11.5 … −1.1 in momentary max (F§11): steps partly masked in the loud night state — kept, flagged by ear (S§12) |
| Sprint | same gain as walking | [Ep1 C] (KS§2.1) |

Spectral character: wood centroid 200-350 Hz (Ep 1 206-291 Hz, F§11), dry (energy −20 dB within 0.3 s), mono, no reverb tail; carpet
softer (centroid ≤ wood).

---

## S§6 Stings, scares and UI events

### S§6.1 Inventory and levels (render targets at our anchor)

| Event (Look Lab trigger) | Ep 1 reference | Target | Tag |
|---|---|---|---|
| **Big sting with pre-dip** (key K) | exit-door `jumpScare1` + glitch: beds `Stop()` ≥ 3 s before, sting 0.2 s after the figure, +45 LU over the cut night bed, rise 81 ms, T20 3.95 s (F§11, F§12, KS§5.2); measured quiet before 5.7 s (Ep 1), 3.9 s (Ep 3), 4.5 s (Ep 4) (R§3) | `PreScare` at t_K, sting at **t_K + 4.5 s**; sting M max **−8 ± 1 LUFS**, TP ≤ −1.0 dBTP; **R_N + 28 … 34 LU** (night), ≈ R_E + 23 (evening) | pre-dip [Ep1 C] (coded: KS§5.2; 5.7 s in R-E1-a, R§1), also seen in Ep 3 / Ep 4 [C rec] (R§3); 4.5 s [ours: median of 3.9 / 4.5 / 5.7]; level [ours, S§0] |
| Soft sting (key Y), evening | `eerie strings`: +3.6 LU over the loud bed, +15.6 over the quiet one; rise 0.6 s, peak 1.4 s, 15 s (F§11, F§12) | M max **R_E + 13 ± 3 LU**, rise 0.3-1.0 s, length 8-15 s | [ours]: Ep 1's +3.6 "barely clears" the bed (F§11); by ear (S§12) |
| Soft sting (key Y), night = window-stare hit | `small jumpscare` +21.6 LU (low hit, 87.5 % < 250 Hz, rise 24 ms), crouch-look `eerie` +31.8 (F§11, F§12) | M max **R_N + 22 ± 3 LU**, rise ≤ 30 ms | clip levels and rise [Ep1 C]; the two ratios assume the loud bed (0.1) under the window events, which F§11 marks [L]; target [ours] at the lower of the two |
| Located 3D event (key U) | doorbell +18 … +21.6 over the loud bed, glass +27.3 over the quiet one; rise 4 ms; tails T20 8-10.6 s (F§11, F§12) | from WalkHallway: M max **R_N + 22 ± 3 LU** (evening: R_E + 12 ± 3) | targets [ours]; basis: night doorbell +18 … +21.6 (F§11; clip level and volume [C], listener distances 4.7-7 m assumed [L]); evening: Ep 1 downstairs doors at an assumed 2 m = +12 (F§11 [L]) |
| Death stack (key X) | caught: beds cut, glitch (3 s swell, peak 3.7 s) + heartbeat (sub-bass, 6 s) at 0.7, same frame as the six-filter stack (KS§5.3, F§12) | `Death` snapshot + both layers on the **same frame** as `LookLabOverlayState.death = true`; combined M max **−9 ± 2 LUFS**, TP ≤ −1.0 | [Ep1 C] timing; level [ours, S§0] |
| Notification (key F4) | `notif` 3.25 s, 2D, 1.0, same frame as the panel pulse; +14.8 LU over the loud bed (F§11, KS§8) | sound starts on the `Show()` frame (the 1 s slide-in starts there); M max **R_E + 15 ± 2 LU** | [Ep1 C] |
| Title card (key F5) | no typing sound, no voice sync; the bed keeps playing under the intro cards (K§5, KS§6; R-E1-a intro card segments carry the bed) | **no sound of its own**, beds unchanged | [Ep1 C] |
| Texting window (key F6) | phone open: no sound, no pause, no duck (KS§8) | **no sound** on open/close | [Ep1 C] |
| Menu (key F7) | separate scene: menu drone 2D 0.35 (−28.9 LUFS), hover −27.3, click −21.4 M max (F§11) | `Menu` snapshot at the swap; drone ST p50 **−23.9 ± 1**, hover M max −22.3, click −16.4 (± 2) | [Ep1 C] + G |
| Rig switch (keys 1-5) | beds play through the 1 s / 0.5 s / 1 s black; the listener jumps at the swap (KS§5.6, F§9) | **no audio change**; listener moves at the swap (end of the hold) | [Ep1 C] |
| Scene change (key N) | `LoadScene` = hard cut (KS§9) | hard cut; new scene's audio from its t = 0 | [Ep1 C] |

### S§6.2 Asset character of stings [Ep1 C, F§12; R§2-R§3]

- Big sting: rise (10-90 %) **4-80 ms**, peak within 0.3 s, centroid **1-3.3 kHz**, ≤ 15 % of power below 250 Hz, near-mono or moderate
  width, **baked tail T20 3-5 s** (Schroeder; the asset is at least 0.6 × T20 + 0.5 s long or faded to silence, so that `schroeder_decay` has ≥ 35 dB of range; review B-22), true peak ≤ −1 dBTP, **no clipping runs** (Ep 1 `jumpScare1` had 39, F§12 — dropped).
- Glitch layer: band-limited to about 8 kHz, a 3 s swell or a burst (Ep 1 `glitchBeforeQuit` mono, 8.2 kHz cutoff, F§12).
- Low hit: ≥ 80 % below 250 Hz, rise ≤ 30 ms, T20 4-5 s, wide. Heartbeat: sub-bass, centroid ≈ 50 Hz.
- Located events: mono, rise ≤ 10 ms, baked decay (doorbell/glass T20 8-10 s in Ep 1).
- **No runtime reverb**: the render decay of an isolated sting equals the asset's own decay within ±20 % (unlimited one-shots in the recordings: 0.98-1.17,
  R§2-R§3 [C rec]).

### S§6.3 Timing rules

- Picture leads sound by **0.2 s** for the big sting (figure first, then sting + filter stack together) [Ep1 C, KS§5.2]. The Look Lab K key
  has no figure; the sting and any visual flash share a frame.
- Scarcity: no random or timer-driven stingers other than the doorbell loop [Ep1 C, KS§5.3, KS§5.7]; Ep 1 rate 3.3 per 10 min of R-E1-a (1.1 runs), later episodes 0.3-0.9 (R§3).
  Only the doorbell repeats (first +10 s, then every 12-23 s, KS§5.3) — available as an option of `FtfStingDirector` (repeat interval
  integer-uniform 12-23 s), off in the Look Lab.
- Never restart a playing sting every frame (Ep 1 floor creak and evening sting restart per frame, KS§2.5, KS§5.5) [ours: dropped].

---

## S§7 Voice and narration chain

Ep 1 has **no voiced narration, dialogue or player speech**: story text is subtitles and typed cards; the only voice is non-verbal (hmm/hah 0.2, burp 0.2, scared 0.7,
eating loop 0.12), dual-mono, noise floor −47.5 to −62.6 dBFS (K§5, KS§6, F§12 [C]); dry, close and unprocessed is the reading of those numbers [L]. The radio clips are 8 kHz mono
files (content not checked for speech), nothing above 4 kHz: the band-limit is **baked in the asset**, not a filter (F§12, KS§8 [C]). No public statement on how voices
were made (P§6).

| Stage | Narration / NPC (ElevenLabs placeholder, Phase B rule 10) | Phone / radio / TV voice | Player vocalisations |
|---|---|---|---|
| Source | ElevenLabs (creator plan, H8), voice chosen from the account's list; one take per line; CREDITS.md row per file (voice id, date, plan) | ElevenLabs or self-recorded | self-recorded or ElevenLabs one-offs; CC0 |
| Format | 48 kHz mono WAV, 24-bit (resampled offline with a high-quality resampler if delivered at 44.1 kHz) | same | same |
| Processing (baked, offline) | trim to 50 ms lead/tail with 10 ms fades; high-pass 80 Hz (12 dB/oct); **no reverb, no compression, no EQ beyond the HPF** | **band-limit baked: down-sample through 8 kHz** (nothing above 4 kHz) + band-pass 300-3400 Hz | none (dry, close) [Ep1 C] |
| Noise floor (`noise_floor_dbfs` on a room-tone take of ≥ 0.5 s per session; on a trimmed 2-8 s line the p10 frames are mostly speech; review B-12) | ≤ −70 dBFS | ≤ −60 dBFS (a little line noise allowed) | **≤ −70 dBFS** [ours, F§16; Ep 1 −47 to −63] unless the human wants the "home mic" texture |
| Level (asset) | LUFS-I −23 ± 1, TP ≤ −3 dBTP | LUFS-I −23 ± 1 | K-weighted −20 ± 2 |
| Level (render) | dialogue LUFS-I **R_E + 8 ± 2 LU** (≈ −23 LUFS) | at the listener per 3D preset | M max R_E + 3 ± 3 (by ear) |
| Playback | `Narration2D`, Voice/Narration leaf | phone to the ear: `Narration2D` on Voice/Diegetic; radio/TV: `Diegetic3D` | `Body2D`, Voice/Body |
| Subtitles | `FtfSubtitle` shown on the clip's start frame, held for clip length + 0.5 s, minimum 3 s (Ep 1 default hold 3 s, KS§6) [ours] | same | none |

Tags: chain values [ours] (reason: Ep 1 gives only "dry, close, mono, baked band-limit"; −23 LUFS speech is the broadcast norm and sits
8 LU over the loud evening bed, so it is intelligible without ducking, which Ep 1 never does). No typing sound (KS§6) [Ep1].

---

## S§8 Microphone component (`FtfMicInput`, `FtfMicTrigger`)

### S§8.1 Ep 1 maths kept [Ep1 C, M§3-M§5]

| Item | Value |
|---|---|
| Measure | peak = max \|x\| of the inspected samples (Ep 1: max of x² over the newest 128 samples, once per frame) |
| "Game dB" | `40·log10(peak)` = 2 × peak dBFS (Ep 1 writes 20·log10 of the squared peak) — kept as a read-only property for parity |
| Trigger | **peak > −10 dBFS** (strict; game dB > −20), one frame is enough, no hold, no hysteresis, one-shot per armed event |
| Meter law | `meter = clamp01(1 + peak_dBFS / 35)` (0 at −35 dBFS, 1 at 0 dBFS, threshold at 0.714) |
| Meter slew | `MoveTowards(meter, target, 1.5 · dt)`: 1.5 units/s up and down |
| Focus | stop recording on focus loss, restart on focus gain |

### S§8.2 Fixes [ours, M§7, M§9]

1. **Device:** one stored device name (default: null = system default, or the saved choice); the **same name** for `Start`,
   `GetPosition`, `IsRecording`, `End` (Ep 1 records `devices[0]` but polls the default device: dead without error, M§7 [L]).
2. **Scan all new samples** since the last frame (handle the ring wrap by reading two parts), so detection no longer depends on the frame
   rate (Ep 1 inspects 2.9 ms per frame: 17 % of the signal at 60 fps, M§3). A frame or load hitch of ≥ 1 s aliases the ring position:
   when `unscaledDeltaTime` > 0.5 s or after a focus gain, skip the scan and store the position (re-sync; review B-20). Optional `minBlocks` (default 1): require the peak in ≥ 2
   consecutive 10 ms blocks if keyboard clicks cause false triggers; a change of default gets a DECISIONS row.
3. **Buffer:** `lengthSec = 1`, loop; frequency = `AudioSettings.outputSampleRate` clamped to `GetDeviceCaps` (0, 0 = any) (Ep 1 999 s
   at 44.1 kHz ≈ 88-176 MB, M§3). One preallocated float buffer, **no per-frame allocation**.
4. **Graceful no-mic:** `devices.Length == 0`, `Start` returning null, or `IsRecording == false` → state `Unavailable`, log once, peak
   = −inf, meter state clamped to [0, 1] (Ep 1's unclamped meter drifts to −900 after 10 min, M§3), never throw. Retry on focus gain.
5. **Open only when needed** (gated situation reachable or meter shown); closed in menus. Reason: the Ep 1 complaint "no sound once
   the episode starts" fits Bluetooth headsets switching to the hands-free profile when the mic opens (P§1 [L]).
6. **Sensitivity offset** (dB, default 0) added to the peak before the threshold; **debug injection** `Inject(peakDbfs)` for one frame
   (the container has no mic, M§9.9).

### S§8.3 API

`FtfMicInput`: `State {Off, Starting, Recording, Unavailable}`, `DeviceName`, `SetDevice(string)`, `Open()`, `Close()`, `PeakDbfs`,
`GameDb`, `Meter01`, `event Action<float> LoudPeak` (peak dBFS; raised in each frame whose peak exceeds the threshold),
`UnityEvent<float> onMeter` (for the UI, wired as a persistent call so no assembly reference is needed), `Inject(float)`.
`FtfMicTrigger`: `Arm()`, `Disarm()`, a gate (`Func<bool>` or serialized conditions), `UnityEvent onTriggered`; fires once on the first
`LoudPeak` while armed and the gate is open, then disarms (Ep 1 one-shot, M§3).

### S§8.4 Look Lab use

Mic closed by default. Key V shows/hides the meter and opens/closes the mic; key I injects −5 dBFS for one frame (meter jump + `LoudPeak`).
No gameplay gate exists in the Look Lab; `FtfMicTrigger` is exercised by the unit checks only.

### S§8.5 Meter UI (`FtfLevelMeter` in FtfLook.UI) [ours]

Screen Space - Overlay (crisp, like every HUD element, §10.6 overlay rule), a slim **vertical** bar at the right edge (visual report fig 12:
"vertical mic-level meter" in Ep 2; P§8: Ep 5 indicator "at the right"); 8 × 140 px at 1080p, fill white at alpha 0.77 (the notification
panel alpha, FtfUiStyle), track black at alpha 0.35, a 2 px tick at 0.714 (the trigger level). Hidden by default (Ep 1 computes its meter; the Slider is inactive and no code
activates it [C], so it is never shown [L], M§1, M§3). UiLookCheck gets rows for it (overlay text/graphics must have no colour trail, §10.12 check 3).

---

## S§9 Import settings per category

### S§9.1 AudioManager (project settings; `FtfAudioSetup.ValidateBatch`)

Current project = Unity defaults = Ep 1 (`ProjectSettings/AudioManager.asset`; F§2): volume 1, rolloff scale 1, Doppler factor 1, speaker
mode Stereo, DSP buffer 1024, 32 real / 512 virtual voices, no spatializer, no ambisonic decoder, audio enabled. Keep all [Ep1], except
**System Sample Rate 48000** (Ep 1: 0 = device) [ours: deterministic renders at the analysis rate of `audiometrics` (48 kHz, plan section 4);
Unity resamples to the device in the player].

### S§9.2 Clips (enforced by `FtfAudioImportRules` by folder)

| Category | Channels | Rate | Load type | Compression | Preload / background | Basis |
|---|---|---|---|---|---|---|
| Beds, menu/ending music (> 30 s, 2D) | **stereo** (real stereo only) | 48 kHz | **Streaming** | Vorbis q 0.80 | preload on | [ours]; Ep 1 decoded 334 MB of PCM at load for long beds (F§14) |
| Night drone (60-90 s) | stereo | 48 kHz | Streaming | Vorbis 0.80 | on | [ours] |
| Room hum, car loop (3D loops) | **mono** (Force To Mono) | 48 kHz | Compressed In Memory | Vorbis 0.70 | on, background on | [ours]; 3D needs mono (S§3) |
| Footsteps, short props (< 1 s) | mono | 48 kHz | Decompress On Load | **PCM** | on | [ours]: tiny, no codec artefacts on quiet transients (Ep 1 mixed PCM 96 kHz and Vorbis 48 kHz in one set, F§14) |
| Props 1-10 s, located 3D events | mono | 48 kHz | Decompress On Load | Vorbis 0.80 | on | [ours] |
| 2D stings, death layers | stereo if designed wide, else mono | 48 kHz | **Decompress On Load** (instant start) | Vorbis **0.90** (transients) | on | [ours] |
| Narration / NPC / phone voice | mono | 48 kHz | Decompress On Load (< 10 s) / Compressed In Memory (≥ 10 s) | Vorbis 0.80 | on | [ours] |
| Player vocalisations, UI | mono (UI stereo only if designed) | 48 kHz | Decompress On Load | PCM (< 1 s) / Vorbis 0.80 | on | [ours]; Ep 1 voice files were dual-mono stereo (F§12, F§14) |

All: 16-bit import of 24-bit sources, `ambisonic = false`, sample-rate setting "Override 48000". Source files must be 48 kHz: files delivered at
another rate (Freesound, ElevenLabs: often 44.1 kHz) are resampled offline (soxr quality) before import and A-ASSET checks the rate; the
override is only a safety net (review B-12). Dual-mono stereo files are forbidden (Ep 1: 30 of 61 stereo clips, F§14): the asset check rejects stereo clips
with correlation > 0.98.

---

## S§10 Look Lab integration (generator code only)

### S§10.1 Assembler step "Audio" (`LookLabAssembler`, under `LookLabRuntime/Audio`)

Everything is rebuilt on every assembler run (HANDOVER trap: hand edits under `LookLabRuntime` are lost). The step creates:
`AmbienceController` (profile Evening or Night by `night`), `Zones/Quiet_Bedroom` and `Zones/Loud_House` (S§4.3), `RoomHum` at
(1.0, 0.9, 5.0), `AlarmClock` at (13.5, 0.75, 3.77), `LocatedEmitter` at (10.7, 1.2, 0.3), `Cars/Spawner_A|B` (evening only),
`Surfaces/Rug_*` triggers + PhysicMaterials on the shell colliders (S§5.2), `Footsteps` on the `Viewer` wired to the walking rig's
`FtfHeadBob`, `StingDirector`, `MicInput` + the meter instance, `AudioPlayer` pool, `EventLog`. The mixer is referenced from
`Assets/FtfAudio/Mixer/`.
- **Listener:** keep the existing single object `LookLabRuntime/AudioListener`, **unparented and always active**; add
  `FtfListenerFollower` to it (S§10.2). Validation: change the check "active AudioListener <= 1" to **== 1**; add FTF-CHECK lines for every audio object above.
- **Build settings:** unchanged (the three Look Lab scenes; no new scene). The assembler still disables any other enabled listener.
- `SetBuilder` is not changed apart from moving the rug rectangles into `SetBuilder.Rugs` (S§5.2): no geometry, bake or picture change.

### S§10.2 One AudioListener follows the active rig [ours, keeps Ep 1's behaviour]

Ep 1 has one listener per rig camera; only the active rig's camera is active, so the listener jumps to the new camera under the black
hold (F§9 [C]). Ours: the listener object is **never reparented**. `FtfListenerFollower` (on the listener object,
`[DefaultExecutionOrder(+1000)]`, so it runs after `FtfHeadBob` has written the bob) copies the world position and rotation of
`switcher.Active.transform` every `LateUpdate`; it then follows the bobbing walking camera like Ep 1's camera listener. It also sets
the pose inside `RigChanged` and in `Start` (the event can fire in `FtfRigSwitcher.Start` before the follower subscribed). When the
copied position jumps by more than 0.5 m in one frame it raises `ListenerTeleported`; moving Doppler sources set `dopplerLevel = 0`
for two frames (R6). The swap happens at the end of the 0.5 s hold, so the jump is under full black, as Ep 1.
Why not parent the listener under the rig (the first version of this section): `FtfRigSwitcher.Swap` calls
`prev.gameObject.SetActive(false)` before it raises `RigChanged`, so a listener under the old rig is deactivated together with its
follower: no event, no `LateUpdate`, zero enabled listeners after the first switch, and an `FtfPeakGuard` on the same object would drop
out (review B-05). With the unparented listener A-LIST ("exactly 1 at all times") holds by construction.

### S§10.3 Keys (free keys checked against `LookLabKeyMap` and LOOKLAB.md)

Used today: F1-F12, `, . /`, N M B G J T C H L O P X F Z, 1-5, Tab, W A S D Q E, Shift, Esc. Free letters: I K R U V Y; digits 6-9, 0.

| Key | Action | Ep 1 analogue |
|---|---|---|
| K | big sting with pre-dip: `PreScare` now, sting at +4.5 s, restore 10 s after the sting (2 s) | exit-door scare (KS§5.2) |
| Y | soft sting over the bed (evening: tonal swell; night: low hit) | evening stare sting / window stare (KS§5.1) |
| U | located 3D event at the emitter outside the hall window (evening: distant dog bark; night: knock/glass) | dog bark, glass, doorbell (KS§2.5, KS§5.3) |
| R | alarm clock start (fade 0 → target over 15 s) / stop + "alarm off" click | alarm (KS§3, KS§9) |
| 6 | spawn one car now (evening) | car spawner (KS§3) |
| 7 | force the other bed level (quiet ↔ loud), ramp 0.75 s | `audioControl` step (KS§4.2) |
| 8 | footsteps `ep1Exact` on/off (A/B by ear) | KS§2.1 |
| V | mic meter show/hide (opens/closes the mic) | Ep 2+ meter (P§8) |
| I | inject a −5 dBFS mic frame | debug (M§9.9) |
| X (existing) | death stack: visual + `Death` snapshot + glitch + heartbeat, same frame | caught (KS§5.3) |
| F4 / F5 / F6 / F7 (existing) | notification sound / nothing / nothing / menu rig (the `Menu` snapshot follows `RigChanged`, S§2.2) + drone | KS§8, KS§6 |

The F1 panel gets audio lines (zone and bed level, snapshot, last step surface + clip, cars, mic state/peak/meter). The key tour
(`Tools/unity/player_tour.sh`) gets the new keys. LOOKLAB.md and README key tables are updated by the implementing task.

---

## S§11 Phase B acceptance targets (A§15)

### S§11.1 How the renders are made

- `FtfAudioRenderCapture`: `Time.captureFramerate = 50`, `AudioRenderer.Start()`, every frame `AudioRenderer.Render()` with
  `GetSampleCountForCaptureFrame()` samples, write 48 kHz float stereo WAV; `FtfAudioEventLog` writes a CSV next to it (t, cue, clip,
  gainDb, pitch, position, group, surface, listener position, bob phase, speed). Scenarios are driven by a demo script
  (`LookLabAudioCapture`) in the built Linux player under Xvfb (`Tools/unity/audio_render.sh <scenario>`).
- **Clock (review B-18):** `t` in the event log is rendered samples / 48000 (the WAV clock), with `Time.frameCount` next to it.
  `FtfRigSwitcher` and `FtfScreenFade` run on unscaled time, and it is not documented that `Time.unscaledDeltaTime` follows
  `captureDeltaTime` in 6000.3: Step 0 checks that a rig switch takes 2.5 s of rendered audio; if not, render runs set
  `useUnscaledTime = false`.
- **Walk driver (review B-06):** `LookLabPlayerCapture` cannot be reused: it teleports to still poses in fly mode with the bob off, and
  `LookLabViewer` moves only from `Keyboard.current` while the cursor is locked. Add a demo-side seam to `LookLabViewer`,
  `SetScriptedInput(Vector2 axis, bool sprint, float yawDeg)`, that bypasses the cursor-lock test and is used by the audio capture
  only; walk the `WalkRouteNN` positions as waypoints at 1.5 / 2.0 m/s through the same `Walk()`, so `SetMoveState` gets the real
  `cc.velocity`. Synthetic key events are not enough (cursor lock, steering).
- **Stems (review B-03):** the same scenario and seed, with every AudioSource muted (`AudioSource.mute`, set by the capture script
  each frame, pooled sources included) whose `outputAudioMixerGroup` is not the wanted leaf or not under the wanted parent. Muting is
  independent of the mixer and of snapshots, works with the `FtfAudioBus` fallback too, and gives leaf stems (Beds, Underscore,
  Positional, Footsteps, Stings2D, Located3D). Optional single-pass alternative: `AudioRenderer.AddMixerGroupSink` (internal in
  6000.3.29f1).
- **Timeline (review B-02):** t = 0 of a scenario is **5 s after scene load in the evening** (after the 3 s bed fade-in) and **95 s
  after scene load at night** (after the opening drone, which plays 60-90 s from load; the night bed starts at 5.5 s). Only AR-N-open
  starts at scene load. Event scenarios keep ≥ 40 s of bed before the key, so the default bed window of `scare_to_bed`
  ([t0 − 30, t0 − 2]) holds bed only.
- **Cars off** (render flag) in every render except AR-CARS and AR-TOUR: the spawners are random (10-60 s) and would sit in the
  Positional stem and in the walk loudness.
- **Timing is measured on envelopes (review B-04):** a momentary value is a 400 ms window reported at its end, so a cut reads 0.4 s
  late and a swap cannot drop "within a frame". Cut, swap and onset times are read on the 5 ms `rms_envelope` of the affected stem
  and compared with the event log.
- **Step 0 (gate for everything else; review B-07, B-21):** a 1 kHz sine as a **stereo (dual-mono) PCM clip at 48 kHz with sample peak
  −20.00 dBFS**, on a `Bed2D` source, volume 1, mixer at 0 dB, 10 s: the render reads `sample_peak_dbfs` −20.0 ± 0.1 and `rms_dbfs`
  −23.0 ± 0.1 on both channels, 48 000 Hz, `silence_share` 0. The mono version of the clip is the first A-PAN data point (expected
  −23.0 peak / −26.0 RMS per channel). Log `AudioSettings.outputSampleRate` (must be 48000) and `AudioSettings.GetConfiguration()`.
  If Step 0 fails, use the fallbacks of R1-R3.
- Measurement: `docs/fears-to-fathom-audio/tools/audiometrics.py` only (plan section 4). Two small helpers may be added to the tools
  (cut and swap times from `rms_envelope` against the event log; step stats from the event log); all other metrics exist already.

### S§11.2 Render set

Timeline zero, bed lead time and the cars flag: S§11.1.

| ID | Scene | Scenario |
|---|---|---|
| AR-E-walk / AR-N-walk | evening / night | 10 s standing at the WalkLiving start pose, 60 s walk route in the loud zone (living room + hall), wood and the two rugs, 10 s standing at the end, no events, cars off |
| AR-E-quiet / AR-N-quiet | both | Bed rig idle 60 s (quiet zone) |
| AR-E-step / AR-N-step | both | standing in the hall, key 7 at t = 20 s and t = 40 s; Beds stem |
| AR-N-open | night | from scene load, 0-100 s, standing (drone + bed start); the only night render that contains the drone, apart from AR-TOUR |
| AR-E-feet / AR-N-feet | both | Footsteps stem: 30 s walk on wood, 15 s on the living-room rug, 15 s sprint on wood |
| AR-K-E / AR-K-N | both | standing in the hall, 40 s of bed, then K; 30 s after; the Beds-stem envelope around the cut is kept (S§2.2) |
| AR-Y-E / AR-Y-N, AR-U-E / AR-U-N | both | WalkHallway pose, 40 s bed, then Y or U, 30 s after |
| AR-X-N | night | 40 s bed, X, 15 s |
| AR-F4, AR-F5, AR-F6 | evening | loud zone standing, 40 s bed, key, 15 s |
| AR-F7 | evening | 10 s, F7 (menu), 30 s, F7 again |
| AR-RIG | evening | Walking (living room) → Sofa → Desk (all loud zone) → Bed (quiet), 10 s each |
| AR-LOOP | both | bed with `AudioSource.timeSamples` set 20 s before the loop end, 40 s (seeking a Streaming Vorbis clip by `time` is imprecise; the asset-level `loop_seam` stays the primary seam check; review B-19) |
| AR-CARS | evening | standing at WalkLiving, 120 s, cars on (seeded), Positional stem |
| AR-ROLL | evening | test tone on a `Prop3D` source at 1, 2, 4, 8 m from a static listener, 3 s each |
| AR-TOUR | night | every key above in sequence, 5 min (worst case for peaks and the LRA) |

### S§11.3 Targets (all automatic; function names from `audiometrics.py`)

| ID | What | Render / input | Metric | Target ± tolerance | Basis |
|---|---|---|---|---|---|
| A-ANCH | Absolute anchor | AR-E-walk | `integrated_loudness` | **−30.0 ± 1.5 LUFS** | S§0 [ours] |
| A-BED-E | Evening loud bed | AR-E-walk Beds stem | `short_term` p50 | −31.1 ± 1.0 | F§11 + G |
| A-BED-N | Night loud bed | AR-N-walk Beds stem | ST p50 | −39.6 ± 1.0 | F§11 + G |
| A-STEP-BED | Bed level step | AR-E-step / AR-N-step Beds stem | ST p50 after − before (windows outside the ramp) | **+12.0 ± 0.3 dB** / **+14.0 ± 0.3 dB** | KS§4.2, R§1 [C] |
| A-RAMP | Ramp length | AR-*-step Beds stem | 10-90 % of the dB change on a 50 ms `rms_envelope` | **0.60 ± 0.08 s** (a 0.75 s ramp linear in dB has a 10-90 % time of 0.8 × 0.75 = 0.60 s; the former window 0.6-0.9 s had the correct value on its edge, review B-08) | [ours] 0.75 s |
| A-QUIET | Quiet beds | AR-E-quiet / AR-N-quiet Beds stem | ST p50 | −43.1 / −53.6 ± 1.0 | F§11 + G |
| A-DRONE | Night opening | AR-N-open: Underscore stem, Beds stem, event log | drone ST p50 (0-80 s) / p95 − p50 on the Underscore stem; bed `Play()` time from the event log; Beds-stem envelope before it | R_N + 1 ± 2 / 5-9 LU / 5.5 s ± 1 frame (20 ms); Beds stem silent before 5.5 s | F§11, KS§4.3 [C]. `detect_onsets` cannot time a 3 s fade-in (review B-03) |
| A-HUM | Room hum level | AR-E-walk Positional stem, the first 10 s (standing at WalkLiving, cars off) | ST p50 | R_E − 17.5 ± 2 (−6.0 at min minus 11.5 at 4.5 m) | F§9, S§4.3 |
| A-FEET-E | Evening steps | AR-E-feet (Footsteps stem) + event log | `k_weighted_level` of each step window (onset to onset + clip length) on the stereo render, median | **R_E − 4.4 ± 2 LU** | [ours] from Ep 1: −4.4 LU file arithmetic (`clip_as_built.csv` [C]); no mono-2D correction in LUFS (S§5.5, review B-01) |
| A-FEET-N | Night − evening steps | AR-N-feet vs AR-E-feet, same seed | median step level difference | **−10.4 ± 0.3 dB** | KS§2.2, R§1 [C] |
| A-FEET-SET | Level spread inside a set | each footstep asset | `k_weighted_level` | max − min ≤ 3 LU | [ours] (Ep 1 10.6 LU in this metric; 10.4 LU in momentary max, F§11) |
| A-CARPET | Carpet vs wood | AR-E-feet | median difference | 0 ± 2 LU | `clip_as_built.csv` [C] |
| A-INT | Step interval | AR-*-feet, `detect_onsets` + event log | mean interval walk / sprint; SD at constant speed | **0.725 ± 0.02 s / 0.599 ± 0.02 s**; SD ≤ 0.03 s | [ours] (our bob law, S§5.1). Ep 1 for comparison: coded 0.74 / 0.615 s [C] (KS§2.3), recorded 0.75 / 0.62 s [C rec] (R§4); the Ep 1 recorded walk value lies outside this window by design |
| A-2PC | Steps per lateral bob cycle | event log + bob phase | count | exactly 2 | K§2 [C] |
| A-STILL | No steps standing / flying | AR-E-walk last 10 s; fly mode | onsets in the Footsteps stem | 0 | KS§2.1 [C] |
| A-REP | No immediate repeat | event log of all feet renders | same clip twice in a row on one surface | **0** (with `ep1Exact` off) | [ours] |
| A-UNIQ | Unique samples | asset folders + event log | clips per surface, clips actually played in 60 steps (event log only; `estimate_unique_samples` is information, its threshold is uncalibrated and ±3 % pitch jitter moves MFCCs, review B-23) | ≥ 5 per surface (8 preferred); all clips played | KS§2.2 [C] / [ours] |
| A-JIT | Randomisation range | event log | pitch, gain offsets | pitch ∈ [0.97, 1.03], gain ∈ [−1.0, +1.0] dB; `ep1Exact`: pitch 1.00, gain 0 | R§1 [C] / [ours] |
| A-SURF | Surface correctness | event log vs `SetBuilder.Rugs` | share of steps over a rug that used carpet clips, and vice versa | 100 % | [ours] |
| A-PRE | Pre-dip | AR-K-E / AR-K-N: Beds stem, Stings2D stem, event log | cut time = first 5 ms `rms_envelope` sample of the Beds stem ≥ 40 dB under its median before the cut; sting onset on the Stings2D envelope; `scare_to_bed` pre_dip_lu on the mix | sting onset − cut = **4.5 ± 0.05 s (≥ 3.0)**; pre_dip_lu ≤ −20 LU or −inf | KS§5.2 [C], R§1 [C], R§3 [C rec]; 4.5 s [ours]. Not from `momentary` (0.4 s window bias, review B-04) |
| A-K | Big sting ratio | AR-K-N / AR-K-E | `scare_to_bed` ratio_lu; peak_lufs_m | **28-34 LU** (night), 20-26 (evening); M max −8 ± 1 | S§0, S§6.1 |
| A-Y | Soft sting | AR-Y-E / AR-Y-N | ratio_lu; rise_ms | R_E +13 ± 3 (rise 300-1000 ms) / R_N +22 ± 3 (rise ≤ 30 ms) | F§11, F§12 |
| A-U | Located event | AR-U-N / AR-U-E | ratio_lu | +22 ± 3 / +12 ± 3 | targets [ours]; night: Ep 1 doorbell +18 … +21.6 (F§11, distances assumed [L]); evening: Ep 1 doors at an assumed 2 m +12 (F§11 [L]) |
| A-X | Death stack | AR-X-N | onset on the 5 ms envelope of the Stings2D stem vs the X frame (event log); M max | ≤ 1 frame (20 ms); −9 ± 2 LUFS | KS§5.3 [C] |
| A-RISE | Big-sting attack | AR-K-* | `scare_to_bed` rise_ms | 4-80 ms | F§12 [C] |
| A-TAIL | No runtime reverb | AR-K-* Stings2D stem, AR-U-* Located3D stem vs assets | `schroeder_decay` T20 of the stem ÷ T20 of the asset (the stem has no bed; `decay_on_bed` on the mix stops at bed + 3 dB and reads short by construction, review B-09) | 0.8-1.2 | R§2-R§3 [C rec] |
| A-TP | True peak, whole mix | every render, AR-TOUR | `true_peak_dbtp` | **≤ −1.0 dBTP** | F§16 [ours]; Ep 1 +1.54 dBFS (F§9) |
| A-LRA | Dynamics | AR-E-walk, AR-N-walk; AR-TOUR | `loudness_range` | ≤ 6 LU walking; ≥ 20 LU for AR-TOUR | [ours]; Ep 1 (R-E1-a, `measurements.csv`): the 8 of 10 evening walk segments without a bed step or event 1.4-6.6 LU (the other two 15.4 and 18.9); night walk segments 0.9-16.8 LU incl. events; whole run 21 LU (R§0) |
| A-NOTIF | Notification | AR-F4 | onset vs `Show()` frame; ratio_lu | ≤ 20 ms; +15 ± 2 | KS§8, F§11 [C] |
| A-SILENT-UI | Title card / texting add nothing | AR-F5, AR-F6 | onsets after the key; ST change | 0 onsets; \|Δ ST p50\| < 0.5 LU | KS§6, KS§8 [C] |
| A-MENU | Menu | AR-F7 | 5 ms envelope of the Ambience and Foley stems against the logged swap; drone ST p50 | ≥ 60 dB down within 20 ms of the swap; −23.9 ± 1 | KS§7, F§11 |
| A-RIG | Rig switch | AR-RIG | Beds stem ST across switches in one zone; listener position (log) | \|Δ\| < 0.5 LU; listener = new camera from the swap frame on | KS§5.6, F§9 [C] |
| A-ROLL | Distance law | AR-ROLL | level per doubling beyond min | −6.0 ± 0.3 dB | F§9 [L → checked] |
| A-PAN | Mono 2D pan law | Step 0 clips: the same sine as mono vs dual-mono stereo on `Bed2D` | per-channel `rms_dbfs` difference; `k_weighted_level` of the mono render vs the 1-channel file | −3.0 ± 0.3 dB per channel; LUFS equal ± 0.3 | R§1: −2.95 dB per channel [C rec] in Ep 1's Unity 2018.4; cause [L]; this test settles it for Unity 6 |
| A-LOOP | Loops | every looped asset; AR-LOOP | `loop_seam` seamless; silence runs; ST p10 ≥ p50 − 6; \|Δ ST\| across the wrap | true; none > 50 ms; holds; < 1 LU | F§13 [ours] |
| A-SPEC | Bed spectrum | bed assets; Beds stems | `band_energies`: sub + bass power; presence; `spectral_centroid` | **≥ 80 %** below 250 Hz; ≤ −30 dB; 120-300 Hz | F§12 [C] |
| A-WIDTH | Bed stereo | bed assets | `stereo_metrics` corr | evening 0.5-0.85, night 0.3-0.6 | F§12, R§2 |
| A-SIL | No dropouts | AR-N-quiet | `silence_share` (−30 LU) | < 2 % | F§13 [ours] |
| A-STING-SPEC | Sting spectrum | sting assets | centroid; share < 250 Hz | 1.0-3.3 kHz; ≤ 15 % (low hit and heartbeat exempt: ≥ 80 %) | F§12 [C] |
| A-T20 | Sting tails | big/low sting assets (≥ 35 dB of decay range, S§6.2) | `schroeder_decay` T20 | 3-5 s | F§12 [C] |
| A-ASSET | Asset hygiene | every source file and clip | `true_peak_dbtp`; `clipping` runs; rate; channels; dual-mono corr; `noise_floor_dbfs` on the voice session's room-tone take | ≤ −1.0 dBTP (stings) / ≤ −3 (beds, voice); 0 runs; 48 kHz (resampled offline, S§9.2); per S§9; stereo corr ≤ 0.98; voice ≤ −70 | F§12, F§14 [ours] |
| A-VOICE | Narration | narration assets / test render | LUFS-I; phone voice presence + air; `hf_cutoff_hz` (advisory) | −23 ± 1 (asset), render R_E + 8 ± 2; phone ≤ −60 dB above 4 kHz; advisory: no codec low-pass below 12 kHz (a dull but full-band voice may read lower) | S§7 |
| A-MIC | Mic maths (unit tests, no device) | synthetic buffers | trigger, meter, slew, wrap, re-sync, no-mic | −9.9 dBFS fires, −10.1 does not (not exactly −10: float rounding in `Mathf.Log10`); meter at −20 dBFS = 0.429; 0 → 1 in 0.667 s; a peak just before the ring wrap is found; a hitch > 0.5 s re-syncs without a false trigger; no device → `Unavailable`, no exception; Inject(−5) fires once | M§3-M§5, M§9 |
| A-LOOK | Picture unchanged | existing checks | CameraFeelCheck 76/76, LookVerify 49/49, UiLookCheck 37/37 (+ meter rows), look_check 32/32, bob golden test | all pass, bob samples bit-identical | HANDOVER "Check that nothing is broken" |
| A-LIST | One listener | assembler FTF-CHECK; play-mode test across all rig switches | enabled AudioListeners; listener parent | exactly 1 at all times; parent never changes | HANDOVER; S§10.2 |

Tolerances on absolute levels (±1.0-1.5 LU) cover the jitter of steps and the bed's own movement; level steps that Ep 1 makes exactly
(+12, +14, −10.4 dB) get ±0.3 dB because they are gains, not material.

---

## S§12 Things only a human can judge by ear (A§15 by-ear list)

Nobody in Phase A or in the container can listen (plan section 6). The human checks, ideally on headphones and on speakers at a fixed,
comfortable volume:

1. Overall loudness: is −30 LUFS walking too quiet next to other games, and are the K sting and the X stack too loud at that volume (S§0)?
2. Night steps at −10.4 dB: barely audible under the loud night bed — intended "creep quietly" or too quiet (S§5.5, F§11)?
3. Footstep repetition: default (no repeat, ±3 % pitch, ±1 dB) vs `ep1Exact` (key 8); carpet clearly different from wood?
4. Bed character: dark and low, felt more than heard, not musical, not distracting; repetition of the loop noticeable over 5 min?
5. Bed level ramp 0.75 s vs Ep 1's instant switch (key 7): natural, or does the switch read better as a "door" moment?
6. Evening soft sting at +13 LU: enough, or keep Ep 1's subtle +3.6 (S§6.1)?
7. Pre-dip length 4.5 s before the K sting: tension or "something broke"?
8. Sting tails: natural decay, no abrupt ends; stingers fit the VHS look; nothing sounds like Fears to Fathom's own sounds (rule 5).
9. Cars: Doppler and approach natural; frequency of cars right; no glitch at rig switches.
10. Alarm fade-in (linear amplitude, most of the rise in the first seconds, KS§9): acceptable, or linear in dB (F§16)?
11. Listener jump at a rig switch: any audible jump of the room hum under the black?
12. Narration placeholder voice (ElevenLabs): natural, close, dry; phone voice band-limit convincing.
13. Microphone with a real mic: threshold −10 dBFS (normal speech does not trigger, a raised voice does, M§5); keyboard clicks; device
    selection; Bluetooth headset behaviour when the mic opens (R7).
14. Windows player audio (D3D11 build, WASAPI device at 44.1 or 48 kHz): plays at all, no crackle (add to H5's checks).
15. Footstep timing against the camera dip (step at phase 0.75 = trough is our choice) at walk and sprint.
16. The `PreScare` and `Menu` cuts: thump or click on the low bed (S§2.2).
17. Located event and room hum through walls without occlusion: direction plausible, hum not "in the wrong room".
18. Mono fold-down of the wide night bed (correlation 0.3) on laptop speakers. Not made an automatic target: no agreed threshold
    for a mid-only level exists in the evidence (review B-22).

---

## S§13 Free-sound needs list (input for T21)

Allowed sources: Freesound CC0 (preferred) or CC-BY (credit), other CC0 libraries, self-recorded; **no NC, ND or Sampling+**.
ElevenLabs (creator plan, H8) only where Phase B rule 10 allows: narration, NPC voices, stingers, one-off sounds (marked "EL ok").
Excluded: every source identified in Ep 1 (F§15: the "INSOMNIA - Dark Hallway" upload, Freesound 370937 by inspectorj, the SW011 library
alarm, "Gloomy Sunday", "Drone Fluttering Madness") and anything resembling Fears to Fathom's own notification, menu or sting sounds
(rule 5). Every file: license read and dated, entry in CREDITS.md. Format wanted: ≥ 44.1 kHz, WAV/FLAC preferred (lossy only ≥ 256 kbps).

| # | Need | Category | Duration | Ch. | Loop | Character | Count | Priority | EL ok |
|---|---|---|---|---|---|---|---|---|---|
| N01 | Evening bed | ambience | ≥ 120 s (≥ 180 preferred) | stereo | yes, seamless | dark low drone / house room tone, ≥ 80 % below 250 Hz, almost nothing above 6 kHz, no melody, no events, slow movement, corr 0.5-0.85 | 1 (+1 spare) | 1 | no |
| N02 | Night bed | ambience | ≥ 120 s | stereo | yes | darker and wider than N01 (corr 0.3-0.6), low rumble, sparse slow motion, no events | 1 (+1) | 1 | no |
| N03 | Night opening drone | ambience/underscore | 60-90 s | stereo | no | slowly building dark drone (p95 5-9 LU over p50), ends in a 15-20 s fade-out | 1 | 2 | yes (one-off) |
| N04 | Appliance / fridge hum | ambience | ≥ 60 s | mono | yes | steady compressor hum with 50/60 Hz harmonics and light broadband, LRA ≤ 1 LU, centroid 200-400 Hz, no clicks or cycling off | 1 | 1 | no |
| N05 | Wood floor footsteps | foley | 0.12-0.4 s each | mono | no | indoor walking on wooden floor, shoes or socks, heel-toe, close and dry, one session, level within 3 LU, no squeaks | ≥ 5 (8) | 1 | no |
| N06 | Carpet / rug footsteps | foley | 0.25-0.6 s | mono | no | soft, muffled steps on a rug over wood, same footwear as N05 | ≥ 5 (8) | 1 | no |
| N07 | Grass footsteps | foley | 0.2-0.5 s | mono | no | outdoor walking on lawn | ≥ 5 | 4 (optional) | no |
| N08 | Paving / concrete footsteps | foley | 0.2-0.4 s | mono | no | outdoor walking on asphalt or paving | ≥ 5 | 4 (optional) | no |
| N09 | Car driving, steady | ambience (positional) | ≥ 10 s | mono | yes | suburban car at 30-50 km/h, tyres + engine, steady, **no baked pass-by or Doppler** | 2 variants | 2 | no |
| N10 | Alarm clock + off click | foley | loop ≥ 2 s; click 0.1-0.5 s | mono | loop yes / no | digital bedside alarm beeping, energy 2-4 kHz; a button click | 1 + 1 | 2 | no |
| N11 | Distant dog bark | ambience one-shot | 3-20 s | mono | no | dog barking far away outdoors, evening | 1-2 | 3 | yes |
| N12 | Phone notification | UI | 0.5-3.5 s | mono | no | soft, short modern message chime, not resembling Ep 1's `notif` | 1 | 1 | yes |
| N13 | Menu hover + click | UI | 0.05-0.1 s / 0.2-0.6 s | mono | no | subtle tick / soft low click | 1 + 1 | 2 | yes |
| N14 | Big stinger | stinger | 3.5-6 s (≥ 0.6 × T20 + 0.5 s, or faded to silence) | stereo or near-mono | no | sudden dissonant hit, rise ≤ 80 ms, peak ≤ 0.3 s, centroid 1-3 kHz, baked decay T20 3-5 s, no clipping | 2 | 1 | yes |
| N15 | Glitch / static layer | stinger | 5-10 s | mono | no | digital glitch/static, band-limited ~8 kHz, a 3 s swell or a burst | 1 | 2 | yes |
| N16 | Soft tonal sting | stinger | 8-15 s | stereo | no | string or tonal swell, rise 0.3-1 s, peak at 1-2 s | 1 | 2 | yes |
| N17 | Low hit | stinger | 2-4 s | stereo | no | deep impact, ≥ 80 % below 250 Hz, rise ≤ 30 ms, T20 4-5 s | 1 | 2 | yes |
| N18 | Heartbeat | stinger | 5-7 s | mono/stereo | no | slow heavy heartbeat, sub-bass (centroid ≈ 50 Hz) | 1 | 3 | yes |
| N19 | Knock on window / glass shatter | stinger (located 3D) | 1-3 s / 4-6 s | mono | no | knocks on a window pane; glass breaking with debris tail | 1 + 1 | 2 | yes |
| N20 | Doorbell | stinger (located 3D) | 3-6 s | mono | no | two-tone house doorbell with natural decay | 1 | 4 (optional) | yes |
| N21 | Menu music | music | ≥ 90 s | stereo | yes | dark ambient loop, no strong melody | 1 | 3 | no |
| N22 | Narration placeholders | voice | 2-8 s per line | mono | no | 3-5 lines in our own wording, calm adult voice, dry | 3-5 | 3 | **yes** (EL) |
| N23 | Player vocalisations | voice | 0.3-1.5 s | mono | no | breath, "hmm", startled gasp; dry, close | 3-5 | 3 | yes (or self-recorded) |
| N24 | Phone voice line | voice | 3-8 s | mono | no | NPC line (our wording), baked to the phone band (S§7) | 1-2 | 4 | **yes** (EL) |

Not wanted (do not source): typing/keyboard sounds, rig-switch whooshes, tape hiss or VHS tracking loops, reverb impulse responses,
outdoor wind/insect beds, ticking clocks, music with a strong melody for gameplay (S§15).

---

## S§14 Risks in this project

| # | Risk | Effect | Mitigation / fallback |
|---|---|---|---|
| R1 | **No audio device in the container**: FMOD's output init may fail; Unity may then run with audio disabled or a no-sound output, and `AudioRenderer` may deliver silence [L, untested]. Evidence that lowers the risk (review B-21): the 6000.3.29f1 Linux player contains the strings "FMOD failed to initialize any audio devices, running on emulated software output with no sound", "FMOD initialized on nosound output", an `fmod_output_nosound_nrt` path and "FMOD failed to switch to output recorder", so with no device the player falls back to NoSound with audio enabled and `AudioRenderer.Start` swaps the output to an internal recorder | no renders, no Phase B measurements | Step 0 tone test (S§11.1) before any other work; it still decides. Fallbacks in order: R2, R3 |
| R2 | Batch-mode Editor / `-nographics` may disable or alter audio [L] | Editor renders unusable | render in the **built Linux player** under Xvfb (as `player_capture.sh`); do not add `-nographics` to audio renders |
| R3 | Player also silent | same | (a) PulseAudio null sink (`pulseaudio -D`, `module-null-sink`) so FMOD finds a device, then `AudioRenderer` or `parec` of the sink monitor (real time); (b) `OnAudioFilterRead` tap on the listener writing WAV (real time); (c) last resort: an offline Python reference mixer that rebuilds the mix from the clips with the S§3/S§4 gains, rolloff and the event log — checks levels, not Unity |
| R4 | No microphone in the container | mic untestable live | unit tests on synthetic buffers + `Inject`; live test by the human (S§12 #13) |
| R5 | AudioMixer authoring API is internal | builder may break in 6000.3 | reflection builder with validator; fallback `FtfAudioBus` with the same names (S§2.3) |
| R6 | Doppler spike when the single listener jumps at a rig switch (velocity from one-frame displacement) | pitch glitch on cars under the black | Doppler 0 on static presets; `ListenerTeleported` → moving sources set `dopplerLevel = 0` for two frames |
| R7 | Bluetooth headsets switch to the hands-free profile when the mic opens (P§1 [L]) | output degraded or lost | mic closed by default, opened only when needed (S§8.2 #5) |
| R8 | Snapshot transitions and `AudioRenderer` timing in offline (capture-framerate) mode may not line up with frames [L]; unscaled-time scripts may not follow the capture clock | A-PRE / A-X off by a frame; rig switches of the wrong length | event log on the WAV clock, tolerance one frame (20 ms); Step 0 rig-switch check (S§11.1) |
| R9 | Assembler resets `LookLabRuntime` and the listener step on every run; `SetBuilder` rebuilds rooms (HANDOVER traps) | hand edits lost | everything audio is generated by the assembler step (S§10.1); re-run the assembler after `SetBuilder` |
| R10 | Look regression from the `FtfHeadBob` change | camera feel changes | bob golden test + existing checks (A-LOOK); no capture redo needed if bit-identical |
| R11 | Licences: CC-BY attribution, ElevenLabs terms, accidental NC files; rule 5 sound-alikes | legal | T21 reads every licence and dates it; CREDITS.md row per file; exclusion list in S§13 |
| R12 | Windows audio path never tested (like H5) | unknown device behaviour | by-ear item #14 for the human |
| R13 | Slow software rendering in the container | real-time captures would drift | `AudioRenderer` with `captureFramerate` is frame-locked, independent of speed |

---

## S§15 What not to add (audio counterpart of §10.11)

From Ep 1 (F§1, F§9, K§3-K§8; R§2-R§3 for "no added reverb"): no reverb zones or runtime reverb, no spatializer/HRTF, no occlusion,
no ducking or sidechain (cuts are hard, before big scares only), no low/high-pass or EQ at run time, no audio on screen fades or rig
switches, no typing sound, no random or timer-driven ambient stingers, no constant tape noise/VHS tracking sound (the only glitch audio
is the death/scare layer), no music score under walking, no audio pause or duck on the phone/texting window.
From our fixes: no clipping assets, no loop gaps or fades, no per-frame `Play()` restarts, no dual-mono stereo files, no silent surfaces.

---

## Not done / open

- **Unverified engine behaviour:** audio in batch mode / without a device (R1-R3), the internal mixer API in 6000.3.29f1 (R5), Unity's
  exact pan law for mono 2D (measured −3 dB per channel in Ep 1's Unity 2018.4, R§1; A-PAN re-checks it in Unity 6) and the inverse-distance rolloff
  (F§9 [L]; A-ROLL). All are Phase B step 0 checks.
- **Crouch** step interval differs between our bob law (1.45 s at 0.75 m/s) and Ep 1 (1.24 s); no crouch exists in the Look Lab. Open
  for whoever adds a crouch (visual decision first).
- **Zone mapping** (bedroom = quiet) is our adaptation; Ep 1's room reading of the `audioControl` strips is itself [L] (F§11, KS§4.2).
- The `+5 dB` offset and every absolute target rest on Ep 1 file arithmetic confirmed by recordings for steps and beds only; stings were
  limited in the Ep 1 upload (R§0). A human loopback recording (H9) would confirm the absolute Ep 1 levels; it is not required.
- `audiometrics.py` has `rms_envelope` but no direct cut-time or event-log helpers; two small helpers are named in S§11.1 for Phase B (`measure_scares.py`
  in `tools/recordings/` already computes quiet-before for recordings and can be reused).
- T18 (episode comparison) was not finished when this spec was written; Ep 2-6 values used here come from R§2-R§5 only. T22 checked the spec against RX afterwards: no value changes; the footstep-reuse wording in S§5.3 ("later episodes use them, R§5 [C rec]") is now [L] for grass/concrete (X-09).
- DECISIONS.md rows for every [ours] value are written by the implementing task in Phase B, not here (Phase A adds nothing to the project).
