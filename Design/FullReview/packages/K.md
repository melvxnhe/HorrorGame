# Package K: Sounds, licences, credits

Findings: 14-1 / 11-1 (texts and files), 11-8, 11-9 / 14-13, 11-17, the clips for 11-4, 11-5 and 11-16, 11-14 (option a, the clips only: phone_raise, phone_lower, phone_tap).

**Owns:** `CREDITS.md`, `Tools/check_credits.py` (new), `Tools/verify_all.sh`, `Assets/Game/Resources/Credits/credits.txt` (new), `Assets/Game/UI/Fonts/OFL.txt`, `Assets/Game/Resources/Audio/Interaction/` (new), `Assets/Game/Audio/Cafe/` (new), `Assets/Iwatsuki/Audio/Town/town_crickets_night.wav` (new), `Assets/Iwatsuki/Editor/IwTownAudioImportRules.cs` and the
`.wav.meta` files it governs, `Tools/audio_synth/`, `Tools/audio_levels.py` + `.json` (new).

**Seams and notes**

- Your worktree has the real audio files. Python with numpy, scipy, soundfile, pyloudnorm: `/home/user/ftf_audio_work/venv/bin/python`.
- Clips to make by own synthesis (deterministic, in the style of ftf_synth.py; no ElevenLabs, nothing downloaded): `Assets/Game/Resources/Audio/Interaction/` hinge_open, hinge_close, locked_rattle, slide_open, slide_close, auto_open, auto_close, drawer_open, drawer_close, light_switch, pick_up,
  put_back, phone_raise, phone_lower, phone_tap (.wav, mono, 48 kHz); `Assets/Game/Audio/Cafe/` cafe_fridge, cafe_air (mono seamless loops, 20 s or more); town_crickets_night (stereo seamless loop, 40 s or more, エンマコオロギ-like, quiet and even, no single loud calls). They have to sound like wood,
  metal, rollers, cloth, not like beeps: analyse spectrum, envelope and noise content against the existing foley clips and iterate at least three times. Levels: see findings 11-4, 11-5, 11-16.
- Package G plays the interaction clips, E the café and cricket loops; keep the names.
- credits.txt is what the player reads: English, plain text, blocks for Sounds, Fonts, Textures and models, Photos and data, Tools; every CC BY entry with author, title, source, licence version and "edited" where true. No names of people of this project.
- check_credits.py: every shipped external or generated asset folder has a CREDITS row, every CC BY row appears in credits.txt, every font has its licence text. Part of verify_all.sh.

DECISIONS numbers: see the FR table head for block K.
