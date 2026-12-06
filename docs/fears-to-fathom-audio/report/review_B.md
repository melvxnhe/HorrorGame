# Review B: technical correctness and recreation (audio report draft v1)

Reviewer B, 2026-12-06. Fresh read of `docs/fears-to-fathom-audio/README.md` (draft v1), `evidence/analysis/recreation_spec.md` (S),
`tools/audiometrics.py` + `test_audiometrics.py`, against the project code (FtfHeadBob, FtfCameraMath, FtfRigSwitcher, LookLabAssembler,
LookLabViewer, LookLabPlayerCapture/Tour, LookLabPure key map, SetBuilderLayout) and the Unity 6000.3.29f1 install (decompiled
`UnityEditor.CoreModule.dll`, `UnityEngine.AudioModule.dll` + XML docs, Linux player `UnityPlayer.so` strings). Nothing was edited or run in Unity.

## What was verified and holds

- `test_audiometrics.py`: **33 tests, OK in 11.8 s** (venv `/home/user/ftf_audio_work/venv`; run as a script, pytest is not installed in the venv).
- BS.1770-4 / R128 in `audiometrics.py`: K-weighting table + analogue derivation, 400 ms / 75 % blocks, −70 LUFS absolute and −10 LU relative gate, momentary 0.4 s and short-term 3 s ungated, LRA per Tech 3342 (−70 / −20 LU gates, p95 − p10), true peak with the Annex 2 48-tap 4-phase FIR (coefficients match the annex; polyphase interleave correct; floored at sample peak). Schroeder EDC with Lundeby-style truncation, T20 = fit −5…−25 dB, EDT 0…−10 dB: correct. Every function named in A§15/A§16.4 exists.
- Mic maths A§11 / S§8.1: 20·log10(peak²) = 40·log10(peak); −20 < dB ⇔ peak > −10 dBFS; meter (dB+70)/70 = 1 + p/35; 0.429 at −20 dBFS, 0.714 at −10 dBFS, 0→1 in 0.667 s at 1.5/s; 128/44100 s per 16.7 ms frame = 17 %. All correct. Microphone API in 6000.3: `Start(string,bool,int,int)` returns null on failure, `GetPosition(string)`, `IsRecording(string)`, `End(string)`, `GetDeviceCaps(string,out,out)`; `AudioClip.GetData(Span<float>, int)` exists (allocation-free two-part ring read).
- Bob phase: `FtfHeadBobMath.Evaluate` gives y = A·sin(2π·phase), so **phase k + 0.75 is the trough (y = −A)**; phase wraps at 2, lateral = sin(π·phase) → two crossings per lateral cycle. Intervals 1/1.38 = 0.725 s, 1/1.67 = 0.599 s; with 20 ms steps 36.2 / 29.9 steps per cycle (0.72/0.74, 0.60/0.58). `SetMoveState` indeed ignores `sprinting`. A crossing test around each `state.Step` fits without touching the maths.
- `FtfRigSwitcher.RigChanged(prev, next)` exists, fires from `Swap` (also from `Initialize` in `Start`), swap at end of the hold. Assembler: one `LookLabRuntime/AudioListener`, check "≤ 1", build settings rewritten to the three scenes, root rebuilt each run — as S§10 says.
- Free keys: every Look Lab key goes through `LookLabKeyMap` (no other `Key.`/`KeyCode` polling outside the tour). Used: F1-F12 , . / N M B G J T C H L O P X F Z 1-5 Tab W A S D Q E LeftShift Esc. **I K R U V Y and 6-9, 0 are free** — S§10.3 is right.
- Mixer by code: `UnityEditor.Audio.AudioMixerController` (internal sealed) in 6000.3.29f1 has `static CreateMixerControllerAtPath(string)`, `CreateNewGroup(string,bool)`, `AddChildToParent`, `CloneNewSnapshotFromTarget(bool)`, `TargetSnapshot`, `snapshots`, `masterGroup`, `AddExposedParameter(AudioParameterPath)`, `exposedParameters` (settable); `AudioMixerGroupController.SetValueForVolume(controller, snapshot, float)`, `GetGUIDForVolume()`; `AudioGroupParameterPath` exists. "No public API, reflection builder, FtfAudioBus fallback" (S§2.3) is accurate and the reflection route is very likely to work.
- Unity behaviour statements: inverse rolloff min/d (−6 dB/doubling), spread 0 collapsing stereo on 3D sources, Doppler from per-frame displacement (listener jump spike), priority (lower = more important), 32 real / 512 virtual voices, exposed parameter leaves snapshot control once set — all correct as stated with their labels.

