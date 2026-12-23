// IwTransitTests.Vehicles.cs  -  edit-mode checks of the taxi and bus vehicles (Design/Transit/BUILD_PROMPT.md 10-11, RUNTIME_CONTRACT.md):
//   * prefabs Veh_Taxi / Veh_Bus: IwVehicleRig with its transit rig, IwCabin seats (taxi rear_left on the kerb side, bus bus_0 .. bus_13 with
//     the phone and the front-door exit), the trigger hotspots on the Default layer, interior parts in LOD0, no Light component; the rigs
//     pose (doors, kneel with the wheels left on the road, sign rows by property block, lit stop buttons, passengers, meter digits);
//   * no bus or taxi operator names in the transit data files;
//   * the free spawner: TaxiShare 0.06 by day / 0.04 from 22:00 to 05:00, the picked share matches, never a taxi on a kei-only lane, never a
//     bus; a free taxi shows 空車;
//   * the bus on the real lane graph (IwTrafficSystem + IwBusSystem in edit mode, StepForTests at 50 Hz, test clock): each core pole
//     reached within 30 s of its timetable minute and not left before it, dwell >= 20 s, kneeled with both doors open at Arrived, events in
//     order, removed after the last core pole (LeftCore), HoldDoors keeps it, RequestStop lights the lamps until the next pole; the schedule
//     starts a run by itself on a Friday, none on a Saturday, none after the last bus; 0 bytes allocated per frame.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using J = Iwatsuki.EditorTools.IwJson;

namespace Iwatsuki.EditorTools
{
    public static partial class IwTransitTests
    {
        const float Dt = 0.02f;
        static string V(Vector3 v) { return "(" + F(v.x) + ", " + F(v.y) + ", " + F(v.z) + ")"; }
        static GameObject LoadVeh(string n) { return AssetDatabase.LoadAssetAtPath<GameObject>(IwWorldBuilder.TrafficGenDir + "/" + n + ".prefab"); }

        static bool IsHotspot(Collider c, string name)
        {
            return c != null && c.name == name && c.isTrigger && c.gameObject.layer == 0 && c is BoxCollider;
        }

        static float StW(Renderer r) { var b = new MaterialPropertyBlock(); r.GetPropertyBlock(b); return b.GetVector("_MainTex_ST").w; }
        static float StZ(Renderer r) { var b = new MaterialPropertyBlock(); r.GetPropertyBlock(b); return b.GetVector("_MainTex_ST").z; }

        static bool InLod0(GameObject root, Renderer r)
        {
            var lg = root.GetComponent<LODGroup>(); if (lg == null || r == null) return false;
            var lods = lg.GetLODs(); return lods.Length > 0 && lods[0].renderers.Contains(r);
        }

        // ------------------------------------------------------------------ prefabs
        static void Prefabs()
        {
            var taxi = LoadVeh("Veh_Taxi"); var bus = LoadVeh("Veh_Bus");
            Check("prefab Veh_Taxi exists", taxi != null, IwWorldBuilder.TrafficGenDir + "/Veh_Taxi.prefab");
            Check("prefab Veh_Bus exists", bus != null, IwWorldBuilder.TrafficGenDir + "/Veh_Bus.prefab");
            if (taxi != null) TaxiPrefab(taxi);
            if (bus != null) BusPrefab(bus);
        }

