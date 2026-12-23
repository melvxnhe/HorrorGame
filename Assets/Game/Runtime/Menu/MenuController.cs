// MenuController.cs  -  owner of the game's menus and of the mode transitions around them (Phase C, PLAN C5; RESEARCH_MENUS C.1-C.6).
// Registers as GameRoot.Menus. Built by GameAssembler.Menus (generator code; MenuBuilder makes the objects), never hand-placed.
//   Boot -> Menu      in the scene that hosts the main menu (the evening scene, GameRoot.hostsMainMenu): first-launch cards once
//                     (GameSettings.firstLaunchDone), then the main menu on the Menu rig (FOV 47.3, Menu preset, smeared camera canvas).
//   Boot -> Playing   in the other scenes, or when a load / new game was started in another scene (static Pending hand-over).
//   Menu -> Loading -> Playing   New Game / Continue / Load: entries fade 0.3 s, black 1 s (menu drone to silence), loading card with
//                     the in-game date and place typed at 0.05 s/char (FtfTitleCard, §10.6), the walking rig swapped in under black
//                     (Menu snapshot -> Play at the swap, A103), fade in 1 s. A save in another scene: async scene load behind the card.
//   Playing <-> Paused   Esc / Start (GameInput.Pause) or focus loss (GameRoot.FocusLost, or play that starts without the focus), only
//                     while Playing; Esc only while no phone / inspect / pockets / modal UI is (or was in the previous frame) open:
//                     those handle it themselves. Time.timeScale = 0,
//                     AudioListener.pause = true (UI cues use the UI2D preset, ignoreListenerPause, S§3), flat 70 % black panel.
//   Paused -> title   confirmation, black 1 s, the evening scene is loaded again and boots into the menu.
// Input: the GameInput UI map (Navigate / Submit / Cancel / ScrollWheel; pointer through the EventSystem) plus WASD from the Player
// map's Move, so keyboard, mouse and pad all work through the same actions. Hover / click sounds only through FtfUiAudio (S§6.1).
// Everything runs on unscaled time.
using System;
using System.Collections;
using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace Game
{
    [DefaultExecutionOrder(-500)]
    [DisallowMultipleComponent]
    public sealed class MenuController : MonoBehaviour
    {
        // ---- hand-over between scenes ----------------------------------------------------------------------------------------------
        public sealed class PendingTransition
        {
            public SaveData load;           // apply this save after the scene load
            public bool newGame;            // start a new game after the scene load
            public bool toTitle;            // boot into the main menu (evening scene)
            public string[] cardLines;      // loading card text, already typed in the previous scene
            public string autosavePlace;    // non-null: autosave once the player has control in the new scene (new game, C1-A #9)
        }
        /// <summary>Set before a scene load, consumed by the next scene's MenuController.</summary>
        public static PendingTransition Pending;

        /// <summary>Frame in which the pause menu was closed by Esc / Back / Start (review C1-A #5): the phone, inspect, pockets and the
        /// save picker ignore Pause / Back in that frame, so one press does not both resume and close what was open before the pause.</summary>
        public static int PauseConsumedFrame = -1;
        public static bool PauseInputConsumed { get { return Time.frameCount == PauseConsumedFrame; } }

        /// <summary>Seconds a Keep / Revert box waits before it reverts a resolution or window-mode change (review C1-A #10).</summary>
        public const float DisplayRevertSeconds = 15f;
        /// <summary>Seconds without a further step before a chosen resolution / window mode is applied and asked for (02-7).</summary>
        public const float DisplayApplySeconds = 1f;

        /// <summary>First-launch cards in order; the microphone question only once something in the game listens (02-8).</summary>
        public static string[] FirstLaunchCards
        {
            get { return MenuSettingsTable.MicInUse ? new[] { "fl_notice", "fl_brightness", "fl_subtitles", "fl_mic" } : new[] { "fl_notice", "fl_brightness", "fl_subtitles" }; }
        }

        /// <summary>Whether the game window has the focus; batch runs count as focused. Replaced by MenuTests.</summary>
        public static Func<bool> WindowFocused = () => Application.isFocused || Application.isBatchMode;

        public static readonly string[] SceneKeys = { "evening", "night", "day" };
        public static string ScenePath(string key) { return GameScenes.PathOf(key); }

        [Header("Wiring (GameAssembler.Menus)")]
        public GameRoot game;
        public FtfRigSwitcher switcher;
        public FtfViewpointRig menuRig, walkingRig;
        [Tooltip("Own black fade (IMGUI, drawn over every canvas; the switcher's fade is busy with rig switches).")]
        public FtfScreenFade fade;
        /// <summary>How black the menu's fade is now, 0..1 (WorldSound).</summary>
        public float Black { get { return fade != null ? fade.Alpha : 0f; } }
        public MenuSettingsApplier applier;
        public MenuBackdropGlide glide;
        public FtfTitleCard loadingCard;
        public MenuMicTest micTest;

        [Header("Canvases")]
        public Canvas mainCanvas;              // Screen Space - Camera on the menu rig (smeared, §10.6 / U9)
        public CanvasGroup mainGroup;
        public Canvas overlayCanvas;           // options / pause / load / extras: crisp, flat 70 % panel on the right 45 %
        public GameObject panel;
        public Canvas cardCanvas;              // first-launch cards and the death card: black
        public Graphic cardBlack;
        public Canvas dialogCanvas;            // confirmation box
        public Canvas previewCanvas;           // subtitle preview (real subtitle style, bottom centre)
        public GameObject calibration;         // brightness marks, Screen Space - Camera on the active rig (through the filter)
        public FtfMenuCanvasBinder calibrationBinder;

        [Header("Texts")]
        public TMP_Text versionLabel;
        public TMP_Text wordmark;
        public TMP_Text confirmText;
        public TMP_Text lastSavedText;
        public TMP_Text subtitlePreview;
        public MenuSubtitleBox previewBox;
        public TMP_Text hintText;
        public TMP_FontAsset subtitleSerif, subtitleSans;

        [Header("Pages")]
        public List<MenuPage> pages = new List<MenuPage>();

        [Header("Timing (RM C.1-C.3, §8.2)")]
        public float bootFade = 3f, fadeSeconds = 1f, entriesFade = 0.3f, cardMinimum = 5f, loadingHold = 1.2f;
        public float droneStartDb = -40f;

        // ---- state -------------------------------------------------------------------------------------------------------------------
        readonly List<MenuPage> stack = new List<MenuPage>();
        readonly List<string> stackFocus = new List<string>();
        readonly MenuRebinder rebinder = new MenuRebinder();
        List<SaveData> saves = new List<SaveData>();
        List<SaveSlotInfo> broken = new List<SaveSlotInfo>();                             // files that cannot be used: rows after the saves (01-12)
        readonly int[] loadMode = new int[5];
        InputAction aNav, aSubmit, aCancel, aScroll;
        bool busy, firstLaunchActive, cardAdvance, settingsDirty, pausePending, overlayOpenLastFrame, warnedSting, loadFromPause, micFromFirstLaunch;
        float dirtyAt, noticeOpenedAt, prevTimeScale = 1f, navRepeatV, navRepeatH;
        int lastV, lastH, ignoreInputUntilFrame; bool navRead;
        FtfStingDirector stings;
        float deathSeenAt = -1f, revertAt = -1f, noticeUntil = -1f, displayPendingAt = -1f;
        int revertShown = -1, keepResW, keepResH, keepWindowMode;
        bool hintPad;
        GraphicRaycaster[] overlayRaycasters, cardRaycasters;
        Action confirmYes, confirmNo;

        public static MenuController Current { get; private set; }
        public bool Busy { get { return busy; } }
        public MenuPage Top { get { return stack.Count > 0 ? stack[stack.Count - 1] : null; } }
        public bool FirstLaunchActive { get { return firstLaunchActive; } }
        public MenuRebinder Rebinder { get { return rebinder; } }

        public MenuPage Page(string id)
        {
            for (int i = 0; i < pages.Count; i++) if (pages[i] != null && pages[i].pageId == id) return pages[i];
            return null;
        }

        // ================================================================================================================ life cycle
        void Awake()
        {
            Current = this;
            if (game == null) game = GameRoot.I != null ? GameRoot.I : GetComponentInParent<GameRoot>();
            if (game != null)
            {
                game.Menus = this;
                if (switcher == null) switcher = game.switcher;
                if (walkingRig == null) walkingRig = game.walkingRig;
                if (menuRig == null) menuRig = game.menuRig;
            }
            // which rig the switcher starts on (its Start runs after every Awake): the menu only when this scene boots into it
            bool toMenu = WillBootToMenu();
            // C2-A #1: the title never carries the previous run's state (GameState is static and survives the scene load). Cleared here,
            // before any Start: the scene's pickups then show (PickupItem.Start syncs with the empty pockets), the phone starts fresh.
            if (toMenu) GameState.Adopt(new SaveData());
            if (switcher != null)
            {
                int wi = walkingRig != null ? switcher.IndexOf(walkingRig) : -1, mi = menuRig != null ? switcher.IndexOf(menuRig) : -1;
                if (toMenu && mi >= 0) switcher.startIndex = mi; else if (wi >= 0) switcher.startIndex = wi;
            }
            if (fade != null && (toMenu || Pending != null)) fade.Alpha = 1f;          // black from the first frame
            GameInput.Ensure();
            aNav = GameInput.UiMap != null ? GameInput.UiMap.FindAction("Navigate") : null;
            aSubmit = GameInput.UiMap != null ? GameInput.UiMap.FindAction("Submit") : null;
            aCancel = GameInput.UiMap != null ? GameInput.UiMap.FindAction("Cancel") : null;
            aScroll = GameInput.UiMap != null ? GameInput.UiMap.FindAction("ScrollWheel") : null;
            WireEventSystem();
            if (versionLabel != null) versionLabel.text = BuildInfo.Label;
            if (wordmark != null) wordmark.text = MenuTexts.WorkingTitle;
            BindAll();
            MenuSettingsApplier.HoldDisplay = false;                                    // static: a scene left with a choice open must not hold the next one
            CaptureDisplay();
            HideAll();
        }

        bool WillBootToMenu()
        {
            var p = Pending;
            if (p != null) return p.toTitle && game != null && game.hostsMainMenu;
            if (GameSession.HasPending || GameSession.IsLoading) return false;      // a save load through SaveSystem / GameSession (lead, gameplay report 5.3)
            return game != null && game.hostsMainMenu && menuRig != null;
        }

        void OnEnable() { if (game != null) { game.FocusLost += OnFocusLost; game.ModeChanged += OnModeChanged; } }
        void OnDisable() { if (game != null) { game.FocusLost -= OnFocusLost; game.ModeChanged -= OnModeChanged; } if (Current == this) Current = null; }

        void Start()
        {
            stings = FindFirstObjectByType<FtfStingDirector>();
            var p = Pending; Pending = null;
            if (p != null && !p.toTitle) { StartCoroutine(Arrive(p)); return; }
            if (game != null && game.hostsMainMenu && menuRig != null && !GameSession.HasPending && !GameSession.IsLoading) { StartCoroutine(BootToMenu(!GameSettings.Current.firstLaunchDone)); return; }
            BootToPlay();
        }

        /// <summary>The InputSystemUIInputModule of the scene uses GameInput's run-time asset, so rebinds and the UI map are one set of actions.</summary>
        void WireEventSystem()
        {
            var es = UnityEngine.EventSystems.EventSystem.current != null ? UnityEngine.EventSystems.EventSystem.current : FindFirstObjectByType<UnityEngine.EventSystems.EventSystem>();
            if (es == null) return;
            var m = es.GetComponent<UnityEngine.InputSystem.UI.InputSystemUIInputModule>();
            if (m == null || GameInput.UiMap == null) return;
            m.actionsAsset = GameInput.Asset;
            var ui = GameInput.UiMap;
            m.point = InputActionReference.Create(ui.FindAction("Point"));
            m.leftClick = InputActionReference.Create(ui.FindAction("Click"));
            m.rightClick = InputActionReference.Create(ui.FindAction("RightClick"));
            m.middleClick = InputActionReference.Create(ui.FindAction("MiddleClick"));
            m.scrollWheel = InputActionReference.Create(ui.FindAction("ScrollWheel"));
            m.move = InputActionReference.Create(ui.FindAction("Navigate"));
            m.submit = InputActionReference.Create(ui.FindAction("Submit"));
            m.cancel = InputActionReference.Create(ui.FindAction("Cancel"));
        }

        void HideAll()
        {
            foreach (var p in pages) if (p != null) p.gameObject.SetActive(false);
            stack.Clear(); stackFocus.Clear();
            UpdateLayers();
        }

        // ================================================================================================================ sounds
        public void PlayHover() { var u = FtfUiAudio.Current; if (u != null) u.PlayHover(); }
        public void PlayClick() { var u = FtfUiAudio.Current; if (u != null) u.PlayClick(); }

        // ================================================================================================================ page stack
        public void Push(MenuPage p, string focusId = null)
        {
            if (p == null || stack.Contains(p)) return;                                  // C1-A #8: a page is never on the stack twice
            var top = Top;
            if (top != null)
            {
                stackFocus[stackFocus.Count - 1] = top.Focused != null ? top.Focused.id : null;
                if (p.layer != 3) top.Close();
            }
            stack.Add(p); stackFocus.Add(null);
            p.ResetScroll();
            p.Open(focusId);
            UpdateLayers();
        }

        public void Pop()
        {
            if (stack.Count == 0) return;
            var top = Top;
            if (settingsDirty && !DisplayUnkept) SaveSettingsNow();
            top.Close(); DropSavePictures(top);
            stack.RemoveAt(stack.Count - 1); stackFocus.RemoveAt(stackFocus.Count - 1);
            var n = Top;
            if (n != null)
            {
                if (!n.IsOpen) n.Open(stackFocus[stackFocus.Count - 1]);
                else n.Relayout();
            }
            UpdateLayers();
            if (displayPendingAt >= 0f && top.pageId == MenuSettingsTable.Display) ApplyPendingDisplay();      // left before the second was over: ask now
        }

        public void ClearStack()
        {
            if (DisplayUnkept) RevertDisplay();                                         // the menu closes over an open question: as unanswered (C-17)
            else if (settingsDirty) SaveSettingsNow();
            for (int i = stack.Count - 1; i >= 0; i--) if (stack[i] != null) stack[i].Close();
            stack.Clear(); stackFocus.Clear();
            UpdateLayers();
        }

        /// <summary>Canvases follow the page stack: layer 0 main menu, 1 options panel, 2 black card, 3 dialog over the page below.</summary>
        void UpdateLayers()
        {
            MenuPage basePage = null; bool dialog = false;
            for (int i = stack.Count - 1; i >= 0; i--)
            {
                if (stack[i].layer == 3) { dialog = true; continue; }
                basePage = stack[i]; break;
            }
            int layer = basePage != null ? basePage.layer : -1;
            bool menuMode = game != null && game.Mode == GameMode.Menu;
            if (mainCanvas != null) mainCanvas.enabled = menuMode && !firstLaunchActive;
            if (mainGroup != null) { mainGroup.alpha = layer == 0 ? 1f : 0f; mainGroup.blocksRaycasts = layer == 0 && !dialog; }
            if (overlayCanvas != null) overlayCanvas.enabled = layer == 1;
            if (panel != null)
            {
                bool was = panel.activeSelf;
                panel.SetActive(layer == 1);
                // the page was filled while the panel was hidden (TMP cannot measure then): fit its rows now (MenuPage.Refit)
                if (!was && layer == 1 && basePage != null) basePage.Refit();
            }
            // C1-A #8: with a confirm box up, the page under it takes no clicks (the box's own full-screen blocker does the same in a
            // newly assembled scene; this covers scenes built before it)
            if (overlayRaycasters == null) overlayRaycasters = overlayCanvas != null ? overlayCanvas.GetComponentsInChildren<GraphicRaycaster>(true) : new GraphicRaycaster[0];
            if (cardRaycasters == null) cardRaycasters = cardCanvas != null ? cardCanvas.GetComponentsInChildren<GraphicRaycaster>(true) : new GraphicRaycaster[0];
            for (int i = 0; i < overlayRaycasters.Length; i++) if (overlayRaycasters[i] != null) overlayRaycasters[i].enabled = !dialog;
            for (int i = 0; i < cardRaycasters.Length; i++) if (cardRaycasters[i] != null) cardRaycasters[i].enabled = !dialog;
            bool calib = basePage != null && basePage.pageId == "fl_brightness";
            if (cardCanvas != null) cardCanvas.enabled = layer == 2;
            if (cardBlack != null) cardBlack.enabled = layer == 2 && !calib;
            if (dialogCanvas != null) dialogCanvas.enabled = dialog;
            if (calibration != null)
            {
                if (calib && !calibration.activeSelf)
                {
                    var cam = switcher != null && switcher.Active != null ? switcher.Active.Cam : (menuRig != null ? menuRig.Cam : null);
                    if (calibrationBinder != null && cam != null) calibrationBinder.Bind(cam);
                }
                calibration.SetActive(calib);
            }
            bool preview = basePage != null && (basePage.pageId == MenuSettingsTable.Subtitles || basePage.pageId == "fl_subtitles");
            if (previewCanvas != null) previewCanvas.enabled = preview;
            if (preview) RefreshPreview();
            if (micTest != null) micTest.gameObject.SetActive(basePage != null && basePage.pageId == MenuSettingsTable.Mic && !dialog);
            UpdateHint();
        }

        /// <summary>The line under the panel: a running rebind, its outcome for a few seconds, else the keys of this page as the device in
        /// use names them (02-6, 02-16).</summary>
        void UpdateHint()
        {
            hintPad = GameInput.PadActive;
            if (hintText == null) return;
            var t = Top;
            hintText.text = rebinder.Active ? MenuTexts.RebindHint
                          : (!string.IsNullOrEmpty(rebinder.Notice) && Time.unscaledTime < noticeUntil) ? rebinder.Notice
                          : t != null && t.Reading && t.MaxScroll > 1f ? MenuTexts.ReadHint(hintPad)
                          : t != null && t.pageId == "load" && saves.Count > 0 ? MenuTexts.LoadHint(hintPad)
                          : t != null && GameSettings.SaveFailed && (t.pageId == "options" || Array.IndexOf(MenuSettingsTable.Pages, t.pageId) >= 0) ? MenuTexts.SettingsNotSaved
                          : MenuTexts.NavHint(hintPad);
        }

        // ================================================================================================================ input
        void Update()
        {
            navRead = false;
            Tick();
            if (!navRead) { var d = ReadNav(); lastV = d.y; lastH = d.x; navRepeatV = navRepeatH = float.PositiveInfinity; }      // no page listens
        }

        /// <summary>The direction held on the arrow keys, W A S D, stick or d-pad: x right, y down. It is read in every frame, also in play: one that is
        /// held when a page opens (the player was walking) is no key press for that page and neither moves the focus nor repeats until it has been
        /// let go (R3F-4); a stick lets go below a quarter then, not each time it trembles round the half.</summary>
        Vector2Int ReadNav()
        {
            Vector2 v = aNav != null ? aNav.ReadValue<Vector2>() : Vector2.zero;
            if (GameInput.Move != null) { var m = GameInput.Move.ReadValue<Vector2>(); if (m.sqrMagnitude > v.sqrMagnitude) v = m; }
            float tv = lastV != 0 && float.IsPositiveInfinity(navRepeatV) ? 0.25f : 0.5f, th = lastH != 0 && float.IsPositiveInfinity(navRepeatH) ? 0.25f : 0.5f;
            return new Vector2Int(v.x > th ? 1 : v.x < -th ? -1 : 0, v.y > tv ? -1 : v.y < -tv ? 1 : 0);
        }

        void Tick()
        {
            if (rebinder.Active) { rebinder.Tick(); ignoreInputUntilFrame = Time.frameCount + 1; return; }
            if (noticeUntil > 0f && Time.unscaledTime >= noticeUntil) { noticeUntil = -1f; rebinder.ClearNotice(); UpdateLayers(); }
            if (settingsDirty && Time.unscaledTime - dirtyAt > 0.5f && !DisplayUnkept) SaveSettingsNow();
            if (game == null) return;
            bool stingPending = TrackStings();

            if (game.Mode == GameMode.Playing)
            {
                bool overlayNow = game.PhoneMode != PhoneState.Down || game.Inspecting || game.PocketsOpen || game.UiModal || GameRoot.DevConsoleOpen;
                bool pressed = GameInput.Pause != null && GameInput.Pause.WasPressedThisFrame();
                if ((pressed && !overlayNow && !overlayOpenLastFrame) || pausePending)
                {
                    // RM C.6: a running rig switch ends first (<= 2.5 s); C1-A #4: so does a DSP-scheduled sting / death stack that is
                    // still pending (its times run on AudioSettings.dspTime, which a pause does not stop; <= 4.5 s), and so does a load
                    // that has just handed over control (`busy`: OpenPause would drop the request; 01-11)
                    if ((switcher != null && switcher.IsSwitching) || stingPending || busy) pausePending = true;
                    else { pausePending = false; OpenPause(); }
                }
                return;
            }
            if (game.Mode != GameMode.Paused) pausePending = false;                      // C2-A #4: a deferred pause never outlives Playing
            if (revertAt > 0f) TickDisplayRevert();
            else if (displayPendingAt >= 0f && Time.unscaledTime >= displayPendingAt && lastH == 0) ApplyPendingDisplay();      // not while Left / Right is held
            if (hintPad != GameInput.PadActive) UpdateHint();
            if (GameRoot.DevConsoleOpen) return;                                         // C1-A #2: the console is typing
            if (busy || Top == null || Time.frameCount <= ignoreInputUntilFrame) return;
            if (firstLaunchActive && Top.pageId == "fl_notice") TickNotice();

            // navigation with repeat (0.4 s, then every 0.1 s)
            var nav = ReadNav(); int dv = nav.y, dh = nav.x; navRead = true;
            float now = Time.unscaledTime;
            if (dv != lastV) { lastV = dv; navRepeatV = now + 0.4f; if (dv != 0) Top.Move(dv); }
            else if (dv != 0 && now >= navRepeatV) { navRepeatV = now + 0.1f; Top.Move(dv); }
            if (dh != lastH) { lastH = dh; navRepeatH = now + 0.4f; if (dh != 0) Top.Step(dh); }
            else if (dh != 0 && now >= navRepeatH) { navRepeatH = now + 0.1f; Top.Step(dh); }
            if (Top == null) return;

            if (aScroll != null) { var s = aScroll.ReadValue<Vector2>(); if (Mathf.Abs(s.y) > 0.01f) Top.Scroll(s.y); }
            if (aSubmit != null && aSubmit.WasPressedThisFrame() && !GameInput.WindowsKey) { Top.Submit(); return; }
            bool back = (aCancel != null && aCancel.WasPressedThisFrame()) || (GameInput.Pause != null && GameInput.Pause.WasPressedThisFrame());
            if (back && Top != null) Top.Cancel();
        }

        void LateUpdate()
        {
            if (game != null) overlayOpenLastFrame = game.PhoneMode != PhoneState.Down || game.Inspecting || game.PocketsOpen || game.UiModal || GameRoot.DevConsoleOpen;
        }

        /// <summary>True while a FtfStingDirector event is still waiting on the DSP clock (C1-A #4): the big sting between the PreScare dip
        /// and its onset (KPhase.Dip, 4.5 s), and the death stack until its glitch layer has started (glitchDelay after it went on). Read
        /// through the director's public API only (K, DeathOn, glitchDelay); FtfAudio is not changed.</summary>
        bool TrackStings()
        {
            if (stings == null) return false;
            bool pending = stings.K == FtfStingDirector.KPhase.Dip;
            if (stings.DeathOn)
            {
                if (deathSeenAt < 0f) deathSeenAt = Time.unscaledTime;
                if (Time.unscaledTime - deathSeenAt < stings.glitchDelay + 0.25f) pending = true;
            }
            else deathSeenAt = -1f;
            return pending;
        }

        void OnFocusLost()
        {
            if (game != null && game.Mode == GameMode.Playing && GameSettings.Current.pauseOnFocusLoss) pausePending = true;
        }

        /// <summary>The focus was lost during a loading card, a fade or a scripted beat, when FocusLost is not raised: pause as soon as play
        /// starts instead of running unattended (01-11).</summary>
        void OnModeChanged(GameMode prev, GameMode next)
        {
            if (next == GameMode.Playing && prev != GameMode.Paused && GameSettings.Current.pauseOnFocusLoss && !WindowFocused()) pausePending = true;
        }

        // ================================================================================================================ settings rows
        public void OnItemValueChanged(MenuPage page, MenuRow item)
        {
            if (MenuSettingsTable.Find(item.id) == null) return;
            settingsDirty = true; dirtyAt = Time.unscaledTime;
            if (item.id == "resolution" || item.id == "windowMode") { displayPendingAt = Time.unscaledTime + DisplayApplySeconds; MenuSettingsApplier.HoldDisplay = true; }
            GameSettings.NotifyChanged();                              // live: player, applier, look
            if (item.id.StartsWith("subtitle", StringComparison.Ordinal)) RefreshPreview();
            if (item.id == "micDevice" && micTest != null) micTest.DeviceChanged();
            if (item.id == "vSync") page.Relayout();
        }

        // ---- display revert (C1-A #10): a resolution / window-mode change is applied and kept only when the player confirms within 15 s;
        //      no answer (or Esc, or "Revert") goes back to the last kept values. The file is written only once kept.
        //      02-7: applied one second after the last step (or when the page is left), so walking through the list is one mode switch and
        //      one box. No key applies it: Enter, A and a click step a choice row, and a second press would answer the box with "Revert".
        bool DisplayUnkept { get { return displayPendingAt >= 0f || revertAt > 0f; } }

        void ApplyPendingDisplay()
        {
            displayPendingAt = -1f; MenuSettingsApplier.HoldDisplay = false;
            if (!DisplayDiffers()) return;                                              // stepped back to where it was
            GameSettings.NotifyChanged();
            AskKeepDisplay();
        }

        void CaptureDisplay()
        {
            var s = GameSettings.Current;
            keepResW = s.resolutionWidth; keepResH = s.resolutionHeight; keepWindowMode = s.windowMode;
        }

        bool DisplayDiffers()
        {
            var s = GameSettings.Current;
            return s.resolutionWidth != keepResW || s.resolutionHeight != keepResH || s.windowMode != keepWindowMode;
        }

        void AskKeepDisplay()
        {
            revertAt = Time.unscaledTime + DisplayRevertSeconds; revertShown = -1;
            Confirm(MenuTexts.DisplayKeep(Mathf.CeilToInt(DisplayRevertSeconds)), "Keep", "Revert", true, KeepDisplay, RevertDisplay);
        }

        void TickDisplayRevert()
        {
            var conf = Page("confirm");
            if (Top != conf) { revertAt = -1f; return; }                                // closed some other way
            float left = revertAt - Time.unscaledTime;
            if (left <= 0f) { var a = confirmNo; confirmYes = confirmNo = null; Pop(); if (a != null) a(); return; }
            int sec = Mathf.CeilToInt(left);
            if (sec != revertShown && confirmText != null) { revertShown = sec; confirmText.text = MenuTexts.DisplayKeep(sec); conf.Restack(); }
        }

        void KeepDisplay() { revertAt = -1f; CaptureDisplay(); SaveSettingsNow(); }

        void RevertDisplay()
        {
            revertAt = displayPendingAt = -1f; MenuSettingsApplier.HoldDisplay = false;
            var s = GameSettings.Current;
            s.resolutionWidth = keepResW; s.resolutionHeight = keepResH; s.windowMode = keepWindowMode;
            SaveSettingsNow();                                                          // writes and raises Changed: the applier sets it back
            var disp = Page(MenuSettingsTable.Display); if (disp != null && disp.IsOpen) disp.RefreshValues();
        }

        /// <summary>"Reset to defaults": a display mode it changes is asked for like any other (02-12).</summary>
        void ResetPage(string id)
        {
            MenuSettingsTable.ResetPage(GameSettings.Current, id);
            displayPendingAt = -1f; MenuSettingsApplier.HoldDisplay = false;
            var p = Page(id); if (p != null) p.Relayout();                              // rows that depend on another value (frame-rate limit) as well
            RefreshPreview();
            if (id != MenuSettingsTable.Display || !DisplayDiffers()) { SaveSettingsNow(); return; }
            settingsDirty = true; dirtyAt = Time.unscaledTime;
            GameSettings.NotifyChanged();
            AskKeepDisplay();
        }

        void SaveSettingsNow() { settingsDirty = false; GameSettings.Save(); UpdateHint(); }

        void RefreshPreview()
        {
            if (subtitlePreview == null) return;
            subtitlePreview.text = MenuTexts.SubtitlePreview;
            var s = GameSettings.Current;
            MenuSettingsApplier.StyleSubtitle(subtitlePreview, s, subtitleSerif, subtitleSans);
            if (!s.subtitles) { var c = subtitlePreview.color; c.a = 0.35f; subtitlePreview.color = c; }   // preview stays readable as "off"
            if (previewBox != null) previewBox.Set(s.subtitleBox, s.subtitleBoxOpacity);
        }

        // ================================================================================================================ binding
        void BindAll()
        {
            foreach (var p in pages) if (p != null) { p.owner = this; foreach (var it in p.items) if (it != null) it.page = p; }

            // ---- setting rows, wherever they are (options pages and first-launch cards)
            foreach (var p in pages)
            {
                if (p == null) continue;
                foreach (var it in p.items)
                {
                    if (it == null) continue;
                    var def = MenuSettingsTable.Find(it.id);
                    if (def != null) BindSetting(it, def);
                }
            }

            // ---- main menu (RM C.2): Continue / New Game / Load / Options / Extras / Quit, missing entries hidden
            var main = Page("main");
            if (main != null)
            {
                Bind(main, "continue", ContinueNewest, () => saves.Count > 0);
                Bind(main, "newgame", NewGameChosen);
                Bind(main, "load", () => OpenLoad(false), () => saves.Count >= 2 || broken.Count > 0);
                Bind(main, "options", () => Push(Page("options")));
                Bind(main, "extras", () => Push(Page("extras")));
                Bind(main, "quit", QuitGame);
                main.onOpened = RefreshMainTexts;
                main.onCancel = null;                                         // Esc on the title does nothing
            }

            var opt = Page("options");
            if (opt != null)
            {
                for (int i = 0; i < MenuSettingsTable.Pages.Length; i++) { string pid = MenuSettingsTable.Pages[i]; Bind(opt, pid, () => Push(Page(pid)), pid == MenuSettingsTable.Mic ? () => MenuSettingsTable.MicInUse : (Func<bool>)null); }
                Bind(opt, "back", Pop); opt.onCancel = Pop;
            }
            foreach (var pid in MenuSettingsTable.Pages)
            {
                var p = Page(pid); if (p == null) continue;
                string id = pid;
                Bind(p, "reset_page", () => ResetPage(id));
                Bind(p, "back", Pop); p.onCancel = Pop;
            }
            var disp = Page(MenuSettingsTable.Display);
            if (disp != null) { Bind(disp, "calibrate", () => Push(Page("fl_brightness"), "brightness")); disp.onOpened = () => { if (!DisplayUnkept) CaptureDisplay(); }; }
            var ctl = Page(MenuSettingsTable.Controls);
            if (ctl != null)
            {
                foreach (var rd in MenuSettingsTable.Rebinds)
                {
                    var d = rd; var it = ctl.Find(d.id); if (it == null) continue;
                    it.valueText = () => rebinder.ActiveId == d.id ? "..." : MenuRebinder.Label(d);
                    it.onSubmit = () => { if (rebinder.Begin(d, () => { ctl.RefreshValues(); noticeUntil = string.IsNullOrEmpty(rebinder.Notice) ? -1f : Time.unscaledTime + 4f; UpdateLayers(); })) { it.Refresh(); UpdateLayers(); } };
                }
                Bind(ctl, "reset_bindings", () => { GameInput.ResetOverrides(); ctl.RefreshValues(); UpdateHint(); });
            }

            var load = Page("load");
            if (load != null)
            {
                for (int i = 0; i < loadMode.Length; i++)
                {
                    int k = i; var it = load.Find("save_" + i); if (it == null) continue;
                    it.visibleWhen = () => k < saves.Count + broken.Count;
                    it.getValue = () => loadMode[k]; it.setValue = v => loadMode[k] = Mathf.RoundToInt(v);
                    it.onSubmit = () => LoadRowChosen(k);
                }
                Bind(load, "back", Pop); load.onCancel = Pop;
                load.onOpened = RefreshLoadTexts;
            }

            var extras = Page("extras");
            if (extras != null)
            {
                Bind(extras, "credits", () => Push(Page("credits")));
                Bind(extras, "notices", () => Push(Page("notices")));
                Bind(extras, "back", Pop); extras.onCancel = Pop;
            }
            // the texts of these pages are stored in the nine scenes: the current ones are put in here (14-1)
            BindReading("credits", MenuTexts.CreditsHeading, MenuTexts.CreditsBody);
            BindReading("notices", MenuTexts.NoticesHeading, MenuTexts.NoticeBody);

            var pause = Page("pause");
            if (pause != null)
            {
                Bind(pause, "resume", Resume);
                Bind(pause, "options", () => Push(Page("options")));
                Bind(pause, "controls", () => Push(Page(MenuSettingsTable.Controls)));
                Bind(pause, "load", () => OpenLoad(true), () => saves.Count + broken.Count > 0);
                Bind(pause, "title", () => AskLeave(MenuTexts.ToTitleAsk, "Return to title", ReturnToTitle));
                Bind(pause, "quit", () => AskLeave(MenuTexts.QuitAsk, "Quit game", QuitGame));
                pause.onCancel = Resume;
                pause.onOpened = RefreshPauseTexts;
            }

            var conf = Page("confirm");
            if (conf != null)
            {
                Bind(conf, "yes", () => { var a = confirmYes; confirmYes = confirmNo = null; Pop(); if (a != null) a(); });
                Bind(conf, "no", () => { var a = confirmNo; confirmYes = confirmNo = null; Pop(); if (a != null) a(); });
                conf.onCancel = () => { var a = confirmNo; confirmYes = confirmNo = null; Pop(); if (a != null) a(); };
            }

            var death = Page("death");
            if (death != null)
            {
                Bind(death, "continue_last", ContinueNewest, () => saves.Count > 0);
                Bind(death, "title", ReturnToTitle);
                death.onCancel = null;
            }

            // ---- first launch (RM C.1)
            var n = Page("fl_notice");
            if (n != null)
            {
                Bind(n, "continue", () => cardAdvance = true, () => Time.unscaledTime - noticeOpenedAt >= cardMinimum); n.onOpened = () => noticeOpenedAt = Time.unscaledTime; n.opensUnfocused = true;
                if (n.fitBody != null) n.fitBody.text = n.Find("reduceScreenEffects") != null ? MenuTexts.NoticeCard : MenuTexts.NoticeBody;      // a scene from before R2P-9 has no such row
            }
            var b = Page("fl_brightness");
            if (b != null) { Bind(b, "continue", () => { if (firstLaunchActive) cardAdvance = true; else Pop(); }); b.onCancel = () => { if (!firstLaunchActive) Pop(); }; }
            var sb = Page("fl_subtitles");
            if (sb != null) Bind(sb, "continue", () => cardAdvance = true);
            var mic = Page("fl_mic");
            if (mic != null)
            {
                if (mic.fitBody != null) mic.fitBody.text = MenuTexts.MicBody;
                Bind(mic, "keepoff", () => { GameSettings.Current.micEnabled = false; GameSettings.Save(); cardAdvance = true; });
                Bind(mic, "turnon", () => { GameSettings.Current.micEnabled = true; GameSettings.Save(); micFromFirstLaunch = true; Push(Page(MenuSettingsTable.Mic), "micDevice"); });
                mic.defaultFocus = Math.Max(0, mic.items.FindIndex(x => x != null && x.id == "keepoff"));    // "Keep off" focused (RM C.1 step 5)
            }
        }

        void BindReading(string id, string heading, string body)
        {
            var p = Page(id); if (p == null) return;
            if (p.title != null) p.title.text = heading;
            var it = p.Find("body"); if (it != null && it.label != null) it.label.text = body;
            Bind(p, "back", Pop); p.onCancel = Pop;
            p.PinFooter(p.Find("back"));
        }

        static void Bind(MenuPage p, string id, Action a, Func<bool> visible = null)
        {
            var it = p.Find(id); if (it == null) return;
            it.onSubmit = a; if (visible != null) it.visibleWhen = visible;
        }

        static void BindSetting(MenuRow it, MenuSettingDef def)
        {
            it.min = def.min; it.max = def.max; it.step = def.step;
            if (def.choices != null) it.choices = def.choices;
            if (def.id == "resolution") it.dynamicChoices = () => MenuSettingsTable.ResolutionNames.ToArray();
            if (def.id == "micDevice") it.dynamicChoices = () => MenuSettingsTable.MicNames.ToArray();
            it.getValue = () => def.get(GameSettings.Current);
            it.setValue = v => def.set(GameSettings.Current, v);
            it.format = def.format;
            if (def.id == "resolution") it.noWrap = true;                                      // Left from "Native" is not the smallest mode (02-7)
            if (def.id == "frameCap") it.visibleWhen = () => !GameSettings.Current.vSync;      // RM C.5: used when V-Sync is off
            if (def.id == "speakerNames" || def.id == "soundCaptions") it.visibleWhen = () => false;      // nothing in the game reads them yet (02-5)
        }

        // ================================================================================================================ texts
        void RefreshSaves() { saves = MenuSaveBridge.ListSaves(); broken = SaveSystem.List().FindAll(s => s.unreadable); }

        void RefreshMainTexts()
        {
            var main = Page("main"); if (main == null) return;
            var c = main.Find("continue");
            if (c != null && c.subLine != null)
            {
                var d = saves.Count > 0 ? saves[0] : null;
                c.subLine.text = MenuTexts.When(d, c.subLine.font);
            }
        }

        void RefreshLoadTexts()
        {
            var load = Page("load"); if (load == null) return;
            for (int i = 0; i < loadMode.Length; i++)
            {
                var it = load.Find("save_" + i); if (it == null) continue;
                loadMode[i] = 0;
                SavePictures.Show(it.picture, null);
                if (it.extraLine != null) it.extraLine.text = "";
                if (i >= saves.Count + broken.Count) continue;
                if (i >= saves.Count)
                {
                    var b = broken[i - saves.Count];
                    if (it.label != null) it.label.text = b.Title;
                    if (it.subLine != null) it.subLine.text = b.Detail;                       // "Cannot be read", or from a newer version
                    it.choices = new[] { "Delete" };
                    continue;
                }
                var d = saves[i];
                string more = (string.IsNullOrEmpty(d.chapterId) ? "" : d.chapterId + " · ") + MenuTexts.PlayTime(d.playSeconds) + " · " + MenuTexts.RealDate(d);
                bool three = it.extraLine != null;                                      // a scene from before FR-375 has two lines and no picture
                if (it.label != null) it.label.text = three ? MenuTexts.KindName(d) : MenuTexts.KindName(d) + "   " + MenuTexts.ShortDate(d, it.label.font);
                if (it.subLine != null) it.subLine.text = three ? MenuTexts.When(d, it.subLine.font) : (string.IsNullOrEmpty(d.placeName) ? "" : d.placeName + " · ") + more;
                if (three) it.extraLine.text = more;
                SavePictures.Show(it.picture, SaveSystem.Info(d.kind, d.slot).thumbnailPath);
                it.choices = new[] { "Load", "Delete" };
            }
            load.Relayout();
        }

        /// <summary>The pictures of the load page live only while it is open.</summary>
        static void DropSavePictures(MenuPage p)
        {
            if (p == null || p.pageId != "load") return;
            for (int i = 0; i < p.items.Count; i++) if (p.items[i] != null) SavePictures.Show(p.items[i].picture, null);
        }

        void RefreshPauseTexts()
        {
            if (lastSavedText == null) return;
            string l = MenuSaveBridge.LastSavedLabel();
            string chapter = GameState.Data != null ? GameState.Data.chapterId : "";
            lastSavedText.text = (string.IsNullOrEmpty(l) ? "Not saved yet" : "Last saved: " + l) + (string.IsNullOrEmpty(chapter) ? "" : "\n" + chapter);
            var row = lastSavedText.GetComponentInParent<MenuRow>(true); if (row != null) row.Refresh();   // fitted text row: grows with a long chapter name
        }

        // ================================================================================================================ dialogs
        /// <summary>Confirmation box over the current page; `focusNo` puts the focus on the safe answer (RM C.4 / C.6).</summary>
        public void Confirm(string message, string yesLabel, string noLabel, bool focusNo, Action onYes, Action onNo)
        {
            var p = Page("confirm"); if (p == null) { if (onYes != null) onYes(); return; }
            if (confirmText != null) confirmText.text = message;
            var y = p.Find("yes"); var n = p.Find("no");
            if (y != null && y.label != null) y.label.text = yesLabel;
            if (n != null && n.label != null) n.label.text = noLabel;
            confirmYes = onYes; confirmNo = onNo;
            Push(p, focusNo ? "no" : "yes");
        }

        // ================================================================================================================ boot
        IEnumerator BootToMenu(bool firstLaunch)
        {
            busy = true;
            if (game != null) game.SetMode(GameMode.Menu);
            RefreshSaves();
            if (fade != null) fade.Alpha = 1f;
            if (glide != null) glide.Restart();
            StartCoroutine(RampMusic(droneStartDb, 0f, bootFade));                       // the drone rises from -40 dB over 3 s (RM C.1)
            if (firstLaunch)
            {
                firstLaunchActive = true; UpdateLayers();
                string[] cards = FirstLaunchCards;
                for (int i = 0; i < cards.Length; i++)
                {
                    noticeOpenedAt = Time.unscaledTime;                              // before the rows are laid out: "Continue" of the notice is not there at first
                    ClearStack(); Push(Page(cards[i]));
                    busy = false; cardAdvance = false;
                    yield return FadeTo(0f, fadeSeconds);
                    while (!cardAdvance) { if (micFromFirstLaunch && Top != null && Top.pageId == "fl_mic") { micFromFirstLaunch = false; cardAdvance = true; } yield return null; }
                    busy = true;
                    yield return FadeTo(1f, fadeSeconds);
                }
                GameSettings.Current.firstLaunchDone = true; GameSettings.Save();
                firstLaunchActive = false;
            }
            ClearStack();
            ShowMain();
            busy = false;
            yield return FadeTo(0f, firstLaunch ? fadeSeconds : bootFade);
        }

        void TickNotice()
        {
            var n = Top; var c = n != null ? n.Find("continue") : null;
            if (c != null && !c.gameObject.activeSelf && Time.unscaledTime - noticeOpenedAt >= cardMinimum) { n.Relayout(); if (n.Focused == null) n.FocusId("continue"); }      // a player who is on the switch keeps it (F34-1)
        }

        void ShowMain()
        {
            RefreshSaves();
            if (mainGroup != null) mainGroup.alpha = 1f;
            Push(Page("main"), saves.Count > 0 ? "continue" : "newgame");
        }

        void BootToPlay()
        {
            if (game != null) game.SetMode(GameMode.Playing);
            if (switcher != null) switcher.FadeInFromBlack();
        }

        // ================================================================================================================ main actions
        void ContinueNewest()
        {
            var d = MenuSaveBridge.NewestSave();
            if (d == null) { RefreshSaves(); d = saves.Count > 0 ? saves[0] : null; }
            if (d == null) return;
            if (game != null && game.Mode == GameMode.Paused) { Confirm(MenuTexts.UnsavedLine(MenuSaveBridge.LastSavedLabel()), "Load", "No", true, () => StartCoroutine(LoadSave(d)), null); return; }
            StartCoroutine(LoadSave(d));
        }

        void NewGameChosen()
        {
            if (MenuSaveBridge.HasAnySave) Confirm(MenuTexts.NewGameConfirm, "Start", "Cancel", true, () => StartCoroutine(NewGameRun()), null);
            else StartCoroutine(NewGameRun());
        }

        void OpenLoad(bool fromPause)
        {
            loadFromPause = fromPause;
            RefreshSaves();
            Push(Page("load"));
        }

        void LoadRowChosen(int i)
        {
            if (i >= saves.Count + broken.Count) return;
            var d = i < saves.Count ? saves[i] : null; var b = d == null ? broken[i - saves.Count] : null;
            if (b != null || loadMode[i] == 1)
            {
                Confirm(MenuTexts.DeleteConfirm, "Delete", "No", true, () =>
                {
                    if (b != null) SaveSystem.Delete(b.kind, b.slot); else MenuSaveBridge.DeleteSlot(d.kind, d.slot);
                    RefreshSaves(); RefreshLoadTexts();
                    if (saves.Count + broken.Count == 0) Pop();
                }, null);
                return;
            }
            if (loadFromPause) Confirm(MenuTexts.UnsavedLine(MenuSaveBridge.LastSavedLabel()), "Load", "No", true, () => StartCoroutine(LoadSave(d)), null);
            else StartCoroutine(LoadSave(d));
        }

        /// <summary>"Return to title" and "Quit game" of the pause page (R2P-3): the game is saved on the way out when a save is possible at
        /// this moment; the box says so, or why not and what is lost.</summary>
        void AskLeave(string ask, string yes, Action leave)
        {
            string blocked = MenuSaveBridge.LeaveBlocked;
            Confirm(MenuTexts.LeaveLine(ask, blocked, MenuSaveBridge.LastSavedLabel()), yes, "No", true, () =>
            {
                if (blocked == null && !MenuSaveBridge.SaveOnLeave()) Confirm(MenuTexts.LeaveFailed(MenuSaveBridge.LastSavedLabel()), yes, "No", true, leave, null);
                else leave();
            }, null);
        }

        public static void QuitGame()
        {
#if UNITY_EDITOR
            UnityEditor.EditorApplication.isPlaying = false;
#else
            Application.Quit();
#endif
        }

        // ================================================================================================================ transitions
        IEnumerator FadeTo(float target, float seconds)
        {
            if (fade == null) yield break;
            float a0 = fade.Alpha, t = 0f;
            if (seconds <= 0f) { fade.Alpha = target; yield break; }
            while (t < seconds)
            {
                t += Mathf.Min(Time.unscaledDeltaTime, 0.1f);
                fade.Alpha = Mathf.Lerp(a0, target, t / seconds);
                yield return null;
            }
            fade.Alpha = target;
        }

        IEnumerator RampMusic(float fromDb, float toDb, float seconds)
        {
            if (applier == null) yield break;
            float t = 0f;
            while (t < seconds)
            {
                t += Mathf.Min(Time.unscaledDeltaTime, 0.1f);
                applier.musicOffsetDb = Mathf.Lerp(fromDb, toDb, t / seconds);              // linear in dB, like the bed ramps (S§4.2)
                yield return null;
            }
            applier.musicOffsetDb = toDb;
        }

        IEnumerator FadeEntries(float seconds)
        {
            if (mainGroup == null) yield break;
            float a0 = mainGroup.alpha, t = 0f;
            while (t < seconds) { t += Mathf.Min(Time.unscaledDeltaTime, 0.1f); mainGroup.alpha = Mathf.Lerp(a0, 0f, t / seconds); yield return null; }
            mainGroup.alpha = 0f;
        }

        /// <summary>Black out from the menu or the pause menu (entries 0.3 s, fade 1 s, drone to silence over that second).</summary>
        IEnumerator LeaveToBlack()
        {
            bool fromMenu = game != null && game.Mode == GameMode.Menu;
            if (fromMenu && Top != null && Top.layer == 0) yield return FadeEntries(entriesFade);
            if (game != null) { game.SetUiModal(false); game.SetMode(GameMode.Loading); }
            pausePending = false;                                                       // C2-A #4
            if (fromMenu) StartCoroutine(RampMusic(0f, -80f, fadeSeconds));
            yield return FadeTo(1f, fadeSeconds);
            ClearStack();
            Unpause();                                                                  // the old street runs on for the card, at -80 dB (WorldSound)
        }

        string[] CardLines(SaveData d)
        {
            var f = loadingCard != null && loadingCard.title != null && loadingCard.title.text != null ? loadingCard.title.text.font : null;
            return new[] { MenuTexts.LongDate(d, f), loadingCard != null && loadingCard.title != null && loadingCard.title.text != null && loadingCard.title.text.richText ? MenuTexts.CardPlace(d, f) : MenuTexts.Place(d, f) };
        }

        IEnumerator TypeCard(string[] lines)
        {
            if (loadingCard == null) yield break;
            loadingCard.Play(lines);
            yield return FadeTo(0f, 0.3f);                                              // the card is black: only the text appears
            float t = 0f;
            while (loadingCard.title != null && loadingCard.title.IsPlaying && t < 10f) { t += Time.unscaledDeltaTime; yield return null; }
        }

        /// <summary>Hold, fade to black, hand over control (Playing), fade in. `autosavePlace` non-null: autosave once the player has
        /// control (New Game; review C1-A #9). The game is Loading until then, so nothing moves behind the card (C1-A #1).</summary>
        IEnumerator FinishIntoPlay(string autosavePlace = null)
        {
            float t = 0f; while (t < loadingHold) { t += Time.unscaledDeltaTime; yield return null; }
            yield return FadeTo(1f, 0.5f);
            if (loadingCard != null) loadingCard.Hide();
            if (applier != null) applier.musicOffsetDb = 0f;
            pausePending = false;                                                       // C2-A #4: no pause queued before the load opens now
            if (game != null) game.SetMode(GameMode.Playing);
            busy = false;
            UpdateLayers();
            yield return FadeTo(0f, fadeSeconds);                                       // fade in 1 s (§8.1 rig-switch timing)
            if (autosavePlace != null) MenuSaveBridge.RequestAutosave(autosavePlace);   // waits for an allowed frame if the player is busy
        }

        /// <summary>Tools only (the perf walk, Town life M0): straight into play in this scene, no card, no fade, no autosave. The
        /// caller has set up GameState (GameState.NewGame) first.</summary>
        public void ToolEnterPlay()
        {
            StopAllCoroutines();
            ClearStack();
            if (Time.timeScale == 0f) Unpause();
            WorldSound.Open();
            SwapToWalking();
            if (loadingCard != null) loadingCard.Hide();
            busy = false;
            if (game != null) game.SetMode(GameMode.Playing);
            pausePending = false;                                                       // after SetMode: a tool's window may never have the focus (01-11)
            UpdateLayers();
            StartCoroutine(FadeTo(0f, 0.01f));
        }

        void SwapToWalking()
        {
            if (switcher == null || walkingRig == null) return;
            if (switcher.Active != walkingRig) switcher.SwitchImmediate(walkingRig);      // FtfUiAudio: Menu -> Play snapshot at the swap (A103)
        }

        IEnumerator NewGameRun()
        {
            busy = true;
            yield return LeaveToBlack();
            string key = game != null ? game.sceneKey : "evening";
            if (game != null && !game.hostsMainMenu && key != "evening")
            {   // new games start in the evening scene
                Pending = new PendingTransition { newGame = true, autosavePlace = NewGamePlace };
                yield return LoadScene("evening");
                yield break;
            }
            MenuSaveBridge.NewGame(key);
            SwapToWalking();
            yield return TypeCard(CardLines(GameState.Data));
            yield return FinishIntoPlay(NewGamePlace);
        }

        IEnumerator LoadSave(SaveData d)
        {
            busy = true;
            yield return LeaveToBlack();
            var lines = CardLines(d);
            string key = string.IsNullOrEmpty(d.scene) ? "evening" : d.scene;
            if (game == null || key != game.sceneKey)
            {
                yield return TypeCard(lines);
                Pending = new PendingTransition { load = d, cardLines = lines };
                yield return LoadScene(key);
                yield break;
            }
            MenuSaveBridge.Load(d);
            SwapToWalking();
            yield return TypeCard(lines);
            yield return FinishIntoPlay();
        }

        IEnumerator LoadScene(string key)
        {
            string path = ScenePath(key);
            if (SceneUtility.GetBuildIndexByScenePath(path) < 0)
            {
                Debug.LogError("MenuController: scene not in the build settings: " + path + " (request to the lead: add it)");
                Pending = null; busy = false;
                if (fade != null) fade.Alpha = 0f;
                if (game != null) game.SetMode(game.hostsMainMenu ? GameMode.Menu : GameMode.Playing);
                if (game != null && game.hostsMainMenu) ShowMain();
                yield break;
            }
            if (fade != null) fade.Alpha = 1f;
            SceneLoadLog.Begin();
            var op = SceneManager.LoadSceneAsync(path);
            while (op != null && !op.isDone) yield return null;
        }

        /// <summary>Next scene after a load / new game started elsewhere: card already typed, apply, fade in.</summary>
        IEnumerator Arrive(PendingTransition p)
        {
            busy = true;
            if (game != null) game.SetMode(GameMode.Loading);
            if (fade != null) fade.Alpha = 1f;
            if (loadingCard != null)
            {
                var lines = p.cardLines ?? CardLines(p.load ?? GameState.Data);
                loadingCard.Play(lines); loadingCard.Skip();
            }
            yield return FadeTo(0f, 0.3f);
            yield return null; yield return null;                                      // every Start of the new scene has run
            if (p.load != null) MenuSaveBridge.Load(p.load);
            else if (p.newGame) MenuSaveBridge.NewGame(game != null ? game.sceneKey : "evening");
            SwapToWalking();
            yield return FinishIntoPlay(p.newGame ? (p.autosavePlace ?? NewGamePlace) : p.autosavePlace);
        }

        /// <summary>Place line of the first autosave of a new game ("" = the loading card's district fallback).</summary>
        public static string NewGamePlace = "";

        // ================================================================================================================ pause (RM C.6)
        public void OpenPause()
        {
            if (game == null || game.Mode != GameMode.Playing || busy) return;
            prevTimeScale = Time.timeScale > 0f ? Time.timeScale : 1f;
            Time.timeScale = 0f;
            AudioListener.pause = true;                                                // world audio stops; UI2D cues ignore it (S§3)
            if (stings != null && stings.K == FtfStingDirector.KPhase.Sting && !warnedSting)
            {   // the onset is never paused over (Update defers the pause through KPhase.Dip, C1-A #4); the 10 s restore still runs on the
                // DSP clock through a pause (FtfStingDirector needs a pause hook: request to the lead, menus report)
                warnedSting = true;
                Debug.LogWarning("MenuController: paused while a sting plays; its 10 s PreScare restore keeps running on the DSP clock during the pause.");
            }
            game.SetMode(GameMode.Paused);
            RefreshSaves();
            Push(Page("pause"), "resume");
        }

        public void Resume()
        {
            if (game == null || game.Mode != GameMode.Paused) return;
            ClearStack();
            Unpause();
            game.SetMode(GameMode.Playing);
            ignoreInputUntilFrame = Time.frameCount + 1;
            PauseConsumedFrame = Time.frameCount;                                       // C1-A #5: this Esc / Back closes nothing else
        }

        void Unpause()
        {
            if (Time.timeScale == 0f) Time.timeScale = prevTimeScale > 0f ? prevTimeScale : 1f;
            AudioListener.pause = false;
        }

        public void ReturnToTitle()
        {
            if (busy) return;
            StartCoroutine(ReturnToTitleRun());
        }

        IEnumerator ReturnToTitleRun()
        {
            busy = true;
            yield return LeaveToBlack();
            Pending = new PendingTransition { toTitle = true };
            yield return LoadScene("evening");
        }

        /// <summary>Death / failure card (RM C.3): "Continue from last save" / "Return to title" on black. Called by the story / death stack.</summary>
        public void ShowDeathCard()
        {
            if (busy || game == null) return;
            RefreshSaves();
            game.SetMode(GameMode.Scripted);                                           // closes inspect / pockets / picker (C1-A #7)
            pausePending = false;                                                       // C2-A #4: an Esc during the scare's dip is dropped
            game.Frozen = true;                                                         // C1-A #13: no clock, no message timers on the card
            ClearStack();
            Push(Page("death"), saves.Count > 0 ? "continue_last" : "title");
            game.SetUiModal(true);
            Page("death").onCancel = null;
        }

        void OnDestroy()
        {
            if (game != null && game.Menus == this) game.Menus = null;
            // a scene unloaded in pause must not leave the next one frozen or silent
            if (Time.timeScale == 0f && Pending != null) { Time.timeScale = 1f; AudioListener.pause = false; }
        }
    }
}
