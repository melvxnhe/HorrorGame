# Recording segmentation notes (T16)

Method: scene/location/state from video contact sheets (5 s step for R-E1-a, 20-30 s for R-E2/3/4-a, 12 s for R-E6 clips, 50-285 s for the -b files and R-E5-a); per-second audio features (`tools/recordings/cut_segments.py features`); clip matching by normalised cross-correlation (`match_clips.py`: 16 kHz search, 48 kHz refinement, least-squares gain); event table by `make_events.py`. Nobody listened; all labels come from pictures, subtitles on screen, matched clip names and measured levels.

## Columns and states
segments.csv: state is idle/walk/run/crouch/menu/cutscene/scare/ending plus `drive` (seated in the car) and `unknown` (-b files). usable_for: `bed` = stable-level window (1 s RMS within 5 dB, 7 dB for -b and 8 dB for Ep 6; at least 20 s, Ep 6 15 s, Ep 1 12 s and 9 dB because the episode is short), no voice-like flag; `footsteps` = a run of periodic steps; `none` = events, UI, dialogue or level changes. Footstep rows from clip matching say "clip-detected", from the onset detector "auto-detected" (unverified: periodic non-step sounds also pass).
speech: voice-like flags (voiced frames, f0 85-300 Hz, moving pitch). It also fires on tonal music, bells, phone tones and game voice clips, so `none/some` in the -a longplays means "voice-like sound present", not commentary. Facecam/commentary is certain only for R-E5-a (webcam in the picture). Ep 4 has voiced radio/NPC lines (VA credits on screen): speech `some` is set by hand on those spans.
events.csv: offset_db = gain vs clip file minus the as-built gain (clip_as_built.csv; loudest context if several). kind `other` with an empty matched_clip = unverified level-jump candidate (1 s resolution) unless the note says it was checked in the video. Footstep runs matched by clips: >= 3 steps with NCC >= 0.9.

## Episode 1 timeline (R-E1-a, seconds)
menu 0-18.9 (menu drone from before the start; UI hover 8.9-11.3, click 14.3); scene 1 starts 18.9 (INSOMNIA bed, intro cards to ~95); evening play 95-269.8; night scene starts 269.77 (horror builder drone), darkScene bed from 275.35 (loop 119.39 s: second loop starts 394.74); eerie 333.8 + small jumpscare 337.8 (+ the 0.2 s one-shot at 338.0, as in code); glass shatter 374.9; doorbell ~386.4 (weak match), 398.9, 416.9, 439.0 (intervals 18 and 22 s, code: 12-23 s); ending music from 452.0 (loop of the 89 s clip); menu again from ~482; second run; eerie 509.5; carpet steps 516.5-518.7; jumpScare1 520.02 with glitch clip; static from 540.

## What the matching shows (key for T17)
- Evening vs night step level: exactly 10.3 dB (R-E1-a +4.43 vs -5.94 dB vs file; R-E1-b -12.9 vs -23.3). Same in both takes.
- Recording gain relative to the game's file levels is NOT one number. R-E1-a: menu hover (2D, volume 1.0) -5.3 dB, night footsteps -5.9, evening footsteps +4.4, phone notification +8.1, INSOMNIA bed -18.0 (quiet level, 0.05) and -6.4 (loud level, 0.2): the +12 dB step of the code (0.05 -> 0.2) is reproduced to 0.4 dB at about 118 s (and back at ~228 s). Against the serialized volumes the bed is +8 dB, the notification +8 dB, the evening step +5 dB, the hover -5 dB. So scripted volumes differ from the serialized ones, or the file/engine path adds gains that are not in clip_as_built.csv: do not use one offset; use per-class numbers and the ratios (night/evening steps, bed steps).
- The same assets recur: button hover/click match in Ep 2-4 menus; notif in Ep 1-3; jumpScare1 in Ep 3 (2372.7) and Ep 4 (3688.8) and Ep 2 (2012.4, weak 0.82); wood/carpet/grass/concrete step clips in Ep 3 and 4. Ep 2 footsteps do not match any Ep 1 step clip (its step-like runs have 0.48-0.50 s intervals, auto-detected only).
- Per-episode level of the same clip: hover -5.3 (Ep 1), -4.9 (Ep 2), -9.5 (Ep 3), -9.5 (Ep 4); notif +8.1, +7.6, -0.04 (Ep 3). So level differences between episodes exist in the game, not just in the recording chain (or each uploader's chain differs).
- R-E1-b (128 kbps re-upload) is 17.3 dB below R-E1-a on gameplay clips (steps -12.9/-23.3 vs +4.4/-5.9; notif -9.5 vs +8.1) but only 4.7 dB below on menu hover (-10.0 vs -5.3).
- Long clips (beds/music) were found with excerpts: start times above; their gain estimates are less certain (partial correlation, tonal content).

## Not done / open
- -b files and R-E5-a: scene labels coarse or absent; no clip matching except R-E1-b; their `events` are level-jump candidates only.
- Footstep runs for Ep 2-6 rely on the onset detector (no ground truth); 5 of 6 Ep 6 clips have no usable bed window (voices, engine level swings); clip matching was not run on Ep 5/6.
- Event kinds for candidates were checked in the video only where the note says "video check".
