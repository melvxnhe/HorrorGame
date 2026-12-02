# Captures

One line per folder: what it is, which tool writes it, whether it is part of the final set. Every run is logged in `../LOOK_LOG.md`.
Sidecars (`*.json`) record the commit with a `-dirty` suffix when tracked files outside `Captures/` differ from HEAD (DECISIONS LL17).

| Folder | What | Written by | Final set |
|---|---|---|---|
| `greybox/` | M1 measurement scene (GreyBox), 1080p and 1440p, with negative controls (bleedOff, grainOff) | `Tools/unity/capture.sh greybox` (`LookCapture`, Editor batch) | yes (M1 gate evidence) |
| `evening/` | Look Lab evening set: walking, seated, bed poses, plus `allLookOff` and AO/bloom debug variants | `Tools/unity/capture.sh evening` (`LookCapture`, Editor batch) | yes |
| `night/` | Look Lab night set (same rooms, lamps off, re-baked) | `Tools/unity/capture.sh night` (`LookCapture`, Editor batch) | yes (folder does not exist yet) |
| `ui/` | UI check (c) on the grey-box: overlay HUD, menu canvas shots with sidecars | `Tools/unity/run_method.sh LookLab.EditorTools.UiCapture.Run` | yes |
| `player/` | Same views rendered by the Linux player (true overlay UI, real lighting) | `Tools/unity/player_capture.sh`; Windows: `Tools/windows_capture.bat` (`player_d3d11/`) | yes (folder does not exist until regenerated after the re-tune) |
| `player-tour/` | Numbered frames of the debug-key tour in a real player | `Tools/unity/player_tour.sh` | no (functional evidence only) |
| `verify/` | Difference images (x8) of PPv2 AO / bloom on minus off written by `LookVerify.Run` | `Tools/unity/run_method.sh LookLab.EditorTools.LookVerify.Run` | yes (latest run) |
| `lightmaps/` | Visual copies (x6 exposure) of the baked lightmap pages | `LookLab.EditorTools.SetBake` (Editor batch) | yes |
| `diag-ll13/` | Editor vs player frame pairs and lighting state lines that found the missing baked reflection probes | `LightingDiagCapture` (Editor) and the player with `-ftfDiag` | no, evidence for DECISIONS LL13 (kept) |

Removed as superseded (DECISIONS LL20): `player/` first run before LL13/LL14, `evening-ll13/`, `player-ll13/` (pre-re-tune). Final sets are regenerated after the re-tune.
