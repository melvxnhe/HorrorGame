# Plants: trees (family T)

State 2026-12-25, end of round 1 (ROUND1C): the whole family is built from one state of the code; two rounds of self-disproof in ROUND1B and two more in ROUND1C are done. Work folder `/home/user/pw/work/trees/`, pictures `/home/user/pw/show/trees/` (README.txt there says how each was made).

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
| Piece | What | Triangles by level | Height x width (twice the longest reach from the trunk), m | Capsule, m |
|---|---|---|---|---|
| `Tree_StreetTree` | zelkova, grate | 15810 / 4974 / 1088 / 246 | 7.86 x 7.0 | 0.17 |
| `Tree_StreetTree_B` | flowering dogwood, grate | 15828 / 4580 / 1088 / 246 | 5.13 x 5.2 | 0.12 |
| `Tree_StreetTree_C` | crape myrtle in bloom, grate | 15874 / 4912 / 1088 / 246 | 5.00 x 5.0 | 0.24 |
| `Tree_StreetTree_D` | young ginkgo, grate | 15840 / 4134 / 1088 / 246 | 7.71 x 3.2 | 0.16 |
| `Tree_StreetTree_E` | cherry, grate | 15844 / 4886 / 1088 / 246 | 6.16 x 7.1 | 0.18 |
| `Tree_StreetTree_F` | zelkova 2 | 15776 / 4616 / 1088 / 246 | 7.53 x 6.2 | 0.16 |
| `Tree_StreetTree_G` | dogwood 2 | 15790 / 4554 / 1088 / 246 | 4.88 x 4.8 | 0.12 |
| `Tree_StreetTree_H` | cherry 2 | 15795 / 4974 / 1088 / 246 | 5.96 x 7.2 | 0.19 |
| `Tree_StreetTree_I` | crape myrtle 2 | 15790 / 4540 / 1088 / 246 | 4.88 x 4.8 | 0.24 |
| `Tree_GardenTree` | osmanthus cut to an egg | 15818 / 4970 / 1088 / 246 | 4.85 x 3.7 | 0.20 |
| `Tree_GardenTree_B` | crape myrtle, no grate | 15796 / 3988 / 1088 / 246 | 4.66 x 4.8 | 0.24 |
| `Tree_Cherry` | old Somei-yoshino, webworm nest | 22470 / 4898 / 1588 / 346 | 7.54 x 8.2 | 0.24 |
| `Tree_WeepingWillow` | willow of the plaza | 23140 / 5903 / 1588 / 346 | 5.88 x 6.2 | 0.32 |
| `Tree_Ginkgo` | ginkgo of 1896, props, suckers | 25774 / 7970 / 1588 / 346 | 19.83 x 13.3 | 0.95 |
| `Tree_Broadleaf_0` | large zelkova | 17104 / 5720 / 1588 / 346 | 12.81 x 12.6 | 0.34 |
| `Tree_Broadleaf_1` | camphor | 21280 / 7950 / 1588 / 346 | 13.36 x 13.6 | 0.45 |
| `Tree_Yard_Kaki` | persimmon | 10056 / 1945 / 1022 / 246 | 3.44 x 3.6 | 0.10 |
| `Tree_Yard_Maple` | maple | 11264 / 1668 / 998 / 246 | 3.12 x 3.6 | 0.08 |
| `Tree_Yard_Oak` | clipped oak | 14544 / 2524 / 1088 / 246 | 3.57 x 2.6 | 0.12 |

Kinds: `street_tree` seven pieces in sets of a species, `crape_myrtle` two, `broadleaf` = persimmon, maple, oak (the six 2 to 3.2 m trees of the lots; were a 12 m tree at a fifth of its size). `Tree_Broadleaf_0/_1` keep their names for the mound.
Pictures: `Plant_TreeLeaf` 5.33 + 1.33 MB, `Plant_TreeBark` 2.67 + 1.33 MB = 10.67 of 11 MB. The census writes the 6.7 MB that the mound uses too on the mound's account (first in the alphabet). Meshes: 16.9 MB on the graphics card (all levels, census), 27.7 MB of FBX.

