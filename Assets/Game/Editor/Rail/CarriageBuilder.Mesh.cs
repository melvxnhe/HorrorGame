// CarriageBuilder.Mesh.cs  -  the mesh kit and every car mesh (body, glass, interior, door leaf, straps, LCD quad, cab lamps).
// All meshes are built in car-local metres (RailLayout axes) and saved as .asset under Meshes/Car; one mesh per variant (cab ends,
// pantograph) is built once per editor domain and shared by every car that uses it. Colours come from atlas cells (UV = the cell centre),
// the end walls map onto the atlas's wood-grain region. Faces are oriented by an explicit outward normal (MeshKit.Quad flips the winding
// to match), so there is no hand-kept winding order.
using System;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace Game.EditorTools
{
    public static partial class CarriageBuilder
    {
        // leaf / strap / partition sizes (detail, not in RailLayout)
        const float LeafW = RailLayout.DoorWidth * 0.5f + 0.03f;     // 3 cm into the pocket, so a closed pair shows no gap
        const float LeafH = RailLayout.DoorHeight + 0.02f;
        const float LeafT = 0.04f;
        const float LeafWinLo = 0.98f, LeafWinHi = 1.72f, LeafWinHalfW = 0.22f;   // door window above the floor / half width
        const float StrapBarR = 0.014f, PoleR = 0.016f;
        const float PartitionDepth = 0.56f, PartitionH = 1.76f;
        const float BodyLightmapScale = 0.2f;

        // ------------------------------------------------------------------ mesh kit
        internal sealed partial class MeshKit
        {
            public readonly List<Vector3> V = new List<Vector3>();
            public readonly List<Vector3> N = new List<Vector3>();
            public readonly List<Vector2> U = new List<Vector2>();
            readonly List<int>[] T;
            public int Sub;

            public MeshKit(int subs = 1)
            {
                T = new List<int>[subs];
                for (int i = 0; i < subs; i++) T[i] = new List<int>();
            }

            /// <summary>Quad a-b-c-d (around the face), visible from the side `want` points to.</summary>
            public void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, Vector2 ua, Vector2 ub, Vector2 uc, Vector2 ud, Vector3 want)
            {
                Vector3 n = Vector3.Cross(b - a, c - a);
                if (n.sqrMagnitude < 1e-14f) n = Vector3.Cross(c - a, d - a);
                if (n.sqrMagnitude < 1e-14f) return;
                if (Vector3.Dot(n, want) < 0f)
                {
                    var t = b; b = d; d = t;
                    var tu = ub; ub = ud; ud = tu;
                    n = -n;
                }
                n.Normalize();
                int i = V.Count;
                V.Add(a); V.Add(b); V.Add(c); V.Add(d);
                N.Add(n); N.Add(n); N.Add(n); N.Add(n);
                U.Add(ua); U.Add(ub); U.Add(uc); U.Add(ud);
                var t3 = T[Sub];
                t3.Add(i); t3.Add(i + 1); t3.Add(i + 2); t3.Add(i); t3.Add(i + 2); t3.Add(i + 3);
            }

            public void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, Vector2 uv, Vector3 want) { Quad(a, b, c, d, uv, uv, uv, uv, want); }

            public void Tri(Vector3 a, Vector3 b, Vector3 c, Vector2 uv, Vector3 want)
            {
                Vector3 n = Vector3.Cross(b - a, c - a);
                if (n.sqrMagnitude < 1e-14f) return;
                if (Vector3.Dot(n, want) < 0f) { var t = b; b = c; c = t; n = -n; }
                n.Normalize();
                int i = V.Count;
                V.Add(a); V.Add(b); V.Add(c);
                N.Add(n); N.Add(n); N.Add(n);
                U.Add(uv); U.Add(uv); U.Add(uv);
                T[Sub].Add(i); T[Sub].Add(i + 1); T[Sub].Add(i + 2);
            }

            /// <summary>Axis-aligned box. Face uvs: +x, -x, +y, -y, +z, -z. mask bit order the same (1 = +x ... 32 = -z). inward = faces point in.</summary>
            public void Box(Vector3 mn, Vector3 mx, Vector2 px, Vector2 nx, Vector2 py, Vector2 ny, Vector2 pz, Vector2 nz, int mask = 63, bool inward = false)
            {
                float s = inward ? -1f : 1f;
                if ((mask & 1) != 0) Quad(new Vector3(mx.x, mn.y, mn.z), new Vector3(mx.x, mx.y, mn.z), new Vector3(mx.x, mx.y, mx.z), new Vector3(mx.x, mn.y, mx.z), px, Vector3.right * s);
                if ((mask & 2) != 0) Quad(new Vector3(mn.x, mn.y, mn.z), new Vector3(mn.x, mx.y, mn.z), new Vector3(mn.x, mx.y, mx.z), new Vector3(mn.x, mn.y, mx.z), nx, Vector3.left * s);
                if ((mask & 4) != 0) Quad(new Vector3(mn.x, mx.y, mn.z), new Vector3(mx.x, mx.y, mn.z), new Vector3(mx.x, mx.y, mx.z), new Vector3(mn.x, mx.y, mx.z), py, Vector3.up * s);
                if ((mask & 8) != 0) Quad(new Vector3(mn.x, mn.y, mn.z), new Vector3(mx.x, mn.y, mn.z), new Vector3(mx.x, mn.y, mx.z), new Vector3(mn.x, mn.y, mx.z), ny, Vector3.down * s);
                if ((mask & 16) != 0) Quad(new Vector3(mn.x, mn.y, mx.z), new Vector3(mx.x, mn.y, mx.z), new Vector3(mx.x, mx.y, mx.z), new Vector3(mn.x, mx.y, mx.z), pz, Vector3.forward * s);
                if ((mask & 32) != 0) Quad(new Vector3(mn.x, mn.y, mn.z), new Vector3(mx.x, mn.y, mn.z), new Vector3(mx.x, mx.y, mn.z), new Vector3(mn.x, mx.y, mn.z), nz, Vector3.back * s);
            }

            public void Box(Vector3 a, Vector3 b, Vector2 uv, int mask = 63)
            {
                Box(Vector3.Min(a, b), Vector3.Max(a, b), uv, uv, uv, uv, uv, uv, mask);
            }

            /// <summary>Cylinder (prism) from p0 to p1, smooth side normals.</summary>
            public void Cyl(Vector3 p0, Vector3 p1, float r, int sides, Vector2 uv, bool caps = false)
            {
                Vector3 ax = (p1 - p0).normalized;
                Vector3 rf = Mathf.Abs(ax.y) < 0.9f ? Vector3.up : Vector3.right;
                Vector3 e1 = Vector3.Cross(ax, rf).normalized, e2 = Vector3.Cross(ax, e1);
                for (int k = 0; k < sides; k++)
                {
                    float a0 = k * Mathf.PI * 2f / sides, a1 = (k + 1) * Mathf.PI * 2f / sides;
                    Vector3 d0 = e1 * Mathf.Cos(a0) + e2 * Mathf.Sin(a0), d1 = e1 * Mathf.Cos(a1) + e2 * Mathf.Sin(a1);
                    int i = V.Count;
                    Quad(p0 + d0 * r, p1 + d0 * r, p1 + d1 * r, p0 + d1 * r, uv, d0 + d1);
                    // smooth: replace the flat normals by the radial ones (Quad may have reordered b / d: match by position)
                    for (int j = i; j < i + 4; j++)
                    {
                        Vector3 rel = V[j] - p0; rel -= ax * Vector3.Dot(rel, ax);
                        N[j] = rel.normalized;
                    }
                }
                if (caps)
                    for (int k = 0; k < sides; k++)
                    {
                        float a0 = k * Mathf.PI * 2f / sides, a1 = (k + 1) * Mathf.PI * 2f / sides;
                        Vector3 d0 = e1 * Mathf.Cos(a0) + e2 * Mathf.Sin(a0), d1 = e1 * Mathf.Cos(a1) + e2 * Mathf.Sin(a1);
                        Tri(p0, p0 + d0 * r, p0 + d1 * r, uv, -ax);
                        Tri(p1, p1 + d0 * r, p1 + d1 * r, uv, ax);
                    }
            }

            /// <summary>A round bar along points of a plane z = const as one skin: two pieces share their (mitred) cross section, so no bend stands open and none
            /// shows the end of a cylinder (FR-691). ring = closed and smooth all the way round; else straight pieces shaded like Cyl, ends open.</summary>
            public void Tube(IList<Vector3> p, float r, int sides, Vector2 uv, bool ring)
            {
                int n = p.Count; var across = new Vector3[n]; var smooth = new Vector3[n];
                for (int i = 0; i < n; i++)
                {
                    Vector3 to = i > 0 || ring ? (p[i] - p[(i + n - 1) % n]).normalized : (p[1] - p[0]).normalized;
                    Vector3 on = i < n - 1 || ring ? (p[(i + 1) % n] - p[i]).normalized : to;
                    Vector3 t = (to + on).normalized; smooth[i] = Vector3.Cross(t, Vector3.forward); across[i] = smooth[i] * (r / Mathf.Max(0.5f, Vector3.Dot(t, on)));
                }
                for (int i = 0; i < (ring ? n : n - 1); i++)
                {
                    int j = (i + 1) % n; Vector3 flat = Vector3.Cross((p[j] - p[i]).normalized, Vector3.forward);
                    for (int k = 0; k < sides; k++)
                    {
                        float a0 = k * Mathf.PI * 2f / sides, a1 = (k + 1) * Mathf.PI * 2f / sides, c0 = Mathf.Cos(a0), c1 = Mathf.Cos(a1), s0 = Mathf.Sin(a0), s1 = Mathf.Sin(a1);
                        Vector3 z0 = Vector3.forward * s0, z1 = Vector3.forward * s1; Vector3 i0 = p[i] + across[i] * c0 + z0 * r, j0 = p[j] + across[j] * c0 + z0 * r; int v = V.Count;
                        Quad(i0, j0, p[j] + across[j] * c1 + z1 * r, p[i] + across[i] * c1 + z1 * r, uv, flat * (c0 + c1) + z0 + z1);
                        bool turned = (V[v + 1] - j0).sqrMagnitude > 1e-10f;          // Quad changed the 2nd and the 4th corner
                        Vector3 ni = ring ? smooth[i] : flat, nj = ring ? smooth[j] : flat, b = nj * c0 + z0, d = ni * c1 + z1;
                        N[v] = ni * c0 + z0; N[v + 1] = turned ? d : b; N[v + 2] = nj * c1 + z1; N[v + 3] = turned ? b : d;
                    }
                }
            }

            public void Append(MeshKit o, Matrix4x4 m)
            {
                int b = V.Count;
                for (int i = 0; i < o.V.Count; i++)
                {
                    V.Add(m.MultiplyPoint3x4(o.V[i]));
                    N.Add(m.MultiplyVector(o.N[i]).normalized);
                    U.Add(o.U[i]);
                }
                for (int s = 0; s < Math.Min(T.Length, o.T.Length); s++)
                    foreach (int t in o.T[s]) T[s].Add(t + b);
            }

            public Mesh Build(string name)
            {
                var m = new Mesh { name = name };
                m.indexFormat = V.Count > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16;
                m.SetVertices(V);
                m.SetNormals(N);
                m.SetUVs(0, U);
                m.subMeshCount = T.Length;
                for (int i = 0; i < T.Length; i++) m.SetTriangles(T[i], i, false);
                m.RecalculateBounds();
                return m;
            }
        }

        /// <summary>Solid cells of the rectangle [a0,a1] x [b0,b1] minus holes (x = a range, y = b range), split at the extra b lines.
        /// pos maps (a, b) to 3D; uv gets (a, b, cell mid a, cell mid b).</summary>
        static void Grid(MeshKit k, float a0, float a1, float b0, float b1, IList<Rect> holes, IList<float> extraB,
                         Func<float, float, Vector3> pos, Func<float, float, float, float, Vector2> uv, Vector3 want)
        {
            var As = new List<float> { a0, a1 };
            var Bs = new List<float> { b0, b1 };
            foreach (var h in holes)
            {
                As.Add(Mathf.Clamp(h.xMin, a0, a1)); As.Add(Mathf.Clamp(h.xMax, a0, a1));
                Bs.Add(Mathf.Clamp(h.yMin, b0, b1)); Bs.Add(Mathf.Clamp(h.yMax, b0, b1));
            }
            if (extraB != null) foreach (float e in extraB) if (e > b0 && e < b1) Bs.Add(e);
            As = Uniq(As); Bs = Uniq(Bs);
            for (int i = 0; i + 1 < As.Count; i++)
                for (int j = 0; j + 1 < Bs.Count; j++)
                {
                    float am = (As[i] + As[i + 1]) * 0.5f, bm = (Bs[j] + Bs[j + 1]) * 0.5f;
                    bool hole = false;
                    foreach (var h in holes) if (am > h.xMin && am < h.xMax && bm > h.yMin && bm < h.yMax) { hole = true; break; }
                    if (hole) continue;
                    float x0 = As[i], x1 = As[i + 1], y0 = Bs[j], y1 = Bs[j + 1];
                    k.Quad(pos(x0, y0), pos(x1, y0), pos(x1, y1), pos(x0, y1), uv(x0, y0, am, bm), uv(x1, y0, am, bm), uv(x1, y1, am, bm), uv(x0, y1, am, bm), want);
                }
        }

        static List<float> Uniq(List<float> l)
        {
            l.Sort();
            var o = new List<float>();
            foreach (float f in l) if (o.Count == 0 || f - o[o.Count - 1] > 1e-4f) o.Add(f);
            return o;
        }

        // ------------------------------------------------------------------ mesh assets (one per variant per domain)
        struct CarMeshSet
        {
            public Mesh body, glass, interior, leaf, lcd, strap, strapPriority, strapsAll, headP, headN, tailP, tailN;
        }

        static readonly Dictionary<string, Mesh> s_meshes = new Dictionary<string, Mesh>();

        /// <summary>Drops the per-domain mesh / material caches (the next build rewrites every asset).</summary>
        public static void ResetCache() { s_meshes.Clear(); s_mats.Clear(); s_texturesDone = false; }

        static Mesh CachedMesh(string name, Func<MeshKit> make, bool lightmapUV, List<string> log)
        {
            Mesh m;
            if (s_meshes.TryGetValue(name, out m) && m != null) return m;
            var k = make();
            var built = k.Build(name);
            if (lightmapUV) Iwatsuki.EditorTools.IwLightmapUv.Apply(built, Matrix4x4.identity, 0.14f);     // whole walls as one chart, 2 texels between two (InteriorLightmapScale)
            m = SaveMesh(built, name);
            s_meshes[name] = m;
            Log(log, "mesh " + name + ": " + m.vertexCount + " vertices, " + m.subMeshCount + " submesh(es)" + (lightmapUV ? ", lightmap UVs" : ""));
            return m;
        }

        static Mesh SaveMesh(Mesh m, string name)
        {
            string path = MeshDir + "/" + name + ".asset"; RailAssets.Wrote(path, m);
            var existing = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (existing == null)
            {
                AssetDatabase.CreateAsset(m, path);
                return m;
            }
            existing.Clear();
            StationBuilder.CopyMesh(m, existing);
            existing.name = name;
            UnityEngine.Object.DestroyImmediate(m);
            EditorUtility.SetDirty(existing);
            return existing;
        }

        static CarMeshSet CarMeshes(CarOptions o, List<string> log)
        {
            string v = "C" + o.cabEnds + (o.pantograph ? "P" : "");
            var set = new CarMeshSet();
            set.body = CachedMesh("Car_Body_" + v, () => BodyMesh(o), true, log);
            set.glass = CachedMesh("Car_Glass_C" + o.cabEnds, () => GlassMesh(o), false, log);
            // the car of the ride has the lightmap UVs, a number and what people left; the cars of moving trains have neither
            set.interior = CachedMesh("Car_Interior_C" + o.cabEnds + (o.staticBake ? "" : "_Moving"), () => InteriorMesh(o), o.staticBake, log);
            set.leaf = CachedMesh("Car_DoorLeaf", LeafMesh, false, log);
            set.lcd = o.staticBake ? CachedMesh("Car_LcdRun", () => LcdMesh("lcd_run"), false, log) : CachedMesh("Car_LcdQuad", () => LcdMesh("lcd_map"), false, log);
            set.strap = CachedMesh("Car_Strap", () => StrapMesh(false, true), false, log);
            set.strapPriority = CachedMesh("Car_StrapPriority", () => StrapMesh(true, true), false, log);
            set.strapsAll = CachedMesh("Car_StrapsAll_C" + o.cabEnds, () => StrapsAllMesh(o), false, log);
            set.headP = CachedMesh("Car_HeadLamps_P", () => LampMesh(+1, true), false, log);
            set.headN = CachedMesh("Car_HeadLamps_N", () => LampMesh(-1, true), false, log);
            set.tailP = CachedMesh("Car_TailLamps_P", () => LampMesh(+1, false), false, log);
            set.tailN = CachedMesh("Car_TailLamps_N", () => LampMesh(-1, false), false, log);
            return set;
        }

        // ------------------------------------------------------------------ body (outside)
        static List<Rect> SideHoles(CarOptions o)
        {
            var holes = new List<Rect>();
            foreach (var w in Windows(o)) holes.Add(Rect.MinMaxRect(w.x, WinSill, w.y, WinTop));
            float hw = RailLayout.DoorWidth * 0.5f;
            foreach (float dx in RailLayout.DoorX) holes.Add(Rect.MinMaxRect(dx - hw, F, dx + hw, DoorTop));
            return holes;
        }

        static readonly Vector2[] RoofProfile = { new Vector2(HalfW, SideTop), new Vector2(1.33f, 3.71f), new Vector2(1.10f, 3.79f), new Vector2(0.70f, 3.835f), new Vector2(0f, RoofCrown) };

        static MeshKit BodyMesh(CarOptions o)
        {
            var k = new MeshKit(1);
            var holes = SideHoles(o);
            for (int s = 1; s >= -1; s -= 2) SideSkin(k, o, s, holes);
            float xn = o.Cab(-1) ? -CabSkinEnd : -HalfBody, xp = o.Cab(1) ? CabSkinEnd : HalfBody, rn = o.Cab(-1) ? -CabRoofEnd : -HalfBody, rp = o.Cab(1) ? CabRoofEnd : HalfBody;      // the rounded front begins there
            // underside
            k.Quad(new Vector3(xn, SkinBottom, -HalfW), new Vector3(xp, SkinBottom, -HalfW), new Vector3(xp, SkinBottom, HalfW), new Vector3(xn, SkinBottom, HalfW), UV(Cell.Underfloor), Vector3.down);
            // roof: profile extruded along x
            for (int s = 1; s >= -1; s -= 2)
                for (int i = 0; i + 1 < RoofProfile.Length; i++)
                {
                    Vector2 p0 = RoofProfile[i], p1 = RoofProfile[i + 1];
                    Vector3 mid = new Vector3(0, (p0.y + p1.y) * 0.5f - 2.5f, s * (p0.x + p1.x) * 0.5f);
                    k.Quad(new Vector3(rn, p0.y, s * p0.x), new Vector3(rp, p0.y, s * p0.x), new Vector3(rp, p1.y, s * p1.x), new Vector3(rn, p1.y, s * p1.x),
                           UV(i == 0 ? Cell.Stainless : Cell.RoofGrey), mid);
                }
            // ends
            for (int e = -1; e <= 1; e += 2)
            {
                float x = e * HalfBody;
                Vector3 want = new Vector3(e, 0, 0);
                if (o.Cab(e)) { CabFront(k, e); continue; }
                // roof arch cap
                for (int s = 1; s >= -1; s -= 2)
                    for (int i = 0; i + 1 < RoofProfile.Length; i++)
                        k.Quad(new Vector3(x, SideTop, s * RoofProfile[i].x), new Vector3(x, RoofProfile[i].y, s * RoofProfile[i].x),
                               new Vector3(x, RoofProfile[i + 1].y, s * RoofProfile[i + 1].x), new Vector3(x, SideTop, s * RoofProfile[i + 1].x), UV(Cell.Stainless), want);
                {
                    var gw = new List<Rect> { Rect.MinMaxRect(-GangwayHalfW, F, GangwayHalfW, F + GangwayH) };
                    Grid(k, -HalfW, HalfW, SkinBottom, SideTop, gw, null, (a, b) => new Vector3(x, b, a), (a, b, am, bm) => UV(Cell.Stainless), want);
                    // bellows half (x = HalfBody .. CarLength / 2): rubber outside, dark inside, floor plate
                    float x1 = e * RailLayout.CarLength * 0.5f;
                    Vector3 omn = new Vector3(Mathf.Min(x, x1), F - 0.10f, -0.62f), omx = new Vector3(Mathf.Max(x, x1), F + 2.12f, 0.62f);
                    k.Box(omn, omx, UV(Cell.Rubber), UV(Cell.Rubber), UV(Cell.Rubber), UV(Cell.Rubber), UV(Cell.Rubber), UV(Cell.Rubber), 4 | 8 | 16 | 32);
                    Vector3 imn = new Vector3(Mathf.Min(x, x1), F, -GangwayHalfW - 0.03f), imx = new Vector3(Mathf.Max(x, x1), F + GangwayH + 0.04f, GangwayHalfW + 0.03f);
                    k.Box(imn, imx, UV(Cell.Gangway), UV(Cell.Gangway), UV(Cell.Gangway), UV(Cell.StainlessDark), UV(Cell.Gangway), UV(Cell.Gangway), 4 | 8 | 16 | 32, true);
                    // couplers
                    k.Box(new Vector3(x, 0.78f, -0.1f), new Vector3(x1, 0.92f, 0.1f), UV(Cell.Bogie));
                }
            }
            // under-floor equipment, bogies with wheels
            float[,] eq = { { -5.2f, -3.4f, -1.15f, 1.15f, 0.45f }, { -3.1f, -1.2f, -1.10f, 1.10f, 0.55f }, { -0.9f, 1.0f, -1.15f, 0.90f, 0.50f },
                            { 1.3f, 2.9f, -1.00f, 1.15f, 0.60f }, { 3.2f, 5.0f, -1.15f, 1.15f, 0.45f } };
            for (int i = 0; i < eq.GetLength(0); i++)
                k.Box(new Vector3(eq[i, 0], eq[i, 4], eq[i, 2]), new Vector3(eq[i, 1], SkinBottom, eq[i, 3]), UV(Cell.Underfloor));
            for (int b = -1; b <= 1; b += 2)
            {
                float bx = b * BogieX;
                k.Box(new Vector3(bx - 1.25f, 0.42f, -1.05f), new Vector3(bx + 1.25f, 0.78f, 1.05f), UV(Cell.Bogie));
                k.Box(new Vector3(bx - 0.4f, 0.78f, -1.2f), new Vector3(bx + 0.4f, SkinBottom, 1.2f), UV(Cell.Underfloor));
                for (int a = -1; a <= 1; a += 2)
                    for (int s = -1; s <= 1; s += 2)
                    {
                        float ax = bx + a * 1.05f;
                        k.Cyl(new Vector3(ax, 0.43f, s * 0.56f), new Vector3(ax, 0.43f, s * 0.70f), 0.43f, 12, UV(Cell.Bogie), true);
                        k.Box(new Vector3(ax - 0.16f, 0.32f, s * 0.86f), new Vector3(ax + 0.16f, 0.56f, s * 1.02f), UV(Cell.Underfloor));
                    }
            }
            // roof gear: air-conditioning unit, vents, pantograph
            k.Box(new Vector3(-1.7f, RoofCrown - 0.05f, -1.05f), new Vector3(1.7f, RailLayout.CarHeight, 1.05f), UV(Cell.StainlessDark), UV(Cell.StainlessDark), UV(Cell.RoofGrey), UV(Cell.RoofGrey), UV(Cell.StainlessDark), UV(Cell.StainlessDark));
            for (int i = -1; i <= 1; i += 2)
                k.Box(new Vector3(i * 4.6f - 0.6f, RoofCrown - 0.02f, -0.35f), new Vector3(i * 4.6f + 0.6f, RoofCrown + 0.10f, 0.35f), UV(Cell.RoofGrey));
            if (o.pantograph)
            {
                float px = BogieX;
                for (int s = -1; s <= 1; s += 2)
                    k.Box(new Vector3(px - 0.45f, RoofCrown, s * 0.55f - 0.06f), new Vector3(px + 0.45f, RoofCrown + 0.12f, s * 0.55f + 0.06f), UV(Cell.Bogie));
                k.Box(new Vector3(px - 0.5f, RoofCrown + 0.12f, -0.6f), new Vector3(px + 0.5f, RoofCrown + 0.16f, 0.6f), UV(Cell.StainlessDark));
                k.Cyl(new Vector3(px - 0.4f, RoofCrown + 0.18f, 0f), new Vector3(px + 0.9f, RoofCrown + 0.34f, 0f), 0.03f, 6, UV(Cell.StainlessDark));
                k.Cyl(new Vector3(px + 0.9f, RoofCrown + 0.34f, 0f), new Vector3(px - 0.2f, RoofCrown + 0.42f, 0f), 0.025f, 6, UV(Cell.StainlessDark));
                k.Box(new Vector3(px - 0.28f, RoofCrown + 0.40f, -0.85f), new Vector3(px - 0.14f, RoofCrown + 0.46f, 0.85f), UV(Cell.Bogie));
            }
            return k;
        }

        // ------------------------------------------------------------------ glass (one mesh for all panes, both faces)
        static void Pane(MeshKit k, Vector3 a, Vector3 b, Vector3 c, Vector3 d, Vector3 n, float off)
        {
            Vector3 o = n * off;
            k.Quad(a + o, b + o, c + o, d + o, Vector2.zero, n);
            k.Quad(a - o, b - o, c - o, d - o, Vector2.zero, -n);
        }

        static MeshKit GlassMesh(CarOptions o)
        {
            var k = new MeshKit(1);
            foreach (var w in Windows(o))
                for (int s = 1; s >= -1; s -= 2)
                {
                    float z = s * (HalfW - 0.04f);
                    Pane(k, new Vector3(w.x, WinSill, z), new Vector3(w.y, WinSill, z), new Vector3(w.y, WinTop, z), new Vector3(w.x, WinTop, z), new Vector3(0, 0, s), 0.002f);
                }
            for (int e = -1; e <= 1; e += 2)
            {
                if (o.Cab(e)) continue;
                float x = e * GangwayDoorX;
                Pane(k, new Vector3(x, F + GwGlassLo, -GwGlassHalfW), new Vector3(x, F + GwGlassLo, GwGlassHalfW), new Vector3(x, F + GwGlassHi, GwGlassHalfW), new Vector3(x, F + GwGlassHi, -GwGlassHalfW),
                     new Vector3(e, 0, 0), 0.002f);
            }
            return k;
        }

        const float GangwayDoorX = EndInner + 0.07f, GwGlassLo = 0.30f, GwGlassHi = 1.84f, GwGlassHalfW = 0.33f;

        // ------------------------------------------------------------------ interior
        struct Partition { public float x; public int z; }     // z = side sign

        static List<Partition> Partitions(CarOptions o)
        {
            var list = new List<Partition>();
            float hw = RailLayout.DoorWidth * 0.5f;
            var bays = Bays(o);
            for (int i = 0; i < RailLayout.DoorX.Length; i++)
            {
                float dx = RailLayout.DoorX[i];
                // bay i is on the -x side of door i, bay i + 1 on the +x side
                for (int s = 1; s >= -1; s -= 2)
                {
                    if (bays[i].seats > 0) list.Add(new Partition { x = dx - hw - 0.04f, z = s });
                    if (bays[i + 1].seats > 0) list.Add(new Partition { x = dx + hw + 0.04f, z = s });
                }
            }
            return list;
        }

        static MeshKit InteriorMesh(CarOptions o)
        {
            var k = new MeshKit(1);
            float xa = XA(o), xb = XB(o);
            float hw = RailLayout.DoorWidth * 0.5f;
            // floor: a picture of the whole width every 1.2 m, turned round every second time; yellow edges with dots at the doors
            for (int t = 0; xa + t * FloorTile < xb - 0.01f; t++)
            {
                float x0 = xa + t * FloorTile, x1 = Mathf.Min(xb, x0 + FloorTile), v1 = (x1 - x0) / FloorTile; bool turn = (t & 1) == 1;
                k.Quad(new Vector3(x0, F, -InW), new Vector3(x1, F, -InW), new Vector3(x1, F, InW), new Vector3(x0, F, InW), ArtUV("floor", turn ? 1 : 0, 0), ArtUV("floor", turn ? 1 : 0, v1), ArtUV("floor", turn ? 0 : 1, v1), ArtUV("floor", turn ? 0 : 1, 0), Vector3.up);
            }
            foreach (float dx in RailLayout.DoorX)
                for (int s = 1; s >= -1; s -= 2)
                    k.Quad(new Vector3(dx - hw, F + 0.002f, s * (InW - 0.14f)), new Vector3(dx + hw, F + 0.002f, s * (InW - 0.14f)), new Vector3(dx + hw, F + 0.002f, s * InW),
                           new Vector3(dx - hw, F + 0.002f, s * InW), ArtUV("door_edge", 0, 0), ArtUV("door_edge", 1, 0), ArtUV("door_edge", 1, 1), ArtUV("door_edge", 0, 1), Vector3.up);
            // inner side walls with window and door openings, jambs between the skins
            var holes = SideHoles(o);
            for (int s = 1; s >= -1; s -= 2)
            {
                float zi = s * InW, zo = s * HalfW;
                Grid(k, xa, xb, F, WallTopY, holes, new[] { RackY }, (a, b) => new Vector3(a, b, zi), (a, b, am, bm) => ArtUV("wall", 0.5f, (b - F) / (WallTopY - F)), new Vector3(0, 0, -s));
                foreach (var w in Windows(o))
                {
                    k.Quad(new Vector3(w.x, WinSill, zi), new Vector3(w.y, WinSill, zi), new Vector3(w.y, WinSill, zo), new Vector3(w.x, WinSill, zo), UV(Cell.WallWhite), Vector3.up);
                    k.Quad(new Vector3(w.x, WinTop, zi), new Vector3(w.y, WinTop, zi), new Vector3(w.y, WinTop, zo), new Vector3(w.x, WinTop, zo), UV(Cell.WallWhite), Vector3.down);
                    k.Quad(new Vector3(w.x, WinSill, zi), new Vector3(w.x, WinTop, zi), new Vector3(w.x, WinTop, zo), new Vector3(w.x, WinSill, zo), UV(Cell.WallWhite), Vector3.right);
                    k.Quad(new Vector3(w.y, WinSill, zi), new Vector3(w.y, WinTop, zi), new Vector3(w.y, WinTop, zo), new Vector3(w.y, WinSill, zo), UV(Cell.WallWhite), Vector3.left);
                }
                foreach (float dx in RailLayout.DoorX)
                {
                    // threshold and lintel only: the leaves slide into the pockets beside the opening
                    k.Quad(new Vector3(dx - hw - 0.05f, F, zi), new Vector3(dx + hw + 0.05f, F, zi), new Vector3(dx + hw + 0.05f, F, zo), new Vector3(dx - hw - 0.05f, F, zo), UV(Cell.StainlessDark), Vector3.up);
                    k.Quad(new Vector3(dx - hw, DoorTop, zi), new Vector3(dx + hw, DoorTop, zi), new Vector3(dx + hw, DoorTop, zo), new Vector3(dx - hw, DoorTop, zo), UV(Cell.StainlessDark), Vector3.down);
                    // inner trims beside the opening, header box with the LCD on its face
                    foreach (float side in new[] { -1f, 1f })
                        k.Box(new Vector3(dx + side * hw - 0.03f, F, zi - s * 0.015f), new Vector3(dx + side * hw + 0.03f, DoorTop, zi), UV(Cell.StainlessDark), s > 0 ? 63 & ~16 : 63 & ~32);
                    k.Box(new Vector3(dx - hw - 0.12f, DoorTop, zi - s * DoorHeaderD), new Vector3(dx + hw + 0.12f, DoorTop + DoorHeaderH, zi), UV(Cell.Partition), s > 0 ? 63 & ~16 : 63 & ~32);
                }
                // advertising frames above the windows: our own adverts (invented, no brand), every third frame empty; the notice of the priority seats at the car ends
                int f = s > 0 ? 0 : 4;
                foreach (var w in Windows(o))
                {
                    float c = (w.x + w.y) * 0.5f, z1 = zi - s * 0.004f, z2 = zi - s * 0.007f, y0 = RackY + 0.09f, y1 = WallTopY - 0.05f, ym = (y0 + y1) * 0.5f;
                    bool end = Mathf.Abs(c) > RailLayout.DoorX[3]; string ad = end ? "st_priority" : f % 3 == 2 ? null : WallAds[f * 2 % WallAds.Length]; f++;
                    float aw = end ? 0.40f : 0.80f;
                    k.Quad(new Vector3(c - aw * 0.5f, y0, z1), new Vector3(c + aw * 0.5f, y0, z1), new Vector3(c + aw * 0.5f, y1, z1), new Vector3(c - aw * 0.5f, y1, z1), UV(ad == null ? Cell.Partition : Cell.StainlessDark), new Vector3(0, 0, -s));
                    if (ad != null) Picture(k, new Vector3(c, ym, z2), new Vector3(s, 0, 0), Vector3.up, end ? 0.32f : 0.72f, end ? 0.20f : 0.24f, ad);
                }
            }
            // ceiling: coves, flat panel, central duct, two LED strips
            for (int s = 1; s >= -1; s -= 2)
                k.Quad(new Vector3(xa, WallTopY, s * InW), new Vector3(xb, WallTopY, s * InW), new Vector3(xb, CeilY, s * CoveZ), new Vector3(xa, CeilY, s * CoveZ), UV(Cell.CeilingWhite), new Vector3(0, -1, -s));
            k.Quad(new Vector3(xa, CeilY, -CoveZ), new Vector3(xb, CeilY, -CoveZ), new Vector3(xb, CeilY, CoveZ), new Vector3(xa, CeilY, CoveZ), UV(Cell.CeilingWhite), Vector3.down);
            k.Box(new Vector3(xa, CeilY - 0.05f, -0.28f), new Vector3(xb, CeilY, 0.28f), UV(Cell.Partition), 2 | 1 | 8 | 16 | 32);
            for (float x = xa + 1.2f; x < xb - 1.0f; x += 2.4f)       // line-flow fan grilles in the duct
                k.Quad(new Vector3(x - 0.45f, CeilY - 0.052f, -0.16f), new Vector3(x + 0.45f, CeilY - 0.052f, -0.16f), new Vector3(x + 0.45f, CeilY - 0.052f, 0.16f), new Vector3(x - 0.45f, CeilY - 0.052f, 0.16f), ArtUV("grille", 0, 0), ArtUV("grille", 1, 0), ArtUV("grille", 1, 1), ArtUV("grille", 0, 1), Vector3.down);
            for (int s = 1; s >= -1; s -= 2)
            {
                k.Box(new Vector3(xa + 0.15f, CeilY - 0.03f, s * 0.62f - 0.075f), new Vector3(xb - 0.15f, CeilY, s * 0.62f + 0.075f), UV(Cell.Partition), 1 | 2 | 8 | 16 | 32);
                int tubes = Mathf.RoundToInt((xb - xa - 0.3f) / 1.2f); float tl = (xb - xa - 0.3f) / tubes;        // one milky cover after the other in a white frame
                for (int n = 0; n < tubes; n++) Strip(k, xa + 0.15f + n * tl, xa + 0.15f + (n + 1) * tl, new Vector3(0, CeilY - 0.032f, s * 0.62f - 0.055f), new Vector3(0, CeilY - 0.032f, s * 0.62f + 0.055f), "tube", 0f, 1f, Vector3.down);
            }
            // hanging adverts: two sheets side by side on a clip rail, printed on both sides
            for (int h = 0; h < HangingX.Length; h++)
            {
                float x = HangingX[h], top = CeilY - 0.075f; if (x < xa + 1f || x > xb - 1f) continue;
                k.Box(new Vector3(x - 0.012f, top - 0.02f, -0.53f), new Vector3(x + 0.012f, CeilY - 0.05f, 0.53f), UV(Cell.SteelRail), 63 & ~4);
                foreach (int side in new[] { -1, 1 }) foreach (int e in new[] { -1, 1 })
                        Picture(k, new Vector3(x + e * 0.002f, top - 0.182f, side * 0.265f), new Vector3(0, 0, e), Vector3.up, 0.515f, 0.364f, HangingAds[(h + (side > 0 ? 1 : 0) + (e > 0 ? 2 : 0)) % HangingAds.Length]);
            }
            // end walls (wood grain) with the gangway opening and its glass door, or the cab partition
            for (int e = -1; e <= 1; e += 2)
            {
                if (o.Cab(e)) { CabPartition(k, e); continue; }
                float x = e * EndInner;
                var gw = new List<Rect> { Rect.MinMaxRect(-GangwayHalfW, F, GangwayHalfW, F + GangwayH) };
                Grid(k, -InW, InW, F, CeilY, gw, null, (a, b) => new Vector3(x, b, a), (a, b, am, bm) => WoodUV((a + InW) / (2f * InW), (b - F) / (CeilY - F)), new Vector3(-e, 0, 0));
                float xo = e * HalfBody;
                k.Quad(new Vector3(x, F, -GangwayHalfW), new Vector3(xo, F, -GangwayHalfW), new Vector3(xo, F, GangwayHalfW), new Vector3(x, F, GangwayHalfW), UV(Cell.StainlessDark), Vector3.up);
                k.Quad(new Vector3(x, F + GangwayH, -GangwayHalfW), new Vector3(xo, F + GangwayH, -GangwayHalfW), new Vector3(xo, F + GangwayH, GangwayHalfW), new Vector3(x, F + GangwayH, GangwayHalfW), UV(Cell.Partition), Vector3.down);
                foreach (float s in new[] { -1f, 1f })
                    k.Quad(new Vector3(x, F, s * GangwayHalfW), new Vector3(xo, F, s * GangwayHalfW), new Vector3(xo, F + GangwayH, s * GangwayHalfW), new Vector3(x, F + GangwayH, s * GangwayHalfW), UV(Cell.Partition), new Vector3(0, 0, -s));
                // glass gangway door: frame around the pane (the pane is in the Glass mesh)
                float gx = e * GangwayDoorX;
                Vector3 t = new Vector3(0.02f, 0, 0);
                k.Box(new Vector3(gx, F, -GangwayHalfW) - t, new Vector3(gx, F + GwGlassLo, GangwayHalfW) + t, UV(Cell.DoorInner));
                k.Box(new Vector3(gx, F + GwGlassHi, -GangwayHalfW) - t, new Vector3(gx, F + GangwayH, GangwayHalfW) + t, UV(Cell.DoorInner));
                k.Box(new Vector3(gx, F + GwGlassLo, -GangwayHalfW) - t, new Vector3(gx, F + GwGlassHi, -GwGlassHalfW) + t, UV(Cell.DoorInner));
                k.Box(new Vector3(gx, F + GwGlassLo, GwGlassHalfW) - t, new Vector3(gx, F + GwGlassHi, GangwayHalfW) + t, UV(Cell.DoorInner));
                if (o.staticBake && !o.simple) Picture(k, new Vector3(x - e * 0.004f, F + GangwayH + 0.12f, 0f), new Vector3(0, 0, -e), Vector3.up, 0.27f, 0.09f, "st_car");
                k.Box(new Vector3(gx - e * 0.05f, F + 0.95f, 0.22f), new Vector3(gx - e * 0.02f, F + 1.10f, 0.26f), UV(Cell.SteelRail));     // handle
            }
            // seats, partitions, poles, racks, bars
            foreach (var b in Bays(o))
            {
                if (b.seats == 0) continue;
                float s0, s1; SeatRun(b, out s0, out s1);
                Cell seat = b.priority ? Cell.SeatBrown : Cell.SeatBlue;
                for (int s = 1; s >= -1; s -= 2)
                {
                    float zw = s * InW;
                    float zf = s * (InW - RailLayout.SeatDepth);
                    float seatTop = F + RailLayout.SeatHeight;
                    int front = s > 0 ? 32 : 16;                                    // the face to the aisle
                    k.Box(new Vector3(s0, seatTop - 0.12f, Mathf.Min(zf, s * (InW - 0.06f))), new Vector3(s1, seatTop, Mathf.Max(zf, s * (InW - 0.06f))), UV(seat), 1 | 2 | 8);
                    k.Box(new Vector3(s0 + 0.04f, F + 0.06f, Mathf.Min(s * (InW - 0.36f), zw)), new Vector3(s1 - 0.04f, seatTop - 0.12f, Mathf.Max(s * (InW - 0.36f), zw)), UV(Cell.SeatDark), 1 | 2 | 8);
                    int plates = Mathf.Max(1, Mathf.RoundToInt((s1 - s0 - 0.08f) / 0.8f)); float zh = s * (InW - 0.36f), pw = (s1 - s0 - 0.08f) / plates;
                    for (int n = 0; n < plates; n++) Strip(k, s0 + 0.04f + n * pw, s0 + 0.04f + (n + 1) * pw, new Vector3(0, F + 0.06f, zh), new Vector3(0, seatTop - 0.12f, zh), "heater", 0f, 1f, new Vector3(0, 0, -s));
                    // one picture per seat, bent over front, cushion and back (station_art.py: car_surfaces)
                    Vector3 lip = new Vector3(0, seatTop, zf), fold = new Vector3(0, seatTop, s * (InW - 0.10f)), head = new Vector3(0, F + 0.88f, s * (InW - 0.04f)); string cloth = b.priority ? "seat_priority" : "seat_blue";
                    for (int n = 0; n < b.seats; n++)
                    {
                        float xs = s0 + n * SeatPitch, xe = xs + SeatPitch;
                        if (o.staticBake && !o.simple) { SeatMould(k, xs, xe, s, zf, seatTop, head, cloth); continue; }
                        Strip(k, xs, xe, new Vector3(0, seatTop - 0.12f, zf), lip, cloth, 0f, SeatLipV, new Vector3(0, 0, -s));
                        Strip(k, xs, xe, lip, fold, cloth, SeatLipV, SeatFoldV, Vector3.up);
                        Strip(k, xs, xe, fold, head, cloth, SeatFoldV, 1f, new Vector3(0, 0.15f, -s));
                    }
                    k.Quad(new Vector3(s0, head.y, head.z), new Vector3(s1, head.y, head.z), new Vector3(s1, head.y, zw), new Vector3(s0, head.y, zw), UV(seat), Vector3.up);
                    foreach (float xe in new[] { s0, s1 })
                        k.Quad(new Vector3(xe, seatTop, s * (InW - 0.10f)), new Vector3(xe, F + 0.88f, s * (InW - 0.04f)), new Vector3(xe, F + 0.88f, zw), new Vector3(xe, seatTop, zw), UV(seat), new Vector3(xe < (s0 + s1) * 0.5f ? -1 : 1, 0, 0));
                    // luggage rack with its front rail
                    float zr = s * (InW - 0.34f);
                    k.Box(new Vector3(s0, RackY, Mathf.Min(zr, s * (InW - 0.01f))), new Vector3(s1, RackY + 0.02f, Mathf.Max(zr, s * (InW - 0.01f))), UV(Cell.LuggageRack), 63 & ~8);
                    int slats = Mathf.Max(1, Mathf.RoundToInt((s1 - s0) / 0.9f)); float sw = (s1 - s0) / slats;
                    for (int n = 0; n < slats; n++) Strip(k, s0 + n * sw, s0 + (n + 1) * sw, new Vector3(0, RackY, zr), new Vector3(0, RackY, s * (InW - 0.01f)), "grille", 0f, 1f, Vector3.down);
                    k.Cyl(new Vector3(s0, RackY + 0.02f, zr), new Vector3(s1, RackY + 0.02f, zr), 0.01f, 4, UV(Cell.SteelRail));
                    foreach (float xe in new[] { s0 + 0.05f, s1 - 0.05f })
                        k.Box(new Vector3(xe - 0.01f, RackY - 0.12f, Mathf.Min(zr, zw)), new Vector3(xe + 0.01f, RackY, Mathf.Max(zr, zw)), UV(Cell.SteelRail), 63 & ~4 & ~(s > 0 ? 16 : 32));     // top under the rack, back at the wall
                    // middle pole of a 7-seat run (between seats 3 and 4), stainless
                    if (b.seats >= 7)
                    {
                        float xp = s0 + 3 * SeatPitch;
                        k.Cyl(new Vector3(xp, F, s * StrapBarZ), new Vector3(xp, StrapBarY, s * StrapBarZ), PoleR, 8, UV(Cell.SteelRail));
                    }
                }
            }
            foreach (var p in Partitions(o))
            {
                float z0 = Mathf.Min(p.z * (InW - PartitionDepth), p.z * InW), z1 = Mathf.Max(p.z * (InW - PartitionDepth), p.z * InW);
                k.Box(new Vector3(p.x - 0.02f, F + 0.02f, z0), new Vector3(p.x + 0.02f, F + PartitionH, z1), UV(Cell.StainlessDark), 4 | 8 | 16 | 32);
                foreach (int e in new[] { -1, 1 }) Picture(k, new Vector3(p.x + e * 0.02f, F + 0.02f + (PartitionH - 0.02f) * 0.5f, (z0 + z1) * 0.5f), new Vector3(0, 0, e), Vector3.up, z1 - z0, PartitionH - 0.02f, "partition");
                foreach (int door in new[] { 1, 2 })                                  // the emergency call beside two doors, on the side of the way in
                {
                    float d = p.x - RailLayout.DoorX[door]; if (Mathf.Abs(d) > 1f || d * p.z < 0f || (door == 1) != (p.z > 0)) continue;
                    Picture(k, new Vector3(p.x - Mathf.Sign(d) * 0.023f, F + 1.42f, p.z * (InW - 0.30f)), new Vector3(0, 0, -Mathf.Sign(d)), Vector3.up, 0.16f, 0.20f, "st_sos");
                }
                float zp = p.z * (InW - PartitionDepth - 0.02f);
                k.Cyl(new Vector3(p.x, F, zp), new Vector3(p.x, StrapBarY, zp), PoleR, 8, UV(Cell.PoleYellow));
                k.Cyl(new Vector3(p.x, StrapBarY, zp), new Vector3(p.x, StrapBarY, p.z * StrapBarZ), StrapBarR, 6, UV(Cell.SteelRail));
            }
            for (int s = 1; s >= -1; s -= 2)
            {
                // the bar of the straps; between the poles of a door it rises, so that nothing hangs before the words of the screen (FR-691, C7F-6)
                var bar = new List<Vector3> { new Vector3(xa + 0.1f, StrapBarY, s * StrapBarZ) };
                foreach (float dx in RailLayout.DoorX)
                {
                    foreach (int e in new[] { -1, 1 })
                    {
                        Vector3 low = new Vector3(dx + e * (hw + 0.04f), StrapBarY, s * StrapBarZ), high = new Vector3(dx + e * (hw - 0.06f), StrapBarUp, s * StrapBarZ);
                        bar.Add(e < 0 ? low : high); bar.Add(e < 0 ? high : low);
                        if (o.staticBake) k.Cyl(new Vector3(dx + e * 0.42f, StrapBarUp, s * StrapBarZ), new Vector3(dx + e * 0.42f, CeilY, s * StrapBarZ), 0.008f, 6, UV(Cell.SteelRail));
                    }
                }
                bar.Add(new Vector3(xb - 0.1f, StrapBarY, s * StrapBarZ)); k.Tube(bar, StrapBarR, o.staticBake ? 8 : 6, UV(Cell.SteelRail), false);
                for (float x = xa + 0.6f; x < xb - 0.3f; x += 2.41f)         // bar brackets to the wall, none before a door
                    if (RailLayout.DoorX.All(d => Mathf.Abs(x - d) > hw + 0.06f)) k.Box(new Vector3(x - 0.012f, StrapBarY - 0.012f, Mathf.Min(s * StrapBarZ, s * InW)), new Vector3(x + 0.012f, StrapBarY + 0.012f, Mathf.Max(s * StrapBarZ, s * InW)), UV(Cell.SteelRail));
            }
            if (o.staticBake && !o.simple)          // a paper somebody left on a seat
                k.Quad(new Vector3(-0.62f, F + RailLayout.SeatHeight + 0.012f, -InW + 0.12f), new Vector3(-0.34f, F + RailLayout.SeatHeight + 0.010f, -InW + 0.17f), new Vector3(-0.40f, F + RailLayout.SeatHeight + 0.016f, -InW + 0.46f), new Vector3(-0.68f, F + RailLayout.SeatHeight + 0.014f, -InW + 0.41f),
                       ArtUV("newspaper", 0, 1), ArtUV("newspaper", 0, 0), ArtUV("newspaper", 1, 0), ArtUV("newspaper", 1, 1), Vector3.up);
            return k;
        }