        static void TaxiPrefab(GameObject pf)
        {
            var vr = pf.GetComponent<IwVehicleRig>(); var tr = pf.GetComponent<IwTaxiRig>(); var cab = pf.GetComponent<IwCabin>();
            Check("taxi: IwVehicleRig type 8 with its IwTaxiRig, IwCabin, Vehicle layer", vr != null && vr.type == 8 && tr != null && vr.taxi == tr && cab != null && tr.cabin == cab && pf.layer == LayerMask.NameToLayer(IwWorldBuilder.VehicleLayerName),
                  vr != null ? "type " + vr.type + ", taxi " + (vr.taxi != null) + ", cabin " + (cab != null) : "no rig");
            if (tr == null || cab == null) return;
            bool digits = tr.digits.Length == 6 && tr.digits.All(d => d != null) && tr.cellCount == 13;
            Check("taxi rig: dash sign (4 rows), 6 meter digits (13 cells), rear-left door pivot, roof sign, body collider",
                  tr.dashSign != null && Mathf.Approximately(tr.rowPitch, 0.25f) && digits && tr.door != null && tr.door.name == "Pivot_DoorRL_LOD0" && tr.roofSign != null && tr.bodyCollider != null,
                  "dash " + (tr.dashSign != null) + ", digits " + tr.digits.Length + "/" + tr.cellCount + ", door " + (tr.door != null ? tr.door.name : "none") + ", roof " + (tr.roofSign != null));
            var rs = tr.RearSeat;
            Check("taxi seats: front_left, rear_left, rear_right; RearSeat = rear_left, kerb door, exit (-1.35, 0, -1.1), phone allowed",
                  cab.Seat("front_left") != null && cab.Seat("rear_left") == rs && cab.Seat("rear_right") != null && rs != null && rs.doorSide == IwSeatSide.Left && rs.phoneAllowed
                  && (rs.exitLocal - new Vector3(-1.35f, 0f, -1.1f)).sqrMagnitude < 1e-6f && rs.yawLimit >= 119f,
                  string.Join(",", cab.seats.Select(a => a.id).ToArray()) + (rs != null ? ", exit " + V(rs.exitLocal) : ""));
            Check("taxi hotspots: Hotspot_TaxiDoor (outside the rear-left door) and Hotspot_TaxiPay, trigger boxes on Default",
                  IsHotspot(tr.DoorHotspot, "Hotspot_TaxiDoor") && IsHotspot(tr.PayHotspot, "Hotspot_TaxiPay") && rs != null && rs.doorHandle == tr.DoorHotspot.transform
                  && tr.DoorHotspot.transform.localPosition.x - ((BoxCollider)tr.DoorHotspot).size.x * 0.5f < -0.85f,
                  (tr.DoorHotspot != null ? tr.DoorHotspot.name + " at " + V(tr.DoorHotspot.transform.localPosition) : "no door hotspot") + ", " + (tr.PayHotspot != null ? tr.PayHotspot.name : "no pay hotspot"));
            Check("taxi cabin zone (IwIndoorZone, off until seated)", cab.zone != null && cab.zone.name == "CabinZone" && !cab.zone.gameObject.activeSelf, cab.zone != null ? "ok" : "none");
            Check("taxi LOD0 holds the dash sign, the digits and the door", InLod0(pf, tr.dashSign) && tr.digits.All(d => InLod0(pf, d)) && tr.door.GetComponentsInChildren<Renderer>(true).All(r => InLod0(pf, r)), "ok");
            Check("taxi: no Light component", pf.GetComponentsInChildren<Light>(true).Length == 0, pf.GetComponentsInChildren<Light>(true).Length);
            Check("taxi paint fixed (no paint slots: the livery is IW_Taxi_Body)", vr.paint.Length == 0 && pf.GetComponentsInChildren<Renderer>(true).Any(r => r.sharedMaterials.Any(m => m != null && m.name == "TL_IW_Taxi_Body")), vr.paint.Length + " slots");
            // posing on an instance
            var go = (GameObject)UnityEngine.Object.Instantiate(pf);
            try
            {
                var t = go.GetComponent<IwTaxiRig>();
                var p0 = t.door.localPosition;
                t.SetDoor(1f);
                var want = t.axisOut * t.openOut + t.axisBack * t.openBack;
                bool door = (t.door.localPosition - p0 - want).sqrMagnitude < 1e-6f && Mathf.Approximately(t.Door01, 1f);
                t.SetDoor(0f); door &= (t.door.localPosition - p0).sqrMagnitude < 1e-8f;
                CabinStreet("taxi", t.cabin, x => t.SetDoor(x));
                Check("taxi rig: the door slides out and back (open = out " + F(t.openOut) + " + back " + F(t.openBack) + " m) and closes again", door, V(want));
                t.SetSign(IwTaxiSign.Hired); float w1 = StW(t.dashSign);
                t.SetSign(IwTaxiSign.PickUp); float w3 = StW(t.dashSign);
                t.SetSign(IwTaxiSign.Off); bool off = !t.dashSign.enabled;
                t.SetSign(IwTaxiSign.Vacant); bool vac = t.dashSign.enabled && Mathf.Abs(StW(t.dashSign)) < 1e-6f;
                Check("taxi rig: sign rows by property block (賃走 -0.25, 迎車 -0.75, off = dark, 空車 row 0)", Mathf.Abs(w1 + 0.25f) < 1e-5f && Mathf.Abs(w3 + 0.75f) < 1e-5f && off && vac, F(w1) + " / " + F(w3) + " / " + off + " / " + vac);
                t.SetFare(1230);
                bool fare = Mathf.Abs(StZ(t.digits[0])) < 1e-6f && Mathf.Abs(StZ(t.digits[1]) - 3f / 13f) < 1e-5f && Mathf.Abs(StZ(t.digits[3]) - 1f / 13f) < 1e-5f && Mathf.Abs(StZ(t.digits[4]) - 12f / 13f) < 1e-5f;
                t.SetFare(-1); fare &= t.digits.All(d => Mathf.Abs(StZ(d) - 12f / 13f) < 1e-5f);
                Check("taxi rig: meter shows 1230 (ones right, blank cells to the left) and -1 = blank", fare, "ok");
                // the setters run every frame while hired (meter, door motor): no allocation
                for (int i = 0; i < 20; i++) { t.SetFare(500 + i * 100); t.SetDoor(i / 20f); t.SetSign((IwTaxiSign)(i % 5)); }
                long ta0 = GC.GetAllocatedBytesForCurrentThread();
                for (int i = 0; i < 5000; i++) { t.SetFare(500 + (i % 400) * 100); t.SetDoor((i % 60) / 59f); t.SetSign((IwTaxiSign)(i % 5)); }
                long ta1 = GC.GetAllocatedBytesForCurrentThread();
                Check("taxi rig: 0 bytes allocated over 5000 SetFare / SetDoor / SetSign calls", ta1 - ta0 == 0, (ta1 - ta0) + " B");
            }
            finally { UnityEngine.Object.DestroyImmediate(go); }
        }

        /// <summary>FR-411 (R3A-2): in the closed cabin the street bed, the traffic and the trains go down with the cicadas (the zones of the prefabs store 0 dB: before,
        /// a standing taxi was quieter than the pavement); an open door or window lets the street in again.</summary>
        static void CabinStreet(string who, IwCabin cab, Action<float> door)
        {
            cab.SetOccupied(true);
            bool shut = cab.zone.gameObject.activeSelf && cab.zone.enabled && cab.zone.bedOffsetDb <= -8f && cab.zone.bedOffsetDb >= -14f; float db = cab.zone.bedOffsetDb;
            door(1f); bool open = !cab.zone.enabled; door(0f); bool again = cab.zone.enabled;
            cab.Pose(0.5f, 0f, 0f, 0f); bool window = !cab.zone.enabled; cab.Pose(0f, 0f, 0f, 0f); again &= cab.zone.enabled;
            cab.SetOccupied(false);
            Check(who + ": the closed cabin damps the street, an open door or window lets it in", shut && open && window && again && !cab.zone.gameObject.activeSelf, db + " dB, open door " + open + ", open window " + window + ", closed again " + again);
        }

