// GameAssembler.Menus.cs  -  the Menus step of the game assembler (Phase C, PLAN C5; owner: menus). Generator code only: everything is
// rebuilt under GameRuntime on every run (GameAssembler deletes the root first).
//   * Evening scene (GameRoot.hostsMainMenu, PLAN 1 #3): the Menu rig (FtfRig_Menu prefab: FOV 47.3, Menu preset, no PPv2, §8.1, §10.5)
//     at GameRuntime/MenuRig with the backdrop glide (MenuPoseFinder: across Prefectural Road 2 from the café, FR-370), added to the scene's
//     FtfRigSwitcher as its START rig so the game boots into the menu (MenuController.Awake re-points the start rig when a load arrives).
//   * Every scene: FtfUiAudio (menu drone + Menu snapshot at the rig swap, hover / click, T1 / T2; S§6.1, A103) when the scene has none,
//     the menus (MenuBuilder: main menu, options, load, extras, pause, first-launch cards, dialog, subtitle preview, calibration,
//     microphone + test meter, EventSystem when the scene has none) and the loading card (FtfTitleCard prefab instance).
// Checks (FTF-CHECK): menu rig wired, pose (distance, eye height, overlap, view, glide limits), one AudioListener, one EventSystem,
// one FtfUiAudio, every page built, every setting has a row.
using System.Collections.Generic;
using FtfLook.EditorTools;
using TMPro;
using UnityEditor;
using UnityEngine;

namespace Game.EditorTools
{
    public static partial class GameAssembler
    {
        public static readonly string[] MenuPageIds =
        {
            "main", "options", MenuSettingsTable.Display, MenuSettingsTable.Camera, MenuSettingsTable.Controls, MenuSettingsTable.Audio,
            MenuSettingsTable.Subtitles, MenuSettingsTable.Mic, "load", "extras", "credits", "notices", "pause", "confirm", "death",
            "fl_notice", "fl_brightness", "fl_subtitles", "fl_mic",
        };

        static partial void StepMenus(Ctx c)
        {
            FtfViewpointRig menuRig = null;
            if (c.game.hostsMainMenu) menuRig = BuildMenuRig(c);

            var uiAudio = EnsureUiAudio(c, menuRig);
            var assets = MenuAssets(c, menuRig);
            var mc = MenuBuilder.Build(c.root.transform, assets);
            c.game.Menus = mc;
            c.Log("menus built: " + mc.pages.Count + " pages, loading card " + (mc.loadingCard != null) + ", UiAudio " + (uiAudio != null));
            CheckMenus(c, mc, menuRig);
        }

        // ------------------------------------------------------------------ menu rig + backdrop pose (RM C.2)
        static FtfViewpointRig BuildMenuRig(Ctx c)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(FtfRigBuilder.RigPath("Menu"));
            c.Check("menu rig prefab present", prefab != null, FtfRigBuilder.RigPath("Menu"));
            if (prefab == null || c.switcher == null) return null;
            var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab, c.root.transform);
            go.name = "MenuRig";
            foreach (var al in go.GetComponentsInChildren<AudioListener>(true))           // audio rule 3: the scene's one listener stays the only one
            {
                try { Object.DestroyImmediate(al); }
                catch (System.Exception) { PrefabUtility.UnpackPrefabInstance(go, PrefabUnpackMode.OutermostRoot, InteractionMode.AutomatedAction); if (al != null) Object.DestroyImmediate(al); }
            }
            var rig = go.GetComponent<FtfViewpointRig>();
            var vol = Object.FindFirstObjectByType<UnityEngine.Rendering.PostProcessing.PostProcessVolume>(FindObjectsInactive.Include);
            var lc = go.GetComponent<FtfLookCamera>();
            if (lc != null && vol != null)
            {
                var so = new SerializedObject(lc); var pv = so.FindProperty("postVolume");
                if (pv != null) { pv.objectReferenceValue = vol; so.ApplyModifiedPropertiesWithoutUndo(); }
            }

            var pose = MenuPoseFinder.Find(c.layout);
            var glide = go.AddComponent<MenuBackdropGlide>();
            if (pose.found)
            {
                glide.positionA = pose.posA; glide.positionB = pose.posB; glide.eulerA = pose.eulerA; glide.eulerB = pose.eulerB;
                go.transform.SetPositionAndRotation(pose.posA, Quaternion.Euler(pose.eulerA));
                c.Log("menu pose: " + pose.where + ", A " + pose.posA.ToString("F2") + " euler " + pose.eulerA.ToString("F1") + ", B " + pose.posB.ToString("F2") +
                      " euler " + pose.eulerB.ToString("F1") + ", " + pose.distance.ToString("F1") + " m to the café aim " + pose.aim.ToString("F1") + (pose.note.Length > 0 ? " (" + pose.note + ")" : ""));
            }
            CheckPose(c, pose);
            if (pose.found && (pose.clearA < 5 || pose.near > 0)) c.Warn("menu pose: " + pose.clearA + "/5 view rays to the café's front clear, " + pose.near + " rays hit something near the camera; judge by capture");

