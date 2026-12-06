# Microphone system of Episode 1 (key M)

Task T11 (OPUS), 2026-12-05. Build: Fears to Fathom Episode 1, itch v1.1.2, Unity 2018.4.14f1, Mono.
Sources: decompiled `Assembly-CSharp` (local only, `WORK/decompiled/`), scene-serialized values read with UnityPy + TypeTreeGenerator (`tools/code/dump_mic_fields.py`), public evidence `evidence/public/` (P001, P015).
No game code is copied here except the two one-line formulas in M§3, whose exact text carries the finding. Everything else is paraphrased with file and line (line numbers refer to the local decompiled files).

Labels: **CONFIRMED** = read directly in code or serialized data; **LIKELY** = follows from code plus documented Unity behaviour, not run; **SPECULATION** = estimate or plausible guess, not evidenced.

## M§1. Summary

- One script opens the microphone (`micInput`), two scripts read its level (`micProcess`, `openBlinds`). No other file reads `micInput.MicLoudness` or calls the `Microphone` API (grep over all 693 decompiled files). CONFIRMED.
- The level is the **largest squared sample** in the newest 128 samples (2.9 ms at 44.1 kHz), taken once per rendered frame, with no smoothing. CONFIRMED.
- Both readers convert it with `20·log10(peak²)`, which equals **40·log10(peak)**: the "dB" value in the game is **twice the peak level in dBFS**. CONFIRMED (maths).
- The only gameplay use: at the big ground-floor window in the night scene, while the figure ("hello grandpa") is visible and the player crouches at the blinds, a frame whose peak is **above -10 dBFS** (game "dB" above -20) makes the figure **stare** at the player: stare animation, the figure's own sound stops, the "HORROR BUILT" sting plays, 0.2 s later a 3 cm camera shake for 0.2 s plus a short "scared" one-shot at 0.7, subtitles, and Steam achievement `ach_02` after 5.2 s. One-shot, no cooldown needed. CONFIRMED.
- The mic meter (`micProcess`, UI Slider) exists in both gameplay scenes but its Slider object is **inactive** and nothing in code activates it: in Episode 1 the meter is computed but never shown. CONFIRMED (inactive at load, no code reference); never shown at all is LIKELY (animation bindings not checked).
- Without a microphone the mechanic fails silently: no crash in gameplay, the level stays 0, the stare never fires. LIKELY (see M§7).
- Store page: "Use microphone for enhanced experience" (P001): the mic is optional by design. CONFIRMED (public).

## M§2. Where the components are (serialized, `dump_mic_fields.py`)

| Scene (file) | Object | Component | State | Serialized values |
|---|---|---|---|---|
| main menu (level0) | - | none of the mic scripts | - | mic is **not** opened in the menu. CONFIRMED |
| Scene 1 (level1, evening) | `GM` | `micInput` | active, enabled | no serialized fields (all private/static). CONFIRMED |
| Scene 1 (level1) | `GM` | `micProcess` | active, enabled | `rr = 1.5`, `soundSlider = Subs/SliderVertival_5`, `db = 0` (overwritten every frame). CONFIRMED |
| Scene 1 (level1) | `Subs/SliderVertival_5` | UI `Slider` | **GameObject inactive** (parent canvas `Subs` active) | min 0, max 1, value 0.521, wholeNumbers off, direction LeftToRight (despite the name), interactable on; canvas `Subs` = Screen Space - Overlay. CONFIRMED |
| Scene 1 (level1) | `BLINDS/blinds1 skeleton*/blind trigger` (6x) | `openBlinds` | active, enabled | all `onHelloGrandpa = 0`, all figure/sting references null; two have `windowCode = "Ground Window Big"`. The mic check runs but can never pass its gate here. CONFIRMED |
| Scene 1 Dark (level2, night) | `GM` | `micInput`, `micProcess` | active, enabled | same as level1: `rr = 1.5`, slider `Subs /SliderVertival_5` inactive, same Slider values. CONFIRMED |
| Scene 1 Dark (level2) | `blinds1 skeleton/blind trigger` | `openBlinds` | active, enabled | **the live one**: `windowCode = "Ground Window Big"`, `onHelloGrandpa = 1`, `helloGrandpa = hello grandpa`, `horrorBuilt = sounds/HORROR BUILT`, `eerie = sounds/EERIE`, `eerieSound = eerie`, `littleScared = little scared when see hello grandpa`, `playerAudioSource = FirstPerson-AIO`, `playerController = FirstPersonAIO`, `blindVolume = 0.5`; `crouchText` found by tag at Start. CONFIRMED |
| Scene 1 Dark (level2) | 5 other `openBlinds` | | active, enabled | `onHelloGrandpa = 0`, references null: inert for the mic. CONFIRMED |
| Scene 1 Dark (level2) | `hello grandpa` | `helloGrandpaMesh` | **GameObject inactive** until activated | `playerCamera = FirstPerson-AIO/HeadJoint/Player Camera`. Activated by `TRIGGERS/Call mum aleart` (`callMumNotificationAleart`) when the player enters it after drinking water. CONFIRMED |
| Scene 1 Dark (level2) | `FirstPerson-AIO/HeadJoint/Player Camera` | `CameraShake` | enabled | `shakeAmount = 0.03` (m), `decreaseFactor = 1`. CONFIRMED |

