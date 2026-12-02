// TmpSetup.cs  -  imports the TextMesh Pro Essential Resources (default font LiberationSans SDF, OFL) that ship inside
// com.unity.ugui, silently. Needed once per project for the UI test texts (§10.6). Batch: LookLab.EditorTools.TmpSetup.ImportBatch
using TMPro;
using UnityEditor;
using UnityEngine;

namespace LookLab.EditorTools
{
    public static class TmpSetup
    {
        const string SettingsPath = "Assets/TextMesh Pro/Resources/TMP Settings.asset";
        public static bool Ready { get { return System.IO.File.Exists(SettingsPath) && TMP_Settings.defaultFontAsset != null; } }

        [MenuItem("Tools/LookLab/Import TMP Essentials")]
        public static void Import()
        {
            if (Ready) { Debug.Log("FTF-BUILD TMP essentials already imported"); return; }
            TMP_PackageResourceImporter.ImportResources(true, false, false);
            AssetDatabase.Refresh();
            Debug.Log("FTF-BUILD TMP essentials imported, ready=" + Ready);
        }

        // ImportPackage is queued by the Editor, so the batch run waits (up to ~2 min) for the files to appear.
        public static void ImportBatch()
        {
            try { Import(); }
            catch (System.Exception e) { Debug.LogError("FTF-BUILD exception: " + e); EditorApplication.Exit(1); return; }
            double start = EditorApplication.timeSinceStartup;
            EditorApplication.update += () =>
            {
                if (Ready) { Debug.Log("FTF-BUILD TMP essentials ready"); EditorApplication.Exit(0); }
                else if (EditorApplication.timeSinceStartup - start > 120) { Debug.LogError("FTF-BUILD TMP import timeout"); EditorApplication.Exit(1); }
            };
        }
    }
}
