// GameAssembler.Cafe.cs  -  step "Cafe" of the game assembly (Phase C; owner café modeller): よたか珈琲店 b_cafe_yotaka (CAFE_DESIGN.md
// "CD§"). Reads Assets/Game/Content/cafe.json (written by Tools/world/cafe/cafe_build.py) and builds under GameRuntime/Cafe:
//   Interactables  kit pieces (Assets/Iwatsuki/Art/Kit/Cafe_*.fbx) with DoorHinged / DoorSliding / AutoDoor / Drawer / LightSwitch /
//                  PickupItem / Inspectable / SavePoint + GamePersistentId (id = the cafe.json id) and colliders (CD§7)
//   Props          movable chairs (day / evening on the floor, night upside down on the tables), A-board, plaques, shutters,
//                  wet strips, caution sign, the switch fixtures: each only in the scenes its entry lists (CD§6 night dressing)
//   Lights         Baked guest lights (evening / day), the 3 Mixed switch lights (every scene), exit signs (CD§6)
//   Probes         2 baked reflection probes, one light-probe group
// It also touches the café world chunks that IwWorldBuilder placed under IwatsukiRuntime/World/Chunks/Cafe_*: lightmap scale
// (the page sides cafe_build.py laid out, FR-210), no colliders on Small_* objects (cups, jars, paper), and the
// clear-glass material (see CafeTransparentGlass). Everything else stays in GameRuntime, so a world rebuild + this step reproduce it.
// Kit instance = root (yaw facing - 180, roll) -> "Model" (IwWorldConfig.AxisWrapperEuler) -> FBX, as IwWorldBuilder.Kit (WORLD.md).
// Lines: FTF-BUILD, FTF-CHECK. Run before the bake (the café lights must exist when the scene is baked). On a scene that is already baked
// the lights, probes and shutters of the last run are used again with every value set anew, so their file IDs and the bake stay (FR-80,
// GameAssembler.TakeBaked). A baked light or probe whose values change gives a WARN: the lightmaps still hold the old light.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Iwatsuki.EditorTools;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using J = Iwatsuki.EditorTools.IwJson;

namespace Game.EditorTools
{
    public static partial class GameAssembler
    {
        public const string CafeContentPath = "Assets/Game/Content/cafe.json";
        public const string CafeRootName = "Cafe", CafePropsName = "Props", CafeLightsName = "Lights", CafeProbesName = "Probes";
        const string CafeKitDir = "Assets/Iwatsuki/Art/Kit";
        const string CafeGlassDir = "Assets/Iwatsuki/Art/Textures/Cafe_Glass";
        const string CafeGlassMatPath = CafeGlassDir + "/Cafe_GlassClear.mat";
        const string CafeGlassName = "IW_Cafe_Glass";
        /// <summary>true: the café's clear glass (registry IW_Cafe_Glass, opaque in IwMaterialBuilder) is swapped for a Standard
        /// Transparent material generated here, so the shop front can be seen through (proposed DECISIONS row; the lead decides).</summary>
        const bool CafeTransparentGlass = true;
        const float CafeMinTrigger = 0.08f;
        const int CafeMaxMixedInside = 3;

        sealed class CafeState
        {
            public Ctx c;
            public Transform root, inter, props, lights, probes;
            public readonly Dictionary<string, Light> lightById = new Dictionary<string, Light>(StringComparer.Ordinal);
            public readonly Dictionary<string, GameObject> propById = new Dictionary<string, GameObject>(StringComparer.Ordinal);
            public readonly HashSet<string> missingKits = new HashSet<string>(StringComparer.Ordinal);
            public readonly HashSet<string> missingMats = new HashSet<string>(StringComparer.Ordinal);
            public readonly List<string> fieldWarnings = new List<string>();
            public readonly HashSet<Transform> placed = new HashSet<Transform>();        // lights and probes of this run; other children are leftovers
            public readonly List<string> bakeChanged = new List<string>();               // baked lights / probes whose values differ from the last run
            public int interactables, propsPlaced, lightsPlaced, mixed, realtime, zones, nightSwaps;
            public Material glass;
            public Dictionary<string, object> pages;                                      // cafe.json "lightmap"
            // the night scene holds both cafés (GameAssembler.CafeNight.cs)
            public readonly List<GameObject> closedOnly = new List<GameObject>(), openOnly = new List<GameObject>();
            public readonly List<Renderer> chunkRenderers = new List<Renderer>();
            public readonly List<CafeHours.Lamp> lamps = new List<CafeHours.Lamp>();
            public readonly List<CafeHours.Thing> things = new List<CafeHours.Thing>();
            public Iwatsuki.IwRoomLamps lampImages;                                            // GameAssembler.CafeLamps.cs
        }

        static partial void StepCafe(Ctx c)
        {
            if (!File.Exists(CafeContentPath)) { c.Check("cafe: content file present", false, CafeContentPath + " missing (run Tools/world/cafe/cafe_build.py)"); return; }
            Dictionary<string, object> doc;
            try { doc = J.O(J.Parse(File.ReadAllText(CafeContentPath))); }
            catch (Exception e) { c.Check("cafe: content file parses", false, e.Message); return; }
            c.Check("cafe: content file parses", doc != null, CafeContentPath);
            if (doc == null) return;

            var s = new CafeState { c = c };
            s.root = c.Child(CafeRootName);
            s.inter = CafeGroup(s.root, "Interactables");
            s.props = CafeGroup(s.root, CafePropsName);
            s.lights = CafeKeptGroup(s, CafeLightsName);
            s.probes = CafeKeptGroup(s, CafeProbesName);
            if (CafeTransparentGlass) s.glass = CafeGlassMaterial(c);

            CafeChunks(s, doc);
            foreach (var o in J.A(doc, "lights") ?? new List<object>()) CafeLight(s, J.O(o));
            foreach (var o in J.A(doc, "props") ?? new List<object>()) CafeProp(s, J.O(o));
            foreach (var o in J.A(doc, "interactables") ?? new List<object>()) CafeInteractable(s, J.O(o));
            CafeSensorBodies(s, doc);
            CafeClocks(s, doc);
            CafeProbes(s, doc);
            s.lampImages = CafeLampImages(s, doc);
            CafeLeftovers(s);
            CafeIndoorZone(s, doc);
            CafeNight(s, doc);
            CafeKeepsItsMirror(c, s.root);
            CafeChecks(s, doc);
        }

        // ------------------------------------------------------------------ helpers

        static Transform CafeGroup(Transform parent, string name)
        {
            var t = new GameObject(name).transform; t.SetParent(parent, false); return t;
        }

        /// <summary>The group with the baked objects of the last assembly (Ctx.kept) back under the café, or a new empty one. Sensor zones are not baked: always rebuilt.</summary>
        static Transform CafeKeptGroup(CafeState s, string name)
        {
            var t = s.c.kept != null ? s.c.kept.Find(name) : null;
            if (t == null) return CafeGroup(s.root, name);
            t.SetParent(s.root, false);
            for (int i = t.childCount - 1; i >= 0; i--)
                if (t.GetChild(i).name.StartsWith("SensorZone_", StringComparison.Ordinal)) UnityEngine.Object.DestroyImmediate(t.GetChild(i).gameObject);
            return t;
        }

