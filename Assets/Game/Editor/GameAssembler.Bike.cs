// GameAssembler.Bike.cs  -  step "Bike" of the game assembly (Design/Bike/BUILD_PROMPT.md 6.11; DECISIONS BK-1, BK-7). Generator code only:
// every assembler run rebuilds GameRuntime/Bike (the player's bike at its home spot from Assets/Game/Content/bike.json, and one
// NoRideZone per zone row) and puts a BikeRider next to GamePlayer. The bike is the AI traffic mesh Veh_Bicycle (the stand-in until B3):
// its layer goes from Vehicle (8) to Default so the traffic system and its physics checks ignore it, its box collider shrinks to the
// frame (no rider), the rider's body is hidden and its legs show only while the player rides. The assembler only replaces
// GameRuntime, so no re-bake is needed (AssembleAllBatch is the bike's patch batch too).
using System.Collections.Generic;
using System.IO;
using Iwatsuki.EditorTools;
using UnityEditor;
using UnityEngine;
using J = Iwatsuki.EditorTools.IwJson;

namespace Game.EditorTools
{
    public static partial class GameAssembler
    {
        public const string BikeJsonPath = "Assets/Game/Content/bike.json";
        public const string BikePrefabPath = "Assets/Iwatsuki/Generated/Traffic/Veh_Bicycle.prefab";
        public const string BikeModelPath = "Assets/Game/Art/Bike/PlayerBike.fbx";
        public const string BikeModelInfoPath = "Assets/Game/Art/Bike/PlayerBike.json";
        public const string BikeMatDir = "Assets/Game/Art/Bike/Materials";
        public const string GlowMeshPath = "Assets/Iwatsuki/Generated/Traffic/TL_GlowMesh.asset";
        public const string BikeAudioDir = "Assets/Game/Audio/Bike";
        public const string BikePresetPath = "Assets/FtfAudio/Presets/Sources/FtfSource_Prop3D.asset";

        static partial void StepBike(Ctx c)
        {
            if (c.player == null) { c.Check("bike: player present", false, "no player"); return; }
            var json = AssetDatabase.LoadAssetAtPath<TextAsset>(BikeJsonPath);
            c.Check("bike: bike.json present", json != null, BikeJsonPath);
            var content = BikeContent.Load(json != null ? json.text : null);
            c.Check("bike: bike.json has the mamachari profile and the home spot", content.Profile("mamachari").id == "mamachari" && content.Spot("home") != null,
                content.profiles.Count + " profiles, " + content.spots.Count + " spots, " + content.zones.Count + " zones");

            var gp = c.player.GetComponent<GamePlayer>();
            var rider = AddBikeRider(c.player, gp);
            c.Check("bike: BikeRider on the player next to GamePlayer", rider != null && gp != null && gp.rider == rider, c.player.name);

            var model = AssetDatabase.LoadAssetAtPath<GameObject>(BikeModelPath);
            c.Check("bike: player bike model present (Tools/world/bike/bike_build.py)", model != null && File.Exists(BikeModelInfoPath), BikeModelPath);
            var prefab = model == null ? AssetDatabase.LoadAssetAtPath<GameObject>(BikePrefabPath) : null;
            var bike = BuildBike(c.root.transform, prefab, json, content, model);
            if (model != null)
            {
                var vm = bike.GetComponent<BikeViewmodel>();
                c.Check("bike: model rigged (steer, levers, bell, stand, lamp lens + glow, 2 wheels, crank, 2 legs, 2 arms of 3 parts)",
                    vm != null && vm.steer != null && vm.leverL != null && vm.leverR != null && vm.bellLever != null && vm.stand != null && vm.lens != null
                    && vm.lensOn != null && vm.roadGlow != null && bike.rig != null && bike.rig.wheels.Length == 2 && bike.rig.crank != null
                    && bike.rig.thigh.Length == 2 && bike.riderLegs.Length == 10 && vm.arms.sides.Length == 2, bike.riderLegs.Length + " rider renderers, " + (vm != null ? vm.arms.sides.Length : 0) + " arms");
                c.Check("bike: model orientation (front wheel ahead of the origin)", bike.rig != null && bike.rig.wheels.Length == 2
                    && bike.transform.InverseTransformPoint(bike.rig.wheels[0].position).z > 0.4f, bike.rig != null && bike.rig.wheels.Length > 0 ? bike.transform.InverseTransformPoint(bike.rig.wheels[0].position).ToString("0.00") : "-");
                c.Check("bike: left leg on the left (thigh L pivot x < 0)", bike.rig != null && bike.rig.thigh.Length == 2
                    && bike.transform.InverseTransformPoint(bike.rig.thigh[0].position).x < 0f,
                    bike.rig != null && bike.rig.thigh.Length > 0 ? bike.transform.InverseTransformPoint(bike.rig.thigh[0].position).x.ToString("0.00") : "-");   // review R2 #12
            }
            Physics.SyncTransforms();
            int zones = BuildZones(bike.transform.parent, content);
            c.Check("bike: no-ride zones built from bike.json", zones == content.zones.Count, zones + " zones");
            var home = content.Spot("home");
            if (home != null)
            {
                var p = PlayerBike.GroundAt(new Vector3(home.x, 2f, home.z));   // GroundAt casts from y + 3 m down 8 m
                bike.Park(p, home.yaw);
                c.Check("bike: parked at home on the ground", Mathf.Abs(p.x - home.x) < 0.01f && p.y > -5f && p.y < 10f, p.ToString("0.00"));
                string why = RideParking.Check(p, home.yaw, c.player.transform, bike.transform);
                if (why != null) c.Warn("bike: home spot parking check says '" + why + "' (" + p.ToString("0.00") + ")");
                c.Check("bike: home spot outside every no-ride zone", !NoRideZone.NoRideAt(p + Vector3.up * 0.5f), p.ToString("0.00"));
            }
            var rack = content.Spot("cafe_rack");
            if (rack != null) c.Check("bike: café rack spot outside every no-ride zone", !NoRideZone.NoRideAt(new Vector3(rack.x, 0.5f, rack.z)), rack.x + ", " + rack.z);
            var au = WireBikeAudio(bike);
            c.Check("bike: BikeAudio wired (12 own clips + traffic freewheel and bell, Prop3D preset)", au.Missing() == 0, au.Missing() + " clips missing");
            c.Log("bike: " + (bike.GetComponent<BikeViewmodel>() != null ? "player bike model" : "Veh_Bicycle stand-in") + " at " + bike.transform.position.ToString("0.00") + ", " + zones + " zones, profile " + bike.profileId);
        }

