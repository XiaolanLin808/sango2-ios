using System.Collections;
using System.Reflection;
using System.Text;
using UnityEngine;

/// <summary>
/// Looks at the screen router's private state, so that a screen that is
/// still alive can be traced back to the call that created it.
/// </summary>
public static class RouterState
{
    public static string Run()
    {
        Sango2.ScreenRouter router =
            Object.FindFirstObjectByType<Sango2.ScreenRouter>();
        var sb = new StringBuilder();
        sb.Append("router=").Append(router != null).AppendLine();
        if (router == null)
        {
            return sb.ToString();
        }

        FieldInfo field = typeof(Sango2.ScreenRouter).GetField("_screens",
            BindingFlags.NonPublic | BindingFlags.Instance);
        sb.Append("field=").Append(field != null).AppendLine();
        if (field != null)
        {
            var list = field.GetValue(router) as IList;
            sb.Append("screens=").Append(list != null ? list.Count : -1).AppendLine();
            if (list != null)
            {
                foreach (object item in list)
                {
                    var go = item as GameObject;
                    sb.Append("  ").Append(go != null ? go.name : "null")
                      .Append(" active=").Append(go != null && go.activeSelf)
                      .AppendLine();
                }
            }
        }

        foreach (Transform child in router.transform)
        {
            sb.Append("child ").Append(child.name)
              .Append(" active=").Append(child.gameObject.activeSelf)
              .AppendLine();
        }
        Debug.Log(sb.ToString());
        return sb.ToString();
    }
}
