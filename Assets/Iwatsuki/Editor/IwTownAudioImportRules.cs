// IwTownAudioImportRules.cs  -  import settings of the town sound clips under Assets/Iwatsuki/Audio/Town/ (phase T, Design/TownAudio/PLAN.md
// "Performance rules"; S§9.2 pattern of FtfAudioImportRules) and of the other clip folders in TownDirs and ShortLongDirs. All: Vorbis,
// 48 kHz override, preload on (without it Play() reads and decodes the file in that frame), ambisonic off.
//   *Bell* / *Chime*   one-shots: Streaming when longer than 10 s, else Decompress On Load; authored mono or stereo as needed
//   ShortLongDirs      taxi, bus, station, doors, phone, cafe (finding 11-8): under 4 s Decompress On Load, longer Compressed In Memory
//   everything else    loops: Compressed In Memory; hotspots are authored mono, beds stereo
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
        public const int Version = 3;   // 2: forceToMono off (normalize trap); 3: ShortLongDirs (FR, 11-8)
        public override uint GetVersion() { return (uint)Version; }

        public const double ShortSeconds = 4.0;
        static readonly string[] TownDirs = { IwWorldBuilder.TownAudioDir, IwWorldBuilder.BeatsDir, IwWorldBuilder.TrafficAudioDir, IwWorldBuilder.TrainAudioDir };   // + Living Iwatsuki beats, traffic and trains
        static readonly string[] ShortLongDirs = { IwWorldBuilder.TransitAudioDir, "Assets/Iwatsuki/Station/Audio", "Assets/Game/Resources/Audio/Interaction", "Assets/Game/Audio/Cafe" };

        static bool In(string[] dirs, string path)
        {
            string p = path.Replace('\\', '/');
            foreach (var d in dirs) if (p.StartsWith(d + "/", StringComparison.Ordinal)) return true;
            return false;
        }

        void OnPreprocessAudio()
        {
            bool shortLong = In(ShortLongDirs, assetPath);
            if (!shortLong && !In(TownDirs, assetPath)) return;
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
                imp.forceToMono = false; imp.loadInBackground = false;   // see below: the clips are authored mono / stereo as needed
            }
            else if (shortLong && seconds > 0.0 && seconds < ShortSeconds)
            {
                s.loadType = AudioClipLoadType.DecompressOnLoad;
                imp.forceToMono = false; imp.loadInBackground = false;
            }
            else
            {
                s.loadType = AudioClipLoadType.CompressedInMemory;
                imp.forceToMono = false; imp.loadInBackground = true;
            }
            imp.defaultSampleSettings = s;
            // forceToMono stays OFF: the bell and the hotspots are already mono WAVs, the beds and the chime stereo on purpose; with
            // forceToMono on, Unity's (non-public) "normalize" flag peak-normalizes the mono mix, which would raise the hotspots by
            // about +7.5 dB and the bell by +1.5 dB against the levels calibrated in simulate.py (DECISIONS T-5)
        }

        public static void ReimportBatch()
        {
            int code = 1;
            try
            {
                int n = 0;
                foreach (var dirs in new[] { TownDirs, ShortLongDirs })
                    foreach (var dir in dirs)
                        if (Directory.Exists(dir))
                            foreach (var guid in AssetDatabase.FindAssets("t:AudioClip", new[] { dir }))
                            { AssetDatabase.ImportAsset(AssetDatabase.GUIDToAssetPath(guid), ImportAssetOptions.ForceUpdate); n++; }
                Debug.Log("FTF-BUILD IwTownAudioImportRules: re-imported " + n + " clips");
                code = 0;
            }
            catch (Exception e) { Debug.LogError("FTF-BUILD exception: " + e); }
            EditorApplication.Exit(code);
        }
    }
}