/// <summary>One moulded seat of the ride's car: soft front edge, hollow cushion, rounded fold, back with a slight bulge; the seams between two seats stand up a little.</summary>
        static void SeatMould(MeshKit k, float x0, float x1, int s, float zf, float top, Vector3 head, string cloth)
        {
            float D = RailLayout.SeatDepth - 0.10f, B = head.y - top, zb = s * head.z - (s * zf + D);      // depth of the cushion, height and lean of the back
            // y over the cushion, distance behind the front edge, v of the picture, how much the middle gives way (down, back)
            float[,] q = { { -0.12f, 0.012f, 0f, 0f, 0f }, { -0.028f, 0.002f, 0.09f, 0f, 0f }, { 0.004f, 0.042f, 0.158f, 0.004f, 0f }, { -0.004f, D * 0.58f, 0.375f, 0.018f, 0f }, { 0.004f, D - 0.050f, 0.495f, 0.012f, 0f },
                           { 0.042f, D - 0.006f, 0.555f, 0.002f, 0.008f }, { B * 0.45f, D + zb * 0.45f - 0.018f, 0.75f, 0f, 0.012f }, { B, D + zb, 1f, 0f, 0f } };
            float[] ts = { 0f, 0.16f, 0.84f, 1f }; int cols = ts.Length, rows = q.GetLength(0); var p = new Vector3[cols, rows]; var uv = new Vector2[cols, rows];
            for (int i = 0; i < cols; i++) for (int j = 0; j < rows; j++)
                {
                    float m = i == 0 || i == cols - 1 ? 0f : 1f;                    // 0 at the seams, 1 across the seat
                    p[i, j] = new Vector3(Mathf.Lerp(x0, x1, ts[i]), top + q[j, 0] - q[j, 3] * m, zf + s * (q[j, 1] + q[j, 4] * m)); uv[i, j] = ArtUV(cloth, ts[i], q[j, 2]);
                }
            k.Patch(p, uv, new Vector3(0, 1f, -s));
        }

                const float FloorTile = 1.2f, SeatLipV = 60f / 485f, SeatFoldV = 260f / 485f;       // station_art.py: floor, seat
        static readonly string[] WallAds = { "wall_garden", "wall_dentist", "wall_rent", "wall_dining", "wall_school", "wall_bath", "wall_dining" };      // no picture twice between two doors or opposite itself (FR-691)
        static readonly string[] HangingAds = { "ad_noodles", "ad_english", "ad_hike", "ad_books" };
        static readonly float[] HangingX = { -5.3f, -1.75f, 1.75f, 5.3f };

        /// <summary>A picture round `c`, `right` = where its right edge is for the one who reads it.</summary>
        static void Picture(MeshKit k, Vector3 c, Vector3 right, Vector3 up, float w, float h, string id)
        {
            Vector3 r = right * (w * 0.5f), u = up * (h * 0.5f);
            k.Quad(c - r - u, c + r - u, c + r + u, c - r + u, ArtUV(id, 0, 0), ArtUV(id, 1, 0), ArtUV(id, 1, 1), ArtUV(id, 0, 1), Vector3.Cross(up, right));
        }

        /// <summary>A strip from x0 to x1 between two lines along the car (lo, hi: y and z), v0..v1 of a picture.</summary>
        static void Strip(MeshKit k, float x0, float x1, Vector3 lo, Vector3 hi, string id, float v0, float v1, Vector3 want)
        {
            Vector3 a = Vector3.right * x0, b = Vector3.right * x1;
            k.Quad(a + lo, b + lo, b + hi, a + hi, ArtUV(id, 0, v0), ArtUV(id, 1, v0), ArtUV(id, 1, v1), ArtUV(id, 0, v1), want);
        }

        /// <summary>Cab partition (wood grain) at x = e * CabWallX with a door and dark windows (blinds down).</summary>
        static void CabPartition(MeshKit k, int e)
        {
            float x = e * CabWallX;
            Vector3 want = new Vector3(-e, 0, 0);
            Grid(k, -InW, InW, F, CeilY, new List<Rect>(), null, (a, b) => new Vector3(x, b, a), (a, b, am, bm) => WoodUV((a + InW) / (2f * InW), (b - F) / (CeilY - F)), want);
            float xf = x - e * 0.004f, xf2 = x - e * 0.006f;
            k.Quad(new Vector3(xf, F, -0.36f), new Vector3(xf, F, 0.36f), new Vector3(xf, F + 1.86f, 0.36f), new Vector3(xf, F + 1.86f, -0.36f), UV(Cell.DoorInner), want);
            k.Quad(new Vector3(xf2, F + 1.0f, -0.22f), new Vector3(xf2, F + 1.0f, 0.22f), new Vector3(xf2, F + 1.72f, 0.22f), new Vector3(xf2, F + 1.72f, -0.22f), UV(Cell.CabBlind), want);
            foreach (float s in new[] { -1f, 1f })
                k.Quad(new Vector3(xf, F + 0.95f, s * 0.55f), new Vector3(xf, F + 0.95f, s * 1.15f), new Vector3(xf, F + 1.76f, s * 1.15f), new Vector3(xf, F + 1.76f, s * 0.55f), UV(Cell.CabBlind), want);
        }

        // ------------------------------------------------------------------ door leaf (outer face +z, centred, separate renderer per leaf)
        static MeshKit LeafMesh()
        {
            var k = new MeshKit(2);
            float hw = LeafW * 0.5f, hh = LeafH * 0.5f, ht = LeafT * 0.5f;
            float w0 = LeafWinLo - hh, w1 = LeafWinHi - hh;          // window in leaf-local y (leaf centre = floor + LeafH / 2)
            Vector2 edge = UV(Cell.Rubber), frame = UV(Cell.StainlessDark);
            // edges, reveal of the window, outside the steel and the stripes of the car in one piece (picture "side", beside the door's middle)
            k.Box(new Vector3(-hw, -hh, -ht), new Vector3(hw, hh, ht), edge, edge, frame, frame, frame, frame, 1 | 2 | 4 | 8);
            k.Box(new Vector3(-LeafWinHalfW, w0, -ht), new Vector3(LeafWinHalfW, w1, ht), edge, edge, edge, edge, edge, edge, 1 | 2 | 4 | 8, true);
            Grid(k, -hw, hw, -hh, hh, new List<Rect> { Rect.MinMaxRect(-LeafWinHalfW, w0, LeafWinHalfW, w1) }, null, (a, b) => new Vector3(a, b, ht), (a, b, am, bm) => SideUV(0.02f + (a + hw) / LeafW * 0.60f, b + hh + F), Vector3.forward);
            float o1 = LeafWinHalfW + 0.022f, zr = ht + 0.0015f;
            foreach (int e in new[] { -1, 1 })
            {
                k.Quad(new Vector3(e * LeafWinHalfW, w0 - 0.022f, zr), new Vector3(e * o1, w0 - 0.022f, zr), new Vector3(e * o1, w1 + 0.022f, zr), new Vector3(e * LeafWinHalfW, w1 + 0.022f, zr), edge, Vector3.forward);
                float y0 = e < 0 ? w0 : w1; k.Quad(new Vector3(-LeafWinHalfW, y0, zr), new Vector3(LeafWinHalfW, y0, zr), new Vector3(LeafWinHalfW, y0 + e * 0.022f, zr), new Vector3(-LeafWinHalfW, y0 + e * 0.022f, zr), edge, Vector3.forward);
            }
            // inside: brushed steel in one piece round the window, a yellow line at the edges that meet, the warning under the window
            Grid(k, -hw, hw, -hh, hh, new List<Rect> { Rect.MinMaxRect(-LeafWinHalfW, w0, LeafWinHalfW, w1) }, null, (a, b) => new Vector3(a, b, -ht), (a, b, am, bm) => ArtUV("leaf", (hw - a) / LeafW, (b + hh) / LeafH), Vector3.back);
            foreach (int e in new[] { -1, 1 })
                k.Quad(new Vector3(e * (hw - 0.026f), -hh, -ht - 0.001f), new Vector3(e * hw, -hh, -ht - 0.001f), new Vector3(e * hw, hh, -ht - 0.001f), new Vector3(e * (hw - 0.026f), hh, -ht - 0.001f), UV(Cell.DoorWarn), Vector3.back);
            Picture(k, new Vector3(0f, 0.80f - hh, -ht - 0.002f), Vector3.right, Vector3.up, 0.12f, 0.15f, "st_hand");
            k.Sub = 1;
            Pane(k, new Vector3(-LeafWinHalfW, w0, 0f), new Vector3(LeafWinHalfW, w0, 0f), new Vector3(LeafWinHalfW, w1, 0f), new Vector3(-LeafWinHalfW, w1, 0f), Vector3.forward, 0.004f);
            return k;
        }

        // ------------------------------------------------------------------ LCD quad (normal -z like Unity's Quad, uv = its picture in the atlas, u along +x)
        static MeshKit LcdMesh(string picture)
        {
            var k = new MeshKit(1);
            float w = LcdW * 0.5f, h = LcdH * 0.5f;
            k.Quad(new Vector3(-w, -h, 0), new Vector3(w, -h, 0), new Vector3(w, h, 0), new Vector3(-w, h, 0),
                   ArtUV(picture, 0, 0), ArtUV(picture, 1, 0), ArtUV(picture, 1, 1), ArtUV(picture, 0, 1), Vector3.back);
            return k;
        }

        // ------------------------------------------------------------------ straps (pivot at the bar, hanging -y); fine = those of the ride, seen from a hand away; those of the trains at the platforms are seen from 0.7 m: more corners, fewer sides, 78 triangles (10 x 4 = 80 were a polygon, FR-745)
        static MeshKit StrapMesh(bool priority, bool fine)
        {
            var k = new MeshKit(1);
            k.Box(new Vector3(-0.013f, -0.25f, -0.004f), new Vector3(0.013f, 0.012f, 0.004f), UV(Cell.StrapBelt));
            Vector2 ring = UV(priority ? Cell.PoleYellow : Cell.StrapRing);
            int seg = fine ? 14 : 13; const float cy = -0.315f, r = 0.065f; var p = new Vector3[seg];
            for (int i = 0; i < seg; i++) { float a = i * Mathf.PI * 2f / seg; p[i] = new Vector3(Mathf.Sin(a) * r, cy + Mathf.Cos(a) * r, 0f); }
            k.Tube(p, fine ? 0.009f : 0.0105f, fine ? 6 : 3, ring, true);
            return k;
        }

        static MeshKit StrapsAllMesh(CarOptions o)
        {
            var k = new MeshKit(1);
            var plain = StrapMesh(false, false); var pri = StrapMesh(true, false);
            foreach (var st in StrapSpots(o)) k.Append(st.priority ? pri : plain, Matrix4x4.Translate(st.pos));
            return k;
        }
    }
}
