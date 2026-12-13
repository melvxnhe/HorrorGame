# Town audio (phase T): review

Reviewer: fresh eyes, 2026-12-13. Branch `claude/project-thread-4c4d0q`, change set `git diff main...HEAD` (6451ae6 "T0", 1438ad4 "T1").
Read: Design/TownAudio/PLAN.md, RESEARCH.md, SOURCING.md, DECISIONS T-1..T-8, CLAUDE.md (hard rules, audio rules), the C# and tool
diffs, and the Game code the clock depends on (GameState, GameClock, MenuController, GameSession). Unity was not available, so
nothing here was checked in the Editor or the player.

## Offline tools run

| Tool | Result (summary line) |
|---|---|
| `bash Tools/world/unity/compile_check.sh` | `compile_check: PASS (all assemblies compile; shimmed APIs listed in this script's header are unverified)` (Iwatsuki 10 files, Iwatsuki.Editor 16, Game 56, Game.Editor 17) |
| `bash Tools/unity/tests/town_audio/run.sh` | `town_audio tests: 43 / 43 PASS` (including `zero managed allocation over 2000 frames ... PASS 0 bytes`) |
| `venv/bin/python -I Tools/town_audio/simulate.py` | every target line on target: beds 10:00 -29.1 (target -29.1), 18:40 -33.1 with leader higurashi, 19:30 and 23:30 silent, 04:40 night -37.2 (target -37.1), hotspot 10 m -28.1, bell M-max 300 m -23.1, chime M-max -25.1; true peak of every asset <= -1.50 dBTP |
| `venv/bin/python -I Tools/town_audio/check.py` | `TOTAL 0 FAIL` (84 PASS). `python3 -I Tools/town_audio/check.py` as given in the brief fails: `ModuleNotFoundError: No module named 'soundfile'`; the script header says to use the venv (N10) |
| `python3 Tools/check_secrets.py` | `check_secrets: OK (7373 files scanned)` |

## Summary

| Severity | Count |
|---|---|
| blocker | 1 |
| should-fix | 7 |
| nit | 12 |

The runtime code is careful: no per-frame allocation (proven by the test), every event-log string sits inside
`if (FtfAudioEventLog.Active)`, no spatializer, reverb, occlusion or EQ, the voice budget holds, the scheduler covers crossing, seek
after a jump, no replay far past and one event voice, and the assembly rules hold (Iwatsuki -> FtfAudio only, Game -> Iwatsuki through
delegates, FtfLook and FtfAudio untouched). Licences check out: all 9 raw files that go into assets match their SOURCES.json sha256 and
their CREDITS rows, and the spot-checked pages confirm the stated licences. The blocker is that the Unity side has never run. The
should-fix items are about what is heard at scene start and around loads, pause handling, one scheduler gap, the café interior,
tracking files, and a test gap.

## Findings

### Blocker

**B1. blocker: the clips have no `.meta`, there is no profile asset, and no scene has been rebuilt. Unity has never run this.**
`Assets/Iwatsuki/Audio/Town/*.wav` (10 files: `git ls-files` lists only `Town.meta` and `town_sound.json.meta`). `IwTownSoundProfile.asset`
(`IwWorldBuilder.Town.cs:37`) and the rebuilt world scenes are also missing from the tree.
- *What is wrong:* the first machine that opens the project gives each WAV a random GUID. The profile asset is built later on that
  machine and records those GUIDs. Two machines, or a re-clone, give two sets of GUIDs, so the references break. The script `.meta`
  files were written by hand in minimal form (`fileFormatVersion` + `guid`), and Unity rewrites them on first import, so that run
  will also show diffs. `compile_check` builds against stubs whose shims are "unverified", so `IwWorldValidate`, `GameAssembler.CheckTown`,
  `GameplayTests`, the import rules and the snapshot routing have not run. There is also no player render and no AUDIO_LOG row
  (CLAUDE.md "Audio checks and log").
