// LookCapture.cs  -  scene-driven capture of the look chain to lossless PNG + sidecar JSON for Tools/look_check.py.
//
// HOW IT RENDERS (see DECISIONS / report): the Editor runs in batch mode (no GUI Editor is usable here: it stops at the
// Unity Editor Software Terms dialog, which only the human may accept, HUMAN_TODO). So there is no Game view. Each shot is
//   FtfLookCamera.Render()  ->  real chain HDR camera -> PPv2 (AO, bloom) -> FtfRecipeLook (OnRenderImage)  into an exact-size
//   ARGB32 RenderTexture (W x H), fixed clock for grain/jitter/tears.
// Screen Space - Overlay canvases cannot render into a RenderTexture, so the overlay test canvas is switched to
// Screen Space - Camera for the shot and drawn by a separate UI camera AFTER the filtered image (clear flags Nothing, same RT).
// That is the same ordering as a real overlay (UI on top of the finished image, unfiltered); only the canvas render mode differs.
// The Menu-style canvas is Screen Space - Camera on the look camera itself, so it goes through the filter as in the game.
// The filter itself is never faked.
//
// Entry points (batch):
//   LookLab.EditorTools.LookCapture.CaptureGreyBox          all GreyBox captures at 1920x1080 and 2560x1440
//   LookLab.EditorTools.LookCapture.CaptureSet -ftfSet <n>  a named set (see Sets); optional  -ftfRes 1920x1080  -ftfOnly <substr>  -ftfOut <dir>  -ftfEvery <k>
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using FtfLook.EditorTools;
using TMPro;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Debug = UnityEngine.Debug;

namespace LookLab.EditorTools
{
    /// <summary>One line of a capture list (scene x time of day x pose x state x resolution x UI).</summary>
    public class CaptureEntry
    {
        public string scenePath;
        public string scene;                  // short name used in file names
        public string timeOfDay = "evening";
        public FtfRecipeLook.CameraState state = FtfRecipeLook.CameraState.WalkingLit;
        public bool death;                    // death stack on (sidecar cameraState "Death")
        public bool showDeathProps;           // show the near figure without the stack (reference shot)
        public string pose;
        public string variant = "";           // layer-off variant: appended to the pose in the file name
        public FtfLayers layers = FtfLayers.All;
        public bool ao = true, bloom = true;
        public float fov = 60f;               // camera field of view for the shot (§8.1 / §10.4: walking 60, seated 55.4, bed 60, menu 47.3)  // PPv2 effect toggles through FtfLookCamera (variants aoOff / bloomOff)
        public UiMode ui = UiMode.None;
        public float? expectLuma0, expectLuma1;
        public string[] skip = new string[0];
        public string[] expectFail = new string[0];   // negative controls: look_check runs these checks and requires them to FAIL (sidecar "expectFail")
        public bool flatField;
        public string notes = "";
        public Vector3? camPos;                       // explicit camera pose (walk sets, LIGHTING.md section 13): used instead of the named pose
        public Quaternion camRot = Quaternion.identity;
        public float yawOffset;                       // degrees added to the named pose's yaw (sofa look-around)

        // Sidecar "skip" replaces the checker's per-state default, so the defaults are added here (Tools/README.md).
        public string[] EffectiveSkip
        {
            get
            {
                var l = new List<string>(skip);
                if (death) l.AddRange(new[] { "grain", "bleed", "artifacts" });                   // fig 6: 382x576 pass, no 240 grid
                else if (state == FtfRecipeLook.CameraState.DrowsyBedLit || state == FtfRecipeLook.CameraState.DrowsyBedDark) l.AddRange(new[] { "grain", "bleed" });
                return l.Distinct().ToArray();
            }
        }

        public string StateName { get { return death ? "Death" : state.ToString(); } }
        public string PoseToken { get { return variant.Length == 0 ? pose : pose + "-" + variant; } }
        public string FileBase(int w, int h) { return scene + "_" + timeOfDay + "_" + StateName + "_" + PoseToken + "_" + w + "x" + h; }
    }

    public static class LookCapture
    {
        public static readonly int[][] Resolutions = { new[] { 1920, 1080 }, new[] { 2560, 1440 } };
        const int FinalFrame = 1000; const float FinalTime = 1000f / 60f;     // fixed clock of every shot (§ L7)
        const int WarmupShots = 3;                                            // let PPv2 history/bloom settle before the final shot

        // ------------------------------------------------------------------ capture sets

        public static List<CaptureEntry> Sets(string set)
        {
            switch (set.ToLowerInvariant())
            {
                case "greybox": return GreyBoxList();
                case "evening": return EveningList();
                case "evdebug": return EveningDebugList();
                case "evposes": return EveningPoseList();
                case "evtune": return EveningList().Where(e => e.variant.Length == 0).ToList();     // dev: the look shots only
                case "evao": return EveningAoList();                                                    // dev: AO on/off, look off
                case "nightcheck": return NightCheckList();                                             // dev (M3 feasibility): walking views of LookLab_Night
                case "night": return NightList();
                case "ntune": return NightList().Where(e => e.variant.Length == 0).ToList();             // dev: the night look shots only
                case "evcore": return EveningList().Where(e => e.variant.Length == 0 && (e.pose.StartsWith("Walk") || e.pose == "Sofa" || e.pose == "Menu")).ToList();   // dev: the shots with a luma target
                case "ncore": return NightList().Where(e => e.variant.Length == 0 && e.pose.StartsWith("Walk")).ToList();                                            // dev: night walking
                case "evwalk": return WalkList(false);                                                  // walk-mean measurement (G28): scripted walk, WalkingLit
                case "nwalk": return WalkList(true);                                                    // walk-mean measurement (G28): scripted walk, WalkingDark
                case "evsofa": return SofaLookAround(false);                                            // sofa look-around, SeatedLit (reported, not tuned for)
                case "nsofa": return SofaLookAround(true);                                              // sofa look-around, SeatedDarkNoGain
                default: throw new ArgumentException("unknown capture set '" + set + "' (known: greybox, evening)");
            }
        }

        static CaptureEntry E(string pose, FtfRecipeLook.CameraState state, params string[] skip)
        {
            return new CaptureEntry { scenePath = GreyBoxBuilder.ScenePath, scene = "GreyBox", pose = pose, state = state, skip = skip };
        }

