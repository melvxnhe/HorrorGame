// IwWorldBuilder.TransitVehicles.cs  -  the taxi and community-bus prefabs (Design/Transit/RUNTIME_CONTRACT.md "Prefabs"):
//   Assets/Iwatsuki/Generated/Traffic/Veh_Taxi.prefab   Veh_Taxi.fbx + Vehicles.json "Veh_Taxi": built like the other cars (BuildVehicle:
//                                                        wheels, lamps, indicators, night beam, LODs, collider, Vehicle layer, IwVehicleRig)
//                                                        plus IwCabin (front_left, rear_left, rear_right; exits on the kerb side through the
//                                                        rear-left door), CabinZone, IwTaxiRig (dash sign, meter digits, rear-left sliding door
//                                                        on a vehicle-axis pivot, roof sign) and the trigger hotspots Hotspot_TaxiDoor (outside
//                                                        the rear-left door) and Hotspot_TaxiPay (the seat-back pay screen)
//   Assets/Iwatsuki/Generated/Traffic/Veh_Bus.prefab    Veh_Bus.fbx + Bus.json: the same plus IwCabin (bus_0 .. bus_13, exit through the front
//                                                        door: Bus.json exitPoint), CabinZone, IwBusRig (front swing door and middle plug door on
//                                                        pivots, destination and next-stop signs, stop buttons with lit material, passengers,
//                                                        body + wheels for the kneel) and the hotspots Hotspot_BusBoard (outside the middle
//                                                        door), Hotspot_BusExit (beside the fare box), Hotspot_BusIC (IC reader) and
//                                                        Hotspot_BusButton_<n> (each stop button)
// Hotspots are trigger boxes on the Default layer under Body, named like the car core's cabin hotspots (Hotspot_<Kind>): the game's
// Interactor ray hits triggers (QueryTriggerInteraction.Collide); the game adds its Interactable components. Interior parts are LOD0 only;
// lit signs that are seen from outside (roof sign, destination signs) are in LOD0 and LOD1. No Light component anywhere (§10.3 step 13:
// signs and lamps are emissive materials). Generator code only; called by BuildVehiclePrefabs.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using UnityEditor;
using UnityEngine;
using J = Iwatsuki.EditorTools.IwJson;

namespace Iwatsuki.EditorTools
{
    public static partial class IwWorldBuilder
    {
        public static readonly string[] TaxiHotspots = { "Hotspot_TaxiDoor", "Hotspot_TaxiPay" };
        public static readonly string[] BusHotspots = { "Hotspot_BusBoard", "Hotspot_BusExit", "Hotspot_BusIC" };
        public const string BusButtonHotspotPrefix = "Hotspot_BusButton_";
        /// <summary>Where the player stands after getting out of a taxi rear seat (vehicle space, kerb side; RUNTIME_CONTRACT.md).</summary>
        public static readonly Vector3 TaxiRearExit = new Vector3(-1.35f, 0f, -1.1f), TaxiFrontExit = new Vector3(-1.35f, 0f, 0.1f);

        /// <summary>Re-parents a model part under a new pivot in vehicle axes at `at` (body space), so poses work whatever rotation the FBX
        /// import gave the part. Null when the part is missing.</summary>
        static Transform PartPivot(Transform body, Func<string, Transform> find, string part, Vector3 at)
        {
            var x = find(part);
            if (x == null) return null;
            var p = new GameObject("Pivot_" + part).transform; p.SetParent(body, false);
            p.localPosition = at; p.localRotation = Quaternion.identity;
            x.SetParent(p, true);
            return p;
        }

        static Renderer[] PartRenderers(Func<string, Transform> find, string part)
        {
            var x = find(part);
            return x != null ? x.GetComponentsInChildren<Renderer>(true) : new Renderer[0];
        }

