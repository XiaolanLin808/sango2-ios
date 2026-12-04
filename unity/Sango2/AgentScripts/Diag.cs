using System.Text;
using UnityEditor;
using UnityEngine;
using UnityEngine.SceneManagement;

public static class Diag
{
    public static string Run()
    {
        var sb = new StringBuilder();
        sb.AppendLine("activeScene=" + SceneManager.GetActiveScene().path);
        sb.AppendLine("isPlaying=" + EditorApplication.isPlaying);
        sb.AppendLine("sceneCount=" + SceneManager.sceneCount);
        for (int i = 0; i < SceneManager.sceneCount; i++)
        {
            var s = SceneManager.GetSceneAt(i);
            sb.AppendLine($"  scene[{i}] {s.path} roots={s.rootCount}");
            foreach (var go in s.GetRootGameObjects())
            {
                sb.AppendLine($"    root {go.name} active={go.activeInHierarchy}");
                foreach (var c in go.GetComponentsInChildren<Camera>(true))
                {
                    sb.AppendLine($"      camera {c.name} tag={c.tag} clear={c.clearFlags} bg={c.backgroundColor} ortho={c.orthographic} size={c.orthographicSize}");
                }
                foreach (var r in go.GetComponentsInChildren<SpriteRenderer>(true))
                {
                    sb.AppendLine($"      spriterenderer {r.name} sprite={(r.sprite == null ? "null" : r.sprite.name)} order={r.sortingOrder} pos={r.transform.position}");
                }
            }
        }
        var cam = Camera.main;
        sb.AppendLine("Camera.main=" + (cam == null ? "null" : cam.name));
        sb.AppendLine("screen=" + Screen.width + "x" + Screen.height);
        return sb.ToString();
    }
}
