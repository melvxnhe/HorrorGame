# AUDIO_LOG

One row per audio render + check, or per look-suite run in phase B (A-LOOK). Append; never edit old rows.
Spec: `docs/fears-to-fathom-audio/evidence/analysis/recreation_spec.md` (S§); targets S§11.3. Checker: `Tools/audio_check.py` (`step0`, `assets`, `render`).

How a row is made: render (`Tools/unity/audio_render.sh <scenario> <wav>` in the Linux player, or the batch Editor for Step 0), run `python3 Tools/audio_check.py <mode> <wav> ...` with the audio venv (numpy, scipy, soundfile), write the result here. Captures live in `Captures/audio/` (LFS).
Commit `114cdf3+wip` = made from the uncommitted AM0 work tree on top of `114cdf3`; the AM0 commit follows the row.

Columns: Date (UTC) | Commit | Render / run | Route | Metric | Value | Target | Result | Notes

| Date (UTC) | Commit | Render / run | Route | Metric | Value | Target | Result | Notes |
|---|---|---|---|---|---|---|---|---|
| 2026-12-06 02:10 | 114cdf3 | Look suite baseline before phase B (A-LOOK) | batch Editor + shell tests | ValidateBatch, UiLookCheck, CameraFeelCheck, LookVerify, tests camera_feel / looklab / ui_timing, look_check | PASS, 37/37, 76/76, 49/49, 42/42, 34/34, 51/51, 32/32 | all pass | PASS | HANDOVER "Check that nothing is broken"; the reference for every later A-LOOK row |
| 2026-12-06 03:07 | 114cdf3+wip | `Captures/audio/step0/step0_editor.wav` (deleted) | batch Editor, AudioRenderer | samples delivered | 0 per frame; with a fixed count 960/frame, all 0.0 | > 0, sine at -20 dBFS | FAIL | R1 confirmed: no audio from AudioRenderer in this container. Evidence `Captures/audio/step0/audiorenderer_failure.txt`; DECISIONS A2 |
| 2026-12-06 03:21 | 114cdf3+wip | `Captures/audio/step0/step0_editor_tap.wav` (54.5 s) | batch Editor, listener tap | `audio_check.py step0` | 21/21 | all | PASS | A peak -20.00 / RMS -23.01 dBFS; A-PAN mono -3.01 dB/ch (LUFS -3.01); C through Beds +0.00 dB; A-ROLL -6.07 / -6.02 / -6.02 dB per doubling; E AmbienceVol -6 -> -6.00 dB; F PreScare cut (< -90); 48 kHz, 2 ch, silence share 0 |
| 2026-12-06 03:24 | 114cdf3+wip | `Captures/audio/step0/step0_player_tap.wav` (54.5 s) | Linux player, listener tap, cameras off | `audio_check.py step0` | 21/21 | all | PASS | same values as the Editor render; 2679 frames, mean dt 0.0202 s (50 fps held), unscaled clock = DSP clock (54.507 s), DECISIONS A5 |
| 2026-12-06 03:40 | 114cdf3+wip | `Tools/unity/tests/audio_math` | dotnet (Editor's bundled runtime) | FtfAudioMath unit tests | 52/52 | all | PASS | dB maths, S§4.2 ramps, S§8.1 mic law, S§8.2 ring peak, S§5.4 no-repeat pick, S§5.1 step crossings |
| 2026-12-06 03:40 | 114cdf3+wip | `Tools/test_audio_check.py`, `Tools/check_secrets.py --self-test`, `Tools/check_secrets.py` | python | checker self-tests, secrets scan | 29 tests OK; self-test OK; no secret in the tree | all | PASS | |
| 2026-12-06 03:40 | 114cdf3+wip | `FtfAudioMixerBuilder.ValidateBatch`, `FtfAudioSetup.ValidateBatch` | batch Editor | FTF-CHECK lines (groups, snapshots, leaf volumes, exposed names, effects; 48 kHz) | 0 fails | 0 fails | PASS | S§2.1, S§2.2, S§9.1 |
| 2026-12-06 04:05 | 114cdf3+wip | Look suite at AM0 exit (A-LOOK) | batch Editor + shell tests | ValidateBatch, UiLookCheck, CameraFeelCheck, LookVerify, tests camera_feel / looklab / ui_timing / audio_math, look_check | PASS, 37/37, 76/76, 49/49, 42/42, 34/34, 51/51, 52/52, 32/32 | = baseline | PASS | look unchanged by AM0 |
| 2026-12-06 04:15 | 114cdf3+wip | `LookLabAssembler.AssembleAllBatch` run twice | batch Editor | audio root check, listener check; scenes after run 2 vs run 3 | PASS x3 scenes; listener <= 1 PASS; 0 content differences with object IDs masked (357/423/423 objects) | audio root survives re-runs | PASS | vs `main` each scene gains 3 objects (`LookLabRuntime/Audio`: GameObject, Transform, `FtfAudioRoot`); object IDs change on every run as in phase 1 |