        /// <summary>The child `name` of a kept group with its component T, or a new one. `kept` is true when the object is from the last run.</summary>
        static T CafeKeptChild<T>(CafeState s, Transform group, string name, out bool kept) where T : Component
        {
            var t = group.Find(name);
            var x = t != null ? t.GetComponent<T>() : null;
            kept = x != null;
            if (!kept)
            {
                if (t != null) UnityEngine.Object.DestroyImmediate(t.gameObject);
                t = new GameObject(name).transform; t.SetParent(group, false);
                x = t.gameObject.AddComponent<T>();
            }
            s.placed.Add(t);
            return x;
        }

        /// <summary>Lights, probes and lightmapped props of the last run that cafe.json no longer has.</summary>
        static void CafeLeftovers(CafeState s)
        {
            var old = new List<Transform>();
            foreach (Transform t in s.lights) if (!s.placed.Contains(t)) old.Add(t);
            foreach (Transform t in s.probes) if (!s.placed.Contains(t)) old.Add(t);
            if (s.c.kept != null) foreach (Transform t in s.c.kept) old.Add(t);
            foreach (var t in old)
            {
                s.c.Log("cafe: baked object " + t.name + " of the last assembly is not in cafe.json any more: removed");
                s.bakeChanged.Add(t.name + " (removed)");
                UnityEngine.Object.DestroyImmediate(t.gameObject);
            }
        }

        static string CafeKey(Transform t, params object[] v)
        {
            return t.position.ToString("F3") + t.eulerAngles.ToString("F1") + string.Join("|", v.Select(o => o is float ? ((float)o).ToString("F3") : o is Vector3 ? ((Vector3)o).ToString("F3") : o.ToString()).ToArray());
        }
        static string CafeKey(Light l) { return CafeKey(l.transform, l.type, l.lightmapBakeType, l.shadows, l.enabled, l.range, l.intensity, l.bounceIntensity, l.type == LightType.Spot ? l.spotAngle + l.innerSpotAngle * 0.001f : l.type == LightType.Rectangle ? l.areaSize.x + l.areaSize.y * 100f : 0f, l.shadowRadius, l.color.r, l.color.g, l.color.b); }
        static string CafeKey(ReflectionProbe p) { return CafeKey(p.transform, p.size, p.center, p.boxProjection, p.resolution); }

        /// <summary>The scene has this entry. The night scene has those of the closed café ("night") and of the open one ("night_open", FR-261).</summary>
        static bool CafeInScene(Ctx c, Dictionary<string, object> d) { return CafeListed(d, c.sceneKey) || c.sceneKey == "night" && CafeListed(d, CafeHours.OpenScope); }
        static bool CafeListed(Dictionary<string, object> d, string state)
        {
            var sc = J.A(d, "scenes");
            if (sc == null) return true;
            foreach (var o in sc) if (o as string == state) return true;
            return false;
        }

        static Vector3 CafeV3(Dictionary<string, object> d, string key) { var v = J.V3(J.Get(d, key)); return v ?? Vector3.zero; }

        /// <summary>Phase T (DECISIONS T-9): an oriented IwIndoorZone over the café room, so the town sound layer (cicadas, bell, chime)
        /// drops by its indoor dB while the listener is inside. Box from cafe.json "cafe": centre, facing (yaw), width (local x), depth
        /// (local z; the content's local y axis maps to -z at this yaw), from the finished floor up 3.6 m. Checked: the café's
        /// interactables lie inside it. It also carries the cut of the street outside and the sounds of the room (FR-58).</summary>
        /// <summary>Batch (DECISIONS T-11): adds or replaces only GameRuntime/Cafe/IndoorZone in the three assembled, baked scenes, with the
        /// same CafeIndoorZone the full assembler runs, so the café lights and their bake are not rebuilt. Exit 0 when no FAIL line.</summary>
        public static void PatchCafeIndoorZoneBatch()
        {
            int code = 1;
            try
            {
                bool ok = true;
                var doc = J.O(J.Parse(File.ReadAllText(CafeContentPath)));
                foreach (var path in ScenePaths)
                {
                    if (!File.Exists(path)) continue;
                    var scene = UnityEditor.SceneManagement.EditorSceneManager.OpenScene(path, UnityEditor.SceneManagement.OpenSceneMode.Single);
                    var c = new Ctx { scene = scene, sceneKey = KeyOf(path) };
                    c.root = scene.GetRootGameObjects().FirstOrDefault(g => g.name == RootName);
                    var cafe = c.root != null ? c.root.transform.Find(CafeRootName) : null;
                    c.Check("cafe zone patch " + c.sceneKey + ": GameRuntime/" + CafeRootName + " present", cafe != null, scene.name);
                    if (cafe == null) { ok = false; continue; }
                    for (int i = cafe.childCount - 1; i >= 0; i--) if (cafe.GetChild(i).name == "IndoorZone") UnityEngine.Object.DestroyImmediate(cafe.GetChild(i).gameObject);
                    var s = new CafeState { c = c, root = cafe };
                    CafeIndoorZone(s, doc);
                    CafeZoneToHours(s);
                    UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(scene);
                    UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene);
                    ok &= c.fails == 0;
                }
                code = ok ? 0 : 1;
            }
            catch (Exception e) { Debug.LogError("FTF-BUILD exception: " + e); }
            EditorApplication.Exit(code);
        }

        static void CafeIndoorZone(CafeState s, Dictionary<string, object> doc)
        {
            var cafe = J.O(J.Get(doc, "cafe"));
            if (cafe == null) { s.c.Check("cafe: indoor zone (phase T)", false, "cafe.json has no \"cafe\" block"); return; }
            var go = new GameObject("IndoorZone");
            go.transform.SetParent(s.root, false);
            go.transform.SetPositionAndRotation(CafeV3(cafe, "center"), Quaternion.Euler(0f, J.F(cafe, "facing", 0f), 0f));
            go.transform.localScale = Vector3.one;
            var z = go.AddComponent<Iwatsuki.IwIndoorZone>();
            z.size = new Vector3(J.F(cafe, "width", 12f), 3.6f, J.F(cafe, "depth", 14f));
            z.bedOffsetDb = CafeBedOffsetDb;
            int n = 0, inside = 0;
            foreach (var o in J.A(doc, "interactables") ?? new List<object>())
            {
                var d = J.O(o); if (d == null || J.Get(d, "pos") == null) continue;
                n++; if (z.Contains(CafeV3(d, "pos") + new Vector3(0f, 0.5f, 0f))) inside++;
            }
            s.c.Check("cafe: indoor zone covers the café interactables (phase T, T-9)", n > 0 && inside >= n * 0.9f, inside + " / " + n + " inside, size " + z.size);
            // the room itself (FR-58): the fridge behind the counter, and the ceiling air conditioner while the café is open
            var fridge = (J.A(doc, "interactables") ?? new List<object>()).Select(J.O).FirstOrDefault(d => d != null && J.S(d, "id") == "cafe_fridge_milk");
            s.c.Check("cafe: room sound, the milk fridge", fridge != null, fridge != null ? "found" : "no cafe_fridge_milk in cafe.json");
            if (fridge != null) CafeRoomLoop(s, go.transform, "RoomFridge", CafeAudioDir + "/cafe_fridge.wav", CafeV3(fridge, "pos") + Vector3.up * 0.4f, 1.5f, 9f, -15f);
            var air = CafeRoomLoop(s, go.transform, "RoomAir", CafeAudioDir + "/cafe_air.wav", go.transform.TransformPoint(CafeCeilingAc), 3f, 12f, -16f);
            if (s.c.sceneKey == "night" && air != null) { air.SetActive(false); s.openOnly.Add(air); }
        }

