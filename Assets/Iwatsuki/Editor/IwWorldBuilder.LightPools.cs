// IwWorldBuilder.LightPools.cs  -  the two things on the ground that a lightmap of 1.5 texels per metre cannot hold (graphics loop r1):
//   ContactShadows (LI-12, GR-3; DECISIONS FR-174): a soft dark blob under every prop, parked car, bicycle, trunk and pole, cut out of the
//     ground itself (GroundPatch), so it follows kerbs and never floats; one mesh per 45 m cell. Moving vehicles carry one quad on the rig root
//     (AddContactQuad, called by BuildVehicle). Pieces whose model has its own contact strips (IW_Contact_Shadow) are left alone.
//   Breath (LI-15; FR-175): the coloured light of traffic signals and level-crossing lamps on the road; a copy of the ground round the stop
//     line, switched at run time by IwLightBreath. Street lamps, windows and machines need nothing here: their pools are in the lightmap,
//     which also lights walls, plants and people; a second, painted pool on top of it was tried and dropped (V2_result.md).
// No light, no shadow caster, no collider, not lightmapped.
using System;
using System.Collections.Generic;
using System.Linq;
using Iwatsuki;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using J = Iwatsuki.EditorTools.IwJson;

namespace Iwatsuki.EditorTools
{
    public static partial class IwWorldBuilder
    {
        public const string GroundFxRootName = "GroundFx";
        const float GroundFxLift = 0.012f, ContactCell = 45f;

        static void BuildGroundFx(Result res, IwTimeSet ts, IwLayout L, Transform world)
        {
            var old = world.Find(GroundFxRootName); if (old != null) UnityEngine.Object.DestroyImmediate(old.gameObject);
            var root = Group(GroundFxRootName, world);
            Physics.SyncTransforms();
            var ground = new GroundTris(world);
            BuildContactShadows(res, ts, L, world, root, ground);
            if (ts.lampsOn) BuildBreath(res, ts, world, root, ground);
        }

        static void FxOnGround(MeshRenderer r, Material m)
        {
            r.sharedMaterial = m; r.shadowCastingMode = ShadowCastingMode.Off; r.receiveShadows = false; r.lightProbeUsage = LightProbeUsage.Off; r.reflectionProbeUsage = ReflectionProbeUsage.Off;
        }

        static Material GroundFxMat(string name, string shader)
        {
            IwEditorUtil.EnsureFolder(LightGenDir);
            string path = LightGenDir + "/" + name + ".mat"; var sh = Shader.Find(shader);
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null) { m = new Material(sh); AssetDatabase.CreateAsset(m, path); }
            m.shader = sh; m.enableInstancing = true; EditorUtility.SetDirty(m);
            return m;
        }
        static Material ContactMat() { return GroundFxMat("IW_ContactShadow", "Iwatsuki/ContactShadow"); }

        // ------------------------------------------------------------------ the ground, cut to a rectangle

        /// <summary>Upward faces of the road, lot and nature ground chunks in a 5 m grid. Paint and decal layers are left out: a copy of them
        /// would lie on the copy of the road under them and count twice.</summary>
        class GroundTris
        {
            const float C = 5f;
            readonly List<Vector3> v = new List<Vector3>();
            readonly Dictionary<Vector2Int, List<int>> grid = new Dictionary<Vector2Int, List<int>>();
            public int Count { get { return v.Count / 3; } }

            public GroundTris(Transform world)
            {
                var chunks = world.Find("Chunks"); if (chunks == null) return;
                foreach (Transform w in chunks)
                {
                    if (!w.name.StartsWith("Streets_Roads", StringComparison.Ordinal) && !w.name.StartsWith("Streets_Ground", StringComparison.Ordinal) && w.name != "Nature_Ground" && w.name != "Cafe_Outside") continue;
                    foreach (var mf in w.GetComponentsInChildren<MeshFilter>())
                    {
                        if (mf.sharedMesh == null || IsLowLevel(mf.name) || mf.name.IndexOf("detail", StringComparison.OrdinalIgnoreCase) >= 0 || mf.name.IndexOf("decal", StringComparison.OrdinalIgnoreCase) >= 0) continue;
                        var mr = mf.GetComponent<MeshRenderer>(); if (mr == null || !mr.enabled) continue;
                        var d = new Iwatsuki_MeshTris(mf.sharedMesh, mf.transform.localToWorldMatrix); var mats = mr.sharedMaterials;
                        for (int s = 0; s < mats.Length; s++)
                        {
                            if (mats[s] == null || mats[s].renderQueue > (int)RenderQueue.GeometryLast) continue;       // soft edges, water
                            var t = d.Sub(s);
                            for (int i = 0; i + 2 < t.Length; i += 3) Add(d.pos[t[i]], d.pos[t[i + 1]], d.pos[t[i + 2]]);
                        }
                    }
                }
            }

