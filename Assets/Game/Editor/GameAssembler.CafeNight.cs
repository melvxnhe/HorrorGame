// GameAssembler.CafeNight.cs  -  the two cafés of the night scene (package CN, FR-260..FR-265): closed and dark (cafe.json scene state "night", as
// the scene is saved) and open until 22:00 (state "night_open": the evening's room with the lamps of a night picture). This file collects what
// differs while GameAssembler.Cafe builds the café, puts it on GameRuntime/Cafe/Hours (CafeHours, which shows one of the two in the game), and
// tells IwWorldBuilder how to bake the open one first (CafeSecondLight). Baked lamps of the open café only are not in the saved scene: a baked
// lamp without bake output is drawn as a run-time light; they exist during the bake of the open café alone.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using Iwatsuki;
using Iwatsuki.EditorTools;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using J = Iwatsuki.EditorTools.IwJson;

namespace Game.EditorTools
{
    public static partial class GameAssembler
    {
        public const string CafeHoursName = "Hours", CafeLateSuffix = "_Late", CafeOpenState = "Open";
        const string NightKey = "night";
        const float CafePlantRange = 30f;                    // metres: as far as the light of the windows reaches a weed

        /// <summary>The café is open at some time of the night town (CafeHours.ClosesAt).</summary>
        public static bool CafeOpensAtNight { get { return CafeHours.OpenAt(GameScenes.NightFrom); } }
        public static string CafeOpenLightPath { get { return IwWorldBuilder.SecondLightPath(IwWorldConfig.Night.sceneName, CafeOpenState); } }

        // ------------------------------------------------------------------ collected by the café steps

        static void CafeNightSide(CafeState s, Dictionary<string, object> d, GameObject go)
        {
            if (s.c.sceneKey != NightKey) return;
            bool closed = CafeListed(d, NightKey), open = CafeListed(d, CafeHours.OpenScope);
            if (closed && !open) s.closedOnly.Add(go);
            if (open && !closed) { s.openOnly.Add(go); go.SetActive(false); }
        }

        static void CafeNightLamp(CafeState s, Dictionary<string, object> d, Light l)
        {
            if (s.c.sceneKey != NightKey) return;
            var ov = J.O(d, CafeHours.OpenScope);
            s.lamps.Add(new CafeHours.Lamp { light = l, closed = l.intensity, closedOn = l.enabled, open = J.F(ov, "intensity", J.F(d, "intensity", 1f)), openOn = J.B(ov, "enabled", true) });
        }

        /// <summary>A thing with a state that stands in both cafés: its start state in each where cafe.json gives it one. Things to take or to read stay
        /// one and the same thing over closing time.</summary>
        static void CafeNightThing(CafeState s, Dictionary<string, object> d, string type, GameObject go)
        {
            if (s.c.sceneKey != NightKey || !CafeListed(d, NightKey) || !CafeListed(d, CafeHours.OpenScope)) return;
            string field = type == "AutoDoor" ? "locked" : type == "Drawer" ? "startOpen" : type == "LightSwitch" ? "on" : null;
            if (field == null && type != "DoorHinged" && type != "DoorSliding") return;
            var t = new CafeHours.Thing { id = go.GetComponent<GamePersistentId>() };
            var a = J.O(d, NightKey); var b = J.O(d, CafeHours.OpenScope);
            if (field != null && (J.Has(a, field) || J.Has(b, field)))
            {
                bool usual = J.B(d, field, field == "on");
                Func<Dictionary<string, object>, string> state = o => (type == "AutoDoor" ? "l=" : type == "Drawer" ? "o=" : "on=") + InteractionUtil.B(J.B(o, field, usual));
                t.closed = state(a); t.open = state(b);
            }
            s.things.Add(t);
        }

        // ------------------------------------------------------------------ the component

