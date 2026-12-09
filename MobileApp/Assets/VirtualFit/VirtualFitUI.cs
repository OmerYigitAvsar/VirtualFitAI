using System;
using System.Collections;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem.UI;
using UnityEngine.UI;

namespace VirtualFit
{
    public sealed partial class VirtualFitApp : MonoBehaviour
    {
        static readonly Color Ink = Hex("251B2E");
        static readonly Color Muted = Hex("655B6B");
        static readonly Color Paper = Hex("FAF6F0");
        static readonly Color White = Hex("FFFDFA");
        static readonly Color Purple = Hex("5C3387");
        static readonly Color Lavender = Hex("EFE4F6");
        static readonly Color Outline = Hex("EADFED");
        static readonly Color Error = Hex("9C284C");

        RectTransform safe, body;
        CanvasGroup transition;
        Font font;
        Sprite rounded;
        Rect lastSafe;
        Vector2Int lastScreen;

        static Color Hex(string value)
        {
            ColorUtility.TryParseHtmlString("#" + value, out Color color);
            return color;
        }

        void SetupCanvas()
        {
            font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            var texture = new Texture2D(48, 48, TextureFormat.RGBA32, false);
            for (int y = 0; y < 48; y++)
                for (int x = 0; x < 48; x++)
                {
                    var corner = new Vector2(Mathf.Max(0, Mathf.Abs(x - 23.5f) - 8), Mathf.Max(0, Mathf.Abs(y - 23.5f) - 8));
                    texture.SetPixel(x, y, new Color(1, 1, 1, Mathf.Clamp01(15.5f - corner.magnitude)));
                }
            texture.Apply();
            rounded = Sprite.Create(texture, new Rect(0, 0, 48, 48), new Vector2(.5f, .5f), 100, 0,
                SpriteMeshType.FullRect, new Vector4(20, 20, 20, 20));

            var root = new GameObject("VirtualFit Canvas", typeof(RectTransform), typeof(Canvas), typeof(CanvasScaler), typeof(GraphicRaycaster));
            root.transform.SetParent(transform, false);
            root.GetComponent<Canvas>().renderMode = RenderMode.ScreenSpaceOverlay;
            var scaler = root.GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(480, 960);
            scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
            scaler.matchWidthOrHeight = 0;
            scaler.referencePixelsPerUnit = 100;
            var backdrop = Rect("Arka plan", root.transform);
            Stretch(backdrop);
            Paint(backdrop, Paper, false);
            safe = Rect("Güvenli alan", backdrop);
            if (FindFirstObjectByType<EventSystem>() == null)
                new GameObject("EventSystem", typeof(EventSystem), typeof(InputSystemUIInputModule));
            UpdateSafeArea();
        }

        void UpdateSafeArea()
        {
            if (Screen.width <= 0 || Screen.height <= 0) return;
            var size = new Vector2Int(Screen.width, Screen.height);
            if (lastSafe == Screen.safeArea && lastScreen == size) return;
            lastSafe = Screen.safeArea;
            lastScreen = size;
            safe.anchorMin = new Vector2(lastSafe.xMin / size.x, lastSafe.yMin / size.y);
            safe.anchorMax = new Vector2(lastSafe.xMax / size.x, lastSafe.yMax / size.y);
            safe.offsetMin = safe.offsetMax = Vector2.zero;
        }

        void Page(string title, Action back = null)
        {
            foreach (Transform child in safe)
            {
                child.gameObject.SetActive(false);
                Destroy(child.gameObject);
            }
            var page = Rect(title, safe);
            Stretch(page);
            transition = page.gameObject.AddComponent<CanvasGroup>();
            var layout = Vertical(page, 0, 0);
            layout.childForceExpandHeight = false;
            var bar = Box(page, 66, White, false);
            var header = Horizontal(bar, 12, 22);
            header.childForceExpandWidth = false;
            if (back != null)
            {
                var button = Button(bar, "‹", back, 42, false);
                button.GetComponent<LayoutElement>().preferredWidth = 48;
            }
            Label(bar, title, 21, Ink, true);

            var scrollRect = Rect("Kaydırılabilir içerik", page);
            scrollRect.gameObject.AddComponent<LayoutElement>().flexibleHeight = 1;
            var scroll = scrollRect.gameObject.AddComponent<ScrollRect>();
            scroll.horizontal = false;
            scroll.movementType = ScrollRect.MovementType.Clamped;
            scroll.scrollSensitivity = 35;
            var viewport = Rect("Görünüm", scrollRect);
            Stretch(viewport);
            var hit = Paint(viewport, Color.clear, false);
            hit.raycastTarget = true;
            viewport.gameObject.AddComponent<RectMask2D>();
            body = Rect("İçerik", viewport);
            body.anchorMin = new Vector2(0, 1);
            body.anchorMax = Vector2.one;
            body.pivot = new Vector2(.5f, 1);
            body.anchoredPosition = Vector2.zero;
            body.sizeDelta = Vector2.zero;
            var rows = Vertical(body, 14, 24);
            rows.padding.bottom = 34;
            body.gameObject.AddComponent<ContentSizeFitter>().verticalFit = ContentSizeFitter.FitMode.PreferredSize;
            scroll.viewport = viewport;
            scroll.content = body;
            StartCoroutine(Fade(transition));
        }

        static RectTransform Rect(string name, Transform parent)
        {
            var item = new GameObject(name, typeof(RectTransform));
            item.transform.SetParent(parent, false);
            return (RectTransform)item.transform;
        }

