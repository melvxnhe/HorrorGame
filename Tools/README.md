# Tools

First the scripts of the game (each explains itself in its first lines), then the look checker in detail.

| Script | What it does |
|---|---|
| `setup_env.sh` | The Python environments of the generators and checkers, with fixed versions |
| `rebuild_all.sh` | The one rebuild order, from the layout to the Windows build (`--list`, `--dry-run`, `--from`, `--only`) |
| `test_all.sh` | Every test suite, one table at the end (`--list`, `--only`, `--all`) |
| `verify_all.sh` | The checks that need no Unity: keys, credits, look, sounds, bake links, prop list, figures in the vehicles, view from the train and printed timetables, unit tests, log guard, rebuild order, papers. Exit code 0 = all passed, 1 = a step failed, 2 = not a full run (a step was NOT CHECKED) |
| `check_secrets.py` | No key in the tree; must print OK before every commit |
| `check_credits.py` | Every external file has its row in CREDITS.md, every CC BY work is on the game's credits page |
| `audio_levels.py`, `audio_levels.json` | One level table for all sounds of the game, read from the code |
| `fr_ledger.py` | Writes `Design/FullReview/LEDGER.md` |
| `check_docs.py` | Do the papers name things that exist (files, entry points, options, suites, rows of DECISIONS), and are the light numbers in them those of the code? Under a second |
| `game/` | Scripted runs of the game: `town_smoke.sh`, `rail_smoke.sh`, `ride_shots.sh`, `render_census.sh` / `.bat`, `perf_walk.sh` / `.bat`, `ui_stress.sh`, `compile_check.sh`; the key file generator `make_inputactions.py`; the map (`map/`) |
| `world/` | Generators of the town, the café, the stations and all vehicles: [world/README.md](world/README.md) |
| `audio_synth/`, `town_audio/`, `town_life/`, `transit_audio/`, `car_audio/`, `bike_audio/`, `share_audio/`, `elevenlabs/` | Generators of the sounds |
| `unity/` | Start the Editor or the Look Lab player without a window |

# Look verification

Scripts that check screenshots against the report's acceptance checks (§10.12 of
`docs/fears-to-fathom-visuals/README.md`). The checker needs only Python 3 with numpy and Pillow, so it
also runs on Windows. The test suite uses nothing else.

| Script | What it does |
|---|---|
| `look_check.py` | Measures one PNG, or every PNG in a folder, for checks (a) to (e). Prints a table and can also write JSON and a `LOOK_LOG.md` row. Exit code 0 only if every check that applies passes. |
| `ftf_reference.py` | numpy port of the recipe chain, line by line from `FtfRecipeCommon.hlsl`, `builtin/FtfRecipeLook.shader` (all three under `docs/fears-to-fathom-visuals/recreation_code/`; the project copies are in `Assets/FtfLook/Runtime/`) and `FtfRecipeLook.cs`. It uses the same constants, the same PCG3D grain hash, the same C# tear/jitter generators and the same presets. It produces frames with known ground truth. |
| `make_test_scenes.py` | Synthetic pre-filter scenes at any resolution (dark flat, dark room with lamps, bars, dark corner, fine detail, flat card, menu backdrop). `draw_text()` composites UI text before the filter (menu UI) or after it (overlay UI). |
| `test_look_check.py` | Proves the checker with positive and negative controls built by the two scripts above. Runs in about 100 s. |
| `walk_mean.py` | Walk-mean brightness of a scripted walk set (`Captures/evening-walk`, `Captures/night-walk`; DECISIONS G28): per-frame mean luma, p1, R/B, saturation, blue share, then the walk mean, min/max, mean R/B and saturation, p1 > 6 share and PASS/FAIL. `python3 Tools/walk_mean.py <dir> [<dir of route 2>] --target 23.5 --tol 0.5`; two folders = the mean of both routes is judged (the town: `walk` and `walk2`); exit code 0/1. |

## `unity/`: batch helpers for the Editor and the built player

All of them are bash, start the Editor headless under xvfb and read the Editor path from `unity/editor_env.sh` (override with `UNITY_EDITOR` / `UNITY_DATA`). Each script's header comment lists its options.

