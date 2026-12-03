// LookLabPlayerCapture.cs  -  demo only. Final screenshot set from a REAL PLAYER (not the Editor): true player frames, INCLUDING real
// Screen Space - Overlay UI (the Editor capture draws overlay UI with a separate unfiltered UI camera, DECISIONS L13; this one confirms
// the real path). Runs only when the player is started with  -ftfCapture <outDir>  (optional  -ftfCaptureRes 1920x1080,2560x1440
// -ftfCaptureOnly <substring>  -ftfCaptureSettle <frames>  -ftfCommit <hash>  -ftfCaptureTimeout <seconds>); never in the Editor, never without
// the argument. Exit code 0 only when every shot was written and is not black; any failure logs "FTF-CAPTURE ..." and exits non-zero.
//
// For every Look Lab scene in build order (LookLab_Evening, LookLab_Night, GreyBox) and each resolution: for each entry of the capture table
// the rigs are switched with SwitchImmediate (no fades), the look state is applied, the fixed clock is set (frame 1000, L7), UI demos are
// shown, a few frames are waited (resolution change + PPv2 settle), then the final frame is read at the end of the frame with
// ScreenCapture.CaptureScreenshotAsTexture and written as
//   <outDir>/<scene>_<timeOfDay>_<state>_<pose>[-variant]_<W>x<H>.png  + .json   (sidecar schema of Tools/README.md, same as LookCapture)
// The debug overlay stays silent (LookLabOverlayState.captureMode).
//
// Honest limits:
//  - Resolution: Screen.SetResolution(W, H, Windowed). If the window cannot reach that size (monitor smaller than the request, or a window
//    manager that clamps it) the shot is NOT written at the wrong size: it is reported as failed. Use one player run per resolution with
//    -screen-width/-screen-height matching (Tools/unity/player_capture.sh and Tools/windows_capture.bat do).
//  - In this container the Linux player runs on software OpenGL under Xvfb (llvmpipe): pixels are right, frame rate is meaningless, and a
//    1440p frame takes seconds. The Direct3D 11 path (D9, H5) is only checked when the human runs the Windows player (windows_capture.bat).
//  - Time-driven UI (subtitle 3 s, notification 1/5/1 s, title typing) is pinned: long durations / Skip() so the shot shows the finished state.
//  - Walking views use fly mode of the viewer (no gravity, no head bob) so the camera stands exactly on the pose.
//  - Luma targets (§10.12 item 4) are applied to evening WalkLiving, evening Sofa, night WalkLiving and the menu only; other poses depend on
//    their content and carry no target (luma skipped).
using System;
using System.Collections;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using TMPro;
using UnityEngine;
using UnityEngine.SceneManagement;
using Debug = UnityEngine.Debug;
using S = FtfRecipeLook.CameraState;

namespace LookLab
{
    public class LookLabPlayerCapture : MonoBehaviour
    {
        public enum PUi { None, Hud, Title, Texting, Notification, Menu, DemoOverlay, DemoCamera }

        public class Shot
        {
            public string rig;                       // Walking, Sofa, Desk, Bed, Menu (null = whatever camera the scene has)
            public string pose;                      // CapturePoses child (name in the file, ROI markers, walking placement)
            public S state = S.WalkingLit;           // look state of the sidecar; applied explicitly only when `forceState`
            public bool forceState;                  // true: apply the built-in values of `state` (e.g. AwakeBed on the bed rig, Menu)
            public string tod = "evening";           // file/sidecar time of day: evening, night, menu
            public PUi ui = PUi.None;
            public bool death;
            public FtfLayers layers = FtfLayers.All; // debug layer mask (variants allLookOff ...)
            public bool ao = true, bloom = true;     // PPv2 toggles (variants aoOff / bloomOff)
            public string variant = "";
            public bool lightmapsOff, lightsOff, reflOff;     // -ftfDiag lighting variants (LookLabLightingDiag.Apply)
            public float luma;                       // §10.12 target (mean 8-bit luma); 0 = none
            public bool blacksOnly;                  // check (d) for true blacks only (p1 <= 6), no per-frame mean target (DECISIONS L32)
            public string[] skip = new string[0];
            public string notes = "";
            public string StateName { get { return death ? "Death" : state.ToString(); } }
        }

        const int FinalFrame = 1000; const float FinalTime = 1000f / 60f;

