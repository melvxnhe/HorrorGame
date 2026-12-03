// SetBuilder.cs  -  builds the demo set (demo only): living room (sofa, desk), hallway, bedroom and the view outside, as
// Assets/LookLab/Scenes/LookLab_Evening.unity. Fully reproducible: re-running rebuilds the scene (scene, mesh, material, lighting-settings
// and prefab assets are overwritten in place, so GUIDs stay stable).
//   Menu  : Tools/LookLab/Build Evening Set , Tools/LookLab/Bake Evening Set
//   Batch : Tools/unity/run_method.sh LookLab.EditorTools.SetBuilder.BuildEveningBatch      (FTF-BUILD / FTF-CHECK lines, exit 0/1)
//           Tools/unity/run_method.sh LookLab.EditorTools.SetBuilder.BakeEveningBatch       (FTF-BAKE / FTF-CHECK lines)
// Night (M3): BuildNight() uses the same geometry and layout (every placement below is time-of-day independent); only the TimeSet
// differs (Mixed lamps inactive, sun (0.14, 0.25, 0.34), night sky), then BakeNight re-bakes: §10.3 step 11.
// Lighting values live in SetLightingConfig (§7, §10.3). Art comes from ArtImport (CREDITS.md).
//
// Layout (metres, x east, z north, y up; ceiling 2.6; walls 0.2 thick; interior dimensions):
//   Living room  x 0..6   z 0..4.5   windows: south wall (x 1.4..3.8), west wall (z 1.4..3.0); door east wall (z 1.8..2.7) to the hall
//   Hallway      x 6.2..12.2  z 1.55..2.95 (1.4 x 6.0)   window south wall (x 10.2..11.2); door in the west wall of the bedroom
//   Bedroom      x 12.4..16.4 z 0..4   window south wall (x 13.7..15.3)
//   Outside      lawn, a paved path along the south side with garden lamps, fence, street, neighbour houses across it (lit windows)
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using FtfLook.EditorTools;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

namespace LookLab.EditorTools
{
    public static partial class SetBuilder
    {
        public const string SceneDir = "Assets/LookLab/Scenes";
        public static string EveningScenePath { get { return SceneDir + "/LookLab_Evening.unity"; } }
        public static string NightScenePath { get { return SceneDir + "/LookLab_Night.unity"; } }
        const float H = 2.6f;                       // ceiling height
        const float WallT = 0.2f;

        // ------------------------------------------------------------------ entry points

        [MenuItem("Tools/LookLab/Build Evening Set")]
        public static void BuildEveningMenu() { Build(SetLightingConfig.Evening); }

        public static void BuildEveningBatch() { RunBatch(() => Build(SetLightingConfig.Evening)); }

        /// <summary>M3 entry: same geometry and layout, Mixed lamps inactive, night sun and sky (§10.3 step 11). Not used in M2.</summary>
        public static void BuildNight() { Build(SetLightingConfig.Night); }
        public static void BuildNightBatch() { RunBatch(() => Build(SetLightingConfig.Night)); }

        /// <summary>Re-creates only the ROI markers (no geometry, lights or probes) in both baked scenes, so a marker change does not need a re-bake.
        /// The result is what Build would produce (same BuildRois code). Walk-mean pass: the EdgePrint horizontal ROIs moved onto the print's art (G33).</summary>
        public static void UpdateRoisBatch()
        {
            RunBatch(() =>
            {
                foreach (var path in new[] { EveningScenePath, NightScenePath })
                {
                    var scene = UnityEditor.SceneManagement.EditorSceneManager.OpenScene(path, UnityEditor.SceneManagement.OpenSceneMode.Single);
                    var old = GameObject.Find("Rois");
                    if (old != null) UnityEngine.Object.DestroyImmediate(old);
                    BuildRois();
                    UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(scene);
                    UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene);
                    Debug.Log("FTF-BUILD ROI markers re-created in " + path + ": " + GameObject.Find("Rois").transform.childCount);
                }
            });
        }

