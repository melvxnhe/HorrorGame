// StationBuilder.Art.cs  -  the pictures of Tools/world/station/station_art.py (graphics loop r1, IN-8, IN-16): one atlas for everything drawn
// (posters, maps, timetables, ticket machine pages, gate arrows, bins, closed kiosk) with its own emission picture, so all of it is
// two materials: ArtLit (glows as strong as its emission picture says) and ArtFlat (paper and painted steel). Sizes and rectangles: art.json.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Iwatsuki.EditorTools;
using UnityEditor;
using UnityEngine;

namespace Game.EditorTools
{
    /// <summary>Import settings of Assets/Iwatsuki/Station/Art (its files are outside IwImportRules' folder).</summary>
    public class StationArtImport : AssetPostprocessor
    {
        void OnPreprocessTexture()
        {
            if (!assetPath.Replace('\\', '/').StartsWith(StationBuilder.ArtDir + "/", StringComparison.Ordinal)) return;
            var ti = (TextureImporter)assetImporter; string file = Path.GetFileNameWithoutExtension(assetPath);
            bool normal = file.EndsWith("_Normal", StringComparison.Ordinal), gloss = file.EndsWith("_Gloss", StringComparison.Ordinal), tiles = file.StartsWith("T_", StringComparison.Ordinal);
            ti.textureType = normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
            ti.sRGBTexture = !normal && !gloss; ti.alphaSource = gloss || file == "T_HallWall_Color" || file == "T_ShellHall_Color" || file == "BikeCards" || file.StartsWith("PlazaWear", StringComparison.Ordinal) ? TextureImporterAlphaSource.FromInput : TextureImporterAlphaSource.None;
            ti.filterMode = tiles ? FilterMode.Bilinear : FilterMode.Trilinear; ti.mipmapEnabled = true; ti.wrapMode = tiles ? TextureWrapMode.Repeat : TextureWrapMode.Clamp;
            if (file == "BikeCards") { ti.mipMapsPreserveCoverage = true; ti.alphaTestReferenceValue = 0.5f; }                // spokes and tubes stay as wide in the distance
            ti.anisoLevel = 4; ti.maxTextureSize = 2048; ti.isReadable = file == "CarArt";
            ti.textureCompression = tiles ? TextureImporterCompression.Compressed : TextureImporterCompression.CompressedHQ;     // letters: BC7
        }
    }

    public static partial class StationBuilder
    {
        public const string ArtDir = "Assets/Iwatsuki/Station/Art";

        sealed class ArtItem { public Rect uv; public Vector2 size; }
        static Dictionary<string, ArtItem> s_art;

        static Texture2D ArtTex(string file)
        {
            var t = AssetDatabase.LoadAssetAtPath<Texture2D>(ArtDir + "/" + file + ".png");
            if (t == null) Warn("picture missing: " + ArtDir + "/" + file + ".png (Tools/world/station/station_art.py)");
            return t;
        }

        /// <summary>uv rectangle and size of the pictures of one atlas ("StationArt", "CarArt").</summary>
        static Dictionary<string, ArtItem> LoadArt(string atlas)
        {
            var d = new Dictionary<string, ArtItem>();
            foreach (var o in IwJson.A(IwJson.Parse(File.ReadAllText(ArtDir + "/art.json"))))
            {
                var a = IwJson.O(o); if (IwJson.S(a, "atlas") != atlas) continue;
                float W = IwJson.F(a, "w"), H = IwJson.F(a, "h");
                foreach (var q in IwJson.A(a, "items"))
                {
                    var i = IwJson.O(q); float x = IwJson.F(i, "x"), y = IwJson.F(i, "y"), w = IwJson.F(i, "w"), h = IwJson.F(i, "h");
                    d[IwJson.S(i, "id")] = new ArtItem { uv = new Rect(x / W, 1f - (y + h) / H, w / W, h / H), size = new Vector2(IwJson.F(i, "wm"), IwJson.F(i, "hm")) };
                }
            }
            return d;
        }
        /// <summary>uv rectangles of the car's pictures (CarriageBuilder).</summary>
        public static Dictionary<string, Rect> CarArtRects() { return ArtRects("CarArt"); }
        public static Dictionary<string, Rect> StationArtRects() { return ArtRects("StationArt"); }
        static Dictionary<string, Rect> ArtRects(string atlas)
        {
            var r = new Dictionary<string, Rect>(); foreach (var kv in LoadArt(atlas)) r[kv.Key] = kv.Value.uv; return r;
        }