        static void Stretch(RectTransform item, float inset = 0)
        {
            item.anchorMin = Vector2.zero;
            item.anchorMax = Vector2.one;
            item.offsetMin = new Vector2(inset, inset);
            item.offsetMax = new Vector2(-inset, -inset);
        }

        static void Anchor(RectTransform item, Vector2 min, Vector2 max)
        {
            item.anchorMin = min;
            item.anchorMax = max;
            item.offsetMin = item.offsetMax = Vector2.zero;
        }

        static VerticalLayoutGroup Vertical(RectTransform parent, int spacing, int padding)
        {
            var layout = parent.gameObject.AddComponent<VerticalLayoutGroup>();
            layout.padding = new RectOffset(padding, padding, padding, padding);
            layout.spacing = spacing;
            layout.childControlWidth = layout.childControlHeight = true;
            layout.childForceExpandWidth = true;
            layout.childForceExpandHeight = false;
            return layout;
        }

        static HorizontalLayoutGroup Horizontal(RectTransform parent, int spacing, int padding)
        {
            var layout = parent.gameObject.AddComponent<HorizontalLayoutGroup>();
            layout.padding = new RectOffset(padding, padding, 0, 0);
            layout.spacing = spacing;
            layout.childAlignment = TextAnchor.MiddleLeft;
            layout.childControlWidth = layout.childControlHeight = true;
            layout.childForceExpandWidth = true;
            layout.childForceExpandHeight = false;
            return layout;
        }

        Image Paint(RectTransform rect, Color color, bool round)
        {
            var image = rect.gameObject.AddComponent<Image>();
            image.color = color;
            image.raycastTarget = false;
            if (round) { image.sprite = rounded; image.type = Image.Type.Sliced; }
            return image;
        }

        RectTransform Box(Transform parent, float height, Color color, bool round = true)
        {
            var box = Rect("Panel", parent);
            var item = box.gameObject.AddComponent<LayoutElement>();
            item.preferredHeight = height;
            Paint(box, color, round);
            return box;
        }

        Text Label(Transform parent, string value, int size = 19, Color? color = null, bool bold = false)
        {
            var item = Rect(string.IsNullOrEmpty(value) ? "Metin" : value, parent);
            var text = item.gameObject.AddComponent<Text>();
            text.font = font;
            text.fontSize = size;
            text.fontStyle = bold ? FontStyle.Bold : FontStyle.Normal;
            text.alignment = TextAnchor.MiddleLeft;
            text.color = color ?? Ink;
            text.text = value;
            text.raycastTarget = false;
            text.supportRichText = false;
            text.verticalOverflow = VerticalWrapMode.Overflow;
            return text;
        }

        Button Button(Transform parent, string title, Action action, int height = 56, bool primary = true)
        {
            var panel = Box(parent, height, primary ? Purple : Lavender);
            var graphic = panel.GetComponent<Image>();
            graphic.raycastTarget = true;
            var button = panel.gameObject.AddComponent<Button>();
            button.targetGraphic = graphic;
            var colors = button.colors;
            colors.highlightedColor = new Color(.94f, .91f, .98f);
            colors.pressedColor = new Color(.81f, .76f, .91f);
            colors.disabledColor = new Color(.62f, .59f, .64f);
            button.colors = colors;
            var text = Label(panel, title, title == "‹" ? 29 : 18, primary ? White : Purple, true);
            Stretch(text.rectTransform, 7);
            text.alignment = TextAnchor.MiddleCenter;
            button.onClick.AddListener(() => action());
            return button;
        }

        InputField Input(Transform parent, string initial, string hint, InputField.ContentType type = InputField.ContentType.Standard)
        {
            var panel = Box(parent, 52, White);
            panel.GetComponent<Image>().raycastTarget = true;
            var text = Label(panel, "", 18);
            var placeholder = Label(panel, hint, 18, Muted);
            Stretch(text.rectTransform, 12);
            Stretch(placeholder.rectTransform, 12);
            text.verticalOverflow = VerticalWrapMode.Truncate;
            var field = panel.gameObject.AddComponent<InputField>();
            field.targetGraphic = panel.GetComponent<Image>();
            field.textComponent = text;
            field.placeholder = placeholder;
            field.contentType = type;
            field.text = initial;
            return field;
        }

        RawImage Photo(Transform parent, Texture image, int height, string empty = "Görsel seçilmedi")
        {
            var panel = Box(parent, height, White);
            if (image == null)
            {
                var placeholder = Label(panel, empty, 18, Muted);
                Stretch(placeholder.rectTransform, 12);
                placeholder.alignment = TextAnchor.MiddleCenter;
                return null;
            }
            return FitImage(panel, image);
        }

        RawImage FitImage(RectTransform parent, Texture image)
        {
            var rect = Rect("Görsel", parent);
            var raw = rect.gameObject.AddComponent<RawImage>();
            raw.texture = image;
            raw.raycastTarget = false;
            var fit = rect.gameObject.AddComponent<AspectRatioFitter>();
            fit.aspectMode = AspectRatioFitter.AspectMode.FitInParent;
            fit.aspectRatio = (float)image.width / image.height;
            return raw;
        }

        IEnumerator Fade(CanvasGroup group)
        {
            float start = Time.unscaledTime;
            while (group != null && Time.unscaledTime - start < .2f)
            {
                group.alpha = Mathf.SmoothStep(0, 1, (Time.unscaledTime - start) / .2f);
                yield return null;
            }
            if (group != null) group.alpha = 1;
        }
    }
}
