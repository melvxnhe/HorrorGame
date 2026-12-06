# Phase A research plan: audio and sound design of Fears to Fathom

Lead: FABLE. Written 2026-12-05. Status of each task: `PROGRESS.md`.
Final report: `docs/fears-to-fathom-audio/README.md`, cited later as `A§n`. It follows the structure and evidence discipline of the visual report (`docs/fears-to-fathom-visuals/README.md`, "the report", `§n`). `docs/fears-to-fathom-visuals/` is not edited.

Paths below are relative to `docs/fears-to-fathom-audio/` unless they start with `/`. `WORK` = `/home/user/ftf_audio_work/` (local only, never in the repo).

## 1. Goal and research questions

Goal: explain what makes the games sound as they do, how Episode 1 builds it, and how to rebuild it in this Unity 6000.3.29f1 Built-in project with free sounds. Scope is audio only. Phase A produces a report and measurements; it adds nothing to `Assets/`.

Report sections keep the numbering of the brief, so `A§n` = brief section n. An unnumbered "The sound in 5 lines" box and "What this report rests on" lead-in come first (A§2 repeats the limits in full); "Conflicts between sources" sits unnumbered between A§16 and A§17, as in the visual report.

Evidence types: **F** files (Ep 1 build), **C** decompiled code (Ep 1), **R** recordings, **P** public sources. The first type listed is the one that can confirm; the others support.

| A§ | Section | Questions to answer | Evidence |
|---|---|---|---|
| box | The sound in 5 lines | The five statements a sound designer needs first | all |
| 1 | Executive summary (max 10 points) | Signature, how Ep 1 builds it, what it is not, biggest limits | all |
| 2 | What the report rests on | Which episodes have file truth; what was measured from where; what could not be done (no live capture, nobody listened: see section 6) | all |
| 3 | Tech stack | Unity audio engine or middleware? AudioManager settings (sample rate, speaker mode, DSP buffer, voice counts, spatializer plugin)? Compression formats, load types, sample rates per clip class? Any change in Ep 2+? | F, P |
| 4 | Mixer / signal flow | With zero AudioMixer and zero filter components: how is volume routed (AudioListener.volume, per-source volume, settings menu)? 2D vs 3D share, rolloff curves, min/max distance, doppler, priority, spread, reverbZoneMix, bypass flags? Which listener is active per camera state? Is anything faded, ducked or paused by code? | F, C |
| 5 | Asset stats | Count, total duration, bytes per category (ambience, foley, footsteps, scare, voice, music, UI, phone/TV/radio); mono/stereo; loop flags; length histogram; per-clip level and spectrum | F |
| 6 | Ambience per location | Which beds play in which scene/room/time, at what volume, 2D or 3D, looping how (seamless?); layering count; how they change (trigger, fade time); level and spectral balance of each bed; silence share | F, C, R |
| 7 | Foley / footsteps | Number of unique step samples per surface; selection rule; pitch and volume randomisation; step interval vs speed and vs head bob (§8.1: 1.38 Hz); surface detection; door, switch, pickup and prop sounds and their trigger code | C, F, R |
| 8 | Scare audio and timing | Inventory of stingers/scare clips; trigger logic and delays; level jump over the bed; rise time; silence or drop before a scare; how long the tail lasts; how scarce scares are per minute | C, F, R |
| 9 | Voice / narration incl. processing | What voice content exists (narration, NPC, phone, TV); recorded or synthetic (public statements); processing baked into clips (band-limiting, distortion, reverb, noise floor); playback path; subtitle sync method | F, C, P, R |
| 10 | Music | How much music there is; where it plays (menu, credits, in-world radio/TV, score); loop/fade behaviour; level against ambience; licensing statements by the developer | F, C, P, R |
| 11 | Microphone mechanic | How `micInput.cs` works: device selection, sample rate, buffer, loudness measure (RMS/peak window), thresholds, smoothing, what the level drives, UI feedback, fallback without a mic, settings; first episode that has it per public sources | C, P |
| 12 | Loudness / mix with graphs | Integrated, short-term, LRA, true peak per scene; clip levels x source volumes = the mix as built; spectral balance; dynamics; stereo width; loudness-over-time graphs | R, F |
| 13 | Per-episode comparison | Per episode 1-6: stack hints, ambience character, scare-to-bed ratio, LRA, voice amount, music amount, mic mechanic, binaural/3D claims | R, P |
| 14 | Recreation guide for THIS project | Concrete Unity 6 setup: AudioManager settings, source presets, mixer layout (if any, with reason), footstep system values, ambience layering, scare timing, voice chain, mic input; sourcing rules (Freesound with per-file license check, CC0, self-recorded; ElevenLabs later for narration/NPC/stingers/one-offs); what not to add | all |
| 15 | Acceptance targets for Phase B | Measurable numbers with tolerances (LUFS, LRA, scare-to-bed LU, step interval, pitch range, band balance) and a separate list of what is judged by ear by the human | R, F, C |
| 16 | Sources, files, tools | As §12: game files, tools, recording sources, public sources, could-not-read list, evidence map | all |
| 17 | Review log | Every reviewer issue with its resolution | reviews |