        // §10.12 item 4 targets (8-bit BT.601 mean luma) and the states they apply to: evening walking or sofa 23-24, night
        // walking 12.5, menu 23. Range = nominal +-15 % (Tools/look_check.py DEFAULT_LUMA_TOL). Every other state has no
        // report target (no measured footage): SeatedDarkNoGain, DrowsyBedLit/Dark, AwakeBed, Death -> luma skipped.
        static readonly Dictionary<FtfRecipeLook.CameraState, float> LumaTarget = new Dictionary<FtfRecipeLook.CameraState, float>
        {
            { FtfRecipeLook.CameraState.WalkingLit, 23.5f }, { FtfRecipeLook.CameraState.SeatedLit, 23.5f },
            { FtfRecipeLook.CameraState.WalkingDark, 12.5f }, { FtfRecipeLook.CameraState.Menu, 23f },
        };

        static CaptureEntry Room(FtfRecipeLook.CameraState s, string tod)
        {
            var e = E("RoomWide", s);
            e.timeOfDay = tod;
            float t;
            if (LumaTarget.TryGetValue(s, out t)) { e.expectLuma0 = t * 0.85f; e.expectLuma1 = t * 1.15f; e.notes = "§10.12 item 4 target " + t.ToString(CultureInfo.InvariantCulture) + "/255"; }
            else { e.skip = new[] { "luma" }; e.notes = "no §10.12 luma target for this state"; }
            return e;
        }

        // ---- M2 demo set (LookLab_Evening): the §10.12 item 4 luma targets (evening walking / sofa 23-24, +-15 %, L23) apply to the
        // walking room views and the sofa; the window view, the dark corner and the other seated/bed shots have no report target.
        static CaptureEntry EE(string pose, FtfRecipeLook.CameraState state, bool target, params string[] skip)
        {
            // (b) bleed is skipped on real interior content: it needs sharp, bright, straight edges with >= 70 px of flat surround (Tools/README.md
            // "Known limits"); this set has soft lamp-lit gradients and textured surfaces. Measured without the skip: N/A or content-limited, see LIGHTING.md.
            var e = new CaptureEntry { scenePath = SetBuilder.EveningScenePath, scene = "Evening", pose = pose, state = state, skip = skip.Concat(new[] { "bleed" }).Distinct().ToArray(), timeOfDay = "evening" };
            float t;
            // G28: the §10.12 / fig 4 brightness numbers are walk means (Captures/*-walk, Tools/walk_mean.py), not per-frame targets. The fixed
            // beauty poses keep check (d) for true blacks only: expectLuma [0, 255] (no mean target), p1 <= 6 still applies.
            if (target && LumaTarget.TryGetValue(state, out t)) { e.expectLuma0 = 0f; e.expectLuma1 = 255f; e.notes = "blacks only (p1 <= 6), no per-frame mean target: the §10.12 " + t.ToString(CultureInfo.InvariantCulture) + "/255 is a walk mean (G28)"; }
            else { e.skip = e.skip.Concat(new[] { "luma" }).Distinct().ToArray(); e.notes = "no §10.12 luma target for this shot"; }
            e.notes += "; (b) skipped: no sharp flat-surround edge in this textured interior (checked in the grey-box)";
            return e;
        }

        // development: unfiltered views from corners of the evening set (Captures/evdebug, not committed)
        static List<CaptureEntry> EveningDebugList()
        {
            var l = new List<CaptureEntry>();
            foreach (var pose in new[] { "DbgSky", "DbgLivingSE", "DbgLivingSW", "DbgLivingNE", "DbgBedFoot", "DbgBedWest", "DbgHallE" })
            {
                var o = EE(pose, FtfRecipeLook.CameraState.WalkingLit, false, "grain", "bleed"); o.variant = "allLookOff"; o.layers = FtfLayers.None; l.Add(o);
            }
            return l;
        }

        public const float SeatedFov = 55.4f, MenuFov = 47.3f;      // §8.1 / §10.4

        static CaptureEntry ToNight(CaptureEntry e) { e.scenePath = SetBuilder.NightScenePath; e.scene = "Night"; e.timeOfDay = "night"; return e; }

        // Walk-mean measurement (G28, LIGHTING.md section 13): one frame every 0.75 m of the fixed route SetBuilder.WalkRoute, eye 1.6 m,
        // looking along the direction of travel, pitch -5, FOV 60, WalkingLit / WalkingDark, full look. No per-frame luma target (check d
        // skipped): the walk mean, p1 share, R/B and saturation are judged by Tools/walk_mean.py over the whole set.
        static List<CaptureEntry> WalkList(bool night)
        {
            var l = new List<CaptureEntry>();
            var frames = SetBuilder.WalkFrames();
            for (int i = 0; i < frames.Count; i++)
            {
                var e = EE("WalkRoute" + i.ToString("00"), night ? FtfRecipeLook.CameraState.WalkingDark : FtfRecipeLook.CameraState.WalkingLit, false);
                if (night) ToNight(e);
                e.camPos = frames[i].pos; e.camRot = frames[i].rot; e.fov = 60f;
                e.notes = "walk frame " + i + " of " + frames.Count + " at " + frames[i].s.ToString("F2", CultureInfo.InvariantCulture) + " m, pos (" +
                          frames[i].pos.x.ToString("F2", CultureInfo.InvariantCulture) + ", " + frames[i].pos.z.ToString("F2", CultureInfo.InvariantCulture) + "), yaw " +
                          frames[i].rot.eulerAngles.y.ToString("F0", CultureInfo.InvariantCulture) + "; no per-frame luma target: the walk mean is judged (Tools/walk_mean.py, G28)" +
                          "; (b) skipped: no sharp flat-surround edge in this textured interior";
                l.Add(e);
            }
            return l;
        }

