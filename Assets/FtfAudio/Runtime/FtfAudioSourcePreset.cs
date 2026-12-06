// FtfAudioSourcePreset.cs  -  one AudioSource configuration per sound category (S§3 table): spatial blend, rolloff, min/max distance,
// spread, Doppler, priority. Volume comes from the profile or cue, not from here (S§3 "volume" column), so `volume` is the preset's
// default multiplier (1). Every preset: spatialize false (no spatializer plugin, F§1), bypass effects / listener effects / reverb zones
// false, reverbZoneMix 1 (S§3 footer). Values live in FtfAudioPresetBuilder (Editor) as constants with their S§3 basis.
using UnityEngine;

[CreateAssetMenu(menuName = "FtfAudio/Source Preset", fileName = "FtfSource_New")]
public class FtfAudioSourcePreset : ScriptableObject
{
    [Range(0f, 1f)] public float spatialBlend = 0f;
    public AudioRolloffMode rolloff = AudioRolloffMode.Logarithmic;
    public float minDistance = 1f;
    public float maxDistance = 500f;
    [Range(0f, 360f)] public float spread = 0f;
    [Range(0f, 5f)] public float dopplerLevel = 0f;
    [Range(0, 256)] public int priority = 128;
    [Tooltip("Default volume multiplier (S§3: the level comes from the profile or cue).")]
    [Range(0f, 1f)] public float volume = 1f;
    [Tooltip("S§3 UI2D only: sounds keep playing while AudioListener.pause is set.")]
    public bool ignoreListenerPause = false;

    /// <summary>Writes this preset to `s` (S§3). Does not touch the clip, loop, mixer group or volume other than the default.</summary>
    public void Apply(AudioSource s)
    {
        s.spatialBlend = spatialBlend;
        s.rolloffMode = rolloff;
        s.minDistance = minDistance;
        s.maxDistance = maxDistance;
        s.spread = spread;
        s.dopplerLevel = dopplerLevel;
        s.priority = priority;
        s.volume = volume;
        s.pitch = 1f;
        s.panStereo = 0f;
        s.ignoreListenerPause = ignoreListenerPause;
        s.spatialize = false;                 // S§3: no spatializer plugin
        s.bypassEffects = false; s.bypassListenerEffects = false; s.bypassReverbZones = false;
        s.reverbZoneMix = 1f;                 // S§3: no reverb zones exist
        s.playOnAwake = false;
    }
}
