# Cross-check of the Phase A evidence (key X), task T22

Cross-checker: OPUS, 2026-12-06. Scope: `evidence/files/`, `evidence/code/`, `evidence/recordings/`, `evidence/public/`,
`evidence/analysis/recreation_spec.md` (S), `figures/figures_index.csv` and the figure PNGs/scripts, `PROGRESS.md`.
Keys as in the plan: F (F§1-8 `findings_files.md`, F§9-16 `findings_assets.md`), K (`findings_code.md` K§1-9;
"K §n.m" = `scripts_analysis.md` §n.m), M (`mic_system.md`), R (`findings_recordings.md`), RX (`episode_comparison.md`),
P (`findings_public.md`), S (spec). Paths below are relative to `docs/fears-to-fathom-audio/`; `WORK/` = `/home/user/ftf_audio_work/`
(not in the repo).

Evidence order used for "stronger" (plan §5): file > code > human loopback > public recording > dev statement > other public.
Recomputations: python 3 in the work venv (`-I`), on the evidence CSVs and on the decoded Ep 1 clips / longplay audio in `WORK/`.
No evidence file was edited (the Lead decides the fixes). Nothing from the game is quoted here beyond numbers and asset names
already in the evidence.

> **Resolved by the Lead in T22 (2026-12-06).** Every row below has a call and an applied fix; the list is in `crosscheck_resolution.md` (same folder) and in the report's "Conflicts between sources" table. Pointer convention adopted for all files (X-04): K§n = `findings_code.md`, **KS§n** = `scripts_analysis.md` (this file's "K §n.m" = KS§n.m). Open items of section 6: 85 vs 87 resolved (53 + 13 + 18 + 3 menu-only = 87; the "14" was a miscount); S§0's −41.7 reproduced as −41.6 (energy over the 0.74 s step cycle); Ep 5 has no T16 match table, the T17 step table is now in `recordings/match_tables/`; bed step re-tracked at ≈115-116 s / ≈232-234 s. The body below is the cross-checker's original text and describes the state *before* the fixes.

**Totals: 48 rows (X-01…X-48): 0 critical, 14 major, 32 minor needing a fix, 2 consistent rows kept for traceability (X-22, X-23).**
No spec target value is wrong; the spec issues are basis/tag/metric fixes (X-16, X-18…X-21, X-24…X-26, X-46).
Severity: *critical* = a spec value or a CONFIRMED conclusion is wrong; *major* = a wrong label, pointer or figure a reader
would act on, or two files giving different numbers for the same thing; *minor* = rounding, stale wording, cosmetic.

## 1. Known items (a)-(i), resolved

