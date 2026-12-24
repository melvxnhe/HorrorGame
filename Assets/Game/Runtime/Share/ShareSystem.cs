// ShareSystem.cs  -  the のりば rental service in a scene (Design/Scooter/BUILD_PROMPT.md 6.4-6.8; DECISIONS SC-1..): owns the ShareModel,
// keeps the fleet scooters and the ports in the world in step with it, rents on "Rent", tracks getting off (a temporary stop away from
// a port, or parked in a free slot ready for the return), returns the rental (from the のりば app), raises PortEntered, and saves into
// SaveData.share through SaveSystem.Capturing / Restored (New Game = the start stock). Built by GameAssembler.Share under
// GameRuntime/Share. ShareApp (phone) and the dev console read and drive it through the public API. No per-frame allocation.
using System;
using UnityEngine;

namespace Game
{
    [DisallowMultipleComponent]
    public sealed class ShareSystem : MonoBehaviour
    {
        [Header("Wiring (filled by GameAssembler.Share)")]
        public TextAsset contentJson;
        public SharePort[] ports = new SharePort[0];
        public ShareScooter[] scooters = new ShareScooter[0];

        public static ShareSystem I { get; private set; }
        public ShareModel Model { get; private set; }
        public ShareContent Content { get; private set; }

        /// <summary>The rented scooter was parked in a free slot (port id, slot) or left one (null, -1).</summary>
        public event Action<string, int> SlotChanged;

        SaveSystem hooked;
        bool resetHooked, inited;
        string nearPort = "";
        string slotPort = ""; int slotIndex = -1;
        bool quiet;                                            // a load or a new game takes the player off: no lines
        int batteryTold;                                       // battery line shown in this rental: 1 low, 2 empty

        /// <summary>The port the rented scooter stands in a free slot of (parked, not ridden), or empty.</summary>
        public string ReturnPort { get { return slotPort; } }
        public int ReturnSlot { get { return slotIndex; } }
        /// <summary>The parked rental stands in a slot that takes it.</summary>
        public bool InFreeSlot { get { return Model != null && !string.IsNullOrEmpty(slotPort) && Model.CanReturn(slotPort, slotIndex); } }
        /// <summary>The rental can end now: parked in a free slot, or stranded with an empty battery (ends where it stands, review R1 #2).</summary>
        public bool CanReturnNow { get { return Model != null && Model.HasRental && !RentalRidden && (InFreeSlot || Model.Stranded); } }
        public bool RentalRidden { get { var s = RentalScooter; return s != null && s.Ridden; } }
        public ShareScooter RentalScooter { get { return Model != null ? Scooter(Model.Data.rentalVehicle) : null; } }

        void Awake() { Init(); I = this; }
        void OnDestroy() { if (I == this) I = null; }
        void OnEnable() { HookReset(); HookSaves(); }
        void OnDisable() { UnhookReset(); UnhookSaves(); }
        void Start() { HookSaves(); Sync(); }

        public void Init() { Init(null); }

        /// <summary>Makes the model (once). content = null reads share.json; the assembler and the tests pass their copy.</summary>
        public void Init(ShareContent content)
        {
            if (inited) return;
            inited = true;
            Content = content ?? ShareContent.Load(contentJson != null ? contentJson.text : null);
            ShareModel.QuizRequired = GameSettings.Current.shareQuiz;
            Model = new ShareModel(Content);
            Model.Changed += OnModelChanged;
            Model.RideStarted += id => batteryTold = 0;
            for (int i = 0; i < scooters.Length; i++) if (scooters[i] != null) { scooters[i].system = this; scooters[i].Init(); scooters[i].Hook(); }
            Sync();
        }

        public void HookReset() { if (resetHooked) return; resetHooked = true; GameState.Reset += OnGameReset; }
        public void UnhookReset() { if (!resetHooked) return; resetHooked = false; GameState.Reset -= OnGameReset; }

        /// <summary>SaveSystem.Capturing / Restored (like the bike). Public for edit-mode tests.</summary>
        public void HookSaves()
        {
            var s = GameRoot.I != null && GameRoot.I.Saves is SaveSystem rs ? rs : SaveSystem.Instance;
            if (s == hooked) return;
            UnhookSaves();
            hooked = s;
            if (hooked == null) return;
            hooked.Capturing += OnCapturing;
            hooked.Restored += OnRestored;
        }

        void UnhookSaves()
        {
            if (hooked == null) return;
            hooked.Capturing -= OnCapturing;
            hooked.Restored -= OnRestored;
            hooked = null;
        }

