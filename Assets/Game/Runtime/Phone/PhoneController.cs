// PhoneController.cs  -  the player's phone (Design/PhaseC/PLAN.md 1 #7, C3; RESEARCH_PHONE_INTERACTION.md R2). Our own plain
// design (no real brand or model, no notch), portrait, on a Screen Space - Overlay canvas (crisp, CLAUDE.md UI table).
//   Town life M1 (Design/TownLife/BUILD_PROMPT.md 5, DECISIONS TL-8):
//   Tab tap             = InHand: lower right, about 63 % of the screen height (TL-9), the full app, no dimming, no cursor; the player walks
//                          at the normal 1.5 m/s and looks around. The wheel / pad d-pad moves the app's amber highlight (or scrolls,
//                          steps clips, zooms the map), PhoneSelect (left mouse, Enter, pad A) presses it. The phone sways a little with
//                          every step (FtfHeadBob.Stepped) and leans with the turn rate, scaled by the head-bob setting.
//                          Tab, Q, Esc or sprint lower it. Tab within 4 s of a message banner opens that thread.
//   Hold PhoneFocus (right mouse, pad LT) while in hand = Use ("Focus"): centred, about 80 % of the height, cursor free, movement and
//                          look stop (GameRoot gates), the image behind dimmed by a flat 50 % black panel (no blur: the look rules
//                          forbid it). Releasing it goes back to InHand. settings.phoneTabAlwaysUse: Tab goes straight to Use (as before).
//   Raise 0.25 s / lower 0.2 s, eased, on unscaled time. 1 / 2 / 3 / 4 switch apps (4 = のりば, SC2); in Use Esc, Q or Tab lower it.
//   Time never stops: messages keep arriving while the phone is up (only the pause menu freezes the world).
//   Gamepad (review C1-A #3): North raises, East lowers, LB / RB switch apps, the d-pad / left stick move between the buttons (automatic
//   uGUI navigation) with an amber focus frame, A presses, the right stick scrolls a list or steps feed clips, the triggers zoom the map.
//   Keyboard only (review C2-A #6): the arrow keys select the phone's buttons the same way (focus frame), Enter / Space press them; in
//   hand up / down do what the wheel does (FR-109).
//   Paused (C1-A #6): apps do not tick, the phone takes no clicks, the feed video stops. The Esc that resumed the game is ignored (#5).
// State lives in GameState.Data.phone (PhoneSave), so a save holds the phone as it is; SaveSystem's Capturing / Restored events
// (hooked by reflection, the class is built in parallel) and GameState.Reset rebind the apps after a load or a new game.
// Built by PhoneUiBuilder (edit mode, Game.EditorTools.GameAssembler.StepPhone) and registered on GameRoot.Phone.
using System;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace Game
{
    /// <summary>Fonts and sprites of the phone (assigned by the assembler; sprites from Assets/Game/Art/Phone/Icons).</summary>
    [Serializable]
    public class PhoneSkin
    {
        public TMP_FontAsset font, fontMedium, fontBold;
        public Sprite round22, round12, body, screen, circle, ring, heart, heartOutline, comment, share, pin, back, play, cone, north, search;
        public Sprite frame, shadow, glare, shade, check;                                               // the device; a soft edge; a tick
        public Sprite appMessages, appFeed, appMap, appShare;                                           // dock icons (coloured)
        public Sprite poiCafe, poiHome, poiStation, poiShrine, poiMuseum, poiBell, poiStore, poiBus;    // places on the map

        /// <summary>The glyph of a place symbol of places.json; null for an unknown one.</summary>
        public Sprite Poi(string symbol)
        {
            switch (symbol)
            {
                case "cafe": return poiCafe; case "home": return poiHome; case "station": return poiStation; case "shrine": return poiShrine;
                case "museum": return poiMuseum; case "bell": return poiBell; case "store": return poiStore; case "bus": return poiBus;
                default: return null;
            }
        }
    }

    [DefaultExecutionOrder(-100)]
    [DisallowMultipleComponent]
    public sealed class PhoneController : MonoBehaviour
    {
        public static PhoneController Current { get; private set; }
        /// <summary>Frame in which Esc lowered the phone: the pause menu ignores Esc in that frame (RP R1 "Esc first closes the phone").</summary>
        public static int BackConsumedFrame = -1;

        [Header("Content (Assets/Game/Content, PLAN C7 placeholders)")]
        public TextAsset messagesJson;
        public TextAsset feedJson, placesJson, walkGraphJson;

        [Header("Look")]
        public PhoneSkin skin = new PhoneSkin();
        [Tooltip("Invented carrier name in the status bar (no real carrier).")] public string carrierName = "AONAMI";
        [Range(0, 4)] public int signalBars = 3;
        [Tooltip("Height of the phone on the screen: held up, and in the hand. The same width as before the taller body (FR-372).")] public float useHeightFraction = 0.86f, inHandHeightFraction = 0.68f, screenMargin = 36f;
        [Tooltip("Night light on the body and a darker screen (set by the assembler in the night scenes).")] public bool night;
        public float raiseSeconds = 0.25f, lowerSeconds = 0.2f;
        [Header("Phone in hand (Town life M1)")]
        [Tooltip("Step sway at 1080p, UI units: down per step and sideways (alternating feet).")] public float swayDown = 6f, swaySide = 2f;
        [Tooltip("Lean (degrees) at full turn rate, and the turn rate (deg/s) that gives it.")] public float leanMaxDegrees = 1.5f, leanFullRate = 180f;
        [Tooltip("Tab within this many seconds of a message banner opens that thread.")] public float bannerShortcutSeconds = 4f;
        [Range(0f, 1f)] public float dimAlpha = 0.5f;

        [Header("Notification (FtfLook banner + T1 message sound)")]
        public FtfNotificationBanner banner;
        [Tooltip("Played through FtfAudioPlayer when the scene has no FtfUiAudio (normally FtfUiAudio.Current.OnNotificationShown plays it).")]
        public FtfAudioCue notificationCue;

        [Header("Built objects (PhoneUiBuilder)")]
        public Canvas canvas;
        public GraphicRaycaster raycaster;
        GraphicRaycaster[] raycasters = new GraphicRaycaster[0];
        bool raycastOn = true;
        public RectTransform canvasRect, phoneRoot, screen;
        public Image dim;
        public TextMeshProUGUI clockText, carrierText, batteryText;
        public Image batteryFill, statusBack;
        public Image[] batteryFrame = new Image[0];
        public RectTransform dockSelected, glare;
        public TextMeshProUGUI[] dockKeys = new TextMeshProUGUI[0];
        public Image[] signal = new Image[0];
        public PhoneApp[] apps = new PhoneApp[0];
        public Button[] dockButtons = new Button[0];
        public Image[] dockIcons = new Image[0];
        public Image messageBadge;
        public TextMeshProUGUI messageBadgeText;

        // ---- run time
        public MessengerModel Messages { get; private set; }
        public WalkGraph Graph { get; private set; }
        public PlacesFile Places { get; private set; }
        /// <summary>The player's place on the town map, also in the rail scenes (MapApp).</summary>
        public MapLocation Location { get; private set; }
        public FeedFile Feed { get; private set; }
        /// <summary>Place triggers (Town life M1): beat "place:<id>" on entry, flag "visited.<id>" (Resources/place_triggers.json).</summary>
        public PlaceTriggers PlaceHooks { get; private set; }
        public PhoneApp CurrentApp { get; private set; }
        public PhoneState State { get { return GameRoot.I != null ? GameRoot.I.PhoneMode : PhoneState.Down; } }
        public bool IsUp { get { return up > 0f; } }

        /// <summary>(threadId, messageId, choiceId) when the player answered a message (PLAN C3); the choice's flag is already set.</summary>
        public event Action<string, string, string> MessageAnswered;

        float up, use, lastUse;
        bool focusFromHold;
        int padScrollDir;
        GameInput.Wheel wheel;
        string bannerThread; float bannerTime = -100f;
        // step sway (TL M1): an eased kick per step, decays; lean from the yaw rate
        GamePlayer swayPlayer; FtfHeadBob swayBob;
        float swayT = 1f, swaySideSign = 1f, lean, lastYaw; bool haveYaw;
        Action<FtfStepEvent> onStep;
        // walking delivery (TL M1, BUILD_PROMPT 5.4): outdoors, faster than 0.5 m/s, for 5 s
        public const float WalkingSpeed = 0.5f, WalkingSeconds = 5f;
        Vector3 lastFeet; bool haveFeet; float walkTimer;
        int shownMinute = -1, shownBattery = -1, shownUnread = -1, shownBars = -1, cachedUnread;
        PhoneApp dockShown;                                                 // the app that the dock marks; none yet after a scene load
        PhoneState lastState = PhoneState.Down;
        bool inited, unreadDirty = true, wasPaused;
        SaveSystem hooked;
        GameObject lastPadPref, freshSel;
        int freshFrame = -1;
        bool holdForSubmitRelease;
        RectTransform padRing;
        public static readonly Color PadFocusColor = new Color(1f, 0.69f, 0f, 0.95f);

        public SaveData Data { get { return GameState.Data; } }
        public PhoneSave Save { get { return GameState.Data.phone; } }

        // ------------------------------------------------------------------ lifecycle
        void Awake()
        {
            Current = this;
            if (GameRoot.I != null) GameRoot.I.Phone = this;
            Init();
        }

        void OnDestroy()
        {
            if (Current == this) Current = null;
            GameState.Reset -= OnStateReset;
            GameState.FlagChanged -= OnFlag;
            GameState.Skipped -= OnSkipped;
            GameSettings.Changed -= WriteDockKeys; GameInput.DeviceChanged -= WriteDockKeys;
            UnhookSaves();
            if (swayBob != null && onStep != null) swayBob.Stepped -= onStep;
        }

        void Start() { HookSaves(); }

        void Init()
        {
            if (inited) return;
            inited = true;
            if (phoneRoot == null) PhoneUiBuilder.Build(this);
            raycasters = canvas != null ? canvas.GetComponentsInChildren<GraphicRaycaster>(true) : new GraphicRaycaster[0];
            Feed = PhoneContent.Parse<FeedFile>(feedJson);
            Places = PhoneContent.Parse<PlacesFile>(placesJson);
            Graph = new WalkGraph(PhoneContent.Parse<WalkGraphFile>(walkGraphJson));
            Location = new MapLocation(Graph, Places);
            PlaceHooks = PlaceTriggers.Load();
            Messages = new MessengerModel(PhoneContent.Parse<MessagesFile>(messagesJson), Save);
            Messages.Delivered += OnDelivered;
            Messages.Answered += OnAnswered;
            Messages.Changed += MarkUnreadDirty;
            if (canvas != null)        // scenes built before C1-A #3 saved Navigation.None on the phone's buttons
                foreach (var b in canvas.GetComponentsInChildren<Button>(true)) { var nav = b.navigation; if (nav.mode == Navigation.Mode.None) { nav.mode = Navigation.Mode.Automatic; b.navigation = nav; } }
            GameState.Reset += OnStateReset;
            GameState.FlagChanged += OnFlag;
            GameState.Skipped += OnSkipped;
            GameSettings.Changed += WriteDockKeys; GameInput.DeviceChanged += WriteDockKeys;
            for (int i = 0; i < apps.Length; i++)
            {
                if (apps[i] == null) continue;
                apps[i].Init(this);
                apps[i].Hide();
                int k = i;
                if (i < dockButtons.Length && dockButtons[i] != null) dockButtons[i].onClick.AddListener(() => OpenApp(apps[k].appId));
            }
            if (canvas != null)        // every button taps, except in the messenger (PhoneAudio)
                foreach (var b in canvas.GetComponentsInChildren<Button>(true)) if (b.GetComponentInParent<MessengerApp>(true) == null) b.onClick.AddListener(Tap);
            CurrentApp = FindApp(Save.lastApp) ?? (apps.Length > 0 ? apps[0] : null);
            Messages.StartIfFresh();
            ApplyPose(0f, 0f);
            if (canvas != null) canvas.enabled = false;
            StatusStyle();
            RefreshDock();
            WriteDockKeys();
        }

        /// <summary>Under each app icon the player's own key for it, as in the first hint ("M  Map"); nothing with a pad, which goes through the apps
        /// with its shoulders (R5U-1). Written again when a key or the device changes. The box is set here too, for scenes built before.</summary>
        void WriteDockKeys()
        {
            GameInput.Ensure();
            for (int i = 0; i < dockKeys.Length; i++)
            {
                var t = dockKeys[i]; if (t == null) continue;
                var a = i == 0 ? GameInput.App1 : i == 1 ? GameInput.App2 : i == 2 ? GameInput.App3 : GameInput.App4;
                float room = PhoneStyle.DockKeyWidth(i); t.rectTransform.sizeDelta = new Vector2(room, t.rectTransform.sizeDelta.y);
                t.fontSizeMax = PhoneStyle.MinText; t.fontSizeMin = PhoneStyle.DockKeyMin; t.enableAutoSizing = true; t.textWrappingMode = TextWrappingModes.NoWrap;
                string key = GameInput.PadActive || a == null ? "" : GameInput.KeyLabel(a);
                if (key.Length > 1 && t.GetPreferredValues(key, float.PositiveInfinity, float.PositiveInfinity).x * PhoneStyle.DockKeyMin / PhoneStyle.MinText > room) key = GameInput.ShortKey(key);
                t.text = key;
            }
        }

        void MarkUnreadDirty() { unreadDirty = true; }

        void OnStateReset()
        {
            unreadDirty = true;
            if (PlaceHooks != null) PlaceHooks.Reset();
            haveFeet = false; walkTimer = 0f;
            Messages.Bind(Save);
            Messages.StartIfFresh();
            foreach (var a in apps) if (a != null) a.Rebind();
            var want = FindApp(Save.lastApp);
            if (want != null && want != CurrentApp) SwitchTo(want);
            RefreshDock();
        }

        void OnFlag(string key, int value) { if (Messages != null) Messages.OnFlag(key, value); }

        /// <summary>The clock jumped (GameState.SkipMinutes): messages on their way lose the same time (DECISIONS FR-105).</summary>
        void OnSkipped(float minutes) { if (Messages != null) Messages.Skip(minutes * 60f); }

        // ------------------------------------------------------------------ public API (story, other systems)
        /// <summary>Delivers a message now (notification included).</summary>
        public bool Deliver(string threadId, string messageId) { return Messages.Deliver(threadId, messageId); }
        /// <summary>Schedules a message after delaySeconds (+ typing time).</summary>
        public bool Schedule(string threadId, string messageId, float delaySeconds) { return Messages.Schedule(threadId, messageId, delaySeconds); }
        /// <summary>Story beat: messages with delivery.after = "beat:id" are scheduled.</summary>
        public void FireBeat(string beatId) { Messages.FireBeat(beatId); }

        public PhoneApp FindApp(string id)
        {
            foreach (var a in apps) if (a != null && a.appId == id) return a;
            return null;
        }

        /// <summary>Switches the visible app (and remembers it for the next raise).</summary>
        public void OpenApp(string id)
        {
            var a = FindApp(id); if (a == null) return;
            SwitchTo(a);
        }

        /// <summary>Switches to the app at a dock index (0-based; the number keys 1-4 call it). False when there is none.</summary>
        public bool OpenAppAt(int index)
        {
            if (index < 0 || index >= apps.Length || apps[index] == null) return false;
            SwitchTo(apps[index]);
            return true;
        }

        /// <summary>Opens the feed at a clip (link cards in the messenger).</summary>
        public void OpenClip(string clipId)
        {
            var f = FindApp("feed") as FeedApp; if (f == null) return;
            SwitchTo(f);
            f.ShowClip(clipId);
        }

        /// <summary>The sound of a finger on the screen (11-14). Buttons call it themselves; apps call it for other presses.</summary>
        public void Tap() { Sound(PhoneAudio.Tap); }
        PhoneAudio sound;
        void Sound(int clip) { if (sound == null) sound = gameObject.AddComponent<PhoneAudio>(); sound.Play(clip); }

        /// <summary>Lowers the phone (story beats may force it down; RP R2).</summary>
        public void Lower() { if (GameRoot.I != null) GameRoot.I.SetPhone(PhoneState.Down); }

        void SwitchTo(PhoneApp a)
        {
            if (a == CurrentApp) return;
            if (CurrentApp != null) CurrentApp.Hide();
            CurrentApp = a;
            Save.lastApp = a.appId;
            if (up > 0f) a.Show();
            StatusStyle();
            RefreshDock();
        }

        /// <summary>The status bar takes the colours of the app under it.</summary>
        void StatusStyle()
        {
            if (CurrentApp == null) return;
            var ink = CurrentApp.StatusInk; statusInk = ink;
            if (statusBack != null) statusBack.color = CurrentApp.StatusBack;
            if (clockText != null) clockText.color = ink;
            if (batteryText != null) batteryText.color = ink;
            if (carrierText != null) carrierText.color = new Color(ink.r, ink.g, ink.b, 0.75f);
            for (int i = 0; i < batteryFrame.Length; i++) if (batteryFrame[i] != null) batteryFrame[i].color = new Color(ink.r, ink.g, ink.b, 0.4f);
            shownBars = shownBattery = -1;
            RefreshStatus();
        }
        Color statusInk = Color.white;

        // ------------------------------------------------------------------ frame
        void Update()
        {
            using (Iwatsuki.IwPerf.Scope(Iwatsuki.IwPerf.Slot.Phone)) UpdateInner();                 // TL budget 0.2 ms (BUILD_PROMPT 4)
        }

        void UpdateInner()
        {
            GameInput.PollDevices();                                                   // C2-A #5: every frame, so a short pad tap is seen
            var root = GameRoot.I;
            float udt = Time.unscaledDeltaTime;
            bool paused = root != null && root.Mode == GameMode.Paused;
            if (paused != wasPaused) { wasPaused = paused; foreach (var a in apps) if (a != null && a.Visible) a.OnPause(paused); }
            if (root != null) TickMessages(root, Time.deltaTime);
            if (root != null && root.Mode == GameMode.Playing) HandleInput(root);
            var st = State;
            if (st != lastState) StateChanged(st);
            Animate(st, udt, paused);
            if (up > 0f)
            {
                if (!paused && CurrentApp != null && CurrentApp.Visible) CurrentApp.Tick(udt, st == PhoneState.Use);   // C1-A #6
                RefreshStatus();
            }
            PadNavigation(st, paused, udt);
            RefreshDock();
        }

        /// <summary>The messages' timers run while playing and in scripted scenes; not on the death card (C1-A #13) and not while the picture is
        /// black for a trip (GameRoot.TripBlack, J-C1).</summary>
        void TickMessages(GameRoot root, float dt)
        {
            if (root.Frozen || (root.Mode != GameMode.Playing && root.Mode != GameMode.Scripted)) return;
            TrackWalking(dt);
            if (!root.TripBlack) Messages.Tick(dt);
        }

        void StateChanged(PhoneState st)
        {
            if (lastState == PhoneState.Down) Sound(PhoneAudio.Raise); else if (st == PhoneState.Down) Sound(PhoneAudio.Lower);   // not between the hand and Focus
            foreach (var a in apps) if (a != null && a.Visible) a.OnPhoneState(st);
            lastState = st;
        }

        void HandleInput(GameRoot root)
        {
            GameInput.Ensure();
            var st = root.PhoneMode;
            bool allowed = root.PhoneAllowed;
            if (GameRoot.InputConsumedThisFrame || GameInput.WindowsKey) return;       // C1-A #5 / C2-A #2: that press resumed the game; R3F-8: it was Alt+Tab
            if (!allowed && st != PhoneState.Down) { root.SetPhone(PhoneState.Down); focusFromHold = false; return; }
            bool focusDown = GameInput.PhoneFocus != null && GameInput.PhoneFocus.WasPressedThisFrame();
            switch (st)
            {
                case PhoneState.Down:
                    if (allowed && GameInput.Phone.WasPressedThisFrame())
                    {
                        focusFromHold = false;
                        root.SetPhone(GameSettings.Current.phoneTabAlwaysUse ? PhoneState.Use : PhoneState.InHand);
                        BannerShortcut();
                    }
                    break;
                case PhoneState.InHand:
                    if (GameInput.Pause.WasPressedThisFrame()) { BackConsumedFrame = Time.frameCount; root.SetPhone(PhoneState.Down); break; }
                    if (focusDown) { focusFromHold = true; root.SetPhone(PhoneState.Use); break; }       // right mouse is also Back: Focus wins
                    if (GameInput.Phone.WasPressedThisFrame() || GameInput.Back.WasPressedThisFrame()
                        || GameInput.Sprint.WasPressedThisFrame()) { root.SetPhone(PhoneState.Down); break; }   // sprint lowers it (TL-8)
                    AppKeys();
                    WalkInput();
                    break;
                case PhoneState.Use:
                    if (GameInput.Pause.WasPressedThisFrame()) { BackConsumedFrame = Time.frameCount; root.SetPhone(PhoneState.Down); focusFromHold = false; break; }
                    if (focusFromHold && (GameInput.PhoneFocus == null || !GameInput.PhoneFocus.IsPressed())) { focusFromHold = false; root.SetPhone(PhoneState.InHand); break; }
                    bool backByFocusButton = focusFromHold && GameInput.Back.WasPressedThisFrame() && focusDown;
                    if (!backByFocusButton && (GameInput.Back.WasPressedThisFrame() || GameInput.Phone.WasPressedThisFrame())) { root.SetPhone(PhoneState.Down); focusFromHold = false; break; }
                    AppKeys();
                    break;
            }
        }

        /// <summary>Phone in hand: PhoneScroll (wheel: one step per notch; pad d-pad: one step per press), the arrow
        /// keys up / down (one step per press, DECISIONS FR-109) and PhoneSelect go to the current app (TL M1). Zero allocations.</summary>
        void WalkInput()
        {
            var app = CurrentApp != null && CurrentApp.Visible ? CurrentApp : null;
            if (app == null) return;
            var sc = GameInput.PhoneScroll;
            if (sc != null)
            {
                float v = sc.ReadValue<float>();
                int dir = v > 0.01f ? 1 : v < -0.01f ? -1 : 0;
                if (GameInput.FromPad(sc)) { if (dir != 0 && dir != padScrollDir) app.WalkScroll(dir); padScrollDir = dir; }
                else { padScrollDir = 0; dir = wheel.Step(v, Time.unscaledTime); if (dir != 0) app.WalkScroll(dir); }
            }
            var kb = UnityEngine.InputSystem.Keyboard.current;
            if (kb != null)
            {
                int key = kb.upArrowKey.wasPressedThisFrame ? 1 : kb.downArrowKey.wasPressedThisFrame ? -1 : 0;
                if (key != 0 && ScrollKey(kb.upArrowKey)) app.WalkScroll(key);
            }
            if (GameInput.PhoneSelect != null && GameInput.PhoneSelect.WasPressedThisFrame()) app.WalkSelect();
        }

        /// <summary>This control is an arrow key that scrolls the phone in the hand (FR-109): up and down, unless the player walks with one of
        /// them. On the bike and the scooter it is then no pedal (BikeRider, J-C2).</summary>
        public static bool ScrollKey(UnityEngine.InputSystem.InputControl key)
        {
            var kb = UnityEngine.InputSystem.Keyboard.current;
            return kb != null && key != null && (key == kb.upArrowKey || key == kb.downArrowKey) && !WalksWith(kb.upArrowKey) && !WalksWith(kb.downArrowKey);
        }

        /// <summary>The player bound this key to walking (the arrows are read raw, not as a binding, so that they stay free for it, C-34).</summary>
        static bool WalksWith(UnityEngine.InputSystem.InputControl key)
        {
            var move = GameInput.Move; if (move == null) return false;
            var cs = move.controls;
            for (int i = 0; i < cs.Count; i++) if (cs[i] == key) return true;
            return false;
        }

        /// <summary>Tab within bannerShortcutSeconds of a message banner opens that thread (BUILD_PROMPT 5.3).</summary>
        void BannerShortcut()
        {
            if (bannerThread == null || Time.unscaledTime - bannerTime > bannerShortcutSeconds) return;
            var msgApp = FindApp("messages") as MessengerApp;
            if (msgApp != null) { SwitchTo(msgApp); msgApp.OpenThread(bannerThread); }
            bannerThread = null;
        }

        void AppKeys()
        {
            var was = CurrentApp;
            if (GameInput.App1.WasPressedThisFrame()) OpenAppAt(0);
            else if (GameInput.App2.WasPressedThisFrame()) OpenAppAt(1);
            else if (GameInput.App3.WasPressedThisFrame()) OpenAppAt(2);
            else if (GameInput.App4 != null && GameInput.App4.WasPressedThisFrame()) OpenAppAt(3);
            else
            {
                int cycle = GameInput.AppNext != null && GameInput.AppNext.WasPressedThisFrame() ? 1 : GameInput.AppPrev != null && GameInput.AppPrev.WasPressedThisFrame() ? -1 : 0;
                if (cycle != 0) CycleApp(cycle);
            }
            if (CurrentApp != was) Tap();
        }

        /// <summary>Next (+1) / previous (-1) app in dock order (gamepad shoulders, C1-A #3).</summary>
        public void CycleApp(int dir)
        {
            if (apps.Length == 0) return;
            int i = Array.IndexOf(apps, CurrentApp);
            for (int k = 1; k <= apps.Length; k++)
            {
                var a = apps[((i + dir * k) % apps.Length + apps.Length) % apps.Length];
                if (a != null) { SwitchTo(a); return; }
            }
        }

        // ------------------------------------------------------------------ gamepad / keyboard navigation (C1-A #3, C2-A #2 / #5 / #6)
        /// <summary>In Use with a gamepad, or a keyboard player who navigates with the arrow keys (C2-A #6): keeps the EventSystem
        /// selection on a phone button (the app's PadDefault when it changes, else the dock button of the current app), draws the focus
        /// frame and feeds the right stick to the app. With the mouse, or when the phone is down or paused, a phone selection is cleared
        /// so a clicked button never stays tinted. A new selection is never made while Submit (pad A, Enter, Space) is held, nor in the
        /// frame the game resumed (C2-A #2): the press that chose "Resume" would otherwise be submitted on it by the EventSystem.</summary>
        void PadNavigation(PhoneState st, bool paused, float udt)
        {
            var es = EventSystem.current;
            if (es == null || phoneRoot == null) { ShowPadRing(null); return; }
            var sel = es.currentSelectedGameObject;
            bool inPhone = sel != null && sel.transform.IsChildOf(phoneRoot);
            if (GameRoot.InputConsumedThisFrame) holdForSubmitRelease = true;
            else if (holdForSubmitRelease && !SubmitHeld()) holdForSubmitRelease = false;
            if (st == PhoneState.InHand && !paused)
            {   // phone in hand: no EventSystem selection, the app's walking highlight gets the amber frame (TL M1)
                if (inPhone) es.SetSelectedGameObject(null);
                lastPadPref = null;
                var wa = CurrentApp != null && CurrentApp.Visible ? CurrentApp : null;
                var wf = wa != null && up > 0f ? wa.WalkFocus() : null;
                ShowPadRing(wf != null && wf.activeInHierarchy ? wf.transform as RectTransform : null);
                return;
            }
            bool pad = st == PhoneState.Use && up >= 1f && !paused && !holdForSubmitRelease && GameInput.NavFocus;
            if (!pad)
            {
                if (inPhone) es.SetSelectedGameObject(null);
                lastPadPref = null; ShowPadRing(null);
                return;
            }
            var app = CurrentApp != null && CurrentApp.Visible ? CurrentApp : null;
            var pref = app != null ? app.PadDefault() : null;
            if (!Usable(pref)) pref = null;
            bool had = inPhone && Usable(sel), ok = had;
            if (!had && SubmitHeld()) { ShowPadRing(null); return; }                   // C2-A #2 / #5: wait for the release
            if (pref != lastPadPref) { lastPadPref = pref; if (pref != null) { es.SetSelectedGameObject(pref); sel = pref; ok = true; } }
            if (!ok)
            {
                int di = Array.IndexOf(apps, CurrentApp);
                var f = pref != null ? pref : (di >= 0 && di < dockButtons.Length && dockButtons[di] != null ? dockButtons[di].gameObject : null);
                if (Usable(f)) { es.SetSelectedGameObject(f); sel = f; ok = true; }
            }
            if (ok && !had) { freshSel = sel; freshFrame = Time.frameCount; }          // LateUpdate keeps it if this frame's move would skip it
            ShowPadRing(ok ? sel.transform as RectTransform : null);
            if (app != null) app.PadScroll(GameInput.FromPad(GameInput.Look) ? GameInput.Look.ReadValue<Vector2>().y : 0f, udt);
        }

        /// <summary>The first d-pad / arrow press that turns the focus on selects the default button here (order -100) and the EventSystem
        /// (order 0) then moves the same press on past it (C2-A #5). A selection made this frame is put back after the EventSystem ran.</summary>
        void LateUpdate()
        {
            if (freshFrame != Time.frameCount || freshSel == null) return;
            var es = EventSystem.current;
            if (es != null && es.currentSelectedGameObject != freshSel && Usable(freshSel))
            {
                var now = es.currentSelectedGameObject;
                if (now == null || (phoneRoot != null && now.transform.IsChildOf(phoneRoot))) { es.SetSelectedGameObject(freshSel); ShowPadRing(freshSel.transform as RectTransform); }
            }
            freshSel = null;
        }

        /// <summary>Submit (pad A, Enter, Space) is held down. Raw devices: Submit is not rebindable.</summary>
        static bool SubmitHeld()
        {
            var gp = UnityEngine.InputSystem.Gamepad.current; var k = UnityEngine.InputSystem.Keyboard.current;
            return (gp != null && gp.buttonSouth.isPressed) || (k != null && (k.enterKey.isPressed || k.numpadEnterKey.isPressed || k.spaceKey.isPressed));
        }

        static bool Usable(GameObject go)
        {
            if (go == null || !go.activeInHierarchy) return false;
            var s = go.GetComponent<Selectable>();
            return s != null && s.IsInteractable();
        }

        void ShowPadRing(RectTransform target)
        {
            if (target == null) { if (padRing != null && padRing.gameObject.activeSelf) padRing.gameObject.SetActive(false); return; }
            if (padRing == null) padRing = BuildPadRing(phoneRoot);
            if (padRing.parent != target) { padRing.SetParent(target, false); GameUi.Stretch(padRing, -4f, -4f, -4f, -4f); }
            if (padRing.GetSiblingIndex() != target.childCount - 1) padRing.SetAsLastSibling();
            if (!padRing.gameObject.activeSelf) padRing.gameObject.SetActive(true);
        }

        /// <summary>A 3-unit amber frame (four flat bars; no outline effect, no glow), moved onto the selected button.</summary>
        static RectTransform BuildPadRing(Transform parent)
        {
            var r = GameUi.Rect("PadFocus", parent);
            for (int i = 0; i < 4; i++)
            {
                var im = GameUi.Image("Edge" + i, r, null, PadFocusColor);
                var rt = im.rectTransform;
                rt.anchorMin = i == 0 ? new Vector2(0f, 1f) : i == 3 ? new Vector2(1f, 0f) : Vector2.zero;
                rt.anchorMax = i == 1 ? new Vector2(1f, 0f) : i == 2 ? new Vector2(0f, 1f) : Vector2.one;
                rt.pivot = new Vector2(0.5f, 0.5f);
                bool horiz = i < 2;
                rt.offsetMin = horiz ? new Vector2(0f, -1.5f) : new Vector2(-1.5f, 0f);
                rt.offsetMax = horiz ? new Vector2(0f, 1.5f) : new Vector2(1.5f, 0f);
            }
            return r;
        }

        // ------------------------------------------------------------------ raise / lower
        void Animate(PhoneState st, float dt, bool paused)
        {
            bool wantUp = st != PhoneState.Down;
            if (wantUp && up <= 0f)
            {
                use = lastUse = st == PhoneState.Use ? 1f : 0f;              // a new raise starts in its own pose
                if (canvas != null) canvas.enabled = true;
                if (CurrentApp != null) CurrentApp.Show();
            }
            float upTarget = wantUp ? 1f : 0f;
            float rate = 1f / Mathf.Max(0.01f, wantUp ? raiseSeconds : lowerSeconds);
            up = Mathf.MoveTowards(up, upTarget, rate * dt);
            if (wantUp) use = Mathf.MoveTowards(use, st == PhoneState.Use ? 1f : 0f, dt / Mathf.Max(0.01f, raiseSeconds));
            bool rc = st == PhoneState.Use && !paused;                        // in hand: no cursor, no raycasts; paused takes nothing (C1-A #6)
            if (rc != raycastOn) { raycastOn = rc; for (int i = 0; i < raycasters.Length; i++) if (raycasters[i] != null) raycasters[i].enabled = rc; }
            if (dim != null) dim.raycastTarget = rc;
            UpdateSway(st, dt, paused);
            ApplyPose(up, use);
            if (!wantUp && up <= 0f && canvas != null && canvas.enabled)
            {
                canvas.enabled = false;
                if (CurrentApp != null) CurrentApp.Hide();
            }
        }

        void ApplyPose(float upT, float useT)
        {
            if (phoneRoot == null || canvasRect == null) return;
            var r = canvasRect.rect;
            float W = r.width > 1f ? r.width : 1920f, H = r.height > 1f ? r.height : 1080f;
            var size = phoneRoot.sizeDelta;
            float sUse = useHeightFraction * H / size.y, sHand = inHandHeightFraction * H / size.y;
            float e = GameUi.EaseInOut(useT);
            float s = Mathf.Lerp(sHand, sUse, e);
            var handPos = new Vector2(W * 0.5f - screenMargin - size.x * sHand * 0.5f, -H * 0.5f + screenMargin + size.y * sHand * 0.5f);
            var pos = Vector2.Lerp(handPos, Vector2.zero, e);
            float drop = Mathf.Lerp(size.y * sHand + screenMargin + 40f, H * 0.5f + size.y * sUse * 0.5f + 40f, e);
            float eu = GameUi.EaseOutCubic(upT);
            // step sway and lean only in hand (fade out towards Focus); 1080p units scaled to the canvas height
            float k = (1f - e) * (H / 1080f) * (GameSettings.Current != null ? GameSettings.Current.HeadBobScale : 1f);
            float kick = swayT < 1f ? Mathf.Sin(swayT * Mathf.PI) : 0f;
            var sway = new Vector2(swaySide * swaySideSign * kick, -swayDown * kick) * k;
            phoneRoot.localScale = new Vector3(s, s, 1f);
            phoneRoot.anchoredPosition = pos + sway + new Vector2(0f, -(1f - eu) * drop);
            phoneRoot.localRotation = Quaternion.Euler(0f, 0f, lean * k * (1080f / H));
            // the reflection runs over the glass as the phone turns and while it comes up
            if (glare != null)
            {
                var g = new Vector2(lean * 9f, (1f - eu) * 120f);
                if ((g - glare.anchoredPosition).sqrMagnitude > 0.04f) glare.anchoredPosition = g;
            }
            if (dim != null) { var c = dim.color; c.a = dimAlpha * e * eu; dim.color = c; dim.enabled = c.a > 0.001f; }
        }

        /// <summary>Messages.WalkingOutdoors: the player moved faster than 0.5 m/s, outside every IwIndoorZone, for 5 s (game time).</summary>
        void TrackWalking(float dt)
        {
            var pl = GameRoot.I != null ? GameRoot.I.Player : null;
            if (pl == null || dt <= 0f) { haveFeet = false; walkTimer = 0f; Messages.WalkingOutdoors = false; return; }
            var p = pl.transform.position;
            if (haveFeet)
            {
                float dx = p.x - lastFeet.x, dz = p.z - lastFeet.z;
                bool moving = dx * dx + dz * dz > WalkingSpeed * WalkingSpeed * dt * dt && dx * dx + dz * dz < 25f;   // > 5 m in a frame = teleport
                walkTimer = moving && !Iwatsuki.IwIndoorZone.Inside(p) ? walkTimer + dt : 0f;
            }
            lastFeet = p; haveFeet = true;
            Messages.WalkingOutdoors = walkTimer >= WalkingSeconds;
            if (PlaceHooks != null && InTown) { var gp = pl as GamePlayer; PlaceHooks.Tick(dt, new Vector2(p.x, p.z), gp != null ? gp.Yaw : 0f, this); }
        }

        /// <summary>The places of the content files are town coordinates: the rail scenes have their own, so nothing place-based runs there
        /// (DECISIONS FR-102).</summary>
        static bool InTown { get { return GameRoot.I == null || GameScenes.IsTown(GameRoot.I.sceneKey); } }

        /// <summary>The player's ground position (x, z) in the town, for place-based content (feed nearPlace, TL M1).</summary>
        public bool PlayerXZ(out Vector2 xz)
        {
            var pl = GameRoot.I != null && InTown ? GameRoot.I.Player : null;
            if (pl == null) { xz = Vector2.zero; return false; }
            var p = pl.transform.position; xz = new Vector2(p.x, p.z); return true;
        }

        // ------------------------------------------------------------------ step sway (TL M1, BUILD_PROMPT 5.2)
        void UpdateSway(PhoneState st, float dt, bool paused)
        {
            if (swayBob == null && GameRoot.I != null)
            {
                swayPlayer = GameRoot.I.Player as GamePlayer;
                if (swayPlayer != null && swayPlayer.Bob != null)
                {
                    swayBob = swayPlayer.Bob;
                    if (onStep == null) onStep = OnStep;
                    swayBob.Stepped += onStep;
                }
            }
            if (swayT < 1f) swayT = Mathf.Min(1f, swayT + dt / 0.36f);         // half a step (0.725 s) per kick
            float target = 0f;
            if (swayPlayer != null && st == PhoneState.InHand && !paused && dt > 0f)
            {
                float y = swayPlayer.Yaw;
                if (haveYaw) target = -Mathf.Clamp(Mathf.DeltaAngle(lastYaw, y) / dt / Mathf.Max(1f, leanFullRate), -1f, 1f) * leanMaxDegrees;
                lastYaw = y; haveYaw = true;
            }
            else haveYaw = false;
            lean = Mathf.Lerp(lean, target, 1f - Mathf.Exp(-8f * dt));
        }

        void OnStep(FtfStepEvent e)
        {
            if (State != PhoneState.InHand) return;
            swayT = 0f; swaySideSign = e.foot == 0 ? -1f : 1f;
        }

        // ------------------------------------------------------------------ status bar and dock (text only when a value changes)
        void RefreshStatus()
        {
            int minute = Mathf.FloorToInt(Data.clockMinutes);
            if (minute != shownMinute && clockText != null) { shownMinute = minute; clockText.text = GameState.ClockText(); }
            int bat = Mathf.Clamp(Save.battery, 0, 100);
            if (bat != shownBattery)
            {
                shownBattery = bat;
                if (batteryText != null) batteryText.text = bat + "%";
                if (batteryFill != null) { var rt = batteryFill.rectTransform; rt.anchorMax = new Vector2(Mathf.Max(0.05f, bat / 100f), 1f); batteryFill.color = bat <= 15 ? GameUi.Hex("#E4572E") : statusInk; }
            }
            if (signalBars != shownBars)
            {
                shownBars = signalBars;
                for (int i = 0; i < signal.Length; i++) if (signal[i] != null) signal[i].color = new Color(statusInk.r, statusInk.g, statusInk.b, i < signalBars ? 1f : 0.28f);
            }
        }

        void RefreshDock()
        {
            if (unreadDirty && Messages != null) { unreadDirty = false; cachedUnread = Messages.TotalUnread(); }   // only on Messages.Changed (C1-A #15)
            int unread = Messages != null ? cachedUnread : 0;
            if (unread != shownUnread)
            {
                shownUnread = unread;
                if (messageBadge != null) messageBadge.gameObject.SetActive(unread > 0);
                if (messageBadgeText != null) messageBadgeText.text = unread > 9 ? "9+" : unread.ToString();
            }
            for (int i = 0; i < dockIcons.Length && i < apps.Length; i++)
            {
                if (dockIcons[i] == null) continue;
                bool on = apps[i] == CurrentApp;
                var c = dockIcons[i].color; float a = on ? 1f : 0.72f;
                if (!Mathf.Approximately(c.a, a)) { c.a = a; dockIcons[i].color = c; }
                if (dockShown == CurrentApp) continue;                       // digit and plate: once per change of the app, and always the first time (R4M-1)
                if (i < dockKeys.Length && dockKeys[i] != null) dockKeys[i].color = new Color(1f, 1f, 1f, on ? 0.95f : 0.5f);
                if (on && dockSelected != null) dockSelected.anchoredPosition = new Vector2(PhoneStyle.DockX(i), dockSelected.anchoredPosition.y);
            }
            dockShown = CurrentApp;
        }

        // ------------------------------------------------------------------ messages: notification + T1 sound
        void OnDelivered(string threadId, Msg m, bool silent)
        {
            if (silent || m == null || !m.Incoming) return;
            var msgApp = FindApp("messages") as MessengerApp;
            bool lookingAtIt = up >= 1f && State != PhoneState.Down && msgApp != null && msgApp.Visible && msgApp.OpenThreadId == threadId;
            if (lookingAtIt) return;
            if (State == PhoneState.Down && banner != null)
            {
                var t = Messages.Thread(threadId);
                string body = !string.IsNullOrEmpty(m.text) ? m.text : "Sent a video";
                banner.Show(t != null ? t.contact : "", body);
                bannerThread = threadId; bannerTime = Time.unscaledTime;
            }
            PlayMessageSound();
        }

        void OnAnswered(string threadId, string messageId, string choiceId)
        {
            var h = MessageAnswered; if (h != null) h(threadId, messageId, choiceId);
        }

        /// <summary>The T1 message sound (DECISIONS A106: on by default; GameSettings.messageSound) through the existing UI audio.</summary>
        public void PlayMessageSound()
        {
            if (!GameSettings.Current.messageSound) return;
            var ui = FtfUiAudio.Current;
            if (ui != null) { ui.OnNotificationShown(); return; }
            var pl = FtfAudioPlayer.Current;
            if (pl != null && notificationCue != null) pl.PlayCue(notificationCue, null, "phone message");
        }

        // ------------------------------------------------------------------ saving (SaveSystem.Capturing / Restored, PLAN C4)
        void HookSaves()
        {
            UnhookSaves();
            hooked = GameRoot.I != null && GameRoot.I.Saves is SaveSystem rs ? rs : SaveSystem.Instance;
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

        /// <summary>SaveSystem.Capturing: the phone section is the live state; a save made from another SaveData gets it too.</summary>
        public void OnCapturing(SaveData d)
        {
            if (d == null) return;
            foreach (var a in apps) if (a != null) a.CaptureState();
            if (d.phone != Save) d.phone = JsonUtility.FromJson<PhoneSave>(JsonUtility.ToJson(Save));
        }

        /// <summary>SaveSystem.Restored: rebind to the loaded phone section.</summary>
        public void OnRestored(SaveData d)
        {
            if (d != null && d != GameState.Data && d.phone != null) GameState.Data.phone = d.phone;
            OnStateReset();
        }
    }
}