            void Add(Vector3 a, Vector3 b, Vector3 c)
            {
                var n = Vector3.Cross(b - a, c - a); if (n.y < 0.5f * n.magnitude || n.y < 1e-6f) return;
                int k = v.Count; v.Add(a); v.Add(b); v.Add(c);
                int x0 = Mathf.FloorToInt(Mathf.Min(a.x, b.x, c.x) / C), x1 = Mathf.FloorToInt(Mathf.Max(a.x, b.x, c.x) / C), z0 = Mathf.FloorToInt(Mathf.Min(a.z, b.z, c.z) / C), z1 = Mathf.FloorToInt(Mathf.Max(a.z, b.z, c.z) / C);
                for (int x = x0; x <= x1; x++) for (int z = z0; z <= z1; z++)
                    { List<int> l; var q = new Vector2Int(x, z); if (!grid.TryGetValue(q, out l)) grid[q] = l = new List<int>(); l.Add(k); }
            }

            /// <summary>The ground inside the rectangle (centre, x axis `right`, half sizes), as convex polygons: world position + position in the
            /// rectangle. Only what lies within `dy` of the centre's height.</summary>
            public List<List<Vector3>> Cut(Vector3 c, Vector3 right, Vector3 fwd, float hx, float hz, float dy, out float area)
            {
                var res = new List<List<Vector3>>(); area = 0f; var seen = new HashSet<int>();
                float R = Mathf.Sqrt(hx * hx + hz * hz);
                for (int x = Mathf.FloorToInt((c.x - R) / C); x <= Mathf.FloorToInt((c.x + R) / C); x++)
                    for (int z = Mathf.FloorToInt((c.z - R) / C); z <= Mathf.FloorToInt((c.z + R) / C); z++)
                    {
                        List<int> l; if (!grid.TryGetValue(new Vector2Int(x, z), out l)) continue;
                        foreach (int k in l)
                        {
                            if (!seen.Add(k)) continue;
                            var p = new List<Vector3> { v[k], v[k + 1], v[k + 2] };
                            p = Clip(p, q => Vector3.Dot(q - c, right) + hx); p = Clip(p, q => hx - Vector3.Dot(q - c, right));
                            p = Clip(p, q => Vector3.Dot(q - c, fwd) + hz); p = Clip(p, q => hz - Vector3.Dot(q - c, fwd));
                            if (p.Count < 3) continue;
                            float y0 = p.Min(q => q.y), y1 = p.Max(q => q.y); if (y1 < c.y - dy || y0 > c.y + dy) continue;
                            for (int i = 2; i < p.Count; i++) { var n = Vector3.Cross(p[i - 1] - p[0], p[i] - p[0]); area += Mathf.Abs(n.y) * 0.5f; }
                            res.Add(p);
                        }
                    }
                return res;
            }

            static List<Vector3> Clip(List<Vector3> p, Func<Vector3, float> f)
            {
                var o = new List<Vector3>(); if (p.Count < 3) return o;
                for (int i = 0; i < p.Count; i++)
                {
                    Vector3 a = p[i], b = p[(i + 1) % p.Count]; float fa = f(a), fb = f(b);
                    if (fa >= 0f) o.Add(a);
                    if (fa >= 0f != fb >= 0f) o.Add(Vector3.Lerp(a, b, fa / (fa - fb)));
                }
                return o;
            }
        }

        // ------------------------------------------------------------------ contact shadows

        class Blob { public Vector3 pos; public Vector3 right, fwd; public float hx, hz, soft, dark; }

