// FtfAudioRoot.cs  -  one per scene: holds the FtfAudioMixer reference for everything audio in the scene (cues, ambience, captures and the
// calibration find it here, so the mixer is part of every build that contains the scene) and applies the `Play` snapshot at scene load:
// the mixer state survives LoadScene, so a scene left in `Death` or `Menu` would otherwise start muted (S§2.2, review B-15).
using UnityEngine;
using UnityEngine.Audio;

[DisallowMultipleComponent]
[DefaultExecutionOrder(-9000)]
public class FtfAudioRoot : MonoBehaviour
{
    [Tooltip("Assets/FtfAudio/Mixer/FtfAudioMixer.mixer (S§2).")]
    public AudioMixer mixer;
    [Tooltip("Snapshot applied at scene load (S§2.2).")]
    public string startSnapshot = "Play";

    public static FtfAudioRoot Current { get; private set; }

    /// <summary>Name of the snapshot last applied by this root (F1 panel, event log); the start snapshot after Awake.</summary>
    public string ActiveSnapshot { get; private set; }

    void OnEnable() { Current = this; }
    void OnDisable() { if (Current == this) Current = null; }

    void Awake()
    {
        if (mixer == null) return;
        var s = mixer.FindSnapshot(startSnapshot);
        if (s != null) { s.TransitionTo(0f); ActiveSnapshot = startSnapshot; }
    }

    /// <summary>Transition to the snapshot `name` over `seconds` (S§2.2: PreScare / Death 0.02 s, Menu 0 s, restore 2.0 s). Records ActiveSnapshot (F1 panel)
    /// and writes a `snapshot` row to the event log. False when there is no mixer or no such snapshot.</summary>
    public bool ApplySnapshot(string name, float seconds, string why = null)
    {
        if (mixer == null) return false;
        var s = mixer.FindSnapshot(name);
        if (s == null) return false;
        s.TransitionTo(Mathf.Max(0f, seconds));
        ActiveSnapshot = name;
        FtfAudioEventLog.Mark("snapshot", name + " over " + seconds.ToString("0.###", System.Globalization.CultureInfo.InvariantCulture) + " s" + (why != null ? " (" + why + ")" : ""));
        return true;
    }

    /// <summary>First mixer group whose name matches (e.g. "Beds"), or null.</summary>
    public AudioMixerGroup Group(string name)
    {
        if (mixer == null) return null;
        var g = mixer.FindMatchingGroups(name);
        foreach (var x in g) if (x.name == name) return x;
        return g.Length > 0 ? g[0] : null;
    }
}
