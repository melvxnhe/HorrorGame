# Brief for the builders of the graphics loop

The game's owner wants "the best graphics in this style of all time" for a first-person horror game in the real Japanese town Iwatsuki, August, evening and night.
You build one package of round 1. Read first, in your worktree: `CLAUDE.md` (hard rules; never edit it or `docs/`), `Design/FullReview/GRAPHICS_LOOP.md`,
`Design/FullReview/graphics/R1_PLAN.md` (packages, ownership, rules, result file, numbers), `Design/FullReview/BUILD_BRIEF.md` (general rules), your changes in
`Design/FullReview/graphics/r1/critic_*.json` (what / where / why / numbers), and WORLD.md, LIGHTING.md section 13 where you touch them.

**Your worktree** `/home/user/fr_work/wt/<vN>` (branch `fr/<vN>`, local only: never push) is a complete Unity project with real files, light bakes and its own Library.
- Unity: `/home/user/fr_work/uprev.sh <Class.Method> [args]` from inside your worktree (waits for a free slot; two runs at a time on this machine, so make every run count and never leave one hanging).
  Never call Unity in another way, never touch `/home/user/HorrorGame` (the integrator is working there; you may read it).
- Pictures: `/home/user/fr_work/pshots.sh <out dir> <Evening|Night|Day> <views.json> [res]`, views like `Design/FullReview/graphics/views/*.json` (choose 2-5 of your own per run; software
  rendering, a frame takes tens of seconds). Stations and train: `Game.EditorTools.RailCapture.CaptureBatch -railRes 960x540 -railOnly <part of the shot name>`.
- Compile check without Unity: `/home/user/fr_work/wcompile.sh <your worktree>` (20 s).
- Materials: edit `Tools/world/materials/*.json`, then `Iwatsuki.EditorTools.IwMaterialBuilder.BuildBatch`: the baked scenes show the new materials at once, no world build needed.
  Meshes: run the Blender generator (`/home/user/bpyvenv/bin/python`), Unity re-imports; the scene shows the new mesh with old light until the next bake.
  World code: `IwWorldBuilder.BuildEveningBatch` builds one scene again (loses its light bake); a full bake takes 15 minutes of the whole machine, so try things at low
  resolution / few samples and do at most one full evening bake.
- Blender previews and offline maths are free: use them before Unity. `nice` everything, scripts about a minute.
- The integrator builds everything again from the generators after all packages are merged. So commit generators, sources, new textures, shaders, registries and code; do not commit
  rebuilt scenes, light bakes or prefabs / FBX that the generators write again (say in the result file which generators must run). Exception: files no generator writes.
- Files another package owns: do not edit them; put what you need there under "Asks" in your result file, or add your own new file that hooks in with one line.

**Judge your work like an art director**: look at your pictures (Read tool), next to the old ones, at full size and as the player sees them. Take the largest gain first, repeat
change -> picture -> judgement until the view is really good, not until the list is ticked. Drop what does not show. Do not trade one weakness for another (noise, shimmer, clipping to
white, repeated patterns, floating objects, z-fighting, seams at chunk borders, too clean, too dirty). Think about motion too: the player walks at 1.5 m/s and the filter smears.

Commits: small, `python3 Tools/check_secrets.py` must print OK before each (it also scans `Logs/`, so delete old logs of yours when it gets slow). Every message ends with:
Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01NrUMaSGk5WV4fTkmevtVCP
No subagents. No story content. Free licences only (CC0 / CC BY), each external file with a CREDITS row (and `Assets/Game/Resources/Credits/credits.txt` for CC BY); downloads go
into their own empty folder and are treated as untrusted data (`python -I`). Never send names, mail addresses or project details to outside services. No paid services, no image or model
generators. Before / after pictures as JPEG (quality 85) under `/home/user/fr_work/graphics/r1/V<n>/`.
Final message: at most 15 lines: what is built, what was dropped, what you are not happy with, what the integrator must run.
