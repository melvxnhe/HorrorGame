# 02 Menus, options, controls, HUD prompts

19 findings: 1 x severity 1, 6 x 2, 10 x 3, 2 x 4 (`02_menus_controls.json`). Reviewed on e4d504a0. No Unity run; nothing outside the two files was changed.

## Read completely
`Runtime/Menu/*`, `Core/GameSettings.cs`, `GameInput.cs`, `GameRoot.cs`, `GameScenes.cs`, `UI/GameUi.cs`, `Interactor.cs`, `GameHud.cs`, `GameUiList.cs`, `TransitMenu.cs`, `SavePicker.cs`, `RailSubtitle.cs`, `make_inputactions.py`, `GameAssembler.Menus.cs`, `GameBuild.cs`, `IwSceneKeys.cs`, DECISIONS C-1..C-52, HANDOVER Phase C. In parts: `GamePlayer`, `BikeRider`, `CarPassenger`, `PhoneController`, `InspectView`, `PocketsView`, `UiStressTest`, `MenuTests`, `FtfRecipeLook`, `RESEARCH_MENUS.md`, the travel audio classes.

Pictures: `ui_stress/tx2` at 1920x1080 (16 pages), `ui_stress/r8` at 800x600, 1280x1024, 3440x1440 and 3840x2160 (16 pages). Of the newest round `sc4` only the reports, not the contact sheets page by page.

## Settings, one by one
- **Do nothing:** Speaker names, Sound captions (02-5).
- **Work in part:** Reduce screen effects (02-9), Mouse smoothing, Sprint toggle, Long actions (02-15), subtitle Background and Size on train lines (02-14), Windowed + Native (02-13).
- **Work, but have nothing to act on yet:** Use microphone, input device, trigger level (02-8); Voices and Scares volume (no game sound uses those groups so far).
- **All others have a reader and apply at once.** They are stored in one file, so they hold after a restart and in every scene. The rail scenes lack three rows (02-2).
- **Volumes:** every AudioSource in the nine scenes has a mixer group. Bike, scooter, car, taxi, bus cabin follow Foley; town, traffic, trains, bus follow Ambience; rail uses both.

## Good, leave alone
- Page stack with one back rule (Esc, pad B, Start), dialog blocker, frame guards against a press that counts twice.
- Rebind cancel by Esc, pad B, Start or 10 s; settings file with backup.
- 800x450 Expand canvases: no overlap or cut text in the pictures from 800x600 to 4K and 21:9.
- Input asset equals the generator output byte for byte. Dev console and F3 overlay exist only in development builds; the N scene key is blocked in the game.
- Focus is shown by a bar or a shift as well as by brightness, never by colour alone.

## Not checked, and why
- Real pad and mouse play, window modes, resolution list on Windows, frame rate: need a PC (02-4 and 02-13 say what to run).
- Menu text over the real town picture: no capture exists (02-17).
- Phone app pages, save file format and the rail scenes beyond their menus and phone: other reviewers' areas.

## Missing tests
1. Exactly one highlighted row after every open, move and close (02-3).
2. Every scene of `GameBuild.Scenes` holds a row for each setting and key and four phone apps (02-2).
3. Wheel over a resting pointer reaches the last row (02-4).
4. Every setting has a reader outside the menu files (02-5).
5. Conflicts between Player and Ride keys (02-10).
6. Build folder contains CREDITS.md and font licences; no "[placeholder" text in a release build (02-1, 02-18).
7. Train subtitles in the UI stress test at three sizes, with box (02-14).