        static void RunBatch(Action a)
        {
            int code = 1;
            try { a(); code = 0; }
            catch (Exception e) { Debug.LogError("FTF-BUILD exception: " + e); }
            EditorApplication.Exit(code);
        }

        // ------------------------------------------------------------------ build

        static Transform archRoot, extRoot, propRoot, lightRoot, probeRoot;
        static TimeSet tod;
        static readonly List<Light> mixedLamps = new List<Light>();

        public static void Build(TimeSet ts)
        {
            tod = ts;
            Directory.CreateDirectory(ArtImport.GenMeshDir); Directory.CreateDirectory(SceneDir);
            if (ArtImport.Mat("Floor") == null || ArtImport.Prop("Sofa") == null) ArtImport.ImportAll();
            if (AssetDatabase.LoadAssetAtPath<GameObject>(FtfLookAssetBuilder.CameraPrefabPath) == null) FtfLookAssetBuilder.Build();
            MakeFlatMaterials();

            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            SceneManager.SetActiveScene(scene);
            mixedLamps.Clear();

            // §10.2 step 7 + §10.3 step 4: fog off, Environment Lighting Source = Color
            RenderSettings.fog = SetLightingConfig.Fog;
            RenderSettings.ambientMode = AmbientMode.Flat;
            RenderSettings.ambientLight = SetLightingConfig.Ambient;
            RenderSettings.skybox = AssetDatabase.LoadAssetAtPath<Material>(ts.skyMaterial);             // §10.3 step 12
            RenderSettings.defaultReflectionMode = DefaultReflectionMode.Skybox;
            RenderSettings.reflectionIntensity = 1f;

            archRoot = new GameObject("Architecture").transform;
            extRoot = new GameObject("Exterior").transform;
            propRoot = new GameObject("Props").transform;
            lightRoot = new GameObject("Lights").transform;
            probeRoot = new GameObject("Probes").transform;

            BuildArchitecture();
            BuildFixtures();
            BuildFurniture();
            BuildExterior();
            BuildLights();
            BuildProbes();
            var poses = BuildPoses();
            BuildRois();
            BuildCameraAndVolume(poses);

            ApplyLightingSettings(ts);
            FtfProjectSetup.ApplySceneDefaults(scene);
            CheckMixedOverlap();
            string path = SceneDir + "/" + ts.sceneName + ".unity";
            EditorSceneManager.SaveScene(scene, path);
            AssetDatabase.SaveAssets();
            Debug.Log("FTF-BUILD scene saved " + path);
        }

        // ------------------------------------------------------------------ materials (flat and emissive; textured ones come from ArtImport)

        static Material M(string key)
        {
            var m = ArtImport.Mat(key);
            if (m == null) throw new InvalidOperationException("material '" + key + "' missing (run ArtImport)");
            return m;
        }

        static Material Flat(string key, Color albedo, float smooth = 0.3f, Color? emission = null)
        {
            var m = ArtImport.NewStandard();
            m.SetColor("_Color", albedo); m.SetFloat("_Glossiness", smooth);
            if (emission.HasValue)
            {
                m.EnableKeyword("_EMISSION"); m.SetColor("_EmissionColor", emission.Value);
                m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.BakedEmissive;           // §10.3 step 10: Global Illumination = Baked
            }
            return ArtImport.SaveMaterial(m, key);
        }

