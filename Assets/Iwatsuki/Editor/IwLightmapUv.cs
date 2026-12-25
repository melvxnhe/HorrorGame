// IwLightmapUv.cs  -  the lightmap UVs of buildings and block walls (graphics loop r1, LI-14 / ST-3; DECISIONS FR-186).
// Unity's unwrap gives every facet a chart of its own with a gap round it: a block wall object has 4000 facets of 0.03 m2 (blocks, coping, frames),
// so of 4 texels per metre only 0.2 arrived on the wall, and corners, eaves and lamp light had no shape there. Here:
//   piece     facets that join and look the same way
//   sheet     large pieces of (nearly) one plane, side by side, never one over the other: one chart, drawn to scale from the front
//   follower  thin and small pieces (sides of frames, joints, coping edges, pipes): no texels, they read the light of the sheet they sit on
// Runs in the import of the FBX (IwImportRules.OnPostprocessModel), so a rebuilt chunk needs nothing else.
using System;
using System.Collections.Generic;
using UnityEngine;

namespace Iwatsuki.EditorTools
{
    public static class IwLightmapUv
    {
        const float Cell = 0.15f;       // raster of the overlap test (m)
        const float Reach = 0.6f;       // pieces closer than this share a sheet
        const float Layer = 0.4f;       // depth of a sheet: windows, doors and signs lie in the plane of their wall
        const float ThinWidth = 0.18f, SmallArea = 0.08f;   // narrower or smaller: follower

        const float GapTexels = 2.5f;   // between two charts (FR-613): the picture reads one texel beyond the edge of a chart, and the baker spreads each chart by one

        /// <summary>Metres between two charts for a file this layout is made for, 0 for all others: GapTexels at the density the file has near a walk route
        /// (TexelTable in IwWorldBuilder.LightmapScale.cs; after a change there raise IwImportRules.Version).</summary>
        public static float GapFor(string file)
        {
            if (file.StartsWith("Bldg_Backdrop", StringComparison.Ordinal)) return 2f;
            return file.StartsWith("Bldg_", StringComparison.Ordinal) || Array.IndexOf(new[] { "Nature_Shrine", "Streets_Walls", "Streets_Poles", "Streets_Lamps", "Streets_Railway", "Nature_Mound" }, file) >= 0
                ? GapTexels / IwWorldBuilder.NearDensity(file) : 0f;
        }

        class Piece { public List<int> tris = new List<int>(); public float area, diag; public Vector3 n, c; }
        class Sheet
        {
            public Vector3 n, a, b, o; public HashSet<long> cells = new HashSet<long>(); public Vector2 lo, hi; public float scale = 1f;
            public Vector2 at; public bool turned;
            public Vector2 Flat(Vector3 p) { return new Vector2(Vector3.Dot(p, a), Vector3.Dot(p, b)); }
            public Vector2 Page(Vector2 q) { q = new Vector2(q.x - lo.x, q.y - lo.y) * scale; return turned ? new Vector2(at.x + (hi.y - lo.y) * scale - q.y, at.y + q.x) : at + q; }
            public Vector2 Size { get { var s = (hi - lo) * scale; return turned ? new Vector2(s.y, s.x) : s; } }
        }

        public struct Stats { public int tris, pieces, sheets, followers, vertices, before; public float area, page, side; public override string ToString() {
            return tris + " facets, " + pieces + " pieces, " + sheets + " charts, " + followers + " followers, " + area.ToString("F0") + " m2 on a page of " + page.ToString("F0") + " m2"; } }

        static long Key(int x, int y) { return ((long)x << 32) ^ (uint)y; }
        static int Find(int[] up, int i) { while (up[i] != i) { up[i] = up[up[i]]; i = up[i]; } return i; }

