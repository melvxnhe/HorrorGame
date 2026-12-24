// ShareModel.cs  -  the rental e-scooter service as plain C# (Design/Scooter/BUILD_PROMPT.md 6.4; DECISIONS SC-1..): ports and slots,
// the fleet (docked, free-standing on a temporary stop, offline), battery, sign-up, reservation, the rental and its meter, the fare and
// the receipts. No scene objects: ShareSystem keeps the scooters in the world in step with it, ShareApp shows it, ShareTests drive it
// directly. State lives in a ShareSave (SaveData.share), so saving is a copy. Times are play seconds (GameState.Data.playSeconds).
// Failure states are real app states: not signed up, no free scooter, battery too low, unlock failed, port full.
// Story hooks (all off by default): SetStock, SetBlockedSlots, SetBattery, SetUnlockFails; events RideStarted, RideEnded, PortEntered.
// Skipped town time (bench, train, taxi: GameState.SkipMinutes) counts for the meter, a reservation and the chargers (Skip; FR-33).
// No allocation in the per-frame paths (Tick, Drive, SpeedCap); lists are walked by index.
using System;
using UnityEngine;

namespace Game
{
    public enum ShareRentResult { Ok = 0, NotSignedUp = 1, Busy = 2, NotFree = 3, BatteryLow = 4, UnlockFailed = 5, Unknown = 6, Reserved = 7 }

    public sealed class ShareModel
    {
        public readonly ShareContent content;
        public ShareSave Data { get; private set; }

        /// <summary>A rental started: vehicle id.</summary>
        public event Action<string> RideStarted;
        /// <summary>A rental ended at a port: the receipt.</summary>
        public event Action<ShareReceipt> RideEnded;
        /// <summary>The player came within portRadius of a port (on foot or riding): port id. Raised by ShareSystem through NotePortEntered.</summary>
        public event Action<string> PortEntered;
        /// <summary>Anything an app page or a scooter shows changed (dock, rental, battery step, sign-up).</summary>
        public event Action Changed;

        public ShareModel(ShareContent c, ShareSave data = null)
        {
            content = c ?? ShareContent.Default();
            Data = data ?? new ShareSave();
            if (!Data.placed) NewGame();
        }

        // ================================================================== state

        /// <summary>Start stock: fleet in order into the ports' first slots (port stock), the rest offline; no rental, not signed up.</summary>
        public void NewGame()
        {
            var d = new ShareSave { placed = true };
            int f = 0;
            for (int p = 0; p < content.ports.Count; p++)
            {
                var port = content.ports[p];
                d.ports.Add(new SharePortSave { id = port.id });
                if (port.listOnly) continue;
                for (int s = 0; s < port.stock && s < port.slots && f < content.fleet.Count; s++, f++)
                    d.vehicles.Add(new ShareVehicleSave { id = content.fleet[f].id, port = port.id, slot = s, battery = Mathf.Clamp01(content.fleet[f].battery) });
            }
            for (; f < content.fleet.Count; f++) d.vehicles.Add(new ShareVehicleSave { id = content.fleet[f].id, offline = true, battery = Mathf.Clamp01(content.fleet[f].battery) });
            Data = d; lastTick = -1;
            RaiseChanged();
        }

        /// <summary>Adopts a saved state (a load); null or unplaced = the start stock. Vehicles of the fleet missing in the save come in offline.</summary>
        public void Adopt(ShareSave d)
        {
            if (d == null || !d.placed) { NewGame(); return; }
            Data = d; lastTick = -1;                                              // the saved play time is not charging time (04-9)
            if (Data.vehicles == null) Data.vehicles = new System.Collections.Generic.List<ShareVehicleSave>();
            if (Data.ports == null) Data.ports = new System.Collections.Generic.List<SharePortSave>();
            if (Data.receipts == null) Data.receipts = new System.Collections.Generic.List<ShareReceipt>();
            for (int i = 0; i < content.fleet.Count; i++)
                if (Vehicle(content.fleet[i].id) == null) Data.vehicles.Add(new ShareVehicleSave { id = content.fleet[i].id, offline = true, battery = content.fleet[i].battery });
            for (int i = 0; i < content.ports.Count; i++)
                if (PortState(content.ports[i].id) == null) Data.ports.Add(new SharePortSave { id = content.ports[i].id });
            if (!string.IsNullOrEmpty(Data.rentalVehicle) && Vehicle(Data.rentalVehicle) == null) Data.rentalVehicle = "";
            RaiseChanged();
        }

