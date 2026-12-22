using System;
using System.Collections;
using UnityEngine;
using UnityEngine.UI;

namespace VirtualFit
{
    public sealed partial class VirtualFitApp : MonoBehaviour
    {
        static readonly string[] Categories = { "Tişört", "Gömlek", "Kazak", "Sweatshirt", "Ceket", "Pantolon", "Etek", "Elbise", "Şort", "Tulum" };
        static readonly string[] GarmentTypes = { "tshirt", "shirt", "sweater", "sweatshirt", "jacket", "trousers", "skirt", "dress", "shorts", "jumpsuit" };
        static readonly string[] CatalogFiles = { "shirt", "oxford", "knit", "hoodie", "jacket", "denim", "skirt", "dress" };
        static readonly string[] CatalogNames = { "Lavanta tişört", "Ekru Oxford", "Mürdüm triko", "Lavanta kapüşonlu", "Siyah ceket", "İndigo denim", "Kum rengi etek", "Mürdüm elbise" };
        Texture2D person, garment, result, comparison;
        byte[] personBytes, garmentBytes, resultBytes;
        int category = -1;
        bool garmentOnModel, choosingPerson, takingPersonPhoto, photoPending, busy, browsingHistory;
        Text note;
        string activeJob;
        string deferredMessage;

        void Start()
        {
            SetupCanvas();
            if (!ConsumeShared()) StartCoroutine(Splash());
        }

        void Update() => UpdateSafeArea();

        IEnumerator Splash()
        {
            Page("VirtualFit AI");
            Photo(body, Resources.Load<Texture2D>("VirtualFitMark"), 116);
            Label(body, "VirtualFit AI", 39, Ink, true);
            var startup = Label(body, "Sunucu kontrol ediliyor…", 18, Muted);
            if (TryServer(out string address)) yield return CheckServer(address, SavedCode, startup, false);
            else startup.text = "Sunucu adresi ayarlardan eklenebilir.";
            yield return new WaitForSecondsRealtime(.45f);
            if (startup != null && startup.gameObject.activeInHierarchy) Home();
        }

        void Home()
        {
            DropResult();
            Page("VirtualFit AI");
            var hero = Box(body, 246, Lavender);
            var imagebox = Rect("Katalog görseli", hero);
            Anchor(imagebox, new Vector2(.55f, .10f), new Vector2(.96f, .90f));
            FitImage(imagebox, Resources.Load<Texture2D>("Catalog/jacket"));
            var heroTitle = Label(hero, "Kıyafeti\nüzerinde gör", 33, Ink, true);
            Anchor(heroTitle.rectTransform, new Vector2(.055f, .35f), new Vector2(.56f, .93f));
            var heroSub = Label(hero, "Yerel yapay zekâ ile\nsanal prova", 15, Purple);
            Anchor(heroSub.rectTransform, new Vector2(.055f, .08f), new Vector2(.55f, .38f));
            Button(body, "Kıyafet Dene", () => { ResetInputs(); PersonPage(); });
            Button(body, "Kıyafet Kataloğu", () => Catalog(true), primary: false);
            var row = Rect("Menü", body);
            Horizontal(row, 10, 0);
            Button(row, "Geçmiş Sonuçlar", History, primary: false);
            Button(row, "Ayarlar", Settings, primary: false);
            Button(body, "Nasıl Kullanılır?", Help, height: 46, primary: false);
        }

        void PersonPage()
        {
            Page("Kişi fotoğrafı", Home);
            Label(body, "Fotoğrafını seç", 34, Ink, true);
            Label(body, "İyi aydınlatılmış bir yerde boydan çekil. Aynada telefonun gövdeni kapattığı fotoğraflardan kaçın.", 18, Muted);
            Photo(body, person, 312, "Boydan fotoğraf önizlemesi");
            var row = Rect("Fotoğraf kaynakları", body);
            Horizontal(row, 10, 0);
            Button(row, "Kamerayı Aç", () => OpenPhoto(true, true), primary: false);
            Button(row, "Galeriden Seç", () => OpenPhoto(true, false), primary: false);
            if (person != null) Label(body, "Fotoğrafı değiştirmek için kamera veya galeriyi yeniden aç.", 16, Muted);
            SetNote();
            Button(body, "Devam Et", GarmentPage).interactable = person != null;
        }

