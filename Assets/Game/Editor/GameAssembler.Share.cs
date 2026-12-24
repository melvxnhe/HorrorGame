// GameAssembler.Share.cs  -  step "Share" of the game assembly (Design/Scooter/BUILD_PROMPT.md 6.9; DECISIONS SC-1..). Generator code
// only: every assembler run rebuilds GameRuntime/Share from Assets/Game/Content/share.json: the ShareSystem, one SharePort per port in
// the core (slot poses on the ground, lock LEDs, sign), one ShareScooter per fleet scooter (the own model from
// Tools/world/share/share_build.py when it exists, else a primitive stand-in with the same part names) with a merged copy for the ones
// parked further away, and the scooter-only no-ride zones. Like the bike it replaces only GameRuntime, so AssembleAllBatch is the share patch batch too (no re-bake).
using System.Collections.Generic;
using System.IO;
using Unity.Collections;
using UnityEditor;
using UnityEngine;
using J = Iwatsuki.EditorTools.IwJson;

namespace Game.EditorTools
{
    public static partial class GameAssembler
    {
        public const string ShareJsonPath = "Assets/Game/Content/share.json";
        public const string ShareModelPath = "Assets/Game/Art/Share/ShareScooter.fbx";
        public const string ShareModelInfoPath = "Assets/Game/Art/Share/ShareScooter.json";
        public const string ShareMatDir = "Assets/Game/Art/Share/Materials";
        public const string ShareSignsPath = "Assets/Game/Art/Share/Signs/share_signs";          // .png + .json (Tools/world/share/share_signs.py)
        public const string ShareGenDir = "Assets/Game/Art/Share/Generated";                     // the merged parked scooter, made here
        public const string ShareAudioDir = "Assets/Game/Audio/Share";

        static partial void StepShare(Ctx c)
        {
            var json = AssetDatabase.LoadAssetAtPath<TextAsset>(ShareJsonPath);
            c.Check("share: share.json present", json != null, ShareJsonPath);
            var content = ShareContent.Load(json != null ? json.text : null);
            int core = 0; foreach (var p in content.ports) if (!p.listOnly) core++;
            c.Check("share: escooter profile and 3 core ports", content.profile != null && content.profile.id == "escooter" && content.profile.Throttle && core == 3,
                content.ports.Count + " ports, " + content.fleet.Count + " scooters, profile " + (content.profile != null ? content.profile.id : "-"));
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(ShareModelPath);
            if (model == null) c.Warn("share: own scooter model missing (" + ShareModelPath + "): primitive stand-in used");
            var sys = BuildShare(c.root.transform, json, content, model);
            bool armed = true; foreach (var s in sys.scooters) armed &= s.arms.sides.Length == 2 && s.riderParts.Length == 6;
            if (model != null) c.Check("share: the rider's arms follow the bar (2 arms of 3 parts on every scooter)", armed, sys.scooters.Length + " scooters");
            c.Check("share: one scooter per fleet row, one port per core port", sys.scooters.Length == content.fleet.Count && sys.ports.Length == core, sys.scooters.Length + " scooters, " + sys.ports.Length + " ports");
            foreach (var port in sys.ports)
            {
                var def = content.Port(port.portId);
                bool grounded = true; string why = null;
                for (int i = 0; i < port.SlotCount; i++)
                {
                    var s = port.slots[i];
                    if (s.position.y < -5f || s.position.y > 15f) grounded = false;
                    // the slot itself is claimed by SnapParking (no general parking search there); what matters is that the scooter's
                    // box fits: nothing solid but the port's own rail inside 0.5 x 1.3 m around the slot
                    var hits = Physics.OverlapBox(s.position + Vector3.up * 0.6f, new Vector3(0.25f, 0.45f, 0.6f), s.rotation, ~0, QueryTriggerInteraction.Ignore);
                    foreach (var h in hits) if (!h.transform.IsChildOf(port.transform) && h.GetComponentInParent<RideVehicle>() == null && !(h is CharacterController)) { if (why == null) why = "slot " + i + ": " + h.name; }
                }
                c.Check("share: port " + port.portId + " slots on the ground (" + port.SlotCount + ")", grounded && port.SlotCount == def.slots, port.slots.Length > 0 ? port.slots[0].position.ToString("0.00") : "-");
                bool mw = NoRideZone.Motor; NoRideZone.Motor = true;                     // scooter-only zones count here (review R1 #11)
                bool inZone = NoRideZone.NoRideAt(port.transform.position + Vector3.up * 0.5f);
                NoRideZone.Motor = mw;
                c.Check("share: port " + port.portId + " outside every no-ride zone", !inZone, port.transform.position.ToString("0.00"));
                c.Check("share: port " + port.portId + " slots free of world colliders", why == null, why ?? "ok");
                string way = PortWay(port);
                c.Check("share: port " + port.portId + " can be reached on foot from the phone's walk graph (03-1)", way == null, way ?? "ok");
                var front = port.transform.Find("Sign_Front");
                c.Check("share: port " + port.portId + " has its sign", front != null, front != null ? "ok" : "no picture for it in " + ShareSignsPath + ".json (run Tools/world/share/share_signs.py)");
                if (front != null)
                    foreach (var h in Physics.OverlapBox(front.position, new Vector3(0.225f, 0.3f, 0.02f), front.rotation, ~0, QueryTriggerInteraction.Ignore))
                        if (!h.transform.IsChildOf(port.transform)) c.Warn("share: the sign of port " + port.portId + " touches " + h.name);
            }
            foreach (var s in sys.scooters) if (s.plate == null) c.Warn("share: scooter " + s.vehicleId + " has no number plate picture (run Tools/world/share/share_signs.py)");
            int docked = 0; foreach (var s in sys.scooters) { var v = sys.Model.Vehicle(s.vehicleId); if (v != null && v.slot >= 0) docked++; }
            int stock = 0; foreach (var p in content.ports) if (!p.listOnly) stock += Mathf.Min(p.stock, p.slots);
            c.Check("share: start stock docked (3 / 2 / 1)", docked == stock, docked + " docked of " + stock);
            var au = WireShareAudio(sys);
            if (au.Missing() > 0) c.Warn("share: ShareAudio has " + au.Missing() + " clips missing (Tools/share_audio/share_audio.py)");
            c.Log("share: " + sys.ports.Length + " ports, " + sys.scooters.Length + " scooters, " + content.zones.Count + " scooter-only zones, model " + (model != null ? "own" : "stand-in"));
        }

