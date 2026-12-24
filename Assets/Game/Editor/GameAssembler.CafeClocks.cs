// GameAssembler.CafeClocks.cs  -  the hands of the café's wall clocks (critics' round 5, C5D-6; DECISIONS FR-633, FR-634). Case and face are in the chunks
// (cafe_shapes.wall_clock); cafe.json "clocks" says where the middle of each face is and which way it looks. Here two thin bars per face are put under
// GameRuntime/Cafe/Clocks, and one Game.StationClock turns them to the game's clock when its minute changes: in the evening, by day, in the open and in the
// closed café of the night. In edit mode no clock runs: the saved scene and the captures show the time their light belongs to (CafeClockTime).
using System;
using System.Collections.Generic;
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
        public const string CafeClocksName = "Clocks";
        const string CafeHandMatPath = CafeGlassDir + "/Cafe_ClockHand.mat";
        const float CafeHandSpan = 0.24f;                    // metres: the hands of one clock as a thing that ends at its `drawTo` distance

        /// <summary>The time a picture without a running clock shows: 18:40, 10:00, 22:30 (as the phone in the captures), and 20:30 in the open café of the night.</summary>
        public static float CafeClockTime(string sceneKey, bool openAtNight)
        {
            return sceneKey == "night" ? (openAtNight ? 20 * 60 + 30 : 22 * 60 + 30) : sceneKey == "day" ? 10 * 60 : 18 * 60 + 40;
        }

        static void CafeClocks(CafeState s, Dictionary<string, object> doc)
        {
            var list = J.A(doc, "clocks") ?? new List<object>();
            var black = CafeHandMaterial(); var clock = CafeClockHands(CafeGroup(s.root, CafeClocksName), list, black);
            float now = CafeClockTime(s.c.sceneKey, false); clock.Show(now);
            s.c.Check("cafe: the wall clocks have hands and show the game's time (C5D-6)", clock.hour.Length >= 4 && black != null && CafeClocksRead(clock).All(m => m == (int)now % 720),
                      clock.hour.Length + " clocks, " + string.Join(", ", CafeClocksRead(clock).Select(m => m < 0 ? "hands disagree" : m / 60 + ":" + (m % 60).ToString("00")).ToArray()));
        }

        /// <summary>
        /// Matt black without highlights or reflections. The black plastic of the café will not do: the light probe beside the bar's clock is brighter than the wall
        /// there, so the plastic mirrors the lit room before a face in the shade; the hands were 20 of 255 and the face about 26, no time to be read.
        /// </summary>
        static Material CafeHandMaterial()
        {
            IwEditorUtil.EnsureFolder(CafeGlassDir);
            var m = AssetDatabase.LoadAssetAtPath<Material>(CafeHandMatPath); bool create = m == null;
            if (create) m = new Material(Shader.Find("Standard"));
            m.name = "Cafe_ClockHand"; m.SetColor("_Color", new Color(0.02f, 0.02f, 0.02f)); m.SetFloat("_Glossiness", 0f); m.SetFloat("_Metallic", 0f);
            m.SetFloat("_SpecularHighlights", 0f); m.EnableKeyword("_SPECULARHIGHLIGHTS_OFF");
            m.SetFloat("_GlossyReflections", 0f); m.EnableKeyword("_GLOSSYREFLECTIONS_OFF");
            if (create) AssetDatabase.CreateAsset(m, CafeHandMatPath); else EditorUtility.SetDirty(m);
            AssetDatabase.SaveAssets();
            return m;
        }

        /// <summary>One face per entry, seen from its local -z with 12 at local up as in the stations, two bars before it. The pin they turn on is part of the chunk.</summary>
        public static StationClock CafeClockHands(Transform holder, List<object> entries, Material black)
        {
            var clock = holder.gameObject.AddComponent<StationClock>(); var hour = new List<Transform>(); var minute = new List<Transform>();
            foreach (var o in entries)
            {
                var d = J.O(o); float r = J.F(d, "face", 0.14f);
                var face = CafeGroup(holder, J.S(d, "id")); face.SetPositionAndRotation(CafeV3(d, "pos"), Quaternion.Euler(0f, IwWorldConfig.KitRootYaw(J.F(d, "facing")), 0f));
                hour.Add(CafeClockHand(face, "Hour", 0.56f * r, 0.075f * r, 0.17f * r, 0.0055f, black));
                minute.Add(CafeClockHand(face, "Minute", 0.80f * r, 0.05f * r, 0.17f * r, 0.0085f, black));
                var g = face.gameObject.AddComponent<LODGroup>(); g.fadeMode = LODFadeMode.None;
                float share = CafeHandSpan / (2f * J.F(d, "drawTo", 10f) * Mathf.Tan(30f * Mathf.Deg2Rad));        // of the picture's height at that distance
                g.SetLODs(new[] { new LOD(Mathf.Clamp(share, 0.005f, 0.95f), face.GetComponentsInChildren<Renderer>(true)) });
                g.localReferencePoint = Vector3.zero; g.size = CafeHandSpan;
            }
            clock.hour = hour.ToArray(); clock.minute = minute.ToArray();
            return clock;
        }

        static Transform CafeClockHand(Transform face, string name, float length, float width, float tail, float before, Material mat)
        {
            var pivot = CafeGroup(face, name); var bar = CafeGroup(pivot, "Bar");
            bar.localPosition = new Vector3(0f, (length - tail) * 0.5f, -before); bar.localScale = new Vector3(width, length + tail, 0.0014f);
            bar.gameObject.AddComponent<MeshFilter>().sharedMesh = Resources.GetBuiltinResource<Mesh>("Cube.fbx");
            var r = bar.gameObject.AddComponent<MeshRenderer>(); r.sharedMaterial = mat;
            r.receiveGI = ReceiveGI.LightProbes; r.lightProbeUsage = LightProbeUsage.BlendProbes; r.shadowCastingMode = ShadowCastingMode.Off;
            return pivot;
        }

        /// <summary>What somebody who stands before each clock reads off its hands, in minutes of 12 hours; -1 when the two hands do not belong to one time. For checks.</summary>
        public static int[] CafeClocksRead(StationClock clock)
        {
            Func<Transform, float> turned = hand =>                                          // degrees clockwise from 12 for the one who looks along the face's forward
            {
                Vector3 v = hand.GetChild(0).position - hand.position; Transform face = hand.parent;
                v -= Vector3.Project(v, face.forward);
                return Mathf.Repeat(Mathf.Atan2(Vector3.Dot(v, Vector3.Cross(Vector3.up, face.forward)), v.y) * Mathf.Rad2Deg, 360f);
            };
            return clock.hour.Select((h, i) =>
            {
                float m = Mathf.Repeat(Mathf.Round(turned(clock.minute[i]) / 6f), 60f), hours = (turned(h) - m * 0.5f) / 30f;
                return Mathf.Abs(hours - Mathf.Round(hours)) > 0.03f ? -1 : (Mathf.RoundToInt(hours) + 12) % 12 * 60 + (int)m;
            }).ToArray();
        }

        /// <summary>Edit mode (captures): the clocks of the open scene at the time of what is shown.</summary>
        public static int ShowCafeClocks(string sceneKey, bool openAtNight)
        {
            var all = UnityEngine.Object.FindObjectsByType<StationClock>(FindObjectsInactive.Include, FindObjectsSortMode.None).Where(c => c.name == CafeClocksName && c.transform.parent != null && c.transform.parent.name == CafeRootName).ToList();
            foreach (var c in all) c.Show(CafeClockTime(sceneKey, openAtNight));
            return all.Sum(c => c.hour.Length);
        }
    }
}