        // Sofa look-around: the Sofa pose (seated, FOV 55.4) turned by -40..+40 degrees; reported, not tuned for.
        static List<CaptureEntry> SofaLookAround(bool night)
        {
            var l = new List<CaptureEntry>();
            foreach (var yaw in new[] { -40, -20, 0, 20, 40 })
            {
                var e = EE("Sofa", night ? FtfRecipeLook.CameraState.SeatedDarkNoGain : FtfRecipeLook.CameraState.SeatedLit, false);
                if (night) ToNight(e);
                e.fov = SeatedFov; e.yawOffset = yaw; e.variant = "yaw" + (yaw < 0 ? "m" : "p") + Math.Abs(yaw).ToString("00");
                e.notes = "sofa look-around, yaw offset " + yaw + " deg; no per-frame luma target (reported only)" +
                          "; (b) skipped: no sharp flat-surround edge in this textured interior";
                l.Add(e);
            }
            return l;
        }

        // M3 night set (LookLab_Night, lamps off, §10.3 step 11): Dark presets (x2.0 walking, no gain seated, x2.0 drowsy bed); night walking target 12.5
        static List<CaptureEntry> NightList()
        {
            var l = new List<CaptureEntry>();
            var D = FtfRecipeLook.CameraState.WalkingDark;
            Func<CaptureEntry, CaptureEntry> night = e => { e.scenePath = SetBuilder.NightScenePath; e.scene = "Night"; e.timeOfDay = "night"; return e; };
            l.Add(night(EE("WalkLiving", D, true))); l.Add(night(EE("WalkBedroom", D, true))); l.Add(night(EE("WalkHallway", D, true)));
            l.Add(night(EE("WindowView", D, false))); l.Add(night(EE("DarkCornerEvening", D, false, "bleed")));
            var sofa = night(EE("Sofa", FtfRecipeLook.CameraState.SeatedDarkNoGain, false)); sofa.fov = SeatedFov; l.Add(sofa);
            var desk = night(EE("Desk", FtfRecipeLook.CameraState.SeatedDarkNoGain, false)); desk.fov = SeatedFov; l.Add(desk);
            l.Add(night(EE("Bed", FtfRecipeLook.CameraState.DrowsyBedDark, false)));     // no AwakeBed at night: Episode 1 has no awake-bed state in the night scene (§4.2, reviewer A8)
            foreach (var pose in new[] { "WalkLiving", "WalkBedroom", "WalkHallway", "WindowView", "DarkCornerEvening" })
            {
                var o = night(EE(pose, D, false, "grain", "bleed")); o.variant = "allLookOff"; o.layers = FtfLayers.None; o.notes = "debug variant: every look layer off (PPv2 picture through the chain's row resampling only, DECISIONS L30), for judging the lighting"; l.Add(o);
            }
            return l;
        }

        // development (M3 feasibility, not committed captures): the walking views of LookLab_Night with WalkingDark (x2.0), target 12.5
        static List<CaptureEntry> NightCheckList()
        {
            var l = new List<CaptureEntry>();
            foreach (var pose in new[] { "WalkLiving", "WalkBedroom", "WalkHallway" })
            {
                var e = EE(pose, FtfRecipeLook.CameraState.WalkingDark, true); e.scenePath = SetBuilder.NightScenePath; e.scene = "Night"; e.timeOfDay = "night"; l.Add(e);
            }
            return l;
        }

        // development: look off with and without PPv2 AO (Captures/evao, not committed)
        static List<CaptureEntry> EveningAoList()
        {
            var l = new List<CaptureEntry>();
            foreach (var pose in new[] { "WalkLiving", "Sofa" })
            {
                var o = EE(pose, FtfRecipeLook.CameraState.WalkingLit, false, "grain", "bleed"); o.variant = "allLookOff"; o.layers = FtfLayers.None; l.Add(o);
                var n = EE(pose, FtfRecipeLook.CameraState.WalkingLit, false, "grain", "bleed"); n.variant = "allLookOff-aoOff"; n.layers = FtfLayers.None; n.ao = false; l.Add(n);
            }
            return l;
        }

        // development: one unfiltered shot of every capture pose (Captures/evposes, not committed)
        static List<CaptureEntry> EveningPoseList()
        {
            var l = new List<CaptureEntry>();
            foreach (var pose in SetBuilder.PoseNames)
            {
                var o = EE(pose, FtfRecipeLook.CameraState.WalkingLit, false, "grain", "bleed"); o.variant = "allLookOff"; o.layers = FtfLayers.None; l.Add(o);
            }
            return l;
        }

        static List<CaptureEntry> EveningList()
        {
            var l = new List<CaptureEntry>();
            var W = FtfRecipeLook.CameraState.WalkingLit;
            l.Add(EE("WalkLiving", W, true)); l.Add(EE("WalkBedroom", W, true)); l.Add(EE("WalkHallway", W, true));
            l.Add(EE("WindowView", W, false)); l.Add(EE("DarkCornerEvening", W, false, "bleed"));
            var sofa = EE("Sofa", FtfRecipeLook.CameraState.SeatedLit, true); sofa.fov = SeatedFov; l.Add(sofa);
            var desk = EE("Desk", FtfRecipeLook.CameraState.SeatedLit, false); desk.fov = SeatedFov; l.Add(desk);
            l.Add(EE("Bed", FtfRecipeLook.CameraState.DrowsyBedLit, false)); l.Add(EE("Bed", FtfRecipeLook.CameraState.AwakeBed, false));
            // (b) runs on its own test shot: the mounted print above the desk, square on, gives straight bright edges with a flat surround (G18, G21)
            var ep = EE("EdgePrint", FtfRecipeLook.CameraState.SeatedLit, false);     // test pose, FOV 60 (the ROIs need the whole print in view)
            ep.skip = ep.skip.Where(x => x != "bleed").ToArray();
            ep.notes = ep.notes.Replace("; (b) skipped: no sharp flat-surround edge in this textured interior (checked in the grey-box)", "; (b) on the mounted print above the desk (ROI markers)");
            l.Add(ep);
            // the menu rig's view (Menu preset: no PPv2, x1.36; FOV 47.3, §8.1 / §10.5); §10.12 item 4 menu target 23, no UI in this capture
            var menu = EE("Menu", FtfRecipeLook.CameraState.Menu, true); menu.fov = MenuFov; menu.timeOfDay = "menu"; l.Add(menu);
            // whole look off (PPv2 picture through the chain's row resampling only, L30), one per walking pose: judge the lighting without the filter
            foreach (var pose in new[] { "WalkLiving", "WalkBedroom", "WalkHallway", "WindowView", "DarkCornerEvening" })
            {
                var o = EE(pose, W, false, "grain", "bleed"); o.variant = "allLookOff"; o.layers = FtfLayers.None; o.notes = "debug variant: every look layer off (PPv2 picture through the chain's row resampling only, DECISIONS L30), for judging the lighting"; l.Add(o);
            }
            return l;
        }