- *Why it matters:* hard rule 6 says merge only after the checks pass. Asset references must stay stable across clones.
- *Fix:* do one Unity run. Import the clips (`IwTownAudioImportRules` applies), run `IwWorldBuilder.BuildAllBatch`, then the
  GameAssembler, `IwWorldValidate.ValidateBatch` and the Game tests. Commit the 10 `.wav.meta`, `IwTownSoundProfile.asset(.meta)`, the
  rewritten script metas and the rebuilt scenes. Then make a player render at 10:00, 18:40, 23:30 and a bell/chime crossing, run the
  audio checks and append the AUDIO_LOG row.

### Should-fix

**S1. should-fix: after a menu load, the town plays the previous scene's clock for about 0.35 s.**
`Assets/Game/Runtime/Menu/MenuController.cs:875-888` (Arrive: `FadeTo(0f, 0.3f)`, two frames, then `MenuSaveBridge.Load(p.load)`),
`Assets/Game/Runtime/Core/GameRoot.cs:92` (the source reads `GameState.Data` live), `Assets/Iwatsuki/Scripts/IwTownSoundscape.cs:230-262`.
- *What is wrong:* a load from the title or the pause menu starts the new scene with the old `GameState.Data`. The save is adopted
  only after the picture has faded in for 0.3 s plus two frames. The soundscape ticks from its first Update, so it plays the wrong
  time's cicadas with the new scene's dB. If the old clock sits inside an event window, it even starts the bell or chime at an offset
  and then fades it out. Example: evening 18:50, then load a day save. Higurashi plays at full level in the day scene, then pops
  over to aburazemi. `Adopt` and `NewGame` replace `Data` without touching `IwTownClock.Revision`. The step is caught only through
  `jumpThresholdMinutes`, so a stale clock less than 2 minutes before an event crosses it and plays it from 0 instead of seeking.
  (`GameSession.LoadAndApply` applies the save in `Start`, which runs before the first Update, so that path is fine.)
- *Why it matters:* a wrong-time burst of cicadas, or a bell fragment, on every menu load is audible. In a horror game a stray bell
  strike reads as a cue.
- *Fix:* add `IwTownClock.Ready` (a `Func<bool>`, installed by GameRoot as `() => Mode == Playing || Mode == Scripted`, default true).
  The soundscape keeps its targets at 0 and skips `Schedule` while the clock is not ready, and the first ready tick is a jump.
  Also call a new `IwTownClock.NotifyJump()` (Revision++) from `GameState.Adopt` / `NewGame` (Game side). Add a test: stale clock,
  then the adopted clock 3 frames later; no event starts and no bed is heard before ready.

**S2. should-fix: the beds have no fade-in at scene start, and the "slew" is so fast that changes are effectively steps.**
`IwTownSoundscape.cs:176, 185, 328` (`rate = gainSlewPerSecond` in linear gain), `town_sound.json` `gain_slew_per_second: 0.5`.
- *What is wrong:* bed targets are 0.02-0.06 linear (-34 to -24 dBFS). At 0.5 per second a bed reaches its target in under 0.12 s.
  So the beds pop in at full level on the first frame of every scene. In the evening scene that is also the frame before the menu
  rig applies the `Menu` snapshot, which can leak one frame of cicadas under the title. They also step on every load or console jump,
  and when a new hotspot species starts after a swap. FtfAmbience beds fade in over 3.0 s from -40 dB (CLAUDE.md audio key numbers,
  S§4.2), so the cicadas arrive before the world bed. The "smooths the 4 Hz steps and clock jumps" tooltip
  (`IwTownSoundProfile.cs:179`) does not hold at these levels.
- *Why it matters:* scene starts and loads sound abrupt, and the result does not match the S§4.2 bed behaviour the layer sits next to.
- *Fix:* slew in dB per second (for example 20 dB/s, floor -60 dB, then Stop), or make the rate relative
  (`rate = max(target, gain) / fadeSeconds`). Add a scene-start fade (gain from -40 dB over 3.0 s, like S§4.2). Use the same fade-in
  for a hotspot's new species. Extend the tests to check that the bed gain at 0.5 s after start is at least 10 dB below target.