## Issues

**B-01 — major — S§5.5 / A§14.5 / A§15.2 A-FEET-E; S§0 anchor.** "minus the 2.95 dB that mono 2D steps read below stereo 2D sources … = −7.3 LU as heard"
- What is wrong: the −2.95 dB of R§1 is a **per-channel amplitude** gain (least-squares gain of the mono clip onto the mono mean of the recording, `measure_common.event_gain`, `ep1_file_check.csv`: steps +5.35 vs chain +8.3). The clip levels in `clip_as_built.csv` for mono clips are **single-channel** K-levels (e.g. WOOD FLOOR FOOT 1: channels = 1). A mono clip on a 2D source with a −3 dB per-channel pan has two channels of P/2 each: BS.1770 loudness (channel power sum) = P = the 1-channel file level. So "as heard" in LUFS the steps sit exactly where the file arithmetic puts them; the L-01 correction double-counts.
- Evidence: synthetic check with `audiometrics.k_weighted_level`: 1-channel −42.06 LUFS; same signal ×0.7071 on L and R −42.06; dual-mono −39.05. In loudness terms R§1 steps = file + 5.35 + 3.01 = file + 8.36 ≈ the +8.3 chain of the stereo beds. The spec contradicts itself: S§7 puts a mono narration asset at −23 LUFS and expects the render at R_E + 8 (≈ −23), i.e. 0 dB offset for mono 2D.
- Effect: A-FEET-E built as written makes the steps ~3 dB quieter relative to the bed than Ep 1; the anchor computes −35.37 instead of −34.89 (→ −30.4 vs −29.9 after G; A-ANCH unaffected within ±1.5).
- Fix: A-FEET-E = **R_E − 4.4 ± 2 LU** (≈ −35.5 LUFS, `k_weighted_level` per step window on the stereo render); night steps vs night bed ≈ R_N − 6.3; S§0 anchor −34.9 / −29.9; rewrite A§4 row "Mono clip on a 2D source" as "per channel −2.95 dB (amplitude); in LUFS a mono 2D clip equals its 1-channel file level"; reverse conflict C13 / L-01 and keep A-PAN (it is right in `rms_dbfs` terms: mono vs dual-mono −3 dB).

**B-02 — major — S§11.2 render set (AR-N-quiet, AR-N-step, AR-K-N, AR-Y-N, AR-U-N, AR-X-N).** "Bed rig idle 60 s (quiet zone)"; "standing in the hall, key 7 at t = 20 s and t = 40 s"
- What is wrong: in the night scene the opening drone plays from t = 0 for 60-90 s at R_N + 1 on the **Beds** leaf (same Ambience stem), and the night bed only starts at 5.5 s with a 3 s fade. Only AR-N-walk says "start at t ≥ 90 s".
- Effect (by arithmetic): AR-N-quiet Ambience p50 ≈ −38.5 LUFS instead of −53.6 (A-QUIET fails by 15 LU); AR-N-step: the 14 dB bed step is masked by the drone (A-STEP-BED fails); AR-K/Y/U-N `scare_to_bed` bed = drone + bed ≈ −36.1 (R_N + 3.5) so every night ratio reads ~3.5 LU low.
- Fix: every night scenario except AR-N-open starts its timeline at t ≥ 95 s (or a render flag disables the drone); evening event scenarios get ≥ 35 s of bed before the key so `scare_to_bed`'s default bed window [t0−30, t0−2] does not contain the 3 s load fade (AR-Y-E/U-E have exactly 30 s, AR-F4/F5/F6 only 20 s).

