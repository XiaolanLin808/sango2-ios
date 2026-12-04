using System.IO;
using UnityEngine;

public static class CaptureFrame
{
    public static string Run()
    {
        Camera camera = Camera.main;
        if (camera == null)
        {
            return "no camera";
        }

        int width = 640;
        int height = 480;
        RenderTexture target = new RenderTexture(width, height, 24, RenderTextureFormat.ARGB32);
        target.Create();

        Rect savedRect = camera.rect;
        RenderTexture savedTarget = camera.targetTexture;
        camera.rect = new Rect(0f, 0f, 1f, 1f);
        camera.targetTexture = target;
        camera.Render();
        camera.targetTexture = savedTarget;
        camera.rect = savedRect;

        RenderTexture previous = RenderTexture.active;
        RenderTexture.active = target;
        Texture2D image = new Texture2D(width, height, TextureFormat.RGB24, false);
        image.ReadPixels(new Rect(0, 0, width, height), 0, 0);
        image.Apply();
        RenderTexture.active = previous;

        string path = Path.Combine(Application.dataPath, "..", "Screenshots", "frame.png");
        Directory.CreateDirectory(Path.GetDirectoryName(path));
        File.WriteAllBytes(path, image.EncodeToPNG());

        Object.DestroyImmediate(image);
        target.Release();
        Object.DestroyImmediate(target);
        return "wrote " + path;
    }
}