| Script | What it does |
|---|---|
| `unity/run_method.sh <Namespace.Class.Method>` | Runs one static Editor method in batch mode and prints the log tail. Everything else builds on this. |
| `unity/capture.sh <set>` | Editor captures of a named set (`LookCapture.Sets`) into `Captures/<set>/`, PNG plus JSON sidecar for `look_check.py`. |
| `unity/build.sh <windows\|linux>` | Builds the player into `Builds/` (git-ignored). |
| `unity/player_capture.sh` | Runs the built Linux player with its capture flags and checks the frames; `WALK=1` adds the walk routes and `walk_mean.py`. |
| `unity/player_tour.sh` | Functional key tour of the built Linux player: synthetic key presses drive the real debug keys; exit code 0 only if every check passed. |
| `unity/tests/*/run.sh` | Eight unit-test suites that compile and run outside the Editor (`audio_math`, `camera_feel`, `lightmap_uv`, `looklab`, `mic`, `step_event`, `town_audio`, `ui_timing`). |
| `unity/checks/` | Shader and C# syntax checks without the Editor (glslang, standalone compile). |
| `unity/log_guard.sh`, `log_allow.txt` | Fails a run whose log has an exception, a failed assertion, a shader error or a crash, also when its exit code is 0 (FR-88, FR-507). |
| `unity/picture_diff.py` | Compares two folders of pictures pixel by pixel. |
| `unity/zip_split.py <build folder> <name>` | Packs a Windows build into zip files under 500 MB each and fails if one file of the build is missing in them. |

## Usage

```
python3 Tools/look_check.py Captures/evening/Evening_evening_SeatedLit_Desk_1920x1080.png   # uses the .json beside it if present
python3 Tools/look_check.py shot.png --state WalkingLit --expect-luma 22,25 --json shot_check.json --md-row
python3 Tools/look_check.py shot.png --ui-overlay-roi 560,900,800,120 --ui-menu-roi 100,300,420,130
python3 Tools/look_check.py card.png --flat-field --skip a,b,d          # vignette test on a flat card
python3 Tools/look_check.py Captures/evening/                                 # batch: summary + exit code
python3 Tools/look_check.py Captures/evening/ --md-row --quiet >> rows.txt    # one LOOK_LOG row per frame

python3 Tools/ftf_reference.py in.png out.png --state Menu --frame 3 --set tears=false
python3 Tools/make_test_scenes.py /tmp/scenes --size 2560x1440
python3 Tools/test_look_check.py [--keep DIR]
```