        public ShareVehicleSave Vehicle(string id)
        {
            if (string.IsNullOrEmpty(id)) return null;
            var vs = Data.vehicles;
            for (int i = 0; i < vs.Count; i++) if (vs[i].id == id) return vs[i];
            return null;
        }

        public SharePortSave PortState(string id)
        {
            var ps = Data.ports;
            for (int i = 0; i < ps.Count; i++) if (ps[i].id == id) return ps[i];
            return null;
        }

        public bool HasRental { get { return !string.IsNullOrEmpty(Data.rentalVehicle); } }
        public ShareVehicleSave Rental { get { return Vehicle(Data.rentalVehicle); } }
        public bool SignedUp { get { return Data.signedUp && (Data.quizPassed || !QuizRequired); } }
        /// <summary>The quiz option (GameSettings.shareQuiz, on by default; SC row): off = signing up needs no quiz.</summary>
        public static bool QuizRequired = true;

        /// <summary>The vehicle docked in port slot, or null.</summary>
        public ShareVehicleSave Docked(string portId, int slot)
        {
            var vs = Data.vehicles;
            for (int i = 0; i < vs.Count; i++) if (!vs[i].offline && vs[i].slot == slot && vs[i].port == portId) return vs[i];
            return null;
        }

        /// <summary>Scooters docked at a port (not the rental); with needBattery only those with battery >= minRentBattery.</summary>
        public int FreeVehicles(string portId, bool needBattery = true)
        {
            int n = 0; var vs = Data.vehicles;
            for (int i = 0; i < vs.Count; i++)
            {
                var v = vs[i];
                if (v.offline || v.port != portId || v.slot < 0 || v.id == Data.rentalVehicle) continue;
                if (needBattery && v.battery < content.minRentBattery) continue;
                n++;
            }
            return n;
        }

        /// <summary>Empty, unblocked slots of a port (where a scooter can be returned).</summary>
        public int FreeSlots(string portId)
        {
            var def = content.Port(portId); if (def == null) return 0;
            int n = 0;
            for (int s = 0; s < def.slots; s++) if (SlotFree(portId, s)) n++;
            return n;
        }

        /// <summary>True when slot s of the port is empty and not blocked (blocked slots are the highest ones).</summary>
        public bool SlotFree(string portId, int s)
        {
            var def = content.Port(portId); if (def == null || s < 0 || s >= def.slots) return false;
            if (def.listOnly) return false;
            var st = PortState(portId);
            int blocked = st != null ? st.blocked : 0;
            if (s >= def.slots - blocked) return false;
            return Docked(portId, s) == null;
        }

        public bool SlotBlocked(string portId, int s)
        {
            var def = content.Port(portId); if (def == null) return false;
            var st = PortState(portId);
            return st != null && s >= def.slots - st.blocked;
        }

        // ================================================================== sign-up, reservation, renting

        public void SignUp(bool quizPassed)
        {
            Data.signedUp = true;
            if (quizPassed) Data.quizPassed = true;
            RaiseChanged();
        }

        /// <summary>Checks one quiz answer set: true when every answer is right (index per question).</summary>
        public bool CheckQuiz(int[] answers)
        {
            if (answers == null || answers.Length != content.quiz.Count) return false;
            for (int i = 0; i < answers.Length; i++) if (answers[i] != content.quiz[i].correct) return false;
            return true;
        }

        public ShareRentResult CanRent(string vehicleId)
        {
            var v = Vehicle(vehicleId);
            if (v == null || v.offline) return ShareRentResult.Unknown;
            if (!SignedUp) return ShareRentResult.NotSignedUp;
            if (HasRental) return Data.rentalVehicle == vehicleId ? ShareRentResult.Ok : ShareRentResult.Busy;
            if (v.slot < 0) return ShareRentResult.NotFree;                                     // free-standing: someone's temporary stop
            if (v.battery < content.minRentBattery) return ShareRentResult.BatteryLow;
            return ShareRentResult.Ok;
        }

