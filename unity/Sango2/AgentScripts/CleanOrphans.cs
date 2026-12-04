using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

/// <summary>
/// Removes the screens that are left in the edit mode scene.
///
/// The router builds every screen from code, so a screen that sits in the
/// scene outside of play mode is a leftover.  Unity copies the edit mode
/// scene into every play session, so such a leftover would be drawn over the
/// real screen.
/// </summary>
public static class CleanOrphans
{
    public static string Run()
    {
        Sango2.ScreenRouter router =
            Object.FindFirstObjectByType<Sango2.ScreenRouter>();
        if (router == null)
        {
            return "no router";
        }

        int removed = 0;
        foreach (Transform child in router.transform)
        {
            string name = child.name;
            if (Application.isPlaying)
            {
                child.gameObject.SetActive(false);
                Object.Destroy(child.gameObject);
            }
            else
            {
                Object.DestroyImmediate(child.gameObject);
            }
            Debug.Log($"Sango2: removed the leftover screen '{name}'");
            removed++;
        }

        if (removed > 0)
        {
            EditorSceneManager.MarkSceneDirty(router.gameObject.scene);
        }
        return "removed " + removed;
    }
}