**B-03 — major — S§11.1 "Stems" / A§15.2 A-DRONE, A-HUM, A-BED, A-QUIET.** "the same scenario with all exposed category volumes at −80 dB except one"
- What is wrong: stems exist only per parent (Ambience = Beds + Positional). A-DRONE asks for drone p50 and the bed onset separately though drone and bed share the Beds leaf; A-HUM reads the Positional stem on AR-E-walk, which also carries the evening cars (spawners run, random 10-60 s, ST max ≈ R_E); A-BED/A-QUIET include the hum (+0.2-0.4 dB at night). `detect_onsets` cannot time a 3 s fade-in to ±0.1 s (it is tuned for sharp attacks).
- Fix: (a) a render flag `carsOff` for AR-E-walk/AR-E-quiet/AR-*-step (cars only in a dedicated AR-CARS render); (b) leaf-level stems: either one render per leaf with the other leaves at −80 (leaves are snapshot-driven, so use a "Stem" snapshot set or the exposed parents plus a drone-off flag), or `AudioRenderer.AddMixerGroupSink(AudioMixerGroup, NativeArray<float>, bool excludeFromMix)` (internal in 6000.3.29f1, the API the Recorder uses) to capture every group in one pass; (c) A-DRONE bed onset from the event log (Play() time), not from audio; (d) A-HUM measured over a standing segment at WalkLiving (start or end of AR-E-walk), not as p50 over the route (distance varies 2.7-8.7 m).

**B-04 — major — A§15.2 A-PRE and A-MENU.** "quiet-before = time before t0 with momentary < bed − 20 LU"; "game stems below −70 LUFS within 1 frame"
- What is wrong: momentary is a 400 ms window reported at its **end** time. After a cut at t_c the momentary value stays above bed − 20 LU until 0.396 s later, so the measured quiet-before is 4.5 − 0.4 = **4.1 s** and fails 4.5 ± 0.1 by design; with the default 100 ms hop it is also quantised to the tolerance. Same for A-MENU: no 400 ms window can drop 40 dB "within 1 frame" of the swap. R-E1-a's 5.7 s was measured from digital silence, not from momentary.
- Evidence: synthetic run (`audiometrics.momentary`, hop 10 ms): bed cut at 10.0 s, sting at 14.5 s → first quiet window end 10.40 s, quiet-before 4.10 s.
- Fix: measure cut and swap times on the 5 ms `rms_envelope` of the affected stem (first sample > 40 dB below the bed envelope median) against the event log; A-PRE = sting onset − cut time = 4.5 ± 0.05 s; keep `scare_to_bed` pre_dip_lu ≤ −20 LU as the depth check; A-MENU = envelope of Ambience+Foley stems ≥ 60 dB down within 20 ms of the logged swap.

**B-05 — major — S§10.2 / A§15.2 A-RIG, A-LIST.** "parents the listener under next.transform … also … checks once per LateUpdate that its parent is the active rig"
- What is wrong: `FtfRigSwitcher.Swap` calls `prev.gameObject.SetActive(false)` **before** raising `RigChanged`. With the follower on the listener object parented under the old rig, the follower (and listener) is deactivated first: if it subscribes in OnEnable and unsubscribes in OnDisable (the pattern S§10.2 implies), it never receives the event; its LateUpdate safety net does not run while inactive. Result: 0 enabled listeners after the first switch. Even with an Awake subscription there is a window with no listener, and an `FtfPeakGuard` on the listener object would drop out.
- Fix: keep `LookLabRuntime/AudioListener` unparented and always active; `FtfListenerFollower` (on that object or on the RigSwitcher) copies `switcher.Active.transform` pose every LateUpdate with `[DefaultExecutionOrder(+1000)]` (after FtfHeadBob writes the bob), sets the pose on `RigChanged` too, and raises `ListenerTeleported` when the copied position jumps. No reparenting, so A-LIST "exactly 1 at all times" holds structurally.