## 2. Evidence folder, file names, keys

### 2.1 What is committed and what stays local

Rule 5 (nothing taken from Fears to Fathom) decides it.

| Stays in `WORK` (never committed) | Why |
|---|---|
| `game/` (build, unpacked) | game files |
| `decompiled/` (693 .cs) | game code |
| `clips/` (decoded WAV per clip), `fsb/` | game audio |
| `recordings/` (longplay audio/video, cut segments, human recordings) | third-party recordings containing game audio |
| `public_raw/` (saved pages) | copyrighted pages; only links, dates and short quotes are committed |

Committed: catalogues, measurements, graphs, notes, our own scripts, and code snippets of at most 15 lines each where the exact text carries a finding (otherwise paraphrase with file and line). No dialogue or subtitle text is transcribed; voice lines are identified by clip name and duration only. Spectrogram and loudness figures are our measurements and may be committed.
Check before every commit: `git ls-files docs/fears-to-fathom-audio | grep -Ei '\.(wav|ogg|mp3|m4a|opus|flac|fsb|resource|assets|cs|mp4|mkv|webm)$'` prints nothing.

### 2.2 Files each task writes

```
research_plan.md, PROGRESS.md, README.md (final report)
evidence/public/
  links.csv              id,url,title,type(first-party|press|community|video|wiki),episode,date_read,http_status,readable(y/n/partial),audio_relevance(0-3),note
  blocked.md             sites that could not be read, with date and symptom
  claims.md              one row per claim: claim_id, text, link ids, topic (A§), speaker
  dev_statements.md      first-party statements only, with link, date and a short quote
  credibility.md         verdict per claim (T3)
  findings_public.md     summary, sections P§1.. (key P)
evidence/files/
  audio_settings.md      AudioManager fields, build facts, middleware check
  clips.csv              path_id,name,container,channels,sample_rate_hz,bits,length_s,samples,compression_format,load_type,preload,load_in_background,is_3d_legacy,stream_bytes,category,surface_or_location,referenced_by_n,note
  clip_measurements.csv  path_id,name,peak_dbfs,true_peak_dbtp,rms_dbfs,lufs_i_or_blank,lufs_m_max,crest_db,band_db x7,centroid_hz,rolloff85_hz,hf_cutoff_hz,stereo_corr,loop_seam_db,tail_t20_s,noise_floor_dbfs
  sources.csv            scene,object_path,path_id,clip_name,enabled,play_on_awake,loop,volume,pitch,spatial_blend,priority,mute,min_distance,max_distance,rolloff_mode,custom_curve(y/n),doppler,spread,reverb_zone_mix,bypass_effects,bypass_listener_effects,bypass_reverb_zones,output_mixer_group
  listeners.csv          scene,object_path,enabled,camera_state
  scenes.md              scene list with build index and what plays in each
  verification.md        counts re-derived independently, 20 random rows checked by hand
  findings_assets.md     summary, sections F§1.. (key F)
evidence/code/
  code_index.csv         file,class,lines,audio_apis_used,topic guess(mic|footstep|ambience|scare|voice|music|ui|settings|other),refs
  mic_system.md          key M
  scripts_analysis.md    footstep, ambience, scare, voice, music, volume/settings logic
  findings_code.md       summary, sections K§1.. (key K)
evidence/recordings/
  sources.md             per recording: id, episode, url, uploader, date, duration, commentary(y/n), container/codec/bitrate/sample rate, why chosen or rejected
  recordings_log.csv     rec_id,episode,local_file,sha256,duration_s,codec,bitrate_kbps,sample_rate_hz,channels,lufs_i,downloaded_utc
  segments.csv           seg_id,rec_id,t_start,t_end,scene_or_location,state(walk|idle|seated|menu|dialogue|scare|cutscene),how_identified(frame|clip-match|both),note
  events.csv             event_id,rec_id,t_s,type(step|scare|door|voice|music|ui|other),matched_clip,match_score,pitch_ratio,gain_db
  measurements.csv       seg_id,lufs_i,lufs_s_max,lufs_s_p10,lufs_s_p50,lufs_s_p95,lra_lu,true_peak_dbtp,crest_db,band_db x7,centroid_hz,stereo_corr,silence_share
  scares.csv             event_id,episode,bed_lufs_s,peak_lufs_m,ratio_lu,rise_ms,pre_dip_lu,tail_s
  footsteps.csv          seg_id,n_steps,interval_mean_s,interval_sd_s,unique_clips_matched,pitch_min,pitch_max,gain_sd_db
  findings_recordings.md summary, sections R§1.. (key R)
  episode_comparison.md  key RX
  match_tables/          per-recording clip-match tables (times, scores, clip names; no audio), added in T22
  human/                 results sent back by the human (measurements only; key H)
evidence/analysis/       scripts that produce the tables and figures; fig_NN_<slug>.py writes figures/fig_NN_<slug>.png
  crosscheck.md          file vs code vs recording vs public, per claim (key X)
  recreation_spec.md     values for A§14 and A§15 with the evidence key for each (key S)
  free_sound_candidates.csv  need,candidate_url,title,author,license,license_checked_utc,duration_s,note
tools/
  audiometrics.py        the one shared measurement library (section 4) + test_audiometrics.py
  files/                 extract_clips.py, catalogue_clips.py, catalogue_sources.py
  code/                  prefilter.sh
  recordings/            fetch.sh, cut_segments.py, match_clips.py
  human/record_ep1.md + record_ep1.ps1   recording script for the human
report/                  draft_v1.md, review_A.md, review_A_existence.md, review_B.md, draft_v1_reviewed.md
figures/                 fig_NN_<slug>.png (numbers assigned in T19; one generating script each)
```

