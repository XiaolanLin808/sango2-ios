using System.Text;
using UnityEngine;
using UnityEngine.SceneManagement;

/// <summary>
/// Reports the state of the editor and of every root object in the scene, so
/// that a screen that is still alive can be traced back.
/// </summary>
public static class PlayState
{
    public static string Run()
    {
        var sb = new StringBuilder();
        sb.Append("isPlaying=").Append(Application.isPlaying)
          .Append(" frame=").Append(Time.frameCount)
          .Append(" scene=").Append(SceneManager.GetActiveScene().path)
          .AppendLine();

        foreach (GameObject root in SceneManager.GetActiveScene().GetRootGameObjects())
        {
            sb.Append("root ").Append(root.name)
              .Append(" active=").Append(root.activeSelf)
              .Append(" id=").Append(root.GetInstanceID())
              .AppendLine();
            foreach (Transform child in root.transform)
            {
                sb.Append("  child ").Append(child.name)
                  .Append(" active=").Append(child.gameObject.activeSelf)
                  .Append(" id=").Append(child.gameObject.GetInstanceID())
                  .Append(" scene=").Append(child.gameObject.scene.name)
                  .AppendLine();
            }
        }

        Debug.Log(sb.ToString());
        return sb.ToString();
    }
}