        /// <summary>BikeRider on the player (idempotent), wired to GamePlayer and the Interactor. Public for the tests.</summary>
        public static BikeRider AddBikeRider(GameObject player, GamePlayer gp)
        {
            var r = player.GetComponent<BikeRider>();
            if (r == null) r = player.AddComponent<BikeRider>();
            r.player = gp; r.interactor = player.GetComponent<Interactor>();
            if (gp != null) gp.rider = r;
            return r;
        }

        /// <summary>GameRuntime/Bike/PlayerBike from the AI mesh (or a plain box when the prefab is missing, for tests). Public for the tests.</summary>
        public static PlayerBike BuildBike(Transform runtimeRoot, GameObject prefab, TextAsset json, BikeContent content, GameObject model = null)
        {
            var holder = runtimeRoot.Find("Bike");
            if (holder != null) Object.DestroyImmediate(holder.gameObject);
            holder = new GameObject("Bike").transform; holder.SetParent(runtimeRoot, false);
            GameObject go;
            BikeViewmodel vm = null;
            if (model != null) go = BuildBikeModel(holder, model, out vm);
            else if (prefab != null) { go = (GameObject)PrefabUtility.InstantiatePrefab(prefab, holder); PrefabUtility.UnpackPrefabInstance(go, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction); }
            else { go = new GameObject("Veh_Bicycle"); go.transform.SetParent(holder, false); var bx = go.AddComponent<BoxCollider>(); bx.size = new Vector3(0.6f, 1f, 1.82f); bx.center = new Vector3(0f, 0.6f, 0f); }
            go.name = "PlayerBike";
            foreach (var t in go.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = 0;     // not a traffic vehicle
            var box = go.GetComponent<BoxCollider>();
            if (box != null) { box.size = new Vector3(0.6f, 1.0f, 1.82f); box.center = new Vector3(0f, 0.6f, 0f); box.isTrigger = false; }
            var rb = go.GetComponent<Rigidbody>();
            if (rb != null) { rb.isKinematic = true; rb.useGravity = false; }
            var bike = go.AddComponent<PlayerBike>();
            bike.contentJson = json;
            bike.rig = go.GetComponent<Iwatsuki.IwVehicleRig>();
            var body = new List<Renderer>(); var legs = new List<Renderer>();
            foreach (var r in go.GetComponentsInChildren<Renderer>(true))
            {
                string n = r.name;
                if (n.StartsWith("Rider_Body")) body.Add(r);
                else if (n.StartsWith("Rider_Thigh") || n.StartsWith("Rider_Shin") || IsArm(n)) legs.Add(r);
            }
            if (vm != null) vm.bike = bike;
            bike.riderBody = body.ToArray(); bike.riderLegs = legs.ToArray();
            bike.solid = box != null ? new Collider[] { box } : new Collider[0];
            bike.profileId = content != null ? content.defaultProfile : "mamachari";
            bike.homeSpot = "home";
            bike.verb = "Use";
            foreach (var r in bike.riderBody) r.enabled = false;
            foreach (var r in bike.riderLegs) r.enabled = false;
            return bike;
        }

        /// <summary>The player's mamachari from PlayerBike.fbx (Tools/world/bike/bike_build.py): every moving part under an
        /// identity-rotation pivot at its origin (the traffic builder's pattern), the bar, front wheel, levers, bell lever, lamp lens and
        /// hands under the steer pivot; IwVehicleRig spins the wheels and the crank and puts the legs on the pedals; BikeViewmodel
        /// turns the bar, pulls the levers, folds the stand and lights the lamp, RideArms holds the arms between shoulder and hand. Materials: Assets/Game/Art/Bike/Materials from the
        /// JSON table (Standard; the lit lens has GI flag None, TL-22 trap). Collider: the frame box, kinematic body.</summary>
        static GameObject BuildBikeModel(Transform holder, GameObject model, out BikeViewmodel vm)
        {
            var info = J.O(J.Parse(File.ReadAllText(BikeModelInfoPath)));
            var root = new GameObject("PlayerBike"); root.transform.SetParent(holder, false);
            var rig = root.AddComponent<Iwatsuki.IwVehicleRig>();
            rig.type = 6;
            rig.length = J.F(info, "length", 1.86f); rig.width = J.F(info, "width", 0.6f); rig.wheelbase = J.F(info, "wheelbase", 1.08f); rig.wheelRadius = J.F(info, "wheelRadius", 0.343f);
            var inst = (GameObject)Object.Instantiate(model);
            inst.name = "Model"; inst.transform.SetParent(root.transform, false);
            var all = new Dictionary<string, Transform>();
            foreach (var t in inst.GetComponentsInChildren<Transform>(true)) all[t.name] = t;
            System.Func<string, Transform> find = n => { Transform x; return all.TryGetValue(n, out x) ? x : null; };
            // orientation: the front wheel must sit ahead of the origin (vehicle +z); flip 180 if the import came in backwards
            var wf = find("WheelF_LOD0");
            if (wf != null && root.transform.InverseTransformPoint(wf.position).z < 0f) inst.transform.localRotation = Quaternion.Euler(0f, 180f, 0f);
            // materials
            Directory.CreateDirectory(BikeMatDir);
            var mats = J.O(info, "materials");
            var cache = new Dictionary<string, Material>();
            foreach (var r in inst.GetComponentsInChildren<Renderer>(true))
            {
                var ms = r.sharedMaterials;
                for (int i = 0; i < ms.Length; i++) if (ms[i] != null) ms[i] = BikeMat(IwMaterialBuilder.CleanName(ms[i].name), mats, cache);
                r.sharedMaterials = ms;
                r.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.BlendProbes;
                r.reflectionProbeUsage = UnityEngine.Rendering.ReflectionProbeUsage.Off;
                bool fp = IsArm(r.name) || r.name.StartsWith("Rider_");
                r.shadowCastingMode = fp ? UnityEngine.Rendering.ShadowCastingMode.Off : UnityEngine.Rendering.ShadowCastingMode.On;
                r.receiveShadows = true;
                r.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
                GameObjectUtility.SetStaticEditorFlags(r.gameObject, 0);
            }
            System.Func<string, Transform, string, Transform> pivot = (src, parent, name) =>
            {
                var m = find(src); if (m == null) return null;
                var pv = new GameObject(name).transform; pv.SetParent(root.transform, false);
                pv.position = m.position; pv.rotation = root.transform.rotation;
                if (parent != null) pv.SetParent(parent, true);
                m.SetParent(pv, true);
                return pv;
            };
            var steer = pivot("Steer_LOD0", null, "Steer");
            var wheelF = pivot("WheelF_LOD0", steer, "WheelF");
            var wheelR = pivot("WheelR_LOD0", null, "WheelR");
            rig.wheels = new[] { wheelF, wheelR }; rig.wheelFront = new[] { true, false };
            rig.crank = pivot("Crank_LOD0", null, "Crank");
            var cj = J.O(info, "crank"); rig.crankLen = J.F(cj, "length", 0.17f);
            rig.thighLen = J.F(info, "thigh", 0.44f); rig.shinLen = J.F(info, "shin", 0.46f);
            var th = new List<Transform>(); var sh = new List<Transform>(); var px = new List<float>();
            foreach (var side in new[] { "L", "R" })
            {
                var a = pivot("Rider_Thigh" + side + "_LOD0", null, "Thigh" + side);
                var b = pivot("Rider_Shin" + side + "_LOD0", null, "Shin" + side);
                if (a == null || b == null) continue;
                th.Add(a); sh.Add(b); px.Add(J.F(J.O(J.O(info, "legs"), side), "pedalX"));
            }
            rig.thigh = th.ToArray(); rig.shin = sh.ToArray(); rig.pedalX = px.ToArray();
            rig.riderRenderers = new Renderer[0];
            vm = root.AddComponent<BikeViewmodel>();
            vm.steer = steer;
            var sj = J.O(info, "steer");
            var ax = J.V3(J.Get(sj, "axis"));
            vm.steerAxis = ax.HasValue && ax.Value.sqrMagnitude > 0.5f ? ax.Value.normalized : Vector3.up;
            vm.leverL = pivot("LeverL_LOD0", steer, "LeverL"); vm.leverR = pivot("LeverR_LOD0", steer, "LeverR");
            vm.leverPullDeg = J.F(J.O(info, "levers"), "pullDeg", 14f);
            vm.bellLever = pivot("BellLever_LOD0", steer, "BellLever");
            vm.stand = pivot("Stand_LOD0", null, "Stand");
            vm.standUpDeg = J.F(J.O(info, "stand"), "upDeg", 100f);
            var lensPivot = pivot("LampLens_LOD0", steer, "LampLens");
            vm.arms = BuildArms(root.transform, steer, find, info);
            vm.lens = lensPivot != null ? lensPivot.GetComponentInChildren<Renderer>() : null;
            vm.lensOff = vm.lens != null ? vm.lens.sharedMaterial : null;
            var em = J.V3(J.Get(J.O(info, "lens"), "onEmission"));
            vm.lensOn = LensOn(vm.lensOff, em.HasValue ? new Color(em.Value.x, em.Value.y, em.Value.z) : new Color(1.8f, 1.7f, 1.45f));
            // road glow: the traffic glow mesh (a fan from 1 m to 13 m ahead of its origin; two-wheeler scale, so about 0.6 to 8 m
            // ahead of the lamp) or, without it, a quad 2.4 m ahead; child of the steer pivot so it follows the bar
            var gl = new GameObject("RoadGlow"); gl.transform.SetParent(steer != null ? steer : root.transform, false);
            var gm = AssetDatabase.LoadAssetAtPath<Mesh>(GlowMeshPath);
            gl.transform.position = root.transform.TransformPoint(new Vector3(0f, 0.03f, gm != null ? 0.6f : 2.4f));
            gl.transform.rotation = root.transform.rotation;
            if (gm != null) gl.transform.localScale = new Vector3(0.55f, 1f, 0.62f);
            else { gm = Resources.GetBuiltinResource<Mesh>("Quad.fbx"); gl.transform.rotation = root.transform.rotation * Quaternion.Euler(90f, 0f, 0f); gl.transform.localScale = new Vector3(1.6f, 2.4f, 1f); }
            gl.AddComponent<MeshFilter>().sharedMesh = gm;
            var gr = gl.AddComponent<MeshRenderer>(); gr.sharedMaterial = GlowMat();
            gr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; gr.receiveShadows = false;
            gr.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.Off; gr.reflectionProbeUsage = UnityEngine.Rendering.ReflectionProbeUsage.Off;
            gl.SetActive(false);
            vm.roadGlow = gl;
            // collider (the frame, no rider) and a kinematic body like the stand-in
            var bc = root.AddComponent<BoxCollider>(); bc.size = new Vector3(0.6f, 1.0f, 1.86f); bc.center = new Vector3(0f, 0.6f, 0f);
            var rb = root.AddComponent<Rigidbody>(); rb.isKinematic = true; rb.useGravity = false;
            Iwatsuki.EditorTools.IwWorldBuilder.AddContactQuad(root, "PlayerBike", rig.width, rig.length, false);      // graphics loop r1: stands on the ground
            foreach (var t in root.GetComponentsInChildren<Transform>(true)) GameObjectUtility.SetStaticEditorFlags(t.gameObject, 0);
            return root;
        }

        /// <summary>A part of the rider's arms (Tools/world/people/people.py arm()).</summary>
        static bool IsArm(string name) { return name.StartsWith("Hand") || name.StartsWith("Forearm") || name.StartsWith("Upperarm"); }

        /// <summary>The rider's arms of the bike and the scooter: pivots at the joints that the model's JSON names, the hand under the steer pivot, the other
        /// two straight under the vehicle, where RideArms sets them. One light sample for all six parts: two that asked the probes on their own would show
        /// the joint as a step of light.</summary>
        static RideArms BuildArms(Transform root, Transform steer, System.Func<string, Transform> find, Dictionary<string, object> info)
        {
            var list = new List<RideArms.Arm>(); var table = J.O(info, "arms");
            foreach (var side in new[] { "L", "R" })
            {
                var j = J.O(table, side);
                Vector3? s = J.V3(J.Get(j, "shoulder")), e = J.V3(J.Get(j, "elbow")), w = J.V3(J.Get(j, "wrist"));
                Transform hand = find("Hand" + side + "_LOD0"), fore = find("Forearm" + side + "_LOD0"), upper = find("Upperarm" + side + "_LOD0");
                if (steer == null || !s.HasValue || !e.HasValue || !w.HasValue || hand == null || fore == null || upper == null) continue;
                System.Func<Transform, string, Vector3, Transform> joint = (part, name, at) =>
                {
                    var pv = new GameObject(name + side).transform; pv.SetParent(root, false); pv.localPosition = at;
                    part.SetParent(pv, true); part.GetComponent<Renderer>().probeAnchor = steer;
                    return pv;
                };
                var a = new RideArms.Arm { shoulder = s.Value, elbow = e.Value, wrist = w.Value };
                a.hand = joint(hand, "Hand", a.wrist); a.fore = joint(fore, "Forearm", a.elbow); a.upper = joint(upper, "Upperarm", a.shoulder);
                a.hand.SetParent(steer, true);
                list.Add(a);
            }
            return new RideArms { sides = list.ToArray() };
        }

        static Material BikeMat(string name, Dictionary<string, object> table, Dictionary<string, Material> cache)
        {
            Material m;
            if (cache.TryGetValue(name, out m)) return m;
            if (name.StartsWith(IwWorldBuilder.FigurePrefix)) return cache[name] = IwWorldBuilder.FigureMaterial(name);      // the rider's own arms and legs (FR-330)
            string path = BikeMatDir + "/" + name + ".mat";
            m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null) { m = new Material(Shader.Find("Standard")); AssetDatabase.CreateAsset(m, path); }
            var d = J.O(table, name);
            var c = J.V3(J.Get(d, "color"));
            m.color = c.HasValue ? new Color(c.Value.x, c.Value.y, c.Value.z) : Color.grey;
            m.SetFloat("_Glossiness", J.F(d, "smoothness", 0.3f)); m.SetFloat("_Metallic", J.F(d, "metallic", 0f));
            m.enableInstancing = true;
            EditorUtility.SetDirty(m);
            cache[name] = m;
            return m;
        }