        static double Now { get { return GameState.Data != null ? GameState.Data.playSeconds : 0.0; } }

        /// <summary>The headlight hours (answer 4): 18:20 to 05:00, like the traffic lamps.</summary>
        public static bool LampHours(float clockMinutes)
        {
            float m = Mathf.Repeat(clockMinutes, 1440f);
            return m >= 18f * 60f + 20f || m < 5f * 60f;
        }

        public ShareScooter Scooter(string id)
        {
            if (string.IsNullOrEmpty(id)) return null;
            for (int i = 0; i < scooters.Length; i++) if (scooters[i] != null && scooters[i].vehicleId == id) return scooters[i];
            return null;
        }

        public SharePort Port(string id)
        {
            for (int i = 0; i < ports.Length; i++) if (ports[i] != null && ports[i].portId == id) return ports[i];
            return null;
        }

        static BikeRider PlayerRider()
        {
            var p = GameRoot.I != null ? GameRoot.I.Player as GamePlayer : null;
            return p != null ? p.GetComponent<BikeRider>() : null;
        }

        // ================================================================== world <-> model

        /// <summary>Puts every scooter where the model says (docked at its slot pose, free-standing at its pose, offline hidden);
        /// the ridden one stays with the rider. Refreshes the port LEDs.</summary>
        public void Sync() { Sync(true); }

        /// <summary>placeRental = false keeps the rented scooter where it stands (model changes during play); loads place it.</summary>
        public void Sync(bool placeRental)
        {
            if (Model == null) return;
            for (int i = 0; i < scooters.Length; i++)
            {
                var s = scooters[i]; if (s == null) continue;
                var v = Model.Vehicle(s.vehicleId);
                if (v == null || v.offline) { if (s.Ridden && s.Rider != null) s.Rider.ForceDismount(null, true); s.SetShown(false); continue; }
                s.SetShown(true);
                if (s.Ridden) continue;
                if (!placeRental && v.id == Model.Data.rentalVehicle) { s.Refresh(false); continue; }
                if (v.slot >= 0)
                {
                    var port = Port(v.port);
                    if (port != null && v.slot < port.SlotCount && port.slots[v.slot] != null) s.Park(port.slots[v.slot].position, port.slots[v.slot].eulerAngles.y);
                }
                else if (v.pos != Vector3.zero) s.Park(v.pos, v.yaw);
                s.Refresh(true);
            }
            for (int i = 0; i < ports.Length; i++) if (ports[i] != null) ports[i].Refresh(Model);
            UpdateSlot();
        }

        /// <summary>Story setters (stock, blocked slots) and returns move scooters: the world follows the model (review R1 #3).
        /// Sync has no allocation (renderers are cached per scooter).</summary>
        void OnModelChanged() { Sync(false); TellBattery(); }

        /// <summary>One line per rental when the ridden scooter's battery gets low, one when it is empty (04-13).</summary>
        void TellBattery()
        {
            var s = RentalScooter;
            if (s == null || !s.Ridden || quiet) return;
            int level = s.Battery <= 0f ? 2 : s.Battery < Content.lowBattery ? 1 : 0;
            if (level <= batteryTold) return;
            batteryTold = level;
            s.Rider.ShowLine(level == 2 ? Content.promptEmpty : Content.promptLowBattery, 3f);
        }

        // Skipped town time reaches the model of this scene, or the stored state where there is no rental service (the station, the train)
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        public static void HookSkips() { GameState.Skipped -= OnSkipped; GameState.Skipped += OnSkipped; }

        static void OnSkipped(float minutes)
        {
            if (I != null && I.Model != null) { I.Model.Skip(minutes); return; }
            var d = GameState.Data.share;
            if (d != null && d.placed) ShareModel.Skip(d, minutes, ShareContent.Current);
        }

        void Update()
        {
            if (Model == null) return;
            ShareModel.QuizRequired = GameSettings.Current.shareQuiz;              // the option may change in the menu
            Model.Tick(Now);
            // PortEntered: the player's position against the ports (a handful, squared distances)
            var p = GameRoot.I != null ? GameRoot.I.Player as GamePlayer : null;
            if (p == null) return;
            Vector3 at = p.transform.position;
            for (int i = 0; i < scooters.Length; i++) if (scooters[i] != null) scooters[i].ShowFor(at);
            string inside = "";
            float r2 = Content.portRadius * Content.portRadius;
            for (int i = 0; i < Content.ports.Count; i++)
            {
                var d = Content.ports[i]; if (d.listOnly) continue;
                float dx = at.x - d.x, dz = at.z - d.z;
                if (dx * dx + dz * dz <= r2) { inside = d.id; break; }
            }
            if (!ReferenceEquals(inside, nearPort) && inside != nearPort)
            {
                nearPort = inside;
                if (inside.Length > 0) Model.NotePortEntered(inside);
            }
        }

