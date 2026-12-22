// CarriageBuilder.cs  -  builds a Tobu Urban Park Line commuter car from code (Design/Train/CONTRACT.md "Helper 2"): a 20 m car like the
// 60000 series (research station_and_line.md §4): aluminium/stainless body with Future Blue + Bright Green stripes, 4 double doors a side,
// all-longitudinal seats (blue; brown priority seats at the car ends), yellow grab poles at the doors, straps, luggage racks, white ceiling
// with LED strips, wood-grain end walls with glass gangway doors, an LCD above every door.
//   Numbers: Assets/Game/Runtime/Rail/RailLayout.cs (car-local axes: origin = car centre at rail top, +x along the car, +z = the car's
//   left side, L = +z). Only the detail sizes that RailLayout does not define live here (section "detail sizes").
//   Performance: one mesh per part kind shared by every car of the same variant (saved under Meshes/Car), materials from one atlas
//   (Materials/Car): a car is Body + Body/Glass + Interior + Straps + 16 door leaves + 8 LCD quads (+ cab lamps). See CarNames for the tree.
//   staticBake = true (cruise scene): Body / Interior ContributeGI | BatchingStatic | Occluder | Occludee | ReflectionProbeStatic, lightmap
//   UVs; the LEDs emit (look only), the light comes from the set's baked lights. staticBake = false (moving trains): nothing static, probe
//   lit, the interior material glows faintly (Car_Interior_Lit) so the car reads lit from the platform; no lights on the car.
// Files: CarriageBuilder.cs (API, tree, colliders), .Mesh.cs (mesh kit and all car meshes), .Materials.cs (atlas, materials),
// .Cruise.cs (the Train_Interior set: scenery strips, lights, probes, bounds).
using System;
using System.Collections.Generic;
using Iwatsuki.EditorTools;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace Game.EditorTools
{
    /// <summary>Child paths of a car built by CarriageBuilder (relative to the car root). L = the car's +z side, R = -z; door / LCD index i
    /// = 0..3 over RailLayout.DoorX. No editor dependencies: the file can move to the runtime assembly as it is.</summary>
    public static class CarNames
    {
        public const string Body = "Body";                 // outside shell, one renderer (Car_Body)
        public const string Glass = "Body/Glass";          // every pane of the car (side windows, gangway doors), one renderer (Car_Glass)
        public const string Interior = "Interior";         // floor, walls, ceiling + LED strips, seats, poles, racks, end walls, one renderer
        public const string Doors = "Doors";
        public const string Lcd = "Lcd";
        public const string Seats = "Seats";
        public const string Straps = "Straps";             // staticBake: Straps/L00.. Straps/R00.. (one renderer each, pivot at the bar);
        public const string StrapsAll = "Straps/All";      // moving trains: one combined renderer
        public const string Speakers = "Speakers";
        public const string Colliders = "Colliders";
        public const string Inside = "Inside";             // BoxCollider trigger over the passenger room (layer Ignore Raycast)
        public const string Lamps = "Lamps";               // cab cars only: Lamps/HeadP, TailP (+x end), HeadN, TailN (-x end)
        public const string CruiseRoot = "TrainInterior";  // BuildCruiseSet root
        public const string CruiseCar = "Car";             // the static car of the cruise set, at the origin
        public const string Scenery = "Scenery";

        public static string Side(int side) { return side > 0 ? "L" : "R"; }
        /// <summary>Door leaf: "a" slides -x, "b" slides +x (localPosition.x += -/+ DoorTravel when open).</summary>
        public static string DoorLeaf(int side, int i, bool a) { return Doors + "/" + Side(side) + i + (a ? "a" : "b"); }
        /// <summary>BoxCollider that closes door opening i (enabled = closed).</summary>
        public static string DoorBlock(int side, int i) { return Doors + "/" + Side(side) + i + "Block"; }
        public static string LcdQuad(int side, int i) { return Lcd + "/" + Side(side) + i; }
        /// <summary>Seat n: eye position of a seated passenger, forward = across the car. Numbered L side by ascending x, then R side.</summary>
        public static string Seat(int n) { return Seats + "/S" + n; }
        public static string Speaker(int k) { return Speakers + "/S" + k; }
        public static string Strap(int side, int k) { return Straps + "/" + Side(side) + k.ToString("00"); }
        public static string LampHead(int end) { return Lamps + "/Head" + (end > 0 ? "P" : "N"); }
        public static string LampTail(int end) { return Lamps + "/Tail" + (end > 0 ? "P" : "N"); }
        /// <summary>Car i (0 = car 1, the Omiya end, -x) of a train built by BuildTrain.</summary>
        public static string TrainCar(int i) { return "Car" + i; }
        public const float DoorTravel = 0.65f;             // leaf travel when open (CONTRACT.md)
    }

    public static partial class CarriageBuilder
    {
        // ------------------------------------------------------------------ public API
        public const int CabNone = 0, CabNeg = 1, CabPos = 2, CabBoth = 3;   // which ends of a car carry a cab (Neg = -x end)

        /// <summary>One car in car-local axes under `parent` (CONTRACT.md). cab = a cab at the +x end. staticBake: see the file header.</summary>
        public static GameObject BuildCar(Transform parent, string name, bool cab, bool staticBake, List<string> log)
        {
            return BuildCar(parent, name, cab ? CabPos : CabNone, false, staticBake, log);
        }

        /// <summary>Full form: cabEnds = CabNone / CabNeg / CabPos / CabBoth; pantograph = a folded single-arm pantograph over the +x bogie.</summary>
        public static GameObject BuildCar(Transform parent, string name, int cabEnds, bool pantograph, bool staticBake, List<string> log)
        {
            var o = new CarOptions { cabEnds = cabEnds, pantograph = pantograph, staticBake = staticBake, simple = false };
            return BuildCarInternal(parent, name, o, log);
        }

        /// <summary>A train of `cars` cars at RailLayout.CarCenterX(i, cars) under one root named `name`; cabs at both ends, pantographs on the
        /// 2nd and the 2nd-last car (4+ cars). Lamps: head lamps lit at the +x end, tail lamps at the -x end (the runtime flips them).</summary>
        public static GameObject BuildTrain(Transform parent, string name, int cars, bool staticBake, List<string> log, bool night = false)
        {
            cars = Mathf.Max(1, cars);
            var root = new GameObject(name);
            root.transform.SetParent(parent, false);
            for (int i = 0; i < cars; i++)
            {
                int cab = (i == 0 ? CabNeg : 0) | (i == cars - 1 ? CabPos : 0);
                bool panto = cars >= 4 && (i == 1 || i == cars - 2);
                var car = BuildCarInternal(root.transform, CarNames.TrainCar(i), new CarOptions { cabEnds = cab, pantograph = panto, staticBake = staticBake, night = night }, log);
                car.transform.localPosition = new Vector3(RailLayout.CarCenterX(i, cars), 0f, 0f);
            }
            SetLampsForDirection(root, +1);
            Log(log, "BuildTrain " + name + ": " + cars + " cars, " + CountRenderers(root) + " renderers, staticBake " + staticBake);
            return root;
        }

        /// <summary>The body of a train at the platform takes its light from the platform side: the probe under the car sees only the dark track.</summary>
        public static void LightFrom(GameObject train, float side)
        {
            foreach (Transform car in train.transform)
            {
                var a = Child(car, "LightAnchor", new Vector3(0f, RailLayout.PlatformTopY + 1.6f, side * 2.05f)).transform;
                foreach (var r in car.GetComponentsInChildren<MeshRenderer>(true)) if (Array.IndexOf(r.sharedMaterials, s_mats["Car_Body"]) >= 0) r.probeAnchor = a;
            }
        }

        /// <summary>Head lamps on at the end the train moves towards (dir +1 = +x), tail lamps at the other end; works on a train root or a car.</summary>
        public static void SetLampsForDirection(GameObject trainOrCar, int dir)
        {
            foreach (var r in trainOrCar.GetComponentsInChildren<MeshRenderer>(true))
            {
                string n = r.gameObject.name;
                if (r.transform.parent == null || r.transform.parent.name != CarNames.Lamps) continue;
                bool posEnd = n.EndsWith("P", StringComparison.Ordinal);
                bool head = n.StartsWith("Head", StringComparison.Ordinal);
                bool front = (dir > 0) == posEnd;
                r.enabled = head ? front : !front;
            }
        }

        // ------------------------------------------------------------------ detail sizes (what RailLayout does not define)
        const float F = RailLayout.CarFloorY;
        const float HalfBody = RailLayout.CarBodyLength * 0.5f;      // 9.75
        const float HalfW = RailLayout.CarWidth * 0.5f;              // 1.40 outer skin
        const float InW = RailLayout.CarInnerWidth * 0.5f;           // 1.30 inner skin
        const float LeafZ = (HalfW + InW) * 0.5f;                    // door leaves slide between the skins
        const float EndInner = HalfBody - 0.15f;                     // inner face of the end walls
        const float CeilY = F + RailLayout.CarCeiling;               // flat ceiling
        const float WallTopY = CeilY - 0.15f;                        // where the ceiling cove starts
        const float CoveZ = 1.00f;                                   // flat ceiling half width
        const float SkinBottom = F - 0.15f;                          // lower edge of the side skin
        const float SideTop = 3.60f, RoofCrown = 3.85f;              // eave and roof crown (roof gear up to RailLayout.CarHeight)
        const float WinSill = F + 0.88f, WinTop = F + 1.80f;         // side windows
        const float DoorTop = F + RailLayout.DoorHeight;
        const float GreenLo = F + 0.59f, BlueLo = F + 0.65f, BlueHi = F + 0.83f;     // lower stripes (Bright Green under Future Blue)
        const float TopGreenLo = 3.34f, TopBlueLo = 3.38f, TopBlueHi = 3.48f;         // upper stripes under the eave
        const float GangwayHalfW = 0.40f, GangwayH = 1.90f;
        const float CabDepth = 1.20f;                                // cab behind a partition at x = +-(HalfBody - CabDepth)
        const float CabWallX = HalfBody - CabDepth;
        const float SeatPitch = 0.46f;                               // 60000: 460 mm per seat
        const float StrapBarY = F + 1.98f, StrapBarZ = 0.80f;
        const float RackY = F + 1.75f;
        const float LcdY = F + 2.06f, LcdW = 0.62f, LcdH = 0.24f;    // CONTRACT: quad 0.62 x 0.24 above each door
        const float DoorHeaderH = 0.38f, DoorHeaderD = 0.07f;
        const float SeatEyeY = 1.15f;                                // CONTRACT: eye 1.15 m above the floor
        const float BogieX = 6.9f;
        const int MiddleBaySeats = 7, EndBaySeats = 3;
        const float InteriorLightmapScale = 3f;                      // 15 texels per metre in the car: shade under the racks and behind the seats

        // ------------------------------------------------------------------ internals
        struct CarOptions
        {
            public int cabEnds;
            public Material glass;                        // null: Car_Glass
            public bool pantograph, staticBake, simple, night;   // simple = cruise neighbour car: no colliders, trigger, seats, speakers, LCDs
            public bool Cab(int end) { return (cabEnds & (end > 0 ? CabPos : CabNeg)) != 0; }
        }

        const StaticEditorFlags BakeFlags = StaticEditorFlags.ContributeGI | StaticEditorFlags.BatchingStatic | StaticEditorFlags.OccluderStatic |
                                            StaticEditorFlags.OccludeeStatic | StaticEditorFlags.ReflectionProbeStatic;
        const StaticEditorFlags GlassFlags = StaticEditorFlags.BatchingStatic | StaticEditorFlags.OccludeeStatic;
        const int IgnoreRaycastLayer = 2;

        static void Log(List<string> log, string s)
        {
            s = "CarriageBuilder: " + s;
            if (log != null) log.Add(s);
            Debug.Log(s);
        }

        static void Warn(List<string> log, string s)
        {
            s = "CarriageBuilder WARN: " + s;
            if (log != null) log.Add(s);
            Debug.LogWarning(s);
        }

        static int CountRenderers(GameObject go) { return go.GetComponentsInChildren<Renderer>(true).Length; }

        static GameObject Child(Transform parent, string name, Vector3 pos = default(Vector3), Quaternion? rot = null)
        {
            var g = new GameObject(name);
            g.transform.SetParent(parent, false);
            g.transform.localPosition = pos;
            g.transform.localRotation = rot ?? Quaternion.identity;
            return g;
        }

        static MeshRenderer AddRenderer(GameObject g, Mesh mesh, Material[] mats, bool staticPart, bool shadows, bool reflections = true)
        {
            g.AddComponent<MeshFilter>().sharedMesh = mesh;
            var r = g.AddComponent<MeshRenderer>();
            r.sharedMaterials = mats;
            r.shadowCastingMode = shadows ? ShadowCastingMode.On : ShadowCastingMode.Off;
            r.receiveShadows = true;
            r.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
            r.reflectionProbeUsage = reflections ? ReflectionProbeUsage.BlendProbes : ReflectionProbeUsage.Off;
            r.lightProbeUsage = staticPart ? LightProbeUsage.Off : LightProbeUsage.BlendProbes;
            if (!staticPart) GameObjectUtility.SetStaticEditorFlags(g, 0);
            return r;
        }

        /// <summary>Door bays along one side: x range between door openings (or a door and an end / cab wall), seat count, priority flag.</summary>
        struct Bay { public float x0, x1; public int seats; public bool priority, endBay; public int end; }

        static float XA(CarOptions o) { return o.Cab(-1) ? -CabWallX : -EndInner; }
        static float XB(CarOptions o) { return o.Cab(+1) ? CabWallX : EndInner; }

        static List<Bay> Bays(CarOptions o)
        {
            var dx = RailLayout.DoorX;
            float hw = RailLayout.DoorWidth * 0.5f;
            var list = new List<Bay>();
            list.Add(new Bay { x0 = XA(o), x1 = dx[0] - hw, seats = o.Cab(-1) ? 0 : EndBaySeats, priority = true, endBay = true, end = -1 });
            for (int i = 0; i + 1 < dx.Length; i++)
                list.Add(new Bay { x0 = dx[i] + hw, x1 = dx[i + 1] - hw, seats = MiddleBaySeats, priority = false });
            list.Add(new Bay { x0 = dx[dx.Length - 1] + hw, x1 = XB(o), seats = o.Cab(+1) ? 0 : EndBaySeats, priority = true, endBay = true, end = +1 });
            return list;
        }

        /// <summary>Seat run of a bay: centred between its partitions, SeatPitch per seat.</summary>
        static void SeatRun(Bay b, out float s0, out float s1)
        {
            float len = b.seats * SeatPitch;
            float c = (b.x0 + b.x1) * 0.5f;
            if (b.endBay) c = b.end < 0 ? b.x1 - 0.08f - len * 0.5f : b.x0 + 0.08f + len * 0.5f;   // against the door-side partition
            s0 = c - len * 0.5f; s1 = c + len * 0.5f;
        }

        /// <summary>Window openings of one side (x0, x1): two panes per middle bay, one in each end bay (none at a cab end).</summary>
        static List<Vector2> Windows(CarOptions o)
        {
            var w = new List<Vector2>();
            foreach (var b in Bays(o))
            {
                if (b.endBay)
                {
                    if (o.Cab(b.end)) continue;
                    float a = b.end < 0 ? b.x0 + 0.25f : b.x0 + 0.27f, z = b.end < 0 ? b.x1 - 0.27f : b.x1 - 0.25f;
                    w.Add(new Vector2(a, z));
                }
                else
                {
                    float c = (b.x0 + b.x1) * 0.5f, half = (b.x1 - b.x0) * 0.5f - 0.22f;
                    w.Add(new Vector2(c - half, c - 0.05f));
                    w.Add(new Vector2(c + 0.05f, c + half));
                }
            }
            return w;
        }

        // ------------------------------------------------------------------ the car
        static GameObject BuildCarInternal(Transform parent, string name, CarOptions o, List<string> log)
        {
            EnsureAssets(log);
            var car = new GameObject(name);
            car.transform.SetParent(parent, false);
            var meshes = CarMeshes(o, log);
            Material interiorMat = o.staticBake ? (o.night ? s_mats["Car_Interior_Night"] : MatInteriorBaked) : o.night ? s_mats["Car_Interior_Lit_Night"] : MatInteriorLit;

            // Body (+ Glass child)
            var body = Child(car.transform, CarNames.Body);
            var rb = AddRenderer(body, meshes.body, new[] { MatBody }, o.staticBake, true);
            var glass = Child(body.transform, "Glass");
            var rg = AddRenderer(glass, meshes.glass, new[] { o.glass ?? MatGlass }, o.staticBake, false);
            var interior = Child(car.transform, CarNames.Interior);
            var ri = AddRenderer(interior, meshes.interior, new[] { interiorMat }, o.staticBake, true);
            if (o.staticBake)
            {
                GameObjectUtility.SetStaticEditorFlags(body, BakeFlags);
                GameObjectUtility.SetStaticEditorFlags(interior, BakeFlags);
                GameObjectUtility.SetStaticEditorFlags(glass, GlassFlags);
                rb.scaleInLightmap = BodyLightmapScale;          // the outside is seen only through the gangway / not at all in the cruise
                ri.scaleInLightmap = InteriorLightmapScale;
                rg.lightProbeUsage = LightProbeUsage.BlendProbes;
            }

            // Doors: 16 leaves (own renderers), 8 Block colliders
            var doors = Child(car.transform, CarNames.Doors);
            for (int s = 1; s >= -1; s -= 2)
                for (int i = 0; i < RailLayout.DoorX.Length; i++)
                {
                    float dx = RailLayout.DoorX[i];
                    var rot = s > 0 ? Quaternion.identity : Quaternion.Euler(0f, 180f, 0f);     // leaf mesh: outer face +z
                    for (int k = 0; k < 2; k++)
                    {
                        bool a = k == 0;
                        float cx = dx + (a ? -1f : 1f) * LeafW * 0.5f;
                        var leaf = Child(doors.transform, CarNames.Side(s) + i + (a ? "a" : "b"), new Vector3(cx, F + LeafH * 0.5f, s * LeafZ), rot);
                        AddRenderer(leaf, meshes.leaf, new[] { MatBody, o.glass ?? MatGlass }, false, true);
                    }
                    if (!o.simple)
                    {
                        var blk = Child(doors.transform, CarNames.Side(s) + i + "Block", new Vector3(dx, F + RailLayout.DoorHeight * 0.5f, s * LeafZ));
                        var bc = blk.AddComponent<BoxCollider>();
                        bc.size = new Vector3(RailLayout.DoorWidth, RailLayout.DoorHeight, HalfW - InW);
                    }
                }

            if (!o.simple)
            {
                // LCD quads above each door (inside), own material instance at run time (renderer.material), shared screen material here
                var lcd = Child(car.transform, CarNames.Lcd);
                for (int s = 1; s >= -1; s -= 2)
                    for (int i = 0; i < RailLayout.DoorX.Length; i++)
                    {
                        // quad mesh faces -z (like Unity's Quad): L side as is (seen from inside, looking +z), R side turned 180
                        var q = Child(lcd.transform, CarNames.Side(s) + i, new Vector3(RailLayout.DoorX[i], LcdY, s * (InW - DoorHeaderD - 0.002f)),
                                      s > 0 ? Quaternion.identity : Quaternion.Euler(0f, 180f, 0f));
                        AddRenderer(q, meshes.lcd, new[] { o.night ? s_mats["Car_Lcd_Night"] : MatLcd }, false, false, false);
                    }
                BuildSeats(car.transform, o);
                var sp = Child(car.transform, CarNames.Speakers);
                Child(sp.transform, "S0", new Vector3((RailLayout.DoorX[0] + RailLayout.DoorX[1]) * 0.5f, CeilY - 0.03f, 0f));
                Child(sp.transform, "S1", new Vector3((RailLayout.DoorX[2] + RailLayout.DoorX[3]) * 0.5f, CeilY - 0.03f, 0f));
                BuildColliders(car.transform, o);
                var inside = Child(car.transform, CarNames.Inside, new Vector3((XA(o) + XB(o)) * 0.5f, F + RailLayout.CarCeiling * 0.5f, 0f));
                inside.layer = IgnoreRaycastLayer;      // interaction raycasts must not hit the trigger
                var ic = inside.AddComponent<BoxCollider>();
                ic.isTrigger = true;
                ic.size = new Vector3(XB(o) - XA(o) - 0.1f, RailLayout.CarCeiling, 2f * LeafZ);
            }

            // Straps: individual (cruise car: they can sway) or one combined renderer (moving trains)
            var straps = Child(car.transform, CarNames.Straps);
            if (o.staticBake && !o.simple)
            {
                foreach (var st in StrapSpots(o))
                {
                    var g = Child(straps.transform, CarNames.Side(st.side) + st.index.ToString("00"), st.pos);
                    AddRenderer(g, st.priority ? meshes.strapPriority : meshes.strap, new[] { interiorMat }, false, false);
                }
            }
            else
            {
                var g = Child(straps.transform, "All");
                AddRenderer(g, meshes.strapsAll, new[] { interiorMat }, false, false);
            }

            // cab lamps (emissive quads; the runtime picks head / tail by direction)
            if (o.cabEnds != CabNone && !o.simple)
            {
                var lamps = Child(car.transform, CarNames.Lamps);
                for (int e = -1; e <= 1; e += 2)
                {
                    if (!o.Cab(e)) continue;
                    var h = Child(lamps.transform, "Head" + (e > 0 ? "P" : "N"));
                    AddRenderer(h, e > 0 ? meshes.headP : meshes.headN, new[] { MatHeadLamp }, false, false, false);
                    var t = Child(lamps.transform, "Tail" + (e > 0 ? "P" : "N"));
                    AddRenderer(t, e > 0 ? meshes.tailP : meshes.tailN, new[] { MatTailLamp }, false, false, false);
                }
                SetLampsForDirection(car, +1);
            }

            if (o.staticBake) foreach (var r in car.GetComponentsInChildren<MeshRenderer>(true))
                    if (r.gameObject != body && r.gameObject != interior && r.gameObject != glass) GameObjectUtility.SetStaticEditorFlags(r.gameObject, StaticEditorFlags.ReflectionProbeStatic);   // doors, straps and screens stand in the mirror picture too
            Log(log, "BuildCar " + name + ": cab " + o.cabEnds + ", pantograph " + o.pantograph + ", staticBake " + o.staticBake + (o.simple ? ", simple" : "") +
                     ", " + CountRenderers(car) + " renderers");
            return car;
        }

        struct StrapSpot { public int side, index; public Vector3 pos; public bool priority; }

        /// <summary>One strap over every seat, on the bar in front of the luggage rack (pivot = the top of the belt on the bar).</summary>
        static List<StrapSpot> StrapSpots(CarOptions o)
        {
            var list = new List<StrapSpot>();
            for (int s = 1; s >= -1; s -= 2)
            {
                int k = 0;
                foreach (var b in Bays(o))
                {
                    if (b.seats == 0) continue;
                    float s0, s1; SeatRun(b, out s0, out s1);
                    for (int n = 0; n < b.seats; n++)
                        list.Add(new StrapSpot { side = s, index = k++, pos = new Vector3(s0 + (n + 0.5f) * SeatPitch, StrapBarY - StrapBarR, s * StrapBarZ), priority = b.priority });
                }
            }
            return list;
        }

        static void BuildSeats(Transform car, CarOptions o)
        {
            var seats = Child(car, CarNames.Seats);
            int n = 0;
            for (int s = 1; s >= -1; s -= 2)
                foreach (var b in Bays(o))
                {
                    if (b.seats == 0) continue;
                    float s0, s1; SeatRun(b, out s0, out s1);
                    for (int k = 0; k < b.seats; k++)
                    {
                        // facing across the car: L side (+z) looks -z (yaw 180), R side looks +z (yaw 0)
                        Child(seats.transform, "S" + n++, new Vector3(s0 + (k + 0.5f) * SeatPitch, F + SeatEyeY, s * (InW - 0.28f)),
                              Quaternion.Euler(0f, s > 0 ? 180f : 0f, 0f));
                    }
                }
        }

        static void Box(Transform parent, string name, Vector3 min, Vector3 max)
        {
            var g = Child(parent, name, (min + max) * 0.5f);
            g.AddComponent<BoxCollider>().size = max - min;
        }

        static void BuildColliders(Transform car, CarOptions o)
        {
            var col = Child(car, CarNames.Colliders).transform;
            float xa = XA(o), xb = XB(o);
            float hw = RailLayout.DoorWidth * 0.5f;
            Box(col, "Floor", new Vector3(xa, F - 0.12f, -HalfW), new Vector3(xb, F, HalfW));
            Box(col, "Ceiling", new Vector3(xa, CeilY, -HalfW), new Vector3(xb, CeilY + 0.12f, HalfW));
            for (int s = 1; s >= -1; s -= 2)
            {
                float z0 = Mathf.Min(s * InW, s * HalfW), z1 = Mathf.Max(s * InW, s * HalfW);
                float x = xa;
                for (int i = 0; i <= RailLayout.DoorX.Length; i++)
                {
                    float x1 = i < RailLayout.DoorX.Length ? RailLayout.DoorX[i] - hw : xb;
                    Box(col, "Wall" + CarNames.Side(s) + i, new Vector3(x, F, z0), new Vector3(x1, CeilY, z1));
                    if (i < RailLayout.DoorX.Length) x = RailLayout.DoorX[i] + hw;
                }
            }
            for (int e = -1; e <= 1; e += 2)
            {
                float xi = e > 0 ? xb : xa;
                float t = o.Cab(e) ? 0.10f : HalfBody - EndInner;
                Box(col, (o.Cab(e) ? "CabWall" : "EndWall") + (e > 0 ? "P" : "N"), new Vector3(Mathf.Min(xi, xi + e * t), F, -HalfW), new Vector3(Mathf.Max(xi, xi + e * t), CeilY, HalfW));
            }
            int bi = 0;
            foreach (var b in Bays(o))
            {
                if (b.seats > 0)
                {
                    float s0, s1; SeatRun(b, out s0, out s1);
                    for (int s = 1; s >= -1; s -= 2)
                    {
                        float zf = s * (InW - RailLayout.SeatDepth);
                        Box(col, "Seat" + CarNames.Side(s) + bi, new Vector3(s0, F, Mathf.Min(zf, s * InW)), new Vector3(s1, F + RailLayout.SeatHeight, Mathf.Max(zf, s * InW)));
                        float zb = s * (InW - 0.12f);
                        Box(col, "SeatBack" + CarNames.Side(s) + bi, new Vector3(s0, F + RailLayout.SeatHeight, Mathf.Min(zb, s * InW)), new Vector3(s1, F + 0.9f, Mathf.Max(zb, s * InW)));
                    }
                }
                bi++;
            }
            int pi = 0;
            foreach (var p in Partitions(o))
            {
                float z0 = Mathf.Min(p.z * (InW - PartitionDepth), p.z * InW), z1 = Mathf.Max(p.z * (InW - PartitionDepth), p.z * InW);
                Box(col, "Partition" + pi, new Vector3(p.x - 0.03f, F, z0), new Vector3(p.x + 0.03f, F + PartitionH, z1));
                var pole = Child(col, "Pole" + pi, new Vector3(p.x, F + (StrapBarY - F) * 0.5f, p.z * (InW - PartitionDepth - 0.02f)));
                var cc = pole.AddComponent<CapsuleCollider>();
                cc.direction = 1; cc.radius = 0.03f; cc.height = StrapBarY - F;
                pi++;
            }
        }
    }
}
