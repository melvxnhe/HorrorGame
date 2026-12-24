# Full game pass with Opus 5.6 (phase FR)

Started 2026-12-21 on branch `claude/project-thread-1dr5wr`, from main e4d504a0 (all travel phases merged). Melvin: "go over everything
again and I mean everything ... Plan it before and create a Workflow Plan with a multitude of Claude Agents. Reviewers, verifiers
builders orchestrators ... Use opus 5.6 xHigh". The plan he reads: Claude Doc https://claude.ai/artifact/1xdmdctTfxJRgriawZvkk3.

**Goal:** every part of the game is reviewed by fresh eyes, the weak spots that a second agent can prove are fixed, and the result is
shown by tests, captures and performance numbers. One pull request to `main`, new Windows builds.

## Roles (every agent: Opus 5.6, effort xhigh)

| Role | Count | Writes | Runs Unity | Git |
|---|---|---|---|---|
| Lead orchestrator (the thread) | 1 | this folder, tracking files, merges | queues jobs | commits, merges, PR |
| Unity operator | 1 | `Logs/`, `Captures/`, generated assets of the job it runs | yes, the only one | no |
| Reviewers | 15 | `findings/<NN>_<area>.json` + `.md` only | no | read only |
| Verifiers | 6 | `verify/<NN>_<area>.json` only | no | read only |
| Builders | up to 8 at once | the files listed in their package, in their own worktree | no (offline compile) | commit on their package branch |
| Fix checkers | 1 per package | `checks/<ID>.json` | no | read only |
| Final reviewers | 2 | `FINAL_code.md`, `FINAL_player.md` (not written yet) | no | read only |

## Stages and gates

1. **Baseline**: all suites, captures, perf numbers of e4d504a0. A `BASELINE.md` was not written; each package counted before and after itself, see its result file.
2. **Review**: 15 areas (`REVIEW_BRIEF.md` = the common rules, the area text is in the agent's prompt). Gate: all 15 files exist and parse.
3. **Prove**: each finding of severity 1-2 (and each S/M-effort 3) gets a verdict from an agent that did not write it. Gate: only CONFIRMED moves on.
4. **Triage**: `LEDGER.md` = one row per finding: id, severity, verdict, package or reason for not doing it. Order: blockers, performance,
   visuals and sound, polish, documents. Taste and new features go to Melvin.
5. **Build + check**: one package = one builder with exclusive files + one fresh checker. A package fails -> back to its builder.
6. **Integrate**: merge, regenerate scenes, all suites 0 FAIL, perf not worse than the baseline, walk means on target, UI stress 0 issues.
7. **Next round** on what changed, until a round brings no new severity 1-2 finding (planned: at most three rounds; eight were made and three picture checks, because each graphics round and each round of repairs needed one of its own: REVIEW_LOG.md).
8. **Graphics loop** (Melvin, 2026-12-21): `GRAPHICS_LOOP.md` + `VISUAL_LOG.md`. Rounds that only raise the picture quality: fixed views, critics, builders,
   blind before/after judges, log. Ends after two rounds in a row without a clear gain. The look filter stays, performance stays inside the numbers after stage 6.
9. **Deliver**: final reviews, PR, Windows release + dev build (`Tools/unity/zip_split.py`), playtest list, HANDOVER.

## Not touched

Story text and story data (rule of 2026-12-12), the map, the walking speed, the look stack and its numbers, Unity version, pipeline,
`docs/`. Decisions already in DECISIONS.md stay unless a finding proves one wrong; then it goes to Melvin or gets a new `FR-<n>` row.