        static List<CaptureEntry> GreyBoxList()
        {
            var l = new List<CaptureEntry>();
            // Every camera state on RoomWide: lit states on the evening rig, dark states on the night rig (§4.2, §10.3 step 11),
            // the menu separately (evening rig, PPv2 off, timeOfDay "menu").
            foreach (var s in new[] { FtfRecipeLook.CameraState.WalkingLit, FtfRecipeLook.CameraState.SeatedLit, FtfRecipeLook.CameraState.DrowsyBedLit, FtfRecipeLook.CameraState.AwakeBed })
                l.Add(Room(s, "evening"));
            foreach (var s in new[] { FtfRecipeLook.CameraState.WalkingDark, FtfRecipeLook.CameraState.SeatedDarkNoGain, FtfRecipeLook.CameraState.DrowsyBedDark })
                l.Add(Room(s, "night"));
            l.Add(Room(FtfRecipeLook.CameraState.Menu, "menu"));
            // Death stack (§4.2 last row): night rig, dedicated pose with a near figure stand-in (fig 6); and the same pose
            // without the stack as its "before death" reference.
            var d = E("DeathView", FtfRecipeLook.CameraState.WalkingDark, "luma"); d.timeOfDay = "night"; d.death = true; d.notes = "death stack (DeathActive), near figure 1.4 m; no §10.12 luma target"; l.Add(d);
            var dn = E("DeathView", FtfRecipeLook.CameraState.WalkingDark, "luma", "bleed"); dn.timeOfDay = "night"; dn.variant = "noDeath"; dn.showDeathProps = true; dn.notes = "same pose and figure, death stack off (reference); b skipped: this pose has no edge targets, its only strong edges are the blown doorway emitter and its bloom halo"; l.Add(dn);
            // LampEdge debug variants (layer mask and PPv2 toggles), §10.12 b and the PPv2 evidence.
            l.Add(E("LampEdge", FtfRecipeLook.CameraState.WalkingLit, "luma"));
            var bo = E("LampEdge", FtfRecipeLook.CameraState.WalkingLit, "luma"); bo.variant = "bleedOff"; bo.layers = FtfLayers.All & ~FtfLayers.Bleed; bo.expectFail = new[] { "bleed" }; bo.notes = "debug variant: bleed layer off (negative control: b must FAIL)"; l.Add(bo);
            var go = E("LampEdge", FtfRecipeLook.CameraState.WalkingLit, "luma"); go.variant = "grainOff"; go.layers = FtfLayers.All & ~FtfLayers.Grain; go.expectFail = new[] { "grain" }; go.notes = "debug variant: grain layer off (negative control: a must FAIL)"; l.Add(go);
            var ao = E("LampEdge", FtfRecipeLook.CameraState.WalkingLit, "luma", "grain", "bleed"); ao.variant = "allLookOff"; ao.layers = FtfLayers.None; ao.notes = "debug variant: every look layer off (PPv2 picture through the chain's row resampling only, DECISIONS L30)"; l.Add(ao);
            var aoOff = E("LampEdge", FtfRecipeLook.CameraState.WalkingLit, "luma"); aoOff.variant = "aoOff"; aoOff.ao = false; aoOff.notes = "PPv2 ambient occlusion off (FtfLookCamera toggle)"; l.Add(aoOff);
            var blOff = E("LampEdge", FtfRecipeLook.CameraState.WalkingLit, "luma"); blOff.variant = "bloomOff"; blOff.bloom = false; blOff.notes = "PPv2 bloom off (FtfLookCamera toggle)"; l.Add(blOff);
            // Dark corner and charts (lighting-independent).
            l.Add(E("DarkCorner", FtfRecipeLook.CameraState.WalkingLit, "luma", "bleed"));
            var flat = E("ChartFlatGrey", FtfRecipeLook.CameraState.WalkingLit, "grain", "bleed", "luma"); flat.flatField = true; flat.notes = "flat-field card, uniform before the filter (Unlit/Color 0.5)"; l.Add(flat);
            var dark = E("ChartDarkFlat", FtfRecipeLook.CameraState.WalkingLit, "bleed", "luma"); dark.notes = "dark flat card (Unlit/Color 0.03), grain grid"; l.Add(dark);
            var bars = E("ChartBars", FtfRecipeLook.CameraState.WalkingLit, "grain", "luma"); bars.notes = "colour bars + b/w vertical and horizontal bars"; l.Add(bars);
            // UI (check c).
            var uo = E("ChartDarkFlat", FtfRecipeLook.CameraState.WalkingLit, "bleed", "luma"); uo.variant = "uiOverlay"; uo.ui = UiMode.Overlay; uo.notes = "overlay canvas (white + #F4E352) drawn after the filter"; l.Add(uo);
            var um = E("ChartDarkFlat", FtfRecipeLook.CameraState.Menu, "bleed", "luma", "grain"); um.variant = "uiMenu"; um.ui = UiMode.Camera; um.timeOfDay = "menu"; um.notes = "Screen Space - Camera canvas inside the filtered picture, Menu preset, PPv2 off"; l.Add(um);
            return l;
        }

        // ------------------------------------------------------------------ batch entries

        public static void CaptureGreyBox() { Run("greybox"); }

        public static void CaptureSet()
        {
            string set = Arg("-ftfSet");
            if (string.IsNullOrEmpty(set)) { Debug.LogError("FTF-CAPTURE missing -ftfSet <name>"); EditorApplication.Exit(2); return; }
            Run(set);
        }

        [MenuItem("Tools/LookLab/Capture GreyBox Set")]
        static void CaptureGreyBoxMenu() { Run("greybox", false); }

        static string Arg(string name)
        {
            var a = Environment.GetCommandLineArgs();
            for (int i = 0; i < a.Length - 1; i++) if (a[i] == name) return a[i + 1];
            return null;
        }