        static void MakeFlatMaterials()
        {
            var c = SetLightingConfig.ShadeTint;
            Flat("LampShade", new Color(0.45f, 0.40f, 0.33f), 0.2f, c * SetLightingConfig.InteriorShadeEmission);   // §7: interior lamp material 1.2
            Flat("LampShadeOff", new Color(0.45f, 0.40f, 0.33f), 0.2f);
            Flat("FixtureLight", new Color(0.5f, 0.5f, 0.45f), 0.2f, c * SetLightingConfig.OtherEmission);
            Flat("FixtureOff", new Color(0.5f, 0.5f, 0.45f), 0.2f);
            Flat("GardenLamp", new Color(0.3f, 0.3f, 0.3f), 0.2f, new Color(1.0f, 0.88f, 0.65f) * SetLightingConfig.OtherEmission);   // §6.3: garden lamps are emissive
            Flat("WindowLit", new Color(0.1f, 0.1f, 0.1f), 0.1f, SetLightingConfig.WindowLitTint * SetLightingConfig.OtherEmission);  // §6.3: lit-window quads
            Flat("WindowDark", new Color(0.02f, 0.025f, 0.03f), 0.5f);
            Flat("PostMetal", new Color(0.08f, 0.08f, 0.08f), 0.4f);
            Flat("Cord", new Color(0.03f, 0.03f, 0.03f), 0.2f);
            Flat("FencePaint", new Color(0.55f, 0.55f, 0.52f), 0.3f);
            Flat("NeighbourWall", new Color(0.07f, 0.065f, 0.07f), 0.2f);      // dark silhouettes against the dusk sky (G13)
            Flat("NeighbourRoof", new Color(0.04f, 0.035f, 0.04f), 0.2f);
            Flat("TreeDark", new Color(0.07f, 0.12f, 0.06f), 0.1f);
            Flat("TrunkDark", new Color(0.10f, 0.08f, 0.06f), 0.1f);
            Flat("Hedge", new Color(0.12f, 0.20f, 0.09f), 0.1f);
            Flat("WardrobePaint", new Color(0.62f, 0.60f, 0.54f), 0.35f);
            Flat("Pillow", new Color(0.78f, 0.77f, 0.72f), 0.15f);
            Flat("Mattress", new Color(0.72f, 0.70f, 0.66f), 0.15f);
            Flat("DoorLeaf", new Color(0.55f, 0.55f, 0.50f), 0.4f);
            Flat("PrintMat", new Color(0.92f, 0.78f, 0.40f), 0.15f);          // mounted print board, yellow (G18: a saturated, bright board gives a clear chroma trail)
            Flat("PrintArt", new Color(0.10f, 0.09f, 0.08f), 0.3f);
            Flat("BlackLacquer", new Color(0.035f, 0.03f, 0.028f), 0.25f);    // hall console (G17); smoothness 0.25 (G26: kept black with reflections)
            Flat("Laptop", new Color(0.05f, 0.05f, 0.055f), 0.3f);           // closed laptop on the desk (G21)
            Flat("BookA", new Color(0.22f, 0.10f, 0.08f), 0.2f); Flat("BookB", new Color(0.10f, 0.14f, 0.20f), 0.2f);
            Flat("BookC", new Color(0.30f, 0.26f, 0.16f), 0.2f); Flat("BookD", new Color(0.14f, 0.20f, 0.12f), 0.2f);
        }

        // ------------------------------------------------------------------ mesh builder (boxes, frustums, world-unit UVs, lightmap UVs)

        class MB
        {
            class Sub { public string mat; public List<Vector3> v = new List<Vector3>(), n = new List<Vector3>(); public List<Vector2> uv = new List<Vector2>(); public List<int> t = new List<int>(); }
            readonly List<Sub> subs = new List<Sub>();
            public IEnumerable<string> MaterialKeys { get { return subs.Select(s => s.mat); } }

            Sub Get(string mat)
            {
                var s = subs.FirstOrDefault(x => x.mat == mat);
                if (s == null) { s = new Sub { mat = mat }; subs.Add(s); }
                return s;
            }

            static Vector2 UvOf(Vector3 p, Vector3 n, ArtImport.MatSpec sp)
            {
                float tile = sp != null ? sp.tile : 1f, asp = sp != null ? sp.aspect : 1f;
                Vector3 a = new Vector3(Mathf.Abs(n.x), Mathf.Abs(n.y), Mathf.Abs(n.z));
                float u, v;
                if (a.x >= a.y && a.x >= a.z) { u = p.z; v = p.y; }
                else if (a.y >= a.z) { u = p.x; v = p.z; }
                else { u = p.x; v = p.y; }
                return new Vector2(u / tile, v / (tile * asp));
            }