        /// <summary>What walls and a shut door leave of the street: the outdoor bed, traffic, trains and beats while the listener is inside (FR-58).</summary>
        const float CafeBedOffsetDb = -12f;
        const string CafeAudioDir = "Assets/Game/Audio/Cafe";
        /// <summary>The front ceiling cassette (cafe_geo.py: x 4.6, y 2.65 of the 12 x 14 m room) in the zone's axes.</summary>
        static readonly Vector3 CafeCeilingAc = new Vector3(-1.4f, 3f, 4.35f);

        /// <summary>A steady 3D loop of the room (own synthesis, -24 LUFS-I); linear roll-off, so it ends at `max` and does not hum out in the street.</summary>
        static GameObject CafeRoomLoop(CafeState s, Transform parent, string name, string clipPath, Vector3 pos, float min, float max, float db)
        {
            var clip = AssetDatabase.LoadAssetAtPath<AudioClip>(clipPath);
            var audio = s.c.scene.GetRootGameObjects().Select(g => g.GetComponentInChildren<FtfAudioRoot>(true)).FirstOrDefault(r => r != null);
            var group = audio != null ? audio.Group("Positional") : null;
            s.c.Check("cafe: room sound " + name + ", clip and mixer group Positional", clip != null && group != null, (clip != null ? clip.name : "missing " + clipPath) + ", group " + (group != null ? "found" : "missing"));
            if (clip == null || group == null) return null;
            var go = new GameObject(name); go.transform.SetParent(parent, false); go.transform.position = pos;
            var a = go.AddComponent<AudioSource>();
            a.clip = clip; a.outputAudioMixerGroup = group; a.loop = true; a.playOnAwake = true;
            a.spatialBlend = 1f; a.dopplerLevel = 0f; a.rolloffMode = AudioRolloffMode.Linear; a.minDistance = min; a.maxDistance = max;
            a.volume = FtfAudioMath.DbToLin(db);
            return go;
        }

        static Material CafeRegistryMaterial(string name)
        {
            return AssetDatabase.LoadAssetAtPath<Material>(IwMaterialBuilder.MaterialPath(name));
        }

        /// <summary>Registry materials by name; in the night scene the "_Night" state where the registry has one (CD§6).</summary>
        static void CafeAssignMaterials(CafeState s, GameObject go)
        {
            foreach (var r in go.GetComponentsInChildren<Renderer>(true))
            {
                var mats = r.sharedMaterials; bool changed = false;
                for (int i = 0; i < mats.Length; i++)
                {
                    if (mats[i] == null) continue;
                    string n = IwMaterialBuilder.CleanName(mats[i].name);
                    if (n.EndsWith(IwMaterialBuilder.NightSuffix, StringComparison.Ordinal)) n = n.Substring(0, n.Length - IwMaterialBuilder.NightSuffix.Length);
                    Material m = null;
                    if (s.c.night) { m = CafeRegistryMaterial(n + IwMaterialBuilder.NightSuffix); if (m != null) s.nightSwaps++; }
                    if (m == null) m = CafeRegistryMaterial(n);
                    if (m == null) { s.missingMats.Add(n + " on " + go.name + "/" + r.name); continue; }
                    if (s.glass != null && n == CafeGlassName) m = s.glass;
                    if (mats[i] != m) { mats[i] = m; changed = true; }
                }
                if (changed) r.sharedMaterials = mats;
            }
        }

        /// <summary>Kit instance: root at pos, yaw facing - 180 and roll about its forward axis; "Model" axis wrapper; the FBX inside. A
        /// lightmapped instance of the last assembly with the same model is used again (its bake is linked by file ID).</summary>
        static GameObject CafeKit(CafeState s, Transform parent, string name, string kit, Vector3 pos, float facing, float roll)
        {
            var model = string.IsNullOrEmpty(kit) ? null : AssetDatabase.LoadAssetAtPath<GameObject>(CafeKitDir + "/" + kit + ".fbx");
            var old = model != null && s.c.kept != null ? s.c.kept.Find(name) : null;
            var wrap = old != null ? old.Find("Model") : null;
            var inst = wrap != null && wrap.childCount == 1 ? wrap.GetChild(0).gameObject : null;
            if (inst != null && PrefabUtility.GetCorrespondingObjectFromSource(inst) != model) inst = null;     // another model now: a new instance, CafeLeftovers removes the old one
            var root = inst != null ? old.gameObject : new GameObject(name);
            var key = CafeKey(root.transform);
            root.transform.SetParent(parent, false);
            root.transform.position = pos;
            root.transform.rotation = Quaternion.Euler(0f, IwWorldConfig.KitRootYaw(facing), roll);
            if (model == null) { s.missingKits.Add(kit ?? "(none)"); return root; }
            if (inst != null)
            {
                if (CafeKey(root.transform) != key) s.bakeChanged.Add(name);
                foreach (var bc in root.GetComponents<BoxCollider>()) UnityEngine.Object.DestroyImmediate(bc);
            }
            else
            {
                wrap = new GameObject("Model").transform;
                wrap.SetParent(root.transform, false);
                inst = (GameObject)PrefabUtility.InstantiatePrefab(model, wrap);
            }
            wrap.localRotation = Quaternion.Euler(IwWorldConfig.AxisWrapperEuler);
            CafeAssignMaterials(s, inst);
            foreach (var r in root.GetComponentsInChildren<MeshRenderer>(true))
            {
                r.receiveGI = ReceiveGI.LightProbes;
                r.lightProbeUsage = LightProbeUsage.BlendProbes;
                r.shadowCastingMode = ShadowCastingMode.On;
            }
            return root;
        }

        /// <summary>Bounds of the meshes below `root`, in root space.</summary>
        static Bounds CafeLocalBounds(GameObject root)
        {
            bool any = false; var b = new Bounds();
            foreach (var mf in root.GetComponentsInChildren<MeshFilter>(true))
            {
                if (mf.sharedMesh == null) continue;
                var mb = mf.sharedMesh.bounds;
                for (int i = 0; i < 8; i++)
                {
                    var p = mb.center + Vector3.Scale(mb.extents, new Vector3((i & 1) == 0 ? -1 : 1, (i & 2) == 0 ? -1 : 1, (i & 4) == 0 ? -1 : 1));
                    var q = root.transform.InverseTransformPoint(mf.transform.TransformPoint(p));
                    if (!any) { b = new Bounds(q, Vector3.zero); any = true; } else b.Encapsulate(q);
                }
            }
            return b;
        }

        static BoxCollider CafeBox(GameObject root, bool trigger, float min = 0.02f)
        {
            var b = CafeLocalBounds(root);
            var bc = root.AddComponent<BoxCollider>();
            bc.center = b.center;
            bc.size = Vector3.Max(b.size, new Vector3(min, min, min));
            bc.isTrigger = trigger;
            return bc;
        }

