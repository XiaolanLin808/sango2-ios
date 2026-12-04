using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

public static class RebuildScene
{
    public static void Run()
    {
        EditorApplication.isPlaying = false;
        Sango2.EditorTools.SceneBuilder.Rebuild();
        Debug.Log("REBUILT " + UnityEngine.SceneManagement.SceneManager.GetActiveScene().path);
    }
}