        // ------------------------------------------------------------------ boot

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Boot()
        {
            var args = Environment.GetCommandLineArgs();
            if (!LookLabArgs.Has(args, "-ftfCapture")) return;
            if (Application.isEditor) { Debug.LogWarning("FTF-CAPTURE -ftfCapture is ignored in the Editor (use LookCapture there)"); return; }
            LookLabOverlayState.captureMode = true;
            var go = new GameObject("LookLabPlayerCapture");
            DontDestroyOnLoad(go);
            go.AddComponent<LookLabPlayerCapture>();
        }

        string outDir, only, commit = "";
        bool walk;                                   // -ftfCaptureWalk: capture only the walk-route frames (walk mean, DECISIONS L32 / G28)
        List<int[]> resolutions;
        int settle = 8; float timeout = 3600f;
        readonly Stopwatch clock = Stopwatch.StartNew();
        int shots, bad;
        Action post, undoDiag;
        static bool diag;

        void Start()
        {
            var a = Environment.GetCommandLineArgs();
            outDir = LookLabArgs.Value(a, "-ftfCapture");
            only = LookLabArgs.Value(a, "-ftfCaptureOnly");
            walk = LookLabArgs.Has(a, "-ftfCaptureWalk");
            commit = LookLabArgs.Value(a, "-ftfCommit") ?? "";
            int s; if (int.TryParse(LookLabArgs.Value(a, "-ftfCaptureSettle"), NumberStyles.None, CultureInfo.InvariantCulture, out s) && s >= 1) settle = s;
            float t; if (float.TryParse(LookLabArgs.Value(a, "-ftfCaptureTimeout"), NumberStyles.Float, CultureInfo.InvariantCulture, out t) && t > 10) timeout = t;
            string rs = LookLabArgs.Value(a, "-ftfCaptureRes") ?? "1920x1080,2560x1440", err;
            if (string.IsNullOrEmpty(outDir) || outDir.StartsWith("-")) { Fail("missing output directory after -ftfCapture", 2); return; }
            if (!LookLabArgs.TryParseResolutions(rs, out resolutions, out err)) { Fail("-ftfCaptureRes: " + err, 2); return; }
            try { Directory.CreateDirectory(outDir); } catch (Exception e) { Fail("cannot create " + outDir + ": " + e.Message, 2); return; }
            diag = LookLabArgs.Has(a, "-ftfDiag");
            Debug.Log("FTF-CAPTURE start out=" + outDir + " res=" + rs + " settle=" + settle + " gfx=" + SystemInfo.graphicsDeviceType + " " + SystemInfo.graphicsDeviceName);
            StartCoroutine(Run());
        }

        void Update()
        {
            if (clock.Elapsed.TotalSeconds > timeout) { Debug.LogError("FTF-CAPTURE timeout after " + timeout + " s"); Application.Quit(3); }
        }

        void Fail(string msg, int code) { Debug.LogError("FTF-CAPTURE " + msg); Application.Quit(code); }

        // ------------------------------------------------------------------ scene context

        class Ctx
        {
            public FtfRigSwitcher switcher; public LookLabViewer viewer; public LookLabUiShowcase showcase;
            public LookUiDemo uiDemo; public GreyBoxLighting lighting; public Transform poses;
            public FtfViewpointRig rig; public FtfLookCamera lc; public Camera cam;
        }

        Ctx Find()
        {
            var c = new Ctx();
            c.switcher = FindFirstObjectByType<FtfRigSwitcher>();
            c.viewer = FindFirstObjectByType<LookLabViewer>();
            c.showcase = FindFirstObjectByType<LookLabUiShowcase>();
            c.uiDemo = FindFirstObjectByType<LookUiDemo>();
            c.lighting = FindFirstObjectByType<GreyBoxLighting>();
            var p = GameObject.Find("CapturePoses"); c.poses = p != null ? p.transform : null;
            if (c.showcase != null) c.showcase.enableDebugKeys = false;
            return c;
        }

        // ------------------------------------------------------------------ main loop