        /// <summary>Sets a serialized field by name (bool / float / int / string); false when the component has no such field.</summary>
        static bool CafeSetField(Component comp, string field, object value)
        {
            var so = new SerializedObject(comp);
            var p = so.FindProperty(field);
            if (p == null) return false;
            switch (p.propertyType)
            {
                case SerializedPropertyType.Boolean: p.boolValue = value is bool ? (bool)value : J.F(value) > 0.5f; break;
                case SerializedPropertyType.Float: p.floatValue = J.F(value); break;
                case SerializedPropertyType.Integer: p.intValue = Mathf.RoundToInt(J.F(value)); break;
                case SerializedPropertyType.String: p.stringValue = value as string ?? ""; break;
                default: return false;
            }
            so.ApplyModifiedPropertiesWithoutUndo();
            return true;
        }

        /// <summary>Scene overrides: d["night"] / d["day"] / d["evening"] = {field: value} applied to the main component.</summary>
        static void CafeOverrides(CafeState s, Dictionary<string, object> d, Component comp)
        {
            var ov = J.O(d, s.c.sceneKey);
            if (ov == null || comp == null) return;
            foreach (var kv in ov)
                if (!CafeSetField(comp, kv.Key, kv.Value))
                    s.fieldWarnings.Add(J.S(d, "id") + ": " + comp.GetType().Name + " has no field '" + kv.Key + "' (" + s.c.sceneKey + " override skipped)");
        }

        static void CafeId(GameObject go, string id)
        {
            var pid = go.GetComponent<GamePersistentId>();
            if (pid == null) pid = go.AddComponent<GamePersistentId>();     // no "??": Unity fake-null
            pid.id = id;
        }

        // ------------------------------------------------------------------ world chunks

        static void CafeChunks(CafeState s, Dictionary<string, object> doc)
        {
            var c = s.c;
            var pages = s.pages = J.O(doc, "lightmap");                                    // IN-4 (FR-210), see CafePage
            var onlyIn = J.O(doc, "chunkObjectScenes") ?? new Dictionary<string, object>();
            List<string> noPage = new List<string>(), absent = new List<string>();
            var names = (J.A(doc, "chunks") ?? new List<object>()).Select(o => o as string).Where(n => n != null).ToList();
            // IwWorldBuilder puts the chunks under the scene root "World/Chunks", not under IwatsukiRuntime.
            var all = c.scene.GetRootGameObjects().Where(g => g.name == "World").SelectMany(g => g.GetComponentsInChildren<Transform>(true)).ToArray();
            int found = 0, scaled = 0, stripped = 0, small = 0, dark = 0, glassSlots = 0, glassAlready = 0; float texels = 0f;
            var expected = J.O(doc, "chunkObjects");
            var missingObjs = new List<string>();
            bool intWalls = false, rims = false;
            foreach (var n in names)
            {
                var t = all.FirstOrDefault(x => x.name == n && x.parent != null && x.parent.name == "Chunks");
                if (t == null) { c.Check("cafe: world chunk " + n + " in the scene", false, "missing (IwWorldBuilder.Build after cafe_build.py)"); continue; }
                found++;
                // review C2-B X1: every object cafe_build exported for this chunk has a renderer (a single-object FBX may collapse
                // into the chunk root, so then any renderer counts)
                var rnames = new HashSet<string>(t.GetComponentsInChildren<MeshRenderer>(true).Select(r => r.gameObject.name), StringComparer.Ordinal);
                var want = (J.A(expected, n) ?? new List<object>()).Select(o => o as string).Where(x => x != null).ToList();
                foreach (var w in want)
                    if (!rnames.Contains(w) && !(want.Count == 1 && rnames.Count > 0)) missingObjs.Add(n + "/" + w);
                if (n == "Cafe_Shell" && rnames.Contains("Int_Walls")) intWalls = true;
                foreach (var r in t.GetComponentsInChildren<MeshRenderer>(true))
                {
                    string on = r.gameObject.name; s.chunkRenderers.Add(r);
                    // FR-350: the shaders draw the lamps where they hang; in the reflection probe they would stand a second time, on the wall behind them
                    if (on == CafeLampBodies) GameObjectUtility.SetStaticEditorFlags(r.gameObject, GameObjectUtility.GetStaticEditorFlags(r.gameObject) & ~StaticEditorFlags.ReflectionProbeStatic);
                    if (on.StartsWith("Small_", StringComparison.Ordinal))
                    {
                        var mc = r.GetComponent<MeshCollider>();
                        if (mc != null) { UnityEngine.Object.DestroyImmediate(mc); stripped++; }
                        if (CafeSmallDistance(r)) small++;
                    }
                    // FR-495: the rims of the glass balls stand a few mm before the balls, seen from within: the baker would find the balls' texels behind back faces
                    if (on == CafeGlassRims)
                    {
                        GameObjectUtility.SetStaticEditorFlags(r.gameObject, GameObjectUtility.GetStaticEditorFlags(r.gameObject) & ~(StaticEditorFlags.ContributeGI | StaticEditorFlags.ReflectionProbeStatic));
                        r.receiveGI = ReceiveGI.LightProbes; r.lightProbeUsage = LightProbeUsage.BlendProbes; r.shadowCastingMode = ShadowCastingMode.Off;
                        rims = true; continue;
                    }
                    string pageName = want.Count == 1 && !want.Contains(on) ? want[0] : on;      // a single-object FBX may carry the chunk's name
                    float side = CafePage(r, pages, pageName);
                    if (side > 0f) { scaled++; texels += side * side; } else noPage.Add(n + "/" + on);
                    // IN-14: what guests just put down is there in the open scenes only
                    var only = J.A(onlyIn, pageName);
                    if (only != null) { bool here = only.Any(k => k as string == c.sceneKey); if (r.gameObject.activeSelf != here) r.gameObject.SetActive(here); if (!here) absent.Add(on);
                                        if (c.sceneKey == "night" && !here && only.Any(k => k as string == CafeHours.OpenScope)) s.openOnly.Add(r.gameObject); }
                    if (c.sceneKey == "day" && on.StartsWith("Ext_", StringComparison.Ordinal)) dark += CafeDayLamps(r);
                    if (s.glass != null)
                    {
                        var mats = r.sharedMaterials; bool ch = false;
                        for (int i = 0; i < mats.Length; i++)
                        {
                            if (mats[i] == s.glass) { glassAlready++; continue; }       // review C2-B m10: a re-run finds them swapped
                            if (mats[i] != null && IwMaterialBuilder.CleanName(mats[i].name) == CafeGlassName) { mats[i] = s.glass; ch = true; glassSlots++; }
                        }
                        if (ch) r.sharedMaterials = mats;
                    }
                }
            }
            c.Check("cafe: world chunks in the scene", found == names.Count && names.Count > 0, found + "/" + names.Count);
            c.Check("cafe: Int_Walls renderer present (interior faces of the outer walls, review C2-B X1)", intWalls, intWalls ? "Cafe_Shell/Int_Walls" : "missing: rerun cafe_build.py + IwWorldBuilder.BuildAllBatch");
            if (expected != null)
                c.Check("cafe: every exported chunk object has a renderer", missingObjs.Count == 0, missingObjs.Count == 0 ? "all" : string.Join(", ", missingObjs.ToArray()));
            c.Check("cafe: every chunk object has its lightmap page from cafe.json (IN-4)", noPage.Count == 0, noPage.Count == 0 ? scaled + " objects, " + (texels / 1000f).ToString("0") + " thousand texels" : "none for " + string.Join(", ", noPage.ToArray()));
            c.Check("cafe: the rims of the glass balls are outside the bake (FR-495)", rims, CafeGlassRims);
            if (c.sceneKey == "day") c.Check("cafe: no lamp body outside glows by day (R4L-2)", dark >= 3, dark + " of 3 dark (back door, meters, office)");
            c.Log("cafe: chunks " + found + (absent.Count > 0 ? ", not in this scene: " + string.Join(", ", absent.ToArray()) : "") + ", " + stripped +
                  " Small_* colliders removed, " + small + " Small_* objects end at 5.6 to " + CafeSmallDraw + " m, glass slots " + (glassSlots + glassAlready) + " (" + glassSlots + " swapped now, " + glassAlready + " already clear) " +
                  (s.glass != null ? "-> " + CafeGlassMatPath : "(registry glass)"));
        }

