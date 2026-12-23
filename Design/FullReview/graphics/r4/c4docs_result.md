# c4docs: the papers before the final light

Row FR-605 (606 and 607 not used). No Unity, no scene, no change of behaviour. The aim: a new session reads the truth. Costs nothing in the picture.

## 1. Known stale places

| Place | Cause | Change | Proof |
|---|---|---|---|
| HANDOVER.md, test suites | `smalllife` became a suite, the text stayed at 22 | 23 suites and 4 long ones; exit codes of `verify_all.sh`: 0 = all passed, 1 = a step failed, 2 = nothing failed, but steps could not run | counted from `Tools/test_all.sh --list` by `check_docs.py`; the codes read in the script |
| HANDOVER.md, rows of phase R | later rail rows were missing | FR-525 to FR-528 added; the ranges of W, C, T, TL, BK, CR and SC checked against DECISIONS.md too | every FR row that a paper names must exist (`check_docs.py`) |
| VISUAL_LOG.md, Q4 | it told of the arm in one piece | arms in three parts (FR-520 to FR-523), triangles of bike and scooter, the two rests of FR-522; new parts "Repairs of review round 5" and "Picture check before the final light" | `../../packages/r5arms_result.md`, `../../checks/C4_*.json` |
| LIGHTING.md, closed café | written before FR-513 and FR-532 | which lamps burn after 22:00 and with which factors; how a lamp glows that the player turns on | the four factors are compared with the code |
| REVIEW_LOG.md, round 5 | "in work" | all 36 repaired (integrator 11, five packages 25); the new test rows compiled but had not run in Unity; new row for the picture check: 55 points | counted in the twelve and the seven JSON files |
| `IwWorldBuilder.Lighting.cs`, head comment | pages of 512 and a Realtime sun, both long gone | pages of 1024, Baked sun and moon in the evening and at night, table of densities. Comment lines only | `git diff`: every changed line begins with `//` |

## 2. Fresh eyes on five papers

- **New: `Tools/check_docs.py`** (FR-605, one to two seconds, last step of `verify_all.sh`). It reads 15 papers: every file, link, C# entry point, option, suite, rebuild step and FR row they name must exist, and 16 groups of numbers must be those of the code. Lines with PLACEHOLDER or "not written yet" are skipped. First run on the old papers: 5 real faults; a paper with wrong lines made on purpose: 12 of 12 found. It judges names and numbers, not sentences.
- **LIGHTING.md** 676 -> 467 lines: sections 9, 10 and 12 (Look Lab, superseded) moved word for word to the end of `Design/HANDOVER_HISTORY.md`; the numbers of the sections stay.
- **WORLD.md:** folders that never existed and a git rule of phase W taken out; the lists of allowed layout values equal those in the data; two new checks in the table.
- **HANDOVER.md:** state of phase FR, one list instead of three about the picture, new points about the rider's body, ground and stations.
- **HUMAN_TODO.md:** real name of the option in A3, measured sizes in Q12, maps and drinks machines of 東岩槻 in C1 and C2.
- **CLAUDE_MD_PROPOSAL.md:** a list of the lines in CLAUDE.md that are out of date. CLAUDE.md itself is not touched.
- `Tools/README.md`, `Design/FullReview/PLAN.md`: names of files that did not exist.
- The seven reports of the critics are now in the repository (`../../checks/C4_*.json`), because the papers name them.

## A false alarm that no bake would have ended

`verify_all.sh` failed at its step `bake_links`, and HANDOVER.md said: rightly, until the scenes are baked. That was wrong. The scene that failed had been baked, and one object of 1,290 was "lost": `shutter_name`, the painted name on the roller curtain. It is out of the bake on purpose (commit 45215e18, lit by the probes), but `Tools/world/restore_cafe_ids.py` wanted a baked link for everything whose name begins with `shutter`. The step would have failed after the final bakes too, and with it the `checks` stage of `rebuild_all.sh`.
**Repair (commit 7a475f91):** the check leaves out what the assembler set to "light from probes" and not to static. **Proof:** all nine scenes PASS; with the link of `shutter_front_2` cut on purpose it still names that curtain. The file has no owner in the table of the packages.

## 3. and 4. For the owner

Drafts outside the repository: `/home/user/fr_work/pr_body.md` (50 lines) and `/home/user/fr_work/playtest.md` (15 points). Both have `PLACEHOLDER(FR-final)` where a result or a file name is missing.

## Checks

| Check | Result |
|---|---|
| `bash Tools/verify_all.sh`, the whole run with the new step, on commit 7a475f91 | exit code 0: all 22 steps PASS, none NOT CHECKED. The first full pass of this script |
| `Tools/check_docs.py` | 0 FAIL |
| `Tools/fr_ledger.py --check` | PASS, 314 rows |
| `Tools/rebuild_all.sh --check` | 141 generators, 0 FAIL |
| seven unit suites without Unity | PASS |
| `Tools/look_check.py Captures/evening/` | 32 of 32 PASS |
| `Tools/audio_levels.py --set IwBusSystem.fxGain=0.5` | PASS |
| `Tools/world/layout/check_ways_back.py --at 205 -49` | PASS; the known gap of 3 m in the south-west (CL-2) is still open |
| `Tools/world/restore_cafe_ids.py --check` | PASS after the repair below, 1,289 objects (before: FAIL) |
| `Tools/check_secrets.py` | OK before each commit |

**Not run:** anything in Unity, `test_all.sh`, a compile check after the comment change (every changed line is a comment).

## For the integrator

1. **Conflicts to expect:** the end of DECISIONS.md (every package appends there) and the head comment of `IwWorldBuilder.Lighting.cs` (belongs to c4lamps). For the comment take these lines, then what c4lamps added.
2. **Run `python3 Tools/check_docs.py` right after the merge of the seven packages.** Where c4lamps, c4sky or c4cafe turned a number, it names the line in LIGHTING.md or WORLD.md: change the paper. As a step of `verify_all.sh` it would otherwise stop the stage `tests` of the rebuild.
3. **VISUAL_LOG.md, "Picture check before the final light":** take out "(not written yet)" once the result files are there, and write per package before / now / left out / cost. REVIEW_LOG.md, last table row: "in work" becomes the result.
4. **The change in the head comment changes the stamp of the town scenes** (it hashes the scene code). The town is built again anyway.
5. After the final bakes fill every `PLACEHOLDER(FR-final)`: `grep -rn "PLACEHOLDER(FR-final)" --include=*.md .`, and the two drafts.