        /// <summary>UV per triangle corner (0..1). p: metres, y up; gap: metres between two charts; inset: followers stay this far (metres) inside the chart of their
        /// host, so that they never read past its edge (FR-682; 0: as laid out for the town, whose files are not imported again).</summary>
        public static Vector2[] Layout(Vector3[] p, int[] tri, float gap, out Stats st, float inset = 0f)
        {
            int nt = tri.Length / 3; st = new Stats { tris = nt };
            var weld = new int[p.Length]; var seen = new Dictionary<Vector3Int, int>();
            float ground = float.MaxValue;
            for (int i = 0; i < p.Length; i++)
            {
                var k = new Vector3Int((int)Math.Round(p[i].x * 500f), (int)Math.Round(p[i].y * 500f), (int)Math.Round(p[i].z * 500f)); int j;
                if (!seen.TryGetValue(k, out j)) seen[k] = j = i; weld[i] = j; ground = Math.Min(ground, p[i].y);
            }
            var n = new Vector3[nt]; var ar = new float[nt]; double sx = 0, sy = 0;
            for (int t = 0; t < nt; t++)
            {
                var x = Vector3.Cross(p[tri[3 * t + 1]] - p[tri[3 * t]], p[tri[3 * t + 2]] - p[tri[3 * t]]); float m = x.magnitude; ar[t] = m * 0.5f; st.area += ar[t];
                n[t] = m > 1e-9f ? x / m : Vector3.up;
                if (Math.Abs(n[t].y) < 0.5f) { double w = 4.0 * Math.Atan2(n[t].z, n[t].x); sx += ar[t] * Math.Cos(w); sy += ar[t] * Math.Sin(w); }
            }
            double yaw = Math.Atan2(sy, sx) / 4.0; var main = new Vector3((float)Math.Cos(yaw), 0f, (float)Math.Sin(yaw)); var side = new Vector3(-main.z, 0f, main.x);
            var cls = new int[nt];
            for (int t = 0; t < nt; t++)
            {
                if (n[t].y > 0.5f) cls[t] = 0; else if (n[t].y < -0.5f) cls[t] = 1;
                else { float u = Vector3.Dot(n[t], main), v = Vector3.Dot(n[t], side); cls[t] = Math.Abs(u) > Math.Abs(v) ? (u > 0f ? 2 : 3) : (v > 0f ? 4 : 5); }
            }
            // pieces
            var up = new int[nt]; for (int t = 0; t < nt; t++) up[t] = t;
            var edge = new Dictionary<long, List<int>>();
            for (int t = 0; t < nt; t++) for (int e = 0; e < 3; e++)
            {
                int a = weld[tri[3 * t + e]], b = weld[tri[3 * t + (e + 1) % 3]]; if (a == b) continue; long k = a < b ? Key(a, b) : Key(b, a); List<int> l;
                if (!edge.TryGetValue(k, out l)) edge[k] = l = new List<int>(2);
                foreach (int o in l) { float d = Vector3.Dot(n[t], n[o]); if (d > 0.9994f || d > 0.82f && cls[t] == cls[o]) up[Find(up, t)] = Find(up, o); }
                l.Add(t);
            }
            var byRoot = new Dictionary<int, Piece>(); var pieces = new List<Piece>();
            for (int t = 0; t < nt; t++) { int r = Find(up, t); Piece q; if (!byRoot.TryGetValue(r, out q)) { byRoot[r] = q = new Piece(); pieces.Add(q); } q.tris.Add(t); }
            foreach (var q in pieces)
            {
                Vector3 lo = Vector3.one * 1e9f, hi = -lo;
                foreach (int t in q.tris)
                {
                    q.area += ar[t]; q.n += n[t] * ar[t];
                    for (int e = 0; e < 3; e++) { var x = p[tri[3 * t + e]]; q.c += x * (ar[t] / 3f); lo = Vector3.Min(lo, x); hi = Vector3.Max(hi, x); }
                }
                q.c = q.area > 1e-8f ? q.c / q.area : (lo + hi) * 0.5f; q.diag = (hi - lo).magnitude; float m = q.n.magnitude; q.n = m > 1e-9f ? q.n / m : Vector3.up;
            }
            pieces.Sort((x, y) => x.area != y.area ? y.area.CompareTo(x.area) : x.tris[0].CompareTo(y.tris[0]));
            st.pieces = pieces.Count;

            // sheets
            var sheets = new List<Sheet>(); var host = new Dictionary<Piece, Sheet>(); var rest = new List<Piece>(); var cells = new List<long>();
            foreach (var q in pieces)
            {
                if (q.area < SmallArea || q.area < ThinWidth * q.diag) { rest.Add(q); continue; }
                Sheet home = null;
                foreach (var s in sheets)
                {
                    if (Vector3.Dot(s.n, q.n) < 0.9976f || Math.Abs(Vector3.Dot(s.n, q.c - s.o)) > Layer) continue;
                    Vector2 lo, hi; Box(p, tri, q, s, out lo, out hi);
                    if (lo.x > s.hi.x + Reach || lo.y > s.hi.y + Reach || hi.x < s.lo.x - Reach || hi.y < s.lo.y - Reach) continue;
                    Raster(p, tri, q, s, cells); if (cells.Count == 0) continue;
                    int over = 0; foreach (long k in cells) if (s.cells.Contains(k)) over++;
                    if (over > 0.04f * cells.Count || !Near(s, cells)) continue;
                    Take(s, lo, hi, cells); home = s; break;
                }
                if (home == null) { home = NewSheet(p, tri, q, main, ground, cells); sheets.Add(home); }
                host[q] = home;
            }
            // followers
            var line = new Dictionary<Piece, Vector2[]>();        // centre, direction on the host
            foreach (var q in rest)
            {
                Sheet best = null; float score = float.MaxValue, far = 0f;
                foreach (var s in sheets)
                {
                    float d = Math.Abs(Vector3.Dot(s.n, q.c - s.o)); if (d > score) continue;
                    var f = s.Flat(q.c); float dx = Math.Max(Math.Max(s.lo.x - f.x, f.x - s.hi.x), 0f), dy = Math.Max(Math.Max(s.lo.y - f.y, f.y - s.hi.y), 0f);
                    float g = d + (float)Math.Sqrt(dx * dx + dy * dy), w = g + 0.25f * (1f - Vector3.Dot(s.n, q.n)); if (w < score) { score = w; best = s; far = g; }
                }
                if (best == null || far > 0.8f && q.area > 0.02f) { best = NewSheet(p, tri, q, main, ground, cells); sheets.Add(best); host[q] = best; continue; }
                st.followers++; host[q] = best; line[q] = Line(p, tri, q, best);
            }
            st.sheets = sheets.Count;

            // page: rows of falling height, the width that gives the smallest page (the baker packs the used rectangle, it need not be square)
            foreach (var s in sheets) s.turned = s.hi.y - s.lo.y > s.hi.x - s.lo.x;
            var order = new List<Sheet>(sheets); order.Sort((x, y) => y.Size.y.CompareTo(x.Size.y));
            float widest = 0f, need = 0f; foreach (var s in order) { widest = Math.Max(widest, s.Size.x); need += (s.Size.x + gap) * (s.Size.y + gap); }
            float least = float.MaxValue, wide = widest;
            for (int i = 0; i <= 30; i++) { float w = Math.Max(widest, (float)Math.Sqrt(need) * (0.9f + 0.03f * i)), h = Rows(order, w, gap); if (w * h < least * 0.995f) { least = w * h; wide = w; } }
            st.side = Math.Max(wide, Rows(order, wide, gap)) + 1e-3f; st.page = least;

            var uv = new Vector2[tri.Length];
            foreach (var q in pieces)
            {
                var s = host[q]; Vector2[] l; bool follow = line.TryGetValue(q, out l);
                foreach (int t in q.tris) for (int e = 0; e < 3; e++)
                {
                    var f = s.Flat(p[tri[3 * t + e]]); if (follow) f = l[0] + l[1] * Mathf.Clamp(Vector2.Dot(f - l[2], l[1]), l[3].x, l[3].y);
                    if (follow && inset > 0f) f = Inside(s, f, inset);
                    uv[3 * t + e] = s.Page(f) / st.side;
                }
            }
            return uv;
        }

