// TownSmoke.Ride.cs  -  the steps of the town smoke run that ride: the own bike, a called taxi, the community bus, a rental scooter.
// All of it by keys; the seams "phone / pockets / pause while seated" (FR 13-18) are played in every seat. List and rules: TownSmoke.cs.
using System;
using System.Collections;
using Iwatsuki;
using UnityEngine;
using Kb = UnityEngine.InputSystem.Key;

namespace Game
{
    public sealed partial class TownSmoke
    {
        int bells;
        void OnBell(Vector3 at) { bells++; }

        static BikeRider Rider { get { var p = Player; return p != null ? p.rider != null ? p.rider : p.GetComponent<BikeRider>() : null; } }

        /// <summary>Holds E until it has worked (long uses take 0.6 s).</summary>
        IEnumerator HoldE(string what, Func<bool> until)
        {
            Hold(Kb.E, true);
            yield return Until(what, until, 2.5f);
            bool ok = got; Hold(Kb.E, false); yield return Frames(2); got = ok;
        }

        float topSpeed, ridden; int backedOut;
        /// <summary>Rides along the line a -> b with the pedal and the steering keys, `side` m left of its middle, for so many metres. A rider who
        /// stands before something walks the bike back and goes round, as a player does. Results: got, topSpeed, ridden, backedOut.</summary>
        IEnumerator RideAlong(Vector3 a, Vector3 b, float side, float metres, float seconds)
        {
            var r = Rider; topSpeed = 0f; ridden = 0f; backedOut = 0; got = false;
            doing = "ride along " + P(a) + " -> " + P(b);
            float line = YawTo(a, b), still = 0f; Vector3 dir = Quaternion.Euler(0f, line, 0f) * Vector3.forward, left = -(Quaternion.Euler(0f, line, 0f) * Vector3.right);
            Vector3 last = Player.transform.position;
            for (float t = 0f; t < seconds && r.Riding; t += Time.deltaTime)
            {
                Vector3 at = Player.transform.position;
                ridden += Vector3.Dot(at - last, dir); last = at;
                topSpeed = Mathf.Max(topSpeed, r.Speed);
                if (ridden >= metres) { got = true; break; }
                float off = side - Vector3.Dot(at - a, left);                                 // metres still to go to the left
                float turn = Mathf.DeltaAngle(r.Heading, line - Mathf.Clamp(off * 14f, -35f, 35f));
                still = Mathf.Abs(r.Speed) < 0.2f ? still + Time.deltaTime : 0f;
                if (still > 2f && backedOut < 3)
                {
                    backedOut++; still = 0f;
                    Hold(Kb.W, false); Hold(Kb.A, false); Hold(Kb.D, false); Hold(Kb.S, true);
                    yield return Wait(1.6f); Hold(Kb.S, false);
                    continue;
                }
                Hold(Kb.W, true); Hold(Kb.A, turn < -4f); Hold(Kb.D, turn > 4f);
                yield return null;
            }
            bool ok = got;
            Hold(Kb.W, false); Hold(Kb.A, false); Hold(Kb.D, false);
            yield return Frames(2); got = ok;
        }

        /// <summary>Brakes (S) until it stands; S held longer would walk it back.</summary>
        IEnumerator Brake()
        {
            var r = Rider;
            Hold(Kb.S, true);
            yield return Until("brake to a stop", () => r.Speed < 0.35f, 6f);
            bool ok = got; Hold(Kb.S, false); yield return Frames(4); got = ok;
        }

