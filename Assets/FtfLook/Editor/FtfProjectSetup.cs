// Project setup and validation for the Look Lab (report section 10.2, "Project setup").
// Apply()          : writes every setting this project needs, silently (batch use). The menu item
//                    Tools/FtfLook/Apply Project Settings (10.2) asks for confirmation first (ApplyMenu).
//                    It does NOT set company or product name: those belong to the host project.
// Validate()       : returns the list of failed checks (empty = all good).
// ApplyBatch()     : -executeMethod FtfLook.EditorTools.FtfProjectSetup.ApplyBatch  (apply + validate + exit code)
// ValidateBatch()  : -executeMethod FtfLook.EditorTools.FtfProjectSetup.ValidateBatch (log FTF-CHECK lines + exit code)
//
// Report references use "sec10.2 step N" = report section 10.2, table row N.
// This file deliberately has no dependency on FtfLook runtime types or on the Post Processing assembly.
using System;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Rendering;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using PackageInfo = UnityEditor.PackageManager.PackageInfo;

namespace FtfLook.EditorTools
{
    public static class FtfProjectSetup
    {
        public const string QualityLevelName = "FtfLook";
        public const int PostProcessLayerIndex = 13;          // sec10.5 step 1
        public const string PostProcessLayerName = "pps";     // sec10.5 step 1
        public const string PostProcessingPackage = "com.unity.postprocessing";
        public const string PostProcessingVersion = "3.5.4";  // CLAUDE.md hard rule 3

        const string QualityAssetPath = "ProjectSettings/QualitySettings.asset";
        const string TagManagerPath = "ProjectSettings/TagManager.asset";

        // ------------------------------------------------------------------ Apply

        /// <summary>What Apply() overwrites, one line each, with the report step that requires it.</summary>
        public static readonly string[] OverwrittenSettings =
        {
            "Colour space -> Gamma (§10.2 step 3)",
            "Graphics > Default render pipeline and every quality level's pipeline -> none / Built-in (§10.2 step 2)",
            "Graphics tiers 1-3 (Standalone): rendering path -> Forward, HDR -> on (§10.2 steps 4-5)",
            "Quality: ALL quality levels are deleted except one, renamed '" + QualityLevelName + "'; it becomes the default of every platform (§10.2 step 6)",
            "Quality level values: pixel lights 4, anisotropic forced on, 2x MSAA, soft particles, realtime reflection probes, hard+soft shadows, High resolution, Stable Fit, distance 150, 4 cascades, Distance Shadowmask, V-Sync off, LOD bias 1, full-resolution textures (§10.2 step 6)",
            "Layer 13 -> renamed '" + PostProcessLayerName + "' (whatever name it has now is replaced) (§10.5 step 1)",
            "Windows player: Direct3D 11 only, automatic graphics API off (§2 table, §10.2 step 9)",
            "Standalone scripting backend -> Mono (§2 table)",
            "Player: fullscreen window, native resolution by default, resizable window (§10.2 step 9)",
        };

        [MenuItem("Tools/FtfLook/Apply Project Settings (§10.2)")]
        public static void ApplyMenu()
        {
            string msg = "This overwrites the following project settings of THIS project:\n\n- " + string.Join("\n- ", OverwrittenSettings) +
                         "\n\nCompany and product name are not touched. Run 'Validate Project Settings' first to see what differs. Continue?";
            if (!Application.isBatchMode && !EditorUtility.DisplayDialog("FtfLook: apply project settings (§10.2)", msg, "Overwrite", "Cancel"))
                return;
            Apply();
        }

        /// <summary>Writes every §10.2 setting without asking (batch entry points and the demo's setup call this).</summary>
        public static void Apply()
        {
            // sec10.2 step 3: Color Space Gamma.
            PlayerSettings.colorSpace = ColorSpace.Gamma;

            // sec10.2 step 2: no Scriptable Render Pipeline asset (Built-in), in Graphics and in every quality level.
            GraphicsSettings.defaultRenderPipeline = null;

            // sec10.2 steps 4-5: all three graphics tiers (Standalone): Forward rendering path, HDR on.
            foreach (GraphicsTier tier in Tiers)
            {
                TierSettings ts = EditorGraphicsSettings.GetTierSettings(BuildTargetGroup.Standalone, tier);
                ts.renderingPath = RenderingPath.Forward;
                ts.hdr = true;
                EditorGraphicsSettings.SetTierSettings(BuildTargetGroup.Standalone, tier, ts);
            }

            ApplyQuality();   // sec10.2 step 6
            ApplyLayers();    // sec10.5 step 1
            ApplyPlayer();    // sec2 table + sec10.2 step 9

            AssetDatabase.SaveAssets();
            Debug.Log("FTF-APPLY project settings written (sec10.2).");
        }

