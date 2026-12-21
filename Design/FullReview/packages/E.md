# Package E: Traffic, crossing, place beats, town sound

Findings: 07-2, 07-3, 07-4, 07-7, 07-8 (street already alive after New Game and load; cars in the menu picture only if cheap and safe after 07-1), 07-9 (= 11-13), 07-11, 07-12, 07-13, 11-3, 11-5, 11-11 (IwTrainSystem part), 11-16 (option a:
a steady quiet cricket bed 19:30-04:30 in the town sound layer).

**Owns:** `Assets/Iwatsuki/Scripts/Traffic/IwTrafficSim.cs`, `IwTrafficSystem.cs` and the other files directly in that folder, `Assets/Iwatsuki/Scripts/Trains/`, `IwBeat*`, `IwIndoorZone.cs`, `IwTown*` scripts, `Assets/Iwatsuki/Audio/Town/`,
`Assets/Iwatsuki/Editor/`: IwTrafficTests, IwTrainTests, IwBeatTests, IwWorldBuilder.Traffic/Trains/Beats/Town.cs; `Tools/town_life/place_beats.py`, `Tools/world/traffic/build_lanes.py`, `check_lanes.py`, `Tools/town_audio/`; `Assets/FtfAudio/Runtime/FtfAmbienceController.cs`;
the method `CafeIndoorZone` in `Assets/Game/Editor/GameAssembler.Cafe.cs`.

**Seams and notes**

- The seams for 11-5 exist already: `IwIndoorZone.bedOffsetDb`, `IwIndoorZone.BedOffsetAt(pos)`, `FtfAmbienceController.SetBedOffset(db)`. Check them (you own them now), wire them, tune them.
- Café room clips come from package K: `Assets/Game/Audio/Cafe/cafe_fridge.wav` and `cafe_air.wav` (mono, 48 kHz, seamless loops), night crickets `Assets/Iwatsuki/Audio/Town/town_crickets_night.wav` (stereo loop). Write the wiring so that a
  missing clip is a build-time error in the generator, not a silent null.
- 07-6 (stop lines) belongs to package I, which only touches build_layout.py. `iwatsuki_lanes.json` will be regenerated once by the integrator with your build_lanes.py after the layout is merged: keep the tool deterministic and runnable with
  `/home/user/bpyvenv/bin/python`.
- 07-2: R122 west stays closed (Melvin, H27).
- Traffic must feel better, not only pass tests: after your changes simulate 30 game minutes at 17:58, 18:40, 22:30 and 10:00 outside Unity (the sim is plain C#) and report cars per minute past the home, the café and the crossing, longest wait,
  largest queue, cars removed in view.

DECISIONS numbers: see the FR table head for block E.
