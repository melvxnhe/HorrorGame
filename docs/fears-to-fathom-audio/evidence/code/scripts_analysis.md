# Script analysis: footsteps, ambience, scares, voice/subtitles, music, radio/TV/phone, UI, volume and fades (T12)

Evidence key **K** (summary in `findings_code.md`, cited as K§1-K§9). Sections of this file are cited from other files as **KS§n** (e.g. KS§4.2); inside this file plain "§n" is used. Episode 1, itch build v1.1.2 (Unity 2018.4.14f1, Mono). Microphone (`micInput`, `micProcess`, the mic gate in `openBlinds`) is covered by T11 in `mic_system.md` (key M) and only cross-referenced here.

**Sources.** Decompiled C# in `WORK/decompiled/Assembly-CSharp/` (local only; file and method names are given, code is paraphrased, no code is copied). Lean GUI / Lean Transition DLLs were decompiled locally for this task (`WORK/decompiled_lean/`, same rule). Serialized values come from the scenes via `tools/code/dump_script_fields.py` (dump kept in `WORK/t12_fields.json`), surface materials via `tools/code/dump_surfaces.py`, step timing via `tools/code/step_timing.py`. Object paths match `evidence/files/sources.csv` (`scene` + `object_path`).

**Labels.** CONFIRMED = read in code and/or scene values. LIKELY = follows from code + values but depends on runtime behaviour not observed (no live capture exists). SPECULATION = everything else. dB values are 20·log10 of the linear gain.

**What runs at all.** A census of every MonoBehaviour in the three scenes (script name, count, active-and-enabled count) was taken with `dump_script_fields.py`. Facts that shape everything below (CONFIRMED):

- The player controller in both gameplay scenes is **`FirstPersonAIO`** (one instance per scene on `FirstPerson-AIO`, inactive at load, switched on by the rig scripts). The Standard Assets `FirstPersonController`, `RigidbodyFirstPersonController` and `HeadBob` are compiled into the assembly but **not placed in any scene**.
- **No `FPE*` and no `Demo*` component exists in any scene.** All of their audio code (pickup/impact sounds, audio diaries with fade-out, journal sounds, demo radio/toilet/cabinet/idol/card-scanner sounds) is dead code in this build. The four `generic*` clips in `resources.assets` (`clips.csv`, referenced_by_n = 0) are the defaults that `FPEInteractablePickupScript.Awake` / `FPEInteractableInventoryItemScript.Awake` would load with `Resources.Load`; they never play.
- Zero AudioMixer, zero filters, zero reverb zones (F, `audio_settings.md`). No script in the game assembly touches `AudioListener` (volume or pause), `Time.timeScale`, `.pitch`, `PlayClipAtPoint`, `PlayScheduled` or `PlayDelayed` (grep over all game files; the only `timeScale` hit is in the unused Standard Assets rigidbody controller).

---

## 1. Third-party origin of the controller and kit code

Our project must not reuse any of this code (CLAUDE.md rule 5; also not ours to reuse).

| Code | Identification | Used in Ep 1 scenes | Label |
|---|---|---|---|
| `FirstPersonAIO` (one file, nested `DynamicFootStep`, `AddComponentMenu("First Person AIO")`) | "First Person All-in-One", a free Unity Asset Store controller; the component menu name is in the code, the author/vendor is not | yes: walking controller, head bob, **footsteps** | name CONFIRMED; vendor LIKELY (same verdict as the visual report §2 table) |
| `FPEInteractionManagerScript`, `FPEInteractable*Script`, `FPEInventoryManagerScript`, `FPEPutBackScript` | prefix "FPE" and class layout match the "First Person Exploration Kit" asset (pickup/put-back, audio diaries, journal); no namespace, comment or URL survives in the decompiled code | **no** (0 instances) | kit identity LIKELY (name match only) |
| `Demo*` (cabinet, toilet, radio, idol, card scanner, sliding door, switch, level-box trigger, debug helper) | demo-level scripts that ship with that kit (they reference the FPE base classes / the same interaction style) | **no** (0 instances) | LIKELY |
| `UnityStandardAssets.Characters.FirstPerson.*` | Unity Standard Assets (namespace in the code) | **no** | CONFIRMED |
| `LeanPlaySound`, `LeanPulse`, `LeanAudioSourceVolume` (LeanTransition.dll / LeanGUI.dll) | Lean Transition / Lean GUI by Carlos Wilkes (HelpURL to carloswilkes.com in the DLL) | `LeanPlaySound` (phone UI clicks), `LeanPulse` (notification); `LeanAudioSourceVolume` not placed | CONFIRMED |
| `CameraShake` (shakeDuration/shakeAmount/decreaseFactor) | widely copied public snippet; origin not provable | yes (night scene, mic stare only) | SPECULATION on origin |

Everything else audio-related (`soundManager`, `audioControl`, `horrorEventsHandler`, `jumpscareCube`, `parentsRoomGrandpa`, `radio`, `tvScript`, `alarmSoundFadeIn`, `Door*`, `waterBottle`, `food`, `Oven`, `sink`, `audioList`, `bookClickDetector`, `sleepCamRaycast`, `bedSwitch*`, `carSpawner`/`carScript`, `copCar`, `EnableSound`, `footstepsTrigger`, `notifCaller`, `showThisSub`, `typewriterEffect`, `introSubChain`, `mainMenuManager`, `gameManager`) is game-specific (lower-case naming, story strings, story PlayerPrefs keys). CONFIRMED as game code by content; authorship LIKELY the developer.

---

## 2. Footsteps

### 2.1 Mechanism (`FirstPersonAIO.FixedUpdate`, dynamic footstep branch) — CONFIRMED

