// FtfLookAssetBuilder.cs  -  generates and validates the reusable look assets of the FtfLook package:
//   Presets/FtfLook_<State>.asset   8 preset assets from FtfLookPreset.CreateBuiltIn (§4.2, §10.5)
//   Presets/FtfLook_PostProfile.asset  PPv2 profile with exactly AO + Bloom (§4.1 rows 1-2, §10.5 step 4)
//   Prefabs/FtfPostVolume.prefab    global volume on layer 13 "pps" (§10.5 steps 1, 3)
//   Prefabs/FtfLookCamera.prefab    HDR camera + PostProcessLayer + FtfRecipeLook + FtfLookCamera (§10.2 steps 4-5, §10.5)
// Idempotent: existing assets keep their GUID and are overwritten in place.
//   Menu  : Tools/FtfLook/Build Look Assets   Tools/FtfLook/Validate Look Assets
//   Batch : -executeMethod FtfLook.EditorTools.FtfLookAssetBuilder.BuildBatch / ValidateBatch
// Rule 8: this file and everything it creates must not reference Assets/LookLab.
using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering.PostProcessing;

namespace FtfLook.EditorTools
{
    public static class FtfLookAssetBuilder
    {
        public const string Root = "Assets/FtfLook";   // fixed on purpose: keep the package folder at Assets/FtfLook (README)
        public const string PresetDir = Root + "/Presets";
        public const string PrefabDir = Root + "/Prefabs";
        public const string ProfilePath = PresetDir + "/FtfLook_PostProfile.asset";
        public const string VolumePrefabPath = PrefabDir + "/FtfPostVolume.prefab";
        public const string CameraPrefabPath = PrefabDir + "/FtfLookCamera.prefab";
        public const string LookShaderName = "Hidden/FtfRecipe/Look";
        public const string ExtrasShaderName = "Hidden/FtfRecipe/Extras";
        const string ResourcesPath = "Packages/com.unity.postprocessing/PostProcessing/PostProcessResources.asset";

        // §4.1 rows 1-2 / §10.5 step 4
        public const float AoIntensity = 0.47f, AoRadius = 0.25f;
        public const float BloomIntensity = 3.26f, BloomThreshold = 1.0f, BloomSoftKnee = 0.5f, BloomDiffusion = 7f;

        public static string PresetPath(FtfRecipeLook.CameraState s) { return PresetDir + "/FtfLook_" + s + ".asset"; }

        // ------------------------------------------------------------------ build

        [MenuItem("Tools/FtfLook/Build Look Assets")]
        public static void Build()
        {
            EnsureFolder(PresetDir); EnsureFolder(PrefabDir);
            foreach (var s in FtfLookPreset.BuiltInStates) BuildPreset(s);
            BuildProfile();
            AssetDatabase.SaveAssets(); AssetDatabase.Refresh();
            BuildVolumePrefab();
            BuildCameraPrefab();
            AssetDatabase.SaveAssets(); AssetDatabase.Refresh();
            Debug.Log("FTF-BUILD look assets written under " + Root);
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
            string parent = Path.GetDirectoryName(path).Replace('\\', '/');
            EnsureFolder(parent);
            AssetDatabase.CreateFolder(parent, Path.GetFileName(path));
        }

        static void BuildPreset(FtfRecipeLook.CameraState state)
        {
            string path = PresetPath(state);
            var fresh = FtfLookPreset.CreateBuiltIn(state);
            var existing = AssetDatabase.LoadAssetAtPath<FtfLookPreset>(path);
            if (existing == null) { AssetDatabase.CreateAsset(fresh, path); Debug.Log("FTF-BUILD preset created " + path); }
            else
            {
                existing.sourceState = state; existing.settings = fresh.settings;
                EditorUtility.SetDirty(existing); UnityEngine.Object.DestroyImmediate(fresh);
                Debug.Log("FTF-BUILD preset updated " + path);
            }
        }

