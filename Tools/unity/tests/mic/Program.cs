// A-MIC unit tests (S§11.3) of the microphone logic (Assets/FtfAudio/Runtime/FtfMicCore.cs + FtfAudioMath.cs) on synthetic buffers: a fake device stands in
// for UnityEngine.Microphone (the container has no microphone, S§14 R4). Each Check prints "CHECK A-MIC <name>: PASS|FAIL actual"; exit 0 = all pass.
// Items of S§11.3 A-MIC: -9.9 dBFS fires, -10.1 does not; meter at -20 dBFS = 0.429; 0 -> 1 in 0.667 s; a peak just before the ring wrap is found;
// a hitch > 0.5 s re-syncs without a false trigger; no device -> Unavailable, no exception; Inject(-5) fires once. Plus the S§8.2 fixes 1-6.
using System;
using System.Collections.Generic;
using System.Globalization;

sealed class FakeMic : IFtfMicDevice
{
    public int count = 1; public bool startOk = true, recording = true, throwOnPoll; public int frames = 48000, channels = 1, capsLo, capsHi;
    public float[] data; public int pos;
    public readonly List<string> names = new List<string>(); public bool logNames = true;   // the name log is the fake's only allocation; off in the allocation test
    public int starts, ends, reads; public int lastFreq;
    public int DeviceCount { get { return count; } }
    public int ClampFrequency(string d, int wanted) { if (logNames) names.Add(d); return capsLo == 0 && capsHi == 0 ? wanted : Math.Max(capsLo, Math.Min(capsHi, wanted)); }
    public bool Start(string d, int lengthSec, int f, out int rf, out int ch)
    {
        if (logNames) names.Add(d); starts++; lastFreq = f;
        rf = startOk ? frames : 0; ch = channels;
        if (startOk) { data = new float[frames * channels]; pos = 0; recording = true; }
        return startOk;
    }
    public bool IsRecording(string d) { if (logNames) names.Add(d); if (throwOnPoll) throw new InvalidOperationException("device gone"); return recording; }
    public int GetPosition(string d) { if (logNames) names.Add(d); return pos; }
    public bool Read(float[] dest, int start, int n) { reads++; Array.Copy(data, start * channels, dest, start * channels, n * channels); return true; }
    public void End(string d) { if (logNames) names.Add(d); ends++; recording = false; }
    /// <summary>Appends n frames of value v (ring wrap), as a recording device would.</summary>
    public void Write(int n, float v) { for (int i = 0; i < n; i++) { for (int c = 0; c < channels; c++) data[pos * channels + c] = v; pos = (pos + 1) % frames; } }
    public void WriteAt(int frame, float v) { for (int c = 0; c < channels; c++) data[frame * channels + c] = v; }
}

/// <summary>AM4 (after Lead AM3 mictest/Lead.cs): real time advances by dt, the write position moves only in whole chunks of `chunk` frames of value v.</summary>
sealed class ChunkMic : IFtfMicDevice
{
    public int frames = 48000; public float[] data; public int pos; public double fed; public float v;
    public int DeviceCount { get { return 1; } }
    public int ClampFrequency(string d, int w) { return w; }
    public bool Start(string d, int l, int f, out int rf, out int ch) { rf = frames; ch = 1; data = new float[frames]; pos = 0; return true; }
    public bool IsRecording(string d) { return true; }
    public int GetPosition(string d) { return pos; }
    public bool Read(float[] dest, int s, int n) { Array.Copy(data, s, dest, s, n); return true; }
    public void End(string d) { }
    public void Advance(double dt, int chunk) { fed += dt * 48000; while (fed >= chunk) { for (int i = 0; i < chunk; i++) { data[pos] = v; pos = (pos + 1) % frames; } fed -= chunk; } }
}