        void GarmentPage()
        {
            Page("Kıyafet seçimi", PersonPage);
            Label(body, "Kıyafeti seç", 34, Ink, true);
            Photo(body, garment, 224, "Kıyafet önizlemesi");
            var row = Rect("Kıyafet kaynakları", body);
            Horizontal(row, 10, 0);
            Button(row, "Kataloğu Aç", () => Catalog(false), primary: false);
            Button(row, "Galeriden Seç", () => OpenPhoto(false, false), primary: false);
            var link = Input(body, "", "https://…/kiyafet.jpg");
            Button(body, "Görsel Bağlantısını Aç", () => StartCoroutine(DownloadGarment(link.text)), 47, false);
            Label(body, "Bir ürün sayfası yerine JPEG veya PNG görselinin doğrudan HTTPS bağlantısını gir.", 16, Muted);
            Label(body, "Kıyafet kategorisi", 23, Ink, true);
            for (int i = 0; i < Categories.Length; i += 2)
            {
                var options = Rect("Kategori seçenekleri", body);
                Horizontal(options, 10, 0);
                AddCategory(options, i);
                AddCategory(options, i + 1);
            }
            if (garment != null)
            {
                Label(body, "Kıyafet görselinin türü", 23, Ink, true);
                var types = Rect("Görsel türleri", body);
                Horizontal(types, 10, 0);
                Button(types, "Ürün fotoğrafı", () => { garmentOnModel = false; GarmentPage(); }, 46, !garmentOnModel);
                Button(types, "Model üzerinde", () => { garmentOnModel = true; GarmentPage(); }, 46, garmentOnModel);
            }
            SetNote();
            Button(body, "Yapay Zekâ ile Dene", BeginTryOn).interactable = person != null && garment != null && category >= 0;
            if (person == null) Button(body, "Kişi Fotoğrafı Seç", PersonPage, primary: false);
        }

        void AddCategory(RectTransform row, int index)
        {
            Button(row, Categories[index], () => { category = index; GarmentPage(); }, 43, category == index);
        }

        void Catalog(bool fromHome)
        {
            Page("Kıyafet Kataloğu", fromHome ? Home : GarmentPage);
            Label(body, "Örnek koleksiyon", 33, Ink, true);
            Label(body, "Denemek istediğin kıyafeti seç.", 18, Muted);
            for (int i = 0; i < CatalogNames.Length; i += 2)
            {
                var row = Rect("Katalog satırı", body);
                Horizontal(row, 12, 0);
                CatalogCard(row, i, fromHome);
                CatalogCard(row, i + 1, fromHome);
            }
        }

        void CatalogCard(RectTransform row, int index, bool fromHome)
        {
            var card = Box(row, 200, White);
            Vertical(card, 5, 8);
            var asset = Resources.Load<Texture2D>("Catalog/" + CatalogFiles[index]);
            Photo(card, asset, 132);
            Button(card, CatalogNames[index], () =>
            {
                if (fromHome) ResetInputs();
                if (asset == null || !SetPhoto(asset.EncodeToJPG(94), false)) return;
                category = index;
                if (person == null) PersonPage();
                else GarmentPage();
            }, 48, false).interactable = asset != null;
        }

        void Processing()
        {
            Page("Sanal prova");
            Label(body, "Görsel hazırlanıyor", 32, Ink, true);
            var row = Rect("Deneme görselleri", body);
            Horizontal(row, 10, 0);
            Photo(row, person, 185);
            Photo(row, garment, 185);
            note = Label(body, "Fotoğraflar yükleniyor…", 19, Purple);
            Button(body, "İptal Et", CancelTryOn, 48, false);
        }

