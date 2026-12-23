// FtfStingDirector.cs  -  the stingers and scare events of S§6 (Look Lab keys K, Y, U, X call the public Press* / SetDeath methods; the package never reads keys).
//   * Big sting with pre-dip (Ep 1 exit-door scare, KS§5.2; S§2.2 / S§6.1 key K): the `PreScare` snapshot now (0.02 s hard cut of Beds, Underscore,
//     Positional, Located3D), the big sting (FtfSting_Big_Layered: Big_01 + Big_02 layered, AM4 / A58 correction) scheduled at t_K + 4.5 s on the DSP clock, restore to `Play` over 2.0 s
//     10 s after the sting onset, or at once (2.0 s) when K is pressed again, which also cancels a sting that has not started.
//   * Soft sting (key Y): evening FtfSting_Soft (tonal swell), night FtfSting_LowHit (S§6.1).
//   * Located 3D event (key U): at `locatedEmitter` outside the hall window; evening FtfDog_Distant_01, night FtfEvent_WindowKnock then FtfEvent_GlassBreak
//     (S§6.1); optional doorbell repeat (S§6.3: first +10 s, then every 12-23 s integer-uniform), OFF in the Look Lab.
//   * Death stack (key X, KS§5.3): `Death` snapshot + heartbeat on the same frame as the visual death stack (the heartbeat's first beat is the audio onset), the glitch layer staggered 1.5 s later (`glitchDelay`, A62, S§2.1); restore (2.0 s) when it is cleared.
// S§6.3: a sting that is still playing (or scheduled) is never restarted; a second press while it plays is ignored and logged.
// Starts that must meet 20 ms (A-X) use AudioSource.PlayScheduled `scheduleLeadBlocks` (2) DSP blocks ahead, about 43 ms (FtfAudioPlayer.PlayCueScheduled; A61 / A80) and are stamped on the DSP clock
// (DECISIONS A15, AM2 condition 8). Every event is written to FtfAudioEventLog (marks `prescare`, `snapshot`, `death`, `located`, plus the cue rows).
using System;
using System.Globalization;
using UnityEngine;

[DisallowMultipleComponent]
public class FtfStingDirector : MonoBehaviour
{
    [Header("Wiring")]
    public FtfAudioPlayer player;
    [Tooltip("Evening / night variant of Y and U (S§6.1).")]
    public bool night;
    [Tooltip("Where the located events (U) sound: outside the hall window (S§10.1 LocatedEmitter).")]
    public Transform locatedEmitter;
    [Header("Cues")]
    public FtfAudioCue bigSting, softSting, lowHit, dogDistant, windowKnock, glassBreak, doorbell, glitch, heartbeat;
    [Header("S§2.2 / S§6.1 timing")]
    public float preScareSeconds = 0.02f;
    [Tooltip("K: sting at t_K + this (S§6.1: median of Ep 1/3/4 quiet before the scare, 3.9 / 4.5 / 5.7 s).")]
    public float preDipSeconds = 4.5f;
    [Tooltip("K: restore 10 s after the sting onset (S§2.2, Look Lab only).")]
    public float restoreAfterSeconds = 10f;
    public float restoreSeconds = 2f;
    public float deathSnapshotSeconds = 0.02f;
    [Tooltip("Night U: the glass breaks this long after the knock.")]
    public float knockToGlassSeconds = 2.5f;
    [Tooltip("Lead of a scheduled start in DSP blocks (2 blocks = 43 ms: the stamp of the row is the scheduled time and the start is sample accurate; one block was eaten by the main thread in about a third of the presses, measured +25 ms late on the death stack).")]
    public float scheduleLeadBlocks = 2f;
    [Header("Doorbell repeat (S§6.3, off in the Look Lab)")]
    public bool doorbellRepeat = false;
    public int doorbellSeed = 5101;
    /// <summary>The glitch layer of the death stack starts this long after the heartbeat's first beat, which is the sample-accurate onset of the stack (the glitch asset is a swell that stays under -50 dBFS for 0.84 s)
    /// (S§2.1 "stings that start together are staggered": coincident peaks of the two layers went to +2 dBTP; 1.5 s measured -1.34 dBTP, M max -10.7 on the summed assets).</summary>
    public float glitchDelay = 1.5f;