        /// <summary>GameRuntime/Share: ShareSystem, ports, scooters, zones (idempotent). Public for the tests.</summary>
        public static ShareSystem BuildShare(Transform runtimeRoot, TextAsset json, ShareContent content, GameObject model = null)
        {
            var holder = runtimeRoot.Find("Share");
            if (holder != null) Object.DestroyImmediate(holder.gameObject);
            holder = new GameObject("Share").transform; holder.SetParent(runtimeRoot, false);
            Directory.CreateDirectory(ShareMatDir);
            var mats = new ShareMats();
            var sys = holder.gameObject.AddComponent<ShareSystem>();
            sys.contentJson = json;
            BuildZoneList(holder, "Zones", content.zones);
            Physics.SyncTransforms();
            var ports = new List<SharePort>();
            foreach (var def in content.ports)
            {
                if (def.listOnly) continue;
                ports.Add(BuildPort(holder, def, content, mats));
            }
            sys.ports = ports.ToArray();
            var scooters = new List<ShareScooter>();
            var info = model != null && File.Exists(ShareModelInfoPath) ? J.O(J.Parse(File.ReadAllText(ShareModelInfoPath))) : null;
            foreach (var f in content.fleet)
            {
                var s = model != null ? BuildScooterModel(holder, model, info, f.id, mats) : BuildScooterStandIn(holder, f.id, mats);
                s.system = sys;
                s.contact = Iwatsuki.EditorTools.IwWorldBuilder.AddContactQuad(s.gameObject, "ShareScooter", 0.5f, 1.75f, false).GetComponent<Renderer>();         // graphics loop r1: stands on the ground
                scooters.Add(s);
            }
            sys.scooters = scooters.ToArray();
            sys.Init(content);                                            // places the start stock at the slots
            return sys;
        }

        /// <summary>Ground height at x, z: a ray from 60 m down, solid colliders only (not a ride vehicle, the player or a trigger).</summary>
        public static float GroundY(float x, float z, float fallback = 0f)
        {
            var hits = Physics.RaycastAll(new Vector3(x, 60f, z), Vector3.down, 120f, ~0, QueryTriggerInteraction.Ignore);
            float best = float.MaxValue, y = fallback;
            foreach (var h in hits)
            {
                if (h.collider is CharacterController || h.collider.GetComponentInParent<RideVehicle>() != null) continue;
                if (h.distance < best) { best = h.distance; y = h.point.y; }
            }
            return y;
        }

        // ------------------------------------------------------------------ ports

        /// <summary>null when the player can walk from the port's first slot to the nearest line of the phone's walk graph: not further than
        /// the 25 m the map app joins on by itself, and no world boundary in between (03-1: port C stood behind one). Public for the tests.</summary>
        public static string PortWay(SharePort port)
        {
            var ta = AssetDatabase.LoadAssetAtPath<TextAsset>(PhoneContentDir + "/walkgraph.json");
            if (ta == null) return "no walkgraph.json";
            Vector3 at = port.slots.Length > 0 ? port.slots[0].position : port.transform.position;
            var snap = new WalkGraph(PhoneContent.Parse<WalkGraphFile>(ta)).SnapTo(new Vector2(at.x, at.z));
            if (snap.edge < 0 || snap.distance > 25f) return "the nearest walk graph line is " + snap.distance.ToString("0.0") + " m away";
            Vector3 way = new Vector3(snap.point.x - at.x, 0f, snap.point.y - at.z);
            foreach (var h in Physics.RaycastAll(at + Vector3.up, way.normalized, way.magnitude, ~0, QueryTriggerInteraction.Ignore))
                for (var t = h.transform; t != null; t = t.parent) if (t.name == "Boundaries") return "behind " + h.transform.parent.name;
            return null;
        }

