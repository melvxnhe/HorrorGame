# Verification of the file catalogue (T6)

Script: `tools/files/verify_catalogue.py` (run with `python -I`; fresh UnityPy reads, independent of the cataloguing code paths).

## Recount (CONFIRMED)
Independent per-class recount over globalgamemanagers, level0-2, resources.assets, sharedassets0-2: AudioClip 91, AudioSource 85, AudioListener 10, AudioManager 1, AudioMixer 0, AudioReverbZone 0. Rows in `clips.csv` 91, `sources.csv` 85, `listeners.csv` 10: all equal. Per-file split is in `audio_settings.md`. The brief's counts (91/85/10/1/0/0) are confirmed.

## Spot check (seeded sample: 20 clips + 20 sources, random.seed(1))
- Clips: name, channels, sample rate and length in the CSV equal a fresh `o.read()` and the header of the decoded WAV: 20 of 20 OK.
- Sources: volume, loop, playOnAwake, minDistance, priority equal fresh `o.read()` attributes: 20 of 20 OK.
- Mismatches: 0.

## Other checks
- Extraction: 91 of 91 clips decoded, 0 failures, no multi-subsong clips, no name collisions (so no `__` suffixed file names), no byte-identical duplicates (all SHA-1 distinct).
- `clip_refs.csv`: AudioSource.m_audioClip references 35 (35 of 85 sources have a clip); MonoBehaviour fields 241 (of which 70 are the Easy Save registry `ES3ReferenceMgr`, not a play path). 87 of 91 clips are referenced by an AudioSource or a script field; the 4 `generic*` clips in `resources.assets` are not referenced from any scene or serialized field (LIKELY loaded by name with `Resources.Load` or unused; T10/T12 should grep the code).
- Categories in `clips.csv` are name-based guesses, all marked `?`; the `used_by` column gives the evidence for each. Items that deserve a second look by T6/T9: `eerie strings` (music vs scare, played on the Stare/Grandpa-walking-up sources), `eating`/`eating lasagna`/`burp` (voice-like body sounds, classed as voice?), `futureistic heartbeat` (played on the "Deathsound" source, classed music?), `dog bark long` (assigned to an object called "blind down" in Scene 1).
- Known weak point: `looks_looped` is a heuristic (sample jump at the seam vs local variation, plus similar edge RMS). It also says "yes" for one-shots with silent heads and tails (e.g. `bottle drop 1`), so use it only with the loop flag of the AudioSource that plays the clip. T8 (`loop_seam_db`) supersedes it.
