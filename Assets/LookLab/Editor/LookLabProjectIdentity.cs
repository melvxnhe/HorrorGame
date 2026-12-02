// LookLabProjectIdentity.cs  -  the demo's player identity (company/product name) and the demo's batch setup.
// Kept out of the reusable package (Assets/FtfLook) on purpose: the persistent data path is
// %USERPROFILE%\AppData\LocalLow\HorrorGame\Look Lab (see LOOKLAB.md).
//   LookLab.EditorTools.LookLabProjectIdentity.ApplyBatch     FtfProjectSetup.Apply (§10.2) + identity, then validate both, exit code
//   LookLab.EditorTools.LookLabProjectIdentity.ValidateBatch  validate both, exit code
using System;
using System.Collections.Generic;
using FtfLook.EditorTools;
using UnityEditor;
using UnityEngine;

namespace LookLab.EditorTools
{
    public static class LookLabProjectIdentity
    {
        public const string CompanyName = "HorrorGame";
        public const string ProductName = "Look Lab";

        public static void Apply()
        {
            PlayerSettings.companyName = CompanyName;
            PlayerSettings.productName = ProductName;
            AssetDatabase.SaveAssets();
        }

        /// <summary>One line per failed identity check; empty = ok.</summary>
        public static List<string> Validate()
        {
            var fails = new List<string>();
            if (PlayerSettings.companyName != CompanyName) fails.Add("Player.companyName=" + CompanyName + ": " + PlayerSettings.companyName);
            if (PlayerSettings.productName != ProductName) fails.Add("Player.productName=" + ProductName + ": " + PlayerSettings.productName);
            return fails;
        }

        /// <summary>Package settings (§10.2) plus the demo identity.</summary>
        public static List<string> ValidateAll()
        {
            var fails = FtfProjectSetup.Validate();
            fails.AddRange(Validate());
            return fails;
        }

        [MenuItem("Tools/LookLab/Apply Demo Identity (HorrorGame / Look Lab)")]
        static void ApplyMenu() { Apply(); Debug.Log("LOOKLAB-APPLY company=" + CompanyName + " product=" + ProductName); }

        public static void ApplyBatch()
        {
            int code = 1;
            try
            {
                FtfProjectSetup.Apply();
                Apply();
                code = LogAll() ? 0 : 1;
            }
            catch (Exception e) { Debug.LogError("LOOKLAB-APPLY exception: " + e); }
            EditorApplication.Exit(code);
        }

        public static void ValidateBatch()
        {
            int code = 1;
            try { code = LogAll() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("LOOKLAB-CHECK exception: " + e); }
            EditorApplication.Exit(code);
        }

        static bool LogAll()
        {
            var fails = ValidateAll();
            foreach (var f in fails) Debug.LogError("FTF-CHECK FAIL " + f);
            Debug.Log("FTF-RESULT " + (fails.Count == 0 ? "PASS" : "FAIL") + " (package §10.2 checks + demo identity)");
            return fails.Count == 0;
        }
    }
}