### 2.3 Evidence keys (used in the report as e.g. `(K§3)`)

| Key | File |
|---|---|
| F | `evidence/files/findings_assets.md` (+ `audio_settings.md`, `scenes.md`, `verification.md`, the CSVs) |
| K | `evidence/code/findings_code.md` (K§1-K§9, the summary) |
| KS | `evidence/code/scripts_analysis.md` (KS§1-KS§11, the detail; added in T22 so that one token never points to two files, X-04) |
| M | `evidence/code/mic_system.md` |
| R | `evidence/recordings/findings_recordings.md` (+ `measurements.csv`, `scares.csv`, `footsteps.csv`) |
| RX | `evidence/recordings/episode_comparison.md` |
| H | `evidence/recordings/human/` (only if the human recorded) |
| P | `evidence/public/findings_public.md` (+ `credibility.md`, `claims.md`, `dev_statements.md`) |
| S | `evidence/analysis/recreation_spec.md` |
| X | `evidence/analysis/crosscheck.md` |

## 3. Tasks

Every task: read this plan and `CLAUDE.md` first; write only the listed outputs; set the row in `PROGRESS.md` to RUNNING/DONE/BLOCKED; end the output file with "Not done / open" if anything is missing. No task commits; the orchestrator commits. Python: `WORK/venv`. ilspycmd needs `DOTNET_ROLL_FORWARD=Major`. Python on game files or downloads runs with `-I`, scripts kept outside the data folders.

