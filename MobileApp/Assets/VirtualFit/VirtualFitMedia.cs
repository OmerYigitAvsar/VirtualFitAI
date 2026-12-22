using System;
using System.IO;
using System.Linq;
using UnityEngine;

namespace VirtualFit
{
    public sealed partial class VirtualFitApp
    {
        void OpenPhoto(bool isPerson, bool camera)
        {
            if (photoPending) return;
            choosingPerson = isPerson;
            takingPersonPhoto = isPerson && camera;
#if UNITY_ANDROID && !UNITY_EDITOR
            try
            {
                using var activity = AndroidActivity();
                photoPending = true;
                if (takingPersonPhoto)
                {
                    using var native = new AndroidJavaClass("com.virtualfitai.media.SmartCameraActivity");
                    native.CallStatic("open", activity, gameObject.name);
                }
                else
                {
                    using var native = new AndroidJavaClass("com.virtualfitai.media.PhotoActivity");
                    native.CallStatic("open", activity, gameObject.name, isPerson);
                }
            }
            catch (AndroidJavaException)
            {
                photoPending = false;
                Notify("Android fotoğraf seçicisi açılamadı.", true);
            }
#elif UNITY_EDITOR
            if (camera) { Notify("Kamera entegrasyonu Android cihazda kullanılabilir.", true); return; }
            string selected = UnityEditor.EditorUtility.OpenFilePanel("Fotoğraf seç", "", "jpg,jpeg,png");
            if (!string.IsNullOrEmpty(selected)) ReadPhoto(selected, isPerson, false);
#else
            Notify("Kamera ve galeri Android uygulamasında kullanılabilir.", true);
#endif
        }

        [UnityEngine.Scripting.Preserve]
        public void OnNativePhoto(string response)
        {
            photoPending = false;
            if (string.IsNullOrEmpty(response) || response == "!") return;
            if (response.StartsWith("!")) Notify(response.Substring(1), true);
            else ReadPhoto(response, choosingPerson, true);
        }

        [UnityEngine.Scripting.Preserve]
        public void OnSharedPhoto(string ignored) => ConsumeShared();

        void OnApplicationFocus(bool focused)
        {
            if (focused && safe != null) ConsumeShared();
        }

        bool ConsumeShared()
        {
#if UNITY_ANDROID && !UNITY_EDITOR
            if (busy || safe == null || photoPending) return false;
            using var activity = AndroidActivity();
            using var cache = activity.Call<AndroidJavaObject>("getCacheDir");
            string shared = Path.Combine(cache.Call<string>("getAbsolutePath"), "shared.jpg");
            if (File.Exists(shared)) return ReadPhoto(shared, false, true);
#endif
            return false;
        }

        bool ReadPhoto(string path, bool isPerson, bool temporary)
        {
            try
            {
                if (new FileInfo(path).Length <= 10 * 1024 * 1024 && SetPhoto(File.ReadAllBytes(path), isPerson))
                {
                    if (!isPerson) GarmentPage();
                    else if (takingPersonPhoto && garmentBytes != null && category >= 0)
                    {
                        GarmentPage();
                        BeginTryOn();
                    }
                    else if (takingPersonPhoto) GarmentPage();
                    else PersonPage();
                    return true;
                }
            }
            catch (IOException) { }
            finally { if (temporary) RemoveTemporary(path); }
            Notify("Fotoğraf okunamadı. Başka bir görsel seç.", true);
            return false;
        }

        bool SetLinkedPhoto(byte[] available)
        {
#if UNITY_ANDROID && !UNITY_EDITOR
            string input = Path.Combine(Application.temporaryCachePath, "linked-input");
            string normalized = Path.Combine(Application.temporaryCachePath, "linked.jpg");
            try
            {
                if (available == null || available.Length == 0) return false;
                File.WriteAllBytes(input, available);
                using var native = new AndroidJavaClass("com.virtualfitai.media.MediaFiles");
                native.CallStatic("normalizeFile", input, normalized);
                return SetPhoto(File.ReadAllBytes(normalized), false);
            }
            catch (IOException) { return false; }
            catch (AndroidJavaException) { return false; }
            finally { RemoveTemporary(input); RemoveTemporary(normalized); }
#else
            return SetPhoto(available, false);
#endif
        }

        bool SetPhoto(byte[] bytes, bool isPerson)
        {
            var image = Decode(bytes);
            if (image == null) return false;
            var source = isPerson ? person : garment;
            if (source != null) Destroy(source);
            byte[] jpeg = bytes.Length >= 3 && bytes[0] == 0xff && bytes[1] == 0xd8 && bytes[2] == 0xff
                ? bytes : image.EncodeToJPG(96);
            if (isPerson) { person = image; personBytes = jpeg; }
            else { garment = image; garmentBytes = jpeg; garmentOnModel = false; }
            return true;
        }

