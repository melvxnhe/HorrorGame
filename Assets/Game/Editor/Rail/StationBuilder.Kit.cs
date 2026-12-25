// StationBuilder.Kit.cs  -  the station builder's toolbox: a small mesh batcher (boxes, quads, prisms, cylinders with world-projected
// UVs in metres), Standard-shader materials, deterministic procedural textures, and the emit step (lightmap UVs, asset save, static
// flags, lightmap scale). Design/Train/CONTRACT.md "Helper 1"; engine rules CLAUDE.md hard rule 1 (Built-in RP, Standard shader).
using System;
using System.Collections.Generic;
using System.Globalization;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace Game.EditorTools
{
    public static partial class StationBuilder
    {
        // ================================================================== mesh batch

        /// <summary>Box face mask bits (axes of the box's own frame).</summary>
        const int FXN = 1, FXP = 2, FYN = 4, FYP = 8, FZN = 16, FZP = 32, FAll = 63, FNoBottom = FAll & ~FYN;

        /// <summary>Geometry of one renderer: vertices in station space, one submesh per material key (in first-use order).</summary>
        sealed class MB
        {
            public readonly string name;
            public readonly List<Vector3> v = new List<Vector3>();
            public readonly List<Vector3> n = new List<Vector3>();
            public readonly List<Vector2> uv = new List<Vector2>();
            public readonly List<string> order = new List<string>();
            readonly Dictionary<string, List<int>> sub = new Dictionary<string, List<int>>();
            /// <summary>Vertices that are laid out elsewhere for the lightmap: the steps of a flight, unrolled into one flat strip (Flight).</summary>
            public readonly Dictionary<int, Vector3> unrolled = new Dictionary<int, Vector3>();
            public int strips;
            bool byTime;
            public MB(string name) { this.name = name; }
            /// <summary>Whether it is night, for geometry that is not the same in the evening: whoever asks here gives the batch a mesh asset of its own at
            /// night (Emit). Geometry never reads s_night itself: both scenes would share one file, and the one built last would win (R4R-2, FR-481).</summary>
            public bool Night { get { byTime = true; return s_night; } }
            public string Asset { get { return "Station_" + name + (byTime && s_night ? "_Night" : ""); } }
            public bool Empty { get { return v.Count == 0; } }
            public IEnumerable<string> Keys { get { return order; } }
            public List<int> Tris(string mat)
            {
                List<int> t;
                if (!sub.TryGetValue(mat, out t)) { t = new List<int>(); sub[mat] = t; order.Add(mat); }
                return t;
            }

            /// <summary>Empties the batch (ShellCut of StationBuilder.Shell.cs fills it again).</summary>
            public void Clear() { v.Clear(); n.Clear(); uv.Clear(); order.Clear(); sub.Clear(); unrolled.Clear(); }

            /// <summary>Gives the faces of one material to another one, with a single point of its picture as their colour.</summary>
            public void Recolour(string from, string to, Vector2 at)
            {
                List<int> t; if (!sub.TryGetValue(from, out t)) return;
                foreach (int i in t) uv[i] = at;
                sub.Remove(from); order.Remove(from); Tris(to).AddRange(t);
            }

            static Vector2 Proj(Vector3 p, Vector3 nrm)
            {
                if (Mathf.Abs(nrm.y) > 0.7f) return new Vector2(p.x, p.z);
                var h = Vector3.Cross(Vector3.up, nrm); h.y = 0f;
                if (h.sqrMagnitude < 1e-8f) h = Vector3.right; else h.Normalize();
                return new Vector2(Vector3.Dot(p, h), p.y);
            }

            /// <summary>Quad with explicit UVs; p0..p3 run clockwise seen from the front (p0 bottom-left, p1 top-left, p2 top-right).</summary>
            public void QuadUV(Vector3 p0, Vector3 p1, Vector3 p2, Vector3 p3, Vector2 u0, Vector2 u1, Vector2 u2, Vector2 u3, string mat)
            {
                var cr = Vector3.Cross(p1 - p0, p2 - p0);
                if (cr.sqrMagnitude < 1e-12f) return;
                var nrm = cr.normalized;
                int b = v.Count;
                v.Add(p0); v.Add(p1); v.Add(p2); v.Add(p3);
                n.Add(nrm); n.Add(nrm); n.Add(nrm); n.Add(nrm);
                uv.Add(u0); uv.Add(u1); uv.Add(u2); uv.Add(u3);
                var t = Tris(mat);
                t.Add(b); t.Add(b + 1); t.Add(b + 2); t.Add(b); t.Add(b + 2); t.Add(b + 3);
            }

            /// <summary>Quad facing `want` (winding fixed to match), world-projected UVs in metres.</summary>
            public void QuadN(Vector3 p0, Vector3 p1, Vector3 p2, Vector3 p3, Vector3 want, string mat)
            {
                var cr = Vector3.Cross(p1 - p0, p2 - p0);
                if (cr.sqrMagnitude < 1e-12f) return;
                if (Vector3.Dot(cr, want) < 0f) { var tmp = p1; p1 = p3; p3 = tmp; cr = -cr; }
                var nrm = cr.normalized;
                QuadUV(p0, p1, p2, p3, Proj(p0, nrm), Proj(p1, nrm), Proj(p2, nrm), Proj(p3, nrm), mat);
            }

            /// <summary>Quad facing `want` with explicit UVs (metres, or 0..1 for a picture).</summary>
            public void QuadW(Vector3 p0, Vector3 p1, Vector3 p2, Vector3 p3, Vector2 u0, Vector2 u1, Vector2 u2, Vector2 u3, Vector3 want, string mat)
            {
                if (Vector3.Dot(Vector3.Cross(p1 - p0, p2 - p0), want) < 0f) { var t = p1; p1 = p3; p3 = t; var q = u1; u1 = u3; u3 = q; }
                QuadUV(p0, p1, p2, p3, u0, u1, u2, u3, mat);
            }

            /// <summary>Quad (or triangle: p3 = p2) with a normal of its own at every corner: rounded edges and shells. World-projected UVs.</summary>
            public void QuadS(Vector3 p0, Vector3 p1, Vector3 p2, Vector3 p3, Vector3 n0, Vector3 n1, Vector3 n2, Vector3 n3, string mat)
            {
                var want = n0 + n1 + n2 + n3; var cr = Vector3.Cross(p1 - p0, p2 - p0); if (cr.sqrMagnitude < 1e-14f) cr = Vector3.Cross(p2 - p0, p3 - p0); if (cr.sqrMagnitude < 1e-14f) return;
                if (Vector3.Dot(cr, want) < 0f) { var t = p1; p1 = p3; p3 = t; t = n1; n1 = n3; n3 = t; cr = -cr; }
                var f = cr.normalized; int b = v.Count; v.Add(p0); v.Add(p1); v.Add(p2); v.Add(p3); n.Add(n0.normalized); n.Add(n1.normalized); n.Add(n2.normalized); n.Add(n3.normalized);
                uv.Add(Proj(p0, f)); uv.Add(Proj(p1, f)); uv.Add(Proj(p2, f)); uv.Add(Proj(p3, f)); var l = Tris(mat);
                if ((p1 - p2).sqrMagnitude > 1e-12f && (p0 - p1).sqrMagnitude > 1e-12f) { l.Add(b); l.Add(b + 1); l.Add(b + 2); }
                if ((p2 - p3).sqrMagnitude > 1e-12f && (p3 - p0).sqrMagnitude > 1e-12f) { l.Add(b); l.Add(b + 2); l.Add(b + 3); }
            }

            public void TriN(Vector3 a, Vector3 b, Vector3 c, Vector3 want, string mat)
            {
                var cr = Vector3.Cross(b - a, c - a);
                if (cr.sqrMagnitude < 1e-12f) return;
                if (Vector3.Dot(cr, want) < 0f) { var tmp = b; b = c; c = tmp; cr = -cr; }
                var nrm = cr.normalized;
                int i = v.Count;
                v.Add(a); v.Add(b); v.Add(c); n.Add(nrm); n.Add(nrm); n.Add(nrm);
                uv.Add(Proj(a, nrm)); uv.Add(Proj(b, nrm)); uv.Add(Proj(c, nrm));
                var t = Tris(mat); t.Add(i); t.Add(i + 1); t.Add(i + 2);
            }

            /// <summary>Box with centre, size and rotation; faces = mask of the box's own axes.</summary>
            public void Box(Vector3 c, Vector3 size, Quaternion r, string mat, int faces = FAll)
            {
                Vector3 ax = r * Vector3.right, ay = r * Vector3.up, az = r * Vector3.forward;
                Vector3 X = ax * (size.x * 0.5f), Y = ay * (size.y * 0.5f), Z = az * (size.z * 0.5f);
                if ((faces & FXN) != 0) Face(c - X, -ax, Y, Z, mat);
                if ((faces & FXP) != 0) Face(c + X, ax, Y, Z, mat);
                if ((faces & FYN) != 0) Face(c - Y, -ay, X, Z, mat);
                if ((faces & FYP) != 0) Face(c + Y, ay, X, Z, mat);
                if ((faces & FZN) != 0) Face(c - Z, -az, X, Y, mat);
                if ((faces & FZP) != 0) Face(c + Z, az, X, Y, mat);
            }
            void Face(Vector3 fc, Vector3 nrm, Vector3 a, Vector3 b, string mat)
            {
                QuadN(fc - a - b, fc - a + b, fc + a + b, fc + a - b, nrm, mat);
            }
            /// <summary>Axis-aligned box from min / max corners.</summary>
            public void BoxMM(Vector3 min, Vector3 max, string mat, int faces = FAll)
            {
                if (max.x - min.x < 1e-4f || max.y - min.y < 1e-4f || max.z - min.z < 1e-4f) return;
                Box((min + max) * 0.5f, max - min, Quaternion.identity, mat, faces);
            }
            /// <summary>Box between two points (a beam / rail / handrail) with a square-ish cross-section w x h; up = hint.</summary>
            public void Beam(Vector3 a, Vector3 b, float w, float h, string mat, Vector3? upHint = null)
            {
                var d = b - a; float len = d.magnitude; if (len < 1e-4f) return;
                var up = upHint ?? Vector3.up;
                if (Mathf.Abs(Vector3.Dot(d / len, up.normalized)) > 0.98f) up = Vector3.forward;
                Box((a + b) * 0.5f, new Vector3(w, h, len), Quaternion.LookRotation(d / len, up), mat);
            }

            /// <summary>Convex polygon (points in the U/V plane around `o`) extruded along W from w0 to w1, sides and caps.</summary>
            public void Prism(IList<Vector2> poly, Vector3 o, Vector3 U, Vector3 V, Vector3 W, float w0, float w1, string mat, bool caps = true)
            {
                int cnt = poly.Count; if (cnt < 3) return;
                Vector2 cen = Vector2.zero; foreach (var p in poly) cen += p; cen /= cnt;
                Func<Vector2, float, Vector3> P = (p, w) => o + U * p.x + V * p.y + W * w;
                for (int i = 0; i < cnt; i++)
                {
                    Vector2 a = poly[i], b = poly[(i + 1) % cnt];
                    var e = b - a; var nn = new Vector2(e.y, -e.x);
                    if (Vector2.Dot(nn, (a + b) * 0.5f - cen) < 0f) nn = -nn;
                    var want = (U * nn.x + V * nn.y).normalized;
                    QuadN(P(a, w0), P(a, w1), P(b, w1), P(b, w0), want, mat);
                }
                if (!caps) return;
                for (int i = 1; i < cnt - 1; i++)
                {
                    TriN(P(poly[0], w0), P(poly[i], w0), P(poly[i + 1], w0), -W * Mathf.Sign(w1 - w0), mat);
                    TriN(P(poly[0], w1), P(poly[i], w1), P(poly[i + 1], w1), W * Mathf.Sign(w1 - w0), mat);
                }
            }

            /// <summary>Vertical cylinder (flat-shaded sides), optional top cap.</summary>
            public void Cyl(Vector3 b, float r, float h, int sides, string mat, bool top = true)
            {
                for (int i = 0; i < sides; i++)
                {
                    float a0 = i * Mathf.PI * 2f / sides, a1 = (i + 1) * Mathf.PI * 2f / sides;
                    var d0 = new Vector3(Mathf.Cos(a0), 0f, Mathf.Sin(a0)) * r; var d1 = new Vector3(Mathf.Cos(a1), 0f, Mathf.Sin(a1)) * r;
                    var mid = ((d0 + d1) * 0.5f).normalized;
                    QuadN(b + d0, b + d0 + Vector3.up * h, b + d1 + Vector3.up * h, b + d1, mid, mat);
                    if (top) TriN(b + Vector3.up * h, b + d0 + Vector3.up * h, b + d1 + Vector3.up * h, Vector3.up, mat);
                }
            }

            /// <summary>Thin flat disc (axis = `axis`), both faces; used for round sign plates.</summary>
            public void Disc(Vector3 c, Vector3 axis, float r, float thick, int sides, string mat)
            {
                axis.Normalize();
                var u = Vector3.Cross(axis, Vector3.up); if (u.sqrMagnitude < 1e-6f) u = Vector3.right; u.Normalize();
                var w = Vector3.Cross(axis, u);
                var poly = new List<Vector2>();
                for (int i = 0; i < sides; i++) { float a = i * Mathf.PI * 2f / sides; poly.Add(new Vector2(Mathf.Cos(a) * r, Mathf.Sin(a) * r)); }
                Prism(poly, c, u, w, axis, -thick * 0.5f, thick * 0.5f, mat);
            }

            public double Area()
            {
                double a = 0;
                foreach (var k in order) { var t = sub[k]; for (int i = 0; i < t.Count; i += 3) a += Vector3.Cross(v[t[i + 1]] - v[t[i]], v[t[i + 2]] - v[t[i]]).magnitude * 0.5; }
                return a;
            }

            public Mesh ToMesh(string meshName, bool lightmapUV)
            {
                var m = new Mesh { name = meshName };
                if (v.Count > 65000) m.indexFormat = IndexFormat.UInt32;
                m.SetVertices(v); m.SetNormals(n); m.SetUVs(0, uv);
                m.subMeshCount = order.Count;
                for (int i = 0; i < order.Count; i++) m.SetTriangles(sub[order[i]], i, true);
                m.RecalculateBounds();
                m.RecalculateTangents();
                if (lightmapUV)
                {
                    // lightmap UVs (CONTRACT "Static geometry"): whole walls and floors as one chart; Unity's unwrap gave every facet its own (V3's finding)
                    if (unrolled.Count == 0) Iwatsuki.EditorTools.IwLightmapUv.Apply(m, Matrix4x4.identity, 2f / Cfg.AssumedTexelsPerUnit, 1f / Cfg.AssumedTexelsPerUnit);
                    else
                    {
                        // the layout reads the positions: give it the unrolled strips and carry the real positions and normals along in the other channels
                        var pos = m.vertices; var lay = m.vertices; var real = new List<Vector4>(); float low = m.bounds.min.y;
                        foreach (var q in n) real.Add(new Vector4(q.x, q.y, q.z, 1f));
                        foreach (var q in unrolled) lay[q.Key] = new Vector3(q.Value.x, low + q.Value.y, q.Value.z);
                        m.vertices = lay; m.normals = pos; m.SetTangents(real);
                        Iwatsuki.EditorTools.IwLightmapUv.Apply(m, Matrix4x4.identity, 2f / Cfg.AssumedTexelsPerUnit, 1f / Cfg.AssumedTexelsPerUnit);
                        pos = m.normals; var back = m.tangents; var nor = new Vector3[back.Length]; for (int i = 0; i < nor.Length; i++) nor[i] = back[i];
                        m.vertices = pos; m.normals = nor; m.RecalculateBounds(); m.RecalculateTangents();
                    }
                }
                return m;
            }
        }

        // ================================================================== emit (save mesh, renderer, flags)

        /// <summary>Static, lightmapped (default) / static probe-lit / dynamic.</summary>
        enum Lit { Lightmap, Probe, Dynamic }

        const StaticEditorFlags StaticFlags = StaticEditorFlags.ContributeGI | StaticEditorFlags.BatchingStatic | StaticEditorFlags.OccluderStatic |
                                             StaticEditorFlags.OccludeeStatic | StaticEditorFlags.ReflectionProbeStatic;   // CONTRACT "Static geometry" (+ reflection probes)

        /// <summary>Turns a batch into a saved mesh asset + MeshRenderer under `parent` (geometry in station space). Empty batch: null.</summary>
        static GameObject Emit(MB mb, Transform parent, Lit lit = Lit.Lightmap, float lmScale = 1f, string goName = null)
        {
            ShellSwap(mb, ref lit);                                                    // StationBuilder.Shell.cs: the modelled building for the boxes
            if (mb == null || mb.Empty) return null;
            string nm = goName ?? mb.name;
            if (lit != Lit.Dynamic) FlatColours(mb);
            var mesh = SaveMesh(mb.ToMesh(mb.Asset, lit == Lit.Lightmap), mb.Asset);
            var go = new GameObject(nm);
            go.transform.SetParent(parent, false);
            StationSpace(go.transform);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var r = go.AddComponent<MeshRenderer>();
            var mats = new List<Material>(); foreach (var k in mb.Keys) mats.Add(M(GroundKey(mb.name, k)));
            r.sharedMaterials = mats.ToArray();
            r.shadowCastingMode = ShadowCastingMode.On;
            double area = mb.Area();
            float scale = lmScale;
            if (lit != Lit.Dynamic)
            {
                // see-through batches (glass, chain-link, cut-out signs) must not occlude what is behind them
                bool seeThrough = false;
                foreach (var k in mb.Keys) { MatSpec sp; if (s_matTable.TryGetValue(k, out sp) && (sp.cutout || sp.alpha < 0.999f)) seeThrough = true; }
                GameObjectUtility.SetStaticEditorFlags(go, seeThrough ? StaticFlags & ~StaticEditorFlags.OccluderStatic : StaticFlags);
                r.receiveGI = lit == Lit.Lightmap ? ReceiveGI.Lightmaps : ReceiveGI.LightProbes;
                if (lit == Lit.Lightmap)
                {
                    // keep every renderer inside one lightmap page at the assumed bake resolution (Cfg.AssumedTexelsPerUnit)
                    float limit = Cfg.LightmapTexelBudget / (Mathf.Sqrt((float)Math.Max(area, 1.0)) * Cfg.AssumedTexelsPerUnit);
                    if (scale > limit) scale = limit;
                    if (Mathf.Abs(scale - 1f) > 1e-4f)
                    {
                        var so = new SerializedObject(r); var p = so.FindProperty("m_ScaleInLightmap");
                        if (p != null) { p.floatValue = scale; so.ApplyModifiedPropertiesWithoutUndo(); }
                    }
                }
            }
            else
            {
                GameObjectUtility.SetStaticEditorFlags(go, 0);
                r.receiveGI = ReceiveGI.LightProbes;
            }
            s_renderers++;
            s_vertices += mb.v.Count;
            Log("  mesh " + nm + ": " + mb.v.Count + " verts, " + mb.order.Count + " materials, " + area.ToString("F0", CultureInfo.InvariantCulture) + " m2, " +
                (lit == Lit.Lightmap ? "lightmapped x" + scale.ToString("F2", CultureInfo.InvariantCulture) : lit == Lit.Probe ? "static, probe-lit" : "dynamic"));
            return go;
        }

        /// <summary>Puts a transform at the Station root's frame, so geometry built in station coordinates lands where it was built.</summary>
        static void StationSpace(Transform t)
        {
            t.SetPositionAndRotation(s_station.position, s_station.rotation);
            t.localScale = Vector3.one;                                             // the Station tree is never scaled
        }

        static Mesh SaveMesh(Mesh m, string name)
        {
            string path = MeshDir + "/" + name + ".asset"; RailAssets.Wrote(path, m);
            var old = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (old != null) { CopyMesh(m, old); UnityEngine.Object.DestroyImmediate(m); EditorUtility.SetDirty(old); return old; }
            AssetDatabase.CreateAsset(m, path);
            return m;
        }

        /// <summary>Writes a mesh over an old asset (same GUID); why not EditorUtility.CopySerialized: IwEditorUtil.CopyMesh.</summary>
        public static void CopyMesh(Mesh from, Mesh to) { Iwatsuki.EditorTools.IwEditorUtil.CopyMesh(from, to); }

        // ================================================================== plain helpers

        static GameObject Node(Transform parent, string name) { var go = new GameObject(name); go.transform.SetParent(parent, false); return go; }

        /// <summary>Empty at a station-space position / rotation under `parent` (any parent in the Station tree).</summary>
        static Transform Anchor(Transform parent, string name, Vector3 pos, Quaternion rot)
        {
            var go = new GameObject(name); go.transform.SetParent(parent, false);
            go.transform.SetPositionAndRotation(s_station.TransformPoint(pos), s_station.rotation * rot);
            return go.transform;
        }

        /// <summary>BoxCollider object (station-space centre, size, rotation). Trigger optional. Not static, no renderer.</summary>
        static BoxCollider Col(Transform parent, string name, Vector3 center, Vector3 size, Quaternion rot, bool trigger = false)
        {
            var t = Anchor(parent, name, center, rot);
            var bc = t.gameObject.AddComponent<BoxCollider>();
            bc.size = size; bc.center = Vector3.zero; bc.isTrigger = trigger;
            s_colliders++;
            return bc;
        }
        static BoxCollider ColMM(Transform parent, string name, Vector3 min, Vector3 max, bool trigger = false)
        {
            return Col(parent, name, (min + max) * 0.5f, max - min, Quaternion.identity, trigger);
        }
        /// <summary>Box visual + matching collider.</summary>
        static void SolidMM(MB mb, Transform cols, string name, Vector3 min, Vector3 max, string mat, int faces = FAll)
        {
            mb.BoxMM(min, max, mat, faces);
            ColMM(cols, name, min, max);
        }

        static Quaternion Yaw(float deg) { return Quaternion.Euler(0f, deg, 0f); }
        static Vector3 V3(float x, float y, float z) { return new Vector3(x, y, z); }
        static string F2(float f) { return f.ToString("F2", CultureInfo.InvariantCulture); }
        static string Vs(Vector3 p) { return "(" + F2(p.x) + ", " + F2(p.y) + ", " + F2(p.z) + ")"; }

        /// <summary>Deterministic hash noise in [0, 1) (no System.Random: output must not depend on the runtime's RNG).</summary>
        static float Hash(int x, int y, int seed)
        {
            unchecked
            {
                uint h = (uint)(x * 374761393 + y * 668265263 + seed * 1442695041);
                h = (h ^ (h >> 13)) * 1274126177u; h ^= h >> 16;
                return (h & 0xFFFFFF) / 16777216f;
            }
        }
        sealed class Rng
        {
            uint s;
            public Rng(uint seed) { s = seed == 0 ? 0x9E3779B9u : seed; }
            public float Next() { unchecked { s ^= s << 13; s ^= s >> 17; s ^= s << 5; return (s & 0xFFFFFF) / 16777216f; } }
            public float Range(float a, float b) { return a + (b - a) * Next(); }
        }

        static void EnsureFolder(string path) { Iwatsuki.EditorTools.IwEditorUtil.EnsureFolder(path); }

        // ================================================================== materials

        sealed class MatSpec
        {
            public Color color = Color.white; public float smooth = 0.2f, metal = 0f;
            public string tex; public float tile = 1f;                              // procedural texture key, metres per texture repeat
            public Texture2D texAsset, normalAsset;                                              // explicit texture (signs); UVs 0..1 then
            public bool emissive; public Color emission = Color.black; public bool bakedEmissive;
            public float alpha = 1f; public bool cutout;
            public string art, normal, gloss; public float bump = 0.3f;             // pictures of Station/Art (station_art.py): colour, relief, smoothness in the alpha (x smooth)
            public bool glossAlpha;                                                  // the alpha of the colour picture is its smoothness (x smooth)
            public Texture2D glow; public Vector2 offset;                            // emission picture of its own; texture offset in repeats
            public string look, wearMap; public Vector4 wearRect;                    // ground of the town (IW/Town): "Paving", "Asphalt", "Paint", "Kerb"; the plaza's own wear map and its world rectangle

            /// <summary>One of the town's ground pictures (Textures/TownRoad), `metres` per repeat, worn by the wear map of Iwatsuki's plaza (HWear: of Higashi's).</summary>
            public MatSpec Worn(string picture, float metres, string how, bool relief = true)
            {
                texAsset = TownTex("TownRoad", picture + "_Color"); normalAsset = relief ? TownTex("TownRoad", picture + "_Normal") : null;
                tile = metres; look = how; wearMap = "PlazaWear_Iwatsuki"; wearRect = Cfg.WearRect; return this;
            }
            public MatSpec HWear() { var m = (MatSpec)MemberwiseClone(); m.wearMap = "PlazaWear_Higashi"; m.wearRect = Cfg.HWearRect; return m; }

            public MatSpec Art(string colour, float metres, string normalMap = null, string glossMap = null, float strength = 0.3f, float floorY = 0f)
            {
                art = colour; tile = metres; normal = normalMap; gloss = glossMap; bump = strength; tex = null;
                offset = new Vector2(0f, -floorY / metres); return this;            // v = 0 of the picture stands on floorY
            }
        }

        static MatSpec S(float r, float g, float b, float smooth = 0.2f, float metal = 0f, string tex = null, float tile = 1f)
        {
            return new MatSpec { color = new Color(r, g, b), smooth = smooth, metal = metal, tex = tex, tile = tile };
        }
        static MatSpec E(float r, float g, float b, Color emission, bool baked)
        {
            return new MatSpec { color = new Color(r, g, b), smooth = 0.3f, emissive = true, emission = emission, bakedEmissive = baked };
        }

        /// <summary>The station's material table (Standard shader). Colours: a Kanto station of the 2010s (research station_and_line.md §1).</summary>
        static Dictionary<string, MatSpec> MatTable()
        {
            var cool = Iwatsuki.EditorTools.IwWorldConfig.CoolLamp; var warm = Iwatsuki.EditorTools.IwWorldConfig.WarmLamp;
            var t = new Dictionary<string, MatSpec>();
            // track bed: stones, sleepers and fastenings are one picture (UVs of their own: StationBuilder.Detail.cs TrackBed)
            t["Track"] = S(1f, 1f, 1f, 0.12f).Art("T_Track_Color", 1f, "T_Track_Normal", null, 1f);
            t["Rail"] = S(0.27f, 0.185f, 0.135f, 0.25f, 0.1f);
            t["RailHead"] = S(0.66f, 0.67f, 0.68f, 0.82f, 0.35f);
            // metals (IN-3): a baked lamp gives no highlight and metallic takes the diffuse part away, so steel went black. Metallic stays at 0.35
            // and below; the light and dark of steel is in the picture (T_Steel: broad steps from top to bottom, brushing)
            t["Steel"] = S(0.32f, 0.33f, 0.34f, 0.35f, 0.15f);
            t["Trough"] = S(0.46f, 0.455f, 0.44f, 0.2f);
            t["Wire"] = S(0.20f, 0.17f, 0.14f, 0.3f, 0.6f);
            // platforms
            t["PlatformTop"] = S(0.62f, 0.62f, 0.60f, 0.9f).Art("T_Platform_Color", 5f, "T_Platform_Normal", "T_Platform_Gloss", 0.4f);
            t["PlatformFace"] = S(1f, 1f, 1f, 0.08f).Art("T_PlatFace_Color", 1f);          // UVs of its own: PlatformSide
            t["Edge"] = S(0.92f, 0.92f, 0.92f, 0.32f).Art("T_Edge_Color", 1f, "T_Edge_Normal", null, 1f);     // UVs of its own: EdgeStrips
            t["EdgeWhite"] = S(0.86f, 0.86f, 0.83f, 0.25f);
            t["Tactile"] = S(0.88f, 0.70f, 0.10f, 0.25f, 0f, "Tactile", 0.3f);
            t["TactileLine"] = S(0.88f, 0.70f, 0.10f, 0.25f, 0f, "Tactile", 0.3f);        // guide strips (explicit UVs: v along the walking direction)
            t["SteelWhite"] = S(0.84f, 0.85f, 0.84f, 0.3f, 0.2f);
            t["CanopyUnder"] = S(0.92f, 0.93f, 0.93f, 0.3f).Art("T_Canopy_Color", 2.4f, "T_Canopy_Normal", null, 1f);
            t["ColumnBlue"] = S(0.10f, 0.22f, 0.52f, 0.35f, 0.1f);
            t["ColumnGreen"] = S(0.12f, 0.46f, 0.24f, 0.35f, 0.1f);
            t["Stainless"] = S(0.68f, 0.69f, 0.70f, 0.55f, 0.3f).Art("T_Steel_Color", 1.05f, floorY: RailLayout.ConcourseY);
            t["FenceGrey"] = S(0.40f, 0.42f, 0.41f, 0.3f, 0.15f);
            t["FenceMesh"] = new MatSpec { color = new Color(0.45f, 0.47f, 0.46f), smooth = 0.3f, metal = 0.15f, tex = "Mesh", tile = 0.5f, cutout = true };
            t["BenchSeat"] = S(0.18f, 0.36f, 0.62f, 0.45f);
            t["BoardBox"] = S(0.06f, 0.06f, 0.07f, 0.35f, 0.2f);
            t["SignPlate"] = S(0.16f, 0.16f, 0.17f, 0.3f, 0.2f);
            t["SignMissing"] = S(0.50f, 0.50f, 0.50f, 0.2f);
            // deck
            t["WallWhite"] = S(0.86f, 0.85f, 0.82f, 0.15f).Art("T_Render_Color", 4f, "T_Render_Normal");
            t["WallInner"] = S(0.94f, 0.94f, 0.93f, 0.85f).Art("T_HallWall_Color", 3.2f, "T_HallWall_Normal", null, 0.8f, RailLayout.ConcourseY); t["WallInner"].glossAlpha = true;
            t["GateGlass"] = S(0.045f, 0.05f, 0.06f, 0.88f, 0.05f);                 // the black top of a gate
            t["WallBand"] = S(0.10f, 0.10f, 0.11f, 0.2f);
            t["Skirting"] = S(0.27f, 0.27f, 0.285f, 0.35f);
            t["FloorTile"] = S(0.74f, 0.74f, 0.72f, 1.0f).Art("T_HallFloor_Color", 2.4f, "T_HallFloor_Normal", "T_HallFloor_Gloss", 0.6f);
            t["Ceiling"] = S(0.94f, 0.94f, 0.93f, 0.1f).Art("T_HallCeil_Color", 1.2f);
            t["RoofTile"] = S(0.18f, 0.19f, 0.21f, 0.25f, 0.1f, "RoofTile", 2f);
            t["DeckUnder"] = S(0.62f, 0.62f, 0.60f, 0.1f, 0f, "Concrete", 4f);
            t["Glass"] = new MatSpec { color = new Color(0.55f, 0.62f, 0.66f), smooth = 0.92f, alpha = 0.28f };
            t["GlassDark"] = S(0.07f, 0.09f, 0.11f, 0.9f, 0.1f);
            t["DoorPanel"] = S(0.58f, 0.60f, 0.63f, 0.5f, 0.1f).Art("T_Steel_Color", 2.1f, floorY: RailLayout.ConcourseY);
            t["Shutter"] = S(0.56f, 0.57f, 0.58f, 0.3f, 0.1f, "Ribs", 0.6f);
            t["Locker"] = S(0.62f, 0.68f, 0.72f, 0.4f, 0.05f).Art("T_Steel_Color", 1.8f, floorY: RailLayout.ConcourseY);
            t["GateBody"] = S(0.72f, 0.73f, 0.75f, 0.55f, 0.2f).Art("T_Steel_Color", 0.95f, floorY: RailLayout.ConcourseY);
            t["GateTop"] = S(0.17f, 0.17f, 0.19f, 0.45f, 0.1f);
            t["GatePink"] = S(0.84f, 0.42f, 0.58f, 0.4f);
            t["GateReader"] = new MatSpec { color = new Color(0.20f, 0.42f, 0.85f), smooth = 0.6f, emissive = true, emission = new Color(0.04f, 0.10f, 0.28f) };
            t["GateFlap"] = S(0.86f, 0.52f, 0.64f, 0.55f);
            t["MachineBody"] = S(0.74f, 0.75f, 0.76f, 0.45f, 0.1f).Art("T_Steel_Color", 1.85f, floorY: RailLayout.ConcourseY);
            t["MachineDark"] = S(0.12f, 0.12f, 0.13f, 0.4f, 0.1f);
            t["Desk"] = S(0.45f, 0.36f, 0.26f, 0.3f);
            t["BellRed"] = S(0.75f, 0.08f, 0.06f, 0.5f);
            t["EscalatorSteel"] = S(0.52f, 0.52f, 0.54f, 0.45f, 0.25f).Art("T_Steel_Color", 0.8f);
            t["HandrailBlack"] = S(0.05f, 0.05f, 0.05f, 0.5f);
            // emissive (lights exist next to them: not baked, no double light in the bake). The gain (x1.3) turns 0.8 and more into white; the
            // bloom starts at 0.5 (threshold 1.0, soft knee 0.5), so the large ceiling panels stay just above 1 and only the small lamp heads glow
            t["LedPanel"] = E(0.95f, 0.97f, 1.0f, cool * 1.1f, false);
            t["GateLine"] = E(0.5f, 0.75f, 0.95f, new Color(0.20f, 0.62f, 0.95f), false);     // thin light line along the gates
            t["LampHead"] = E(0.95f, 0.97f, 1.0f, cool * 1.4f, false);
            t["FrameSteel"] = S(0.46f, 0.47f, 0.49f, 0.5f, 0.15f); t["BinSteel"] = S(0.60f, 0.61f, 0.63f, 0.45f, 0.1f).Art("T_Steel_Color", 0.95f);
            t["KioskWall"] = S(0.16f, 0.36f, 0.30f, 0.35f); t["WinFrame"] = S(0.44f, 0.45f, 0.47f, 0.5f, 0.15f);
            t["LampWeak"] = E(0.95f, 0.97f, 1.0f, cool * 0.6f, false);               // fittings right over the eye (shelters, stairs)
            t["LedOff"] = S(0.62f, 0.64f, 0.66f, 0.3f);
            ArtMaterials(t); ShellMaterials(t);
            t["KobanRed"] = E(1.0f, 0.15f, 0.08f, new Color(1.6f, 0.12f, 0.05f), true);
            t["WindowLit"] = E(0.9f, 0.8f, 0.6f, warm * 0.9f, false);
            t["WindowCool"] = E(0.85f, 0.9f, 0.95f, cool * 0.33f, false);          // an office with its lamps on, not a lamp: 0.6 came out white (FR-684)
            // plaza
            // the ground is the town's own (shader, pictures, scale), worn by a map of each plaza (Tools/world/station/plaza_wear.py): wheel lanes, patches,
            // drip lines, dirt in the corners. The old pictures at double size, clean from edge to edge, looked like a test scene beside the street (C7D-2, FR-672)
            t["Paving"] = S(1.12f, 1.10f, 1.08f, 0.30f).Worn("Plaza", 3.6f, "Paving");
            t["Kerb"] = S(1f, 1f, 0.98f, 0.12f).Worn("Concrete", 2f, "Kerb");
            t["Asphalt"] = S(0.90f, 0.90f, 0.90f, 0.12f).Worn("Asphalt", 2f, "Asphalt");
            t["RoadLine"] = S(0.982f, 0.982f, 0.949f, 0.25f).Worn("Paint", 2f, "Paint", false);
            t["Gutter"] = S(0.80f, 0.80f, 0.78f, 0.12f).Worn("Concrete", 2f, "Kerb");
            t["Lid"] = new MatSpec { color = new Color(1.15f, 1.15f, 1.15f), smooth = 0.35f, metal = 0.15f, texAsset = TownTex("TownRoad", "Lids_Color"), normalAsset = TownTex("TownRoad", "Lids_Normal") };
            foreach (var k in new[] { "Paving", "Kerb", "Asphalt", "RoadLine" }) t["Hi_" + k] = t[k].HWear();
            t["Ground"] = S(0.24f, 0.24f, 0.19f, 0.05f, 0f, "Ground", 6f);
            t["Soil"] = new MatSpec { color = new Color(0.85f, 0.85f, 0.85f), smooth = 0.05f, texAsset = TownTex("TownGround", "Soil_Color"), normalAsset = TownTex("TownGround", "Soil_Normal"), tile = 2f };
            t["Shrub"] = S(0.62f, 0.72f, 0.60f, 0.1f).Art("T_Leaves_Color", 0.9f);
            t["PoleGreen"] = S(0.12f, 0.30f, 0.20f, 0.4f, 0.1f);
            t["PoleGrey"] = S(0.55f, 0.56f, 0.57f, 0.4f, 0.15f);
            t["PoleConcrete"] = new MatSpec { color = new Color(0.72f, 0.72f, 0.70f), smooth = 0.1f, texAsset = TownTex("TownRoad", "Concrete_Color"), tile = 2f };
            t["Cable"] = S(0.03f, 0.03f, 0.03f, 0.3f);
            t["Weeds"] = new MatSpec { color = Color.white, smooth = 0.1f, texAsset = TownTex("Nature_WeedAtlas", "Color"), cutout = true };
            t["Hi_BikeCard"] = new MatSpec { color = Color.white, smooth = 0.25f, texAsset = ArtTex("BikeCards"), cutout = true }; t["Hi_BikeDark"] = S(0.10f, 0.10f, 0.11f, 0.4f, 0.15f);      // the parked bicycles of both stations (BikeCard)
            t["Hi_BikeBasket"] = new MatSpec { color = new Color(0.55f, 0.56f, 0.57f), smooth = 0.3f, metal = 0.15f, tex = "Mesh", tile = 0.16f, cutout = true };
            t["ShelterRoof"] = S(0.74f, 0.77f, 0.80f, 0.4f, 0.3f);
            t["KobanWall"] = new MatSpec { color = new Color(1f, 1.05f, 1.08f), smooth = 0.25f, texAsset = TownTex("Bldg_BrickTile", "Color"), normalAsset = TownTex("Bldg_BrickTile", "Normal"), tile = 2f };      // small brown tiles, as on the houses of the town
            foreach (var w in new[] { new KeyValuePair<string, Color>("SilWallA", new Color(0.62f, 0.56f, 0.47f)), new KeyValuePair<string, Color>("SilWallB", new Color(0.50f, 0.51f, 0.53f)) })      // houses round the station: the facades of the town
                t[w.Key] = new MatSpec { color = w.Value, smooth = 0.1f, texAsset = TownTex("Bldg_Facade", "Color"), glow = TownTex("Bldg_Facade", s_night ? "EmissionNight" : "Emission"), emissive = true, emission = new Color(0.90f, 0.86f, 0.78f) * (s_night ? 1.7f : 1.2f) };
            t["Silhouette2"] = S(0.36f, 0.34f, 0.31f, 0.1f, 0f, "Concrete", 6f);
            t["SilRoof"] = S(0.10f, 0.10f, 0.11f, 0.15f, 0f, "RoofTile", 3f);
            return t;
        }

        static Dictionary<string, MatSpec> s_matTable;

        /// <summary>The two plazas share the ground's keys, not its wear: batches of Higashi ("Hi_...") take the twin with their own map.</summary>
        static string GroundKey(string batch, string key)
        {
            MatSpec s; return batch.StartsWith("Hi_", StringComparison.Ordinal) && s_matTable.TryGetValue(key, out s) && s.look != null && s_matTable.ContainsKey("Hi_" + key) ? "Hi_" + key : key;
        }
        /// <summary>A key with a wear map keeps its own material (FlatColours would paint it as a plain patch of the atlas).</summary>
        static bool IsWorn(string key) { MatSpec s; return s_matTable.TryGetValue(key, out s) && s.look != null; }

        /// <summary>Material by key; created / overwritten on first use in a build. Emissive keys get a "_Night" twin (Cfg.NightLight).</summary>
        static Material M(string key)
        {
            Material m;
            if (s_mats.TryGetValue(key, out m)) return m;
            MatSpec spec;
            if (!s_matTable.TryGetValue(key, out spec)) { Warn("unknown material key " + key + ": grey"); spec = S(0.5f, 0.5f, 0.5f); }
            string name = "Station_" + key + (spec.emissive && s_night ? "_Night" : "");
            m = WriteMaterial(MatDir + "/" + name + ".mat", name, spec, spec.emissive && s_night ? Cfg.NightLight : 1f);
            s_mats[key] = m;
            return m;
        }

        static Material WriteMaterial(string path, string name, MatSpec s, float emissionScale)
        {
            var town = s.look != null ? Shader.Find("IW/Town") : null; if (s.look != null && town == null) Warn("no shader IW/Town: " + name + " is plain");
            var m = new Material(town != null ? town : Shader.Find("Standard")) { name = name };
            m.SetColor("_Color", new Color(s.color.r, s.color.g, s.color.b, s.alpha));
            m.SetFloat("_Glossiness", s.smooth);
            m.SetFloat("_Metallic", s.metal);
            Texture2D tex = s.texAsset != null ? s.texAsset : s.art != null ? ArtTex(s.art) : (s.tex != null ? ProcTex(s.tex) : null);
            m.SetTexture("_MainTex", tex);
            float tiling = 1f / Mathf.Max(0.01f, s.tile);                          // world UVs are metres; sign quads use 0..1 with tile 1
            m.SetTextureScale("_MainTex", new Vector2(tiling, tiling)); m.SetTextureOffset("_MainTex", s.offset);
            if (s.normalAsset != null) { m.SetTexture("_BumpMap", s.normalAsset); m.SetFloat("_BumpScale", 1f); m.EnableKeyword("_NORMALMAP"); }
            if (s.normal != null) { m.SetTexture("_BumpMap", ArtTex(s.normal)); m.SetFloat("_BumpScale", s.bump); m.EnableKeyword("_NORMALMAP"); }
            if (s.gloss != null) { m.SetTexture("_MetallicGlossMap", ArtTex(s.gloss)); m.SetFloat("_GlossMapScale", s.smooth); m.EnableKeyword("_METALLICGLOSSMAP"); }
            if (s.glossAlpha) { m.SetFloat("_SmoothnessTextureChannel", 1f); m.SetFloat("_GlossMapScale", s.smooth); m.EnableKeyword("_SMOOTHNESS_TEXTURE_ALBEDO_CHANNEL_A"); }
            if (s.cutout)
            {
                m.SetFloat("_Mode", 1f); m.SetOverrideTag("RenderType", "TransparentCutout");
                m.SetInt("_SrcBlend", (int)BlendMode.One); m.SetInt("_DstBlend", (int)BlendMode.Zero); m.SetInt("_ZWrite", 1);
                m.EnableKeyword("_ALPHATEST_ON"); m.SetFloat("_Cutoff", 0.5f); m.renderQueue = (int)RenderQueue.AlphaTest;
            }
            else if (s.alpha < 0.999f)
            {
                m.SetFloat("_Mode", 3f); m.SetOverrideTag("RenderType", "Transparent");            // Standard "Transparent" (premultiplied), as IwMaterialBuilder
                m.SetInt("_SrcBlend", (int)BlendMode.One); m.SetInt("_DstBlend", (int)BlendMode.OneMinusSrcAlpha); m.SetInt("_ZWrite", 0);
                m.EnableKeyword("_ALPHAPREMULTIPLY_ON"); m.renderQueue = (int)RenderQueue.Transparent;
            }
            else
            {
                m.SetFloat("_Mode", 0f);
                m.SetInt("_SrcBlend", (int)BlendMode.One); m.SetInt("_DstBlend", (int)BlendMode.Zero); m.SetInt("_ZWrite", 1);
                m.renderQueue = -1;
            }
            if (s.emissive)
            {
                m.EnableKeyword("_EMISSION");
                m.SetColor("_EmissionColor", s.emission * emissionScale);
                if (s.texAsset != null) m.SetTexture("_EmissionMap", s.glow != null ? s.glow : tex);
                // None (not EmissiveIsBlack): the Standard shader reads EmissiveIsBlack as "emission off" and drops _EMISSION (DECISIONS TL-22)
                m.globalIlluminationFlags = s.bakedEmissive ? MaterialGlobalIlluminationFlags.BakedEmissive : MaterialGlobalIlluminationFlags.None;
            }
            else
            {
                m.SetColor("_EmissionColor", Color.black);
                m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.EmissiveIsBlack;
            }
            if (town != null) Wear(m, s);
            m.enableInstancing = false; RailAssets.Wrote(path, m);
            var old = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (old != null) { EditorUtility.CopySerialized(m, old); UnityEngine.Object.DestroyImmediate(m); EditorUtility.SetDirty(old); return old; }
            AssetDatabase.CreateAsset(m, path);
            s_materialsWritten++;
            return m;
        }

        /// <summary>The town's look of a ground (values: Tools/world town.json, materials IW_Pave_PlazaStone, IW_Road_Asphalt, IW_Mark_White, IW_Kerb_Concrete). Tone 1: the
        /// plaza maps hold the change as it is. No mirrored sky: its cube is set by the town's sky alone and could be anybody's here.</summary>
        static void Wear(Material m, MatSpec s)
        {
            bool asphalt = s.look == "Asphalt", paint = s.look == "Paint", kerb = s.look == "Kerb";
            m.SetTexture("_TownMap", ArtTex(s.wearMap)); m.SetTexture("_TownNoise", TownTex("Town", "Noise")); m.SetVector("_TownRect", s.wearRect);
            m.SetFloat("_Tone", 1f); m.SetFloat("_SkySheen", 0f);
            m.SetFloat("_Mottle", asphalt ? 0.30f : paint ? 0.18f : kerb ? 0.20f : 0.24f);
            m.SetFloat("_Dust", asphalt ? 0.85f : paint ? 0.55f : 0.80f); m.SetFloat("_Moss", asphalt ? 0.60f : paint ? 0.40f : 0.85f);
            m.SetFloat("_Crack", asphalt ? 0.85f : 0f); m.SetFloat("_Fade", paint ? 0.77f : 0f); m.SetFloat("_Gloss", paint ? 0.1f : 0.5f);
            if (asphalt) m.EnableKeyword("_TOWN_ASPHALT"); if (paint) m.EnableKeyword("_TOWN_PAINT");
        }

        /// <summary>A material of its own for a runtime-driven quad (display, lamp, screen): Instances/&lt;name&gt;.mat.</summary>
        static Material InstanceMaterial(string name, Color albedo, Color emission)
        {
            var spec = new MatSpec { color = albedo, smooth = 0.6f, emissive = true, emission = emission, bakedEmissive = false };
            return WriteMaterial(InstMatDir + "/" + name + ".mat", name, spec, 1f);
        }

        // ================================================================== procedural textures (deterministic, saved once per version)

        const int TexSize = 256;
        const string TexVersion = "v1";

/// <summary>A texture of the town (Assets/Iwatsuki/Art/Textures/&lt;set&gt;/&lt;set&gt;_&lt;kind&gt;.png).</summary>
        static Texture2D TownTex(string set, string kind)
        {
            string path = "Assets/Iwatsuki/Art/Textures/" + set + "/" + set + "_" + kind + ".png"; var t = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
            if (t == null) Warn("no texture " + path);
            return t;
        }

                static Texture2D ProcTex(string key)
        {
            Texture2D t;
            if (s_tex.TryGetValue(key, out t)) return t;
            string path = TexDir + "/T_" + key + "_" + TexVersion + ".asset";
            t = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
            if (t == null)
            {
                t = new Texture2D(TexSize, TexSize, TextureFormat.RGBA32, true, false) { name = "T_" + key + "_" + TexVersion };
                var px = new Color32[TexSize * TexSize];
                for (int y = 0; y < TexSize; y++)
                    for (int x = 0; x < TexSize; x++)
                        px[y * TexSize + x] = TexPixel(key, x, y);
                t.SetPixels32(px);
                t.wrapMode = TextureWrapMode.Repeat; t.filterMode = FilterMode.Trilinear; t.anisoLevel = 4;
                t.Apply(true, false);
                AssetDatabase.CreateAsset(t, path);
            }
            s_tex[key] = t;
            return t;
        }

        /// <summary>Tileable value noise (period TexSize / cell).</summary>
        static float VNoise(int x, int y, int cell, int seed)
        {
            int per = TexSize / cell;
            float fx = (float)x / cell, fy = (float)y / cell;
            int x0 = Mathf.FloorToInt(fx), y0 = Mathf.FloorToInt(fy);
            float tx = fx - x0, ty = fy - y0; tx = tx * tx * (3f - 2f * tx); ty = ty * ty * (3f - 2f * ty);
            Func<int, int, float> h = (a, b) => Hash(((a % per) + per) % per, ((b % per) + per) % per, seed);
            float a0 = Mathf.Lerp(h(x0, y0), h(x0 + 1, y0), tx), a1 = Mathf.Lerp(h(x0, y0 + 1), h(x0 + 1, y0 + 1), tx);
            return Mathf.Lerp(a0, a1, ty);
        }
        static float Fbm(int x, int y, int seed) { return VNoise(x, y, 64, seed) * 0.45f + VNoise(x, y, 16, seed + 1) * 0.3f + VNoise(x, y, 4, seed + 2) * 0.25f; }
        static Color32 G(float v, float a = 1f) { byte b = (byte)Mathf.Clamp(Mathf.RoundToInt(v * 255f), 0, 255); return new Color32(b, b, b, (byte)Mathf.RoundToInt(a * 255f)); }
        static Color32 C(float r, float g, float b, float a = 1f)
        {
            return new Color32((byte)Mathf.Clamp(Mathf.RoundToInt(r * 255f), 0, 255), (byte)Mathf.Clamp(Mathf.RoundToInt(g * 255f), 0, 255),
                               (byte)Mathf.Clamp(Mathf.RoundToInt(b * 255f), 0, 255), (byte)Mathf.Clamp(Mathf.RoundToInt(a * 255f), 0, 255));
        }

        /// <summary>Greyscale detail textures (tinted by the material colour) and one coloured (Tactile).</summary>
        static Color32 TexPixel(string key, int x, int y)
        {
            switch (key)
            {
                case "Concrete": return G(0.82f + 0.18f * Fbm(x, y, 11) - 0.08f * (Hash(x, y, 12) > 0.985f ? 1f : 0f));
                case "Ballast":
                {
                    float stones = VNoise(x, y, 4, 21), fine = Hash(x, y, 22);
                    return G(0.55f + 0.5f * stones * stones + 0.12f * (fine - 0.5f));
                }
                case "Asphalt": return G(0.80f + 0.12f * Fbm(x, y, 31) + 0.10f * (Hash(x, y, 32) - 0.5f));
                case "Ground": return G(0.70f + 0.30f * Fbm(x, y, 41) + 0.06f * (Hash(x, y, 42) - 0.5f));
                case "Tile":
                {
                    // 1.2 m texture: 4 x 4 tiles of 0.3 m, 2 px grout, per-tile tint
                    int cs = TexSize / 4; int tx = x / cs, ty = y / cs;
                    bool grout = x % cs < 2 || y % cs < 2;
                    return grout ? G(0.70f) : G(0.92f + 0.06f * Hash(tx, ty, 51) + 0.03f * (Fbm(x, y, 52) - 0.5f));
                }
                case "Ceiling":
                {
                    // 1.2 m: 2 x 2 panels of 0.6 m, frame lines, fine perforation
                    int cs = TexSize / 2;
                    bool line = x % cs < 2 || y % cs < 2;
                    bool dot = (x % 6 == 3) && (y % 6 == 3);
                    return line ? G(0.72f) : G(dot ? 0.86f : 0.97f);
                }
                case "Paving":
                {
                    // 1.6 m: running-bond blocks 0.2 x 0.1 m, joints, per-block tone
                    int bw = TexSize / 8, bh = TexSize / 16; int row = y / bh; int xo = (row % 2) * (bw / 2);
                    int bx = ((x + xo) % TexSize) / bw;
                    bool joint = (x + xo) % bw < 2 || y % bh < 2;
                    return joint ? G(0.62f) : G(0.84f + 0.12f * Hash(bx, row, 61) + 0.05f * (Fbm(x, y, 62) - 0.5f));
                }
                case "RoofTile":
                {
                    int rh = TexSize / 8; float rowShade = (y % rh) / (float)rh;
                    return G(0.78f + 0.22f * rowShade + 0.06f * (Hash(x / 32, y / rh, 71) - 0.5f));
                }
                case "Ribs": { float s = Mathf.Sin(y * Mathf.PI * 2f / (TexSize / 8f)); return G(0.85f + 0.15f * s); }
                case "Mesh":
                {
                    // chain-link diamonds, 0.5 m texture, cutout alpha
                    int p = TexSize / 8; int a = ((x + y) % p + p) % p, b = ((x - y) % p + p) % p;
                    bool wire = a < 3 || b < 3;
                    return wire ? G(1f, 1f) : G(1f, 0f);
                }
                case "Tactile":
                {
                    // fallback tactile tile (0.3 m): yellow with 5 x 5 raised dots (used only when signs.json has no "tactile")
                    int cs = TexSize / 5; float dx = (x % cs) - cs * 0.5f, dy = (y % cs) - cs * 0.5f; float r = Mathf.Sqrt(dx * dx + dy * dy) / (cs * 0.5f);
                    float shade = r < 0.55f ? 1.0f - 0.25f * (dx + dy) / cs : 0.88f;
                    return C(shade, shade, shade);
                }
            }
            return G(1f);
        }
    }
}
