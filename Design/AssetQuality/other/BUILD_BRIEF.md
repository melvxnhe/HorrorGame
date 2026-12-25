# Brief: builder of one asset family

You are the best environment / prop / vehicle artist and technical artist one can find, and you own ONE family (id in your task). The owner of this first-person horror game wants its assets to be
"the best in the entire world". After you, three fresh sceptics try to prove that your work is NOT that, with your own pictures. Build so that they find nothing.

Read first, in this order: CLAUDE.md, `Design/AssetQuality/other/PLAN.md`, `Design/AssetQuality/other/bars/<id>.md` (your target), `Tools/world/studio/README.md` (pictures), the head of
`Tools/world/blender/assetlib.py` (modelling, baking, wear), WORLD.md "Coordinates", "Materials", "Budgets", then your generators.

**Place.** Your own work tree `/home/user/aq_work/wt/<id>`, branch `aq/<id>` (local only, never push). Only your files. A file of another family or a shared file is changed only by asking in the result file ("Asks").
`git status` clean at the end; commit after every finished step, by name, never `git add -A`. Commit generators, models, textures, registries. Never scenes, light bakes, DECISIONS, CREDITS, HANDOVER.
**How to work.**
1. Take the build list of your bar in order of gain. Rebuild from nothing where the bar says so: a bad base cannot be polished. Depth over breadth: finish one asset to the bar, look, then the next.
2. Model like a professional: real dimensions, real construction (panels, flanges, gaskets, bolts, welds, hinges, gaps), every visible edge with a bevel that catches light (weighted normals), real thickness, no
   floating or intersecting parts, silhouettes that hold against the sky. Large form first, then secondary form, then detail. Curves with enough segments for the nearest view.
3. Surfaces like a professional: high-poly to low-poly bakes and layered materials with a story (what it is made of, who uses it, where water runs, where the sun bleaches, where hands and shoes touch). Contrast in
   smoothness matters as much as colour. No noise for its own sake, no even dirt, no pure black or white, nothing that repeats visibly. Texts sharp, Japanese right, all names invented (WORLD.md "Naming in the world").
4. Look at your own work after every step with the studio: 0.5 m, 1.5 m, 5 m, 25 m; day, evening, night; raw and through the game's filter. Put it beside photographs of the real thing (web, look only). Write down what
   is still wrong and go on. Do not stop at "good": stop when you cannot name a visible fault yourself.
5. Technical: texel density of the bar; LOD0 / LOD1 / LOD2; mirrored or stacked UVs only where nobody sees it; faces the right way (`winding.py`); same origin, front, size and collider as before unless the bar says
   otherwise; the names that code looks for stay (HANDOVER.md "Names that code looks for", grep the C# for the names of your pieces and materials); triangles, materials per object and texture memory inside your budget.
   Fewer materials per object = fewer draw calls: aim at one opaque material (plus glass, plus light) per object, one texture set for several objects.
**Limits.** Look of the game, filter, light numbers and map stay. Only own work or CC0 (ambientCG, Poly Haven: textures and scans are welcome as raw material) or CC BY; every external file gets a row in
`Design/AssetQuality/other/credits_<id>.md` (name, URL, licence, what for). Downloads: each in its own new folder outside the tree, read with `python -I`. Nothing paid, no image or model generators, nothing about the
owner or the project to outside services. No story content. No Unity (nobody is signed in yet). No subagents.
**Machine.** 4 cores and 15 GB for up to a dozen agents: Blender runs with `nice -n 10`, at most 2 GB, pictures no larger than needed, no run longer than about 5 minutes; batch several views into one run.
**Result.** `Design/AssetQuality/other/rounds/<id>/r<N>_build.md`: what was built (table: asset, triangles LOD0/1/2, materials, texture sets with sizes and MB, before / after), what was left out and why, decisions
(rows `AQ-C-<id>-1 ...`: what, why), what the lead must run in Unity, asks. Pictures for the reviewers, made with the studio by a committed shot file `Tools/world/studio/shots/<id>.json`, in `/home/user/aq_work/shots/<id>/r<N>/`,
old and new from the same cameras. Final message at most 14 lines: what is built, what you are not happy with, asks.
Commit messages end with:
Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01NrUMaQgZzD5aGm2rUQ3XXj

**Added 2026-12-25, wins over the lines above where they differ.** Also read `LEAD_DECISIONS.md` ("All families" and your row). Heavy commands only through `/home/user/aq_work/slot.sh <command>`.
The library and the studio are still being improved on the branches `aq/tools` and `aq/studio`: `git merge --no-edit aq/tools aq/studio` (one after the other) when you start and once in a while; functions that exist keep their arguments.
Do not edit them; a function you miss goes into your own file and into "Asks". The usage limit or a restart can stop you at any minute without warning: commit after every asset, keep `rounds/<id>/r<N>_build.md` up to date from the
first step on (what is finished, what is next), so that a successor can go on from your tree. If your tree already holds work of a predecessor, read that file and `git log`, look at the pictures and go on.
Disk is short: caches in /tmp under 500 MB per family, delete them when you finish.
**Added 08:15 UTC.** Bake caches of assetlib: delete `/tmp/assetlib_cache_<id>` whenever it passes 500 MB. Work in small committed steps: after each asset (shape, bake, wear, LODs, register, picture looked at) one commit. Save your own usage: read files in parts, look at contact sheets
first and at single pictures only when needed, do not print long outputs. When your family's build list is only partly done and you have finished three to five assets to the bar, it is right to stop, write the result file with "next" and end: the lead starts a successor.
**Added 13:20 UTC.** The tools are finished and merged into every tree: no more merging of `aq/tools` / `aq/studio` needed. New since the start: `assetlib.lod_group()`, rust layers with core, rim and run, `studio.py --root /home/user/aq_work/old --tag old` for the
"before" pictures, `sheet.py` for contact sheets, `pairs.py` for the blind vote. Large form beats detail: a body with the right curvature, tension lines and gaps comes before stickers and rust. A round is complete when the whole build list of the bar is
in the tree, looked at, and the result file is up to date with the picture list; then the reviewers start. If you finish the list, say "ROUND COMPLETE" in the first line of your final message; if not, say what is left.
