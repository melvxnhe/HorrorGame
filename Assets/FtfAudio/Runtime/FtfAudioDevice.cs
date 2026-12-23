// FtfAudioDevice.cs  -  the sound goes on when the output device changes in the middle of the game (headphones plugged in or pulled out, another default
// device, another sample rate; R3F-2). Unity then builds its audio system anew: every AudioSource stops, also a loop that was started once and that
// nobody looks at again, a scheduled start is lost, the mixer is back at its start snapshot and the DSP clock may begin at 0.
//   * Whoever makes a source that has to go on calls Keep(source) once (beds, room hum, menu drone, loops of the traffic and the station, the pools).
//     A source whose owner tests isPlaying in every frame needs nothing.
//   * FtfAudioRoot notes in LateUpdate which of them play and where, and passes the event of AudioSettings on. The ones that played go on at the same
//     place, a scheduled one starts after the time that was left.
//   * `Changed` tells who keeps DSP times or mixer values by how many seconds the DSP clock has moved.
using System;
using System.Collections.Generic;
using UnityEngine;

public static class FtfAudioDevice
{
    struct Voice { public AudioSource src; public bool playing; public float time; public double due; }
    static readonly List<Voice> voices = new List<Voice>(64);
    static double lastDsp;

    /// <summary>The audio system was built anew. The argument is what has to be added to a DSP time noted before (0 when the clock went on).</summary>
    public static event Action<double> Changed;

    /// <summary>How many sources are kept, and how often the device has changed (tests).</summary>
    public static int Kept { get { return voices.Count; } }
    public static int Changes { get; private set; }

    static int IndexOf(AudioSource s) { for (int i = 0; i < voices.Count; i++) if (ReferenceEquals(voices[i].src, s)) return i; return -1; }

    /// <summary>`s` goes on after a change of the device if it was playing then. Once per source; a destroyed one is forgotten by itself.</summary>
    public static AudioSource Keep(AudioSource s)
    {
        if (s != null && IndexOf(s) < 0) voices.Add(new Voice { src = s, due = -1.0 });
        return s;
    }

    /// <summary>A kept source was started with PlayScheduled(dsp); -1 = with Play().</summary>
    public static void Due(AudioSource s, double dsp)
    {
        int i = IndexOf(s); if (i < 0) return;
        var v = voices[i]; v.due = dsp; voices[i] = v;
    }

    /// <summary>End of a frame: what plays now, and where. No allocation.</summary>
    public static void Note()
    {
        lastDsp = AudioSettings.dspTime;
        if (AudioListener.pause) return;                                                 // as it was when the pause began
        for (int i = voices.Count - 1; i >= 0; i--)
        {
            var v = voices[i];
            if (v.src == null) { voices[i] = voices[voices.Count - 1]; voices.RemoveAt(voices.Count - 1); continue; }
            v.playing = v.src.isPlaying; if (v.playing) v.time = v.src.time;
            voices[i] = v;
        }
    }

    /// <summary>AudioSettings.OnAudioConfigurationChanged: mixer first, then who keeps DSP times, then the sources.</summary>
    public static void OnChanged(bool deviceWasChanged)
    {
        double now = AudioSettings.dspTime, before = lastDsp, shift = now < before ? now - before : 0.0;
        lastDsp = now; Changes++;
        var root = FtfAudioRoot.Current; if (root != null) root.ApplyAgain();
        var h = Changed; if (h != null) h(shift);
        for (int i = 0; i < voices.Count; i++)
        {
            var v = voices[i];
            if (v.src == null || !v.playing) continue;
            bool ahead = v.due > before; if (v.due >= 0.0) { v.due += shift; voices[i] = v; }
            if (!v.src.isActiveAndEnabled || v.src.clip == null) continue;
            if (ahead) { v.src.Stop(); v.src.PlayScheduled(v.due); continue; }
            if (!v.src.isPlaying) v.src.Play();
            if (v.time < v.src.clip.length) v.src.time = v.time;
        }
        Debug.Log("FtfAudioDevice: " + (deviceWasChanged ? "the output device has changed" : "audio settings were reset") + ", sounds go on (DSP clock " + shift.ToString("0.0", System.Globalization.CultureInfo.InvariantCulture) + " s)");
    }
}