        static void Run(string set, bool exit = true)
        {
            int code = 1;
            try { code = Execute(set) ? 0 : 1; }
            catch (Exception e) { Debug.LogError("FTF-CAPTURE exception: " + e); }
            if (exit) EditorApplication.Exit(code);
        }

        // ------------------------------------------------------------------ driver

        static bool Execute(string set)
        {
            var list = Sets(set);
            int every;                                                         // dev steering: -ftfEvery 3 shoots every 3rd entry of the set
            if (int.TryParse(Arg("-ftfEvery") ?? "1", out every) && every > 1) list = list.Where((e, i) => i % every == 0).ToList();
            int start;                                                         // dev resume: -ftfStart 22 skips the first 22 entries
            if (int.TryParse(Arg("-ftfStart") ?? "0", out start) && start > 0) list = list.Skip(start).ToList();
            string outDir = Arg("-ftfOut") ?? Path.Combine("Captures", set);
            string only = Arg("-ftfOnly"), resArg = Arg("-ftfRes");
            var resolutions = Resolutions.Where(r => resArg == null || resArg == r[0] + "x" + r[1]).ToArray();
            Directory.CreateDirectory(outDir);
            string commit = GitCommit();
            var total = Stopwatch.StartNew();
            int n = 0, bad = 0; double shotSeconds = 0;

            foreach (var group in list.GroupBy(e => e.scenePath))
            {
                var scene = EditorSceneManager.OpenScene(group.Key, OpenSceneMode.Single);
                float rpi;                          // dev steering only (never in final captures): -ftfReflIntensity 0.6 overrides the interior probes' intensity
                if (float.TryParse(Arg("-ftfReflIntensity") ?? "", NumberStyles.Float, CultureInfo.InvariantCulture, out rpi))
                    foreach (var rp in UnityEngine.Object.FindObjectsByType<ReflectionProbe>(FindObjectsSortMode.None))
                        if (rp.name != "RP_Exterior") { rp.intensity = rpi; Debug.Log("FTF-CAPTURE dev override " + rp.name + " intensity " + rpi); }
                EditorLightingBind.BindNow();       // LL13: bind the baked reflection probes now, as the player does on load
                var rig = new Rig(scene);
                if (!SelfTest(rig, outDir)) { Debug.LogError("FTF-CAPTURE selftest FAIL"); return false; }
                foreach (var e in group)
                    foreach (var r in resolutions)
                    {
                        string name = e.FileBase(r[0], r[1]);
                        if (only != null && !name.Contains(only)) continue;
                        var sw = Stopwatch.StartNew();
                        string reason;
                        bool ok = Shoot(rig, e, r[0], r[1], outDir, commit, out reason);
                        sw.Stop(); n++; shotSeconds += sw.Elapsed.TotalSeconds;
                        if (!ok) bad++;
                        Debug.Log("FTF-CAPTURE " + (ok ? "ok " : "BAD ") + name + " " + sw.Elapsed.TotalSeconds.ToString("F1", CultureInfo.InvariantCulture) + "s " + reason);
                    }
                rig.Dispose();
            }
            Debug.Log("FTF-CAPTURE done: " + n + " captures, " + bad + " bad, " + total.Elapsed.TotalSeconds.ToString("F1", CultureInfo.InvariantCulture) +
                      " s total, " + (n > 0 ? (shotSeconds / n).ToString("F1", CultureInfo.InvariantCulture) : "0") + " s per capture, out=" + outDir);
            return bad == 0 && n > 0;
        }

        static string GitCommit()
        {
            try
            {
                var p = Process.Start(new ProcessStartInfo("git", "rev-parse --short HEAD") { RedirectStandardOutput = true, UseShellExecute = false });
                string s = p.StandardOutput.ReadToEnd().Trim(); p.WaitForExit();
                // provenance: "-dirty" when tracked files outside Captures/ differ from HEAD (DECISIONS LL17)
                var d = Process.Start(new ProcessStartInfo("git", "status --porcelain --untracked-files=no -- . \":!Captures\"") { RedirectStandardOutput = true, UseShellExecute = false });
                string dirty = d.StandardOutput.ReadToEnd().Trim(); d.WaitForExit();
                return dirty.Length > 0 && s.Length > 0 ? s + "-dirty" : s;
            }
            catch { return ""; }
        }

        // ------------------------------------------------------------------ scene rig

        internal class Rig : IDisposable
        {
            public FtfLookCamera lookCam; public FtfRecipeLook look; public Camera cam;
            public LookUiDemo ui; public Transform poses;
            public LookRoiMarker[] markers;
            public Camera uiCam;
            public GreyBoxLighting lighting; public GameObject deathProps;
            public RenderTexture rt; public int w, h;

            public Rig(UnityEngine.SceneManagement.Scene scene)
            {
                lookCam = UnityEngine.Object.FindFirstObjectByType<FtfLookCamera>();
                if (lookCam == null) throw new InvalidOperationException("scene has no FtfLookCamera");
                look = lookCam.GetComponent<FtfRecipeLook>(); cam = lookCam.GetComponent<Camera>();
                ui = UnityEngine.Object.FindFirstObjectByType<LookUiDemo>();
                var p = GameObject.Find("CapturePoses"); poses = p != null ? p.transform : null;
                markers = UnityEngine.Object.FindObjectsByType<LookRoiMarker>(FindObjectsInactive.Include, FindObjectsSortMode.None);
                lighting = UnityEngine.Object.FindFirstObjectByType<GreyBoxLighting>();
                var room = GameObject.Find("Room"); var dp = room != null ? room.transform.Find("DeathProps") : null; deathProps = dp != null ? dp.gameObject : null;
                var go = new GameObject("CaptureUiCamera") { hideFlags = HideFlags.DontSave };
                uiCam = go.AddComponent<Camera>();
                uiCam.clearFlags = CameraClearFlags.Nothing;   // keep the filtered colour; the RT has no depth buffer, so UI depth tests always pass uiCam.cullingMask = 1 << 5;     // UI layer only
                uiCam.allowHDR = false; uiCam.allowMSAA = false; uiCam.nearClipPlane = 0.01f; uiCam.farClipPlane = 10f;
                uiCam.depth = cam.depth + 1; uiCam.enabled = true;       // enabled: a canvas only sets up its camera-space scale for enabled cameras
            }