- **Mode.** `fsmode = Dynamic` (1), `materialMode = physicMaterial` (0) in both scenes.
- **Timing source: head-bob phase, driven by measured speed.** Each physics step (Fixed Timestep 0.02 s, `globalgamemanagers` TimeManager) the controller measures its horizontal speed `v` from the rigidbody's position change, then advances a bob phase: `cycle += v / (1 + v·f·0.2) · dt / f` with `f = headbobFrequency = 1.5`. A step fires when `cycle` exceeds `next`; then `next = cycle + 0.5`. So there are exactly **two steps per bob cycle**, the step rate equals the vertical-bob rate, and steps stop the moment the body stops moving (walking into a wall gives no steps). There is no stride/distance counter and no animation event.
- **Not phase-locked to the bob trough.** `next` is set from the phase at the last step (and at landing), so steps keep a fixed but arbitrary phase relative to the visual bounce; because the interval is rounded up to whole physics ticks (below), the step phase drifts against the bob by about 0.01 cycle per step. LIKELY imperceptible.
- **Surface detection.** A downward `Physics.Raycast` from the capsule centre (no layer mask, no max distance) reads `hit.collider.sharedMaterial` (a PhysicMaterial) and picks the first matching list in the fixed order wood → grass → metal/glass → rock/concrete → dirt/gravel → mud → custom; no match → the fallback `footStepSounds` list, which is **empty** here, so **no step is played** on unmapped colliders. No tags, no terrain textures, no renderer materials (the `Material` mode lists are empty).
- **Clip selection.** `Random.Range(0, count)` over the current set, uniform, **repeats allowed** (the swap-to-front no-repeat trick exists only in the static branch and in the unused Standard Assets controller).
- **Level.** `audioSource.PlayOneShot(clip, Volume / 10)` on the player's own AudioSource. No pitch change, no volume randomisation, no distance or speed dependency.
- **Jump/land.** `canJump = 0`, so the player cannot jump. In dynamic mode, losing ground contact plays one random surface clip ("take-off"), and regaining contact plays another and resets the step phase ("landing"); `jumpSound`/`landSound` are not used in this branch (and are null). LIKELY this produces extra steps on the stairs, where the controller's step-up hop (`maxStepHeight 0.2`, lifts the body by 0.24 m) can break contact.
- **Freeze.** All scares that freeze the player set `FirstPersonAIO.enabled = false`, so footsteps stop on the same frame as the scare (§5).

### 2.2 Serialized values (both scenes unless stated) — CONFIRMED

| Field | Scene 1 | Scene 1 Dark | Effect |
|---|---|---|---|
| walkSpeed / sprintSpeed | 1.5 / 2.0 m/s | same | `useStamina = 0`: sprint whenever Shift is held |
| crouch multiplier | 0.5 (toggle, Left Ctrl / C) | same | crouch walk 0.75 m/s |
| headbobFrequency | 1.5 | 1.5 | step-rate constant |
| headbobHeight / SideMovement / SwayAngle | 1.0 / 0.5 / 2.5 | 1.0 / **0.3** / 2.5 | visual only (matches visual report §8.1: 3.6 cm, 5 cm / 3 cm) |
| enableAudioSFX | 1 | 1 | |
| **Volume** (PlayOneShot scale = Volume/10) | **9.0 → 0.90 (−0.9 dB)** | **2.72 → 0.272 (−11.3 dB)** | night steps are **10.4 dB quieter** |
| Player AudioSource (`FirstPerson-AIO`, sources.csv path_id 9055 / 9783) | volume 1.0, spatialBlend 0 (2D), priority 128 | same | steps are 2D |
| jumpSound / landSound / footStepSounds | null / null / empty | same | |
| wood set (PhysicMaterial `wooden floor`) | 5 clips: WOOD FLOOR FOOT 1, 3, 4, 6, 7 (0.12-0.32 s, mono 48 kHz) | same | |
| custom set (PhysicMaterial `Carpet`) | 5 clips: Carpet-01..05 (0.29-0.61 s) | same | |
| rock/concrete set (`Concrete`) | 5 clips: Concrete-01..05 (0.307 s each) | same | never reachable (below) |
| grass set (`Grass`) | 4 clips: Grass_01..04 (0.287 s, 96 kHz PCM) | same | never reachable |
| metal/glass, dirt/gravel, mud sets | empty (their PhysicMaterial lists hold one null entry) | same | |

### 2.3 Step interval — CONFIRMED arithmetic (`tools/code/step_timing.py`)

| State | v (m/s) | Ideal rate (steps/s) | Ideal interval | Interval after 0.02 s tick rounding | Rate actually produced |
|---|---|---|---|---|---|
| walk | 1.5 | 1.379 | 0.725 s | **0.74 s** (37 ticks, every step) | **1.351 steps/s** |
| sprint | 2.0 | 1.667 | 0.600 s | 0.60 / 0.62 s alternating (mean 0.615 s) | 1.625 steps/s |
| crouch | 0.75 | 0.816 | 1.225 s | 1.24 s | 0.806 steps/s |

The ideal walking rate equals the visual report's vertical bob rate (1.38 Hz, §8.1). The real speed can fall a little below 1.5 m/s on contact with geometry (LIKELY small); then the interval lengthens. Interval jitter from the code is zero apart from the sprint alternation; any spread in a recording comes from frame/physics hitches or speed changes.

### 2.4 Which surfaces actually sound — CONFIRMED from collider materials (`tools/code/dump_surfaces.py`)

| PhysicMaterial | Colliders per gameplay scene | Where |
|---|---|---|
| `wooden floor` | 31 | the house's 1st-floor and 2nd-floor floor pieces, `stair collision cube`, porch floor pieces |
| `Carpet` | 2 | `interior stuff/Carpet_7x2` and `Carpet_7x2 (1)` |
| `Grass`, `Concrete` | 0 | none: the grass (4 clips) and concrete (5 clips) sets are dead in this build |
| none | about 1 230 | everything else, incl. `Carpet_LivingRoom`, `Carpet_Toilet`, the 3rd-floor floor pieces, all outdoor floors |

So the house sounds as **wood everywhere, carpet on two runners**. LIKELY the living-room and toilet carpets give **silent steps** (if their colliders sit above the floor so the ray hits them first; the collider order along the ray was not checked). Outdoor ground (grass, road, porch steps outside the house set) has no material, so steps would be silent there; whether the player can reach it was not checked (every `Door` has `thisIsAnExitDoor = 0`, so no door refuses, §6). LIKELY rarely or never heard.

### 2.5 Scripted footsteps (not the player)

