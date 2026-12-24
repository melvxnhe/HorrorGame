# Brief for every reviewer of the full game pass

You review one area of a finished, playable first-person game (Unity 6000.3.29f1, Built-in pipeline, C#), built in 13 days by earlier
agents. It is set in real Iwatsuki (Saitama), mid-August. The owner, Melvin, wants everything gone over again. Your job: find what is
broken, weak or ugly in your area, with proof, so that builders can fix it. The previous reviewers were competent; the easy bugs are gone.
Look hard: read every file of your area completely, follow the state through the seams to the other systems, and question whether the
thing really does for a player what its documents claim.

## Read first

1. `CLAUDE.md` (hard rules, key numbers, "What not to add"), then the HANDOVER.md section(s) of your area.
2. `DECISIONS.md`: grep the rows of your area. A documented decision is not a bug. If you think one is wrong, report it as kind `design` with the reason.
3. The earlier reviews of your area in `Design/*/reviews/` (what was found and answered). Do not re-report an answered finding unless the answer is wrong
   or was never carried out: check that claimed fixes are really in the code.

## Rules

- **Read only.** Write nothing except your two files `Design/FullReview/findings/<NN>_<area>.json` and `.md`. Scratch work goes to `/tmp/review_<NN>/`.
- No Unity process, no git command that changes anything, no subagents, no network posts. Reading git history is fine.
- The machine has 4 cores and is shared by about a dozen agents: no script over about a minute, no parallel heavy jobs.
- `.unity`, `.prefab`, `.asset` files are YAML and may be read with grep / small Python (the town scenes are 15 MB each: never print them).
- No story content: do not propose story text. Findings about the story are questions for Melvin (kind `story`).
- Do not propose what CLAUDE.md "What not to add" excludes, paid assets, URP, or a Unity upgrade.

## Severity (judge by what the player gets)

- **1 blocker**: crash, soft-lock, lost or corrupt save, a main feature that cannot be used, a licence or legal breach.
- **2 major**: the player will notice it in normal play (wrong behaviour, visibly broken, stutter, a feature that does not do what it says).
- **3 minor**: rare, small or only visible when you look for it; code that will bite the next change.
- **4 idea**: improvement or new feature that needs Melvin's taste. Keep these few and strong (at most 5).

## Proof

A severity 1 or 2 finding needs a concrete scenario: starting state, what the player does, which lines run (file:line), what comes out,
what should come out. Trace the code for real; run a small offline test or measurement when you can (Python for data and audio,
`dotnet` 8 for pure C# logic). "Could possibly" is not a finding. If only a run in Unity can settle it, say exactly what to run and what
result would confirm it, and set `needs_unity` true. Do not pad: 12 proven findings beat 40 guesses. Do not leave out real ones either.

## Output

`Design/FullReview/findings/<NN>_<area>.json`: a JSON array, one object per finding:

    {"id": "<NN>-<k>", "severity": 1-4, "kind": "bug|perf|visual|audio|text|test|doc|design|story|legal",
     "title": "one plain sentence, what is wrong", "files": ["path:line", ...],
     "scenario": "state -> action -> what happens -> what should happen",
     "evidence": "how you know (traced lines, numbers you measured, the image you looked at)",
     "player_effect": "one sentence in plain words", "fix": "concrete proposal: what to change where",
     "effort": "S|M|L", "risk": "what the fix could break", "needs_unity": true|false, "confidence": 0.0-1.0}

`Design/FullReview/findings/<NN>_<area>.md`: at most one page. What you read completely, what you did not check and why, what is good and should be
left alone, and tests that are missing for the area. Validate the JSON (`python3 -m json.tool`) before you finish.

Your final message: at most 15 lines. Count per severity, then the most important findings in one line each. No praise, no recap of the method.
