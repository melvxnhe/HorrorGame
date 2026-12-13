// IwTownAudioImportRules.cs  -  import settings of the town sound clips under Assets/Iwatsuki/Audio/Town/ (phase T, Design/TownAudio/PLAN.md
// "Performance rules"; S§9.2 pattern of FtfAudioImportRules). All: Vorbis, 48 kHz override, ambisonic off.
//   *Bell* / *Chime*   one-shots: Streaming when longer than 10 s, else Decompress On Load; the bell plays 3D, so Force To Mono
//   everything else    cicada loops: Compressed In Memory; *_Hotspot* (3D) Force To Mono, beds keep the channels they were made with
// Own postprocessor (not IwImportRules) so that its version can change without re-importing every FBX and texture of the world.
// Re-import after a rule change: Tools/unity/run_method.sh Iwatsuki.EditorTools.IwTownAudioImportRules.ReimportBatch
using System;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace Iwatsuki.EditorTools
{
    public class IwTownAudioImportRules : AssetPostprocessor
    {
        public const int Version = 1;
        public override uint GetVersion() { return (uint)Version; }

        static bool Ours(string path) { return path.Replace('\\', '/').StartsWith(IwWorldBuilder.TownAudioDir + "/", StringComparison.Ordinal); }

        void OnPreprocessAudio()
        {
            if (!Ours(assetPath)) return;
            var imp = assetImporter as AudioImporter;
            if (imp == null) return;
            string f = Path.GetFileNameWithoutExtension(assetPath);
            bool bell = f.IndexOf("Bell", StringComparison.OrdinalIgnoreCase) >= 0, chime = f.IndexOf("Chime", StringComparison.OrdinalIgnoreCase) >= 0;
            double seconds = assetPath.EndsWith(".wav", StringComparison.OrdinalIgnoreCase) ? FtfAudio.EditorTools.FtfAudioImportRules.WavSeconds(assetPath) : 0.0;
            var s = imp.defaultSampleSettings;
            s.compressionFormat = AudioCompressionFormat.Vorbis; s.quality = 0.8f; s.preloadAudioData = true;
            s.sampleRateSetting = AudioSampleRateSetting.OverrideSampleRate; s.sampleRateOverride = 48000;
            imp.ambisonic = false;
            if (bell || chime)
            {
                s.loadType = seconds > 10.0 ? AudioClipLoadType.Streaming : AudioClipLoadType.DecompressOnLoad;
                imp.forceToMono = bell; imp.loadInBackground = false;
            }
            else
            {
                s.loadType = AudioClipLoadType.CompressedInMemory;
                imp.forceToMono = f.IndexOf("_Hotspot", StringComparison.OrdinalIgnoreCase) >= 0; imp.loadInBackground = true;
            }
            imp.defaultSampleSettings = s;
        }

        public static void ReimportBatch()
        {
            int code = 1;
            try
            {
                int n = 0;
                if (Directory.Exists(IwWorldBuilder.TownAudioDir))
                    foreach (var guid in AssetDatabase.FindAssets("t:AudioClip", new[] { IwWorldBuilder.TownAudioDir }))
                    { AssetDatabase.ImportAsset(AssetDatabase.GUIDToAssetPath(guid), ImportAssetOptions.ForceUpdate); n++; }
                Debug.Log("FTF-BUILD IwTownAudioImportRules: re-imported " + n + " clips");
                code = 0;
            }
            catch (Exception e) { Debug.LogError("FTF-BUILD exception: " + e); }
            EditorApplication.Exit(code);
        }
    }
}