- **Intruder** (night): `horrorEventsHandler.Update`. After the window shatter, entering trigger `TRIGGERS/FootSteps is player here` plays `Intruder footsteps` once (clip `intruder footsteps creaks`, 3.73 s, mono, a baked walk + creak recording; AudioSource 3D, volume 1.0, min distance 3.1 m, log rolloff, sources.csv path_id 9779) and turns on `Intruder footsteps/Spot Light` on the same frame. Every frame afterwards the source moves toward `Getfootsteps here` with `Lerp(pos, target, deltaTime)`, an exponential approach with a time constant of about 1 s (frame-rate independent to first order). CONFIRMED. With Doppler level 1 on the source the moving footsteps are slightly pitch-shifted (+1.5 % at 5 m/s); LIKELY audible only as a trace.
- **Floor creak** (night): while the player stands in `TRIGGERS/floor creak player is here` after the shatter, `floor creaks` (4.16 s, 3D, volume 1.0) is started with `Play()` **every frame** without a guard. Unity restarts a playing source on `Play()`, so standing in the trigger keeps re-attacking the first frames of the clip; the full creak is heard only once the player leaves. CONFIRMED code; audible result LIKELY (stutter/buzz), worth checking in the recordings (T16/T17).
- **Dog bark trigger** (evening): `footstepsTrigger` on `TRIGGERS/footsteps trigger` plays `sounds/blind down` once (clip `dog bark long`, 21.5 s; 3D, volume 0.505, min 3.4 m). The script name says "footsteps", the clip is a dog. CONFIRMED.

### 2.6 Unused alternative (contrast only)

The Standard Assets `FirstPersonController` (not placed) would step by stride length (`m_StepInterval`, run-stride factor) and avoid immediate repeats by swapping the played clip to index 0 and choosing from 1..n-1. Neither rule is active in Episode 1. CONFIRMED.

---

## 3. Foley and props (non-scare one-shots)

All CONFIRMED from code + scene values. "src" = the AudioSource the call uses (sources.csv row). Interaction is a mouse click (`Fire1`) with a ray hit and a distance limit unless noted.

| Script (file.method) | Trigger | Clip(s) and call | Source and level | Visual tied to it |
|---|---|---|---|---|
| `Door.Update/OpenDoor/CloseDoor` | click within 2 m; also called by scripts | `door_open_004` / `door_close_003`, `PlayOneShot(clip)` (scale 1) | the door's own 3D source. Two upstairs doors (`2ndFloor_Walls/Door_Inside_Parent_Anim` and `(1)`) are forced to **0.05 (−26 dB)** by `soundManager.Start` (`globalDoorVolume 0.05`); downstairs doors keep 1.0 | door animation `DoorOpenInv`/`DoorCloseInv` (1.0 s) on the same frame |
| `DoorRef.Update` (fridge) | click within 2 m | `refrigerator open` / `Refrigerator Close`, one-shot | `useable props/Fridge/Fridge_Doors`, 3D, 1.0 | interior lights on **0.2 s** after the open sound, off **0.55 s** after the close sound |
| `openBlinds.OnTriggerEnter/Exit` | walking into / out of a window trigger | `Blind up` / `Blind down`, `PlayOneShot(clip, blindVolume 0.5)`; `Stop()` before the up sound | the blind's own 3D source (`BLINDS/.../blinds1 blinds`), volume 1.0 | blend shape animates at 1 unit per 5 ms (0.5 s to full) |
| `Oven.Update/FoodCooked` | click within 2.5 m with cold food in hand | `oven` (24.3 s) via `Play()` on the stove source; `oven start` on the stove's **first child**, which is `Stove/ding` (child order ding, light, click); **24 s** later `oven ding` on the same child; on taking the food `oven take` | `useable props/Stove` (3D, 0.5, min 2.34 m); `Stove/ding` (3D, 0.528, min 1 m). `Stove/click` (2D, playOnAwake, no clip) is never used | oven light on/off with the cooking |
| `food.Update` | G throws the plate; sofa clicks eat | `plastic drop` one-shot at throw; first bite starts `sounds/FOOD SOUND` loop (`eating lasagna`, 2D, **0.12**); after the 4th bite the source component is destroyed (3 s later again); a 5th click plays `burp` at **0.2** on `sounds/BURP` | see left | lasagna mesh changes per bite; bites gated by a 3 s wait |
| `sink.Update` | click within 2.5 m holding the empty plate | `foodHereSound` via `Play()` | `useable props/sink`, 2D, 1.0 | plate snaps to the sink |
| `waterBottle.Update` | G throws; right mouse drinks | throw: one of 3 `bottle drop` clips (uniform), played **at the throw, not on impact**; drink: one of 2 `drinking water` clips (uniform) | bottle's own source, 3D (spatialBlend 0.91-0.94 in Scene 1, 1.0 at night), 1.0 | bottle bobs 4 s while drinking |
| `sleepCamRaycast.Update` | click on the alarm clock from the bed/sofa camera | `Stop()` the alarm loop, then `PlayOneShot(alarm off, 0.5)` | `interior stuff/D_AlarmClock` | subtitle + "get up" prompt |
| `alarmSoundFadeIn.FadeIn` | `gameManager.sceneStarted` (Scene 1) | alarm loop volume +0.005 every 0.1 s until ≥ 0.75 (§9) | `D_AlarmClock`, 3D, starts at 0.0, loop, playOnAwake | black panel fades out over 3 s at the same event |
| `tvScript.Update` | click within 3 m | `tv on` / `tv off` via clip swap + `Play()` | `useable props/MAIN TV`, 3D, 0.816 | video object + screen on/off on the same frame (§8) |
| `radio.Update/playClick` | click within 1.5 m | §8 | `useable props/D_Radio` + `/click` | none |
| `carSpawner.SpawnAgain/SpawnCar` + `carScript.StartCar` | timer, Scene 1 only, 2 spawners | each spawn: `car-drive` (56.3 s) `Play()` on the new car; car moves at a random 4-15 m/s and is destroyed by a `destoryCar` trigger (sound cut) | car source 3D, 1.0, min 6.6-7.7 m, **Doppler 1** | the passing car |
| `copCar` + `EnableSound` | cop car activated (§5.4) | `police-siren` loop, playOnAwake | `cop car/PoliceLight/sound`, 3D, 1.0, min 6.0 m | 4 `FlickeringLight` (3-4 Hz) on the car; the **P** key toggles the siren source (debug leftover) |

Car timing: each spawner waits `Random.Range(10, 60)` s (float, uniform), spawns, repeats; two spawners → on average one car every ~17.5 s across both (LIKELY; positions relative to the house not checked). No cars exist in the night scene. With Doppler level 1, a car at 15 m/s passing the listener shifts pitch by about ±4 % (LIKELY audible).

---

## 4. Ambience

### 4.1 Beds per scene (scene values; volumes after the code overrides) — CONFIRMED

