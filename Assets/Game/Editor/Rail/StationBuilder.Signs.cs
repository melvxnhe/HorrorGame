// StationBuilder.Signs.cs  -  sign quads from Assets/Iwatsuki/Station/Signs/signs.json (Helper 3: fields id, file, widthM, heightM,
// emissive; CONTRACT "Signs"). A missing file / id / texture logs one warning and gives a grey quad of the right (or fallback) size, so
// the build never fails on art that is still coming. All quads of one sign id form one static renderer under Station/Signs.
using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;
using Iwatsuki.EditorTools;

namespace Game.EditorTools
{
    public static partial class StationBuilder
    {
        sealed class SignInfo { public string id, path; public float w, h; public bool emissive; public Texture2D tex; }

        static Dictionary<string, SignInfo> s_signs;
        static SortedDictionary<string, MB> s_signBatches;
        static HashSet<string> s_signWarned;
        // backlit signs (emissive: true in signs.json). White boards in a bright hall get less glow and darker paper: they were burnt out (IN-8)
        public const float SignEmission = 0.7f, BoardEmission = 0.5f;
        static bool WhiteBoard(string id) { return id.Contains("fare_chart") || id.StartsWith("name_") || id.StartsWith("front_"); }

        /// <summary>Sizes used when signs.json has no entry yet (m; real station proportions).</summary>
        static Vector2 FallbackSize(string id)
        {
            if (id.StartsWith("car_stop_")) return new Vector2(0.45f, 0.45f);
            if (id.StartsWith("bus_stop_")) return new Vector2(0.42f, 0.42f);
            if (id.StartsWith("track_") || id.StartsWith("h_track_")) return new Vector2(1.6f, 0.4f);
            switch (id)
            {
                case "name_iwatsuki": case "name_higashi": return new Vector2(2.2f, 0.75f);
                case "exit_east": case "exit_west": case "gates": return new Vector2(1.2f, 0.4f);
                case "stairs_to_tracks": return new Vector2(1.8f, 0.45f);
                case "fare_chart": return new Vector2(2.4f, 1.0f);
                case "ticket_machine": case "fare_adjust": return new Vector2(0.88f, 0.24f);
                case "staff": return new Vector2(0.9f, 0.25f);
                case "no_rush": return new Vector2(0.55f, 0.8f);
                case "priority_seat": return new Vector2(0.4f, 0.4f);
                case "taxi": return new Vector2(0.6f, 0.4f);
                case "koban_lamp": return new Vector2(0.3f, 0.3f);
                case "tactile": return new Vector2(0.3f, 0.3f);
            }
            return new Vector2(1.0f, 0.4f);
        }
        /// <summary>Largest size a sign may take at its mount (machine headers, plates); larger PNG sizes are scaled down uniformly.</summary>
        static Vector2 MaxSize(string id)
        {
            if (id.StartsWith("bus_stop_")) return new Vector2(0.5f, 0.5f);
            switch (id)
            {
                case "ticket_machine": case "fare_adjust": return new Vector2(0.9f, 0.25f);
                case "staff": return new Vector2(1.2f, 0.35f);
                case "koban_lamp": return new Vector2(0.31f, 0.31f);
                case "no_rush": return new Vector2(1.4f, 1.0f);
                case "intercom": return new Vector2(0.7f, 0.26f);
                case "fare_chart": return new Vector2(3.0f, CeilYStatic - RailLayout.ConcourseY - 2.1f);
            }
            return new Vector2(99f, 99f);
        }
        static float CeilYStatic { get { return RailLayout.ConcourseY + RailLayout.ConcourseCeiling; } }

        static void LoadSigns()
        {
            s_signs = new Dictionary<string, SignInfo>();
            s_signBatches = new SortedDictionary<string, MB>(StringComparer.Ordinal);
            s_signWarned = new HashSet<string>();
            if (!File.Exists(SignsJson)) { Warn(SignsJson + " missing: every sign is a grey quad of its fallback size (Helper 3 writes the PNGs)"); return; }
            try
            {
                object root = IwJson.Parse(File.ReadAllText(SignsJson));
                var entries = new List<KeyValuePair<string, Dictionary<string, object>>>();
                var list = IwJson.A(root) ?? IwJson.A(IwJson.O(root), "signs");
                if (list != null) { foreach (var o in list) { var d = IwJson.O(o); if (d != null) entries.Add(new KeyValuePair<string, Dictionary<string, object>>(IwJson.S(d, "id"), d)); } }
                else if (IwJson.O(root) != null) foreach (var kv in IwJson.O(root)) { var d = IwJson.O(kv.Value); if (d != null) entries.Add(new KeyValuePair<string, Dictionary<string, object>>(IwJson.S(d, "id", kv.Key), d)); }
                foreach (var e in entries)
                {
                    if (string.IsNullOrEmpty(e.Key)) continue;
                    var d = e.Value;
                    string file = IwJson.S(d, "file");
                    object em = IwJson.Get(d, "emissive");
                    var si = new SignInfo
                    {
                        id = e.Key, w = IwJson.F(d, "widthM"), h = IwJson.F(d, "heightM"),
                        emissive = em is bool ? (bool)em : IwJson.F(em) > 0f,
                        path = string.IsNullOrEmpty(file) ? null : (file.StartsWith("Assets/") ? file : SignsDir + "/" + file.Replace('\\', '/')),
                    };
                    if (si.path != null) si.tex = AssetDatabase.LoadAssetAtPath<Texture2D>(si.path);
                    s_signs[si.id] = si;
                }
                int withTex = 0; foreach (var s in s_signs.Values) if (s.tex != null) withTex++;
                Log("signs.json: " + s_signs.Count + " entries, " + withTex + " textures found");
            }
            catch (Exception ex) { Warn("signs.json unreadable (" + ex.Message + "): signs are grey quads"); s_signs.Clear(); }
            // the tactile materials take the sign textures (tiled at their size) when there are some
            foreach (var pair in new[] { new[] { "tactile", "Tactile" }, new[] { "tactile_line", "TactileLine" } })
            {
                SignInfo t;
                if (s_signs.TryGetValue(pair[0], out t) && t.tex != null)
                {
                    var spec = s_matTable[pair[1]];
                    spec.texAsset = t.tex; spec.tex = null; spec.color = Color.white; spec.tile = t.w > 0.01f ? t.w : 0.3f;
                }
            }
        }