**B-06 — major — S§11.1 / S§11.2 render driver.** "Scenarios are driven by a demo script (`LookLabAudioCapture`, like `LookLabPlayerCapture`, reusing its walk route)"
- What is wrong: `LookLabPlayerCapture` has no walk: it teleports to still `WalkRouteNN` poses **in fly mode, bob off** (its header: "Walking views use fly mode … no head bob"). `LookLabViewer` moves only from `Keyboard.current` and only when `Cursor.lockState == Locked` (`live`), and returns early without a mouse; it has no programmatic move API. AR-E-walk / AR-*-feet / A-INT / A-SURF / A-STILL therefore have no driver.
- Fix: add a demo-side input seam to `LookLabViewer` (e.g. `SetScriptedInput(Vector2 axis, bool sprint, float yawDeg)` that bypasses `live`, used by the audio capture only), walk the `WalkRouteNN` positions as waypoints at 1.5 / 2.0 m/s through the same `Walk()` (so `SetMoveState` gets the real `cc.velocity`), and log per frame position, speed, bob phase and surface. Synthetic keys (tour-style `QueueStateEvent`) are not enough because of the cursor lock and steering.

**B-07 — major — S§11.1 Step 0 / A§15.1.** "a −20 dBFS 1 kHz tone must render at −20.0 ± 0.1 dBFS"
- What is wrong: ambiguous by 3-6 dB. A sine with −20 dBFS peak reads −23.01 in `rms_dbfs` (the library's own convention); a mono clip on `Bed2D` gets the −3 dB per-channel pan (A-PAN) and reads −26.0 RMS / −23.0 peak. A correct engine could "fail" the gate and trigger the R1-R3 fallbacks.
- Fix: "1 kHz sine, **stereo (dual-mono) PCM** clip at 48 kHz, sample peak −20.00 dBFS, `Bed2D`, volume 1, mixer 0 dB: render `sample_peak_dbfs` −20.0 ± 0.1 and `rms_dbfs` −23.0 ± 0.1 on both channels, 48 000 Hz, `silence_share` 0". Add the mono variant as the first A-PAN data point.

**B-08 — major — A§15.2 A-RAMP.** "Bed ramp, 10-90 % | 0.6-0.9 s | `momentary`"
- What is wrong: a 0.75 s ramp linear in dB has a 10-90 % time of exactly 0.8 × 0.75 = **0.60 s**, the lower bound of the window. Measured: 0.62 s (10 ms hop) and 0.60 s (100 ms hop) on a noise bed, so bed fluctuation decides pass or fail.
- Fix: target "10-90 % of the dB change = 0.60 ± 0.08 s" on a 50 ms `rms_envelope` (or momentary at 10 ms hop), or state the target as the estimated full ramp (t90 − t10)/0.8 = 0.75 ± 0.1 s.

**B-09 — major — A§15.2 A-TAIL.** "render decay / asset decay 0.8-1.2 | `decay_on_bed`"
- What is wrong: `decay_on_bed` stops at bed + 3 dB when that comes before −30 dB. AR-U (no pre-dip) has the located event only +12/+22 LU over the running bed, so the render decay is cut at ~10-20 dB depth while the asset (no bed) decays the full 30 dB: ratio well below 0.8 by construction. For AR-K the bed is cut, so it works.
- Fix: measure A-TAIL on the **Stingers stem** (no bed) with `schroeder_decay` (T20 render vs T20 asset, 0.8-1.2), or compare `decay_on_bed` at equal `reached_db` (pass the render's reached depth as `depth_db` to the asset measurement).

**B-10 — minor — A§15.2 A-RISE / A-Y.** "| A-RISE | Big sting attack | 4-80 ms | `event_features` |"
- `event_features` returns peak, RMS and centroid only; rise time is `scare_to_bed(...)['rise_ms']` (S§11.3 says so). Fix the function column for A-RISE and A-Y.

**B-11 — minor — A§1 #10.** "44 targets, 41 of them measured on offline renders or assets with the same tool"
- A§15.2 has 44 rows (S§11.3 45, A-BED-E/N split); 6 rows use no `audiometrics` function at all (A-2PC, A-REP, A-SURF, A-MIC, A-LOOK, A-LIST) → 38. Fix the count (and say S has 45 rows).

**B-12 — minor — S§9.2 / A§15.2 A-ASSET, A-VOICE, A-FEET-SET.** "48 kHz" vs "the override catches strays"; "voice floor ≤ −70 dBFS"; "max − min ≤ 3 LU"
- A-ASSET demands 48 kHz on every source file, S§9.2 tolerates strays (Freesound/ElevenLabs deliver 44.1 kHz): pick one (resample offline with soxr before import, then A-ASSET is right). `noise_floor_dbfs` = p10 of 50 ms frames: on a 2-8 s line trimmed to 50 ms lead/tail most p10 frames are speech → false fails; measure the floor on a ≥ 0.5 s room-tone take per session instead. `k_weighted_level` over the whole clip depends on how much tail each step clip keeps: use a fixed 150 ms window from the onset for A-FEET-SET and A-FEET-E. `hf_cutoff_hz` ≥ 12 kHz (40 dB under 1 kHz) can fail a dull but full-band voice: state it as "no codec low-pass below 12 kHz" and keep it advisory.

**B-13 — minor — S§2.1.** "`FtfPeakGuard` … ceiling −1.0 dBFS sample peak"
- A sample-peak ceiling at −1.0 dBFS does not guarantee ≤ −1.0 dBTP (inter-sample overs of 0.5-3 dB on transients). If ever used: ceiling −2.0 dBFS, or 4× oversampled detection.

**B-14 — minor — S§5.4 / S§1 FtfAudioPlayer.** "pitch uniform 0.97-1.03; gain uniform ±1.0 dB"
- `PlayOneShot` (Ep 1's method) plays with the source's current pitch; changing `source.pitch` per step also re-pitches the still-sounding previous step. State that jittered cues play on a pooled AudioSource per voice with `Play()`, and that the event log records the pitch actually set. (Unity 6's `AudioRandomContainer` offers no-repeat + pitch/volume randomisation but does not expose which clip played, so the own cue code is justified — worth one line in DECISIONS.)

**B-15 — minor — S§2.2 PreScare / Menu.** "**0.02 s** … avoids a click"; "Menu … 0 s, applied at the rig swap"
- A 20 ms fade on a bed with 86-88 % of its energy below 250 Hz is about one cycle at 50 Hz: it still produces a thump (Ep 1's Stop() was a click too). Keep it (it is the Ep 1 hard cut) but add it to the by-ear list and record the envelope in AR-K. Trigger `Menu` from `RigChanged(next == menu rig)`, not from F7, so key 5 is covered; transition to `Play` at every scene load (the mixer state survives `LoadScene`; key N after K would start the new scene muted).

**B-16 — minor — S§4.2 / S§4.3 small unspecified values.** "scene load, 3.0 s fade-in (linear in dB)"; "Night opening drone … `Underscore`"
- "Linear in dB" from which floor? From −80 dB the first 2 s are inaudible; state the floor (e.g. −40 dB → 0 dB) or use linear amplitude like the picture fade. Give the drone source position (blend 0.29 pans 29 % of it): at the listener or at the house centre. Define the zone for listener positions outside both boxes (Menu rig at z −4): Loud.

**B-17 — minor — S§5.2 / S§10.1 assembler idempotency.** "MeshColliders of `Shell_Living`, `Shell_Hall`, `Shell_Bedroom` → `FtfSurface_Wood`"
- These colliders live outside `LookLabRuntime` and survive assembler runs (the assembler only adds colliders where none exist), so the step must set `sharedMaterial` on existing colliders every run (not only on new ones) and FTF-CHECK it; after a `SetBuilder` run the colliders are gone until the assembler runs again (trap R9, fine). The rug triggers under `LookLabRuntime/Audio/Surfaces` are correctly rebuilt.

**B-18 — minor — S§11.1 timing clock.** "`Time.captureFramerate = 50` … event-log CSV (t, …)"
- `FtfRigSwitcher` and `FtfScreenFade` run on unscaled time; whether `Time.unscaledDeltaTime` follows `captureDeltaTime` in 6000.3 is not documented in the shipped XML. Log `t` as rendered samples / 48000 (the WAV clock) plus `Time.frameCount`, and verify in Step 0 that a rig switch takes 2.5 s of rendered audio; else set `useUnscaledTime = false` in render runs.

**B-19 — minor — S§11.2 AR-LOOP.** "bed with `AudioSource.time` set 20 s before the loop end"
- Beds are Streaming Vorbis (S§9.2); seeking with `time` (float seconds) is imprecise on compressed streams. Use `timeSamples`, and keep the asset-level `loop_seam` as the primary seam check.

**B-20 — minor — S§8.2 mic ring.** "`lengthSec = 1`, loop … Scan all new samples since the last frame"
- A frame or load hitch ≥ 1 s aliases the ring position (new samples cannot be counted). Resync (skip the scan, store the position) when `unscaledDeltaTime` > 0.5 s or after focus gain. Test values: use −9.9 / −10.1 dBFS rather than exactly −10 for "does not fire" (float rounding in `Mathf.Log10`).

**B-21 — minor — S§14 R1-R3 (evidence that lowers the risk).** "`AudioRenderer` may deliver silence [L, untested]"
- The 6000.3.29f1 Linux player contains "FMOD failed to initialize any audio devices, running on emulated software output with no sound", "FMOD initialized on nosound output", a `fmod_output_nosound_nrt` path and "FMOD failed to switch to output recorder": with no device the player falls back to NoSound (audio stays enabled) and `AudioRenderer.Start` swaps FMOD's output to an internal recorder. R1 is therefore more likely fine than the text suggests; Step 0 still decides. Add `AudioSettings.outputSampleRate == 48000` and `AudioSettings.GetConfiguration()` to the Step 0 log.

**B-22 — minor — A§15.3 by-ear list incomplete.**
- Missing: (a) footstep timing against the camera dip (phase 0.75 = trough is our choice) at walk and sprint; (b) the PreScare and Menu cuts (thump/click, B-15); (c) located event and room hum through walls without occlusion: direction plausible, hum not "in the wrong room"; (d) mono fold-down of the wide night bed (corr 0.3) on laptop speakers — or make it automatic: mid-only level ≥ stereo level − 3 dB; (e) N14 big stings of 3 s cannot show a measurable T20 of 5 s unless faded to silence (`schroeder_decay` needs ≥ 35 dB range): state minimum sting length ≈ 0.6 × T20 + 0.5 s or allow a tail fade.

**B-23 — minor — A§15.2 A-UNIQ.** "`estimate_unique_samples` on the stem"
- Its threshold is uncalibrated (its own docstring) and ±3 % pitch jitter moves MFCCs; use the event log only for A-UNIQ, keep the estimator as information.

## Verdict

0 critical, 9 major, 14 minor. The architecture of A§14 fits this project as written: package and asmdef direction (FtfAudio → FtfLook, never LookLab), the `FtfHeadBob` step event at phase k + 0.75 (= trough, bob maths untouched), the internal mixer API (present in 6000.3.29f1), free keys, AudioRenderer in the Linux player, and the microphone maths are all sound. What is not ready is A§15: one target value is wrong (B-01, steps 3 dB too quiet), several night targets fail by construction because the opening drone overlaps the scenarios (B-02, B-03), two timing targets carry a 0.4 s window bias (B-04), A-RAMP and A-TAIL fail on correct implementations (B-08, B-09), and Step 0 is ambiguous (B-07). On the recreation side the listener follower must not be reparented under rigs that get deactivated (B-05), and the walk renders need a scripted-input seam in `LookLabViewer` (B-06).
**Phase B can start from A§14/A§15 once B-01…B-09 are fixed in S§0, S§5.5, S§10.2, S§11.1-S§11.3 and the matching A§14/A§15 rows**; the minors can be folded in by the implementing tasks (each as a DECISIONS line where it changes an [ours] value).
