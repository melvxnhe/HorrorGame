// FtfAudioStem.cs  -  package-level stem filter for stem renders (S§11.1 review B-03; AM2 Lead condition 2, AM3).
// A stem render keeps one mixer leaf audible ("Beds", "Positional", "Footsteps", ...). The render host (LookLab capture) sets `Only`; sources that
// start inside someone else's LateUpdate (FtfFootsteps plays from FtfHeadBob.Stepped) ask `Muted(group)` BEFORE Play() and start muted, so they
// never sound for a frame on another stem. FtfAudio does not know who sets it; null = no filter (the game).
public static class FtfAudioStem
{
    /// <summary>The leaf that stays audible in a stem render; null or empty = every leaf.</summary>
    public static string Only;

    /// <summary>True when a source of mixer leaf `group` must be silent in the running stem render.</summary>
    public static bool Muted(string group) { return !string.IsNullOrEmpty(Only) && group != Only; }
}