            /// <summary>Planar quad; corners in any order, winding fixed so that the front faces along n (Unity: clockwise = front).</summary>
            public void Quad(string mat, Vector3 a, Vector3 b, Vector3 c, Vector3 d, Vector3 n)
            {
                if (Vector3.Dot(Vector3.Cross(b - a, c - a), n) < 0f) { var tmp = b; b = d; d = tmp; }
                var s = Get(mat); var sp = ArtImport.Spec(mat); int i0 = s.v.Count;
                foreach (var p in new[] { a, b, c, d }) { s.v.Add(p); s.n.Add(n); s.uv.Add(UvOf(p, n, sp)); }
                s.t.AddRange(new[] { i0, i0 + 1, i0 + 2, i0, i0 + 2, i0 + 3 });
            }

            /// <summary>Box with one material per face (null = face omitted); order -x, +x, -y, +y, -z, +z. Optional transform for rotated boxes.</summary>
            public void Box(Vector3 mn, Vector3 mx, string[] f, Matrix4x4? xf = null)
            {
                Matrix4x4 m = xf ?? Matrix4x4.identity;
                Func<float, float, float, Vector3> P = (x, y, z) => m.MultiplyPoint3x4(new Vector3(x, y, z));
                Func<Vector3, Vector3> N = n => m.MultiplyVector(n).normalized;
                if (f[0] != null) Quad(f[0], P(mn.x, mn.y, mn.z), P(mn.x, mx.y, mn.z), P(mn.x, mx.y, mx.z), P(mn.x, mn.y, mx.z), N(Vector3.left));
                if (f[1] != null) Quad(f[1], P(mx.x, mn.y, mn.z), P(mx.x, mx.y, mn.z), P(mx.x, mx.y, mx.z), P(mx.x, mn.y, mx.z), N(Vector3.right));
                if (f[2] != null) Quad(f[2], P(mn.x, mn.y, mn.z), P(mx.x, mn.y, mn.z), P(mx.x, mn.y, mx.z), P(mn.x, mn.y, mx.z), N(Vector3.down));
                if (f[3] != null) Quad(f[3], P(mn.x, mx.y, mn.z), P(mx.x, mx.y, mn.z), P(mx.x, mx.y, mx.z), P(mn.x, mx.y, mx.z), N(Vector3.up));
                if (f[4] != null) Quad(f[4], P(mn.x, mn.y, mn.z), P(mx.x, mn.y, mn.z), P(mx.x, mx.y, mn.z), P(mn.x, mx.y, mn.z), N(Vector3.back));
                if (f[5] != null) Quad(f[5], P(mn.x, mn.y, mx.z), P(mx.x, mn.y, mx.z), P(mx.x, mx.y, mx.z), P(mn.x, mx.y, mx.z), N(Vector3.forward));
            }

            public void Box(Vector3 mn, Vector3 mx, string all, Matrix4x4? xf = null) { Box(mn, mx, new[] { all, all, all, all, all, all }, xf); }

