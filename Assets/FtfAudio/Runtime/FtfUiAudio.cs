// FtfUiAudio.cs  -  the UI and menu sounds of S§6.1 plus the two options of DECISIONS A10 (T1, T2). The package never reads keys or UI objects: the host calls
// OnNotificationShown() on the frame the banner's Show() ran, OnTextingChanged / OnTitleCardChanged when those windows open / close, PlayHover / PlayClick for menu
// entries; the menu rig is passed in (`switcher`, `menuRig`).
//   * Notification (key F4, KS§8): FtfUI_Notification, 2D, UI leaf, starts on the Show() frame: AudioSource.PlayScheduled `scheduleLeadBlocks` (2) DSP blocks ahead (A61), stamped on the DSP
//     clock (`notif` row; A-NOTIF <= 20 ms, DECISIONS A15).
//   * Title card (F5) and texting window (F6): NO sound and no bed change by default (S§6.1, A-SILENT-UI; Ep 1 KS§6, KS§8).
//     T1 `incomingMessageSound` (default off): opening the texting window plays the notification.   T1 `titleCardBedFade` (default off): the beds fade
//     to `titleCardFadeDb` over 1.0 s while the title card shows and back when it closes (mixer exposed AmbienceVol, parent level, S§2.1).
//   * Menu (key F7, S§2.2, S§6.1): when a switch to the menu rig reaches the black hold (FtfRigSwitcher.Phase Hold with Pending = menu rig), or the menu rig
//     becomes active without a fade (RigChanged), the `Menu` snapshot is applied at once (0 s) and the menu drone (FtfMenu_Drone, 2D loop, MenuMusic leaf)
//     starts; key 5 and F7 behave alike. AM4: at the start of the hold, 0.5 s before the swap, not at the swap: a snapshot lands on the first DSP block the
//     audio thread mixes after the frame, 7-27 ms after the swap row in the AM4 renders, so "game stems >= 60 dB down within 20 ms of the swap" (S§11.3 A-MENU)
//     held only by chance. The screen is black from the hold on. Leaving the rig applies `Play` and stops the drone at the swap (unchanged).
//   * T2 `rigSwitchDuckDb` (default 0 = Ep 1, S§6.1 "no audio change"): while a rig switch runs the Ambience parent is ducked by this many dB, ramped with the
//     1 s fades (linear in dB).
using System.Globalization;
using UnityEngine;

[DisallowMultipleComponent]
public class FtfUiAudio : MonoBehaviour
{
    [Header("Wiring")]
    public FtfAudioPlayer player;
    public FtfRigSwitcher switcher;
    public FtfViewpointRig menuRig;
    [Header("Cues")]
    public FtfAudioCue notification, hover, click;
    [Header("Menu drone (S§6.1: 2D loop, MenuMusic leaf)")]
    public AudioClip menuDrone;
    public FtfAudioSourcePreset dronePreset;
    public float menuDroneDb = -6f;
    public string menuDroneGroup = "MenuMusic";
    [Header("Options (DECISIONS A10; defaults = Ep 1 evidence)")]
    [Tooltip("T1: opening the texting window plays the notification (default off: KS§8 phone open = no sound).")]
    public bool incomingMessageSound = false;
    [Tooltip("T1: fade the beds while the title card shows (default off: KS§6 the bed keeps playing under the cards).")]
    public bool titleCardBedFade = false;
    public float titleCardFadeDb = -18f, titleCardFadeSeconds = 1f;
    [Tooltip("T2: duck of the Ambience parent during a rig switch in dB (default 0 = no change; the Look Lab key 0 sets -12).")]
    public float rigSwitchDuckDb = 0f;
    public float duckRampSeconds = 1f;
    [Tooltip("Lead of a scheduled start in DSP blocks.")]
    public float scheduleLeadBlocks = 2f;

    public static FtfUiAudio Current { get; private set; }
    public bool MenuActive { get { return menuOn; } }
    public string LastEvent { get; private set; }
    public float AmbienceOffsetDb { get { return duck.Db + titleFade.Db; } }
    /// <summary>The two option levels (dB): T2 rig-switch duck, T1 title-card fade.</summary>
    public float DuckDb { get { return duck.Db; } }
    public float TitleFadeDb { get { return titleFade.Db; } }

