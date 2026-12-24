// FirstHints.cs  -  the first minutes (13-6, DECISIONS FR-73): short key hints on the HUD's prompt line for a new player, no tutorial screen
// and no story text. Each one shows once per save (flags hint_* in the save) and only while nothing else is on the prompt line, in free
// play on foot, with the existing option "Interaction prompts" on. The keys are the player's own (rebinding, keyboard or pad).
//   walk       from the start until 3 m are walked (and at least 4 s)
//   phone      from the first new message until the phone was up once
//   phone use  the first time the phone is in the hand, until it was used once
//   map        after that, phone in hand: where to go is on the map
//   pockets    after the first thing taken, until the pockets were open
//   save       the first time in the building of a save point: its name
//   ride       6 s of the first ride on the bike and on a rental scooter: their keys (R2P-5), in place of "Get off", under every other line
// One per scene, added by GameRoot at run time. No allocation while a hint shows; the texts are built when the device or a key changes.
using UnityEngine;

namespace Game
{
    [DisallowMultipleComponent]
    public sealed class FirstHints : MonoBehaviour
    {
        public enum Hint { Walk = 0, PhoneUse, Map, Pockets, Phone, Save, RideBike, RideScooter }
        public static readonly string[] Flags = { "hint_walk", "hint_phone_use", "hint_map", "hint_pockets", "hint_phone", "hint_save", "hint_ride_bike", "hint_ride_scooter" };
        const int Count = 8;
        const float WalkMetres = 3f, WalkSeconds = 4f, KnownMetres = 20f, ShortSeconds = 12f, KnownAfterSeconds = 60f, SaveRange = 18f, RideSeconds = 6f;

        /// <summary>Captures and scripted runs: no hints (also off while SaveSystem.SuppressWrites is set: perf walk, rail smoke).</summary>
        public static bool Suppressed;

        readonly bool[] done = new bool[Count];
        readonly string[] texts = new string[Count];
        readonly float[] shown = new float[Count];
        int showing = -1, baseline = -1;
        float walked, countT;
        bool message;
        SavePoint save;

        /// <summary>The hint on the prompt line now, -1 for none (tests).</summary>
        public int Showing { get { return showing; } }

        /// <summary>The riding keys want the prompt line now: BikeRider leaves "Get off" out.</summary>
        public static bool RideLine { get; private set; }

        void OnEnable()
        {
            GameState.Reset += OnReset; GameState.FlagChanged += OnFlag; GameSettings.Changed += ClearTexts; GameInput.DeviceChanged += ClearTexts;
            OnReset();
        }
        void OnDisable()
        {
            GameState.Reset -= OnReset; GameState.FlagChanged -= OnFlag; GameSettings.Changed -= ClearTexts; GameInput.DeviceChanged -= ClearTexts;
            if (GameHud.I != null && showing >= 0 && ReferenceEquals(GameHud.I.Hint, texts[showing])) GameHud.I.Hint = null;
            showing = -1; RideLine = false;
        }
        void Start() { save = FindFirstObjectByType<SavePoint>(); ClearTexts(); }

        void OnReset()
        {
            for (int i = 0; i < Count; i++) { done[i] = GameState.Flag(Flags[i]) != 0; shown[i] = 0f; }
            if (GameState.Data.playSeconds > KnownAfterSeconds) done[(int)Hint.Walk] = true;      // a save from before the hints: the player walks already
            walked = 0f; countT = 0f; baseline = -1; message = false; showing = -1;
        }
        void OnFlag(string key, int value) { for (int i = 0; i < Count; i++) if (Flags[i] == key) done[i] = value != 0; }
        void ClearTexts() { for (int i = 0; i < Count; i++) texts[i] = null; }

        void Finish(Hint h) { if (!done[(int)h]) GameState.SetFlag(Flags[(int)h]); }

        void Update()
        {
            var r = GameRoot.I; var hud = GameHud.I;
            if (r == null || hud == null) return;
            Tick(r, hud, Time.deltaTime);
        }

        /// <summary>One frame (Update calls it; tests call it with a fixed dt).</summary>
        public void Tick(GameRoot r, GameHud hud, float dt)
        {
            if (r.Mode != GameMode.Playing || Suppressed || SaveSystem.SuppressWrites) { Show(hud, -1); return; }
            // what the player has learned, with or without the hint
            var player = r.Player as GamePlayer;
            if (!done[(int)Hint.Walk])
            {
                if (player != null && !r.Riding && !r.InCar) walked += player.HorizontalSpeed * dt;
                if (walked >= WalkMetres && (shown[(int)Hint.Walk] >= WalkSeconds || walked >= KnownMetres)) Finish(Hint.Walk);
            }
            if (r.PhoneMode != PhoneState.Down) Finish(Hint.Phone);
            if (r.PhoneMode == PhoneState.Use) Finish(Hint.PhoneUse);
            if (r.PocketsOpen) Finish(Hint.Pockets);
            if (!done[(int)Hint.Phone]) WatchMessages(dt);

            int want = GameSettings.Current.interactionPrompts && !r.InCar && !r.Inspecting && !r.PocketsOpen && !r.UiModal ? r.Riding ? PickRide(r, player) : Pick(r, player) : -1;
            Show(hud, want);
            if (want < 0 || !hud.HintVisible) return;
            shown[want] += dt;
            if (shown[want] >= (RideLine ? RideSeconds : ShortSeconds) && want != (int)Hint.Walk && want != (int)Hint.Phone) Finish((Hint)want);      // walking and the phone are needed: they wait
        }

