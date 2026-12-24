// MenuTests.cs  -  batch test of the Phase C menus (PLAN C5, acceptance PLAN 3). No play mode; lines FTF-CHECK (PASS / FAIL), exit 0 = no FAIL.
//   Tools/unity/run_method.sh Game.EditorTools.MenuTests.RunBatch
// 1. Settings: every MenuSettingsTable entry writes a non-default value, the settings round-trip through a settings.json in a temp folder
//    (JsonUtility + AtomicFile, exactly what GameSettings.Save / Load do) and read back the same value; defaults read back as defaults;
//    "Reset to defaults" restores every page; resolution and microphone device round-trip by field.
// 2. Maths: slider -> mixer dB (20 log10 v, 0 % = -80 dB), mic threshold -> sensitivity, glide path (40 s, hold 5 s, smoothstep).
// 3. UI: MenuBuilder in a new empty scene: every page, every setting row, every rebind row, canvas modes and sort orders, the 70 % panel
//    on the right 45 %, fonts on every text, main entries (Inter Bold 26, right-aligned, off-white 0.86, nudge 4 left), EventSystem with
//    the Input System module, calibration marks, mic test.
// 4. Menu pose: the evening scene (not saved): the assembled MenuRig's glide poses if GameRuntime exists, else MenuPoseFinder on the world.
// 5. Review C1-A fixes: settings .bak fallback (#14), rebind conflicts and "Put back" = Q (#11), pause deferred over a pending sting /
//    death stack (#4), dialog blocker (#8), gamepad bindings of the phone and inspect (#3).
// 6. Full pass (phase FR, package F): the menu of step 3 with its real controller. Credits against CREDITS.md, focus and wheel, hidden
//    rows and cards, one Keep / Revert box per choice, reset, window size, quality levels, key conflicts, pause without the focus.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using FtfLook.EditorTools;
using Iwatsuki.EditorTools;
using TMPro;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace Game.EditorTools
{
    public static class MenuTests
    {
        static int fails, passes;

        static void Check(string name, bool pass, object actual)
        {
            if (pass) passes++; else fails++;
            Debug.Log("FTF-CHECK menus." + name + ": " + (pass ? "PASS" : "FAIL") + " " + actual);
        }

        static bool Near(float a, float b, float eps = 1e-3f) { return Mathf.Abs(a - b) <= eps; }

        [MenuItem("Tools/Game/Menu Tests")] static void Menu() { Run(); }

        public static void RunBatch()
        {
            int code = 1;
            try { code = Run() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("FTF-CHECK menus exception: " + e); }
            EditorApplication.Exit(code);
        }

        public static bool Run()
        {
            fails = passes = 0;
            SettingsRoundTrip();
            SettingsSave();                                                      // FR H
            Maths();
            UiBuild();
            FullPass();
            Pose();
            ReviewFixes();
            Debug.Log("FTF-RESULT menus " + (fails == 0 ? "PASS" : "FAIL") + " (" + passes + " pass, " + fails + " fail)");
            return fails == 0;
        }

        // ------------------------------------------------------------------ 1. settings
        static GameSettings RoundTrip(GameSettings s, string dir)
        {
            string path = Path.Combine(dir, "settings.json");
            AtomicFile.WriteAllText(path, JsonUtility.ToJson(s, true));
            AtomicFile.WriteAllText(path, JsonUtility.ToJson(s, true));                 // second write exercises the .bak path
            var r = JsonUtility.FromJson<GameSettings>(File.ReadAllText(path));
            r.Clamp();
            return r;
        }

        static void SettingsRoundTrip()
        {
            string dir = Path.Combine(Path.GetTempPath(), "ftf_menu_tests_" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(dir);
            try
            {
                var d0 = new GameSettings();
                var bad = new List<string>();
                var s = new GameSettings();
                foreach (var def in MenuSettingsTable.All)
                {
                    if (def.dynamic) continue;
                    if (float.IsNaN(def.testValue)) { bad.Add(def.id + " (no test value)"); continue; }
                    if (Near(def.get(d0), def.testValue, 1e-4f)) bad.Add(def.id + " (test value = default)");
                    def.set(s, def.testValue);
                }
                Check("settings.test values differ from the defaults", bad.Count == 0, bad.Count == 0 ? "ok" : string.Join(", ", bad));
                s.resolutionWidth = 1280; s.resolutionHeight = 720; s.micDevice = "Test Mic"; s.firstLaunchDone = true;
                var r = RoundTrip(s, dir);
                var wrong = new List<string>();
                foreach (var def in MenuSettingsTable.All)
                {
                    if (def.dynamic) continue;
                    float a = def.get(r);
                    if (!Near(a, def.testValue, 1e-4f)) wrong.Add(def.id + " " + a + " != " + def.testValue);
                }
                Check("settings.every option writes and reads back through settings.json (" + MenuSettingsTable.All.Count + " entries)", wrong.Count == 0, wrong.Count == 0 ? "ok" : string.Join("; ", wrong));
                Check("settings.resolution / mic device / first launch round-trip", r.resolutionWidth == 1280 && r.resolutionHeight == 720 && r.micDevice == "Test Mic" && r.firstLaunchDone,
                      r.resolutionWidth + "x" + r.resolutionHeight + " '" + r.micDevice + "' " + r.firstLaunchDone);
                Check("settings.backup file written (.bak)", File.Exists(Path.Combine(dir, "settings.json.bak")), "");

                var dr = RoundTrip(new GameSettings(), dir);
                var dw = new List<string>();
                foreach (var def in MenuSettingsTable.All) if (!def.dynamic && !Near(def.get(dr), def.get(d0), 1e-4f)) dw.Add(def.id);
                Check("settings.defaults read back as defaults", dw.Count == 0, dw.Count == 0 ? "ok" : string.Join(", ", dw));
                Check("settings.defaults are the measured game (FOV 60, bob Full, brightness 1, subtitles on Original yellow serif, mic off, volumes 100 %)",
                      d0.fov == 60f && d0.headBob == HeadBobSetting.Full && d0.brightness == 1f && d0.subtitles && d0.subtitleSize == SubtitleSize.Original && !d0.subtitleWhite && !d0.subtitleSans &&
                      !d0.micEnabled && d0.volMaster == 1f && d0.volStingers == 1f && d0.messageSound && d0.titleCardBedFade && !d0.rigSwitchDuck && !d0.reduceScreenEffects, "");

                var pageBad = new List<string>();
                foreach (var page in MenuSettingsTable.Pages)
                {
                    var t = new GameSettings();
                    foreach (var def in MenuSettingsTable.ForPage(page)) if (!def.dynamic) def.set(t, def.testValue);
                    MenuSettingsTable.ResetPage(t, page);
                    foreach (var def in MenuSettingsTable.ForPage(page)) if (!Near(def.get(t), def.get(d0), 1e-4f)) pageBad.Add(page + "." + def.id);
                }
                Check("settings.Reset to defaults restores every page", pageBad.Count == 0, pageBad.Count == 0 ? "ok" : string.Join(", ", pageBad));

                var clamp = new GameSettings { fov = 120f, brightness = 3f, micThresholdDb = 5f, mouseSensitivity = 0f, volMaster = 2f };
                clamp.Clamp();
                Check("settings.clamped to the C.5 ranges (FOV 55-80, brightness 0.8-1.5, threshold -30..-3, sensitivity 0.1-3)",
                      clamp.fov == 80f && clamp.brightness == 1.5f && clamp.micThresholdDb == -3f && Near(clamp.mouseSensitivity, 0.1f) && clamp.volMaster == 1f, "");
            }
            finally { try { Directory.Delete(dir, true); } catch (Exception) { } }
        }

        // ------------------------------------------------------------------ 2. maths
        static void Maths()
        {
            Check("audio.slider 100 % = 0 dB", Near(GameSettings.SliderToDb(1f), 0f), GameSettings.SliderToDb(1f));
            Check("audio.slider 50 % = -6.02 dB", Near(GameSettings.SliderToDb(0.5f), -6.0206f, 1e-3f), GameSettings.SliderToDb(0.5f));
            Check("audio.slider 10 % = -20 dB", Near(GameSettings.SliderToDb(0.1f), -20f, 1e-3f), GameSettings.SliderToDb(0.1f));
            Check("audio.slider 0 % = -80 dB", GameSettings.SliderToDb(0f) == -80f, GameSettings.SliderToDb(0f));
            Check("audio.slider 0.01 % clamps at -80 dB", GameSettings.SliderToDb(0.0001f) == -80f && GameSettings.SliderToDb(0.00005f) == -80f, GameSettings.SliderToDb(0.0001f));
            var db = MenuSettingsApplier.UserDb(new GameSettings());
            bool allZero = true; foreach (var x in db) allZero &= x == 0f;
            Check("audio.defaults write 0 dB on all seven exposed parents (renders unchanged)", allZero && MenuSettingsApplier.MixerParams.Length == 7, string.Join(",", MenuSettingsApplier.MixerParams));
            Check("mic.threshold -10 dBFS = sensitivity 0 (S§8.1), -20 = +10, -3 = -7", MenuSettingsApplier.SensitivityFor(-10f) == 0f && MenuSettingsApplier.SensitivityFor(-20f) == 10f && MenuSettingsApplier.SensitivityFor(-3f) == -7f, "");
            Check("glide.start at A, B after 40 s, hold 5 s, back at A after 85 s",
                  MenuBackdropGlide.PathAt(0f, 40f, 5f) == 0f && Near(MenuBackdropGlide.PathAt(40f, 40f, 5f), 1f) && Near(MenuBackdropGlide.PathAt(44f, 40f, 5f), 1f) &&
                  Near(MenuBackdropGlide.PathAt(85f, 40f, 5f), 0f) && Near(MenuBackdropGlide.PathAt(89f, 40f, 5f), 0f) && Near(MenuBackdropGlide.PathAt(90f, 40f, 5f), 0f), "");
            Check("glide.smoothstep: half way at 20 s, slow ends", Near(MenuBackdropGlide.PathAt(20f, 40f, 5f), 0.5f) && MenuBackdropGlide.PathAt(2f, 40f, 5f) < 0.02f, MenuBackdropGlide.PathAt(2f, 40f, 5f));
            Check("subtitle.sizes 33 / 46 / 60 px at 1080p", Near(MenuSettingsTable.SubtitleSizes[0] * 2.4f, 33f) && Near(MenuSettingsTable.SubtitleSizes[1] * 2.4f, 46f) && Near(MenuSettingsTable.SubtitleSizes[2] * 2.4f, 60f), "");
            var sd = new SaveData { dayIndex = 0, clockMinutes = 21 * 60 + 40 };
            Check("text.English date fallback without a Japanese font", MenuTexts.ShortDate(sd, null) == "Fri 15 Aug, 21:40" && MenuTexts.LongDate(sd, null) == "Friday 15 August, 21:40",
                  MenuTexts.ShortDate(sd, null) + " / " + MenuTexts.LongDate(sd, null));
        }

        // ------------------------------------------------------------------ 3. UI build
        static void UiBuild()
        {
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var camGo = new GameObject("TestMenuCam"); var cam = camGo.AddComponent<Camera>();
            var rig = camGo.AddComponent<FtfViewpointRig>(); rig.rigName = "Menu"; rig.fieldOfView = 47.3f;
            var swGo = new GameObject("RigSwitcher"); var sw = swGo.AddComponent<FtfRigSwitcher>(); sw.rigs = new List<FtfViewpointRig> { rig };
            var a = new MenuBuildAssets
            {
                interBold = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(FtfUiBuilder.InterBold.asset),
                interMedium = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(FtfUiBuilder.InterMedium.asset),
                interRegular = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(FtfUiBuilder.InterRegular.asset),
                serif = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(FtfUiBuilder.Serif.asset),
                mono = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(FtfUiBuilder.Mono.asset),
                switcher = sw, menuRig = rig, createEventSystem = true, createMic = true,
            };
            var cardPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(FtfUiBuilder.TitleCardPath);
            if (cardPrefab != null) a.loadingCard = ((GameObject)PrefabUtility.InstantiatePrefab(cardPrefab)).GetComponent<FtfTitleCard>();
            var root = new GameObject("GameRuntime");
            var mc = built = MenuBuilder.Build(root.transform, a);

            var missing = new List<string>();
            foreach (var id in GameAssembler.MenuPageIds) if (mc.Page(id) == null) missing.Add(id);
            Check("ui.every page exists (" + GameAssembler.MenuPageIds.Length + ")", missing.Count == 0, missing.Count == 0 ? "ok" : string.Join(", ", missing));
            var noRow = new List<string>();
            foreach (var d in MenuSettingsTable.All) { var p = mc.Page(d.page); var it = p != null ? p.Find(d.id) : null; if (it == null || it.kind != d.kind) noRow.Add(d.id); }
            Check("ui.every setting has a row of its kind on its page", noRow.Count == 0, noRow.Count == 0 ? MenuSettingsTable.All.Count + " rows" : string.Join(", ", noRow));
            var ctl = mc.Page(MenuSettingsTable.Controls); var noBind = new List<string>();
            foreach (var r in MenuSettingsTable.Rebinds) if (ctl == null || ctl.Find(r.id) == null) noBind.Add(r.id);
            Check("ui.every rebind row + Reset all keys", noBind.Count == 0 && ctl != null && ctl.Find("reset_bindings") != null, noBind.Count == 0 ? MenuSettingsTable.Rebinds.Length + " rows" : string.Join(", ", noBind));
            var noReset = new List<string>();
            foreach (var pid in MenuSettingsTable.Pages) { var p = mc.Page(pid); if (p == null || p.Find("reset_page") == null || p.Find("back") == null) noReset.Add(pid); }
            Check("ui.Reset to defaults + Back on every options page", noReset.Count == 0, noReset.Count == 0 ? "ok" : string.Join(", ", noReset));
            GameInput.Ensure();
            var noKey = new List<string>();
            foreach (var r in MenuSettingsTable.Rebinds) { var act = GameInput.FindAction(r.action); if (MenuRebinder.PrimaryIndex(act, r.part) < 0) noKey.Add(r.id); }
            Check("ui.every rebind row finds its primary keyboard binding in GameControls", noKey.Count == 0, noKey.Count == 0 ? "ok" : string.Join(", ", noKey));

            var main = mc.Page("main");
            var order = new List<string>(); if (main != null) foreach (var it in main.items) order.Add(it.id);
            Check("ui.main entries Continue, New Game, Load, Options, Extras, Quit", string.Join(",", order) == "continue,newgame,load,options,extras,quit", string.Join(",", order));
            bool style = main != null;
            if (main != null) foreach (var it in main.items)
                    style &= it.label != null && it.label.font == a.interBold && Near(it.label.fontSize, 26f) && it.label.alignment == TextAlignmentOptions.Right &&
                             Near(it.normalColor.r * 1.36f, 0.82f, 0.01f) && it.focusColor == Color.white && it.nudge == new Vector2(-4f, 0f);
            Check("ui.main entries Inter Bold 26, right-aligned, off-white 0.82 after the menu gain, focus white + 4 left (RM C.2, FR-375)", style, "");
            Check("ui.wordmark in the U9 red, top right", mc.wordmark != null && mc.wordmark.color == MenuBuilder.WordmarkRed && mc.wordmark.alignment == TextAlignmentOptions.Right, mc.wordmark != null ? mc.wordmark.text : "null");
            Check("ui.Continue has the date / place line", main != null && main.Find("continue") != null && main.Find("continue").subLine != null, "");
            Check("ui.version label bottom left", mc.versionLabel != null && ((RectTransform)mc.versionLabel.transform).anchorMin == Vector2.zero, "");

            Check("ui.main canvas Screen Space - Camera, plane near + 0.04, bound to the menu camera",
                  mc.mainCanvas != null && mc.mainCanvas.renderMode == RenderMode.ScreenSpaceCamera && mc.mainCanvas.worldCamera == cam && Near(mc.mainCanvas.planeDistance, cam.nearClipPlane + 0.04f, 1e-4f),
                  mc.mainCanvas != null ? mc.mainCanvas.renderMode + " " + mc.mainCanvas.planeDistance : "null");
            Check("ui.overlay canvases (options 200, cards 210, preview 215, dialog 220)",
                  Ov(mc.overlayCanvas, 200) && Ov(mc.cardCanvas, 210) && Ov(mc.previewCanvas, 215) && Ov(mc.dialogCanvas, 220), "");
            var panel = mc.panel != null ? (RectTransform)mc.panel.transform : null;
            var pimg = mc.panel != null ? mc.panel.GetComponent<Image>() : null;
            Check("ui.flat 70 % black panel on the right 45 %", panel != null && Near(panel.anchorMin.x, 0.55f) && panel.anchorMax == Vector2.one && pimg != null && pimg.color == new Color(0f, 0f, 0f, 0.7f) && pimg.sprite == null,
                  panel != null ? panel.anchorMin + " " + (pimg != null ? pimg.color.ToString() : "") : "null");
            bool scalers = true;
            var badScalers = new List<string>();
            foreach (var cv in root.GetComponentsInChildren<CanvasScaler>(true))
            {
                // the subtitle preview sits where the FtfLook HUD subtitle sits, and the loading card is the FtfLook title-card prefab:
                // both keep the FtfLook HUD scaler; every canvas the menus build themselves is 800 x 450 Expand
                bool hud = (mc.previewCanvas != null && cv.gameObject == mc.previewCanvas.gameObject) || cv.GetComponentInParent<FtfTitleCard>(true) != null;
                bool ok = hud ? cv.referenceResolution == FtfUiStyle.HudReference && cv.screenMatchMode == CanvasScaler.ScreenMatchMode.MatchWidthOrHeight && cv.matchWidthOrHeight == FtfUiStyle.HudMatch
                              : cv.referenceResolution == GameUi.ScreenReference && cv.screenMatchMode == CanvasScaler.ScreenMatchMode.Expand;
                if (!ok) badScalers.Add(cv.name);
            }
            scalers = badScalers.Count == 0;
            Check("ui.canvases 800 x 450 Expand (C-46; = FtfLook HUD units at 16:9); subtitle preview and loading card on the HUD's 800 x 600 match width", scalers, string.Join(", ", badScalers));
            int noFont = 0; foreach (var t in root.GetComponentsInChildren<TMP_Text>(true)) if (t.font == null) noFont++;
            Check("ui.every text has a font asset", noFont == 0, noFont + " without");
            int es = UnityEngine.Object.FindObjectsByType<UnityEngine.EventSystems.EventSystem>(FindObjectsInactive.Include, FindObjectsSortMode.None).Length;
            var mod = UnityEngine.Object.FindFirstObjectByType<UnityEngine.InputSystem.UI.InputSystemUIInputModule>(FindObjectsInactive.Include);
            Check("ui.one EventSystem with the Input System UI module", es == 1 && mod != null, es);
            Check("ui.brightness calibration: camera canvas, black + 3 marks (2 / 5 / 10)", mc.calibration != null && mc.calibrationBinder != null && mc.calibration.transform.childCount == 4 && !mc.calibration.activeSelf, "");
            Check("ui.first-launch brightness card has the 0.8-1.5 slider", mc.Page("fl_brightness") != null && mc.Page("fl_brightness").Find("brightness") != null &&
                  Near(mc.Page("fl_brightness").Find("brightness").min, 0.8f) && Near(mc.Page("fl_brightness").Find("brightness").max, 1.5f), "");
            Check("ui.first-launch mic card: Keep off / Turn on", mc.Page("fl_mic") != null && mc.Page("fl_mic").Find("keepoff") != null && mc.Page("fl_mic").Find("turnon") != null, "");
            Check("ui.subtitle preview in the HUD subtitle style (serif, #F4E352, 13.75 units)", mc.subtitlePreview != null && mc.subtitlePreview.font == a.serif &&
                  Same((Color32)mc.subtitlePreview.color, FtfUiStyle.SubtitleColor) && Near(mc.subtitlePreview.fontSize, FtfUiStyle.SubtitleSize), "");
            Check("ui.mic test meter + own recorder (closed) + game mic (closed, suspended on the Menu rig)", mc.micTest != null && mc.micTest.testMic != null && !mc.micTest.testMic.gameObject.activeSelf &&
                  mc.applier != null && mc.applier.gameMic != null && !mc.applier.gameMic.openOnEnable && mc.applier.gameMic.menuRig == rig, "");
            Check("ui.loading card (FtfTitleCard) wired", mc.loadingCard != null && mc.loadingCard.title != null, "");
            Check("ui.pause page Resume / Options / Load / Return to title / Quit game + last saved line",
                  mc.Page("pause") != null && mc.Page("pause").Find("resume") != null && mc.Page("pause").Find("title") != null && mc.Page("pause").Find("quit") != null && mc.lastSavedText != null, "");
            Check("ui.confirm dialog Yes / No", mc.Page("confirm") != null && mc.Page("confirm").Find("yes") != null && mc.Page("confirm").Find("no") != null && mc.confirmText != null, "");
            int pagesOff = 0; foreach (var p in mc.pages) if (p.gameObject.activeSelf) pagesOff++;
            Check("ui.all pages start hidden", pagesOff == 0, pagesOff + " visible");
            Check("ui.no extra AudioListener", UnityEngine.Object.FindObjectsByType<AudioListener>(FindObjectsInactive.Include, FindObjectsSortMode.None).Length == 0, "");
            var blocker = mc.dialogCanvas != null ? mc.dialogCanvas.transform.Find("Blocker") : null;
            var hit = blocker != null ? blocker.GetComponent<MenuHitArea>() : null;
            var brt = blocker as RectTransform;
            Check("ui.C1-A #8 confirm dialog has a full-screen click blocker under the box", hit != null && hit.raycastTarget && brt.anchorMin == Vector2.zero && brt.anchorMax == Vector2.one && blocker.GetSiblingIndex() == 0, blocker != null ? blocker.name : "none");
        }

        // ------------------------------------------------------------------ 6. full pass, package F
        const System.Reflection.BindingFlags Any = System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.Static | System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.NonPublic;
        static MenuController built;            // step 3's menu, still in the open scene

        static object Do(object o, string m, params object[] a) { return o.GetType().GetMethod(m, Any).Invoke(o, a); }
        static T Get<T>(object o, string f) { return (T)o.GetType().GetField(f, Any).GetValue(o); }
        static void Put(object o, string f, object v) { var t = o as Type; (t ?? o.GetType()).GetField(f, Any).SetValue(t != null ? null : o, v); }
        static int Lit(MenuPage p) { int n = 0; foreach (var it in p.items) if (it != null && it.gameObject.activeSelf && it.IsFocused) n++; return n; }

        static void FullPass()
        {
            var mc = built;
            string dir = Path.Combine(Path.GetTempPath(), "ftf_menu_tests_fr_" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(dir);
            string settings0 = JsonUtility.ToJson(GameSettings.Current), saves0 = SaveSystem.DirectoryOverride;
            var res0 = new List<Vector2Int>(MenuSettingsTable.Resolutions); var resNames0 = new List<string>(MenuSettingsTable.ResolutionNames);
            var focus0 = MenuController.WindowFocused;
            int vs = QualitySettings.vSyncCount, fr = Application.targetFrameRate;
            try
            {
                GameSettings.PathOverride = Path.Combine(dir, "settings.json");         // nothing here reaches the player's files
                SaveSystem.DirectoryOverride = dir; SaveSystem.InvalidateInfoCache();
                JsonUtility.FromJsonOverwrite(JsonUtility.ToJson(new GameSettings()), GameSettings.Current);
                var game = mc.GetComponentInParent<GameRoot>();
                if (game == null) game = mc.transform.root.gameObject.AddComponent<GameRoot>();
                game.sceneKey = "evening"; game.hostsMainMenu = true;
                Do(game, "Awake");
                mc.game = game;
                Put(typeof(BuildInfo), "label", "v9.9.9 (0123abc)");                    // a build with its commit; the Editor knows only "v0.2.0"
                Do(mc, "Awake");
                Check("FR X the corner of the menu names the build and its commit, on one line", mc.versionLabel.text == BuildInfo.Label && mc.versionLabel.GetPreferredValues(mc.versionLabel.text).x <= mc.versionLabel.rectTransform.rect.width, mc.versionLabel.text);
                Put(typeof(BuildInfo), "label", null);
                game.SetMode(GameMode.Menu);
                // the canvases as they are at 16:9 (800 x 450 units), whatever the batch Editor's own screen is
                foreach (var c in new[] { mc.overlayCanvas, mc.cardCanvas, mc.dialogCanvas })
                { c.renderMode = RenderMode.WorldSpace; ((RectTransform)c.transform).sizeDelta = GameUi.ScreenReference; }
                // the authors Σ64 and 渡辺仁 are drawn by the Japanese fallback, which GameFonts.Boot makes at the start of the game and edit mode by hand
                Check("FR 14-1 the Japanese fallback font", GameFonts.Japanese != null, GameFonts.ResourcePath);
                GameFonts.PatchLoaded();

                CreditsPage(mc);
                FocusAndWheel(mc);
                HiddenRows(mc);
                LoadRows(mc);
                DamagedSaveRow(mc);                                                     // FR X
                HintLines(mc);
                DisplayChoice(mc);
                PauseUnfocused(mc, game);
                LeaveQuestion(mc, game);                                                // R2P-3
                HeldKeys(mc, game);                                                     // R3F-4, R3F-8
                MutedAtTheLoad(mc);                                                     // R3F-3
                NotSaved(mc);                                                           // R3F-7
                WorldFade(mc, game);                                                    // R3A-5
            }
            catch (Exception e) { Check("FR package F checks ran to the end", false, e); }
            finally
            {
                MenuController.WindowFocused = focus0; MenuSettingsApplier.HoldDisplay = false;
                Time.timeScale = 1f; AudioListener.pause = false;
                QualitySettings.vSyncCount = vs; Application.targetFrameRate = fr;
                MenuSettingsTable.Resolutions.Clear(); MenuSettingsTable.Resolutions.AddRange(res0);
                MenuSettingsTable.ResolutionNames.Clear(); MenuSettingsTable.ResolutionNames.AddRange(resNames0);
                JsonUtility.FromJsonOverwrite(settings0, GameSettings.Current);
                GameSettings.PathOverride = null; SaveSystem.DirectoryOverride = saves0; SaveSystem.InvalidateInfoCache();
                var om = typeof(GameFonts).GetMethod("OnPlayMode", Any);                // takes the fallback out of the FtfLook assets again
                if (om != null) om.Invoke(null, new object[] { PlayModeStateChange.ExitingPlayMode });
                try { Directory.Delete(dir, true); } catch (Exception) { }
            }
            WindowSizes();
            QualityLevels(mc);
            KeyConflicts();
            Check("FR 02-19 GameInput.LookDegrees uses the pad's own sensitivity and invert (package G)",
                  File.ReadAllText("Assets/Game/Runtime/Core/GameInput.cs").Contains("stickSensitivity") && File.ReadAllText("Assets/Game/Runtime/Core/GameInput.cs").Contains("stickInvertY"), "source");
        }

        static void CreditsPage(MenuController mc)
        {
            var file = Resources.Load<TextAsset>(MenuTexts.CreditsResource);
            Check("FR 14-1 credits: Resources/" + MenuTexts.CreditsResource + ".txt exists (else the page shows the short built-in text)", file != null && file.text.Trim().Length > 0, file != null ? file.text.Length + " characters" : "missing");
            // every author of a CREDITS.md row with a CC BY licence, on the page and in the fallback: the licences ask for it
            var authors = new List<string>();
            foreach (var line in File.ReadAllLines("CREDITS.md"))
            {
                if (!line.StartsWith("|", StringComparison.Ordinal)) continue;
                var cells = line.Split('|'); bool by = false;
                foreach (var c in cells) by |= c.Trim().StartsWith("CC BY", StringComparison.Ordinal);
                if (!by || cells.Length < 5) continue;
                string name = System.Text.RegularExpressions.Regex.Replace(cells[3].Split('(')[0], "[\u3000-\u9fff]+", "").Trim();
                if (name.Length > 0 && !authors.Contains(name)) authors.Add(name);
            }
            foreach (var kv in new Dictionary<string, string> { { "page", MenuTexts.CreditsBody }, { "built-in text", MenuTexts.CreditsFallback } })
            {
                var missing = authors.FindAll(x => !kv.Value.Contains(x));
                Check("FR 14-1 credits " + kv.Key + ": every CC BY author of CREDITS.md, with the licence versions", authors.Count >= 5 && missing.Count == 0 && kv.Value.Contains("CC BY 4.0") && kv.Value.Contains("CC BY 3.0"),
                      authors.Count + " authors" + (missing.Count > 0 ? ", missing: " + string.Join(", ", missing) : ""));
                Check("FR 02-18 credits " + kv.Key + ": no placeholder", kv.Value.IndexOf('[') < 0, "");
            }
            // what the game shows and no more: the people and the clouds of the evening sky, not the furniture and skies of the Look Lab (Tools/check_credits.py holds every row)
            var absent = new[] { "Glasshouse Sunset", "Rogland Clear Night", "Kirill Sannikov" }.Where(MenuTexts.CreditsBody.Contains).Concat(
                new[] { "MakeHuman", "Evening Road 01 (Pure Sky)", "Kloofendal 48d Partly Cloudy (Pure Sky)" }.Where(x => !MenuTexts.CreditsBody.Contains(x))).ToArray();
            Check("R5H-3 credits: the page names the works the game uses, and none that only the Look Lab has", absent.Length == 0, string.Join(", ", absent));

            // what an old scene has stored in the page must not be what the player reads
            var p = mc.Page("credits"); var body = p.Find("body");
            body.label.text = "stored in the scene"; p.title.text = "OLD";
            Do(mc, "BindAll");
            mc.Push(p); Canvas.ForceUpdateCanvases(); p.Refit();
            Check("FR 14-1 credits: the opened page shows the current text and heading", body.label.text == MenuTexts.CreditsBody && p.title.text == MenuTexts.CreditsHeading, p.title.text);
            var lost = new List<char>();
            foreach (char ch in MenuTexts.CreditsBody) if (!char.IsWhiteSpace(ch) && !lost.Contains(ch) && !body.label.font.HasCharacter(ch, true, true)) lost.Add(ch);
            Check("FR 14-1 credits: every character can be drawn", lost.Count == 0, string.Join(" ", lost));
            var back = p.Find("back");
            Check("FR 14-1 credits: Back stays under the text", p.Reading && back.transform.parent == p.transform && p.Focused == back, back.transform.parent.name);
            body.label.text = MenuTexts.CreditsBody + "\n\n" + MenuTexts.CreditsBody + "\n\n" + MenuTexts.CreditsBody;      // longer than the page, whatever the file holds
            p.Refit(); float max = p.MaxScroll; int n = 0;
            while (p.ScrollY < max - 0.5f && n < 500) { p.Move(1); n++; }
            Check("FR 14-1 credits: Down reads a long text to the end, Back keeps the focus", max > 0f && p.ScrollY >= max - 0.5f && p.Focused == back, n + " steps, " + p.ScrollY + " of " + max);
            p.Move(-1); float up = p.ScrollY; p.Scroll(-3f);
            Check("FR 14-1 credits: Up and the wheel scroll too", up < max && p.ScrollY >= max - 0.5f, up + " / " + p.ScrollY);
            mc.ClearStack(); Do(mc, "BindAll");
            mc.Push(mc.Page("notices"));
            Check("FR 02-9 notices: the current text", mc.Page("notices").Find("body").label.text == MenuTexts.NoticeBody && mc.Page("fl_notice").fitBody.text == MenuTexts.NoticeCard && !MenuTexts.NoticeBody.Contains("one sequence"), "");
            mc.ClearStack();
            // the first card: the option against the flicker can be switched there, at once and before "Continue" (R2P-9)
            bool was = GameSettings.Current.reduceScreenEffects; GameSettings.Current.reduceScreenEffects = false;
            var card = mc.Page("fl_notice"); Put(mc, "noticeOpenedAt", Time.unscaledTime); mc.Push(card);
            var row = card.Find("reduceScreenEffects"); var go = card.Find("continue");
            bool first = row != null && row.gameObject.activeSelf && row.Focusable && card.Focused == null && !go.gameObject.activeSelf;
            card.Submit(); bool skipped = !GameSettings.Current.reduceScreenEffects;          // a press to get past the card changes nothing (F34-1)
            card.Move(1); bool moved = card.Focused == row; card.Step(1); bool on = GameSettings.Current.reduceScreenEffects;
            Put(mc, "noticeOpenedAt", -1000f); Do(mc, "TickNotice"); bool kept = card.Focused == row && go.gameObject.activeSelf; card.Move(1);
            Check("R2P-9 first card: 'Reduce screen effects' works before Continue is there, a press before that changes nothing, the switch keeps the focus", first && skipped && moved && kept && on && go.gameObject.activeSelf && card.Focused == go && row.gameObject.activeSelf && GameSettings.Current.reduceScreenEffects,
                  "row " + (row != null) + ", first " + first + ", on " + on + ", focus " + (card.Focused != null ? card.Focused.id : "none"));
            GameSettings.Current.reduceScreenEffects = was; mc.ClearStack();
        }

        static void FocusAndWheel(MenuController mc)
        {
            var main = mc.Page("main");
            main.Open("newgame"); main.Close(); main.Open("options");
            Check("FR 02-3 a page that is opened again has one highlighted row", Lit(main) == 1 && main.Focused != null && main.Focused.id == "options", Lit(main) + ", " + (main.Focused != null ? main.Focused.id : "none"));
            main.Close();

            mc.Push(mc.Page(MenuSettingsTable.Controls)); Canvas.ForceUpdateCanvases();
            var p = mc.Top; p.Refit();
            var under = p.items[p.items.Count / 2];                                      // the row that lies under a still pointer
            var m = UnityEngine.InputSystem.Mouse.current; Vector2 at = m != null ? m.position.ReadValue() : Vector2.zero;
            for (int i = 0; i < 60; i++) { p.Scroll(-1f); p.PointerFocus(under, at); }
            Check("FR 02-4 the wheel reaches the end of the list with the pointer on it", p.MaxScroll > 100f && p.ScrollY >= p.MaxScroll - 0.5f, p.ScrollY + " of " + p.MaxScroll);
            for (int i = 0; i < 80 && (p.Focused == null || p.Focused.id != "back"); i++) { p.Move(1); p.PointerFocus(under, at); }
            Check("FR 02-4 the arrow keys walk past a pointer that lies still", p.Focused != null && p.Focused.id == "back" && Lit(p) == 1, p.Focused != null ? p.Focused.id : "none");
            float y = p.ScrollY; p.PointerFocus(under, at + new Vector2(5f, 0f));
            Check("FR 02-4 a moved pointer takes the focus and the list stays", p.Focused == under && Near(p.ScrollY, y), p.Focused.id);
            mc.ClearStack();
        }

        static void HiddenRows(MenuController mc)
        {
            mc.Push(mc.Page(MenuSettingsTable.Subtitles));
            Check("FR 02-5 options that do nothing are hidden", !mc.Top.Find("speakerNames").gameObject.activeSelf && !mc.Top.Find("soundCaptions").gameObject.activeSelf && mc.Top.Find("subtitles").gameObject.activeSelf, "");
            mc.ClearStack(); mc.Push(mc.Page("options"));
            var cards = MenuController.FirstLaunchCards;
            GameSettings.Current.micEnabled = true; Do(mc.applier, "ApplyMic", GameSettings.Current, true);
            bool quiet = !mc.applier.gameMic.Wanted; GameSettings.Current.micEnabled = false;
            Check("FR 02-8 no microphone question, row or recording while nothing listens", MenuSettingsTable.MicInUse || (cards.Length == 3 && Array.IndexOf(cards, "fl_mic") < 0 && !mc.Top.Find(MenuSettingsTable.Mic).gameObject.activeSelf && quiet),
                  string.Join(",", cards) + " " + quiet);
            mc.ClearStack();
            var controls = mc.Page("pause").Find("controls");
            if (controls != null && controls.onSubmit != null) controls.onSubmit();
            Check("FR 13-6 pause menu: Controls opens the Controls page", mc.Top == mc.Page(MenuSettingsTable.Controls), mc.Top != null ? mc.Top.pageId : "none");
            mc.ClearStack();
        }

        static void LoadRows(MenuController mc)
        {
            Put(mc, "saves", new List<SaveData> { new SaveData { kind = SaveKind.Manual, slot = 0 }, new SaveData { kind = SaveKind.Manual, slot = 1 } });
            mc.Push(mc.Page("load"));
            var a = mc.Top.Find("save_0"); var b = mc.Top.Find("save_1");
            bool first = a.IsFocused && a.value.text == "<  Load  >" && b.value.text == "Load";
            mc.Top.Step(1); bool del = a.value.text == "<  Delete  >"; mc.Top.Move(1);
            Check("FR 02-16 load page: the focused row shows that there is a second choice", first && del && a.value.text == "Delete" && b.value.text == "<  Load  >", a.value.text + " / " + b.value.text);
            Check("FR 02-16 load page: a click on an arrow steps, a click on the word does not", MenuRow.ArrowSide(-48f, -50f, 0f) == -1 && MenuRow.ArrowSide(-2f, -50f, 0f) == 1 && MenuRow.ArrowSide(-25f, -50f, 0f) == 0 && MenuRow.ArrowSide(-90f, -50f, 0f) == 0, "");
            Check("FR 02-16 load page: the hint names Delete", mc.hintText.text == MenuTexts.LoadHint(GameInput.PadActive) && mc.hintText.text.Contains("Delete"), mc.hintText.text);
            mc.ClearStack(); Put(mc, "saves", new List<SaveData>());
        }

        // ---- FR X
        /// <summary>A file that cannot be read has a row on the load page: it says so and can only be deleted (01-12).</summary>
        static void DamagedSaveRow(MenuController mc)
        {
            string file = SaveSystem.PathOf(SaveKind.Manual, 2);
            Directory.CreateDirectory(Path.GetDirectoryName(file)); File.WriteAllText(file, "{ \"saveVersion\": 1, \"kind"); SaveSystem.InvalidateInfoCache();
            Do(mc, "OpenLoad", false);
            var row = mc.Top.Find("save_0"); bool shown = row.gameObject.activeSelf && !mc.Top.Find("save_1").gameObject.activeSelf;
            string line = row.label.text + " / " + row.subLine.text + " / " + row.value.text;
            bool main = mc.Page("main").Find("load").visibleWhen();
            Do(mc, "LoadRowChosen", 0); bool asks = mc.Top == mc.Page("confirm") && File.Exists(file);
            var yes = mc.Page("confirm").Find("yes"); if (asks) yes.onSubmit();
            Check("FR X load page: a damaged save has a row that says so and only deletes, after a question", shown && main && line == "Slot 2 / Cannot be read / Delete" && asks && !File.Exists(file) && mc.Top != mc.Page("load"),
                  line + ", shown " + shown + ", main " + main + ", asks " + asks + ", file " + File.Exists(file));
            mc.ClearStack(); if (File.Exists(file)) File.Delete(file); SaveSystem.InvalidateInfoCache();
        }

        static void HintLines(MenuController mc)
        {
            string longest = ""; foreach (var d in MenuSettingsTable.Rebinds) if (d.label.Length > longest.Length) longest = d.label;
            var lines = new[] { MenuTexts.NavHint(false), MenuTexts.NavHint(true), MenuTexts.LoadHint(false), MenuTexts.LoadHint(true), MenuTexts.ReadHint(false), MenuTexts.ReadHint(true), MenuTexts.RebindHint, MenuTexts.SettingsNotSaved,
                                "Left Shift was used by " + longest + ". The keys were swapped.", "Right Button is used by " + longest + ". Nothing was changed." };
            float w = 0f; string worst = "";
            foreach (var l in lines) { float x = mc.hintText.GetPreferredValues(l, float.PositiveInfinity, float.PositiveInfinity).x; if (x > w) { w = x; worst = l; } }
            Check("FR 02-6 every hint and rebind notice fits its one line (324 units)", w > 100f && w <= 324f, w.ToString("0") + ": " + worst);
        }

        static void DisplayChoice(MenuController mc)
        {
            var s = GameSettings.Current; var conf = mc.Page("confirm");
            MenuSettingsTable.Resolutions.Clear(); MenuSettingsTable.ResolutionNames.Clear();
            foreach (var v in new[] { Vector2Int.zero, new Vector2Int(3840, 2160), new Vector2Int(2560, 1440), new Vector2Int(1920, 1080), new Vector2Int(1280, 720) })
            { MenuSettingsTable.Resolutions.Add(v); MenuSettingsTable.ResolutionNames.Add(v.x + " x " + v.y); }
            var last = typeof(MenuSettingsApplier).GetField("lastDisplay", Any);
            Do(mc.applier, "ApplyDisplay", s, false); string key0 = (string)last.GetValue(null);

            mc.Push(mc.Page(MenuSettingsTable.Display)); var p = mc.Top; p.FocusId("resolution");
            p.Step(-1);
            Check("FR 02-7 resolution: Left from Native does not jump to the smallest mode", s.resolutionWidth == 0, s.resolutionWidth);
            bool box = false, applied = false;
            for (int i = 0; i < 3; i++) { p.Step(1); Do(mc.applier, "ApplyDisplay", s, false); box |= mc.Top == conf; applied |= (string)last.GetValue(null) != key0; }
            Check("FR 02-7 resolution: stepping through the list switches and asks nothing", !box && !applied && s.resolutionWidth == 1920, box + "/" + applied + "/" + s.resolutionWidth);
            Put(mc, "displayPendingAt", Time.unscaledTime); Do(mc, "Update"); Do(mc.applier, "ApplyDisplay", s, false);
            Check("FR 02-7 resolution: one second later it is applied and asked for once", mc.Top == conf && (string)last.GetValue(null) != key0, mc.Top != null ? mc.Top.pageId : "none");
            conf.onCancel(); Do(mc.applier, "ApplyDisplay", s, false);
            Check("FR 02-7 resolution: Revert goes back to the first values", mc.Top == p && s.resolutionWidth == 0 && s.resolutionHeight == 0 && (string)last.GetValue(null) == key0, s.resolutionWidth + "x" + s.resolutionHeight);
            p.FocusId("windowMode"); p.Step(1); mc.Pop();
            Check("FR 02-7 leaving the page inside that second asks at once", mc.Top == conf, mc.Top != null ? mc.Top.pageId : "none");
            conf.onCancel(); mc.ClearStack();
            Check("FR 02-7 ... and Revert restores the window mode", s.windowMode == 0 && !MenuSettingsApplier.HoldDisplay, s.windowMode);

            s.vSync = false; s.windowMode = 2; s.resolutionWidth = 1280; s.resolutionHeight = 720;
            mc.Push(p); bool capRow = p.Find("frameCap").gameObject.activeSelf;
            p.Find("reset_page").onSubmit();
            Check("FR 02-12 Reset to defaults asks before it keeps another display mode and lays the page out again", capRow && mc.Top == conf && !p.Find("frameCap").gameObject.activeSelf && s.vSync, capRow + "/" + (mc.Top != null ? mc.Top.pageId : "none"));
            conf.onCancel();
            Check("FR 02-12 ... and Revert brings the old one back", s.windowMode == 2 && s.resolutionWidth == 1280 && s.resolutionHeight == 720, s.windowMode + " " + s.resolutionWidth);
            mc.ClearStack();
            s.windowMode = 0; s.resolutionWidth = s.resolutionHeight = 0;
        }

        static void WindowSizes()
        {
            var full = MenuSettingsApplier.WindowSize(0, 0, 0, 2560, 1440); var win = MenuSettingsApplier.WindowSize(0, 0, 2, 2560, 1440); var odd = MenuSettingsApplier.WindowSize(0, 0, 2, 1366, 768);
            Check("FR 02-13 windowed at Native is 80 % of the desktop, fullscreen the whole", full == new Vector2Int(2560, 1440) && win == new Vector2Int(2048, 1152) && odd.x % 2 == 0 && odd.y % 2 == 0 && odd.x < 1366 && odd.y < 768, full + " " + win + " " + odd);
            Check("FR 02-13 a chosen size that fits is kept, one that does not becomes 80 %", MenuSettingsApplier.WindowSize(1280, 720, 2, 1920, 1080) == new Vector2Int(1280, 720) && MenuSettingsApplier.WindowSize(1920, 1080, 2, 1920, 1080) == new Vector2Int(1536, 864) &&
                  MenuSettingsApplier.WindowSize(3840, 2160, 1, 1920, 1080) == new Vector2Int(3840, 2160), "");
        }

        static string QualityNow()
        {
            return QualitySettings.shadowResolution + " " + QualitySettings.shadowDistance + " m " + QualitySettings.shadowCascades + " " + QualitySettings.shadowmaskMode + " lod " + QualitySettings.lodBias
                   + " mip " + QualitySettings.globalTextureMipmapLimit + " msaa " + QualitySettings.antiAliasing;
        }

        static void QualityLevels(MenuController mc)
        {
            string high = QualityNow(); float lod = QualitySettings.lodBias; int mip = QualitySettings.globalTextureMipmapLimit, aa = QualitySettings.antiAliasing;
            try
            {
                Do(mc.applier, "ApplyQuality", 0, true);
                Check("FR 12-8 Low: 40 m, 2 cascades, lamp shadows from the bake, near detail, full textures, same picture", QualitySettings.shadowResolution == ShadowResolution.Low && QualitySettings.shadowDistance <= 40f && QualitySettings.shadowCascades == 2 &&
                      QualitySettings.shadowmaskMode == ShadowmaskMode.Shadowmask && QualitySettings.lodBias <= 0.5f && QualitySettings.lodBias <= lod && QualitySettings.globalTextureMipmapLimit == mip && QualitySettings.antiAliasing == aa, QualityNow());
                Do(mc.applier, "ApplyQuality", 1, true);
                Check("FR 12-8 Medium: 80 m, 2 cascades, the rest as High", QualitySettings.shadowResolution == ShadowResolution.Medium && QualitySettings.shadowDistance <= 80f && QualitySettings.shadowCascades == 2 && QualitySettings.shadowmaskMode == ShadowmaskMode.DistanceShadowmask && Near(QualitySettings.lodBias, lod), QualityNow());
            }
            finally { Do(mc.applier, "ApplyQuality", 2, true); }
            Check("FR 12-8 High is the project's own setting again", QualityNow() == high, QualityNow());
            Check("FR 12-8 Low keeps contact shadows and edge smoothing until that is decided (FR-63)", !MenuSettingsApplier.LowDropsAoAndMsaa, "");
            var dd = typeof(Iwatsuki.IwTrafficSystem).Assembly.GetType("Iwatsuki.IwDrawDistance");
            if (dd != null) Check("FR 12-8 the levels set the prop distances of IwDrawDistance (package H)", File.ReadAllText("Assets/Game/Runtime/Menu/MenuSettingsApplier.cs").Contains("IwDrawDistance.SetDistances("), "source");
        }

        static void KeyConflicts()
        {
            var src = Resources.Load<UnityEngine.InputSystem.InputActionAsset>("GameControls");
            var asset = UnityEngine.Object.Instantiate(src);
            try
            {
                Func<string, UnityEngine.InputSystem.InputAction> A = n => asset.FindActionMap("Player").FindAction(n) ?? asset.FindActionMap("Ride").FindAction(n);
                Func<string, string, string> Path0 = (n, part) => A(n).bindings[MenuRebinder.PrimaryIndex(A(n), part)].effectivePath;
                Func<string, string, string, string> Bind = (n, part, path) =>
                {
                    var a = A(n); int i = MenuRebinder.PrimaryIndex(a, part); string old = a.bindings[i].effectivePath;
                    UnityEngine.InputSystem.InputActionRebindingExtensions.ApplyBindingOverride(a, i, path);
                    return MenuRebinder.ResolveConflicts(a, i, old);
                };
                Check("FR 03-12 V holds the phone close, the right mouse button and the left trigger too", Path0("PhoneFocus", null) == "<Keyboard>/v" && Has(A("PhoneFocus"), "<Mouse>/rightButton") && Has(A("PhoneFocus"), "<Gamepad>/leftTrigger"), Path0("PhoneFocus", null));

                var noisy = new List<string>();                                          // every key moved away and back to its default: free again
                foreach (var d in MenuSettingsTable.Rebinds)
                {
                    string def = Path0(d.action, d.part);
                    string n1 = Bind(d.action, d.part, "<Keyboard>/f9"), n2 = Bind(d.action, d.part, def);
                    if (n1 != "" || n2 != "" || Path0(d.action, d.part) != def) noisy.Add(d.id + " '" + n1 + "' '" + n2 + "'");
                }
                Check("FR 02-10 / 02-11 every row takes a free key and its own default again without a notice", noisy.Count == 0, string.Join("; ", noisy));

                string bell = Bind("Phone", null, "<Keyboard>/f");
                Check("FR 02-10 the phone on the bell's key swaps the two", Path0("Phone", null) == "<Keyboard>/f" && Path0("Bell", null) == "<Keyboard>/tab" && bell.Contains("Bike: bell"), bell);
                UnityEngine.InputSystem.InputActionRebindingExtensions.RemoveAllBindingOverrides(asset);
                string app = Bind("Mode", null, "<Keyboard>/1");
                Check("FR 02-10 a riding key on an app key swaps the two", Path0("Mode", null) == "<Keyboard>/1" && Path0("App1", null) == "<Keyboard>/m" && app.Contains("Phone app 1"), app);
                UnityEngine.InputSystem.InputActionRebindingExtensions.RemoveAllBindingOverrides(asset);
                string tab = Bind("Pedal", null, "<Keyboard>/tab");
                Check("FR 02-10 no swap that would give the phone a walking key", Path0("Pedal", null) == "<Keyboard>/w" && Path0("Phone", null) == "<Keyboard>/tab" && tab.Contains("Nothing was changed"), tab);
                string walk = Bind("Interact", null, "<Keyboard>/f");
                Check("FR 02-10 keys that share on purpose stay free (Interact on the bell's key)", walk == "" && Path0("Interact", null) == "<Keyboard>/f" && Path0("Bell", null) == "<Keyboard>/f", walk);
                UnityEngine.InputSystem.InputActionRebindingExtensions.RemoveAllBindingOverrides(asset);
                string rmb = Bind("Sprint", null, "<Mouse>/rightButton");
                var pf = A("PhoneFocus");                                                // its right mouse button is shared with "Put back" by default
                UnityEngine.InputSystem.InputActionRebindingExtensions.ApplyBindingOverride(pf, 0, "<Mouse>/rightButton");
                string own = MenuRebinder.ResolveConflicts(pf, 0, "<Keyboard>/k");
                Check("FR 02-11 a binding takes its own default key again", own == "" && pf.bindings[0].effectivePath == "<Mouse>/rightButton", own);
                Check("FR 02-11 a notice uses the names of the page", rmb.Contains("Put back") && Path0("Sprint", null) == "<Keyboard>/leftShift", rmb);
            }
            finally { UnityEngine.Object.DestroyImmediate(asset); }
        }

        /// <summary>"Quit game" and "Return to title" say what becomes of the progress, and save it when that is possible (R2P-3, R2P-11).</summary>
        static void LeaveQuestion(MenuController mc, GameRoot game)
        {
            Check("R2P-11 the line about lost progress has no brackets in brackets", MenuTexts.UnsavedLine("4 min ago (Autosave)") == "Progress since the last save, 4 min ago (Autosave), will be lost.", MenuTexts.UnsavedLine("4 min ago (Autosave)"));
            var s = game.gameObject.AddComponent<SaveSystem>(); var saves0 = game.Saves; game.Saves = s;
            try
            {
                s.NewGame(); game.SetMode(GameMode.Playing);
                Do(mc, "OpenPause"); var pause = mc.Page("pause"); bool open = mc.Top == pause;
                pause.Find("title").onSubmit(); string free = mc.confirmText.text; bool no = mc.Top.Focused != null && mc.Top.Focused.id == "no";
                float h = mc.confirmText.GetPreferredValues(free, mc.confirmText.rectTransform.rect.width, float.PositiveInfinity).y;
                mc.Top.Find("no").onSubmit(); bool untouched = !SaveSystem.Info(SaveKind.Auto, 0).exists && mc.Top == pause;
                game.InCar = true; pause.Find("quit").onSubmit(); string ride = mc.confirmText.text; mc.Top.Find("no").onSubmit(); game.InCar = false;
                Check("R2P-3 the box says that the progress is saved, or why not and what is lost", open && no && untouched && h > 1f && free == "Return to the title?\nYour progress will be saved."
                      && ride == "Quit the game?\nThe game cannot be saved during a ride. " + MenuTexts.UnsavedLine(""), free.Replace("\n", " | ") + " // " + ride.Replace("\n", " | "));
                bool left = false;
                Do(mc, "AskLeave", MenuTexts.QuitAsk, "Quit game", (Action)(() => left = true)); mc.Top.Find("yes").onSubmit();
                Check("R2P-3 yes: an autosave is written, then the game is left", left && SaveSystem.Info(SaveKind.Auto, 0).exists && s.LastSavedLabel().EndsWith("(Autosave)"), left + ", " + s.LastSavedLabel());
                // the folder cannot be written: asked again
                left = false; string dir = SaveSystem.DirectoryOverride, file = Path.Combine(dir, "not_a_folder"); File.WriteAllText(file, "x");
                var log = Debug.unityLogger; bool on = log.logEnabled;
                Do(mc, "AskLeave", MenuTexts.QuitAsk, "Quit game", (Action)(() => left = true));
                SaveSystem.DirectoryOverride = Path.Combine(file, "saves"); SaveSystem.InvalidateInfoCache(); log.logEnabled = false;
                try { mc.Top.Find("yes").onSubmit(); } finally { log.logEnabled = on; SaveSystem.DirectoryOverride = dir; SaveSystem.InvalidateInfoCache(); }
                bool again = !left && mc.Top == mc.Page("confirm") && mc.confirmText.text.StartsWith("The game could not be saved."); string failed = mc.confirmText.text;
                if (again) mc.Top.Find("yes").onSubmit();
                Check("R2P-3 a save that cannot be written asks again before anything is lost", again && left, failed.Replace("\n", " | ") + ", left " + left);
                mc.Resume();
            }
            finally { game.InCar = false; game.Saves = saves0; UnityEngine.Object.DestroyImmediate(s); mc.ClearStack(); Time.timeScale = 1f; AudioListener.pause = false; SaveSystem.InvalidateInfoCache(); }
        }

        /// <summary>Runs a routine and the routines it waits for to the end, without frames.</summary>
        static void Drain(System.Collections.IEnumerator it) { for (int i = 0; i < 1000 && it.MoveNext(); i++) { var inner = it.Current as System.Collections.IEnumerator; if (inner != null) Drain(inner); } }

        /// <summary>R3A-5 / FR-414: what the mixer gets when the pause menu is left for the title, and when play begins again.</summary>
        static void WorldFade(MenuController mc, GameRoot game)
        {
            float l = 1f; string way = "";
            foreach (float b in new[] { 0f, 0.25f, 0.5f, 1f, 0.6f, 0f }) { l = WorldSound.Step(l, true, b, false, 0.1f); way += l.ToString("0.00") + " "; }
            Check("R3A-5 the world is never louder than the picture is bright, and silent behind the loading card", way == "1.00 0.75 0.50 0.00 0.00 0.00 ", way);
            float held = WorldSound.Step(0f, false, 1f, true, 5f), t = 0f; l = 0f; while (l < 1f && t < 5f) { l = WorldSound.Step(l, false, 0f, false, 0.05f); t += 0.05f; }
            Check("R3A-5 held in the menu, back within 1.5 s in play", held == 0f && t > 1.4f && t < 1.6f, held + ", " + t.ToString("0.00") + " s");

            float fadeS = mc.fadeSeconds, black = mc.fade.Alpha;
            try
            {
                WorldSound.Open(); mc.fadeSeconds = 0f; mc.fade.Alpha = 0f; GameSettings.Current.volFoley = 0.5f;
                Func<string> mixer = () => { Do(mc.applier, "LateUpdate"); var w = new string[MenuSettingsApplier.MixerParams.Length]; for (int i = 0; i < w.Length; i++) w[i] = mc.applier.ParamDb(i).ToString("0"); return string.Join("/", w); };
                game.SetMode(GameMode.Playing); string play = mixer();
                Do(mc, "OpenPause"); string paused = mixer();
                Drain((System.Collections.IEnumerator)Do(mc, "LeaveToBlack")); string left = mixer(); bool runs = !AudioListener.pause && Time.timeScale == 1f && game.Mode == GameMode.Loading;
                mc.fade.Alpha = 0f; string card = mixer();                              // the card's black instead of the fade's
                game.SetMode(GameMode.Playing); for (int i = 0; i < 20; i++) WorldSound.Tick(0.1f); string back = mixer();
                Check("R3A-5 leaving from the pause menu: ambience, foley, voice and stings at -80 dB before the old scene runs again; menu sounds and music stay",
                      play == "0/0/-6/0/0/0/0" && paused == play && left == "0/-80/-80/-80/-80/0/0" && card == left && runs, play + "  " + left + "  " + card);
                Check("R3A-5 play begins: the player's own volumes again", back == play, back);
            }
            finally { mc.fadeSeconds = fadeS; mc.fade.Alpha = black; GameSettings.Current.volFoley = 1f; WorldSound.Open(); Time.timeScale = 1f; AudioListener.pause = false; mc.ClearStack(); game.SetMode(GameMode.Playing); }
        }

        static void PauseUnfocused(MenuController mc, GameRoot game)
        {
            Do(mc, "OnEnable");
            try
            {
                MenuController.WindowFocused = () => false;
                game.SetMode(GameMode.Loading); Put(mc, "busy", true); game.SetMode(GameMode.Playing);
                Do(mc, "Update"); bool waits = game.Mode == GameMode.Playing && Get<bool>(mc, "pausePending");
                Put(mc, "busy", false); Do(mc, "Update");
                Check("FR 01-11 play that starts without the window's focus pauses, once the load has let go", waits && game.Mode == GameMode.Paused, waits + "/" + game.Mode);
                mc.Resume(); Do(mc, "Update");
                Check("FR 01-11 Resume does not pause again", game.Mode == GameMode.Playing, game.Mode);
                GameSettings.Current.pauseOnFocusLoss = false;
                game.SetMode(GameMode.Scripted); game.SetMode(GameMode.Playing); Do(mc, "Update");
                Check("FR 01-11 not with the option off", game.Mode == GameMode.Playing, game.Mode);
                GameSettings.Current.pauseOnFocusLoss = true;
                game.SetMode(GameMode.Scripted); mc.ToolEnterPlay(); Do(mc, "Update");
                Check("FR 01-11 not in a tool run", game.Mode == GameMode.Playing, game.Mode);
            }
            finally { Do(mc, "OnDisable"); }
        }

        // ------------------------------------------------------------------ 5. review C1-A fixes
        static void ReviewFixes()
        {
            // #14: a corrupt settings.json falls back to its .bak (first launch flag and bindings survive)
            string dir = Path.Combine(Path.GetTempPath(), "ftf_menu_tests_bak_" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(dir);
            try
            {
                string path = Path.Combine(dir, "settings.json");
                var a = new GameSettings { firstLaunchDone = true, bindingOverrides = "{\"bindings\":[]}", fov = 70f };
                AtomicFile.WriteAllText(path, JsonUtility.ToJson(a, true));
                AtomicFile.WriteAllText(path, JsonUtility.ToJson(a, true));              // .bak = a
                File.WriteAllText(path, "{ not json");
                var r = GameSettings.LoadFrom(path);
                Check("C1-A #14 settings: corrupt file falls back to .bak", r.firstLaunchDone && r.fov == 70f && r.bindingOverrides == a.bindingOverrides, r.firstLaunchDone + " fov " + r.fov);
                File.Delete(path + ".bak");
                var d = GameSettings.LoadFrom(path);
                Check("C1-A #14 settings: defaults when neither reads", !d.firstLaunchDone && d.fov == 60f, d.fov);
            }
            finally { try { Directory.Delete(dir, true); } catch (Exception) { } }

            // #11: rebinding on a separate copy of the actions (never the player's run-time asset)
            var src = Resources.Load<UnityEngine.InputSystem.InputActionAsset>("GameControls");
            var asset = src != null ? UnityEngine.Object.Instantiate(src) : null;
            if (asset == null) { Check("C1-A #11 rebind: GameControls loads", false, "missing"); }
            else
            {
                try
                {
                    var player = asset.FindActionMap("Player", true);
                    var back = player.FindAction("Back"); var interact = player.FindAction("Interact"); var sprint = player.FindAction("Sprint");
                    int bi = MenuRebinder.PrimaryIndex(back, null);
                    Check("C1-A #11 rebind: Put back row = the keyboard key Q (not the right mouse button)", bi >= 0 && back.bindings[bi].effectivePath == "<Keyboard>/q", bi >= 0 ? back.bindings[bi].effectivePath : "none");
                    int ii = MenuRebinder.PrimaryIndex(interact, null);
                    string old = interact.bindings[ii].effectivePath;
                    UnityEngine.InputSystem.InputActionRebindingExtensions.ApplyBindingOverride(interact, ii, "<Keyboard>/q");
                    string n1 = MenuRebinder.ResolveConflicts(interact, ii, old);
                    Check("C1-A #11 rebind: a key used by another row is swapped", interact.bindings[ii].effectivePath == "<Keyboard>/q" && back.bindings[bi].effectivePath == old && n1.Contains("swapped"), back.bindings[bi].effectivePath + " / " + n1);
                    int si = MenuRebinder.PrimaryIndex(sprint, null);
                    string sold = sprint.bindings[si].effectivePath;
                    UnityEngine.InputSystem.InputActionRebindingExtensions.ApplyBindingOverride(sprint, si, "<Mouse>/rightButton");
                    string n2 = MenuRebinder.ResolveConflicts(sprint, si, sold);
                    Check("C1-A #11 rebind: a key held by a binding without a row is refused", sprint.bindings[si].effectivePath == sold && n2.Contains("Nothing was changed"), sprint.bindings[si].effectivePath + " / " + n2);
                    // C2-A #8: "Put back" rebound to a mouse side button keeps its row binding (not the right mouse button at index 0)
                    UnityEngine.InputSystem.InputActionRebindingExtensions.ApplyBindingOverride(back, bi, "<Mouse>/backButton");
                    int bi2 = MenuRebinder.PrimaryIndex(back, null);
                    Check("C2-A #8 rebind: a row rebound to a mouse button keeps the same binding", bi2 == bi && back.bindings[bi2].effectivePath == "<Mouse>/backButton", bi + " -> " + bi2);
                }
                finally { UnityEngine.Object.DestroyImmediate(asset); }
            }

            // C2-A #3: a rebind that never gets a key cancels itself (pad-only players: B / Start cancel too, not testable without a pad)
            {
                var rb = new MenuRebinder(); bool doneCalled = false;
                var def = MenuSettingsTable.Rebinds.Length > 0 ? MenuSettingsTable.Rebinds[0] : null;
                bool begun = def != null && rb.Begin(def, () => doneCalled = true);
                typeof(MenuRebinder).GetField("startedAt", System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic)
                    .SetValue(rb, Time.unscaledTime - MenuRebinder.TimeoutSeconds - 1f);
                rb.Tick();
                Check("C2-A #3 rebind: times out after " + MenuRebinder.TimeoutSeconds + " s without a key", begun && !rb.Active && doneCalled && rb.ActiveId == null, begun + "/" + rb.Active + "/" + doneCalled);
                if (rb.Active) rb.Cancel();
            }

            // #3: gamepad bindings of the phone and inspect
            if (src != null)
            {
                var pm = src.FindActionMap("Player", true);
                bool shoulders = Has(pm.FindAction("AppPrev"), "<Gamepad>/leftShoulder") && Has(pm.FindAction("AppNext"), "<Gamepad>/rightShoulder");
                bool triggers = Has(pm.FindAction("Zoom"), "<Gamepad>/leftTrigger") && Has(pm.FindAction("Zoom"), "<Gamepad>/rightTrigger");
                Check("C1-A #3 pad: LB / RB switch apps, LT / RT zoom", shoulders && triggers, shoulders + "/" + triggers);
            }
            var bgo = new GameObject("NavTest"); var btn = GameUi.Button("B", bgo.transform, null, Color.white);
            Check("C1-A #3 pad: phone buttons navigate automatically", btn.navigation.mode == Navigation.Mode.Automatic, btn.navigation.mode);
            UnityEngine.Object.DestroyImmediate(bgo);

            // #4: the pause waits for a pending sting (KPhase.Dip) and for the start of a death stack's layers
            var sgo = new GameObject("StingTest"); var dir2 = sgo.AddComponent<FtfStingDirector>();
            var mgo = new GameObject("MenuTest"); var mc = mgo.AddComponent<MenuController>();
            try
            {
                const System.Reflection.BindingFlags F = System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic;
                typeof(MenuController).GetField("stings", F).SetValue(mc, dir2);
                var track = typeof(MenuController).GetMethod("TrackStings", F);
                var kf = typeof(FtfStingDirector).GetField("kPhase", F);
                bool idle = (bool)track.Invoke(mc, null);
                kf.SetValue(dir2, FtfStingDirector.KPhase.Dip);
                bool dip = (bool)track.Invoke(mc, null);
                kf.SetValue(dir2, FtfStingDirector.KPhase.Sting);
                bool sting = (bool)track.Invoke(mc, null);
                kf.SetValue(dir2, FtfStingDirector.KPhase.Idle);
                typeof(FtfStingDirector).GetField("death", F).SetValue(dir2, true);
                bool death = (bool)track.Invoke(mc, null);
                Check("C1-A #4 pause deferred while a sting is pending (Dip) or the death stack starts; not when idle / playing", !idle && dip && !sting && death, idle + "/" + dip + "/" + sting + "/" + death);
            }
            catch (Exception e) { Check("C1-A #4 pause deferral reachable", false, e.Message); }
            finally { UnityEngine.Object.DestroyImmediate(mgo); UnityEngine.Object.DestroyImmediate(sgo); }
        }

        static bool Has(UnityEngine.InputSystem.InputAction a, string path)
        {
            if (a == null) return false;
            foreach (var b in a.bindings) if (b.path == path) return true;
            return false;
        }

        static bool Same(Color32 a, Color32 b) { return a.r == b.r && a.g == b.g && a.b == b.b && a.a == b.a; }

        static bool Ov(Canvas c, int order) { return c != null && c.renderMode == RenderMode.ScreenSpaceOverlay && c.sortingOrder == order; }

        // ------------------------------------------------------------------ 4. pose
        static void Pose()
        {
            string path = GameAssembler.ScenePaths[0];
            if (!File.Exists(path)) { Check("pose.evening scene exists", false, path); return; }
            var scene = EditorSceneManager.OpenScene(path, OpenSceneMode.Single);
            Physics.SyncTransforms();
            var sceneMenus = UnityEngine.Object.FindFirstObjectByType<MenuController>(FindObjectsInactive.Include);
            var old = new List<string>();
            if (sceneMenus != null)
            {
                foreach (var d in MenuSettingsTable.All) { var pg = sceneMenus.Page(d.page); if (pg == null || pg.Find(d.id) == null) old.Add(d.id); }
                var pp = sceneMenus.Page("pause"); if (pp == null || pp.Find("controls") == null) old.Add("pause.controls");
            }
            Check("scene.the assembled evening scene has every row of today's menu (else run GameAssembler.AssembleAllBatch)", sceneMenus != null && old.Count == 0, sceneMenus == null ? "no menus" : string.Join(", ", old));
            MenuBackdropGlide glide = null;
            foreach (var go in scene.GetRootGameObjects())
                if (go.name == GameAssembler.RootName) { var t = go.transform.Find("MenuRig"); if (t != null) glide = t.GetComponent<MenuBackdropGlide>(); }
            var ctx = new GameAssembler.Ctx { scene = scene, sceneKey = "evening" };
            if (glide == null)
            {
                Debug.Log("FTF-CHECK menus.pose: no assembled MenuRig in " + path + ", running MenuPoseFinder on the world");
                IwLayout L = null; try { L = IwLayout.Load(); } catch (Exception e) { Check("pose.layout readable", false, e.Message); return; }
                var p = MenuPoseFinder.Find(L);
                GameAssembler.CheckPose(ctx, p);
            }
            else
            {
                Vector3 aim; var targets = MenuPoseFinder.Targets(out aim);
                float dist = Vector2.Distance(new Vector2(glide.positionA.x, glide.positionA.z), new Vector2(aim.x, aim.z));
                RaycastHit h; float feet = glide.positionA.y - MenuPoseFinder.EyeHeight;
                if (Physics.Raycast(new Vector3(glide.positionA.x, feet + 2.5f, glide.positionA.z), Vector3.down, out h, 10f, ~0, QueryTriggerInteraction.Ignore)) feet = h.point.y;
                var p = new MenuPoseFinder.Pose
                {
                    found = true, posA = glide.positionA, posB = glide.positionB, eulerA = glide.eulerA, eulerB = glide.eulerB, distance = dist, aim = aim,
                    feetA = new Vector3(glide.positionA.x, feet, glide.positionA.z), where = "assembled MenuRig",
                    overlapA = MenuPoseFinder.Overlaps(new Vector3(glide.positionA.x, feet, glide.positionA.z)),
                    overlapB = MenuPoseFinder.Overlaps(glide.positionB - Vector3.up * MenuPoseFinder.EyeHeight),
                    clearA = targets != null ? MenuPoseFinder.ClearRays(glide.positionA, targets) : 0,
                    clearB = targets != null ? MenuPoseFinder.ClearRays(glide.positionB, targets) : 0,
                    near = MenuPoseFinder.NearHits(glide.positionA, glide.eulerA) + MenuPoseFinder.NearHits(glide.positionB, glide.eulerB),
                };
                GameAssembler.CheckPose(ctx, p);
                Check("pose.glide timing 40 s travel, 5 s hold", glide.travelSeconds == 40f && glide.holdSeconds == 5f, glide.travelSeconds + "/" + glide.holdSeconds);
            }
            fails += ctx.fails;
        }

        // ---- FR H
        /// <summary>The player walks and pauses: the direction that is still held is no key press of the page. Alt with Enter belongs to the window.</summary>
        static void HeldKeys(MenuController mc, GameRoot game)
        {
            Do(mc, "OnEnable");
            using (var hands = new TestInput())
                try
                {
                    var pause = mc.Page("pause"); Func<string> focus = () => mc.Top != null && mc.Top.Focused != null ? mc.Top.Focused.id : "none";
                    Action frame = () => { Put(mc, "ignoreInputUntilFrame", -1); Do(mc, "Update"); };
                    foreach (bool stick in new[] { false, true })
                    {
                        Action<float> walk = v => { if (stick) hands.Stick(new Vector2(0f, v)); else if (v != 0f) hands.Keys(v > 0f ? Key.W : Key.S); else hands.Keys(); };
                        game.SetMode(GameMode.Playing); walk(1f); frame(); hands.Frame(); frame();
                        Do(mc, "OpenPause"); string held = "";
                        for (int i = 0; i < 4; i++) { hands.Frame(); frame(); held += focus() + " "; }
                        if (stick) foreach (float v in new[] { 0.45f, 0.6f, 0.4f, 0.7f }) { walk(v); frame(); held += focus() + " "; }      // it trembles while it is held
                        bool repeats = !float.IsPositiveInfinity(Get<float>(mc, "navRepeatV"));
                        walk(0f); frame(); walk(-1f); frame(); string down = focus(); walk(0f); frame(); walk(1f); frame(); string up = focus(); walk(0f); frame();
                        Check("R3F-4 pause with " + (stick ? "the stick" : "W") + " held: the focus stays on Resume, the next press moves it", held.Replace("resume ", "") == "" && !repeats && down != "resume" && down != "none" && up == "resume",
                              held + "repeats " + repeats + ", then " + down + ", " + up);
                        mc.Resume();
                    }
                    game.SetMode(GameMode.Playing); Do(mc, "OpenPause"); frame(); int chosen = 0; var was = pause.Find("resume").onSubmit; pause.Find("resume").onSubmit = () => chosen++;
                    try
                    {
                        hands.Keys(Key.LeftAlt); frame(); hands.Keys(Key.LeftAlt, Key.Enter); frame(); int alt = chosen; hands.Keys(); frame(); hands.Keys(Key.Enter); frame(); hands.Keys(); frame();
                        Check("R3F-8 Alt+Enter chooses nothing in a menu, Enter does", alt == 0 && chosen == 1, alt + " / " + chosen);
                    }
                    finally { pause.Find("resume").onSubmit = was; }
                    mc.Resume();
                }
                finally { Do(mc, "OnDisable"); mc.ClearStack(); Time.timeScale = 1f; AudioListener.pause = false; }
        }

        /// <summary>A scene that loads while another window is in front: no focus event comes, the mute has to be there from the start.</summary>
        static void MutedAtTheLoad(MenuController mc)
        {
            var focus = MenuController.WindowFocused; GameSettings.Current.muteWhenUnfocused = true; float behind = -1f, front = -1f;
            try
            {
                foreach (bool f in new[] { false, true })
                {
                    MenuController.WindowFocused = () => f; Do(mc.applier, "OnEnable");
                    if (f) front = AudioListener.volume; else behind = AudioListener.volume;
                    Do(mc.applier, "OnDisable");
                }
                Check("R3F-3 mute without focus: a scene that loads behind another window is silent, one in front is not", behind == 0f && front == 1f, behind + " / " + front);
                // the start of the program: no focus yet when the first scene wakes up, and no event when it comes
                MenuController.WindowFocused = () => false; Do(mc.applier, "OnEnable"); float start = AudioListener.volume; MenuController.WindowFocused = () => true; Do(mc.applier, "LateUpdate"); float then = AudioListener.volume;
                MenuController.WindowFocused = () => false; Do(mc.applier, "LateUpdate"); float away = AudioListener.volume; Do(mc.applier, "OnDisable");
                Check("R3F-3 mute without focus: the sound comes with the focus, also when no event says so", start == 0f && then == 1f && away == 0f, start + " / " + then + " / " + away);
            }
            finally { MenuController.WindowFocused = focus; AudioListener.volume = 1f; }
        }

        /// <summary>The settings file cannot be written: the options pages say so instead of the keys, until a save works.</summary>
        static void NotSaved(MenuController mc)
        {
            string good = GameSettings.PathOverride, file = Path.Combine(Path.GetDirectoryName(good), "no_folder"); File.WriteAllText(file, "x");
            var log = Debug.unityLogger; bool on = log.logEnabled; mc.ClearStack(); mc.Push(mc.Page("options")); string before = mc.hintText.text;
            try
            {
                GameSettings.PathOverride = Path.Combine(file, "settings.json"); log.logEnabled = false; Do(mc, "SaveSettingsNow"); log.logEnabled = on; string said = mc.hintText.text;
                mc.Push(mc.Page(MenuSettingsTable.Audio)); bool sub = mc.Top != null && mc.Top.pageId == MenuSettingsTable.Audio; string below = mc.hintText.text; mc.ClearStack(); mc.Push(mc.Page("main")); string main = mc.hintText.text; mc.ClearStack(); mc.Push(mc.Page("options"));
                GameSettings.PathOverride = good; Do(mc, "SaveSettingsNow"); string after = mc.hintText.text;
                Check("R3F-7 options say that the settings are not saved, until a save works", said == MenuTexts.SettingsNotSaved && sub && below == said && main != said && before == after && after != said, before + " | " + said + " | " + (sub ? "" : "NO SUB PAGE ") + below + " | " + main + " | " + after);
            }
            finally { log.logEnabled = on; GameSettings.PathOverride = good; GameSettings.Save(); mc.ClearStack(); }
        }

        /// <summary>15-12: the real GameSettings.Save (SettingsRoundTrip writes with its own copy of it), its .bak and Load.</summary>
        static void SettingsSave()
        {
            var path = typeof(GameSettings).GetField("PathOverride");                    // comes with package F; without it the player's file would be written
            if (path == null) { Check("settings.Save writes what Load reads", false, "GameSettings.PathOverride is missing"); return; }
            string dir = Path.Combine(Path.GetTempPath(), "ftf_menu_save_" + Guid.NewGuid().ToString("N")), before = JsonUtility.ToJson(GameSettings.Current);
            Directory.CreateDirectory(dir);
            try
            {
                path.SetValue(null, Path.Combine(dir, "settings.json"));
                GameSettings.Current.fov = 71f; GameSettings.Save();
                GameSettings.Current.fov = 63f; GameSettings.Save();
                Check("settings.Save writes what Load reads", GameSettings.Load().fov == 63f, GameSettings.Load().fov);
                File.WriteAllText(GameSettings.FilePath, "{ broken");
                Check("settings.Save keeps the last good file as .bak", GameSettings.Load().fov == 71f, GameSettings.Load().fov);
            }
            finally
            {
                path.SetValue(null, null);
                JsonUtility.FromJsonOverwrite(before, GameSettings.Current); GameSettings.NotifyChanged();
                Directory.Delete(dir, true);
            }
        }
    }
}
