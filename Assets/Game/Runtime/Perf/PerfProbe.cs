// PerfProbe.cs  -  per-frame numbers for the perf overlay and the perf walk (Living Iwatsuki M0, Design/TownLife/PLAN.md "Performance").
// Reads: frame time (unscaled delta), main-thread and render-thread time (ProfilerRecorder, where the player provides them), GC bytes
// allocated in the frame, draw calls / batches / SetPass calls / triangles / shadow casters / render-texture bytes (development builds and
// the Editor only; -1 = not available), GPU time (FrameTimingManager, a few frames late, every build; -1 where the driver has no timer),
// and the Town life slots of Iwatsuki.IwPerf (Stopwatch based, every build). No allocation per frame.
using System;
using Unity.Profiling;
using UnityEngine;

namespace Game
{
    public struct PerfSample
    {
        public float frameMs, mainMs, renderMs, gpuMs, townLifeMs;
        public long gcBytes, drawCalls, batches, setPass, triangles, shadowCasters, rtBytes;
        public float trafficMs, trainsMs, beatsMs, phoneMs;
    }

    public sealed class PerfProbe : IDisposable
    {
        ProfilerRecorder main, render, gc, draws, batches, setPass, tris, casters, rtBytes, waitFps, waitFps2;
        readonly FrameTiming[] timing = new FrameTiming[1];

        public PerfProbe()
        {
            main = Start(ProfilerCategory.Internal, "Main Thread");
            render = Start(ProfilerCategory.Internal, "Render Thread");
            gc = Start(ProfilerCategory.Memory, "GC Allocated In Frame");
            draws = Start(ProfilerCategory.Render, "Draw Calls Count");
            batches = Start(ProfilerCategory.Render, "Batches Count");
            setPass = Start(ProfilerCategory.Render, "SetPass Calls Count");
            tris = Start(ProfilerCategory.Render, "Triangles Count");
            casters = Start(ProfilerCategory.Render, "Shadow Casters Count");
            rtBytes = Start(ProfilerCategory.Render, "Render Textures Bytes");
            waitFps = Start(ProfilerCategory.Internal, "WaitForTargetFPS");      // the frame limiter sleeps on the main thread:
            waitFps2 = Start(new ProfilerCategory("VSync"), "WaitForTargetFPS");        // mainMs is reported without it (work only)
        }

        static ProfilerRecorder Start(ProfilerCategory cat, string name)
        {
            try { return ProfilerRecorder.StartNew(cat, name); }
            catch (Exception) { return default(ProfilerRecorder); }
        }

        static long Last(ProfilerRecorder r) { return r.Valid && r.Count > 0 ? r.LastValue : -1; }
        static float LastMs(ProfilerRecorder r) { return r.Valid && r.Count > 0 ? r.LastValue * 1e-6f : -1f; }   // ns -> ms

        float MainWork()
        {
            float m = LastMs(main); if (m < 0f) return m;
            float w = Mathf.Max(LastMs(waitFps), LastMs(waitFps2));
            return w > 0f ? Mathf.Max(0f, m - w) : m;
        }

        float GpuMs()
        {
            FrameTimingManager.CaptureFrameTimings();
            return FrameTimingManager.GetLatestTimings(1, timing) > 0 && timing[0].gpuFrameTime > 0.0 ? (float)timing[0].gpuFrameTime : -1f;
        }

        /// <summary>The last finished frame's numbers.</summary>
        public PerfSample Read()
        {
            var s = new PerfSample
            {
                frameMs = Time.unscaledDeltaTime * 1000f,
                mainMs = MainWork(), renderMs = LastMs(render), gpuMs = GpuMs(),
                gcBytes = Last(gc), drawCalls = Last(draws), batches = Last(batches), setPass = Last(setPass), triangles = Last(tris),
                shadowCasters = Last(casters), rtBytes = Last(rtBytes),
                trafficMs = Iwatsuki.IwPerf.LastMs(Iwatsuki.IwPerf.Slot.Traffic),
                trainsMs = Iwatsuki.IwPerf.LastMs(Iwatsuki.IwPerf.Slot.Trains),
                beatsMs = Iwatsuki.IwPerf.LastMs(Iwatsuki.IwPerf.Slot.Beats),
                phoneMs = Iwatsuki.IwPerf.LastMs(Iwatsuki.IwPerf.Slot.Phone),
            };
            s.townLifeMs = s.trafficMs + s.trainsMs + s.beatsMs + s.phoneMs;
            return s;
        }

        public void Dispose()
        {
            main.Dispose(); waitFps.Dispose(); waitFps2.Dispose(); render.Dispose(); gc.Dispose(); draws.Dispose(); batches.Dispose(); setPass.Dispose(); tris.Dispose(); casters.Dispose(); rtBytes.Dispose();
        }
    }
}