        static SharePort BuildPort(Transform holder, SharePortDef def, ShareContent content, ShareMats m)
        {
            var root = new GameObject("Port_" + def.id).transform; root.SetParent(holder, false);
            float gy = GroundY(def.x, def.z);
            root.SetPositionAndRotation(new Vector3(def.x, gy, def.z), Quaternion.Euler(0f, def.yaw, 0f));
            var port = root.gameObject.AddComponent<SharePort>();
            port.portId = def.id;
            port.ledOff = m.Get("SH_Led_Off", new Color(0.08f, 0.08f, 0.08f)); port.ledGreen = m.Emissive("SH_Led_Green", new Color(0.1f, 0.5f, 0.15f), new Color(0.2f, 1.6f, 0.4f));
            port.ledRed = m.Emissive("SH_Led_Red", new Color(0.5f, 0.1f, 0.1f), new Color(1.6f, 0.15f, 0.1f));
            var slots = new List<Transform>(); var leds = new List<Renderer>();
            float span = def.slots * def.pitch;
            // painted bay outline (violet paint on the asphalt) and the slot rail with a lock post per slot, at the front wheels
            Part(root, "Bay_Paint_L", PrimitiveType.Cube, new Vector3(-span * 0.5f, 0.006f, 0f), new Vector3(0.08f, 0.01f, 1.9f), m.Get("SH_Paint", new Color(0.42f, 0.32f, 0.72f)), false);
            Part(root, "Bay_Paint_R", PrimitiveType.Cube, new Vector3(span * 0.5f, 0.006f, 0f), new Vector3(0.08f, 0.01f, 1.9f), m.Get("SH_Paint", new Color(0.42f, 0.32f, 0.72f)), false);
            Part(root, "Bay_Paint_B", PrimitiveType.Cube, new Vector3(0f, 0.006f, -0.95f), new Vector3(span, 0.01f, 0.08f), m.Get("SH_Paint", new Color(0.42f, 0.32f, 0.72f)), false);
            Part(root, "Rail", PrimitiveType.Cube, new Vector3(0f, 0.28f, 0.95f), new Vector3(span, 0.05f, 0.05f), m.Get("SH_Metal", new Color(0.55f, 0.56f, 0.58f), 0.5f, 0.6f), true);
            for (int i = 0; i < def.slots; i++)
            {
                Vector3 w = def.SlotPos(i);
                float y = GroundY(w.x, w.z, gy);
                var st = new GameObject("Slot_" + i).transform; st.SetParent(root, false);
                st.SetPositionAndRotation(new Vector3(w.x, y, w.z), Quaternion.Euler(0f, def.yaw, 0f));
                slots.Add(st);
                float lx = (i - (def.slots - 1) * 0.5f) * def.pitch;
                Part(root, "Post_" + i, PrimitiveType.Cube, new Vector3(lx, 0.2f, 0.98f), new Vector3(0.06f, 0.4f, 0.06f), m.Get("SH_Metal", new Color(0.55f, 0.56f, 0.58f), 0.5f, 0.6f), true);
                var led = Part(root, "Led_" + i, PrimitiveType.Cube, new Vector3(lx, 0.36f, 0.945f), new Vector3(0.03f, 0.03f, 0.01f), port.ledGreen, false);
                leds.Add(led);
            }
            port.slots = slots.ToArray(); port.slotLeds = leds.ToArray();
            // sign with the operator's lettermark (generic, made up: answer 3): the picture of Tools/world/share/share_signs.py on both faces
            // of the plate, lit and depth-tested like everything else (04-4, FR-35); the post ends under the plate
            var signX = span * 0.5f + 0.25f;
            Part(root, "Sign_Post", PrimitiveType.Cylinder, new Vector3(signX, 0.725f, 0.9f), new Vector3(0.05f, 0.725f, 0.05f), m.Get("SH_Metal", new Color(0.55f, 0.56f, 0.58f), 0.5f, 0.6f), true);
            Part(root, "Sign_Plate", PrimitiveType.Cube, new Vector3(signX, 1.75f, 0.9f), new Vector3(0.45f, 0.6f, 0.02f), m.Get("SH_Violet", content.Accent), false);
            var face = m.Sign("signs", def.id);
            if (face != null)
            {
                Part(root, "Sign_Front", PrimitiveType.Quad, new Vector3(signX, 1.75f, 0.888f), new Vector3(0.45f, 0.6f, 1f), face, false);   // a quad is read from its -Z side: where the player comes from
                Part(root, "Sign_Back", PrimitiveType.Quad, new Vector3(signX, 1.75f, 0.912f), new Vector3(0.45f, 0.6f, 1f), face, false).transform.localRotation = Quaternion.Euler(0f, 180f, 0f);
            }
            foreach (var t in root.GetComponentsInChildren<Transform>(true)) GameObjectUtility.SetStaticEditorFlags(t.gameObject, 0);
            return port;
        }

        static Renderer Part(Transform parent, string name, PrimitiveType type, Vector3 localPos, Vector3 scale, Material mat, bool collider)
        {
            var go = GameObject.CreatePrimitive(type);
            go.name = name; go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos; go.transform.localScale = scale;
            if (!collider) Object.DestroyImmediate(go.GetComponent<Collider>());
            var r = go.GetComponent<Renderer>();
            r.sharedMaterial = mat;
            r.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.BlendProbes;
            r.reflectionProbeUsage = UnityEngine.Rendering.ReflectionProbeUsage.Off;
            r.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
            return r;
        }

