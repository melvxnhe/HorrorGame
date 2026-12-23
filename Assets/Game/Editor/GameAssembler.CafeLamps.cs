// GameAssembler.CafeLamps.cs  -  the pictures of the café's lamps in polished things and window glass (graphics loop r2, FR-350, FR-351):
// cafe.json "lampImages" -> GameRuntime/Cafe/LampImages (IwRoomLamps), and the clear glass of windows, doors and screens (IW/InteriorGlass).
using System;
using System.Collections.Generic;
using System.Linq;
using Iwatsuki;
using Iwatsuki.EditorTools;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using J = Iwatsuki.EditorTools.IwJson;

namespace Game.EditorTools
{
    public static partial class GameAssembler
    {
        const string CafeLampImagesName = "LampImages", CafeLampBodies = "Int_Lamps", CafeGlassRims = "Small_Rims";

        /// <summary>The table of lamp bodies. After the lights (a lamp follows its switch) and before CafeNight (which takes it to the café's hours).</summary>
        static IwRoomLamps CafeLampImages(CafeState s, Dictionary<string, object> doc)
        {
            var list = J.A(doc, "lampImages"); var frame = J.A(doc, "lampFrame");
            if (list == null || frame == null || frame.Count != 4) { s.c.Check("cafe: lamps for the reflections", false, "cafe.json has no lampImages / lampFrame (run Tools/world/cafe/cafe_build.py)"); return null; }
            var go = new GameObject(CafeLampImagesName); go.transform.SetParent(s.root, false);
            var m = go.AddComponent<IwRoomLamps>();
            m.frame = new Vector4(Convert.ToSingle(frame[0]), Convert.ToSingle(frame[1]), Convert.ToSingle(frame[2]), Convert.ToSingle(frame[3]));
            bool night = s.c.sceneKey == NightKey; var lost = new List<string>(); var lamps = new List<IwRoomLamps.Lamp>();
            foreach (var o in list)
            {
                var d = J.O(o); bool open = CafeListed(d, night ? CafeHours.OpenScope : s.c.sceneKey), closed = night && CafeListed(d, NightKey);
                if (!open && !closed) continue;
                var col = J.A(d, "color"); var b = J.A(d, "box"); float cone = J.F(d, "cone", 180f);
                var l = new IwRoomLamps.Lamp
                {
                    name = J.S(d, "id"), at = CafeV3(d, "pos"), radius = J.F(d, "radius", 0.05f), tube = J.Has(d, "tube") ? CafeV3(d, "tube") : Vector3.zero,
                    cone = cone < 180f ? Mathf.Cos(cone * 0.5f * Mathf.Deg2Rad) : -1f, color = new Color(Convert.ToSingle(col[0]), Convert.ToSingle(col[1]), Convert.ToSingle(col[2])),
                    box = new Vector4(Convert.ToSingle(b[0]), Convert.ToSingle(b[1]), Convert.ToSingle(b[2]), Convert.ToSingle(b[3])), open = open, closed = closed,
                };
                string follow = J.S(d, "follow");
                if (!string.IsNullOrEmpty(follow) && !s.lightById.TryGetValue(follow, out l.follow)) lost.Add(l.name + " -> " + follow);
                lamps.Add(l);
            }
            m.lamps = lamps.ToArray(); m.open = !night; m.openLook = night ? J.F(doc, "lampLate", 1f) : s.c.sceneKey == "day" ? J.F(doc, "lampDay", 1f) : 1f; m.Refresh();
            int inOpen = lamps.Count(l => l.open), inClosed = lamps.Count(l => l.closed);
            s.c.Check("cafe: lamps for the reflections (at most " + IwRoomLamps.Most + ", FR-350)", lost.Count == 0 && inOpen > 0 && inOpen <= IwRoomLamps.Most && inClosed <= IwRoomLamps.Most,
                      inOpen + " in the open café" + (night ? ", " + inClosed + " in the closed one" : "") + ", " + lamps.Count(l => l.follow != null) + " follow a switch" + (lost.Count > 0 ? "; no light: " + string.Join(", ", lost.ToArray()) : ""));
            return m;
        }

        /// <summary>The corridor's sensor lamp has a body ("fixture" of its light in cafe.json): it goes on and off with the light (R4L-1, FR-490). After the props,
        /// which bring the body. In a scene that starts with the light on nothing is swapped.</summary>
        static void CafeSensorBodies(CafeState s, Dictionary<string, object> doc)
        {
            int wired = 0; var bad = new List<string>();
            foreach (var o in J.A(doc, "lights") ?? new List<object>())
            {
                var d = J.O(o); if (d == null || !CafeListed(d, s.c.sceneKey) || J.O(d, "trigger") == null) continue;
                string id = J.S(d, "id"), fixture = J.S(d, "fixture", ""); Light l; GameObject f;
                var zone = s.lights.Find("SensorZone_" + id); var ml = zone != null ? zone.GetComponent<MotionLight>() : null;
                if (ml == null || !s.lightById.TryGetValue(id, out l) || !s.propById.TryGetValue(fixture, out f)) { bad.Add(id + " -> " + fixture); continue; }
                foreach (var r in f.GetComponentsInChildren<Renderer>(true))
                {
                    var mats = r.sharedMaterials;
                    for (int i = 0; i < mats.Length; i++)
                    {
                        string n = mats[i] != null ? IwMaterialBuilder.CleanName(mats[i].name) : "";
                        foreach (var suffix in new[] { IwMaterialBuilder.NightSuffix, CafeLateSuffix }) if (n.EndsWith(suffix, StringComparison.Ordinal)) n = n.Substring(0, n.Length - suffix.Length);
                        var dark = CafeRegistryMaterial(n + IwMaterialBuilder.NightSuffix); if (dark == null) continue;      // the one slot that is dark while the lamp is off
                        ml.body = r; ml.bodySlot = i; ml.bodyDark = dark;
                        ml.bodyLit = s.c.night ? CafeRegistryMaterial(n + CafeLateSuffix) : CafeRegistryMaterial(n);
                    }
                }
                if (ml.body == null || ml.bodyLit == null || !ml.bodyLit.IsKeywordEnabled("_EMISSION")) bad.Add(id + ": no lit material on " + fixture); else wired++;
            }
            s.c.Check("cafe: a lamp with a sensor is seen to burn (R4L-1)", bad.Count == 0 && wired == s.zones, bad.Count == 0 ? wired + " of " + s.zones : string.Join(", ", bad.ToArray()));
        }

        /// <summary>Gives the clear glass the room it hangs in (the box the registry gives the polished stone).</summary>
        static void CafeGlassRoom(Material m)
        {
            var stone = CafeRegistryMaterial("IW_Cafe_StoneBlack");
            foreach (var p in new[] { "_RoomCentre", "_RoomHalf", "_RoomAxis" }) if (stone != null && stone.HasProperty(p)) m.SetVector(p, stone.GetVector(p));
        }
    }
}
