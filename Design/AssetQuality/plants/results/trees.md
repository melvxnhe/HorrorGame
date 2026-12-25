# Plants: trees (family T)

State 2026-12-25: family built, two rounds of self-disproof done (ROUND1B). Work folder `/home/user/pw/work/trees/`, pictures `/home/user/pw/show/trees/` (README.txt there says how each was made).

| File | What it is |
|---|---|
| `Tools/world/plants/tree_grow.py` | shared grower: skeleton (limb, space colonisation, pipe rule), wood as one blended surface with collars at the forks, sprays, levels. The mound builder may import it |
| `Tools/world/plants/tex_trees.py`, `tex_trees_leaf.py` | `Plant_TreeBark` (9 bark columns) and `Plant_TreeLeaf` (66 cells: sprays and single leaves of 12 species, blossom, moss, lichen, web, litter) |
| `Tools/world/plants/pl_trees.py` | the pieces, their variants (`KINDS`) and trunk capsules (`TRUNKS`) |
| `Tools/world/plants/src/bark_*.jpg` | strips of five CC0 bark scans, made by `tex_trees.py --src` |

## Commands
```
/home/user/pw/heavy.sh /home/user/bpyvenv/bin/python Tools/world/plants/tex_trees.py [--bark | --leaf cell ...]     both pictures 1 m 45 s
/home/user/pw/work/trees/m.sh '*' | Tree_X,Tree_Y      meshes without the shared merge (= build.py --family trees --mesh)
/home/user/pw/work/trees/be.sh name <bench arguments>  bench picture work/trees/n/name.png and .jpg
/home/user/pw/work/trees/show.sh near day eve top      the pictures of show/trees
```
Prices in Unity terms: census.py --no-views.

## The pieces (limits: tree 16000 / 5000 / 1100 / 250, landmark 26000 / 8000 / 1600 / 350)
| Piece | What | Triangles by level | Height x width, m | Capsule, m |
|---|---|---|---|---|
| `Tree_StreetTree` | zelkova, grate | 15810 / 4974 / 1088 / 246 | 7.86 x 7.0 | 0.17 |
| `Tree_StreetTree_B` | flowering dogwood, grate | 15806 / 3234 / 1088 / 246 | 5.24 x 4.7 | 0.12 |
| `Tree_StreetTree_C` | crape myrtle in bloom, grate | 15806 / 4920 / 1088 / 246 | 4.94 x 5.0 | 0.24 |
| `Tree_StreetTree_D` | young ginkgo, grate | 15840 / 4134 / 1088 / 246 | 7.71 x 3.2 | 0.16 |
| `Tree_StreetTree_E` | cherry, grate | 14834 / 3942 / 1088 / 246 | 6.10 x 7.4 | 0.18 |
| `Tree_StreetTree_F` | zelkova 2 | 15776 / 4616 / 1088 / 246 | 7.53 x 6.2 | 0.16 |
| `Tree_StreetTree_G` | dogwood 2 | 15786 / 3290 / 1088 / 246 | 4.78 x 5.0 | 0.12 |
| `Tree_StreetTree_H` | cherry 2 | 15829 / 3876 / 1088 / 246 | 5.86 x 6.9 | 0.19 |
| `Tree_StreetTree_I` | crape myrtle 2 | 15790 / 4388 / 1088 / 246 | 4.76 x 4.6 | 0.24 |
| `Tree_GardenTree` | osmanthus cut to an egg | 15816 / 4970 / 1088 / 246 | 4.66 x 3.3 | 0.20 |
| `Tree_GardenTree_B` | crape myrtle, no grate | 15836 / 3912 / 1088 / 246 | 4.51 x 4.6 | 0.24 |
| `Tree_Cherry` | old Somei-yoshino, webworm nest | 23084 / 5442 / 1588 / 346 | 7.59 x 9.7 | 0.24 |
| `Tree_WeepingWillow` | willow of the plaza | 24806 / 6767 / 1588 / 346 | 5.54 x 6.9 | 0.32 |
| `Tree_Ginkgo` | ginkgo of 1896, props, suckers | 25780 / 7970 / 1588 / 346 | 19.42 x 13.2 | 0.95 |
| `Tree_Broadleaf_0` | large zelkova | 17104 / 5720 / 1588 / 346 | 12.81 x 12.6 | 0.34 |
| `Tree_Broadleaf_1` | camphor | 21280 / 7950 / 1588 / 346 | 13.36 x 13.6 | 0.45 |
| `Tree_Yard_Kaki` | persimmon | 10056 / 1945 / 1022 / 246 | 3.44 x 3.6 | 0.10 |
| `Tree_Yard_Maple` | maple | 11264 / 1668 / 998 / 246 | 3.12 x 3.6 | 0.08 |
| `Tree_Yard_Oak` | clipped oak | 11690 / 1764 / 812 / 246 | 3.59 x 2.8 | 0.12 |