        /// <summary>The number of a scooter as a picture just off its plate (read from behind, -Z); null without a picture.</summary>
        static Renderer NumberPlate(Transform root, string id, Vector3 at, ShareMats m)
        {
            var mat = m.Sign("plates", id);
            if (mat == null) return null;
            var r = Part(root, "PlateNumber", PrimitiveType.Quad, at + new Vector3(0f, 0f, -0.003f), new Vector3(0.1f, 0.1f, 1f), mat, false);
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            return r;
        }

        // ------------------------------------------------------------------ scooters

        /// <summary>The stand-in (until the own model exists): deck, seat, stem, bar, two 14-inch wheels, basket, lamp lens + road glow,
        /// speed lamp, display with 4 bars, lock LED, plate. Same part names as the model so the wiring does not change.</summary>
        static ShareScooter BuildScooterStandIn(Transform holder, string id, ShareMats m)
        {
            var root = new GameObject("ShareScooter_" + id); root.transform.SetParent(holder, false);
            var body = m.Get("SH_Body", new Color(0.86f, 0.85f, 0.83f), 0.35f);
            var violet = m.Get("SH_Violet", new Color(0.49f, 0.36f, 0.86f));
            var dark = m.Get("SH_Dark", new Color(0.07f, 0.07f, 0.075f), 0.25f);
            var metal = m.Get("SH_Metal", new Color(0.55f, 0.56f, 0.58f), 0.5f, 0.6f);
            Part(root.transform, "Deck", PrimitiveType.Cube, new Vector3(0f, 0.22f, -0.05f), new Vector3(0.24f, 0.08f, 0.8f), body, false);
            Part(root.transform, "Body_Rear", PrimitiveType.Cube, new Vector3(0f, 0.45f, -0.38f), new Vector3(0.26f, 0.38f, 0.32f), violet, false);
            Part(root.transform, "Seat", PrimitiveType.Cube, new Vector3(0f, 0.72f, -0.36f), new Vector3(0.24f, 0.07f, 0.36f), dark, false);
            var wf = new GameObject("WheelF").transform; wf.SetParent(root.transform, false); wf.localPosition = new Vector3(0f, 0.18f, 0.475f);
            var wr = new GameObject("WheelR").transform; wr.SetParent(root.transform, false); wr.localPosition = new Vector3(0f, 0.18f, -0.475f);
            var tf = Part(wf, "WheelF_Tyre", PrimitiveType.Cylinder, Vector3.zero, new Vector3(0.36f, 0.04f, 0.36f), dark, false); tf.transform.localRotation = Quaternion.Euler(0f, 0f, 90f);
            var tr = Part(wr, "WheelR_Tyre", PrimitiveType.Cylinder, Vector3.zero, new Vector3(0.36f, 0.04f, 0.36f), dark, false); tr.transform.localRotation = Quaternion.Euler(0f, 0f, 90f);
            var steer = new GameObject("Steer").transform; steer.SetParent(root.transform, false); steer.localPosition = new Vector3(0f, 0.25f, 0.42f);
            Part(steer, "Stem", PrimitiveType.Cylinder, new Vector3(0f, 0.42f, 0.02f), new Vector3(0.05f, 0.42f, 0.05f), metal, false);
            Part(steer, "Bar", PrimitiveType.Cube, new Vector3(0f, 0.86f, -0.02f), new Vector3(0.56f, 0.03f, 0.03f), dark, false);
            Part(steer, "Basket", PrimitiveType.Cube, new Vector3(0f, 0.62f, 0.16f), new Vector3(0.3f, 0.2f, 0.22f), dark, false);
            var lensOff = m.Get("SH_LampLens", new Color(0.75f, 0.75f, 0.72f), 0.8f);
            var lens = Part(steer, "LampLens", PrimitiveType.Cube, new Vector3(0f, 0.5f, 0.28f), new Vector3(0.1f, 0.06f, 0.02f), lensOff, false);
            var speed = Part(steer, "SpeedLamp", PrimitiveType.Cube, new Vector3(0f, 0.92f, 0.0f), new Vector3(0.04f, 0.02f, 0.04f), m.Get("SH_Speed_Off", new Color(0.1f, 0.2f, 0.12f)), false);
            Part(steer, "Display", PrimitiveType.Cube, new Vector3(0f, 0.885f, -0.03f), new Vector3(0.12f, 0.012f, 0.06f), dark, false);
            var bars = new List<Renderer>();
            for (int i = 0; i < 4; i++) bars.Add(Part(steer, "Bar_" + i, PrimitiveType.Cube, new Vector3(-0.036f + i * 0.024f, 0.893f, -0.04f), new Vector3(0.016f, 0.004f, 0.02f), m.Get("SH_Bar_Off", new Color(0.12f, 0.12f, 0.12f)), false));
            var led = Part(root.transform, "LockLed", PrimitiveType.Cube, new Vector3(0f, 0.65f, -0.535f), new Vector3(0.03f, 0.03f, 0.01f), m.Get("SH_Led_Off", new Color(0.08f, 0.08f, 0.08f)), false);
            Part(root.transform, "Plate", PrimitiveType.Cube, new Vector3(0f, 0.42f, -0.55f), new Vector3(0.1f, 0.1f, 0.005f), m.Get("SH_Plate", new Color(0.92f, 0.92f, 0.9f)), false);
            var plate = NumberPlate(root.transform, id, new Vector3(0f, 0.42f, -0.5525f), m);
            return WireScooter(root, id, m, wf, wr, steer, Vector3.up, lens, lensOff, speed, bars.ToArray(), led, plate, 0.18f, new Renderer[0]);
        }