        static Material LensOn(Material off, Color emission)
        {
            string path = BikeMatDir + "/IW_BK_LampLens_On.mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null) { m = off != null ? new Material(off) : new Material(Shader.Find("Standard")); AssetDatabase.CreateAsset(m, path); }
            else if (off != null) { m.shader = off.shader; m.CopyPropertiesFromMaterial(off); }      // shader first: its change resets the render queue
            m.EnableKeyword("_EMISSION");
            m.SetColor("_EmissionColor", emission);
            m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;   // not EmissiveIsBlack (TL-22 trap)
            m.enableInstancing = true;
            EditorUtility.SetDirty(m);
            return m;
        }

        static Material GlowMat()
        {
            string path = BikeMatDir + "/BK_RoadGlow.mat";
            var sh = Shader.Find("Legacy Shaders/Particles/Additive");
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null) { m = new Material(sh); AssetDatabase.CreateAsset(m, path); }
            m.shader = sh; m.SetColor("_TintColor", new Color(0.5f, 0.47f, 0.4f, 0.11f)); m.enableInstancing = true;
            EditorUtility.SetDirty(m);
            return m;
        }

        /// <summary>BikeAudio on the bike with its clips (own synthesis from Tools/bike_audio/bike_audio.py; freewheel and bell reuse the
        /// traffic clips, CC0, already in CREDITS) and the Prop3D source preset. Public for the tests.</summary>
        public static BikeAudio WireBikeAudio(PlayerBike bike)
        {
            var a = bike.GetComponent<BikeAudio>();
            if (a == null) a = bike.gameObject.AddComponent<BikeAudio>();
            a.bike = bike;
            a.preset = AssetDatabase.LoadAssetAtPath<FtfAudioSourcePreset>(BikePresetPath);
            System.Func<string, AudioClip> L = n => AssetDatabase.LoadAssetAtPath<AudioClip>(BikeAudioDir + "/" + n + ".wav");
            a.tyreAsphalt = L("Bike_Tyre_Asphalt"); a.tyreGrass = L("Bike_Tyre_Grass"); a.chain = L("Bike_Chain"); a.wind = L("Bike_Wind");
            a.brakeSqueal = L("Bike_Brake_Squeal"); a.brakeRub = L("Bike_Brake_Rub"); a.flatFlap = L("Bike_Flat_Flap"); a.chainRattle = L("Bike_Chain_Rattle");
            a.standUp = L("Bike_Stand_Up"); a.standDown = L("Bike_Stand_Down"); a.lockClick = L("Bike_Lock"); a.basketRattle = L("Bike_Basket_Rattle");
            a.freewheel = AssetDatabase.LoadAssetAtPath<AudioClip>(Iwatsuki.EditorTools.IwWorldBuilder.TrafficAudioDir + "/Traffic_Freewheel.wav");
            a.bell = AssetDatabase.LoadAssetAtPath<AudioClip>(Iwatsuki.EditorTools.IwWorldBuilder.TrafficAudioDir + "/Traffic_Bell.wav");
            return a;
        }