        static BoxCollider Hotspot(Transform parent, string name, Vector3 pos, Vector3 size)
        {
            var go = new GameObject(name); go.transform.SetParent(parent, false);
            go.layer = 0;                                             // Default (the vehicle root is on the Vehicle layer)
            go.transform.localPosition = pos;
            var bc = go.AddComponent<BoxCollider>(); bc.isTrigger = true; bc.size = size;
            return bc;
        }

        static IwIndoorZone CabinZoneAt(Transform body, Vector3 pos, Vector3 size)
        {
            var zgo = new GameObject("CabinZone"); zgo.transform.SetParent(body, false);
            zgo.transform.localPosition = pos;
            var zone = zgo.AddComponent<IwIndoorZone>(); zone.size = size;
            zgo.SetActive(false);                                     // on only while a player sits inside (IwCabin.SetOccupied)
            return zone;
        }

        static IwSeatAnchor MakeSeat(Transform body, string id, Vector3 eye, float yaw, float yawLimit, IwSeatSide door, Vector3 exit)
        {
            var go = new GameObject("Seat_" + id); go.transform.SetParent(body, false);
            go.transform.localPosition = eye; go.transform.localRotation = Quaternion.Euler(0f, yaw, 0f);
            var a = go.AddComponent<IwSeatAnchor>();
            a.id = id; a.yawLimit = yawLimit; a.pitchUp = 40f; a.pitchDown = 50f; a.doorSide = door; a.phoneAllowed = true; a.exitLocal = exit;
            return a;
        }