    AudioSource droneSrc;
    bool menuOn, titleOn;
    // AM4 (Lead AM3 condition 6): state-driven, read every frame, so keys 9 / 0 at any moment (title card showing, switch running) bring the beds back to 0 dB
    readonly FtfAudioMath.OptionRamp duck = new FtfAudioMath.OptionRamp(), titleFade = new FtfAudioMath.OptionRamp();
    float written = 0f; bool wrote;
    FtfAudioPlayer P { get { return player != null ? player : FtfAudioPlayer.Current; } }

    void OnEnable()
    {
        Current = this;
        if (switcher != null) switcher.RigChanged += OnRigChanged;
    }
    void OnDisable()
    {
        if (switcher != null) switcher.RigChanged -= OnRigChanged;
        if (Current == this) Current = null;
    }

    /// <summary>A snapshot change is executed by the audio thread at the next DSP block: the `menu` rows carry that time (DSP clock, DECISIONS A15 / AM2 condition 8), so A-MENU measures the cut from the instant it can happen.</summary>
    static double SnapshotStamp() { return FtfAudioEventLog.ClockOfDsp(AudioSettings.dspTime + FtfAudioPlayer.BlockSeconds); }

    double Lead { get { return FtfAudioPlayer.BlockSeconds * scheduleLeadBlocks; } }

    // ------------------------------------------------------------------ notification, texting, title card

    /// <summary>Call in the frame the banner's Show() ran (key F4): the sound starts `scheduleLeadBlocks` (2) DSP blocks later (about 43 ms, A61 / A80), sample accurate, stamped on the DSP clock;
    /// a `frame` row marks the visual frame (AM4).</summary>
    public void OnNotificationShown()
    {
        var pl = P; if (pl == null || notification == null) { LastEvent = "F4: no cue"; return; }
        double t = AudioSettings.dspTime + Lead;
        FtfAudioEventLog.MarkFrame("F4");                                                 // AM4 (A80): frame clock of the visual frame
        FtfAudioEventLog.MarkAt(FtfAudioEventLog.ClockOfDsp(t), "notif", "Show() frame " + Time.frameCount + ", sound scheduled dsp " + t.ToString("0.0000", CultureInfo.InvariantCulture));
        pl.PlayCueScheduled(notification, t, null, "notification");
        LastEvent = "F4: notification";
    }

    /// <summary>The texting window opened or closed (key F6). No sound unless T1 incomingMessageSound is on (then: on open).</summary>
    public void OnTextingChanged(bool open)
    {
        if (open && incomingMessageSound)
        {
            var pl = P; if (pl == null || notification == null) return;
            double t = AudioSettings.dspTime + Lead;
            FtfAudioEventLog.MarkAt(FtfAudioEventLog.ClockOfDsp(t), "ui", "F6 texting opened: message sound (T1 on), scheduled dsp " + t.ToString("0.0000", CultureInfo.InvariantCulture));
            pl.PlayCueScheduled(notification, t, null, "incoming message");
            LastEvent = "F6: message sound (T1)";
        }
        else
        {
            FtfAudioEventLog.Mark("ui", "F6 texting " + (open ? "opened" : "closed") + ": no sound (Ep 1, KS§8)");
            LastEvent = "F6: no sound";
        }
    }

    /// <summary>The title card started or ended (key F5). No sound, no bed change unless T1 titleCardBedFade is on.</summary>
    public void OnTitleCardChanged(bool shown)
    {
        titleOn = shown;                                                 // Update follows the state (AM4): the fade starts on this frame if T1 is on
        FtfAudioEventLog.Mark("ui", "F5 title card " + (shown ? "shown" : "hidden") + (titleCardBedFade ? ": beds fade (T1 on) to " + (shown ? titleCardFadeDb : 0f).ToString("0.#", CultureInfo.InvariantCulture) + " dB" : ": no sound, beds unchanged (KS§6)"));
        LastEvent = "F5: " + (shown ? "title card" : "ended");
    }

    // ------------------------------------------------------------------ menu

    public void PlayHover() { var pl = P; if (pl != null && hover != null) { FtfAudioEventLog.Mark("ui", "menu hover"); pl.PlayCue(hover, null, "menu hover"); LastEvent = "menu hover"; } }
    public void PlayClick() { var pl = P; if (pl != null && click != null) { FtfAudioEventLog.Mark("ui", "menu click"); pl.PlayCue(click, null, "menu click"); LastEvent = "menu click"; } }

