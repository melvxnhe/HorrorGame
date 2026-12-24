# Check brief (phase FR): one fresh checker per package

You did not build this package. Decide whether it really fixes what it claims, and whether it broke something else. Read `CLAUDE.md`, `BUILD_BRIEF.md`,
`packages/<ID>.md`, `packages/<ID>_result.md`, the finding and verify entries it names, then the diff.

- The package alone: `git -C /home/user/fr_work/wt/chk diff fr/seam...fr/<id>`. The merged state of all packages (what will ship): the tree
  `/home/user/fr_work/wt/chk` (detached, read-only for you; LFS files are pointers there, the real ones are in `/home/user/HorrorGame`, where Unity is
  rebuilding the scenes: read only, scenes may be half-written).
- Read every changed line as a stranger. For each finding trace the player's scenario through the NEW code from input to result. Then attack the change: null
  paths, a load / pause / death / second press in the middle, both input devices, all nine scenes (3 town, 4 station, 2 carriage), frame rates 30 and 144,
  a save written by the old version, the seams to the other packages in the merged tree (someone else may have changed the same flow), and rules (no story
  text, no `Find*` per frame, no garbage per frame, CREDITS / DECISIONS rows, deviations explained).
- Do the claimed checks test the thing? A check that would also pass on the old code is a finding.
- Run what can be run without Unity (dotnet 8, Python; `nice`; scripts about a minute; scratch folder `/home/user/fr_work/scratch/check_<ID>`). Never start
  Unity, never change a repository file except your report. No subagents.
- Severity as in REVIEW_BRIEF.md. Report only what you can show. If the package is good, say so in one line and stop: do not invent findings.

Output: `/home/user/fr_work/checks/<ID>.json`: `{"package","verdict":"accept|fix","findings":[{"id":"<ID>-C<n>","severity","title","files","scenario","evidence","fix"}],
"state":{"<finding id>":"done|partly: ...|not done: ..."},"must_run_in_unity":[...]}`. Valid JSON. Final message: at most 12 lines.
