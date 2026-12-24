// GameRoot.cs  -  the one game root of a world scene (Phase C, Design/PhaseC/PLAN.md C0). Built by Game.EditorTools.GameAssembler under
// the scene object "GameRuntime"; never hand-placed. Owns the game mode (Boot, Menu, Playing, Paused, Loading, Scripted) and the
// overlay flags (phone, inspect, pockets) that decide who may read input. Systems register themselves here (service locator) so
// they find each other without scene searches:  GameRoot.I.Player, .Phone, .Saves, .Menus, ...
// Input ownership in one place (PLAN 1 #5): GameRoot.I.LookAllowed / MoveAllowed / InteractAllowed are the only gates systems read.
using System;
using UnityEngine;

namespace Game
{
    public enum GameMode { Boot, Menu, Playing, Paused, Loading, Scripted }
    /// <summary>Down: in the pocket. InHand (Town life M1, DECISIONS TL-8): lower right, readable while walking at full speed, look and
    /// move free, no cursor. Use ("Focus"): close up, cursor free, the player stands (hold right mouse while in hand, or Tab with the
    /// setting phoneTabAlwaysUse). The old Peek state is gone; it was never saved.</summary>
    public enum PhoneState { Down, InHand, Use }

    [DefaultExecutionOrder(-1000)]
    [DisallowMultipleComponent]
    public sealed class GameRoot : MonoBehaviour
    {
        public static GameRoot I { get; private set; }

        [Header("Wiring (filled by GameAssembler)")]
        [Tooltip("The scene's rig switcher (walking rig + menu rig).")] public FtfRigSwitcher switcher;
        [Tooltip("The walking rig of the player.")] public FtfViewpointRig walkingRig;
        [Tooltip("The main-menu rig (FOV 47.3, Menu preset); only in the scene that hosts the menu.")] public FtfViewpointRig menuRig;
        [Tooltip("True in the scene that shows the main menu at boot (the evening scene, PLAN 1 #3).")] public bool hostsMainMenu;
        [Tooltip("Scene key written into saves: evening | night | day.")] public string sceneKey = "evening";

        [Header("State (read only)")]
        [SerializeField] GameMode mode = GameMode.Boot;
        [SerializeField] PhoneState phone = PhoneState.Down;
        [SerializeField] bool inspecting, pocketsOpen, uiModal;

        // ---- services (each system registers itself in Awake / OnEnable)
        public MonoBehaviour Player;        // Game.GamePlayer
        public MonoBehaviour Interactor;    // Game.Interactor
        public MonoBehaviour Phone;         // Game.PhoneController
        public MonoBehaviour Saves;         // Game.SaveSystem
        public MonoBehaviour Menus;         // Game.MenuController
        public T Get<T>() where T : class
        {
            foreach (var s in new MonoBehaviour[] { Player, Interactor, Phone, Saves, Menus }) { var t = s as T; if (t != null) return t; }
            return FindFirstObjectByType(typeof(T)) as T;
        }

        public GameMode Mode { get { return mode; } }
        public PhoneState PhoneMode { get { return phone; } }
        public bool Inspecting { get { return inspecting; } }
        public bool PocketsOpen { get { return pocketsOpen; } }
        /// <summary>A modal UI (confirm box, save-slot picker, readable transcript) owns the mouse.</summary>
        public bool UiModal { get { return uiModal; } }

        public event Action<GameMode, GameMode> ModeChanged;      // (previous, next)
        public event Action<PhoneState> PhoneChanged;