| ID | Model | Task | Inputs | Outputs | Depends on |
|---|---|---|---|---|---|
| T0 | FABLE | This plan | brief | `research_plan.md`, `PROGRESS.md` rows | - |
| T1 | HAIKU | Collect and skim public links: Steam store/news/discussions for the six apps (1671340, 1763050, 2120900, 2506160, 2961530, 4121170), itch pages and devlog, archive.org, press, wikis, credits pages, composer/voice-actor pages, soundtrack listings. Search terms: sound, audio, music, microphone, voice, footsteps, binaural, FMOD, Wwise, credits. Record blocked sites; do not circumvent | visual report §12.4 as seed | `evidence/public/links.csv`, `blocked.md` | T0 |
| T2 | SONNET | Extract claims and developer statements from the readable links; note mic-mechanic history per episode, audio credits, tool mentions, patch notes about audio; check for free demos of Ep 2-6 | T1 | `claims.md`, `dev_statements.md`, draft `findings_public.md` | T1 |
| T3 | OPUS | Credibility verdict per claim (section 5 rules); finish `findings_public.md` | T2, later F/K for cross-reference | `credibility.md`, `findings_public.md` | T2 |
| T4 | SONNET | Stack and settings: AudioManager dump, middleware and plugin check (DLL list, `globalgamemanagers`), build facts; extraction script that decodes all 91 clips to `WORK/clips/` and reports failures | `WORK/game/ep1` | `audio_settings.md`, `tools/files/extract_clips.py` | T0 |
| T5 | HAIKU | Run the cataloguer; fill `clips.csv`; assign `category` and `surface_or_location` from names (mark guesses `?`; unclear ones go to T6) | T4 | `clips.csv` | T4 |
| T6 | SONNET | Catalogue all 85 AudioSources and 10 listeners per scene with full object path and every field; resolve clip references (also clips referenced only from MonoBehaviour fields: arrays of AudioClip on scripts, by script name); verify T5 (recount, 20 random rows, fix categories) | T4, T5 | `sources.csv`, `listeners.csv`, `scenes.md`, `verification.md`, `tools/files/catalogue_sources.py` | T5 |
| T7 | OPUS | Shared measurement library per section 4, with self-tests on synthetic signals (1 kHz sine at -23 LUFS, pink noise, synthetic decay with known T60, click train with known pitch/gain steps) | - | `tools/audiometrics.py`, `tools/test_audiometrics.py` | T0 |
| T8 | SONNET | Measure every decoded clip with the library | T4, T7 | `clip_measurements.csv` | T4, T7 |
| T9 | OPUS | Interpret the files: signal flow without a mixer, 2D/3D design, the mix as built (clip level + 20 log10(volume)), baked processing in voice and scare clips, loop quality, asset stats | T5, T6, T8 | `findings_assets.md` | T6, T8 |
| T10 | HAIKU | Pre-filter the decompiled code: every file touching AudioSource, AudioClip, AudioListener, PlayOneShot, PlayClipAtPoint, Microphone, GetSpectrumData, GetOutputData, `.volume`, `.pitch`, with topic guess | `WORK/decompiled` | `code_index.csv`, `tools/code/prefilter.sh` | T0 |
| T11 | OPUS | Microphone system (`micInput.cs` and all callers): full mechanism with constants | T10 | `mic_system.md` | T10 |
| T12 | OPUS | Footstep, ambience, scare/stinger, voice/subtitle, music, volume-settings logic: constants, timings, random ranges, coroutine delays; link each script to its `sources.csv` rows | T10, T6 | `scripts_analysis.md`, `findings_code.md` | T10, T6 |
| T13 | SONNET | Source recordings: no-commentary longplays per episode, archive.org first, then other hosts that allow download without circumvention; prefer original uploads with the highest audio bitrate; at least one per episode, two for Ep 1; record rejects and why. Fetch audio (+ low-res video for scene identification) to `WORK/recordings/` | T1 list of videos | `sources.md`, `tools/recordings/fetch.sh` | T0 |
| T14 | SONNET | Recording script for the human (Windows, Ep 1 itch build, WASAPI loopback at 48 kHz/24 bit, system and game volume 100 %, enhancements off, fixed route: menu, each room idle 30 s, walk on each surface 30 s, each scare, mic on/off). Results come back as WAV to the human's disk and are measured there or uploaded outside the repo. Add the entry to `HUMAN_TODO.md` | T11, T12 for the route | `tools/human/record_ep1.md`, `record_ep1.ps1`, `HUMAN_TODO.md` entry | T12 (draft possible earlier) |
| T15 | HAIKU | Log every fetched file (ffprobe, sha256, integrated loudness); flag commentary, music overlays, mono, sample rate < 44.1 kHz, audio bitrate < 96 kbps | T13 | `recordings_log.csv` | T13 |
| T16 | SONNET | Segment the recordings: scene/location/state from video frames; for Ep 1 also locate known clips in the recording by matched filtering against `WORK/clips/` (no one can listen, see section 6) | T13, T15, T4, T7 | `segments.csv`, `events.csv`, `tools/recordings/cut_segments.py`, `match_clips.py` | T15, T7 |
| T17 | OPUS | Measure: loudness per segment, scare-to-bed, tails, footsteps, spectra, stereo; Ep 1 first, then Ep 2-6 | T16, T7 | `measurements.csv`, `scares.csv`, `footsteps.csv`, `findings_recordings.md` | T16 |
| T18 | OPUS | Per-episode comparison from recordings and public sources | T17, T3 | `episode_comparison.md` | T17, T3 |
| T19 | SONNET | Figures: loudness over time per episode, scare close-ups, LTAS per location, spectrograms of typical beds/steps/scares, clip-length and level histograms, footstep interval/pitch plots, signal-flow diagram, AudioSource volume/distance scatter. One script per figure | T8, T9, T17, T18 | `figures/fig_NN_*.png`, `evidence/analysis/fig_NN_*.py` | T17 (file figures after T9) |
| T20 | OPUS | Recreation spec for this project (Unity 6 Built-in audio; where it lives next to `Assets/FtfLook/`, respecting rule 8) and Phase B acceptance targets with tolerances and a by-ear list | F, K, M, R | `recreation_spec.md` | T9, T11, T12, T17 |
| T21 | HAIKU | Free-sound candidates for each need in T20 (Freesound and other CC0 sources): license read per file and dated; CC0 preferred, CC-BY allowed with credit, no NC/ND/sampling+ | T20 need list | `free_sound_candidates.csv` | T20 |
| T22 | FABLE | Cross-check all evidence, resolve conflicts, write draft v1 | all above | `evidence/analysis/crosscheck.md`, `report/draft_v1.md` | T3, T9, T11, T12, T17-T21 |
| T23 | OPUS (fresh) | Reviewer A: evidence and accuracy. Sample at least 60 claims back to the evidence files; check every label | draft + evidence only | `report/review_A.md` | T22 |
| T24 | HAIKU | Reviewer A helper: every referenced file, figure, section pointer, CSV column and link exists; rule-5 file check from 2.1 | draft + folder | `report/review_A_existence.md` | T22 |
| T25 | OPUS (fresh) | Reviewer B: technical and recreation. Can A§14 be built in this project as written? Are the measurement methods sound? Are A§15 targets measurable with `tools/audiometrics.py`? | draft + evidence only | `report/review_B.md` | T22 |
| T26 | FABLE | Answer every issue in A§17, fix the report, regenerate affected figures, final `README.md`, sign-off | T23-T25 | `README.md`, `report/draft_v1_reviewed.md` | T23-T25 |