        // sec10.2 step 6: ONE quality level named "FtfLook", default for every platform. Written through
        // SerializedObject so that the level list can be replaced and every field is set explicitly,
        // independent of the current level (the report: "from Unity 2019.3 the stock levels have other names
        // and defaults, so set these explicitly").
        static void ApplyQuality()
        {
            UnityEngine.Object[] objs = AssetDatabase.LoadAllAssetsAtPath(QualityAssetPath);
            if (objs == null || objs.Length == 0)
                throw new InvalidOperationException("Cannot load " + QualityAssetPath);
            var so = new SerializedObject(objs[0]);

            SerializedProperty levels = so.FindProperty("m_QualitySettings");
            // Keep element 0 (a valid template element) and delete the rest.
            while (levels.arraySize > 1)
                levels.DeleteArrayElementAtIndex(levels.arraySize - 1);
            SerializedProperty q = levels.GetArrayElementAtIndex(0);

            q.FindPropertyRelative("name").stringValue = QualityLevelName;
            q.FindPropertyRelative("pixelLightCount").intValue = 4;                                   // Pixel Light Count 4
            q.FindPropertyRelative("anisotropicTextures").intValue = (int)AnisotropicFiltering.ForceEnable; // Forced On
            q.FindPropertyRelative("antiAliasing").intValue = 2;                                      // 2x MSAA
            q.FindPropertyRelative("softParticles").boolValue = true;                                 // Soft Particles
            q.FindPropertyRelative("realtimeReflectionProbes").boolValue = true;                      // Realtime Reflection Probes
            q.FindPropertyRelative("shadows").intValue = (int)ShadowQuality.All;                      // Hard and Soft Shadows
            q.FindPropertyRelative("shadowResolution").intValue = (int)ShadowResolution.High;         // Shadow Resolution High
            q.FindPropertyRelative("shadowProjection").intValue = (int)ShadowProjection.StableFit;    // Stable Fit
            q.FindPropertyRelative("shadowDistance").floatValue = 150f;                               // Shadow Distance 150
            q.FindPropertyRelative("shadowCascades").intValue = 4;                                    // Four cascades
            q.FindPropertyRelative("shadowmaskMode").intValue = (int)ShadowmaskMode.DistanceShadowmask;
            q.FindPropertyRelative("vSyncCount").intValue = 0;                                        // Don't Sync
            q.FindPropertyRelative("lodBias").floatValue = 1f;                                         // LOD distances as authored (the template level had 0.3: FR-82)
            // full-resolution textures: the field is "globalTextureMipmapLimit" in Unity 2022.2+ ("textureQuality" before)
            SerializedProperty tq = q.FindPropertyRelative("globalTextureMipmapLimit") ?? q.FindPropertyRelative("textureQuality");
            if (tq != null) tq.intValue = 0;
            SerializedProperty rp = q.FindPropertyRelative("customRenderPipeline");                   // sec10.2 step 2 (per level)
            if (rp != null) rp.objectReferenceValue = null;

            // Default level for every platform = level 0 (the only level).
            so.FindProperty("m_CurrentQuality").intValue = 0;
            SerializedProperty perPlatform = so.FindProperty("m_PerPlatformDefaultQuality");
            if (perPlatform != null)
            {
                for (int i = 0; i < perPlatform.arraySize; i++)
                {
                    SerializedProperty e = perPlatform.GetArrayElementAtIndex(i);
                    SerializedProperty second = e.FindPropertyRelative("second");
                    if (second != null) second.intValue = 0;
                }
            }
            so.ApplyModifiedPropertiesWithoutUndo();
            AssetDatabase.SaveAssets();
        }