        static void BusPrefab(GameObject pf)
        {
            var vr = pf.GetComponent<IwVehicleRig>(); var br = pf.GetComponent<IwBusRig>(); var cab = pf.GetComponent<IwCabin>();
            Check("bus: IwVehicleRig type 9 with its IwBusRig, IwCabin, Vehicle layer", vr != null && vr.type == 9 && br != null && vr.bus == br && cab != null && br.cabin == cab && pf.layer == LayerMask.NameToLayer(IwWorldBuilder.VehicleLayerName),
                  vr != null ? "type " + vr.type + ", bus " + (vr.bus != null) : "no rig");
            if (br == null || cab == null) return;
            Check("bus rig: doors on pivots, 3 destination signs + next stop, 10 stop buttons with unlit / lit materials, 3 passengers, body + 4 wheels",
                  br.doorFront != null && br.doorMid != null && br.destSigns.Length == 3 && br.destSigns.All(r => r != null) && br.nextStop != null && br.stopButtons.Length == 10 && br.stopButtons.All(r => r != null)
                  && br.buttonOff != null && br.buttonOn != null && br.buttonOff != br.buttonOn && br.passengers.Length == 3 && br.passengerSeat.Length == 3 && br.passengerSeat.All(i => i >= 0) && br.body != null && br.wheels.Length == 4
                  && Mathf.Approximately(br.kneelDrop, 0.07f) && Mathf.Approximately(br.rowPitch, 0.125f),
                  "doors " + (br.doorFront != null) + "/" + (br.doorMid != null) + ", dest " + br.destSigns.Length + ", buttons " + br.stopButtons.Length + ", figures " + br.passengers.Length + ", wheels " + br.wheels.Length);
            var tl = J.O(J.Parse(File.ReadAllText(IwWorldBuilder.BusJsonPath)));
            var exit = J.V3(J.Get(tl, "exitPoint")).Value;
            bool seats = br.seats.Length == 14 && Enumerable.Range(0, 14).All(i => br.seats[i] != null && br.seats[i].id == "bus_" + i && br.seats[i].phoneAllowed && br.seats[i].doorSide == IwSeatSide.Left && (br.seats[i].exitLocal - exit).sqrMagnitude < 1e-6f)
                && cab.seats.Length == 14 && cab.Seat("bus_5") == br.seats[5];
            Check("bus seats bus_0 .. bus_13 (phone allowed, exit through the front door at Bus.json exitPoint " + V(exit) + ")", seats, br.seats.Length + " seats");
            bool hs = IsHotspot(br.BoardHotspot, "Hotspot_BusBoard") && IsHotspot(br.ExitHotspot, "Hotspot_BusExit") && IsHotspot(br.ICHotspot, "Hotspot_BusIC")
                && br.ButtonHotspots.Length == 10 && Enumerable.Range(0, 10).All(i => IsHotspot(br.ButtonHotspots[i], "Hotspot_BusButton_" + i));
            var bb = br.BoardHotspot as BoxCollider;
            bool outside = bb != null && bb.transform.localPosition.x + bb.size.x * 0.5f < -1.03f;
            Check("bus hotspots: Hotspot_BusBoard (outside the middle door), Hotspot_BusExit, Hotspot_BusIC, Hotspot_BusButton_0..9, trigger boxes on Default", hs && outside,
                  (bb != null ? "board at " + V(bb.transform.localPosition) : "no board") + ", buttons " + br.ButtonHotspots.Length);
            var body = br.bodyCollider as BoxCollider;
            Check("bus body collider is the full height (seated eyes up to 2.12 m inside it)", body != null && body.center.y + body.size.y * 0.5f > 2.3f, body != null ? F(body.center.y + body.size.y * 0.5f) + " m" : "none");
            Check("bus cabin zone (IwIndoorZone, off until seated); board / exit points", cab.zone != null && !cab.zone.gameObject.activeSelf && br.boardPoint != null && br.exitPoint != null, "ok");
            Check("bus LOD0 holds the doors, signs, buttons and figures; LOD1 the destination signs",
                  br.doorFront.GetComponentsInChildren<Renderer>(true).All(r => InLod0(pf, r)) && br.stopButtons.All(r => InLod0(pf, r)) && InLod0(pf, br.nextStop)
                  && br.passengers.All(p => p.GetComponentsInChildren<Renderer>(true).All(r => InLod0(pf, r)))
                  && br.destSigns.All(r => pf.GetComponent<LODGroup>().GetLODs()[1].renderers.Contains(r)), "ok");
            Check("bus: no Light component", pf.GetComponentsInChildren<Light>(true).Length == 0, pf.GetComponentsInChildren<Light>(true).Length);
            var go = (GameObject)UnityEngine.Object.Instantiate(pf);
            try
            {
                var b = go.GetComponent<IwBusRig>();
                var q0 = b.doorFront.localRotation; var m0 = b.doorMid.localPosition;
                b.SetDoors(1f, 1f);
                float ang = Quaternion.Angle(q0, b.doorFront.localRotation);
                var free = b.doorFront.TransformPoint(Vector3.zero);   // the hinge stays; the leaf's rear edge swings to the kerb side (-x)
                var rearEdge = b.doorFront.parent.InverseTransformPoint(b.doorFront.TransformPoint(Quaternion.Inverse(b.doorFront.localRotation) * q0 * new Vector3(0f, 0f, -0.7f)));
                bool mid = (b.doorMid.localPosition - m0 - (b.midOut + b.midSlide)).sqrMagnitude < 1e-6f;
                b.SetDoors(0.1f, 0.1f);
                bool midOutFirst = Mathf.Abs((b.doorMid.localPosition - m0).z) < 1e-5f && (b.doorMid.localPosition - m0).x < 0f;
                b.SetDoors(0f, 0f);
                bool shut = Quaternion.Angle(q0, b.doorFront.localRotation) < 0.01f && (b.doorMid.localPosition - m0).sqrMagnitude < 1e-8f;
                CabinStreet("bus", b.cabin, x => b.SetDoors(0f, x));
                Check("bus rig: front door swings 88 deg, middle door steps out then slides " + F(b.midSlide.z) + " m forward, both close again",
                      Mathf.Abs(ang - 88f) < 0.1f && mid && midOutFirst && shut, "angle " + F(ang) + ", mid " + mid + ", out first " + midOutFirst + ", shut " + shut + ", hinge " + V(free) + " rear edge " + V(rearEdge));
                var wy = b.wheels.Select(w => w.position.y).ToArray(); float by = b.body.position.y;
                b.SetKneel(1f);
                bool kneel = Mathf.Abs(b.body.position.y - (by - 0.07f)) < 1e-4f && Enumerable.Range(0, b.wheels.Length).All(i => Mathf.Abs(b.wheels[i].position.y - wy[i]) < 1e-4f);
                b.SetKneel(0f); kneel &= Mathf.Abs(b.body.position.y - by) < 1e-5f;
                Check("bus rig: kneel drops the body 0.07 m, the wheels stay on the road, and stands up again", kneel, "ok");
                b.SetDestination(IwBusRig.RowJionji); float dw = StW(b.destSigns[0]);
                b.SetNextStop(IwBusRig.RowStopping); float nw = StW(b.nextStop);
                b.SetNextStop(-1); bool dark = !b.nextStop.enabled;
                b.SetNextStop(IwBusRig.RowNextHoncho3); bool back = b.nextStop.enabled && Mathf.Abs(StW(b.nextStop) + 0.125f) < 1e-5f;
                Check("bus rig: sign rows by property block (慈恩寺観音 -0.125 on all three, とまります -0.5, -1 = dark, 本町三丁目 -0.125)",
                      b.destSigns.All(r => Mathf.Abs(StW(r) + 0.125f) < 1e-5f) && Mathf.Abs(nw + 0.5f) < 1e-5f && dark && back, F(dw) + " / " + F(nw) + " / " + dark + " / " + back);
                b.SetStopLamps(true);
                bool lit = b.stopButtons.All(r => r.sharedMaterials.Contains(b.buttonOn) && !r.sharedMaterials.Contains(b.buttonOff));
                b.SetStopLamps(false);
                bool unlit = b.stopButtons.All(r => r.sharedMaterials.Contains(b.buttonOff) && !r.sharedMaterials.Contains(b.buttonOn));
                Check("bus rig: stop lamps swap all 10 buttons to the lit material and back", lit && unlit, lit + " / " + unlit);
                b.SetPassengers(2);
                bool figs = b.passengers[0].activeSelf && b.passengers[1].activeSelf && !b.passengers[2].activeSelf && b.SeatTaken(b.passengerSeat[0]) && !b.SeatTaken(b.passengerSeat[2]);
                b.SetPassengers(0); figs &= b.passengers.All(p => !p.activeSelf) && b.FreeSeat() == b.seats[0];
                Check("bus rig: passengers 2 shows two figures (their seats taken), 0 none", figs, "ok");
                for (int i = 0; i < 20; i++) { b.SetDoors(i / 20f, i / 20f); b.SetKneel(i / 20f); b.SetNextStop(3 + i % 5); b.SetDestination(i % 3); b.SetStopLamps(i % 2 == 0); b.SetPassengers(i % 4); }
                long ba0 = GC.GetAllocatedBytesForCurrentThread();
                for (int i = 0; i < 5000; i++) { b.SetDoors((i % 50) / 49f, (i % 70) / 69f); b.SetKneel((i % 30) / 29f); b.SetNextStop(3 + i % 5); b.SetDestination(i % 3); b.SetStopLamps(i % 2 == 0); b.SetPassengers(i % 4); }
                long ba1 = GC.GetAllocatedBytesForCurrentThread();
                Check("bus rig: 0 bytes allocated over 5000 frames of SetDoors / SetKneel / signs / lamps / passengers", ba1 - ba0 == 0, (ba1 - ba0) + " B");
            }
            finally { UnityEngine.Object.DestroyImmediate(go); }
        }