        class FxMesh
        {
            public readonly List<Vector3> v = new List<Vector3>(); public readonly List<Vector2> uv0 = new List<Vector2>(); public readonly List<Vector4> uv1 = new List<Vector4>(); public readonly List<int> tri = new List<int>();
            public void Poly(List<Vector3> p, Vector3 c, Vector3 right, Vector3 fwd, Vector4 par)
            {
                int k = v.Count;
                foreach (var q in p) { v.Add(q + Vector3.up * GroundFxLift); uv0.Add(new Vector2(Vector3.Dot(q - c, right), Vector3.Dot(q - c, fwd))); uv1.Add(par); }
                for (int i = 2; i < p.Count; i++) { tri.Add(k); tri.Add(k + i - 1); tri.Add(k + i); }
            }
            public Mesh Make(string name)
            {
                var m = new Mesh { name = name, indexFormat = v.Count > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16 };
                m.SetVertices(v); m.SetUVs(0, uv0); m.SetUVs(1, uv1); m.SetTriangles(tri, 0); m.RecalculateBounds();
                return m;
            }
        }

        /// <summary>Kits that touch the ground only with a few thin posts, lie flat, or hang on a wall: no blob.</summary>
        static readonly string[] NoContactKits = { "Prop_WheelStop", "Prop_LockPlate", "Prop_AddressPlate", "Prop_BicycleShelter", "Prop_Carport", "Prop_RopeFence", "Prop_CrossingBarrier",
                                                   "Prop_ChainBarrier", "Prop_LaundryPole", "Prop_LaundryPole_B", "Prop_BlueSheet", "Prop_StorePoleSign", "Prop_BicycleRack" };

        static void AddCar(List<Blob> list, Vector3 pos, Vector3 right, Vector3 fwd, float w, float l)
        {
            list.Add(new Blob { pos = pos, right = right, fwd = fwd, hx = w * 0.5f + 0.25f, hz = l * 0.5f + 0.25f, soft = 0.5f, dark = 0.72f });
            foreach (int sx in new[] { -1, 1 }) foreach (int sz in new[] { -1, 1 })
                list.Add(new Blob { pos = pos + right * sx * (w * 0.5f - 0.13f) + fwd * sz * (l * 0.5f - 0.68f), right = right, fwd = fwd, hx = 0.2f, hz = 0.3f, soft = 0.14f, dark = 0.7f });
        }

