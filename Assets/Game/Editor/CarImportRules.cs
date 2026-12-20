// CarImportRules.cs  -  import settings of the ride-car cabin clips under Assets/Game/Audio/Car/ (Design/CarRides/BUILD_PROMPT.md 6.7;
// own synthesis, Tools/car_audio/car_audio.py). Same settings the bike clips carry in their .meta files (DECISIONS BK-9) and the
// S§9.2 pattern of FtfAudioImportRules. All: Vorbis 0.80, 48 kHz override, ambisonic off, preload on, forceToMono OFF (the files are
// authored mono; with forceToMono on, Unity's hidden "normalize" flag would peak-normalize them and break the calibrated dB, T-5).
//   loops (CarCabinAudio.ClipNames[0..5]: engine idle / low / mid, road, radio bed, window motor)   Compressed In Memory, load in background
//   one-shots (doors, belt, radio click, glove box, visor, navi chime, indicator tick, reverse beep)  Decompress On Load (no decode on play)
// Re-import after a rule change: Tools/unity/run_method.sh Game.EditorTools.CarImportRules.ReimportBatch
using System;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace Game.EditorTools
{
    public class CarImportRules : AssetPostprocessor
    {
        public const string CarAudioDir = "Assets/Game/Audio/Car";
        public const int Version = 1;
        public override uint GetVersion() { return (uint)Version; }

        /// <summary>True for the six looped cabin beds (the first six names of CarCabinAudio.ClipNames).</summary>
        public static bool IsLoop(string clipName)
        {
            for (int i = 0; i < 6 && i < CarCabinAudio.ClipNames.Length; i++)
                if (string.Equals(CarCabinAudio.ClipNames[i], clipName, StringComparison.Ordinal)) return true;
            return false;
        }

        void OnPreprocessAudio()
        {
            if (!assetPath.Replace('\\', '/').StartsWith(CarAudioDir + "/", StringComparison.Ordinal)) return;
            var imp = assetImporter as AudioImporter;
            if (imp == null) return;
            bool loop = IsLoop(Path.GetFileNameWithoutExtension(assetPath));
            var s = imp.defaultSampleSettings;
            s.compressionFormat = AudioCompressionFormat.Vorbis; s.quality = 0.8f; s.preloadAudioData = true;
            s.sampleRateSetting = AudioSampleRateSetting.OverrideSampleRate; s.sampleRateOverride = 48000;
            s.loadType = loop ? AudioClipLoadType.CompressedInMemory : AudioClipLoadType.DecompressOnLoad;
            imp.defaultSampleSettings = s;
            imp.forceToMono = false;
            imp.ambisonic = false;
            imp.loadInBackground = loop;
        }

        public static void ReimportBatch()
        {
            int code = 1;
            try
            {
                int n = 0;
                if (Directory.Exists(CarAudioDir))
                    foreach (var guid in AssetDatabase.FindAssets("t:AudioClip", new[] { CarAudioDir }))
                    { AssetDatabase.ImportAsset(AssetDatabase.GUIDToAssetPath(guid), ImportAssetOptions.ForceUpdate); n++; }
                Debug.Log("FTF-BUILD CarImportRules: re-imported " + n + " clips");
                code = 0;
            }
            catch (Exception e) { Debug.LogError("FTF-BUILD exception: " + e); }
            EditorApplication.Exit(code);
        }
    }
}
