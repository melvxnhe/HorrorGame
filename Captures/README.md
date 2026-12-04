# Captures

The final screenshot set with measurements. One line per folder: what it is, which tool writes it, what was checked. Every run is logged in `../LOOK_LOG.md`.
Sidecars (`*.json`) record the commit the frame was rendered from, with a `-dirty` suffix when tracked files outside `Captures/` differed from it (DECISIONS LL17). No final set carries `-dirty`.

"Checks judged" = how many frames each §10.12 check really ran on: (a) 240-row grain grid, (b) right-only colour trail, (c) UI text trail, (d) mean luma or true blacks, (e) no scanlines / no vignette. The other frames skip that check, with the reason in the sidecar's `notes`. A total such as 32/32 means that no frame failed a check that applied to it.

| Folder | What | Written by | Commit | look_check | Checks judged a / b / c / d / e |
|---|---|---|---|---|---|
| `greybox/` | M1 measurement scene, 1080p and 1440p, with negative controls (bleedOff, grainOff) | `Tools/unity/capture.sh greybox` (Editor batch) | 79c53c7 | 44/44 | 28 / 22 / 4 / 8 / 42 |
| `evening/` | Evening set: walking, seated, bed poses, edge print, menu view, `allLookOff` and AO/bloom variants; 1080p and 1440p | `Tools/unity/capture.sh evening` | 9003150 (menu view e183719) | 32/32 | 20 / 2 / 0 / 10 / 32 |
| `night/` | Night set (same rooms, lamps off, re-baked): walking, seated, drowsy bed, death stack; 1080p and 1440p | `Tools/unity/capture.sh night` | 2dabeb6 | 26/26 | 14 / 0 / 0 / 6 / 26 |
| `evening-walk/`, `night-walk/` | Scripted walk through all rooms, one frame per 0.75 m (46 frames each, 1080p): the brightness measurement | `Tools/unity/capture.sh evwalk` / `nwalk`, then `Tools/walk_mean.py` | 2dabeb6 | 46/46 each | 46 / 0 / 0 / walk mean / 46 |
| `evening-sofa/`, `night-sofa/` | Sofa look-around, yaw -40 to +40 degrees (reported, not tuned for) | `Tools/unity/capture.sh evsofa` / `nsofa` | 2dabeb6 | 5/5 each | 5 / 0 / 0 / 0 / 5 |
| `ui/` | Check (c) on the grey-box flat card: crisp overlay HUD, smeared menu canvas | `Tools/unity/run_method.sh LookLab.EditorTools.UiCapture.Run` | e183719 | 6/6 | 2 / 0 / 4 / 0 / 6 |
| `player/` | The same views rendered by the built Linux player (real Screen Space - Overlay UI, menu with its canvas), 33 shots at 1080p and 1440p | `Tools/unity/player_capture.sh` | 8efa62d | 66/66 | 52 / 12 / 8 / 18 / 62 |
| `player-walk/` | The walk in the built Linux player, evening and night (92 frames, 1080p) | `WALK=1 Tools/unity/player_capture.sh Captures/player-walk 1920x1080` | 8efa62d | 92/92 | 92 / 0 / 0 / walk mean / 92 |
| `player-tour/` | Numbered frames of the debug-key tour in the built player (functional evidence, 41/41 key checks) | `Tools/unity/player_tour.sh` | 8efa62d | not a look measurement | - |
| `verify/` | Difference images (x8) of PPv2 AO and bloom, on minus off | `Tools/unity/run_method.sh LookLab.EditorTools.LookVerify.Run` (49/49) | latest run | not a look measurement | - |
| `lightmaps/` | Visual copies (x6 exposure) of the baked lightmap pages | `LookLab.EditorTools.SetBuilder.BakeEveningBatch` / `BakeNightBatch` (`SetBake.cs`) | 2dabeb6 | - | - |
| `diag-ll13/` | Editor vs player frame pairs that found the missing baked reflection probes (DECISIONS LL13); history, not part of the final set | `LightingDiagCapture` and the player with `-ftfDiag` | - | - | - |

## Brightness (§10.12 item 4)

The report's numbers are means over walking seconds (fig 4), so brightness is judged on the walk, not on single views (DECISIONS L32, G28).

| Walk | Target | Editor capture | Built player | R/B (report) | Frames with true blacks (p1 <= 6) |
|---|---|---|---|---|---|
| Evening, x1.3 | 23-24 | 23.55 | 23.78 | 2.44 (2.36) | Editor 89 %, player 87 % (target 90 %, DECISIONS G33) |
| Night, x2.0 | 12-13 | 12.33 | 12.35 | 1.16 (1.12) | 100 % |

Menu with its canvas in the built player: 25.9 (report: about 23; check range 19.55-26.45; DECISIONS LL21).

Not measured here: the Windows / Direct3D 11 player (`Tools/windows_capture.bat` writes `player_d3d11/` on a Windows PC, HUMAN_TODO H5) and frame rate (no GPU in the build container).