        static void BuildContactShadows(Result res, IwTimeSet ts, IwLayout L, Transform world, Transform root, GroundTris ground)
        {
            var blobs = new List<Blob>(); int own = 0;
            var kit = world.Find("Kit");
            if (kit != null)
                foreach (Transform t in kit)
                {
                    var bc = t.GetComponent<BoxCollider>(); if (bc == null) continue;
                    string k = PrefabName(t.gameObject);
                    if (NoContactKits.Contains(k)) continue;
                    var foot = t.TransformPoint(new Vector3(bc.center.x, 0f, bc.center.z));
                    if (t.position.y > 1f || bc.center.y - bc.size.y * 0.5f > 0.3f) continue;                 // on a wall
                    foot.y = t.position.y;
                    float w = bc.size.x, l = bc.size.z;
                    if (k.StartsWith("Prop_KeiCar", StringComparison.Ordinal) || k.StartsWith("Prop_Minivan", StringComparison.Ordinal) || k.StartsWith("Prop_Car_", StringComparison.Ordinal)) { AddCar(blobs, foot, t.right, t.forward, w, l); continue; }
                    if (k.StartsWith("Prop_Bicycle", StringComparison.Ordinal) || k.StartsWith("Prop_Scooter", StringComparison.Ordinal))
                    { blobs.Add(new Blob { pos = foot, right = t.right, fwd = t.forward, hx = 0.22f, hz = l * 0.5f - 0.02f, soft = 0.2f, dark = 0.55f }); continue; }
                    bool machine = k.StartsWith("Prop_VendingMachine", StringComparison.Ordinal);
                    if (!machine && t.GetComponentsInChildren<Renderer>().Any(r => r.sharedMaterials.Any(m => m != null && m.name.StartsWith("IW_Contact_Shadow", StringComparison.Ordinal)))) { own++; continue; }
                    float grow = machine ? 0.3f : Mathf.Lerp(0.14f, 0.25f, Mathf.InverseLerp(0.1f, 0.8f, Mathf.Max(w, l)));
                    blobs.Add(new Blob { pos = foot, right = t.right, fwd = t.forward, hx = w * 0.5f + grow, hz = l * 0.5f + grow, soft = grow + 0.08f, dark = machine ? 0.6f : 0.45f });
                }
            int props = blobs.Count;
            var veg = world.Find("Vegetation");
            if (veg != null)
                foreach (Transform t in veg)
                {
                    var cc = t.GetComponentInChildren<CapsuleCollider>(); if (cc == null || cc.isTrigger) continue;
                    float r = cc.radius * Mathf.Max(cc.transform.lossyScale.x, cc.transform.lossyScale.z), R = Mathf.Clamp(r * 2.2f, 0.3f, 1.1f);
                    var foot = cc.transform.TransformPoint(cc.center); foot.y = t.position.y;
                    blobs.Add(new Blob { pos = foot, right = Vector3.right, fwd = Vector3.forward, hx = R, hz = R, soft = R * 0.75f, dark = 0.6f });
                }
            int trunks = blobs.Count - props;
            foreach (var p in PolesOf()) blobs.Add(new Blob { pos = p.Key, right = Vector3.right, fwd = Vector3.forward, hx = p.Value, hz = p.Value, soft = p.Value * 0.7f, dark = 0.5f });
            foreach (var lp in L.lamps.Where(l => l.kind == "lantern3" || l.kind == "urakoji_lantern"))
            { int st; var q = new Vector3(lp.pos.x, 0f, lp.pos.z); q.y = SnapY(q, out st); blobs.Add(new Blob { pos = q, right = Vector3.right, fwd = Vector3.forward, hx = 0.42f, hz = 0.42f, soft = 0.28f, dark = 0.5f }); }

            var cells = new SortedDictionary<string, FxMesh>(StringComparer.Ordinal); int flat = 0;
            foreach (var b in blobs)
            {
                string key = Mathf.FloorToInt(b.pos.x / ContactCell).ToString("+00;-00") + "_" + Mathf.FloorToInt(b.pos.z / ContactCell).ToString("+00;-00");
                FxMesh m; if (!cells.TryGetValue(key, out m)) cells[key] = m = new FxMesh();
                var par = new Vector4(b.hx, b.hz, b.soft, b.dark); float area;
                var polys = ground.Cut(b.pos, b.right, b.fwd, b.hx, b.hz, 0.2f, out area);
                if (area < b.hx * b.hz * 4f * 0.45f)                    // stands on a chunk that is not ground (steps, a plinth): one flat quad
                {
                    flat++; Vector3 a = b.right * b.hx, c = b.fwd * b.hz;
                    m.Poly(new List<Vector3> { b.pos - a - c, b.pos - a + c, b.pos + a + c, b.pos + a - c }, b.pos, b.right, b.fwd, par);
                }
                else foreach (var p in polys) m.Poly(p, b.pos, b.right, b.fwd, par);
            }
            var mat = ContactMat(); int tris = 0, biggest = 0; var parent = Group("ContactShadows", root); var store = new MeshStore("ContactShadows_" + ts.name);
            foreach (var kv in cells)
            {
                var go = new GameObject("Contact_" + kv.Key); go.transform.SetParent(parent, false);
                go.AddComponent<MeshFilter>().sharedMesh = store.Add(kv.Value.Make(go.name));
                FxOnGround(go.AddComponent<MeshRenderer>(), mat); EndAt(go, ContactEndMetres);
                tris += kv.Value.tri.Count / 3; biggest = Mathf.Max(biggest, kv.Value.tri.Count / 3);
            }
            store.Save();
            Check(res, "contact shadows under props, trunks and poles", props > 100 && trunks > 10, blobs.Count + " blobs (" + props + " from props, " + trunks + " trunks), " + cells.Count + " meshes, " + tris + " triangles (largest " + biggest + "), " +
                  flat + " as flat quads, " + own + " props with their own strips; ground " + ground.Count + " triangles");
        }

        static string PrefabName(GameObject go)
        {
            var src = PrefabUtility.GetCorrespondingObjectFromSource(go);
            return src != null ? src.name : go.name;
        }

        /// <summary>Foot of every utility pole (layout.poles) and the half size of its blob.</summary>
        static List<KeyValuePair<Vector3, float>> PolesOf()
        {
            var r = new List<KeyValuePair<Vector3, float>>();
            var root = J.O(IwJson.Parse(System.IO.File.ReadAllText(IwWorldConfig.LayoutPath)));
            foreach (var o in J.A(root, "poles") ?? new List<object>())
            {
                var p = J.V2(J.Get(J.O(o), "pos")); if (p == null) continue;
                int st; var q = new Vector3(p.Value.x, 0f, p.Value.y); q.y = SnapY(q, out st);
                r.Add(new KeyValuePair<Vector3, float>(q, 0.42f));
            }
            return r;
        }