        // ================================================================== the own bike
        // lane_mound of the layout, the lane before the player's home (yaw 47)
        static readonly Vector3 LaneA = new Vector3(-6f, 0f, 36.42f), LaneB = new Vector3(65.28f, 0f, 102.89f);
        IEnumerator BikeStep()
        {
            var bike = PlayerBike.Main; var r = Rider;
            if (!Check("the bike and its rider are there", bike != null && r != null)) yield break;
            Vector3 home = bike.transform.position;
            Stand(home + bike.transform.right * 1.5f, 0f);
            yield return FaceTarget(bike, bike.transform.position.y);
            if (!Check("the view finds the bike", got, P(home))) yield break;
            string line = Line; bool locked = bike.locked;
            yield return HoldE("get on the bike", () => r.Active);
            Check("E held unlocks the bike and gets on", got && line.Contains("E  "), "'" + line + "', was locked " + locked);
            yield return Until("in the saddle", () => r.Riding, 4f);
            if (!Check("in the saddle", got, r.State.ToString())) yield break;
            yield return Frames(3); line = GameHud.I.prompt.text;
            Check("the first ride names its keys", line.Contains("W  Pedal") && line.Contains("F  Bell"), line);

            yield return RideAlong(LaneA, LaneB, 1f, 20f, 25f);
            Check("W, A and D ride 20 m up the lane", got, F(ridden) + " m, top " + F(topSpeed) + " m/s, walked back " + backedOut + " times, at " + P(Player.transform.position));
            Check("... at the pace of a bicycle", topSpeed > 3.4f && topSpeed < 7.5f, F(topSpeed) + " m/s");
            bells = 0;
            yield return Press(Kb.F);
            Check("F rings the bell once", bells == 1, bells + " rings");

            // the phone while rolling: brakes first
            Hold(Kb.W, true); yield return Wait(1.5f); Hold(Kb.W, false);
            float v = r.Speed;
            yield return Press(Kb.Tab);
            yield return Until("the bike to stand and the phone to come up", () => G.PhoneMode == PhoneState.InHand, 5f);
            Check("Tab while rolling brakes, then takes the phone out", got && r.Riding && Mathf.Abs(r.Speed) < 0.1f, "from " + F(v) + " m/s");
            yield return Wait(0.2f);                                               // the line is written after the phone has changed its state
            Check("with the phone in the hand the line still offers to get off", Line == "E  " + BikeContent.Current.promptGetOff + PhoneAway, Line);
            yield return Press(Kb.DownArrow); yield return Press(Kb.UpArrow);
            Check("the arrow keys scroll the phone, they do not pedal it away", r.Riding && G.PhoneMode == PhoneState.InHand && Mathf.Abs(r.Speed) < 0.1f, G.PhoneMode + ", " + F(r.Speed, "0.00") + " m/s");
            yield return Press(Kb.Tab);
            yield return Press(Kb.I);
            Check("the pockets stay shut on the bike", !G.PocketsOpen && r.Riding);
            if (G.PocketsOpen) yield return Press(Kb.I);
            yield return PauseHere("on the bike", () => r.Riding);

            yield return RideAlong(LaneA, LaneB, 1f, 6f, 10f);
            yield return Brake();
            Check("S stops the bike", got, F(r.Speed, "0.00") + " m/s");
            Check("the prompt offers to get off", Line == "E  " + BikeContent.Current.promptGetOff, Line);
            yield return Press(Kb.E);
            yield return Until("off the bike", () => !r.Active, 4f);
            Check("E gets off", got, r.State + ", '" + r.PromptLine + "'");
            Check("the bike stands beside him, locked", !bike.Ridden && bike.locked == bike.lockOnPark && Flat(bike.transform.position, Player.transform.position) < 2.5f && Flat(bike.transform.position, home) > 10f,
                  P(bike.transform.position) + ", " + F(Flat(bike.transform.position, home)) + " m from home, locked " + bike.locked);
        }

