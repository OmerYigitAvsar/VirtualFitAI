# Test raporu · 9 Aralık 2026

## Sistem ve model

- Python 3.12.10 izole ortamda çalıştı. CPU PyTorch, torchvision ve ONNX Runtime içe aktarıldı. Matris çarpımı beklenen sonucu verdi. Ana ağırlık ve iki DWPose dosyası resmi SHA-256 değerleriyle eşleşti.
- FASHN Human Parser 930 ağırlık girdisini CPU'da yükledi. Windows sembolik bağlantı desteği uyarısına rağmen proje önbelleği ve çevrimdışı çıkarım çalıştı.
- Üç kategori gerçek FASHN VTON çıktısı verdi. Küçük CPU profili PyTorch 2.9.1+cpu, bfloat16, 10 örnekleme adımı ve 288 × 432 model tuvali ile çalıştı. Bellek sütunu çalışan işlemin örneklenen tepe RSS değeridir. Bu işlemler CPU kullandığı için VRAM ölçümü uygulanmaz.

| Kategori | Çıktı | Çözünürlük | Model yükleme | Üretim | Tepe RAM |
| --- | --- | --- | --- | --- | --- |
| Üst giyim, resmi örnek | `TestResults/tops-compact.jpg` | 288 × 432 | 7,71 sn | 122,41 sn | 6.123 MiB |
| Alt giyim, indigo kot | `TestResults/bottoms.jpg` | 288 × 432 | 7,56 sn | 141,12 sn | 6.247 MiB |
| Tek parça, mürdüm elbise | `TestResults/one-pieces.jpg` | 288 × 432 | 8,58 sn | 144,27 sn | 6.185 MiB |
| Üst giyim, tam tuval ve 20 adım | `TestResults/tops.jpg` | 576 × 864 | 5,41 sn | 1.255,06 sn | 7.374 MiB |

Üst giyim çıktısında siyah tişört ve baskı görünür. Alt giyim ve tek parça sonuçlarında oturan poz, kumaş geçişlerinde ve el çevresinde bozulma oluşturdu. CPU profili yaklaşık iki dakika veya daha uzun sürdüğü için etkileşimli sunumda bekleme gerektirir.

## AMD GPU

- Windows ROCm Core SDK 10.2.0, PyTorch `2.15.0+rocm10.2.0`, torchvision `0.29.2+rocm10.2.0`, HIP `7.17.26434`. Gerçek matris çarpımı ayrık RX 7700 XT `gfx1101` üzerinde geçti.
- Üç kategori bfloat16, 10 adım ve 288 × 432 çözünürlükte gerçek JPEG üretti. Tepe VRAM, PyTorch'un ayrılmış bellek ölçümüdür.
- İlk GPU model çağrısında MIOpen varsayılan kullanıcı dizinine yazamadı. Kullanıcı veritabanı ve çekirdek önbelleği proje altına yönlendirilince çıkarım çalıştı. Paket, sistem performans veritabanı ve isteğe bağlı sezgisel dosyalar için uyarı verdi. Tam tuval GPU denemesi birkaç adım sonrası süresi nedeniyle durduruldu ve demo küçük tuval ile doğrulandı.

| Kategori | Çıktı | Model yükleme | Üretim | Tepe RAM | Tepe VRAM |
| --- | --- | --- | --- | --- | --- |
| Üst giyim | `TestResults/rocm-tops-compact.jpg` | 6,77 sn | 26,29 sn | 6.279 MiB | 2.588 MiB |
| Alt giyim | `TestResults/rocm-bottoms-compact.jpg` | 8,95 sn | 55,96 sn | 6.336 MiB | 2.588 MiB |
| Tek parça | `TestResults/rocm-one-pieces-compact.jpg` | 8,25 sn | 54,38 sn | 6.168 MiB | 2.588 MiB |

## FastAPI

