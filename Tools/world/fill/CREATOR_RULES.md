# Creator rules (fill pass U2, lead)

Everything in `Tools/world/upgrade/CREATOR_RULES.md` (U1) still holds: own files only, no git, deterministic scripts, real sizes,
no brands/logos/plates/house numbers, materials through the registry (incl. "transparent", "night_only_emission"), `*_detail` objects
for small non-walkable meshes, free assets only (report URL + licence), small preview renders, keep public hooks and ids working.

U2 changes:
- Plan and kit names: `Tools/world/fill/PLAN.md`. Research: `Tools/world/fill/RESEARCH_U2.md` (written in round 1 in parallel; read
  it when it appears and use it in round 2).
- Report: `Tools/world/fill/<owner>_U2.md`, one section per round (what you made, tri counts, albedo means of new materials, known
  gaps). Renders: `Captures/world/fill/<owner>_*_r<round>.png` (<= 960x540).
- Brightness: new props and plants mid-to-light albedo (sRGB mean 0.35-0.6; dark only where the real thing is small and dark, e.g.
  tyres). Night light only as emission (`night_only_emission`), never new Light components.
- Budgets: small props <= 3 k tris LOD0; over 1 k tris also export `<Name>_LOD1` (<= 30 % of LOD0) in the same FBX. World chunk FBX
  <= 300 k. Whole world < 4.5 M.
- Rebuild order of the world (the lead runs the final one): layout (`build_layout.py`) -> buildings (`buildings.py`) -> streets
  (`streets_build.py`) -> nature (`nature_build.py`) -> `Tools/world/upgrade/check_clearance.py` -> `Tools/world/layout/check_walkable.py`
  -> `Tools/world/fill/audit_empty.py`. If you rebuild your own outputs, run your own script only; the others may be mid-edit.
- Four creators and a researcher share 4 CPU cores now. Blender previews small; no whole-world preview more than twice per round.
- Unity is not run by creators. If your kit needs something new in the Unity builder (a new registry field, a new kind), say so in
  your report; the lead adds it.