        void ResultPage()
        {
            Page("Deneme sonucu", browsingHistory ? History : Home);
            Label(body, "Önce ve sonra", 32, Ink, true);
            if (comparison != null && !browsingHistory) Compare();
            else Photo(body, result, 398);
            Button(body, "Tam Ekran", FullScreen, 44, false);
            Button(body, "Fotoğrafı Kaydet", SaveGallery);
            if (!browsingHistory)
                Button(body, "Geçmişe Ekle", SaveHistory, 48, false);
            SetNote();
            if (!browsingHistory)
                Button(body, "Başka Kıyafet Dene", () => { DropResult(); GarmentPage(); }, 48, false);
            Button(body, "Ana Menüye Dön", Home, 48, false);
        }

        void Compare()
        {
            var box = Box(body, 380, White);
            var before = FitImage(box, comparison);
            var after = Rect("Yapay zekâ sonucu", before.rectTransform);
            var raw = after.gameObject.AddComponent<RawImage>();
            raw.texture = result;
            raw.raycastTarget = false;
            void ShowFraction(float fraction)
            {
                Anchor(after, Vector2.zero, new Vector2(fraction, 1));
                raw.uvRect = new UnityEngine.Rect(0, 0, fraction, 1);
            }

            var row = Rect("Karşılaştırma etiketleri", body);
            Horizontal(row, 12, 0);
            Label(row, "Sonuç", 17, Purple, true);
            var original = Label(row, "Orijinal", 17, Muted, true);
            original.alignment = TextAnchor.MiddleRight;
            var track = Box(body, 48, Lavender);
            track.GetComponent<Image>().raycastTarget = true;
            var range = Rect("Kaydırma alanı", track);
            Stretch(range, 16);
            var handle = Rect("Kaydırıcı", range);
            handle.sizeDelta = new Vector2(26, 26);
            Paint(handle, Purple, true);
            var slider = track.gameObject.AddComponent<Slider>();
            slider.handleRect = handle;
            slider.targetGraphic = handle.GetComponent<Image>();
            slider.value = .5f;
            ShowFraction(slider.value);
            slider.onValueChanged.AddListener(ShowFraction);
        }

        void FullScreen()
        {
            Page("Tam ekran", ResultPage);
            int height = Mathf.Max(360, Mathf.FloorToInt(480f * Screen.safeArea.height / Screen.width) - 170);
            var image = Photo(body, result, height);
            if (comparison != null && !browsingHistory)
                Button(body, "Orijinal / Sonuç", () =>
                {
                    image.texture = image.texture == result ? comparison : result;
                    image.GetComponent<AspectRatioFitter>().aspectRatio = (float)image.texture.width / image.texture.height;
                }, 44, false);
        }

        void Settings() => Settings(Home);

        void Settings(Action back) => Settings(back, TailscaleMode);

