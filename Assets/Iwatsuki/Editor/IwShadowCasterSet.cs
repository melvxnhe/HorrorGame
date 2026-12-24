// IwShadowCasterSet.cs  -  the head of the file with the shared shadow casters (IwShadowMerge.SharedPath): the meshes are its sub-assets. Binary, because
// 43 MB of meshes would be 90 MB of text. No scene refers to it, so it never reaches the player; only the meshes do.
using UnityEngine;

namespace Iwatsuki.EditorTools
{
    [PreferBinarySerialization] public sealed class IwShadowCasterSet : ScriptableObject { }
}