        /// <summary>Lamps outside the café that burn in the evening and at night only: over the back door, over the meters, behind the office's blind. By day their
        /// bodies wear the dark state (R4L-2, FR-491): no light belongs to them then. Signs stay lit while the shop is open.</summary>
        static readonly string[] CafeDuskLamps = { "IW_Cafe_LightWarm", "IW_Cafe_LightBack", "IW_Cafe_WindowLit" };
        static int CafeDayLamps(Renderer r)
        {
            var mats = r.sharedMaterials; int n = 0;
            for (int i = 0; i < mats.Length; i++)
            {
                string name = mats[i] != null ? IwMaterialBuilder.CleanName(mats[i].name) : "", lamp = CafeDuskLamps.FirstOrDefault(x => name == x || name == x + IwMaterialBuilder.NightSuffix);
                if (lamp == null) continue;
                var off = CafeRegistryMaterial((lamp == "IW_Cafe_LightBack" ? "IW_Cafe_LightWarm" : lamp) + IwMaterialBuilder.NightSuffix);     // the back lamp's own night state burns
                if (off != null) { mats[i] = off; n++; }
            }
            if (n > 0) r.sharedMaterials = mats;
            return n;
        }

        /// <summary>Metres (at a field of view of 60) from the middle of a Small_* object up to which it is drawn: cups, plates and jars are two or
        /// three pixels then, behind the shop window. So the detail of the room costs the street nothing (critic r1: street views must not grow).</summary>
        const float CafeSmallDraw = 30f;

        /// <summary>The kitchen, the staff room and the yard are behind walls and doors for everybody who stands farther away (FR-352, FR-354).
        /// The lowest quality halves these distances (lodBias 0.5): then they still reach from the middle of a room to its corners.</summary>
        static float CafeSmallEnd(string name) { return name == "Small_Back" ? 6.8f : name == "Small_Staff" ? 5.6f : name == "Small_Yard" ? 13f : CafeSmallDraw; }

        /// <summary>One-level LODGroup that ends a Small_* object at CafeSmallDraw. True when it is in place.</summary>
        static bool CafeSmallDistance(Renderer r)
        {
            var g = r.GetComponent<LODGroup>();
            if (g == null) g = r.gameObject.AddComponent<LODGroup>();
            g.fadeMode = LODFadeMode.None;
            g.SetLODs(new[] { new LOD(0.01f, new[] { r }) });
            g.RecalculateBounds();
            float height = g.size / (2f * CafeSmallEnd(r.name) * Mathf.Tan(30f * Mathf.Deg2Rad));       // share of the picture height at that distance
            g.SetLODs(new[] { new LOD(Mathf.Clamp(height, 0.005f, 0.95f), new[] { r }) });
            return g.size > 0f;
        }

        /// <summary>Gives a renderer the lightmap page that cafe_build.py laid out for it (cafe.json "lightmap": side in texels, surface, uv surface);
        /// Unity gives an object sqrt(surface / uv surface) x resolution x scale texels. Returns the side, 0 when the file has none.</summary>
        static float CafePage(Renderer r, Dictionary<string, object> pages, string name)
        {
            var pg = J.O(pages, name);
            float side = pg != null ? J.F(pg, "side") : 0f, area = pg != null ? J.F(pg, "area") : 0f, uv = pg != null ? J.F(pg, "uv") : 0f;
            if (side <= 0f || area <= 0f || uv <= 0f) return 0f;
            var so = new SerializedObject(r);
            so.FindProperty("m_ScaleInLightmap").floatValue = side / (IwWorldConfig.LightmapResolution * Mathf.Sqrt(area / uv));
            so.ApplyModifiedPropertiesWithoutUndo();
            return side;
        }

        /// <summary>The café's clear glass: Standard, Transparent mode (premultiplied), so the lightmapper and the camera see through it.</summary>
        static Material CafeGlassMaterial(Ctx c)
        {
            var reg = CafeRegistryMaterial(CafeGlassName);
            IwEditorUtil.EnsureFolder(CafeGlassDir);
            var m = AssetDatabase.LoadAssetAtPath<Material>(CafeGlassMatPath);
            bool create = m == null;
            var pane = Shader.Find("IW/InteriorGlass");                             // FR-351: the lit room in its own windows
            if (create) m = new Material(pane); else if (m.shader != pane) m.shader = pane;
            m.name = "Cafe_GlassClear";
            Color col = reg != null && reg.HasProperty("_Color") ? reg.GetColor("_Color") : new Color(0.55f, 0.62f, 0.64f);
            col.a = 0.08f;                                                          // IN-2: at 0.18 the window hid half of the room (and its light) from the street
            m.SetColor("_Color", col);
            m.SetFloat("_Glossiness", 0.95f);
            m.SetFloat("_Metallic", 0f);
            m.SetFloat("_Mode", 3f);
            m.SetFloat("_Mirror", 1f); m.SetFloat("_Lamps", 1f); CafeGlassRoom(m);
            m.SetOverrideTag("RenderType", "Transparent");
            m.SetInt("_SrcBlend", (int)BlendMode.One);
            m.SetInt("_DstBlend", (int)BlendMode.OneMinusSrcAlpha);
            m.SetInt("_ZWrite", 0);
            m.DisableKeyword("_ALPHATEST_ON"); m.DisableKeyword("_ALPHABLEND_ON"); m.EnableKeyword("_ALPHAPREMULTIPLY_ON");
            m.renderQueue = (int)RenderQueue.Transparent;
            if (create) AssetDatabase.CreateAsset(m, CafeGlassMatPath); else EditorUtility.SetDirty(m);
            AssetDatabase.SaveAssets();
            c.Check("cafe: clear glass material", m != null, CafeGlassMatPath + (reg == null ? " (registry " + CafeGlassName + " missing: default colour)" : ""));
            return m;
        }

        // ------------------------------------------------------------------ lights