| Scene | Source (sources.csv) | Clip | 2D/3D | Start | Level |
|---|---|---|---|---|---|
| main menu | `sounds/music` (5858) | `Drone Fluttering Madness` 118 s, loop | 2D | playOnAwake | 0.35 (−9.1 dB) |
| Scene 1 | `sounds/AMBIENCE` (9050) | `y2mate.com - INSOMNIA - Dark Hallway (...)` 440 s, loop | 2D | playOnAwake (under the intro text cards) | **0.05 / 0.2** switched by `audioControl` (serialized 0.058 is overwritten at Start) |
| Scene 1 | `sounds/refg sound` (9043) | `kitchen_roomtone_with_refrigerator_002` 274 s, loop | 3D, min 1.19 m | playOnAwake | 0.9 |
| Scene 1 | cars, alarm, TV, radio | see §3, §8 | 3D | events | |
| Scene 1 Dark | `sounds/HORROR BUILDER` (9760) | `horror builder` 81.8 s, **no loop** | spatialBlend 0.293, **Linear** rolloff, min 11.97 m, max 500 m | playOnAwake and again `Play()` at t = 0 by `bedSwitchDark` (restart, same frame) | 0.058 (−24.7 dB) |
| Scene 1 Dark | `sounds/AMBIENCE` (9778) | `darkScene horror ambience` 119 s, loop | 2D | `Play()` at **t = 5.5 s** by `bedSwitchDark.fadeWait` | **0.02 / 0.1** switched by `audioControl` |
| Scene 1 Dark | `sounds/refg sound` (9770) | kitchen room tone, loop | 3D, min 1.0 m | playOnAwake | 0.5 |
| Scene 1 Dark | alarm clock (9756) | alarm loop | 3D | playOnAwake, but `alarmSoundFadeIn` is **disabled** here, so it stays at volume 0 (silent) | 0.0 |

Horror builder is 81.8 s long and not looped: the night "music bed" ends after 82 s and is not restarted. CONFIRMED (loop flag false, no other `Play()` caller).

### 4.2 Room-dependent bed level: `soundManager` + `audioControl` — CONFIRMED

- `soundManager.Start` (on `GM`) sets the ambience to `initaialVolume` and the two upstairs door sources to `globalDoorVolume`.
- Four `audioControl` triggers per gameplay scene (`TRIGGERS/audioControl area`, `area (1)`, `area 1`, `area 1 (1)`). **Every physics step while the player is inside** one (`OnTriggerStay`): if `keepMaxOnTrigger`, set the ambience to `maxVolume`; otherwise set it to `maxVolume` when the linked door is open and to `initaialVolume` when it is closed. Nothing happens on exit: the last value stays.
- Linked doors: `area 1` and `area 1 (1)` → `2ndFloor_Walls/Door_Inside_Parent_Anim/Door_Inside` (the player's bedroom door, also `bedSwitchDark.roomDoor` and the night "hide room" door); `area` and `area (1)` → `Door_Inside_Parent_Anim (1)/Door_Inside` (the parents' door, `horrorEventsHandler.parentsDoor`). `area 1 (1)` and `area (1)` have `keepMaxOnTrigger = 1`.
- Reading (LIKELY; trigger volumes were not mapped in space): inside a bedroom with its door shut the bed drops to the quiet value; with the door open, or in the zone just outside, it is at the loud value.

| Scene | initaialVolume | maxVolume | Step | globalDoorVolume |
|---|---|---|---|---|
| Scene 1 | 0.05 (−26.0 dB) | 0.2 (−14.0 dB) | **+12.0 dB** | 0.05 |
| Scene 1 Dark | 0.02 (−34.0 dB) | 0.1 (−20.0 dB) | **+14.0 dB** | 0.05 |

**The change is an instant step**, no fade or crossfade (the volume is assigned, not ramped). Opening or closing a door while inside the trigger switches the bed level on the next physics tick (0.02 s), so a door slam gives an instant ±12-14 dB jump of the whole bed. CONFIRMED. In the night "HIDE ROOM" trigger the same check also sets `horrorEventsHandler.playerInHideRoom` (only after the second mom alert), which starts the window-shatter timer (§5.3).

There are **no crossfades between beds** anywhere: beds start with `Play()` or playOnAwake, stop with `Stop()` (scare cuts, §5) or with the scene unload. CONFIRMED.

### 4.3 Night-scene opening timeline (`bedSwitchDark.Start` → `fadeWait`, normal play) — CONFIRMED

| t (s) | Audio | Picture |
|---|---|---|
| 0 | `HORROR BUILDER` starts | black panel (cross-fade to opaque over 1 s, already black) |
| 4.5 | — | clock text typed (0.2 s/char) |
| 5.5 | `AMBIENCE` (`darkScene horror ambience`) starts at 0.02 | bed-camera filters on (BlurHole, Chromatic Plus, Distortion Dream) |
| 6.5 | — | black fades out over 1 s; first subtitle |
| 11.5 | — | subtitle closes; room door usable |

---

## 5. Scares and stingers

### 5.1 Inventory (night scene unless noted) — CONFIRMED

| Event | Script.method | Audio | Source (sources.csv) | 2D/3D, level |
|---|---|---|---|---|
| Figure in parents' room seen for 3 s (evening) | `invaderSeenFromParents.StillLooking` | `eerie strings` 15 s | `Stare Grandpa` (9024) | 2D, 1.0 |
| Mic stare at the window | `openBlinds.SeenHelloGrandpa/DoStare` (T11) | `small jumpscare` 3.2 s; +0.2 s `little scared…` one-shot | `sounds/HORROR BUILT` (9766); player source | 2D, 0.353; one-shot scale 0.7 |
| Crouch-look at the figure at the window | `openBlinds.Update` (T11) | `eerie` 3.5 s, once | `sounds/EERIE` (9781) | 2D, 0.7 |
| Window shatter | `horrorEventsHandler.CallingShatter` | `glass shatter` 5.2 s | `sounds/Glass Shatter` (9758) | 3D, 0.296, min 2.37 m |
| Doorbell after the shatter | `doorBellIni/PlayDoorBell` | `doorbell` 5.8 s, repeating | `sounds/Door Bell` (9751) | 3D, 1.0, min 2.5 m |
| Intruder footsteps / floor creak | `horrorEventsHandler.Update` | §2.5 | 9779 / 9765 | 3D |
| Exit-door jumpscare ("game crash") | `jumpscareCube.DoorOpened/jumpscare/Delay` | `jumpScare1` 5.0 s + `glitchBeforeQuit` 10.4 s | `TRIGGERS/jumpscare cube` (9768) + `sounds/EERIE` (9781) | 2D, 1.0 and 0.7 |
| Chase start | `parentsRoomGrandpa.Update` | `jumpScare1` | `Parents Room Grandpa` (9784) | **3D**, 1.0, min 2.05 m |
| Caught | `parentsRoomGrandpa.OnCollisionEnter/Death` | `glitchBeforeQuit` + `futureistic heartbeat` 6.0 s | 9781 + `sounds/Deathsound` (9769) | 2D, 0.7 and 0.7 |
| Ending | `horrorEventsHandler.Ending/EndingText` | `ending music placeholder` 89 s | `sounds/ending music` (9782) | 2D, 0.7 |

