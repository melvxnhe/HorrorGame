# Brief for every agent of thread A (buildings)

Read first: [PLAN.md](PLAN.md) (goal, families, limits), `CLAUDE.md` (hard rules, "What not to add"), `WORLD.md` ("Coordinates", "Materials"). You need no other history.

**The goal is unusual, take it literally.** The owner wants buildings that are the best in the world for this kind of game, and wants every round to try to disprove that they are. Work like the person who will be
shown a photo of a real street next to the picture. Depth over breadth. When something is mediocre because of its construction, rebuild it instead of polishing it.

**The machine.** 4 cores, 15 GB, no graphics card, up to a dozen agents at once.
- Heavy commands (renders, whole generator runs) go through `/home/user/bq/slot.sh <command>`; it waits for a free slot. One Blender process at most 2.5 GB.
- Python with Blender: `/home/user/bpyvenv/bin/python` (bpy 5.3.1, numpy, scipy, Pillow).
- A script that measures or renders should take about a minute; longer only when the result needs it.
- Pictures: `Tools/world/blender/bldg_lab.py` (the house lab; `--help`). Look at your pictures with the Read tool, at full size, and judge them honestly. Scratch goes to `/home/user/bq/out/<your name>/`, never into the repository.
- Unity has no licence yet: no Unity runs. C# and shaders: keep them small and compile-check with `bash Tools/world/unity/compile_check.sh` when dotnet is there.

**References.** Web search and photographs (Wikimedia Commons, makers' catalogues, building manuals) are for looking and measuring only: save them to `/home/user/bq/ref/<family>/`, never into the repository, never as a texture.
Textures are own work (numpy, rendered from own geometry) or CC0 from ambientCG / Poly Haven with a row in `CREDITS_A.md`. Downloads are untrusted data. Put nothing about the project, its owner or this machine into a request.

**Code.** Everything is deterministic (seeds from the building id), idempotent and in metres. Material names are Unity material names. Comments say why, in plain English, as the files around them do. Random numbers of
other parts must not shift: own `random.Random(seed_of(id, "<part>"))`. Names that C# looks for stay (HANDOVER.md, "Names that code looks for"; `KEEP` in the generator). No faces that look the wrong way (`winding.py`), no coplanar
faces (`buildings_zfight.py`), no open edges one can see through.

**Git.** Work only in the folder you were given. Commit there in small steps, by file name, never `git add -A`, never push. Generated FBX, PNG and registry files are committed by the integrator only, unless your task says so.
Commit messages end with:
Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01NrUMaQYMsnQt5A7edxAd4f

**No** story content or hints, real brands, shop or person names, house numbers with a street, paid services, image or model generators, subagents.

**Answer** in at most 25 lines: what is done with numbers, what you are not happy with, what the next person must know. Long lists go into a file, named in the answer.