        // ================================================================== the taxi
        IEnumerator TaxiStep()
        {
            var taxi = TaxiDirector.Current; const string to = "museum";
            if (!Check("the town has taxis", taxi != null && IwTrafficSystem.Current != null)) yield break;
            int cash = IcCard.Cash, card = IcCard.Balance, rides = GameState.Data.transit.taxiRides;
            yield return PhoneUp("map");
            yield return PickPlace(to);
            if (!got) { yield return FocusPhone(false); yield return PhoneDown(); yield break; }
            var map = App<MapApp>();
            yield return UntilReal("the taxi button", () => map.taxiButton.gameObject.activeInHierarchy && map.taxiButton.interactable, 3f);
            Check("the map offers a taxi there", got && map.taxiText.text == MapApp.TaxiCall, map.taxiText.text);
            yield return PressButton(map.taxiButton, "the taxi button");
            Check("one press calls a taxi", taxi.Phase == TaxiPhase.Called && taxi.Called, taxi.Phase + ", " + F(taxi.CallMinutesLeft) + " min");
            yield return FocusPhone(false);
            yield return PhoneDown();
            if (taxi.Phase == TaxiPhase.Idle) yield break;

            yield return Until("the taxi to set out", () => taxi.Phase >= TaxiPhase.Approaching || taxi.Phase == TaxiPhase.Idle, 260f);
            Vector3 kerb;
            if (!Check("within minutes one is on its way", taxi.PickupAt(out kerb), taxi.Phase.ToString())) yield break;
            Note("pick-up at " + P(kerb) + ", " + F(Flat(kerb, Player.transform.position)) + " m from the player");
            yield return Until("the taxi at the kerb with its door open", () => taxi.Phase == TaxiPhase.AtPickup && taxi.Door01 > 0.95f || taxi.Phase == TaxiPhase.Idle, 180f);
            if (!Check("it stops and opens the door", got && taxi.Phase == TaxiPhase.AtPickup, taxi.Phase.ToString())) yield break;
            // beside the rear door: the prompt works from there, whatever the eyes rest on
            Vector3 door = taxi.Rig.doorHotspot != null ? taxi.Rig.doorHotspot.transform.position : kerb;
            yield return BesideDoor(door, taxi.Rig.transform, 1.3f);
            yield return Press(Kb.Tab);                                                    // R2P-1: the map still in the hand, one E gets in
            yield return Until("the phone in the hand", () => G.PhoneMode == PhoneState.InHand, 3f);
            yield return PressAt(TaxiDirector.PGetIn, 4f);
            if (!got) yield break;
            Check("... from the phone in the hand, which goes away", G.PhoneMode == PhoneState.Down, G.PhoneMode.ToString());
            yield return UntilReal("in the back seat", () => taxi.Phase == TaxiPhase.Choosing && taxi.Seated && taxi.menu.IsOpen, 12f);
            if (!Check("E gets in, and the driver asks where to", got, taxi.Phase.ToString())) yield break;
            string[] ids = new string[TransitMenu.MaxRows], texts = new string[TransitMenu.MaxRows];
            int n = taxi.BuildOptions(ids, texts), row = Array.IndexOf(ids, to);
            if (!Check("the list has the place of the map", row >= 0 && row < n, string.Join(" | ", texts))) row = 0;
            for (int i = 0; i < row; i++) yield return Press(Kb.DownArrow);
            yield return Press(Kb.Enter);
            yield return Until("the taxi to drive off", () => taxi.Phase == TaxiPhase.Riding && taxi.Ride != null && taxi.Ride.Speed > 1f, 60f);
            if (!Check("Enter chooses it and the taxi drives, meter running", got && taxi.DestinationId == to && taxi.MeterRunning, taxi.Phase + " to '" + taxi.DestinationId + "'")) yield break;
            Check("seated the prompt is \"" + TaxiDirector.PStop + "\"", Line.Contains(TaxiDirector.PStop), Line);
            Func<bool> on = () => taxi.Seated && taxi.Phase == TaxiPhase.Riding && !taxi.WantsStop;
            yield return Overlays("in the taxi", on, true);
            int fare0 = taxi.Fare;
            yield return Until("the taxi to arrive", () => taxi.Phase == TaxiPhase.Arrived || taxi.Phase == TaxiPhase.Idle, 400f);
            if (!Check("it arrives", got && taxi.Phase == TaxiPhase.Arrived, taxi.Phase.ToString())) yield break;
            int fare = taxi.Fare;
            Check("the meter shows a fare", fare >= 500 && fare >= fare0 && taxi.Rig.Fare == fare, fare + " yen, display " + taxi.Rig.Fare);
            yield return PressAt(TaxiDirector.PPay, 4f);
            Check("E pays by card: the receipt is in the pockets", taxi.Phase == TaxiPhase.Paid && GameState.HasItem(GameState.TaxiReceiptId) && GameState.Data.transit.taxiFare == fare && GameState.Data.transit.taxiRides == rides + 1,
                  taxi.Phase + ", fare " + GameState.Data.transit.taxiFare + ", rides " + GameState.Data.transit.taxiRides);
            Check("... and the wallet and the PASMO are as they were", IcCard.Cash == cash && IcCard.Balance == card);
            yield return PressAt(TaxiDirector.PGetOut, 4f);
            yield return UntilReal("out of the taxi", () => taxi.Phase == TaxiPhase.Idle && !taxi.Busy && Free, 12f);
            Check("E gets out", got, taxi.Phase.ToString());
            var pl = Array.Find(Phone.Places.places, x => x.id == to);
            float off = pl != null ? Vector2.Distance(pl.RouteTarget, new Vector2(Player.transform.position.x, Player.transform.position.z)) : -1f;
            Check("... near the museum, on firm ground", off >= 0f && off < taxi.destSearch + 30f && Player.transform.position.y > -0.5f, F(off) + " m, " + P(Player.transform.position));
            yield return UntilReal("the autosave", () => SaveSystem.LastWritten != null && SaveSystem.LastWritten.kind == SaveKind.Auto && SaveSystem.LastWritten.placeName == "Taxi", 10f);
            Check("an autosave follows the ride", got, SaveSystem.LastWritten != null ? SaveSystem.LastWritten.kind + " '" + SaveSystem.LastWritten.placeName + "'" : "none");
        }

