// BikeImportRules.cs  -  import settings of the player's bike model under Assets/Game/Art/Bike/ (Design/Bike/BUILD_PROMPT.md 8.1).
// The world's FBX rules (IwImportRules.ApplyModel: scale 1, no axis bake, materials by description in the prefab, no animation) with
// no lightmap UVs: the bike moves and is lit by probes, like the traffic vehicles (TL M3).
using System;
using Iwatsuki.EditorTools;
using UnityEditor;

namespace Game.EditorTools
{
    public class BikeImportRules : AssetPostprocessor
    {
        public const string BikeArtDir = "Assets/Game/Art/Bike";
        public const int Version = 1;
        public override uint GetVersion() { return (uint)Version; }

        void OnPreprocessModel()
        {
            if (!assetPath.Replace('\\', '/').StartsWith(BikeArtDir + "/", StringComparison.Ordinal)) return;
            var mi = assetImporter as ModelImporter;
            if (mi == null) return;
            IwImportRules.ApplyModel(mi, false);
            mi.generateSecondaryUV = false;
        }
    }
}