        IEnumerator Run()
        {
            yield return null; yield return null;
            var scenes = new List<int>();
            for (int i = 0; i < SceneManager.sceneCountInBuildSettings; i++)
            {
                string n = Path.GetFileNameWithoutExtension(SceneUtility.GetScenePathByBuildIndex(i));
                if (n.StartsWith("LookLab_", StringComparison.Ordinal) && Table(n) != null || n == "GreyBox") scenes.Add(i);
                else Debug.Log("FTF-CAPTURE skip scene " + n + " (not a Look Lab capture scene)");
            }
            if (scenes.Count == 0) { Fail("no Look Lab scene in the build", 1); yield break; }

            foreach (int idx in scenes)
            {
                string sceneName = Path.GetFileNameWithoutExtension(SceneUtility.GetScenePathByBuildIndex(idx));
                if (SceneManager.GetActiveScene().buildIndex != idx || shots > 0)
                {
                    SceneManager.LoadScene(idx, LoadSceneMode.Single);
                    yield return null; yield return null; yield return null;
                }
                var ctx = Find();
                var table = walk ? WalkTable(sceneName, ctx.poses) : Table(sceneName);
                if (diag) Debug.Log("FTF-DIAG player scene=" + sceneName + " " + LookLabLightingDiag.Describe());
                string sceneToken, sceneTod; LookLabNaming.SplitSceneName(sceneName, out sceneToken, out sceneTod);
                foreach (var r in resolutions)
                {
                    int W = r[0], H = r[1];
                    Screen.SetResolution(W, H, FullScreenMode.Windowed);
                    float t0 = Time.realtimeSinceStartup;
                    while ((Screen.width != W || Screen.height != H) && Time.realtimeSinceStartup - t0 < 15f) yield return null;
                    for (int f = 0; f < settle; f++) yield return null;
                    bool sizeOk = Screen.width == W && Screen.height == H;
                    if (!sizeOk) Debug.LogError("FTF-CAPTURE BAD resolution " + W + "x" + H + " not reachable (window is " + Screen.width + "x" + Screen.height + ")");
                    foreach (var shot in table)
                    {
                        string baseName = LookLabNaming.CaptureFileBase(sceneToken, shot.tod, shot.StateName, shot.pose, shot.variant, W, H);
                        if (only != null && !baseName.Contains(only)) continue;
                        shots++;
                        if (!sizeOk) { bad++; continue; }
                        string err = null;
                        post = null;
                        try { err = Setup(ctx, shot); } catch (Exception e) { err = "setup exception: " + e; }
                        if (err == null)
                        {
                            yield return null;
                            try { if (post != null) post(); } catch (Exception e) { err = "post exception: " + e; }
                            for (int f = 0; f < settle && err == null; f++) yield return null;
                        }
                        Texture2D tex = null;
                        if (err == null)
                        {
                            yield return new WaitForEndOfFrame();
                            try { tex = ScreenCapture.CaptureScreenshotAsTexture(); } catch (Exception e) { err = "capture exception: " + e; }
                        }
                        if (err == null)
                        {
                            try { err = Write(ctx, shot, tex, sceneToken, baseName, W, H); } catch (Exception e) { err = "write exception: " + e; }
                        }
                        if (tex != null) Destroy(tex);
                        if (undoDiag != null) { undoDiag(); undoDiag = null; }
                        if (err != null) { bad++; Debug.LogError("FTF-CAPTURE BAD " + baseName + " " + err); }
                    }
                }
            }
            Debug.Log("FTF-CAPTURE done: " + shots + " captures, " + bad + " bad, " + clock.Elapsed.TotalSeconds.ToString("F1", CultureInfo.InvariantCulture) + " s, out=" + outDir);
            yield return null;
            Application.Quit(bad == 0 && shots > 0 ? 0 : 1);
        }

        // ------------------------------------------------------------------ capture tables

        static readonly string[] None = new string[0];

        static Shot Sh(string rig, string pose, S state, string tod, float luma, params string[] skip)
        {
            return new Shot { rig = rig, pose = pose, state = state, tod = tod, luma = luma, skip = skip };
        }

        // Single views of the demo set carry no mean target: the report's 23-24 / 12.5 are means over a walk (fig 4 caption, DECISIONS L32).
        // They keep check (d) for true blacks only; the mean is judged on the walk frames (WalkTable, Tools/walk_mean.py).
        static Shot Blacks(Shot s) { s.blacksOnly = true; s.notes = "blacks only (p1 <= 6), no per-frame mean target: the §10.12 mean is a walk mean (L32)"; return s; }