**S3. should-fix: `AudioListener.pause` is not handled. The scheduler relies on `isPlaying` while the pause menu pauses the listener.**
`IwTownSoundscape.cs:211-226` (Update keeps running on unscaled time), `:320-326` (a bed that is not playing is re-`Play()`ed
from `LoopOffset`), `:355-358` (`eventPlaying` is cleared when the event voice is not playing). `MenuController.cs:902` sets
`AudioListener.pause = true`.
- *What is wrong:* Unity documents that `isPlaying` is false after `AudioSource.Pause()`. What it reports under
  `AudioListener.pause` is not documented, and the stub cannot tell. If it is false, every pause re-`Play()`s and re-seeks every bed
  each frame (the loop restarts at the same offset on resume) and frees the event slot, so a second event can start over the paused
  one when the clock moves again.
- *Why it matters:* the pause menu is used constantly. The behaviour is unverified and cheap to make safe.
- *Fix:* `if (AudioListener.pause) return;` at the top of `Update`. The game clock is frozen during pause anyway, and the default
  clock runs on `Time.time`, which also stops at timeScale 0. Add a play-mode check (or stub flag) for pause, then resume.

**S4. should-fix: a jump back into the window of an event that already rang today does not replay it.**
`IwTownSoundscape.cs:291` (`if (evHandled[e] > now) evHandled[e] = -inf`), `:303-304`.
- *What is wrong:* the 18:00 bell rings, then `clock 18:00` or `clock 18:01` runs, or a story rewinds. The handled occurrence is
  18:00, which is not greater than `now`, so nothing re-arms, and the occurrence is skipped as "same occurrence". PLAN "Scheduling"
  says a clock jump that lands inside an event's clip length starts the clip at the matching offset. Only a jump to before 18:00
  works, which is what the test uses (17:59).
- *Why it matters:* auditioning with `clock 18:00` is the obvious dev-console move, and it silently does nothing on the second try.
- *Fix:* on a jump, re-arm an event when `evHandled[e] > now - clipSeconds / 60f` (its window contains or follows `now`) and it is
  not the playing event. The "far past: not replayed" rule still holds. Add a test: bell rings, ends, `SetTimeOfDay(18:00:30)`,
  bell plays at about 30 s.

**S5. should-fix: the cicadas (and the chime) play at full outdoor level inside the café.**
`IwTownSoundscape.cs:4-9` (2D beds and chime on `Beds`, no indoor term). `IwWorldBuilder.Runtime.cs:8` says "no quiet zones
(outdoors is loud everywhere)". The Phase C café (`GameAssembler.Cafe.cs`) is a walkable interior in the same scene.
- *What is wrong:* by day the beds are R_E+2. The 2D beds do not change with position, so inside the café they are as loud as on the
  street. The research itself says the loudspeakers are weak indoors (RESEARCH R1c, Funabashi page).
- *Why it matters:* this breaks immersion as soon as Phase C puts the player indoors.
- *Fix:* in the café builder, add an `FtfAudioZone` (quiet) box around the café, and in the soundscape apply the ambience
  controller's quiet offset (or the zone test against the listener, at 4 Hz) to the beds and chime. Alternatively, log it as a
  DECISIONS T-row and a Phase C follow-up if indoor audio is planned there.

**S6. should-fix: tracking files are incomplete.**
`DECISIONS.md` T-2 ("Pending Melvin's choice"), `HUMAN_TODO.md`, `HANDOVER.md`, `AUDIO_LOG.md` (all untouched by the diff).
- *What is wrong:* the chime-melody choice and the listening sign-off of the town layer are human-only decisions, but neither has
  a HUMAN_TODO row (hard rule 9). There is no HANDOVER section for phase T. Phase B and W each have one that says what exists and
  how to check it, and phase T adds a world-builder step, an import postprocessor, a Game hook and 4 offline tools. No AUDIO_LOG row
  exists (see B1).