## M§3. Mechanism, step by step

### Capture (`micInput.cs`)

| Item | Value | Label / reference |
|---|---|---|
| Device | `Microphone.devices[0]` (first listed device, by its name); the name is chosen only if `_device` is null, which it always is (private, never set elsewhere) | CONFIRMED, `InitMic` l.15-22 |
| Device used for reading the position | `Microphone.GetPosition(null)` = the **default** device, not necessarily the one recording | CONFIRMED l.33; consequence LIKELY, see M§7 |
| Start call | `Microphone.Start(device, loop = true, lengthSec = 999, frequency = 44100)` | CONFIRMED l.21 |
| Buffer | 999 s ring buffer = 44,055,900 samples, mono; about 88-176 MB depending on Unity's internal sample format | samples CONFIRMED (maths); memory LIKELY |
| Sample rate | 44.1 kHz requested; no `GetDeviceCaps` check | CONFIRMED; what Unity does with a device that cannot do 44.1 kHz: not known |
| When it starts | `OnEnable` (scene load, since `GM` is active), sets `_isInitialized = true` | CONFIRMED l.55-59 |
| When it stops | `OnDisable`, `OnDestroy`, and **on focus loss** (`OnApplicationFocus(false)` ends the recording and clears `_isInitialized`); on focus gain it restarts | CONFIRMED l.61-83 |
| Window | `_sampleWindow = 128` samples = **2.90 ms** | CONFIRMED l.11 |
| Window position | read offset = `GetPosition(null) - 129`, i.e. samples [pos-129, pos-2]; if the offset is negative (first 2.9 ms after a start or after each 999 s wrap) the level is 0 | CONFIRMED l.33-37 |
| Loudness | `max(x[i]²)` over the 128 samples: **squared peak**, not RMS, no mean, no epsilon | CONFIRMED `LevelMax` l.29-48 |
| Update rate | `Update` (once per rendered frame) writes the static `MicLoudness` | CONFIRMED l.50-53 |
| Smoothing | none on the level | CONFIRMED |
| Allocation | a new `float[128]` every frame (GC garbage, harmless at this size) | CONFIRMED |

Coverage: only the newest 2.9 ms of each frame is inspected. At 60 fps that is 17 % of the signal (30 fps: 9 %, 144 fps: 42 %). A sustained sound is caught; a short transient is caught only if it overlaps the window, so the mechanic is **frame-rate dependent** (more sensitive at high fps). CONFIRMED (maths). A 5 ms clap above threshold at 60 fps is caught with roughly (5 + 2.9) / 16.7 ≈ 47 % probability per clap. SPECULATION (idealised estimate).