        /// <summary>The walk-route frames of a demo-set scene (-ftfCaptureWalk): every CapturePoses child named WalkRouteNN (written by the
        /// assembler from SetBuilder.WalkFrames), walking rig, WalkingLit in the evening scene and WalkingDark in the night scene. No
        /// per-frame checks on mean or trail: Tools/walk_mean.py judges the walk mean of the folder.</summary>
        public static List<Shot> WalkTable(string sceneName, Transform poses)
        {
            var l = new List<Shot>();
            if (poses == null || (sceneName != "LookLab_Evening" && sceneName != "LookLab_Night")) return l;
            bool night = sceneName == "LookLab_Night";
            var names = new List<string>();
            foreach (Transform t in poses) if (t.name.StartsWith("WalkRoute", StringComparison.Ordinal)) names.Add(t.name);
            names.Sort(StringComparer.Ordinal);
            foreach (var n in names)
            {
                var s = Sh("Walking", n, night ? S.WalkingDark : S.WalkingLit, night ? "night" : "evening", 0, "luma", "bleed");
                s.notes = "walk frame, no per-frame luma target: the walk mean is judged (Tools/walk_mean.py, L32)";
                l.Add(s);
            }
            return l;
        }

        /// <summary>The shots of one scene (null = not a capture scene). Mirrors the Editor capture list's intent (L23): walking views,
        /// sofa, desk, bed drowsy + awake, the menu with the camera-space canvas, HUD + subtitle, title card, texting window, notification,
        /// and the death stack on the night walking view.</summary>
        public static List<Shot> Table(string sceneName)
        {
            var l = new List<Shot>();
            if (sceneName == "LookLab_Evening")
            {
                l.Add(Blacks(Sh("Walking", "WalkLiving", S.WalkingLit, "evening", 0)));
                // debug variants (as in the Editor capture list): isolate which layer changes the picture between Editor and player frames
                var lo = Sh("Walking", "WalkLiving", S.WalkingLit, "evening", 0, "grain", "bleed", "luma"); lo.variant = "allLookOff"; lo.layers = FtfLayers.None;
                lo.notes = "debug variant: every look layer off (PPv2 picture through the chain's row resampling only)"; l.Add(lo);
                if (diag)
                    foreach (var v in new[] { "lightmapsOff", "lightsOff", "lightmapsOffLightsOff", "reflOff", "lightmapsOffLightsOffReflOff" })
                    {
                        var dv = Sh("Walking", "WalkLiving", S.WalkingLit, "evening", 0, "grain", "bleed", "luma"); dv.variant = "allLookOff-" + v; dv.layers = FtfLayers.None;
                        dv.lightmapsOff = v.StartsWith("lightmapsOff"); dv.lightsOff = v.Replace("lightmapsOff", "").Contains("ightsOff"); dv.reflOff = v.Contains("eflOff");
                        dv.notes = "-ftfDiag lighting variant " + v; l.Add(dv);
                    }
                var ao = Sh("Walking", "WalkLiving", S.WalkingLit, "evening", 0, "luma"); ao.variant = "aoOff"; ao.ao = false; l.Add(ao);
                var bl = Sh("Walking", "WalkLiving", S.WalkingLit, "evening", 0, "luma"); bl.variant = "bloomOff"; bl.bloom = false; l.Add(bl);
                var ep = Sh("Walking", "EdgePrint", S.WalkingLit, "evening", 0, "luma");
                ep.notes = "check (b) of the demo set in the player: square on to the print above the desk (pose EdgePrint, G21), walking camera, FOV 60"; l.Add(ep);
                l.Add(Sh("Walking", "WalkBedroom", S.WalkingLit, "evening", 0, "luma"));
                l.Add(Sh("Walking", "WalkHallway", S.WalkingLit, "evening", 0, "luma"));
                l.Add(Sh("Walking", "WindowView", S.WalkingLit, "evening", 0, "luma"));
                l.Add(Sh("Walking", "DarkCornerEvening", S.WalkingLit, "evening", 0, "luma", "bleed"));
                l.Add(Blacks(Sh("Sofa", "Sofa", S.SeatedLit, "evening", 0)));
                l.Add(Sh("Desk", "Desk", S.SeatedLit, "evening", 0, "luma"));
                var drowsy = Sh("Bed", "Bed", S.DrowsyBedLit, "evening", 0, "luma"); l.Add(drowsy);
                var awake = Sh("Bed", "Bed", S.AwakeBed, "evening", 0, "luma"); awake.forceState = true; l.Add(awake);
                var menu = Sh("Menu", "Menu", S.Menu, "menu", 23f, "bleed", "ui"); menu.forceState = true; menu.ui = PUi.Menu; menu.variant = "uiMenu";
                menu.notes = "menu rig, Screen Space - Camera canvas inside the filtered picture, PPv2 off; (b) and (c) skipped: the window backdrop is busy (no flat surround for the trail metric), (c) is measured on the grey-box flat card"; l.Add(menu);
                var hud = Blacks(Sh("Walking", "WalkLiving", S.WalkingLit, "evening", 0)); hud.ui = PUi.Hud; hud.variant = "uiHudSubtitle";
                hud.notes = "real Screen Space - Overlay HUD + subtitle after the filter"; l.Add(hud);
                var title = Sh("Walking", "WalkLiving", S.WalkingLit, "evening", 0, "grain", "bleed", "luma", "artifacts"); title.ui = PUi.Title; title.variant = "uiTitleCard";
                title.notes = "full black title card, typed text complete (Skip)"; l.Add(title);
                var tex = Sh("Walking", "WalkLiving", S.WalkingLit, "evening", 0, "grain", "bleed", "luma", "ui"); tex.ui = PUi.Texting; tex.variant = "uiTexting";
                tex.notes = "texting window over blurred picture; ui skipped: bubbles sit on coloured panels, not plain background"; l.Add(tex);
                var note = Sh("Walking", "WalkLiving", S.WalkingLit, "evening", 0, "luma", "ui"); note.ui = PUi.Notification; note.variant = "uiNotification";
                note.notes = "notification banner held in rest position; ui skipped: text on a translucent panel"; l.Add(note);
            }
            else if (sceneName == "LookLab_Night")
            {
                l.Add(Blacks(Sh("Walking", "WalkLiving", S.WalkingDark, "night", 0)));
                l.Add(Sh("Walking", "WalkBedroom", S.WalkingDark, "night", 0, "luma"));
                l.Add(Sh("Walking", "WalkHallway", S.WalkingDark, "night", 0, "luma"));
                l.Add(Sh("Walking", "WindowView", S.WalkingDark, "night", 0, "luma"));
                l.Add(Sh("Sofa", "Sofa", S.SeatedDarkNoGain, "night", 0, "luma"));
                l.Add(Sh("Desk", "Desk", S.SeatedDarkNoGain, "night", 0, "luma"));
                l.Add(Sh("Bed", "Bed", S.DrowsyBedDark, "night", 0, "luma"));
                var death = Sh("Walking", "WalkLiving", S.WalkingDark, "night", 0, "luma"); death.death = true;
                death.notes = "death stack (DeathActive) on the night walking view; no §10.12 luma target"; l.Add(death);
            }
            else if (sceneName == "GreyBox")
            {
                l.Add(Sh(null, "RoomWide", S.WalkingLit, "evening", 23.5f));
                var seated = Sh(null, "RoomWide", S.SeatedLit, "evening", 23.5f); seated.forceState = true; l.Add(seated);   // the grey-box has only the Walking rig (LL14)
                l.Add(Sh(null, "RoomWide", S.WalkingDark, "night", 12.5f));
                var menu = Sh(null, "RoomWide", S.Menu, "menu", 23f); menu.forceState = true; l.Add(menu);
                l.Add(Sh(null, "LampEdge", S.WalkingLit, "evening", 0, "luma"));
                var uo = Sh(null, "ChartDarkFlat", S.WalkingLit, "evening", 0, "bleed", "luma"); uo.ui = PUi.DemoOverlay; uo.variant = "uiOverlay";
                uo.notes = "REAL Screen Space - Overlay canvas (white + #F4E352), compare with the Editor's UI-camera capture (L13)"; l.Add(uo);
                var um = Sh(null, "ChartDarkFlat", S.Menu, "menu", 0, "bleed", "luma", "grain"); um.forceState = true; um.ui = PUi.DemoCamera; um.variant = "uiMenu";
                um.notes = "Screen Space - Camera canvas inside the filtered picture, Menu preset"; l.Add(um);
            }
            else return null;
            return l;
        }

