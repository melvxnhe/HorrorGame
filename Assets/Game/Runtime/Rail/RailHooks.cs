// RailHooks.cs  -  empty story hooks of the train ride (Design/Train/BUILD_PROMPT.md "STORY_HOOKS"). The rail code only raises them;
// nothing subscribes yet. No story content here (game-design rule: story is decided with Melvin).
using System;

namespace Game
{
    public static class RailHooks
    {
        /// <summary>(stationId, lane, entering, result) after every card touch on a gate reader.</summary>
        public static event Action<string, int, bool, GateResult> GateTapped;
        /// <summary>(stationId, track, run) when a train has stopped at a platform.</summary>
        public static event Action<string, int, int> TrainArrived;
        /// <summary>(stationId, track, run) when a train starts to leave a platform.</summary>
        public static event Action<string, int, int> TrainDeparted;
        /// <summary>(stationId, run) when the player is aboard a departing train (the ride begins).</summary>
        public static event Action<string, int> Boarded;
        /// <summary>(stationId, run) when the player steps off a train onto a platform.</summary>
        public static event Action<string, int> Alighted;
        /// <summary>(stationId, minutesSkipped) after a bench wait moved the clock.</summary>
        public static event Action<string, float> WaitedOnBench;

        public static void RaiseGateTapped(string s, int lane, bool entering, GateResult r) { var h = GateTapped; if (h != null) h(s, lane, entering, r); }
        public static void RaiseTrainArrived(string s, int track, int run) { var h = TrainArrived; if (h != null) h(s, track, run); }
        public static void RaiseTrainDeparted(string s, int track, int run) { var h = TrainDeparted; if (h != null) h(s, track, run); }
        public static void RaiseBoarded(string s, int run) { var h = Boarded; if (h != null) h(s, run); }
        public static void RaiseAlighted(string s, int run) { var h = Alighted; if (h != null) h(s, run); }
        public static void RaiseWaitedOnBench(string s, float minutes) { var h = WaitedOnBench; if (h != null) h(s, minutes); }
    }
}