## Answers to the lead's findings
- Trunks 16 to 30 cm (zelkova 28, cherry 30, ginkgo 26, dogwood 16) at model height; crowns 7 m wide on 7.8 m of height.
- Brightness to main at 5 m (bench; aim by day 0.9 to 1.1, at a lamp 1.0 to 1.4), day / dusk / lamp / lantern: zelkova 1.13 / 1.04 / 1.40 / 1.18, dogwood 1.01 / 1.06 / 1.42 / 1.25, crape myrtle 1.14 / 1.26 / 1.30 / 1.13, young ginkgo 1.16 / 1.10 / 1.43 / 1.18, cherry 1.02 / 1.00 / 1.31 / 1.14,
  osmanthus 0.94 / 0.87 / 1.32 / 1.16, old cherry 1.26 / 1.21 / 1.69 / 1.36 (main's is the darkest of all), willow 0.85 / 1.12 / 0.89 / 0.82, old ginkgo 1.03 / 1.23 / 1.42 / 1.18.
- Change of level (day, bench `--lods`, all 19 pieces): first change (16/20 m) brightness within 12 %, cover within 10 %, outline shared 83 to 98 %; second (40/45 m) within 11 %, 11 %, 74 to 96 %; third (100/110 m) within 17 %, cover within 13 % (second dogwood +28 %), outline shared 45 to 82 % (lowest: crape myrtles, a few pixels wide there).

## ROUND1C: what changed
- **Willow** (lead: "one round yellow-green ball on short legs"). It was the shape, not only the level: at 40 m the lead saw level 1, which has every strand. Now: crown 6.1 m wide instead of 6.9, boughs end already falling; at the end of every bough a tress of three to five strands falls plumb to a hem of its own (1.1 to 2.2 m),
  what grows behind it is mostly shorter: slits below, a full head above, outline of a fountain; nothing hangs lower than 2.3 m within 0.95 m of the trunk (the ground spot burnt those leaves yellow). Strand cells a to d are as leafy at their end as at their head (the hem vanished in the small pictures).
  Level 1 uses the fuller strand cells, wider towards the ground; levels 2 and 3 draw each tress as long strips from its bough to its hem (`Tree._tresses` in tree_grow.py). Leaf colour 8 % lighter.
- **Holes in the crowns**: the tree at the right of `gr_plaza_trees` is a cherry (`Tree_StreetTree_H`), not a zelkova: four masses between umbrella and leader and sprays closer together (0.215 m) close the top of all cherries. Dogwoods: thicker storeys, closer, hardly a pair left out (area 1.3 of main, before 1.0).
- Own finds, first round (town, 10 places by day and evening, 4 at night): the old cherry was wider than main's and stood in the front of a house -> 8.2 m instead of 9.5 m; the osmanthus was a column of shingles -> bulges, sprays lean every way (`skin="rough"`); the crape myrtle had a notch in the dome -> the middle stem is higher; the old ginkgo was narrower than main's -> limbs reach 6.6 m (main 7.9).
- Own finds, second round (0.6 to 3.5 m, 12 places, day, lamp, night): the clipped oak had a hole in the middle with dead twigs as large as its leaves -> 18 cushions, small twigs; the old ginkgo had no real leaves left at its foot -> tufts further apart, room for them again; cherries black inside at the lamps -> own openness; the osmanthus stood beside a street lamp as a lime-green lantern -> leaf 11 % darker, less gloss on all wax leaves: now lit on the lamp's side and dark behind.

## Two rounds of self-disproof in ROUND1B (photographs of `/home/user/pw/ref/`, views of the town)
1. Eye height: crape bark was a smear with angular kinks -> smaller patches with more contrast, finer rings below 2.3 m; side limbs showed an open edge at the fork -> first ring sits inside the parent; feet were clean and chunky -> moss that climbs from the foot, lichen, litter in the grate, deeper root ribs.
2. Town: crape myrtle beside the lamp was darker and thinner than main's, with a gap in the crown -> stem in the middle that carries the dome, own openness, larger bloom, near panicles of twelve tufts; the osmanthus looked shingled -> half of its sprays stand up from the cut face, 4,000 smaller ones instead of 2,700; tufts on the
   old ginkgo were single flat cards -> three sprays round one way out; the willow's inside was black at dusk -> inner tresses. Also: yard oak lost its lower crown in level 0 (denser), lichen was a pale paper shape (crumbs, darker).

## Tried and dropped
- Willow with more arches: over the limit (26,022 triangles). Willow with tresses all along the boughs: a mushroom without slits.
- Osmanthus with sprays that stand out flat: storeys like a pagoda.
- One openness for all species: hanging and clipped plants came out black at the lamps; each species has values of its own now (`light=` in `Plan`).
- Dust and sky sheen on the leaves: from 15 m the crowns turned grey-blue; yellow August leaves in the mean colour: autumn gold at the lanterns.

## Decisions
- The relief of the leaves is half as large as their colour (1024 to 2048) and the bark is 1024 wide on 2048 high, against "same size" of the contract: the filter smears to the side, rows stay sharp; saves 6.6 MB.
- `build_piece` in pl_common.py writes `trunk_radius` when a piece has `.trunk` (additive).

## Weaker than the best
- A blossom or leaf card nearer than 0.6 m still shows that it is flat; level 3 (from 100 m) shares only 45 to 82 % of the outline.
- Bark relief hardly shows in probe light; form is painted into the colour.
- The willow by day is 15 % darker than main's in the bench (denser curtain, real shadow); the top of its boughs looks a little like a row of brushes against the sky.
- The old cherry beside a lamp is 1.7 times main's; the two old cherries of the town stand 16 and 18 m from the nearest lamp.
- Movement in the wind and the first import in Unity have not been looked at.

## What the lead must run
- `build.py --merge` and `variants.py` (it reports out of date: new pieces and sets), then the census.
- Commit of pictures and meshes: `Plant_TreeLeaf` (willow and osmanthus cells changed) and the 19 `Tree_*.fbx` lie in the tree, newer than the last commit, built from the code of this commit.
- The mound needs no new build because of this part: it takes from here only the cells and materials of shii, oak, camphor and zelkova and the shared grower's cards and leaf sprays; none of these changed in ROUND1C.
- Unity: first import of the pictures (relief at 1024 is wanted), of the new `Tree_StreetTree_F` to `_I` and `Tree_Yard_*`.