Serialized-but-silent scare sources (LIKELY never heard in v1.1.2): `hello grandpa` (9031 `creepy hello placeholder`, 9757 `HELLO DADA`, both 42 s loops, playOnAwake off, no code calls `Play()` on them; `openBlinds` only ever calls `Stop()`), `hello grandpa jumpscare` (9767, playOnAwake off, object never activated; `DoorHelloGrandpa` holds the object but never uses it), `Grandpa walking up` (9030, `eerie strings`, playOnAwake off, no caller), `g_father_fixed` (9752, tremolo cluster, object inactive, never activated), night `sounds/FOOD SOUND` (9777, `eating`, its `food` object is inactive). Animation clips carry no events and no AudioSource curves (checked all 20 clips), so animations cannot start them either. CONFIRMED absence of callers; LIKELY silent.

### 5.2 Exit-door jumpscare and "crash" — CONFIRMED

| t | Audio | Picture / control |
|---|---|---|
| door click (`DoorHelloGrandpa`) | door open one-shot; **`Stop()` on AMBIENCE, refg sound, FOOD SOUND, HORROR BUILDER, HORROR BUILT** (`jumpscareCube.audios`) → the room goes silent except steps | door animation |
| +3.0 s (`jumpscareWaitTime`) | — | cube armed |
| player on `TRIGGERS/jumpscare trigger` and cube in view (any later moment) = T | — | figure appears, `kill` animation (`DoorJumpScare`, 0.73 s) |
| T + **0.2 s** | `jumpScare1` (2D, 1.0) **and** `glitchBeforeQuit` on EERIE (0.7) start together | **same frame**: six Camera Filter Pack effects on (3D Ghost, 3D Anomaly, Blur Focus, Distortion Dream, Real VHS, Film Grain), red "jumpscare light" on, player frozen (footsteps stop), ESC phone disabled |
| T + 11.2 s | audio stops with the process | `Application.Quit()` (glitch clip 10.4 s ends 0.6 s before) |

The **silence before the scare is built by code**: the beds are cut at the door, at least 3 s before the sting, and stay cut. The picture leads the sound by 0.2 s (figure first, then sting + glitch + filter stack together).

### 5.3 Hide-room → shatter → doorbell → intruder chain (`horrorEventsHandler`) — CONFIRMED

| Step | Delay | Audio | Picture |
|---|---|---|---|
| player in the hide-room trigger with the door shut, after mom alert 2 | — | (bed at quiet level, §4.2) | — |
| `StillInHideRoom` | **8 s** | — | 8 lit windows on, neighbour walks |
| still in the room | **+11 s** (19 s total) | `glass shatter`; parents' door close one-shot (0.05) | room door unlocked; window and figure objects switched off |
| `PlayDoorBell(10)` | **10 s** after the shatter | first doorbell | — |
| `doorBellIni` loop | then every `Random.Range(12, 24)` s (integer: 12-23 s, mean 17.5 s) until death or ending | doorbell | — |
| `AfterShatter` | **30 s** after the shatter | notification sound (§8) | phone message |
| player reaches the footsteps trigger | — | intruder footsteps (§2.5) | intruder spot light on, same frame |
| player reaches the door trigger | — | parents' door open one-shot (0.05) | intruder figure activated, door opens |
| player reaches the chase trigger | — | `jumpScare1` 3D from the figure; **`Stop()` on 7 sources** (AMBIENCE, refg, FOOD SOUND, HORROR BUILDER, HORROR BUILT, Glass Shatter, Door Bell) | figure runs at the player |
| contact | — | `glitchBeforeQuit` (0.7) + heartbeat (0.7) | same six-filter stack as §5.2, player frozen |
| +6 s | process ends (heartbeat is exactly 6.0 s) | `Application.Quit()` |

In test mode (`gm.test`, off in the shipped scenes) the 11 s and 30 s waits shrink to 3 s and 5 s. CONFIRMED.

### 5.4 Escape ending — CONFIRMED

Doorbell alert set **and** parents' door opened → `CallCopCar` waits **37 s** → cop car active (siren loop 3D starts with it, 10 m/s, braking 0.1 per physics step inside the stopper trigger) → on the stopper `Ending()`: `ending music placeholder` starts (2D, 0.7), **`Stop()` on 8 sources** (the 7 above + the police siren), window/door/light changes on the same frame; text at **+6 s**; black fade 2 s from **+33 s**; `Application.Quit()` at **+35 s**. The 89 s music track is cut after 35 s by the quit. CONFIRMED.

### 5.5 Evening "Stare Grandpa" sting — CONFIRMED code, LIKELY audible artefact

While the player is in the parents' bedroom trigger, the figure is on screen and `InvaderSeen1 == 0`, `invaderSeenFromParents.Update` starts a new 3 s `StillLooking` coroutine **every frame**. The first to finish sets the flag and plays `eerie strings`; every coroutine started during those first 3 s also calls `Play()` if the figure is still on screen, so the sting is **restarted every frame for up to 3 s** and plays through cleanly only from the last restart (about 6 s after the first look). Same restart pattern as the floor creak (§2.5). The figure object is destroyed at the second bite of the meal (`food.Update`) or by `destroyStareGranpa` triggers, so this sting can only happen early in the evening. Check in recordings (T16/T17): expected as a stuttered attack before the clean 15 s sting.

### 5.6 Audio ↔ picture links (all CONFIRMED, same frame unless a delay is given)

