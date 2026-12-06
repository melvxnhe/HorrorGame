// FtfAudioEventLog.cs  -  CSV log of every cue played (S§1, S§11.1): t, frame, cue, clip, gainDb, pitch, position, group, surface, plus
// listener position, bob phase and speed when known. `t` is the render clock (rendered samples / sample rate, review B-18) while an
// FtfAudioRenderCapture runs, else Time.time. Off unless Begin() was called; logging costs nothing when off.
using System;
using System.Globalization;
using System.IO;
using System.Text;
using UnityEngine;

public static class FtfAudioEventLog
{
    static StreamWriter w;
    static readonly StringBuilder sb = new StringBuilder(256);
    /// <summary>Clock source; FtfAudioRenderCapture sets it to its render clock while it runs.</summary>
    public static Func<double> Clock;
    /// <summary>Optional context the demo can fill (listener position, bob phase, speed) - read at every Log call.</summary>
    public static Func<Vector3> ListenerPosition;
    public static Func<float> BobPhase, Speed;
    /// <summary>Maps a DSP time (AudioSettings.dspTime) to the log clock; set by FtfAudioRenderCapture in tap mode. Null: the log clock is Now.
    /// A sound started with PlayScheduled is stamped with its DSP start time through this (AM3d, DECISIONS A15 / AM2 condition 8).</summary>
    public static Func<double, double> DspToClock;
    /// <summary>Log clock of a DSP time (Now when no mapping exists).</summary>
    public static double ClockOfDsp(double dsp) { return DspToClock != null ? DspToClock(dsp) : Now; }

    public static bool Active { get { return w != null; } }
    public static double Now { get { return Clock != null ? Clock() : Time.time; } }

    public const string Header = "t,frame,cue,clip,gainDb,pitch,x,y,z,group,surface,lx,ly,lz,bobPhase,speed,note";

    public static void Begin(string path)
    {
        End();
        var dir = Path.GetDirectoryName(path);
        if (!string.IsNullOrEmpty(dir)) Directory.CreateDirectory(dir);
        w = new StreamWriter(path, false, new UTF8Encoding(false));
        w.WriteLine(Header);
    }

    public static void End()
    {
        if (w != null) { w.Flush(); w.Close(); w = null; }
    }

    static string F(double v) { return v.ToString("0.#####", CultureInfo.InvariantCulture); }
    static string Q(string s) { return string.IsNullOrEmpty(s) ? "" : (s.IndexOfAny(new[] { ',', '"' }) >= 0 ? "\"" + s.Replace("\"", "\"\"") + "\"" : s); }

    /// <summary>One row. position: world position (null = 2D). note: free text (e.g. "snapshot PreScare").</summary>
    public static void Log(string cue, string clip, float gainDb, float pitch, Vector3? position, string group, string surface, string note = null)
    {
        LogAt(Now, cue, clip, gainDb, pitch, position, group, surface, note);
    }

    /// <summary>Same row with an explicit log time `t` (e.g. ClockOfDsp(start) of a scheduled sound).</summary>
    public static void LogAt(double t, string cue, string clip, float gainDb, float pitch, Vector3? position, string group, string surface, string note = null)
    {
        if (w == null) return;
        sb.Length = 0;
        sb.Append(F(t)).Append(',').Append(Time.frameCount).Append(',').Append(Q(cue)).Append(',').Append(Q(clip)).Append(',')
          .Append(F(gainDb)).Append(',').Append(F(pitch)).Append(',');
        if (position.HasValue) sb.Append(F(position.Value.x)).Append(',').Append(F(position.Value.y)).Append(',').Append(F(position.Value.z)).Append(',');
        else sb.Append(",,,");
        sb.Append(Q(group)).Append(',').Append(Q(surface)).Append(',');
        if (ListenerPosition != null) { var l = ListenerPosition(); sb.Append(F(l.x)).Append(',').Append(F(l.y)).Append(',').Append(F(l.z)).Append(','); }
        else sb.Append(",,,");
        sb.Append(BobPhase != null ? F(BobPhase()) : "").Append(',').Append(Speed != null ? F(Speed()) : "").Append(',').Append(Q(note));
        w.WriteLine(sb.ToString());
    }

    /// <summary>A marker row (key press, snapshot, rig swap): cue = name, note = details.</summary>
    public static void Mark(string name, string note = null) { Log(name, "", 0f, 1f, null, "", "", note); }

    /// <summary>AM4 (Lead AM3 condition 4, DECISIONS A80): a `frame` row on the frame clock (Now) of the frame that shows a visual, written next to the
    /// DSP-stamped row of its scheduled sound, so the checker can print both start minus stamp and start minus visual frame. `what` names the visual (X, F4).</summary>
    public static void MarkFrame(string what) { Mark("frame", what + " visual frame " + Time.frameCount); }

    /// <summary>A marker row stamped at an explicit log time (the DSP start of a scheduled sound).</summary>
    public static void MarkAt(double t, string name, string note = null) { LogAt(t, name, "", 0f, 1f, null, "", "", note); }
}