Parallel waves: **W1** T1, T4, T7, T10, T13 · **W2** T2, T5, T11, T15 · **W3** T3, T6, T8, T12, T16 · **W4** T9, T14, T17 · **W5** T18, T19, T20 · **W6** T21, T22 · **W7** T23, T24, T25 · **W8** T26.
Escalation: SONNET fails twice → OPUS with the error log; HAIKU needs judgment → SONNET. A task blocked for a reason only the human can remove writes one entry in `HUMAN_TODO.md` and reports BLOCKED; the rest continues.

## 4. Measurement methods (one implementation: `tools/audiometrics.py`)

All audio is converted to 48 kHz float WAV first (`ffmpeg -ar 48000`, soxr resampler, no gain change). Every CSV row names the script version.

**Loudness.** ITU-R BS.1770-4 K-weighting and gating, EBU R128 / Tech 3341-3342 terms.
- Integrated (LUFS-I): pyloudnorm, gated (absolute -70 LUFS, relative -10 LU). Cross-check against `ffmpeg -af ebur128=peak=true`; a difference above 0.3 LU is investigated before the number is used.
- Momentary (400 ms) and short-term (3 s) series at 100 ms hop; reported as max, p10, p50, p95.
- LRA per EBU Tech 3342 (short-term distribution, gate -20 LU relative, 10th to 95th percentile).
- True peak (dBTP) with 4x oversampling; sample peak also given.
- Clips shorter than 3 s: no LUFS-I. Report sample peak, RMS dBFS, K-weighted ungated level, and max momentary if at least 400 ms long.
- The mix as built (Ep 1 files): level at the listener = clip level + 20 log10(source volume) + rolloff attenuation at the stated distance + 20 log10(AudioListener.volume if set by code). This is file-confirmed; recordings only check it.
- Absolute levels from public recordings are not reported as game levels (unknown uploader gain, platform normalisation near -14 LUFS). From those, only differences in LU/dB are used. Absolute levels come from the files (clip x volume) and from a human loopback recording (key H) if one exists.

