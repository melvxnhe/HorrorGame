# Changelog: what the review changed

Final sign-off by the lead, 2026-12-06. Reviewed draft: `report/draft_v1_reviewed.md`. Final report: `README.md` (version 2).
Full issue-by-issue log: section A§17 of the report.

**One line:** 2026-12-06, v2, signed off: 56 review issues answered (54 fixed, 2 fixed in part, none open); the main change is the footstep level target, R_E − 4.4 LU instead of R_E − 7.

## Reviews
- Reviewer A (evidence and accuracy): 33 issues (0 critical, 8 major, 25 minor); 87 claims traced, 69 held.
- Reviewer A helper (existence, rule 5): 65 paths, 107 evidence pointers, 44 A§ pointers, 40 row ids and 1 link checked; 0 broken; 0 rule-5 hits. One note (figures not in LFS) rebutted: `.gitattributes` keeps `docs/` out of LFS on purpose.
- Reviewer B (technical soundness and recreation): 23 issues (0 critical, 9 major, 14 minor).
- All 17 major issues fixed. Two minor issues accepted only in part (B-12, B-22); none rejected outright.
- The reviewers have not read the fixes (one review round).

## Claims narrowed
- "No speech in Ep 1" is now "no voiced narration, dialogue or player speech"; the radio clips and TV tracks were never checked for speech.
- Voiced video screens are confirmed for Ep 4 only; Ep 3 and the Ep 4 radio voice are LIKELY.
- Stings sit 11-30 LU over the bed in the unlimited Ep 3-4 recordings; "15-30 LU" is a LIKELY summary.
- The Ep 1 footstep cadence clusters are not claimed for Ep 2-4 (unverified onset runs).
- "Ep 1 never shows a mic meter" is LIKELY (the Slider is inactive and no code activates it: CONFIRMED).
- "The game clips its own output" is now "the summed layers exceed full scale" (clipping at the output LIKELY).
- "No music under walking" in Ep 2-4 is "no score credited"; the walking segments were not measured for music.
- The menu click is LIKELY reused (short clip, unspecific match); the hover is confirmed for Ep 3-4.
- Sting tails equal clip tails only where a one-shot could be measured alone (Ep 1 glass and doorbell, Ep 4 big sting).

## Numbers and facts corrected
- A§8.2: the row "eerie strings" carried the numbers of the crouch-look `eerie` clip; the two clips now have their own rows; +31.8 LU is over the loud night bed.
- A§8.2 "as played" values are file arithmetic; the measured, limited values are shown next to them.
- The credits song is not the loudest stretch of any run (+1.7 to +4.6 LU; scare segments reach +6 to +12 LU). Also fixed in RX§7 and RX§13.
- The loud evening bed is the loudest bed, not the loudest sustained layer (TV, alarm and ending music are louder).
- Ep 6 clips: 21 min 9 s, not 21 min 48 s (also in `sources.md`).
- Clip references: 53 clips in both gameplay scenes, 13 evening only (the two were swapped).
- Min distance 1.0 m: 45 of the 57 fully 3D sources (47 with two near-3D ones). Night room tone: 1.0 m.
- Quiet before the Ep 1 big sting: beds stopped 5.5 s before it; 5.7 s is the time below bed − 20 LU; it is not continuous digital silence (steps).
- 3.3 stings per 10 min is a rate over 1.1 runs of Ep 1. The doorbell loop is the one timer-driven scare sound.
- Glass shatter 19 s after entering the room (11 s after the 8 s wait).

## Recreation spec and targets (A§14, A§15, S)
- Evening step level: R_E − 4.4 ± 2 LU (was R_E − 7); night steps R_N − 6.3; anchor arithmetic −29.9 LUFS. The −2.95 dB mono offset is per channel and is no offset in LUFS; the Lead's T22 correction L-01 is reversed.
- Render plan: timeline starts 5 s (evening) or 95 s (night) after load; at least 40 s of bed before each event; cars off except in two renders; new render AR-CARS.
- Stems by muting sources per leaf; new mixer leaf `Underscore` for the night opening drone.
- Cut, swap and onset times are measured on a 5 ms envelope against the event log, not on 400 ms loudness windows (A-PRE, A-MENU, A-X).
- A-RAMP 0.60 ± 0.08 s; A-TAIL as T20 of the sting stem against the asset; A-UNIQ from the event log; A-RISE from `scare_to_bed`.
- Step 0 tone defined exactly (dual-mono clip, peak −20.0 dBFS, RMS −23.0 dBFS).
- The single AudioListener is never parented under a rig; a follower copies the active rig's pose.
- Walk renders need a scripted-input seam in `LookLabViewer`.
- Smaller points: peak-guard ceiling −2.0 dBFS, pooled sources for pitch jitter, fade floor −40 dB, mic re-sync after a hitch, offline resampling to 48 kHz, voice noise floor on a room-tone take, four more by-ear items.

## Figures
- Fig 5 legend: "4 beds and drones". Fig 10: "5.7 s quiet: beds stopped, only steps". All 17 figure scripts were run; the other 15 PNGs came out byte-identical.

## Still open (A§17.6)
- Human: loopback recording of Ep 1 (H9, optional), Freesound downloads, the by-ear list (18 items), Windows audio.
- Facts: composer, speech in the Ep 1 radio and TV tracks, Ep 5 data, Ep 2-6 cadence.
- Design: crouch step interval, menu music candidate.
- Engine checks of Phase B step 0.