        // ------------------------------------------------------------------------------------------------ taxi
        static void BuildTaxi(Result res, VehKit kit, int t, string name, GameObject model, Dictionary<string, object> vi)
        {
            int seats = 0, digits = 0, hot = 0; bool door = false, dash = false, roof = false, rear = false;
            var prefab = BuildVehicle(res, kit, t, name, model, vi, (root, rig, body, find, lod0, lod1) =>
            {
                var cabin = root.AddComponent<IwCabin>();
                var taxi = root.AddComponent<IwTaxiRig>();
                rig.taxi = taxi; taxi.cabin = cabin;
                // LOD0 interior and parts; the roof sign is seen from afar too
                foreach (var n in new[] { "Cabin_LOD0", "DashSign_LOD0", "RoofSign_LOD0" }) lod0.AddRange(PartRenderers(find, n));
                lod1.AddRange(PartRenderers(find, "RoofSign_LOD0"));
                // rear-left sliding door on a pivot at its closed origin (front-bottom corner), vehicle axes
                var dj = J.O(vi, "doorRL");
                if (dj != null)
                {
                    taxi.door = PartPivot(body, find, J.S(dj, "object", "DoorRL_LOD0"), JV3(J.Get(dj, "closed")));
                    if (taxi.door != null) { door = true; lod0.AddRange(taxi.door.GetComponentsInChildren<Renderer>(true)); }
                    taxi.axisOut = JV3(J.Get(dj, "axisOut")); taxi.axisBack = JV3(J.Get(dj, "axisBack"));
                    taxi.openOut = J.F(dj, "openOut", 0.05f); taxi.openBack = J.F(dj, "openBack", 0.75f);
                }
                // dashboard sign (4-row atlas, row 0 authored) and meter digits (13-cell atlas, '0' authored)
                var ds = J.O(vi, "dashSign");
                taxi.rowPitch = 1f / Mathf.Max(1f, J.F(ds, "rows", 4f));
                var dsr = find("DashSign_LOD0"); taxi.dashSign = dsr != null ? dsr.GetComponent<Renderer>() : null; dash = taxi.dashSign != null;
                var md = J.O(vi, "meterDigits");
                taxi.cellCount = (J.S(md, "cells") ?? "0123456789,¥ ").Length;
                int count = (int)J.F(md, "count", 6f);
                var dl = new List<Renderer>();
                for (int i = 0; i < count; i++)
                {
                    var d = find("Meter_Digit" + i);
                    var r = d != null ? d.GetComponent<Renderer>() : null;
                    dl.Add(r); if (r != null) { lod0.Add(r); digits++; }
                }
                taxi.digits = dl.ToArray();
                var rs = find("RoofSign_LOD0"); taxi.roofSign = rs != null ? rs.GetComponentInChildren<Renderer>(true) : null; roof = taxi.roofSign != null;
                // seats (Vehicles.json seats: eye, restYaw, yawLimit); every seat leaves on the kerb side (the only sliding door is rear left)
                var list = new List<IwSeatAnchor>();
                var sj = J.O(vi, "seats");
                if (sj != null)
                    foreach (var kv in sj)
                    {
                        var d = J.O(kv.Value); if (d == null) continue;
                        bool rearSeat = kv.Key.StartsWith("rear", StringComparison.Ordinal);
                        var a = MakeSeat(body, kv.Key, JV3(J.Get(d, "eye")), J.F(d, "restYaw", 0f), J.F(d, "yawLimit", rearSeat ? 120f : 110f), IwSeatSide.Left, rearSeat ? TaxiRearExit : TaxiFrontExit);
                        list.Add(a);
                        if (kv.Key == "rear_left") { taxi.rearSeat = a; rear = true; }
                    }
                cabin.seats = list.ToArray(); seats = list.Count;
                // hotspots: outside the rear-left door (beyond the body box, half width 0.85 m) and on the pay screen
                var closed = dj != null ? JV3(J.Get(dj, "closed")) : new Vector3(-0.84f, 0.27f, 0f);
                taxi.doorHotspot = Hotspot(body, "Hotspot_TaxiDoor", new Vector3(closed.x - 0.16f, closed.y + 0.62f, closed.z - 0.42f), new Vector3(0.3f, 1.1f, 0.85f)); hot++;
                taxi.payHotspot = Hotspot(body, "Hotspot_TaxiPay", JV3(J.Get(vi, "payScreen")), new Vector3(0.26f, 0.18f, 0.1f)); hot++;
                if (taxi.rearSeat != null) taxi.rearSeat.doorHandle = taxi.doorHotspot.transform;
                cabin.zone = CabinZoneAt(body, new Vector3(0f, 0.3f, -0.4f), new Vector3(1.5f, 1.25f, 2.4f));
            });
            Check(res, "traffic: taxi prefab with IwTaxiRig + IwCabin", prefab != null && prefab.GetComponent<IwTaxiRig>() != null && prefab.GetComponent<IwCabin>() != null, prefab != null ? prefab.name : "missing");
            Check(res, "traffic: taxi parts (door, dash sign, 6 digits, roof sign, rear_left seat, 2 hotspots)", door && dash && digits == 6 && roof && rear && hot == 2,
                "door " + door + ", dash " + dash + ", digits " + digits + ", roof " + roof + ", rear_left " + rear + ", " + seats + " seats, " + hot + " hotspots");
            if (prefab != null) Check(res, "traffic: taxi has no Light component (§10.3 step 13)", prefab.GetComponentsInChildren<Light>(true).Length == 0, "ok");
        }