            public void SetSize(int W, int H)
            {
                if (rt != null && w == W && h == H) return;
                if (rt != null) { rt.Release(); UnityEngine.Object.DestroyImmediate(rt); }
                // 8-bit, raw (no sRGB conversion): what the game's back buffer holds in Gamma space (§3 step 16).
                // Bloom-halo check (M3 re-tune): a 24-bit depth buffer on this RT gives the identical image; an ARGBHalf RT breaks the read-back. ARGB32 stays.
                rt = new RenderTexture(W, H, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.Linear) { name = "LookCaptureRT" };
                rt.antiAliasing = 1; rt.Create(); w = W; h = H;
            }

            public void Dispose()
            {
                if (lighting != null) lighting.Apply("evening");
                if (deathProps != null) deathProps.SetActive(false);
                if (rt != null) { rt.Release(); UnityEngine.Object.DestroyImmediate(rt); }
                if (uiCam != null) UnityEngine.Object.DestroyImmediate(uiCam.gameObject);
            }
        }

        // ------------------------------------------------------------------ one shot

        static bool Shoot(Rig rig, CaptureEntry e, int W, int H, string outDir, string commit, out string reason)
        {
            reason = "";
            GameObject tmp = null;
            Transform pose;
            if (e.camPos.HasValue)
            {
                tmp = new GameObject("CaptureWalkPose") { hideFlags = HideFlags.DontSave };
                tmp.transform.SetPositionAndRotation(e.camPos.Value, e.camRot); pose = tmp.transform;
            }
            else
            {
                pose = rig.poses != null ? rig.poses.Find(e.pose) : null;
                if (pose == null) { reason = "pose '" + e.pose + "' not found"; return false; }
                if (e.yawOffset != 0f)
                {
                    tmp = new GameObject("CaptureYawPose") { hideFlags = HideFlags.DontSave };
                    tmp.transform.SetPositionAndRotation(pose.position, Quaternion.AngleAxis(e.yawOffset, Vector3.up) * pose.rotation); pose = tmp.transform;
                }
            }
            rig.SetSize(W, H);
            var tex = Render(rig, e, pose, W, H, FinalFrame, FinalTime, true);
            if (tmp != null) UnityEngine.Object.DestroyImmediate(tmp);
            if (tex == null) { reason = "render failed"; return false; }
            double mean = MeanLuma(tex);
            string baseName = Path.Combine(outDir, e.FileBase(W, H));
            File.WriteAllBytes(baseName + ".png", tex.EncodeToPNG());
            File.WriteAllText(baseName + ".json", Sidecar(rig, e, W, H, commit, mean));
            UnityEngine.Object.DestroyImmediate(tex);
            reason = "meanLuma=" + mean.ToString("F1", CultureInfo.InvariantCulture);
            if (!(mean > 0.05)) { reason += " (BLACK)"; return false; }
            return true;
        }

        /// <summary>Renders one frame of the real chain into the rig's RT and reads it back (row 0 = bottom, as Unity stores it).
        /// Leaves the rig set up for ROI projection (camera at the pose, UI canvases in their capture state) when keepSetup.</summary>
        internal static Texture2D Render(Rig rig, CaptureEntry e, Transform pose, int W, int H, int frame, float time, bool keepSetup)
        {
            var cam = rig.cam;
            cam.transform.SetPositionAndRotation(pose.position, pose.rotation);
            cam.fieldOfView = e.fov;
            // state through the real preset asset (FtfLookPreset) -> FtfRecipeLook + PPv2 layer sync (Menu: PPv2 off, §4.2)
            var preset = AssetDatabase.LoadAssetAtPath<FtfLookPreset>(FtfLookAssetBuilder.PresetPath(e.state));
            if (preset == null) throw new InvalidOperationException("preset asset missing for " + e.state);
            rig.look.debugLayers = FtfLayers.All; rig.look.DeathActive = false;
            rig.lookCam.Apply(preset);
            rig.look.debugLayers = e.layers; rig.look.DeathActive = e.death;
            rig.lookCam.AmbientOcclusionEnabled = e.ao; rig.lookCam.BloomEnabled = e.bloom;    // both call SyncNow()
            if (rig.lighting != null) rig.lighting.Apply(e.timeOfDay);
            if (rig.deathProps != null) rig.deathProps.SetActive(e.death || e.showDeathProps);

            // UI: overlay canvas -> Screen Space - Camera on the UI camera (drawn after the filter); menu canvas stays on the look camera.
            if (rig.ui != null)
            {
                rig.ui.SetMode(e.ui);
                if (e.ui == UiMode.Overlay)
                {
                    var c = rig.ui.overlayCanvas;
                    // the UI camera must already look like the final shot (pose, FOV, RT size) so that the scaler and canvas placement match
                    rig.uiCam.transform.SetPositionAndRotation(cam.transform.position, cam.transform.rotation);
                    rig.uiCam.fieldOfView = cam.fieldOfView; rig.uiCam.targetTexture = rig.rt;
                    c.renderMode = RenderMode.ScreenSpaceCamera; c.worldCamera = rig.uiCam; c.planeDistance = 1f;
                    // no player loop in batch edit mode: re-enable the canvas so it recomputes its camera-space scale and rect now
                    c.gameObject.SetActive(false); c.gameObject.SetActive(true);
                }
                else if (e.ui == UiMode.Camera) { rig.ui.cameraCanvas.worldCamera = cam; }
                Canvas.ForceUpdateCanvases();
                if (Environment.GetCommandLineArgs().Contains("-ftfVerbose") && e.ui != UiMode.None)
                {
                    var cv = e.ui == UiMode.Overlay ? rig.ui.overlayCanvas : rig.ui.cameraCanvas;
                    var t0 = rig.ui.ActiveTexts[0];
                    Debug.Log("FTF-CAPTURE ui debug: canvas " + cv.renderMode + " active=" + cv.gameObject.activeInHierarchy + " scale=" + cv.scaleFactor + " pixelRect=" + cv.pixelRect +
                              " cam=" + (cv.worldCamera != null ? cv.worldCamera.name + " " + cv.worldCamera.pixelWidth + "x" + cv.worldCamera.pixelHeight : "null") +
                              " text='" + t0.text + "' chars=" + t0.textInfo.characterCount + " layer=" + t0.gameObject.layer + " pos=" + t0.transform.position + " scaleT=" + t0.transform.lossyScale);
                }
            }

            Texture2D tex = null;
            int total = WarmupShots + 1;
            for (int i = 0; i < total; i++)
            {
                bool last = i == total - 1;
                rig.look.SetFixedClock(last ? frame : frame - (total - i), last ? time : time - (total - i) / 60f);
                cam.targetTexture = rig.rt;
                cam.Render();
                if (last && Environment.GetCommandLineArgs().Contains("-ftfVerbose")) { var dbg = ReadRt(rig.rt, W, H); Debug.Log("FTF-CAPTURE debug mean after look render " + MeanLuma(dbg) + " px(100,100)=" + dbg.GetPixel(100, 100) + " px(101,101)=" + dbg.GetPixel(101, 101) + " uiCam.enabled=" + rig.uiCam.enabled); UnityEngine.Object.DestroyImmediate(dbg); }
                if (e.ui == UiMode.Overlay)
                {
                    rig.uiCam.transform.SetPositionAndRotation(cam.transform.position, cam.transform.rotation);
                    rig.uiCam.fieldOfView = cam.fieldOfView;
                    rig.uiCam.targetTexture = rig.rt;
                    rig.uiCam.cullingMask = 1 << 5;                 // UI layer only (set right before the render; it is not stable across canvas setup)
                    rig.uiCam.Render();
                    if (last && Environment.GetCommandLineArgs().Contains("-ftfVerbose")) { var d2 = ReadRt(rig.rt, W, H); Debug.Log("FTF-CAPTURE debug after ui: mean " + MeanLuma(d2) + " px(100,100)=" + d2.GetPixel(100, 100) + " px(101,101)=" + d2.GetPixel(101, 101) + " clear=" + rig.uiCam.clearFlags); UnityEngine.Object.DestroyImmediate(d2); }
                }
                cam.targetTexture = null;
                if (last)
                {
                    var prev = RenderTexture.active; RenderTexture.active = rig.rt;
                    tex = new Texture2D(W, H, TextureFormat.RGBA32, false, true);
                    tex.ReadPixels(new Rect(0, 0, W, H), 0, 0); tex.Apply();
                    RenderTexture.active = prev;
                }
            }
            rig.uiCam.targetTexture = null;
            if (!e.ao || !e.bloom) { rig.lookCam.AmbientOcclusionEnabled = true; rig.lookCam.BloomEnabled = true; }
            if (!keepSetup) rig.look.useFixedClock = false;
            return tex;
        }