        static void CafeLight(CafeState s, Dictionary<string, object> d)
        {
            if (d == null || !CafeListed(d, s.c.sceneKey)) return;                      // a baked lamp of the open café only: made for its bake (CafeSecondLight)
            string id = J.S(d, "id");
            bool kept;
            var l = CafeKeptChild<Light>(s, s.lights, "Light_" + id, out kept);
            var go = l.gameObject;
            string key = CafeKey(l);
            CafeSetLamp(l, d, s.c.sceneKey, s.fieldWarnings);
            if (l.lightmapBakeType == LightmapBakeType.Mixed) s.mixed++;
            if (l.lightmapBakeType == LightmapBakeType.Realtime) s.realtime++;
            if (kept && l.lightmapBakeType != LightmapBakeType.Realtime && CafeKey(l) != key) s.bakeChanged.Add(go.name);
            // trigger box for a sensor light (the corridor motion light): an empty trigger the game's sensor logic can use
            var tr = J.O(d, "trigger");
            if (tr != null)
            {
                var z = new GameObject("SensorZone_" + id);
                z.transform.SetParent(s.lights, false);
                z.transform.position = CafeV3(tr, "center");
                z.transform.rotation = Quaternion.Euler(0f, J.F(tr, "yaw"), 0f);
                z.layer = 2;                                     // Ignore Raycast: never in the way of the interaction ray
                var bc = z.AddComponent<BoxCollider>();
                bc.isTrigger = true;
                bc.size = CafeV3(tr, "size");
                CafeId(z, "SensorZone_" + id);
                var ml = z.AddComponent<MotionLight>();               // request R1: on 1.2 s after the player enters, off 20 s after leaving
                ml.target = l;
                s.zones++; s.placed.Add(z.transform);                 // else CafeLeftovers takes it away again when the lamps are from the last run (FR-265)
            }
            s.lightById[id] = l;
            if (l.lightmapBakeType != LightmapBakeType.Baked) CafeNightLamp(s, d, l);
            s.lightsPlaced++;
        }

        /// <summary>One entry of cafe.json "lights" on a Light, with the overrides of a state (scene key, or CafeHours.OpenScope for the bake of the open café).</summary>
        static void CafeSetLamp(Light l, Dictionary<string, object> d, string state, List<string> warnings)
        {
            var go = l.gameObject;
            go.transform.SetPositionAndRotation(CafeV3(d, "pos"), Quaternion.identity);
            l.enabled = true; l.bounceIntensity = 1f;                                    // a kept light may carry a scene override that is gone
            bool spot = J.S(d, "type") == "Spot", area = J.S(d, "type") == "Area";
            l.type = spot ? LightType.Spot : area ? LightType.Rectangle : LightType.Point;
            if (area) { var sz = J.A(d, "size"); l.areaSize = new Vector2(J.F(sz[0]), J.F(sz[1])); }
            if (spot || area)
            {
                var dir = CafeV3(d, "direction");
                if (dir.sqrMagnitude > 1e-6f) go.transform.rotation = Quaternion.LookRotation(dir.normalized, Mathf.Abs(dir.normalized.y) > 0.99f ? Vector3.forward : Vector3.up);
                l.spotAngle = J.F(d, "spotAngle", 50f);
                l.innerSpotAngle = l.spotAngle * Mathf.Clamp01(J.F(d, "inner", 1f));          // below 1: baked with a soft rim (FR-720, IwWorldBuilder.SoftRoomCone); a real-time spot of this pipeline knows no inner angle
            }
            var col = J.Col(J.Get(d, "color"));
            l.color = col ?? Color.white;
            l.range = J.F(d, "range", 3f);
            l.intensity = J.F(d, "intensity", 1f);
            string sh = J.S(d, "shadows", "Soft");
            l.shadows = sh == "Hard" ? LightShadows.Hard : sh == "None" ? LightShadows.None : LightShadows.Soft;
            string mode = J.S(d, "mode", "Baked");
            bool mixed = mode == "Mixed";
            if (l.type != LightType.Rectangle) l.shadowRadius = J.F(d, "radius", 0f);         // baked lamps: the size of the lamp, soft shadow edges (IN-4)
            l.lightmapBakeType = mixed ? LightmapBakeType.Mixed : mode == "Realtime" ? LightmapBakeType.Realtime : LightmapBakeType.Baked;
            // per-scene light overrides (review C1-B): d["night"] = {bounceIntensity, enabled, intensity, range}
            var ov = J.O(d, state);
            if (ov != null)
                foreach (var kv in ov)
                {
                    switch (kv.Key)
                    {
                        case "bounceIntensity": l.bounceIntensity = J.F(kv.Value); break;
                        case "enabled": l.enabled = J.F(kv.Value) > 0.5f || (kv.Value is bool && (bool)kv.Value); break;
                        case "intensity": l.intensity = J.F(kv.Value); break;
                        case "range": l.range = J.F(kv.Value); break;
                        default: warnings.Add(J.S(d, "id") + ": light override '" + kv.Key + "' unknown (" + state + ")"); break;
                    }
                }
        }

        // ------------------------------------------------------------------ static kit placements (props)

        static void CafeProp(CafeState s, Dictionary<string, object> d)
        {
            if (d == null || !CafeInScene(s.c, d)) return;
            string id = J.S(d, "id"), kit = J.S(d, "kit");
            var go = CafeKit(s, s.props, id, kit, CafeV3(d, "pos"), J.F(d, "facing"), J.F(d, "roll"));
            s.propById[id] = go;
            CafeNightSide(s, d, go);
            s.propsPlaced++;
            if (kit == null) return;
            bool roll = kit.StartsWith("Cafe_Roll", StringComparison.Ordinal);
            if (roll || kit.StartsWith("Cafe_Shutter", StringComparison.Ordinal))
            {
                // night shutters are part of the building for that scene: static and lightmapped like the chunks. The front has three curtains and four
                // posts (FR-493), each with its own box: any of them can be up. Their lightmap pages come from cafe_build.py, the side grille's from Unity
                foreach (var t in go.GetComponentsInChildren<Transform>(true))
                    GameObjectUtility.SetStaticEditorFlags(t.gameObject, StaticEditorFlags.ContributeGI | StaticEditorFlags.BatchingStatic | StaticEditorFlags.ReflectionProbeStatic);
                foreach (var r in go.GetComponentsInChildren<MeshRenderer>(true)) r.receiveGI = ReceiveGI.Lightmaps;
                if (roll && !go.GetComponentsInChildren<MeshRenderer>(true).All(r => CafePage(r, s.pages, kit) > 0f)) s.c.Check("cafe: shutter " + id + " has its lightmap page", false, "cafe.json lightmap has no " + kit);
                CafeBox(go, false);
            }
            else if (kit.StartsWith("Cafe_WetStrip", StringComparison.Ordinal))
            {
                // IN-5: a wet floor is the floor: lit by the bake like the tiles round it, not by the light probes above it (they made orange strips)
                foreach (var t in go.GetComponentsInChildren<Transform>(true)) GameObjectUtility.SetStaticEditorFlags(t.gameObject, StaticEditorFlags.ContributeGI | StaticEditorFlags.ReflectionProbeStatic);
                bool paged = true;
                foreach (var r in go.GetComponentsInChildren<MeshRenderer>(true)) { r.receiveGI = ReceiveGI.Lightmaps; r.shadowCastingMode = ShadowCastingMode.Off; paged &= CafePage(r, s.pages, kit) > 0f; }
                if (!paged) s.c.Check("cafe: wet strip " + id + " has its lightmap page", false, "cafe.json lightmap has no " + kit);
            }
            else if (kit.StartsWith("Cafe_Chair", StringComparison.Ordinal))
            {
                // review C2-B m7: the chairs never move in a scene (night ones stand upside down on the tables), so they cast into
                // the bake (ContributeGI) and stay probe-lit (CafeKit set receiveGI = LightProbes): no more floating chairs
                foreach (var t in go.GetComponentsInChildren<Transform>(true))
                    GameObjectUtility.SetStaticEditorFlags(t.gameObject, StaticEditorFlags.ContributeGI | StaticEditorFlags.ReflectionProbeStatic);
                foreach (var r in go.GetComponentsInChildren<MeshRenderer>(true)) r.receiveGI = ReceiveGI.LightProbes;
                CafeBox(go, false);
            }
            else if (kit == "Cafe_ABoard" || kit == "Cafe_CautionSign" || kit.StartsWith("Cafe_Nobori", StringComparison.Ordinal))
                CafeBox(go, false);
            if (kit.StartsWith("Cafe_Nobori", StringComparison.Ordinal) || kit == "Cafe_KoriFlag") Iwatsuki.EditorTools.IwWorldBuilder.CafeCloth(go, kit);      // they move in the wind (FR-381)
            // plaques, wet strips, switch fixtures, wind chime, ice flag: no collider
        }

