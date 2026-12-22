using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Net;
using UnityEngine;
using UnityEngine.Networking;
using UnityEngine.UI;

namespace VirtualFit
{
    public sealed partial class VirtualFitApp
    {
        [Serializable] sealed class ServerInfo { public string model, device, model_status, device_name; }
        [Serializable] sealed class JobInfo { public string job_id, status, message; }
        [Serializable] sealed class ApiError { public string detail; }
        const int DownloadLimit = 8 * 1024 * 1024;
        bool cancelRequested;
        UnityWebRequest activeRequest;

        const int StatusRetries = 5;

        // Each mode keeps its own address and code, so switching never sends one server's code to the other.
        static bool TailscaleMode => PlayerPrefs.GetInt("tailscale") == 1;
        static string Setting(string name, bool tailscale) => tailscale ? "tailscale-" + name : name;
        static string SavedCode => PlayerPrefs.GetString(Setting("code", TailscaleMode));

        // FASHN stays the default until the user picks FLUX.
        static string Model => PlayerPrefs.GetString("model") == "flux" ? "flux" : "fashn";

        static bool TryServer(out string url) => ValidateServer(
            PlayerPrefs.GetString(Setting("host", TailscaleMode)),
            PlayerPrefs.GetString(Setting("port", TailscaleMode), "8000"), TailscaleMode, out url);

        static bool ValidateServer(string host, string port, bool tailscale, out string url)
        {
            url = null;
            if (!IPAddress.TryParse(host.Trim(), out var ip) || ip.AddressFamily != System.Net.Sockets.AddressFamily.InterNetwork ||
                !int.TryParse(port, out int value) || value < 1 || value > 65535) return false;
            byte[] bytes = ip.GetAddressBytes();
            bool local = bytes[0] == 10 || bytes[0] == 127 || (bytes[0] == 172 && bytes[1] >= 16 && bytes[1] <= 31) ||
                (bytes[0] == 192 && bytes[1] == 168) || (bytes[0] == 169 && bytes[1] == 254);
            bool tailnet = bytes[0] == 100 && bytes[1] >= 64 && bytes[1] <= 127;
            if (tailscale ? !tailnet : !local) return false;
            url = "http://" + ip + ":" + value;
            return true;
        }

        static void Configure(UnityWebRequest request, string code, int timeout)
        {
            request.redirectLimit = 0;
            // Mobile data and the first Tailscale handshake are slower than home Wi-Fi.
            request.timeout = TailscaleMode ? timeout * 3 : timeout;
            if (!string.IsNullOrWhiteSpace(code)) request.SetRequestHeader("Authorization", "Bearer " + code);
        }

        IEnumerator CheckServer(string address, string code, Text label, bool includeModel)
        {
            if (label != null) label.text = "Bağlantı kontrol ediliyor…";
            using var request = UnityWebRequest.Get(address + (includeModel ? "/system-info?model=" + Model : "/health"));
            Configure(request, code, 5);
            yield return request.SendWebRequest();
            if (label == null || !label.gameObject.activeInHierarchy) yield break;
            if (request.result != UnityWebRequest.Result.Success)
            {
                label.color = Error;
                label.text = ReadError(request);
                yield break;
            }
            var info = Json<ServerInfo>(request.downloadHandler.text);
            if (info == null || string.IsNullOrEmpty(info.model_status))
            {
                label.color = Error;
                label.text = "Bu adreste VirtualFit AI sunucusu bulunamadı.";
                yield break;
            }
            label.color = Purple;
            var state = info.model_status switch
            {
                "ready" => "Model hazır",
                "missing" => "Model dosyaları eksik",
                "loading" => "Model yükleniyor",
                "error" => "Model yükleme hatası",
                _ => "Model ilk denemede yüklenecek"
            };
            label.text = includeModel ? $"Sunucuya bağlandı\n{info.model} · {info.device}\n{state}" : "Sunucuya bağlandı";
        }

        static T Json<T>(string body) where T : class
        {
            try { return JsonUtility.FromJson<T>(body); }
            catch (ArgumentException) { return null; }
        }