- *Why it matters:* the next session will not know the open decisions or how to verify the layer.
- *Fix:* add H-rows for (a) 夕やけこやけ vs another PD melody (T-2) and (b) listening to the town layer (seams, levels, the bell's
  closeness, see N11). Add a HANDOVER "Phase T" section with the commands above and the Unity steps from B1. After the render, add
  the AUDIO_LOG row.

**S7. should-fix: the C# tests never load the real `town_sound.json`, and the level checks run on a Python re-implementation.**
`Tools/unity/tests/town_audio/Program.cs:46-66` (synthetic profile), `Tools/town_audio/simulate.py` (its own curves, bed cap and
hotspot pick).
- *What is wrong:* the acceptance claims (higurashi leads at 18:40, silent at 23:30 and 19:30, hotspot species) are shown only by
  `simulate.py`. Nothing checks that `IwTownSoundProfile.ActivityDb` / `SpeciesDb` / the bed cap / `TickSpot` on the shipped JSON
  give the same answers.
- *Why it matters:* a change on either side (for example the wrap logic or the hotspot hysteresis) can drift without any check
  failing.
- *Fix:* have the C# test read `town_sound.json` (a small parser is enough for this schema). At simulate's times, assert per species
  dB (±0.01 against a table that `simulate.py` writes), the playing bed set, the hotspot species, 23:30 all stopped, and 18:40 leader
  higurashi. See also "Missing tests" below.

### Nits

**N1. nit: the profile builder is not a pure function of the JSON.** `IwWorldBuilder.Town.cs:103-117, 123-191`. It loads the
existing asset and overwrites only the keys present, so a key (or the whole `bell` / `chime` block) removed from the JSON keeps its
old value. *Fix:* fill a fresh `CreateInstance<IwTownSoundProfile>()` and `EditorUtility.CopySerialized(fresh, p)` into the existing
asset (keeps the GUID).

**N2. nit: a manual `PlayBell` / `PlayChime` near a scheduled time makes the scheduled event play late, from an offset.**
`IwTownSoundscape.cs:300-311`. Example: `chime` at 17:59:50. The 18:00 bell waits, then starts at 20 s with its first strikes
missing. *Fix:* when a manual event ends, mark the occurrences that came due during it as handled, or accept this and say so in the
header.

**N3. nit: `Uninstall` cannot tell GameRoot instances apart.** `GameRoot.cs:84, 92-94`. `townClock` is `static readonly`, so every
root's `Uninstall(townClock)` matches. If an old root's `OnDestroy` ran after a new root's `Awake`, it would remove the new install.
In practice the old scene is destroyed first. *Fix:* use an instance delegate (field initialised in Awake) or re-install in `OnEnable`.

**N4. nit: the seek maths hard-codes 1 game minute = 60 s.** `IwTownSoundscape.cs:295, 309`. This is coupled to
`GameClock.gameMinutesPerSecond = 1/60` (`GameClock.cs:9`), which is a tunable field. *Fix:* add `IwTownClock.SecondsPerGameMinute`
(the Game installs it), or note the coupling in T-1.

**N5. nit: an event's seek is set after `Play()`.** `IwTownSoundscape.cs:383-384`, on a Streaming clip. *Fix:* set `time` (or
`timeSamples`) before `Play()`, as the beds do (`:324`), so the attack at 0 can never leak a buffer.

**N6. nit: the loops import with `loadInBackground = true`.** `IwTownAudioImportRules.cs:41`. The first `Play()` can then be
deferred by the load, so the start time is not deterministic for renders, which the `seed` field is meant to provide. The clips are
small. *Fix:* set false.

**N7. nit: bed handover can briefly exceed the voice budget.** `IwTownSoundscape.cs:240-250`. A bed that drops out of the top 4
fades while its replacement starts, so 5 beds play for a moment. With the shipped curves at most 4 species are ever active, so this
does not happen today. *Fix:* start the new bed only after the old one stops, or document it.