        /// <summary>The own model (SC3): pivots like the bike builder, part names from the info JSON.</summary>
        static ShareScooter BuildScooterModel(Transform holder, GameObject model, Dictionary<string, object> info, string id, ShareMats m)
        {
            var root = new GameObject("ShareScooter_" + id); root.transform.SetParent(holder, false);
            var inst = (GameObject)Object.Instantiate(model);
            inst.name = "Model"; inst.transform.SetParent(root.transform, false);
            var all = new Dictionary<string, Transform>();
            foreach (var t in inst.GetComponentsInChildren<Transform>(true)) all[t.name] = t;
            System.Func<string, Transform> find = n => { Transform x; return all.TryGetValue(n, out x) ? x : null; };
            var wfm = find("WheelF_LOD0");
            if (wfm != null && root.transform.InverseTransformPoint(wfm.position).z < 0f) inst.transform.localRotation = Quaternion.Euler(0f, 180f, 0f);
            var matTable = info != null ? J.O(info, "materials") : null;
            foreach (var r in inst.GetComponentsInChildren<Renderer>(true))
            {
                var ms = r.sharedMaterials;
                for (int i = 0; i < ms.Length; i++) if (ms[i] != null) ms[i] = m.FromTable(Iwatsuki.EditorTools.IwMaterialBuilder.CleanName(ms[i].name), matTable);
                r.sharedMaterials = ms;
                r.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.BlendProbes;
                r.reflectionProbeUsage = UnityEngine.Rendering.ReflectionProbeUsage.Off;
                bool fp = IsArm(r.name);
                r.shadowCastingMode = fp ? UnityEngine.Rendering.ShadowCastingMode.Off : UnityEngine.Rendering.ShadowCastingMode.On;
                r.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
            }
            System.Func<string, Transform, string, Transform> pivot = (src, parent, name) =>
            {
                var mm = find(src); if (mm == null) return null;
                var pv = new GameObject(name).transform; pv.SetParent(root.transform, false);
                pv.position = mm.position; pv.rotation = root.transform.rotation;
                if (parent != null) pv.SetParent(parent, true);
                mm.SetParent(pv, true);
                return pv;
            };
            var steer = pivot("Steer_LOD0", null, "Steer");
            var wf = pivot("WheelF_LOD0", steer, "WheelF");
            var wr = pivot("WheelR_LOD0", null, "WheelR");
            System.Func<string, Renderer> rend = n => { var t = find(n); return t != null ? t.GetComponent<Renderer>() : null; };
            var lens = rend("LampLens_LOD0"); if (lens != null && steer != null) lens.transform.SetParent(steer, true);
            var speed = rend("SpeedLamp_LOD0"); if (speed != null && steer != null) speed.transform.SetParent(steer, true);
            var bars = new List<Renderer>();
            for (int i = 0; i < 4; i++) { var b = rend("Bar" + i + "_LOD0"); if (b != null) { if (steer != null) b.transform.SetParent(steer, true); bars.Add(b); } }
            var led = rend("LockLed_LOD0");
            var parts = new List<Renderer>();
            foreach (var r in inst.GetComponentsInChildren<Renderer>(true)) if (IsArm(r.name)) parts.Add(r);
            var arms = BuildArms(root.transform, steer, find, info);
            Vector3 axis = Vector3.up;
            if (info != null) { var ax = J.V3(J.Get(J.O(info, "steer"), "axis")); if (ax.HasValue && ax.Value.sqrMagnitude > 0.5f) axis = ax.Value.normalized; }
            var platePos = find("Plate_LOD0");
            var plate = platePos != null ? NumberPlate(root.transform, id, root.transform.InverseTransformPoint(platePos.position), m) : null;
            float wheelR = info != null ? J.F(info, "wheelRadius", 0.18f) : 0.18f;
            var s = WireScooter(root, id, m, wf, wr, steer, axis, lens, lens != null ? lens.sharedMaterial : null, speed, bars.ToArray(), led, plate, wheelR, parts.ToArray());
            s.arms = arms;
            s.parked = BuildParked(s, m);
            return s;
        }

