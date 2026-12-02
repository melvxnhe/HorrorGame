// FtfRigBuilder.cs  -  generates and validates the viewpoint rig prefabs of the FtfLook package (§4.2, §8.1, §10.4, §10.5):
//   Prefabs/Rigs/FtfRig_Walking.prefab   FOV 60, +5 sprint kick over 0.75 s, head bob, no zoom, no mouse look; WalkingLit / WalkingDark
//   Prefabs/Rigs/FtfRig_Sofa.prefab      FOV 55.4, zoom 30, mouse look cone;  SeatedLit / SeatedDarkNoGain
//   Prefabs/Rigs/FtfRig_Desk.prefab      FOV 55.4, zoom 25, mouse look cone;  SeatedLit / SeatedDarkNoGain
//   Prefabs/Rigs/FtfRig_Bed.prefab       FOV 60,   zoom 40, mouse look cone;  DrowsyBedLit / DrowsyBedDark
//   Prefabs/Rigs/FtfRig_Menu.prefab      FOV 47.3, no zoom, no look;          Menu (PPv2 layer switched off by FtfLookCamera)
// Each rig is a PREFAB VARIANT of Prefabs/FtfLookCamera.prefab (one camera per viewpoint, §10.4) with the camera components kept
// in the §10.5 order and the rig components appended: ... FtfLookCamera | FtfViewpointRig | [FtfHeadBob | FtfFovKick].
// Idempotent. Needs the look assets: run FtfLookAssetBuilder.Build first (Build() here does it when the camera prefab is missing).
//   Menu  : Tools/FtfLook/Build Rig Prefabs   Tools/FtfLook/Validate Rig Prefabs
//   Batch : -executeMethod FtfLook.EditorTools.FtfRigBuilder.BuildBatch / ValidateBatch   (FTF-CHECK lines, exit 0 = all PASS)
// Rule 8: nothing here references Assets/LookLab.
using System;
using System.Collections.Generic;
using System.Globalization;
using UnityEditor;
using UnityEngine;
using S = FtfRecipeLook.CameraState;

namespace FtfLook.EditorTools
{
    public static class FtfRigBuilder
    {
        public const string RigDir = FtfLookAssetBuilder.PrefabDir + "/Rigs";
        public static string RigPath(string rigName) { return RigDir + "/FtfRig_" + rigName + ".prefab"; }

        public struct RigSpec
        {
            public string Name; public float Fov, Zoom; public bool Look, Walking;
            public float Yaw, Pitch; public S Lit; public bool HasDark; public S Dark;
        }

        // Seated/bed cone limits are FtfLook choices (§8.1 only says "a cone").
        public static readonly RigSpec[] Specs =
        {
            new RigSpec { Name = "Walking", Fov = 60f,   Zoom = 0f,  Look = false, Walking = true,  Lit = S.WalkingLit,   HasDark = true, Dark = S.WalkingDark },
            new RigSpec { Name = "Sofa",    Fov = 55.4f, Zoom = 30f, Look = true,  Yaw = 55f, Pitch = 35f, Lit = S.SeatedLit,    HasDark = true, Dark = S.SeatedDarkNoGain },
            new RigSpec { Name = "Desk",    Fov = 55.4f, Zoom = 25f, Look = true,  Yaw = 55f, Pitch = 35f, Lit = S.SeatedLit,    HasDark = true, Dark = S.SeatedDarkNoGain },
            new RigSpec { Name = "Bed",     Fov = 60f,   Zoom = 40f, Look = true,  Yaw = 50f, Pitch = 35f, Lit = S.DrowsyBedLit, HasDark = true, Dark = S.DrowsyBedDark },
            new RigSpec { Name = "Menu",    Fov = 47.3f, Zoom = 0f,  Look = false, Lit = S.Menu },
        };

        // ------------------------------------------------------------------ build

        [MenuItem("Tools/FtfLook/Build Rig Prefabs")]
        public static void Build()
        {
            if (AssetDatabase.LoadAssetAtPath<GameObject>(FtfLookAssetBuilder.CameraPrefabPath) == null) FtfLookAssetBuilder.Build();
            EnsureFolder(RigDir);
            foreach (var spec in Specs) BuildRig(spec);
            AssetDatabase.SaveAssets(); AssetDatabase.Refresh();
            Debug.Log("FTF-BUILD rig prefabs written under " + RigDir);
        }

        public static void BuildBatch()
        {
            int code = 1;
            try
            {
                Build();
                var fails = Validate();
                foreach (var f in fails) Debug.LogError("FTF-BUILD validation failed: " + f);
                Debug.Log("FTF-BUILD result " + (fails.Count == 0 ? "PASS" : "FAIL"));
                code = fails.Count == 0 ? 0 : 1;
            }
            catch (Exception e) { Debug.LogError("FTF-BUILD exception: " + e); }
            EditorApplication.Exit(code);
        }

