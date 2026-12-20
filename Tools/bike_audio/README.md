# Bike audio tools (phase BK)

| File | What |
|---|---|
| `bike_audio.py` | own synthesis of the 12 bike clips in `Assets/Game/Audio/Bike/` (deterministic; DECISIONS BK-9) |
| `simulate.py` | offline level simulation of the bike sounds at the rider's ear, with the same rules as `Assets/Game/Runtime/Ride/BikeAudio.cs`; target lines and `--calibrate` |

## Level simulation (replaces the in-player `e-ride` render)

`Tools/unity/audio_render.sh` renders only the Look Lab demo, not the Iwatsuki scenes. So the bike levels are checked offline, as
phase T does with `Tools/town_audio/simulate.py`: the clips are mixed with BikeAudio's per-frame volume and pitch rules, the Prop3D
preset's distance model (log roll-off, min 1 m, listener 1.2 m away) and the Foley > Props mixer path (0 dB in the Play snapshot), then
measured with the phase B meter (`docs/fears-to-fathom-audio/tools/audiometrics.py`).

```
PY=/home/user/ftf_audio_work/venv/bin/python
$PY -I Tools/bike_audio/simulate.py                       # table + target lines, exit code 1 on a FAIL
$PY -I Tools/bike_audio/simulate.py --calibrate           # also the dB values that hit the target centres, then the table with them
$PY -I Tools/bike_audio/simulate.py --set tyreDb=-17,bellDb=-4   # try levels without editing BikeAudio.cs
```

The levels are read from the field initialisers in `BikeAudio.cs` on every run. The scenes get new defaults only when
`GameAssembler.Bike` rebuilds the bike (it makes a new `BikeAudio`).

Cases: cruise 4.5 m/s pedalling on asphalt (tyre + chain + wind; the freewheel plays only when not pedalling), coasting at 4.5 m/s,
a hard brake from cruise (brake input 1, RideMath deceleration, stops after about 1.2 s), the bell, cruise on grass, a flat tyre
pushed at 1.2 m/s, and the one-shots (stand, lock, basket).

Targets (BUILD_PROMPT 8.5, B3.md; R_E = -31.1 LUFS): riding bed at cruise ST p50 R_E - 6 ± 2 LU; hard brake M max at most R_E + 6;
bell M max R_E + 12 ± 3; true peak <= -1.0 dBTP everywhere (checked with the source fully on one side, the worst pan).

Assumptions (also in the script header): equal-power 3D pan (as phase T); pitch by linear-interpolation resampling (checked against
soxr VHQ: under 0.1 dB difference in LUFS); volume changes ramp over one 60 fps frame. Not modelled: Vorbis encoding, the 0.25 s
surface-check delay, RollSpeed smoothing, the walker's own footsteps while pushing, other scene sounds.

After a change to a clip or a level: run `simulate.py`, and if a line fails `--calibrate`, copy the rounded values into
`BikeAudio.cs`, run again and add an AUDIO_LOG row. These are simulated levels, not a listening check (the human's call).