        static string ReadError(UnityWebRequest request)
        {
            var error = Json<ApiError>(request.downloadHandler?.text ?? "");
            if (!string.IsNullOrWhiteSpace(error?.detail)) return error.detail;
            return request.responseCode == 0
                ? TailscaleMode
                    ? "Sunucuya ulaşılamadı. Telefonda Tailscale bağlantısının, evdeki bilgisayarın ve sunucunun açık olduğunu kontrol et."
                    : "Sunucuya ulaşılamadı. Yerel ağı, IP adresini ve sunucunun açık olduğunu kontrol et."
                : "Sunucu işlemi tamamlayamadı. Biraz sonra yeniden dene.";
        }

        void BeginTryOn()
        {
            if (busy || personBytes == null || garmentBytes == null || category < 0) return;
            if (!TryServer(out string address))
            {
                Notify("Önce Ayarlar ekranında sunucu adresini kaydet.", true);
                Button(body, "Ayarları Aç", () => Settings(GarmentPage), 46, false);
                return;
            }
            DropResult();
            busy = true;
            cancelRequested = false;
            activeJob = null;
            Processing();
            StartCoroutine(TryOn(address, SavedCode));
        }

        IEnumerator TryOn(string address, string code)
        {
            float start = Time.realtimeSinceStartup;
            string modelCategory = category switch
            {
                5 or 6 or 8 => "bottoms",
                7 or 9 => "one-pieces",
                _ => "tops"
            };
            var form = new List<IMultipartFormSection>
            {
                new MultipartFormFileSection("person", personBytes, "kisi.jpg", "image/jpeg"),
                new MultipartFormFileSection("garment", garmentBytes, "kiyafet.jpg", "image/jpeg"),
                new MultipartFormDataSection("category", modelCategory),
                new MultipartFormDataSection("photo_type", garmentOnModel ? "model" : "flat-lay"),
                new MultipartFormDataSection("model", Model),
                new MultipartFormDataSection("garment_type", GarmentTypes[category])
            };
            using (var request = UnityWebRequest.Post(address + "/try-on", form))
            {
                Configure(request, code, 40);
                yield return Track(request, start, "Fotoğraflar yükleniyor");
                if (request.result == UnityWebRequest.Result.Success)
                    activeJob = Json<JobInfo>(request.downloadHandler.text)?.job_id;
                if (string.IsNullOrEmpty(activeJob))
                {
                    FinishTryOn(cancelRequested ? "İşlem iptal edildi." : ReadError(request));
                    yield break;
                }
            }

            string message = "Sırada bekliyor";
            string error = null;
            int failures = 0;
            while (!cancelRequested)
            {
                JobInfo job = null;
                using (var status = UnityWebRequest.Get(address + "/jobs/" + activeJob))
                {
                    Configure(status, code, 10);
                    yield return Track(status, start, message);
                    if (status.result == UnityWebRequest.Result.Success) job = Json<JobInfo>(status.downloadHandler.text);
                    else error = ReadError(status);
                    if (job == null && !cancelRequested && TailscaleMode && status.responseCode == 0 && ++failures <= StatusRetries)
                    {
                        // The job keeps running at home while the phone changes networks.
                        error = null;
                        float retry = Time.realtimeSinceStartup + 3;
                        while (!cancelRequested && Time.realtimeSinceStartup < retry)
                        {
                            ProcessingStatus(start, "Bağlantı yeniden kuruluyor");
                            yield return null;
                        }
                        continue;
                    }
                }
                if (cancelRequested) break;
                if (job != null) failures = 0;
                if (job == null) { error ??= "İşlem durumu okunamadı."; break; }
                if (job.status == "completed")
                {
                    using var image = UnityWebRequest.Get(address + "/results/" + activeJob);
                    Configure(image, code, 25);
                    yield return Track(image, start, "Sonuç alınıyor");
                    if (cancelRequested) break;
                    if (image.result == UnityWebRequest.Result.Success)
                    {
                        resultBytes = image.downloadHandler.data;
                        result = Decode(resultBytes);
                    }
                    if (result == null)
                    {
                        error = "Sonuç görseli indirilemedi.";
                        break;
                    }
                    using var original = UnityWebRequest.Get(address + "/results/" + activeJob + "/comparison");
                    Configure(original, code, 25);
                    yield return Track(original, start, "Karşılaştırma görseli alınıyor");
                    if (!cancelRequested && original.result == UnityWebRequest.Result.Success)
                        comparison = Decode(original.downloadHandler.data);
                    break;
                }
                if (job.status == "failed" || job.status == "cancelled") { error = job.message; break; }
                message = job.message ?? "Görsel hazırlanıyor";
                float until = Time.realtimeSinceStartup + 1.4f;
                while (!cancelRequested && Time.realtimeSinceStartup < until)
                {
                    ProcessingStatus(start, message);
                    yield return null;
                }
            }
            using (var cleanup = UnityWebRequest.Delete(address + "/jobs/" + activeJob))
            {
                Configure(cleanup, code, 5);
                yield return Track(cleanup, start, cancelRequested ? "İptal ediliyor" : "İşlem tamamlanıyor");
                if (cancelRequested && cleanup.result != UnityWebRequest.Result.Success)
                    error = "İptal sunucuya ulaşmadı. İş sunucuda tamamlanıp geçici sonucu süresi dolunca silinebilir.";
            }
            if (cancelRequested) error ??= "İşlem iptal edildi.";
            FinishTryOn(error);
        }

