// FtfAudioCue.cs  -  a sound event: clip choices, mixer leaf, source preset, level and the S§5.4 randomisation (pitch jitter, gain
// jitter in dB, no immediate repeat). Played by FtfAudioPlayer, which owns the seeded RNG so renders repeat.
using UnityEngine;
using UnityEngine.Audio;

[CreateAssetMenu(menuName = "FtfAudio/Cue", fileName = "FtfCue_New")]
public class FtfAudioCue : ScriptableObject
{
    public AudioClip[] clips = new AudioClip[0];
    [Tooltip("Mixer leaf the cue plays through (S§2.1).")]
    public AudioMixerGroup group;
    public FtfAudioSourcePreset preset;
    [Tooltip("Cue level in dB (volume = 10^(dB/20), capped at 1 by the AudioSource).")]
    public float gainDb = 0f;
    [Tooltip("Pitch jitter range (S§5.4: 0.97-1.03 for steps); 1/1 = none.")]
    public Vector2 pitchRange = new Vector2(1f, 1f);
    [Tooltip("Gain jitter range in dB, added to gainDb (S§5.4: -1..+1 for steps); 0/0 = none.")]
    public Vector2 gainJitterDb = Vector2.zero;
    [Tooltip("S§5.4: never the same clip twice in a row.")]
    public bool noRepeat = true;
    [Tooltip("Ep 1 exact mode (S§5.4, key 8): repeats allowed. Unused until AM2; the player reads it as `allowRepeat`.")]
    public bool ep1Exact = false;

    /// <summary>Index of the clip to play from a uniform draw (S§5.4), -1 if there are no clips.</summary>
    public int Pick(int last, double u) { return FtfAudioMath.PickNoRepeat(clips != null ? clips.Length : 0, last, u, ep1Exact || !noRepeat); }
}
