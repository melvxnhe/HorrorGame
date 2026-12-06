// FtfAudioSetup.cs  -  AudioManager project settings for FtfAudio (S§9.1) and their validator.
// Keep Unity's defaults = Ep 1's (F§2): volume 1, rolloff scale 1, Doppler factor 1, Stereo, DSP buffer 1024, 32 real / 512 virtual voices,
// no spatializer, no ambisonic decoder, audio enabled. One change [ours, S§9.1]: System Sample Rate 48000 (Ep 1: 0 = device), so renders
// run at the analysis rate of audiometrics; the player resamples to the device.
// Batch: FtfAudio.EditorTools.FtfAudioSetup.ApplyBatch / ValidateBatch (FTF-CHECK lines, exit 0 = pass).
using System;
using System.Collections.Generic;
using System.Globalization;
using UnityEditor;
using UnityEngine;

namespace FtfAudio.EditorTools
{
    public static class FtfAudioSetup
    {
        const string AudioManagerPath = "ProjectSettings/AudioManager.asset";
        public const int SampleRate = 48000;

        static SerializedObject Manager()
        {
            var objs = AssetDatabase.LoadAllAssetsAtPath(AudioManagerPath);
            if (objs == null || objs.Length == 0) throw new Exception("cannot load " + AudioManagerPath);
            return new SerializedObject(objs[0]);
        }

        /// <summary>(property, expected) pairs. Numbers compared as floats.</summary>
        static readonly (string prop, float want, string why)[] Expected =
        {
            ("m_Volume", 1f, "F§2 default"),
            ("Rolloff Scale", 1f, "F§2 default; A-ROLL -6 dB per doubling"),
            ("Doppler Factor", 1f, "F§2 default"),
            ("Default Speaker Mode", 2f, "Stereo, F§2"),
            ("m_SampleRate", SampleRate, "S§9.1 [ours]"),
            ("m_DSPBufferSize", 1024f, "F§2 default"),
            ("m_VirtualVoiceCount", 512f, "F§2 default"),
            ("m_RealVoiceCount", 32f, "F§2 default"),
            ("m_DisableAudio", 0f, "audio on"),
        };

        [MenuItem("Tools/FtfAudio/Apply Audio Settings (S§9.1)")]
        public static void Apply()
        {
            var so = Manager();
            var p = so.FindProperty("m_SampleRate");
            if (p != null && p.intValue != SampleRate) { p.intValue = SampleRate; Debug.Log("FTF-BUILD AudioManager.m_SampleRate -> " + SampleRate + " (S§9.1)"); }
            so.ApplyModifiedPropertiesWithoutUndo();
            AssetDatabase.SaveAssets();
        }

        public static List<string> Validate()
        {
            var failed = new List<string>();
            var so = Manager();
            foreach (var e in Expected)
            {
                var p = so.FindProperty(e.prop);
                float v = p == null ? float.NaN : (p.propertyType == SerializedPropertyType.Float ? p.floatValue : p.intValue);
                bool ok = p != null && Mathf.Abs(v - e.want) < 1e-4f;
                if (!ok) failed.Add(e.prop);
                Debug.Log("FTF-CHECK AudioManager." + e.prop + "=" + e.want.ToString(CultureInfo.InvariantCulture) + " (" + e.why + "): " + (ok ? "PASS " : "FAIL ") + v.ToString(CultureInfo.InvariantCulture));
            }
            foreach (var sp in new[] { "m_SpatializerPlugin", "m_AmbisonicDecoderPlugin" })
            {
                var p = so.FindProperty(sp);
                bool ok = p == null || string.IsNullOrEmpty(p.stringValue);
                if (!ok) failed.Add(sp);
                Debug.Log("FTF-CHECK AudioManager." + sp + " empty (F§1 no spatializer): " + (ok ? "PASS" : "FAIL " + p.stringValue));
            }
            return failed;
        }

        public static void ApplyBatch() { Run(true); }
        public static void ValidateBatch() { Run(false); }

        static void Run(bool apply)
        {
            int code = 1;
            try
            {
                if (apply) Apply();
                var f = Validate();
                Debug.Log("FTF-RESULT " + (f.Count == 0 ? "PASS" : "FAIL (" + string.Join(", ", f.ToArray()) + ")"));
                code = f.Count == 0 ? 0 : 1;
            }
            catch (Exception e) { Debug.LogError("FTF-BUILD exception: " + e); }
            EditorApplication.Exit(code);
        }
    }
}