| Visual event | Audio event | Offset |
|---|---|---|
| jumpscare figure `kill` animation starts | `jumpScare1` + glitch + 6 filters + red light | audio and filters **0.2 s after** the figure |
| chase contact | glitch + heartbeat + 6 filters | 0 |
| mic stare (T11) | `small jumpscare` immediately; camera shake 0.2 s (±0.03 m) + scared one-shot | shake and one-shot **+0.2 s** |
| intruder spot light on | intruder footsteps start | 0 |
| lit windows + neighbour walking | glass shatter | audio **+11 s** after the picture |
| fridge door | fridge lights | lights **+0.2 s** after open, **+0.55 s** after close |
| night opening: bed-camera blur/chromatic/warp on | night ambience starts | 0 (t = 5.5 s) |
| notification panel pulse | `notif` | 0 |
| ending window/door/light state | ending music | 0 |
| every rig switch / sit / stand / bed fade (1 s out, 0.5 s hold, 1 s in; visual report §8.1) | **none**: beds keep playing through the black | — |
| scene load Scene 1 → Scene 1 Dark (`bedSwitch.fadeWait`: 1 s fade, 1.5 s wait, `LoadScene`) | all audio cut at the load (hard cut under black) | — |

No light flicker is scripted with sound: `FlickeringLight` is only on the cop car. No VHS-glitch "tracking" sound accompanies `postVHSPro`; the only glitch audio is `glitchBeforeQuit` at the two death endings. CONFIRMED.

### 5.7 Scarcity (CONFIRMED counts from code)

Per playthrough at most: 1 evening sting (eerie strings), 1 eerie + 1 stare sting at the window (mic/crouch), 1 shatter, a doorbell every 12-23 s afterwards, 1 intruder footsteps, 1 chase sting, and one of the two death stacks or the ending music. No random or repeating ambient stingers exist (no timer-driven scare other than the doorbell). LIKELY fewer than 10 sting events in a 30-40 min run; T17 measures the real rate.

---

## 6. Voice and subtitles

- **No narration or dialogue audio.** All story text is on-screen: `showThisSub.ShowSub/ShowSubAndClose` (TextMesh Pro, default hold `defaultSubTime = 3 s`; callers pass 1 s or 5 s; some stay until `CloseSub`), `introSubChain` (intro/mom-conversation cards, advance on any key release or after **5 s**), `typewriterEffect` (title cards at **0.05 s per character** plus one frame, hold `textTime` 2 s, chain 1 s between parts; the clock text at **0.2 s per character**). No subtitle or typing code touches audio: **no typing/keyboard sound, no voice sync**. CONFIRMED.
- **Non-verbal player vocalisations** (the only "voice" that plays):

| Clip(s) | Trigger | Call | Level |
|---|---|---|---|
| `hesitation1`-`7` (0.52-1.16 s) | coded for clicking an exit door that refuses (`Door`, `DoorHelloGrandpa`), but **every door instance has `thisIsAnExitDoor = 0`**, so the branch is unreachable in v1.1.2 (LIKELY never heard) | `audioList.getHesitation()` = uniform random, repeats allowed; `PlayOneShot(clip, 0.3)` on the player source | 0.3 (−10.5 dB), 2D |
| `hmm` / `hah` | clicking the homework book before eating (1st / later clicks) | `PlayOneShot(clip, 0.2)` on the book source | 0.2 (−14.0 dB), 2D |
| `burp` | 5th click on the empty plate | `PlayOneShot(burp, 0.2)` | 0.2, 2D |
| `little scared when see hello grandpa` | mic stare (T11) | `PlayOneShot(clip, 0.7)` on the player source | 0.7 |
| `eating lasagna` | eating on the sofa | loop on `FOOD SOUND` | 0.12 (−18.4 dB) |

- **Voice-like assets that never play**: `HELLO DADA` and `creepy hello placeholder` (§5.1). LIKELY unused. Spoken content may exist inside the two TV video tracks and the two 8 kHz radio clips (§8); not checked (nobody can listen here).

---

## 7. Music

| Where | Clip | Behaviour | Level |
|---|---|---|---|
| Main menu | `Drone Fluttering Madness` (118 s) | 2D loop, playOnAwake; **no fade in or out**; the Play button calls `SceneManager.LoadScene("Scene 1")` directly, so music and the click are cut on the load | 0.35 |
| Radio, 3rd switch-on (both scenes) | `radio gloomy sunday rev` (154 s, stereo) | 3D, loop (§8) | 1.0 |
| Ending | `ending music placeholder` (89 s) | 2D, once, cut at quit after 35 s | 0.7 |
| Night underscore | `horror builder` (82 s) | partly 3D drone, once (§4.1) | 0.058 |
| Stingers | `eerie strings`, `eerie` | §5 | 1.0 / 0.7 |

No music system, no playlists, no crossfades, no ducking. CONFIRMED.

---

## 8. Radio, TV, phone, notifications, UI

