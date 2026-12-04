using UnityEditor.SceneManagement;
using UnityEngine.SceneManagement;

public static class OpenScene
{
    public static string Run()
    {
        EditorSceneManager.OpenScene("Assets/Scenes/Bootstrap.unity");
        return SceneManager.GetActiveScene().path;
    }
}
