// AssemblyStamp.cs  -  which generator code made the GameRuntime of a scene (FR-81). GameAssembler writes the hash of its sources here;
// GameBuild compares it with the working tree and refuses a scene that needs a new assembly. The world under
// GameRuntime has its own stamp (IwWorldStamp, FR-134). No run-time behaviour.
using UnityEngine;

namespace Game
{
    public sealed class AssemblyStamp : MonoBehaviour
    {
        [Tooltip("GameAssembler.SourceHash() at the time of the assembly.")]
        public string source;
    }
}
