# Package X: seams between the packages (after the merge of A to K)

You work on the merged tree. Every builder left an "Asks" section in its result file (`packages/[A-K]_result.md`). Do all asks that the merged tree does not
fulfil yet, unless the ask is for the lead, for Melvin, or needs Unity. The known list:

1. `GameInput.LookDegrees` uses the stick settings (F, G: exact code in F's result). `MenuSettingsApplier.ApplyQuality` calls `IwDrawDistance.SetDistances` (F, H).
2. `MenuController`: `versionLabel.text = BuildInfo.Label`; `SceneLoadLog.Begin()` before every `LoadSceneAsync` (MenuController, GameSession, RailTravel if it loads itself); `SaveSystem`: `d.buildId = BuildInfo.Label` (H).
3. `BikeRider.LookStep` through `GameInput.SmoothedLook` (C, G). `CarRideDirector` drives `Interactor.RideHold` during "Hold to skip" and sets it back to 0 at the end, on a load and when a ride breaks off (G).
4. `BenchWait` key names through `GameInput.KeyLabel`; `RailSpawn`: arrival notice after the fade (G). `TaxiStand`, `RideController`, bus and taxi lines through `IcCard.YenEn` (B). `TaxiDirector.EnterStation` through `RailTravel.Go(..., minutes)`
   as A describes. `GameState.SkipMinutes` must run before a save is captured for a trip (C, J).
5. `rail_smoke.sh` uses the log guard (H). RailSmoke: tap a gate through the `Interactor`, step back, go through; walk straight from the town spawn to the concourse; read a board text (B); taxi to the station ends on the plaza (D).
6. The phone's handling sounds (11-14 option a): `phone_raise`, `phone_lower`, `phone_tap` from `Resources/Audio/Interaction`, 2D, mixer group UI, volume 1, on raise / lower / a press inside the phone (K).
7. One shared loop fade helper instead of `BikeAudio.Run` and `TransitAudio.Run` twins, if it can be done in a few lines (C, D).
8. `verify_all.sh` runs `restore_cafe_ids.py --check` (exit code 2 = LFS files missing, not a FAIL); the EmojiOne rows go from CREDITS.md and credits.txt (files are deleted); `extract_jp_font.py` licence cut (K); café loops in `audio_levels.json` (E).
9. `UiStressTest`: clip by an enabled `Mask` (J), pages with a pad in hand and with 8 pocket rows if F did not add them (G), a map page with the taxi card (D).
10. Old check rows that cannot fail, now covered by H's rows: remove them (H's list).
11. `bus_honcho3`: the map card names only buses one can get on there (D, J).

Own: any file these points need. Same rules as every builder (BUILD_BRIEF.md): small commits, 12 x ok, key scan, result file `packages/X_result.md` with one line per ask: done / was already done / not done and why. Look for asks the list above missed.