        static void CafeNight(CafeState s, Dictionary<string, object> doc)
        {
            if (s.c.sceneKey != NightKey) return;
            var c = s.c;
            var go = new GameObject(CafeHoursName); go.transform.SetParent(s.root, false); CafeId(go, CafeHours.Id);
            var h = go.AddComponent<CafeHours>();
            h.closedOnly = s.closedOnly.ToArray(); h.openOnly = s.openOnly.ToArray();
            h.lamps = s.lamps.ToArray(); h.things = s.things.ToArray();
            h.probes = s.probes.GetComponentsInChildren<ReflectionProbe>(true); h.lampImages = s.lampImages;
            h.switches = s.inter.GetComponentsInChildren<LightSwitch>(true);
            h.sensors = s.lights.GetComponentsInChildren<MotionLight>(true);
            CafeZoneToHours(s);
            h.plants = UnityEngine.Object.FindObjectsByType<LightProbeProxyVolume>(FindObjectsInactive.Include, FindObjectsSortMode.None).Where(v => { var r = v.GetComponent<Renderer>(); return r != null && r.bounds.SqrDistance(h.zone.transform.position) < CafePlantRange * CafePlantRange; })
                .OrderBy(v => IwEditorUtil.PathOf(v.transform), StringComparer.Ordinal).ToArray();

            // lit things: "<Name>_Late" of the registry where there is one; else what the closed café wears
            var slots = new List<CafeHours.Slot>(); int direct = 0;
            var only = new HashSet<Renderer>(s.openOnly.SelectMany(g => g.GetComponentsInChildren<Renderer>(true)));
            foreach (var r in s.chunkRenderers.Concat(s.root.GetComponentsInChildren<Renderer>(true)))
            {
                var mats = r.sharedMaterials; bool changed = false;
                for (int i = 0; i < mats.Length; i++)
                {
                    if (mats[i] == null) continue;
                    string n = IwMaterialBuilder.CleanName(mats[i].name);
                    foreach (var suffix in new[] { IwMaterialBuilder.NightSuffix, CafeLateSuffix }) if (n.EndsWith(suffix, StringComparison.Ordinal)) n = n.Substring(0, n.Length - suffix.Length);
                    var late = CafeRegistryMaterial(n + CafeLateSuffix); if (late == null) continue;
                    if (only.Contains(r)) { if (mats[i] != late) { mats[i] = late; changed = true; } direct++; }
                    else slots.Add(new CafeHours.Slot { renderer = r, index = i, closed = mats[i], open = late });
                }
                if (changed) r.sharedMaterials = mats;
            }
            h.slots = slots.ToArray();
            var outside = CafeMirroredOutside(h);
            foreach (var r in outside) { r.reflectionProbeUsage = ReflectionProbeUsage.Off; if (PrefabUtility.IsPartOfPrefabInstance(r)) PrefabUtility.RecordPrefabInstancePropertyModifications(r); }
            c.Check("cafe: nothing outside takes the reflection of the lit room (FR-266)", CafeMirroredOutside(h).Count == 0, outside.Count + " ground cells and houses changed" + (outside.Count > 0 ? ": " + string.Join(", ", outside.Take(4).Select(r => r.name).ToArray()) : ""));
            h.openLight = AssetDatabase.LoadAssetAtPath<IwLightState>(CafeOpenLightPath);

            c.Check("cafe: the night scene has the open café too (FR-261)", h.closedOnly.Length > 0 && h.openOnly.Length > 0 && slots.Count > 0 && h.zone != null && h.probes.Length > 0 && h.things.All(t => t.id != null),
                    h.closedOnly.Length + " things of the closed café, " + h.openOnly.Length + " of the open one, " + slots.Count + " + " + direct + " lit materials, " + h.lamps.Length + " lamps, " + h.things.Length + " doors, drawers and switches");
            // runtime cost: the open café may not have more lamps with shadows than the evening's (3 Mixed switch lamps and the corridor sensor)
            int shadows = h.lamps.Count(l => l.openOn && l.light.shadows != LightShadows.None);
            c.Check("cafe: no run-time light in the open café that the closed one has not", h.lamps.Length == s.mixed + s.realtime, h.lamps.Length + " lamps not only baked, " + shadows + " of them lit with shadows");
            if (!CafeOpensAtNight) { c.Log("cafe: closed all night (CafeHours.ClosesAt)"); return; }
            if (h.openLight == null) c.Warn("cafe: no baked light for the open café yet (" + CafeOpenLightPath + "): IwWorldBuilder.BakeNightBatch");
            else if (h.openLight.source != CafeOpenSource(doc)) c.Warn("cafe: the lamps of the open café changed since its bake: IwWorldBuilder.BakeNightBatch");
        }