            go.SetActive(false);                                                       // the walking rig stays active in the saved scene
            if (!c.switcher.rigs.Contains(rig)) c.switcher.rigs.Add(rig);
            c.switcher.startIndex = c.switcher.rigs.IndexOf(rig);                       // boot into the menu (PLAN 1 #3)
            EditorUtility.SetDirty(c.switcher);
            c.game.menuRig = rig;
            return rig;
        }

        /// <summary>Pose checks shared with MenuTests (FTF-CHECK lines through `check`).</summary>
        public static void CheckPose(Ctx c, MenuPoseFinder.Pose p)
        {
            c.Check("menu pose found (across Prefectural Road 2 from the café)", p.found, p.found ? p.where : p.note);
            if (!p.found) return;
            c.Check("menu pose 14-30 m from the café", p.distance >= MenuPoseFinder.MinDistance && p.distance <= MenuPoseFinder.MaxDistance, p.distance.ToString("F1") + " m");
            c.Check("menu pose eye 1.6 m above the pavement", Mathf.Abs(p.posA.y - p.feetA.y - MenuPoseFinder.EyeHeight) < 0.01f, (p.posA.y - p.feetA.y).ToString("F2"));
            c.Check("menu pose not inside a building or prop (capsule overlap A / B)", !p.overlapA && !p.overlapB, p.overlapA + "/" + p.overlapB);
            c.Check("menu glide translation < 1.5 m", Vector3.Distance(p.posA, p.posB) < 1.5f, Vector3.Distance(p.posA, p.posB).ToString("F2"));
            c.Check("menu glide yaw < 8 deg, no roll", MenuPoseFinder.YawDelta(p) < 8f && p.eulerA.z == 0f && p.eulerB.z == 0f, MenuPoseFinder.YawDelta(p).ToString("F1"));
            c.Check("menu pose sees the café's front (>= 4 of 5 view rays clear, start and end)", p.clearA >= MenuPoseFinder.MinClear && p.clearB >= MenuPoseFinder.MinClear, p.clearA + "/5 A, " + p.clearB + "/5 B");
            c.Check("menu pose: nothing within 5 m in the picture (<= 4 of 190 rays)", p.near <= 4, p.near);
        }

        // ------------------------------------------------------------------ FtfUiAudio (S§6.1)
        static FtfUiAudio EnsureUiAudio(Ctx c, FtfViewpointRig menuRig)
        {
            var all = Object.FindObjectsByType<FtfUiAudio>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            if (all.Length > 0)
            {
                var u = all[0];
                if (menuRig != null) { u.menuRig = menuRig; u.switcher = c.switcher; EditorUtility.SetDirty(u); }
                return u;
            }
            var go = new GameObject("MenuUiAudio"); go.transform.SetParent(c.root.transform, false);
            var ui = go.AddComponent<FtfUiAudio>();
            ui.player = Object.FindFirstObjectByType<FtfAudioPlayer>(FindObjectsInactive.Include);
            ui.switcher = c.switcher; ui.menuRig = menuRig;
            FtfAudioCue Cue(string n) { var x = AssetDatabase.LoadAssetAtPath<FtfAudioCue>(FtfAudio.EditorTools.FtfAudioPresetBuilder.CuePath(n)); if (x == null) c.Warn("cue missing: " + n); return x; }
            ui.notification = Cue("FtfCue_Notification"); ui.hover = Cue("FtfCue_UiHover"); ui.click = Cue("FtfCue_UiClick");
            ui.menuDrone = AssetDatabase.LoadAssetAtPath<AudioClip>(FtfAudio.EditorTools.FtfAudioPresetBuilder.MenuDronePath);
            ui.dronePreset = AssetDatabase.LoadAssetAtPath<FtfAudioSourcePreset>(FtfAudio.EditorTools.FtfAudioPresetBuilder.SourcesDir + "/FtfSource_Bed2D.asset");
            ui.menuDroneDb = FtfAudio.EditorTools.FtfAudioPresetBuilder.MenuDroneDb;
            // T1 / T2 stay at the package defaults (A106); MenuSettingsApplier sets them from the player's options at run time
            c.Check("UiAudio wired (player, hover / click / notification cues, menu drone)", ui.player != null && ui.hover != null && ui.click != null && ui.notification != null && ui.menuDrone != null,
                    (ui.player != null) + "/" + (ui.hover != null) + "/" + (ui.click != null) + "/" + (ui.menuDrone != null));
            return ui;
        }

        // ------------------------------------------------------------------ assets for the builder
        static MenuBuildAssets MenuAssets(Ctx c, FtfViewpointRig menuRig)
        {
            var a = new MenuBuildAssets
            {
                interBold = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(FtfUiBuilder.InterBold.asset),
                interMedium = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(FtfUiBuilder.InterMedium.asset),
                interRegular = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(FtfUiBuilder.InterRegular.asset),
                serif = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(FtfUiBuilder.Serif.asset),
                mono = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(FtfUiBuilder.Mono.asset),
                game = c.game, switcher = c.switcher, menuRig = menuRig, walkingRig = c.walkingRig,
                createEventSystem = true, createMic = true,
            };
            c.Check("menu fonts present (Inter Bold / Medium / Regular, Libre Baskerville, VT323)",
                    a.interBold != null && a.interMedium != null && a.interRegular != null && a.serif != null && a.mono != null, FtfUiBuilder.FontAssetsDir);
            var cardPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(FtfUiBuilder.TitleCardPath);
            c.Check("title-card prefab present (loading card, §10.6)", cardPrefab != null, FtfUiBuilder.TitleCardPath);
            if (cardPrefab != null)
            {
                var go = (GameObject)PrefabUtility.InstantiatePrefab(cardPrefab, c.root.transform);
                go.name = "LoadingCard";
                a.loadingCard = go.GetComponent<FtfTitleCard>();
                LoadingCardFit(a.loadingCard);
            }
            return a;
        }

        /// <summary>Loading card instance (prefab override, FtfLook untouched): a date + place that does not fit at the §8.2 size
        /// (69.5) shrinks down to half of it instead of running off the screen; normal titles keep 69.5 (UI stress test, C-50).</summary>
        public static void LoadingCardFit(FtfTitleCard card)
        {
            var t = card != null && card.title != null ? card.title.text : null;
            if (t == null) return;
            float size = FtfUiStyle.TitleCardSize;
            t.enableAutoSizing = true; t.fontSizeMax = size; t.fontSizeMin = size * 0.5f; t.fontSize = size;
            t.overflowMode = TextOverflowModes.Overflow;
        }

        // ------------------------------------------------------------------ checks
        static void CheckMenus(Ctx c, MenuController mc, FtfViewpointRig menuRig)
        {
            var missing = new List<string>();
            foreach (var id in MenuPageIds) if (mc.Page(id) == null) missing.Add(id);
            c.Check("menu pages built (" + MenuPageIds.Length + ")", missing.Count == 0, missing.Count == 0 ? "all" : "missing " + string.Join(", ", missing));
            var noRow = new List<string>();
            foreach (var d in MenuSettingsTable.All) { var p = mc.Page(d.page); if (p == null || p.Find(d.id) == null) noRow.Add(d.id); }
            c.Check("every setting has an options row", noRow.Count == 0, noRow.Count == 0 ? MenuSettingsTable.All.Count + " rows" : string.Join(", ", noRow));
            var first = mc.Page("fl_notice");
            c.Check("the first card has the option against the flicker (R2P-9)", first != null && first.Find("reduceScreenEffects") != null, "fl_notice");
            c.Check("options canvas is Screen Space - Overlay (crisp, proposed DECISIONS row)", mc.overlayCanvas != null && mc.overlayCanvas.renderMode == RenderMode.ScreenSpaceOverlay, mc.overlayCanvas != null ? mc.overlayCanvas.renderMode.ToString() : "null");
            if (c.game.hostsMainMenu)
            {
                // Only the evening scene hosts the main menu and its camera; elsewhere the canvas is the pause overlay.
                c.Check("main menu canvas is Screen Space - Camera (smeared, §10.6 / U9)", mc.mainCanvas != null && mc.mainCanvas.renderMode == RenderMode.ScreenSpaceCamera, mc.mainCanvas != null ? mc.mainCanvas.renderMode.ToString() : "null");
                c.Check("menu rig is the switcher's start rig", menuRig != null && c.switcher != null && c.switcher.startIndex >= 0 && c.switcher.startIndex < c.switcher.rigs.Count && c.switcher.rigs[c.switcher.startIndex] == menuRig,
                        c.switcher != null ? c.switcher.startIndex + " of " + c.switcher.rigs.Count : "no switcher");
                c.Check("main canvas bound to the Menu rig camera", menuRig != null && mc.mainCanvas != null && mc.mainCanvas.worldCamera == menuRig.GetComponent<Camera>(), mc.mainCanvas != null && mc.mainCanvas.worldCamera != null ? mc.mainCanvas.worldCamera.name : "null");
                c.Check("menu rig FOV 47.3 (§8.1)", menuRig != null && Mathf.Abs(menuRig.fieldOfView - 47.3f) < 1e-3f, menuRig != null ? menuRig.fieldOfView.ToString() : "null");
            }
            int listeners = 0, eventSystems = 0, uiAudios = 0;
            foreach (var go in c.scene.GetRootGameObjects())
            {
                listeners += go.GetComponentsInChildren<AudioListener>(true).Length;
                eventSystems += go.GetComponentsInChildren<UnityEngine.EventSystems.EventSystem>(true).Length;
                uiAudios += go.GetComponentsInChildren<FtfUiAudio>(true).Length;
            }
            c.Check("exactly one AudioListener (audio rule 3)", listeners == 1, listeners);
            c.Check("exactly one EventSystem", eventSystems == 1, eventSystems);
            c.Check("exactly one FtfUiAudio", uiAudios == 1, uiAudios);
            c.Check("game microphone present, closed by default (S§8.2 #5)", mc.applier != null && mc.applier.gameMic != null && !mc.applier.gameMic.openOnEnable, mc.applier != null && mc.applier.gameMic != null);
        }
    }
}
