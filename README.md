# VirtualFit AI

**Kıyafeti satın almadan önce üzerinde gör.** VirtualFit AI, bir kişi fotoğrafı ile bir kıyafet görselini birleştirip o kıyafetin kişinin üzerinde nasıl duracağını gösteren Android uygulamasıdır. Yapay zekâ modeli bulutta değil, kendi bilgisayarında çalışır.

| Ana ekran | Fotoğraf seçimi | Önce ve sonra | Tam ekran sonuç |
| :---: | :---: | :---: | :---: |
| <img src="Documentation/images/ana-ekran.jpg" width="200" alt="Ana ekran"> | <img src="Documentation/images/fotograf-secimi.jpg" width="200" alt="Kişi fotoğrafı seçim ekranı"> | <img src="Documentation/images/once-sonra.jpg" width="200" alt="Sonucu orijinalle karşılaştıran kaydırıcı"> | <img src="Documentation/images/tam-ekran.jpg" width="200" alt="Siyah ceket giydirilmiş sonuç"> |

<sub>Ekran görüntüleri Galaxy A34'ten alındı. Fotoğraftaki kişi yapay zekâ ile üretildi, gerçek biri değil. Sonuç FLUX.2 klein 4B ile oluşturuldu.</sub>

## Özellikler

- **Kıyafet ekleme:** Hazır katalog, galeri, Android paylaş menüsü veya doğrudan HTTPS görsel bağlantısı.
- **On kategori:** Tişört, gömlek, kazak, sweatshirt, ceket, pantolon, etek, elbise, şort ve tulum.
- **Akıllı kamera:** Duruşu telefonda denetler. Uygun poz sabit kalınca üç saniye sayıp çeker.
- **İki model:** Ayarlardan FASHN VTON v1.5 veya FLUX.2 klein 4B seçilir.
- **Karşılaştırma:** Kaydırıcıyla önce/sonra, tam ekran görünüm, galeriye kayıt ve cihazda kalan isteğe bağlı geçmiş.
- **Ev dışından kullanım:** Tailscale ile mobil veriden bağlanır, modemde port açılmaz.
- **Kalite denetimi:** Uygunsuz fotoğrafları reddeder, bozuk olduğunu algıladığı çıktıları göstermez.

## Nasıl çalışır?

```mermaid
flowchart LR
    Phone["Android uygulaması<br/>Unity, C#, Java"] -->|"Fotoğraflar + erişim kodu"| API["FastAPI sunucusu<br/>kendi bilgisayarın"]
    API --> Queue["Bellekte iş kuyruğu"]
    Queue --> Worker["Tek model işçisi"]
    Worker --> FASHN["FASHN VTON v1.5"]
    Worker --> FLUX["FLUX.2 klein 4B"]
    API -->|"JPEG sonuç"| Phone
```

1. Uygulama kişi ve kıyafet görselini bilgisayarındaki sunucuya gönderir.
2. Sunucu görselleri ve pozu denetler, işi kuyruğa alır.
3. Seçili model sonucu üretir. Ekran kartında aynı anda tek model durur.
4. Telefon sonucu indirir ve sunucudaki kopyayı sildirir. Silinemezse sonuç en çok 15 dakika bellekte kalır.

Ayrıntılar ve API tablosu: [Teknik mimari](Documentation/ARCHITECTURE.md).

### Hangi model?

| | FASHN VTON v1.5 | FLUX.2 klein 4B |
| --- | --- | --- |
| Durum | Varsayılan | İsteğe bağlı, ayrıca ComfyUI ve model dosyaları ister |
| Güçlü yanı | Sanal prova için eğitilmiş, kurulumu daha kolay | Denemelerde kumaş ve kıvrımlar daha gerçekçi |
| Zayıf yanı | Bazı fotoğraflarda kıyafet yerine tam oturmuyor | Kıyafetin rengi, boyu ve küçük ayrıntıları kayabiliyor |
| Üretim süresi | 56–65 sn | 29–40 sn, ilk işte ek yükleme süresi |

Süreler RX 7700 XT üzerinde, ağ aktarımı hariç ölçüldü. Bilgisayar yeni açıldığında ilk prova yaklaşık iki dakika sürebilir.

## Gereksinimler