        void Settings(Action back, bool tailscale)
        {
            Page("Ayarlar", back);
            Label(body, "Yapay zekâ modeli", 34, Ink, true);
            var models = Rect("Model", body);
            Horizontal(models, 10, 0);
            void Choose(string value)
            {
                PlayerPrefs.SetString("model", value);
                PlayerPrefs.Save();
                Settings(back, tailscale);
            }
            Button(models, "FASHN", () => Choose("fashn"), 48, Model == "fashn");
            Button(models, "FLUX", () => Choose("flux"), 48, Model == "flux");
            Label(body, Model == "flux"
                ? "Kumaş ve kıvrımlar daha gerçekçi. Kıyafetin boyu ve rengi biraz değişebilir."
                : "Yüzü ve arka planı daha iyi korur. Bol kıyafetlerin yerine geçen kısa ceketlerde hata yapabilir.", 18, Muted);
            Label(body, "Sunucu bağlantısı", 34, Ink, true);
            var modes = Rect("Bağlantı türü", body);
            Horizontal(modes, 10, 0);
            Button(modes, "Yerel Ağ", () => Settings(back, false), 48, !tailscale);
            Button(modes, "Tailscale", () => Settings(back, true), 48, tailscale);
            Label(body, tailscale
                ? "Ev dışındayken kullan. Bu cihazda Tailscale uygulamasını aç ve evdeki bilgisayarla aynı hesaba bağlan."
                : "Telefonu ve bilgisayarı aynı güvenilir ağa bağla. Yerel HTTP bağlantısını yalnızca kontrollü demoda kullan.", 18, Muted);
            Label(body, tailscale ? "Bilgisayarın Tailscale IP adresi" : "Bilgisayarın IP adresi", 17, Ink, true);
            var host = Input(body, PlayerPrefs.GetString(Setting("host", tailscale)), tailscale ? "100.x.y.z" : "Yerel IPv4 adresi");
            Label(body, "Bağlantı noktası", 17, Ink, true);
            var port = Input(body, PlayerPrefs.GetString(Setting("port", tailscale), "8000"), "8000", InputField.ContentType.IntegerNumber);
            Label(body, "Sunucu erişim kodu", 17, Ink, true);
            var code = Input(body, PlayerPrefs.GetString(Setting("code", tailscale)), tailscale ? "Zorunlu" : "Yalnızca sunucu istiyorsa", InputField.ContentType.Password);
            SetNote();
            Button(body, "Bağlantıyı Test Et", () =>
            {
                if (!ValidateServer(host.text, port.text, tailscale, out string url))
                {
                    Notify(tailscale
                        ? "Geçerli bir Tailscale IPv4 adresi (100.64–100.127 aralığı) ve 1–65535 arası bağlantı noktası gir."
                        : "Geçerli bir yerel IPv4 adresi ve 1–65535 arası bağlantı noktası gir.", true);
                    return;
                }
                if (tailscale && string.IsNullOrWhiteSpace(code.text))
                {
                    Notify("Tailscale bağlantısı için sunucu erişim kodunu gir.", true);
                    return;
                }
                PlayerPrefs.SetInt("tailscale", tailscale ? 1 : 0);
                PlayerPrefs.SetString(Setting("host", tailscale), host.text.Trim());
                PlayerPrefs.SetString(Setting("port", tailscale), port.text.Trim());
                PlayerPrefs.SetString(Setting("code", tailscale), code.text.Trim());
                PlayerPrefs.Save();
                StartCoroutine(CheckServer(url, SavedCode, note, true));
            });
            Label(body, "Uygulama sürümü " + Application.version, 16, Muted);
        }

        void Help()
        {
            Page("Nasıl Kullanılır?", Home);
            Label(body, "Sanal prova", 34, Ink, true);
            Label(body, "Önce Ayarlar ekranında evde Yerel Ağ, dışarıda Tailscale seçeneğini kullan. Bilgisayarının IP adresini gir ve bağlantıyı test et.");
            Label(body, "Sonucu beğenmezsen Ayarlar ekranından diğer yapay zekâ modelini seçip yeniden dene.");
            Label(body, "Kıyafet Dene ekranında boydan fotoğraf çek veya galerinden seç. Kıyafeti katalogdan, galeriden veya doğrudan görsel bağlantısıyla ekle.");
            Label(body, "Kategoriyi seçip provayı başlat. Sonuç ekranında kaydırıcıyla iki fotoğrafı karşılaştır. İstersen sonucu telefonuna kaydet.");
            Label(body, "Kıyafet görüntüsü görsel bir simülasyondur. Beden ölçümü yapılmaz.", 18, Muted);
        }

        void SetNote()
        {
            note = Label(body, deferredMessage ?? "", 17, deferredMessage == null ? Muted : Error);
            deferredMessage = null;
        }

        void Notify(string value, bool error = false)
        {
            if (note == null) return;
            note.text = value;
            note.color = error ? Error : Purple;
        }

        void ResetInputs()
        {
            if (person != null) Destroy(person);
            if (garment != null) Destroy(garment);
            person = garment = null;
            personBytes = garmentBytes = null;
            category = -1;
            garmentOnModel = false;
        }

        void DropResult()
        {
            if (result != null) Destroy(result);
            if (comparison != null) Destroy(comparison);
            comparison = null;
            result = null;
            resultBytes = null;
            browsingHistory = false;
        }
    }
}
