// ShareImportRules.cs  -  import settings of the rental e-scooter clips under Assets/Game/Audio/Share/ (Design/Scooter/BUILD_PROMPT.md 8.3;
// clips from Tools/share_audio/share_audio.py). The same settings as the bike clips' .meta files (DECISIONS BK-9), which the Share
// .meta files also carry; this postprocessor keeps a fresh import (lost or regenerated .meta) identical:
//   all          Vorbis quality 0.8, 48 kHz override, preload on, ambisonic off, forceToMono OFF (the clips are authored mono; with
//                forceToMono on Unity's hidden "normalize" flag would peak-normalize them and undo the LUFS levels, DECISIONS T-5)
//   loops        (longer than 2 s: Share_Motor, Share_Tyre) Compressed In Memory, load in background
//   one-shots    Decompress On Load, no background load (they must start on the frame they are asked for)
using System;
using UnityEditor;
using Iwatsuki.EditorTools;
using UnityEngine;

namespace Game.EditorTools
{
    public class ShareImportRules : AssetPostprocessor
    {
        public const string ShareAudioDir = "Assets/Game/Audio/Share";   // = GameAssembler.ShareAudioDir
        public const string ShareArtDir = "Assets/Game/Art/Share";       // = GameAssembler.ShareModelPath's folder
        public const double LoopMinSeconds = 2.0;
        public const int Version = 1;
        public override uint GetVersion() { return (uint)Version; }

        /// <summary>The scooter model (Tools/world/share/share_build.py): the bike's rule (IwImportRules.ApplyModel, no lightmap UVs:
        /// it moves and is lit by probes).</summary>
        void OnPreprocessModel()
        {
            if (!assetPath.Replace('\\', '/').StartsWith(ShareArtDir + "/", StringComparison.Ordinal)) return;
            var mi = assetImporter as ModelImporter;
            if (mi == null) return;
            IwImportRules.ApplyModel(mi, false);
            mi.generateSecondaryUV = false;
        }

        void OnPreprocessAudio()
        {
            string p = assetPath.Replace('\\', '/');
            if (!p.StartsWith(ShareAudioDir + "/", StringComparison.Ordinal)) return;
            var imp = assetImporter as AudioImporter;
            if (imp == null) return;
            bool loop = p.EndsWith(".wav", StringComparison.OrdinalIgnoreCase) && FtfAudio.EditorTools.FtfAudioImportRules.WavSeconds(p) > LoopMinSeconds;
            var s = imp.defaultSampleSettings;
            s.compressionFormat = AudioCompressionFormat.Vorbis; s.quality = 0.8f; s.preloadAudioData = true;
            s.sampleRateSetting = AudioSampleRateSetting.OverrideSampleRate; s.sampleRateOverride = 48000;
            s.loadType = loop ? AudioClipLoadType.CompressedInMemory : AudioClipLoadType.DecompressOnLoad;
            imp.defaultSampleSettings = s;
            imp.forceToMono = false; imp.ambisonic = false; imp.loadInBackground = loop;
        }
    }
}