- **Bilgisayar:** Windows 11 ve Python 3.12. AMD GPU yolu RX 7700 XT 12 GB ve ROCm 10.2 ile doğrulandı. CPU ile de çalışır ama çok daha yavaştır. NVIDIA GPU denenmedi.
- **Telefon:** Android 10 veya üzeri, ARM64.
- **APK derlemek için:** Unity 6000.3.25f1, Android Build Support, SDK API 36, NDK r27c ve OpenJDK 17.

Model ağırlıkları ve hazır APK bu depoda yok. Ağırlıkları kurulum betikleri resmi kaynaklarından indirir.

## Hızlı başlangıç

PowerShell'i proje klasöründe aç.

**1. Sunucuyu kur.** `-Python` ile Python 3.12'nin yolunu ver. Betik kütüphaneleri ve model dosyalarını indirir.

```powershell
.\Scripts\setup_ai.ps1 -Python "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
```

AMD ekran kartın varsa ROCm ortamını da kur:

```powershell
.\Scripts\setup_rocm.ps1 -Python "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
.\Scripts\test_gpu.ps1
```

**2. APK'yı derle** ve `Builds/VirtualFitAI.apk` dosyasını telefona yükle.

```powershell
.\Scripts\build_android.ps1
```

**3. Sunucuyu telefona aç.** Betik bilgisayarın yerel IP adresini sorar.

```powershell
.\Scripts\start_phone_demo.bat
```

**4. Bağlan.** Telefon aynı ağdayken **Ayarlar** ekranına sunucunun gösterdiği IP adresini, portu ve erişim kodunu yaz, **Bağlantıyı Test Et**'e dokun.

**5. Dene.** **Kıyafet Dene** ile fotoğrafını ve kıyafeti seç, **Yapay Zekâ ile Dene**'ye dokun. En iyi sonuç için baş ve ayaklar görünsün, ışık iyi olsun ve telefon gövdeni kapatmasın.

FLUX, Tailscale, otomatik başlatma ve WSL2 adımları [INSTALLATION.md](INSTALLATION.md) içinde.

## Gizlilik ve güvenlik

- Fotoğraflar yalnızca telefonla kendi sunucun arasında gider, bir bulut yapay zekâ servisine gönderilmez.
- Telefon bağlantılarında her istek erişim kodu ister. Tailscale modunda kod Windows hesabına bağlı olarak şifreli saklanır.
- Yerel ağ modu HTTP kullanır, yani aynı ağdaki trafik şifrelenmez. Yalnızca güvendiğin ağda kullan. Tailscale bağlantısı şifrelidir.
- Yalnızca kendi fotoğrafını veya izni olan yetişkinlerin fotoğraflarını kullan.

## Bilinen sınırlar

- Bu bir demo projesidir. Sonuç bir önizlemedir, gerçek beden uyumunu göstermez.
- FLUX'ta siyah kıyafet koyu griye kayabilir, düğme veya cep gibi ayrıntılar değişebilir.
- Kalite denetimi her bozuk sonucu yakalamaz.
- FLUX telefonda sentetik fotoğraflarla sınandı, gerçek kişi fotoğrafıyla henüz sınanmadı.

Neyin nasıl test edildiği [TEST_REPORT.md](TEST_REPORT.md) içinde.

## Proje yapısı

| Klasör | İçerik |
| --- | --- |
| `MobileApp/` | Unity projesi, Android kamera ve medya köprüsü |
| `Backend/` | FastAPI sunucusu, iş kuyruğu, erişim kodu, testler |
| `AI/` | Model uyarlamaları, poz ve çıktı denetimi, FASHN kaynak kodu |
| `Scripts/` | Kurulum, başlatma, test ve derleme betikleri |
| `Documentation/` | Mimari, sistem denetimi, ekran görüntüleri |

## Testler

```powershell
.\.venv\Scripts\python.exe -m pip install -r Backend/requirements-test.txt
.\Scripts\run_tests.ps1
.\Scripts\test_unity.ps1
```

İlk betik sunucu testlerini, ikincisi Unity Play Mode testlerini çalıştırır.

## Lisanslar

FASHN VTON v1.5 kaynak kodu Apache 2.0 lisanslıdır ve bu depoda uyarlanmış olarak bulunur. FASHN Human Parser, NVIDIA SegFormer lisans koşullarını devralır. Ticari kullanımdan önce [üçüncü taraf lisanslarını](THIRD_PARTY_LICENSES.md) incele. Projenin kendi kodu için henüz bir lisans seçilmedi.
