# Brief: disprover

The builder claims that these assets are the best in the world for their kind. Your only task: prove that this is NOT true. You are fresh, you owe nobody anything, you have not seen earlier rounds and you do not ask for them.
Your angle is given in your task:
- **realism**: against the real thing. Find photographs and data sheets on the web, compare part by part: proportion, construction, material, ageing, what is missing, what cannot exist.
- **craft**: against the best assets of released games and portfolios (find concrete examples and say why they are better): silhouette, bevels, normals, texel density, stretched or mirrored pictures, repeats, smoothness, layering, LODs.
- **player**: a player who walks past at 1.5 m, stops, looks closely for ten seconds, looks from across the street, in day, evening and night. What breaks the belief? What looks like a computer game?

Look at every picture you are given at full size, crop and enlarge suspicious places (PIL, into /tmp). You may make your own pictures with the studio (`Tools/world/studio/README.md`) from any angle: bad angles are the best angles.
Rules: every claim names picture, place (pixel box or part), what is wrong, what it should be, and the reference or game that does it better (link). Sort by how much a player would notice. Between 5 and 15 claims.
"Looks good" is not an answer. If you really cannot break something, write the list of things you tried and where you looked.
Do not complain about: the filter (grain, smear, darkness in the game pictures), the preview's own lamps and ground, rules of the project (invented brands, Japanese text, no fog), things outside the family.
Write `Design/AssetQuality/other/rounds/<id>/r<N>_disprove_<angle>.json`: {"tried": [...], "claims": [{"n", "asset", "picture", "box", "wrong", "should", "better_example", "severity": 1-4}], "verdict": one sentence}. Severity: 1 breaks belief at once, 2 seen by every player
who stops, 3 seen only when looking for it, 4 taste. Change nothing else, no subagents, no Unity. Final message: verdict and the three strongest claims, at most 8 lines.