        // ------------------------------------------------------------------ names
        static void OperatorNames()
        {
            var files = new List<string> { IwWorldBuilder.TrafficArtDir + "/Vehicles.json", IwWorldBuilder.BusJsonPath, "Tools/world/materials/transit_taxi.json",
                "Tools/world/materials/transit_bus.json", "Tools/world/materials/transit.json", IwWorldBuilder.TransitLayoutPath };
            if (Directory.Exists("Assets/Iwatsuki/Art/Textures"))
                files.AddRange(Directory.GetDirectories("Assets/Iwatsuki/Art/Textures", "Transit_*").SelectMany(d => Directory.GetFiles(d, "*.json")));
            var banned = new[] { "東武", "国際興業", "朝日自動車" };
            var hits = new List<string>();
            foreach (var f in files.Where(File.Exists))
            {
                var txt = File.ReadAllText(f);
                foreach (var b in banned) if (txt.Contains(b)) hits.Add(Path.GetFileName(f) + ":" + b);
            }
            Check("no operator names (東武, 国際興業, 朝日自動車) in the transit data (" + files.Count(File.Exists) + " files)", hits.Count == 0, hits.Count == 0 ? "none" : string.Join(", ", hits.ToArray()));
        }

        // ------------------------------------------------------------------ traffic + bus
        static float testClock;
        static float TestClock() { return testClock; }

