# r5docs: the papers after graphics round 3 and review round 5

Findings: R5D-1 to R5D-10 (`checks/R5_docs.json`), R5H-4 and R5H-5 (`checks/R5_rules.json`). Only papers, and one script that already existed in another branch. No game code, no data, no DECISIONS row.

| Finding | State | Change |
|---|---|---|
| R5D-1 | done | HANDOVER.md: rounds 1 to 3 and review round 5 in the state, open items, traps (kind of bake, shader errors, faces turned inwards, places without a way back, copied `Library`), row ranges of every phase |
| R5D-2, R5H-4 | done | `graphics/VISUAL_LOG.md`: section "Round 3" (Q1 to Q8: before, now, left out, cost; FR-508 and FR-509 as the lead's repairs), votes table with its placeholder, Q6's draw calls under "Accepted over the limit" |
| R5D-3 | done | LIGHTING.md 14 to 18: each number once and equal to the code (`IwWorldConfig.cs`, `iwatsuki_layout.json`, `cafe.json`, `StationBuilder*.cs`): sky 0.69, lanterns 1.7, 69 lamps, 7 Mixed, willow spot, light round windows 14 / 24, page 1024, café and station lamps |
| R5D-4, R5H-5 | done | WORLD.md: new helpers, table of checks, shaders, lamp kinds, triangle budget of U1-1 |
| R5D-5, R5D-6 | done | HUMAN_TODO.md: "Questions for you" (12) and "Look at these first" (10) at the top; playtest rows B1, B5, B8, B12, C1, D2, D4 follow round 3; details and small questions in part 2. Old numbers Q1 to Q17 kept, new Q18 to Q24 |
| R5D-7 | done | `CLAUDE_MD_PROPOSAL.md`: the real branch. CLAUDE.md is not touched |
| R5D-8 | done | DECISIONS.md, paragraph "Number blocks" only: 400 to 544 |
| R5D-9 | done | HANDOVER.md: `scenery.py --json` / `--missing`, and what it costs without a flag |
| R5D-10 | done | PLAN.md, GRAPHICS_LOOP.md: real file names, unwritten papers marked. `Tools/unity/zip_split.py` brought in from PR #20 (commit 9dc46c7d), byte for byte the same |

REVIEW_LOG.md: rounds 4 (29 findings) and 5 (36 findings) are counted from the JSON files.

## Proof

- Lamps, kinds and Mixed lamps counted by script from `iwatsuki_layout.json`; constants read from the C# files.
- Every file and every C# entry point named in the changed papers exists (script; the exceptions are marked as not written in the text).
- `zip_split.py` run on a made-up build: five files in five zips; with one file missing it stops with exit code 1.
- `check_credits.py` OK, `rebuild_all.sh --check` 141 generators, 0 FAIL, `check_secrets.py` OK before each commit.
- Not run: Unity, `verify_all.sh`, `test_all.sh`.

## For the integrator

1. Nothing to build. Conflicts are possible in HANDOVER.md and LIGHTING.md, if another package of round 5 writes there.
2. After the merge of all packages: `python3 Tools/fr_ledger.py` (LEDGER.md has no row of round 5 yet; running it adds them), then the state in REVIEW_LOG.md row 5.
3. If a package changes a number of LIGHTING.md, HUMAN_TODO.md or VISUAL_LOG.md (open arm R5V-1: section Q4; lamps of the closed café; prompts), change it there.
4. After the final run: `grep -rn "PLACEHOLDER(FR-final)" --include=*.md .`. The lines that wait for a number name the command that gives it; the blind votes, the pictures and the names of the zip files have to be written by hand.

## Seen on the way, not changed

- Row FR-511 says that `check_clearance.py` tests props against props. That code is in no tree I could read (the last commit of the script is 95fc30ba); WORLD.md says what the script does today.
- `lamp_g2_plaza_willow` is Mixed, but `BuildLamps` leaves it out of the test "at most four overlapping Mixed lamps". Harmless today, no other Mixed lamp stands there.
- The head comment of `IwWorldBuilder.Lighting.cs` still says lightmap pages of 512; the code uses 1024.
- The lamp field `fitting` (FR-456) is supported by `light_build.py`, no lamp uses it.