        // ---- input gates (the only place that decides who may read player input)
        public bool Live { get { return mode == GameMode.Playing; } }
        public bool LookAllowed { get { return Live && phone != PhoneState.Use && !inspecting && !pocketsOpen && !uiModal && !DevConsoleOpen; } }
        public bool MoveAllowed { get { return Live && phone != PhoneState.Use && !inspecting && !pocketsOpen && !uiModal && !DevConsoleOpen; } }
        public bool InteractAllowed { get { return Live && phone == PhoneState.Down && !inspecting && !pocketsOpen && !uiModal && !DevConsoleOpen && !Riding; } }
        /// <summary>The phone is in the hand and nothing else is open: things and rides show their prompt, and a use puts the phone away
        /// first (Interactor.UsePressed, FR-240). Not while the phone is in use: every key belongs to it then.</summary>
        public bool InteractFromPhone { get { return Live && phone == PhoneState.InHand && !inspecting && !pocketsOpen && !uiModal && !DevConsoleOpen && !Riding; } }
        public bool PhoneAllowed { get { return Live && !inspecting && !pocketsOpen && !uiModal && !PhoneLocked && !DevConsoleOpen && !RidePocketsPhone && !(InCar && !CarPhoneAllowed) && !CarTransition; } }
        /// <summary>The player is on the bike (Design/Bike, BikeRider): the Interactor and the pockets are off (E gets off the bike).</summary>
        public bool Riding { get; set; }
        /// <summary>The bike is moving or the player is getting on / off (BK-5): the phone stays in the pocket. Tab brakes to a stop first.</summary>
        public bool RidePocketsPhone { get; set; }
        /// <summary>The player sits in a car (Design/CarRides, CarPassenger): no saves, the Interactor sees only the cabin, the phone follows
        /// the seat (CarPhoneAllowed).</summary>
        public bool InCar { get; set; }
        /// <summary>The seat lets the player use the phone (IwSeatAnchor.phoneAllowed; passengers: yes).</summary>
        public bool CarPhoneAllowed { get; set; }
        /// <summary>Getting in or out of a car (the fade): the phone stays down.</summary>
        public bool CarTransition { get; set; }
        /// <summary>Set by the story while a beat must not be interrupted by the phone (RP R2). Reset by a load and by New Game.</summary>
        public bool PhoneLocked { get; set; }
        /// <summary>The world's dev console is open (development builds / GAME_DEV only, review C1-A #2): it is a UI modal for the game,
        /// so no gameplay key reaches the player, the interactor, the phone, the pockets or the pause menu while the player types. Stays
        /// true for the rest of the frame in which the console closed, so its closing Esc reaches nothing else.</summary>
        public static bool DevConsoleOpen { get { return Iwatsuki.IwDevConsole.IsOpen || consoleWasOpen; } }
        /// <summary>The world stands still on a card (death card, review C1-A #13): the clock and the message timers do not tick.
        /// Cleared by every mode change.</summary>
        public bool Frozen { get; set; }
        /// <summary>The picture is black for a trip without a get-in / get-out fade: the wait on a bench, the card after a train ride. Set after
        /// the change to Scripted; cleared by every mode change.</summary>
        public bool Blackout { get; set; }
        /// <summary>The picture is, or is going, black for a trip: a scene change, the fade of a taxi, bus or car, the bench, the card. The
        /// phone's messages wait for the picture (J-C1): the scene that fades out still runs while the next one loads from the save made
        /// before, so what it delivered would come a second time.</summary>
        public bool TripBlack { get { return Blackout || CarTransition || GameSession.IsLoading; } }
        /// <summary>Cursor visible and free (menus, phone in use, inspect, modal UI, the dev console).</summary>
        public bool WantsCursor { get { return mode == GameMode.Menu || mode == GameMode.Paused || phone == PhoneState.Use || inspecting || pocketsOpen || uiModal || DevConsoleOpen; } }

        void Awake()
        {
            if (I != null && I != this) { Debug.LogWarning("GameRoot: a second root in " + gameObject.scene.name + " is disabled"); enabled = false; return; }
            I = this;
            Iwatsuki.IwSceneKeys.Suppressed = true;                 // debug key N and the console's `time` are off in the game (PLAN 1 #4, review C1-A #2)
            InstallTownClock();
            GameState.Reset += TownClockJumped;
            Iwatsuki.IwTownClock.Hold(HoldsTownClock(mode));         // Boot: the save / New Game is not applied yet (review S1)
            Iwatsuki.IwBeatDirector.BeatFired += beatFlag;           // Living Iwatsuki M2: a place beat's flag becomes a story flag
            Iwatsuki.IwBeatDirector.Suppressed = BeatsQuiet(mode);
            Iwatsuki.IwTrafficSystem.Suppressed = BeatsQuiet(mode);
            if (Application.isPlaying)                                // helpers without wiring: no scene has to be built again for them
            {
                UnityEngine.InputSystem.InputSystem.onDeviceChange += DeviceChanged;
                if (GetComponent<InteractionAudio>() == null) gameObject.AddComponent<InteractionAudio>();
                if (GetComponent<FirstHints>() == null) gameObject.AddComponent<FirstHints>();
            }
        }

        // place beats (Living Iwatsuki M2): quiet outside free play (boot, loading, scripted scenes, the death card)
        static readonly Action<string, string> beatFlag = (id, flag) => { if (!string.IsNullOrEmpty(flag)) GameState.SetFlag(flag, 1); };
        static bool BeatsQuiet(GameMode m) { return m != GameMode.Playing && m != GameMode.Paused; }

        void OnDestroy()
        {
            if (I != this) return;                                   // a disabled second root owns nothing
            I = null;
            UnityEngine.InputSystem.InputSystem.onDeviceChange -= DeviceChanged;
            GameState.Reset -= TownClockJumped;
            Iwatsuki.IwTownClock.Uninstall(townClock); if (Iwatsuki.IwCalendar.DayIndexSource == townDay) Iwatsuki.IwCalendar.DayIndexSource = null;              // back to the world's default clock (only our own delegate); clears the hold
            Iwatsuki.IwBeatDirector.BeatFired -= beatFlag; Iwatsuki.IwBeatDirector.Suppressed = false; Iwatsuki.IwTrafficSystem.Suppressed = false;
        }

