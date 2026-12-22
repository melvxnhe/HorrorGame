// IwWorldStamp.cs  -  which generator code built the world of a scene (FR-134): streets, stations, trains, IwatsukiRuntime. IwWorldBuilder and
// RailScenes write the hash of their sources here (on IwatsukiRuntime, so a new assembly of GameRuntime keeps it); GameSceneChecks compares
// it with the working tree. No run-time behaviour.
using UnityEngine;

namespace Iwatsuki
{
    public sealed class IwWorldStamp : MonoBehaviour
    {
        [Tooltip("Hash of the world generator sources when the scene was built (or confirmed: GameSceneChecks.ConfirmWorldBatch).")]
        public string source;
    }
}
