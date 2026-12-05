# T14 recording script for the human: Episode 1 (Home Alone), game-only audio

**DRAFT.** Written 2026-12-05 by T14 before the code analysis (T11, T12). The route, the test list and the mic test levels get refined once the code analysis says which rooms, surfaces and mic thresholds exist. Do not start recording from this draft alone; wait for the final version and the matching entry in `HUMAN_TODO.md`.

Why: the public recordings (`evidence/recordings/sources.md`) are lossy (AAC 128-192 kbps), often have commentary, and have unknown volume settings. A clean capture gives true levels, the full spectrum up to 20 kHz, and controlled tests (silence, steps, doors, mic). Phase A stands without it; it makes the measured numbers much firmer.

Nothing is recorded of yourself except in the mic tests (section 6). No commentary at any time. Do not talk, do not play music, do not run chat or voice apps.

## 1. What you need

- Windows 10/11 PC that runs Episode 1 (free on Steam, appid 1671340).
- Headphones or speakers are irrelevant for capture (it records the game's digital output), but you need to hear nothing; leave them connected so the game finds an output device.
- OBS Studio (current version) or, for audio only, Audacity (3.x). OBS is preferred because it also gives the matching video.
- A microphone for the mic mechanic (section 6) and a second device that plays a test tone (a phone with a tone-generator app or a web tone generator is enough).
- About 30 GB free disk. Total recording time about 60-90 minutes.

## 2. Windows settings (once, before recording)

1. Sound settings, Output: pick the device the game will use. Set **Master volume 100 %**.
2. Sound control panel (mmsys.cpl) > Playback > the device > Properties:
   - Advanced tab: Default Format **48000 Hz, 24 bit**. Untick "Allow applications to take exclusive control" (keeps loopback working).
   - Enhancements: **Disable all enhancements** (or "Audio Enhancements: Off" on Windows 11). No loudness equalisation, no bass boost, no virtual surround.
   - Spatial sound tab: **Off** (no Windows Sonic, no Dolby Atmos, no DTS).
3. Volume mixer: the game and OBS at **100 %**. Close everything else that makes sound (browser, chat, notifications). Turn on Do Not Disturb / Focus assist.
4. Vendor audio software (Realtek, Nahimic, Sonic Studio, Razer, SteelSeries): disable effects, EQ and "game mode" or "surround".
5. Microphone for section 6: Recording tab > the mic > Properties > Levels: set and **write down** the input level (percent) and boost (dB). Enhancements off, "Listen to this device" off.

## 3. Game settings

- Run at the default quality, any window or full-screen mode, 1920x1080 if possible. Note the resolution in the log.
- In the in-game audio/settings menu: master volume to **maximum** (100 %). Write down every audio slider you see and its value (the log sheet, section 8). If there is a language option, leave English.
- Note the game version (Steam > Properties > Updates, or the build id).

## 4. OBS settings

Settings > Audio:
- Sample Rate **48 kHz**, Channels **Stereo**.
- Desktop Audio: **Default** (or the exact game output device). Desktop Audio 2, Mic/Aux 1-4: **Disabled** (for sections 5-7; see section 6 for the mic test).
- Settings > Audio > Advanced: Monitoring Device Default (monitoring itself off), Windows audio ducking **Do nothing**.

Add sources:
- **Game Capture** (or Window Capture) for the video. Better for audio isolation: add **Application Audio Capture** (OBS 28+, Windows 10 2004+) set to the game's .exe, and leave Desktop Audio disabled. This records only the game, with no system sounds. If the option is missing, use Desktop Audio and keep everything else silent.
- In Audio Mixer: every fader at **0.0 dB**, no filters on the audio source (no gain, no compressor, no limiter, no noise suppression, no noise gate).

Settings > Output > Recording (Advanced mode):
- Type Standard, Recording Format **Matroska (.mkv)** (survives crashes), Video Encoder x264 or NVENC at about 12 Mbps is enough (video is only for scene identification), Audio Encoder **FFmpeg PCM 24-bit** or **FLAC**; if only AAC is offered, use AAC 320 kbps and say so in the log. Audio Track: **1 only**.
- Settings > Video: base and output resolution 1920x1080, 30 or 60 fps.

Level check before the first take: start recording 10 s of game main menu; stop; open the file in Audacity or play it back; the meter must not clip (no red). Do **not** lower any volume to avoid clipping; report it instead.

Audacity alternative (audio only, no video): Audio Setup > Host **Windows WASAPI**, Recording Device = the output device with "(loopback)", Channels 2 (Stereo), Project Rate **48000 Hz**, Sample format **32-bit float** in Preferences > Quality. Record, then File > Export > WAV, 48 kHz, 24-bit PCM (or 32-bit float). A marker (Ctrl+B) per test helps.

## 5. Tests (record each as its own file, game only, no talking)

Each test gets one or more takes. Start recording, wait 3 s, do the test, wait 3 s, stop. Times below are the test duration.

| Test id | What to do | Length |
|---|---|---|
| `menu_idle` | Main menu, do not touch mouse or keyboard | 30 s |
| `menu_click` | Hover and click each menu button once (Start, Options, Quit hover) | about 30 s |
| `room_<name>_still` | Stand still in the room, no camera movement; one file per room (names to be fixed after T12; likely: bedroom, hallway, living room, kitchen, bathroom, basement/garage) | 30 s each |
| `walk_<surface>` | Walk at normal speed in a straight line on each floor surface, then turn and come back; surfaces to be fixed after T12 (likely: carpet, wood, tile, stairs, outdoor). Note the key held (walk vs sprint if the game has both). | 30 s each |
| `walk_sprint_<surface>` | Same with sprint, if available | 15 s |
| `door_<name>_open_close` | Open and close each door type 3 times with pauses of 3 s (interior, front door, cupboard, fridge if interactive) | 30 s each |
| `props_<name>` | Interact with every interactable that has a sound (switch, phone, TV, tap, drawer, pickup) 3 times each, pauses 3 s | 30-60 s each |
| `scare_<n>` | The scripted scare(s): play the route until the event; keep recording from 30 s before to 30 s after. Do not restart in the middle. | 60-90 s each |
| `mic_*` | See section 6 | see below |
| `full_run` | One uninterrupted playthrough of the whole episode, no pauses; write down the wall-clock time you start | whole episode |

Notes for all tests: keep the camera still unless the test says otherwise; stay out of the ambient noise of other rooms (stay inside the room); do not pause; do not alt-tab. If a sound you did not expect happens, keep the file and add a note.

## 6. Microphone mechanic test (Episode 1 asks for a microphone)

Goal: learn how the game's mic input level maps to the in-game reaction. The code analysis (T11) will say which loudness thresholds matter; this part may be shortened or extended then. The microphone is plugged in and selected as the game's (or Windows) default input; OBS records the **game audio** only (the mic is not recorded by OBS). Optionally add the mic as a second track for reference; label it in the log.

Known input levels, two options (do both if you can):

A. Tone from a second device. Phone speaker or small speaker playing a **1 kHz sine tone** at a fixed volume (note the phone volume step). Place the phone at **10 cm, 30 cm, 100 cm** from the mic, tone on for 10 s each, 5 s silence between. Measure the actual level at the mic with any sound-level-meter app on a third device or from a separate recording of the mic if possible (log the dB SPL reading if you have one). Do not change the Windows mic level between distances.

B. Voice. Say the same neutral word ("hello") three times at **quiet / normal / loud**, 10 cm from the mic, 3 s pauses. Same Windows mic level for all.

Record per condition: `mic_tone_10cm`, `mic_tone_30cm`, `mic_tone_100cm`, `mic_voice_quiet`, `mic_voice_normal`, `mic_voice_loud`, `mic_silence` (room quiet, 30 s). Do each at the spot in the game where the mic matters (to be named after T11), and repeat `mic_silence` and one loud case at the main menu if the menu also reacts.

Also test: mic muted in Windows (note what the game does), mic unplugged before starting the game (note what the game does; send the Player.log excerpt if the game wrote one).

## 7. File naming

`<ep>_<scene>_<test>_<take>.wav` (video files get the same name with `.mkv`), all lowercase, underscores, no spaces.

- `<ep>`: `e1`.
- `<scene>`: `menu`, `bedroom`, `hall`, `living`, `kitchen`, `bath`, `garage`, `outside`, `all` (names final after T12).
- `<test>`: from the table in section 5, e.g. `still`, `walkcarpet`, `door_front`, `scare1`, `mic_tone30cm`.
- `<take>`: `t01`, `t02`, ...

Examples: `e1_menu_idle_t01.wav`, `e1_living_still_t01.wav`, `e1_hall_walkwood_t02.wav`, `e1_hall_door_front_t01.wav`, `e1_bedroom_mic_tone30cm_t01.wav`, `e1_all_fullrun_t01.wav`.

Format of the delivered audio: WAV, **48 kHz, 24-bit PCM** (or 32-bit float), stereo, no normalisation, no trimming other than cutting the file to the test (keep the 3 s margins). If OBS wrote MKV with PCM/FLAC, convert without changing level: `ffmpeg -i in.mkv -vn -ar 48000 -c:a pcm_s24le out.wav` (the sample rate argument is a no-op if already 48 kHz). Do not use any "normalise" or "amplify" option anywhere.

## 8. Log sheet (a text file `e1_log.txt` next to the recordings)

- Date, Windows version, game build id, game resolution.
- Windows: output device, default format, enhancements off (yes/no), spatial sound off (yes/no), master volume, game volume in the mixer.
- OBS (or Audacity) version, audio source type (Application Audio Capture / Desktop Audio / WASAPI loopback), encoder and bitrate.
- In-game audio settings: every slider and its value.
- Mic: model, Windows input level and boost, distance method, phone model and volume step, any dB SPL reading.
- Per file: one line with the file name, what happened, anything unexpected (a crash, a pause, a notification sound).

## 9. Upload

**Never into the git repository** (audio and game recordings are not committed; project rule 5). Use a private cloud folder (Google Drive, OneDrive, Dropbox, or a file-transfer link), zip or tar the folder (WAV files are large: about 35 MB per minute at 48 kHz/24-bit stereo), and send the link in the Claude session. The agent downloads into `/home/user/ftf_audio_work/recordings/human_e1/` (local only). Keep the originals until the agent confirms the files arrived and their sha256 match (give the sha256 list: PowerShell `Get-FileHash -Algorithm SHA256 *.wav`).

## 10. Open points to settle after the code analysis (T11, T12)

- Final room and surface list, and which doors and props have sounds.
- Mic thresholds and the exact place to run the mic tests; whether a single loud peak or a sustained level triggers the reaction (then a clap test is added).
- Whether the game has a sprint and a crouch; add `walk_crouch_*`.
- Whether the game has radio, TV or phone audio worth separate takes.
- Whether the in-game volume slider exists (add the 100 %, 50 %, 25 % comparison on one fixed scene to learn its mapping).