        /// <summary>Stands the player on the pavement side of a vehicle's door, looking past it along the road (so that a prompt has to come from
        /// standing there), or, where there is no room, anywhere free around it.</summary>
        IEnumerator BesideDoor(Vector3 door, Transform car, float away)
        {
            doing = "stand beside the door at " + P(door);
            Vector3 outward = Vector3.Dot(door - car.position, car.right) > 0f ? car.right : -car.right; outward.y = 0f; outward.Normalize();
            var p = Player;
            foreach (float d in new[] { away, away + 0.4f, away - 0.4f, away + 0.8f })
                foreach (float a in new[] { 0f, 25f, -25f, 50f, -50f })
                {
                    Vector3 feet = door + Quaternion.Euler(0f, a, 0f) * outward * d; RaycastHit h;
                    if (!Physics.Raycast(new Vector3(feet.x, car.position.y + 1.6f, feet.z), Vector3.down, out h, 3f, ~(1 << BikeRider.VehicleLayer), QueryTriggerInteraction.Ignore)) continue;
                    feet.y = h.point.y + 0.02f;
                    if (!Room(feet)) continue;
                    p.Teleport(feet, YawTo(feet, door), 0f);
                    yield return Frames(3);
                    got = true; yield break;
                }
            got = false; Note("no free place beside the door at " + P(door));
        }