        /// <summary>The whole scooter as one mesh with one material, for the ones that stand parked further away (12-9): 16 parts with
        /// several materials each become one draw. All eight share the mesh; it is made from the first one, with the lamps and the display off. The
        /// lock LED and the number stay their own renderers, the rider's arms and the road glow are not in it.</summary>
        static Renderer BuildParked(ShareScooter s, ShareMats m)
        {
            if (m.parkedMesh == null) m.parkedMesh = MergeParked(s, m);
            var go = new GameObject("Parked"); go.transform.SetParent(s.transform, false);
            go.AddComponent<MeshFilter>().sharedMesh = m.parkedMesh;
            var r = go.AddComponent<MeshRenderer>();
            r.sharedMaterial = m.parkedMat;
            r.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.BlendProbes;
            r.reflectionProbeUsage = UnityEngine.Rendering.ReflectionProbeUsage.Off;
            r.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
            r.enabled = false;                                             // ShareScooter.ShowFor turns it on
            return r;
        }

        const int PaletteSize = 32;

        static Mesh MergeParked(ShareScooter s, ShareMats m)
        {
            var root = s.transform;
            var pos = new List<Vector3>(); var nor = new List<Vector3>(); var uv = new List<Vector2>(); var tri = new List<int>(); var pal = new List<Material>();
            foreach (var r in root.GetComponentsInChildren<MeshRenderer>(true))
            {
                if (r == s.lockLed || r == s.plate || r.gameObject == s.roadGlow || System.Array.IndexOf(s.riderParts, r) >= 0) continue;
                var mf = r.GetComponent<MeshFilter>(); if (mf == null || mf.sharedMesh == null) continue;
                var toRoot = root.worldToLocalMatrix * r.transform.localToWorldMatrix;
                bool flip = toRoot.determinant < 0f;
                var ms = r.sharedMaterials;
                using (var data = MeshUtility.AcquireReadOnlyMeshData(mf.sharedMesh))      // the import is not readable: this editor call does not need it
                {
                    var d = data[0];
                    using (var v = new NativeArray<Vector3>(d.vertexCount, Allocator.Temp))
                    using (var n = new NativeArray<Vector3>(d.vertexCount, Allocator.Temp))
                    {
                        d.GetVertices(v); d.GetNormals(n);
                        for (int k = 0; k < d.subMeshCount; k++)
                        {
                            var mat = ms.Length > 0 ? ms[Mathf.Min(k, ms.Length - 1)] : null;
                            int p = pal.IndexOf(mat); if (p < 0) { p = pal.Count; pal.Add(mat); }
                            var at = new Vector2((p + 0.5f) / PaletteSize, 0.5f);
                            var map = new Dictionary<int, int>();                          // a vertex on the edge of two materials becomes two
                            using (var idx = new NativeArray<int>(d.GetSubMesh(k).indexCount, Allocator.Temp))
                            {
                                d.GetIndices(idx, k);
                                for (int i = 0; i < idx.Length; i++)
                                {
                                    int src = idx[flip ? i - i % 3 + 2 - i % 3 : i], dst;
                                    if (!map.TryGetValue(src, out dst))
                                    {
                                        dst = pos.Count; map[src] = dst;
                                        pos.Add(toRoot.MultiplyPoint3x4(v[src])); nor.Add(toRoot.MultiplyVector(n[src]).normalized); uv.Add(at);
                                    }
                                    tri.Add(dst);
                                }
                            }
                        }
                    }
                }
            }
            if (pal.Count > PaletteSize) Debug.LogWarning("FTF-CHECK WARN share: the parked scooter has " + pal.Count + " materials, the palette " + PaletteSize);
            Directory.CreateDirectory(ShareGenDir);
            m.MakePalette(pal);
            string path = ShareGenDir + "/ShareScooter_Parked.asset";
            var mesh = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (mesh == null) { mesh = new Mesh(); AssetDatabase.CreateAsset(mesh, path); }
            mesh.Clear();
            mesh.indexFormat = pos.Count > 65535 ? UnityEngine.Rendering.IndexFormat.UInt32 : UnityEngine.Rendering.IndexFormat.UInt16;
            mesh.SetVertices(pos); mesh.SetNormals(nor); mesh.SetUVs(0, uv); mesh.SetTriangles(tri, 0);
            mesh.RecalculateBounds();
            EditorUtility.SetDirty(mesh);
            return mesh;
        }

