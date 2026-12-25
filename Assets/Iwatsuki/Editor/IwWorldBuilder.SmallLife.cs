// IwWorldBuilder.SmallLife.cs  -  movement in the town without a story (graphics loop r2, P10; DECISIONS FR-380..FR-389). Reads
// Assets/Iwatsuki/Layout/iwatsuki_smalllife.json and the finished chunks and kit pieces of the open scene:
//   World/SmallLife         IwSmallLife (menu, old tubes)
//     Cloth                 curtains over shop doors; scaffold sheets and balcony laundry taken out of the chunks
//     Live                  everything that is off in the menu: insects, sitters, bats, crows, drips, vents with steam, television light, old tubes
// Cloth. Banners, laundry stands and tarpaulins are kit pieces (light probes already): they keep their renderer, their mesh is swapped for a copy with the
//   movement written into it (Generated/SmallLife/Cloth_*, shader Iwatsuki/Cloth from materials/looks/cloth.json), so they cost no draw more. They leave
//   the static batch: a merged shadow caster (IwShadowMerge) would hold still while the cloth moves. Scaffold sheets and laundry on balconies are slots of
//   lightmapped chunks: the slot gets an invisible material (Iwatsuki/Hidden, nothing in the picture and in the bake) and a copy hangs in its place. The
//   laundry changes from lightmap to light probes (one renderer per house); the sheets, with more points, keep a lightmap of their own (needs a bake;
//   probes until then). No other renderer changes, no lightmap UV of a chunk is touched.
// Everything else: quads whose paths are computed in the vertex shader; no shadow, no collider, no light, own seeds, ended by a LODGroup.
// Entries: Build (every world scene), PatchSmallLifeBatch (the three built scenes, no new bake). Seeds are numbers of the data file.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Iwatsuki;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using J = Iwatsuki.EditorTools.IwJson;

namespace Iwatsuki.EditorTools
{
    public static partial class IwWorldBuilder
    {
        public const string SmallLifeRootName = "SmallLife", SmallLifePath = IwWorldConfig.Root + "/Layout/iwatsuki_smalllife.json";
        public const string SmallLifeGenDir = IwWorldConfig.GeneratedDir + "/SmallLife", SmallLifeTexDir = IwWorldConfig.ArtDir + "/Textures/SmallLife";
        const string ClothShader = "Iwatsuki/Cloth", HiddenShader = "Iwatsuki/Hidden", HiddenSuffix = "_Still";

        public static void PatchSmallLifeBatch() { RunBatch(() => IwWorldConfig.All.Where(t => CmdArg("-iwScene") == null || string.Equals(CmdArg("-iwScene"), t.name, StringComparison.OrdinalIgnoreCase)).Select(PatchSmallLife).ToList().All(ok => ok)); }

        static bool PatchSmallLife(IwTimeSet ts)
        {
            string path = IwWorldConfig.ScenePath(ts);
            if (!File.Exists(path)) { Debug.LogWarning("FTF-CHECK WARN small life patch: scene missing, skipped: " + path); return true; }
            var scene = EditorSceneManager.OpenScene(path, OpenSceneMode.Single);
            bool ok = SmallLifeInOpenScene(ts);
            EditorSceneManager.MarkSceneDirty(scene); EditorSceneManager.SaveScene(scene); AssetDatabase.SaveAssets();
            return ok;
        }

        /// <summary>Builds the small life into the open world scene (PatchSmallLifeBatch). Nothing is saved here.</summary>
        internal static bool SmallLifeInOpenScene(IwTimeSet ts)
        {
            var res = new Result(); registry = IwMaterialBuilder.LoadRegistry(); matCache = new Dictionary<string, Material>();
            var world = GameObject.Find(WorldRootName).transform; chunksRoot = world.Find("Chunks");
            BuildSmallLife(res, ts, IwLayout.Load(), world);
            Debug.Log("FTF-BUILD small life " + ts.name + ": " + res.fails + " FAIL, " + res.warns + " WARN");
            return res.fails == 0;
        }

        // ------------------------------------------------------------------ all of it

        sealed class Life
        {
            public Result res; public IwTimeSet ts; public IwLayout L; public Transform world, live, cloth; public Dictionary<string, object> data; public MeshStore store; public GroundTris ground;
            public int draws, tris; public readonly SortedDictionary<string, int> count = new SortedDictionary<string, int>(StringComparer.Ordinal);
            public void Count(string what, int n = 1) { int c; count.TryGetValue(what, out c); count[what] = c + n; }
            /// <summary>Entries of one list of the data file that belong to this scene ("scenes", default evening and night).</summary>
            public IEnumerable<Dictionary<string, object>> List(string key)
            {
                foreach (var o in J.A(data, key) ?? new List<object>())
                {
                    var d = J.O(o); if (d == null) continue;
                    var sc = J.A(d, "scenes"); string now = ts.name.ToLowerInvariant();
                    if (sc != null ? sc.OfType<string>().Contains(now) : !ts.day) yield return d;
                }
            }
        }

        static void BuildSmallLife(Result res, IwTimeSet ts, IwLayout L, Transform world)
        {
            var old = world.Find(SmallLifeRootName); if (old != null) UnityEngine.Object.DestroyImmediate(old.gameObject);
            if (!File.Exists(SmallLifePath)) { Warn(res, "small life: no " + SmallLifePath); return; }
            Physics.SyncTransforms(); IwEditorUtil.EnsureFolder(SmallLifeGenDir);
            var root = Group(SmallLifeRootName, world); var c = root.gameObject.AddComponent<IwSmallLife>();
            clothDone.Clear();
            var f = new Life { res = res, ts = ts, L = L, world = world, data = J.O(IwJson.Parse(File.ReadAllText(SmallLifePath))), cloth = Group("Cloth", root), live = Group("Live", root), store = new MeshStore("SmallLife_" + ts.name) };
            c.live = f.live.gameObject; c.switcher = UnityEngine.Object.FindFirstObjectByType<FtfRigSwitcher>(FindObjectsInactive.Include);
            KitCloth(f); ChunkCloth(f); Curtains(f);
            Insects(f); Sitters(f); Birds(f); Drips(f); Vents(f); Televisions(f); Tubes(f, c);
            f.store.Save();
            Check(res, "small life placed", f.count.Values.Sum() > 20 && c.switcher != null, string.Join(", ", f.count.Select(k => k.Key + " " + k.Value).ToArray()) + "; " + f.draws + " renderers, " + f.tris + " triangles of its own");
        }

        /// <summary>One moving thing: own object, no shadow, no static flag, ends `end` metres from the eye.</summary>
        static MeshRenderer LifeObject(Life f, Transform parent, string name, Vector3 at, Mesh mesh, Material mat, float end, bool probes = false)
        {
            var go = new GameObject(name); go.transform.SetParent(parent, false); go.transform.position = at;
            mesh.name = name; go.AddComponent<MeshFilter>().sharedMesh = f.store.Add(mesh);
            var r = go.AddComponent<MeshRenderer>(); FxOnGround(r, mat); if (probes) r.lightProbeUsage = LightProbeUsage.BlendProbes;
            if (end > 0f) EndAt(go, end);
            f.draws++; f.tris += Enumerable.Range(0, r.GetComponent<MeshFilter>().sharedMesh.subMeshCount).Sum(s => (int)r.GetComponent<MeshFilter>().sharedMesh.GetIndexCount(s) / 3);
            return r;
        }

        static Material LifeMat(string name, string shader, Action<Material> set = null)
        {
            string path = SmallLifeGenDir + "/IW_Life_" + name + ".mat"; var sh = Shader.Find(shader);
            if (sh == null) throw new InvalidOperationException("shader missing: " + shader);
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null) { m = new Material(sh); AssetDatabase.CreateAsset(m, path); }
            m.shader = sh; if (set != null) set(m); EditorUtility.SetDirty(m);
            return m;
        }
        static Texture2D LifeTex(Life f, string name)
        {
            var t = AssetDatabase.LoadAssetAtPath<Texture2D>(SmallLifeTexDir + "/SmallLife_" + name + "_Color.png");
            if (t == null) Warn(f.res, "small life: texture missing: " + name + " (Tools/world/textures/small_life.py)");
            return t;
        }
        static Color LampTint(string c) { return c == "warm" ? new Color(1f, 0.74f, 0.46f) : c == "green" ? new Color(0.72f, 1f, 0.80f) : c == "machine" ? new Color(0.48f, 0.55f, 0.60f) : new Color(0.84f, 0.94f, 1f); }