        static void BuildProfile()
        {
            var profile = AssetDatabase.LoadAssetAtPath<PostProcessProfile>(ProfilePath);
            if (profile == null)
            {
                profile = ScriptableObject.CreateInstance<PostProcessProfile>();
                profile.name = "FtfLook_PostProfile";
                AssetDatabase.CreateAsset(profile, ProfilePath);
            }
            else
            {
                foreach (var o in AssetDatabase.LoadAllAssetsAtPath(ProfilePath))
                    if (o != null && o != profile) UnityEngine.Object.DestroyImmediate(o, true);
                profile.settings.Clear();
            }

            var ao = profile.AddSettings<AmbientOcclusion>();
            ao.mode.Override(AmbientOcclusionMode.ScalableAmbientObscurance);
            ao.intensity.Override(AoIntensity);
            ao.radius.Override(AoRadius);
            ao.quality.Override(AmbientOcclusionQuality.Medium);
            AssetDatabase.AddObjectToAsset(ao, profile);

            var bl = profile.AddSettings<Bloom>();
            bl.intensity.Override(BloomIntensity);
            bl.threshold.Override(BloomThreshold);
            bl.softKnee.Override(BloomSoftKnee);
            bl.diffusion.Override(BloomDiffusion);
            AssetDatabase.AddObjectToAsset(bl, profile);

            EditorUtility.SetDirty(profile); EditorUtility.SetDirty(ao); EditorUtility.SetDirty(bl);
            AssetDatabase.SaveAssetIfDirty(profile);
            Debug.Log("FTF-BUILD profile written " + ProfilePath);
        }

        static void BuildVolumePrefab()
        {
            var go = new GameObject("FtfPostVolume");
            go.layer = FtfProjectSetup.PostProcessLayerIndex;              // §10.5 step 1
            var vol = go.AddComponent<PostProcessVolume>();
            vol.isGlobal = true;                                           // §10.5 step 3
            vol.sharedProfile = AssetDatabase.LoadAssetAtPath<PostProcessProfile>(ProfilePath);
            vol.weight = 1f; vol.priority = 0f;
            PrefabUtility.SaveAsPrefabAsset(go, VolumePrefabPath);
            UnityEngine.Object.DestroyImmediate(go);
            Debug.Log("FTF-BUILD prefab written " + VolumePrefabPath);
        }

        static void BuildCameraPrefab()
        {
            var go = new GameObject("FtfLookCamera");
            go.tag = "MainCamera";
            var cam = go.AddComponent<Camera>();                           // §10.2 steps 4-5
            cam.clearFlags = CameraClearFlags.Skybox;
            cam.nearClipPlane = 0.1f; cam.farClipPlane = 1000f; cam.fieldOfView = 60f;
            cam.allowHDR = true; cam.allowMSAA = true;
            cam.renderingPath = RenderingPath.UsePlayerSettings;

            // §10.5: PPv2 layer first, then the image effect (inspector order = run order of OnRenderImage).
            var layer = go.AddComponent<PostProcessLayer>();
            var resources = AssetDatabase.LoadAssetAtPath<PostProcessResources>(ResourcesPath);
            if (resources == null) throw new InvalidOperationException("PostProcessResources not found at " + ResourcesPath);
            layer.Init(resources);                                         // required when created from script
            layer.volumeTrigger = go.transform;
            layer.volumeLayer = 1 << FtfProjectSetup.PostProcessLayerIndex;
            layer.antialiasingMode = PostProcessLayer.Antialiasing.None;
            layer.stopNaNPropagation = true;
            layer.finalBlitToCameraTarget = false;                         // §10.5 step 2

            var look = go.AddComponent<FtfRecipeLook>();
            var lookSo = new SerializedObject(look);
            lookSo.FindProperty("shader").objectReferenceValue = Shader.Find(LookShaderName);
            lookSo.FindProperty("extrasShader").objectReferenceValue = Shader.Find(ExtrasShaderName);
            lookSo.FindProperty("state").enumValueIndex = (int)FtfRecipeLook.CameraState.WalkingLit;
            lookSo.ApplyModifiedPropertiesWithoutUndo();
            look.ApplyState(FtfRecipeLook.CameraState.WalkingLit);

            var fc = go.AddComponent<FtfLookCamera>();
            var fcSo = new SerializedObject(fc);
            fcSo.FindProperty("look").objectReferenceValue = look;
            fcSo.FindProperty("postLayer").objectReferenceValue = layer;
            fcSo.FindProperty("startPreset").objectReferenceValue = AssetDatabase.LoadAssetAtPath<FtfLookPreset>(PresetPath(FtfRecipeLook.CameraState.WalkingLit));
            fcSo.ApplyModifiedPropertiesWithoutUndo();

            PrefabUtility.SaveAsPrefabAsset(go, CameraPrefabPath);
            UnityEngine.Object.DestroyImmediate(go);
            Debug.Log("FTF-BUILD prefab written " + CameraPrefabPath);
        }

        // ------------------------------------------------------------------ validate