        IEnumerator Track(UnityWebRequest request, float start, string text)
        {
            activeRequest = request;
            var task = request.SendWebRequest();
            while (!task.isDone)
            {
                ProcessingStatus(start, text);
                yield return null;
            }
            activeRequest = null;
        }

        void ProcessingStatus(float start, string message)
        {
            int elapsed = Mathf.FloorToInt(Time.realtimeSinceStartup - start);
            int dots = 1 + Mathf.FloorToInt(Time.realtimeSinceStartup * 2) % 3;
            Notify($"{message.TrimEnd('.', '…')}{new string('.', dots)}\nGeçen süre {elapsed / 60:00}:{elapsed % 60:00}");
        }

        void CancelTryOn()
        {
            if (cancelRequested) return;
            cancelRequested = true;
            activeRequest?.Abort();
        }

        void FinishTryOn(string error)
        {
            busy = false;
            activeJob = null;
            if (error == null && result != null) ResultPage();
            else
            {
                DropResult();
                GarmentPage();
                Notify(error ?? "Sonuç görüntülenemedi.", true);
            }
        }

        IEnumerator DownloadGarment(string address)
        {
            if (!Uri.TryCreate(address.Trim(), UriKind.Absolute, out var uri) || uri.Scheme != Uri.UriSchemeHttps || uri.UserInfo.Length != 0)
            {
                Notify("Geçerli ve doğrudan bir HTTPS görsel bağlantısı gir.", true);
                yield break;
            }
            var destinationNote = note;
            Notify("Kıyafet görseli indiriliyor…");
            using var request = new UnityWebRequest(uri, "GET", new LimitedDownload(), null);
            request.timeout = 20;
            request.redirectLimit = 4;
            yield return request.SendWebRequest();
            if (destinationNote == null || !destinationNote.gameObject.activeInHierarchy || note != destinationNote) yield break;
            var type = request.GetResponseHeader("Content-Type")?.Split(';')[0].Trim().ToLowerInvariant();
            if (request.result != UnityWebRequest.Result.Success || (type != "image/jpeg" && type != "image/png"))
            {
                Notify("Görsel indirilemedi. JPEG veya PNG dosyasının doğrudan bağlantısını kullan. Dosya en fazla 8 MB olabilir.", true);
                yield break;
            }
            byte[] bytes = request.downloadHandler.data;
            if (!SetLinkedPhoto(bytes)) Notify("Görsel açılamadı. Daha küçük bir JPEG veya PNG dosyası dene.", true);
            else GarmentPage();
        }

        sealed class LimitedDownload : DownloadHandlerScript
        {
            readonly MemoryStream data = new MemoryStream();
            protected override bool ReceiveData(byte[] bytes, int count)
            {
                if (bytes == null || count == 0) return true;
                if (data.Length + count > DownloadLimit) return false;
                data.Write(bytes, 0, count);
                return true;
            }
            protected override byte[] GetData() => data.ToArray();
        }
    }
}
