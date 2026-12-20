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

        /// <summary>The port the rented scooter stands in a free slot of (parked, not ridden), or empty.</summary>
        public string ReturnPort { get { return slotPort; } }
        public int ReturnSlot { get { return slotIndex; } }
        public bool CanReturnNow { get { return Model != null && Model.HasRental && !string.IsNullOrEmpty(slotPort) && Model.CanReturn(slotPort, slotIndex) && !RentalRidden; } }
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
        public void Sync()
        {
            if (Model == null) return;
            for (int i = 0; i < scooters.Length; i++)
            {
                var s = scooters[i]; if (s == null) continue;
                var v = Model.Vehicle(s.vehicleId);
                if (v == null || v.offline) { if (s.Ridden && s.Rider != null) s.Rider.ForceDismount(null, true); s.SetShown(false); continue; }
                s.SetShown(true);
                if (s.Ridden) continue;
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

        void OnModelChanged()
        {
            for (int i = 0; i < ports.Length; i++) if (ports[i] != null) ports[i].Refresh(Model);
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
            if (s.RentedByPlayer) { Mount(s, rider); return; }
            var r = Model.CanRent(s.vehicleId);
            if (r == ShareRentResult.Ok) r = Model.Rent(s.vehicleId, Now, GameState.ClockText());
            s.NoteRent(r);
            if (r != ShareRentResult.Ok)
            {
                if (rider != null) rider.ShowLine(LineFor(r), 2f);
                return;
            }
            s.Refresh(true);
            Mount(s, rider);
        }

        void Mount(ShareScooter s, BikeRider rider)
        {
            if (rider == null) return;
            string why = rider.CanMount(s);
            if (why != null) { if (why == "phone" || why == "no room" || why == "zone") rider.ShowLine(why == "zone" ? Content.promptStopped : BikeContent.Current.promptNoRoom, 2f); return; }
            rider.Mount(s, false);
        }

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
            if (on) { Model.SetTemporaryStop(false); Model.Data.riding = true; SetSlot("", -1); return; }
            Model.Data.riding = false;
            Model.ParkRental(s.transform.position, s.Yaw);
            UpdateSlot();
            if (!string.IsNullOrEmpty(slotPort))
            {
                var port = Port(slotPort);
                if (port != null && port.slots[slotIndex] != null) s.Park(port.slots[slotIndex].position, port.slots[slotIndex].eulerAngles.y);   // snap into the slot
                Model.ParkRental(s.transform.position, s.Yaw);
                var rider = PlayerRider(); if (rider != null) rider.ShowLine(Content.promptInSlot, 3f);
            }
            Model.SetTemporaryStop(true);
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
        /// rental does not stand in a free slot.</summary>
        public ShareReceipt Return(bool photo)
        {
            if (!CanReturnNow) return null;
            var s = RentalScooter;
            var rc = Model.Return(slotPort, slotIndex, Now, GameState.ClockText(), photo);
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
                DismountIfOnShare();
                if (Model != null) Model.NewGame();
                Sync();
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
            DismountIfOnShare();
            Model.Adopt(d.share != null ? JsonUtility.FromJson<ShareSave>(JsonUtility.ToJson(d.share)) : null);
            Sync();
            var p = GameRoot.I != null ? GameRoot.I.Player as GamePlayer : null;
            var s = RentalScooter;
            if (Model.Data.riding && s != null && p != null)
            {
                var r = p.GetComponent<BikeRider>();
                if (r != null) { if (r.Active) r.ForceDismount(null, true); s.Park(Model.Rental.pos, Model.Rental.yaw); r.Mount(s, true); }
            }
            else if (wasOn && p != null) { p.Teleport(d.playerPos, d.playerYaw, d.playerPitch); if (d.crouched) p.SetCrouched(true, true); }
        }
    }
}