        Texture2D Decode(byte[] bytes)
        {
            if (bytes == null || bytes.Length == 0) return null;
            var image = new Texture2D(2, 2, TextureFormat.RGB24, false);
            if (image.LoadImage(bytes) && Mathf.Min(image.width, image.height) >= 32 && Mathf.Max(image.width, image.height) <= 4096)
                return image;
            Destroy(image);
            return null;
        }

        static void RemoveTemporary(string path)
        {
            try { File.Delete(path); }
            catch (IOException) { }
        }

#if UNITY_ANDROID && !UNITY_EDITOR
        static AndroidJavaObject AndroidActivity()
        {
            using var player = new AndroidJavaClass("com.unity3d.player.UnityPlayer");
            return player.GetStatic<AndroidJavaObject>("currentActivity");
        }
#endif

        void SaveGallery()
        {
            if (resultBytes == null) return;
            string name = $"VirtualFit-{DateTime.Now:yyyyMMdd-HHmmss-fff}.jpg";
#if UNITY_ANDROID && !UNITY_EDITOR
            string path = Path.Combine(Application.temporaryCachePath, name);
            try
            {
                File.WriteAllBytes(path, resultBytes);
                using var activity = AndroidActivity();
                using var native = new AndroidJavaClass("com.virtualfitai.media.MediaFiles");
                bool saved = native.CallStatic<bool>("save", activity, path, name);
                Notify(saved ? "Fotoğraf galeriye kaydedildi." : "Fotoğraf galeriye kaydedilemedi.", !saved);
            }
            catch (IOException) { Notify("Fotoğraf kaydedilemedi.", true); }
            catch (AndroidJavaException) { Notify("Android galeri işlemi tamamlanamadı.", true); }
            finally { RemoveTemporary(path); }
#elif UNITY_EDITOR
            string path = UnityEditor.EditorUtility.SaveFilePanel("Fotoğrafı kaydet", "", name, "jpg");
            if (!string.IsNullOrEmpty(path))
            {
                try { File.WriteAllBytes(path, resultBytes); Notify("Fotoğraf kaydedildi."); }
                catch (IOException) { Notify("Fotoğraf kaydedilemedi.", true); }
            }
#endif
        }

        string HistoryFolder => Path.Combine(Application.persistentDataPath, "history");

        void SaveHistory()
        {
            if (resultBytes == null) return;
            try
            {
                Directory.CreateDirectory(HistoryFolder);
                string name = $"{DateTime.Now:yyyy-MM-dd_HH-mm-ss-fff}.jpg";
                File.WriteAllBytes(Path.Combine(HistoryFolder, name), resultBytes);
                Notify("Sonuç yalnızca bu cihazdaki geçmişe eklendi.");
            }
            catch (IOException) { Notify("Sonuç geçmişe eklenemedi.", true); }
        }

        void History()
        {
            DropResult();
            Page("Geçmiş Sonuçlar", Home);
            Label(body, "Kaydedilen denemeler", 31, Ink, true);
            Label(body, "Bu ekranda yalnızca geçmişe eklediğin sonuçlar görünür.", 18, Muted);
            var photos = Directory.Exists(HistoryFolder)
                ? new DirectoryInfo(HistoryFolder).GetFiles("*.jpg").OrderByDescending(item => item.Name).ToArray()
                : Array.Empty<FileInfo>();
            SetNote();
            if (photos.Length == 0) { Notify("Henüz kayıt yok."); return; }
            Button(body, "Geçmişi Temizle", () => ConfirmHistory(photos), 46, false);
            foreach (var item in photos)
            {
                byte[] bytes;
                try { bytes = File.ReadAllBytes(item.FullName); }
                catch (IOException) { continue; }
                var texture = Decode(bytes);
                if (texture == null) continue;
                var card = Photo(body, texture, 160);
                card.gameObject.AddComponent<OwnedTexture>().Value = texture;
                Button(body, item.LastWriteTime.ToString("dd.MM.yyyy HH:mm") + " · Görüntüle", () =>
                {
                    result = Decode(bytes);
                    resultBytes = bytes;
                    browsingHistory = true;
                    ResultPage();
                }, 45, false);
            }
        }

        void ConfirmHistory(FileInfo[] photos)
        {
            Page("Geçmişi Temizle", History);
            Label(body, "Uygulamadaki geçmiş sonuçlar silinsin mi?");
            Button(body, "Geçmişi Sil", () =>
            {
                foreach (var item in photos) RemoveTemporary(item.FullName);
                History();
            });
            Button(body, "Vazgeç", History, 47, false);
        }
    }

    sealed class OwnedTexture : MonoBehaviour
    {
        public Texture2D Value;
        void OnDestroy() { if (Value != null) Destroy(Value); }
    }
}
