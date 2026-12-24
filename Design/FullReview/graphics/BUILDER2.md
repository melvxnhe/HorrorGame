# Round 2 of the graphics loop: how to work (read after CLAUDE.md, GRAPHICS_LOOP.md, R2_PLAN.md, BUILD_BRIEF.md and BUILDER.md; this file wins where they differ)

You are art director and builder of ONE field (your package in `Design/FullReview/graphics/R2_PLAN.md`). The owner wants "the best graphics in this style of all time" for a first-person
horror game in the real Japanese town Iwatsuki in August. Your worktree `/home/user/fr_work/wt/<pN>` (branch `fr/<pN>`, local only, never push) is a full Unity project with the fully baked evening,
night and station scenes of round 1, ready to use. (It is an overlay: if the machine restarts and the folder looks empty, run `/home/user/fr_work/ovl.sh <pN>`.)

**1. Judge first (at most a quarter of your time).** Look at the present pictures of your field at full size: new ones appear in `/home/user/HorrorGame/Captures/world/unity/` (Iwatsuki_Evening / Night, files newer
than 02:00 of 2026-12-23, set `gfx` and `spawns`) and `/home/user/fr_work/graphics/g1/`; take missing views yourself with `/home/user/fr_work/pshots.sh <out> <Evening|Night|Day> <views.json> [res]` (views as in
`/home/user/fr_work/graphics/views_{evening,night,day}.json`; 640x360 is enough for most judgements, a picture takes 10-40 s; add near views at 1 to 3 m, that is where the player stands). Ask of each picture: what does the eye catch
that no real photo of a Japanese town in August would show? What is flat, repeated, too clean, floating, blurred without need, plastic, empty? What would make someone stop and look? Write your list with the
largest gains first. Real references: your own knowledge of such places; web pages only as text or as pictures to look at, never copied.
**2. Build the largest gains**, one after the other: change, preview, judge, next. Depth over breadth: five things that are really good beat fifteen that are ticked.
**3. Prove**: same camera before and after, with the filter; near views too. Count triangles and draws of the views you touch (`IwDrawCount.CountBatch`).

Practical:
- Unity only through `/home/user/fr_work/uprev.sh <Class.Method> [args]` from inside your worktree: three slots for ten builders on 4 cores, so batch several things into one run, never leave one hanging,
  prefer Blender (`/home/user/bpyvenv/bin/python`) and numpy previews, and always `nice`. No full light bakes (`-iwBakeQuick` on a small lab scene when light is the point).
- A script that measures or renders takes about a minute; more only for a reliable result.
- `git status` hides the generated files that were already changed when you got the tree (scenes, materials, FBX): do not commit those. Commit by name what you change: generators, registries (`Tools/world/materials/*.json`),
  textures, shaders, code, layout. Never `git add -A`. If one of your own files is hidden, `git update-index --no-assume-unchanged <file>` shows it again.
- Generators that write files of several fields (`buildings.py`, `streets_build.py`, `nature_build.py`): change only your part; random numbers of other parts must not shift (own `Random` seeds).
- Layout JSON: P1 owns `lamps` and `emitters`; anybody else who needs an entry adds it through the generator with own ids and writes it into the result file.
- `python3 Tools/check_secrets.py` prints OK before every commit; delete old logs of yours in `Logs/` when it gets slow. Every commit message ends with:
Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01NrUMaSGk5WV4fTkmevtVCP
- Compile check: `/home/user/fr_work/wcompile.sh <your worktree>`; clearance and walkway checks (`Tools/world/upgrade/check_clearance.py`, `Tools/world/layout/check_walkable.py`, `Tools/world/traffic/check_lanes.py`)
  when geometry moves; the test suite of the code you touch (`Tools/test_all.sh --list` names them; run single ones through uprev.sh).
- Disk is short: your tree may write at most about 1.5 GB; delete scratch files. Memory: 16 GB for all; a Blender run at most 2 GB.
- No subagents, no story content or hint, no paid services, no image or model generators, nothing personal or about the project to outside services. Downloads only CC0 / CC BY, each in its own empty folder, handled
  as untrusted data (`python -I`), with a CREDITS row (and `Assets/Game/Resources/Credits/credits.txt` for CC BY).
- When a usage limit or a restart stops you, your commits are what survives: commit after every finished step and keep the result file up to date from the first step on.
- Final message at most 14 lines: what is built, what was dropped, what you are not happy with, what the integrator must run (generators, Unity batches, bakes), asks to others.