    void OnRigChanged(FtfViewpointRig prev, FtfViewpointRig next) { SyncMenu(); }

    /// <summary>Menu wanted = the menu rig is active, or a switch to it is in its black hold (AM4, S§11.3 A-MENU). Called on RigChanged and every Update.</summary>
    void SyncMenu()
    {
        if (menuRig == null || switcher == null) return;
        bool want = switcher.Active == menuRig || (switcher.Pending == menuRig && switcher.Phase == FtfFadeSequencer.Phase.Hold);
        if (want && !menuOn) EnterMenu();
        else if (!want && menuOn) LeaveMenu();
    }

    void EnterMenu()
    {
        menuOn = true;
        var root = FtfAudioRoot.Current;
        FtfAudioEventLog.MarkAt(SnapshotStamp(), "menu", "swap in: Menu snapshot (0 s) + drone");
        if (root != null) root.ApplySnapshot("Menu", 0f, switcher != null && switcher.Active != menuRig ? "black hold before the menu rig" : "menu rig active");
        EnsureDrone();
        if (droneSrc != null)
        {
            droneSrc.volume = Mathf.Min(1f, FtfAudioMath.DbToLin(menuDroneDb));
            droneSrc.mute = FtfAudioStem.Muted(menuDroneGroup);
            droneSrc.Play();
            FtfAudioEventLog.Log("mdrone", menuDrone.name, menuDroneDb, 1f, null, menuDroneGroup, "", "play loop");
        }
        LastEvent = "menu: snapshot Menu + drone";
    }

    /// <summary>The drone's AudioSource, made once (AM4, Lead AM3 condition 5: made lazily in the first EnterMenu, its creation and first routing to the MenuMusic
    /// leaf put the first Menu snapshot cut one DSP block later than the later ones; Start makes it silently, not playing).</summary>
    void EnsureDrone()
    {
        if (droneSrc != null || menuDrone == null) return;
        var root = FtfAudioRoot.Current;
        var go = new GameObject("MenuDrone"); go.transform.SetParent(transform, false);
        droneSrc = go.AddComponent<AudioSource>();
        if (dronePreset != null) dronePreset.Apply(droneSrc);
        droneSrc.outputAudioMixerGroup = root != null ? root.Group(menuDroneGroup) : null;
        droneSrc.clip = menuDrone; droneSrc.loop = true; droneSrc.playOnAwake = false;
        if (menuDrone.loadState == AudioDataLoadState.Unloaded) menuDrone.LoadAudioData();
    }

    void Start() { EnsureDrone(); }

    void LeaveMenu()
    {
        menuOn = false;
        var root = FtfAudioRoot.Current;
        if (droneSrc != null) droneSrc.Stop();
        if (root != null) root.ApplySnapshot("Play", 0f, "menu rig left");
        FtfAudioEventLog.MarkAt(SnapshotStamp(), "menu", "swap out: Play snapshot, drone stopped");
        LastEvent = "menu left: Play";
    }

    // ------------------------------------------------------------------ T2 duck, T1 fade

    void Update()
    {
        SyncMenu();
        // down with the fade out (1 s) and through the hold, back up with the fade in (S§6.1; T2, default 0 dB = nothing happens)
        var ph = switcher != null ? switcher.Phase : FtfFadeSequencer.Phase.Idle;
        bool down = ph == FtfFadeSequencer.Phase.FadeOut || ph == FtfFadeSequencer.Phase.Hold;
        float dt = Time.unscaledDeltaTime;
        duck.Tick(rigSwitchDuckDb < 0f, down, rigSwitchDuckDb, duckRampSeconds, dt);
        titleFade.Tick(titleCardBedFade, titleOn, titleCardFadeDb, titleCardFadeSeconds, dt);
        float total = duck.Db + titleFade.Db;
        var root = FtfAudioRoot.Current;
        if (root != null && root.mixer != null && (Mathf.Abs(total) > 1e-4f || wrote) && Mathf.Abs(total - written) > 1e-4f)
        {
            root.mixer.SetFloat("AmbienceVol", total);                  // S§2.1: the parent carries the exposed volume, the snapshots only touch leaves
            written = total; wrote = Mathf.Abs(total) > 1e-4f;
        }
    }
}