        // ------------------------------------------------------------------------------------------------ bus
        static void BuildBus(Result res, VehKit kit, int t, string name, GameObject model, Dictionary<string, object> vi)
        {
            int seats = 0, dests = 0, buttons = 0, figures = 0, hot = 0; bool doors = false, next = false;
            var prefab = BuildVehicle(res, kit, t, name, model, vi, (root, rig, body, find, lod0, lod1) =>
            {
                var cabin = root.AddComponent<IwCabin>();
                var bus = root.AddComponent<IwBusRig>();
                rig.bus = bus; bus.cabin = cabin;
                // doors on pivots in vehicle axes: the front leaf about its hinge, the middle leaf at its closed centre
                var dj = J.O(vi, "doors"); var fj = J.O(dj, "front"); var mj = J.O(dj, "mid");
                bus.doorFront = PartPivot(body, find, J.S(fj, "object", "DoorFront_LOD0"), JV3(J.Get(fj, "pivot")));
                bus.frontHingeAxis = J.Has(fj, "hingeAxis") ? JV3(J.Get(fj, "hingeAxis")) : Vector3.up;
                bus.frontOpenAngle = J.F(fj, "openAngle", 88f);
                bus.doorMid = PartPivot(body, find, J.S(mj, "object", "DoorMid_LOD0"), JV3(J.Get(mj, "closedPos")));
                var path = J.A(mj, "openPath");
                if (path != null && path.Count >= 3) { bus.midOut = JV3(path[1]) - JV3(path[0]); bus.midSlide = JV3(path[2]) - JV3(path[1]); }
                var secs = J.A(mj, "openSeconds");
                if (secs != null && secs.Count >= 2) { float a = J.F(secs[0]), b = J.F(secs[1]); bus.midOutShare = a / Mathf.Max(0.01f, a + b); }
                doors = bus.doorFront != null && bus.doorMid != null;
                if (bus.doorFront != null) lod0.AddRange(bus.doorFront.GetComponentsInChildren<Renderer>(true));
                if (bus.doorMid != null) lod0.AddRange(bus.doorMid.GetComponentsInChildren<Renderer>(true));
                // LED signs: destination (front, side, rear; LOD0 + LOD1) and the next-stop display (LOD0)
                var sg = J.O(vi, "signs");
                bus.rowPitch = J.F(sg, "rowPitchV", 0.125f);
                var dl = new List<Renderer>();
                foreach (var o in J.A(sg, "objects").Select(J.O))
                {
                    var x = find(J.S(o, "name")); var r = x != null ? x.GetComponent<Renderer>() : null;
                    if (r == null) continue;
                    lod0.Add(r);
                    if (J.S(o, "material") == "IW_Bus_NextStop") { bus.nextStop = r; bus.nextAuthoredRow = (int)J.F(o, "authoredRow", 3f); next = true; }
                    else { dl.Add(r); lod1.Add(r); bus.destAuthoredRow = (int)J.F(o, "authoredRow", 0f); }
                }
                bus.destSigns = dl.ToArray(); dests = dl.Count;
                // stop buttons: unlit / lit registry materials, one hotspot each just in front of the button face
                var bj = J.O(vi, "stopButtons");
                bus.buttonOff = TlMat(J.S(bj, "material", "IW_Bus_StopButton")); bus.buttonOn = TlMat(J.S(bj, "litMaterial", "IW_Bus_StopButton_Lit"));
                var br = new List<Renderer>(); var bh = new List<Collider>();
                foreach (var o in J.A(bj, "buttons").Select(J.O))
                {
                    string bn = J.S(o, "name");
                    var x = find(bn); var r = x != null ? x.GetComponent<Renderer>() : null;
                    br.Add(r); if (r != null) { lod0.Add(r); buttons++; }
                    int idx; int.TryParse(bn.Substring(bn.LastIndexOf('_') + 1), NumberStyles.Integer, CultureInfo.InvariantCulture, out idx);
                    var nrm = J.Has(o, "normal") ? JV3(J.Get(o, "normal")) : Vector3.back;
                    bh.Add(Hotspot(body, BusButtonHotspotPrefix + idx, JV3(J.Get(o, "pos")) + nrm * 0.03f, new Vector3(0.12f, 0.12f, 0.12f))); hot++;
                }
                bus.stopButtons = br.ToArray(); bus.buttonHotspots = bh.ToArray();
                foreach (var n in new[] { J.S(J.O(vi, "fareBox"), "object", "FareBox_LOD0"), J.S(J.O(vi, "icReader"), "object", "ICReader_LOD0") }) lod0.AddRange(PartRenderers(find, n));
                // seats (Bus.json order bus_0 .. bus_13): every seat leaves through the front door (exitPoint, kerb side)
                var exit = JV3(J.Get(vi, "exitPoint"));
                var list = new List<IwSeatAnchor>();
                foreach (var o in J.A(vi, "seats").Select(J.O))
                    list.Add(MakeSeat(body, J.S(o, "id"), JV3(J.Get(o, "eye")), J.F(o, "restYaw", 0f), J.F(o, "yawLimit", 120f), IwSeatSide.Left, exit));
                bus.seats = list.ToArray(); cabin.seats = bus.seats; seats = list.Count;
                // passenger figures and the seat each uses
                var pg = new List<GameObject>(); var ps = new List<int>();
                foreach (var o in J.A(vi, "passengers").Select(J.O))
                {
                    var x = find(J.S(o, "name")); if (x == null) continue;
                    pg.Add(x.gameObject); lod0.AddRange(x.GetComponentsInChildren<Renderer>(true));
                    ps.Add(list.FindIndex(a => a.id == J.S(o, "seat")));
                    figures++;
                }
                bus.passengers = pg.ToArray(); bus.passengerSeat = ps.ToArray();
                // kneel: the body drops, the wheel pivots under it stay on the road
                bus.body = body; bus.wheels = rig.wheels; bus.kneelDrop = J.F(vi, "kneelDrop", 0.07f);
                var bp = new GameObject("BoardPoint").transform; bp.SetParent(body, false); bp.localPosition = JV3(J.Get(vi, "boardPoint")); bus.boardPoint = bp;
                var ep = new GameObject("ExitPoint").transform; ep.SetParent(body, false); ep.localPosition = exit; bus.exitPoint = ep;
                // hotspots: outside the middle door (beyond the body box, half width 1.04 m), beside the fare box inside, on the IC reader
                var mo = J.O(mj, "opening"); var mc = mo != null ? JV3(J.Get(mo, "centre")) : new Vector3(-1.04f, 1.3f, -0.9f);
                bus.boardHotspot = Hotspot(body, "Hotspot_BusBoard", new Vector3(mc.x - 0.25f, 1.2f, mc.z), new Vector3(0.5f, 1.9f, J.F(mo, "width", 1.1f) + 0.1f)); hot++;
                var es = J.Has(vi, "exitStand") ? JV3(J.Get(vi, "exitStand")) : new Vector3(-0.45f, 0.33f, 2.85f);
                bus.exitHotspot = Hotspot(body, "Hotspot_BusExit", new Vector3(es.x, es.y + 0.8f, es.z - 0.2f), new Vector3(0.6f, 1.6f, 0.6f)); hot++;
                bus.icHotspot = Hotspot(body, "Hotspot_BusIC", JV3(J.Get(J.O(vi, "icReader"), "pos")), new Vector3(0.18f, 0.18f, 0.14f)); hot++;
                cabin.zone = CabinZoneAt(body, new Vector3(0f, 0.33f, 0f), new Vector3(2.0f, 2.1f, 6.9f));
            });
            Check(res, "traffic: bus prefab with IwBusRig + IwCabin", prefab != null && prefab.GetComponent<IwBusRig>() != null && prefab.GetComponent<IwCabin>() != null, prefab != null ? prefab.name : "missing");
            Check(res, "traffic: bus parts (2 doors, 3 destination signs, next stop, 10 buttons, 3 figures, 14 seats, 13 hotspots)",
                doors && dests == 3 && next && buttons == 10 && figures == 3 && seats == 14 && hot == 13,
                "doors " + doors + ", dest " + dests + ", next " + next + ", buttons " + buttons + ", figures " + figures + ", seats " + seats + ", hotspots " + hot);
            if (prefab != null) Check(res, "traffic: bus has no Light component (§10.3 step 13)", prefab.GetComponentsInChildren<Light>(true).Length == 0, "ok");
        }
    }
}
