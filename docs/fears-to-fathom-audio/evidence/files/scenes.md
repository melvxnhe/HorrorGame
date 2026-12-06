# Scenes and what plays in each (Episode 1 build v1.1.2)

Source: BuildSettings + `sources.csv` + `clip_refs.csv`. CONFIRMED from files unless marked. "Script" = MonoBehaviour field that holds an AudioClip; the playing AudioSource is then chosen at run time (code, T12).

| Index | Scene | Serialized file | GameObjects | AudioSources | thereof with clip assigned | 2D (spatialBlend 0) | 3D (spatialBlend > 0) | playOnAwake | loop | inactive in hierarchy | AudioListeners |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | main menu | level0 | 1379 | 7 | 3 | 3 | 4 | 2 | 1 | 0 | 1 |
| 1 | Scene 1 | level1 | 2499 | 39 | 13 | 10 | 29 | 9 | 8 | 1 | 4 |
| 2 | Scene 1 Dark | level2 | 2807 | 39 | 19 | 11 | 28 | 7 | 8 | 4 | 5 |

## main menu (level0)
- 2D sources "sounds/music" (clip `Drone Fluttering Madness`, 118 s, playOnAwake, loop, volume 0.35), "mm button click sound", "button hover" (volume 1.0).
- 4 door sources (3D, no clip, volumes 1.0/0.281/0.515/1.0): the menu scene is a 3D house with door objects carrying the same door sound sources, clips not assigned in the scene (no clip is assigned by script in this scene; they are empty, LIKELY unused).

## Scene 1 (level1): day/evening house, the playable loop
- Ambience: `y2mate.com - INSOMNIA - Dark Hallway ...` (440 s) on 2D "sounds/AMBIENCE", serialized volume 0.058 (overridden at run time by `audioControl`: 0.05 ↔ 0.2, KS§4.2), loop, playOnAwake; `kitchen_roomtone_with_refrigerator_002` (274 s) on two 3D "sounds/refg sound" sources (volume 0.9 and 0.5), loop; `car-drive` on 4 car sources (3D, `carScript`, min distance 6.6-7.7 m).
- Alarm: `SW011_Alarms_Siren...` on 3D "D_AlarmClock" (script `alarmSoundFadeIn`, volume 0.0, loop, playOnAwake = fade-in from silence).
- Footsteps: `FirstPersonAIO` clip sets: wood (5 clips `WOOD FLOOR FOOT n`), rock/concrete (5), grass (4), custom/carpet (5); played by the controller asset, not by a scene AudioSource (its two sources are 2D).
- Foley by script fields: doors (`door_open_004`, `door_close_003`), fridge doors (`refrigerator open`, `Refrigerator Close`), blinds (`Blind up/down`, 6 blinds), water bottles, food (`burp`, `plastic drop`), oven (4 clips), radio (3 radio clips + 3 clicks), TV (`tv on/off`), book detector (`hmm`, `hah`), hesitation voice list (7 clips on `audioList`), `Click`/`Thud` via `LeanPlaySound`, `alarm off` (script `sleepCamRaycast`).
- Scare content already present in this scene's scripts/sources: `eerie strings` (2D "Stare Grandpa" and "Grandpa walking up"), `creepy hello placeholder` (3D looped "hello grandpa"), `dog bark long`.

## Scene 1 Dark (level2): night version with the scare sequence
- Ambience: `darkScene horror ambience` (2D, serialized volume 0.058, overridden at run time by `audioControl`: 0.02 ↔ 0.1, KS§4.2; loop), `horror builder` (81 s, volume 0.058, spatialBlend 0.293, Linear rolloff, min distance 11.97 m, playOnAwake: the only non-Logarithmic and the only partially-3D music source), `police-siren` (3D, loop, playOnAwake, min 6 m, on "cop car/PoliceLight/sound", script `EnableSound`).
- Scares: `jumpScare1` (3D on "Parents Room Grandpa" and 2 script fields), `small jumpscare`, `hello grandpa jumpscare` (3D), `HELLO DADA` (3D loop), `glass shatter`, `glitchBeforeQuit`, `little scared when see hello grandpa`, `intruder footsteps creaks`, `eerie`, `floor creaks`, `doorbell`, `futureistic heartbeat` ("Deathsound"), `370937__inspectorj__horror-violin-tremolo-cluster-b` ("g_father_fixed"), `ending music placeholder`, `eating` (2D loop).
- Clips only in Scene 1 (13): car-drive, creepy hello placeholder, dog bark long, eating lasagna, eerie strings, foodHereSound, oven x4, tv on/off, the INSOMNIA ambience. Only in Scene 1 Dark (18): see list above. Shared by both gameplay scenes: 53 clips. Only in the menu: 3 (`Drone Fluttering Madness`, `button hover`, `mm button click`). 53 + 13 + 18 + 3 = 87 referenced clips. Referenced by no scene: 4 `generic*` clips (resources.assets).

## Not done / open
- Which of the empty-clip sources actually plays what at run time needs the code (T12).
