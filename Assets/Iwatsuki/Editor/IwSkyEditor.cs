// IwSkyEditor.cs  -  IwSky in the Editor: the mirrored sky of every scene that is opened (pictures, bakes, the Scene view), as IwSky.Boot does in play mode.
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine.SceneManagement;

namespace Iwatsuki.EditorTools
{
    [InitializeOnLoad]
    public static class IwSkyEditor
    {
        static IwSkyEditor()
        {
            EditorSceneManager.sceneOpened -= OnOpened; EditorSceneManager.sceneOpened += OnOpened;
            EditorSceneManager.activeSceneChangedInEditMode -= OnActive; EditorSceneManager.activeSceneChangedInEditMode += OnActive;
            EditorApplication.delayCall += Apply;
        }

        static void OnOpened(Scene s, OpenSceneMode m) { Apply(); }
        static void OnActive(Scene a, Scene b) { Apply(); }

        public static void Apply() { IwSky.Apply(); }
    }
}