**N8. nit: `IwTownClock.Set` with a Source but no Setter fails silently.** `IwTownClock.cs:65-71`. It writes the default clock,
which is ignored. *Fix:* log a warning or return false.

**N9. nit (information for the lead and Melvin): the bell and chime almost never ring by themselves.** With the clock at real time,
the evening (18:40) and night (23:30) scenes do not reach 06:00 within 11 h. The day scene reaches 12:00 after 2 h and 17:00 after
7 h. The evening cicadas fall silent about 40 real minutes in (19:20). This is correct, but most players will hear the bell and
chime only through the neutral API or the console. Say so in PLAN or HANDOVER.

**N10. nit: `check.py` needs the venv.** The brief's `python3 -I Tools/town_audio/check.py` fails on `import soundfile`. *Fix:* catch the
ImportError and print "run with /home/user/ftf_audio_work/venv/bin/python" (as the header already says).

**N11. nit: two loop seams pass only on the margin.** `Town_Cicada_Minminzemi_Bed.wav` wrap `jump_z 2.00` against interior p95 1.82
(+0.5 margin). `Town_Cicada_Higurashi_Bed.wav` `slope_z 3.51` against 3.98. *Fix:* listen to these seams in the H-row of S6, or move
the loop point.

**N12. nit: provenance wording.** `minminzemi_commons_294285.ogg` (`File:Musi.ogg`) is `{{pd-user|Fg2}}` with only "Chirping
insects" as its description. That is legally fine, but it is weaker evidence than the other sources. The iNaturalist observation
293262504 is CC BY-SA, while its sound 1544629 (the file used) is CC BY. CREDITS is right, but should say "sound licence" to avoid
confusion. *Fix:* reword the CREDITS rows. Optionally replace Musi.ogg with a Σ64 or iNaturalist minminzemi clip.

## Coverage of the brief

1. **C# correctness.** Lifecycle: `Current` is set in Awake and cleared in OnDestroy behind an identity guard. `IwTownClock` holds
   no reference to scene objects: GameRoot's delegates are static lambdas over the static `GameState.Data`, which is never null, and
   domain reload is on (`EditorSettings m_EnterPlayModeOptionsEnabled: 0`), so nothing leaks between play sessions. Nothing runs
   before FtfAudioRoot (order -9000; GameRoot -1000; soundscape 0), and the builder wires `audioRoot` directly anyway. Midnight is
   fine (the game clock keeps counting past 1440; a wrap would be treated as a jump). Jumps and seeks are fine apart from S1 and S4.
   Pause: S3. Routing: beds and chime on `Beds`, hotspots and bell on `Positional`; the validators check both groups. Builder: the
   Town object is rebuilt with IwatsukiRuntime and the profile is overwritten in place with the same GUID (N1). The clip GUIDs are
   not yet stable (B1).
2. **Performance.** No per-frame allocation (test: 0 bytes over 2000 frames). About 10 `isPlaying` interop calls per frame. Targets
   at 4 Hz, no LINQ or closures in runtime code, `Describe()` only on demand. Voices: at most 7 (N7 aside). A source at gain 0 is
   stopped, not muted. Imports: loops are Vorbis q0.8 Compressed In Memory, hotspots and bell forced to mono, bell (142 s) and chime
   (30 s) Streaming. Memory is roughly 10 MB compressed for all 10 clips, which is fine.
3. **Rules.** One listener (the builder adds none; the validator and GameAssembler check it). No spatializer, reverb, occlusion or EQ.
   Event-log strings are guarded (all 6 call sites). Wiring is generator code only. FtfLook and FtfAudio do not reference Iwatsuki or
   Game; Iwatsuki does not reference Game. No story content: the API is neutral and there is no text beyond debug lines. ElevenLabs
   is not used (T-8).