        // ------------------------------------------------------------------ one shot: setup

        string Setup(Ctx c, Shot s)
        {
            if (c.poses == null) return "no CapturePoses object in the scene";
            Transform pose = c.poses.Find(s.pose);
            if (pose == null && s.rig != "Menu") return "pose '" + s.pose + "' not found";
            if (pose == null) { pose = c.poses.Find("WindowView"); if (pose == null) return "pose '" + s.pose + "' not found"; }

            if (c.showcase != null) c.showcase.HideAll();
            if (c.uiDemo != null) c.uiDemo.SetMode(UiMode.None);
            // time of day of the grey-box (realtime switch, L15/L22)
            // Same two steps as the N key (LookLabDebugOverlay.ToggleNight): lighting AND the rigs' dark presets. Without SetNight the Walking rig's
            // Activate() below re-applied WalkingLit (x1.3) to the night shot (x2.0), which read 8.5 instead of about 12.5 (DECISIONS LL14).
            if (c.lighting != null)
            {
                bool night = s.tod == "night";
                c.lighting.Apply(night ? "night" : "evening");
                var tod = FindFirstObjectByType<LookLabTimeOfDay>();
                if (tod != null) tod.SetNight(night);
                else if (c.switcher != null) foreach (var r in c.switcher.rigs) if (r != null) r.SetDark(night);
            }

            // rig / camera
            c.rig = null; c.lc = null;
            if (c.switcher != null)
            {
                FtfViewpointRig rig = null;
                foreach (var r in c.switcher.rigs) if (r != null && r.rigName == (s.rig ?? "Walking")) rig = r;
                if (rig == null) return "rig '" + (s.rig ?? "Walking") + "' not in the switcher";
                c.switcher.SwitchImmediate(rig);                // no fade (§8.2 fades skipped)
                rig.Activate();                                 // back to the rig's own preset, FOV and orientation
                c.rig = rig; c.lc = rig.LookCamera; c.cam = rig.Cam;
                if (rig.rigName == "Walking") PlaceWalking(c.viewer, rig, pose);
            }
            else
            {
                c.lc = FindFirstObjectByType<FtfLookCamera>();
                if (c.lc == null) return "no FtfLookCamera in the scene";
                c.cam = c.lc.GetComponent<Camera>();
                c.cam.transform.SetPositionAndRotation(pose.position, pose.rotation);
            }
            if (c.lc == null || c.lc.look == null) return "camera without FtfRecipeLook";

            if (s.forceState) c.lc.Apply(FtfLookPreset.BuiltInSettings(s.state));
            c.lc.look.debugLayers = s.layers;
            c.lc.AmbientOcclusionEnabled = s.ao; c.lc.BloomEnabled = s.bloom;
            c.lc.SetDeath(s.death);
            c.lc.look.SetFixedClock(FinalFrame, FinalTime);
            c.lc.SyncNow();
            if (s.lightmapsOff || s.lightsOff || s.reflOff) undoDiag = LookLabLightingDiag.Apply(s.lightmapsOff, s.lightsOff, s.reflOff);
            if (diag) Debug.Log("FTF-DIAG player shot " + s.pose + "-" + s.variant + " cam=" + c.cam.name + " hdr=" + c.cam.allowHDR + " path=" + c.cam.actualRenderingPath + " " + LookLabLightingDiag.Describe());

            // UI demos (time-driven ones are pinned)
            switch (s.ui)
            {
                case PUi.Hud:
                    if (c.showcase == null) return "no LookLabUiShowcase";
                    c.showcase.ShowHud(true);
                    post = () => { var sub = FindFirstObjectByType<FtfSubtitle>(FindObjectsInactive.Include); if (sub != null) sub.Show(sub.sampleLine, 3600f); };
                    break;
                case PUi.Title:
                    if (c.showcase == null) return "no LookLabUiShowcase";
                    c.showcase.PlayTitleCard();
                    post = () => { var tc = FindFirstObjectByType<FtfTitleCard>(FindObjectsInactive.Include); if (tc != null) tc.Skip(); };
                    break;
                case PUi.Texting:
                    if (c.showcase == null) return "no LookLabUiShowcase";
                    c.showcase.ShowTextingWindow(true);
                    break;
                case PUi.Notification:
                    if (c.showcase == null) return "no LookLabUiShowcase";
                    c.showcase.ShowNotificationSample();
                    post = () =>
                    {
                        var nb = FindFirstObjectByType<FtfNotificationBanner>(FindObjectsInactive.Include);
                        if (nb != null) { nb.slideIn = 0.01f; nb.hold = 3600f; nb.Show(c.showcase.notificationTitle, c.showcase.notificationBody); }
                    };
                    break;
                case PUi.Menu:
                    if (c.showcase == null) return "no LookLabUiShowcase";
                    c.showcase.ShowMenu(true);                  // rig is already the menu rig, so no faded switch happens
                    break;
                case PUi.DemoOverlay: if (c.uiDemo == null) return "no LookUiDemo"; c.uiDemo.SetMode(UiMode.Overlay); break;
                case PUi.DemoCamera:
                    if (c.uiDemo == null) return "no LookUiDemo";
                    c.uiDemo.SetMode(UiMode.Camera); if (c.uiDemo.cameraCanvas != null) c.uiDemo.cameraCanvas.worldCamera = c.cam; break;
            }
            return null;
        }