        static ShareScooter WireScooter(GameObject root, string id, ShareMats m, Transform wf, Transform wr, Transform steer, Vector3 axis, Renderer lens, Material lensOff,
            Renderer speed, Renderer[] bars, Renderer led, Renderer plate, float wheelRadius, Renderer[] riderParts)
        {
            foreach (var t in root.GetComponentsInChildren<Transform>(true)) { t.gameObject.layer = 0; GameObjectUtility.SetStaticEditorFlags(t.gameObject, 0); }
            var bc = root.AddComponent<BoxCollider>(); bc.size = new Vector3(0.55f, 1.0f, 1.35f); bc.center = new Vector3(0f, 0.55f, 0f);
            var rb = root.AddComponent<Rigidbody>(); rb.isKinematic = true; rb.useGravity = false;
            var s = root.AddComponent<ShareScooter>();
            s.vehicleId = id;
            s.solid = new Collider[] { bc };
            s.wheelF = wf; s.wheelR = wr; s.steer = steer; s.steerAxis = axis; s.wheelRadius = wheelRadius;
            s.lampLens = lens; s.lampOff = lensOff; s.lampOn = LensOnShare(lensOff);
            s.speedLamp = speed; s.speedOff = m.Get("SH_Speed_Off", new Color(0.1f, 0.2f, 0.12f)); s.speedOn = m.Emissive("SH_Speed_On", new Color(0.2f, 0.8f, 0.3f), new Color(0.3f, 2.2f, 0.6f));
            s.batteryBars = bars; s.barOff = m.Get("SH_Bar_Off", new Color(0.12f, 0.12f, 0.12f)); s.barOn = m.Emissive("SH_Bar_On", new Color(0.3f, 0.8f, 0.9f), new Color(0.4f, 1.3f, 1.5f));
            s.lockLed = led; s.ledOff = m.Get("SH_Led_Off", new Color(0.08f, 0.08f, 0.08f)); s.ledGreen = m.Emissive("SH_Led_Green", new Color(0.1f, 0.5f, 0.15f), new Color(0.2f, 1.6f, 0.4f));
            s.ledRed = m.Emissive("SH_Led_Red", new Color(0.5f, 0.1f, 0.1f), new Color(1.6f, 0.15f, 0.1f));
            s.plate = plate;
            s.riderParts = riderParts;
            s.verb = "Use"; s.holdToUse = true;
            // road glow: the traffic glow mesh like the bike (BK-4, answer 4), child of the steer pivot, off until the lamp is on
            var gl = new GameObject("RoadGlow"); gl.transform.SetParent(steer != null ? steer : root.transform, false);
            var gm = AssetDatabase.LoadAssetAtPath<Mesh>(GlowMeshPath);
            gl.transform.position = root.transform.TransformPoint(new Vector3(0f, 0.03f, gm != null ? 0.5f : 2.2f));
            gl.transform.rotation = root.transform.rotation;
            if (gm != null) gl.transform.localScale = new Vector3(0.5f, 1f, 0.55f);
            else { gm = Resources.GetBuiltinResource<Mesh>("Quad.fbx"); gl.transform.rotation = root.transform.rotation * Quaternion.Euler(90f, 0f, 0f); gl.transform.localScale = new Vector3(1.4f, 2.2f, 1f); }
            gl.AddComponent<MeshFilter>().sharedMesh = gm;
            var gr = gl.AddComponent<MeshRenderer>(); gr.sharedMaterial = ShareGlowMat();
            gr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; gr.receiveShadows = false;
            gr.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.Off; gr.reflectionProbeUsage = UnityEngine.Rendering.ReflectionProbeUsage.Off;
            gl.SetActive(false);
            s.roadGlow = gl;
            foreach (var r in riderParts) if (r != null) r.enabled = false;
            return s;
        }

        static Material ShareGlowMat()
        {
            string path = ShareMatDir + "/SH_RoadGlow.mat";
            var sh = Shader.Find("Legacy Shaders/Particles/Additive");
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null) { m = new Material(sh); AssetDatabase.CreateAsset(m, path); }
            m.shader = sh; m.SetColor("_TintColor", new Color(0.5f, 0.47f, 0.4f, 0.11f)); m.enableInstancing = true;   // the bike's glow (BK-4)
            EditorUtility.SetDirty(m);
            return m;
        }

        static Material LensOnShare(Material off)
        {
            string path = ShareMatDir + "/SH_LampLens_On.mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null) { m = off != null ? new Material(off) : new Material(Shader.Find("Standard")); AssetDatabase.CreateAsset(m, path); }
            else if (off != null) { m.shader = off.shader; m.CopyPropertiesFromMaterial(off); }      // shader first: its change resets the render queue
            m.EnableKeyword("_EMISSION");
            m.SetColor("_EmissionColor", new Color(1.8f, 1.7f, 1.45f));
            m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;   // not EmissiveIsBlack (TL-22 trap)
            m.enableInstancing = true;
            EditorUtility.SetDirty(m);
            return m;
        }

        /// <summary>Material cache under Assets/Game/Art/Share/Materials (Standard; emissive ones with GI flag None, TL-22 trap).</summary>
        sealed class ShareMats
        {
            readonly Dictionary<string, Material> cache = new Dictionary<string, Material>();
            readonly Texture2D atlas = AssetDatabase.LoadAssetAtPath<Texture2D>(ShareSignsPath + ".png");
            readonly Dictionary<string, object> rects = File.Exists(ShareSignsPath + ".json") ? J.O(J.Parse(File.ReadAllText(ShareSignsPath + ".json"))) : null;
            public Mesh parkedMesh; public Material parkedMat;

            /// <summary>One picture of the sign atlas (group "signs" by port id, "plates" by scooter id), null when it has none. Lit like the
            /// world; a small part of the picture is emission, so that the white can still be read in the dark without glowing (04-4).</summary>
            public Material Sign(string group, string id)
            {
                var r = rects != null ? J.A(J.O(rects, group), id) : null;
                if (atlas == null || r == null || r.Count != 4) return null;
                var m = Get("SH_" + (group == "signs" ? "Sign_" : "Plate_") + id, Color.white, 0.25f);
                m.mainTexture = atlas;
                m.mainTextureOffset = new Vector2(J.F(r[0]), J.F(r[1])); m.mainTextureScale = new Vector2(J.F(r[2]), J.F(r[3]));
                m.EnableKeyword("_EMISSION");
                m.SetTexture("_EmissionMap", atlas); m.SetColor("_EmissionColor", new Color(0.05f, 0.05f, 0.05f));
                m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
                EditorUtility.SetDirty(m);
                return m;
            }

