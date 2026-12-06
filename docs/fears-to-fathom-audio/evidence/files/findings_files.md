# Findings from the files (Episode 1 build v1.1.2, Unity 2018.4.14f1, Mono) - T4/T5/T6 summary

Labels: CONFIRMED = seen in the files; LIKELY = inference. Pointers: F§1-F§8 are in this file, F§9-F§16 in `findings_assets.md`; K§n = `../code/findings_code.md`, KS§n = `../code/scripts_analysis.md`. Interpretation is left to the analyst (T9). Details: `audio_settings.md`, `scenes.md`, `verification.md`, `clips.csv`, `sources.csv`, `listeners.csv`, `clip_refs.csv` (every AudioClip reference incl. script fields). Tools: `tools/files/extract_clips.py`, `catalogue_clips.py`, `catalogue_sources.py`, `verify_catalogue.py`. Decoded WAVs live in `/home/user/ftf_audio_work/audio/clips/` (symlink `/home/user/ftf_audio_work/clips`), never committed.

## F§1 Tech stack
- CONFIRMED: Unity's built-in audio only. No FMOD Studio/Wwise/bank files, no spatializer/ambisonic plugin (both AudioManager plugin names empty), no Steam Audio/Resonance/Oculus audio (the only "Oculus" strings are visual camera filters), no AudioMixer (0 mixers, 0 groups, 0 snapshots), 0 reverb zones, 0 audio filters. Plugins folder = steam_api64.dll only.
- CONFIRMED: no third-party audio manager. Third-party scripts near audio: FirstPersonAIO (footstep sets), Easy Save 3 (`ES3ReferenceMgr`, a clip-pointer registry, not a player), Lean Transition (`LeanPlaySound`, `LeanPulse`). A `micInput` class (Microphone) exists in the code (T10/T12).
- LIKELY: signal path is clip -> AudioSource (volume, 3D panning) -> master -> stereo output, with no effects and no reverb anywhere.

## F§2 Audio settings (CONFIRMED)
All AudioManager values are Unity defaults: volume 1, rolloff scale 1, Doppler 1, speaker mode Stereo, sample rate 0 (device), DSP buffer 1024, 512 virtual / 32 real voices, audio enabled.

## F§3 Scenes (CONFIRMED)
3 scenes: 0 main menu, 1 Scene 1, 2 Scene 1 Dark. Sources 7 / 39 / 39; listeners 1 / 4 / 5.

## F§4 Counts (CONFIRMED)
91 AudioClip, 85 AudioSource, 10 AudioListener, 1 AudioManager, 0 AudioMixer, 0 reverb zones, 0 filters. Counts match the brief exactly, per file in `audio_settings.md`. Extraction: 91/91 decoded, 0 failures.

## F§5 Asset statistics (CONFIRMED)
Total 91 clips, 1929.8 s (32.2 min) decoded, 66.96 MB of compressed stream data.

| Compression | Clips | Duration s | Bytes |
|---|---|---|---|
| Vorbis | 86 | 1928.4 | 66,680,960 |
| PCM | 5 | 1.5 | 280,032 |
| ADPCM / MP3 / AAC | 0 | | |

| Load type | Clips | Duration s | Bytes |
|---|---|---|---|
| DecompressOnLoad | 87 | 1927.9 | 66,935,936 |
| CompressedInMemory | 4 (the `generic*` clips in resources.assets) | 1.9 | 25,056 |
| Streaming | 0 | | |

All 91: preload audio data = true, load in background = false, ambisonic = false, 16 bit, legacy 3D flag = true (the deprecated default flag). The 5 PCM clips are Concrete-01 and Grass_01..04 at 96 kHz mono (footsteps); every other footstep is Vorbis.

| Sample rate | Clips | Duration s |
|---|---|---|
| 44,100 | 46 | 1207.0 |
| 48,000 | 36 | 640.3 |
| 96,000 | 5 | 1.5 |
| 32,000 | 1 | 0.9 |
| 22,050 | 1 | 10.0 |
| 8,000 | 2 (`radio 1`, `radio 2`) | 70.1 |

| Channels | Clips | Duration s |
|---|---|---|
| Stereo | 61 | 1814.2 |
| Mono | 30 | 115.6 |