        // ================================================================== the bus
        IEnumerator BusStep()
        {
            var dir = BusDirector.Current; var sys = IwBusSystem.Current;
            if (!Check("the town has its bus", dir != null && sys != null && sys.Timetable != null)) yield break;
            var pole = sys.CorePole(0, 0); var last = sys.CorePole(0, sys.CorePoleCount(0) - 1);
            if (!Check("two poles towards the wards", pole != null && last != null && pole != last)) yield break;
            // the next bus; the wait for it is skipped like a wait on a bench, down to three minutes
            float now = Clock % 1440f; int dep = sys.Timetable.Next(pole.stopId, 0, now + 1.5f, true);
            if (!Check("a bus is still to come today", dep > 0, "last at " + sys.Timetable.Last(pole.stopId, 0) / 60 + ":" + (sys.Timetable.Last(pole.stopId, 0) % 60).ToString("00") + ", now " + GameState.ClockText())) yield break;
            Vector3 h = pole.HeadingVector, away = pole.transform.position - pole.stopPoint; away -= h * Vector3.Dot(away, h); away.y = 0f; away.Normalize();
            Stand(pole.transform.position + away * 0.5f - h * 1.2f, YawTo(pole.transform.position, pole.transform.position - h));
            if (dep - now > 3.2f) GameState.SkipMinutes(dep - 3f - now);
            Note("waiting at '" + pole.stopId + "' for the bus at " + dep / 60 + ":" + (dep % 60).ToString("00") + ", clock " + GameState.ClockText());
            IwBusSystem.Bus bus = null;
            yield return Until("the bus at the pole, doors open", () =>
            {
                bus = sys.BusAt(pole);
                return bus != null && bus.Dir == 0 && bus.DoorsOpen && bus.Rig.Mid01 > 0.9f;
            }, 420f);
            if (!Check("the bus comes and opens its doors", got, "buses on the road " + sys.ActiveCount)) yield break;
            float late = Clock % 1440f - dep;
            Check("... within two minutes of the timetable", late > -2f && late < 2f, F(late) + " min");
            int card = IcCard.Balance, rides = GameState.Data.transit.busRides;
            yield return BesideDoor(bus.Rig.boardHotspot != null ? bus.Rig.boardHotspot.transform.position : bus.Rig.boardPoint.position, bus.Rig.transform, 1.4f);
            yield return PressAt(BusDirector.PGetOn, 5f);
            if (!got) yield break;
            yield return UntilReal("on the bus", () => dir.Seated && dir.Phase == BusPhase.Seated && !dir.Busy, 12f);
            if (!Check("E gets on and sits down", got, dir.Phase.ToString())) yield break;
            yield return PressAt(BusDirector.PTap, 4f);
            Check("E taps the card; nothing is taken yet", dir.Tapped && IcCard.Balance == card, "tapped " + dir.Tapped + ", card " + IcCard.Balance);
            yield return Until("the bus to leave", () => dir.Departed && bus.AtPole == null, 120f);
            Check("the bus leaves with him", got && dir.Seated);
            yield return Until("the prompt for the stop button", () => Line.Contains(BusDirector.PPress), 5f);
            Func<bool> on = () => dir.Seated && !bus.StopRequested;
            yield return Overlays("on the bus", on, true);
            if (bus.AtPole == null)
            {
                yield return Press(Kb.Tab);                                                // R2P-1
                yield return Until("the phone in the hand", () => G.PhoneMode == PhoneState.InHand, 3f);
                yield return PressAt(BusDirector.PPress, 5f);
                Check("E presses the stop button, from the phone in the hand", bus.StopRequested && G.PhoneMode == PhoneState.Down, G.PhoneMode.ToString());
            }
            yield return Until("the next stop, doors open", () => dir.Phase == BusPhase.Seated && bus.AtPole != null && bus.DoorsOpen && Line.Contains(BusDirector.PGetOff), 300f);
            if (!Check("it stops at the last pole in town", got && bus.AtPole == last, bus.AtPole != null ? bus.AtPole.stopId : "on the road")) yield break;
            yield return PressAt(BusDirector.PGetOff, 4f);
            yield return UntilReal("off the bus", () => dir.Phase == BusPhase.Idle && !dir.Busy && Free, 12f);
            int fare = sys.Timetable.file.fares.core_ic;
            Check("E gets off, the card pays " + fare + " yen", got && dir.LastFare == fare && dir.LastPaidIc && IcCard.Balance == card - fare && GameState.Data.transit.busRides == rides + 1,
                  "fare " + dir.LastFare + ", card " + card + " -> " + IcCard.Balance + ", rides " + GameState.Data.transit.busRides);
            Check("... beside the pole", Flat(Player.transform.position, last.transform.position) < 4f, F(Flat(Player.transform.position, last.transform.position)) + " m");
        }