        // Determinism and sanity: not black; fixed clock frame 1000 twice is identical, frame 1001 differs (new grain pattern).
        static bool SelfTest(Rig rig, string outDir)
        {
            var e = new CaptureEntry { pose = "RoomWide", state = FtfRecipeLook.CameraState.WalkingLit };
            var pose = rig.poses != null ? rig.poses.Find(e.pose) : null;
            if (pose == null && rig.poses != null && rig.poses.childCount > 0) { pose = rig.poses.GetChild(0); e.pose = pose.name; }   // scenes without a RoomWide pose (LookLab_Evening)
            if (pose == null) { Debug.LogError("FTF-CAPTURE selftest: no capture pose"); return false; }
            rig.SetSize(640, 360);
            var a = Render(rig, e, pose, 640, 360, 1000, 1000f / 60f, true);
            var b = Render(rig, e, pose, 640, 360, 1000, 1000f / 60f, true);
            var c = Render(rig, e, pose, 640, 360, 1001, 1001f / 60f, true);
            double mean = MeanLuma(a), dSame = MeanAbsDiff(a, b), dNext = MeanAbsDiff(a, c);
            // Same frame with PPv2 off: our chain alone must be bit-exact. The small same-frame difference with PPv2 on is
            // PPv2's anti-banding dither (§4.1 row 3): Dithering.cs advances its blue-noise index and a System.Random offset on
            // every render, independent of our fixed clock.
            rig.lookCam.PostProcessingEnabled = false;
            var a2 = Render(rig, e, pose, 640, 360, 1000, 1000f / 60f, true);
            var b2 = Render(rig, e, pose, 640, 360, 1000, 1000f / 60f, true);
            rig.lookCam.PostProcessingEnabled = true;
            double dSameNoPp = MeanAbsDiff(a2, b2);
            Debug.Log("FTF-CAPTURE selftest mean=" + mean.ToString("F2", CultureInfo.InvariantCulture) + " diff(same frame)=" + dSame.ToString("F4", CultureInfo.InvariantCulture) +
                      " diff(frame+1)=" + dNext.ToString("F4", CultureInfo.InvariantCulture) + " diff(same frame, PPv2 off)=" + dSameNoPp.ToString("F4", CultureInfo.InvariantCulture));
            foreach (var t in new[] { a, b, c, a2, b2 }) UnityEngine.Object.DestroyImmediate(t);
            bool ok = mean > 0.05 && dNext > 0.0 && dSame < dNext * 0.25 && dSameNoPp == 0.0 && dSame <= 1.0;
            if (!ok) Debug.LogError("FTF-CAPTURE selftest: image black, frozen, or not reproducible (our chain must be bit-exact without PPv2; PPv2 dither <= 1 level)");
            return ok;
        }

        static Texture2D ReadRt(RenderTexture rt, int W, int H)
        {
            var prev = RenderTexture.active; RenderTexture.active = rt;
            var tex = new Texture2D(W, H, TextureFormat.RGBA32, false, true);
            tex.ReadPixels(new Rect(0, 0, W, H), 0, 0); tex.Apply();
            RenderTexture.active = prev; return tex;
        }

        static double MeanLuma(Texture2D t)
        {
            var px = t.GetPixels32(); double s = 0;
            for (int i = 0; i < px.Length; i++) s += 0.299 * px[i].r + 0.587 * px[i].g + 0.114 * px[i].b;
            return s / px.Length;
        }