        [MenuItem("Tools/FtfLook/Validate Look Assets")]
        public static void ValidateMenu()
        {
            var fails = Validate();
            if (fails.Count == 0) Debug.Log("FTF-VALIDATE look assets: all checks pass.");
            else Debug.LogError("FTF-VALIDATE look assets: " + fails.Count + " failure(s):\n" + string.Join("\n", fails));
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
                list.Add(new FtfProjectSetup.CheckResult { Name = name, Pass = pass, Actual = Convert.ToString(actual, System.Globalization.CultureInfo.InvariantCulture) });
            }
            bool Near(float a, float b) { return Mathf.Abs(a - b) < 1e-5f; }
            bool folderOk = AssetDatabase.IsValidFolder(Root);
            Add("Package folder=" + Root, folderOk, folderOk ? "ok" : "FtfLook must stay at '" + Root + "' (builders and validators use this path)");

            // 8 presets equal the built-in table
            foreach (var s in FtfLookPreset.BuiltInStates)
            {
                var p = AssetDatabase.LoadAssetAtPath<FtfLookPreset>(PresetPath(s));
                bool ok = p != null && p.sourceState == s &&
                          JsonUtility.ToJson(p.settings) == JsonUtility.ToJson(FtfLookPreset.BuiltInSettings(s));
                Add("Preset." + s + "=BuiltInSettings", ok, p == null ? "missing" : (ok ? "equal" : "differs"));
            }

            // profile: exactly AO + Bloom with §10.5 values
            var prof = AssetDatabase.LoadAssetAtPath<PostProcessProfile>(ProfilePath);
            Add("Profile.exists", prof != null, prof != null);
            if (prof != null)
            {
                var names = new List<string>(); foreach (var e in prof.settings) names.Add(e == null ? "null" : e.GetType().Name);
                Add("Profile.effects=AmbientOcclusion+Bloom only", prof.settings.Count == 2 && prof.HasSettings<AmbientOcclusion>() && prof.HasSettings<Bloom>(), string.Join("|", names));
                AmbientOcclusion ao; Bloom bl;
                if (prof.TryGetSettings(out ao))
                {
                    Add("AO.enabled", ao.enabled.value, ao.enabled.value);
                    Add("AO.mode=ScalableAmbientObscurance (override on)", ao.mode.overrideState && ao.mode.value == AmbientOcclusionMode.ScalableAmbientObscurance, ao.mode.value + "/" + ao.mode.overrideState);
                    Add("AO.intensity=0.47 (override on)", ao.intensity.overrideState && Near(ao.intensity.value, AoIntensity), ao.intensity.value + "/" + ao.intensity.overrideState);
                    Add("AO.radius=0.25 (override on)", ao.radius.overrideState && Near(ao.radius.value, AoRadius), ao.radius.value + "/" + ao.radius.overrideState);
                    Add("AO.quality=Medium (override on)", ao.quality.overrideState && ao.quality.value == AmbientOcclusionQuality.Medium, ao.quality.value + "/" + ao.quality.overrideState);
                }
                if (prof.TryGetSettings(out bl))
                {
                    Add("Bloom.enabled", bl.enabled.value, bl.enabled.value);
                    Add("Bloom.intensity=3.26 (override on)", bl.intensity.overrideState && Near(bl.intensity.value, BloomIntensity), bl.intensity.value + "/" + bl.intensity.overrideState);
                    Add("Bloom.threshold=1.0 (override on)", bl.threshold.overrideState && Near(bl.threshold.value, BloomThreshold), bl.threshold.value + "/" + bl.threshold.overrideState);
                    Add("Bloom.softKnee=0.5 (override on)", bl.softKnee.overrideState && Near(bl.softKnee.value, BloomSoftKnee), bl.softKnee.value + "/" + bl.softKnee.overrideState);
                    Add("Bloom.diffusion=7 (override on)", bl.diffusion.overrideState && Near(bl.diffusion.value, BloomDiffusion), bl.diffusion.value + "/" + bl.diffusion.overrideState);
                    Add("Bloom.dirtTexture=none", bl.dirtTexture.value == null, bl.dirtTexture.value == null ? "none" : bl.dirtTexture.value.name);
                }
            }