        // ------------------------------------------------------------------ interactables (CD§7)

        /// <summary>A leaf between two rooms whose faces are two renderers: each takes its light `off` metres before the leaf on its own side (FR-585).</summary>
        static void CafeProbeSides(CafeState s, GameObject go, float off)
        {
            var t = go.transform; int front = 0, back = 0;
            foreach (var r in go.GetComponentsInChildren<MeshRenderer>(true))
            {
                float side = Vector3.Dot(r.bounds.center - t.position, t.forward); string n = side > 0f ? "ProbesBack" : "ProbesFront";
                var a = t.Find(n); if (a == null) { a = new GameObject(n).transform; a.SetParent(t, false); }
                a.position = r.bounds.center + t.forward * ((side > 0f ? off : -off) - side); r.probeAnchor = a;
                if (side > 0f) back++; else front++;
            }
            s.c.Check("cafe: each face of " + go.name + " is lit from its own side (FR-585)", front == 1 && back == 1, front + " front, " + back + " back, " + off.ToString("0.00") + " m before the leaf");
        }

        static void CafeInteractable(CafeState s, Dictionary<string, object> d)
        {
            if (d == null || !CafeInScene(s.c, d)) return;
            string id = J.S(d, "id"), type = J.S(d, "type"), kit = J.S(d, "kit");
            Component main = null;
            GameObject go;
            if (type == "AutoDoor")
            {
                go = new GameObject(id);
                go.transform.SetParent(s.inter, false);
                go.transform.position = CafeV3(d, "sensor");
                var ad = go.AddComponent<AutoDoor>();
                var leaves = new List<Transform>(); var offs = new List<Vector3>();
                int k = 0;
                foreach (var o in J.A(d, "leaves") ?? new List<object>())
                {
                    var lf = J.O(o);
                    var leaf = CafeKit(s, s.inter, id + "_leaf" + (++k), J.S(lf, "kit"), CafeV3(lf, "pos"), J.F(lf, "facing"), 0f);
                    CafeBox(leaf, false);
                    leaves.Add(leaf.transform); offs.Add(CafeV3(lf, "openOffset"));
                }
                ad.leaves = leaves.ToArray(); ad.openOffsets = offs.ToArray();
                ad.radius = J.F(d, "radius", 1.6f); ad.duration = J.F(d, "duration", 0.8f); ad.locked = J.B(d, "locked");
                main = ad;
            }
            else
            {
                go = CafeKit(s, s.inter, id, kit, CafeV3(d, "pos"), J.F(d, "facing"), J.F(d, "roll"));
                Interactable it = null;
                switch (type)
                {
                    case "DoorHinged":
                    {
                        var dh = go.AddComponent<DoorHinged>();
                        dh.openAngle = J.F(d, "openAngle", 90f); dh.locked = J.B(d, "locked"); dh.keyItemId = J.S(d, "keyItemId", "");
                        CafeBox(go, false);
                        it = dh; break;
                    }
                    case "DoorSliding":
                    {
                        var ds = go.AddComponent<DoorSliding>();
                        ds.openOffset = CafeV3(d, "openOffset"); ds.locked = J.B(d, "locked"); ds.keyItemId = J.S(d, "keyItemId", "");
                        CafeBox(go, false);
                        it = ds; break;
                    }
                    case "Drawer":
                    {
                        var dr = go.AddComponent<Drawer>();
                        dr.openOffset = CafeV3(d, "openOffset");
                        CafeBox(go, false);
                        it = dr; break;
                    }
                    case "LightSwitch":
                    {
                        var ls = go.AddComponent<LightSwitch>();
                        var ll = new List<Light>(); var rr = new List<Renderer>();
                        foreach (var o in J.A(d, "lights") ?? new List<object>())
                        {
                            Light l; if (s.lightById.TryGetValue(o as string ?? "", out l)) ll.Add(l);
                            else s.c.Check("cafe: " + id + " light " + o + " exists in " + s.c.sceneKey, false, "missing");
                        }
                        foreach (var o in J.A(d, "fixtures") ?? new List<object>())
                        {
                            GameObject f; if (s.propById.TryGetValue(o as string ?? "", out f)) rr.AddRange(f.GetComponentsInChildren<Renderer>(true));
                            else s.c.Check("cafe: " + id + " fixture " + o + " exists in " + s.c.sceneKey, false, "missing");
                        }
                        ls.lights = ll.ToArray(); ls.emissiveRenderers = rr.ToArray(); ls.on = J.B(d, "on", true);
                        var tg = go.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "Toggle");
                        if (tg != null) ls.toggle = tg;
                        CafeBox(go, true, CafeMinTrigger);
                        it = ls; break;
                    }
                    case "PickupItem":
                    {
                        var pi = go.AddComponent<PickupItem>();
                        pi.itemId = J.S(d, "itemId", ""); pi.inspectFirst = J.B(d, "inspectFirst", true);
                        CafeBox(go, true, CafeMinTrigger);
                        it = pi; break;
                    }
                    case "Inspectable":
                    {
                        var ins = go.AddComponent<Inspectable>();
                        ins.title = J.S(d, "title", ""); ins.transcript = J.S(d, "transcript", "");
                        ins.canKeep = J.B(d, "canKeep"); ins.itemId = J.S(d, "itemId", "");
                        CafeBox(go, true, CafeMinTrigger);
                        it = ins; break;
                    }
                    case "SavePoint":
                    {
                        var sp = go.AddComponent<SavePoint>();
                        sp.placeName = J.S(d, "placeName", "Café staff room");
                        CafeBox(go, false);
                        it = sp; break;
                    }
                    default:
                        s.c.Check("cafe: " + id + " type known", false, type);
                        break;
                }
                if (it != null)
                {
                    it.verb = J.S(d, "verb", "Use");
                    if (J.Has(d, "lockedPrompt")) it.lockedPrompt = J.S(d, "lockedPrompt");
                    if (J.Has(d, "holdToUse")) it.holdToUse = J.B(d, "holdToUse");
                }
                main = it;
            }
            CafeId(go, id);
            if (J.B(d, "inBake"))                                                       // FR-492: shut in the bake (it moves all the same: only this flag, no batching)
                foreach (var r in go.GetComponentsInChildren<MeshRenderer>(true)) GameObjectUtility.SetStaticEditorFlags(r.gameObject, StaticEditorFlags.ContributeGI);
            if (J.Has(d, "probeSides")) CafeProbeSides(s, go, J.F(d, "probeSides"));
            // generic component fields for every scene (e.g. the staff door's swingBothWays, review C1-B), then the scene overrides
            var fields = J.O(d, "fields");
            if (fields != null && main != null)
                foreach (var kv in fields)
                    if (!CafeSetField(main, kv.Key, kv.Value))
                        s.fieldWarnings.Add(id + ": " + main.GetType().Name + " has no field '" + kv.Key + "' (fields skipped)");
            CafeOverrides(s, d, main);
            CafeNightSide(s, d, go); CafeNightThing(s, d, type, go);
            s.interactables++;
        }

        // ------------------------------------------------------------------ probes

        static void CafeProbes(CafeState s, Dictionary<string, object> doc)
        {
            int rp = 0;
            foreach (var o in J.A(doc, "reflectionProbes") ?? new List<object>())
            {
                var d = J.O(o);
                bool kept;
                var p = CafeKeptChild<ReflectionProbe>(s, s.probes, "ReflectionProbe_" + J.S(d, "id"), out kept);
                var go = p.gameObject;
                string key = CafeKey(p);
                go.transform.position = CafeV3(d, "pos");
                p.mode = ReflectionProbeMode.Baked;
                p.size = CafeV3(d, "boxSize");
                p.center = CafeV3(d, "boxCenter") - go.transform.position;
                p.boxProjection = J.B(d, "boxProjection");
                p.resolution = J.I(d, "resolution", 128);
                p.importance = 2;                 // above the world's large probe
                p.blendDistance = 0.5f;
                if (kept && CafeKey(p) != key) s.bakeChanged.Add(go.name);
                rp++;
            }
            var pts = new List<Vector3>();
            foreach (var o in J.A(doc, "lightProbes") ?? new List<object>()) { var v = J.V3(o); if (v.HasValue) pts.Add(v.Value); }
            bool keptGroup;
            CafeKeptChild<LightProbeGroup>(s, s.probes, "LightProbes_Cafe", out keptGroup).probePositions = pts.ToArray();
            s.c.Log("cafe: " + rp + " reflection probes, " + pts.Count + " light probes");
        }

        // ------------------------------------------------------------------ checks

        static void CafeChecks(CafeState s, Dictionary<string, object> doc)
        {
            var c = s.c;
            c.Check("cafe: kit models found", s.missingKits.Count == 0, s.missingKits.Count == 0 ? "all" : string.Join(", ", s.missingKits.ToArray()));
            c.Check("cafe: registry materials found", s.missingMats.Count == 0, s.missingMats.Count == 0 ? "all" : string.Join(", ", s.missingMats.ToArray()) + " (IwMaterialBuilder.Build after cafe_build.py)");
            foreach (var w in s.fieldWarnings) c.Warn("cafe: " + w);
            if (s.bakeChanged.Count > 0) c.Warn("cafe: " + s.bakeChanged.Count + " baked objects changed since the last assembly, the bake still shows the old ones: re-bake (" + string.Join(", ", s.bakeChanged.ToArray()) + ")");

            // persistent ids unique in the scene
            var ids = UnityEngine.Object.FindObjectsByType<GamePersistentId>(FindObjectsInactive.Include, FindObjectsSortMode.None).Select(p => p.id).ToList();
            var dup = ids.GroupBy(x => x).Where(g => g.Count() > 1).Select(g => g.Key).ToList();
            c.Check("cafe: persistent ids unique", dup.Count == 0, dup.Count == 0 ? ids.Count + " ids" : string.Join(", ", dup.ToArray()));

            // Mixed lights: at most 3 in the café, at most 4 overlapping anywhere (CLAUDE.md lighting)
            c.Check("cafe: Mixed lights in the café <= " + CafeMaxMixedInside, s.mixed <= CafeMaxMixedInside, s.mixed);
            var mixedAll = UnityEngine.Object.FindObjectsByType<Light>(FindObjectsInactive.Exclude, FindObjectsSortMode.None)
                .Where(l => l.enabled && l.lightmapBakeType == LightmapBakeType.Mixed && l.type != LightType.Directional).ToList();
            Vector3 at;
            int overlap = IwWorldBuilder.MaxBoxOverlap(mixedAll, out at);
            c.Check("cafe: Mixed lights overlapping (scene, incl. the café) <= 4", overlap <= 4, overlap + " at " + at.ToString("F1") + " (" + mixedAll.Count + " Mixed)");

            int saves = s.root.GetComponentsInChildren<SavePoint>(true).Length;
            c.Check("cafe: one save point (cafe_save_bench)", saves == 1, saves);
            var noCol = s.inter.GetComponentsInChildren<Interactable>(true).Where(i => i.GetComponent<Collider>() == null).Select(i => i.name).ToList();
            c.Check("cafe: every interactable has a collider", noCol.Count == 0, noCol.Count == 0 ? "all" : string.Join(", ", noCol.ToArray()));
            int expectedInter = (J.A(doc, "interactables") ?? new List<object>()).Count(o => CafeInScene(c, J.O(o)));
            c.Check("cafe: interactables built (" + c.sceneKey + ")", s.interactables == expectedInter && expectedInter > 0, s.interactables + "/" + expectedInter);
            var switches = s.inter.GetComponentsInChildren<LightSwitch>(true);
            c.Check("cafe: light switches wired", switches.Length == 3 && switches.All(w => w.lights.Length > 0 && w.emissiveRenderers.Length > 0),
                    switches.Length + " switches, lights " + string.Join("/", switches.Select(w => w.lights.Length.ToString()).ToArray()));
            if (c.night)
            {
                var chairsUp = s.props.Cast<Transform>().Count(t => t.name.StartsWith("chair_", StringComparison.Ordinal) && t.name.EndsWith("_night", StringComparison.Ordinal));
                int curtains = s.propById.Keys.Count(k => k.StartsWith("shutter_front_", StringComparison.Ordinal)), posts = s.propById.Keys.Count(k => k.StartsWith("shutter_post_", StringComparison.Ordinal));
                c.Check("cafe: night dressing (chairs up, shutters, wet floor)", chairsUp > 0 && curtains == 3 && posts == 4 && s.propById.ContainsKey("shutter_side") && s.propById.ContainsKey("caution"),
                        chairsUp + " chairs up, " + curtains + " curtains, " + posts + " posts");
            }
            Light sensor;
            c.Check("cafe: corridor sensor light (Realtime, id cafe_corr_sensor)", s.lightById.TryGetValue("cafe_corr_sensor", out sensor) &&
                    sensor.lightmapBakeType == LightmapBakeType.Realtime, s.realtime + " Realtime, " + s.zones + " sensor zone(s)");
            if (c.night)
            {
                var litSwitches = switches.Count(w => w.on);
                c.Check("cafe: night starts dark (switches off)", litSwitches == 0, litSwitches + " switches on");
            }
            c.Log("cafe: " + s.interactables + " interactables, " + s.propsPlaced + " props, " + s.lightsPlaced + " lights (" + s.mixed + " Mixed, " + s.realtime + " Realtime), " +
                  s.nightSwaps + " night material slots, scene " + c.sceneKey + " under " + c.root.name + "/" + CafeRootName +
                  " (light intensities are first values: tune in the bake)");
        }
    }
}