        // ================================================================== the rental scooter
        // lane_a of the layout, south of Route 122 (yaw 101), straight for 78 m
        static readonly Vector3 RoadA = new Vector3(-3.72f, 0f, -27.9f), RoadB = new Vector3(72.78f, 0f, -43.09f);
        IEnumerator ScooterStep()
        {
            var sys = ShareSystem.I; var r = Rider;
            if (!Check("the ports are there", sys != null && sys.Model != null && sys.ports.Length > 0)) yield break;
            var port = sys.Port("port_a"); ShareScooter s = null; int free = -1;
            for (int k = 0; port != null && k < port.SlotCount; k++)
            {
                var v = sys.Model.Docked(port.portId, k);
                if (v == null) { if (sys.Model.SlotFree(port.portId, k)) free = k; continue; }
                if (s == null && sys.Model.CanRent(v.id) != ShareRentResult.BatteryLow) s = sys.Scooter(v.id);
            }
            if (!Check("port A has a scooter and a free slot", s != null && free >= 0)) yield break;
            Vector3 front = port.slots[free].position - port.slots[free].forward * 3f;
            Stand(front, port.slots[free].eulerAngles.y);

            if (!sys.Model.SignedUp) yield return SignUp(sys);
            if (!sys.Model.SignedUp) yield break;
            yield return FaceTarget(s, s.transform.position.y);
            if (!Check("the view finds the scooter", got, s.vehicleId)) yield break;
            string line = Line; int receipts = sys.Model.Data.receipts.Count;
            yield return HoldE("rent and get on", () => r.Active);
            Check("E held rents it and gets on", got && line.StartsWith("Hold E") && sys.Model.HasRental && sys.Model.Data.rentalVehicle == s.vehicleId, "'" + line + "', rental '" + sys.Model.Data.rentalVehicle + "'");
            yield return Until("on the scooter", () => r.Riding, 4f);
            if (!Check("on the scooter", got, r.State.ToString())) yield break;
            yield return Frames(3); line = GameHud.I.prompt.text;
            Check("the first rental ride names its keys", line.Contains("M  Pavement mode") && line.Contains("S  Brake"), line);
            Vector3 at = Player.transform.position;
            Hold(Kb.S, true); yield return Until("walk it out of the slot", () => Flat(at, Player.transform.position) > 1.2f, 5f); bool back = got; Hold(Kb.S, false); yield return Frames(4);
            Check("S walks it back out of the slot", back, F(Flat(at, Player.transform.position)) + " m");

            float bat = s.Battery, metres = sys.Model.Data.rentalMeters;
            Vector3 left = -(Quaternion.Euler(0f, YawTo(RoadA, RoadB), 0f) * Vector3.right), from = Vector3.Lerp(RoadA, RoadB, 0.12f) + left;
            Stand(from, YawTo(RoadA, RoadB)); yield return Frames(3);
            Check("(moved to the lane, still riding)", r.Riding && Flat(s.transform.position, Player.transform.position) < 1.5f);
            yield return RideAlong(RoadA, RoadB, 1f, 40f, 30f);
            Check("W, A and D ride 40 m down the lane", got, F(ridden) + " m, top " + F(topSpeed) + " m/s, walked back " + backedOut + " times, at " + P(Player.transform.position));
            Check("... no faster than 20 km/h", topSpeed > 4f && topSpeed <= r.Profile.topSpeed + 0.1f, F(topSpeed * 3.6f) + " km/h");
            Check("the battery and the metres count", s.Battery < bat && sys.Model.Data.rentalMeters > metres + 30f, F(bat, "0.0000") + " -> " + F(s.Battery, "0.0000") + ", " + F(sys.Model.Data.rentalMeters) + " m");
            yield return Brake();
            yield return PauseHere("on the scooter", () => r.Riding && sys.Model.HasRental);

            // into the free slot of port A
            Vector3 slot = port.slots[free].position, fwd = port.slots[free].forward; fwd.y = 0f; fwd.Normalize();
            Stand(slot - fwd * 2.8f, port.slots[free].eulerAngles.y); yield return Frames(3);
            yield return Until("roll into the slot", () => { Hold(Kb.W, r.Speed < 1.2f); return Vector3.Dot(slot - r.ParkedOrigin, fwd) < 0.4f; }, 8f);      // short pushes
            Hold(Kb.W, false);
            yield return Brake();
            yield return Press(Kb.E);
            yield return Until("off the scooter", () => !r.Active, 4f);
            Check("E gets off, and the scooter stands in the slot", got && sys.CanReturnNow && sys.ReturnPort == port.portId, r.State + ", port '" + sys.ReturnPort + "' slot " + sys.ReturnSlot + ", " + F(Flat(s.transform.position, slot), "0.00") + " m from it");
            Check("... but the rental runs on until it is ended", sys.Model.HasRental);
            if (!sys.CanReturnNow) yield break;

            yield return PhoneUp(ShareApp.AppId);
            var app = App<ShareApp>();
            yield return UntilReal("the ride page", () => app.Page == ShareAppPage.Ride && app.EndRideEnabled, 3f);
            Check("the app shows the ride and lets him end it", got, app.Page.ToString());
            yield return Press(Kb.Enter); yield return Frames(3);
            Check("Enter: the page for the photo", app.Page == ShareAppPage.Return, app.Page.ToString());
            yield return Press(Kb.Enter); yield return Frames(3);
            var rc = app.LastReceipt; int yen = sys.Content.fareYen;
            Check("Enter: photo and receipt, one started block of " + yen + " yen", rc != null && rc.yen == yen && rc.photo && !sys.Model.HasRental && sys.Model.Data.receipts.Count == Mathf.Min(receipts + 1, sys.Content.receiptsKept),
                  rc != null ? rc.yen + " yen, " + F(rc.minutes) + " min, " + F(rc.meters) + " m" : "no receipt");
            yield return Press(Kb.Enter); yield return Frames(3);
            Check("Enter: back at the list of ports", app.Page == ShareAppPage.Ports, app.Page.ToString());
            yield return PhoneDown();
            var rec = sys.Model.Vehicle(s.vehicleId);
            Check("the scooter is docked at port A again", rec != null && rec.port == port.portId && !s.Ridden, rec != null ? rec.port + " slot " + rec.slot : "no record");
        }