        /// <summary>Quads whose four corners stand on one point; the shader spreads them.</summary>
        sealed class LifeMesh
        {
            public readonly List<Vector3> v = new List<Vector3>(), n = new List<Vector3>(); public readonly List<Vector4> tan = new List<Vector4>(), a = new List<Vector4>(), b = new List<Vector4>(), c = new List<Vector4>(), d = new List<Vector4>(); public readonly List<Color> col = new List<Color>(); public readonly List<int> tri = new List<int>();
            public static readonly Vector2[] Corners = { new Vector2(-1, -1), new Vector2(-1, 1), new Vector2(1, 1), new Vector2(1, -1) };
            public int Add(Vector3 p, Vector4 u0, Vector4 u1, Vector4 u2) { v.Add(p); a.Add(u0); b.Add(u1); c.Add(u2); return v.Count - 1; }
            public void Tri(int x, int y, int z) { tri.Add(x); tri.Add(y); tri.Add(z); }
            public void Quad(Vector3 p, Vector2 more, Vector4 u1, Vector4 u2) { int k = v.Count; foreach (var q in Corners) Add(p, new Vector4(q.x, q.y, more.x, more.y), u1, u2); Tri(k, k + 1, k + 2); Tri(k, k + 2, k + 3); }
            public Mesh Make(Bounds box)
            {
                var m = new Mesh { indexFormat = v.Count > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16 };
                m.SetVertices(v); if (n.Count == v.Count) m.SetNormals(n); if (tan.Count == v.Count) m.SetTangents(tan); if (col.Count == v.Count) m.SetColors(col);
                m.SetUVs(0, a); if (b.Count == v.Count) m.SetUVs(1, b); if (c.Count == v.Count) m.SetUVs(2, c); if (d.Count == v.Count) m.SetUVs(3, d);
                m.SetTriangles(tri, 0); m.bounds = box; return m;
            }
        }

        static float R(System.Random r, float a, float b) { return a + (b - a) * (float)r.NextDouble(); }
        static System.Random Seeded(string id) { return new System.Random(StableHash(id)); }
        static Vector3 Facing(float deg) { return new Vector3(Mathf.Sin(deg * Mathf.Deg2Rad), 0f, Mathf.Cos(deg * Mathf.Deg2Rad)); }

        // ------------------------------------------------------------------ cloth of kit pieces

        enum ClothKind { Hang = 1, Flag = 2, Sheet = 3, Tarp = 4 }

        static void KitCloth(Life f)
        {
            var kit = f.world.Find("Kit"); if (kit == null) return;
            foreach (var rule in J.A(f.data, "kit_cloth").Select(o => J.O(o)))
            {
                string name = J.S(rule, "kit"); var slots = J.A(rule, "slots").OfType<string>().ToArray(); var kind = (ClothKind)Enum.Parse(typeof(ClothKind), J.S(rule, "kind"));
                foreach (Transform t in kit)
                {
                    if (!PrefabName(t.gameObject).StartsWith(name, StringComparison.Ordinal)) continue;
                    int slotsMoved = SwapCloth(t, slots, kind, 0, m => m);
                    if (slotsMoved > 0) f.Count("cloth props");
                    foreach (var m in t.GetComponentsInChildren<MeshRenderer>(true).SelectMany(r => r.sharedMaterials)) if (m != null && slots.Any(q => m.name.StartsWith(q, StringComparison.Ordinal)) && m.shader.name != ClothShader)
                        Warn(f.res, "small life: " + m.name + " has the shader " + m.shader.name + ", not " + ClothShader + " (materials/looks/cloth.json)");
                }
            }
        }

        static readonly Dictionary<string, Mesh> clothDone = new Dictionary<string, Mesh>();

        /// <summary>Gives the cloth of a placed prop its movement: mesh copy with the data, material (`look` may change it), out of the static batch. Returns the slots moved.</summary>
        static int SwapCloth(Transform t, string[] slots, ClothKind kind, int split, Func<Material, Material> look)
        {
            int n = 0;
            foreach (var r in t.GetComponentsInChildren<MeshRenderer>(true))
            {
                var ms = r.sharedMaterials; var on = Enumerable.Range(0, ms.Length).Where(i => ms[i] != null && slots.Any(s => ms[i].name.StartsWith(s, StringComparison.Ordinal))).ToArray();
                var mf = r.GetComponent<MeshFilter>(); if (on.Length == 0 || mf == null || mf.sharedMesh == null) continue;
                var src = SourceMesh(mf); string id = "Cloth_" + src.name; Mesh m;
                if (!clothDone.TryGetValue(id, out m) || m == null) clothDone[id] = m = KitClothMesh(id, src, on, t.worldToLocalMatrix * r.transform.localToWorldMatrix, kind, split);
                if (mf.sharedMesh != m) { mf.sharedMesh = m; Record(mf); }
                bool other = false; foreach (int i in on) { var q = look(ms[i]); if (q != ms[i]) { ms[i] = q; other = true; } } if (other) { r.sharedMaterials = ms; Record(r); }
                var old = GameObjectUtility.GetStaticEditorFlags(r.gameObject); var fl = old & ~StaticEditorFlags.BatchingStatic;
                if (fl != old) { GameObjectUtility.SetStaticEditorFlags(r.gameObject, fl); Record(r.gameObject); }
                n += on.Length;
            }
            return n;
        }

        /// <summary>Banners and the ice flag in front of the cafe (GameAssembler.Cafe.cs CafeProp): flat cards there, so they get more points; their picture
        /// lies in a shared cafe material, they take a copy of it with the cloth shader.</summary>
        public static void CafeCloth(GameObject prop, string kit)
        {
            IwEditorUtil.EnsureFolder(SmallLifeGenDir);
            int n = SwapCloth(prop.transform, new[] { "IW_Cafe_Extra" }, kit.StartsWith("Cafe_Nobori", StringComparison.Ordinal) ? ClothKind.Flag : ClothKind.Hang, 3, own => LifeMat(own.name.Replace("IW_", ""), ClothShader, m =>
            { m.CopyPropertiesFromMaterial(own); m.shader = Shader.Find(ClothShader); m.shaderKeywords = new string[0]; m.renderQueue = -1; m.SetOverrideTag("RenderType", ""); m.SetFloat("_Trans", 0.7f); m.SetFloat("_Weave", 0.35f); m.SetFloat("_Cull", 2f); }));
            if (n == 0) Debug.LogWarning("FTF-CHECK WARN small life: no cloth on " + kit);
        }

        /// <summary>The mesh of the prefab, not the copy an earlier run of this step has put on the instance.</summary>
        static Mesh SourceMesh(MeshFilter mf)
        {
            var src = PrefabUtility.GetCorrespondingObjectFromSource(mf);
            return src != null && src.sharedMesh != null ? src.sharedMesh : mf.sharedMesh;
        }