        static void PlaceWalking(LookLabViewer v, FtfViewpointRig rig, Transform pose)
        {
            if (v == null) { rig.transform.SetPositionAndRotation(pose.position, pose.rotation); return; }
            v.SetMode(LookLabViewer.ViewMode.Fly);               // no gravity, bob off: the camera stands exactly on the pose
            v.TeleportTo(pose.position - Vector3.up * v.eyeHeight, pose.eulerAngles.y);
            float pitch = pose.eulerAngles.x; if (pitch > 180f) pitch -= 360f;
            if (v.head != null) v.head.localRotation = Quaternion.Euler(pitch, 0f, 0f);
        }

        // ------------------------------------------------------------------ one shot: write PNG + sidecar

        string Write(Ctx c, Shot s, Texture2D tex, string sceneToken, string baseName, int W, int H)
        {
            if (tex == null) return "no texture";
            if (tex.width != W || tex.height != H) return "captured " + tex.width + "x" + tex.height + ", wanted " + W + "x" + H;
            var px = tex.GetPixels32(); double sum = 0;
            for (int i = 0; i < px.Length; i++) { sum += 0.299 * px[i].r + 0.587 * px[i].g + 0.114 * px[i].b; px[i].a = 255; }   // back buffer alpha is not meaningful
            double mean = sum / px.Length;
            tex.SetPixels32(px); tex.Apply(false);
            if (!(mean > 0.05) && s.ui != PUi.Title) return "frame is black (mean " + mean.ToString("F2", CultureInfo.InvariantCulture) + ")";
            string path = Path.Combine(outDir, baseName);
            File.WriteAllBytes(path + ".png", tex.EncodeToPNG());

            var d = new LookLabSidecarData
            {
                Scene = sceneToken, TimeOfDay = s.tod, CameraState = s.StateName, Width = W, Height = H,
                GitCommit = commit, CapturedUtc = DateTime.UtcNow.ToString("yyyy-MM-dd'T'HH:mm:ss'Z'", CultureInfo.InvariantCulture),
            };
            if (s.blacksOnly) { d.ExpectLuma0 = 0; d.ExpectLuma1 = 255; }
            else if (s.luma > 0) { d.ExpectLuma0 = s.luma * 0.85; d.ExpectLuma1 = s.luma * 1.15; }
            var skip = new List<string>(s.skip);
            if (s.death) skip.AddRange(new[] { "grain", "bleed", "artifacts" });
            else if (s.state == S.DrowsyBedLit || s.state == S.DrowsyBedDark) skip.AddRange(new[] { "grain", "bleed" });
            if (s.luma <= 0 && !s.blacksOnly && !skip.Contains("luma")) skip.Add("luma");
            // (b) on the demo set is measured on the EdgePrint pose only, as in the Editor capture (LookCapture.EE): the other interior views have
            // soft lamp-lit gradients and textured surfaces, no sharp bright edge with a flat surround (Tools/README.md "Known limits").
            if (sceneToken != "GreyBox" && s.pose != "EdgePrint" && !skip.Contains("bleed")) skip.Add("bleed");
            d.Skip = new List<string>(new HashSet<string>(skip)).ToArray();

            Camera cam = c.cam;
            foreach (var m in FindObjectsByType<LookRoiMarker>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                if (m.pose != s.pose) continue;
                var r = ProjectCorners(cam, m.Corners(), W, H);
                if (r == null) continue;
                if (m.kind == RoiKind.DarkFlat) d.DarkFlat.Add(r);
                else if (m.kind == RoiKind.VerticalEdge) d.VerticalEdge.Add(r);
                else if (m.kind == RoiKind.HorizontalEdge) d.HorizontalEdge.Add(r);
                else d.FlatField = false;
            }
            switch (s.ui)
            {
                case PUi.Hud: { var st = FindFirstObjectByType<FtfSubtitle>(); if (st != null) AddTextRoi(d.UiOverlay, st.text, null, W, H); break; }
                case PUi.Title:
                {
                    var tc = FindFirstObjectByType<FtfTitleCard>();
                    if (tc != null && tc.title != null) AddTextRoi(d.UiOverlay, tc.title.text, null, W, H);
                    break;
                }
                case PUi.Menu:
                {
                    var b = FindFirstObjectByType<FtfMenuCanvasBinder>();
                    if (b != null) foreach (var t in b.GetComponentsInChildren<TMP_Text>()) AddTextRoi(d.UiMenu, t, cam, W, H);
                    break;
                }
                case PUi.DemoOverlay: if (c.uiDemo != null) foreach (var t in c.uiDemo.ActiveTexts) AddTextRoi(d.UiOverlay, t, null, W, H); break;
                case PUi.DemoCamera: if (c.uiDemo != null) foreach (var t in c.uiDemo.ActiveTexts) AddTextRoi(d.UiMenu, t, cam, W, H); break;
            }
            bool uiShot = s.ui == PUi.Hud || s.ui == PUi.Title || s.ui == PUi.Menu || s.ui == PUi.DemoOverlay || s.ui == PUi.DemoCamera;
            if (uiShot && d.UiOverlay.Count + d.UiMenu.Count == 0) Debug.LogWarning("FTF-CAPTURE " + baseName + ": no UI ROI found (text off screen or hidden)");
            d.Notes = s.notes + (s.notes.Length > 0 ? "; " : "") + "PLAYER capture (" + Application.platform + ", " + SystemInfo.graphicsDeviceType + "), real overlay UI, fixed clock frame " +
                      FinalFrame + ", measured mean luma " + mean.ToString("0.###", CultureInfo.InvariantCulture);
            File.WriteAllText(path + ".json", LookLabSidecar.Build(d));
            Debug.Log("FTF-CAPTURE ok " + baseName + " meanLuma=" + mean.ToString("F1", CultureInfo.InvariantCulture));
            return null;
        }