Mono clips: all 19 footsteps, `alarm off`, `click 1/2`, `oven ding`, `radio 1/2`, `doorbell`, `glass shatter`, `glitchBeforeQuit`, `intruder footsteps creaks`, `police-siren`. Length histogram: < 0.5 s 29, 0.5-1 s 16, 1-3 s 12, 3-10 s 14, 10-60 s 10, >= 60 s 10 (the ten long clips, 1524 s, are 79 % of all duration; the four longest are an ambience (440 s), kitchen room tone (274 s), a radio song (154 s), `eating lasagna` (121 s)).

Categories (name-based guesses, `?`): ambience 6 clips / 548 s / 28.2 MB; music 7 / 794 s / 20.2 MB; voice 14 / 247 s / 12.3 MB; phone/TV/radio 5 / 226 s / 2.4 MB; foley 21 / 65 s / 2.5 MB; scare 8 / 37 s / 0.9 MB; footsteps 19 / 5.9 s / 0.33 MB; ui 11 / 6 s / 0.11 MB.

Levels (decoded, CONFIRMED): 18 of 91 clips peak above -1 dBFS, 7 of them at 0.0 dBFS (11 within 0.1 dB); clip level (`clip_measurements.csv` `lufs_level`, all 91 clips) ranges -48.6 to -2.7, median -28.2 (`eating` quietest, `jumpScare1` loudest, `hello grandpa jumpscare` -7.1). (Corrected in T22, X-13/X-15: the first-pass figures "8 at 0.0 dBFS" and "-48.7 to -2.8, median -24.2 over 63 clips" did not reproduce from the CSV; F§12 has the full statistics.) Individual clips are therefore very unevenly levelled; the mix is made by the source volumes (F§6).

Footstep sets (CONFIRMED): wood 5 (named FOOT 1,3,4,6,7: numbers 2 and 5 missing), concrete 5, grass 4, carpet 5; lengths 0.12-0.61 s. Hesitation voice lines: 7 clips of 0.5-1.2 s.

Looping (clip heuristic, weak): 18 clips flagged `looks_looped = yes`, but several are one-shots with silent ends, so use the source `loop` flag (F§6) instead.

## F§6 AudioSources (CONFIRMED)
- 85 sources, all enabled, none muted, pitch 1.0, priority 128, Doppler 1.0, spread 0, reverb zone mix 1.0 (irrelevant without reverb zones), max distance 500 m, no mixer group, no bypass flags, no spatializer.
- 2D vs 3D (spatialBlend from the constant pan curve): spatialBlend 0 (2D) = 24; spatialBlend 1 (3D) = 57; fractional = 4 (0.914 and 0.936 on the two water bottles, 0.956 on the TV video object, 0.293 on `horror builder`). Per scene: menu 3 / 4, Scene 1 10 / 29, Scene 1 Dark 11 / 28 (2D / not-2D). All 85 spatialBlend values are constant (single-key curve), none animated in the file.
- Rolloff: 84 logarithmic (default curve, no custom curves), 1 linear (`horror builder`, min distance 11.97 m). Min distance mostly default 1.0 (70 of 85 sources; 45 of the 57 fully 3D ones, 47 counting the two water bottles at blend 0.91-0.94); the others 0.84-11.97 m, set per object (e.g. cars 6.6-7.7 m, stove 2.34 m; the 0.84 m value is on the 2D, clip-less, unused `Stove/click`, so the 3D range is 1.0-11.97 m, F§9).
- Spread 0 on all 3D sources, so stereo clips on 3D sources (e.g. car-drive, kitchen room tone, `HELLO DADA`, `jumpScare1`) are collapsed to a point source by Unity's panner (LIKELY, Unity behaviour).
- Clip assignment: only 35 of 85 sources have a clip in the scene; 50 have none, so their clip is set by script at run time (door, blinds, radio, TV, footsteps, etc.; script fields are in `clip_refs.csv`, 241 MonoBehaviour clip references, 70 of them the ES3 registry). 87 of 91 clips are referenced; the 4 `generic*` clips (resources.assets, CompressedInMemory) are referenced by nothing serialized.
- Play on awake 18, loop 17. Looping sources with a clip: menu music; INSOMNIA ambience and `darkScene horror ambience` (2D, serialized volume 0.058, overridden at run time by `soundManager`/`audioControl`: 0.05 ↔ 0.2 evening, 0.02 ↔ 0.1 night, KS§4.2); two kitchen room-tone sources (3D, 0.9 and 0.5); alarm clock (3D, volume 0.0, fade-in script); police siren; `creepy hello placeholder` / `HELLO DADA` (3D loops); eating loops (2D).
- Volume values (serialized): 58 at 1.0; others e.g. 0.058 (ambiences: overridden at run time, see above; horror builder: stays 0.058), 0.12, 0.281 / 0.515 (doors), 0.35 (menu music), 0.7 (heartbeat, eerie, ending music), 0.0 (alarm start). The effective mix is clip level + 20 log10(volume) (F§5, T9).
- 5 sources are inactive in the hierarchy (viewpoint rigs / hidden objects: Scene 1: 1, Scene 1 Dark: 4).

