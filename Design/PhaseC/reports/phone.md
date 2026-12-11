# Phase C report: phone (PLAN C3, C7)

Worker: phone. Date: 2026-12-11. No git, no Unity process.

**State.** `TMPDIR=/tmp/cc_phone bash Tools/game/compile_check.sh all` builds `Game` and `Game.Editor` with **0 errors and 0 warnings**. That is the whole project, every worker's files included.

Other checks run:
- The C# `WalkGraph` A* was run outside Unity (.NET 8 console against `Game.dll`). It gives the same lengths as the Python reference:
  - P0 to café: 250.24 m
  - P0 to museum: 383.10 m
  - P0 to konbini: 50.16 m
- `Tools/game/map/test_build_map.py`: 9 of 9 OK.
- `encode_clips.sh` smoke test: synthetic frames to a 540x960 30 fps VP8 WebM, OK.
- `check_secrets.py`: OK.

**Not run here:** anything inside Unity. That means the asset import, `PhoneTests.RunBatch`, the assembler step and play mode.

## 1. What I built

### Runtime (`Assets/Game/Runtime/`, namespace `Game`)

| File | Classes | What it does |
|---|---|---|
| UI/GameFonts.cs | `GameFonts` (static) | At `AfterSceneLoad`, loads Resources `NotoSansCJKjp-Regular-JIS` and builds **one** dynamic TMP font asset from it (SDFAA, 2048², `HideFlags.DontSave`). It adds that asset as a fallback to every loaded `TMP_FontAsset` (Inter, Libre Baskerville, VT323) and to `TMP_Settings.fallbackFontAssets`. It patches again on every `sceneLoaded`. In the Editor it removes the patches on `ExitingPlayMode`, so FtfLook assets on disk never change. API: `Japanese`, `PatchLoaded()`, `Patch(fa)`. |
| UI/GameUi.cs | `GameUi` | uGUI/TMP builder helpers: `Rect`, `Place`, `Stretch`, `TopStrip`, `BottomStrip`, `Image` (sliced when the sprite has a border), `Raw`, `Text`, `Button`, `Hex`, and the easing functions. |
| Phone/PhoneController.cs | `PhoneController`, `PhoneSkin` | The phone shell; registered as `GameRoot.Phone`. Details below. |
| Phone/PhoneUiBuilder.cs | `PhoneUiBuilder`, `PhoneStyle` | Builds the whole hierarchy from code. Overlay canvas, order 30, scaler 1920x1080 matched on height. Our own plain body with no notch and no brand. Status bar: clock, carrier, 4 bars, battery. Dock with lettermarks こ / ス / み, key hints 1/2/3 and an unread badge. Each app and the status bar has its own nested canvas. |
| Phone/PhoneApp.cs | `PhoneApp` (abstract) | `Init`, `Show`/`Hide`, `Tick(dt, use)`, `OnPhoneState`, `CaptureState`, `Rebind`. |
| Phone/PhoneData.cs | JSON classes, `MapTransform`, `PhoneContent` | Data for `messages.json`, `feed.json`, `places.json` and `walkgraph.json`. `MapTransform` uses the same formula as `build_map.py`. |
| Phone/MessengerModel.cs | `MessengerModel` | Pure logic on `PhoneSave`, no UI. Details below. |
| Phone/MessengerApp.cs | `MessengerApp` | ことづて UI. Details below. |
| Phone/FeedApp.cs | `FeedApp` | スキマ UI. Details below. |
| Phone/WalkGraph.cs | `WalkGraph`, `RouteGuide` | A* and the route text helpers. Details below. |
| Phone/PhoneRouteLine.cs | `PhoneRouteLine` (MaskableGraphic) | Route line: a white casing, then the blue fill, built from quads with disc joints. The mesh is rebuilt only when the route or the width changes. |
| Phone/MapApp.cs | `MapApp` | みちしるべ UI. Details below. |
| Phone/PhoneClipCamera.cs | `PhoneClipCamera` | Offline tool for real clips (see §4). Never active in play. |