            /// <summary>The parked scooter's material: one texel per part material, colour in one strip, metallic and smoothness in the other.</summary>
            public void MakePalette(List<Material> mats)
            {
                var color = new Color[PaletteSize]; var gloss = new Color[PaletteSize];
                for (int i = 0; i < PaletteSize; i++)
                {
                    var src = i < mats.Count ? mats[i] : null;
                    color[i] = src != null ? src.color : Color.grey;
                    gloss[i] = src != null ? new Color(src.GetFloat("_Metallic"), 0f, 0f, src.GetFloat("_Glossiness")) : new Color(0f, 0f, 0f, 0.3f);
                }
                parkedMat = Get("SH_Parked", Color.white);
                parkedMat.mainTexture = Strip("ShareScooter_Parked_Color", color);
                parkedMat.SetTexture("_MetallicGlossMap", Strip("ShareScooter_Parked_Gloss", gloss));
                parkedMat.EnableKeyword("_METALLICGLOSSMAP"); parkedMat.SetFloat("_GlossMapScale", 1f);
                EditorUtility.SetDirty(parkedMat);
            }

            static Texture2D Strip(string name, Color[] px)
            {
                string path = ShareGenDir + "/" + name + ".asset";
                var t = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
                if (t == null) { t = new Texture2D(PaletteSize, 1, TextureFormat.RGBA32, false); AssetDatabase.CreateAsset(t, path); }
                t.filterMode = FilterMode.Point; t.wrapMode = TextureWrapMode.Clamp;
                t.SetPixels(px); t.Apply(false, false);
                EditorUtility.SetDirty(t);
                return t;
            }

            public Material Get(string name, Color color, float smooth = 0.3f, float metal = 0f)
            {
                Material m;
                if (cache.TryGetValue(name, out m)) return m;
                string path = ShareMatDir + "/" + name + ".mat";
                m = AssetDatabase.LoadAssetAtPath<Material>(path);
                if (m == null) { m = new Material(Shader.Find("Standard")); AssetDatabase.CreateAsset(m, path); }
                m.color = color; m.SetFloat("_Glossiness", smooth); m.SetFloat("_Metallic", metal);
                m.enableInstancing = true;
                EditorUtility.SetDirty(m);
                cache[name] = m;
                return m;
            }

            public Material Emissive(string name, Color color, Color emission)
            {
                bool had = cache.ContainsKey(name);
                var m = Get(name, color);
                if (!had)
                {
                    m.EnableKeyword("_EMISSION");
                    m.SetColor("_EmissionColor", emission);
                    m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
                    EditorUtility.SetDirty(m);
                }
                return m;
            }

            public Material FromTable(string name, Dictionary<string, object> table)
            {
                if (name.StartsWith(Iwatsuki.EditorTools.IwWorldBuilder.FigurePrefix)) return Iwatsuki.EditorTools.IwWorldBuilder.FigureMaterial(name);   // the rider's own arms (FR-330)
                var d = table != null ? J.O(table, name) : null;
                var c = d != null ? J.V3(J.Get(d, "color")) : null;
                var m = Get(name, c.HasValue ? new Color(c.Value.x, c.Value.y, c.Value.z) : Color.grey, d != null ? J.F(d, "smoothness", 0.3f) : 0.3f, d != null ? J.F(d, "metallic", 0f) : 0f);
                var e = d != null ? J.V3(J.Get(d, "emission")) : null;
                if (e.HasValue)
                {
                    m.EnableKeyword("_EMISSION"); m.SetColor("_EmissionColor", new Color(e.Value.x, e.Value.y, e.Value.z));
                    m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
                }
                return m;
            }
        }

        /// <summary>ShareAudio on the system with its clips (own synthesis, Tools/share_audio/share_audio.py). Public for the tests.</summary>
        public static ShareAudio WireShareAudio(ShareSystem sys)
        {
            var a = sys.GetComponent<ShareAudio>();
            if (a == null) a = sys.gameObject.AddComponent<ShareAudio>();
            a.system = sys;
            a.preset = AssetDatabase.LoadAssetAtPath<FtfAudioSourcePreset>(BikePresetPath);
            System.Func<string, AudioClip> L = n => AssetDatabase.LoadAssetAtPath<AudioClip>(ShareAudioDir + "/" + n + ".wav");
            a.motor = L("Share_Motor"); a.tyre = L("Share_Tyre"); a.unlock = L("Share_Unlock"); a.lockBeep = L("Share_Lock");
            a.modeBeep = L("Share_Mode"); a.lowBattery = L("Share_LowBattery"); a.horn = L("Share_Horn"); a.error = L("Share_Error"); a.stand = L("Share_Stand");
            a.wind = AssetDatabase.LoadAssetAtPath<AudioClip>(BikeAudioDir + "/Bike_Wind.wav");
            a.brake = AssetDatabase.LoadAssetAtPath<AudioClip>(BikeAudioDir + "/Bike_Brake_Rub.wav");
            return a;
        }
    }
}
