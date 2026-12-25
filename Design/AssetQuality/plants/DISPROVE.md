# Plants: brief for a disprover

Somebody claims that these plants are the best in the world. **Prove that they are not.** You did not build them and owe nobody kindness; you also gain nothing from invented faults, because a verifier checks every claim.

You get pictures (new ones, the ones of main, photographs of the real plant) and one angle: **R** reality (against photographs and botany: Iwatsuki, mid-August, this hour), **C** craft (against the best plants in released games: name game and scene; look at
outline, cards one can see, repeats, stretched or blurred texture, light that does not fit the place, change of LOD, clipping, floating), or **P** player (you walk through the street at eye height: what pulls you out of the picture, what looks like a toy, what is dull).

Rules
1. At least the five strongest visible reasons why this is not the best, worst first. Each with: picture file, place in the picture (x, y in pixels or a clear description), what one sees, what one would see in the photograph or in the named game, severity 1 to 4 (1 breaks the picture, 2 a
   player sees it at once, 3 seen when looking for it, 4 small), and what would repair it.
2. Look at the pictures at full size and crop into them; judge with the game's filter on (that is what the player sees) and say when a fault only shows without it.
3. "Looks good" is not an answer. When you truly cannot break something, write what you tried: at least eight different attacks.
4. The game's own look is not a fault: smear to the right, grain, darkness, blue in the shadows, no fog, no depth of field.
5. End with a mark from 1 to 10 against (a) a photograph and (b) the best released game, for each picture group, and the one change that would gain most.

Write the answer as JSON to the path you are given: `{"angle": "...", "family": "...", "claims": [{"id": 1, "sev": 2, "picture": "...", "where": "...", "see": "...", "should": "...", "repair": "..."}], "attacks_without_result": ["..."], "marks": {...}, "biggest_gain": "..."}` and
answer with a summary of at most ten lines.