        static double MeanAbsDiff(Texture2D a, Texture2D b)
        {
            var pa = a.GetPixels32(); var pb = b.GetPixels32(); double s = 0;
            for (int i = 0; i < pa.Length; i++) s += Math.Abs(pa[i].r - pb[i].r) + Math.Abs(pa[i].g - pb[i].g) + Math.Abs(pa[i].b - pb[i].b);
            return s / (pa.Length * 3.0);
        }

        // ------------------------------------------------------------------ sidecar (Tools/README.md schema)

        static string F(double v) { return v.ToString("0.###", CultureInfo.InvariantCulture); }

        static string Sidecar(Rig rig, CaptureEntry e, int W, int H, string commit, double mean)
        {
            var sb = new StringBuilder();
            sb.Append("{\n");
            sb.Append("  \"scene\": \"" + e.scene + "\", \"timeOfDay\": \"" + e.timeOfDay + "\", \"cameraState\": \"" + e.StateName + "\",\n");
            sb.Append("  \"resolution\": [" + W + ", " + H + "],\n");
            if (e.expectLuma0.HasValue && e.expectLuma1.HasValue) sb.Append("  \"expectLuma\": [" + F(e.expectLuma0.Value) + ", " + F(e.expectLuma1.Value) + "],\n");
            sb.Append("  \"gitCommit\": \"" + commit + "\", \"capturedUtc\": \"" + DateTime.UtcNow.ToString("yyyy-MM-dd'T'HH:mm:ss'Z'") + "\",\n");
            sb.Append("  \"rois\": {\n");
            sb.Append("    \"darkFlat\": " + Rects(MarkerRois(rig, e, RoiKind.DarkFlat, W, H)) + ",\n");
            sb.Append("    \"verticalEdge\": " + Rects(MarkerRois(rig, e, RoiKind.VerticalEdge, W, H)) + ",\n");
            sb.Append("    \"horizontalEdge\": " + Rects(MarkerRois(rig, e, RoiKind.HorizontalEdge, W, H)) + ",\n");
            sb.Append("    \"uiOverlay\": " + Rects(e.ui == UiMode.Overlay ? UiRois(rig, rig.uiCam, W, H) : new List<int[]>()) + ",\n");
            sb.Append("    \"uiMenu\": " + Rects(e.ui == UiMode.Camera ? UiRois(rig, rig.cam, W, H) : new List<int[]>()) + ",\n");
            sb.Append("    \"flatField\": " + (e.flatField ? "true" : "false") + "\n  },\n");
            sb.Append("  \"skip\": [" + string.Join(", ", e.EffectiveSkip.Select(s => "\"" + s + "\"").ToArray()) + "],\n");
            if (e.expectFail.Length > 0) sb.Append("  \"expectFail\": [" + string.Join(", ", e.expectFail.Select(s => "\"" + s + "\"").ToArray()) + "],\n");
            string notes = e.notes + (e.layers != FtfLayers.All ? " [debugLayers=" + e.layers + "]" : "") + (e.death ? " [DeathActive]" : "") +
                           "; fixed clock frame " + FinalFrame + "; measured mean luma " + F(mean) + "; RT capture, overlay UI via UI camera after the filter";
            sb.Append("  \"notes\": \"" + notes.Replace("\"", "'") + "\"\n}\n");
            return sb.ToString();
        }

        static string Rects(List<int[]> rects)
        {
            return "[" + string.Join(", ", rects.Select(r => "[" + r[0] + ", " + r[1] + ", " + r[2] + ", " + r[3] + "]").ToArray()) + "]";
        }

        // Projects the 8 corners of each marker of this pose through the capture camera; pixels, origin top-left (no per-resolution numbers).
        static List<int[]> MarkerRois(Rig rig, CaptureEntry e, RoiKind kind, int W, int H)
        {
            var res = new List<int[]>();
            foreach (var m in rig.markers)
            {
                if (m.kind != kind || m.pose != e.pose) continue;
                var r = Project(rig.cam, m.Corners(), W, H);
                if (r != null) res.Add(r);
            }
            return res;
        }

        static List<int[]> UiRois(Rig rig, Camera viewCam, int W, int H)
        {
            var res = new List<int[]>();
            foreach (var t in rig.ui.ActiveTexts)
            {
                var corners = new Vector3[4]; ((RectTransform)t.transform).GetWorldCorners(corners);
                var r = Project(viewCam, corners, W, H);
                if (r != null) res.Add(r);
            }
            return res;
        }

        // Matrix projection to an exact W x H target (Camera.WorldToScreenPoint would use the Game view size once the
        // camera's targetTexture has been reset).
        static int[] Project(Camera cam, Vector3[] pts, int W, int H)
        {
            var proj = Matrix4x4.Perspective(cam.fieldOfView, W / (float)H, cam.nearClipPlane, cam.farClipPlane) * cam.worldToCameraMatrix;
            float x0 = float.MaxValue, y0 = float.MaxValue, x1 = float.MinValue, y1 = float.MinValue;
            foreach (var p in pts)
            {
                var c = proj * new Vector4(p.x, p.y, p.z, 1f);
                if (c.w <= 0.0001f) return null;                            // behind the camera
                float sx = (c.x / c.w * 0.5f + 0.5f) * W, sy = (c.y / c.w * 0.5f + 0.5f) * H;
                x0 = Mathf.Min(x0, sx); x1 = Mathf.Max(x1, sx); y0 = Mathf.Min(y0, sy); y1 = Mathf.Max(y1, sy);
            }
            float full = (x1 - x0) * (y1 - y0);
            float cx0 = Mathf.Clamp(x0, 0, W), cx1 = Mathf.Clamp(x1, 0, W), cy0 = Mathf.Clamp(y0, 0, H), cy1 = Mathf.Clamp(y1, 0, H);
            if (cx1 - cx0 < 4 || cy1 - cy0 < 4 || (cx1 - cx0) * (cy1 - cy0) < 0.7f * full) return null;   // mostly off-screen: not usable
            // Screen y runs from the bottom: flip to the top-left origin.
            return new[] { Mathf.RoundToInt(cx0), Mathf.RoundToInt(H - cy1), Mathf.RoundToInt(cx1 - cx0), Mathf.RoundToInt(cy1 - cy0) };
        }
    }
}