static class Program
{
    static int fails, checks;
    static void Check(string name, bool pass, string actual)
    {
        checks++; if (!pass) fails++;
        Console.WriteLine("CHECK A-MIC " + name + ": " + (pass ? "PASS " : "FAIL ") + actual);
    }
    static string F(double v) { return v.ToString("0.#####", CultureInfo.InvariantCulture); }
    static float Lin(double db) { return (float)Math.Pow(10.0, db / 20.0); }
    const float Dt = 0.02f;

    /// <summary>A started, recording core over a fake device: the first data frame has been seen (state Recording, synced).</summary>
    static FtfMicCore Running(FakeMic m, out List<float> peaks)
    {
        var c = new FtfMicCore(m); var p = new List<float>(); peaks = p;
        c.LoudPeak += v => p.Add(v);
        c.Open(48000);
        m.Write(480, 0f); c.Tick(Dt);          // first data: Starting -> Recording, read position synced
        return c;
    }

    static int Main()
    {
        List<float> peaks;

        // ---- trigger threshold (S§8.1: strictly > -10 dBFS; S§11.3: -9.9 fires, -10.1 does not; not exactly -10 because of float rounding)
        {
            var m = new FakeMic(); var c = Running(m, out peaks);
            Check("setup: Open -> Starting -> Recording on the first data", c.State == FtfMicState.Recording, c.State.ToString());
            m.Write(500, 0.001f); m.WriteAt((m.pos + m.frames - 100) % m.frames, Lin(-9.9)); bool f1 = c.Tick(Dt);
            Check("-9.9 dBFS fires (one frame, no hold)", f1 && peaks.Count == 1 && Math.Abs(peaks[0] + 9.9) < 1e-3, "fired " + f1 + ", peak " + F(c.PeakDbfs) + " dBFS, game dB " + F(c.GameDb));
            m.Write(500, 0.001f); m.WriteAt((m.pos + m.frames - 100) % m.frames, Lin(-10.1)); bool f2 = c.Tick(Dt);
            Check("-10.1 dBFS does not fire", !f2 && peaks.Count == 1, "fired " + f2 + ", peak " + F(c.PeakDbfs));
            Check("game dB = 2 x dBFS (Ep 1 parity, S§8.1)", Math.Abs(c.GameDb - 2 * c.PeakDbfs) < 1e-4, F(c.GameDb));
            m.Write(500, Lin(-12)); c.SensitivityDb = 3f; bool f3 = c.Tick(Dt); c.SensitivityDb = 0f;
            Check("sensitivity +3 dB: -12 dBFS fires (S§8.2 #6)", f3, "fired " + f3);
        }

        // ---- meter law and slew (S§8.1)
        Check("meter target at -20 dBFS = 0.429", Math.Abs(FtfAudioMath.MeterTarget(-20f) - 0.428571) < 1e-4, F(FtfAudioMath.MeterTarget(-20f)));
        {
            var m = new FakeMic(); var c = Running(m, out peaks);
            for (int i = 0; i < 200; i++) { m.Write(960, Lin(-20)); c.Tick(Dt); }
            Check("meter settles at 0.429 on a -20 dBFS signal", Math.Abs(c.Meter01 - 0.428571) < 1e-3, F(c.Meter01));
            Check("-20 dBFS does not fire", peaks.Count == 0, peaks.Count + " peaks");
        }
        foreach (var dt in new[] { 1f / 50f, 1f / 60f, 1f / 144f })
        {
            var m = new FakeMic(); var c = Running(m, out peaks);
            float t = 0; int n = 0;
            while (c.Meter01 < 1f && n < 1000) { m.Write((int)(48000 * dt), 1f); c.Tick(dt); t += dt; n++; }
            Check("meter 0 -> 1 in 0.667 s at " + F(1 / dt) + " fps (1.5 units/s)", t >= 0.6666f - 1e-4f && t <= 0.6667f + dt + 1e-4f, F(t) + " s in " + n + " frames");
        }
        {
            var m = new FakeMic(); var c = Running(m, out peaks);
            for (int i = 0; i < 40; i++) { m.Write(960, 1f); c.Tick(Dt); }
            float t = 0; int n = 0; while (c.Meter01 > 0f && n < 1000) { m.Write(960, 0f); c.Tick(Dt); t += Dt; n++; }
            Check("meter 1 -> 0 in 0.667 s (slew down too)", t >= 0.666f && t <= 0.6667f + Dt + 1e-4f, F(t) + " s");
            bool inRange = true; for (int i = 0; i < 30000; i++) { c.Tick(Dt); inRange &= c.Meter01 >= 0f && c.Meter01 <= 1f; }
            Check("meter stays in [0, 1] over 10 min of silence (Ep 1 drifted to -900, S§8.2 #4)", inRange && c.Meter01 == 0f, F(c.Meter01));
        }

        // ---- every new sample is scanned, ring wrap in two parts (S§8.2 #2)
        {
            var m = new FakeMic(); var c = Running(m, out peaks);
            m.Write(m.frames - m.pos - 50, 0.001f);             // read position 50 frames before the ring end
            c.Tick(Dt); int before = peaks.Count;
            m.Write(48, 0.001f); m.Write(1, Lin(-3)); m.Write(1, 0.001f); m.Write(400, 0.001f);   // loud frame = the second-last frame of the ring, then wrap
            bool f = c.Tick(Dt);
            Check("a peak just before the ring wrap is found", f && peaks.Count == before + 1 && Math.Abs(c.PeakDbfs + 3) < 1e-3, "fired " + f + ", peak " + F(c.PeakDbfs) + ", write pos " + m.pos);
            m.Write(m.frames - m.pos, 0.001f); c.Tick(Dt);       // exactly to the ring end (pos 0)
            m.Write(1, Lin(-2)); m.Write(300, 0.001f); bool f2 = c.Tick(Dt);
            Check("a peak on the first frame after the wrap is found", f2 && Math.Abs(c.PeakDbfs + 2) < 1e-3, "peak " + F(c.PeakDbfs));
            m.Write(300, 0.001f); c.Tick(Dt);
            Check("no new loud samples -> no trigger (old loud samples are not read again)", Math.Abs(c.PeakDbfs + 60) < 1e-3, "peak " + F(c.PeakDbfs));
            bool noNew = !c.Tick(Dt) && Math.Abs(c.PeakDbfs + 60) < 1e-3;
            Check("no new samples -> the last peak is held, no trigger (AM4)", noNew, F(c.PeakDbfs));
            // frame-rate independence: a 3 ms burst between two frames is found at 10, 60 and 240 fps (Ep 1 saw 2.9 ms per frame, M§3)
            foreach (var fps in new[] { 10, 60, 240 })
            {
                var m2 = new FakeMic(); var c2 = Running(m2, out var p2); int per = 48000 / fps; int hit = 0;
                for (int i = 0; i < fps; i++) { m2.Write(per / 2, 0.001f); m2.Write(144, 0.8f); m2.Write(per - per / 2 - 144, 0.001f); if (c2.Tick(1f / fps)) hit++; }
                Check("a 3 ms burst in every frame is found at " + fps + " fps", hit == fps, hit + " of " + fps);
            }
        }

        // ---- AM4 (Lead AM3 condition 3): a device that delivers whole chunks (21 ms = 1008 frames, as Microphone.GetPosition moves) while the game runs at
        // 60 / 90 / 144 fps: frames without new samples hold the last peak, so the meter mean on a constant -17.5 dBFS signal is the law value 0.5
        // (clamp01(1 + dBFS / 35), S§8.1); before AM4 such frames read -inf (Lead AM3: mean 0.138 at 90 fps, 0.003 at 144 fps on -5 dBFS).
        foreach (var fps in new[] { 60.0, 90.0, 144.0 })
        {
            var m = new ChunkMic(); var c = new FtfMicCore(m); int loud = 0; c.LoudPeak += v => loud++;
            c.Open(48000); float dt = (float)(1.0 / fps); m.v = Lin(-17.5);
            for (int i = 0; i < (int)fps; i++) { m.Advance(dt, 1008); c.Tick(dt); }                 // 1 s: Recording, meter settled
            int n = (int)(3 * fps), empty = 0, held = 0; double sum = 0, lo = 1, hi = 0;
            for (int i = 0; i < n; i++)
            {
                int before = m.pos; m.Advance(dt, 1008); c.Tick(dt);
                if (m.pos == before) held++; if (float.IsNegativeInfinity(c.PeakDbfs)) empty++;
                sum += c.Meter01; lo = Math.Min(lo, c.Meter01); hi = Math.Max(hi, c.Meter01);
            }
            double mean = sum / n;
            Check("21 ms chunks at " + F(fps) + " fps: meter mean at the law value 0.5 (+- 0.005) on -17.5 dBFS", Math.Abs(mean - 0.5) <= 0.005 && empty == 0,
                  "mean " + F(mean) + ", min " + F(lo) + ", max " + F(hi) + "; " + held + " of " + n + " frames without new samples, " + empty + " at -inf");
            // the trigger is unchanged: one loud chunk raises LoudPeak once, not again on the frames that hold it
            m.v = Lin(-5); int l0 = loud; m.Advance(1008.0 / 48000.0, 1008); c.Tick(dt); m.v = Lin(-17.5);
            for (int i = 0; i < 4; i++) { m.fed = 0; c.Tick(dt); }                                     // no new samples for 4 frames: held -5 dBFS
            Check("21 ms chunks at " + F(fps) + " fps: one loud chunk fires once (held frames do not fire)", loud - l0 == 1 && Math.Abs(c.PeakDbfs + 5) < 1e-3,
                  (loud - l0) + " LoudPeak, peak held " + F(c.PeakDbfs));
        }
        {
            // a stalled device: the hold ends after HoldSeconds (0.25 s), the peak goes to -inf and the meter falls with its slew
            var m = new ChunkMic(); var c = new FtfMicCore(m); c.Open(48000); m.v = Lin(-17.5);
            for (int i = 0; i < 60; i++) { m.Advance(Dt, 1008); c.Tick(Dt); }
            int k = 0; while (!float.IsNegativeInfinity(c.PeakDbfs) && k < 100) { c.Tick(Dt); k++; }
            float after = c.Meter01; c.Tick(Dt);
            Check("stalled device: the hold ends after " + F(FtfMicCore.HoldSeconds) + " s, then the meter falls", k * Dt > FtfMicCore.HoldSeconds - 1e-4 && k * Dt <= FtfMicCore.HoldSeconds + Dt + 1e-4 && c.Meter01 < after,
                  "held " + F(k * Dt) + " s, meter " + F(after) + " -> " + F(c.Meter01));
        }

        // ---- hitch > 0.5 s re-syncs without a false trigger (S§8.2 #2, review B-20)
        {
            var m = new FakeMic(); var c = Running(m, out peaks);
            for (int i = 0; i < m.frames; i++) m.data[i] = Lin(-5);          // stale loud content anywhere in the ring (aliased by the hitch)
            m.pos = (m.pos + 31000) % m.frames;                                // 0.65 s worth of writing during the hitch
            bool f = c.Tick(0.65f);
            Check("a hitch of 0.65 s re-syncs without a false trigger", !f && peaks.Count == 0 && c.Resyncs == 1 && float.IsNegativeInfinity(c.PeakDbfs), "fired " + f + ", resyncs " + c.Resyncs);
            m.Write(960, Lin(-40)); bool f2 = c.Tick(Dt);
            Check("the frame after the re-sync reads only the new samples", !f2 && Math.Abs(c.PeakDbfs + 40) < 1e-3, "peak " + F(c.PeakDbfs));
            // control: the same stale ring and position move WITHOUT the hitch is scanned (and fires): the re-sync is what prevents the trigger
            var mc = new FakeMic(); var cc = Running(mc, out var pc);
            for (int i = 0; i < mc.frames; i++) mc.data[i] = Lin(-5); mc.pos = (mc.pos + 31000) % mc.frames;
            Check("control: the same move at dt 0.02 s is scanned and fires", cc.Tick(Dt) && pc.Count == 1, pc.Count + " peaks");
            var mh = new FakeMic(); var ch = Running(mh, out var ph); mh.Write(24000, Lin(-5));
            Check("dt exactly 0.5 s is not a hitch (scanned)", ch.Tick(0.5f) && ph.Count == 1, ph.Count + " peaks");
        }

        // ---- no device, failed start, lost device -> Unavailable, no exception (S§8.2 #4)
        {
            var logs = new List<string>();
            var m = new FakeMic { count = 0 }; var c = new FtfMicCore(m); c.Log += s => logs.Add(s); int lp = 0; c.LoudPeak += v => lp++;
            bool threw = false;
            try { c.Open(48000); for (int i = 0; i < 50; i++) c.Tick(Dt); c.Open(48000); c.Tick(Dt); }
            catch (Exception e) { threw = true; Console.WriteLine(e); }
            Check("no device -> Unavailable, no exception", !threw && c.State == FtfMicState.Unavailable && m.starts == 0, c.State + " (" + c.UnavailableReason + ")");
            Check("no device: peak -inf, meter 0, no LoudPeak", float.IsNegativeInfinity(c.PeakDbfs) && c.Meter01 == 0f && lp == 0, F(c.PeakDbfs) + " / " + F(c.Meter01));
            Check("no device: logged once per open request", logs.Count == 2, logs.Count + " log lines: " + string.Join(" | ", logs));
            var m2 = new FakeMic { startOk = false }; var c2 = new FtfMicCore(m2);
            bool t2 = false; try { c2.Open(48000); c2.Tick(Dt); } catch (Exception) { t2 = true; }
            Check("Microphone.Start returns no clip -> Unavailable", !t2 && c2.State == FtfMicState.Unavailable, c2.State + " (" + c2.UnavailableReason + ")");
            var m3 = new FakeMic(); var c3 = Running(m3, out peaks); m3.recording = false;
            bool t3 = false; try { c3.Tick(Dt); } catch (Exception) { t3 = true; }
            Check("IsRecording false while open -> Unavailable", !t3 && c3.State == FtfMicState.Unavailable, c3.State + " (" + c3.UnavailableReason + ")");
            var m4 = new FakeMic(); var c4 = Running(m4, out peaks); m4.throwOnPoll = true;
            bool t4 = false; try { c4.Tick(Dt); c4.Tick(Dt); } catch (Exception) { t4 = true; }
            Check("a device call that throws -> Unavailable, not passed on", !t4 && c4.State == FtfMicState.Unavailable, c4.State.ToString());
            var m5 = new FakeMic(); var c5 = new FtfMicCore(m5); c5.Open(48000); for (int i = 0; i < 101; i++) c5.Tick(Dt);   // position never moves: 2.02 s
            Check("no samples 2 s after Start -> Unavailable", c5.State == FtfMicState.Unavailable, c5.State + " (" + c5.UnavailableReason + ")");
            m.count = 1; c.OnFocus(false); c.OnFocus(true);
            Check("Unavailable is retried on focus gain (device present now -> Starting)", c.State == FtfMicState.Starting && m.starts == 1, c.State.ToString());
        }

        // ---- Inject(-5) fires once (S§8.2 #6, S§8.4 key I); also on a closed mic
        {
            var m = new FakeMic { count = 0 }; var c = new FtfMicCore(m); int lp = 0; float pk = 0; c.LoudPeak += v => { lp++; pk = v; };
            var trig = new FtfMicTriggerCore(); trig.Arm(); int fired = 0; c.LoudPeak += v => { if (trig.OnLoudPeak(v)) fired++; };
            c.Inject(-5f); bool f1 = c.Tick(Dt); bool f2 = c.Tick(Dt); bool f3 = c.Tick(Dt);
            Check("Inject(-5) fires once (closed mic, no device)", f1 && !f2 && !f3 && lp == 1 && Math.Abs(pk + 5) < 1e-6, lp + " LoudPeak, peak " + F(pk));
            Check("FtfMicTrigger fires once on the injected peak, then disarms", fired == 1 && !trig.Armed && trig.Fired == 1, fired + " fired, armed " + trig.Armed);
            c.Inject(-5f); c.Tick(Dt);
            Check("a second Inject raises LoudPeak but the disarmed trigger stays quiet (one-shot, M§3)", lp == 2 && fired == 1, lp + " LoudPeak, " + fired + " fired");
            trig.Arm(); bool gateOpen = false; trig.Gate = () => gateOpen;
            c.Inject(-5f); c.Tick(Dt);
            Check("gate closed: armed trigger does not fire and stays armed", fired == 1 && trig.Armed, "armed " + trig.Armed);
            gateOpen = true; c.Inject(-5f); c.Tick(Dt);
            Check("gate open: fires", fired == 2 && !trig.Armed, fired + " fired");
            var m2 = new FakeMic(); var c2 = Running(m2, out peaks); m2.Write(960, 0.001f); c2.Inject(-5f); c2.Tick(Dt);
            Check("Inject(-5) on a running quiet mic: peak -5 for that frame", peaks.Count == 1 && Math.Abs(c2.PeakDbfs + 5) < 1e-6, F(c2.PeakDbfs));
            Check("Inject meter step = 1.5 x dt toward 0.857", Math.Abs(c2.Meter01 - 0.03f) < 1e-5, F(c2.Meter01));
            m2.Write(960, 0.001f); c2.Tick(Dt);
            Check("next frame: back to the real signal", peaks.Count == 1 && Math.Abs(c2.PeakDbfs + 60) < 1e-3, F(c2.PeakDbfs));
            var m3 = new FakeMic(); var c3 = Running(m3, out peaks); m3.Write(960, Lin(-2)); c3.Inject(-5f); c3.Tick(Dt);
            Check("Inject below the real peak keeps the real peak", Math.Abs(c3.PeakDbfs + 2) < 1e-3 && peaks.Count == 1, F(c3.PeakDbfs));
        }

        // ---- S§8.2 #1 one device name, #3 buffer, #5 open / close / suspend, focus (S§8.1)
        {
            var m = new FakeMic { capsLo = 8000, capsHi = 44100 }; var c = new FtfMicCore(m);
            c.SetDevice("USB Mic"); c.Open(48000); m.Write(480, 0f); c.Tick(Dt); m.Write(480, 0f); c.Tick(Dt); c.Close();
            bool same = m.names.Count > 0; foreach (var n in m.names) same &= n == "USB Mic";
            Check("one device name for ClampFrequency, Start, IsRecording, GetPosition, End (S§8.2 #1)", same && m.ends == 1, m.names.Count + " calls");
            Check("frequency = output rate clamped to the device caps (S§8.2 #3)", m.lastFreq == 44100 && c.Frequency == 44100, m.lastFreq + " Hz");
            Check("Close -> Off, peak -inf next frame", c.State == FtfMicState.Off && !c.Tick(Dt) && float.IsNegativeInfinity(c.PeakDbfs), c.State.ToString());
            var md = new FakeMic(); var cd = new FtfMicCore(md); cd.Open(48000);
            Check("default device = null name (S§8.2 #1)", cd.DeviceName == null && md.names.TrueForAll(x => x == null), "");
            Check("closed by default (S§8.2 #5)", new FtfMicCore(new FakeMic()).State == FtfMicState.Off, "");
            var mf = new FakeMic(); var cf = Running(mf, out peaks);
            cf.OnFocus(false);
            Check("focus loss stops recording (End, state Off, still wanted)", cf.State == FtfMicState.Off && mf.ends == 1 && cf.Wanted, cf.State.ToString());
            cf.OnFocus(true);
            Check("focus gain restarts (Starting)", cf.State == FtfMicState.Starting && mf.starts == 2, cf.State.ToString());
            for (int i = 0; i < mf.frames; i++) mf.data[i] = 1f;       // stale loud data in the ring of the new recording
            mf.pos = 1200; bool ff = cf.Tick(Dt);
            Check("first frame after focus gain syncs without scanning (no false trigger)", !ff && cf.State == FtfMicState.Recording && peaks.Count == 0, cf.State + ", " + peaks.Count + " peaks");
            var ms = new FakeMic(); var cs = Running(ms, out peaks);
            cs.Suspend(true);
            Check("suspend (menu, S§8.2 #5): device ended, state Off, request kept", cs.State == FtfMicState.Off && ms.ends == 1 && cs.Wanted, cs.State.ToString());
            cs.OnFocus(true);
            Check("focus gain while suspended does not reopen", cs.State == FtfMicState.Off && ms.starts == 1, cs.State.ToString());
            cs.Suspend(false);
            Check("resume reopens the requested mic", cs.State == FtfMicState.Starting && ms.starts == 2, cs.State.ToString());
            var mc = new FakeMic(); var cc = new FtfMicCore(mc); cc.Suspend(true); cc.Open(48000);
            Check("Open while suspended only records the request", cc.State == FtfMicState.Off && mc.starts == 0 && cc.Wanted, cc.State.ToString());
        }

        // ---- MinBlocks (S§8.2 #2 option, default 1): the peak must lie in >= 2 consecutive 10 ms blocks
        {
            var m = new FakeMic(); var c = Running(m, out peaks); c.MinBlocks = 2;
            m.Write(m.frames - m.pos, 0.001f); c.Tick(Dt);                    // align to the ring start (block boundary)
            m.Write(480, 0.001f); m.Write(5, 0.9f); m.Write(475, 0.001f); m.Write(960, 0.001f); c.Tick(Dt);
            Check("MinBlocks 2: a click in one 10 ms block does not fire", peaks.Count == 0, peaks.Count + " peaks");
            m.Write(480, 0.001f); m.Write(240, 0.001f); c.Tick(Dt);           // the frame ends inside a block
            m.Write(240, 0.6f); m.Write(480, 0.6f); m.Write(480, 0.001f); c.Tick(Dt);
            Check("MinBlocks 2: two consecutive loud blocks fire (block carried across frames)", peaks.Count == 1, peaks.Count + " peaks");
            c.Inject(-5f); c.Tick(Dt);
            Check("MinBlocks 2: Inject still fires (debug path)", peaks.Count == 2, peaks.Count + " peaks");
        }

        // ---- no per-frame allocation (S§8.2 #3)
        {
            var m = new FakeMic { logNames = false }; var c = Running(m, out peaks);
            for (int i = 0; i < 200; i++) { m.Write(960, 0.01f); c.Tick(Dt); }
            peaks.Capacity = 1000;
            long a0 = GC.GetAllocatedBytesForCurrentThread();
            for (int i = 0; i < 5000; i++) { m.Write(960, (i % 97 == 0) ? 0.5f : 0.01f); c.Tick(Dt); }
            long a1 = GC.GetAllocatedBytesForCurrentThread();
            Check("5000 frames (wraps included) allocate 0 bytes", a1 - a0 == 0, (a1 - a0) + " bytes");
        }

        Console.WriteLine("SUMMARY A-MIC " + (checks - fails) + "/" + checks + (fails == 0 ? " PASS" : " FAIL"));
        return fails == 0 ? 0 : 1;
    }
}
