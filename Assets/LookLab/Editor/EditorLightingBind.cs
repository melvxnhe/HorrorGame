// EditorLightingBind.cs  -  Editor batch renders of a baked scene (DECISIONS LL13). EditorSceneManager.OpenScene in an -executeMethod call
// loads the scene's LightingData asset, but the Editor binds the baked reflection probe cubemaps (and the generated skybox reflection) only
// on its next update ticks. A Camera.Render issued in the same call therefore draws every specular reflection as black: LookLab_Evening
// WalkLiving (all look layers off) read 18.8 instead of 26.7, and the player (which binds them on load) read 27.2. Re-assigning
// Lightmapping.lightingDataAsset applies the lighting data synchronously; measured: 26.72, the same as after two Editor update ticks.
using UnityEditor;
using UnityEngine;

namespace LookLab.EditorTools
{
    public static class EditorLightingBind
    {
        /// <summary>Call right after EditorSceneManager.OpenScene and before any Camera.Render of that scene. No-op without baked lighting data.</summary>
        public static void BindNow()
        {
            var lda = Lightmapping.lightingDataAsset;
            if (lda == null || !AssetDatabase.GetAssetPath(lda).StartsWith("Assets/")) return;   // no baked data (e.g. the realtime grey-box: built-in default)
            Lightmapping.lightingDataAsset = null;
            Lightmapping.lightingDataAsset = lda;
            Debug.Log("FTF-CAPTURE baked lighting data re-applied before rendering (reflection probes bound, DECISIONS LL13): " + AssetDatabase.GetAssetPath(lda));
        }
    }
}
