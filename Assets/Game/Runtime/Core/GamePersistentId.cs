// GamePersistentId.cs  -  stable id of a saveable scene object (PLAN C0, RP R7).
using UnityEngine;

namespace Game
{
    /// <summary>Stable id of a saveable scene object. Set by generator code (GameAssembler / café builder), never random at run time.</summary>
    [DisallowMultipleComponent]
    public sealed class GamePersistentId : MonoBehaviour
    {
        public string id;
    }
}