    public enum KPhase { Idle, Dip, Sting }
    public KPhase K { get { return kPhase; } }
    public bool DeathOn { get { return death; } }
    public string LastEvent { get; private set; }
    public int Presses { get; private set; }

    KPhase kPhase = KPhase.Idle;
    double kDspPress, kDspSting;
    FtfAudioPlayer.Handle hK, hY, hU1, hU2, hGlitch, hHeart;
    bool death;
    double knockAt = -1, doorAt = -1; System.Random drng;
    static string F(double v) { return v.ToString("0.###", CultureInfo.InvariantCulture); }
    FtfAudioPlayer P { get { return player != null ? player : FtfAudioPlayer.Current; } }
    double Lead { get { return FtfAudioPlayer.BlockSeconds * scheduleLeadBlocks; } }

    void OnEnable() { FtfAudioDevice.Changed += OnDevice; }
    void OnDisable() { FtfAudioDevice.Changed -= OnDevice; }
    void OnDevice(double shift)                                                          // a new DSP clock: the same times on it
    {
        kDspPress += shift; kDspSting += shift;
        if (knockAt >= 0) knockAt += shift; if (doorAt >= 0) doorAt += shift;
    }

    void Note(string s) { LastEvent = s; }

    bool Busy(FtfAudioPlayer.Handle h, string what)
    {
        if (!h.IsPlaying) return false;
        FtfAudioEventLog.Mark("ignored", what + ": still playing (S§6.3: a playing sting is never restarted)");
        Note(what + " ignored (still playing)");
        return true;
    }

    // ------------------------------------------------------------------ K (S§6.1, S§2.2)

    /// <summary>Key K: PreScare now, sting at +4.5 s, restore 10 s after the sting; pressed again: restore now.</summary>
    public void PressBigSting()
    {
        Presses++;
        var root = FtfAudioRoot.Current; var pl = P;
        if (kPhase != KPhase.Idle) { RestoreFromK("K pressed again"); return; }
        if (death) { Note("K ignored (death stack on)"); return; }
        if (root == null || pl == null || bigSting == null) { Note("K: no mixer / player / cue"); return; }
        kDspPress = AudioSettings.dspTime;
        // S§11.3 A-PRE: the sting starts preDipSeconds after the CUT (onset - cut = 4.5 +- 0.05 s). dspTime is the start of a block at or before the
        // press and the PreScare snapshot lands about one DSP block later (the same rule as FtfUiAudio.SnapshotStamp), so the sting is counted from
        // that block: kDspPress + one block + 4.5 s (AM4; before it, onset - cut measured 4.44-4.49 s, DECISIONS A86).
        kDspSting = kDspPress + FtfAudioPlayer.BlockSeconds + preDipSeconds;
        root.ApplySnapshot("PreScare", preScareSeconds, "key K");
        FtfAudioEventLog.Mark("prescare", "K: sting scheduled at t_K + " + F(preDipSeconds) + " s, dsp " + kDspSting.ToString("0.0000", CultureInfo.InvariantCulture));
        hK = pl.PlayCueScheduled(bigSting, kDspSting, null, "big sting at t_K + " + F(preDipSeconds) + " s");
        kPhase = KPhase.Dip;
        Note("K: PreScare, sting in " + F(preDipSeconds) + " s");
    }

    void RestoreFromK(string why)
    {
        hK.Stop();
        var root = FtfAudioRoot.Current;
        if (root != null) root.ApplySnapshot("Play", restoreSeconds, why);
        kPhase = KPhase.Idle;
        Note("K: restored (" + why + ")");
    }

    // ------------------------------------------------------------------ Y (S§6.1)

    /// <summary>Key Y: evening FtfSting_Soft, night FtfSting_LowHit (window-stare hit).</summary>
    public void PressSoftSting()
    {
        Presses++;
        var pl = P; var cue = night ? lowHit : softSting;
        if (pl == null || cue == null) { Note("Y: no player / cue"); return; }
        if (Busy(hY, "Y")) return;
        FtfAudioEventLog.Mark("sting", "Y " + (night ? "low hit (night)" : "soft sting (evening)"));
        hY = pl.PlayCue(cue, null, "key Y");
        Note("Y: " + cue.name);
    }

    // ------------------------------------------------------------------ U (S§6.1, S§6.3)