        /// <summary>Age, then the rules quiz with its right answers, all by the arrow keys and Enter.</summary>
        IEnumerator SignUp(ShareSystem sys)
        {
            yield return PhoneUp(ShareApp.AppId);
            var app = App<ShareApp>();
            yield return UntilReal("the sign-up page", () => app.Page == ShareAppPage.SignUp, 3f);
            Check("a new rider signs up first", got, app.Page.ToString());
            yield return Press(Kb.Enter); yield return Frames(3);
            for (int guard = 0; guard < 12 && app.Page == ShareAppPage.SignUp && app.SignUpStep == ShareSignUpStep.Quiz; guard++)
            {
                int q = app.QuizIndex;
                var right = app.answerButtons[sys.Content.quiz[q].correct].gameObject;
                for (int i = 0; i < 2 * app.answerButtons.Length && app.WalkFocus() != right; i++)      // the row chosen last keeps the focus
                    yield return Press(i < app.answerButtons.Length ? Kb.DownArrow : Kb.UpArrow);
                Check("the arrow keys reach the right answer of question " + (q + 1), app.WalkFocus() == right);
                yield return Press(Kb.Enter); yield return Frames(3);
            }
            Check("the right answers sign him up", sys.Model.SignedUp && app.Page == ShareAppPage.Ports, app.Page + " / " + app.SignUpStep + ", wrong " + app.WrongCount);
            yield return PhoneDown();
        }
    }
}
