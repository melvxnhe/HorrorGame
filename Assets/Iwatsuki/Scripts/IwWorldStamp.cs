// IwWorldStamp.cs  -  which generator code built the world of a scene (FR-134): streets, stations, trains, IwatsukiRuntime. IwWorldBuilder and
// RailScenes write the hash of their sources here (on IwatsukiRuntime, so a new assembly of GameRuntime keeps it); GameSceneChecks compares
// it with the working tree, and refuses a scene whose light was only baked to judge it (FR-500). No run-time behaviour.
using UnityEngine;

namespace Iwatsuki
{
    public sealed class IwWorldStamp : MonoBehaviour
    {
        [Tooltip("Hash of the world generator sources when the scene was built (or confirmed: GameSceneChecks.ConfirmWorldBatch).")]
        public string source;
        [Tooltip("The bake of the scene (FR-500): full, quick (-iwBakeQuick) or trial (tried values of the light balance, -iwOneState). Empty: baked before FR-500.")]
        public string bake;
        [Tooltip("The lamps stand here with tried values (IwWorldRelight, IwWorldLab): every bake is a trial until they are placed again.")]
        public bool triedValues;
    }
}