4. **Licences.** All 10 assets trace to 9 raw files plus own synthesis (chime). Every sha256 matches SOURCES.json. CREDITS has author,
   URL and licence for each, with CC BY authors named. Spot-checks: Freesound 397352 "Montbell (Bonshō) von Japan", Vurca, CC0
   (page); Commons `Tanna japonensis v01.ogg`, Σ64, CC BY 4.0 (Commons API); `Hyalessa maculaticollis v01.ogg`, Σ64, CC BY 3.0
   (API); `Musi.ogg`, Fg2, public domain (API and page source); iNaturalist sounds 1804904 (Timur Kalininsky), 2077609 (Yoshihiro
   Tokue) and 1544629 (WATANABE Hitoshi), all `cc-by` with the credited attribution string (iNaturalist API). Chime: 草川信 died 1948,
   so the Japanese term ended in 1998 (before the 2018 extension) and the 1923 melody is also PD in the US and EU. `synth.py` takes
   only pitches and durations; no lyrics (中村雨紅, protected) appear anywhere in the repo (grep).
5. **Audio data.** The curves match the RESEARCH "Numbers for the build" table: aburazemi 05:30-19:10, minminzemi 06:30-16:00,
   tsukutsukuboshi 09:00-18:40, niiniizemi 05:00-18:50 with the noon dip, higurashi 04:20-05:05 and 18:10-19:20, silence about
   19:20-04:20. The night scene at 23:30 is silent. At 18:40 higurashi leads (-34.2 against aburazemi -39.5 LUFS). No clipping
   (TP <= -1.5), no DC (-144 dBFS), one-shots end in digital silence, and loop seams pass (N11). Bell M-max -14.4 LUFS within 110 m
   is the loudest non-scare sound in the game, which is intended (T-5).
6. **Tests.** Missing tests:
   - a stale clock adopted late at scene start (S1);
   - the scene-start fade and dB slew (S2);
   - `AudioListener.pause` (S3);
   - a jump back into a rung event's window (S4);
   - the real JSON through the C# path (S7);
   - a manual event near a scheduled one (N2);
   - a hotspot species swap at the real 18:10-18:35 crossover, with no overlap and no gap longer than the fade;
   - a missing profile, missing clips, no bell anchor or no listener (Awake paths);
   - the species array resized during play (the `ns` guard);
   - GameRoot install and uninstall across two scene loads;
   - the default clock under timeScale 0.

## Lead answers (2026-12-13)

| # | Answer |
|---|---|
| B1 | Done 2026-12-13: Unity run after Melvin signed in. `.wav.meta` files (import rules v2, forceToMono off, T-11), the profile asset and the three patched scenes are committed; world validator 0 FAIL, Game tests 0 FAIL, Windows build 0 errors. No player audio render: the render tooling has scenarios for the Look Lab only; the levels rest on simulate.py and the listening check H25. |
| S1 | Fixed: `IwTownClock.Hold` / `MarkJump`; `GameRoot` holds the clock in Boot and Loading and marks a jump on `GameState.Reset`; the soundscape fades out and freezes its schedule while held (T-10). |
| S2 | Fixed: dB slew (20 dB/s) and a 3 s fade-in from -40 dB for the cicadas, 0.5 s for events (T-10). |
| S3 | Fixed: `Update` returns while `AudioListener.pause` is set. |
| S4 | Fixed: an explicit set (console, load, hold release) re-arms every event; far past a clip it stays silent. |
| S5 | Fixed for the town layer: `IwIndoorZone` over the café, -14 dB (T-9). The phase B bed inside the café is left as it was (HANDOVER Phase T, known limits). |
| S6 | Fixed: HUMAN_TODO H24 / H25, HANDOVER "Phase T", AUDIO_LOG row for the offline mix. |
| S7 | Accepted for now: the C# tests use a synthetic profile; simulate.py mirrors the C# gain law and is the check of the real data. A Unity render after the first Unity run closes it. |
| Nits | Read; N-items left as they are unless they come up again in the Unity run. |