        int Pick(GameRoot r, GamePlayer player)
        {
            if (r.PhoneMode == PhoneState.InHand)
            {
                if (!done[(int)Hint.PhoneUse]) return (int)Hint.PhoneUse;
                return done[(int)Hint.Map] ? -1 : (int)Hint.Map;
            }
            if (r.PhoneMode != PhoneState.Down) return -1;
            if (!done[(int)Hint.Walk]) return (int)Hint.Walk;
            if (!done[(int)Hint.Pockets] && GameState.FoundCount > 0) return (int)Hint.Pockets;
            if (!done[(int)Hint.Save] && save != null && save.CanInteract && player != null)
            {
                Vector3 p = player.transform.position;
                if ((p - save.transform.position).sqrMagnitude < SaveRange * SaveRange && Iwatsuki.IwIndoorZone.Inside(p)) return (int)Hint.Save;
            }
            if (!done[(int)Hint.Phone] && message && r.PhoneAllowed) return (int)Hint.Phone;
            return -1;
        }

        static readonly int[] RideHints = { (int)Hint.RideBike, (int)Hint.RideScooter };
        int PickRide(GameRoot r, GamePlayer player)
        {
            var rider = player != null ? player.rider : null;
            if (rider == null || !rider.Riding || rider.Bike == null || r.PhoneMode != PhoneState.Down) return -1;
            int h = RideHints[rider.Bike.Profile.Throttle ? 1 : 0];
            return done[h] ? -1 : h;
        }

        /// <summary>A message came since the game started or was loaded (or the game runs for a minute with one waiting). Twice a second.</summary>
        void WatchMessages(float dt)
        {
            if (message) return;
            countT -= dt;
            if (countT > 0f) return;
            countT = 0.5f;
            int n = 0; var t = GameState.Data.phone.threads;
            for (int i = 0; i < t.Count; i++) n += t[i].delivered.Count;
            if (baseline < 0) baseline = n;
            message = n > baseline || (n > 0 && GameState.Data.playSeconds > KnownAfterSeconds);
        }

        void Show(GameHud hud, int want)
        {
            showing = want; RideLine = want == (int)Hint.RideBike || want == (int)Hint.RideScooter;
            string s = null;
            if (want >= 0) { if (texts[want] == null) texts[want] = Text((Hint)want); s = texts[want]; }
            if (!ReferenceEquals(hud.Hint, s)) hud.Hint = s;
        }

        static string RideKey(UnityEngine.InputSystem.InputAction a, string what) { return GameInput.KeyLabel(a) + "  " + what + "    "; }

        string Text(Hint h)
        {
            GameInput.Ensure();
            switch (h)
            {
                case Hint.Walk: return GameInput.KeyLabel(GameInput.Move) + "  Walk     " + GameInput.KeyLabel(GameInput.Sprint) + "  Faster";
                case Hint.PhoneUse: return "Hold " + GameInput.KeyLabel(GameInput.PhoneFocus) + "  Use the phone";
                case Hint.Map: return GameInput.PadActive ? GameInput.KeyLabel(GameInput.AppPrev) + " / " + GameInput.KeyLabel(GameInput.AppNext) + "  Map and other apps" : GameInput.KeyLabel(GameInput.App3) + "  Map";
                case Hint.Pockets: return GameInput.KeyLabel(GameInput.Pockets) + "  Pockets";
                case Hint.Phone: return GameInput.KeyLabel(GameInput.Phone) + "  Phone";
                case Hint.RideBike: return RideKey(GameInput.RidePedal, "Pedal") + RideKey(GameInput.RideBrake, "Brake") + RideKey(GameInput.RidePedalHard, "Faster") + RideKey(GameInput.RideBell, "Bell").TrimEnd();
                case Hint.RideScooter: return RideKey(GameInput.RidePedal, "Go") + RideKey(GameInput.RideBrake, "Brake") + RideKey(GameInput.RideMode, "Pavement mode") + RideKey(GameInput.RideBell, "Bell").TrimEnd();
                default: return "Rest and save:  " + save.placeName;
            }
        }
    }
}
