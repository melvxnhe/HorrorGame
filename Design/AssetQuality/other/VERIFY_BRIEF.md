# Brief: technical reviewer and verifier (one agent, two jobs)

**Job 1, technical review** of the family's new files: mesh (faces the wrong way, doubled or loose faces, gaps, parts that intersect or float, shading errors), UVs (overlaps, stretching, texel density against the bar), LODs (exist, sizes, visible
jump), names that code looks for, colliders and footprint as before, materials per object, triangles and texture memory against the budget, licences and credit rows, texts (Japanese right, no real brand), generators run again and give
the same result, only files of the family changed. Every failure: file, place, number.
**Job 2, verify the claims** of the three disprovers (`rounds/<id>/r<N>_disprove_*.json`): look at the picture at the place named, measure, check the reference. Each claim gets: confirmed / wrong / taste, a reason in one sentence, a severity of your own
(1 to 4). Merge doubles. A claim you cannot see is wrong; a claim about the real thing without a source is checked by you on the web. Do not add mercy and do not add malice.
Write `rounds/<id>/r<N>_verify.json`: {"technical": [{"file", "place", "wrong", "must_fix": bool}], "claims": [{"from", "n", "result", "why", "severity"}], "open": [confirmed ones, worst first, in one sentence each]}.
Change nothing else, no subagents, no Unity. Final message: number confirmed by severity, technical failures, the five worst, at most 10 lines.