        /// <summary>Several meshes in one asset file; the file and the meshes of the same name are kept, so scene references survive a rebuild.</summary>
        class MeshStore
        {
            readonly string path; readonly Dictionary<string, Mesh> old = new Dictionary<string, Mesh>(); Mesh main; readonly HashSet<string> used = new HashSet<string>();
            public MeshStore(string name)
            {
                IwEditorUtil.EnsureFolder(LightGenDir); path = LightGenDir + "/" + name + ".asset";
                main = AssetDatabase.LoadAssetAtPath<Mesh>(path);
                if (main == null) { main = new Mesh { name = name }; AssetDatabase.CreateAsset(main, path); }
                foreach (var m in AssetDatabase.LoadAllAssetsAtPath(path).OfType<Mesh>()) if (m != main) old[m.name] = m;
            }
            public Mesh Add(Mesh m)
            {
                used.Add(m.name); Mesh o;
                if (old.TryGetValue(m.name, out o)) { IwEditorUtil.CopyMesh(m, o); EditorUtility.SetDirty(o); UnityEngine.Object.DestroyImmediate(m); return o; }
                AssetDatabase.AddObjectToAsset(m, path); old[m.name] = m;
                return m;
            }
            public void Save()
            {
                foreach (var kv in old.Where(k => !used.Contains(k.Key)).ToList()) UnityEngine.Object.DestroyImmediate(kv.Value, true);
                EditorUtility.SetDirty(main); AssetDatabase.SaveAssets();
            }
        }

        /// <summary>The blob under a moving vehicle (and the player's own): one quad on `root`, x = width, z = length, wheels darker. The root
        /// follows the road, not the pitching body.</summary>
        public static GameObject AddContactQuad(GameObject root, string name, float width, float length, bool car, IList<Vector3> wheels = null)
        {
            var list = new List<Blob>();
            if (car)
            {
                AddCar(list, Vector3.zero, Vector3.right, Vector3.forward, width, length);
                if (wheels != null && wheels.Count > 0)
                {
                    list.RemoveRange(1, list.Count - 1);
                    foreach (var w in wheels) list.Add(new Blob { pos = new Vector3(w.x, 0f, w.z), right = Vector3.right, fwd = Vector3.forward, hx = 0.2f, hz = 0.3f, soft = 0.14f, dark = 0.7f });
                }
            }
            else list.Add(new Blob { pos = Vector3.zero, right = Vector3.right, fwd = Vector3.forward, hx = 0.22f, hz = length * 0.5f - 0.02f, soft = 0.2f, dark = 0.55f });
            var m = new FxMesh();
            foreach (var b in list)
            {
                Vector3 a = b.right * b.hx, c = b.fwd * b.hz;
                m.Poly(new List<Vector3> { b.pos - a - c, b.pos - a + c, b.pos + a + c, b.pos + a - c }, b.pos, b.right, b.fwd, new Vector4(b.hx, b.hz, b.soft, b.dark));
            }
            var old = root.transform.Find("ContactShadow"); if (old != null) UnityEngine.Object.DestroyImmediate(old.gameObject);
            var go = new GameObject("ContactShadow"); go.transform.SetParent(root.transform, false);
            go.AddComponent<MeshFilter>().sharedMesh = SaveMesh(m.Make(name), "Contact_" + name);
            FxOnGround(go.AddComponent<MeshRenderer>(), ContactMat());
            return go;
        }

        // ------------------------------------------------------------------ coloured light of signals and crossing lamps

        const float SignalPoolRadius = 4f, SignalPoolStrength = 0.5f, CrossingPoolRadius = 3.5f, CrossingPoolStrength = 1.2f;