        /// <summary>Fixed things of the town that take the café's reflection pictures: a renderer takes every reflection probe whose box its bounds touch, and a
        /// cell of the ground or the merged houses of the backdrop (338 m wide) reach into the café's. The lit room gave all of such an object a warm tint,
        /// houses 150 m away too. Without a probe they mirror what the rest of the town does at night: nothing (IwTimeSet.reflectionIntensity 0).</summary>
        public static List<MeshRenderer> CafeMirroredOutside(CafeHours h)
        {
            var boxes = h.probes.Where(p => p != null).Select(p => { var b = p.bounds; b.Expand(p.blendDistance * 2f); return b; }).ToArray(); var cafe = h.transform.parent;
            return UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include, FindObjectsSortMode.None)
                .Where(r => r.reflectionProbeUsage != ReflectionProbeUsage.Off && !r.transform.IsChildOf(cafe) && !r.name.StartsWith("Cafe_", StringComparison.Ordinal) &&
                            (r.transform.parent == null || !r.transform.parent.name.StartsWith("Cafe_", StringComparison.Ordinal)) &&
                            GameObjectUtility.AreStaticEditorFlagsSet(r.gameObject, StaticEditorFlags.BatchingStatic) && boxes.Any(b => b.Intersects(r.bounds)))
                .OrderBy(r => IwEditorUtil.PathOf(r.transform), StringComparer.Ordinal).ToList();
        }

        /// <summary>The indoor zone is built again by PatchCafeIndoorZoneBatch, so the café's hours take it from here.</summary>
        static void CafeZoneToHours(CafeState s)
        {
            var h = s.root.GetComponentInChildren<CafeHours>(true); if (h == null) return;
            h.zone = s.root.GetComponentInChildren<IwIndoorZone>(true);
            h.openOnly = h.openOnly.Concat(s.openOnly).Where(g => g != null).Distinct().ToArray();
        }

        /// <summary>What the light of the open café is made from: its lamps, and the glow of its lit things.</summary>
        static string CafeOpenSource(Dictionary<string, object> doc)
        {
            var b = new StringBuilder();
            foreach (var o in J.A(doc, "lights") ?? new List<object>())
            {
                var d = J.O(o); if (d == null || !CafeListed(d, CafeHours.OpenScope)) continue;
                CafeText(b, d.Where(kv => kv.Key != "note" && kv.Key != NightKey && kv.Key != "day" && kv.Key != "evening" && kv.Key != "scenes").OrderBy(kv => kv.Key, StringComparer.Ordinal).ToDictionary(kv => kv.Key, kv => kv.Value));
            }
            using (var sha = SHA1.Create()) return string.Concat(sha.ComputeHash(Encoding.UTF8.GetBytes(b.ToString())).Take(10).Select(x => x.ToString("x2")).ToArray());
        }
        static void CafeText(StringBuilder b, object o)
        {
            var d = o as Dictionary<string, object>; var l = o as List<object>;
            if (d != null) foreach (var kv in d.OrderBy(kv => kv.Key, StringComparer.Ordinal)) { b.Append(kv.Key).Append(':'); CafeText(b, kv.Value); }
            else if (l != null) foreach (var x in l) CafeText(b, x);
            else b.Append(Convert.ToString(o, System.Globalization.CultureInfo.InvariantCulture)).Append(';');
        }

