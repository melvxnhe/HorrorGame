# Findings from the code (key K), Episode 1 itch v1.1.2

One-page summary for the report writer. Details, file/method references and the full constants table: `scripts_analysis.md` (§ numbers below point there). **Pointer convention (T22, X-04): K§1-K§9 = the paragraphs of this file; KS§n(.m) = section n(.m) of `scripts_analysis.md`.** Microphone: `mic_system.md` (key M). Labels: [C] confirmed in code and scene values, [L] likely, [S] speculation. Tools: `tools/code/dump_script_fields.py`, `dump_surfaces.py`, `step_timing.py`.

**K§1 What runs.** The player controller in both gameplay scenes is `FirstPersonAIO` ("First Person All-in-One"; vendor [L]). The Standard Assets `FirstPersonController`, every `FPE*` script ("First Person Exploration Kit" [L]) and every `Demo*` script are compiled in but **placed in no scene**; their audio code (pickup/impact sounds, audio diaries with fade-out, journal sounds) and the four `generic*` Resources clips never play [C]. Phone UI sounds use Lean Transition's `LeanPlaySound`, the notification uses Lean GUI's `LeanPulse` [C]. None of this third-party code may be reused in our project.

**K§2 Footsteps** [C] (§2).
- Timing = head-bob phase driven by measured speed: two steps per bob cycle, so step rate = vertical bob rate (visual report §8.1). No stride counter, no animation events. Stops instantly when the body stops.
- Intervals (0.02 s physics ticks): **walk 0.74 s (1.35 steps/s; ideal 0.725 s = 1.38 Hz), sprint 0.60/0.62 s, crouch 1.24 s**. Speeds 1.5 / 2.0 / 0.75 m/s.
- Surface = downward raycast → collider PhysicMaterial. Sets: wood 5 clips, carpet 5, concrete 5, grass 4. In the scenes only `wooden floor` (31 colliders: house floors, stairs, porch) and `Carpet` (2 runners) exist → **wood + carpet are the only audible sets**; grass/concrete are dead; unmapped colliders give **silent steps** [C], probably incl. the living-room carpet [L].
- Selection uniform random **with repeats**; **no pitch and no volume randomisation**; 2D player source.
- Gain: **0.9 (evening) vs 0.272 (night) = night steps 10.4 dB quieter** [C].
- No jump (disabled); losing/regaining ground contact plays an extra random step (stairs) [L].

**K§3 Ambience** [C] (§4).
- Evening: 2D drone bed (`INSOMNIA - Dark Hallway`, 440 s loop) + 3D fridge room tone (0.9) + passing cars (3D, Doppler, random 10-60 s per spawner, 4-15 m/s).
- Night: partly 3D `horror builder` drone (0.058, spatialBlend 0.29, linear rolloff, 82 s, **not looped**) from t = 0; 2D `darkScene horror ambience` loop from **t = 5.5 s**; fridge tone 0.5.
- Bed level is room-dependent via 4 trigger volumes: **evening 0.05 ↔ 0.2 (+12 dB), night 0.02 ↔ 0.1 (+14 dB)**, chosen by "bedroom door shut" vs "open / outside" [L for the room reading]. **Instant step, no fade, no crossfade anywhere.** Upstairs door one-shots forced to 0.05.

**K§4 Scares** [C] (§5).
- Silence before the big scare is coded: opening the exit door **stops 5 bed sources**; the sting comes ≥ 3 s later when the player steps on the door trigger with the cube in view; sting + glitch audio start **0.2 s after the figure appears**, on the same frame as a 6-filter Camera Filter Pack stack, a red light and a player freeze; **`Application.Quit()` 11 s later** ("crash").
- Chase: sting is **3D from the figure**; **7 sources stopped** at chase start; on contact glitch + 6.0 s heartbeat, quit after **6 s**.
- Hide room: lit windows after **8 s**, glass shatter **11 s** later; doorbell **10 s** after the shatter, then every **12-23 s**; phone message **30 s** after the shatter; cop car **37 s** after door + alert; ending music, quit at **+35 s**.
- Intruder footsteps = one baked 3.7 s clip on a 3D source gliding toward a point (≈1 s time constant), with a spot light on the same frame.
- Per-frame `Play()` restarts (floor creak, evening "stare" sting) are coded; audible stutter [L], check in recordings.
- Several scare sources are never started (`HELLO DADA`, `creepy hello placeholder`, `hello grandpa jumpscare`, tremolo cluster, night eating loop) [L].
- No timer-driven or random stingers except the doorbell; no glitch sound tied to the VHS look; no sound with light flicker.

**K§5 Voice / subtitles** [C] (§6). **No spoken narration or dialogue audio**: all story text is subtitles (3 s default hold) and typed cards (**0.05 s/char**, clock 0.2 s/char) with **no typing sound**. Only non-verbal vocal one-shots play: hmm/hah 0.2, burp 0.2, "scared" 0.7, eating loop 0.12. The 7 hesitation clips (0.3) are wired to an exit-door branch that no door enables [L never heard]. Possible speech exists only inside the TV video tracks and the 8 kHz radio clips (unchecked).

**K§6 Music** [C] (§7). Menu drone loop (0.35, 2D, cut by the scene load), the radio's third clip (a song, 154 s, 3D, looped), `ending music placeholder` (0.7, cut at quit after 35 s), the night drone. No music system, no fades, no ducking.

**K§7 Radio / TV / phone / UI** [C] (§8). Radio cycles 3 clips per switch-on (9.6 s and 60.5 s at 8 kHz, then the 154 s song), each looped, 3D, plus one of 3 random clicks. TV plays **VideoClip audio** (124 s and 53 s stereo 48 kHz tracks) through a 3D AudioSource at 0.667; these are not AudioClips and are missing from `clips.csv`. Notification `notif` (3.25 s, 2D, 1.0) on every phone message (4 evening, 4 night). Phone UI: Thud/Click at 1.0 on temporary 2D sources. Menu: hover + click sources at 1.0.

**K§8 Volume handling** [C] (§9). No settings, no mixer, no `AudioListener.volume`/`pause`, no `timeScale`. **ESC/phone does not pause or duck audio.** Only one scripted fade: the evening alarm **0 → 0.75 in steps of +0.005 per 0.1 s (≥ 15 s, linear amplitude)**. Everything else is hard: `Stop()` lists at scares, hard cut at scene loads (screen fades are visual only), sound ends with the process at the endings. No pitch is ever set; Doppler 1 on every source.

**K§9 Recreation hints (for T20, not decisions).** Steps from bob phase (2 per cycle), uniform random, 5 clips per surface, no pitch/volume jitter if we copy Ep 1 (any jitter is our own choice, to be marked as such); a quieter night step gain (−10 dB); room-bound bed levels with a fixed step (a short ramp would be our own change); silence-before-scare by stopping beds; sting 0.2 s after the visual; no audio pause on the phone.

## Not done / open
- Trigger volumes not mapped in space (room reading [L]); carpet ray order not checked; TV video audio: extracted and measured afterwards by T9 (F§9, F§11); audible effect of per-frame restarts and stair hops not verified (needs T16/T17).