            /// <summary>Vertical frustum (cylinder when rTop == rBot), smooth side normals.</summary>
            public void Frustum(Vector3 baseCenter, float rBot, float rTop, float h, int seg, string mat, bool capBot = true, bool capTop = true)
            {
                var s = Get(mat); int i0 = s.v.Count;
                float slope = rBot - rTop;
                for (int i = 0; i <= seg; i++)
                {
                    float a = i / (float)seg * Mathf.PI * 2f, cx = Mathf.Cos(a), sz = Mathf.Sin(a);
                    var n = new Vector3(cx * h, slope, sz * h).normalized;
                    s.v.Add(baseCenter + new Vector3(cx * rBot, 0, sz * rBot)); s.n.Add(n); s.uv.Add(new Vector2(i / (float)seg, 0));
                    s.v.Add(baseCenter + new Vector3(cx * rTop, h, sz * rTop)); s.n.Add(n); s.uv.Add(new Vector2(i / (float)seg, 1));
                }
                for (int i = 0; i < seg; i++)
                {
                    int a0 = i0 + i * 2;      // bottom i, top i, bottom i+1, top i+1
                    s.t.AddRange(new[] { a0, a0 + 1, a0 + 3, a0, a0 + 3, a0 + 2 });
                }
                // Unity front = clockwise from outside: check against the normal of the first triangle and flip all if needed
                {
                    int k = s.t.Count - seg * 6;
                    var tri = Vector3.Cross(s.v[s.t[k + 1]] - s.v[s.t[k]], s.v[s.t[k + 2]] - s.v[s.t[k]]);
                    if (Vector3.Dot(tri, s.n[s.t[k]]) < 0f)
                        for (int i = 0; i < seg; i++) { int q = k + i * 6; int t1 = s.t[q + 1]; s.t[q + 1] = s.t[q + 2]; s.t[q + 2] = t1; t1 = s.t[q + 4]; s.t[q + 4] = s.t[q + 5]; s.t[q + 5] = t1; }
                }
                Action<float, float, Vector3> cap = (r, y, nrm) =>
                {
                    if (r <= 0.0001f) return;
                    int c0 = s.v.Count; s.v.Add(baseCenter + new Vector3(0, y, 0)); s.n.Add(nrm); s.uv.Add(new Vector2(0.5f, 0.5f));
                    for (int i = 0; i <= seg; i++)
                    {
                        float a = i / (float)seg * Mathf.PI * 2f;
                        s.v.Add(baseCenter + new Vector3(Mathf.Cos(a) * r, y, Mathf.Sin(a) * r)); s.n.Add(nrm); s.uv.Add(new Vector2(0.5f + Mathf.Cos(a) * 0.5f, 0.5f + Mathf.Sin(a) * 0.5f));
                    }
                    for (int i = 0; i < seg; i++)
                    {
                        var a = s.v[c0]; var b = s.v[c0 + 1 + i]; var c = s.v[c0 + 2 + i];
                        if (Vector3.Dot(Vector3.Cross(b - a, c - a), nrm) >= 0f) s.t.AddRange(new[] { c0, c0 + 1 + i, c0 + 2 + i });
                        else s.t.AddRange(new[] { c0, c0 + 2 + i, c0 + 1 + i });
                    }
                };
                if (capBot) cap(rBot, 0f, Vector3.down);
                if (capTop) cap(rTop, h, Vector3.up);
            }

            public Mesh ToMesh(string name)
            {
                var m = new Mesh { name = name };
                var v = new List<Vector3>(); var n = new List<Vector3>(); var uv = new List<Vector2>();
                var tris = new List<int[]>();
                foreach (var s in subs)
                {
                    int off = v.Count; v.AddRange(s.v); n.AddRange(s.n); uv.AddRange(s.uv);
                    tris.Add(s.t.Select(i => i + off).ToArray());
                }
                if (v.Count > 65000) m.indexFormat = IndexFormat.UInt32;
                m.SetVertices(v); m.SetNormals(n); m.SetUVs(0, uv);
                m.subMeshCount = tris.Count;
                for (int i = 0; i < tris.Count; i++) m.SetTriangles(tris[i], i);
                m.RecalculateBounds(); m.RecalculateTangents();
                UnwrapParam p; UnwrapParam.SetDefaults(out p);                // lightmap UVs (second UV set): §10.3 step 1
                Unwrapping.GenerateSecondaryUVSet(m, p);
                return m;
            }
        }