        // sec10.5 step 1: user layer 13 "pps" for Post Process Volumes.
        static void ApplyLayers()
        {
            UnityEngine.Object[] objs = AssetDatabase.LoadAllAssetsAtPath(TagManagerPath);
            if (objs == null || objs.Length == 0)
                throw new InvalidOperationException("Cannot load " + TagManagerPath);
            var so = new SerializedObject(objs[0]);
            SerializedProperty layers = so.FindProperty("layers");
            SerializedProperty layer = layers.GetArrayElementAtIndex(PostProcessLayerIndex);
            if (!string.IsNullOrEmpty(layer.stringValue) && layer.stringValue != PostProcessLayerName)
                Debug.LogWarning("FTF-APPLY layer " + PostProcessLayerIndex + " was '" + layer.stringValue + "', renamed to '" + PostProcessLayerName + "'.");
            layer.stringValue = PostProcessLayerName;
            so.ApplyModifiedPropertiesWithoutUndo();
        }

        static void ApplyPlayer()
        {
            // sec2 table: Direct3D 11 only (the original's graphics API); auto API off. Linux editor stays automatic.
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.StandaloneWindows64, false);
            PlayerSettings.SetGraphicsAPIs(BuildTarget.StandaloneWindows64, new[] { GraphicsDeviceType.Direct3D11 });

            // sec2 table: Mono scripting backend (Standalone).
            PlayerSettings.SetScriptingBackend(NamedBuildTarget.Standalone, ScriptingImplementation.Mono2x);

            // sec10.2 step 9: no launcher dialog exists any more; start at native resolution, windowed fullscreen, resizable.
            PlayerSettings.fullScreenMode = FullScreenMode.FullScreenWindow;
            PlayerSettings.defaultIsNativeResolution = true;
            PlayerSettings.resizableWindow = true;
        }

        // sec10.2 step 7: fog off. Fog is a per-scene Lighting setting, so this acts on one scene.
        public static void ApplySceneDefaults(Scene scene)
        {
            if (!scene.IsValid() || !scene.isLoaded) return;
            Scene previous = SceneManager.GetActiveScene();
            SceneManager.SetActiveScene(scene);   // RenderSettings always belongs to the active scene
            RenderSettings.fog = false;
            EditorSceneManager.MarkSceneDirty(scene);
            if (previous.IsValid() && previous.isLoaded) SceneManager.SetActiveScene(previous);
        }

        [MenuItem("Tools/FtfLook/Apply Scene Defaults (fog off, §10.2 step 7)")]
        public static void ApplySceneDefaultsToOpenScenes()
        {
            for (int i = 0; i < SceneManager.sceneCount; i++)
                ApplySceneDefaults(SceneManager.GetSceneAt(i));
        }

        public static void ApplyBatch()
        {
            int code = 1;
            try
            {
                Apply();
                code = RunAndLogChecks() ? 0 : 1;
            }
            catch (Exception e)
            {
                Debug.LogError("FTF-APPLY exception: " + e);
            }
            EditorApplication.Exit(code);
        }

        // ------------------------------------------------------------------ Validate

        public struct CheckResult
        {
            public string Name;
            public bool Pass;
            public string Actual;
        }

        static readonly GraphicsTier[] Tiers = { GraphicsTier.Tier1, GraphicsTier.Tier2, GraphicsTier.Tier3 };

        [MenuItem("Tools/FtfLook/Validate Project Settings (§10.2)")]
        public static void ValidateMenu()
        {
            List<string> fails = Validate();
            if (fails.Count == 0) Debug.Log("FTF-VALIDATE all checks pass.");
            else Debug.LogError("FTF-VALIDATE " + fails.Count + " failure(s):\n" + string.Join("\n", fails));
        }

        /// <summary>Returns one line per failed check; an empty list means everything matches the report.</summary>
        public static List<string> Validate()
        {
            var fails = new List<string>();
            foreach (CheckResult r in RunChecks())
                if (!r.Pass) fails.Add(r.Name + ": " + r.Actual);
            return fails;
        }

        public static void ValidateBatch()
        {
            int code = 1;
            try { code = RunAndLogChecks() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("FTF-CHECK exception: " + e); }
            EditorApplication.Exit(code);
        }

        static bool RunAndLogChecks()
        {
            bool all = true;
            foreach (CheckResult r in RunChecks())
            {
                Debug.Log("FTF-CHECK " + r.Name + ": " + (r.Pass ? "PASS " : "FAIL ") + r.Actual);
                all &= r.Pass;
            }
            Debug.Log("FTF-RESULT " + (all ? "PASS" : "FAIL"));
            return all;
        }

