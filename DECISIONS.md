# DECISIONS

One line per decision or deviation from the report (`docs/fears-to-fathom-visuals/README.md`), with the reason.
`§` = report section. Newest entries at the bottom of each block.

## Setup

| # | Date | Decision / deviation | Reason |
|---|---|---|---|
| D1 | 2026-12-02 | Unity **6000.3.29f1** (6.3 LTS) instead of the original 2018.4.14f1 (§10.2 step 1). | Hard rule 1: latest LTS that still supports Built-in + PPv2. Checked: `unity releases --lts` lists 6000.3.29f1 as newest LTS; the 6000.3 manual documents the Built-in pipeline without a deprecation notice and names the Post-Processing Version 2 package as its post solution; `com.unity.postprocessing` 3.5.4 (2026-03-13) declares Unity >= 2019.4. Fallback 2022.3 not needed. |
| D2 | 2026-12-02 | Route B (§10.1): PPv2 + own `FtfRecipeLook`. | Hard rule 3: no paid assets (route A needs two paid store packages). |
| D3 | 2026-12-02 | Unity project sits at the repo root; reusable look in `Assets/FtfLook/` (own asmdefs), demo in `Assets/LookLab/`. | Rule 8: the look must be reusable without the demo. A folder with asmdefs can be copied or exported as a `.unitypackage`; an embedded UPM package was considered and rejected as extra friction for a single-project repo. |
| D4 | 2026-12-02 | §10.2 project settings are applied and validated by an editor script (`FtfLook/Editor`), not by hand. | Reproducible, reviewable, reusable in the later game project (rule 8). |
| D5 | 2026-12-02 | Hard rules 4 and 5 are missing from the brief's numbering. Read as: rule 4 = "log every external asset in CREDITS.md" (the unnumbered line after rule 3); rule 5 = "nothing taken from Fears to Fathom" (as Reviewer B's task names it): no game assets, code, logo, texts, or fonts extracted from the game. | Keeps the reviewer's check meaningful; to be confirmed by the human (HUMAN_TODO). |
| D6 | 2026-12-02 | The Editor runs in a Linux cloud container without GPU (software rendering). Captures come from the Editor's Game-view render path, not from a Windows player. | Only environment available. The original is Direct3D 11 (§2); the Direct3D 11 path of the Windows build needs a human check (HUMAN_TODO). |

## Look

| # | Date | Decision / deviation | Reason |
|---|---|---|---|

## Lighting

| # | Date | Decision / deviation | Reason |
|---|---|---|---|

## Camera

| # | Date | Decision / deviation | Reason |
|---|---|---|---|

## UI

| # | Date | Decision / deviation | Reason |
|---|---|---|---|