- 127.0.0.1 üzerinde Uvicorn başladı. İki ardışık gerçek FASHN işi POST, iş sorgusu, JPEG indirme ve DELETE akışını tamamladı. İlk iş resmi üst giyim çiftiyle 327 saniyede tamamlandı. İkinci iş başka bir kişi fotoğrafı ve katalogdaki ekru gömlekle 138 saniyede tamamlandı. İlk iş yüklemeyi ve aynı anda yürütülen diğer ölçümlerin işlemci yükünü de içerir. Model her iki işte aynı süreçte kaldı.
- Yerel ağda AMD GPU üzerinden iki ardışık gerçek API işi 37 ve 14 saniyede tamamlandı. İlk iş model yüklemeyi de içerir. Sistem bilgisi `GPU` ve `2.15.0+rocm10.2.0` döndürdü. Her iki JPEG indirildi ve iş silindikten sonra tekrar indirilemedi.
- Tek tıklamalı başlatıcı GPU tensör denetimini geçti, deneme portunda `/health` yanıtı verdi ve durdurma betiği ile kapandı.
- Dört otomatik test bağlantı ve eksik iş kimliği, dosya doğrulaması ve istek sınırı, yerel erişim kodu, kuyruk doluluğu, iptal ve bellek hatası mesajını doğruladı. Kısıtlı terminalde Windows yerel soketi açılmadığı için test, yerel soket izniyle yeniden çalıştırıldı. Starlette `httpx` uyumluluk uyarısı verdi.

## Android

- Unity ilk sahne üretiminde boş, kaydedilmemiş sahneye ek sahne açamadı. Batch modunda boş sahne tek sahne olarak oluşturuldu ve Android derlemesi başarıyla tekrarlandı.
- `Builds/VirtualFitAI.apk` Android API 29 minimum, API 36 hedef, `arm64-v8a`, `com.virtualfitai.app`, sürüm `1.0.0`. `apksigner` v2 imzasını doğruladı. SHA-256 `3d2d7e3b6cb90649e74729b998081dbd75f7394f41fa829adde7b673fd5e29c3`.
- İki Unity Play Mode testi katalogdan kişi fotoğrafına geçişi, ayar ve yardım ekranlarını, dikey kaydırmayı ve safe area yerleşimini doğruladı. Bu testler editörde çalıştı.

Galaxy A34 (`SM_A346E`, Android 16, 1080 × 2340) USB yetkilendirmesinden sonra APK'yı kurdu ve açtı. İlk telefon görüntüsünde ana sayfa başlığı kenardan taşıyordu. Yerleşim ofseti düzeltildi ve yeni APK tekrar yüklendi. Ayarlar ekranı Wi‑Fi üzerinden FASHN sunucusuna bağlandı. Kodsuz telefon isteği Türkçe `401` yanıtı aldı. Sistem galerisinden resmi örnek kişi görseli seçilip önizlendi. Katalog ve doğrudan HTTPS görsel önizlemesi görüldü. [HTTPS test görseli](https://commons.wikimedia.org/wiki/File:T-shirt2.jpg)

Katalogdaki siyah ceket ve resmi örnek kişi fotoğrafı telefon uygulamasından Windows AMD sunucusuna gönderildi. Oluşturulan sonuç telefona döndü. Kaydırıcının karşılaştırma maskesini değiştirdiği görüntü farkıyla doğrulandı. Tam ekran görüntülendi. MediaStore ile galeriye yazılan JPEG telefondan geri alındı ve Pillow ile 288 × 432 olarak doğrulandı. Sonuç, kullanıcı işlemiyle uygulama geçmişine eklenip listelendi. Çıktı `TestResults/phone-generated.jpg`.

Samsung kamera uygulaması VirtualFit AI içinden açıldı. Çekim onaylandığında kişi önizlemesinin **Devam Et** düğmesi etkinleşti. Kamera kontrolünde alınan geçici görüntü diskte tutulmadı. Android `ACTION_SEND` ile `content://` URI üzerinden üretilmiş test JPEG'i uygulamaya paylaşıldı ve kıyafet önizlemesinde görüntülendi.

Aynı cihazda 1080 × 2340 fiziksel çözünürlükte ve geçici 720 × 1280 çözünürlükte ana ekran ile katalog görüntülendi. 720 × 1280'de son katalog satırına kaydırma ile ulaşıldı. Cihazın önceki görüntü ayarı test sonunda geri yüklendi.

Demo sunucusu kapatıldığında **Bağlantıyı Test Et**, yerel ağ, IP adresi ve sunucu durumunu kontrol etmeyi söyleyen Türkçe hata mesajını gösterdi.

## Bilinen sınırlamalar

- Bilgisayar ile telefon arasında kontrollü demo için yerel HTTP kullanılır.
- Başlamış model çağrısı iptal sonrasında arka planda tamamlanır. Sonuç atılır. Sıradaki iş hemen çıkarılabilir.
- İnternet bağlantısı ekleme yalnızca doğrudan HTTPS JPEG ve PNG görsellerini kabul eder. Galeri seçicisi Android'in desteklediği görselleri JPEG'e dönüştürür.
- Android API 29 ve üstü, ARM64. Ürün sayfalarından otomatik görsel çıkarma yoktur.
