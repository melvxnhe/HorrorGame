# Round 1: packages and shared contracts

Every builder: read [BRIEF.md](BRIEF.md), [PLAN.md](PLAN.md), [MODULES.md](MODULES.md) (contracts of the generator, exact), your research file in `research/`, `research/COMPETITION.md` (sections 2 to 4), and the
points of your family in `rounds/r0_sceptic_realism.md` and `rounds/r0_sceptic_craft.md`. The sceptics beat us in all eleven families: **boxes with lids, blind walls, grey-card windows, one window everywhere, flat plain
paints on 75 % of the triangles, vertical barcode dirt, landmarks as blockouts.** Polishing does not repair that: rebuild.

## Packages

| Package | Builder of | Owns (nobody else edits these) |
|---|---|---|
| P0 | the material of all small parts | paint atlas in `bldg/core.py` (section "mesh builder"), new `bldg/shade.py`, new shader `Assets/Iwatsuki/Shaders/IwHousePart.shader`, new pictures `Bldg_Finish*` |
| P1 | F1 house forms, type A | `bldg/house.py`, new `bldg/forms.py`, `era_of` in `core.py`; `bldg/yard.py` except the garden walls |
| P2 | F2 walls | `bldg/walls.py`, `bldg/marks.py`, `bldg_tex/walls.py`, new shader `IwHouseWall.shader`, new looks file `looks/x_buildings.json` (others send their rows to P2 in their report) |
| P3 | F3 roofs | `bldg/roofs.py`, `bldg_tex/roofs.py` |
| P4 | F4 windows | `bldg/windows.py`, `window_rims.py`, `bldg_tex/windows.py`, `win_things.py`, shaders `IwWindow`, `IwWindowRim` |
| P5 | F5 shops, types C and D | `bldg/shops.py`, `bldg/signs.py`, `shop_rooms.py`, `bldg_tex/signs.py`, `shop_textures.py`, `store_textures.py`, shaders `IwShopRoom`, `IwShopPane` |
| P6 | F6 blocks, types E and F, scaffold | `bldg/blocks.py`, `bldg/scaffold.py` |
| P7 | F7 types B and J | `bldg/boxes.py`, `bldg/sheds.py` |
| P8 | F8 doors, balconies, fittings | `entrances.py`, `bldg/balcony.py`, `bldg/fittings.py`, `bldg_tex/fittings.py`, `door_textures.py` |
| P9 | F9 far town, landmarks | `backdrop_kit.py`, `bldg/backdrop.py`, `bldg/landmarks.py`, `bldg_tex/facade.py` |
| P10 | F10 café shell | `cafe_facade.py`, wall, floor, ceiling and window parts of `cafe_geo.py`, the shell's textures in `Tools/world/textures/cafe.py` |
| P11 | F11 stations | new `Tools/world/station/shell_*.py` (Blender) and their FBX, `station_surfaces.py`, wall / roof parts of the C# builders |

Thread C builds a new **AC unit, water heater, meters** and a shared **garden wall** function: keep the positions, spend no time on their form (P8, P1). Everything else on a house is ours.

## Contracts already in the code (today without effect or with today's look: the owner fills them, everybody may use them now)

- `CTX.era`: building period of the current building, one of `s40 s50 h1 h10 r1` (`core.PERIODS`: 1970, 1980, 1990, 2002, 2017). Everything on a house belongs to that time or was put on later.
- `core.compass(F)`: bearing a facade looks to. South gets the large windows, the balcony and the laundry; north gets algae and rain.
- `M(..., finish="galvanised")`: what a plain paint is made of (`core.FINISHES`). Give every plain paint you use a finish; P0 turns it into relief, gloss, wear and corner shade.
- `window(..., kind=, era=None (= CTX.era), hisashi=, screen=)`: kinds `sash` (waist-high 引違い), `floor` (掃き出し, to the floor), `small` (high, narrow), `frosted` (bath, toilet), `louver` (ジャロジー), `bay` (出窓), `fix`, `slit`.
  `hisashi` = depth in metres of a small roof over it (None = P4 decides by period, 0 = none), `screen` = False to leave the insect screen out. The clear opening stays `w` x `h`, middle `a`, lower edge `z`.