## F§7 AudioListeners (CONFIRMED)
10 listeners, all component-enabled, one per camera: menu 1 (Main Camera); Scene 1: Sofa, homework, Bed, FirstPerson-AIO cameras; Scene 1 Dark: Sofa, homework, UnderBed, Bed, FirstPerson-AIO. Only the cameras of the active viewpoint rig are active in the hierarchy (the Bed rig is active at start in both scenes). LIKELY: the listener therefore follows the active viewpoint camera (one rig per viewpoint). No listener is paired with a mixer.

## F§8 Unusual findings
- CONFIRMED: clip names reveal third-party origin: `y2mate.com - INSOMNIA - Dark Hallway (Horror Ambience...)` (a YouTube-ripped file, 7.3 min, the main Scene 1 ambience), `370937__inspectorj__horror-violin-tremolo-cluster-b` (Freesound ID 370937, user inspectorj), `SW011_Alarms_Siren_...` (a sound-library naming), `radio gloomy sunday rev` (a song, "Gloomy Sunday"), `Drone Fluttering Madness`, `horror builder`. Several names carry "placeholder" (`creepy hello placeholder`, `ending music placeholder`): placeholders shipped in the release. Licensing is not assessed here (the visual report rule 5 applies to our reuse, no game assets).
- CONFIRMED: the two horror ambience beds are loud clips (-20.7 LUFS INSOMNIA, -21.9 LUFS darkScene) with a serialized source volume of 0.058 (-24.7 dB). That value never plays: at run time the code sets 0.05 / 0.2 (evening) and 0.02 / 0.1 (night), which gives -48.2 / -36.1 LUFS and -58.6 / -44.6 LUFS as built (short-term p50; F§11, KS§4.2; corrected in T22, X-14: the earlier "effective level about -45 to -47 LUFS" used the serialized value). Still a deliberate "barely audible" bed; arithmetic only, not a measurement of the output; `horror builder` (-16.2 LUFS, peak 0 dBFS) is the only partly-3D music source.
- CONFIRMED: the whole game has no mixer, no reverb, no filters; every acoustic impression comes from clip content + volume + 3D panning/attenuation. Any reverb/room character is baked into the clips (T8/T9 to judge).
- CONFIRMED: footsteps are not AudioSource-assigned; the sets live on the FirstPersonAIO script (wood / rock-and-concrete / grass / custom=carpet), 19 clips, all mono. Import settings are inconsistent: Grass_01..04 and Concrete-01 are 96 kHz PCM, Concrete-02..05, Carpet and wood are 48 kHz Vorbis.
- LIKELY: the same name/hierarchy appears in both scenes, so Scene 1 Dark is a copy of Scene 1 with scare additions; 53 clips are shared by the two gameplay scenes, 13 are only in Scene 1, 18 only in Scene 1 Dark and 3 only in the menu (`Drone Fluttering Madness`, `button hover`, `mm button click`): 87 referenced clips (`clip_refs.csv`; corrected in T22, X-17: the earlier "14 only in Scene 1" miscounted its own list of 13 and left the menu out).
- Type-tree note: UnityPy needs the TypeTreeGenerator with the game's Assembly-CSharp to read MonoBehaviours; its `m_Script` pointers are wrong, solved by reading the raw bytes.

## Open (not done)
- 3 MonoBehaviours unreadable (level1 10255, level2 10992, resources.assets 437): their clip references (if any) are missing from `clip_refs.csv`.
- `category` and `surface_or_location` are name-based guesses only; `looks_looped` is a weak heuristic.
- Nobody has listened to the clips (no audio output here); no judgement of voice content, language or quality is made.