            // volume prefab
            var vgo = AssetDatabase.LoadAssetAtPath<GameObject>(VolumePrefabPath);
            Add("VolumePrefab.exists", vgo != null, vgo != null);
            if (vgo != null)
            {
                var v = vgo.GetComponent<PostProcessVolume>();
                Add("VolumePrefab.layer=13(pps)", vgo.layer == FtfProjectSetup.PostProcessLayerIndex, vgo.layer + "/" + LayerMask.LayerToName(vgo.layer));
                Add("VolumePrefab.isGlobal", v != null && v.isGlobal, v != null && v.isGlobal);
                Add("VolumePrefab.profile=FtfLook_PostProfile", v != null && v.sharedProfile == prof && prof != null, v == null || v.sharedProfile == null ? "null" : v.sharedProfile.name);
            }

            // camera prefab
            var cgo = AssetDatabase.LoadAssetAtPath<GameObject>(CameraPrefabPath);
            Add("CameraPrefab.exists", cgo != null, cgo != null);
            if (cgo != null)
            {
                var comps = cgo.GetComponents<Component>();
                var order = new List<string>(); foreach (var c in comps) order.Add(c == null ? "missing" : c.GetType().Name);
                string want = "Transform|Camera|PostProcessLayer|FtfRecipeLook|FtfLookCamera";
                Add("CameraPrefab.componentOrder", string.Join("|", order) == want, string.Join("|", order));
                Add("CameraPrefab.tag=MainCamera", cgo.CompareTag("MainCamera"), cgo.tag);
                var cam = cgo.GetComponent<Camera>();
                Add("CameraPrefab.camera=HDR,MSAA,Skybox,0.1,1000,FOV60,UseGraphicsSettings",
                    cam.allowHDR && cam.allowMSAA && cam.clearFlags == CameraClearFlags.Skybox && Near(cam.nearClipPlane, 0.1f) &&
                    Near(cam.farClipPlane, 1000f) && Near(cam.fieldOfView, 60f) && cam.renderingPath == RenderingPath.UsePlayerSettings,
                    cam.allowHDR + "/" + cam.allowMSAA + "/" + cam.clearFlags + "/" + cam.nearClipPlane + "/" + cam.farClipPlane + "/" + cam.fieldOfView + "/" + cam.renderingPath);
                var pl = cgo.GetComponent<PostProcessLayer>();
                if (pl != null)
                {
                    Add("PostLayer.finalBlitToCameraTarget=false", !pl.finalBlitToCameraTarget, pl.finalBlitToCameraTarget);
                    Add("PostLayer.layer=pps only", pl.volumeLayer.value == 1 << FtfProjectSetup.PostProcessLayerIndex, pl.volumeLayer.value);
                    Add("PostLayer.antialiasing=None", pl.antialiasingMode == PostProcessLayer.Antialiasing.None, pl.antialiasingMode);
                    Add("PostLayer.stopNaN=true", pl.stopNaNPropagation, pl.stopNaNPropagation);
                    Add("PostLayer.trigger=camera transform", pl.volumeTrigger == cgo.transform, pl.volumeTrigger == null ? "null" : pl.volumeTrigger.name);
                    var res = new SerializedObject(pl).FindProperty("m_Resources");
                    Add("PostLayer.resources assigned", res != null && res.objectReferenceValue != null, res == null || res.objectReferenceValue == null ? "null" : res.objectReferenceValue.name);
                }
                var look = cgo.GetComponent<FtfRecipeLook>();
                if (look != null)
                {
                    var so = new SerializedObject(look);
                    var s1 = so.FindProperty("shader").objectReferenceValue as Shader;
                    var s2 = so.FindProperty("extrasShader").objectReferenceValue as Shader;
                    Add("Look.shader=" + LookShaderName, s1 != null && s1.name == LookShaderName, s1 == null ? "null" : s1.name);
                    Add("Look.extrasShader=" + ExtrasShaderName, s2 != null && s2.name == ExtrasShaderName, s2 == null ? "null" : s2.name);
                    Add("Look.state=WalkingLit", look.state == FtfRecipeLook.CameraState.WalkingLit, look.state);
                }
                var fc = cgo.GetComponent<FtfLookCamera>();
                if (fc != null)
                {
                    var so = new SerializedObject(fc);
                    Add("LookCamera.look/postLayer/startPreset assigned",
                        so.FindProperty("look").objectReferenceValue == look && so.FindProperty("postLayer").objectReferenceValue == pl &&
                        so.FindProperty("startPreset").objectReferenceValue == AssetDatabase.LoadAssetAtPath<FtfLookPreset>(PresetPath(FtfRecipeLook.CameraState.WalkingLit)),
                        "ok");
                }
            }
            return list;
        }
    }
}