        /// <summary>Reserves a docked scooter for reserveMinutes (one at a time). Returns false when it cannot be rented.</summary>
        public bool Reserve(string vehicleId, double now)
        {
            if (CanRent(vehicleId) != ShareRentResult.Ok || HasRental) return false;
            Data.reservedVehicle = vehicleId;
            Data.reservedUntil = now + content.reserveMinutes * 60.0;
            RaiseChanged();
            return true;
        }

        public void CancelReservation() { if (string.IsNullOrEmpty(Data.reservedVehicle)) return; Data.reservedVehicle = ""; Data.reservedUntil = 0; RaiseChanged(); }

        /// <summary>Rents (unlocks) a docked scooter: the meter starts. Unlock failure keeps it docked (the app says why).</summary>
        public ShareRentResult Rent(string vehicleId, double now, string clock)
        {
            var r = CanRent(vehicleId);
            if (r != ShareRentResult.Ok) return r;
            var v = Vehicle(vehicleId);
            if (Data.rentalVehicle == vehicleId) return ShareRentResult.Ok;                 // already ours
            if (v.unlockFails) return ShareRentResult.UnlockFailed;
            Data.rentalVehicle = vehicleId;
            Data.rentalStart = now;
            Data.rentalMeters = 0f;
            Data.temporaryStop = false;
            Data.rentalFromPort = v.port;
            Data.rentalStartClock = clock ?? "";
            v.port = ""; v.slot = -1;
            Data.reservedVehicle = ""; Data.reservedUntil = 0;                              // renting ends any reservation (review R1 #8)
            var h = RideStarted; if (h != null) h(vehicleId);
            RaiseChanged();
            return ShareRentResult.Ok;
        }

        /// <summary>Temporary stop on / off (the meter runs; the scooter stays locked to the renter).</summary>
        public void SetTemporaryStop(bool on)
        {
            if (!HasRental || Data.temporaryStop == on) return;
            Data.temporaryStop = on;
            RaiseChanged();
        }

        /// <summary>Records where the rented scooter stands (getting off away from a port).</summary>
        public void ParkRental(Vector3 pos, float yaw)
        {
            var v = Rental; if (v == null) return;
            v.pos = pos; v.yaw = yaw;
        }

        // ================================================================== riding

        /// <summary>Distance ridden this frame (m): battery drain (drainPerKm). Raises Changed only when a battery bar changes.</summary>
        public void Drive(float meters)
        {
            var v = Rental; if (v == null || meters <= 0f) return;
            int before = Bars(v.battery);
            bool lowBefore = v.battery < content.lowBattery;
            v.battery = Mathf.Max(0f, v.battery - meters * 0.001f * content.drainPerKm);
            Data.rentalMeters += meters;
            if (Bars(v.battery) != before || (v.battery < content.lowBattery) != lowBefore || v.battery <= 0f && before > 0) RaiseChanged();
        }

        /// <summary>Speed cap from the battery (m/s): the profile top above lowBattery, falling linearly toward lowCapSpeed below it;
        /// 0 = no cap. An empty battery drives nothing (CanDrive).</summary>
        public float BatteryCap(float battery, float top)
        {
            if (battery >= content.lowBattery || content.lowBattery <= 0f) return 0f;
            return Mathf.Lerp(content.lowCapSpeed, top, Mathf.Clamp01(battery / content.lowBattery));
        }

        /// <summary>Battery bars on the display (0..4).</summary>
        public static int Bars(float battery) { return battery <= 0f ? 0 : Mathf.Clamp(Mathf.CeilToInt(battery * 4f - 1e-4f), 1, 4); }

