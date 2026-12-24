// FtfVoicePlayer.cs  -  voice playback (S§7): narration (2D, `Narration2D` preset, Voice/Narration leaf), phone / NPC voice (the phone-to-the-ear case: `Narration2D`
// on Voice/Diegetic; radio / TV would use Diegetic3D), player vocalisations (`Body2D`, Voice/Body). No processing at run time: the chain (HPF, phone band-limit, level)
// is baked into the assets (S§7 "Processing (baked, offline)"); no ducking (Ep 1 never ducks; narration sits 8 LU over the loud bed on its own).
// Subtitles (S§7): FtfSubtitle shown on the clip's start frame, held for clip length + 0.5 s, minimum 3 s (body vocalisations: none). A line that is still playing is
// never restarted (S§6.3). Lines are cycled in order, so a render repeats exactly. Every start is a normal event-log row (+ a `voice` mark with the text).
using System;
using System.Globalization;
using UnityEngine;

[DisallowMultipleComponent]
public class FtfVoicePlayer : MonoBehaviour
{
    [Serializable] public struct Line { public AudioClip clip; [TextArea] public string text; }

    [Header("Wiring")]
    public FtfAudioSourcePreset narrationPreset, bodyPreset;
    public string narrationGroup = "Narration", phoneGroup = "Diegetic", bodyGroup = "Body";
    [Tooltip("Subtitle component of the HUD; found at run time (also inactive) when empty.")]
    public FtfSubtitle subtitle;
    [Header("Lines (our own placeholder wording, S§13 N22 / N23 / N24)")]
    public Line[] narration = new Line[0], phone = new Line[0], body = new Line[0];
    [Header("Levels in dB (calibrated on renders, S§7: narration LUFS-I R_E + 8 +- 2 LU)")]
    public float narrationDb = 0f, phoneDb = 0f, bodyDb = 0f;
    [Tooltip("S§7: held clip length + this, minimum `subtitleMinSeconds`.")]
    public float subtitleExtraSeconds = 0.5f, subtitleMinSeconds = 3f;

    public static FtfVoicePlayer Current { get; private set; }
    public string LastEvent { get; private set; }
    int nN, nP, nB;
    AudioSource sN, sP, sB;

    void OnEnable() { Current = this; }
    void OnDisable() { if (Current == this) Current = null; }

    AudioSource Src(ref AudioSource slot, string name, FtfAudioSourcePreset preset, string group)
    {
        if (slot != null) return slot;
        var go = new GameObject(name); go.transform.SetParent(transform, false);
        slot = go.AddComponent<AudioSource>();
        if (preset != null) preset.Apply(slot);
        var root = FtfAudioRoot.Current; slot.outputAudioMixerGroup = root != null ? root.Group(group) : null;
        slot.playOnAwake = false; slot.loop = false;
        return FtfAudioDevice.Keep(slot);
    }

    /// <summary>S§7 hold time of the subtitle for a clip of `seconds`.</summary>
    public static float SubtitleSeconds(float clipSeconds, float extra = 0.5f, float min = 3f) { return Mathf.Max(min, clipSeconds + extra); }

    bool Play(Line[] lines, ref int next, int index, ref AudioSource slot, string name, FtfAudioSourcePreset preset, string group, float db, bool subtitles, string kind)
    {
        if (lines == null || lines.Length == 0) { LastEvent = kind + ": no lines"; return false; }
        var s = Src(ref slot, name, preset, group);
        if (s.isPlaying) { FtfAudioEventLog.Mark("ignored", kind + ": a line is still playing"); LastEvent = kind + " ignored (playing)"; return false; }
        int i = index >= 0 ? index % lines.Length : next++ % lines.Length;
        var l = lines[i]; if (l.clip == null) return false;
        s.clip = l.clip; s.volume = Mathf.Min(1f, FtfAudioMath.DbToLin(db)); s.pitch = 1f;
        s.mute = FtfAudioStem.Muted(group);
        s.Play();
        if (FtfAudioEventLog.Active)      // AM4c RB-6
        FtfAudioEventLog.Log("voice_" + kind, l.clip.name, db, 1f, null, group, "", "line " + i + (string.IsNullOrEmpty(l.text) ? "" : ": " + l.text));
        if (subtitles && !string.IsNullOrEmpty(l.text))
        {
            var sub = subtitle != null ? subtitle : FindFirstObjectByType<FtfSubtitle>(FindObjectsInactive.Include);
            if (sub != null) { sub.Show(l.text, SubtitleSeconds(l.clip.length, subtitleExtraSeconds, subtitleMinSeconds)); }
        }
        LastEvent = kind + ": " + l.clip.name;
        return true;
    }

    /// <summary>Narration line (index &lt; 0: the next one in order): 2D, Voice/Narration, subtitle.</summary>
    public bool PlayNarration(int index = -1) { return Play(narration, ref nN, index, ref sN, "Narration", narrationPreset, narrationGroup, narrationDb, true, "narration"); }
    /// <summary>Phone line: `Narration2D` on Voice/Diegetic, subtitle.</summary>
    public bool PlayPhone(int index = -1) { return Play(phone, ref nP, index, ref sP, "Phone", narrationPreset, phoneGroup, phoneDb, true, "phone"); }
    /// <summary>Player vocalisation: `Body2D`, Voice/Body, no subtitle.</summary>
    public bool PlayBody(int index = -1) { return Play(body, ref nB, index, ref sB, "Body", bodyPreset, bodyGroup, bodyDb, false, "body"); }
}