        /// <summary>`id` when signs.json has its texture, else `fallback` (variants Helper 3 may or may not have drawn).</summary>
        static string SignOr(string id, string fallback)
        {
            SignInfo s;
            return s_signs != null && s_signs.TryGetValue(id, out s) && s.tex != null ? id : fallback;
        }
        static bool HasSign(string id) { return SignOr(id, null) != null; }

        static Vector2 SignSize(string id)
        {
            SignInfo s; Vector2 sz;
            if (s_signs != null && s_signs.TryGetValue(id, out s) && s.w > 0.01f && s.h > 0.01f) sz = new Vector2(s.w, s.h);
            else sz = FallbackSize(id);
            var mx = MaxSize(id);
            float k = Mathf.Min(1f, Mathf.Min(mx.x / sz.x, mx.y / sz.y));
            return sz * k;
        }

        /// <summary>Material key for a sign id (registered on first use): its PNG (cutout when the PNG has alpha, emissive when the
        /// json says so), or the grey "missing" look with one warning.</summary>
        static string SignMat(string id)
        {
            string key = "Sign_" + id;
            if (s_matTable.ContainsKey(key)) return key;
            SignInfo s;
            if (s_signs.TryGetValue(id, out s) && s.tex != null)
            {
                var ti = AssetImporter.GetAtPath(s.path) as TextureImporter;
                bool alpha = ti != null && ti.DoesSourceTextureHaveAlpha();
                s_matTable[key] = new MatSpec
                {
                    color = s.emissive ? Color.white * (id.StartsWith("front_") ? 0.28f : WhiteBoard(id) ? 0.45f : 0.6f) : Color.white, smooth = 0.25f, texAsset = s.tex, tile = 1f, cutout = alpha,
                    emissive = s.emissive, emission = Color.white * (WhiteBoard(id) ? BoardEmission : SignEmission), bakedEmissive = s.emissive,
                };
            }
            else
            {
                if (s_signWarned.Add(id))
                    Warn("sign '" + id + "' " + (s == null ? "not in signs.json" : "texture missing at " + s.path) + ": grey quad " + F2(SignSize(id).x) + " x " + F2(SignSize(id).y) + " m");
                key = "SignMissing";
            }
            return key;
        }

        static MB SignBatch(string id)
        {
            MB mb;
            if (!s_signBatches.TryGetValue(id, out mb)) { mb = new MB("Sign_" + id); s_signBatches[id] = mb; }
            return mb;
        }

        /// <summary>Upright sign quad centred at c, facing `normal` (the reader stands on the normal side), text upright.</summary>
        static void SignWall(string id, Vector3 c, Vector3 normal)
        {
            var sz = SignSize(id); var n = normal.normalized;
            var up = Mathf.Abs(n.y) > 0.9f ? Vector3.forward : Vector3.up;
            var r = Vector3.Cross(up, -n).normalized * (sz.x * 0.5f);
            var u = Vector3.Cross(-n, r).normalized * (sz.y * 0.5f);
            if (Vector3.Dot(u, up) < 0f) u = -u;
            SignBatch(id).QuadUV(c - r - u, c - r + u, c + r + u, c + r - u, new Vector2(0f, 0f), new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(1f, 0f), SignMat(id));
        }

        /// <summary>Floor sign (car-stop marks) centred at c, readable by someone standing on it facing `topDir`.</summary>
        static void SignFloor(string id, Vector3 c, Vector3 topDir)
        {
            var sz = SignSize(id); var f = new Vector3(topDir.x, 0f, topDir.z).normalized;
            var r = Vector3.Cross(Vector3.up, f) * (sz.x * 0.5f); var v = f * (sz.y * 0.5f);
            SignBatch(id).QuadUV(c - r - v, c - r + v, c + r + v, c + r - v, new Vector2(0f, 0f), new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(1f, 0f), SignMat(id));
        }

        /// <summary>The signs that hang in the halls are not in the pictures of the reflection probes. A box-projected probe takes all it sees for painted on its box,
        /// so a yellow sign half a metre under the ceiling lay as a yellow sheet on the polished floor and moved with the player (FR-741).</summary>
        static void Unmirrored(GameObject go, string id)
        {
            if (go != null && (id.StartsWith("exit_", StringComparison.Ordinal) || id == "gates" || id.StartsWith("stairs_track_", StringComparison.Ordinal)))
                GameObjectUtility.SetStaticEditorFlags(go, GameObjectUtility.GetStaticEditorFlags(go) & ~StaticEditorFlags.ReflectionProbeStatic);
        }

        static void EmitSigns(Transform parent)
        {
            int quads = 0;
            foreach (var kv in s_signBatches) { quads += kv.Value.v.Count / 4; Unmirrored(Emit(kv.Value, parent), kv.Key); }
            Log("signs: " + s_signBatches.Count + " sign ids, " + quads + " quads (" + s_signWarned.Count + " as grey placeholders)");
        }
    }
}