        static float Rows(List<Sheet> order, float wide, float gap)
        {
            // each row keeps filling the space above its low charts: a second and third chart stand on a lower one when they fit
            float y = 0f; int i = 0; var done = new bool[order.Count]; int left = order.Count;
            while (left > 0)
            {
                while (done[i]) i++;
                float h = order[i].Size.y, x = 0f;
                for (int j = i; j < order.Count && x < wide; j++)
                {
                    if (done[j] || x > 0f && x + order[j].Size.x > wide + 1e-3f) continue;
                    order[j].at = new Vector2(x, y); done[j] = true; left--; float w = order[j].Size.x, top = order[j].Size.y + gap;
                    for (int k = j + 1; k < order.Count && top < h; k++)
                    {
                        if (done[k] || order[k].Size.x > w + 1e-3f || top + order[k].Size.y > h + 1e-3f) continue;
                        order[k].at = new Vector2(x, y + top); done[k] = true; left--; top += order[k].Size.y + gap;
                    }
                    x += w + gap;
                }
                y += h + gap;
            }
            return y - gap;
        }

        static void Box(Vector3[] p, int[] tri, Piece q, Sheet s, out Vector2 lo, out Vector2 hi)
        {
            lo = new Vector2(1e9f, 1e9f); hi = -lo;
            foreach (int t in q.tris) for (int e = 0; e < 3; e++) { var f = s.Flat(p[tri[3 * t + e]]); lo = Vector2.Min(lo, f); hi = Vector2.Max(hi, f); }
        }