`--md-row` prints the `LOOK_LOG.md` columns: date/time UTC | git commit | scene | time of day | camera
state | resolution | grain-240 peak | bleed right-only | UI crisp/smeared | mean luma (target) |
scanline/vignette | PASS/FAIL | notes. The git commit is the sidecar's `gitCommit`, else `git rev-parse
--short HEAD` with `-dirty` appended when tracked files outside `Captures/` are modified.

## Sidecar (`<image>.json`, written by the Unity capture script)

All fields are optional. Pixel rectangles are `[x, y, w, h]` with the origin at the top left.

```json
{
  "scene": "GreyBox", "timeOfDay": "evening", "cameraState": "WalkingLit",
  "resolution": [1920, 1080], "expectLuma": [22.0, 25.0], "bleedPx": 2.0,
  "gitCommit": "abc1234", "capturedUtc": "2026-12-02T10:00:00Z",
  "rois": {
    "darkFlat": [[x, y, w, h]], "verticalEdge": [[...]], "horizontalEdge": [[...]],
    "uiOverlay": [[...]], "uiMenu": [[...]], "flatField": false
  },
  "skip": ["a", "b"],
  "notes": "free text"
}
```

- `skip` takes `a` to `e` or the names `grain`, `bleed`, `ui`, `luma`, `artifacts`. It replaces the
  state default: DrowsyBedLit/DrowsyBedDark skip a and b (the 16-px BlurHole and the warp blur grain
  and edges), and `Death` skips a, b and e (382×576 downsample, no 240 grid by design, fig 6).
- Without `expectLuma`, the §10.12 nominal ±15 % is used: WalkingLit and SeatedLit 23.5, WalkingDark
  12.5, Menu 23. Other states have no default, so (d) is N/A unless the sidecar gives a range.
  The ±15 % (23.5 → 19.98–27.02) is wider than §10.12's "23–24" on purpose (DECISIONS L32): the report's
  number is a scene average over a longplay's walking seconds, single poses vary around it, and
  bake-to-bake variation is about ±0.8. The Lead's approval rule is stricter than the tool: the two
  views the report names (evening walking in the living room, sofa) must read 23–24 in the built player.
- `cameraState` also sets the expected bleed size for (b): 2.5 px for `Menu`, 2.0 px for every other
  state (§4.1 row 7, §4.2). `bleedPx` overrides it. Without a state, 2.0 and 2.5 are both accepted
  (1.6–3.0 px), so a resolution-scaled gameplay bleed at 1440p (2.67 px) is only caught when the state is
  known: capture sidecars always carry it.
- A check that cannot be measured is reported as **N/A**, with the reason. It counts as a fail unless
  the check is skipped. (c) is the exception: with no UI ROI declared it is SKIP, because nothing was
  asked.
- UI ROIs need at least 32 px of plain background to the left and right of the text. Edges need at
  least 70 px of flat surface on both sides. The capture scene should contain such test surfaces, for
  example a light panel on a dark wall and a horizontal shelf.

## What each check measures, and the §10.12 mapping

| Check | §10.12 | Measurement | Pass rule (constants at the top of `look_check.py`) |
|---|---|---|---|
| (a) grain | 1 | Dark flat tiles (32 px, luma ≤ 110, 9×9-blurred range ≤ 8 levels) are found automatically, or taken from `darkFlat` / `--roi`. The per-row mean of \|row difference\| gives a 1-D signal; its spectrum is read in cycles per screen height. Brighten-only grain cells give a line at 240 and at its aliased harmonics. | Line at 240 ± 1.5 % (was 2.5 % until M2: a grain-free capture showed a content line at 236 c/H) with SNR (peak / median) ≥ 12. It must be ≥ 80 % of the strongest line in 60…H/2. No non-harmonic peak may be stronger than it. Grain std and skew are informational (§4.3: std ≈ 1.3–1.9, positive skew). |
| (b) bleed | 2 | Vertical edges (luma step ≥ 20) are taken from 40-row strips, with flat surround checked. Then: luma 10/50/90 % points, and the noise-subtracted mean chroma deviation (BT.601 Cb/Cr) in a 50-px window left of the 10 % point and right of the 90 % point, each relative to its far plateau. Also the chroma 90 % / 8 % extent and the luma ghost. Horizontal edges are measured the same way along columns. **Size:** each vertical edge's RGB profile is split (least squares, the report's transposed-YIQ matrices) into the step response of the luma taps and of the chroma taps; the tap spacing b is the value (0–6 px, 0.05 steps) for which luma-response ⊛ chroma-kernel(b) equals chroma-response ⊛ luma-kernel(b). That identity holds for any scene edge, so the scene's own blur cancels. | Median right share right / (left + right) ≥ 0.75. Right tail ≥ 0.008 of the luma step. Chroma 90 % extent 6–60 px. Vertical 10–90 % width ≤ 2.5 px and smaller than the horizontal width. Vertical chroma tail ≤ max(0.5 × right tail, 0.008). **Size:** median fitted spacing over the edges that fit (rms mismatch ≤ 0.06 of the step, ≥ 2 edges, else N/A) within 0.8–1.2 × the preset spacing (2.0 px, Menu 2.5 px), the same px at 1080p and 1440p (§10.7). The horizontal 10–90 % width and the ghost distance are reported, not judged (see Known limits). |
| (c) ui | 3 | Per ROI: glyph mask at 50 % of the text contrast. RGB deviation from the per-row background, 3–30 px right of the text minus the same left of it (background cancels), divided by the contrast. Glyph edge width: median 10–90 % width of glyph edges (≥ 2 px of background on one side, ≥ 2 px of glyph core on the other) along x and along y. Sharpness (90th percentile adjacent-pixel step / contrast) is informational only. | Overlay: trail ≤ 0.02, edge width x ≤ 2.0 px and x/y ≤ 1.3 (≥ 30 edges each way, else N/A). Menu: trail ≥ 0.025. |
| (d) luma | 4 | BT.601 mean of the 8-bit values over the whole frame (`--luma-exclude-ui` drops UI ROIs). Percentiles p0.1, p1 and p5. | Mean inside the expected range. p1 ≤ 6 (fig 30: 1st-percentile luma 1–6, "blacks not lifted"). |
| (e) artifacts | 5 | The spectrum of the differenced row-mean profile at periods 2–8 rows: row means are blind to grain (random per cell) and to jitter (horizontal), and the row snap removes content at H/2. Corner/centre luma ratio. Identical-column runs and identical rows. | Fail only if the worst line has SNR > 25 **and** its peak-to-peak amplitude (row means folded at that period, trend removed) is ≥ 0.5 levels. On a flat field only (`flatField` / `--flat-field`): min corner/centre ≥ 0.95. **Radial darkening is enforced only on those flat-field frames** (the two grey-box ChartFlatGrey captures); on all other frames corner/centre is informational. Not pixelated: fail only if > 10 % of columns lie in runs of ≥ 3 identical columns **and** > 50 % of adjacent rows are identical. |

The numbers the reference chain produces at 1080p and 1440p are close to the report's predictions.
Horizontal 10–90 % width is 4.1 px (predicted 4.1, real 2.0–4.0). Vertical width is 1.6 px (predicted
0.8–1.6). The chroma 90 % point is 14–28 px (predicted 26, real 11–20), or 35 px in the menu. The luma
ghost edge is 11.7 px from the edge start (§10.12: 11–15). The grain line is at exactly 240 c/H, with
std 1.7–2.6 and positive skew.

## Test results (`test_look_check.py`)

71 of 71 controls behave as intended (about 3 minutes).

- **Positive controls** pass (a), (b), (d) and (e):
  - room/menu scenes at 1920×1080 and 2560×1440 for WalkingLit, WalkingDark and Menu, with the C#
    tear bands and jitter active;
  - two frames with forced heavy tears and 0.5 px jitter;
  - a flat card.
- **UI controls:** overlay text drawn after the filter passes as overlay, and menu text drawn before
  the filter passes as menu, at both resolutions. Overlay text that went through the filter fails (c),
  and so does menu text that did not. Soft anti-aliased overlay text (4x supersampled + 0.6 px blur,
  ~1.5 px edge ramps like TextMesh Pro SDF text), white and #F4E352, passes as overlay after the filter
  and fails when it goes through the filter.
- **Negative controls** fail the check they target, at 1080p and 1440p:

  | Check | Controls that fail it |
  |---|---|
  | (a) | grain on 480 rows, grain on 200 rows, grain off |
  | (b) | mirrored bleed, symmetric taps, Gaussian blur instead of the bleed, bleed off, bleed also run vertically, bleed ×0.5 (1.0 px) and ×2 (4.0 px) |
  | (d) | +8/255 lifted blacks |
  | (e) | scanlines every 2nd row (−10 %), scanlines every 3rd row, NN pixelation to 320 rows, radial vignette on the flat card |

- **Bleed size (b)** (fitted tap spacing; the old extent-only rule's verdict in brackets):

  | Control | Res. | Fitted | Accepted | (b) now (before) |
  |---|---|---|---|---|
  | WalkingLit 2.0 px | 1080p / 1440p | 2.00 / 2.00 | 1.6–2.4 | PASS (PASS) |
  | Menu 2.5 px | 1080p / 1440p | 2.50 / 2.50 | 2.0–3.0 | PASS (PASS) |
  | WalkingLit ×0.5 (1.0 px) | 1080p / 1440p | 1.05 / 1.05 | 1.6–2.4 | FAIL (FAIL) |
  | WalkingLit ×2 (4.0 px) | 1080p / 1440p | 3.55 / 3.55 | 1.6–2.4 | FAIL (PASS) |
  | WalkingLit scaled with resolution (2.67 px) | 1440p | 2.65 | 1.6–2.4 | FAIL (PASS) |
  | Menu scaled with resolution (3.33 px) | 1440p | 3.30 | 2.0–3.0 | FAIL (PASS) |
  | Menu ×0.5 (1.25 px) / ×2 (5.0 px) | 1080p | 1.25 / 3.95 | 2.0–3.0 | FAIL / FAIL (PASS / PASS) |
  | Menu frame labelled WalkingLit | 1080p | 2.50 | 1.6–2.4 | FAIL (PASS) |
  | Menu frame without `cameraState` | 1080p | 2.50 | 1.6–3.0 | PASS (PASS) |

  The suite also asserts that the checker's copy of the recipe constants equals `ftf_reference.py`.
- A vignette on a normal frame is informational and does not fail (e).
- `expectFail` (sidecar): a negative-control capture lists the checks it exercises; they run and must FAIL (reported
  XFAIL, counts as pass). If such a check passes (XPASS) or cannot be measured (XNA), the frame fails. Controls: bleed off
  with `expectFail: [b]` and grain off with `expectFail: [a]` pass as frames; a correct frame with `expectFail: [b]` fails.
- (e) amplitude floor: on a smooth drowsy frame (16-px BlurHole) a sub-visible row alternation (+1 level on
  15 % of the even-row pixels) passes, and a 10 % scanline on every 2nd row of the same frame fails.
- N/A semantics: a dark flat frame with no edges fails overall, and passes once `bleed` is skipped.

## Known limits (what the tool cannot tell)

- **Synthetic proof only.** The controls come from a numpy port of the recipe, not from Unity. GPU
  details differ from the numpy port: half-float RTs, UNORM rounding, the bilinear weight precision and
  which rows the float "odd row" test picks (§10.9). The thresholds have margin for this, but the first
  real captures should be inspected by eye, and the thresholds revisited if a correct frame lands near
  a limit.
- **Content dependence.**
  - (a) needs dark flat areas in ≥ 25 % of the rows.
  - (b) needs bright, straight, wide edges with ≥ 70 px of flat surround. Night frames without gain
    (SeatedDarkNoGain) rarely have steps ≥ 20 levels; in the test that state gives (b) N/A.
  - Slanted edges, textured walls and moving objects are rejected rather than measured. The capture
    scene should contain a test card, with edge ROIs in the sidecar.
- **(b)** measures the *output only*.
  - The size fit assumes the recipe's own kernel shape (22 taps, the report's weights) and fits only
    the spacing. A different one-sided kernel is not identified as such; it would fit poorly (edges
    rejected → N/A) or land at some spacing.
  - Size controls (reference chain, fitted spacing): 2.0 px → 2.00 at 1080p and 1440p; menu 2.5 →
    2.50; ×0.5 → 1.05; ×2 → 3.55 (the 66-px window cuts the 88-px ramp, still far out); scaled with
    resolution at 1440p (2.67) → 2.65, menu scaled (3.33) → 3.30. Real grey-box captures: bleed-2.0
    states 1.85–2.05, menu 2.50–2.55 (1080p and 1440p). The scaled-at-1440p case on a real Unity
    capture has not been captured; that it lands near 2.65 is inferred from the reference chain.
  - Why not the widths: on the grey-box captures at bleed 2.0 the horizontal 10–90 % width reads
    4.1–9.0 px (§4.3 real 2.0–4.0), the ghost 9.5–16.5 px (§10.12: 11–15) and the chroma extent
    22–28 px, depending on the edge (soft lamp-lit RoomWide edges, bloom). Scene blur also grows with
    resolution, so a width rule cannot tell scaled bleed from scene content. They stay informational.
  - Falling edges onto clamped black (undershoot cut at 0) and scene features inside the 66-px window
    misfit; they are rejected by the mismatch limit or outvoted by the median. Frames with fewer than
    2 fitting edges give (b) N/A.
  - Without `cameraState` (or `bleedPx`) 1.6–3.0 px is accepted, which includes a scaled gameplay bleed
    at 1440p.
- **(c)** compares the right side of the text with the left side.
  - Busy backgrounds inside the ROI add noise.
  - Overlay crispness is judged by the glyph-edge width along x (≤ 2.0 px) and its x/y ratio (≤ 1.3).
    Measured (M1 fix round): TMP SDF overlay text 1.6 px, x/y 1.0 at 1080p and 1440p; PIL text 0.9–1.4 px;
    text through the chain 3.0–5.3 px, x/y 1.65–2.2. The former sharpness rule (≥ 0.7) failed TMP text at
    0.698 and is now informational.
  - Dark-on-light text and outlined text were not tested.
- **(d)** mean luma depends on what the camera sees. Default targets are the report's footage
  *averages*, so per-capture `expectLuma` from the capture script is better. The per-frame tolerance
  (±15 %) is looser than §10.12's "23–24"; the stricter approval rule for the two named views is the
  Lead's (see the sidecar notes above). The black floor assumes
  that the frame contains some truly dark surface; a frame with no dark area cannot show "true blacks"
  and will fail p1 ≤ 6.
- **(e)**
  - Vignette is judged only on a flat field. On real content the corner/centre ratio is content-driven
    (fig 30) and only reported. So a vignette is caught by the grey-box flat chart (ChartFlatGrey) only,
    not in the Look Lab scenes. That is sufficient because the look chain is the same `FtfRecipeLook`
    component in every scene: a vignette added to it would show on the chart.
  - The scanline test covers periods 2–8 rows only. A slow periodic pattern (> 8 rows) is not tested,
    except indirectly through (a)'s "no stronger foreign line".
  - Pixelation detection needs both axes to repeat in runs of ≥ 3 pixels. A ×2 pixelation, or a
    low-res render target *before* the bleed (which then smooths the columns), is not reliably
    detected.
- **Not measured at all:**
  - grain refresh per frame (needs two frames);
  - jitter amplitude and tear-band rate;
  - corner chromatic aberration (seated/bed);
  - bloom and AO strength;
  - the horizontal grain grid (426 columns; the bleed smears it).
- **Input:** 8-bit PNG only (RGB or RGBA). 16-bit PNGs are converted by Pillow, and JPEG input is not
  supported: block artefacts create lines at multiples of 1/8 c/px.
