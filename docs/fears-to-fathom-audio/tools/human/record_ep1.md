# Recording script for the human: Fears to Fathom Episode 1 (itch build v1.1.2, Windows)

Final version (T14, 2026-12-05). Optional but valuable: the audio report stands without it, but this gives the only **absolute levels** and clean (lossless) reference sounds. HUMAN_TODO H9.

What we want to settle (from the code and file analysis): real loudness of beds, footsteps and stings at the game's own output; whether night footsteps are masked by the loud bed; which side of the bedroom door is the "quiet" bed state; how stereo clips on 3D sources sum (Unity spread 0); reverb versus designed decay in sting tails; whether the loop gaps are audible; the mic threshold.

Rules: **no commentary, no music, no chat apps, no alt-tab, no pause** during a take (alt-tab also stops the game's mic). Keep every Windows and OBS volume unchanged from the first calibration to the last take. Never normalise or amplify anything.

## 1. Setup (once, about 20 min)

1. Windows: Sound > output device the game uses: master volume **100 %**. mmsys.cpl > Playback > device > Properties: Advanced: **48000 Hz, 24 bit**; Enhancements **off**; Spatial sound **Off**. Turn off vendor effects (Realtek, Nahimic, Sonic Studio...). Volume mixer: game and OBS at 100 %. Focus assist / Do Not Disturb on. Close browser and chat.
2. Mic (for section 7): Recording tab > the mic > Levels: set once, **write down** level % and boost dB; enhancements off; "Listen to this device" off. Settings > Privacy > Microphone: allow desktop apps. Make this mic the **default** input (the game opens `devices[0]` but reads the default device).
3. Game: run the itch build v1.1.2 (note the build in the log), windowed or full screen, any resolution. The game has no audio settings; nothing to set.
4. OBS Studio (current):
   - Settings > Audio: Sample Rate **48 kHz**, Stereo; Desktop Audio and Mic/Aux **Disabled** (the sources below do the job). Windows audio ducking: **Do nothing**.
   - Sources: **Game Capture** or Window Capture (video, only to identify scenes); **Application Audio Capture** set to the game .exe (OBS 28+, Win 10 2004+). If missing, use Desktop Audio and keep the PC otherwise silent.
   - Audio Mixer: faders **0.0 dB**, no filters on any source (no gain, compressor, limiter, noise suppression/gate).
   - For the mic test (section 7) add an **Audio Input Capture** source on the same mic, no filters.
   - Settings > Output > Advanced > Recording: Matroska (.mkv), video x264/NVENC ~12 Mbps, **Audio Encoder FFmpeg PCM 24-bit** (or FLAC; if only AAC, 320 kbps and say so in the log). Audio tracks **1 and 2**. Advanced Audio Properties: game audio source on **track 1 only**, mic source on **track 2 only**, 32 bit float where offered.
5. Run `record_ep1.ps1` (same folder; right-click > Run with PowerShell). It creates `C:\ftf_ep1\` with `wav\`, `mkv\`, the log file `e1_log.txt` from the sheet in section 9, and `cal_1khz_-20dBFS.wav` (see section 2).

## 2. Calibration (5 min)

Purpose: prove that the chain from game to file has unity gain, so levels in the files equal what the game outputs. (The Windows test tone is not calibrated; do not use it.)

1. Play `C:\ftf_ep1\cal_1khz_-20dBFS.wav` (1 kHz sine, exactly -20 dBFS peak, 20 s) in any player (Windows Media Player, VLC) to the **same output device at 100 %** while OBS records the **Desktop Audio** (enable it temporarily at 0 dB, disable Application Audio Capture) for 20 s. File `e1_cal_tone1k_t01`. Then record the same tone with Application Audio Capture on the player .exe: `e1_cal_tone1k_t02`. Expected peak -20 dBFS (-20.0 +/- 0.1); we compare. If it differs, note it and do not "fix" it.
2. Record **10 s of digital silence** (nothing playing, OBS running): `e1_cal_silence_t01` (noise floor).
3. Optional (needs a phone sound-meter app or meter, about 10 min): with the speakers or headphones you will listen on at their usual setting, play the tone again and note the dB SPL at the ear/mic position. Only one number; it tells how loud the game is for a real player.
4. Write down: Windows master %, OBS fader dB, device, format.

## 3. Menu (about 3 min)

1. Start recording, wait 3 s. Start the game and stay in the main menu **30 s** untouched (drone loop, 0.35). `e1_menu_idle_t01`.
2. Hover each button once, click each once (hover + click sources at 1.0), 3 s pauses: `e1_menu_click_t01` (about 30 s). Do not start the game yet.

## 4. Evening scene (about 40 min)

Take names below are the `<scene>_<test>`; add `_t01`. Start recording, wait 3 s, do the test, wait 3 s, stop. Do not skip the 3 s margins.

1. **Bed start with alarm fade-in**: start recording on the menu, press Start, keep still on the Bed rig. Record until the alarm fade has finished and you can move (at least **45 s** after the scene loads; the alarm rises 0 to 0.75 in 0.005 steps per 0.1 s, 15 s or longer). `e1_bed_start_alarm_t01`. Do not touch the alarm until the end of the take, then dismiss it.
2. **Bedroom, door shut vs open (the open point: which side is quiet).** Stand still, camera still, 30 s each:
   - `e1_bedroom_still_doorshut`: close the bedroom door while standing close to it **inside** the room. Say in the log where you stood (1 m / 2 m from the door, inside).
   - `e1_bedroom_still_dooropen`: open the door, stand still inside, 30 s.
   - `e1_bedroom_still_doorshut_far`: close the door and then step well back (3-4 m) inside, 30 s. If the bed level differs from the first take, the strips set the level and you have found the side.
   - `e1_bedroom_doorstep_inside` and `..._outside`: stand on the inside side of the door, then on the outside side, with the door **shut**, 15 s each. Listen on headphones and write down in the log "louder / quieter" at each; the recording will show the step.
   - `e1_bedroom_doortoggle`: stand inside right at the door and open and close it 3 times, 5 s apart (the bed should jump +12 dB in one step).
3. **Parents' door** (the other upstairs door, forced to 0.05 volume): `e1_parents_door_t01`: open and close it 3 times from the hall, 5 s apart; also stand still 15 s on each side of it, shut.
4. **Hallway upstairs**: `e1_hall_still`, 30 s, still.
5. **Kitchen near the fridge** (room tone loop, 3D): `e1_kitchen_still_fridge` at about 1 m from the fridge, 30 s; `e1_kitchen_still_far` at about 4 m, 30 s. Optional: stay by the fridge 280 s to catch the 1.6 s loop gap (every 274 s): `e1_kitchen_fridgeloop`.
6. **Living room / sofa, TV on**: `e1_living_still_tv`: switch the TV on, stand/sit still on the sofa, 60 s (124 s and 53 s tracks play through a 3D source). Then switch the TV off and record `e1_living_still_tvoff`, 30 s.
7. **Radio, three switch-ons**: `e1_living_radio_t01`: switch the radio on three times in a row, listening 12 s (clip 1, 9.6 s loop), 65 s (clip 2) and 20 s (song, 154 s) before switching on again. If it cycles differently, keep going and log the order. Switch off at the end.
8. **Walking** (use the keys of the game; log them): each 30 s, straight line, turn, return, camera level:
   - `e1_hall_walkwood` (wood floor, normal walk); `e1_hall_walkcarpet` (the carpet runner, two crossing passes); `e1_hall_sprintwood` 15 s; `e1_hall_crouchwood` 20 s; `e1_hall_stairs` up and down 3 times.
   - Optional: `e1_living_walkcarpet` (the living room may be silent: "unmapped colliders").
9. **Doors downstairs**: `e1_hall_door_inside`, `e1_hall_door_front` (open/close 3 times, 4 s pauses, standing next to the door), `e1_hall_door_far`: the same from 4 m away.
10. **Evening stare sting**: if you reach the "Stare Grandpa" moment in normal play, keep recording 30 s before to 30 s after: `e1_all_stare_t01`. Do not look for it specially.

## 5. Night scene (about 40 min)

1. **Night start, standing still 90 s** (horror builder drone from t = 0, near-2D at 0.058, 82 s; second bed from t = 5.5 s): start recording on the evening level end/loading, load the night scene, do **not move** for **90 s**. `e1_bed_nightstart_still_t01`. Keep it going to 180 s for the 119 s loop hole in the dark bed: `e1_bed_nightstart_still_180s` (one of the two files is enough; do 180 s once if time is short).
2. **Night quiet room and hall**: `e1_bedroom_night_doorshut`, `e1_bedroom_night_dooropen`, `e1_hall_night_still` (hall / downstairs, door open), each 30 s still.
3. **Night footsteps, masked or not**: `e1_hall_night_walkwood` 30 s, walking in the open (loud bed state), and `e1_bedroom_night_walk` 15 s with the door shut inside the room (quiet bed state). Log which one you hear steps in (you can listen on headphones; the files decide).
4. **Fridge tone** (night 0.5): `e1_kitchen_night_still_fridge` 30 s.
5. **Notifications**: the phone messages (`notif`) arrive in normal play; do not trigger them specially.

## 6. Scares (about 20 min, play normally, each 60-90 s of recording)

Keep recording from 30 s before to 30 s after. **Exit-door scare** (the big one): `e1_door_scare_exit_t01`. Open the exit door, stand still and listen to the silence the code builds (beds stopped), then step on the door trigger with the cube in view; the sting plays 0.2 s after the figure and the game quits 11 s later (OBS keeps the file; stop recording afterwards). Keep your **Windows volume at 100 %**: this is the loudest sound in the game (+1.5 dBFS predicted); lower your headphone volume (hardware knob) or take them off before it, not the Windows/OBS levels. If the file clips, report it.

Optional: the chase (`e1_all_chase_t01`), hide-room chain (lit windows, shatter, doorbell, phone message; `e1_all_hideroom_t01`).

## 7. Window mic test (the mic mechanic; about 30 min)

Trigger (from the code): in the night scene, **crouched** inside the "Ground Window Big" blind trigger with the figure ("hello grandpa") **on screen**, any mic frame with **peak > -10 dBFS** makes the figure stare (one-shot: sting `HORROR BUILT`, 0.2 s later camera shake and the "scared" one-shot). The figure appears after you drink the water and enter the "call mum" alert trigger. Crouching there without noise plays the `eerie` clip once.

Setup: OBS records the mic on **track 2** (section 1); do not change the Windows mic level from now on. The game stays in the foreground the whole time (focus loss stops the mic).

Per run (restart the night scene for each run; the event is one-shot): get to the window, crouch, figure on screen, then run a **ladder** with 5 s pauses, ascending only, and stop as soon as the stare fires:
1. Silence 10 s (room quiet, keyboard untouched; the crouch key press itself is a possible trigger, note it).
2. **Tone from a phone**, 1 kHz sine, at the mic, volume step noted. Distances 100 cm, 30 cm, 10 cm, 10 s each.
3. **Speech**, the word "hello": quiet (whisper), normal, loud, each 3 times, 10 cm from the mic, 3 s apart.
4. Clap once at 30 cm, then once at 10 cm.
5. If still nothing: shout.
Run 1 `e1_window_mic_ladder_t01` (full ladder). Run 2 `..._t02` in the opposite spirit: start at normal speech, to see whether a frame-rate-limited detection misses short peaks. Control run `e1_window_mic_standing_t01`: figure on screen, **standing** (not crouched), loud shout; the stare must **not** fire. Mic-in-game on/off: `e1_window_mic_unplugged_t01`: mic unplugged before starting the game, same ladder (note: nothing should happen, no crash).

Afterwards, from the mic track (track 2), measure/see the peak dBFS at the moment the stare sting starts: that gives the real threshold in the player's own gain. Write in the log which step fired and the time on the recording.

## 8. File naming, format

`<ep>_<scene>_<test>_<take>` all lowercase with underscores, `e1_` prefix, take `t01`, `t02`...: e.g. `e1_bed_start_alarm_t01`, `e1_kitchen_still_fridge_t01`, `e1_hall_walkwood_t01`, `e1_window_mic_ladder_t01`. OBS writes MKV; after each session convert (level unchanged):
`ffmpeg -i in.mkv -map 0:a:0 -ar 48000 -c:a pcm_s24le game.wav` (track 1 = game) and `-map 0:a:1 mic.wav` for the mic track. Keep the originals. No trimming other than cutting to the test with the 3 s margins; no normalisation, no gain.

## 9. Log sheet (`C:\ftf_ep1\e1_log.txt`, the script creates it)

Header: date, Windows version, game build (itch v1.1.2), resolution, output device, default format, enhancements/spatial off (yes/no), Windows master %, mixer % for game and OBS, OBS version, audio source type, encoder, mic model, Windows mic level % and boost dB, phone model and tone volume step, dB SPL reading if any.
Per file, one line: `file | what happened | surprises (crash, notification sound, took a wrong turn) | what you heard`.

## 10. Time and hand-over

Setup and calibration 25 min, menu 5, evening 40, night 40, scares 20, mic test 30, conversion and log 20: **about 3 hours** (about 2 hours if you skip the optional lines). It can be split over days if the Windows and OBS settings are not changed in between (then repeat the calibration at the start of each day).

Hand-over: **never into the git repository**. Zip or `7z` the `C:\ftf_ep1\` folder (WAV is about 35 MB per minute; expect 2-4 GB), upload to a private cloud folder (Google Drive, OneDrive, Dropbox) and send the link in the Claude chat; add `Get-FileHash -Algorithm SHA256 *.wav > sha256.txt`. The agent downloads it to `/home/user/ftf_audio_work/recordings/human_e1/` (local only). Keep the originals until the agent confirms.