        static void EnsureFolder(string path)
        {
            if (AssetDatabase.IsValidFolder(path)) return;
            string parent = System.IO.Path.GetDirectoryName(path).Replace('\\', '/');
            EnsureFolder(parent);
            AssetDatabase.CreateFolder(parent, System.IO.Path.GetFileName(path));
        }

        static FtfLookPreset Preset(S s) { return AssetDatabase.LoadAssetAtPath<FtfLookPreset>(FtfLookAssetBuilder.PresetPath(s)); }

        static void BuildRig(RigSpec spec)
        {
            var camPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(FtfLookAssetBuilder.CameraPrefabPath);
            if (camPrefab == null) throw new InvalidOperationException("Camera prefab missing: " + FtfLookAssetBuilder.CameraPrefabPath);
            var go = (GameObject)PrefabUtility.InstantiatePrefab(camPrefab);
            go.name = "FtfRig_" + spec.Name;
            try
            {
                var cam = go.GetComponent<Camera>();
                cam.fieldOfView = spec.Fov;

                var rig = go.AddComponent<FtfViewpointRig>();
                rig.rigName = spec.Name;
                rig.preset = Preset(spec.Lit);
                rig.darkPreset = spec.HasDark ? Preset(spec.Dark) : null;
                rig.fieldOfView = spec.Fov;
                rig.zoomFieldOfView = spec.Zoom;
                rig.lookEnabled = spec.Look;
                rig.yawLimit = spec.Yaw > 0f ? spec.Yaw : rig.yawLimit;
                rig.pitchLimit = spec.Pitch > 0f ? spec.Pitch : rig.pitchLimit;

                if (spec.Walking)
                {
                    var bob = go.AddComponent<FtfHeadBob>();            // §8.1 values are the component defaults; set explicitly anyway
                    bob.verticalAmplitude = 0.036f; bob.lateralAmplitude = 0.05f; bob.nightLateralAmplitude = 0.03f; bob.rollAmplitudeDeg = 0.25f;
                    bob.stepMode = FtfStepMode.FixedStep50Hz;
                    var kick = go.AddComponent<FtfFovKick>();
                    kick.baseFov = 60f; kick.sprintBonus = 5f; kick.easeSeconds = 0.75f; kick.stepMode = FtfStepMode.FixedStep50Hz;
                }

                var fc = go.GetComponent<FtfLookCamera>();
                fc.startPreset = rig.preset;                              // same look when the camera enables, before the rig activates
                var look = go.GetComponent<FtfRecipeLook>();
                look.ApplyState(spec.Lit);                                // serialized look values match the preset in the prefab as well

                PrefabUtility.SaveAsPrefabAsset(go, RigPath(spec.Name));
            }
            finally { UnityEngine.Object.DestroyImmediate(go); }
            Debug.Log("FTF-BUILD prefab written " + RigPath(spec.Name));
        }

        // ------------------------------------------------------------------ validate

        [MenuItem("Tools/FtfLook/Validate Rig Prefabs")]
        public static void ValidateMenu()
        {
            var fails = Validate();
            if (fails.Count == 0) Debug.Log("FTF-VALIDATE rig prefabs: all checks pass.");
            else Debug.LogError("FTF-VALIDATE rig prefabs: " + fails.Count + " failure(s):\n" + string.Join("\n", fails));
        }

        public static void ValidateBatch()
        {
            int code = 1;
            try
            {
                bool all = true;
                foreach (var r in RunChecks())
                {
                    Debug.Log("FTF-CHECK " + r.Name + ": " + (r.Pass ? "PASS " : "FAIL ") + r.Actual);
                    all &= r.Pass;
                }
                Debug.Log("FTF-RESULT " + (all ? "PASS" : "FAIL"));
                code = all ? 0 : 1;
            }
            catch (Exception e) { Debug.LogError("FTF-CHECK exception: " + e); }
            EditorApplication.Exit(code);
        }

        public static List<string> Validate()
        {
            var fails = new List<string>();
            foreach (var r in RunChecks()) if (!r.Pass) fails.Add(r.Name + ": " + r.Actual);
            return fails;
        }

