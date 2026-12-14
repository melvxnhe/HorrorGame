// IwPerf.cs  -  CPU time of the Town life systems per frame (Living Iwatsuki, Design/TownLife/PLAN.md "Performance budget").
// Each system wraps its per-frame work in `using (IwPerf.Scope(IwPerf.Slot.Traffic)) { ... }`. Two clocks at once:
//   * a ProfilerMarker per slot ("TL.Traffic", "TL.Trains", "TL.Beats", "TL.Phone") for the Unity Profiler (development builds);
//   * a Stopwatch tick sum per slot that also works in release builds, read by the game's perf overlay and perf walk.
// Budget (PLAN): Traffic 0.6 ms, Trains 0.1, Beats 0.05, Phone 0.2; all Town life together 1.0 ms main thread, 0 B GC per frame.
// No allocation: the scope is a struct, the slots a fixed array. Iwatsuki never references Game; the game reads IwPerf.
using System;
using System.Diagnostics;
using Unity.Profiling;

namespace Iwatsuki
{
    public static class IwPerf
    {
        public enum Slot { Traffic = 0, Trains = 1, Beats = 2, Phone = 3 }
        public const int SlotCount = 4;
        public static readonly string[] Names = { "TL.Traffic", "TL.Trains", "TL.Beats", "TL.Phone" };
        /// <summary>Budget per slot in ms (PLAN "Performance budget").</summary>
        public static readonly float[] BudgetMs = { 0.6f, 0.1f, 0.05f, 0.2f };
        public const float TotalBudgetMs = 1.0f;

        static readonly ProfilerMarker[] markers =
        {
            new ProfilerMarker(ProfilerCategory.Scripts, "TL.Traffic"), new ProfilerMarker(ProfilerCategory.Scripts, "TL.Trains"),
            new ProfilerMarker(ProfilerCategory.Scripts, "TL.Beats"), new ProfilerMarker(ProfilerCategory.Scripts, "TL.Phone"),
        };
        static readonly long[] ticks = new long[SlotCount];        // this frame so far
        static readonly long[] lastTicks = new long[SlotCount];    // the last finished frame
        static int frame = -1;
        static readonly double msPerTick = 1000.0 / Stopwatch.Frequency;

        public struct ScopeHandle : IDisposable
        {
            readonly int slot;
            readonly long start;
            internal ScopeHandle(int s) { slot = s; start = Stopwatch.GetTimestamp(); markers[s].Begin(); }
            public void Dispose() { markers[slot].End(); Add(slot, Stopwatch.GetTimestamp() - start); }
        }

        public static ScopeHandle Scope(Slot s) { return new ScopeHandle((int)s); }

        static void Add(int slot, long t)
        {
            Roll();
            ticks[slot] += t;
        }

        /// <summary>Starts a new frame's sums when the frame count moved on (called lazily by every Add and read).</summary>
        static void Roll()
        {
            int f = UnityEngine.Time.frameCount;
            if (f == frame) return;
            bool consecutive = f == frame + 1;
            for (int i = 0; i < SlotCount; i++) { lastTicks[i] = consecutive ? ticks[i] : 0; ticks[i] = 0; }
            frame = f;
        }

        /// <summary>Milliseconds the slot took in the last finished frame (0 when the slot did not run).</summary>
        public static float LastMs(Slot s) { Roll(); return (float)(lastTicks[(int)s] * msPerTick); }

        /// <summary>Sum of all slots in the last finished frame, ms.</summary>
        public static float LastTotalMs()
        {
            Roll();
            long t = 0;
            for (int i = 0; i < SlotCount; i++) t += lastTicks[i];
            return (float)(t * msPerTick);
        }
    }
}