        /// <summary>Cells whose centre lies in the piece, seen along the normal of the sheet.</summary>
        static void Raster(Vector3[] p, int[] tri, Piece q, Sheet s, List<long> cells)
        {
            cells.Clear();
            foreach (int t in q.tris)
            {
                Vector2 a = s.Flat(p[tri[3 * t]]) / Cell, b = s.Flat(p[tri[3 * t + 1]]) / Cell, c = s.Flat(p[tri[3 * t + 2]]) / Cell;
                float d = (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x); if (Math.Abs(d) < 1e-6f) continue;
                int x0 = (int)Math.Ceiling(Math.Min(a.x, Math.Min(b.x, c.x)) - 0.5f), x1 = (int)Math.Floor(Math.Max(a.x, Math.Max(b.x, c.x)) - 0.5f);
                int y0 = (int)Math.Ceiling(Math.Min(a.y, Math.Min(b.y, c.y)) - 0.5f), y1 = (int)Math.Floor(Math.Max(a.y, Math.Max(b.y, c.y)) - 0.5f);
                for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++)
                {
                    float px = x + 0.5f - a.x, py = y + 0.5f - a.y, u = (px * (c.y - a.y) - py * (c.x - a.x)) / d, v = (py * (b.x - a.x) - px * (b.y - a.y)) / d;
                    if (u >= 0f && v >= 0f && u + v < 1f) cells.Add(Key(x, y));
                }
            }
        }

        static bool Near(Sheet s, List<long> cells)
        {
            int r = (int)Math.Round(Reach / Cell);
            foreach (long k in cells)
            {
                int x = (int)(k >> 32), y = (int)(uint)k;
                for (int d = 1; d <= r; d++) if (s.cells.Contains(Key(x + d, y)) || s.cells.Contains(Key(x - d, y)) || s.cells.Contains(Key(x, y + d)) || s.cells.Contains(Key(x, y - d))) return true;
            }
            return false;
        }

