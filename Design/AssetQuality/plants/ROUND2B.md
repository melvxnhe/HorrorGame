# Round 2, last part: finish the family (2026-12-25, 23:30 UTC)

The usage limit stopped seven of eight builders at 19:39 before their final report. Everything that lay in the tree is committed (3e9f692e). Read `ROUND2.md` (orders), then this.

1. **Find out what is out of step** (code newer than pieces, pictures newer than pieces, kit list older): the table of times in `git log --stat -3` and `ls -l --time-style=+%H:%M` help. Pictures of `Plant_TreeLeaf` 19:34, pieces of the trees 19:19-19:28; `Plant_Pots` 19:32, pieces 19:32-19:33; `Plant_Grass` 19:35, town 19:39, `Tree_TallWeeds` 18:58; `Plant_Mound` 18:57, wood 19:39 with `pl_mound_wood.py` 19:34.
   Rebuild only what is out of step, then the family is whole again.
2. **Plants beside warm lamps are too green.** The lead measured the first engine pictures against main and against the bench: bench and engine agree within 3 %, so the bench tells the truth in the evening. But green to red of the leaves beside the paper lanterns and warm lamps (evening):
   | place | new | main |
   |---|---|---|
   | fern and dwarf bamboo at the shrine gate | 1.03 | 0.78 |
   | leaves over the shrine steps | 1.13 | 0.83 |
   | foot of the mound | 1.13 | 1.03 |
   | trees of the plaza | 0.89 | 0.68 |
   | weeds of the lane lot | 0.78 | 0.72 |
   Under a warm lantern a real leaf goes olive to brownish yellow: a leaf has green to red 1.25 to 1.4 in gamma values (not 1.7), the lamp has 0.60. **Aim: 0.75 to 0.90 beside lanterns; by day 1.20 to 1.40 for the mean of a plant** (young bamboo, yatsude up to 1.5). Cause is mostly the green of the leaf picture together with `_TransTint` (green is counted twice). Correct it in the picture or the tint for ALL materials of the family, brightness unchanged. Families: mound, trees, herbs, shrubs first; the others measure and say so.
3. Then go through the claims that are not yet repaired, the ten faults of your own (ROUND2.md point 3), and your own disproof of the finished family in the town: `bench.py --world` evening, night, day.
4. Finish: result file ("Round 2", table of claims with proof), show folder new, commit of everything of your family, final message. **45 minutes.** Commit after every piece.
