# Town audio: the sound clock and the cicadas (phase T)

Asked by Melvin on 2026-12-13 (ideas 22 and 25 of the "What to add next" doc): make the town unmistakably Iwatsuki in mid-August
by sound. Two parts:

1. **The town's sound clock**: the old bell 時の鐘 (layout emitter `em_bell`, times 06:00 / 12:00 / 18:00) and the city's evening
   chime from the 防災行政無線 loudspeakers on poles (song and time to be confirmed by research, R1).
2. **Cicadas**: the species that really sing in Iwatsuki in mid-August, each with its own time-of-day pattern, silent at night,
   louder near trees (layout emitters `em_cicadas_mound`, `em_cicadas_plaza`).

Not in scope: story (no thread writes story, Melvin 2026-12-12; this phase only adds sound systems and a neutral API), wind chimes,
night insects, trains, crows. Those are noted as follow-ups.

## Team

| Role | Who | Output |
|---|---|---|
| Lead | main session (Opus) | this plan, decisions (DECISIONS rows T-1..), integration of the parts, Unity runs, build, PR |
| Researcher | subagent (web) | `Design/TownAudio/RESEARCH.md`: chime song, time in August, Obon exceptions, how it sounds outdoors; bell pattern; cicada species, dates, hours, call shape; copyright status of the melody |
| Sourcer / licensing | subagent (web) | `Tools/town_audio/raw/` + `Design/TownAudio/SOURCING.md`: CC0 (or CC-BY) field recordings per species and a bronze bell, with the licence evidence for each file; nothing with a non-commercial or no-derivatives licence |
| Sound designer | subagent | `Tools/town_audio/process.py` (deterministic: raw -> loops and one-shots) and, where no usable recording exists, `Tools/town_audio/synth.py` (own synthesis, like `Tools/audio_synth/ftf_synth.py`); assets in `Assets/Iwatsuki/Audio/Town/` |
| Unity integrator | subagent | runtime `IwTownClock`, `IwTownSoundscape`, `IwTownSoundProfile`; builder wiring; Game clock hook; dev console commands; offline compile check |
| Reviewer | subagent, fresh eyes | `Design/TownAudio/REVIEW.md`: code, performance, licences, rules (CLAUDE.md audio rules) |

The researcher, the sourcer and the integrator start together. The sound designer starts when research and sourcing are in.
The reviewer starts when everything is in. The lead fixes or sends back what the review finds.

## Design (lead decisions)

### Clock

- `Iwatsuki.IwTownClock` (static, Iwatsuki assembly): `Minutes` (minutes since midnight, may exceed 1440; use mod 1440),
  `Source` (`Func<float>`) and `Setter` (`Action<float>`) delegates.
- Default source when nothing is installed (plain world builds, Look-Lab-free world scenes): scene start time + real seconds since
  the scene loaded / 60. Scene start times are the Game's New Game times: evening 18:40, night 23:30, day 10:00
  (`SaveSystem` / `MenuSaveBridge`). The time-of-day name comes from `IwTimeOfDay.Name`.
- The Game installs `GameState.Data.clockMinutes` as the source (and a setter for the dev console) from Game code, so `Iwatsuki`
  never references `Game`.

### Soundscape (`Iwatsuki.IwTownSoundscape`, one per world scene, built by the world builder under `IwatsukiRuntime/Audio/Town`)

- **Cicada beds**: one looping 2D `AudioSource` per species present (at most 4 at once), mixer group `Beds` (so the existing
  `PreScare` / `Death` snapshots silence them, which suits a horror game). Gain per species = activity curve(clock) x scene factor.
- **Cicada hotspots**: a looping 3D source at each layout `cicadas` emitter (group `Positional`), playing the species that is loudest
  at that time; plain logarithmic roll-off, no spatializer.
- **Bell**: one 3D one-shot source at `em_bell` with a large min distance so it carries across the whole area (group `Positional`).
- **Chime**: the melody as heard outdoors (several loudspeakers at different distances, slapback echoes baked into the clip),
  played 2D (group `Beds`... see T-decisions) at the researched time.
- **Scheduling**: events fire when the clock crosses their time while playing. After a load or a clock jump that lands inside an
  event's clip length, the clip starts at the matching offset; a jump far past it does not replay it.
- **Neutral API for later phases** (no story use now): `PlayBell()`, `PlayChime()`, `SetCicadasSuppressed(bool, fadeSeconds)`.
- **Dev console**: `clock HH:MM` (set the clock), `bell`, `chime`, `cicadas on|off`, `town` (prints clock, gains, playing sources).

### Performance rules

- At most 7 voices for the whole town layer (4 beds + 2 hotspots + 1 event source); a source whose gain is 0 is stopped, not
  muted, so it frees its voice.
- Gains are recomputed at 4 Hz, smoothed per frame with a fixed slew; no allocation per frame; no `Find*` after `Awake`.
- Clips: loops as Vorbis, "Compressed In Memory", mono where the source is mono; bell and chime "Streaming" if longer than 10 s.
- No reverb, spatializer, occlusion or run-time EQ (CLAUDE.md audio rule 8). Echoes live in the clips.

### Levels

Anchored on the evening bed R_E = -31.1 LUFS (CLAUDE.md audio key numbers). Targets are set by the lead after research
(DECISIONS T-rows) and checked offline by `Tools/town_audio/simulate.py` (mixes the clips with the same curves and gains at a list
of clock times and measures LUFS) and, if Unity runs, by a render in the player.

## Acceptance

1. Research cites a source for every time, date and species pattern used in code.
2. Every audio file has a CREDITS.md row (name, URL, licence) and its processing command is reproducible from the repo.
3. Offline compile check passes; Unity validators and the Game tests pass if Unity runs (`IwWorldValidate`, `GameplayTests`).
4. `simulate.py` shows: cicadas loudest by day, higurashi leading at dusk (18:00-19:00), silence after about 19:30 and before about
   04:30; bell at 06:00 / 12:00 / 18:00; chime at its researched time; all within the T-row level targets; true peak <= -1 dBTP.
5. Voice count and per-frame cost within the performance rules (review).
6. No story content.