        static List<CheckResult> RunChecks()
        {
            var list = new List<CheckResult>();
            void Add(string name, bool pass, object actual)
            {
                list.Add(new CheckResult { Name = name, Pass = pass, Actual = Convert.ToString(actual, System.Globalization.CultureInfo.InvariantCulture) });
            }

            // sec10.2 step 3
            Add("ColorSpace=Gamma", PlayerSettings.colorSpace == ColorSpace.Gamma, PlayerSettings.colorSpace);

            // sec10.2 step 2
            Add("GraphicsSettings.defaultRenderPipeline=null", GraphicsSettings.defaultRenderPipeline == null,
                GraphicsSettings.defaultRenderPipeline == null ? "null" : GraphicsSettings.defaultRenderPipeline.name);
            Add("GraphicsSettings.currentRenderPipeline=null", GraphicsSettings.currentRenderPipeline == null,
                GraphicsSettings.currentRenderPipeline == null ? "null" : GraphicsSettings.currentRenderPipeline.name);

            // sec10.2 steps 4-5
            foreach (GraphicsTier tier in Tiers)
            {
                TierSettings ts = EditorGraphicsSettings.GetTierSettings(BuildTargetGroup.Standalone, tier);
                Add("Tier." + tier + ".renderingPath=Forward", ts.renderingPath == RenderingPath.Forward, ts.renderingPath);
                Add("Tier." + tier + ".hdr=true", ts.hdr, ts.hdr);
            }

            // sec10.2 step 6: one quality level "FtfLook", used by every platform, with explicit values.
            string[] names = QualitySettings.names;
            Add("Quality.levelCount=1", names.Length == 1, names.Length);
            Add("Quality.name=" + QualityLevelName, names.Length >= 1 && names[0] == QualityLevelName, string.Join("|", names));
            Add("Quality.currentLevel=0", QualitySettings.GetQualityLevel() == 0, QualitySettings.GetQualityLevel());
            CheckPerPlatformDefaults(Add);
            Add("Quality.pixelLightCount=4", QualitySettings.pixelLightCount == 4, QualitySettings.pixelLightCount);
            Add("Quality.anisotropicFiltering=ForceEnable", QualitySettings.anisotropicFiltering == AnisotropicFiltering.ForceEnable, QualitySettings.anisotropicFiltering);
            Add("Quality.antiAliasing=2", QualitySettings.antiAliasing == 2, QualitySettings.antiAliasing);
            Add("Quality.softParticles=true", QualitySettings.softParticles, QualitySettings.softParticles);
            Add("Quality.realtimeReflectionProbes=true", QualitySettings.realtimeReflectionProbes, QualitySettings.realtimeReflectionProbes);
            Add("Quality.shadows=All(HardAndSoft)", QualitySettings.shadows == ShadowQuality.All, QualitySettings.shadows);
            Add("Quality.shadowResolution=High", QualitySettings.shadowResolution == ShadowResolution.High, QualitySettings.shadowResolution);
            Add("Quality.shadowProjection=StableFit", QualitySettings.shadowProjection == ShadowProjection.StableFit, QualitySettings.shadowProjection);
            Add("Quality.shadowDistance=150", Mathf.Approximately(QualitySettings.shadowDistance, 150f), QualitySettings.shadowDistance);
            Add("Quality.shadowCascades=4", QualitySettings.shadowCascades == 4, QualitySettings.shadowCascades);
            Add("Quality.shadowmaskMode=DistanceShadowmask", QualitySettings.shadowmaskMode == ShadowmaskMode.DistanceShadowmask, QualitySettings.shadowmaskMode);
            Add("Quality.vSyncCount=0", QualitySettings.vSyncCount == 0, QualitySettings.vSyncCount);
            Add("Quality.lodBias=1", Mathf.Approximately(QualitySettings.lodBias, 1f), QualitySettings.lodBias);
            Add("Quality.globalTextureMipmapLimit=0(full res)", QualitySettings.globalTextureMipmapLimit == 0, QualitySettings.globalTextureMipmapLimit);
            // sec10.2 step 2, per quality level
            int cur = QualitySettings.GetQualityLevel();
            for (int i = 0; i < names.Length; i++)
            {
                QualitySettings.SetQualityLevel(i, false);
                UnityEngine.Rendering.RenderPipelineAsset rp = QualitySettings.renderPipeline;
                Add("Quality[" + i + "].renderPipeline=null", rp == null, rp == null ? "null" : rp.name);
            }
            QualitySettings.SetQualityLevel(Mathf.Clamp(cur, 0, Mathf.Max(0, names.Length - 1)), false);

            // sec10.5 step 1
            string layerName = LayerMask.LayerToName(PostProcessLayerIndex);
            Add("Layer" + PostProcessLayerIndex + "=" + PostProcessLayerName, layerName == PostProcessLayerName, layerName);

            // sec2 table + sec10.2 step 9
            GraphicsDeviceType[] apis = PlayerSettings.GetGraphicsAPIs(BuildTarget.StandaloneWindows64);
            Add("Player.windowsGraphicsAPIs=Direct3D11 only", apis.Length == 1 && apis[0] == GraphicsDeviceType.Direct3D11, string.Join("|", apis));
            Add("Player.windowsAutoGraphicsAPI=false", !PlayerSettings.GetUseDefaultGraphicsAPIs(BuildTarget.StandaloneWindows64), PlayerSettings.GetUseDefaultGraphicsAPIs(BuildTarget.StandaloneWindows64));
            ScriptingImplementation backend = PlayerSettings.GetScriptingBackend(NamedBuildTarget.Standalone);
            Add("Player.scriptingBackend.Standalone=Mono2x", backend == ScriptingImplementation.Mono2x, backend);
            Add("Player.fullScreenMode=FullScreenWindow", PlayerSettings.fullScreenMode == FullScreenMode.FullScreenWindow, PlayerSettings.fullScreenMode);
            Add("Player.defaultIsNativeResolution=true", PlayerSettings.defaultIsNativeResolution, PlayerSettings.defaultIsNativeResolution);
            Add("Player.resizableWindow=true", PlayerSettings.resizableWindow, PlayerSettings.resizableWindow);

            // Packages: PPv2 3.5.4 present, no URP / HDRP / SRP core (CLAUDE.md rules 1 and 3).
            string ppsVersion = "missing";
            var srp = new List<string>();
            foreach (PackageInfo p in PackageInfo.GetAllRegisteredPackages())
            {
                if (p.name == PostProcessingPackage) ppsVersion = p.version;
                if (p.name.StartsWith("com.unity.render-pipelines.", StringComparison.Ordinal)) srp.Add(p.name);
            }
            Add("Package." + PostProcessingPackage + "=" + PostProcessingVersion, ppsVersion == PostProcessingVersion, ppsVersion);
            Add("Package.noURP/HDRP/SRP", srp.Count == 0, srp.Count == 0 ? "none" : string.Join("|", srp));

            // sec10.2 step 7: fog off in every open scene (RenderSettings belongs to the active scene).
            Scene active = SceneManager.GetActiveScene();
            for (int i = 0; i < SceneManager.sceneCount; i++)
            {
                Scene s = SceneManager.GetSceneAt(i);
                if (!s.isLoaded) continue;
                SceneManager.SetActiveScene(s);
                Add("Scene[" + (string.IsNullOrEmpty(s.name) ? "untitled" : s.name) + "].fog=off", !RenderSettings.fog, RenderSettings.fog);
            }
            if (active.IsValid() && active.isLoaded) SceneManager.SetActiveScene(active);

            return list;
        }

        // Every platform's default quality index must be 0 (there is only one level).
        static void CheckPerPlatformDefaults(Action<string, bool, object> add)
        {
            UnityEngine.Object[] objs = AssetDatabase.LoadAllAssetsAtPath(QualityAssetPath);
            if (objs == null || objs.Length == 0) { add("Quality.perPlatformDefault=0", false, "cannot load asset"); return; }
            SerializedProperty map = new SerializedObject(objs[0]).FindProperty("m_PerPlatformDefaultQuality");
            if (map == null) { add("Quality.perPlatformDefault=0", false, "property missing"); return; }
            var bad = new List<string>();
            for (int i = 0; i < map.arraySize; i++)
            {
                SerializedProperty e = map.GetArrayElementAtIndex(i);
                if (e.FindPropertyRelative("second").intValue != 0)
                    bad.Add(e.FindPropertyRelative("first").stringValue + "=" + e.FindPropertyRelative("second").intValue);
            }
            add("Quality.perPlatformDefault=0", bad.Count == 0, bad.Count == 0 ? "all 0" : string.Join("|", bad));
        }
    }
}
