// FtfAmbienceProfile.cs  -  the ambience of one time of day (S§4.2): bed, night drone, room hum, cars, alarm clock and the numbers that
// belong to them. One asset per scene (FtfAmbience_Evening / _Night, built by FtfAudioPresetBuilder). The levels are plain serialised
// dB values: the audio renders calibrate them against the S§0 anchor (S§11.3), nothing else reads them.
using UnityEngine;

[CreateAssetMenu(menuName = "FtfAudio/Ambience Profile", fileName = "FtfAmbience_New")]
public class FtfAmbienceProfile : ScriptableObject
{
    [Header("2D bed (S§4.2, Bed2D)")]
    public AudioClip bed;
    [Tooltip("Level in the loud zone, dB (volume = 10^(dB/20)). Evening R_E, night R_N after calibration.")]
    public float bedLoudDb = -7.1f;
    [Tooltip("Quiet zone offset in dB: evening -12.0, night -14.0 (S§4.2, KS§4.2).")]
    public float quietOffsetDb = FtfAudioMath.QuietOffsetEveningDb;
    [Tooltip("Level change ramp, linear in dB (S§4.2: 0.75 s).")]
    public float rampSeconds = FtfAudioMath.BedRampSeconds;
    [Tooltip("Fade-in of the bed, linear in dB from -40 dB, silent before the start (S§4.2: 3.0 s).")]
    public float fadeInSeconds = 3f;
    [Tooltip("Seconds after scene load the bed starts: evening 0, night 5.5 (S§4.2, KS§4.3).")]
    public float bedStartDelay = 0f;

    [Header("Night opening drone (S§4.2, Underscore); empty clip = none (evening)")]
    public AudioClip drone;
    public float droneDb = -14.6f;
    [Tooltip("World position of the drone source: the house centre (S§4.2). Used when the FtfAmbienceController has no droneAnchor (AM4c RB-5; Look Lab data).")]
    public Vector3 dronePosition = new Vector3(8.2f, 1.5f, 2.2f);

    [Header("Room hum (S§4.2, RoomHum3D)")]
    public AudioClip hum;
    [Tooltip("Level at the minimum distance, dB: evening -13.1, night -18.2 (initial values, calibrated by render).")]
    public float humDb = -13.1f;

    [Header("Cars (S§4.4, Vehicle3D); evening only")]
    public bool carsEnabled = false;
    public AudioClip carClip;
    public float carDb = -0.6f;
    public int carSeed = 4401;

    [Header("Alarm clock (S§4.2, key R, Prop3D)")]
    public AudioClip alarmClip;
    [Tooltip("Cue holding the 'alarm off' click (FtfAudioPresetBuilder).")]
    public FtfAudioCue alarmOffCue;
    public float alarmMaxDb = 0f;
    [Tooltip("Amplitude fade 0 -> max, linear (S§4.2: 15 s).")]
    public float alarmFadeSeconds = FtfAudioMath.AlarmFadeSeconds;

    [Header("Footsteps (S§5.5, FtfFootsteps)")]
    [Tooltip("Base level of the step set in dB, calibrated by the AM2 render so the median step window reads R_E - 4.4 LU (S§5.5); same in both profiles.")]
    public float stepBaseDb = 0f;
    [Tooltip("Time-of-day step gain in dB: evening 0, night -10.4 (S§5.5: Ep 1 0.9 vs 0.272, KS§2.2). Sprint uses the same gain.")]
    public float stepGainDb = 0f;

    [Header("Mixer leaves by name (S§2.1)")]
    public string bedsGroup = "Beds";
    public string underscoreGroup = "Underscore";
    public string positionalGroup = "Positional";
    public string propsGroup = "Props";
}