- **Radio** (`radio.Update/playClick`): each switch-on plays the next clip in the order `radio 1` (9.6 s) → `radio 2` (60.5 s) → `radio gloomy sunday rev` (154 s) → back to 1 (counter in PlayerPrefs `FirstTimeRadio`, reset at scene start because `resetPlayerPref = 1`); the source is set to loop, so each clip loops until switched off; switch-off is a hard `Stop()`. Every switch plays one of `click 1/2/3` (uniform `Random.Range(0, 3)`) on the child source at scale 1. Sources `useable props/D_Radio` (9045) / `interior stuff/D_Radio` (9772): 3D, volume 1.0, min 1 m, log rolloff; click child (9047/9775) 3D. `radio 1` and `radio 2` are 8 kHz mono files (F): the band-limit is baked into the assets, not done by code. CONFIRMED.
- **TV** (`tvScript.Update` + VideoPlayer on `useable props/MAIN TV/VIDEO`): switching on alternates two VideoClips, `yash` (2986 frames at 24 fps = 124.4 s) and `Ass production` (1589 frames at 29.97 fps = 53.0 s), both with **one stereo 48 kHz audio track**; `m_AudioOutputMode = AudioSource` routes the track to the AudioSource on the same object (sources.csv 9042: volume 0.667, spatialBlend 0.956, min 1.56 m, log rolloff); the player loops. The `tv on` / `tv off` clips play on the TV body source (9035, 0.816). **The TV audio is not an AudioClip** and is missing from `clips.csv`; T4/T8/T9 should extract and measure the two video audio tracks. CONFIRMED. Eating requires the TV to be on (`food.Update`), so the TV soundtrack runs under the eating loop (LIKELY in every playthrough).
- **Phone and pause** (`escPhone.Update`): ESC shows the phone canvas, frees the cursor, freezes the player rigidbody, disables the look scripts. **No audio is paused, muted or ducked**; all sources keep playing. CONFIRMED. Phone UI sounds come from `LeanPlaySound` components on the photo buttons and the notification button: `Thud` on pointer down, `Click` on click, `Data.Volume = 1.0`, `Duration 0`. `LeanPlaySound` creates a new GameObject with a default AudioSource (2D, at the world origin), plays the clip at the given volume and destroys it after the clip length. CONFIRMED.
- **Notifications** (`notifCaller.*` → `LeanPulse.Pulse`): every phone message pulses the notification panel and its `onPulse` UnityEvent calls `AudioSource.Play()` on `Notification/Notification (LeanPulse)` (9020 / 9785: clip `notif` 3.25 s, 2D, 1.0). Same frame as the panel animation. 4 message events in the evening (two mom, two friend; trigger volumes) and 4 at night (mom alert, mom alert 2, "don't open" 4.5 s after opening the phone, the post-shatter message 30 s after the shatter). CONFIRMED.
- **Main-menu UI** (EventTrigger persistent calls, `main menu` scene): pointer enter → `sounds/button hover` `Play()` (0.063 s, 2D, 1.0); pointer down → `sounds/mm button click sound` `Play()` (0.56 s, 2D, 1.0), on 7 of the 11 EventTrigger buttons together with the button's action (hover on all 11). Restarting a playing source on fast hover changes is possible (one source shared by all buttons). CONFIRMED.
- **Phone object in the house** (`phone.cs`): inactive in both scenes (census 1 instance, 0 active), so its fade/subtitle routine never runs in v1.1.2; it has no audio anyway. CONFIRMED.

---

## 9. Volume handling, fades and pause

| Mechanism | Where | Values | Label |
|---|---|---|---|
| Global volume | AudioManager `m_Volume` 1.0; no code changes `AudioListener.volume`; no settings menu, no PlayerPrefs volume key | — | CONFIRMED |
| Mixer / ducking | none (no AudioMixer, no snapshots, no code ducking) | — | CONFIRMED |
| Pause | ESC phone does not pause or mute audio; `Time.timeScale` never changed; `AudioListener.pause` never used | — | CONFIRMED |
| Only scripted fade-in | `alarmSoundFadeIn.FadeIn`: +0.005 per `WaitForSeconds(0.1)` from 0 to ≥ 0.75 | 150 steps = **≥ 15.0 s**, linear in amplitude (the first step lands at −46 dB, half time is at −8.5 dB, so most of the dB rise happens in the first seconds); real duration 15.0-17.5 s depending on frame rate (each wait resumes on the first frame after 0.1 s) | CONFIRMED (duration range LIKELY) |
| Fade-outs | none in live code (the FPE audio-diary fade, −0.1 per 0.1 s, is dead code) | — | CONFIRMED |
| Room bed switch | `audioControl`: instant step 0.05 ↔ 0.2 (evening), 0.02 ↔ 0.1 (night) | +12 / +14 dB, no ramp | CONFIRMED |
| Hard stops | `Stop()` lists at the exit-door scare (5 sources), chase start (7), ending (8); `Destroy` of the eating source; radio switch-off | instant | CONFIRMED |
| Scene changes | `SceneManager.LoadScene` (menu → Scene 1, Scene 1 → Dark) with no audio fade; screen fades are UI `CrossFadeAlpha` only | hard cut | CONFIRMED |
| Endings | `Application.Quit()` at +11.2 s (jumpscare), +6 s (caught), +35 s (escape) | sound ends with the process | CONFIRMED |
| PlayOneShot scales used | footsteps 0.9 / 0.272; hesitation 0.3; book 0.2; burp 0.2; blinds 0.5; alarm off 0.5; little scared 0.7; doors/fridge/clicks/drop 1.0 | multiplies the source volume | CONFIRMED |
| Pitch | never set by code; every source pitch 1.0 (F); Doppler level 1 on all sources (only moving sources are affected: cars, intruder footsteps, cop car) | — | CONFIRMED; audibility LIKELY |

---

## 10. Script → sources.csv rows

| Script (instance path) | sources.csv rows it plays or changes (scene: object_path, path_id) |
|---|---|
| `FirstPersonAIO` (`FirstPerson-AIO`) | Scene 1: `FirstPerson-AIO` 9055; Dark: `FirstPerson-AIO` 9783 (steps; the same source carries the mic-stare one-shot) |
| `soundManager` (`GM`) | Scene 1: `sounds/AMBIENCE` 9050, doors 9038, 9039; Dark: 9778, doors 9763, 9764 |
| `audioControl` (`TRIGGERS/audioControl area*`, 4 per scene) | `sounds/AMBIENCE` 9050 / 9778 |
| `alarmSoundFadeIn` (`interior stuff/D_AlarmClock`) | 9029 (Scene 1; disabled in Dark, 9756) |
| `sleepCamRaycast` (bed/sofa/under-bed cameras) | 9029 / 9756 |
| `bedSwitchDark` (`useable props/Bed_Small`) | Dark: `sounds/HORROR BUILDER` 9760, `sounds/AMBIENCE` 9778 |
| `horrorEventsHandler` (`GM`, Dark) | `sounds/Glass Shatter` 9758, `sounds/Door Bell` 9751, `sounds/ending music` 9782, `Intruder footsteps` 9779, `floor creaks` 9765; stops 9778, 9770, 9777, 9760, 9766, 9758, 9751, 9786 |
| `jumpscareCube` (`TRIGGERS/jumpscare cube`) | own 9768 (`jumpScare1`), `sounds/EERIE` 9781 (`glitchBeforeQuit`); stops 9778, 9770, 9777, 9760, 9766 |
| `parentsRoomGrandpa` (`Parents Room Grandpa`) | own 9784, `sounds/EERIE` 9781, `sounds/Deathsound` 9769; stops 9778, 9770, 9777, 9760, 9766, 9758, 9751 |
| `invaderSeenFromParents` | Scene 1: `Stare Grandpa` 9024; Dark: `g_father_fixed` 9752 (inactive) |
| `openBlinds` (T11) | blinds 9027/9028/9033/9044/9048/9051 and 9754/9755/9759/9771/9776/9780; Dark: `sounds/HORROR BUILT` 9766, `sounds/EERIE` 9781, `hello grandpa` 9757 (Stop only), player 9783 |
| `Door` | Scene 1: 9036, 9037, 9038, 9039, 9040; Dark: 9761, 9762, 9763, 9764 (hesitation path to the player source unreachable) |
| `DoorHelloGrandpa` (`useable props/exit door/Door_Inside`) | Dark 9774 (volume 0.281); triggers `jumpscareCube` |
| `DoorRef` | 9025 / 9753 |
| `Oven` | 9018 (`useable props/Stove`), 9053 (`Stove/ding`, via `GetChild(0)`); `Stove/click` 9021 is not used by code |
| `food` | Scene 1: 9022 (plastic drop), `sounds/FOOD SOUND` 9049, `sounds/BURP` 9054; Dark: 9787 (`Empty Food`, plastic drop), 9777 never started |
| `sink` | 9023 |
| `waterBottle` | 9041, 9056 / 9788, 9789 |
| `bookClickDetector` | 9046 / 9773 |
| `radio` | 9045 + 9047 / 9772 + 9775 |
| `tvScript` (+ VideoPlayer) | 9035 (on/off), 9042 (video soundtrack) |
| `carSpawner` / `carScript` | clones of 9019, 9032, 9034, 9052 (Scene 1) |
| `copCar` / `EnableSound` | 9786 (Dark) |
| `footstepsTrigger` | Scene 1: `sounds/blind down` 9026 (dog bark) |
| `LeanPulse` (`notifCaller`) | 9020 / 9785 |
| `LeanPlaySound` (phone UI) | none: creates temporary sources at run time |
| main-menu `EventTrigger`s | 5859 (click), 5860 (hover); 5858 music plays on awake |
| no caller (playOnAwake only) | 9043, 9770 (fridge tone), 9050 (evening bed), 9786 (siren), 5858 (menu music) |
| no caller and not playOnAwake (silent) | 9030, 9031, 9757, 9767, 9752, 9777; no clip: 9021 (`Stove/click`), main-menu door sources 5861-5864 |

