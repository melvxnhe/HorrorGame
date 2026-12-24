// lightmap_uv: no light from one chart into the next (C5A-4, DECISIONS FR-613). The picture reads one texel beyond the edge of a chart and the baker spreads
// every chart by one, so two charts need two texels between them at the density of TexelTable (IwWorldBuilder.LightmapScale.cs), which this reads from the source.
// Every file GapFor names needs a row there: without one nothing makes up for the larger page, and the poles had 0.9 texels where this test said 2.5 (R8-2, FR-648).
using System; using System.Collections.Generic; using System.Globalization; using System.IO; using System.Linq; using System.Text.RegularExpressions; using UnityEngine;

namespace Iwatsuki.EditorTools
{
    /// <summary>Stands in for the world builder: the first number of the first row of its table that fits, 0 when none does.</summary>
    static class IwWorldBuilder
    {
        public static string source;
        public static float NearDensity(string file) { float d = Row(file); return d > 0f ? d : 1.5f; }
        public static float Row(string file)
        {
            foreach (Match m in Regex.Matches(source, "Row\\(\"([A-Za-z_]+)\", ([0-9.]+)f")) if (file.StartsWith(m.Groups[1].Value, StringComparison.Ordinal)) return float.Parse(m.Groups[2].Value, CultureInfo.InvariantCulture);
            return 0f;
        }
    }

    static class Program
    {
        /// <summary>Boxes of many sizes, turned by 20 degrees: every side is a plane of its own, so four corners = one chart (or a line without texels).</summary>
        static void House(System.Random r, List<Vector3> p, List<int> t)
        {
            float c = 0.94f, s = 0.342f;
            for (int k = 0; k < 14; k++)
            {
                var o = new Vector3(k * 30f, 0f, 0f); float x = 0.3f + 9f * (float)r.NextDouble(), y = 0.3f + 6f * (float)r.NextDouble(), z = 0.3f + 9f * (float)r.NextDouble();
                var v = new Vector3[8]; for (int i = 0; i < 8; i++) { float a = (i & 1) * x, b = (i >> 2 & 1) * z; v[i] = o + new Vector3(a * c - b * s, (i >> 1 & 1) * y, a * s + b * c); }
                foreach (var q in new[] { new[] { 0, 2, 3, 1 }, new[] { 4, 5, 7, 6 }, new[] { 0, 4, 6, 2 }, new[] { 1, 3, 7, 5 }, new[] { 2, 6, 7, 3 }, new[] { 0, 1, 5, 4 } })
                { int n = p.Count; foreach (int i in q) p.Add(v[i]); t.AddRange(new[] { n, n + 1, n + 2, n, n + 2, n + 3 }); }
            }
        }

        static int Main(string[] a)
        {
            IwWorldBuilder.source = File.ReadAllText(a[0]); int bad = 0;
            // the files as GapFor lists them (houses far off have 2 m at a coarse density: nobody comes near)
            string gapFor = Regex.Match(File.ReadAllText(a[1]), "float GapFor\\(.*?\\n        \\}", RegexOptions.Singleline).Value;
            var files = Regex.Matches(gapFor, "\"([A-Z][A-Za-z]*_[A-Za-z_]*)\"").Cast<Match>().Select(m => m.Groups[1].Value).Where(f => f != "Bldg_Backdrop").Distinct().ToList();
            if (files.Count < 7) { Console.WriteLine("FAIL GapFor: " + files.Count + " files found in the source, 7 or more expected"); bad++; }
            foreach (string file in files)
            {
                if (IwWorldBuilder.Row(file) <= 0f) { Console.WriteLine("FAIL " + file + ": no row in TexelTable, so its density is not made up for the gaps on its page"); bad++; continue; }
                var p = new List<Vector3>(); var t = new List<int>(); House(new System.Random(7), p, t); IwLightmapUv.Stats st; float gap = IwLightmapUv.GapFor(file);
                var uv = IwLightmapUv.Layout(p.ToArray(), t.ToArray(), gap, out st); var box = new List<Rect>();
                for (int i = 0; i < uv.Length; i += 6)
                {
                    var q = uv.Skip(i).Take(6).Select(u => u * st.side).ToArray(); var b = Rect.MinMaxRect(q.Min(u => u.x), q.Min(u => u.y), q.Max(u => u.x), q.Max(u => u.y));
                    if (b.width > 1e-3f && b.height > 1e-3f) box.Add(b);
                }
                float least = float.MaxValue;
                for (int i = 0; i < box.Count; i++) for (int j = 0; j < i; j++)
                {
                    float dx = Math.Max(box[i].xMin - box[j].xMax, box[j].xMin - box[i].xMax), dy = Math.Max(box[i].yMin - box[j].yMax, box[j].yMin - box[i].yMax); least = Math.Min(least, Math.Max(dx, dy));
                }
                float texels = least * IwWorldBuilder.NearDensity(file); bool ok = box.Count > 60 && texels >= 2f; if (!ok) bad++;
                Console.WriteLine((ok ? "PASS " : "FAIL ") + file + ": " + box.Count + " charts, nearest two " + texels.ToString("F2", CultureInfo.InvariantCulture) + " texels apart (at least 2)");
            }
            Console.WriteLine("lightmap_uv: " + (bad == 0 ? "PASS" : bad + " FAIL")); return bad == 0 ? 0 : 1;
        }
    }
}