        static void Take(Sheet s, Vector2 lo, Vector2 hi, List<long> cells) { s.lo = Vector2.Min(s.lo, lo); s.hi = Vector2.Max(s.hi, hi); foreach (long k in cells) s.cells.Add(k); }

        static Sheet NewSheet(Vector3[] p, int[] tri, Piece q, Vector3 main, float ground, List<long> cells)
        {
            var s = new Sheet { n = q.n, o = q.c, lo = new Vector2(1e9f, 1e9f), hi = new Vector2(-1e9f, -1e9f) };
            bool flat = Math.Abs(q.n.y) > 0.5f; s.a = Vector3.Cross(flat ? main : Vector3.up, s.n).normalized; s.b = Vector3.Cross(s.n, s.a);
            Vector2 lo, hi; Box(p, tri, q, s, out lo, out hi);
            if (flat)                                               // along the edge that gives the smallest rectangle: tops and feet of slanting walls
            {
                float least = (hi.x - lo.x) * (hi.y - lo.y);
                for (int i = 0; i < Math.Min(q.tris.Count, 12); i++) for (int e = 0; e < 3; e++)
                {
                    int t = 3 * q.tris[i]; var d = p[tri[t + (e + 1) % 3]] - p[tri[t + e]]; d -= s.n * Vector3.Dot(d, s.n); if (d.magnitude < 0.3f) continue;
                    var a = s.a; var b = s.b; s.a = d.normalized; s.b = Vector3.Cross(s.n, s.a); Vector2 l, h; Box(p, tri, q, s, out l, out h); float m = (h.x - l.x) * (h.y - l.y);
                    if (m < least * 0.99f) { least = m; lo = l; hi = h; } else { s.a = a; s.b = b; }
                }
            }
            // roofs, undersides and upper floors are seen from further away: half the texels
            if (flat && q.c.y > ground + 3.2f || q.n.y < -0.5f || !flat && q.c.y > ground + 7f) s.scale = 0.5f;
            Raster(p, tri, q, s, cells); Take(s, lo, hi, cells); return s;
        }

        /// <summary>A follower lies on its host as a line without width (no texels): point on the host, direction, centre of the piece, range.</summary>
        static Vector2[] Line(Vector3[] p, int[] tri, Piece q, Sheet s)
        {
            var c = s.Flat(q.c); float xx = 0f, xy = 0f, yy = 0f;
            foreach (int t in q.tris) for (int e = 0; e < 3; e++) { var d = s.Flat(p[tri[3 * t + e]]) - c; xx += d.x * d.x; xy += d.x * d.y; yy += d.y * d.y; }
            float w = 0.5f * (float)Math.Atan2(2f * xy, xx - yy); var dir = new Vector2((float)Math.Cos(w), (float)Math.Sin(w)); float lo = 0f, hi = 0f;
            foreach (int t in q.tris) for (int e = 0; e < 3; e++) { float d = Vector2.Dot(s.Flat(p[tri[3 * t + e]]) - c, dir); lo = Math.Min(lo, d); hi = Math.Max(hi, d); }
            var at = Vector2.Max(s.lo, Vector2.Min(s.hi, c));
            int cx = (int)Math.Floor(at.x / Cell), cy = (int)Math.Floor(at.y / Cell); float best = float.MaxValue; var hit = at;
            for (int r = 0; r <= 6 && best > r * r; r++) for (int y = -r; y <= r; y++) for (int x = -r; x <= r; x++)
                if (Math.Max(Math.Abs(x), Math.Abs(y)) == r && x * x + y * y < best && s.cells.Contains(Key(cx + x, cy + y))) { best = x * x + y * y; hit = new Vector2(cx + x + 0.5f, cy + y + 0.5f) * Cell; }
            // keep the line on the chart
            while (hi > 0.05f && !In(s, hit + dir * hi)) hi *= 0.8f; while (lo < -0.05f && !In(s, hit + dir * lo)) lo *= 0.8f;
            return new[] { hit, dir, c, new Vector2(lo, hi) };
        }
        /// <summary>The point moved to at least `inset` metres of the page inside the chart; a chart narrower than that: its middle line.</summary>
        static Vector2 Inside(Sheet s, Vector2 q, float inset)
        {
            var d = (s.hi - s.lo) * 0.5f; float m = inset / s.scale; d = new Vector2(Mathf.Min(m, d.x), Mathf.Min(m, d.y));
            return Vector2.Max(s.lo + d, Vector2.Min(s.hi - d, q));
        }
        static bool In(Sheet s, Vector2 q) { return q.x >= s.lo.x && q.y >= s.lo.y && q.x <= s.hi.x && q.y <= s.hi.y; }

