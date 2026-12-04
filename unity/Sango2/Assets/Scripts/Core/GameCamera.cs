using UnityEngine;

namespace Sango2
{
    /// <summary>
    /// The camera setup the original game used: an orthographic camera
    /// looking at a 640 x 480 world.
    ///
    /// The original drew its screens in a 640 x 480 back buffer.  Here the
    /// same virtual resolution is kept and the camera viewport is fitted to
    /// the device, so the layout is identical everywhere and the pixel art
    /// stays crisp.
    /// </summary>
    [ExecuteAlways]
    public sealed class GameCamera : MonoBehaviour
    {
        public static GameCamera Instance { get; private set; }

        private Camera _camera;

        private void OnEnable()
        {
            Instance = this;
            EnsureCamera();
            Apply();
        }

        private void OnDisable()
        {
            if (Instance == this)
            {
                Instance = null;
            }
        }

        private void OnValidate()
        {
            EnsureCamera();
            Apply();
        }

        private void EnsureCamera()
        {
            if (_camera == null)
            {
                _camera = GetComponent<Camera>();
            }
            if (_camera == null)
            {
                _camera = gameObject.AddComponent<Camera>();
            }
            _camera.orthographic = true;
            _camera.clearFlags = CameraClearFlags.SolidColor;
            _camera.backgroundColor = Color.black;
            _camera.nearClipPlane = -1000f;
            _camera.farClipPlane = 1000f;
            _camera.allowHDR = false;
            _camera.allowMSAA = false;
        }

        private void Update()
        {
            Apply();
        }

        /// <summary>Applies the 640 x 480 virtual screen to the camera.</summary>
        public void Apply()
        {
            EnsureCamera();
            _camera.orthographic = true;
            _camera.orthographicSize = GameResolution.Height * 0.5f;
            _camera.rect = GameResolution.Viewport();
        }

        /// <summary>Converts a screen position into world coordinates.</summary>
        public static Vector3 ScreenToWorld(Vector3 screen)
        {
            return Camera.main.ScreenToWorldPoint(screen);
        }
    }
}