        // ---- town clock (phase T, Design/TownAudio/PLAN.md "Clock"): the world's IwTownClock reads the game clock, so the bell, the
        // evening chime and the cicadas follow GameState.Data.clockMinutes (New Game, loads, GameClock ticks). Installed here, in the
        // root's Awake (execution order -1000), because the game state exists from boot and this runs before every world component
        // (IwTownSoundscape reads the clock from its first Update); GameState.Data is read on every call, so NewGame / Adopt (which
        // replace Data) need no re-install. Iwatsuki never references Game: the game pushes the delegates in.
        static readonly Func<float> townClock = () => GameState.Data.clockMinutes;
        static readonly Action<float> townClockSetter = m => GameState.Data.clockMinutes = m;     // dev console `clock HH:MM`
        static void InstallTownClock() { Iwatsuki.IwTownClock.Source = townClock; Iwatsuki.IwTownClock.Setter = townClockSetter; Iwatsuki.IwCalendar.DayIndexSource = townDay; }
        // transit (Design/Transit/BUILD_PROMPT.md answer 1): the bus timetable's day type follows the saved day counter
        static readonly Func<int> townDay = () => GameState.Data.dayIndex;
        // NewGame / Adopt replace GameState.Data: the town layer re-reads its schedule at the new time (a jump, review S1 / S4)
        static void TownClockJumped() { Iwatsuki.IwTownClock.MarkJump(); }
        // the clock is held while the game boots or loads (a menu load applies the save ~0.35 s after the new scene starts, review S1)
        static bool HoldsTownClock(GameMode m) { return m == GameMode.Boot || m == GameMode.Loading; }

        /// <summary>Frame in which the game last entered Playing from another mode (resume from the pause menu, end of a load, a
        /// scripted beat or the save ritual). Review C2-A #2: the press that resumed (pad A on "Resume", Enter, Esc) must not also reach
        /// the interactor, the phone's selection or a view in that frame. Play mode only (edit-mode tests run in one frame).</summary>
        public static int ResumedFrame = -1;
        /// <summary>True in the frame the game resumed (ResumedFrame) or the pause menu was closed (MenuController.PauseConsumedFrame):
        /// gameplay input (Interact, Back, Submit on the phone) is ignored in that frame.</summary>
        public static bool InputConsumedThisFrame { get { int f = Time.frameCount; return f == ResumedFrame || f == MenuController.PauseConsumedFrame || f == UiConsumedFrame; } }
        /// <summary>Frame in which a small game list (the taxi's destination menu) took the press that chose a row or closed it: that
        /// press is not also a gameplay press ("Stop here", a hotspot) in the same frame, whatever the script order (transit review R1 #1).</summary>
        public static int UiConsumedFrame = -1;

        public void SetMode(GameMode next)
        {
            if (next == mode) return;
            var prev = mode; mode = next; Frozen = false; Blackout = false;
            if (I == this) { Iwatsuki.IwTownClock.Hold(HoldsTownClock(next)); Iwatsuki.IwBeatDirector.Suppressed = BeatsQuiet(next); Iwatsuki.IwTrafficSystem.Suppressed = BeatsQuiet(next); }
            if (next == GameMode.Playing && Application.isPlaying) ResumedFrame = Time.frameCount;
            if (next != GameMode.Playing && next != GameMode.Paused) { phone = PhoneState.Down; inspecting = false; pocketsOpen = false; }
            ApplyCursor();
            var h = ModeChanged; if (h != null) h(prev, next);
        }

        public void SetPhone(PhoneState s)
        {
            if (s == phone) return;
            phone = s; ApplyCursor();
            var h = PhoneChanged; if (h != null) h(s);
        }

        public void SetInspecting(bool v) { inspecting = v; ApplyCursor(); }
        public void SetPocketsOpen(bool v) { pocketsOpen = v; ApplyCursor(); }
        public void SetUiModal(bool v) { uiModal = v; ApplyCursor(); }

        public void ApplyCursor()
        {
            bool free = WantsCursor;
            Cursor.lockState = free ? CursorLockMode.None : CursorLockMode.Locked;
            Cursor.visible = free;
        }

        static bool consoleWasOpen;

        void LateUpdate()
        {
            // the dev console locks / frees the cursor itself when it closes / opens (it runs in Update, before this): the game's
            // rule wins in the same frame (paused, phone in use ... keep a free cursor; review C1-A #2)
            bool c = Iwatsuki.IwDevConsole.IsOpen;
            if (c != consoleWasOpen) { consoleWasOpen = c; ApplyCursor(); }
        }

        void OnApplicationFocus(bool focus)
        {
            if (focus) ApplyCursor();
            else if (mode == GameMode.Playing && GameSettings.Current.pauseOnFocusLoss) { var h = FocusLost; if (h != null) h(); }
        }

        /// <summary>The gamepad in use is gone (cable, battery): the pause menu opens, as when the window loses the focus (FR-665).</summary>
        void DeviceChanged(UnityEngine.InputSystem.InputDevice d, UnityEngine.InputSystem.InputDeviceChange c)
        {
            bool gone = c == UnityEngine.InputSystem.InputDeviceChange.Disconnected || c == UnityEngine.InputSystem.InputDeviceChange.Removed;
            if (gone && d is UnityEngine.InputSystem.Gamepad && GameInput.PadLost()) OnApplicationFocus(false);
        }

        /// <summary>Raised when the window loses focus during play; the menu system opens the pause menu (RM C.6).</summary>
        public event Action FocusLost;
    }
}