    /// <summary>Key U: located 3D event at the emitter (evening: distant dog; night: window knock, then glass).</summary>
    public void PressLocated()
    {
        Presses++;
        var pl = P; if (pl == null) { Note("U: no player"); return; }
        Vector3 at = locatedEmitter != null ? locatedEmitter.position : Vector3.zero;
        var first = doorbellRepeat && doorbell != null ? doorbell : (night ? windowKnock : dogDistant);
        if (first == null) { Note("U: no cue"); return; }
        if (Busy(hU1, "U") || Busy(hU2, "U")) return;
        FtfAudioEventLog.Mark("located", "U " + (night ? "night" : "evening") + " at " + at.ToString("F2"));
        hU1 = pl.PlayCue(first, at, "key U");
        Note("U: " + first.name);
        if (doorbellRepeat && doorbell != null)
        {
            if (drng == null) drng = new System.Random(doorbellSeed);
            doorAt = AudioSettings.dspTime + 10.0;                                       // S§6.3: first repeat +10 s
        }
        else if (night && glassBreak != null) knockAt = AudioSettings.dspTime + knockToGlassSeconds;
    }

    // ------------------------------------------------------------------ X (S§6.1, KS§5.3)

    /// <summary>The death stack went on / off (call it in the same frame as the visual stack): Death snapshot + glitch + heartbeat, restore on clear.</summary>
    public void SetDeath(bool on)
    {
        if (on == death) return;
        var root = FtfAudioRoot.Current; var pl = P;
        death = on;
        if (on)
        {
            if (kPhase != KPhase.Idle) { hK.Stop(); kPhase = KPhase.Idle; }
            double t = AudioSettings.dspTime + Lead;
            if (root != null) root.ApplySnapshot("Death", deathSnapshotSeconds, "death stack on");
            // the stamp of the `death` row is the DSP start of the layers (A-X compares the onset with it; DECISIONS A15 / AM2 condition 8);
            // the `frame` row is the frame clock of the visual frame (AM4, A80: the checker also prints start minus visual frame)
            FtfAudioEventLog.MarkFrame("X");
            FtfAudioEventLog.MarkAt(FtfAudioEventLog.ClockOfDsp(t), "death", "on: Death snapshot, glitch + heartbeat scheduled dsp " + t.ToString("0.0000", CultureInfo.InvariantCulture) + " (visual frame " + Time.frameCount + ")");
            if (pl != null)
            {
                hGlitch = pl.PlayCueScheduled(glitch, t + glitchDelay, null, "death stack, glitch swell " + F(glitchDelay) + " s after the heartbeat");
                hHeart = pl.PlayCueScheduled(heartbeat, t, null, "death stack");
            }
            Note("X: Death snapshot + glitch + heartbeat");
        }
        else
        {
            hGlitch.Stop(); hHeart.Stop();
            if (root != null) root.ApplySnapshot("Play", restoreSeconds, "death stack cleared");
            FtfAudioEventLog.Mark("death", "off: restore over " + F(restoreSeconds) + " s");
            Note("X: cleared, restored");
        }
    }

    // ------------------------------------------------------------------ time

    void Update()
    {
        double now = AudioSettings.dspTime;
        if (kPhase == KPhase.Dip && now >= kDspSting) { kPhase = KPhase.Sting; Note("K: sting playing"); }
        if (kPhase != KPhase.Idle && now >= kDspSting + restoreAfterSeconds) RestoreFromK("10 s after the sting");
        if (knockAt >= 0 && now >= knockAt)
        {
            knockAt = -1;
            var pl = P; Vector3 at = locatedEmitter != null ? locatedEmitter.position : Vector3.zero;
            if (pl != null && glassBreak != null) hU2 = pl.PlayCue(glassBreak, at, "after the knock");
        }
        if (doorbellRepeat && doorAt >= 0 && now >= doorAt)
        {
            var pl = P; Vector3 at = locatedEmitter != null ? locatedEmitter.position : Vector3.zero;
            if (pl != null && doorbell != null) hU1 = pl.PlayCue(doorbell, at, "doorbell repeat");
            if (drng == null) drng = new System.Random(doorbellSeed);
            doorAt = now + drng.Next(12, 24);                                           // integer-uniform 12-23 s (S§6.3)
        }
        if (!doorbellRepeat) doorAt = -1;
    }
}