Kinds: `street_tree` seven pieces in sets of a species, `crape_myrtle` two, `broadleaf` = persimmon, maple, oak (the six 2 to 3.2 m trees of the lots; were a 12 m tree at a fifth of its size). `Tree_Broadleaf_0/_1` keep their names for the mound.
Pictures: `Plant_TreeLeaf` 5.33 + 1.33 MB, `Plant_TreeBark` 2.67 + 1.33 MB = 10.67 of 11 MB. The census writes the 6.7 MB that the mound uses too on the mound's account (first in the alphabet).

## Answers to the lead's findings
- Trunks 16 to 30 cm (zelkova 28, cherry 30, ginkgo 26, dogwood 16) at model height; crowns 7 m wide on 7.8 m of height.
- Willow: every bough has a hem of its own, 1.4 to 2.1 m above the ground all round; half of the inner tresses hang as low and stand in the light of the ground spot; dome outline; leaning, fluted trunk with moss.
- Crowns by day: G / R 1.30 to 1.45, less sky sheen and dust; far cells keep their leaf contrast. Brightness to main at 5 m (aim by day 0.9 to 1.1, at a lamp 1.0 to 1.4): by day zelkova 1.08, dogwood 1.16, crape myrtle 1.11, young ginkgo 1.07, cherry 1.11, osmanthus 0.92, willow 0.92, old ginkgo 1.30, old cherry 1.24;
  dusk 0.96 to 1.32; lamp 1.21 to 1.45 (willow 0.97, old cherry 1.59); lantern 1.08 to 1.33 (willow 0.90).
- Change of level (day, bench `--lods`): at 16/20 m brightness within 10 %, cover within 7 %, outline shared 84 to 95 %; at 40/45 m 11 %, 11 %, 72 to 97 %. Yard oak at 16 m: cover +22 %. At 100/110 m the far level was up to twice as wide as the one before; it is corrected (young ginkgo +1 %, crape myrtle -1 %).

## Two rounds of self-disproof (photographs of `/home/user/pw/ref/`, views of the town)
1. Eye height: crape bark was a smear with angular kinks -> smaller patches with more contrast, finer rings below 2.3 m; side limbs showed an open edge at the fork -> first ring sits inside the parent; feet were clean and chunky -> moss that climbs from the foot, lichen, litter in the grate, deeper root ribs.
2. Town: crape myrtle beside the lamp was darker and thinner than main's, with a gap in the crown -> stem in the middle that carries the dome, own openness, larger bloom, near panicles of twelve tufts; the osmanthus looked shingled -> half of its sprays stand up from the cut face, 4,000 smaller ones instead of 2,700; tufts on the
   old ginkgo were single flat cards -> three sprays round one way out; the willow's inside was black at dusk -> inner tresses. Also: yard oak lost its lower crown in level 0 (denser), lichen was a pale paper shape (crumbs, darker).

## Tried and dropped
- Willow with more arches: over the limit (26,022 triangles).
- One openness for all species: hanging and clipped plants came out black at the lamps; each species has values of its own now (`light=` in `Plan`).
- Dust and sky sheen on the leaves: from 15 m the crowns turned grey-blue; yellow August leaves in the mean colour: autumn gold at the lanterns.

## Decisions
- The relief of the leaves is half as large as their colour (1024 to 2048) and the bark is 1024 wide on 2048 high, against "same size" of the contract: the filter smears to the side, rows stay sharp; saves 6.6 MB.
- `build_piece` in pl_common.py writes `trunk_radius` when a piece has `.trunk` (additive).

## Weaker than the best
- A blossom or leaf card nearer than 0.6 m still shows that it is flat; level 3 (from 100 m) shares only 59 to 80 % of the outline.
- Bark relief hardly shows in probe light; form is painted into the colour.
- Movement in the wind and the first import in Unity have not been looked at.

## What the lead must run
- `build.py --merge` and `variants.py` (it reports out of date: new pieces and sets), then the census.
- The mound: rebuild the chunk after this (tree_grow.py has finer rings near the ground, films, far cards held under the top; leaf colour, bark colour and lichen changed).
- Unity: first import of the pictures (relief at 1024 is wanted), of the new `Tree_StreetTree_F` to `_I` and `Tree_Yard_*`.
