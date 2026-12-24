# Build brief (phase FR)

You are the only builder of one package. Your package file (`Design/FullReview/packages/<ID>.md`) lists your findings, your files and the seams to the
others. For every finding read both entries: `findings/<NN>_*.json` (what is wrong) and `verify/<NN>_*.json` (what a second agent proved, and the
corrected fix: where the two differ, the verify entry wins). You may find a better fix than both; then build that and say why.

## Where you work
- Your own git worktree (path in your prompt), branch `fr/<id>`. Never write into `/home/user/HorrorGame` (Unity runs there) or another worktree.
- `Captures/` and `docs/` are not checked out. Binary files are LFS pointers unless your prompt says otherwise: never open, copy or commit one as if it
  were the real file. Real content for reading is in `/home/user/HorrorGame`.
- Commit on your branch in small steps, clear messages, trailer lines exactly:
  `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_01NrUMaSGk5WV4fTkmevtVCP`.
  `python3 Tools/check_secrets.py` must print OK before each commit. Never push, never merge, never rebase, never touch another branch.

## Ownership
- Change only the files (or methods) your package owns. Need something elsewhere? Write it under "Asks" in your result file; do not do it.
- Test suites: add checks to the suite named in your package. If another package owns that suite, put your checks in one own region
  (`// ---- FR <ID>`) at the end of the class plus one call line, so that merges stay clean.
- Tracking files (`HANDOVER.md`, `CLAUDE.md`, `HUMAN_TODO.md`, `README.md`, `LOOK_LOG.md`, `AUDIO_LOG.md`, `LEDGER.md`): do not touch, write what they
  should say into your result file. `DECISIONS.md`: append rows only in the FR table, with your number block. `CREDITS.md`: package K only.

## Rules that bind every change
- `CLAUDE.md` hard rules. The look filter, its numbers and "What not to add" are fixed. No story text, no new story content. Walking speed, map geography,
  Unity version and pipeline stay. English UI and speech, Japanese in-world signs.
- Scenes (`Assets/**/Scenes/**`) are generated. Never edit or commit one. If a fix needs scene data, change the generator code and say in your result file
  exactly which batch method the integrator must run. Prefer runtime fixes that need no re-assembly when they are just as clean.
- No per-frame garbage, no `Find*` per frame, no `GetComponent ?? AddComponent` (Unity's fake null). Match the comment style and density of the file you
  are in. The smallest change that fully fixes the cause; no drive-by refactoring.
- New `.cs` / asset files need a `.meta` with a fresh random 32-hex GUID (copy the form of a neighbour's `.meta`).
- Every fix gets a check that fails without it, in the cheapest suite that can hold it. Say in the result file which checks you could not run.

## Checking without Unity
- `flock /tmp/fr_compile.lock nice bash /home/user/fr_work/wcompile.sh <your worktree>` compiles all 12 assemblies in about 20 s: must end with 12 x ok before every commit.
  (References are generous: do not use an assembly your asmdef does not reference; see `CLAUDE.md` audio rule 1.)
- Never start Unity. The machine has 4 cores and is shared: `nice`, one heavy process at a time, scripts about a minute where possible.
- Pure logic can be run with `dotnet` 8 or Python for real: do it for maths, queues, timetables, state machines.

## Loop
Build, then re-read your own diff as a stranger (`git diff fr/seam...HEAD`), look for: null paths, load during the action, pause, both input devices,
the rail scenes, the night / day town, a second press. Fix what you find. Repeat until a full read finds nothing. A separate agent checks you afterwards.

## Result
`Design/FullReview/packages/<ID>_result.md` (committed, at most 120 lines): a table finding -> done / partly / not done + how + check name; batches the
integrator must run, in order; asks to other packages; what a tester should look at; lines for the tracking files. Final message: at most 15 lines.
