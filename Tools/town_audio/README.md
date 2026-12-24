# Town audio tools (phase T)

Builds the town sound clips of `Design/TownAudio/PLAN.md` (cicadas, the bell 時の鐘, the 17:00 loudspeaker chime) into
`Assets/Iwatsuki/Audio/Town/` and checks the levels in `town_sound.json`. Everything is deterministic: a rebuild gives the same bytes
(checked: sha256 of all 10 WAVs equal after two runs).

| File | What |
|---|---|
| `process.py` | raw recordings -> cicada bed loops (stereo), hotspot loops (mono), the bell pattern |
| `synth.py` | own synthesis of the chime (「夕やけこやけ」 melody, or `--melody westminster`) with the outdoor loudspeaker model |
| `simulate.py` | offline mix with the same rules as `IwTownSoundscape` (levels per clock time, hotspot, bell, chime, true peaks); `--calibrate` prints the dB values that meet the lead's targets |
| `check.py` | own asset checks: format, length, DC, true peak, loop wrap against the file's own interior, silent ends of the one-shots |
| `townlib.py` | shared helpers (decode, filters, loudness via `docs/fears-to-fathom-audio/tools/audiometrics.py`) |
| `raw/` | the downloaded recordings (untrusted data; licence evidence in `raw/SOURCES.json` and `Design/TownAudio/SOURCING.md`) |

## Rebuild

Needs ffmpeg and the audio venv (HANDOVER.md "Phase B (audio)", set-up: numpy scipy soundfile soxr pyloudnorm). Run every script with
`-I` (isolated mode, so nothing from the current folder or `raw/` can be imported):

```
PY=/home/user/ftf_audio_work/venv/bin/python
$PY -I Tools/town_audio/process.py --all            # 8 cicada loops + Town_Bell.wav (about 30 s)
$PY -I Tools/town_audio/synth.py                    # Town_Chime.wav (yuyake, 76 bpm); --melody westminster for the plain chime
$PY -I Tools/town_audio/check.py                    # expect "TOTAL 0 FAIL"
$PY -I Tools/town_audio/simulate.py                 # level table and the target lines
$PY Tools/audio_check.py assets Assets/Iwatsuki/Audio/Town/   # phase B asset checker (generic lines only, see below)
```

After a change to a clip, run `simulate.py --calibrate`, copy the rounded values into `town_sound.json`, then `simulate.py` again.

`town_crickets_night.wav` (the night bed 19:30-04:30, DECISIONS FR-59) is not built here: `Tools/audio_synth/game_foley.py` makes it.
Its level, times and checks are here (`town_sound.json`, `simulate.py`, `check.py`).

## How the clips are made

- **Bed loops** (2D, stereo, 44-56 s, -23 LUFS-I): 5-6 "individuals" (layers) per species. Each layer is a circular collage of
  sections of the take: cut points move to the quietest 50 ms within 0.8 s (between phrases), sections overlap by 0.6 s with
  equal-power sin/cos fades, and the last section fades into the first, so the file wrap is an ordinary crossfade (no click). Each
  layer gets its own pitch (soxr resample, +-2.5-3.5 %: a different insect), level (0 / -1..-6 dB; the quieter ones low-passed at
  9 kHz, further away) and side (|pan| 0.6-1.0, alternating left/right, equal power): many insects around, nothing in the centre
  (L/R correlation 0.31-0.47). High-pass 250-400 Hz (2.5 kHz for the niiniizemi takes, whose call is at 7-10 kHz) removes rumble
  and traffic.