**`PhoneController` behaviour**
- **Tab tap = Use.** Centred, 80 % of screen height, cursor free, flat 50 % black dim, no blur.
- **Tab held over 0.25 s = Peek.** Lower right, 38 % of height, read-only: every app canvas's GraphicRaycaster is off. Peek lasts while Tab is held.
- `phoneTabAlwaysUse` is respected.
- Raise takes 0.25 s and lower 0.2 s, eased, on unscaled time.
- Keys 1/2/3 switch apps. Esc (Pause) and RMB/Q (Back) lower the phone. Esc also sets `PhoneController.BackConsumedFrame`.
- It respects `PhoneAllowed` / `PhoneLocked` and changes state only through `GameRoot.SetPhone`. Time keeps running.
- Status bar: `GameState.ClockText()`, the invented carrier "AONAMI", signal bars and `PhoneSave.battery` %.
- **Public API:** `Deliver(thread, msg)`, `Schedule(thread, msg, delay)`, `FireBeat(id)`, `OpenApp(id)`, `OpenClip(clipId)`, `Lower()`, `FindApp(id)`, `PlayMessageSound()`, `event MessageAnswered(thread, msg, choice)`.
- **Saving:** it hooks `SaveSystem.Capturing` / `Restored` directly (instance events of `GameRoot.Saves`, or else `SaveSystem.Instance`). `GameState.Reset` also triggers a rebind.

**`MessengerModel` (pure logic on `PhoneSave`, no UI)**
- Delivery rules: `after` = `start` / a message id / `beat:x` / `flag:x`; `choice`; `delaySeconds`; `cancelOn`.
- Typing time = `clamp(0.8 + 0.035·chars, 1, 4)` s.
- `deliverFlag` / `setFlag` set flags through `GameState.SetFlag`.
- 既読 appears after the thread's `readDelay`.
- `Tick` does not allocate.
- `PhoneSave` encoding:
  - In `delivered`, `"re:<msgId>"` marks the player's reply.
  - In `read`, `"seen:<msgId>"` marks 既読. The same token is also the pending timer id.

