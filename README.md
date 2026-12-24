# HorrorGame: Iwatsuki

A first-person horror game in Unity, set on a summer evening in Iwatsuki, a district of Saitama City in Japan. The picture looks like an old video tape; the town is built after the real streets with invented shop names.

**What you can do now:** walk through the town by day, evening and night; use a phone with messages, short clips, a map and a scooter rental; go into the café よたか珈琲店 where the main character works; open doors and drawers, read notices, take things; ride a bike, a rental scooter, a taxi, the bus and the train to the next station; save and load.
**What is not there yet:** the story, characters that act, scares, and making drinks in the café. All messages and notes are placeholders.

Unity **6000.3.29f1**, Built-in render pipeline, Gamma, Forward, Post Processing v2. Do not convert the project to URP.
Nothing is taken from Fears to Fathom. Every external file and its licence is in [CREDITS.md](CREDITS.md); the game shows them on its Credits page.

New here to work on it? Start with [HANDOVER.md](HANDOVER.md).

## Play it

**Windows build:** unzip it (a build in two parts: both into the same folder) and start `Iwatsuki.exe`. No installation.

The build of 2026-12-24 (phase FR): `Iwatsuki_Windows_Review_part1.zip`, `_part2.zip` in the project's `builds` folder. 725 MB, unzipped 2.0 GB.

**In the Unity Editor:**

1. Install Git LFS, then clone (textures, models, sounds and baked light are LFS files). If files are missing: `git lfs pull`.
2. Install Unity Hub and Editor 6000.3.29f1 with Windows build support. Open this folder as a project. The first import takes 15 minutes or more.
3. Open `Assets/Iwatsuki/Scenes/Iwatsuki_Evening.unity` and press Play. The main menu comes up.

**Make a build:** `Tools/unity/run_method.sh Game.EditorTools.GameBuild.BuildWindows` writes `Builds/Windows-Game/Iwatsuki.exe`. With `-ftfDev` it has the dev console.

A new game starts at **17:58 on Friday 15 August 2025**. One minute in the game is one real minute. The town changes between day, evening and night when a scene is loaded, not while you walk.

## Controls

The hints on screen show the keys of what you use, keyboard or gamepad. Keyboard keys can be changed in Options > Controls. Pad names are those of an Xbox pad, as the game shows them (View and Menu are called Back and Start on older pads).

**On foot**

| Action | Keyboard and mouse | Gamepad |
|---|---|---|
| Walk | W A S D | left stick |
| Look | mouse | right stick |
| Sprint | Left Shift | press left stick |
| Crouch | C | press right stick |
| Use, take, open, get in | E or left mouse | A |
| Put back, close | right mouse or Q | B |
| Read a note in text form | R | X |
| Pockets | I | View |
| Phone up / down | Tab or middle mouse | Y |
| Pause | Esc | Menu |

**Phone**

You can walk with the phone in your hand. Hold the focus key to see it large and use the mouse on it. With the phone in the hand, E still uses the door or vehicle in front of you.

| Action | Keyboard and mouse | Gamepad |
|---|---|---|
| Scroll | wheel, or arrow up / down | d-pad up / down |
| Select | left mouse or Enter | A |
| Large view (hold) | right mouse or V | LT |
| Apps: messages, clips, map, scooters | 1 2 3 4 | LB / RB: previous / next |

**Bike and scooter**

| Action | Keyboard and mouse | Gamepad |
|---|---|---|
| Get on (some need a held key, the hint says so) | E | A |
| Pedal, throttle | W or arrow up | RT or left stick up |
| Brake; standing still: roll back | S or arrow down | LT or left stick down |
| Steer | A D or arrow left / right | left stick |
| Pedal harder | Left Shift | press left stick |
| Bell, horn | F or mouse back button | RB |
| Pavement mode (scooter, standing still) | M | d-pad down |
| Get off | E | A |

**Menus:** arrow keys, Enter and Esc, or the mouse; on a pad the stick or d-pad, A and B.

## Options

- **Display:** resolution, window mode, V-Sync, frame-rate limit, quality (Low, Medium, High), town traffic (Low, Medium, High), brightness.
- **Camera and comfort:** field of view, head bob, wider view when sprinting, "Reduce screen effects" (less flicker), lean and speed on the bike, pause when the window loses focus, autosave while playing.
- **Controls:** mouse and stick, sprint and crouch as hold or toggle, long actions as hold or one press, bike steering, scooter quiz, all keys.
- **Audio**, **Subtitles and text.**

## Saving

- **Save points:** three slots. The café's staff room has one: sit on the bench, "Rest and save".
- **Autosave:** two files that take turns, every 10 minutes (can be changed in Options), after rides, and when you leave through the pause menu ("Return to title", "Quit game"). **Closing the window does not save.** During a ride nothing is saved.
- The files are in `%USERPROFILE%\AppData\LocalLow\HorrorGame\Iwatsuki\` (`saves\` and `settings.json`).

## Check your work

```
Tools/setup_env.sh           # Python environments, once
Tools/test_all.sh            # all tests, one table at the end
Tools/rebuild_all.sh --list  # the one order in which scenes, bakes and builds are made
```

What each check does and which one you need: [HANDOVER.md](HANDOVER.md), "Rebuild" and "Check that nothing is broken".

## The Look Lab

The look and the sound were first built in a small demo set, three rooms with debug keys for every effect. It is still the measured reference: `Assets/LookLab/Scenes/LookLab_Evening.unity`, press Play, then F1 for the keys. Guide with all keys, pictures and builds: [LOOKLAB.md](LOOKLAB.md).

Both packages can be used in other projects and know nothing of this game:

- **Look:** [Assets/FtfLook/README.md](Assets/FtfLook/README.md). First run `Tools/FtfLook/Validate Project Settings (§10.2)` in the Editor's menu; "Apply" overwrites quality and graphics settings, the guide lists which.
- **Audio:** [Assets/FtfAudio/README.md](Assets/FtfAudio/README.md).

The numbers behind the look and the sound come from two studies in this repository: [How Fears to Fathom gets its look](docs/fears-to-fathom-visuals/README.md) and [the audio study](docs/fears-to-fathom-audio/README.md).

## Project documents

| File | Content |
|---|---|
| [HANDOVER.md](HANDOVER.md) | start here for new work: what exists, set-up, rebuild, checks, traps, open items |
| [HUMAN_TODO.md](HUMAN_TODO.md) | what only the owner can do: the playtest list and the open questions |
| [DECISIONS.md](DECISIONS.md) | every decision and every deviation, with the reason |
| [WORLD.md](WORLD.md) | the rules of the town: place, coordinates, names |
| [LIGHTING.md](LIGHTING.md) | light and bake settings of all scenes |
| [CREDITS.md](CREDITS.md) | external files: name, source, licence |
| [LOOK_LOG.md](LOOK_LOG.md), [AUDIO_LOG.md](AUDIO_LOG.md) | one row per picture or sound check |
| [Design/](Design/) | plans, results and playtest papers of every phase; `Design/FullReview/` is the current one |
| [PLAN.md](PLAN.md), [REVIEW_LOG.md](REVIEW_LOG.md) | history of the first two phases |