        static Mesh KitClothMesh(string id, Mesh src, int[] slots, Matrix4x4 toRoot, ClothKind kind, int split)
        {
            var m = new Mesh(); IwEditorUtil.CopyMesh(src, m); m.name = id; for (int i = 0; i < split; i++) Split(m, slots);
            var v = m.vertices; var nrm = m.normals; var p = v.Select(q => toRoot.MultiplyPoint3x4(q)).ToArray(); var nr = nrm.Select(q => toRoot.MultiplyVector(q).normalized).ToArray();
            var tan = m.tangents; if (tan.Length != v.Length) tan = new Vector4[v.Length]; var data = new Vector4[v.Length]; var back = toRoot.inverse;
            var ropes = new List<Vector3>();
            if (kind == ClothKind.Tarp) for (int s = 0; s < m.subMeshCount; s++) if (!slots.Contains(s)) foreach (int i in m.GetIndices(s)) ropes.Add(p[i]);     // rope, weights: they hold it down
            foreach (var part in ClothParts(p, slots.SelectMany(s => m.GetIndices(s)).ToArray()))
            {
                Vector3 n; Bounds b = PartBox(p, part, nr, out n); Vector3 across = Vector3.Cross(n, Vector3.up); float ph = 6.28f * Mathf.Abs(Mathf.Sin(b.center.x * 7.3f + b.center.z * 3.1f));
                float a0 = part.Min(i => Vector3.Dot(p[i], across)), a1 = part.Max(i => Vector3.Dot(p[i], across)); float side = Mathf.Abs(a0) < Mathf.Abs(a1) ? 1f : -1f, pole = side > 0f ? a0 : a1;
                foreach (int i in part)
                {
                    float al = Vector3.Dot(p[i], across), down = b.max.y - p[i].y; Vector3 dir = n; float w = side;
                    switch (kind)
                    {
                        case ClothKind.Hang: data[i] = new Vector4(Mathf.Max(0f, down - 0.03f), al, 1f, ph); break;
                        case ClothKind.Flag: data[i] = new Vector4((al - pole) * side, down, 2f, ph); break;
                        default:
                            float hold = ropes.Count > 0 ? ropes.Min(q => Vector2.Distance(new Vector2(q.x, q.z), new Vector2(p[i].x, p[i].z))) : 1f;
                            dir = (nr[i] + Vector3.up * 0.35f).normalized;
                            data[i] = new Vector4(Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.02f, 0.26f, hold)) * Mathf.InverseLerp(0.0f, 0.16f, p[i].y), al, 4f, ph + p[i].x * 1.3f); w = 1f; break;
                    }
                    var l = back.MultiplyVector(dir).normalized; tan[i] = new Vector4(l.x, l.y, l.z, w);
                }
            }
            m.tangents = tan; m.SetUVs(3, data.ToList());
            var bb = m.bounds; bb.Expand(kind == ClothKind.Tarp ? 0.1f : 0.3f); m.bounds = bb;
            return SaveLifeMesh(m);
        }

        /// <summary>Every triangle of the given slots becomes four.</summary>
        static void Split(Mesh m, int[] slots)
        {
            var v = m.vertices.ToList(); var n = m.normals.ToList(); var uv = m.uv.ToList(); var subs = Enumerable.Range(0, m.subMeshCount).Select(s => m.GetIndices(s)).ToArray(); var mid = new Dictionary<long, int>();
            Func<int, int, int> half = (a, b) => { long k = Mathf.Min(a, b) * 1000000L + Mathf.Max(a, b); int i; if (mid.TryGetValue(k, out i)) return i; mid[k] = i = v.Count; v.Add((v[a] + v[b]) * 0.5f); n.Add((n[a] + n[b]).normalized); uv.Add((uv[a] + uv[b]) * 0.5f); return i; };
            foreach (int s in slots)
            {
                var o = new List<int>(); var t = subs[s];
                for (int i = 0; i + 2 < t.Length; i += 3) { int a = t[i], b = t[i + 1], c = t[i + 2], ab = half(a, b), bc = half(b, c), ca = half(c, a); o.AddRange(new[] { a, ab, ca, ab, b, bc, ca, bc, c, ab, bc, ca }); }
                subs[s] = o.ToArray();
            }
            m.Clear(); m.SetVertices(v); m.SetNormals(n); m.SetUVs(0, uv); m.subMeshCount = subs.Length; for (int s = 0; s < subs.Length; s++) m.SetTriangles(subs[s], s); m.RecalculateBounds();
        }

        /// <summary>One asset file per kit mesh, shared by the three scenes; the GUID stays.</summary>
        static Mesh SaveLifeMesh(Mesh m)
        {
            string path = SmallLifeGenDir + "/" + m.name + ".asset"; var o = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (o == null) { AssetDatabase.CreateAsset(m, path); return m; }
            IwEditorUtil.CopyMesh(m, o); o.bounds = m.bounds; EditorUtility.SetDirty(o); UnityEngine.Object.DestroyImmediate(m); return o;
        }

        /// <summary>Corners of the connected pieces of a set of triangles (corners at the same millimetre are one).</summary>
        static List<int[]> ClothParts(Vector3[] p, int[] ix)
        {
            var root = new Dictionary<Vector3Int, Vector3Int>(); Func<Vector3, Vector3Int> key = q => Vector3Int.RoundToInt(q * 500f);
            Func<Vector3Int, Vector3Int> find = k => { while (root[k] != k) { root[k] = root[root[k]]; k = root[k]; } return k; };
            foreach (int i in ix) { var k = key(p[i]); if (!root.ContainsKey(k)) root[k] = k; }
            for (int i = 0; i + 2 < ix.Length; i += 3) { var a = find(key(p[ix[i]])); root[find(key(p[ix[i + 1]]))] = a; root[find(key(p[ix[i + 2]]))] = find(a); }
            return ix.Distinct().GroupBy(i => find(key(p[i]))).Select(g => g.ToArray()).ToList();
        }

        /// <summary>The rectangles of a wall of sheets (they share their corners): the two triangles of a rectangle have the same box.</summary>
        static List<int[]> Rectangles(Vector3[] p, int[] ix)
        {
            var d = new Dictionary<Vector3Int, List<int>>();
            for (int i = 0; i + 2 < ix.Length; i += 3)
            {
                var b = new Bounds(p[ix[i]], Vector3.zero); b.Encapsulate(p[ix[i + 1]]); b.Encapsulate(p[ix[i + 2]]); var k = Vector3Int.RoundToInt(b.center * 200f + b.size * 7f);
                List<int> l; if (!d.TryGetValue(k, out l)) d[k] = l = new List<int>(); l.Add(ix[i]); l.Add(ix[i + 1]); l.Add(ix[i + 2]);
            }
            return d.Values.Select(l => l.Distinct().ToArray()).ToList();
        }

        static Vector3 PartCentre(Vector3[] p, int[] part) { var b = new Bounds(p[part[0]], Vector3.zero); foreach (int i in part) b.Encapsulate(p[i]); return b.center; }

        /// <summary>Box of a piece, and the level direction its cloth faces most.</summary>
        static Bounds PartBox(Vector3[] p, int[] part, Vector3[] nr, out Vector3 n)
        {
            var b = new Bounds(p[part[0]], Vector3.zero); float xx = 0f, xz = 0f, zz = 0f;
            foreach (int i in part) { b.Encapsulate(p[i]); xx += nr[i].x * nr[i].x; xz += nr[i].x * nr[i].z; zz += nr[i].z * nr[i].z; }
            float a = 0.5f * Mathf.Atan2(2f * xz, xx - zz); n = new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a)); return b;
        }

        // ------------------------------------------------------------------ cloth inside lightmapped chunks

        static void ChunkCloth(Life f)
        {
            var pts = f.L.WalkRoutes().SelectMany(r => IwLayout.Sample(r.Value, 3f)).Select(s => s.Key).ToList();
            foreach (var r in f.L.roads.Where(q => q.kind == "route122" || q.kind == "pref2")) pts.AddRange(IwLayout.Sample(r.polyline, 4f).Select(s => s.Key));
            foreach (var rule in J.A(f.data, "chunk_cloth").Select(o => J.O(o)))
            {
                string prefix = J.S(rule, "slots"); float reach = J.F(rule, "reach", 30f), cell = J.F(rule, "cell", 40f), end = J.F(rule, "end", 60f); bool sheet = J.S(rule, "kind") == "Sheet";
                var cells = new SortedDictionary<string, LifeMesh>(StringComparer.Ordinal); int pieces = 0; Material look = null; var kept = new List<Vector3>();
                foreach (var r in f.world.Find("Chunks").GetComponentsInChildren<MeshRenderer>(true))
                {
                    if (IsFarPart(r.name) || !r.enabled) continue;
                    var ms = r.sharedMaterials; bool changed = false; Iwatsuki_MeshTris d = null;
                    for (int s = 0; s < ms.Length; s++)
                    {
                        string mn = ms[s] == null ? "" : ms[s].name; bool again = mn.EndsWith(HiddenSuffix, StringComparison.Ordinal); if (again) mn = mn.Substring(0, mn.Length - HiddenSuffix.Length);
                        if (!mn.StartsWith(prefix, StringComparison.Ordinal)) continue;
                        var own = RegistryMaterial(IwMaterialBuilder.CleanName(mn)); if (own == null) continue;
                        bool dayOnly = !sheet && mn.StartsWith("IW_Bldg_ClothDay", StringComparison.Ordinal);   // washing that is taken in before the evening (asset quality F8): its slot is hidden in every scene (one set of shadow casters), the moving copy hangs by day only
                        if (dayOnly && !f.ts.day) { ms[s] = HiddenTwin(own); changed = true; look = look ?? own; continue; }
                        d = d ?? new Iwatsuki_MeshTris(r.GetComponent<MeshFilter>().sharedMesh, r.transform.localToWorldMatrix);
                        var ix = d.Sub(s); var parts = sheet ? Rectangles(d.pos, ix) : ClothParts(d.pos, ix); var near = parts.Where(q => { var m = d.pos[q[0]]; var e = new Vector2(m.x, m.z); return pts.Any(o => (o - e).sqrMagnitude < reach * reach); }).ToList();
                        if (near.Count == 0 && !dayOnly) continue;
                        if (near.Count < parts.Count) near = parts;                                    // a slot moves as a whole or not at all
                        look = look ?? own;
                        foreach (var part in near)
                        {
                            var c0 = d.pos[part[0]]; string key = sheet ? Mathf.FloorToInt(c0.x / cell).ToString("+00;-00") + "_" + Mathf.FloorToInt(c0.z / cell).ToString("+00;-00") : r.name.EndsWith("_detail", StringComparison.Ordinal) ? r.name.Substring(0, r.name.Length - 7) : r.name;     // laundry: a renderer per house, it takes its light from one point
                            LifeMesh lm; if (!cells.TryGetValue(key, out lm)) cells[key] = lm = new LifeMesh();
                            if (sheet) { if (kept.Any(q => (q - PartCentre(d.pos, part)).sqrMagnitude < 0.0025f)) continue; if (!SheetPiece(lm, d, part, ix, r.bounds.center, Seeded(r.name + pieces))) continue; kept.Add(PartCentre(d.pos, part)); }   // front and back were two faces 1 cm apart; the moving sheet shows both sides
                            else HangPiece(lm, d, part, ix, own.color);
                            pieces++;
                        }
                        ms[s] = HiddenTwin(own); changed = true;
                    }
                    if (changed) { r.sharedMaterials = ms; Record(r); }
                }
                if (look == null) { Warn(f.res, "small life: no chunk cloth " + prefix); continue; }
                var mat = LifeMat(prefix.Replace("IW_", ""), ClothShader, m =>
                {
                    m.CopyPropertiesFromMaterial(look); m.shader = Shader.Find(ClothShader); m.SetFloat("_Cull", 0f); m.SetFloat("_Swing", J.F(rule, "swing", 1f)); m.SetFloat("_Trans", J.F(rule, "through", 0.55f));
                    if (sheet) { m.EnableKeyword("_ALPHATEST_ON"); m.SetOverrideTag("RenderType", "TransparentCutout"); m.renderQueue = (int)RenderQueue.AlphaTest; } else m.color = Color.white;
                });
                foreach (var kv in cells)
                {
                    if (kv.Value.v.Count == 0) continue;
                    var box = new Bounds(kv.Value.v[0], Vector3.zero); foreach (var q in kv.Value.v) box.Encapsulate(q); box.Expand(0.5f);
                    var r = LifeObject(f, f.cloth, prefix.Replace("IW_Bldg_", "") + "_" + kv.Key, Vector3.zero, kv.Value.Make(box), mat, end, true);
                    r.shadowCastingMode = ShadowCastingMode.On; r.receiveShadows = true;               // as the slot it stands for
                    if (sheet) OwnLightmap(r, kv.Value.v.Count / (SheetFields + 1) / (SheetFields + 1), J.F(rule, "texels", 6f));
                }
                f.Count(sheet ? "scaffold sheets" : "laundry pieces", pieces);
            }
        }

        /// <summary>Scaffold sheets are large and lamps stand beside them: they keep a lightmap, in a layout of their own (one square per sheet), from the next bake
        /// on. Until then they are lit by probes. Not in the static batch.</summary>
        static void OwnLightmap(MeshRenderer r, int sheets, float texels)
        {
            var m = r.GetComponent<MeshFilter>().sharedMesh; int cols = Mathf.CeilToInt(Mathf.Sqrt(sheets)), n = (SheetFields + 1) * (SheetFields + 1); var uv = new Vector2[m.vertexCount];
            for (int i = 0; i < uv.Length; i++)
            {
                int s = i / n, k = i % n; var q = new Vector2(k % (SheetFields + 1), k / (SheetFields + 1)) / SheetFields;
                uv[i] = (new Vector2(s % cols, s / cols) + Vector2.one * 0.06f + q * 0.88f) / cols;
            }
            m.uv2 = uv; EditorUtility.SetDirty(m);
            GameObjectUtility.SetStaticEditorFlags(r.gameObject, StaticEditorFlags.ContributeGI); r.receiveGI = ReceiveGI.Lightmaps;
            var so = new SerializedObject(r); so.FindProperty("m_ScaleInLightmap").floatValue = texels / IwWorldConfig.LightmapResolution; so.ApplyModifiedPropertiesWithoutUndo();
        }

        /// <summary>Nothing at run time and nothing in the light bake: the place of the old surface in its mesh.</summary>
        static Material HiddenTwin(Material own)
        {
            string path = SmallLifeGenDir + "/" + own.name + HiddenSuffix + ".mat"; var sh = Shader.Find(HiddenShader); var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null) { m = new Material(sh); AssetDatabase.CreateAsset(m, path); }
            m.shader = sh; m.shaderKeywords = new string[0]; m.color = Color.clear; m.SetFloat("_Cutoff", 0.5f); m.SetOverrideTag("RenderType", ""); m.renderQueue = -1; EditorUtility.SetDirty(m); return m;
        }

        const int SheetFields = 5;

        /// <summary>A flat rectangle of a scaffold becomes a sheet of 6 x 6 fields, tied at its edges; one in four has lost the ties of a lower corner.</summary>
        static bool SheetPiece(LifeMesh o, Iwatsuki_MeshTris d, int[] part, int[] ix, Vector3 inside, System.Random rng)
        {
            var p = part.Select(i => d.pos[i]).Distinct().ToList(); var set = new HashSet<int>(part); Vector3 n = Vector3.zero;
            for (int i = 0; i + 2 < ix.Length && n == Vector3.zero; i += 3) if (set.Contains(ix[i]) && set.Contains(ix[i + 1]) && set.Contains(ix[i + 2])) n += Vector3.Cross(d.pos[ix[i + 1]] - d.pos[ix[i]], d.pos[ix[i + 2]] - d.pos[ix[i]]);
            n.y = 0f; if (n.sqrMagnitude < 1e-4f || p.Count < 4) return false; n.Normalize(); if (Vector3.Dot(n, p[0] - inside) < 0f) n = -n;      // the lightmap lies on the side of the street: that is where the lamps are
            var right = Vector3.Cross(Vector3.up, n); float x0 = p.Min(q => Vector3.Dot(q, right)), x1 = p.Max(q => Vector3.Dot(q, right)), y0 = p.Min(q => q.y), y1 = p.Max(q => q.y), z = p.Average(q => Vector3.Dot(q, n));
            var uv = part.Select(i => new KeyValuePair<Vector3, Vector2>(d.pos[i], d.uv[i])).ToList(); Func<float, float, Vector2> uvAt = (x, y) => uv.OrderBy(q => Mathf.Abs(Vector3.Dot(q.Key, right) - x) + Mathf.Abs(q.Key.y - y)).First().Value;
            Vector2 a = uvAt(x0, y0), b = uvAt(x1, y0), c = uvAt(x0, y1);
            const int N = SheetFields; int k = o.v.Count; float ph = R(rng, 0f, 6.28f), loose = rng.NextDouble() < 0.25 ? 1f : 0f, corner = rng.NextDouble() < 0.5 ? 0f : 1f;
            for (int j = 0; j <= N; j++) for (int i = 0; i <= N; i++)
            {
                float u = (float)i / N, w = (float)j / N; float hold = Mathf.Pow(Mathf.Sin(Mathf.PI * u) * Mathf.Sin(Mathf.PI * w), 0.7f);
                float free = loose * 2.2f * Mathf.Exp(-((u - corner) * (u - corner) + w * w) / 0.10f);
                o.v.Add(right * Mathf.Lerp(x0, x1, u) + n * (z + 0.004f) + Vector3.up * Mathf.Lerp(y0, y1, w)); o.n.Add(n); o.tan.Add(new Vector4(n.x, n.y, n.z, 1f)); o.a.Add(a + (b - a) * u + (c - a) * w); o.col.Add(Color.white);
                o.d.Add(new Vector4(Mathf.Max(hold, free), u * (x1 - x0), 3f, ph));
                if (i < N && j < N) { int q = k + j * (N + 1) + i; o.Tri(q, q + N + 2, q + N + 1); o.Tri(q, q + 1, q + N + 2); }
            }
            return true;
        }

        /// <summary>A towel or shirt of a balcony: the triangles as they are, hanging from their upper edge.</summary>
        static void HangPiece(LifeMesh o, Iwatsuki_MeshTris d, int[] part, int[] ix, Color colour)
        {
            var set = new HashSet<int>(part); var box = new Bounds(d.pos[part[0]], Vector3.zero); float xx = 0f, xz = 0f, zz = 0f;
            var tri = new List<int>(); for (int i = 0; i + 2 < ix.Length; i += 3) if (set.Contains(ix[i])) { tri.Add(ix[i]); tri.Add(ix[i + 1]); tri.Add(ix[i + 2]); }
            foreach (int i in part) box.Encapsulate(d.pos[i]);
            for (int i = 0; i < tri.Count; i += 3) { var c = Vector3.Cross(d.pos[tri[i + 1]] - d.pos[tri[i]], d.pos[tri[i + 2]] - d.pos[tri[i]]); float w = Mathf.Max(c.magnitude, 1e-6f); xx += c.x * c.x / w; xz += c.x * c.z / w; zz += c.z * c.z / w; }
            float ang = 0.5f * Mathf.Atan2(2f * xz, xx - zz); var n = new Vector3(Mathf.Cos(ang), 0f, Mathf.Sin(ang)); var across = Vector3.Cross(n, Vector3.up);
            for (int i = 0; i < tri.Count; i += 3)
            {
                var c = Vector3.Cross(d.pos[tri[i + 1]] - d.pos[tri[i]], d.pos[tri[i + 2]] - d.pos[tri[i]]).normalized; int k = o.v.Count;
                for (int j = 0; j < 3; j++)
                {
                    var q = d.pos[tri[i + j]]; o.v.Add(q); o.n.Add(c); o.tan.Add(new Vector4(n.x, n.y, n.z, 1f)); o.a.Add(d.uv.Length > 0 ? (Vector4)d.uv[tri[i + j]] : Vector4.zero); o.col.Add(colour);
                    o.d.Add(new Vector4(Mathf.Max(0f, box.max.y - q.y), Vector3.Dot(q, across), 1f, 0f));
                }
                o.Tri(k, k + 1, k + 2);
            }
        }

        // ------------------------------------------------------------------ curtains over shop doors (暖簾)

        static void Curtains(Life f)
        {
            foreach (var d in f.List("curtains"))
            {
                string id = J.S(d, "id"); var at = J.V3(J.Get(d, "pos")).Value; float w = J.F(d, "width", 1.6f), drop = J.F(d, "drop", 0.6f); int panels = J.I(d, "panels", 4); var n = Facing(J.F(d, "facing")); var right = Vector3.Cross(Vector3.up, n); var across = Vector3.Cross(n, Vector3.up);
                var o = new LifeMesh(); const int U = 5, V = 7; float gap = 0.008f, pw = w / panels; var rng = Seeded(id);
                for (int p = 0; p < panels; p++)
                {
                    float ph = R(rng, 0f, 0.9f), curl = R(rng, -0.014f, 0.014f); int k = o.v.Count;
                    for (int j = 0; j <= V; j++) for (int i = 0; i <= U; i++)
                    {
                        float u = (float)i / U, h = drop * j / V, x = -w * 0.5f + pw * p + gap * 0.5f + (pw - gap) * u, fold = Mathf.Sin(u * 7.2f + p * 1.9f) * 0.012f * (0.3f + 0.7f * j / V) + curl * (u - 0.5f) * 2f * j / V;
                        // seen from the street (against n) the picture runs left to right: x along `right` of the wall is to the left of the viewer
                        o.v.Add(right * -x + n * (0.02f + fold) + Vector3.down * h); o.n.Add((n - right * -(Mathf.Cos(u * 7.2f + p * 1.9f) * 0.25f)).normalized); o.tan.Add(new Vector4(n.x, n.y, n.z, 1f));
                        o.a.Add(new Vector2((x + w * 0.5f) / w, 1f - (float)j / V)); o.d.Add(new Vector4(h, Vector3.Dot(right * -x, across), 1f, ph)); o.col.Add(Color.white);
                        if (i < U && j < V) { int q = k + j * (U + 1) + i; o.Tri(q, q + 1, q + U + 2); o.Tri(q, q + U + 2, q + U + 1); }
                    }
                }
                string tex = J.S(d, "picture");
                var mat = LifeMat("Curtain_" + tex, ClothShader, m => { m.mainTexture = LifeTex(f, "Noren_" + tex); m.SetFloat("_Cull", 0f); m.SetFloat("_Trans", 0.5f); m.SetFloat("_Swing", 0.9f); });
                var r = LifeObject(f, f.cloth, id, at, o.Make(new Bounds(new Vector3(0f, -drop * 0.5f, 0f), new Vector3(w + 0.6f, drop + 0.4f, w + 0.6f))), mat, 90f, true); r.receiveShadows = true;
                var rod = new LifeMesh(); Tube6(rod, right * (w * 0.5f + 0.07f) + n * 0.02f, right * -(w * 0.5f + 0.07f) + n * 0.02f, 0.014f);
                foreach (int s in new[] { -1, 1 }) Tube6(rod, right * (s * (w * 0.5f + 0.03f)) + n * 0.02f, right * (s * (w * 0.5f + 0.03f)) - n * J.F(d, "arm", 0.08f), 0.008f);
                var rm = RegistryMaterial(J.S(d, "rod", "IW_Bldg_SteelDark")); if (rm == null) { Warn(f.res, "small life: rod material missing"); rm = mat; }
                LifeObject(f, f.cloth, id + "_rod", at, rod.Make(new Bounds(Vector3.zero, new Vector3(w + 0.4f, 0.3f, w + 0.4f))), rm, 45f, true);
                f.Count("shop curtains");
            }
        }

        /// <summary>A six-sided stick from a to b (picture coordinates 0).</summary>
        static void Tube6(LifeMesh o, Vector3 a, Vector3 b, float r)
        {
            var z = (b - a).normalized; var x = Vector3.Cross(z, Mathf.Abs(z.y) < 0.9f ? Vector3.up : Vector3.right).normalized; var y = Vector3.Cross(z, x); int k = o.v.Count;
            for (int i = 0; i <= 6; i++) { var n = x * Mathf.Cos(i * Mathf.PI / 3f) + y * Mathf.Sin(i * Mathf.PI / 3f); foreach (var e in new[] { a, b }) { o.v.Add(e + n * r); o.n.Add(n); o.a.Add(Vector4.zero); } }
            for (int i = 0; i < 6; i++) { int q = k + i * 2; o.Tri(q, q + 2, q + 3); o.Tri(q, q + 3, q + 1); }
        }

        // ------------------------------------------------------------------ insects

        sealed class Panel { public Vector3 centre, normal, right; public float w, h; }

        /// <summary>The largest flat face of a material below a prop, or the piece of a chunk material nearest to a place.</summary>
        static Panel PanelOf(IEnumerable<MeshRenderer> rs, string material, Vector3? near, float within = 3f)
        {
            Panel best = null; float score = float.MaxValue;
            foreach (var r in rs)
            {
                if (r.name.EndsWith("_LOD1", StringComparison.Ordinal) || IsFarPart(r.name) || near.HasValue && r.bounds.SqrDistance(near.Value) > within * within) continue;
                var ms = r.sharedMaterials; Iwatsuki_MeshTris d = null;
                for (int s = 0; s < ms.Length; s++)
                {
                    if (ms[s] == null || !ms[s].name.StartsWith(material, StringComparison.Ordinal)) continue;
                    d = d ?? new Iwatsuki_MeshTris(r.GetComponent<MeshFilter>().sharedMesh, r.transform.localToWorldMatrix); var ix = d.Sub(s);
                    foreach (var part in ClothParts(d.pos, ix))
                    {
                        var set = new HashSet<int>(part); Vector3 n = Vector3.zero; for (int i = 0; i + 2 < ix.Length; i += 3) if (set.Contains(ix[i])) n += Vector3.Cross(d.pos[ix[i + 1]] - d.pos[ix[i]], d.pos[ix[i + 2]] - d.pos[ix[i]]);
                        float area = n.magnitude; n.y = 0f; if (area < 0.02f || n.sqrMagnitude < 1e-6f) continue; n.Normalize(); var right = Vector3.Cross(n, Vector3.up);       // to the right for who looks at the face
                        float x0 = part.Min(i => Vector3.Dot(d.pos[i], right)), x1 = part.Max(i => Vector3.Dot(d.pos[i], right)), y0 = part.Min(i => d.pos[i].y), y1 = part.Max(i => d.pos[i].y), z = part.Max(i => Vector3.Dot(d.pos[i], n));
                        var c = right * ((x0 + x1) * 0.5f) + n * z + Vector3.up * ((y0 + y1) * 0.5f); float q = near.HasValue ? (c - near.Value).magnitude : -area; if (near.HasValue && q > within) continue;
                        if (q < score) { score = q; best = new Panel { centre = c, normal = n, right = right, w = x1 - x0, h = y1 - y0 }; }
                    }
                }
            }
            return best;
        }

        /// <summary>The lit front of a machine: the shelves behind its pane (parts of `material` above 0.75 m, not the button strips), as one upright rectangle at the foremost point.</summary>
        static Panel FrontOf(Transform t, string material, Vector3 front)
        {
            var pts = new List<Vector3>(); Vector3 n = Vector3.zero;
            foreach (var r in t.GetComponentsInChildren<MeshRenderer>(true))
            {
                if (r.name.EndsWith("_LOD1", StringComparison.Ordinal)) continue; var ms = r.sharedMaterials;
                for (int s = 0; s < ms.Length; s++)
                {
                    if (ms[s] == null || !ms[s].name.StartsWith(material, StringComparison.Ordinal)) continue;
                    var d = new Iwatsuki_MeshTris(r.GetComponent<MeshFilter>().sharedMesh, r.transform.localToWorldMatrix); var ix = d.Sub(s);
                    for (int i = 0; i + 2 < ix.Length; i += 3)
                    {
                        Vector3 a = d.pos[ix[i]], b = d.pos[ix[i + 1]], c = d.pos[ix[i + 2]]; if (Mathf.Min(a.y, Mathf.Min(b.y, c.y)) - t.position.y < 0.75f) continue;
                        var q = Vector3.Cross(b - a, c - a); if (Vector3.Dot(q, front) < 0.5f * q.magnitude) continue;
                        n += q; pts.Add(a); pts.Add(b); pts.Add(c);
                    }
                }
            }
            n.y = 0f; if (pts.Count == 0 || n.sqrMagnitude < 1e-6f) return null; n.Normalize(); var right = Vector3.Cross(n, Vector3.up);
            float x0 = pts.Min(q => Vector3.Dot(q, right)), x1 = pts.Max(q => Vector3.Dot(q, right)), y0 = pts.Min(q => q.y), y1 = pts.Max(q => q.y), z = pts.Max(q => Vector3.Dot(q, n));
            return new Panel { centre = right * ((x0 + x1) * 0.5f) + n * z + Vector3.up * ((y0 + y1) * 0.5f), normal = n, right = right, w = x1 - x0, h = y1 - y0 };
        }

        static Panel PropPanel(Life f, string id, string material)
        {
            var t = f.world.Find("Kit/" + id); var lp = f.L.props.FirstOrDefault(q => q.id == id); var p = t != null && lp != null ? FrontOf(t, material, Facing(lp.facing)) : null;
            if (p == null) Warn(f.res, "small life: no panel " + material + " on " + id);
            return p;
        }

        static readonly Dictionary<string, MeshRenderer> swarms = new Dictionary<string, MeshRenderer>();

        static void Insects(Life f)
        {
            swarms.Clear();
            var tex = LifeTex(f, "Creatures");
            foreach (var d in f.List("insects"))
            {
                string id = J.S(d, "at"), tint = J.S(d, "light", "cool"); Vector3 mid; float up = J.F(d, "lamp_above", 0.3f); var range = J.V3(J.Get(d, "range")) ?? new Vector3(0.75f, 0.5f, 0.75f);
                var lamp = f.L.lamps.FirstOrDefault(l => l.id == id);
                if (lamp != null) { mid = lamp.pos + Vector3.down * up; if (J.S(d, "light") == null) tint = lamp.color; }
                else if (J.V3(J.Get(d, "pos")) != null) mid = J.V3(J.Get(d, "pos")).Value;
                else { var p = PropPanel(f, id, J.S(d, "material", "IW_Vend_Front_")); if (p == null) continue; mid = p.centre + p.normal * J.F(d, "out", 0.35f) + p.right * J.F(d, "aside") + Vector3.up * J.F(d, "higher"); up = 0f; }
                var rng = Seeded("insects " + id); var o = new LifeMesh(); float reach = J.F(d, "reach", 0.9f);
                int midges = J.I(d, "midges", 16), moths = J.I(d, "moths", 2);
                for (int i = 0; i < midges + moths; i++)
                {
                    bool moth = i >= midges;
                    o.Quad(Vector3.zero, new Vector2(up, reach), new Vector4((float)rng.NextDouble(), moth ? R(rng, 0.017f, 0.030f) : R(rng, 0.0030f, 0.0055f), moth ? 1f : 0f, moth ? R(rng, 0.8f, 1.25f) : R(rng, 0.7f, 1.4f)),
                           new Vector4(range.x, range.y, range.z, 0f) * (moth ? 1.15f : 1f));
                }
                var mat = LifeMat("Insects_" + tint + (f.ts.night ? "_Night" : ""), "Iwatsuki/Insects", m => { m.mainTexture = tex; m.SetColor("_LampColor", LampTint(tint)); m.SetFloat("_Bright", f.ts.night ? 1.2f : 1.8f); });
                swarms[id] = LifeObject(f, f.live, "Insects_" + id, mid, o.Make(new Bounds(Vector3.zero, range * 2.9f)), mat, 45f, true); f.Count("insect swarms");
            }
        }

        // ------------------------------------------------------------------ what sits on lit panes

        static readonly Dictionary<string, Rect> Cells = new Dictionary<string, Rect>
        {   // of SmallLife_Creatures (small_life.py), and which way the drawing looks: moths head up, gecko head right
            { "moth_brown", new Rect(0f, 0.5f, 0.25f, 0.5f) }, { "moth_pale", new Rect(0.25f, 0.5f, 0.25f, 0.5f) }, { "moth_dark", new Rect(0.5f, 0.5f, 0.25f, 0.5f) }, { "gecko", new Rect(0f, 0f, 0.5f, 0.5f) }, { "lacewing", new Rect(0.5f, 0f, 0.25f, 0.5f) },
        };

        static void Sitters(Life f)
        {
            var mat = LifeMat("Sitters", "Iwatsuki/Sitter", m => { m.mainTexture = LifeTex(f, "Creatures"); });
            foreach (var d in f.List("sitters"))
            {
                string at = J.S(d, "at"), material = J.S(d, "material", "IW_Vend_Front_"); var near = J.V3(J.Get(d, "pos"));
                var p = near.HasValue ? PanelOf(f.world.GetComponentsInChildren<MeshRenderer>(), material, near) : PropPanel(f, at, material);
                if (p == null) { if (near.HasValue) Warn(f.res, "small life: no pane " + material + " near " + V(near.Value)); continue; }
                var o = new LifeMesh(); var rng = Seeded("sitter " + (at ?? V(near.Value)));
                foreach (var it in J.A(d, "who").Select(x => J.O(x)))
                {
                    string kind = J.S(it, "kind"); var cell = Cells[kind]; bool gecko = kind == "gecko"; float len = J.F(it, "size", gecko ? 0.115f : 0.045f), seed = (float)rng.NextDouble();
                    var c = p.right * (J.F(it, "x") * p.w * 0.5f) + Vector3.up * (J.F(it, "y") * p.h * 0.5f) + p.normal * J.F(d, "out", 0.012f);
                    int nx = gecko ? 9 : 1; float halfY = gecko ? len * 0.25f : len * 0.5f; int k = o.v.Count;
                    var par = gecko ? new Vector4(seed, 1f, J.F(it, "rx", 0.18f), J.F(it, "ry", 0.12f)) : new Vector4(seed, 0f, (90f + J.F(it, "turn")) * Mathf.Deg2Rad, 0f);
                    for (int i = 0; i <= nx; i++) foreach (int s in new[] { -1, 1 })
                    {
                        float u = (float)i / nx; var uv = gecko ? new Vector2(cell.x + cell.width * u, cell.y + cell.height * (s * 0.5f + 0.5f)) : new Vector2(cell.x + cell.width * (0.5f - s * 0.5f), cell.y + cell.height * u);
                        o.Add(c, new Vector2((u - 0.5f) * len, s * halfY), uv, par); o.n.Add(p.normal); o.tan.Add(new Vector4(p.right.x, p.right.y, p.right.z, 1f));
                        if (i < nx && s < 0) { int q = k + i * 2; o.Tri(q, q + 1, q + 3); o.Tri(q, q + 3, q + 2); }
                    }
                    f.Count(gecko ? "geckos" : "moths at rest");
                }
                LifeObject(f, f.live, "Sitters_" + (at ?? V(near.Value)), p.centre, o.Make(new Bounds(Vector3.zero, Vector3.one * (Mathf.Max(p.w, p.h) + 0.3f))), mat, 22f, true);
            }
        }

        // ------------------------------------------------------------------ bats and crows

        /// <summary>Half shapes, span 0..1 and length -1..1 (head +1): a bat's wing with its fingers, a crow's wing; the other half is mirrored.</summary>
        static readonly Vector2[] BatHalf = { new Vector2(0f, 0.34f), new Vector2(0.09f, 0.30f), new Vector2(0.40f, 0.42f), new Vector2(0.72f, 0.26f), new Vector2(1f, -0.12f), new Vector2(0.70f, -0.08f), new Vector2(0.52f, -0.30f), new Vector2(0.32f, -0.14f), new Vector2(0.12f, -0.30f), new Vector2(0f, -0.26f) };
        static readonly Vector2[] CrowHalf = { new Vector2(0f, 0.56f), new Vector2(0.05f, 0.40f), new Vector2(0.10f, 0.20f), new Vector2(0.45f, 0.26f), new Vector2(0.80f, 0.12f), new Vector2(1f, -0.10f), new Vector2(0.78f, -0.12f), new Vector2(0.45f, -0.14f), new Vector2(0.10f, -0.14f), new Vector2(0.09f, -0.50f), new Vector2(0f, -0.52f) };

        static void Bird(LifeMesh o, Vector2[] half, Vector4 seed, Vector4 way)
        {
            foreach (int s in new[] { -1, 1 })
            {
                int k = o.v.Count; o.Add(Vector3.zero, new Vector2(0f, 0f), seed, way); foreach (var q in half) o.Add(Vector3.zero, new Vector2(q.x * s, q.y), seed, way);
                for (int i = 1; i < half.Length; i++) if (s > 0) o.Tri(k, k + i, k + i + 1); else o.Tri(k, k + i + 1, k + i);
            }
        }

        static void Birds(Life f)
        {
            foreach (var d in f.List("bats"))
            {
                string id = J.S(d, "id"); var c = J.V3(J.Get(d, "pos")).Value; var r = J.V3(J.Get(d, "range")).Value; var rng = Seeded(id); var o = new LifeMesh(); int n = J.I(d, "count", 3);
                for (int i = 0; i < n; i++) Bird(o, BatHalf, new Vector4((float)rng.NextDouble(), 0f, R(rng, 0.105f, 0.125f), R(rng, 5.5f, 7.5f) / Mathf.Max(r.x, r.z)), r);
                var mat = LifeMat("Bats", "Iwatsuki/Birds"); LifeObject(f, f.live, "Bats_" + id, c, o.Make(new Bounds(Vector3.zero, r * 2.2f)), mat, 70f); f.Count("bats", n);
            }
            foreach (var d in f.List("crows"))
            {
                string id = J.S(d, "id"); var a = J.V3(J.Get(d, "from")).Value; var b = J.V3(J.Get(d, "to")).Value; var rng = Seeded(id); var o = new LifeMesh(); int n = J.I(d, "count", 7);
                for (int i = 0; i < n; i++) Bird(o, CrowHalf, new Vector4((float)rng.NextDouble(), 1f, R(rng, 0.46f, 0.54f), 1f), new Vector4(b.x - a.x, b.y - a.y, b.z - a.z, J.F(d, "every", 240f)));
                var box = new Bounds(Vector3.zero, Vector3.one * 40f); box.Encapsulate(new Bounds(b - a, Vector3.one * 40f));
                LifeObject(f, f.live, "Crows_" + id, a, o.Make(box), LifeMat("Crows", "Iwatsuki/Birds"), 0f); f.Count("crows", n);
            }
        }

        // ------------------------------------------------------------------ dripping hoses

        static void Drips(Life f)
        {
            foreach (var d in f.List("drips"))
            {
                string id = J.S(d, "id"); var hose = J.V3(J.Get(d, "pos")).Value; f.ground = f.ground ?? new GroundTris(f.world); float area; var hit = new Vector3(hose.x, J.F(d, "ground"), hose.z);
                var under = f.ground.Cut(hit, Vector3.right, Vector3.forward, 0.05f, 0.05f, 0.4f, out area); if (under.Count == 0) { Warn(f.res, "small life: no ground under the hose " + id); continue; }
                hit.y = under.SelectMany(q => q).Max(q => q.y);
                float every = J.F(d, "every", 2.6f), H = Mathf.Max(0.05f, hose.y - hit.y), fall = Mathf.Sqrt(2f * H / 9.8f), radius = J.F(d, "radius", 0.22f), len = J.F(d, "run", 0.9f), lift = J.F(d, "lift", GroundFxLift); var dir = Facing(J.F(d, "runs_to")); var rng = Seeded(id); float seed = (float)rng.NextDouble();
                float reach = radius * 1.35f + 0.05f, hx = reach + len; var o = new LifeMesh(); var par = new Vector4(1f, every, seed, fall); var run = new Vector4(dir.x, dir.z, len, radius);
                foreach (var poly in f.ground.Cut(hit, Vector3.right, Vector3.forward, hx, hx, 0.25f, out area))
                {
                    int k = o.v.Count; foreach (var q in poly) { o.Add(q + Vector3.up * lift - hit, new Vector4(q.x - hit.x, q.z - hit.z, 0f, 0f), par, run); o.n.Add(Vector3.up); }
                    for (int i = 2; i < poly.Count; i++) o.Tri(k, k + i - 1, k + i);
                }
                if (o.v.Count == 0) { Warn(f.res, "small life: no ground mesh under the hose " + id); continue; }
                o.Quad(hose - hit, Vector2.zero, new Vector4(0f, every, seed, fall), new Vector4(H, 0f, 0f, 0f)); while (o.n.Count < o.v.Count) o.n.Add(Vector3.up);
                var box = new Bounds(Vector3.zero, Vector3.one * 0.1f); foreach (var q in o.v) box.Encapsulate(q); box.Expand(0.1f);
                LifeObject(f, f.live, "Drip_" + id, hit, o.Make(box), LifeMat("Drip", "Iwatsuki/Drip"), 32f, true); f.Count("dripping hoses");
                if (J.B(d, "hose"))                                                              // the end of the grey hose itself, where the model has none
                {
                    var h = new LifeMesh(); var top = J.V3(J.Get(d, "hose_from")) ?? hose + Vector3.up * 0.3f; Tube6(h, top - hit, hose - hit + (top - hose).normalized * 0.01f, 0.009f);
                    LifeObject(f, f.live, "Hose_" + id, hit, h.Make(new Bounds((top + hose) * 0.5f - hit, new Vector3(0.4f, Mathf.Abs(top.y - hose.y) + 0.2f, 0.4f))), RegistryMaterial("IW_Bldg_PipeGrey"), 32f, true);
                }
            }
        }

        // ------------------------------------------------------------------ kitchen ventilator with steam

        static void Vents(Life f)
        {
            foreach (var d in f.List("vents"))
            {
                string id = J.S(d, "id"); var at = J.V3(J.Get(d, "pos")).Value; var n = Facing(J.F(d, "facing")); var rot = Quaternion.LookRotation(n, Vector3.up); float s = J.F(d, "size", 0.34f); bool fan = J.B(d, "fan", true);
                var when = J.A(d, "runs"); bool runs = when == null || when.OfType<string>().Contains(f.ts.name.ToLowerInvariant()); string mode = !runs ? "_Off" : f.ts.night ? "_Night" : f.ts.day ? "_Day" : "";
                if (fan)
                {
                    // frame with a round mouth, lit from inside
                    var fr = new LifeMesh(); const int N = 20; float half = s * 0.5f, r = half * 0.84f, deep = 0.10f;
                    for (int i = 0; i < N; i++)
                    {
                        float a0 = i * 2f * Mathf.PI / N, a1 = (i + 1) * 2f * Mathf.PI / N; Vector3 c0 = new Vector3(Mathf.Cos(a0), Mathf.Sin(a0), 0f), c1 = new Vector3(Mathf.Cos(a1), Mathf.Sin(a1), 0f);
                        Func<Vector3, Vector3> sq = c => c * (half / Mathf.Max(Mathf.Abs(c.x), Mathf.Abs(c.y)));
                        Face(fr, rot, Vector3.forward, c0 * r + Vector3.forward * deep, c1 * r + Vector3.forward * deep, sq(c1) + Vector3.forward * deep, sq(c0) + Vector3.forward * deep);
                        Face(fr, rot, -(c0 + c1).normalized, c0 * r, c1 * r, c1 * r + Vector3.forward * deep, c0 * r + Vector3.forward * deep);
                    }
                    foreach (var e in new[] { Vector3.up, Vector3.down, Vector3.left, Vector3.right }) { var q = Vector3.Cross(e, Vector3.forward) * half; Face(fr, rot, e, e * half - q, e * half + q, e * half + q + Vector3.forward * deep, e * half - q + Vector3.forward * deep); }
                    LifeObject(f, f.live, "Vent_" + id, at, fr.Make(new Bounds(Vector3.zero, Vector3.one * s * 1.6f)), RegistryMaterial("IW_Bldg_ACBody"), 45f, true);
                    var lit = LifeMat("VentLight" + mode, "Unlit/Color", m => m.color = !runs ? new Color(0.012f, 0.012f, 0.014f) : f.ts.day ? new Color(0.10f, 0.09f, 0.08f) : new Color(0.62f, 0.44f, 0.25f) * (f.ts.night ? 0.62f : 1f)); var back = new LifeMesh(); int b0 = back.Add(Vector3.zero, Vector4.zero, Vector4.zero, Vector4.zero);
                    for (int i = 0; i <= N; i++) { float a = i * 2f * Mathf.PI / N; back.Add(rot * (new Vector3(Mathf.Cos(a), Mathf.Sin(a), 0f) * r), Vector4.zero, Vector4.zero, Vector4.zero); if (i > 0) back.Tri(b0, b0 + i + 1, b0 + i); }
                    LifeObject(f, f.live, "VentLight_" + id, at + n * 0.012f, back.Make(new Bounds(Vector3.zero, Vector3.one * s * 1.2f)), lit, 45f);
                    // five broad blades with a twist
                    var bl = new LifeMesh(); const int B = 5; float R1 = r * 0.93f;
                    for (int i = 0; i < B; i++)
                    {
                        float a = i * 2f * Mathf.PI / B; Func<float, float, float, Vector3> pt = (rad, da, z) => new Vector3(Mathf.Cos(a + da) * rad, Mathf.Sin(a + da) * rad, z);
                        int k = bl.v.Count; var q = new[] { pt(R1 * 0.22f, -0.30f, 0.012f), pt(R1 * 0.62f, -0.36f, 0.018f), pt(R1, -0.26f, 0.014f), pt(R1, 0.34f, -0.014f), pt(R1 * 0.62f, 0.26f, -0.010f), pt(R1 * 0.22f, 0.30f, -0.008f) };
                        foreach (var x in q) { bl.v.Add(x); bl.n.Add(new Vector3(-Mathf.Sin(a) * 0.35f, Mathf.Cos(a) * 0.35f, 1f).normalized); bl.a.Add(Vector4.zero); bl.col.Add(new Color(x.magnitude / R1, 0f, 0f, 1f)); }
                        bl.Tri(k, k + 1, k + 4); bl.Tri(k, k + 4, k + 5); bl.Tri(k + 1, k + 2, k + 3); bl.Tri(k + 1, k + 3, k + 4);
                    }
                    int h0 = bl.v.Count; for (int i = 0; i <= 8; i++) { float a = i * Mathf.PI / 4f; bl.v.Add(new Vector3(Mathf.Cos(a), Mathf.Sin(a), 0f) * R1 * 0.26f + Vector3.forward * 0.03f); bl.n.Add(Vector3.forward); bl.a.Add(Vector4.zero); bl.col.Add(Color.black); if (i > 1) bl.Tri(h0, h0 + i, h0 + i - 1); }
                    var ro = LifeObject(f, f.live, "Blades_" + id, at + n * 0.055f, bl.Make(new Bounds(Vector3.zero, Vector3.one * s * 1.2f)), LifeMat("Blades" + mode, "Iwatsuki/Rotor", m => { m.SetFloat("_Turns", runs ? J.F(d, "turns", 1.5f) : 0f); m.SetColor("_Back", runs && !f.ts.day ? new Color(0.05f, 0.035f, 0.02f) : Color.black); }), 45f, true);
                    ro.transform.rotation = rot; f.Count("ventilators");
                }
                if (!runs || !J.B(d, "steam", true)) continue;
                var o = new LifeMesh(); var rng = Seeded(id); int puffs = J.I(d, "puffs", 7);
                for (int i = 0; i < puffs; i++) o.Quad(Vector3.zero, Vector2.zero, new Vector4((float)rng.NextDouble(), (float)i / puffs, J.F(d, "seconds", 5.5f), J.F(d, "climb", 1.7f)), new Vector4(n.x, n.z, s * 0.30f, s * 1.5f));
                var sm = LifeMat("Steam_" + J.S(d, "light", "warm") + mode, "Iwatsuki/Steam", m => { m.SetColor("_LampColor", f.ts.day ? Color.black : LampTint(J.S(d, "light", "warm")) * (f.ts.night ? 0.22f : 0.36f)); m.SetFloat("_Cover", J.F(d, "cover", 0.2f)); });
                LifeObject(f, f.live, "Steam_" + id, at + n * 0.12f, o.Make(new Bounds(Vector3.up * 0.9f, new Vector3(3f, 3.2f, 3f))), sm, 40f, true); f.Count("steam");
            }
        }

        /// <summary>A flat four-cornered face turned to `want` (in the frame of `rot`), own corners.</summary>
        static void Face(LifeMesh o, Quaternion rot, Vector3 want, Vector3 a, Vector3 b, Vector3 c, Vector3 d)
        {
            int k = o.v.Count; bool turn = Vector3.Dot(Vector3.Cross(b - a, c - a), want) < 0f; var q = turn ? new[] { a, d, c, b } : new[] { a, b, c, d };
            foreach (var p in q) { o.v.Add(rot * p); o.n.Add(rot * want); o.a.Add(Vector4.zero); }
            o.Tri(k, k + 1, k + 2); o.Tri(k, k + 2, k + 3);
        }

        // ------------------------------------------------------------------ television light, old tubes

        static void Televisions(Life f)
        {
            var mat = LifeMat("Television" + (f.ts.night ? "_Night" : ""), "Iwatsuki/TvGlow", m => m.SetFloat("_Bright", f.ts.night ? 0.34f : 0.5f));
            foreach (var d in f.List("televisions"))
            {
                string id = J.S(d, "id"); float seed = (float)Seeded(id).NextDouble(); var o = new LifeMesh(); Vector3 at = Vector3.zero; var box = new Bounds();
                foreach (var w3 in J.A(d, "windows"))                                               // the windows of one room show the same light
                {
                    var near = J.V3(w3).Value; var p = PanelOf(f.world.Find("Chunks").GetComponentsInChildren<MeshRenderer>(), J.S(d, "material", "IW_Window_Dark"), near, 0.6f);
                    if (p == null) { Warn(f.res, "small life: no window near " + V(near)); continue; }
                    if (o.v.Count == 0) { at = p.centre; box = new Bounds(Vector3.zero, Vector3.one * 0.2f); }
                    float w = p.w * 0.5f - 0.02f, h = p.h * 0.5f - 0.02f; var par = new Vector4(w, h, seed, J.F(d, "bright", 1f)); int k = o.v.Count; var c = p.centre + p.normal * 0.012f - at;
                    foreach (var q in LifeMesh.Corners) { o.Add(c + p.right * (q.x * w) + Vector3.up * (q.y * h), new Vector2(q.x * w, q.y * h), par, Vector4.zero); box.Encapsulate(o.v[o.v.Count - 1]); }
                    o.Tri(k, k + 1, k + 2); o.Tri(k, k + 2, k + 3);
                }
                if (o.v.Count == 0) continue;
                LifeObject(f, f.live, "Television_" + id, at, o.Make(box), mat, 60f); f.Count("televisions");
            }
        }

        static void Tubes(Life f, IwSmallLife c)
        {
            foreach (var d in f.List("tubes"))
            {
                string id = J.S(d, "lamp"); var lamp = f.L.lamps.FirstOrDefault(l => l.id == id); if (lamp == null) { Warn(f.res, "small life: no lamp " + id); continue; }
                float reach = J.F(d, "reach", 7f); var cube = Resources.GetBuiltinResource<Mesh>("Cube.fbx"); var go = new GameObject("OldTube_" + id); go.transform.SetParent(f.live, false); go.transform.position = lamp.pos; go.transform.localScale = Vector3.one * reach * 2f;
                go.AddComponent<MeshFilter>().sharedMesh = cube; var r = go.AddComponent<MeshRenderer>(); FxOnGround(r, LifeMat("LampDip_" + id, "Iwatsuki/LampDip", m => { m.SetFloat("_Reach", reach); m.SetFloat("_Share", J.F(d, "share", 0.86f)); m.SetFloat("_Dip", 1f); })); r.enabled = false;
                MeshRenderer sw; swarms.TryGetValue(id, out sw);
                c.tubes.Add(new IwSmallLife.Tube { box = r, swarm = sw, seed = J.I(d, "seed", 5), minPause = J.F(d, "min_pause", 22f), maxPause = J.F(d, "max_pause", 70f) }); f.Count("old tubes");
            }
        }
    }
}