**Scare-to-bed ratio** (per scare event, in LU):
- t0 = onset of the scare sound (clip match in Ep 1; envelope onset plus video frame in Ep 2-6).
- Bed = median short-term loudness in [t0 - 30 s, t0 - 2 s], excluding windows that contain another logged event.
- Peak = maximum momentary loudness in [t0, t0 + 3 s].
- `ratio_lu` = Peak - Bed. Also: `rise_ms` (10 % to 90 % of the event's peak envelope, 5 ms RMS), `pre_dip_lu` (minimum momentary in [t0 - 5 s, t0] minus Bed; negative = the mix drops before the scare), `tail_s` (time until short-term loudness is back within 3 LU of the Bed).
- Report median and range per episode, and the number of scares per 10 minutes.

**Reverb tail / decay.**
- Clips (Ep 1): Schroeder backward integration from the last onset to the end; T20 (fit -5 to -25 dB, times 3) and EDT; valid only if the tail is at least 35 dB above the clip's noise floor, else "not measurable". Broadband plus 500 Hz, 1 kHz, 2 kHz octave bands.
- Recordings: only isolated impulsive events (door, single step, object drop) followed by at least 1 s without another event; decay time from the peak to -30 dB or to 3 dB above the bed, whichever comes first, with the reached depth stated. Never extrapolated to RT60 without saying so.
- The files show no reverb zones and no filters in Ep 1, so the working hypothesis is "reverb is baked into the clips". Test: tail of the dry clip vs tail of the same event in the recording. Equal within 20 % → baked [C]; longer in the recording → open question, flagged.
- For Ep 2-6 a decay value is "CONFIRMED from recordings only".

**Footstep variation.**
- From code and files (confirms the mechanism): array sizes per surface, selection rule (random, no-repeat, sequential), pitch range, volume range, interval source (timer, distance, animation event, head-bob phase), surface detection, walk/sprint differences.
- From recordings (confirms the result): onset detection on walking segments (spectral flux; onsets closer than 250 ms are merged); interval mean and SD; step rate compared with the head-bob rate; each step matched to the extracted clips by normalised cross-correlation over a pitch grid of 0.80-1.20 in steps of 0.01, giving clip id, pitch ratio and gain. Match accepted at score ≥ 0.6, otherwise "unmatched". Unique clips, pitch range and gain SD are then compared with the code values.
- Ep 2-6: no clips to match. Report interval statistics and a clustering estimate of unique samples (MFCC distance), labelled [L] at best.

**Spectral balance.** Welch PSD at 48 kHz, 8192-point Hann, 50 % overlap. Bands (dB relative to total power): sub 20-60 Hz, bass 60-250, low-mid 250-500, mid 500-2k, upper-mid 2k-4k, presence 4k-8k, air 8k-16k. Also centroid, 85 % rolloff and `hf_cutoff_hz` (highest frequency within 40 dB of the 1 kHz level). Content above the codec's low-pass in a lossy recording is not interpreted; the cutoff is stated per recording.

**Other.** Crest factor (peak - RMS); stereo correlation and side/mid ratio; silence share (momentary more than 30 LU below the segment's integrated value); loop seam (level step and spectral difference between the last and first 50 ms of looping clips).

## 5. Credibility rules

| Label | Requirement |
|---|---|
| **[C]** CONFIRMED | Seen in the Ep 1 files or code, or measured with a script in this folder, or stated first-hand by the developer (linked, dated). Says which episode and build it holds for |
| **[C rec]** CONFIRMED from recordings only | The sound is measured in at least two segments (two recordings where available); the mechanism behind it is not known |
| **[L]** LIKELY | Strong indirect evidence: two independent sources, or one measurement plus a fitting mechanism in Ep 1 code |
| **[S]** SPECULATION | Everything else; kept out of A§14 values and A§15 targets unless marked as our own design choice |

- Every claim in the report carries a label and an evidence key. Numbers carry unit, n and source file.
- Ep 1 file/code findings are not extended to Ep 2-6. For those episodes a mechanism is at most [L].
- Public sources: first-party > credited staff > press quoting the developer > community > wikis. Fan wikis and video descriptions alone give [S]; with a matching measurement, [L].
- A number computed from one lossy recording gets its recording id next to it.
- **Conflict rule:** file > code > human loopback recording > public recording > developer statement about intent > other public sources. Where code and files disagree (serialized value overridden at runtime), the runtime path in code wins and both values are shown. Developer statements win only on facts files cannot show (tools used, who recorded, licensing). Every conflict gets a row in the report's "Conflicts between sources" table with the call made and why. Unresolved ones are listed as open.

## 6. Risks and fallbacks

| Risk | Effect | Fallback |
|---|---|---|
| **No agent can listen** (no audio device; models do not hear) | "By ear" judgments are impossible in Phase A | Everything is measured or read from code; A§2 says so; A§15 keeps a separate by-ear list for the human; never write "sounds like" as a finding |
| Live capture impossible (no Windows, GPU, audio device) | No clean reference recording | T14 human script (optional; the report must stand without it); file-derived mix as built |
| Sites blocked or bot-checked (SteamDB, PCGamingWiki, GitHub, Reddit, Fandom, YouTube earlier) | Fewer public sources and recordings | Record in `blocked.md`; no circumvention; archive.org copies; ask the human for specific pages via `HUMAN_TODO.md` |
| Longplays with commentary, webcam audio, added music | Measurements polluted | Reject, or use only segments without speech (flag per segment); say per episode how clean the source was |
| Lossy, re-encoded audio (AAC/Opus, low-pass, 44.1 kHz) | Spectrum above the cutoff and true peaks unreliable | Cutoff stated; true peak from recordings not used for targets; band data limited to below the cutoff |
| Platform or uploader normalisation, limiter in capture software | Absolute level and possibly dynamics wrong | Relative measures only; compare two recordings of the same episode; LRA difference above 2 LU between them → [L] and both shown |
| Player-dependent play (volume slider, route, mic on) | Segments not comparable | Segment by location and state; use medians; note settings visible in video |
| Clips referenced only by scripts, not by AudioSources | Wrong "what plays where" | T6 resolves MonoBehaviour references; T12 links scripts to clips |
| Clip matching fails in dense mixes | Footstep/scare stats thin | Lower-bound statements; use quiet segments; state n |
| Ep 2-6 files unavailable; later episodes may use other tech (mixer, middleware) | Stack unknown beyond Ep 1 | Public sources and free demos only; labelled [L]/[S]; A§14 is built on Ep 1 mechanisms plus cross-episode measurements |
| Rule 5 breach by accident (audio, code, dialogue text in the repo) | Legal/rule violation | Local-only folders, the file check in 2.1 (T24 runs it), snippet limit, no transcripts |
| Mic code depends on engine behaviour not visible in C# | Mechanism incomplete | Mark the engine-side part [L]; cite Unity 2018.4 documentation |
| Time or budget runs out | Thin Ep 2-6 coverage | Priority order: Ep 1 files and code → Ep 1 recordings → recreation spec → Ep 2-6 recordings → public sources depth |

## 7. Review and sign-off

1. T22 produces `report/draft_v1.md` and `crosscheck.md`. The draft is frozen as `report/draft_v1_reviewed.md` when reviews start.
2. **Reviewer A** (OPUS, fresh context, sees draft and evidence only): traces at least 60 claims to their evidence, checks every label against section 5, every number against its CSV, every cross-episode generalisation, and that figures match the text. Helper (HAIKU): existence of every file, figure, pointer and link, plus the rule-5 file check.
3. **Reviewer B** (OPUS, fresh context): measurement methods; whether A§14 can be implemented in this project as written (Unity 6000.3.29f1, Built-in, rule 8, free sounds only); whether each A§15 target is measurable with the committed tools; what is missing for a sound designer.
4. Issues are numbered A1.., B1.. with severity critical / major / minor. The Lead answers every one in A§17 with "Fixed: ...", "Rejected: reason" or "Open: reason". Nothing is deleted from the log.
5. **Sign-off criteria** (FABLE):
   - all critical and major issues fixed, or rejected with a reason the reviewer's evidence does not contradict;
   - every claim has a label and a key; no [S] inside A§14 values or A§15 targets;
   - all required sections present; summary at most 10 points; "5 lines" box present;
   - every figure has its script and regenerates;
   - `tools/test_audiometrics.py` passes;
   - the rule-5 file check prints nothing; `docs/fears-to-fathom-visuals/` unchanged (`git diff --stat`);
   - limits stated plainly in A§2 (no listening, no live capture, Ep 2-6 from recordings);
   - `PROGRESS.md` complete; open items listed at the end of A§17 for Phase B.
