# Reviewer A: existence check of docs/fears-to-fathom-audio/README.md

Checked: README.md (670 lines, draft v1, 2026-12-06). Repo HEAD at check time, working tree clean for this folder. No files were edited or committed.

## 1. Paths and figures

Result: **0 broken paths.** 65 path-like tokens were checked (18 markdown image embeds, 47 backticked or bare names).

| Reference as written | Status | Resolves to / note |
|---|---|---|
| `figures/fig_01` ... `fig_17` (17 `![...]()` embeds) | ok | all 17 PNGs present |
| `tools/audiometrics.py`, `tools/code/`, `tools/files/`, `tools/recordings/`, `tools/human/record_ep1.md` | ok | present |
| `evidence/analysis/*.md`, `*.csv`, `evidence/code/*.md`, `evidence/files/*.md`, `evidence/recordings/*.md`, `evidence/public/`, `evidence/public/blocked.md`, `evidence/recordings/match_tables/` | ok | present |
| `evidence/files/*.csv`, `evidence/recordings/*.csv` (globs) | ok | present |
| `docs/fears-to-fathom-audio/tools/audiometrics.py`, `docs/fears-to-fathom-visuals/README.md` | ok | present (repo-root form) |
| `Assets/LookLab/` | ok | present |
| `Assets/FtfAudio/` (line 73) | **not in repo, by design** | planned Phase B package (S§1); README describes it as future |
| `/home/user/ftf_audio_work` (lines 17, A§16.3) | not in repo, by design | local analysis folder; it does exist on this machine |
| `evidence/analysis/fig_NN_*.py` (line 618) | template | 17 scripts `fig_01`..`fig_17` exist |
| `.ps1` (line 617) | ok | `tools/human/record_ep1.ps1` |

Bare names in backticks that do not resolve from the audio folder root, but resolve uniquely inside it (wording issue only, no broken link):

| Bare name | Unique location |
|---|---|
| `clip_as_built.csv` | `evidence/files/` |
| `clip_measurements.csv` | `evidence/files/` |
| `ep1_file_check.csv` | `evidence/recordings/` |
| `footsteps.csv` | `evidence/recordings/` |
| `measurements.csv` | `evidence/recordings/` (the other file is `clip_measurements.csv`) |
| `scares.csv` | `evidence/recordings/` |
| `sources.csv` | `evidence/files/` |
| `scenes.md` | `evidence/files/` |
| `findings_code.md` | `evidence/code/` |
| `scripts_analysis.md` | `evidence/code/` |
| `crosscheck_resolution.md` | `evidence/analysis/` |
| `measure_footsteps.py` | `tools/recordings/` |
| `test_audiometrics.py` | `tools/` |
| `match_R-E3-a.csv`, `match_R-E4-a.csv` | `evidence/recordings/match_tables/` |
| `match_tables/`, `match_tables/match_R-E2-a.csv`, `match_tables/steps_R-E5-a.csv` | `evidence/recordings/match_tables/` |

Repo-root files named in prose: `CREDITS.md` (line 487) exists at repo root. `CLAUDE.md` exists. `HUMAN_TODO.md` exists.

## 2. Section and row pointers

Result: **0 unresolved.**

| Kind | Checked | Unresolved | Target |
|---|---|---|---|
| F§, K§, KS§, M§, R§, RX§, S§, P§ (distinct, ranges expanded) | 107 | 0 | heading `## F§n` / bold `**K§n` / `## n.` or `### n.m` (KS) / `## M§n` / `## R§n` / `## RX§n` / `### S§n.m` / `## P§n` |
| A§n (internal, incl. sub-sections) | 44 | 0 | README headings |
| D-nn (dev statements) | 7 cited (D-01, D-02, D-03, D-04, D-06, D-08, D-10) | 0 | `evidence/public/dev_statements.md` (D-01..D-12 exist) |
| P-C-nn (claims) | 4 (09, 32, 36, 39) | 0 | `evidence/public/claims.md` |
| X-nn (cross-checks) | 28 | 0 | `evidence/analysis/crosscheck.md` (X-01..X-48 exist) |
| P052 (row id, see section 4) | 1 | 0 | `evidence/public/links.csv` |

Note: `P§n` in README (P§1, P§6, P§8) points at `evidence/public/findings_public.md`, which has those headings.

## 3. CSV columns

Result: **0 column names referenced.** README names no CSV header field. It cites CSV files only (section 1, all present). Words like "Labels: Ep 1 column" refer to README's own table, not a CSV. Nothing to check.

## 4. URLs

Result: **1 URL checked, HTTP 200.**

| ID | URL | Status (live, `curl -L -m 20`) | links.csv recorded | Note |
|---|---|---|---|---|
| P052 | https://steamcommunity.com/app/1763050/discussions/0/3945776779138036546/ | 200 | 200 (2026-12-05) | cited in A§16.5 C16 |

README contains no literal `http(s)://` URL. D-nn and P-C-nn rows carry their own links, which are outside this check. They were not fetched.

## 5. Rule-5 check (no audio, video, Unity asset, .cs/.dll, or long C# in the repo folder)

Result: **0 hits.**

| Check | Result |
|---|---|
| Tracked audio (.wav .ogg .mp3 .flac .m4a .aac) | 0 |
| Tracked video (.mp4 .mov .avi .webm .mkv) | 0 |
| Tracked Unity assets (.unity .prefab .asset .meta .mat) | 0 |
| Tracked .cs or .dll | 0 |
| Fenced code blocks, all tracked .md (8 blocks total) | max is 46 lines (see below) |
| Unfenced C# (`using UnityEngine`, `public class`, `void Start`, etc.) | 0 hits; one prose mention of `LeanPulse.Pulse` (`evidence/code/scripts_analysis.md` line 284), not code |

Blocks over 15 lines, checked by reading them. None is C#. Listed for the reviewer's judgment:

| File:lines | Lines | What it is |
|---|---|---|
| `evidence/analysis/recreation_spec.md` 57-83 | 25 | planned folder/file tree with comments (not C#) |
| `evidence/files/findings_assets.md` 20-39 | 18 | ASCII signal-flow diagram (not C#) |
| `evidence/code/mic_system.md` 98-115 | 16 | Python-style pseudocode (not C#) |
| `research_plan.md` 56-103 | 46 | file listing and document tree (not C#) |

Other tracked non-md files: `evidence/files/scene_dump.json` (835 bytes) is a summary of scene object counts, not a Unity asset file.

## 6. Other observation (outside the four checks, CLAUDE.md rule 6)

- `docs/fears-to-fathom-audio/figures/*.png` are tracked directly. `git check-attr filter` returns "unspecified"; `.gitattributes` has no LFS rule for PNG. `fig_04_spectrograms.png` is 1.1 MB. CLAUDE.md rule 6 asks for Git LFS for binaries. Not a rule-5 hit, but worth a look.

## Counts

| Item | Count |
|---|---|
| Paths and figures checked | 65 tokens (17 embeds) |
| Broken paths | 0 |
| Paths missing by design (Assets/FtfAudio/, local work folder) | 2 |
| Bare names that resolve uniquely in folder | 21 |
| Section pointers checked, unresolved | 107, 0 |
| A§ pointers checked, unresolved | 44, 0 |
| Row IDs (D, P-C, X, P052) checked, unresolved | 39 + 1, 0 |
| CSV column names referenced | 0 |
| URLs checked (HTTP 200 / broken / blocked) | 1 / 0 / 0 |
| Rule-5 hits | 0 (4 non-C# blocks flagged for judgment) |