        // ================================================================== renting and riding

        /// <summary>Interact on a scooter: ride the own rental, or rent a free one (then get on at once).</summary>
        public void Use(ShareScooter s, Interactor who)
        {
            if (Model == null || s == null) return;
            var rider = who != null && who.player != null ? who.player.GetComponent<BikeRider>() : PlayerRider();
            // getting on must be possible before the meter starts (review R1 #4); it means standing up, where there is room (01-5)
            if (rider != null && rider.player != null) rider.player.SetCrouched(false);
            string why = rider != null ? rider.CanMount(s) : "no rider";
            if (why != null) { s.Flash(MountLine(why)); return; }
            if (s.RentedByPlayer) { rider.Mount(s, false); return; }
            var r = Model.CanRent(s.vehicleId);
            if (r == ShareRentResult.Ok) r = Model.Rent(s.vehicleId, Now, GameState.ClockText());
            s.NoteRent(r);
            if (r != ShareRentResult.Ok) { s.Flash(LineFor(r)); return; }
            s.Refresh(true);
            rider.Mount(s, false);
        }

        public string MountLine(string why) { return why == "busy" ? Content.promptBusy : BikeContent.Current.MountLine(why); }

        public string LineFor(ShareRentResult r)
        {
            switch (r)
            {
                case ShareRentResult.NotSignedUp: return Content.promptSignUp;
                case ShareRentResult.Busy: return Content.promptBusy;
                case ShareRentResult.BatteryLow: return Content.promptEmpty;
                case ShareRentResult.UnlockFailed: return Content.promptUnlockFailed;
                default: return Content.promptInUse;
            }
        }

        /// <summary>The app's rent button (a scooter chosen in the list): rents without getting on. Returns the result.</summary>
        public ShareRentResult RentFromApp(string vehicleId)
        {
            if (Model == null) return ShareRentResult.Unknown;
            var r = Model.CanRent(vehicleId);
            if (r == ShareRentResult.Ok) r = Model.Rent(vehicleId, Now, GameState.ClockText());
            var s = Scooter(vehicleId);
            if (s != null) { s.NoteRent(r); s.Refresh(true); }
            return r;
        }

        /// <summary>ShareScooter.SetRidden: on = got on (temporary stop off), off = got off (temporary stop, or parked in a free slot).</summary>
        public void OnRidden(ShareScooter s, bool on)
        {
            if (Model == null || !s.RentedByPlayer) return;
            if (on) { Model.SetTemporaryStop(false); Model.Data.riding = true; SetSlot("", -1); TellBattery(); return; }
            Model.Data.riding = false;
            Model.ParkRental(s.transform.position, s.Yaw);
            UpdateSlot();
            var rider = quiet ? null : PlayerRider();
            if (rider != null)
            {
                if (!string.IsNullOrEmpty(slotPort)) rider.ShowLine(Content.promptInSlot, 3f);
                else if (Model.Stranded) rider.ShowLine(Content.promptStranded, 5f);                 // an empty battery: the ride may end where it stands (R2G-2)
                else rider.ShowLine(Content.promptMeterRuns, 4f);                                    // off the scooter is not the end of the rental (04-13)
            }
            Model.SetTemporaryStop(true);
        }

        /// <summary>Getting off the rental (BikeRider.Dismount through ShareScooter.SnapParking): a free slot within snapRadius whose yaw
        /// is within slotYawTolerance of the heading takes the scooter exactly (review R1 #1). False = park as usual.</summary>
        public bool SnapToSlot(ShareScooter s, ref Vector3 origin, ref float heading)
        {
            if (Model == null || s == null || !s.RentedByPlayer) return false;
            float best = Content.snapRadius * Content.snapRadius; SharePort bp = null; int bk = -1;
            for (int i = 0; i < ports.Length; i++)
            {
                var p = ports[i]; if (p == null) continue;
                for (int k = 0; k < p.SlotCount; k++)
                {
                    var t = p.slots[k]; if (t == null || !Model.SlotFree(p.portId, k)) continue;
                    if (Mathf.Abs(Mathf.DeltaAngle(t.eulerAngles.y, heading)) > Content.slotYawTolerance) continue;
                    Vector3 d = t.position - origin; d.y = 0f;
                    if (d.sqrMagnitude < best) { best = d.sqrMagnitude; bp = p; bk = k; }
                }
            }
            if (bp == null) return false;
            origin = bp.slots[bk].position; heading = bp.slots[bk].eulerAngles.y;
            return true;
        }

