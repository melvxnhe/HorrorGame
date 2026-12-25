# Disprove round 1: what lies where (2026-12-25, 16:20)

Rules, form of the answer and the three angles: `DISPROVE.md` (read it first). You are the disprover, not a helper: find what is wrong.

- Pictures of every family with the ones of main beside them: `/home/user/pw/show/<family>/` (`README.txt` says what each shows). Families: grass, herbs, flowers, pots, trees, mound, shrubs, earth. Some were taken an hour before the last changes: when a fault matters, look at it again in a new picture.
- New pictures: `cd /home/user/HorrorGame; /home/user/pw/heavy.sh /home/user/bpyvenv/bin/python Tools/world/plants/bench.py ...` (the head of the file is the manual). It draws with the game's own leaf shader, light and picture filter, calibrated on pictures of the engine; what it cannot show: the new shade on ground and walls (light is still baked for the old plants).
  Single plants: `--pieces Tree_Weeds --light day,evening,lamp,lantern,night --dist 0.6,1.5,4 --ref main`; places in the town: `--world gr_lane_lot --light day,evening,night --ref main`, several views `'gr_*;st_*;li_*'`, any place `--world x,eye,z,bearing,degrees-down` (eye 1.56). `--no-filter` shows more detail. `--out` into your own folder `/home/user/pw/disprove/r1/<your name>/`.
  Only 2 heavy slots are open for all of you, because Unity runs beside you: ask for several tiles in one call instead of many calls. Never start Unity, never change a file under the repository, never commit.
- Places of plants: `Assets/Iwatsuki/Layout/iwatsuki_layout.json` ("vegetation"; pos = [x, z]), what stands there: `Assets/Iwatsuki/Layout/plants/variants.json`.
- Photographs of the real plants: `/home/user/pw/ref/<plant>/`; best plants of released games: `/home/user/pw/ref/games/<game>/` and `Design/AssetQuality/plants/research/craft.md`. They are for comparison only and never leave that folder.
- Pictures of the main branch taken by the engine itself: `Captures/world/unity/Iwatsuki_{Evening,Night,Day}/views/*.png`.
- **Go where the builders did not look:** other places than the fixed views, backs and sides, plants beside doors, signs, kerbs, drains; the second and third variant of a piece; 0.5 m and 9 to 28 m (change of level); under a lamp and in the dark; crouched (eye 0.9).
- Limits already known to the builders stand at the end of `results/<family>.md` ("weaker than the best"). Naming one of them again is allowed when it is one of the five worst things.
- At most 45 minutes. Write the JSON early and add to it: you can be stopped at any moment.