        /// <summary>The maps of the atlas: id -> the station that is 当駅 / 現在地 on it (RailTests).</summary>
        public static Dictionary<string, string> MapStations()
        {
            var d = new Dictionary<string, string>();
            foreach (var o in IwJson.A(IwJson.Parse(File.ReadAllText(ArtDir + "/art.json")))) { var here = IwJson.O(IwJson.O(o), "here"); if (here != null) foreach (var kv in here) d[kv.Key] = (string)kv.Value; }
            return d;
        }

        static void ArtMaterials(Dictionary<string, MatSpec> t)
        {
            s_art = LoadArt("StationArt"); s_glows = new List<Glow>();               // called once per build (MatTable)
            var page = ArtTex("StationArt");
            // the paper of a lit frame is darker than its glow: lamp light on top of the emission burned the white out
            t["ArtLit"] = new MatSpec { color = new Color(0.45f, 0.45f, 0.45f), smooth = 0.6f, texAsset = page, emissive = true, emission = Color.white, glow = ArtTex("StationArt_Emission") };
            t["ArtLitDim"] = new MatSpec { color = t["ArtLit"].color, smooth = 0.6f, texAsset = page, emissive = true, emission = Color.white * 0.55f, glow = t["ArtLit"].glow };      // the map before the station: less light than the station's name (FR-743)
            t["ArtFlat"] = new MatSpec { color = new Color(0.88f, 0.88f, 0.88f), smooth = 0.35f, texAsset = page };
        }

        /// <summary>Plain painted parts (no picture of their own) share the material ArtFlat: station_art.py puts a patch "sw_(key)" of every such
        /// colour of the material tables into the atlas. One draw call for the frames, posts and boxes of a mesh instead of one per colour.</summary>
        static void FlatColours(MB mb)
        {
            var flat = mb.Keys.Where(k => s_art.ContainsKey("sw_" + k) && !IsWorn(k)).ToArray();
            if (flat.Length + (mb.Keys.Contains("ArtFlat") ? 1 : 0) < 2) return;                       // nothing to win
            foreach (var k in flat) mb.Recolour(k, "ArtFlat", s_art["sw_" + k].uv.center);
        }

        static Vector2 ArtSize(string id) { return s_art[id].size; }

        /// <summary>A picture in the frame (p, r) of its object, centred at lc, facing the object's front (local -z).</summary>
        static void ArtQuad(MB mb, Vector3 p, Quaternion r, Vector3 lc, string id, string mat = "ArtLit", float w = 0f, float h = 0f)
        {
            ArtItem a; if (!s_art.TryGetValue(id, out a)) { Warn("no picture '" + id + "' in art.json"); return; }
            if (w <= 0f) w = a.size.x; if (h <= 0f) h = a.size.y;
            Func<float, float, Vector3> P = (x, y) => p + r * (lc + new Vector3(x * w, y * h, 0f));
            mb.QuadUV(P(-0.5f, -0.5f), P(-0.5f, 0.5f), P(0.5f, 0.5f), P(0.5f, -0.5f), new Vector2(a.uv.xMin, a.uv.yMin), new Vector2(a.uv.xMin, a.uv.yMax), new Vector2(a.uv.xMax, a.uv.yMax), new Vector2(a.uv.xMax, a.uv.yMin), mat);
        }

        /// <summary>A part of a picture (`part` in 0..1 of it), w x h metres, facing the object's front (local -z).</summary>
        static void ArtPart(MB mb, Vector3 p, Quaternion r, Vector3 lc, string id, Rect part, string mat, float w, float h)
        {
            ArtItem a; if (!s_art.TryGetValue(id, out a)) { Warn("no picture '" + id + "' in art.json"); return; }
            Func<float, float, Vector3> P = (x, y) => p + r * (lc + new Vector3(x * w, y * h, 0f)); Func<float, float, Vector2> T = (x, y) => new Vector2(a.uv.x + a.uv.width * x, a.uv.y + a.uv.height * y);
            mb.QuadUV(P(-0.5f, -0.5f), P(-0.5f, 0.5f), P(0.5f, 0.5f), P(0.5f, -0.5f), T(part.xMin, part.yMin), T(part.xMin, part.yMax), T(part.xMax, part.yMax), T(part.xMax, part.yMin), mat);
        }
    }
}