### Conversion (both readers, identical line)

```
db = 20f * Mathf.Log10(Mathf.Abs(micInput.MicLoudness));
```
`micProcess.cs` l.22, `openBlinds.cs` l.65. CONFIRMED.
Because `MicLoudness` is already squared: `db = 20·log10(p²) = 40·log10(p)` = **2 × peak dBFS** (p = |sample| peak, full scale 1.0). Reference 1.0, no epsilon: a level of exactly 0 gives `-Infinity` (no exception; comparisons with -inf are false). The `Abs` is redundant. CONFIRMED (maths).

### Trigger (`openBlinds.cs`)

```
if (db < 1f && db > -20f) SeenHelloGrandpa();
```
`openBlinds.Update` l.66-69, evaluated **every frame** in every `openBlinds` instance (6 per gameplay scene, incl. inert ones). CONFIRMED.

- Window -20 < db < 1 ⇒ 10^-0.5 < p < 10^0.025 ⇒ **-10 dBFS < peak < +0.5 dBFS**. Float mic samples do not normally exceed 1.0, so in practice: **any frame with a peak above -10 dBFS (|x| > 0.316)**. The upper bound has no practical effect. CONFIRMED (maths); "samples ≤ 1.0" LIKELY.
- Gate inside `SeenHelloGrandpa` (l.99-110), all required: `windowCode == "Ground Window Big"`, `onHelloGrandpa` true, `aroundWindow` (player inside this blind trigger, set by `OnTriggerEnter/Exit`), `helloGrandpa.onScreen` (figure in front of the camera with viewport x in (0, 0.7) and y in (0, 1), `helloGrandpaMesh.Update` l.25-26), `playerController.isCrouching`. CONFIRMED.
- Game state: only the night scene (Scene 1 Dark) has an armed instance (M§2). The figure object is activated by the "call mum" alert trigger after the water is drunk (`callMumNotificationAleart.OnTriggerEnter`). So the check can pass only after that point, at that window, crouched, figure on screen. CONFIRMED.
- Hold time: none. One frame above threshold is enough. Hysteresis: none. Cooldown: not needed, it is one-shot: `onHelloGrandpa = false` after firing (l.108); opening the inside exit door also clears it (`DoorHelloGrandpa.Update` l.84/94). CONFIRMED.
- Related but **not mic-gated**: crouching at the same window with the figure on screen (and `Ended` ≠ 1) plays the `eerie` clip once on the `EERIE` source (l.70-75). CONFIRMED.

What the trigger does (`SeenHelloGrandpa` + `DoStare`, l.82-110): figure animator `stare = true`; the figure's own AudioSource stops; `grandpaSeen = true`; `HORROR BUILT` source plays; after 0.2 s camera shake for 0.2 s (`CameraShake`, ±0.03 m random offset per frame, decay 1/s, CONFIRMED values) and `PlayOneShot(little scared…, 0.7)` on the player source; subtitle; after 5 s more achievement `ach_02` and a second subtitle; after 5 s more the subtitle closes. When the figure then leaves the screen, `helloGrandpaMesh` sets PlayerPrefs `HelloGrandpaSorted = 1` and hides the figure, which unlocks the mom phone conversation (`phone.cs` l.43). CONFIRMED. The door route also sets `HelloGrandpaSorted = 1` (`DoorHelloGrandpa` coroutines) but arms the jumpscare (`jumpscareCube.DoorOpened`). Whether the mic route is the only safe way to the phone conversation is a story-flow question for T12; not settled here.

### Meter (`micProcess.cs`, l.20-31)

