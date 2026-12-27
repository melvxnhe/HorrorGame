# Family S: shrubs, hedges, conifers

**Round 2 is running (19:00): all 38 pieces rebuilt from one state (texture set packed anew), see "Round 2" at the end when it is done; the text below is round 1.**

State 2026-12-25, 14:45: **round 1 finished, the family is whole** (pictures, 36 pieces, places, kit list from one state of the code). Show folder `/home/user/pw/show/shrubs/` (README.txt there). Work folder `/home/user/pw/work/shrubs/`:
`b.sh` = bench into `t/`, `go.sh Piece,Piece|hedge|juniper|pine|shrub|wall|all` = build and kit list, `pl.py` = places (after every build of wall shrubs: scale = height / model height), `levels.py` = brightness and cover of every change of level from four sides,
`cams.py` = a street camera for every plant of the family, `view.py cell ...` = enlarged atlas cells, `show.sh` + `show2.sh` = show pictures.

## How it works
- `Tools/world/plants/tex_shrubs.py`: one set `Plant_Shrubs` 2048 x 1024 (5.3 MB both files, limit 5.5). Leaf cells (real leaves), shoots photographed from the SAME templates that the meshes use (`SHOOTS`), juniper sprays, needles, bark, brown inside, web.
- `Tools/world/plants/pl_shrubs.py`: a plant = one list of shoots, equal in all levels. Level 0 = leaf by leaf (folded kite, 2 triangles), level 1 = one photograph a shoot, level 2 = one photograph for a handful.
- Two materials: `IW_Plant_ShrubLeaf`, `IW_Plant_Conifer`; stems use bark strips of the same set: one draw call a plant.
- Dark inside: `dark()` sets openness 0 and turns the normal down (black in every light), `lift()` raises the openness of what is left, `shade()` takes light from the second row of leaves, `tilt()` turns the normals of a clipped face to the sky.
- `tex_shrubs.py` without names packs the sheet anew: every piece must be rebuilt after it. With names it redoes only those cells; near leaves are the cells `species_a/b/s`, photographs `species_f0`: name both.

## What stands (triangles near / middle / far; limit 8000 / 2000 / 300; levels at 12 / 30 / 120 m)
| Piece | Triangles, largest | Places |
|---|---|---|
| `Tree_Hedge` A-D photinia, E-G inutsuge, H-J sasanqua, K-L privet | 7976 / 1806 / 282 | 12 of the layout, 5 of them single pieces |
| `Tree_JuniperColumn` A-E (C half dead) | 7284 / 1426 / 266 | 5 (the row at the start) |
| `Tree_PineNiwaki` A-C | 7528 / 1826 / 266 | 16 |
| `Tree_Shrub` A-I: kinmokusei, sasanqua, tsubaki, privet, yatsude, aoki, oleander, nandina, azalea | 7994 / 1920 / 298 | 8 of the layout (001-014 are drawn by the mound) |
| `Plant_Aoki` A-C, `Plant_Yatsude` A-C, `Plant_Nandina` behind walls | 5684 / 1700 / 264 | 32, `Assets/Iwatsuki/Layout/plants/shrubs.json` |

36 pieces, 25 MB of FBX. The old shrubs of `nature_border.py` are off (`CARD_SHRUBS = False`). `check_clearance.py`: PASS (it reads the layout; the 32 places of `shrubs.json` are not in it).

Brightness against main at 3 m (new : main): hedge 0.97 day / 1.38 lamp / 1.36 lantern; junipers 0.94-1.06 / 1.36-1.40 / 1.35; pine 1.08 / 1.45 / 1.34; shrubs 0.96-0.99 / 1.17-1.25 / 1.12-1.20 (aim: day 0.9-1.1, lantern 1.0-1.4).
Changes of level (four sides, day and evening): near to middle within 16 %, middle to far within 10 % for most; largest left: `Tree_Hedge_H` +28 % and `Tree_Hedge_E` +21 % in the evening at 30 m (mean 1.5 of 255 there).

## Own disproof
Round 1, found and repaired: far levels jumped (privet hedge -42 % by day, box +22 to +32 %, junipers +22 %, kinmokusei -24 %, pads and fans 18 to 38 % too small); the ends of single hedge pieces were black holes (the dark sheets of the inside stood out of them).
Round 2, in the town: the aoki behind walls were thinner and lower than main's row of leaves over the coping: more canes, all of them up to the top, wider along the wall, less dark. Now fuller than main in the same view (`evening.png`, `main_evening.png`).

## For the lead: a decision, 4 lines in `variants.py` (not my file, so only prepared)
`/home/user/pw/work/shrubs/variants_turn_by.patch` (`git apply` it, then `build.py --merge`, `variants.py`). Without it:
1. **All 12 hedges stand across their line**, like slices (main has the same fault): the layout gives the bearing ALONG the boundary, the piece is long across its front. The pieces cannot be turned instead: the scenery at the railway (`station/scenery_world.py`) uses them along X.
   See `hedge_yard_today.png` / `hedge_yard_patched.png`.
2. **Only 4 of the 9 shrubs are ever seen** (kinmokusei, sasanqua, tsubaki, privet): shrubs keep the layout's number unless they are twins. With it each of the 8 places takes its species (oleander, nandina, aoki too).
Tried on a copy: 0 twins, only the 12 hedges and 6 shrubs change. In the yard at (-7.7, -74) the hedge then runs unbroken about 1 m in front of a back door: look whether that is wanted.

The patch, in case the work folder is gone:
```diff
@@ yaws()
-    return [...the list of bearings...].get(how, [0.0])
+    more = next((float(t[p.lay[k]]) for k, t in (kinds.kinds[p.kind].get("turn_by") or {}).items() if p.lay and p.lay.get(k) in t), 0.0)
+    return [(y + more) % 360 for y in {...the same...}.get(how, [0.0])]
@@ solve()
-        move = [p for p in own if not lone or any(is_twin(p, q, d) for q, d in p.near)]
+        move = [p for p in own if not lone or p.wish and p.piece not in p.wish or any(is_twin(p, q, d) for q, d in p.near)]
@@ source_hash(): add "turn_by" to the list of keys
```

## Still weaker than the best
- Large aoki leaves have straight edges at 0.6 m (four triangles a leaf). A player who stands at a garden wall is under 1 m from those behind it.
- Junipers at 0.6 m in the bench: single sprays seen from their edge look like strips of paper. They stand 0.95 m behind the fence at the start, so a player can come that close; looked at from there by day and in the evening
  (`junipers_close.png`) none is seen and they beat main clearly. The half dead one covers the porch lamp from straight in front of it (main's tree leaves it free).
- Under one cool lamp all greens are close to each other; gloss of waxy leaves hardly shows (probe light has no direction).
- In the evening junipers and pines in the shade are black outlines, no better and no worse than main's.
- Spider webs exist as a cell and a function (`webs()`), but every hedge has `web` = 0 (set before my part, reason not written down); not tried again.
- Fans of yatsude and nandina cover 20 to 25 % less from 30 m on.
