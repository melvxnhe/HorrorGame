# Package K: result (sounds, licences, credits)

Branch `fr/k`. Compile check: 12 x ok. `check_secrets`: OK. Unity was not started. Nothing was downloaded, no ElevenLabs.

| Finding | State | How | Check |
|---|---|---|---|
| 14-1 / 11-1 | done (K's part) | `Assets/Game/Resources/Credits/credits.txt`: five blocks, all 7 CC BY recordings with title, author, source, licence version, "edited". `Assets/Game/UI/Fonts/OFL.txt` has the full OFL 1.1 (it held a note and no licence) | `Tools/check_credits.py` (cc-by, fonts, text) |
| 14-13 / 11-9 | done | 30 new rows in `CREDITS.md`: bike, scooter, taxi and bus sounds; all own models, textures, map, phone pictures; sources of facts; tools | `check_credits.py` (files): 40 FAIL on the old state (3 of them for the new clips), now OK for 913 files |
| 11-8 | done | `IwTownAudioImportRules` version 3 covers taxi / bus, station, door and café clips; 40 metas set to match | `Tools/audio_levels.py` (imports): 40 clips on the old state, now 0 |
| 11-17 | done | `Tools/audio_levels.py` + `.json`: 56 sounds, level crossing mix, stored scene values | itself + `--selftest` |
| 11-4, 11-14 clips | done | 15 one-shots in `Assets/Game/Resources/Audio/Interaction/`, own synthesis (`Tools/audio_synth/game_foley.py`) | `game_foley.py --check` (level, true peak, tone share, timing) |
| 11-5, 11-16 clips | done | `cafe_fridge`, `cafe_air` (24 s), `town_crickets_night` (48 s, stereo) | `game_foley.py --check` (level, seam, evenness) |

All steps are in `Tools/verify_all.sh` (about 3.5 minutes). Decisions: FR-110 to FR-115.

**Different from the verify entry (11-17):** the table holds no copy of the C# values. The script reads them from the code each time and then compares the
three town scenes with the code, because a stored scene value wins over a changed default.

## audio_levels.py: what it says now and after the merge

- On this branch it reports **13 FAIL, all of them findings of other packages**: 3 gate sounds (11-2, A), 8 taxi and bus sounds (11-10, D), 2 crossing
  mixes (11-3, E). The numbers match the verify entries (gate_low R_E +23.7, crossing +2.7 / +3.3 dBTP).
- With the values of the verify entries (`--set ...`) all 58 lines pass: gates R_E +10.5 to +11.4, bus door chime +8.5, crossing -2.6 / -1.8 dBTP.
- Read with the code of `fr/a` and `fr/d` as it was on 2026-12-21: gates, taxi and bus pass, and the three town scenes are reported because they still
  store the old gains (`fxGain`, `doorCloseDb`, `indicatorDb`, `acDb`). Only the crossing (E) is left.

## Batches for the integrator, in this order

1. `Tools/unity/run_method.sh Iwatsuki.EditorTools.IwTownAudioImportRules.ReimportBatch`, then `git status`: no `.wav.meta` should change. If one does,
   commit what Unity wrote.
2. The scene patches that D and E ask for (`Iwatsuki.EditorTools.IwWorldBuilder.PatchTrainsBatch`, `PatchTransitBatch`, the game assembler).
3. `bash Tools/verify_all.sh`: must be ALL PASS. A line "stores ... : patch the scene" means step 2 is missing for that value. "no value for ..." means
   that somebody renamed a field: correct its name in `Tools/audio_levels.json`.

## Asks

- **E:** `rollGain` 0.6, `motorGain` 0.35, new field `clackGain` 0.5, bell volume 0.6 (11-3). The check looks for these names; for the bell it reads
  `src.volume = ...f;` directly before `lc.bell = src`, or a constant called `BellVolume`.
- **E:** start values for the loops, to be tuned by ear: café loops about -15 dB (R_E -8), crickets `base_db` about -13.6 (R_N +2 to +4). The crickets are a
  2D stereo bed; suggested activity 19:30 to 04:30.
- **G:** interaction clips are made to play at volume 1, min distance 1 m. `InteractionAudio` on `fr/g` does that: nothing to change.
- **J (or whoever has the phone):** nobody plays `phone_raise`, `phone_lower`, `phone_tap` yet (11-14, option a). 2D, mixer group UI, volume 1; raise and
  lower when `PhoneController` starts to move up or down (0.25 s / 0.2 s), tap on a press inside the phone.
- **J:** `Tools/game/map/extract_jp_font.py` cuts the licence at the first "License: GPL-3+", which stands before the licence text, so it writes an empty
  licence. Search for `j` after `i`. Until then a new run of that script empties `OFL.txt` (check_credits reports it).
- **Lead:** the EmojiOne sample sprites (`Assets/TextMesh Pro/Sprites/EmojiOne.*`, `Resources/Sprite Assets/EmojiOne.asset`) ship in every build, are not
  used, and come without a licence text. Better to delete them and clear the default sprite asset in `TMP Settings`, then drop the row and the credits line.
- **H:** the credits page says that CREDITS.md and the font licences lie in `Licences/` next to the game. `GameBuild` on `fr/h` copies them: keep that.
- **Everyone:** a new sound needs its name in a `CREDITS.md` row, a new picture or model folder needs a row, else `check_credits.py` fails. The icon of
  `fr/h` has its row already; the new files of the other branches were covered on 2026-12-21.

## What a tester should look at and listen to

- Extras > Credits: scrolls to the end, no missing letters (Σ, 渡辺仁, é, ©), long links wrap inside the panel.
- Every door, drawer and switch in the café and at home once: the sound should fit the material and end when the leaf stops.
- Café with the door closed: fridge and fan audible, no audible repeat. Night town: crickets steady, no single loud insect.
- Station gate with too little money, bus stop, a train passing beside the player at the level crossing: clear, none as loud as a scare.

## Not checked here

- No clip was judged by ear; spectrum, envelope, level and seam were measured and compared with the existing foley over four rounds.
- Import in Unity (batch 1). The crossing mix is a model of distances and pan, not a player render.
- `look_check` and `test_audiometrics` of `verify_all.sh`: `Captures/` and `docs/` are not in this worktree. The other new steps ran here.

## Lines for the tracking files

- **HANDOVER.md** (checks): "`Tools/verify_all.sh` now also runs `check_credits.py` (every asset has a row, every CC BY work is in the credits page, every font
  has its licence), `game_foley.py --check` and `audio_levels.py` (level table of the whole game, level crossing mix, stored scene gains, preload)."
- **HANDOVER.md** (traps): "A public gain is stored in the scenes: changing the default in C# changes nothing until the scene is patched. `audio_levels.py` finds
  such differences. To try a value: `--set IwBusSystem.fxGain=0.5`."
- **CLAUDE.md** (Audio checks): "A new sound: a row in `Tools/audio_levels.json` and its name in CREDITS.md. A new CC BY work: also an entry in
  `Assets/Game/Resources/Credits/credits.txt`."
- **AUDIO_LOG.md**: "FR K: 18 own clips; `game_foley.py --check` ALL PASS (one-shots R_E +5.0 to +7.8, phone +2.0 to +2.8, true peak <= -3 dBTP); `audio_levels.py`
  13 FAIL before A, D and E, ALL PASS with their values. No render."
- **HUMAN_TODO.md** (listening): "Doors, drawers, switch, pickups, phone, café room and night crickets by ear, once in the café, at home and in the night town."
- **HUMAN_TODO.md** (before selling or publishing): "The town was modelled by eye with Google Street View and map views as reference (no image or map data is in the game). Check
  the provider's terms for that use."
