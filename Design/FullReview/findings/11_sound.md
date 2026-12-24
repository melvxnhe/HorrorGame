# Review 11: sound of the whole game

**How it was judged.** Nobody listened. All 170 clips were measured (LUFS, true peak, loop seam, spectrum) and put on one scale with the gains in the code, the mixer groups and the roll-off (R_E = -31.1 LUFS evening bed, R_N = -39.6 night bed). Critical places were mixed offline: train at the crossing, bus stop, ticket gate, cabins. By-ear judgment stays with H10, H28-H30, H33, H36, H39, H42 and H45.

**Level picture (M max or bed at the ear, dB over R_E).** Big sting +23 | gate alarm +24 | gate OK beep +17 | bus door with chime +19 | train at the crossing +18..20 | car horn +17 | phone notification +15 | departure melody and approach chime at 8 m +11 | parked bus engine +8 | car passing at 7 m +9 | train carriage bed +7 | car cabin +3 | taxi driving +3 | bike and scooter cruising -5..-6 | taxi indicator -15.

**Read completely.** The FtfAudio runtime core, preset builder and import rules; town soundscape, indoor zone, Doppler guard, beats, traffic, train, crossing and bus sound; bike, scooter, car, transit and rail sound; ticket gate; the audio parts of the world, café and rail builders; `beats.json`, `town_sound.json`, `sounds.json`; import settings of all 170 clips; CREDITS audio rows and `SOURCES.json`; earlier reviews (sound parts).

**Read in part.** `FtfStingDirector`, microphone code, the generators in `Tools/*_audio` (skimmed), the mixer builder (first part), DECISIONS (audio rows).

**Not checked.**
- No player render and no Unity: real pan law, Vorbis artefacts, the length of the first-use hitch (11-8) and real voice stealing are calculated or read, not measured.
- Phase B renders were not repeated; their check set was accepted as documented.
- Whether single sounds are believable (dog, neighbours, engines).

**Good, leave alone.**
- FtfAudio package, mixer layout, snapshots, step sets and the phase B levels.
- Exactly one AudioListener in each of the 9 world, station and carriage scenes and the 3 Look Lab scenes.
- No loop has a seam click. The car engine hand-over fits in pitch (70.9 to 75 Hz).
- Memory: the 167 MB town folder is source WAV; about 5 MB in memory after import, the whole game about 42 MB at most.
- Voices (counted from the code, not measured): the worst case stays near 30 of 32 real voices because traffic, trains, beats and bell share a budget of 8.
- Quiet bike and scooter loops look low in LUFS (down to -44) but peak 19-43 dB over the bed in their own frequency bands: audible, no change needed.
- Licences of all recordings are CC0, public domain or CC BY; none is NC or ND. Only the attribution in the build is missing (11-1).

**Other gaps, smaller than the findings.** All station, stair and carriage floors use the paving steps; audible pedestrian signals (deferred in TownLife M5); clothing; wind gusts. The sliders "Voices" and "Scares" control nothing in the game scenes yet.

**Overlap with other reviewers.** 11-1 = 14-1 = 02-1, 11-4 = 01-2, 11-9 is part of 14-13.

**Missing tests.**
- An offline or player mix with a true-peak limit for crossing, bus stop, gate, taxi and scooter (11-17).
- A test that no clip under `Assets/` has preload off.
- A test that every id in `sounds.json` is used by code.
- A test that every audio folder has a CREDITS row, and that the build contains the credits file.
