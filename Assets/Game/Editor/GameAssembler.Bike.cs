// GameAssembler.Bike.cs  -  step "Bike" of the game assembly (Design/Bike/BUILD_PROMPT.md 6.11; DECISIONS BK-1, BK-7). Generator code only:
// every assembler run rebuilds GameRuntime/Bike (the player's bike at its home spot from Assets/Game/Content/bike.json, and one
// NoRideZone per zone row) and puts a BikeRider next to GamePlayer. The bike is the AI traffic mesh Veh_Bicycle (the stand-in until B3):
// its layer goes from Vehicle (8) to Default so the traffic system and its physics checks ignore it, its box collider shrinks to the
// frame (no rider), the rider's body is hidden and its legs show only while the player rides. The assembler only replaces
// GameRuntime, so no re-bake is needed (AssembleAllBatch is the bike's patch batch too).
using UnityEditor;
using UnityEngine;

namespace Game.EditorTools
{
    public static partial class GameAssembler
    {
        public const string BikeJsonPath = "Assets/Game/Content/bike.json";
        public const string BikePrefabPath = "Assets/Iwatsuki/Generated/Traffic/Veh_Bicycle.prefab";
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

            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(BikePrefabPath);
            c.Check("bike: stand-in mesh Veh_Bicycle present", prefab != null, BikePrefabPath);
            var bike = BuildBike(c.root.transform, prefab, json, content);
            Physics.SyncTransforms();
            int zones = BuildZones(bike.transform.parent, content);
            c.Check("bike: no-ride zones built from bike.json", zones == content.zones.Count, zones + " zones");
            var home = content.Spot("home");
            if (home != null)
            {
                var p = PlayerBike.GroundAt(new Vector3(home.x, 20f, home.z));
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
            c.Log("bike: Veh_Bicycle stand-in at " + bike.transform.position.ToString("0.00") + ", " + zones + " zones, profile " + bike.profileId);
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
        public static PlayerBike BuildBike(Transform runtimeRoot, GameObject prefab, TextAsset json, BikeContent content)
        {
            var holder = runtimeRoot.Find("Bike");
            if (holder != null) Object.DestroyImmediate(holder.gameObject);
            holder = new GameObject("Bike").transform; holder.SetParent(runtimeRoot, false);
            GameObject go;
            if (prefab != null) { go = (GameObject)PrefabUtility.InstantiatePrefab(prefab, holder); PrefabUtility.UnpackPrefabInstance(go, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction); }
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
            var body = new System.Collections.Generic.List<Renderer>(); var legs = new System.Collections.Generic.List<Renderer>();
            foreach (var r in go.GetComponentsInChildren<Renderer>(true))
            {
                string n = r.name;
                if (n.StartsWith("Rider_Body")) body.Add(r);
                else if (n.StartsWith("Rider_Thigh") || n.StartsWith("Rider_Shin")) legs.Add(r);
            }
            bike.riderBody = body.ToArray(); bike.riderLegs = legs.ToArray();
            bike.solid = box != null ? new Collider[] { box } : new Collider[0];
            bike.profileId = content != null ? content.defaultProfile : "mamachari";
            bike.homeSpot = "home";
            bike.verb = "Use";
            foreach (var r in bike.riderBody) r.enabled = false;
            foreach (var r in bike.riderLegs) r.enabled = false;
            return bike;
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
        public static int BuildZones(Transform parent, BikeContent content)
        {
            var zt = new GameObject("Zones").transform; zt.SetParent(parent, false);
            int n = 0;
            foreach (var z in content.zones)
            {
                var go = new GameObject("Zone_" + z.id); go.transform.SetParent(zt, false);
                var nz = go.AddComponent<NoRideZone>();
                nz.kind = z.kind == "nopark" ? RideZoneKind.NoPark : RideZoneKind.NoRide;
                nz.reason = z.reason ?? "";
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