        static List<FtfProjectSetup.CheckResult> RunChecks()
        {
            var list = new List<FtfProjectSetup.CheckResult>();
            void Add(string name, bool pass, object actual)
            {
                list.Add(new FtfProjectSetup.CheckResult { Name = name, Pass = pass, Actual = Convert.ToString(actual, CultureInfo.InvariantCulture) });
            }
            bool Near(float a, float b) { return Mathf.Abs(a - b) < 1e-4f; }

            var camPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(FtfLookAssetBuilder.CameraPrefabPath);
            foreach (var spec in Specs)
            {
                string n = "Rig." + spec.Name + ".";
                var go = AssetDatabase.LoadAssetAtPath<GameObject>(RigPath(spec.Name));
                Add(n + "prefab exists", go != null, go != null);
                if (go == null) continue;
                Add(n + "variant of FtfLookCamera.prefab",
                    PrefabUtility.GetPrefabAssetType(go) == PrefabAssetType.Variant && PrefabUtility.GetCorrespondingObjectFromSource(go) == camPrefab,
                    PrefabUtility.GetPrefabAssetType(go));
                Add(n + "tag=MainCamera", go.CompareTag("MainCamera"), go.tag);

                var order = new List<string>(); foreach (var c in go.GetComponents<Component>()) order.Add(c == null ? "missing" : c.GetType().Name);
                string want = "Transform|Camera|PostProcessLayer|FtfRecipeLook|FtfLookCamera|FtfViewpointRig" + (spec.Walking ? "|FtfHeadBob|FtfFovKick" : "");
                Add(n + "componentOrder", string.Join("|", order) == want, string.Join("|", order));

                var cam = go.GetComponent<Camera>();
                var rig = go.GetComponent<FtfViewpointRig>();
                if (rig == null) continue;
                Add(n + "fov=" + spec.Fov.ToString(CultureInfo.InvariantCulture), Near(rig.fieldOfView, spec.Fov) && Near(cam.fieldOfView, spec.Fov), rig.fieldOfView + "/" + cam.fieldOfView);
                Add(n + "zoomFov=" + spec.Zoom.ToString(CultureInfo.InvariantCulture) + (spec.Zoom == 0f ? " (none)" : ""), Near(rig.zoomFieldOfView, spec.Zoom), rig.zoomFieldOfView);
                Add(n + "lookEnabled=" + spec.Look, rig.lookEnabled == spec.Look, rig.lookEnabled);
                if (spec.Look) Add(n + "cone yaw/pitch=" + spec.Yaw + "/" + spec.Pitch, Near(rig.yawLimit, spec.Yaw) && Near(rig.pitchLimit, spec.Pitch), rig.yawLimit + "/" + rig.pitchLimit);
                Add(n + "look sensitivity=0.1333 deg/count", Near(rig.degreesPerCount, FtfLookMath.DegreesPerCount), rig.degreesPerCount);
                Add(n + "rigName", rig.rigName == spec.Name, rig.rigName);
                Add(n + "preset=" + spec.Lit, rig.preset != null && rig.preset.sourceState == spec.Lit, rig.preset == null ? "null" : rig.preset.sourceState.ToString());
                Add(n + "darkPreset=" + (spec.HasDark ? spec.Dark.ToString() : "none"),
                    spec.HasDark ? rig.darkPreset != null && rig.darkPreset.sourceState == spec.Dark : rig.darkPreset == null,
                    rig.darkPreset == null ? "null" : rig.darkPreset.sourceState.ToString());
                var fc = go.GetComponent<FtfLookCamera>();
                Add(n + "FtfLookCamera.startPreset=preset", fc != null && fc.startPreset == rig.preset, fc != null && fc.startPreset == rig.preset);
                var look = go.GetComponent<FtfRecipeLook>();
                Add(n + "FtfRecipeLook.state=" + spec.Lit, look != null && look.state == spec.Lit, look == null ? "null" : look.state.ToString());
                if (spec.Lit == S.Menu) Add(n + "preset.usesPostProcessing=false", rig.preset != null && !rig.preset.settings.usesPostProcessing, rig.preset != null && rig.preset.settings.usesPostProcessing);

                var bob = go.GetComponent<FtfHeadBob>();
                var kick = go.GetComponent<FtfFovKick>();
                Add(n + "headBob only on walking", (bob != null) == spec.Walking && (kick != null) == spec.Walking, (bob != null) + "/" + (kick != null));
                if (spec.Walking && bob != null && kick != null)
                {
                    Add(n + "bob vertical 3.6 cm", Near(bob.verticalAmplitude, 0.036f), bob.verticalAmplitude);
                    Add(n + "bob lateral 5 cm / night 3 cm", Near(bob.lateralAmplitude, 0.05f) && Near(bob.nightLateralAmplitude, 0.03f), bob.lateralAmplitude + "/" + bob.nightLateralAmplitude);
                    Add(n + "bob roll 0.25 deg", Near(bob.rollAmplitudeDeg, 0.25f), bob.rollAmplitudeDeg);
                    Add(n + "bob stepMode=FixedStep50Hz", bob.stepMode == FtfStepMode.FixedStep50Hz && kick.stepMode == FtfStepMode.FixedStep50Hz, bob.stepMode + "/" + kick.stepMode);
                    Add(n + "kick +5 in 0.75 s from 60", Near(kick.sprintBonus, 5f) && Near(kick.easeSeconds, 0.75f) && Near(kick.baseFov, 60f), kick.baseFov + "/" + kick.sprintBonus + "/" + kick.easeSeconds);
                }
            }
            return list;
        }
    }
}