- **Hotspot loops** (3D, mono, 30-36 s, -23 LUFS-I): one or two layers of a close take, same collage, no pan.
- **Bell** (`Town_Bell.wav`, mono, 142 s, true peak -1.5 dBTP): one CC0 strike. Its recording stops 29.2 s after the strike while
  the 127.4 / 128.0 Hz hum pair (1.6 s beat) still rings; the decay is continued by a model of those two partials (frequencies from
  an 8 s FFT, decay 0.60 dB/s from the 1/3-octave band, amplitudes and phases least-squares fitted to the last 2 s, residual
  -19.7 dB = the recording's noise), crossfaded over 1 s, run to 50 dB below the strike's first second, then a 4 s fade. Pattern
  (lead decision): 3 sute-gane (捨て鐘) at 0 / 4 / 8 s, then 6 hour strikes at 20, 29, 38, 47, 56, 65 s (the 12 s pause after the
  sute-gane is my choice); per strike gain +-1 dB and pitch +-0.3 % (seeded); 2nd-order low-pass at 7 kHz (it rings far away).
- **Chime** (`Town_Chime.wav`, stereo, 30 s, true peak -1.5 dBTP): see the header of `synth.py`. Additive chime-bell tone
  (partials 1 / 2 / 3 / 4.07 / 5.95, T60 1.8 s on the fundamental, 6 ms attack), melody one octave above the score plus a soft octave
  below, 76 bpm; loudspeaker: band-pass 180 Hz-6.5 kHz, horn peaks +4 dB at 1.1 kHz and +2 dB at 2.6 kHz, tanh saturation; 4 poles at
  0 / 0.35 / 0.9 / 1.6 s, 0 / -4.5 / -8.5 / -12.5 dB, low-passed 6.5 / 4.8 / 3.4 / 2.5 kHz, panned -0.25 / +0.55 / -0.65 / +0.2; slapback
  2.7 s, -19 dB, 1.8 kHz, from the right.

### Melody source

「夕やけこやけ」, music 草川信 (Kusakawa Shin, d. 1948), 1923: public domain (RESEARCH R1b). Lyrics (中村雨紅, d. 1972) are protected and
not used. Notes transcribed from the melody track of the free "basic arrangement" MIDI on
https://www.mu-tech.org/Traditional/colors_of_the_sunset.html (read with an own parser; only pitches and durations are taken),
cross-checked against the note set given for the song in https://www.asahi-net.or.jp/~hb9t-ktd/music/Japan/Studio/Score/more_notes.html
(ド レ ミ ソ ラ ド' レ', C major, 8 bars). The note list is `YUYAKE` in `synth.py` (C major, 4/4, 8 bars of eighths; bar 5 starts with a
dotted eighth + sixteenth as in that file; the index says "smallest value: eighth", so that one figure may be written as two eighths
elsewhere).

## Which raw file and which seconds

Seconds are positions in the raw file (after decoding; the collage picks sections with a seeded generator, the build prints them).
"x1.03" = playback pitch of that layer.

| Asset | Raw file (`raw/`) | Usable regions given to the collage | Sections actually used (s) |
|---|---|---|---|
| `Town_Cicada_Aburazemi_Bed.wav` 48 s 2 ch | `aburazemi_inaturalist_1804904.mp3` (Timur Kalininsky, CC BY 4.0) | 0.3-23.2, high-pass 250 Hz | 6 layers, x0.977-1.035; e.g. layer 0: 2.0-8.9, 2.0-10.2, 8.9-17.5, 7.2-16.9, 3.0-8.9, 4.9-11.8, 18.9-22.2 (all layers: build log) |
| `Town_Cicada_Aburazemi_Hotspot.wav` 32 s 1 ch | same | 0.3-23.2, high-pass 250 Hz | layer 0 (x1.018): 12.9-20.3, 3.0-10.2, 11.8-20.3, 11.8-21.3; layer 1 (x0.984, -2.6 dB): 7.2-17.6, 13.7-21.8, 7.2-15.5, 1.0-5.5 |
| `Town_Cicada_Minminzemi_Bed.wav` 52 s 2 ch | `minminzemi_commons_20726207.ogg` (Σ64, CC BY 3.0) | 16.0-85.5 (skips the quiet build-up), high-pass 300 Hz | 6 layers, x0.975-1.015, sections between 16.7 and 85.1 |
| `Town_Cicada_Minminzemi_Hotspot.wav` 30 s 1 ch | `minminzemi_commons_294285.ogg` (Fg2, public domain) | 0.2-32.3, high-pass 300 Hz | 10.3-20.3, 2.4-11.7, 4.8-15.5 |
| `Town_Cicada_Tsukutsukuboshi_Bed.wav` 56 s 2 ch | `tsukutsukuboshi_inaturalist_1205611.mp3` (Timur Kalininsky, CC BY 4.0) | 2.5-28.5 and 38.5-66.5 (skips the gap between songs), high-pass 300 Hz | 5 layers, x0.980-1.013 |
| `Town_Cicada_Higurashi_Bed.wav` 56 s 2 ch | `higurashi_inaturalist_2077609.m4a` (Yoshihiro Tokue, CC BY 4.0) | 0.5-69.8, high-pass 400 Hz | 5 layers, x0.999-1.020 |
| `Town_Cicada_Higurashi_Hotspot.wav` 36 s 1 ch | `higurashi_commons_16466424.ogg` (Σ64, CC BY 4.0) | 25.0-69.0 and 73.0-85.0, high-pass 1.5 kHz (removes the strong rumble; the call starts at about 2.1 kHz) | 44.3-52.9, 75.3-83.7, 56.4-65.7, 45.7-55.4 |
| `Town_Cicada_Niiniizemi_Bed.wav` 44 s 2 ch | `niiniizemi_inaturalist_1544629.wav` (WATANABE Hitoshi 渡辺仁, CC BY 4.0) and `niiniizemi_inaturalist_1544900.m4a` (IMORI MIHO, CC BY 4.0) | 1544629: 1.6-15.4 (skips the level jumps at about 1 s and 16 s); 1544900: 2.0-29.0 and 31.5-47.0; high-pass 2.5 kHz | 3 layers each |
| `Town_Bell.wav` 142 s 1 ch | `bell_freesound_397352.ogg` (Vurca, CC0) | the strike from its onset (0.332 s) to the end (29.5 s), high-pass 45 Hz | the whole strike, 9 times, tail extended |
| `Town_Chime.wav` 30 s 2 ch | none (own synthesis) | - | - |

### Section choice

I cannot listen. Regions were chosen from per-2 s band shares of each take (energy below 250 Hz = wind / traffic / handling, 250 Hz-2 kHz
= speech and engines, 2-12 kHz = cicadas), peak frequency, level, and the sourcer's spectrogram notes (`Design/TownAudio/SOURCING.md`):
the regions avoid stretches where the speech band rises, where the level jumps (edits) or where the take is between songs. The
high-pass filters remove whatever low-frequency traffic or wind remains. Speech-free is therefore inferred from the spectra, not heard.

Not used: the mixed choruses (`chorus_*`; species unknown, they would blur the per-species curves), the weak / distant / low-rate
takes (see SOURCING.md), the other bells. The Commons files still pending in SOURCING.md (Σ64 niiniizemi, tsukutsukuboshi v01-v03,
ISAKA Yoji aburazemi) could not be fetched on 2026-12-13 (HTTP 429 again); when they arrive they are candidates to replace the
niiniizemi bed (the current takes are from June, quiet and partly hissy) and to give the aburazemi bed a second individual.

## Checks

- `check.py`: TOTAL 0 FAIL on 2026-12-13. Loops: the wrap's level step, octave-band spectral difference, sample jump and slope break
  are compared with the same measures at 40 interior points of the same file (continuous by definition); all wraps are inside the
  interior 95th percentile. DC < -140 dBFS. True peak: beds -6.1 to -12.8 dBTP, hotspots -7.4 to -8.5, bell and chime -1.5.
- `Tools/audio_check.py assets`: written for the FtfAudio set. Here it finds no category ("category unknown"), so only the generic
  A-ASSET lines run and are meaningful: sample rate 48 kHz, true peak <= -1 dBTP, no clip runs, stereo correlation <= 0.98 (all PASS,
  36/36). Its loop, length, loudness-window and footstep checks are S§ rules of the phase B clips and do not apply.
