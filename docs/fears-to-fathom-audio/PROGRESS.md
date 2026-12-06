# Phase A progress (audio research)

Tracker for the audio research. One row per task from the brief. Status: TODO / RUNNING / DONE / BLOCKED.

| # | Task | Model | Status | Output |
|---|---|---|---|---|
| T0 | Research plan | FABLE | DONE | `research_plan.md` |
| T1 | Public links: collect and skim | HAIKU | DONE | `evidence/public/links.csv`, `blocked.md` |
| T2 | Public claims and developer statements | SONNET | DONE | `evidence/public/claims.md`, `dev_statements.md` |
| T3 | Credibility of public claims | OPUS | DONE | `evidence/public/credibility.md`, `findings_public.md` |
| T4 | Stack, settings, clip extraction script | SONNET | DONE | `evidence/files/audio_settings.md`, `tools/files/extract_clips.py` |
| T5 | Clip catalogue | HAIKU | DONE | `evidence/files/clips.csv` |
| T6 | AudioSources and listeners per scene, verification | SONNET | DONE | `evidence/files/sources.csv`, `listeners.csv`, `scenes.md`, `verification.md` |
| T7 | Shared measurement library + self-tests | OPUS | DONE | `tools/audiometrics.py`, `tools/test_audiometrics.py` |
| T8 | Per-clip measurements | SONNET | DONE | `evidence/files/clip_measurements.csv`, `clip_as_built.csv`, `clip_contexts.csv` |
| T9 | Interpretation of the files | OPUS | DONE | `evidence/files/findings_assets.md` (text in the T9 hand-back: the subagent file write was blocked by the harness, the orchestrator saves it), `tools/files/source_geometry.py`, `tools/files/assets_interpret.py` |
| T10 | Code pre-filter | HAIKU | DONE | `evidence/code/code_index.csv`, `evidence/code/audio_code_index.md`, `tools/code/prefilter.sh` |
| T11 | Microphone system | OPUS | DONE | `evidence/code/mic_system.md`, `tools/code/dump_mic_fields.py` |
| T12 | Footstep, ambience, scare, voice, music logic | OPUS | DONE | `evidence/code/scripts_analysis.md`, `findings_code.md`, `tools/code/dump_script_fields.py`, `dump_surfaces.py`, `step_timing.py` |
| T13 | Source and fetch recordings | SONNET | DONE | `evidence/recordings/sources.md`, `tools/recordings/fetch.sh` (fetch started 2026-12-05; see sources.md for status) |
| T14 | Recording script for the human | SONNET | DONE | `tools/human/record_ep1.md`, `record_ep1.ps1`, HUMAN_TODO H9 row (final text in drafts until copied) |
| T15 | Log recordings | HAIKU | DONE | `evidence/recordings/recordings_log.csv` |
| T16 | Segment recordings, match clips | SONNET | DONE | `evidence/recordings/segments.csv`, `events.csv`, `tools/recordings/cut_segments.py`, `match_clips.py`, `make_events.py` (notes in `segmentation_notes.md` via the orchestrator) |
| T17 | Measure recordings | OPUS | DONE | `evidence/recordings/measurements.csv`, `scares.csv`, `footsteps.csv`, `ep1_file_check.csv`, `reuse.csv`, `ltas_by_location.csv`, `tools/recordings/measure_*.py`; `findings_recordings.md` drafted (scratchpad, to be copied in by the orchestrator) |
| T18 | Per-episode comparison | OPUS | DONE | `evidence/recordings/episode_comparison.md` (drafted in the scratchpad, to be copied in by the orchestrator), `episode_comparison.csv`, `episode_bed_reuse.csv`, `episode_ui_reuse.csv`, `tools/recordings/compare_episodes.py`, `compare_bed_reuse.py`, `compare_ui_reuse.py` |
| T19 | Figures | SONNET | DONE (part 1 file figures 01-09, part 2 recording figures 10-17) | `figures/fig_NN_*.png`, `evidence/analysis/fig_NN_*.py` |
| T20 | Recreation spec and Phase B targets | OPUS | DONE | `evidence/analysis/recreation_spec.md` (draft in scratchpad `drafts/docs/fears-to-fathom-audio/evidence/analysis/recreation_spec.md`, to be copied in by the orchestrator) |
| T21 | Free-sound candidates with license check | HAIKU | DONE (candidates only, no downloads; gaps N03/N19/N21 and unverified licences marked in the CSV) | `evidence/analysis/free_sound_candidates.csv` |
| T22 | Cross-check and draft v1 | FABLE | DONE (X-01..X-48 resolved and applied in the evidence files; L-01 step target corrected in the spec; draft v1 not yet reviewed) | evidence fixes in place (uncommitted); `evidence/recordings/match_tables/`; drafts in the scratchpad `drafts/docs/fears-to-fathom-audio/`: `README.md` (draft v1) and `evidence/analysis/crosscheck_resolution.md`, to be copied in by the orchestrator |
| T23 | Reviewer A (evidence) | OPUS | DONE (87 claims traced; 33 issues: 0 critical, 8 major, 25 minor) | `report/review_A.md` |
| T24 | Reviewer A helper (existence, rule-5 file check) | HAIKU | DONE (0 broken paths or pointers, 0 rule-5 hits; 1 note on LFS, rebutted in A§17.2) | `report/review_A_existence.md` |
| T25 | Reviewer B (technical, recreation) | OPUS | DONE (23 issues: 0 critical, 9 major, 14 minor) | `report/review_B.md` |
| T26 | Answer reviews, final report, sign-off | FABLE | DONE 2026-12-06: 56 issues answered (54 fixed, 2 partly, 0 open), all 17 major fixed; B-01 reverses L-01 (steps R_E − 4.4); all 8 sign-off criteria met; **report signed off**. Fixes not re-read by the reviewers. Uncommitted | `README.md` (v2, A§17), `evidence/analysis/recreation_spec.md`, fixes in `evidence/recordings/` (R, RX, `sources.md`, `segmentation_notes.md`), `evidence/files/findings_files.md`, `crosscheck_resolution.md`, fig 5 and fig 10 (script + PNG), `figures_index.csv`; drafts for the orchestrator to copy in: `changelog.md`, `report/draft_v1_reviewed.md` (scratchpad `drafts/docs/fears-to-fathom-audio/`) |
