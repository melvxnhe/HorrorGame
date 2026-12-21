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
using System;
using System.Collections.Generic;
using System.IO;
using FtfLook.EditorTools;
using Iwatsuki.EditorTools;
using TMPro;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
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
            var mc = MenuBuilder.Build(root.transform, a);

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
                             Near(it.normalColor.r, 0.86f) && it.focusColor == Color.white && it.nudge == new Vector2(-4f, 0f);
            Check("ui.main entries Inter Bold 26, right-aligned, off-white 0.86, focus white + 4 left (RM C.2)", style, "");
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
                    string n1 = MenuRebinder.ResolveConflicts(interact, ii, old, "Interact");
                    Check("C1-A #11 rebind: a key used by another row is swapped", interact.bindings[ii].effectivePath == "<Keyboard>/q" && back.bindings[bi].effectivePath == old && n1.Contains("swapped"), back.bindings[bi].effectivePath + " / " + n1);
                    int si = MenuRebinder.PrimaryIndex(sprint, null);
                    string sold = sprint.bindings[si].effectivePath;
                    UnityEngine.InputSystem.InputActionRebindingExtensions.ApplyBindingOverride(sprint, si, "<Mouse>/rightButton");
                    string n2 = MenuRebinder.ResolveConflicts(sprint, si, sold, "Sprint");
                    Check("C1-A #11 rebind: a key held by a binding without a row is refused", sprint.bindings[si].effectivePath == sold && n2.Contains("unchanged"), sprint.bindings[si].effectivePath + " / " + n2);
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
                };
                GameAssembler.CheckPose(ctx, p);
                Check("pose.glide timing 40 s travel, 5 s hold", glide.travelSeconds == 40f && glide.holdSeconds == 5f, glide.travelSeconds + "/" + glide.holdSeconds);
            }
            fails += ctx.fails;
        }

        // ---- FR H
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
