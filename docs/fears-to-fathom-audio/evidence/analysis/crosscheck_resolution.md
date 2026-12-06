# Cross-check resolution (T22, Lead, 2026-12-06)

One row per conflict of `crosscheck.md` (X-01..X-48), plus what the Lead found (L-01) and what stays open.
Paths are relative to `docs/fears-to-fathom-audio/`. F = `evidence/files/findings_files.md` (F§1-8) and `findings_assets.md` (F§9-16),
K = `evidence/code/findings_code.md`, KS = `evidence/code/scripts_analysis.md`, R = `evidence/recordings/findings_recordings.md`,
RX = `evidence/recordings/episode_comparison.md`, S = `evidence/analysis/recreation_spec.md`, P = `evidence/public/findings_public.md`.
The report's table "Conflicts between sources and the call made on each" (A§16.5) groups these rows as C1-C18.

| X-id | Call | Files changed |
|---|---|---|
| X-01, X-02 | Evening bed step in R-E1-a: up at about 115-116 s, down at about 232-234 s (gain tracking of the matched bed clip: 115.9 s / 233.5 s). The 69 s and 98 s marks are not bed steps | `evidence/analysis/fig_10_ep1_loudness.py`, `figures/fig_10_ep1_loudness.png`, `figures/figures_index.csv`, `evidence/recordings/events.csv`, `segmentation_notes.md`, R§1 |
| X-03 | Two names: "design-state file arithmetic" (F§11: +31.8 / +21.6 / +45.3 LU) and "as-played file arithmetic" (`scares.csv`: 26.7 / 15.6 / 36.5 LU) | F§11, R§1, RX§5 |
| X-04 | One pointer convention: `K§n` = `findings_code.md`, `KS§n` = `scripts_analysis.md` | F, K, KS, P, `credibility.md`, S, `scares.csv`, `tools/recordings/measure_scares.py`, `measure_ep1_check.py`, `research_plan.md` |
| X-05 | T16 per-class level offsets are superseded by the limiter and the mono-2D offset | `segmentation_notes.md` |
| X-06 | Mono-2D offset −2.95 dB is [C rec]; its cause (pan law) is [L] | R§1, S§3, S§11.3 (A-PAN) |
| X-07 | Ep 2: one Ep 1 carpet clip matched once (0.922 at 273.6 s) → [L] | R§4, R§5, RX§4, `match_tables/` |
| X-08 | Ep 4: carpet 01-04 [C rec] (8 hits); concrete once [L]; wood not matched (best 0.694) | R§4, R§5, RX§4 |
| X-09 | Ep 3: wood [C rec] (two runs); grass and concrete [L] (one run each). Ep 5: concrete [L] (3 steps) | R§4, R§5, RX§4, RX§13, S§5.3 |
| X-10, X-11, X-12 | Bed energy below 250 Hz: 86-88 % (INSOMNIA 86.4, darkScene 87.8); 82 % = mean of four looping beds; small jumpscare 87.5 % | F§12, RX§2, S§4.6, S§6.1, `fig_05_band_balance.py` + PNG, `figures_index.csv` |
| X-13 | 7 clips at exactly 0.0 dBFS (11 within 0.1 dB) | F§5 |
| X-14 | Bed volume: run-time 0.05 / 0.2 and 0.02 / 0.1 win; 0.058 kept as the serialized value | F§6, F§8, `scenes.md` |
| X-15 | Clip level range −48.6 … −2.7 LUFS, median −28.2 | F§5 |
| X-16 | Min distance 1.0 m on 70 of 85 sources (47 of the 3D ones) | F§6, S§3 |
| X-17 | Clip references: 87 = 53 + 13 + 18 + 3 (the "14" was a miscount of a 13-item list; the menu's 3 were left out) | F§8, F§14, `scenes.md` |
| X-18 | −41.7 reproduced as −41.6 LUFS (set energy over the 0.74 s cycle); −4.4 LU is the median K-level of single steps | S§0, S§5.5 |
| X-19 | Wood set spread: 10.6 LU (K-weighted level), 10.4 LU (momentary max) | F§11, S§5.5, S§11.3 |
| X-20, X-21 | Step intervals 0.725 / 0.599 s tagged [ours]; Ep 1 values listed next to them | S§5.1, S§11.3 (A-INT) |
| X-22, X-23 | No change (crouch interval stays an open item) | — |
| X-24 | Doppler 0 and priorities tagged [ours] in every preset | S§3 |
| X-25, X-26, X-46 | Basis tags of the located-event, pre-dip and LRA targets corrected ([ours] / [L] where the Ep 1 basis is an assumption) | S§6.1, S§11.3 (A-U, A-PRE, A-LRA) |
| X-27 | Uploader limiter at −10 dBFS is [C rec] (two recordings) | R§0 |
| X-28 | `jumpScare1` reuse stays [C rec] as a series-level statement (one event per episode in three independent recordings); noted | R§5, RX§5 |
| X-29 | `jumpScare1` score in Ep 2 is 0.967 | `segmentation_notes.md` |
| X-30 | Ep 2 dubbing: "not checkable" | RX§6 |
| X-31 | Composer: "not supported, not contradicted"; P-C-36 stays [S] | RX§7, RX§15, `evidence/public/episodes.md` |
| X-32, X-33, X-34 | Public findings updated to the recording results (statuses [C rec]; radio artist resolved by RX§7) | P, `credibility.md` |
| X-35 | P-C-09 date: about one month after release | `evidence/public/claims.md` |
| X-36 | `longplays.md` marked superseded by `evidence/recordings/sources.md` | `evidence/public/longplays.md` |
| X-37 | Quit 11.2 s after the figure (11.0 s after the sting) | `credibility.md` |
| X-38, X-39 | Code index corrected (mic device index, eerie sting once, doorbell 12-23 s, `audioControl` door state, oven and sink entries) | `evidence/code/audio_code_index.md` |
| X-40 | "Not done" list updated (TV audio done) | K, KS |
| X-41 | Grouping note: R§2 pools all segments, RX§2 uses bed segments by environment | RX§2 |
| X-42 | Rolloff table: −0.4 to −2.5 dB; fig 09 keeps nominal min distances (not regenerated) | F§9 |
| X-43 | Caption explains run-level matched counts | `fig_15_footstep_cadence.py` + PNG, `figures_index.csv` |
| X-44 | 79 rows relabelled with their own segment, location and state; script fixed (`seg_at`); no re-measurement | `evidence/recordings/footsteps.csv`, `tools/recordings/measure_footsteps.py` |
| X-45 | Ep 3 median scare ratio 25.2 LU | R§3, RX§5 |
| X-47 | Ep 1 voice-activity note; composer [S] | `evidence/public/episodes.md` |
| X-48 | Min distance 0.84 m belongs to an unused 2D source; noted | F§6, F§9 |
| L-01 (Lead) | S§5.5 evening step target left out the mono-2D offset that S§0 includes: changed from R_E − 4 to **R_E − 7 ± 2 LU**, metric `k_weighted_level` per step window; night follows (R_N − 8.9). **Reversed in T26** (review B-01): the −2.95 dB is a per-channel amplitude gain and is no offset in LUFS; final target **R_E − 4.4 ± 2 LU**, night R_N − 6.3, anchor arithmetic −34.9 (report conflict C13) | S§0, S§5.5, S§11.3 (A-FEET-E) |
| Open item: match tables | T16 match tables and the T17 Ep 5 step table copied (times, scores, clip names only; no audio) | `evidence/recordings/match_tables/` (6 CSVs + `index.csv`), `segmentation_notes.md`, `research_plan.md` |

## Not resolved

- Ep 1 credits roll not read: the composer question stays [S] (X-31).
- Ep 5 has no clip-match table (commentary recording); only the step table exists.
- `footsteps.csv` was corrected by lookup, not by re-running `measure_footsteps.py` on the local recordings (X-44).
- `fig_09_rolloff_curves.png` not regenerated (X-42): its nominal values are correct; the as-built car value is in F§9.
- R-E1-b night bed reads 2.1 dB above the file arithmetic: unexplained.
- Which side of each `audioControl` strip is quiet: [L].
- Crouch interval (X-22, X-23): open until a crouch exists in the project.
- L-01 changes a Phase B target: Reviewer B should confirm it. (T26: Reviewer B did not confirm it; L-01 was reversed, see the row above.)
- X-16 wording "47 of the 3D ones" refined in T26 (review A-15): 45 of the 57 fully 3D sources, 47 with the two water bottles.
