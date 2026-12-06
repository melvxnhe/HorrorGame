// FtfFootstepSet.cs  -  the clips of one surface (S§5.3): a surface name ("Wood", "Carpet", "Grass", "Paving") and its clips
// (>= 5, 8 preferred). Built by FtfAudioPresetBuilder from Audio/Foley/Footsteps/<Surface>/. The surface name goes to the event log.
using UnityEngine;

[CreateAssetMenu(menuName = "FtfAudio/Footstep Set", fileName = "FtfSteps_New")]
public class FtfFootstepSet : ScriptableObject
{
    [Tooltip("Surface name written to the event log (S§5.3): Wood, Carpet, Grass, Paving.")]
    public string surface = "Wood";
    public AudioClip[] clips = new AudioClip[0];
}