        static Mesh SaveMesh(Mesh m, string name)
        {
            string path = ArtImport.GenMeshDir + "/" + name + ".asset";
            var old = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (old != null) { EditorUtility.CopySerialized(m, old); UnityEngine.Object.DestroyImmediate(m); EditorUtility.SetDirty(old); return old; }
            AssetDatabase.CreateAsset(m, path);
            return m;
        }

        // §10.3 step 1: world meshes Contribute GI + Batching Static. Outdoor meshes batch but do not contribute (they are lit by probes and the sun).
        static GameObject Group(string name, MB mb, Transform parent, bool gi, float scaleInLightmap = 1f)
        {
            var mesh = SaveMesh(mb.ToMesh(name), name);
            var go = new GameObject(name); go.transform.SetParent(parent, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var r = go.AddComponent<MeshRenderer>();
            r.sharedMaterials = mb.MaterialKeys.Select(M).ToArray();
            var flags = StaticEditorFlags.BatchingStatic | StaticEditorFlags.ReflectionProbeStatic | (gi ? StaticEditorFlags.ContributeGI : 0);
            GameObjectUtility.SetStaticEditorFlags(go, flags);
            if (gi && Math.Abs(scaleInLightmap - 1f) > 1e-4f) { var so = new SerializedObject(r); so.FindProperty("m_ScaleInLightmap").floatValue = scaleInLightmap; so.ApplyModifiedPropertiesWithoutUndo(); }
            return go;
        }

        // ------------------------------------------------------------------ wall helpers (a = along the wall, p = perpendicular)

        struct Op { public float lo, hi, y0, y1; public Op(float lo, float hi, float y0, float y1) { this.lo = lo; this.hi = hi; this.y0 = y0; this.y1 = y1; } }

        // Box in (a, p) space. faces: aLo, aHi, bottom, top, pLo, pHi
        static void Box2(MB mb, bool alongX, float aLo, float aHi, float pLo, float pHi, float y0, float y1, string mALo, string mAHi, string mBot, string mTop, string mPLo, string mPHi)
        {
            if (alongX) mb.Box(new Vector3(aLo, y0, pLo), new Vector3(aHi, y1, pHi), new[] { mALo, mAHi, mBot, mTop, mPLo, mPHi });
            else mb.Box(new Vector3(pLo, y0, aLo), new Vector3(pHi, y1, aHi), new[] { mPLo, mPHi, mBot, mTop, mALo, mAHi });
        }

        /// <summary>Wall with openings, built from boxes around them. mNeg / mPos = surfaces on the low / high perpendicular side, mRev = reveals.</summary>
        static void Wall(MB mb, bool alongX, float pLo, float pHi, float aLo, float aHi, string mNeg, string mPos, string mRev, Op[] ops, string capLo = null, string capHi = null)
        {
            ops = (ops ?? new Op[0]).OrderBy(o => o.lo).ToArray();
            float cur = aLo;
            for (int i = 0; i <= ops.Length; i++)
            {
                float segEnd = i < ops.Length ? ops[i].lo : aHi;
                if (segEnd - cur > 1e-4f)
                    Box2(mb, alongX, cur, segEnd, pLo, pHi, 0f, H, i == 0 ? capLo : mRev, i == ops.Length ? capHi : mRev, null, null, mNeg, mPos);
                if (i < ops.Length)
                {
                    var o = ops[i];
                    if (o.y0 > 0.001f) Box2(mb, alongX, o.lo, o.hi, pLo, pHi, 0f, o.y0, null, null, null, mRev, mNeg, mPos);
                    if (o.y1 < H - 0.001f) Box2(mb, alongX, o.lo, o.hi, pLo, pHi, o.y1, H, null, null, mRev, null, mNeg, mPos);
                    cur = o.hi;
                }
            }
        }

        // ---- trim: skirting boards, door casings, window frames (Trim material = Wood049, §10.3 step 1 "simple modular architecture")

        static void Skirting(MB mb, bool alongX, float p, int inward, float aLo, float aHi, params float[] doorGaps)
        {
            // p = plane of the wall surface; inward = +1 / -1 direction into the room. doorGaps = pairs (lo, hi).
            const float h = 0.10f, d = 0.018f;
            var cuts = new List<float> { aLo }; cuts.AddRange(doorGaps); cuts.Add(aHi);
            for (int i = 0; i + 1 < cuts.Count; i += 2)
            {
                if (cuts[i + 1] - cuts[i] < 0.05f) continue;
                float pa = inward > 0 ? p : p - d, pb = inward > 0 ? p + d : p;
                Box2(mb, alongX, cuts[i], cuts[i + 1], pa, pb, 0f, h, "Trim", "Trim", null, "Trim", inward > 0 ? null : "Trim", inward > 0 ? "Trim" : null);
            }
        }

        // casing around an opening on one wall surface (inward = side of the room it faces)
        static void Casing(MB mb, bool alongX, float surface, int facing, float lo, float hi, float y0, float y1, bool sill)
        {
            const float w = 0.07f, d = 0.02f;
            float pa = facing > 0 ? surface : surface - d, pb = facing > 0 ? surface + d : surface;
            string t = "Trim";
            string[] none = null;
            Box2(mb, alongX, lo - w, lo, pa, pb, y0 > 0 ? y0 - w : 0f, y1 + w, t, t, y0 > 0 ? t : null, t, facing > 0 ? null : t, facing > 0 ? t : null);   // left jamb
            Box2(mb, alongX, hi, hi + w, pa, pb, y0 > 0 ? y0 - w : 0f, y1 + w, t, t, y0 > 0 ? t : null, t, facing > 0 ? null : t, facing > 0 ? t : null);   // right jamb
            Box2(mb, alongX, lo, hi, pa, pb, y1, y1 + w, null, null, t, t, facing > 0 ? null : t, facing > 0 ? t : null);                                   // head
            if (y0 > 0) Box2(mb, alongX, lo, hi, pa, pb, y0 - w, y0, null, null, t, t, facing > 0 ? null : t, facing > 0 ? t : null);                       // sill apron
            if (sill && y0 > 0)                                                                                                                      // interior sill board
            {
                float ps = facing > 0 ? surface : surface - 0.07f, pe = facing > 0 ? surface + 0.07f : surface;
                Box2(mb, alongX, lo - w - 0.03f, hi + w + 0.03f, ps, pe, y0 - 0.03f, y0, t, t, t, t, facing > 0 ? null : t, facing > 0 ? t : null);
            }
        }

        // window sash: thin frame in the middle of the wall thickness, cross bars, no glass (brief: openings stay open)
        static void WindowFrame(MB mb, bool alongX, float pMid, float lo, float hi, float y0, float y1)
        {
            const float f = 0.05f, dp = 0.04f; string t = "Trim";
            float pa = pMid - dp, pb = pMid + dp;
            Box2(mb, alongX, lo, lo + f, pa, pb, y0, y1, t, t, t, t, t, t);
            Box2(mb, alongX, hi - f, hi, pa, pb, y0, y1, t, t, t, t, t, t);
            Box2(mb, alongX, lo + f, hi - f, pa, pb, y0, y0 + f, t, t, t, t, t, t);
            Box2(mb, alongX, lo + f, hi - f, pa, pb, y1 - f, y1, t, t, t, t, t, t);
            float mid = (lo + hi) * 0.5f; float ym = y0 + (y1 - y0) * 0.62f;
            Box2(mb, alongX, mid - f * 0.5f, mid + f * 0.5f, pa, pb, y0 + f, y1 - f, t, t, t, t, t, t);
            Box2(mb, alongX, lo + f, hi - f, pa, pb, ym - f * 0.4f, ym + f * 0.4f, t, t, t, t, t, t);
        }

        static void DoorCasing(MB mb, bool alongX, float surface, int facing, float lo, float hi, float h)
        {
            Casing(mb, alongX, surface, facing, lo, hi, 0f, h, false);
        }
    }
}