| Item | Resolution | Ids |
|---|---|---|
| (a) Ep 1 bed step time | Gain-tracking INSOMNIA in R-E1-a (NCC-aligned, 3 s windows, 20-268 s): gain −17.7 dB through 113 s, about −5.6 dB at 114-116 s, back to −17.7 at 231-233 s. The step is at **≈115 s (+12 dB)** and back at **≈232 s**. T16's "≈118 / ≈228 s" is close; fig_10's marks at 69 s and 98 s are **not** bed steps (the player is still in the intro cards / first idle; they are clip-content changes). | X-01, X-02 |
| (b) Wood spread 10.4 vs 10.6 LU | Both are right for their metric: 10.4 LU = padded momentary max (F§11), 10.59 LU = `lufs_level` (K-weighted ungated; `lufs_m_max` is blank for clips < 0.4 s). fig_07 shows 10.6 correctly. S A-FEET-SET measures `k_weighted_level`, so it must cite 10.6. Carpet 8.01 LU (both metrics agree). | X-19 |
| (c) Bed energy < 250 Hz | INSOMNIA 86.4 %, darkScene 87.8 %, menu Drone 94.2 %, horror builder 60.2 %; mean of the four 82 % = fig_05. F§12 "86-87 %" should read **86-88 %**; fig_05 must say which set its 82 % covers. `small jumpscare` 87.5 % (F§12 says 87 % and 88 %). | X-10, X-11, X-12 |
| (d) Per-class offsets vs limiter | Confirmed: T17's limiter explanation supersedes T16's "scripted volumes differ". Hover −4.45 dBFS + 8.3 dB chain = +3.9 → limited to about −10 dBFS (measured −5.3 = 13.6 dB under the chain); click −3.0 → limited ~6 dB. Every 2D stereo source under the ceiling reads +8.2…+8.4. Steps read −2.95 dB = mono pan law (the mechanism is [L], the number [C rec]). Caveat: R-E3 (not limited) hover vs notif also differ by ~9.5 dB; per-episode, not comparable. | X-05, X-06 |
| (e) Steam "Full Audio" ticks | Ep 1 English: files show no speech asset (credibility #8; file wins over store page). Ep 2: recordings show unvoiced NPC text boxes (RX#1). Holds. Left: RX§6 contradicts itself and points to the wrong section. | X-30 |
| (f) Composer | Wikipedia "Nathan Hall" [S] vs Ep 2-4 credits frames: no composer role. Checked here on R-E2-a 1895-1960 s (contact sheet, 2.5 s step): credits list radio tracks (three tracks, two artists, one "Neb"), one "ending credits music" artist under a one-word handle, donations, special thanks, "a game by" the developer handle. **No real name, no "Nathan Hall".** RX's call "[C rec] not supported" is right for Ep 2-4 credits, but Ep 1 credits were not read and a handle can be an alias, so "contradicted" would be overreach. | X-31 |
| (g) Episode mapping | Every file and CSV: 1 Home Alone, 2 Norwood Hitchhike, 3 Carson House, 4 Ironbark Lookout, 5 Woodbury Getaway, 6 Scratch Creek. Steam appdetails (1671340, 1763050, 2120900, 2506160, 2961530, 4121170) give 2021-07-02, 2022-01-06, 2023-01-09, 2023-10-20, 2024-09-12, 2026-06-10 = `episodes.md`. No rec_id/episode mismatch in any recordings CSV. The visual report (README line 16) uses the same mapping; `sources.md`'s remark is about list order only. **No mismatch.** Stale: `longplays.md` (T1). | X-36 |
| (h) Step intervals | Code: walk 0.74 s, sprint 0.60-0.62 (mean 0.615), crouch 1.24 (K §2.3 ideal 0.725 / 0.600 / 1.225). Recordings: 0.75 / 0.62 s (R§4; clusters 0.747-0.768 and 0.619). Spec: 0.725 / 0.599 [ours, our bob law], crouch 1.45 open. Spec value is ours but the A-INT basis is tagged [C] without [ours], and 0.75 s (recorded) is outside 0.725 ± 0.02. | X-21, X-22 |
| (i) Linear rolloff −0.33 dB | (500 − 30)/(500 − 11.97) = 0.9631 → **−0.327 dB** ✓ (F§9 corrected value, fig_09 label ✓). | — |

## 2. Mismatch list

Columns: A says (pointer) | B says (pointer) | stronger | call | exact fix.

### Major (14)

| Id | Topic | A says | B says | Stronger | Call | Fix |
|---|---|---|---|---|---|---|
| X-01 | Ep 1 bed step time in fig_10 | `figures/fig_10_ep1_loudness.png` (+ `evidence/analysis/fig_10_ep1_loudness.py`): candidate bed steps at 69 s (+15 dB) and 98 s (+14 dB), "unmatched" | Gain tracking (this check, item a): step at ≈115 s (+12 dB), back at ≈232 s; `segmentation_notes.md` l.15 area: ≈118 / ≈228 s; R§1: evening step +12.12 dB | public recording measured against file clip (tracking) > figure annotation | fig_10 marks are wrong events | fig_10 script: replace the two markers by ≈115 s "+12 dB bed step (0.05→0.2)" and ≈232 s "−12 dB"; update the footer and `figures_index.csv` caption. `events.csv` rows at 69/98 s stay, marked "unverified, not a bed step". |
| X-02 | Bed step time in T16 note | `recordings/segmentation_notes.md`: "+12 dB step … at about 118 s (and back at ~228 s)" | Tracking: 114-116 s and 231-233 s | tracking (finer windows) | T16 approximate, within 4 s | Change to "≈115 s … back at ≈232 s (T22 gain tracking)". |
| X-03 | Two numbers called "file arithmetic" | F§11 (`findings_assets.md` l.96, l.100): eerie +31.8, small jumpscare +21.6, jumpScare1 +45.3 LU (modelled bed states) | R§1 l.54-56, R§3 l.82, RX§5 l.123, RX§13 l.279: "file arithmetic" eerie 26.7, small jumpscare 15.6, jumpScare1 36.5 (= `scares.csv` `file_ratio_lu`: 26.73 / 15.63 / 36.52, using the bed actually present in R-E1-a: horror builder still running at 333 s, jumpScare1's bed window includes second-run events) | both are file-derived; F§11 is the modelled design state, R the as-played state | Different quantities under one name | R§1/R§3, RX§5/RX§13: rename R's to "as-played file arithmetic (bed as present in R-E1-a)" and add "F§11 design-state values: +31.8 / +21.6 / +45.3". S keeps F§11's values (it does). |
| X-04 | K§ pointer numbering clash | F and P write "K§n" meaning `scripts_analysis.md` §n: F§9 l.25, l.46 "K§9" (= volume handling, §9), F§12 l.121 and F§9 l.10 "K§8" (= radio/TV §8), F§11 l.111 "K§3" (= foley §3); P§2 "K §9", P§4 "K §3", "K §8", P§6 "K §6" | S l.8 defines K§n = `findings_code.md` (K§3 = ambience, K§8 = volume, K§9 = hints); RX uses that too | S's convention is the declared one | Same token resolves to different sections | F and P: rewrite every scripts_analysis pointer as "K §n" (with space, S convention) — F§9 l.25/l.46 → "K §9", F l.10/l.121 → "K §8", F l.111 → "K §3"; P likewise. Add one key line to F and P headers. |
| X-05 | Cause of per-class offsets | `segmentation_notes.md` l.15: "recording gain … is NOT one number … per class" (hover −5.3, steps +4.4/−5.9, notif +8.1, bed −18.0/−6.4), read as scripted volumes | R§0 l.18-27: one chain offset +8.3 dB + limiter at −10 dBFS; steps −2.95 dB = mono pan law | R (T17, verified here: item d) | T16 superseded | `segmentation_notes.md` l.15: add "superseded by R§0 (limiter + pan law); offsets are not source volumes". |
| X-06 | Mono pan law label | R§1 / S `Body2D` row (S l.162): "−3 dB vs stereo (pan law, R§1 [C])" | Measured −2.95 dB on steps (n 17/26) is [C rec]; the mechanism (Unity 2D mono at −3 dB) is not shown in code or files | recording | Number [C rec], mechanism [L] | S l.162 and R§1: "−2.95 dB measured [C rec]; pan-law cause [L]". |
| X-07 | Ep 2 footstep reuse | R§5 l.196 and RX§4 l.101: Ep 2 "Carpet-01/03/04, NCC 0.78-0.86 (T16)" | `WORK/seg/match_R-E2-a.csv`: only Carpet-01 ≥ 0.9 (0.922 at 273.6 s); Carpet-03 max 0.885, Carpet-04 0.833; `segmentation_notes.md`: "Ep 2 footsteps do not match any Ep 1 step clip" | the match table | One clip, one segment → [L] | R§5 table Ep 2 cell: "Carpet-01 NCC 0.92 (1 segment); 03/04 0.83-0.89 [L]"; RX§4 l.101 same; segmentation note: "except Carpet-01 at 273.6 s". |
| X-08 | Ep 4 footstep reuse | R l.129 "Ep 1 carpet clips (all five) … NCC 0.92-0.98"; R§5 l.196 "all 5 carpet"; RX§4 l.103 "carpet (all five), concrete (4 clips), wood [C rec]" | `WORK/seg/match_R-E4-a.csv`: Carpet-01..04 ≥ 0.9 in many segments; Carpet-05 max 0.844; Concrete only Concrete-05 0.939 (one hit); wood max 0.694. `footsteps.csv` pooled row: carpet 01/04/05 | the match table | Carpet [C rec] for 4 clips; concrete [L] (one hit); wood not found | R l.129, R§5 l.196, RX§4 l.103: "carpet 01-04 [C rec]; Concrete-05 once [L]; wood not matched". Fix `footsteps.csv` pooled R-E4 row to 01-04. |
| X-09 | Ep 3 and Ep 5 footstep reuse labels | R§5 l.196 "wood NCC 1.000; Grass/Concrete 0.98-0.998 [C rec]"; R l.134 and RX§4 l.104 Ep 5 "concrete n 3 [C rec, small n]" | `match_R-E3-a.csv`: all ≥ 0.9 hits in one run 2360-2366 s, plus one wood hit at 356.4 s (0.920). Ep 5: one run (n 3) | plan §5: [C rec] needs ≥ 2 segments | Ep 3 wood [C rec] (2 segments); Ep 3 grass/concrete [L]; Ep 5 [L] | R§5 l.196, R l.134, RX§4 l.104: relabel as stated; "[C rec, small n]" is not a plan label. |
| X-10 | Bed energy share in F§12 | F§12 l.122: "86-87 % of bed energy is below 250 Hz" | Recomputed: INSOMNIA 86.4 %, darkScene 87.8 % | file recomputation | Rounding error | F l.122 → "86-88 %"; S l.242 "(Ep 1 86-87 %)" → "86-88 %". |
| X-11 | fig_05 "beds 82 %" | `figures/fig_05_band_balance.png`: "beds: 82 %", caption says it interprets F§12's "86-87 %" | 82 % = mean over INSOMNIA, darkScene, menu Drone (94.2), horror builder (60.2) | file recomputation | Different set, unlabelled | fig_05 script + `figures_index.csv`: "4 looping beds incl. menu drone and night underscore: 82 % (the two gameplay beds 86-88 %)". |
| X-14 | Serialized vs runtime bed volume | F§8 l.75: "CONFIRMED … played at source volume 0.058 (−24.7 dB), effective level about −45 to −47 LUFS"; F§6 l.66-67 and `files/scenes.md` l.16, l.23: volume 0.058 | K§3 / K §4.2 and F§9 l.47, F§11 table: `audioControl` sets 0.05 ↔ 0.2 (evening), 0.02 ↔ 0.1 (night) at run time; F§11: −48.2/−36.1 and −58.6/−44.6 | code (runtime) > serialized value for "effective level" | F§8 conclusion is wrong as runtime fact | F§8 l.75: keep 0.058 as "serialized"; replace the effective level by "run time 0.05/0.2 → −48.2/−36.1 LUFS, 0.02/0.1 → −58.6/−44.6 (F§11, K §4.2)". F§6 l.66 and scenes.md l.16/l.23: append "(overridden at run time by `audioControl`, K §4.2)". |
| X-21 | A-INT basis and tolerance | S l.564 A-INT: target 0.725 ± 0.02 / 0.599 ± 0.02, basis "K §2.3, R§4 [C], S§5.1" (no [ours]) | K §2.3: Ep 1 0.74 / 0.615 s; R§4: recorded 0.75 / 0.62 s. S l.264-265 says ours, "within 0.02 s" | code + recording | The value is our bob law; the basis tag claims Ep 1 [C]. 0.75 s (recorded) is outside 0.725 ± 0.02 | S l.564 basis → "[ours] (our bob law, S§5.1); Ep 1 0.74 / 0.615 [C] (K §2.3), recorded 0.75 / 0.62 [C rec] (R§4)". S l.265 "within 0.02 s" → "0.015-0.025 s shorter than Ep 1". |
| X-31 | Composer conclusion | RX§7 l.178-180 and RX§15 conflict 3: Wikipedia composer claim "not supported by any in-game credit" [C rec] | P-C-36 (Wikipedia, [S]). Frames checked here: Ep 2 credits give a one-word handle for "ending credits music", no real names; Ep 1 credits not read | in-game frames (public recording) > other public | "Not supported" holds; "contradicted" would not (alias possible, Ep 1 unread) | RX§7 l.179 and RX§15 #3: add "the credited ending-music artist is a handle; whether it is the same person is unknown; Ep 1 credits not read". Keep P-C-36 [S], not [C rec negative]. |

### Minor (32 + 2 no-change rows)

| Id | Topic | A says | B says | Stronger | Call | Fix |
|---|---|---|---|---|---|---|
| X-12 | `small jumpscare` share | F§12 l.119: 87 % below 250 Hz | F§12 l.122: 88 %; recomputed 87.5 % | file | Rounding | F l.119/l.122 and S l.334: "87.5 %". |
| X-13 | Clips at 0 dBFS | F§5 l.54: "18 … peak above −1 dBFS, 8 of them at 0.0 dBFS" | `files/clip_measurements.csv`: peak ≥ 0.0 dBFS: **7**; ≥ −0.1: 11; > −1: 18 ✓ | CSV | Count off by one | F l.54: "7 at 0.0 dBFS (11 within 0.1 dB)". |
| X-15 | F§5 loudness range | F§5 l.54: "63 clips ≥ 0.4 s range −48.7 to −2.8 LUFS, median −24.2" | `clip_measurements.csv`: count 63 ✓ but values do not reproduce; all 91 clips `lufs_level` −48.6 to −2.7, median −28.2 (F§12 ✓); `lufs_i` exists for 34 clips | CSV | Stale T6 numbers | F l.54: replace by F§12's numbers or mark "T6 first pass, superseded by F§12". |
| X-16 | Min distance 1.0 count | S l.155: "min distance 1.0 m on 70 sources" | F§9 l.52: 47 (3D only); `sources.csv`: 70 of 85 overall, 47 among 3D | CSV (both right) | Different populations | S l.155: "on 70 of 85 sources (47 of the 3D ones)". |
| X-17 | Shared-clip count | F§5 (`findings_files.md`): 53 shared + 14 Scene-1-only + 18 Dark-only = 85 | F§14 l.149: "87 referenced" | CSV not reconciled here | Open: 85 vs 87 (menu clips?) | F§5: state the menu scene's 2 clips (hover/click/drone?) or reconcile; owner T6. |
| X-18 | Step energy in S§0 vs S§5.5 | S l.38: "step energy mean −41.7" (then −3 dB pan law) | S l.315: "power mean about −4.4 LU" over −36.1 = −40.5; that −4.4 equals the **median** k-level as built (−40.46), not a power mean (power mean of the 5 evening wood clips = −36.6) | `clip_as_built.csv` | Two step levels, one mislabelled; −41.7 not reproducible from the CSV alone | S l.315: "median (k-level as built) −4.4 LU"; S l.38: name the metric behind −41.7 or replace by the CSV-backed value and recompute −35.4 → keep the +5 dB rule. |
| X-19 | A-FEET-SET basis | S l.562: "[ours] (Ep 1 10.4, F§11)" with metric `k_weighted_level` | k-level spread = 10.59 LU (10.4 is momentary max) | CSV | Metric mismatch | S l.562 and S l.314: "Ep 1 10.6 (k-level; 10.4 momentary max)". |
| X-20 | A-U basis tag | S l.574: "+22 ± 3 / +12 ± 3, F§11 [C]" | F§11 has night located events +18.0…+21.6 (doorbell) and +27.3 (shatter); evening only "downstairs doors at 2-4 m: −24…−32" over −36.1 = +4…+12; distances are assumed geometry (F§11 l.83) | file arithmetic with assumed distances | [C] overstated for evening | S l.574 basis: "night: doorbell +18…+21.6 (F§11); evening: doors at 2 m +12 (F§11, distance assumed [L]); targets [ours]". |
| X-22 | Recorded walk interval | R§4: walk ≈ 0.75 s | K §2.3: 0.74 s (ideal 0.725) | code | Consistent (speed slightly < 1.5 m/s, K) | None; S X-21 fix covers it. |
| X-23 | Crouch interval | S l.266, l.701: our 1.45 s vs Ep 1 1.24 s, open | K §2.3 1.24 s | code | Already flagged open | None (keep in S open list). |
| X-24 | S untagged Doppler/priority | S l.165-170: `RoomHum3D`, `Diegetic3D`, `Located3D` Doppler 0 and priorities 64/64/24/160; `Body2D` 64, `UI2D` 48; basis only "[Ep1 C]" | F§6 l.61: Ep 1 priority 128 and Doppler 1 on all 85 sources | file | Values are ours but not tagged (Bed2D, Sting2D, Prop3D rows do tag them) | S l.162-170: append "Doppler/priority [ours]" to each row that differs from 128/1. |
| X-25 | Pre-dip label | S§6.1 (S l.332 area): "pre-dip [Ep1 C rec]" | K §5.2: `Stop()` on the beds ≥ 3 s before the exit-door sting [C] | code | Label too weak / wrong kind | S: "[Ep1 C] (K §5.2); seen in R-E3/R-E4 [C rec]". |
| X-26 | Night soft sting basis | S l.334: window-stare ratios +21.6 / +31.8 | F§11 l.96: bed "last value, LIKELY 0.1" [L] | file (with an [L] input) | Target rests on an [L] bed state | S l.334: add "[L]: bed state assumed 0.1 (F§11)". |
| X-27 | Limiter labels | R§0 l.18: R-E1-a / R-E2-a limiter [C] | R l.207 / R§6: Ep 6 limiter [C rec] | recording (all three) | Same kind of evidence, different label | R l.18: "[C rec]" (it is a recording measurement; [C] is for files/code). |
| X-28 | jumpScare1 reuse label | R§5 l.192 and RX§5: "[C rec] same waveform in Ep 2, 3, 4" | One event per episode; plan §5 asks ≥ 2 segments | plan rule | NCC 0.94-0.97 with null p99 < 0.07 is strong, but the rule is not met per episode | R l.192, RX§5: "[C rec] across episodes (1 event each, 3 episodes)": add the note, or label [L] per episode. Lead decides. |
| X-29 | jumpScare1 in Ep 2 strength | `segmentation_notes.md` l.16: "Ep 2 (2012.4, weak 0.82)" | `reuse.csv`: NCC 0.967, null p99 0.056 (0.81 is the 1/3-oct r) | T17 CSV | T16 superseded | segmentation note: "NCC 0.967 (T17; 0.82 was the band correlation)". |
| X-30 | RX§6 dubbing | RX§6 l.149: Ep 2 "dubbing claim contradicted (RX§12, conflict 1)" | RX§6 bullet: "dubbing cannot be checked"; the conflict list is RX§15 | RX itself | Internal contradiction + wrong pointer | RX l.149: "dubbing claim not checkable (no voice track exists to dub; RX§15 conflict 1)". |
| X-32 | Ep 2 radio artist | P§7 l.52 and `credibility.md` #12: "neb" unresolved [S] | RX§7 l.170, l.181: in-game credit names the artist [C rec, frame]; confirmed in frames here | in-game frames | P stale | P l.52 and credibility #12: "resolved by RX§7 [C rec]". |
| X-33 | Ep 4 AI voice | `claims.md` / `credibility.md` P-C-39 [S] | RX#5 (episode_comparison) supersedes it | recording | P stale | credibility P-C-39: add "superseded by RX§15 #5". |
| X-34 | "No [C rec] yet" notes | `findings_public.md` and `credibility.md` notes "no [C rec] yet" | RX gives several [C rec] for P claims | recording | Stale | Remove or date the notes ("as of T13"). |
| X-35 | Ep 1 release date | `claims.md` P-C-09: "2021-08-04, 2 days" | `credibility.md` and Steam appdetails: 2021-07-02 | public (store API) | claims.md stale | claims.md P-C-09: use 2021-07-02. |
| X-36 | Carson uploader / Ep 1 candidate | `public/longplays.md` (T1): R-E3-a uploader "Spazbo4"; "Episode 1: no candidate found" | `recordings/sources.md`: uploader longplays.org; R-E1-a and R-E1-b exist | recordings register | longplays.md stale | longplays.md: header "superseded by recordings/sources.md (T14)". |
| X-37 | Quit timing | `credibility.md` #4: "11.2 s after the jumpscare" | K §5.2: quit at T + 11.2 s, T = figure appears; sting 0.2 s after T, so 11.0 s after the sting | code | Reference point | credibility #4: "11.2 s after the figure appears (11.0 s after the sting)". |
| X-38 | Doorbell interval | `code/audio_code_index.md`: "12-24 s" | K / F§11 l.98: `Random.Range(12,24)` int → 12-23 s | code | Index wrong | index: "12-23 s (int Range)". |
| X-39 | Code index descriptions | `audio_code_index.md`: `micInput` "opens the default microphone"; `audioControl` "room code and mom-alert flag"; `Oven.FoodCooked` "plays the click source"; sink "running-water clip"; `openBlinds` "eerie loop" | M: records `devices[0]`, reads default device position; K: door state / keepMaxOnTrigger; ding via child 0; `foodHereSound`; played once | code analysis (K, M) > HAIKU pre-filter | Index loose | Correct the five descriptions in `audio_code_index.md`. |
| X-40 | Stale "not done" in K | `findings_code.md` Not done: "TV video audio not extracted" | F§9 l.10: TV soundtracks cut and measured | file | Stale | K Not done: "done in F (T8/F§9)". |
| X-41 | Centroid groupings R vs RX | R§2: Ep 3 188 Hz, Ep 4 486 Hz, Ep 2 34 segments | RX§2: Ep 3 139/133 Hz, Ep 4 405/457 Hz, Ep 2 22 segments | same CSVs, different groupings | Both valid if the grouping is stated | RX§2: add "(bed-only segments; R§2 pools all usable)" or the actual filter. |
| X-42 | fig_09 rounding | fig_09: min 6.0 m → −2.5 dB; 7.7 m → −0.3 dB | F§9 l.57: −2.4 / −0.4 | same formula | Rounding | fig_09 labels to one decimal as F, or F to fig. |
| X-43 | fig_15 matched counts | `figures/fig_15_footstep_cadence.png`: Ep 2 and Ep 4 "0 matched" runs; legend accepts NCC ≥ 0.6 | `footsteps.csv` runs vs X-07/X-08 (Carpet hits at ≥ 0.9) | match tables | Run-level vs segment-level counts | fig_15 caption: "onset runs matched to a clip at NCC ≥ 0.6 (run level); clip reuse see R§5". Also fix `footsteps.csv` seg_id bug (X-44). |
| X-44 | `footsteps.csv` seg_id | every R-E1-a run row has seg_id "R-E1-a@18.9-68.0 intro text cards cutscene" (R-E1-b likewise) | the runs are at 103-395 s | CSV internal | Script bug (first segment reused) | Re-run the T17 footstep script with per-run segment lookup. |
| X-45 | Ep 3 scare median | R l.109, l.151; RX l.125: median 25.3 LU | `scares.csv` (4 scares, screen video excluded): 20.66, 22.31, 28.16, 30.03 → median 25.24 | CSV | Rounding (25.2) | R l.109/l.151, RX l.125: 25.2. |
| X-46 | A-LRA basis | S l.579: "Ep 1 walking 1.4-6.6 LU" | `measurements.csv` R-E1-a walk segments: evening 1.4-6.6 only without the two segments that hold the bed step or an event (15.4, 18.9); night walks 0.9-16.8 | CSV | Selection not stated | S l.579: "evening walk segments without a bed step or event (8 of 10): 1.4-6.6 LU; night 0.9-16.8 incl. events". |
| X-47 | Player voice activity in Ep 1 | `public/episodes.md`: Ep 1 lists "Player voice activity" | M§8: mic used only for one threshold event; no voice-activity feature | code | episodes.md loose | episodes.md Ep 1: "mic threshold event (one place)". |
| X-48 | F§9 "min 0.84" | F§6 l.63: "others 0.84-11.97 m" | F§9 table l.52-57 has no 0.84 row | CSV | Table incomplete | F§9 table: add the 0.84 m source row (or merge into the 1.0 row with a note). |

Ids follow the order in which the items were found, so the two tables interleave. X-22 and X-23 need no change.
Item (g) (episode mapping) has no mismatch; X-36 is only the stale T1 register.

## 3. CONFIRMED labels on weaker evidence than plan §5 allows

| Where | Label | Evidence actually behind it | Should be | Id |
|---|---|---|---|---|
| R§5 l.196 / RX§4 l.101 Ep 2 carpet | [C rec] (library row) | one clip, one segment ≥ 0.9 | [L] | X-07 |
| R l.129, RX§4 l.103 Ep 4 "all five", concrete (4), wood | [C rec] | carpet 01-04 [C rec]; concrete one hit; wood none | split | X-08 |
| R l.134, RX§4 l.104 Ep 5 concrete | [C rec, small n] | one run | [L] | X-09 |
| R§5 l.196 Ep 3 grass/concrete | [C rec] | one run 2360-2366 s | [L] (wood [C rec] holds) | X-09 |
| R l.192, RX§5 jumpScare1 per episode | [C rec] | one event per episode (strong NCC) | note or [L] per episode | X-28 |
| R§0 l.18 limiter | [C] | recording measurement | [C rec] | X-27 |
| R§1 / S l.162 pan-law cause | [C] | measured −2.95 dB; cause not in code | number [C rec], cause [L] | X-06 |
| F§8 l.75 effective bed level | CONFIRMED | serialized value; code overrides | correct with runtime values | X-14 |
| RX§7 / RX§15 #3 composer | [C rec] "not supported" | Ep 2-4 frames only | keep "not supported", not "contradicted" | X-31 |
| S l.574 A-U | [C] | evening value from assumed distance | [L] + [ours] | X-20 |

## 4. Spec values that differ from the evidence without "ours"

| S pointer | Spec value | Evidence | Id |
|---|---|---|---|
| l.564 A-INT | 0.725 / 0.599 ± 0.02 s, basis "[C]" | Ep 1 0.74 / 0.615 (K §2.3), recorded 0.75 / 0.62 (R§4) | X-21 |
| l.562, l.314 A-FEET-SET | "Ep 1 10.4" for a k-level metric | k-level 10.6 | X-19 |
| l.574 A-U | evening +12 ± 3 [C] | F§11 doors +4…+12 at assumed 2-4 m | X-20 |
| l.165-170 presets | Doppler 0 and priorities 24-160 on RoomHum3D, Diegetic3D, Located3D, Vehicle3D, Body2D, UI2D | Ep 1: 128 and Doppler 1 everywhere | X-24 |
| l.155 | min 1.0 m "on 70 sources" | right overall; F§9 says 47 (3D) | X-16 |
| l.242 | "Ep 1 86-87 %" | 86.4 / 87.8 % | X-10 |
| l.315 vs l.38 | step level "power mean −4.4 LU" vs "−41.7" | −4.4 = median k-level (−40.46); power mean −36.6 | X-18 |
| l.332 | pre-dip "[Ep1 C rec]" | code [C] | X-25 |
| l.334 | night sting ratios as [C] | bed state [L] | X-26 |
| l.579 A-LRA | "Ep 1 walking 1.4-6.6" | holds only for a selection | X-46 |

S values checked and **consistent** with the evidence: anchor G +5 dB and R_E −31.1 / R_N −39.6 (S§0, from F§11 + R§1),
whole-run −21.0 LUFS → −29.3 at file scale (recordings_log −21.00, chain +8.3), night step −10.4 dB (K §2.2: 0.9 vs 0.272
= −10.38 dB; R§1 −10.37/−10.41), wood median −40.46 and carpet median −40.62 (`clip_as_built.csv`), room tone −42.07 /
−47.17, `Underscore` 0.29 / Linear / 12 m (F§9 0.293 / 11.97), `Vehicle3D` min 6.6-7.7 m (cars 6.55-7.66; the 6.0 m row
in F§9 is the police siren), `Diegetic3D` 0.95 / 1.5 (F§9 0.956 / 1.56), big sting +45 LU / rise 81 ms / T20 3.95 s (F§11,
F§12), Ep 3/4 scare ranges 20.7-30.0 / 11.5-25.3 (`scares.csv`).

## 5. Random sample: numbers in the findings vs their CSVs (30 checked)

| # | Claim (file, pointer) | CSV / recomputation | Result |
|---|---|---|---|
| 1 | R§1 evening bed step +12.12 dB | `ep1_file_check.csv` | ✓ |
| 2 | R§1 night bed step +14.08 dB | `ep1_file_check.csv` | ✓ |
| 3 | R§1 night − evening steps −10.37 dB (R-E1-a) | `ep1_file_check.csv` | ✓ |
| 4 | R§1 same, −10.41 dB (R-E1-b) | `ep1_file_check.csv` | ✓ |
| 5 | R§1 chain offset +8.3 dB | bed offsets 8.28-8.39 | ✓ |
| 6 | F§5 18 clips peak > −1 dBFS | `clip_measurements.csv` 18 | ✓ |
| 7 | F§5 "8 at 0.0 dBFS" | 7 | ✗ X-13 |
| 8 | F§12 11 clips TP > 0 dBTP | 11 | ✓ |
| 9 | F§12 clip-run counts (radio 30, jumpScare1 39, hello grandpa 221) | `clip_measurements.csv` | ✓ |
| 10 | F§12 `lufs_level` −48.6 … −2.7, median −28.2, SD 9.6 | −48.615 … −2.735, median −28.18, SD 9.55 | ✓ |
| 11 | F§5 63 clips ≥ 0.4 s: −48.7 … −2.8, median −24.2 | count 63 ✓, values ✗ | ✗ X-15 |
| 12 | F§6 rolloff 84 Log / 1 Linear | `sources.csv` | ✓ |
| 13 | F§6 spatialBlend 24 / 57 / 4 | `sources.csv` | ✓ |
| 14 | F§6 loop 17, playOnAwake 18 | `sources.csv` | ✓ |
| 15 | F§6 58 sources at volume 1.0 | `sources.csv` | ✓ |
| 16 | F§9 min 1.0 m on 47 3D sources | 47 (70 overall) | ✓ (S X-16) |
| 17 | F§9 horror builder −0.33 dB at 30 m | −0.327 dB | ✓ |
| 18 | F§11 wood spread 10.4 LU | M max 10.4 / k-level 10.59 | ✓ (metric, X-19) |
| 19 | F§11 carpet spread 8 LU | 8.01 | ✓ |
| 20 | S wood median −40.46, carpet −40.62 | `clip_as_built.csv` | ✓ |
| 21 | S room tone −42.07 / −47.17 | `clip_as_built.csv` | ✓ |
| 22 | F§12 beds 86-87 % < 250 Hz | 86.4 / 87.8 % | ✗ X-10 |
| 23 | F§12 small jumpscare 87 % / 88 % | 87.5 % | ✗ X-12 |
| 24 | `recordings_log.csv` R-E1-a −21.0 LUFS, LRA 21 (S l.30, R§0) | −21.00, 21.10 | ✓ |
| 25 | R§3 Ep 3 scare median 25.3 | 25.24 | ✗ X-45 (rounding) |
| 26 | R§3 Ep 4 median 16.3 [11.5-25.3] | 16.25 [11.47-25.30] | ✓ |
| 27 | R§1 file-arithmetic 26.7 / 15.6 / 36.5 | `scares.csv` 26.73 / 15.63 / 36.52 | ✓ (naming X-03) |
| 28 | S A-LRA Ep 1 walking 1.4-6.6 LU | selection only | ✗ X-46 |
| 29 | RX/R jumpScare1 Ep 2 NCC 0.967 | `reuse.csv` 0.967, null p99 0.056 | ✓ |
| 30 | `episodes.md` six release dates | Steam appdetails | ✓ |

24 of 30 exact; 6 off (2 counts, 2 roundings, 2 metric/selection). No sign error or swapped value found.

## 6. Not done / open

- Ep 1 credits/ending frames not read for a composer name (X-31); Ep 5/6 credits not in the local clips.
- F§5 shared-clip count 85 vs "87 referenced" not reconciled (X-17).
- The −41.7 "step energy mean" of S§0 could not be reproduced from `clip_as_built.csv` alone (X-18); it probably includes
  the step rate (energy per 0.74 s cycle); the owner of S should state the formula.
- `WORK/seg/match_R-E5-a.csv` does not exist (no T16 match table for Ep 5); the Ep 5 call (X-09) rests on `footsteps.csv`
  and R/RX text.
- The match tables used for X-07…X-09 live in `WORK/seg/`, outside the repo; if they are evidence, the Lead should copy the
  per-episode maxima into `recordings/reuse.csv` or `footsteps.csv`.
- Not re-measured: R§2 spectra, RX§8-RX§11 (mic, UI, phone) beyond pointer checks; P source texts beyond the claims cited.