        /// <summary>Writes the layout into the second UV channel of a mesh; vertices on the border of two charts are doubled.</summary>
        public static Stats Apply(Mesh mesh, Matrix4x4 toMetres, float gap, float inset = 0f)
        {
            var v = mesh.vertices; var p = new Vector3[v.Length]; for (int i = 0; i < v.Length; i++) p[i] = toMetres.MultiplyPoint3x4(v[i]);
            var tris = new List<int>(); var start = new int[mesh.subMeshCount + 1];
            for (int s = 0; s < mesh.subMeshCount; s++) { tris.AddRange(mesh.GetTriangles(s)); start[s + 1] = tris.Count; }
            Stats st; var uv = Layout(p, tris.ToArray(), gap, out st, inset);
            // the first chart that uses a vertex keeps it, the next ones get copies at the end; never fewer vertices than before, and no Clear(): that
            // empties a mesh that is not readable for good
            var from = new List<int>(); var light = new List<Vector2>(); var used = new bool[v.Length]; for (int i = 0; i < v.Length; i++) { from.Add(i); light.Add(Vector2.zero); }
            var made = new Dictionary<KeyValuePair<int, Vector2>, int>(); var idx = new int[tris.Count];
            for (int i = 0; i < idx.Length; i++)
            {
                var k = new KeyValuePair<int, Vector2>(tris[i], uv[i]); int j;
                if (!made.TryGetValue(k, out j))
                {
                    if (!used[tris[i]]) { j = tris[i]; used[j] = true; light[j] = uv[i]; } else { j = from.Count; from.Add(tris[i]); light.Add(uv[i]); }
                    made[k] = j;
                }
                idx[i] = j;
            }
            var nor = mesh.normals; var tan = mesh.tangents; var col = mesh.colors32; var uv0 = mesh.uv; var uv2 = mesh.uv3;      // uv3 = TEXCOORD2: the sides of small parts (Iwatsuki/House Part)
            if (from.Count > 65535 && mesh.indexFormat == UnityEngine.Rendering.IndexFormat.UInt16) mesh.indexFormat = UnityEngine.Rendering.IndexFormat.UInt32;
            mesh.vertices = Pick(v, from); if (nor.Length > 0) mesh.normals = Pick(nor, from); if (tan.Length > 0) mesh.tangents = Pick(tan, from);
            if (col.Length > 0) mesh.colors32 = Pick(col, from); if (uv0.Length > 0) mesh.uv = Pick(uv0, from); if (uv2.Length > 0) mesh.uv3 = Pick(uv2, from); mesh.uv2 = light.ToArray();
            for (int s = 0; s + 1 < start.Length; s++) { var part = new int[start[s + 1] - start[s]]; Array.Copy(idx, start[s], part, 0, part.Length); mesh.SetTriangles(part, s, false); }
            mesh.RecalculateBounds(); st.vertices = from.Count; st.before = v.Length;
            return st;
        }
        static T[] Pick<T>(T[] a, List<int> from) { var r = new T[from.Count]; for (int i = 0; i < r.Length; i++) r[i] = a[from[i]]; return r; }
    }
}