        // ------------------------------------------------------------------ the bake of the open café

        [InitializeOnLoadMethod]
        static void RegisterCafeSecondLight() { IwWorldBuilder.SecondLight = CafeSecondLight; }

        /// <summary>The open café as the second state of the night scene's bake; null for the other scenes, for a scene without the game and when the café is closed
        /// all night.</summary>
        static IwWorldBuilder.SecondState CafeSecondLight(IwTimeSet ts, Scene scene)
        {
            if (!ts.night || !CafeOpensAtNight || KeyOf(scene.path) != NightKey) return null;
            var h = scene.GetRootGameObjects().Select(g => g.GetComponentInChildren<CafeHours>(true)).FirstOrDefault(x => x != null);
            if (h == null) { Debug.LogWarning("FTF-CHECK WARN cafe: the night scene has no CafeHours, only the closed café is baked (assemble the scene, then bake again)"); return null; }
            var doc = J.O(J.Parse(File.ReadAllText(CafeContentPath)));
            var lights = h.transform.parent.Find(CafeLightsName);
            var made = new List<GameObject>(); var places = new Dictionary<Transform, Vector3>(); var warnings = new List<string>();

            Action<string> lamps = state =>                                                  // baked and mixed lamps of one state
            {
                foreach (var g in made) if (g != null) UnityEngine.Object.DestroyImmediate(g);
                made.Clear();
                foreach (var o in J.A(doc, "lights") ?? new List<object>())
                {
                    var d = J.O(o); if (d == null || J.S(d, "mode", "Baked") == "Realtime") continue;
                    string id = "Light_" + J.S(d, "id"); var t = lights.Find(id); bool here = CafeListed(d, state);
                    if (t == null)
                    {
                        if (!here) continue;
                        var g = new GameObject(id + CafeLateSuffix); g.transform.SetParent(lights, false); made.Add(g);
                        CafeSetLamp(g.AddComponent<Light>(), d, state, warnings);
                    }
                    else { if (here) CafeSetLamp(t.GetComponent<Light>(), d, state, warnings); t.gameObject.SetActive(here); }
                }
            };
            Action back = () => { foreach (var kv in places) kv.Key.position = kv.Value; places.Clear(); };
            Action<GameObject[]> down = things =>                                            // on the pages in both bakes, in the picture of one
            {
                foreach (var g in things)
                {
                    if (g == null || !Lightmapped(g.transform)) continue;
                    places[g.transform] = g.transform.position; g.transform.position += Vector3.down * IwWorldBuilder.SecondLightDepth; g.SetActive(true);
                }
            };
            return new IwWorldBuilder.SecondState
            {
                name = CafeOpenState, source = CafeOpenSource(doc), probes = h.probes,
                enter = open =>
                {
                    back(); lamps(open ? CafeHours.OpenScope : NightKey); h.Dress(open); down(open ? h.closedOnly : h.openOnly);
                    Debug.Log("FTF-BAKE café " + (open ? "open" : "closed") + ": " + lights.GetComponentsInChildren<Light>().Count(l => l.enabled) + " lamps, " + places.Count + " things out of the way" + (warnings.Count > 0 ? ", " + string.Join("; ", warnings.Distinct().ToArray()) : ""));
                },
                leave = () => { back(); lamps(NightKey); h.Dress(false); },
                made = a => { h.openLight = a; EditorUtility.SetDirty(h); },
            };
        }

        /// <summary>Edit-mode pictures and tests: the open or the closed café in the open night scene, with its baked light. The scene is not to be saved after it.</summary>
        public static CafeHours ShowCafe(bool open)
        {
            var h = UnityEngine.Object.FindFirstObjectByType<CafeHours>(FindObjectsInactive.Include);
            if (h != null) h.Show(open, true);
            return h;
        }
    }
}