        /// <summary>Which free slot the parked rental stands in (or none).</summary>
        void UpdateSlot()
        {
            var s = RentalScooter;
            if (s == null || s.Ridden) { SetSlot("", -1); return; }
            for (int i = 0; i < ports.Length; i++)
            {
                var p = ports[i]; if (p == null) continue;
                int k = p.SlotAt(s.transform.position, s.Yaw, Content.slotRadius, Content.slotYawTolerance);
                if (k >= 0 && Model.SlotFree(p.portId, k)) { SetSlot(p.portId, k); return; }
            }
            SetSlot("", -1);
        }

        void SetSlot(string port, int slot)
        {
            if (slotPort == port && slotIndex == slot) return;
            slotPort = port; slotIndex = slot;
            var h = SlotChanged; if (h != null) h(port.Length > 0 ? port : null, slot);
        }

        /// <summary>The app's "End ride" after the return photo: docks the rental in its slot, writes the receipt. Null when the
        /// rental can't end now (CanReturnNow).</summary>
        public ShareReceipt Return(bool photo)
        {
            if (!CanReturnNow) return null;
            var s = RentalScooter;
            var rc = InFreeSlot
                ? Model.Return(slotPort, slotIndex, Now, GameState.ClockText(), photo)
                : Model.EndStranded(Now, GameState.ClockText(), photo);
            SetSlot("", -1);
            if (s != null) s.SetPavement(false);
            Sync();
            return rc;
        }

        /// <summary>Temporary stop / resume from the app (only while the rental stands parked).</summary>
        public void SetTemporaryStop(bool on) { if (Model != null && !RentalRidden) Model.SetTemporaryStop(on); }

        // ================================================================== saving

        void OnGameReset()
        {
            if (GameState.Data == null || GameState.Data.share == null || !GameState.Data.share.placed)
            {
                quiet = true;
                DismountIfOnShare();
                if (Model != null) Model.NewGame();
                Sync();
                quiet = false; batteryTold = 0;
            }
        }

        void DismountIfOnShare()
        {
            for (int i = 0; i < scooters.Length; i++)
                if (scooters[i] != null && scooters[i].Ridden && scooters[i].Rider != null) scooters[i].Rider.ForceDismount(null, true);
        }

        void OnCapturing(SaveData d)
        {
            if (d == null || Model == null) return;
            var s = RentalScooter;
            if (s != null)
            {
                bool riding = s.Ridden && s.Rider != null && s.Rider.Riding;
                Model.Data.riding = riding;
                var v = Model.Rental;
                if (v != null) { v.pos = riding ? s.Rider.ParkedOrigin : s.transform.position; v.yaw = riding ? s.Rider.Heading : s.Yaw; }
            }
            d.share = JsonUtility.FromJson<ShareSave>(JsonUtility.ToJson(Model.Data));     // a copy: the save must not change with play
        }

        void OnRestored(SaveData d)
        {
            if (d == null || Model == null) return;
            bool wasOn = false;
            for (int i = 0; i < scooters.Length; i++) if (scooters[i] != null && scooters[i].Ridden) wasOn = true;
            quiet = true;
            DismountIfOnShare();
            Model.Adopt(d.share != null ? JsonUtility.FromJson<ShareSave>(JsonUtility.ToJson(d.share)) : null);
            Sync();
            var p = GameRoot.I != null ? GameRoot.I.Player as GamePlayer : null;
            var s = RentalScooter;
            batteryTold = 0;
            if (Model.Data.riding && s != null && p != null)
            {
                var r = p.GetComponent<BikeRider>();
                if (r != null) { if (r.Active) r.ForceDismount(null, true); s.Park(Model.Rental.pos, Model.Rental.yaw); quiet = false; r.Mount(s, true); }
            }
            else if (wasOn && p != null) { p.Teleport(d.playerPos, d.playerYaw, d.playerPitch); if (d.crouched) p.SetCrouched(true, true); }
            quiet = false;
        }
    }
}
