// IwCafeImport.cs  -  the café's world chunks (Art/World/Cafe_*.fbx) bring their own lightmap UVs (graphics loop r1, IN-4; DECISIONS FR-210):
// Tools/world/cafe/cafe_lightmap.py lays the charts out to scale, so the density asked for arrives on every wall, counter and table. Unity's
// unwrap gave each small facet a chart with a wide gap and left 0.1 to 1 texel per metre. Runs after IwImportRules, which asks for the unwrap.
using System;
using UnityEditor;
using UnityEngine;

namespace Iwatsuki.EditorTools
{
    public class IwCafeImport : AssetPostprocessor
    {
        public static bool Ours(string path) { return path.Replace('\\', '/').StartsWith(IwWorldConfig.ArtDir + "/World/Cafe_", StringComparison.Ordinal); }
        public override int GetPostprocessOrder() { return 100; }
        public override uint GetVersion() { return 1; }

        void OnPreprocessModel()
        {
            if (!Ours(assetPath)) return;
            var mi = assetImporter as ModelImporter;
            if (mi != null) mi.generateSecondaryUV = false;
        }

        void OnPostprocessModel(GameObject go)
        {
            if (!Ours(assetPath)) return;
            foreach (var f in go.GetComponentsInChildren<MeshFilter>(true))
                if (f.sharedMesh != null && f.sharedMesh.uv2.Length != f.sharedMesh.vertexCount)
                    context.LogImportError("café chunk without its own lightmap UVs: " + assetPath + "/" + f.name + " (rerun Tools/world/cafe/cafe_build.py)");
        }
    }
}