        /// <summary>Per frame: reservation expiry, and docked scooters charge (chargePerMinute of play time; SC-11).</summary>
        public void Tick(double now)
        {
            if (!string.IsNullOrEmpty(Data.reservedVehicle) && now >= Data.reservedUntil) CancelReservation();
            double dt = lastTick < 0 || now < lastTick ? 0 : now - lastTick;
            lastTick = now;
            if (dt <= 0 || content.chargePerMinute <= 0f) return;
            float add = (float)(dt / 60.0) * content.chargePerMinute;
            bool changed = false; var vs = Data.vehicles;
            for (int i = 0; i < vs.Count; i++)
            {
                var v = vs[i];
                if (v.offline || v.slot < 0 || v.battery >= 1f) continue;
                int before = Bars(v.battery);
                v.battery = Mathf.Min(1f, v.battery + add);
                if (Bars(v.battery) != before) changed = true;
            }
            if (changed) RaiseChanged();
        }
        double lastTick = -1;

        /// <summary>Town time was skipped: the meter and the reservation move on by it and docked scooters charge, so a receipt's minutes fit
        /// its clock times (04-15, FR-33).</summary>
        public void Skip(float minutes) { Skip(Data, minutes, content); RaiseChanged(); }

        /// <summary>The same on a stored state, for scenes without the rental service (the station, the train).</summary>
        public static void Skip(ShareSave d, float minutes, ShareContent c)
        {
            if (d == null || !(minutes > 0f)) return;
            if (!string.IsNullOrEmpty(d.rentalVehicle)) d.rentalStart -= minutes * 60.0;
            if (!string.IsNullOrEmpty(d.reservedVehicle)) d.reservedUntil -= minutes * 60.0;
            for (int i = 0; d.vehicles != null && i < d.vehicles.Count; i++)
            {
                var v = d.vehicles[i];
                if (!v.offline && v.slot >= 0) v.battery = Mathf.Min(1f, v.battery + minutes * c.chargePerMinute);
            }
        }

        /// <summary>The rental's battery is empty: it cannot be ridden to a port (review R1 #2).</summary>
        public bool Stranded { get { var v = Rental; return v != null && v.battery <= 0f; } }

        /// <summary>A receipt's toPort when the operator collects the scooter from the street.</summary>
        public const string Pickup = "pickup";

        /// <summary>Ends a stranded rental where it stands: the operator collects the scooter (offline), receipt to Pickup.</summary>
        public ShareReceipt EndStranded(double now, string clock, bool photo)
        {
            if (!Stranded) return null;
            var v = Rental;
            float min = Minutes(now);
            var rc = new ShareReceipt
            {
                number = ++Data.receiptCounter, vehicle = v.id, fromPort = Data.rentalFromPort, toPort = Pickup,
                startClock = Data.rentalStartClock, endClock = clock ?? "", minutes = min, meters = Data.rentalMeters, yen = Fare(min), photo = photo
            };
            v.port = ""; v.slot = -1; v.offline = true;
            Data.rentalVehicle = ""; Data.temporaryStop = false; Data.rentalMeters = 0f; Data.riding = false;
            Data.receipts.Insert(0, rc);
            while (Data.receipts.Count > Mathf.Max(1, content.receiptsKept)) Data.receipts.RemoveAt(Data.receipts.Count - 1);
            var h = RideEnded; if (h != null) h(rc);
            RaiseChanged();
            return rc;
        }

        /// <summary>Minutes on the meter now.</summary>
        public float Minutes(double now) { return HasRental ? (float)Math.Max(0.0, (now - Data.rentalStart) / 60.0) : 0f; }

        /// <summary>Fare for a ride of `minutes`: fareYen per started block, capped at capYen per capHours (every started 12 h).</summary>
        public int Fare(float minutes)
        {
            int block = Mathf.Max(1, content.fareBlockMinutes);
            int blocks = Mathf.Max(1, Mathf.CeilToInt(minutes / block - 1e-4f));
            int perCap = Mathf.Max(1, content.capHours * 60 / block);
            int full = blocks / perCap, rest = blocks % perCap;
            int yen = full * content.capYen + Mathf.Min(rest * content.fareYen, content.capYen);
            return yen;
        }

        // ================================================================== returning