        /// <summary>One NoRideZone per bike.json zone under parent/Zones. Returns the count.</summary>
        public static int BuildZones(Transform parent, BikeContent content) { return BuildZoneList(parent, "Zones", content.zones); }

        /// <summary>One NoRideZone per zone row under parent/holderName (bike.json, share.json). Returns the count.</summary>
        public static int BuildZoneList(Transform parent, string holderName, List<RideZone> zones)
        {
            var zt = new GameObject(holderName).transform; zt.SetParent(parent, false);
            int n = 0;
            foreach (var z in zones)
            {
                var go = new GameObject("Zone_" + z.id); go.transform.SetParent(zt, false);
                var nz = go.AddComponent<NoRideZone>();
                nz.kind = z.kind == "nopark" ? RideZoneKind.NoPark : RideZoneKind.NoRide;
                nz.reason = z.reason ?? "";
                nz.motorOnly = z.motorOnly;
                if (z.outline != null && z.outline.Length >= 6)
                {
                    var pts = new Vector2[z.outline.Length / 2];
                    for (int i = 0; i < pts.Length; i++) pts[i] = new Vector2(z.outline[2 * i], z.outline[2 * i + 1]);
                    nz.outline = pts; nz.size = new Vector3(0f, z.height, 0f);
                    go.transform.position = new Vector3(pts[0].x, -1f, pts[0].y);
                }
                else
                {
                    go.transform.SetPositionAndRotation(new Vector3(z.x, -1f, z.z), Quaternion.Euler(0f, z.yaw, 0f));
                    nz.size = new Vector3(z.sizeX, z.height, z.sizeZ);
                }
                n++;
            }
            return n;
        }
    }
}