- `balcony(..., kind=)`: `alu` (added aluminium kit on posts), `steel` (older steel, on brackets or posts), `box` (cantilevered with a closed waist wall), `inset`, `slab` (flats, concrete). None = P8 decides by period and wall.
- New roof parts P3 offers and P1, P5, P7 call: `pent_roof(mb, F, a0, a1, z_wall, depth, pitch, mat, ends=(True, True), corner=None, gutter=True)` = a lean-to roof against facade `F` (下屋, 庇): top edge at `z_wall` on the wall, falling
  `depth` outwards, with eave, soffit, flashing on the wall, gutter; `gable_roof_on(mb, x0, x1, y0, y1, z_eave, pitch, axis, mat, wall_mat, ...)` = a pitched roof over any rectangle of the plan, that may meet another roof.
  Until P3's version is merged, P1 / P5 / P7 use a plain stand-in of the same name and arguments in their own module, marked `# stand-in until P3`, and the integrator removes it.

## What a round-1 result must be

1. The family is **rebuilt to the research file**, not patched: the ranked faults of the research file and of both sceptics that belong to you are gone, worst first.
2. Seen from 2 to 3 m, 8 m and 30 m, by day, in the evening and at night, with and without the filter, in the house lab, beside photographs.
3. No two neighbours look alike; nothing repeats within one look down the street.
4. Budget: write triangles per building before and after (`bldg_budget.py --compare`). A near house may cost up to 1.8 times today's triangles **when its small parts are in `_detail`** (it will end at about 40 m). Textures: P0 16 MB, P2 14, P3 6, P4 8, P5 8, P9 5,
   P10 3 (in Unity's count, new minus removed), the others none.
5. `bldg_hash.py --ref=<your start commit> --list` shows changes only where you meant them; `buildings_zfight.py`, `winding.py` on a trial export, `check_houses.py` pass for your part.
6. Your own honest list of what a sceptic will still find.

**A usage limit can end you without warning.** Commit after every finished step (your files only). Keep `/home/user/bq/out/<package>/PROGRESS.md` up to date from the start: what is done, what is next, what you learned. If that file already exists when you
begin, an earlier builder of the same package was cut off: read it and the branch's log, and go on from there.

## Second start (2026-12-25, 08:20 UTC): two waves

All builders were ended by a usage limit after 35 minutes. Their state is committed on their branches (`State at the interruption ...`) and the newest house lab is merged into every worktree.

- **Wave 1, the kits:** P0, P2, P3, P4, P8, and P9, P10, P11, which stand alone. **Wave 2, the houses made from the kits:** P1, P5, P6, P7, after the integrator has merged wave 1, so that they judge the real result and not stand-ins.
- **Go on from your PROGRESS.md; do not start again and do not read everything again.** Read: PROGRESS.md, `git log --stat bq-base..HEAD`, your own files, BRIEF.md, this file, then only the sections of the research and sceptic files that you need for the step at hand.
- **Always deliverable:** every commit must build the whole town without an error. First bring what is there to a state that works from end to end (one honest picture of each kind of part), commit, then improve worst first. A half-finished redesign is worth nothing when a limit ends you.
- Aim to finish within about 60 to 80 minutes. Stop when the list of round-1 requirements is met and write down the rest; round 2 comes anyway.
- You may merge another builder's branch for a finished kit (`git merge bq/p3` = roofs) when you need it for judging; never edit files of another package.
- Generated pictures of your own textures stay uncommitted, but the generator that makes them must be committed and must be called by `buildings_textures.py` (or `cafe_build.py` / the station tool), because the integrator only runs those.