---

## 11. Constants (one table)

| Constant | Value | File.method | Label |
|---|---|---|---|
| Fixed timestep | 0.02 s | globalgamemanagers TimeManager | C |
| Step rule | 2 steps per bob cycle; `cycle += v/(1+0.2·f·v)·dt/f`, f = 1.5 | FirstPersonAIO.FixedUpdate | C |
| Step interval walk / sprint / crouch | 0.74 / 0.60-0.62 / 1.24 s (ideal 0.725 / 0.600 / 1.225 s) | step_timing.py | C |
| Footstep gain | 0.9 evening, 0.272 night (PlayOneShot), source 1.0, 2D | FirstPersonAIO, scene | C |
| Footstep pitch / volume randomisation | none / none | FirstPersonAIO | C |
| Clip choice | uniform random, repeats allowed; 5 wood, 5 carpet used; 4 grass + 5 concrete never reachable | FirstPersonAIO, dump_surfaces.py | C |
| Ambience bed evening | 0.05 ↔ 0.2 (instant) | soundManager, audioControl | C |
| Ambience bed night | 0.02 ↔ 0.1 (instant), starts at t = 5.5 s | soundManager, audioControl, bedSwitchDark | C |
| Horror builder | 0.058, spatialBlend 0.293, linear rolloff 11.97-500 m, no loop | scene | C |
| Upstairs door one-shots | 0.05 | soundManager | C |
| Alarm fade-in | +0.005 / 0.1 s to 0.75 (≥ 15 s) | alarmSoundFadeIn.FadeIn | C |
| Exit-door scare | beds cut at door; arm +3.0 s; sting +0.2 s after the figure; quit +11 s | jumpscareCube | C |
| Hide room → shatter | 8 s + 11 s | horrorEventsHandler.StillInHideRoom | C |
| Doorbell | first +10 s, then 12-23 s (integer uniform) | horrorEventsHandler.doorBellIni | C |
| Mom/Paula message after shatter | +30 s | horrorEventsHandler.AfterShatter | C |
| Cop car after alert + door | 37 s | horrorEventsHandler.CallCopCar | C |
| Ending | text +6 s, black +33 s (2 s fade), quit +35 s | horrorEventsHandler.EndingText | C |
| Caught | quit +6 s | parentsRoomGrandpa.Death | C |
| Evening sting look time | 3 s on screen | invaderSeenFromParents.StillLooking | C |
| Oven | ding after 24 s | Oven.FoodCooked | C |
| Eating | 3 s between bites; source destroyed after the 4th | food | C |
| Car spawn | 10-60 s per spawner (2), speed 4-15 m/s | carSpawner | C |
| Hesitation / hmm-hah / burp / little scared | 0.3 (unreachable) / 0.2 / 0.2 / 0.7 | Door, bookClickDetector, food, openBlinds | C |
| Blinds | 0.5 one-shot | openBlinds | C |
| Alarm off | 0.5 one-shot | sleepCamRaycast | C |
| Subtitle hold | 3 s default (1 s / 5 s variants) | showThisSub | C |
| Typing | 0.05 s/char (title cards), 0.2 s/char (clock) | typewriterEffect | C |
| Intro card auto-advance | 5 s | introSubChain.autoNext | C |
| Notification | `notif` 3.25 s at 1.0, 2D, per message | LeanPulse onPulse | C |
| Phone UI | Thud / Click at 1.0, temporary 2D sources | LeanPlaySound | C |
| TV soundtrack | 124.4 s / 53.0 s video audio, source 0.667, spatialBlend 0.956 | VideoPlayer, tvScript | C |

---

## Not done / open

- Trigger volumes (`audioControl`, `isPlayerHere`, `footstepsTrigger`) were not mapped in space; the room reading in §4.2 is LIKELY.
- Whether the living-room/toilet carpet colliders sit above the wooden floor (silent steps) was not checked along the ray.
- The real walking speed under physics contact and the effect of the stair hop on extra steps need a recording (T16/T17 footstep matching).
- Audible results of the per-frame `Play()` restarts (floor creak, evening sting) are unverified.
- The TV VideoClip audio tracks were not extracted in this task (not AudioClips; outside `clips.csv`); T9 extracted and measured them afterwards (F§9, F§11).
- The vendor names of FirstPersonAIO and the FPE kit rest on class/menu names only.
- `sources.csv` was re-read at the end of this task (85 rows); later additions are not covered.