        static void TrafficAndBus()
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);   // no camera: the systems use the listener as the view
            var g = AssetDatabase.LoadAssetAtPath<IwLaneGraph>(IwWorldBuilder.LaneGraphPath);
            var tta = AssetDatabase.LoadAssetAtPath<TextAsset>(IwWorldBuilder.BusTimetablePath);
            Check("traffic + bus: lane graph and timetable", g != null && tta != null, (g != null) + " / " + (tta != null));
            if (g == null || tta == null) return;
            var view = new GameObject("TransitTestView"); view.transform.position = new Vector3(200f, 0f, 80f);   // off the road, 60-260 m from both stops
            var savedPlayer = IwTrafficSystem.Player; var savedSrc = IwTownClock.Source; var savedSet = IwTownClock.Setter; var savedDay = IwCalendar.ForcedDayIndex;
            GameObject root = null, busGo = null; var poleGos = new List<GameObject>();
            try
            {
                IwTrafficSystem.Player = null; IwTrafficSystem.PlayerInSim = true;
                testClock = 12 * 60; IwTownClock.Source = TestClock; IwTownClock.Setter = null;
                root = new GameObject("TransitTestTraffic");
                var sys = root.AddComponent<IwTrafficSystem>();
                sys.graph = g; sys.manualSpawn = true; sys.seed = 20261220; sys.listener = view.transform;
                sys.types = new IwTrafficSystem.TypeEntry[IwTrafficSim.TypeCount];
                for (int t = 0; t < IwTrafficSim.TypeCount; t++)
                    sys.types[t] = new IwTrafficSystem.TypeEntry { name = IwWorldBuilder.VehicleFbx[t], prefab = LoadVeh(IwWorldBuilder.VehicleFbx[t]), pool = t == 8 ? 4 : t == 9 ? 2 : 2 };
                Check("traffic + bus: all 10 vehicle prefabs load", sys.types.All(e => e.prefab != null), sys.types.Count(e => e.prefab != null) + " of 10");
                if (sys.types.Any(e => e.prefab == null)) return;
                sys.Setup();
                TaxiShare(sys, g);
                // the poles as the transit builder places them
                var tl = J.O(J.Parse(File.ReadAllText(IwWorldBuilder.TransitLayoutPath)));
                var poles = new List<IwBusStop>();
                foreach (var p in J.A(tl, "poles").Select(J.O))
                {
                    var go = new GameObject(J.S(p, "id")); poleGos.Add(go);
                    go.transform.position = J.V3(J.Get(p, "pos")).Value;
                    var bs = go.AddComponent<IwBusStop>();
                    bs.stopId = J.S(p, "stop"); bs.dir = (int)J.F(p, "dir"); bs.busHeading = J.F(p, "busHeading"); bs.stopPoint = J.V3(J.Get(p, "stopPoint")).Value;
                    poles.Add(bs);
                }
                busGo = new GameObject("TransitTestBus");
                var bsys = busGo.AddComponent<IwBusSystem>();
                bsys.timetable = tta; bsys.poles = poles.ToArray(); bsys.traffic = sys; bsys.autoSchedule = false;
                bsys.Setup();
                sys.StepForTests(0f);              // the view (listener) as every frame has it: the bus spawns strictly out of view (review R1 #9)
                Buses(sys, bsys, g);
            }
            finally
            {
                IwTrafficSystem.Player = savedPlayer; IwTownClock.Source = savedSrc; IwTownClock.Setter = savedSet; IwCalendar.ForcedDayIndex = savedDay;
                if (busGo != null) UnityEngine.Object.DestroyImmediate(busGo);
                if (root != null) UnityEngine.Object.DestroyImmediate(root);
                foreach (var go in poleGos) UnityEngine.Object.DestroyImmediate(go);
                UnityEngine.Object.DestroyImmediate(view);
            }
        }

        static void TaxiShare(IwTrafficSystem sys, IwLaneGraph g)
        {
            Check("taxi share: 0.06 by day (05:00, 12:00, 21:59), 0.04 at night (22:00, 02:00, 04:59)",
                  Mathf.Approximately(sys.TaxiShare(5 * 60), 0.06f) && Mathf.Approximately(sys.TaxiShare(12 * 60), 0.06f) && Mathf.Approximately(sys.TaxiShare(21 * 60 + 59), 0.06f)
                  && Mathf.Approximately(sys.TaxiShare(22 * 60), 0.04f) && Mathf.Approximately(sys.TaxiShare(2 * 60), 0.04f) && Mathf.Approximately(sys.TaxiShare(4 * 60 + 59), 0.04f) && Mathf.Approximately(sys.TaxiShare(1440 + 23 * 60), 0.04f),
                  F(sys.TaxiShare(12 * 60)) + " / " + F(sys.TaxiShare(23 * 60)));
            var pick = typeof(IwTrafficSystem).GetMethod("PickType", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance);
            if (pick == null) { Check("taxi share: PickType found", false, "missing"); return; }
            foreach (var minute in new[] { 12f * 60f, 23f * 60f })
            {
                testClock = minute;
                int cars = 0, taxis = 0, buses = 0, keiTaxis = 0;
                for (int i = 0; i < 30000; i++)
                {
                    int t = (int)pick.Invoke(sys, new object[] { TlBox.Car });
                    if (t == 9) buses++;
                    if (t == 8) { taxis++; cars++; } else if (t <= 5) cars++;
                    int k = (int)pick.Invoke(sys, new object[] { TlBox.Kei });
                    if (k == 8) keiTaxis++; if (k == 9) buses++;
                }
                float share = taxis / (float)Mathf.Max(1, cars), want = sys.TaxiShare(minute);
                Check("taxi share at " + IwTownClock.Format(minute) + ": " + F(want) + " of the car spawns on car lanes (+-0.01), none on kei-only lanes, never a bus",
                      Mathf.Abs(share - want) < 0.01f && keiTaxis == 0 && buses == 0, F(share) + " of " + cars + " cars, kei taxis " + keiTaxis + ", buses " + buses);
            }
            testClock = 12 * 60;
            // a free taxi shows 空車 (vacant), its meter blank and its door shut, also when the pooled body comes back used
            int lane = Enumerable.Range(0, g.SegCount).FirstOrDefault(k => !g.segs[k].connector && g.segs[k].box == TlBox.Car && g.segs[k].length > 40f && !sys.Sim.BadStart(k, IwTrafficSim.VType.Taxi));
            var f = sys.Sim.Spawn(IwTrafficSim.VType.Taxi, lane, 20f, 0f, 3f);
            bool bound = f != null && sys.Bind(f);
            var rig = bound ? sys.RigOf(f) : null;
            bool vacant = rig != null && rig.taxi != null && rig.taxi.Sign == IwTaxiSign.Vacant && rig.taxi.Fare == -1 && rig.taxi.Door01 == 0f;
            if (rig != null && rig.taxi != null) { rig.taxi.SetSign(IwTaxiSign.Hired); rig.taxi.SetFare(2300); rig.taxi.SetDoor(1f); }
            if (f != null && f.active) sys.Release(f);
            var f2 = sys.Sim.Spawn(IwTrafficSim.VType.Taxi, lane, 20f, 0f, 3f);
            var rig2 = f2 != null && sys.Bind(f2) ? sys.RigOf(f2) : null;
            bool again = rig2 != null && rig2.taxi != null && rig2.taxi.Sign == IwTaxiSign.Vacant && rig2.taxi.Fare == -1 && rig2.taxi.Door01 == 0f;
            Check("free taxi: 空車, meter blank, door shut when spawned (and when its pooled body comes back used)", vacant && again, vacant + " / " + again + (rig2 != null && rig2.taxi != null ? ", sign " + rig2.taxi.Sign : ""));
            if (f2 != null && f2.active) sys.Release(f2);
        }

        sealed class Track
        {
            public IwBusSystem.Bus bus; public int dir;
            public float[] arrive = { -1f, -1f, -1f, -1f }, depart = { -1f, -1f, -1f, -1f }, arrivedAt = { -1f, -1f, -1f, -1f };
            public bool[] openAtArrive = new bool[4];
            public int arrived, departing, left, order; public bool orderOk = true;
        }

        static Track track;
        static IwBusSystem trackSys;
        static void OnArrived(IwBusSystem.Bus b, IwBusStop p)
        {
            var t = track; if (t == null || b != t.bus) return;
            int i = b.PoleIndex;
            if (i >= 0 && i < 4)
            {
                t.arrivedAt[i] = trackSys.MinuteOfDay;
                t.openAtArrive[i] = b.DoorsOpen && b.AtPole == p && trackSys.BusAt(p) == b && b.Rig != null && b.Rig.Front01 >= 1f && b.Rig.Mid01 >= 1f && b.Rig.Kneel01 >= 1f && b.NextPole == p;
            }
            if (t.order != 2 * t.arrived) t.orderOk = false;
            t.arrived++; t.order++;
        }
        static void OnDeparting(IwBusSystem.Bus b, IwBusStop p)
        {
            var t = track; if (t == null || b != t.bus) return;
            if (t.order != 2 * t.departing + 1 || b.DoorsOpen || b.AtPole != null) t.orderOk = false;
            t.departing++; t.order++;
        }
        static void OnLeft(IwBusSystem.Bus b) { var t = track; if (t == null || b != t.bus) return; t.left++; }

        static IwBusSystem.Bus BusOfDir(IwBusSystem s, int dir)
        {
            for (int i = 0; i < s.ActiveCount; i++) { var b = s.ActiveBus(i); if (b != null && b.Dir == dir) return b; }
            return null;
        }

        /// <summary>FR-46: the last bus (museum 18:17) comes for a player who waits for it: at the pole looking up the road it comes along (every
        /// start place in view), and at the museum's front (every start place nearer than spawnMin), looking anywhere but at the road.</summary>
        static void WaitingPlayer(IwTrafficSystem sys, IwBusSystem s)
        {
            var pole = s.CorePole(0, 0);
            var go = new GameObject("TransitTestCamera"); go.tag = "MainCamera"; go.AddComponent<Camera>().fieldOfView = 60f;
            try
            {
                s.autoSchedule = true; IwCalendar.ForcedDayIndex = 0;
                for (int c = 0; c < 2; c++)
                {
                    bool front = c == 1;
                    go.transform.position = (front ? new Vector3(362.5f, 0f, 13.9f) : pole.transform.position) + Vector3.up * 1.6f;
                    go.transform.rotation = Quaternion.LookRotation(front ? pole.HeadingVector : -pole.HeadingVector);
                    sys.StepForTests(0f);
                    s.SetClockForTests(18 * 60 + 14);
                    float began = -1f, open = -1f, far = 0f;
                    for (int i = 0; i < 230f / Dt && open < 0f; i++)
                    {
                        s.StepForTests(Dt);
                        var b = BusOfDir(s, 0);
                        if (b == null) continue;
                        if (began < 0f) { began = s.MinuteOfDay; var d = b.Ride.Veh.pos - go.transform.position; d.y = 0f; far = d.magnitude; }
                        if (b.AtPole == pole && b.DoorsOpen) open = s.MinuteOfDay;
                    }
                    Check("schedule: the 18:17 comes for a player waiting " + (front ? "at the museum's front" : "at the pole, looking up the road") + ": it appears " + (front ? "30 m off or farther, out of view" : "at the far end of the road") + " and stands there with open doors by 18:17:30",
                          began >= 0f && open >= 0f && open <= 18 * 60 + 17.5f && far >= (front ? 29f : 54f), "started " + Clock(began) + ", " + F(far) + " m away, doors open " + Clock(open));
                    s.ClearForTests(); IwTrafficTests.ClearTraffic(sys);
                }
            }
            finally { s.autoSchedule = false; UnityEngine.Object.DestroyImmediate(go); }
        }

        /// <summary>Steps one forced run of `dir` (run `run`) until it has left the core (or maxSeconds); fills a Track. hook(bus, track, step)
        /// runs every step (HoldDoors / RequestStop tests).</summary>
        static Track DriveRun(IwBusSystem s, int dir, int run, float maxSeconds, Action<IwBusSystem.Bus, Track> hook, out long bytes, bool measure)
        {
            bytes = -1;
            var tt = s.Timetable;
            int m1 = tt.Stop(s.CorePole(dir, 0).stopId).departures[dir].minutes[run];
            float start = m1 - s.leadSeconds / 60f;
            var t = new Track { dir = dir };
            if (!s.ForceRunForTests(dir, start)) { Check("bus dir " + dir + " run " + run + ": ForceRunForTests starts it at " + IwTownClock.Format(start), false, "refused"); return null; }
            t.bus = BusOfDir(s, dir);
            if (t.bus == null || t.bus.RunIndex != run) { Check("bus dir " + dir + " run " + run + ": the started bus", false, t.bus == null ? "none" : "run " + t.bus.RunIndex); return null; }
            track = t; trackSys = s;
            var ride = t.bus.Ride;
            bool prevAt = false; int prevIdx = -1;
            for (int i = 0; i < 10; i++) s.StepForTests(Dt);
            long before = GC.GetAllocatedBytesForCurrentThread();
            for (float time = 0f; time < maxSeconds && t.left == 0; time += Dt)
            {
                s.StepForTests(Dt);
                if (hook != null && t.bus.Active) hook(t.bus, t);
                bool at = ride.AtStop && ride.State != IwRideState.Ended;
                int idx = ride.CurrentStop;
                if (at && !prevAt && idx >= 0 && idx < 4 && t.arrive[idx] < 0f) t.arrive[idx] = s.MinuteOfDay;
                if (!at && prevAt && prevIdx >= 0 && prevIdx < 4 && t.depart[prevIdx] < 0f) t.depart[prevIdx] = s.MinuteOfDay;
                prevAt = at; prevIdx = idx;
            }
            if (measure) bytes = GC.GetAllocatedBytesForCurrentThread() - before;
            track = null;
            return t;
        }

        static string Clock(float m) { if (m < 0f) return "never"; int s = Mathf.RoundToInt(IwTownClock.Wrap(m) * 60f); return (s / 3600).ToString("00") + ":" + (s / 60 % 60).ToString("00") + ":" + (s % 60).ToString("00"); }

        static void Buses(IwTrafficSystem sys, IwBusSystem s, IwLaneGraph g)
        {
            IwCalendar.ForcedDayIndex = 0;      // Friday 15 Aug 2025: service
            Check("bus: core poles in timetable order (dir 0 museum, honcho3; dir 1 honcho3, museum)",
                  s.CorePoleCount(0) == 2 && s.CorePoleCount(1) == 2 && s.CorePole(0, 0).stopId == "museum" && s.CorePole(0, 1).stopId == "honcho3" && s.CorePole(1, 0).stopId == "honcho3" && s.CorePole(1, 1).stopId == "museum"
                  && s.RunCount(0) == 7 && s.RunCount(1) == 7, s.CorePoleCount(0) + "/" + s.CorePoleCount(1) + " poles, " + s.RunCount(0) + "/" + s.RunCount(1) + " runs");
            for (int d = 0; d < 2; d++)
            {
                int seg; float ss; sys.Planner.NearestLanePoint(s.LeavePoint(d), IwTrafficSim.VType.Bus, false, out seg, out ss);
                Check("bus dir " + d + ": leaves on the longest bus route past its last core pole (more than " + F(s.leaveMetres) + " m)", s.LeaveRouteMetres(d) > s.leaveMetres + 5f,
                      F(s.LeaveRouteMetres(d)) + " m to " + (seg >= 0 ? g.segs[seg].id : "?") + " at " + V(s.LeavePoint(d)));
                // every core pole reachable by the 7 m bus: its stop point snaps to a car lane that a bus route reaches
                for (int i = 0; i < s.CorePoleCount(d); i++)
                {
                    var p = s.CorePole(d, i);
                    int ps; float pss;
                    bool snap = sys.Planner.NearestLanePoint(IwBusSystem.Centre(p), IwTrafficSim.VType.Bus, true, out ps, out pss);
                    var pt = Vector3.zero; if (snap) { int h = 0; Vector3 dd; g.Eval(ps, pss, ref h, out pt, out dd); }
                    float off = snap ? new Vector2(pt.x - IwBusSystem.Centre(p).x, pt.z - IwBusSystem.Centre(p).z).magnitude : 99f;
                    Check("bus dir " + d + ": pole " + p.name + " sits on a car lane (bus centre within 1.5 m of " + (snap ? g.segs[ps].id : "?") + ")", snap && g.segs[ps].box == TlBox.Car && off < 1.5f, F(off) + " m, s " + F(pss));
                }
            }
            IwBusSystem.Arrived += OnArrived; IwBusSystem.Departing += OnDeparting; IwBusSystem.LeftCore += OnLeft;
            try
            {
                // the first and the last run of each direction
                foreach (var dr in new[] { new[] { 0, 0 }, new[] { 1, 0 }, new[] { 0, 6 }, new[] { 1, 6 } })
                {
                    int dir = dr[0], run = dr[1];
                    long bytes;
                    var t = DriveRun(s, dir, run, 420f, null, out bytes, dir == 1 && run == 0);
                    if (t == null) continue;
                    string name = "bus dir " + dir + " run " + run;
                    var mins = Enumerable.Range(0, 2).Select(i => s.Timetable.Stop(s.CorePole(dir, i).stopId).departures[dir].minutes[run]).ToArray();
                    for (int i = 0; i < 2; i++)
                    {
                        float m = mins[i];
                        bool within = t.arrive[i] >= 0f && t.arrive[i] <= m + 0.5f && t.arrive[i] >= m - 0.5f;   // within 30 s either side
                        bool notEarly = t.depart[i] >= m;
                        bool dwell = t.depart[i] - t.arrive[i] >= s.minDwell / 60f - 1e-4f;
                        Check(name + ": at " + s.CorePole(dir, i).stopId + " (" + IwTownClock.Format(m) + ") within 30 s of its minute, leaves at or after it, dwell >= 20 s",
                              within && notEarly && dwell, "arrived " + Clock(t.arrive[i]) + ", doors open " + Clock(t.arrivedAt[i]) + ", left " + Clock(t.depart[i]) + ", dwell " + F((t.depart[i] - t.arrive[i]) * 60f) + " s");
                        Check(name + ": at " + s.CorePole(dir, i).stopId + " kneeled with both doors open at Arrived (BusAt finds it)", t.openAtArrive[i], "ok");
                    }
                    Check(name + ": events Arrived / Departing at both poles in order, LeftCore once, the bus removed", t.arrived == 2 && t.departing == 2 && t.orderOk && t.left == 1 && BusOfDir(s, dir) == null && sys.RideCount == 0,
                          "arrived " + t.arrived + ", departing " + t.departing + ", order " + t.orderOk + ", left " + t.left + ", rides " + sys.RideCount);
                    if (bytes >= 0) Check(name + ": 0 bytes allocated over the whole run in StepForTests frames (drive, kneel, doors, dwell, leave, removal)", bytes == 0, bytes + " B");
                    s.ClearForTests(); IwTrafficTests.ClearTraffic(sys);
                }
                // the signs: destination by direction, next stop
                if (s.ForceRunForTests(1, s.Timetable.Stop("honcho3").departures[1].minutes[2] - s.leadSeconds / 60f))
                {
                    var b = BusOfDir(s, 1);
                    s.StepForTests(Dt);
                    Check("bus signs: dir 1 shows 慈恩寺観音 (row 1) and つぎは 本町三丁目 (row 4), 0-3 passengers", b != null && b.Rig != null && b.Rig.Destination == IwBusRig.RowJionji && b.Rig.NextStopRow == IwBusRig.RowNextHoncho3 && b.Rig.Passengers >= 0 && b.Rig.Passengers <= 3,
                          b != null && b.Rig != null ? "dest " + b.Rig.Destination + ", next " + b.Rig.NextStopRow + ", passengers " + b.Rig.Passengers : "no bus");
                    s.ClearForTests(); IwTrafficTests.ClearTraffic(sys);
                }
                // HoldDoors at the first pole past its minute + 40 s, then let go; RequestStop on the way to the second pole
                {
                    int holdUntilFrames = -1; bool heldOk = true, released = false, reqOk = false, lampsOff = false; float holdEnd = -1f;
                    int m1 = s.Timetable.Stop("museum").departures[0].minutes[3];
                    long bytes;
                    var t = DriveRun(s, 0, 3, 480f, (b, tr) =>
                    {
                        if (b.PoleIndex == 0 && b.DoorsOpen && holdUntilFrames < 0) { s.HoldDoors(b, true); holdUntilFrames = 0; holdEnd = m1 + 40f / 60f; }
                        if (holdUntilFrames >= 0 && !released)
                        {
                            if (s.MinuteOfDay < holdEnd) { if (!(b.DoorsOpen && b.AtPole != null && b.Ride.AtStop)) heldOk = false; }
                            else { s.HoldDoors(b, false); released = true; }
                        }
                        if (released && b.PoleIndex == 1 && !b.Ride.AtStop && !b.StopRequested && !reqOk) { s.RequestStop(b); reqOk = b.StopRequested && b.Rig.StopLamps && b.Rig.NextStopRow == IwBusRig.RowStopping; }
                        if (reqOk && b.PoleIndex == 1 && b.DoorsOpen) lampsOff = !b.StopRequested && !b.Rig.StopLamps;
                    }, out bytes, false);
                    if (t != null)
                    {
                        Check("HoldDoors: the bus keeps its doors open at the pole 40 s past its minute, then leaves after the release", heldOk && released && t.depart[0] >= holdEnd && t.depart[0] < holdEnd + 10f / 60f,
                              "held " + heldOk + ", left " + Clock(t.depart[0]) + " (released " + Clock(holdEnd) + ")");
                        Check("RequestStop: lamps on and とまります until the next pole; off there", reqOk && lampsOff, reqOk + " / " + lampsOff);
                    }
                    s.ClearForTests(); IwTrafficTests.ClearTraffic(sys);
                }
                // the schedule by itself (autoSchedule): Friday 18:15 starts the last westbound run within 90 s; Saturday none; after the last bus none
                s.autoSchedule = true;
                IwCalendar.ForcedDayIndex = 0;
                s.SetClockForTests(18 * 60 + 15);
                for (int i = 0; i < 90f / Dt && s.ActiveCount == 0; i++) s.StepForTests(Dt);
                var lb = BusOfDir(s, 0);
                Check("schedule: Friday 18:15 starts the last westbound run (museum 18:17) by itself, about " + F(s.leadSeconds) + " s before its minute", lb != null && lb.RunIndex == 6 && s.ActiveCount == 1,
                      lb != null ? "run " + lb.RunIndex + " at " + Clock(s.MinuteOfDay) : "none");
                s.ClearForTests(); IwTrafficTests.ClearTraffic(sys);
                IwCalendar.ForcedDayIndex = 1;      // Saturday 16 Aug 2025
                bool satForce = s.ForceRunForTests(0, 9 * 60);
                s.SetClockForTests(9 * 60 + 55);
                int satRuns = 0;
                for (int i = 0; i < 180f / Dt; i++) { s.StepForTests(Dt); if (s.ActiveCount > 0) satRuns++; }
                int satDue = 0; for (float m = 0f; m < 1440f; m += 0.05f) { if (s.DueRun(0, 1, m) >= 0) satDue++; if (s.DueRun(1, 1, m) >= 0) satDue++; }
                Check("schedule: no bus on a Saturday (ForceRunForTests refused, 9:55-9:58 with the scheduler on: none, DueRun never)", !satForce && satRuns == 0 && satDue == 0, satForce + " / " + satRuns + " / " + satDue);
                s.ClearForTests(); IwTrafficTests.ClearTraffic(sys);
                IwCalendar.ForcedDayIndex = 0;
                bool lateForce = s.ForceRunForTests(0, 18 * 60 + 18);
                s.SetClockForTests(18 * 60 + 17);
                int lateRuns = 0;
                for (int i = 0; i < 180f / Dt; i++) { s.StepForTests(Dt); if (s.ActiveCount > 0) lateRuns++; }
                var friRuns = new HashSet<int>[] { new HashSet<int>(), new HashSet<int>() }; int afterLast = 0;
                for (float m = 0f; m < 1440f; m += 0.05f)
                    for (int d = 0; d < 2; d++)
                    {
                        int r = s.DueRun(d, 0, m);
                        if (r >= 0) friRuns[d].Add(r);
                        if (r >= 0 && m > s.Timetable.Last(s.CorePole(d, 0).stopId, d)) afterLast++;
                    }
                Check("schedule: none after the last bus (ForceRunForTests at 18:18 refused, 18:17-18:20 none, DueRun none after the last minute); 7 runs each way on a Friday",
                      !lateForce && lateRuns == 0 && afterLast == 0 && friRuns[0].Count == 7 && friRuns[1].Count == 7, lateForce + " / " + lateRuns + " / " + afterLast + ", runs " + friRuns[0].Count + "/" + friRuns[1].Count);
                s.autoSchedule = false;
                s.ClearForTests(); IwTrafficTests.ClearTraffic(sys);
                WaitingPlayer(sys, s);
                Check("bus sounds: the one-shots at half gain, the door chime at 0.35 (11-10, FR-47)", s.fxGain == 0.5f && s.chimeGain == 0.35f, F(s.fxGain) + " / " + F(s.chimeGain));
            }
            finally
            {
                IwBusSystem.Arrived -= OnArrived; IwBusSystem.Departing -= OnDeparting; IwBusSystem.LeftCore -= OnLeft;
                track = null;
            }
        }
    }
}