**`MessengerApp` (ことづて)**
- Thread list with avatar letter, last line, time and badge. Bubbles in our own colours (#FFFFFF in, #F2C79B out, background #F4F1EC).
- Typing dots, 既読 under the player's sent messages, and link cards that open a スキマ clip.
- Reply sheet with 2-3 choices; the reply is typed at 30 chars/s, then sent.
- Peek opens the newest thread, read-only.
- Pooled rows, manual layout.

**`FeedApp` (スキマ)**
- Amber #FFB000 on black, with a lettermark logo, Picks · Following tabs and a 9:16 feed.
- Wheel or drag with a 0.2 s snap. Click pauses. Double-click or the heart likes, with a big-heart pop.
- Comment sheet, right column (avatar, like, comment, share), handle, caption, 📍 place tag, progress bar.
- Media is a VideoPlayer rendering to a 540x960 RenderTexture, only while visible; it is released on hide. Stills get a Ken Burns pan/zoom plus a short exposure settle.
- Story gating through `lockedUntilFlag` / `unlockedClips`.
- `feedIndex`, likes and watched clips are saved.

**`WalkGraph` / `RouteGuide`**
- A* from snap to snap: virtual start and end nodes, a binary heap, and buffers reused between calls (no allocation after the first call).
- `RouteGuide` covers `Project`, `Length`, `WalkMinutes` (80 m/min, rounded up), `RemainingText` ("残り 240 m · 徒歩 3分") and `NextTurn` (English: turns over 35°, "cross the road at the crossing", arrival).

**`MapApp` (みちしるべ)**
- The day or night map picture (night in the night scene).
- North-up by default; the compass button switches to heading-up. 3 zoom levels on the wheel (0.275 / 0.55 / 1.1 UI units per map pixel).
- Blue dot with a white ring and a 60° cone from the camera yaw (`switcher.Active`).
- The map always follows the player, so Peek follows as well.
- Destination picker built from places.json, plus "Clear route".
- Route: A*, then the blue #2D7FF9 line with its white casing.
- Text: remaining distance and time, plus the next turn in English, updated at 4 Hz.
- The route is recomputed when the player is more than 8 m off it for 2 s of game time.
- Arrival within 12 m. Places within 30 m are added to `discoveredPlaces`. `SetDestination(id)` saves `destinationId`.

### Editor (`Assets/Game/Editor/`, namespace `Game.EditorTools`)

| File | What it does |
|---|---|
| GameAssembler.Phone.cs | `StepPhone(Ctx c)` builds `GameRuntime/Phone`. It adds `PhoneController` with the Inter skin and the icon sprites, the 4 content TextAssets, the UI (`PhoneUiBuilder.Build`), the feed media (resolved by path, stills or VideoClips), the day and night maps plus the `night` flag, an instance of the FtfNotification banner (wired), and the `FtfCue_Notification` cue. It sets `c.game.Phone`. It writes FTF-CHECK lines for fonts, icons, content, UI, media, maps, banner and registration. It does **not** create an EventSystem: the menus step does, and it checks there is exactly one. |
| PhoneTests.cs | `Game.EditorTools.PhoneTests.RunBatch` (also on the menu Tools/Game/Phone Tests). Checks listed below. Prints `FTF-CHECK phone ...` lines and exits 0 when there is no FAIL. |
| PhoneImportRules.cs | AssetPostprocessor. Icons: Sprite, 9-slice borders round22 = 24, round12 = 14, body = 60. Feed: no mipmaps, max 1024, CompressedHQ. Map: max 4096, uncompressed RGB24, mipmaps, trilinear, clamp. |
| PhoneClipRender.cs | `Game.EditorTools.PhoneClipRender.RenderBatch`: a stub with 2 placeholder shots that writes PNG frames to `Temp/phone_clips/<id>/` (see §4). |

What `PhoneTests.RunBatch` checks:
- Every JSON file parses and every id is unique.
- Message references resolve: after, choice, cancelOn, attachClip.
- Feed files exist on disk.
- Places lie inside the map and within 25 m of the graph, and all 7 places are present.
- **A* from P0 to the café is within 10 % of the Route 122 walk.** The reference is read from IwLayout r122.
- The map transform round-trips over 200 random points; P7 maps to its documented pixel; the corner and size are correct.
- The remaining-text format.
- Messenger behaviour:
  - Silent history at start.
  - A scripted `Deliver` updates delivered/unread and sets `deliverFlag`.
  - A double deliver is refused.
  - `MarkThreadRead` works.
  - `Schedule` + `Tick` delivers after the delay plus typing time.
  - `Answer` records the choice, sets its flag and schedules 既読 and the follow-ups.
  - The PhoneSave JSON round-trips.

### Content (`Assets/Game/Content/`), all marked `"placeholder": true`

**messages.json**, Shift 0:
- `tencho`, Sugiura (店長): shift reminder, the back-door code 2-0-8-6 (sets `knows_backdoor_code`), and a "got it / ok / late" choice with one follow-up. A single "?" arrives if the player has not answered after 80 s.
- `haru`: a friend who sends the スキマ link `sk_corner` and asks "who's this?".
- `unknown`, (no name): one odd message after 240 s ("the side gate of your shop is open again"), with a who / wrong-number reply.

**feed.json:** 11 clips (`sk_*`). `sk_corner` is the story clip. Place tags use real public place names.

**places.json** and **walkgraph.json**, written by `build_map.py`:
- 93 nodes, 110 edges.
- Places:
  - café よたか珈琲店 "Work"
  - home "Home" at `lot_hiraya_reserved`
  - station 岩槻駅 "Station" (`routable` false: road works)
  - shrine, museum
  - bell tower (`routable` false)
  - ともしびマート

### Art and fonts
- `Assets/Game/Art/Map/map_day.png`, `map_night.png`: 3300x1260 px at 4 px/m, 1.9 MB. Japanese map conventions: Route 122 in pale yellow with a route shield, white streets, torii symbol, station box, 本町, rotated road names, glosses, 50 m scale bar.
- `Assets/Game/Art/Phone/Icons/ph_*.png`: 15 white sprites.
- `Assets/Game/Art/Phone/Feed/feed_NN_*.jpg`: 11 stills, 540x960, about 1 MB in total. Made from our own world renders `Captures/world/*`, with a "phone camera" treatment.
- `Assets/Game/UI/Fonts/Resources/NotoSansCJKjp-Regular-JIS.otf`: 4.4 MB, 7937 code points (JIS X 0208, kana, Latin, symbols and every character in the content). Licence in `Assets/Game/UI/Fonts/OFL.txt`.

### Tools
- `Tools/game/map/build_map.py`: map pictures, walk graph and places. Deterministic. `--debug out.png` writes an overlay.
- `Tools/game/map/test_build_map.py`: the transform unit tests and the A* reference.
- `Tools/game/map/extract_jp_font.py`: the font subset. Deterministic since today (`recalcTimestamp` off).
- `Tools/game/clips/make_icons.py`, `make_stills.py`, `encode_clips.sh`.

## 2. How the lead runs and tests it

```
# Python (bpyvenv has numpy, Pillow, shapely):
/home/user/bpyvenv/bin/python Tools/game/map/build_map.py            # map_day/night.png, walkgraph.json, places.json
/home/user/bpyvenv/bin/python -m unittest Tools/game/map/test_build_map.py
/home/user/bpyvenv/bin/python Tools/game/clips/make_icons.py
/home/user/bpyvenv/bin/python Tools/game/clips/make_stills.py
# font: needs fontTools (python3 -m venv /tmp/ftvenv && /tmp/ftvenv/bin/pip install fonttools)
/tmp/ftvenv/bin/python Tools/game/map/extract_jp_font.py
# Unity
TMPDIR=/tmp/x bash Tools/game/compile_check.sh all
Tools/unity/run_method.sh Game.EditorTools.PhoneTests.RunBatch
Tools/unity/run_method.sh Game.EditorTools.GameAssembler.AssembleAllBatch     # StepPhone runs inside; FTF-CHECK "phone: ..."
```

Play test, by hand:
1. Tab tap: Use. Hold: Peek, walking at x0.7. Keys 1/2/3 switch apps. Esc lowers the phone without pausing.
2. About 20 s after start, the 店長 message arrives with the banner and the T1 sound (the phone is down).
3. Open the thread, answer, and watch 既読 appear.
4. Haru's link opens the スキマ clip.
5. Map: pick "Work"; the line runs along Route 122; "残り 250 m · 徒歩 4分".

## 3. Requests to the lead

1. **`Packages/manifest.json`: add `"com.unity.modules.video": "1.0.0"`.** `FeedApp` uses `UnityEngine.Video` (VideoPlayer, VideoClip). The offline compile passes because it references every engine module, but Unity will not compile the code without this line. `GameAssembler.Phone.cs` also uses `VideoClip`.
2. **Asset import.** One Unity import of the new files, so `PhoneImportRules` applies and the .meta files are written:
   - Icons, feed stills and map pictures
   - The OTF (default Font import, dynamic)
   - The 4 JSON files
   - LFS already covers otf, png, jpg and webm (`.gitattributes`).
3. **One CJK atlas, not two.** `Runtime/Interaction/GameplayFonts.cs` (gameplay) builds a second dynamic TMP asset from the same OTF. Please make `GameplayFonts.Cjk` return `GameFonts.Japanese`. Since GameFonts puts the fallback on every FtfLook font, the per-text font switch is no longer needed either. The menus report's "CJK fallback is a request to the lead" (MenuTexts.cs) is now covered by GameFonts.
4. **`FtfUiAudio` in the Iwatsuki scenes.** These scenes have none, so the phone plays `FtfCue_Notification` itself through `FtfAudioPlayer` (same cue, UI leaf). If the lead adds `FtfUiAudio` later, the phone uses it automatically (`FtfUiAudio.Current.OnNotificationShown()`).
5. **Banner instance.** StepPhone instantiates `FtfNotification.prefab` under `GameRuntime/Phone`. If another system also needs a banner, it should share this one: `GameRoot.I.Phone` → `PhoneController.banner`.
6. **Story owner.** Use `PhoneController.FireBeat("...")` together with messages whose `after` is `"beat:..."`, or `Deliver` / `Schedule` directly. `MessageAnswered` and the choice flags are the hooks.
7. **Review requests.**
   - A native-speaker check of the Japanese: app names ことづて / スキマ / みちしるべ, the store name ともしびマート, the café name よたか珈琲店, the map labels and 残り / 徒歩 / 到着 / 徒歩ルートなし.
   - A quick trademark search on the invented names: AONAMI, the app names, the handles.
8. **Comment on `GameRoot.Saves`.** `PhoneController` now hooks `SaveSystem` directly (no reflection). The gameplay report still says "reflection"; that is now outdated but harmless.

### CREDITS row (please add)

| Asset | Source | Licence | Where |
|---|---|---|---|
| Noto Sans CJK JP Regular, subset (JIS X 0208 + kana + Latin + symbols), made by `Tools/game/map/extract_jp_font.py` from face 0 of `NotoSansCJK-Regular.ttc` (Ubuntu package fonts-noto-cjk) | https://github.com/notofonts/noto-cjk | SIL Open Font License 1.1 (Modified Version; licence text and copyright in `Assets/Game/UI/Fonts/OFL.txt`) | `Assets/Game/UI/Fonts/Resources/NotoSansCJKjp-Regular-JIS.otf` |

Everything else is our own work: map pictures, icons, stills (made from our own world renders), JSON text and code.

## 4. How real スキマ clips will be made (not done in Phase C)

1. `Tools/unity/run_method.sh Game.EditorTools.PhoneClipRender.RenderBatch`
   - Opens the world scene of each shot.
   - Films it with `PhoneClipCamera`: a Catmull-Rom path with look targets, FOV 70, 540x960, hand-held Perlin wobble (1.6 cm / 0.9° at 0.55 Hz) plus a breathing bob, fixed 30 fps steps.
   - Writes PNG frames to `Temp/phone_clips/<id>/`. There are 2 placeholder shots; the story clip `sk_corner` needs a written shot.
2. `Tools/game/clips/encode_clips.sh [Temp/phone_clips] [--night]`
   - Applies the same phone treatment as the stills: exposure lift, saturation, over-sharpening, temporal noise and a low bit rate.
   - Encodes 540x960 30 fps VP8 WebM, without audio, into `Assets/Game/Art/Phone/Feed/<id>.webm`.
3. In `feed.json`, set `media.type` to `"video"` and the path to the `.webm` file. The assembler and FeedApp already handle VideoClips by path.

## 5. Proposed DECISIONS rows

| Decision | Reason |
|---|---|
| Phone canvas: Screen Space Overlay, sorting order 30, scaler 1920x1080 matched on height. Use: 80 % of height, centred, flat 50 % black dim, no blur. Peek: 38 %, lower right, read-only (all raycasters off). Raise 0.25 s / lower 0.2 s, eased, unscaled time. Tab hold threshold 0.25 s. | RP R2 numbers. The CLAUDE.md UI table puts the phone on the crisp overlay. No blur, because the backdrop blur belongs to the menu look. |
| Messenger delivery model: `after` = start / message id / beat:x / flag:x, plus `choice`, `delaySeconds`, `cancelOn`. Typing time clamp(0.8 + 0.035·chars, 1, 4) s is added to scheduled incoming messages. 既読 after the thread's `readDelay` (2.5 s default). Replies typed at 30 chars/s. The pending timers run on game time and keep running while the phone is up. | PLAN C3 / RP R2. One data-driven rule set, so the story needs no code for ordinary messages. |
| Banner and T1 sound only when the phone is down. The sound plays when `messageSound` is on, except when the player is looking at that thread. Fallback through `FtfAudioPlayer` + `FtfCue_Notification` when the scene has no `FtfUiAudio`. | A106 (T1 on by default). Iwatsuki scenes have no FtfUiAudio. |
| Map extent x −261..564, z −140..175 (3300x1260 px at 4 px/m). Wider than the walkable core, so the station (west), bell tower and museum (east) are on the map. | PLAN asks for those places on the map. They are outside the core, and the map would be wrong without them. |
| Walk graph: crossings only at zebras (cost 1.0) or at junctions of main roads without a zebra (cost 1.5); x1.5 cost on roads without a sidewalk; nothing across road-works barriers. Station and bell tower are not routable (`routable` false). | PLAN C7 / RP R4. The road works close the way west, so the map must not route the player through them. |
| No 〒 symbol on the map. | The layout has a postbox but no post office. |
| Invented carrier "AONAMI", 3 of 4 signal bars, battery from `PhoneSave.battery` (82 %). | Rule 5 / no real brands. |
| Japanese text through one run-time TMP fallback (GameFonts) from a JIS X 0208 subset of Noto Sans CJK JP. FtfLook assets are not changed on disk. | Hard rule 8 (FtfLook stays untouched). One atlas for the whole game. |
| Placeholder スキマ media: stills from our own world renders with a run-time Ken Burns pan, until real clips are made (§4). | Cheap, and no rendering pipeline is needed in Phase C. The VideoPlayer path is already in place. |

## 6. Known gaps

- **Untested in Unity:**
  - Layout and sizes of the uGUI were built from code and never seen on screen. Expect spacing fixes after the first look.
  - `PhoneTests.RunBatch` has not run (needs the Unity import).
- **Video audio:** the VideoPlayer audio is not routed to the mixer (`audioOutputMode` None). Real clips with sound need a Voice/Diegetic AudioSource. That is a request for the audio owner when clips exist.
- **Heading-up / zoom** are not saved; they reset to north-up and the middle zoom each session.
- **The map follows the player only;** there is no free pan or drag on the map.
- **Next-turn text** builds a string at 4 Hz (not per frame). Remaining-text strings are cached by 10 m.
- **GameFonts** changes the in-memory fallback lists of the FtfLook assets during play. If an editor tool calls `AssetDatabase.SaveAssets()` during play mode, the patch could be written to disk. The exit-play cleanup removes it first in the normal case.
- **Peek in the messenger** shows the newest thread; it never scrolls on its own beyond the latest message.
- **The `unknown` thread's** odd message is a placeholder for the story owner.
- **Content.** Every text is our own and placeholder. The feed place tags name real public places in Iwatsuki (県道2号, 岩槻駅 ...); no real people or brands.
