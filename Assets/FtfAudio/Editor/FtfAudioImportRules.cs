// FtfAudioImportRules.cs  -  import settings of the FtfAudio clips by folder (S§9.2), enforced by an AssetPostprocessor and checked by
// Validate(). Rules (all: sample-rate override 48000, ambisonic off, 16-bit import):
//   Audio/Ambience/FtfBed_*, FtfDrone_*   stereo, Streaming, Vorbis 0.80, preload on
//   Audio/Ambience/FtfRoomHum*, FtfCar_*  Force To Mono, Compressed In Memory, Vorbis 0.70, preload + load in background on
//   Audio/Foley/Props/*  shorter than 1 s: mono, Decompress On Load, PCM;   1 s or longer: mono, Decompress On Load, Vorbis 0.80
//   Audio/Foley/Footsteps/<Surface>/*     mono, Decompress On Load, PCM, preload on (AM2)
//   Audio/Ambience/FtfDog_*               ambience one-shot: Force To Mono, Decompress On Load, Vorbis 0.80 (AM3)
//   Audio/Stingers/FtfSting_*             2D stings: channels as designed (stereo only if wide, S§9.2; the asset check rejects
//                                         dual-mono), Decompress On Load, Vorbis 0.90 (AM3)
//   Audio/Stingers/FtfEvent_*             located 3D events: Force To Mono, Decompress On Load, Vorbis 0.80 (AM3)
//   Audio/Voice/FtfBody_*                 player vocalisations: mono, Decompress On Load, PCM < 1 s, else Vorbis 0.80 (AM3)
//   Audio/Voice/* (narration, NPC, phone) mono, Vorbis 0.80; Decompress On Load < 10 s, Compressed In Memory >= 10 s (AM3)
//   Audio/Music/*                         menu / ending music: stereo (real stereo only), Streaming, Vorbis 0.80, preload on (S§9.2 first row, AM3d)
//   Audio/UI/*                            mono, Decompress On Load, PCM < 1 s, else Vorbis 0.80 (AM3)
// Other FtfAudio clips are left to later rules: add a Rule() branch there.
// Batch: FtfAudio.EditorTools.FtfAudioImportRules.ApplyBatch (re-import every clip with the rules) / ValidateBatch (FTF-CHECK lines).
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace FtfAudio.EditorTools
{
    public class FtfAudioImportRules : AssetPostprocessor
    {
        public const string AudioRoot = "Assets/FtfAudio/Audio";
        public const int SampleRate = 48000;

        public struct Rule
        {
            public bool mono;
            public AudioClipLoadType load;
            public AudioCompressionFormat format;
            public float quality;
            public bool preload, background;
            public string why;
        }

        /// <summary>The S§9.2 rule for an asset path, or null when the path is not governed (yet).</summary>
        public static Rule? RuleFor(string path, double seconds)
        {
            string p = path.Replace('\\', '/');
            if (!p.StartsWith(AudioRoot + "/", StringComparison.Ordinal) || !p.EndsWith(".wav", StringComparison.OrdinalIgnoreCase)) return null;
            string f = Path.GetFileName(p);
            if (p.Contains("/Ambience/"))
            {
                if (f.StartsWith("FtfBed_", StringComparison.Ordinal) || f.StartsWith("FtfDrone_", StringComparison.Ordinal))
                    return new Rule { mono = false, load = AudioClipLoadType.Streaming, format = AudioCompressionFormat.Vorbis, quality = 0.80f, preload = true, background = false, why = "S§9.2 beds / night drone" };
                if (f.StartsWith("FtfRoomHum", StringComparison.Ordinal) || f.StartsWith("FtfCar_", StringComparison.Ordinal))
                    return new Rule { mono = true, load = AudioClipLoadType.CompressedInMemory, format = AudioCompressionFormat.Vorbis, quality = 0.70f, preload = true, background = true, why = "S§9.2 room hum / car loop" };
                if (f.StartsWith("FtfDog_", StringComparison.Ordinal))
                    return new Rule { mono = true, load = AudioClipLoadType.DecompressOnLoad, format = AudioCompressionFormat.Vorbis, quality = 0.80f, preload = true, background = false, why = "S§9.2 one-shot 1-10 s (dog, S§13 N11)" };
            }
            if (p.Contains("/Stingers/"))
            {
                if (f.StartsWith("FtfEvent_", StringComparison.Ordinal))
                    return new Rule { mono = true, load = AudioClipLoadType.DecompressOnLoad, format = AudioCompressionFormat.Vorbis, quality = 0.80f, preload = true, background = false, why = "S§9.2 located 3D event" };
                // 2D stings keep the channels they were made with: stereo only when designed wide (S§9.2; dual-mono is rejected by the asset check, A-ASSET)
                return new Rule { mono = WavChannels(p) == 1, load = AudioClipLoadType.DecompressOnLoad, format = AudioCompressionFormat.Vorbis, quality = 0.90f, preload = true, background = false, why = "S§9.2 2D sting" };
            }
            if (p.Contains("/Music/"))
                return new Rule { mono = false, load = AudioClipLoadType.Streaming, format = AudioCompressionFormat.Vorbis, quality = 0.80f, preload = true, background = false, why = "S§9.2 menu / ending music (> 30 s, 2D)" };
            if (p.Contains("/Voice/"))
            {
                if (f.StartsWith("FtfBody_", StringComparison.Ordinal))
                {
                    if (seconds < 1.0) return new Rule { mono = true, load = AudioClipLoadType.DecompressOnLoad, format = AudioCompressionFormat.PCM, quality = 1f, preload = true, background = false, why = "S§9.2 vocalisation < 1 s" };
                    return new Rule { mono = true, load = AudioClipLoadType.DecompressOnLoad, format = AudioCompressionFormat.Vorbis, quality = 0.80f, preload = true, background = false, why = "S§9.2 vocalisation >= 1 s" };
                }
                if (seconds < 10.0) return new Rule { mono = true, load = AudioClipLoadType.DecompressOnLoad, format = AudioCompressionFormat.Vorbis, quality = 0.80f, preload = true, background = false, why = "S§9.2 voice < 10 s" };
                return new Rule { mono = true, load = AudioClipLoadType.CompressedInMemory, format = AudioCompressionFormat.Vorbis, quality = 0.80f, preload = true, background = false, why = "S§9.2 voice >= 10 s" };
            }
            if (p.Contains("/UI/"))
            {
                if (seconds < 1.0) return new Rule { mono = true, load = AudioClipLoadType.DecompressOnLoad, format = AudioCompressionFormat.PCM, quality = 1f, preload = true, background = false, why = "S§9.2 UI < 1 s" };
                return new Rule { mono = true, load = AudioClipLoadType.DecompressOnLoad, format = AudioCompressionFormat.Vorbis, quality = 0.80f, preload = true, background = false, why = "S§9.2 UI >= 1 s" };
            }
            if (p.Contains("/Foley/Footsteps/"))
                return new Rule { mono = true, load = AudioClipLoadType.DecompressOnLoad, format = AudioCompressionFormat.PCM, quality = 1f, preload = true, background = false, why = "S§9.2 footsteps" };
            if (p.Contains("/Foley/Props/"))
            {
                if (seconds < 1.0) return new Rule { mono = true, load = AudioClipLoadType.DecompressOnLoad, format = AudioCompressionFormat.PCM, quality = 1f, preload = true, background = false, why = "S§9.2 props < 1 s" };
                return new Rule { mono = true, load = AudioClipLoadType.DecompressOnLoad, format = AudioCompressionFormat.Vorbis, quality = 0.80f, preload = true, background = false, why = "S§9.2 props 1-10 s" };
            }
            return null;
        }

        /// <summary>Channel count of a PCM WAV from its header (0 if unreadable).</summary>
        public static int WavChannels(string assetPath)
        {
            try
            {
                using (var fs = File.OpenRead(assetPath))
                using (var r = new BinaryReader(fs))
                {
                    if (new string(r.ReadChars(4)) != "RIFF") return 0; r.ReadInt32(); if (new string(r.ReadChars(4)) != "WAVE") return 0;
                    while (fs.Position + 8 <= fs.Length)
                    {
                        string id = new string(r.ReadChars(4)); int size = r.ReadInt32();
                        if (id == "fmt ") { r.ReadInt16(); return r.ReadInt16(); }
                        fs.Position += size + (size & 1);
                    }
                }
            }
            catch (Exception) { }
            return 0;
        }

        /// <summary>Duration of a PCM WAV from its header (the importer's AudioClip is not loaded yet in the pre-process step).</summary>
        public static double WavSeconds(string assetPath)
        {
            try
            {
                using (var fs = File.OpenRead(assetPath))
                using (var r = new BinaryReader(fs))
                {
                    if (new string(r.ReadChars(4)) != "RIFF") return 0; r.ReadInt32(); if (new string(r.ReadChars(4)) != "WAVE") return 0;
                    int ch = 0, rate = 0, bits = 0;
                    while (fs.Position + 8 <= fs.Length)
                    {
                        string id = new string(r.ReadChars(4)); int size = r.ReadInt32();
                        if (id == "fmt ") { r.ReadInt16(); ch = r.ReadInt16(); rate = r.ReadInt32(); r.ReadInt32(); r.ReadInt16(); bits = r.ReadInt16(); fs.Position += size - 16; }
                        else if (id == "data") { return ch > 0 && rate > 0 && bits > 0 ? (double)size / (ch * (bits / 8) * rate) : 0; }
                        else fs.Position += size + (size & 1);
                    }
                }
            }
            catch (Exception) { }
            return 0;
        }

        void OnPreprocessAudio()
        {
            var rule = RuleFor(assetPath, WavSeconds(assetPath));
            if (!rule.HasValue) return;
            var imp = (AudioImporter)assetImporter;
            Apply(imp, rule.Value);
        }

        static void Apply(AudioImporter imp, Rule r)
        {
            imp.forceToMono = r.mono;
            imp.ambisonic = false;
            imp.loadInBackground = r.background;
            var s = imp.defaultSampleSettings;
            s.preloadAudioData = r.preload; s.loadType = r.load; s.compressionFormat = r.format; s.quality = r.quality;
            s.sampleRateSetting = AudioSampleRateSetting.OverrideSampleRate; s.sampleRateOverride = SampleRate;
            imp.defaultSampleSettings = s;
        }

        // ------------------------------------------------------------------ batch

        public static void ApplyBatch()
        {
            int code = 1;
            try
            {
                var paths = AllClipPaths();
                foreach (var p in paths) AssetDatabase.ImportAsset(p, ImportAssetOptions.ForceUpdate);
                Debug.Log("FTF-BUILD FtfAudioImportRules: re-imported " + paths.Count + " clips");
                int f = Validate(); Debug.Log("FTF-RESULT " + (f == 0 ? "PASS" : "FAIL (" + f + ")")); code = f == 0 ? 0 : 1;
            }
            catch (Exception e) { Debug.LogError("FTF-BUILD exception: " + e); }
            EditorApplication.Exit(code);
        }

        public static void ValidateBatch()
        {
            int code = 1;
            try { int f = Validate(); Debug.Log("FTF-RESULT " + (f == 0 ? "PASS" : "FAIL (" + f + ")")); code = f == 0 ? 0 : 1; }
            catch (Exception e) { Debug.LogError("FTF-BUILD exception: " + e); }
            EditorApplication.Exit(code);
        }

        static List<string> AllClipPaths()
        {
            var l = new List<string>();
            foreach (var g in AssetDatabase.FindAssets("t:AudioClip", new[] { AudioRoot })) l.Add(AssetDatabase.GUIDToAssetPath(g));
            l.Sort(StringComparer.Ordinal);
            return l;
        }

        static int fails;
        static void Check(string name, bool pass, object actual)
        {
            if (!pass) fails++;
            Debug.Log("FTF-CHECK ImportRules " + name + ": " + (pass ? "PASS " : "FAIL ") + Convert.ToString(actual, CultureInfo.InvariantCulture));
        }

        /// <summary>FTF-CHECK lines per governed clip (settings, channels, rate); returns the number of failures.</summary>
        public static int Validate()
        {
            fails = 0;
            var paths = AllClipPaths();
            int governed = 0;
            foreach (var p in paths)
            {
                double sec = WavSeconds(p);
                var rule = RuleFor(p, sec);
                if (!rule.HasValue) { Debug.Log("FTF-CHECK ImportRules " + p + ": not governed yet (later milestone)"); continue; }
                governed++;
                var r = rule.Value;
                var imp = AssetImporter.GetAtPath(p) as AudioImporter;
                string n = Path.GetFileName(p) + " ";
                if (imp == null) { Check(n + "importer", false, "null"); continue; }
                var s = imp.defaultSampleSettings;
                Check(n + "load type " + r.load + " (" + r.why + ")", s.loadType == r.load, s.loadType);
                Check(n + "format " + r.format + (r.format == AudioCompressionFormat.Vorbis ? " q " + r.quality.ToString("0.00", CultureInfo.InvariantCulture) : ""),
                      s.compressionFormat == r.format && (r.format != AudioCompressionFormat.Vorbis || Mathf.Abs(s.quality - r.quality) < 0.005f),
                      s.compressionFormat + " q " + s.quality.ToString("0.00", CultureInfo.InvariantCulture));
                Check(n + "force to mono " + r.mono, imp.forceToMono == r.mono, imp.forceToMono);
                Check(n + "preload " + r.preload + ", background " + r.background, s.preloadAudioData == r.preload && imp.loadInBackground == r.background, s.preloadAudioData + "/" + imp.loadInBackground);
                Check(n + "sample rate override 48000", s.sampleRateSetting == AudioSampleRateSetting.OverrideSampleRate && s.sampleRateOverride == SampleRate, s.sampleRateSetting + " " + s.sampleRateOverride);
                Check(n + "ambisonic off", !imp.ambisonic, imp.ambisonic);
                var clip = AssetDatabase.LoadAssetAtPath<AudioClip>(p);
                Check(n + "clip loads, frequency 48000", clip != null && clip.frequency == SampleRate, clip != null ? clip.frequency.ToString() : "null");
                Check(n + "channels " + (r.mono ? 1 : 2) + (r.mono ? " (mono)" : " (stereo)"), clip != null && clip.channels == (r.mono ? 1 : 2), clip != null ? clip.channels.ToString() : "null");
            }
            Check("governed clips >= 7 (AM1 set)", governed >= 7, governed);
            Debug.Log("FTF-CHECK ImportRules result " + (fails == 0 ? "PASS" : "FAIL (" + fails + ")"));
            return fails;
        }
    }
}