        // Rect of the rendered text (plus a margin of plain background for look_check (c)); overlay canvases: world position = screen pixels.
        static void AddTextRoi(List<int[]> list, TMP_Text t, Camera cam, int W, int H)
        {
            if (t == null || !t.isActiveAndEnabled) return;
            t.ForceMeshUpdate();
            if (t.textInfo == null || t.textInfo.characterCount == 0) return;
            var b = t.textBounds;
            var pts = new[]
            {
                t.transform.TransformPoint(new Vector3(b.min.x, b.min.y, 0f)), t.transform.TransformPoint(new Vector3(b.max.x, b.max.y, 0f)),
                t.transform.TransformPoint(new Vector3(b.min.x, b.max.y, 0f)), t.transform.TransformPoint(new Vector3(b.max.x, b.min.y, 0f)),
            };
            float x0 = float.MaxValue, y0 = float.MaxValue, x1 = float.MinValue, y1 = float.MinValue;
            foreach (var p in pts)
            {
                Vector3 sp = cam != null ? cam.WorldToScreenPoint(p) : p;
                if (cam != null && sp.z <= 0f) return;
                x0 = Mathf.Min(x0, sp.x); x1 = Mathf.Max(x1, sp.x); y0 = Mathf.Min(y0, sp.y); y1 = Mathf.Max(y1, sp.y);
            }
            var r = LookLabSidecar.ScreenRectTopLeft(x0 - 48f, y0 - 6f, x1 + 48f, y1 + 6f, W, H, 0.5f);
            if (r != null) list.Add(r);
        }

        static int[] ProjectCorners(Camera cam, Vector3[] pts, int W, int H)
        {
            if (cam == null) return null;
            float x0 = float.MaxValue, y0 = float.MaxValue, x1 = float.MinValue, y1 = float.MinValue;
            foreach (var p in pts)
            {
                var sp = cam.WorldToScreenPoint(p);
                if (sp.z <= 0.0001f) return null;
                x0 = Mathf.Min(x0, sp.x); x1 = Mathf.Max(x1, sp.x); y0 = Mathf.Min(y0, sp.y); y1 = Mathf.Max(y1, sp.y);
            }
            return LookLabSidecar.ScreenRectTopLeft(x0, y0, x1, y1, W, H, 0.7f);
        }
    }
}
