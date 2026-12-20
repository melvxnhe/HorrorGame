# Stage SC3: look and sound

Dec 20, 2026 · BUILD_PROMPT section 8. Commits 32e0ba69 (Model and Sound helpers), 250725a2 (captures).

## What was built

- Model: `Tools/world/share/share_build.py` (bpy 5.3.1, `/home/user/bpyvenv`) -> `Assets/Game/Art/Share/ShareScooter.fbx` + `ShareScooter.json` (5442 tris; pivots WheelF, WheelR, Steer; lens, speed lamp, four battery bars, lock LED, plate, first-person bar and forearms). Previews: `/mnt/project-files/scooter/previews/`. Import rules `ShareImportRules.cs` (no lightmap UVs).
- Port kit: assembler primitives (violet bay paint, rail, lock posts with LEDs, sign with the の letter; SC-12).
- Headlight: emissive lens + additive road-glow patch, no `Light` (SC-7), lit while rented between 18:20 and 05:00; speed lamp solid in road mode, blinking 1 Hz in pavement mode.
- Sounds: `Tools/share_audio/share_audio.py` -> 9 clips in `Assets/Game/Audio/Share/` (24-bit, 48 kHz; motor loop pitched by speed, solid tyre, unlock, lock, mode, low battery, horn, error, stand); the bike's wind loop is reused. `ShareAudio` on Foley / Props, 3D on the scooter.

## Gate SC3

| Check | Result |
|---|---|
| `Tools/audio_check.py assets Assets/Game/Audio/Share/` | 27 PASS, 0 FAIL |
| Port captures, evening / night / day (`Captures/world/unity/Iwatsuki_*/scooter/`: sc_port_a, sc_port_b, sc_port_c, sc_seat_view; shot list `Tools/world/share/port_shots.json`) | 12 shots |
| `python3 Tools/look_check.py` on the evening and night sets | 4 / 4 PASS each (LOOK_LOG row "SC") |
| Audio render | not run: no Iwatsuki player render path exists (same as BK-19); listening is H39 |