        static void BuildBreath(Result res, IwTimeSet ts, Transform world, Transform root, GroundTris ground)
        {
            var parent = Group("Breath", root); var breath = parent.gameObject.AddComponent<IwLightBreath>();
            var mats = new[] { BreathMat("Green", new Color(0.2f, 0.95f, 0.75f), ts), BreathMat("Amber", new Color(1f, 0.65f, 0.1f), ts), BreathMat("Red", new Color(1f, 0.12f, 0.08f), ts) };
            breath.green = mats[0]; breath.amber = mats[1]; breath.red = mats[2];
            var store = new MeshStore("Breath_" + ts.name); int missing = 0;
            Func<string, Vector3, float, float, MeshRenderer> pool = (name, c, r, k) =>
            {
                float area; var m = new FxMesh(); float R = r * 1.25f;
                foreach (var p in ground.Cut(c, Vector3.right, Vector3.forward, R, R, 0.3f, out area)) m.Poly(p, c, Vector3.right, Vector3.forward, new Vector4(1f / r, k, 0f, 0f));
                if (area < 4f) { missing++; return null; }
                var go = new GameObject(name); go.transform.SetParent(parent, false);
                go.AddComponent<MeshFilter>().sharedMesh = store.Add(m.Make(name));
                var mr = go.AddComponent<MeshRenderer>(); FxOnGround(mr, mats[0]); return mr;
            };
            var sig = UnityEngine.Object.FindFirstObjectByType<IwSignalController>();
            if (sig != null)
                foreach (var h in sig.lenses.Where(l => !l.ped && l.renderer != null).GroupBy(l => l.renderer).OrderBy(g => g.Key.transform.position.x).ThenBy(g => g.Key.transform.position.z))
                {
                    var head = h.First(); Vector3 face, at = LensCentre(head.renderer, h.Select(l => l.index).ToList(), out face);
                    face.y = 0f; if (face.sqrMagnitude < 0.01f) continue; face.Normalize();
                    int st; var c = at + face * 2.6f; c.y = 0f; c.y = SnapY(c, out st);           // a little before the head = on the stop line, where the lens shines
                    var mr = pool("Signal_" + breath.heads.Count.ToString("00"), c, SignalPoolRadius, SignalPoolStrength); if (mr == null) continue;
                    var ms = head.renderer.sharedMaterials; int col = 2;
                    foreach (var l in h) if (l.index < ms.Length && ms[l.index] == l.on) col = l.colour;
                    mr.sharedMaterial = mats[col];                                              // what the picture shows before the first frame runs
                    breath.heads.Add(new IwLightBreath.Head { pool = mr, signal = head.signal, group = head.group });
                }
            foreach (var cs in world.GetComponentsInChildren<IwCrossingSignal>(true).OrderBy(c => c.transform.position.x))
                foreach (bool left in new[] { true, false })
                {
                    var slots = cs.slots.Where(s => s.left == left && s.renderer != null).ToList(); if (slots.Count == 0) continue;
                    Vector3 face, at = LensCentre(slots[0].renderer, slots.Select(s => s.index).ToList(), out face); int st;
                    var side = Vector3.Cross(Vector3.up, cs.transform.forward).normalized * (left ? -0.6f : 0.6f);     // the pulse moves a little with the lamp
                    var c = at + side - cs.transform.forward * 0.8f; c.y = 0f; c.y = SnapY(c, out st);
                    var mr = pool("Crossing_" + breath.lamps.Count.ToString("00"), c, CrossingPoolRadius, CrossingPoolStrength); if (mr == null) continue;
                    mr.sharedMaterial = mats[2]; mr.enabled = false;
                    breath.lamps.Add(new IwLightBreath.Lamp { pool = mr, signal = cs, left = left });
                }
            store.Save();
            Check(res, "coloured light of signals and crossing lamps", breath.heads.Count > 0 && breath.lamps.Count > 0, breath.heads.Count + " signal heads, " + breath.lamps.Count + " crossing lamps, " + missing + " without ground");
        }

        static Material BreathMat(string name, Color c, IwTimeSet ts)
        {
            var m = GroundFxMat("IW_Breath_" + name + "_" + ts.name, "Iwatsuki/LightPool"); m.SetColor("_PoolColor", c * ts.breathStrength); return m;
        }

        /// <summary>Middle and mean outward direction of some material slots of a renderer (world).</summary>
        static Vector3 LensCentre(Renderer r, List<int> slots, out Vector3 face)
        {
            var d = new Iwatsuki_MeshTris(r.GetComponent<MeshFilter>().sharedMesh, r.transform.localToWorldMatrix); var b = new Bounds(); bool any = false; face = Vector3.zero;
            foreach (int s in slots)
            {
                var t = d.Sub(s);
                for (int i = 0; i + 2 < t.Length; i += 3)
                {
                    face += Vector3.Cross(d.pos[t[i + 1]] - d.pos[t[i]], d.pos[t[i + 2]] - d.pos[t[i]]);
                    for (int k = 0; k < 3; k++) { if (!any) { b = new Bounds(d.pos[t[i + k]], Vector3.zero); any = true; } else b.Encapsulate(d.pos[t[i + k]]); }
                }
            }
            return any ? b.center : r.bounds.center;
        }
    }
}
