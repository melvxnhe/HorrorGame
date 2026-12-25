// IwPlantLightHook.cs  -  sets the plant light of the open scene (Scripts/IwPlantLight.cs) in the Editor: after a scene is opened, after a bake and after a compile. Pictures taken by a
// batch and the Scene view then show leaves as the game does.
using UnityEditor;
using UnityEditor.SceneManagement;

namespace Iwatsuki.EditorTools
{
    [InitializeOnLoad]
    static class IwPlantLightHook
    {
        static IwPlantLightHook()
        {
            EditorSceneManager.sceneOpened += (scene, mode) => IwPlantLight.Apply();
            Lightmapping.bakeCompleted += () => IwPlantLight.Apply();
            EditorApplication.delayCall += () => IwPlantLight.Apply();
        }
    }
}