        /// <summary>True when the rented scooter can be returned into this slot now.</summary>
        public bool CanReturn(string portId, int slot) { return HasRental && SlotFree(portId, slot); }

        /// <summary>Ends the rental in a free slot: docks the scooter, writes the receipt (last receiptsKept kept), raises RideEnded.</summary>
        public ShareReceipt Return(string portId, int slot, double now, string clock, bool photo)
        {
            if (!CanReturn(portId, slot)) return null;
            var v = Rental;
            float min = Minutes(now);
            var rc = new ShareReceipt
            {
                number = ++Data.receiptCounter, vehicle = v.id, fromPort = Data.rentalFromPort, toPort = portId,
                startClock = Data.rentalStartClock, endClock = clock ?? "", minutes = min, meters = Data.rentalMeters, yen = Fare(min), photo = photo
            };
            v.port = portId; v.slot = slot;
            Data.rentalVehicle = ""; Data.temporaryStop = false; Data.rentalMeters = 0f; Data.riding = false;
            Data.receipts.Insert(0, rc);
            while (Data.receipts.Count > Mathf.Max(1, content.receiptsKept)) Data.receipts.RemoveAt(Data.receipts.Count - 1);
            var h = RideEnded; if (h != null) h(rc);
            RaiseChanged();
            return rc;
        }

        // ================================================================== story setters (off by default)

        /// <summary>Puts exactly n scooters into a port (offline fleet comes in, extra docked ones go offline). Not the rental.</summary>
        public void SetStock(string portId, int n)
        {
            var def = content.Port(portId); if (def == null || def.listOnly) return;
            n = Mathf.Clamp(n, 0, def.slots);
            var vs = Data.vehicles;
            int have = 0;
            for (int i = 0; i < vs.Count; i++) if (!vs[i].offline && vs[i].port == portId && vs[i].slot >= 0) have++;
            for (int i = vs.Count - 1; i >= 0 && have > n; i--)
                if (!vs[i].offline && vs[i].port == portId && vs[i].slot >= 0 && vs[i].id != Data.reservedVehicle) { vs[i].offline = true; vs[i].port = ""; vs[i].slot = -1; have--; }
            for (int i = 0; i < vs.Count && have < n; i++)
            {
                if (!vs[i].offline) continue;
                int s = FirstFreeSlot(portId); if (s < 0) break;
                vs[i].offline = false; vs[i].port = portId; vs[i].slot = s; have++;
            }
            RaiseChanged();
        }

        /// <summary>Blocks the top n slots of a port (scooters of other riders that cannot be rented: a full port).</summary>
        public void SetBlockedSlots(string portId, int n)
        {
            var st = PortState(portId); var def = content.Port(portId);
            if (st == null || def == null) return;
            st.blocked = Mathf.Clamp(n, 0, def.slots);
            var vs = Data.vehicles;                                                       // docked scooters in blocked slots move down or offline
            for (int i = 0; i < vs.Count; i++)
            {
                if (vs[i].offline || vs[i].port != portId || vs[i].slot < def.slots - st.blocked) continue;
                vs[i].slot = -1; vs[i].port = "";
                int s = FirstFreeSlot(portId);
                if (s >= 0) { vs[i].port = portId; vs[i].slot = s; } else vs[i].offline = true;
            }
            RaiseChanged();
        }

        public void SetBattery(string vehicleId, float battery) { var v = Vehicle(vehicleId); if (v == null) return; v.battery = Mathf.Clamp01(battery); RaiseChanged(); }
        public void SetUnlockFails(string vehicleId, bool fails) { var v = Vehicle(vehicleId); if (v == null) return; v.unlockFails = fails; }

        public int FirstFreeSlot(string portId)
        {
            var def = content.Port(portId); if (def == null) return -1;
            for (int s = 0; s < def.slots; s++) if (SlotFree(portId, s)) return s;
            return -1;
        }

        /// <summary>ShareSystem: the player came near a port.</summary>
        public void NotePortEntered(string portId) { var h = PortEntered; if (h != null) h(portId); }

        void RaiseChanged() { var h = Changed; if (h != null) h(); }
    }
}