| Step | Value | Label |
|---|---|---|
| dB | `db = 40·log10(p)` (as above) | CONFIRMED |
| Dead code | `if (db < 1) { … }` whose body has no effect in the compiled code (decompiles to discarded expressions); the original intent (maybe a floor at -20) is lost | CONFIRMED (no effect); intent SPECULATION |
| Remap | `raw = Remap(db, -70, 0, 0, 1) = (db + 70) / 70 = 1 + peak_dBFS / 35`, **unclamped** (`ExtensionMethods.Remap` is plain linear) | CONFIRMED |
| Slew | `final = MoveTowards(final, raw, rr · dt)`, `rr = 1.5` per second (serialized): linear slew limit of 1.5 meter units/s (0 → 1 in 0.67 s), same speed up and down | CONFIRMED |
| Output | `soundSlider.value = final`; Unity's Slider clamps the displayed value to [min 0, max 1]; the private `final` itself is not clamped | CONFIRMED (code + serialized min/max); Slider clamping LIKELY (standard uGUI behaviour) |
| Range | meter 0 at peak -35 dBFS, 1 at 0 dBFS; trigger threshold sits at meter 0.714 (= 5/7) | CONFIRMED (maths) |
| Quirk | with digital silence (level exactly 0, e.g. no mic, device not recording) `raw = -inf`, so `final` falls by 1.5 per second without limit (after 10 min: -900); the meter would then need minutes to come back. Invisible in Ep 1 because the Slider is inactive | CONFIRMED (maths) |
| Visibility | Slider GameObject `SliderVertival_5` inactive in both scenes; only `micProcess` (and the ES3 save manager's id table) reference it; no script calls `SetActive` on it | CONFIRMED; never shown via animation LIKELY |

### Settings and calibration

None. No device picker, no mic toggle, no sensitivity, no calibration step, no PlayerPrefs key for the mic (grep of all decompiled files). CONFIRMED. The only "setting" is the OS: default device, input gain/boost, AGC, privacy permission. LIKELY.

## M§4. The maths in our own words (pseudo-code)

```
every rendered frame:
    pos = mic_write_position(default_device)          # in samples, 44.1 kHz ring of 999 s
    if pos - 129 < 0:  level_sq = 0
    else:              level_sq = max(s*s for s in clip[pos-129 : pos-1])   # 128 samples, 2.9 ms
    game_db = 20 * log10(level_sq)                     # = 40*log10(peak) = 2 * peak_dBFS ; -inf if silent

    # meter (hidden in Ep 1)
    target = (game_db + 70) / 70                       # = 1 + peak_dBFS/35, unclamped
    meter  = move_towards(meter, target, 1.5 * dt)     # linear slew, 1.5 /s
    slider.value = clamp(meter, 0, 1)

    # trigger (night scene, big ground window only)
    if -20 < game_db < 1:                              # peak above -10 dBFS
        if window == "Ground Window Big" and armed and player_in_blind_trigger
           and figure_on_screen(x<0.7) and crouching:
            stare(); armed = false
```

## M§5. Input level → meter → trigger

Peak level of the newest 2.9 ms window (dBFS). Meter = steady-state displayed value (after the slew settles). Trigger = whether a frame at that level fires the stare when the gate is open.

| Peak (dBFS) | Peak (linear) | game "db" | Meter target (raw) | Meter shown | Trigger |
|---|---|---|---|---|---|
| silence (0) | 0 | -inf | -inf | 0 | no |
| -60 | 0.001 | -120 | -0.714 | 0 | no |
| -50 | 0.0032 | -100 | -0.429 | 0 | no |
| -40 | 0.010 | -80 | -0.143 | 0 | no |
| -35 | 0.018 | -70 | 0.000 | 0 | no |
| -30 | 0.032 | -60 | 0.143 | 0.14 | no |
| -25 | 0.056 | -50 | 0.286 | 0.29 | no |
| -20 | 0.100 | -40 | 0.429 | 0.43 | no |
| -15 | 0.178 | -30 | 0.571 | 0.57 | no |
| -12 | 0.251 | -24 | 0.657 | 0.66 | no |
| -10 | 0.316 | -20 | 0.714 | 0.71 | no (boundary, strict >) |
| -9 | 0.355 | -18 | 0.743 | 0.74 | **yes** |
| -6 | 0.501 | -12 | 0.829 | 0.83 | **yes** |
| -3 | 0.708 | -6 | 0.914 | 0.91 | **yes** |
| 0 | 1.000 | 0 | 1.000 | 1.00 | **yes** |

Formulas: game_db = 2·L; raw = 1 + L/35; trigger ⇔ L > -10 dBFS (L = peak dBFS). CONFIRMED (maths from the code above).

What real input would do (all **SPECULATION**, no measurement; assumes default Windows gain, no boost, a headset or desk mic):

- Quiet room (fan, PC hum): peaks around -60 to -45 dBFS → meter 0, no trigger.
- Normal speech at a desk mic (50 cm): peaks around -30 to -18 dBFS → meter 0.15-0.5, no trigger.
- Normal speech into a headset boom (2-5 cm): peaks around -18 to -8 dBFS → often crosses -10 dBFS on stressed syllables → trigger likely within a sentence.
- Raised voice, shout, laugh, cough, clap near the mic: -10 to 0 dBFS → trigger, often on the first loud frame.
- Keyboard clicks (including pressing C to crouch) near a desk mic: peaks perhaps -30 to -12 dBFS; a mechanical keyboard next to a sensitive mic could cross -10 dBFS and fire the stare without the player speaking.
- Mic boost (+20/+30 dB) or aggressive AGC moves all of these up and makes ordinary speech trigger.

In short: the design reads as "make a loud noise while peeking and he sees you"; at typical consumer settings quiet speech does not fire, loud speech does.

## M§6. Timing

| Item | Value | Label |
|---|---|---|
| Detection latency | 1 frame (+ the 2.9 ms window, + OS capture latency) | CONFIRMED (+ LIKELY for OS latency) |
| Read order | `micInput.Update` and the readers run in the same frame with unspecified script order, so a reader may see last frame's value (≤ 1 frame extra) | LIKELY |
| Stare sequence | t=0 stare + HORROR BUILT; t=0.2 s shake (0.2 s) + scared one-shot + subtitle 1; t=5.2 s ach_02 + subtitle 2; t=10.2 s subtitle closes | CONFIRMED |
| Meter slew | 1.5 units/s linear | CONFIRMED |

## M§7. No mic, permission denied, wrong device

- **No device**: `Microphone.devices` is empty, so `devices[0]` throws `IndexOutOfRangeException` inside `OnEnable` (logged, not fatal); `_isInitialized` stays false, `_clipRecord` stays null. In `Update`, `GetPosition(null)` returns 0 (LIKELY), so the method returns before touching the null clip: level 0, no further error. Every focus gain retries `InitMic` and throws again. Result: no crash, meter at its minimum, the stare never fires. Code path CONFIRMED; runtime values LIKELY.
- **Permission denied** (Windows privacy setting): the device is usually still listed and recording yields silence, so the level is 0 and the stare never fires. LIKELY/SPECULATION (OS behaviour not tested).
- **Device mismatch**: recording starts on `devices[0]` by name, but the position is read from the default device (`null`). Unity documents null as "the default microphone" (6000.3 Start remarks; same semantics in 2018). If the first listed device is not the default one, `GetPosition(null)` refers to a device that is not recording, returns 0, and the mechanic is dead without any error. LIKELY as a mechanism; whether `devices[0]` is the default on Windows is SPECULATION. This may be behind the community thread "Mic not working" (P015, not opened). SPECULATION.
- **Focus loss**: alt-tab stops the recording; it restarts on return. During the first 2.9 ms after restart the level is 0. CONFIRMED.
- Recording runs for the whole gameplay scene (both scenes), not only at the window; the OS mic-in-use indicator would be on all the time. CONFIRMED (component active from scene load) / LIKELY (indicator).

## M§8. Episode history (public, for A§11)

Ep 1 is the only episode whose Steam store page asks for a microphone ("Use microphone for enhanced experience", P001); Ep 2-6 list "Player voice activity". The visual report records a visible mic-level meter from Episode 2 and a red mic icon in Episode 6 (visual report §9 table, figs 12 and 16), and §8.1 names the window stare as the one audio-to-visual link in Ep 1 ("camera shake … gated by microphone loudness"). This file confirms that link and adds the exact threshold. No code of Ep 2-6 was examined.

## M§9. Recreation notes (Unity 6000.3, Built-in, for Phase B)

API differences 2018.4 → 6000.3:

- The `Microphone` class is unchanged in shape: `devices`, `Start(deviceName, loop, lengthSec, frequency)`, `End`, `GetPosition`, `IsRecording`, `GetDeviceCaps`; null/empty device name = default microphone; `Start` returns null if recording fails (6000.3 scripting reference, read 2026-12-05). CONFIRMED (docs). The original code compiles in Unity 6 as is. LIKELY.
- The 6000.3 docs now recommend `AudioSettings.outputSampleRate` as the frequency. CONFIRMED (docs).
- Platform permission: macOS builds need the "Microphone Usage Description" player setting or recording is silent/blocked; mobile/Web need `Application.RequestUserAuthorization(UserAuthorization.Microphone)`. The target here is Windows standalone (Direct3D 11), where Windows privacy settings can silence the device without an error. LIKELY (general Unity/OS knowledge, not re-checked per page).

Rebuild that keeps the feel:

1. **Keep the measure and threshold**: peak (max |x|) in dBFS; fire when a peak above **-10 dBFS** is seen while the gate is open (equivalently game_db = 40·log10(peak) > -20). Keep "one loud moment is enough", no hold time, one-shot per event. Keep the meter law `meter = clamp01(1 + peak_dBFS/35)` with a linear slew of 1.5/s if a meter is shown (Ep 2+ style; Ep 1 hides it).
2. **Fix the device mismatch**: pick one device name (default: null, or a saved choice) and use the same name for `Start`, `GetPosition`, `IsRecording` and `End`.
3. **Fix frame-rate dependence**: scan all samples written since the last frame (handle the ring wrap) instead of only the newest 128. This catches short transients at any fps, so it is slightly more sensitive than the original at 60 fps; if tests show too many false triggers from keyboard clicks, require the peak to persist across ≥ 2 blocks of ~10 ms or raise the threshold by 2-3 dB. Record the choice in DECISIONS.md.
4. **Small buffer**: `lengthSec = 1` with `loop = true` is enough (the original 999 s costs ~88-176 MB). Use `GetDeviceCaps` and request `AudioSettings.outputSampleRate` clamped to the device range (0,0 = any rate).
5. **No per-frame allocation**: reuse one float buffer.
6. **Only record when needed**: open the mic when the gated situation is reachable (or at scene start like the original if latency matters), close it in menus; keep the stop-on-focus-loss / restart-on-focus behaviour.
7. **Graceful no-mic**: check `Microphone.devices.Length == 0`, a null clip from `Start`, and `IsRecording`; on failure log once, set a "mic unavailable" state, keep level = -inf, and never throw. Clamp the meter state to [0, 1] so it recovers immediately when sound returns.
8. **Settings** (not in Ep 1, recommended): mic on/off, device dropdown, input sensitivity offset (dB added before the threshold, default 0), a test meter in the options screen. A mic-off player gets the Ep 1 experience without the mic payoff; whether a non-mic alternative trigger should exist is a game-design call for the human.
9. **Debug**: per CLAUDE.md, a debug key that injects a level (e.g. -5 dBFS for one frame) so the event can be tested in the cloud container, which has no microphone.

## Not done / open

- Not run: no live test with a real microphone (the container has none). All runtime behaviour without a mic or with a denied permission is LIKELY, not observed.
- Animation clips that might activate the meter Slider were not checked (paths are hashed in builds); the raw string search found the Slider name only once per scene file.
- Unity 2018.4 internal format of the mic clip (memory size) not checked.
- The `db < 1` no-op in `micProcess` was judged from the decompiled C#, not from IL.
- Story-flow consequences (is the mic route the only safe route to the phone call?) left to T12.
- Episodes 2-6 mic code not examined (no files).
