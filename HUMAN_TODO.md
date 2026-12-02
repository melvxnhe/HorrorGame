# HUMAN_TODO

Things only the human can do. Agents continue with everything else and tick items here when told.

| # | Item | Why only a human | How | Status |
|---|---|---|---|---|
| H1 | Sign in to Unity and confirm which license to activate | Unity Personal needs the human to accept Unity's terms; sign-in is a browser step | A Unity sign-in link lives 5 minutes. While the cloud session runs, a fresh link is kept in the session scratchpad file `UNITY_SIGN_IN_LINK.md` (path given in chat); otherwise say "ready" in chat for a new one. Open the link, sign in, then tell the Lead which license to activate (Personal means accepting Unity's Personal terms). | DONE 2026-12-02: signed in; Unity Personal activated on the human's instruction. Note: the license lives in this cloud container only and is lost when the container is reclaimed; a new session needs a new sign-in. |
| H2 | Confirm that Claude may push to `melvxnhe/HorrorGame` | The session has read-only access; only the repo owner can grant write access. Until then work is local to a temporary container. | Grant write access to the Claude GitHub app for that repo, or say no. | DONE 2026-12-02: push permitted; branches are pushed. |
| H3 | Confirm the reading of the missing rule numbers 4 and 5 | The brief skips them; only the author knows what was meant (DECISIONS.md D5) | Read D5; reply "ok" or give the real rules. | OPEN |
| H4 | Visual sign-off by eye of the final look against the report figures | Taste and fidelity are a human judgment; look_check only measures | After M5, compare `Captures/` with the figures in `docs/fears-to-fathom-visuals/figures/` (e.g. figures 1, 4, 11, 23). | OPEN (after M5) |
| H5 | Run the Windows build on a real Windows PC with a GPU | The container has no GPU and cannot run a Windows player | Check it starts; check the look matches the captures (Direct3D 11 path: image not flipped, bleed to the right only, 240-row grain grid); note the frame rate at 1080p and 1440p. | OPEN (after M5) |
| H6 | Optional: install Unity Hub and Editor 6000.3.29f1 on your own PC | Needs your machine and Unity account | Install Unity Hub, add Editor 6000.3.29f1 (with Windows build support), open this repo folder as a project. | OPEN (optional) |
