# Teknik mimari

```mermaid
flowchart LR
    Phone[Unity Android] -->|Yerel HTTP ve erişim kodu| API[FastAPI]
    API --> Queue[Bellekte sınırlı işlem kuyruğu]
    Queue --> Worker[Tek model işçisi]
    Worker --> Models[FASHN VTON v1.5 · DWPose · Human Parser]
    API -->|JPEG sonucu| Phone
    Phone -->|Kullanıcının seçimi| Gallery[Android galerisi veya uygulama geçmişi]
```

## Sunucu

- Uvicorn tek işlemde çalışır. İlk iş modeli yükler ve sonraki işlerde aynı modeli kullanır. ONNX Runtime açıkça CPU sağlayıcısıyla başlatılır. FASHN Human Parser CPU'da çalışır.
- Sunucu iki girişin MIME türünü ve Pillow ile gerçek biçimini eşleştirir. Tek kareli JPEG, PNG ve WebP, dosya başına 10 MB ve 20 megapiksel sınırları kullanılır. EXIF yönü uygulanır, metadata atılır ve uzun kenar 1536 piksele indirilir. Kıyafet URL'sini Android indirir. Backend bir URL almaz.
- En fazla üç iş sırada bekler ve bir model çağrısı çalışır. Sonuçlar bellekte en çok 15 dakika saklanır. `DELETE` sıradaki işi çıkarır. Model çağrısı devam ediyorsa sonuç atılır ve sonraki iş mevcut çağrı döndükten sonra başlar.
- Model çalışırken ağ erişimi gerektirmez. Fotoğraflar cihaz ile seçilen yerel sunucu arasında kalır. Okunabilir sonuç indirilir indirilmez Android istemcisi sunucudaki kopyayı silmeye çalışır.

## API

| Yöntem | Adres | İşlev |
| --- | --- | --- |
| GET | `/health` | Sunucu ve model yükleme durumu |
| GET | `/system-info` | Model adı, uygulama sürümü ve yüklemeden sonra aygıt bilgisi |
| POST | `/try-on` | `person`, `garment`, `category` ve isteğe bağlı `photo_type` içeren multipart istek. `202` ve iş kimliği döner. |
| GET | `/jobs/{job_id}` | Durum ve geçen süre |
| GET | `/results/{job_id}` | Hazırsa JPEG, aksi hâlde `409` |
| DELETE | `/jobs/{job_id}` | Bekleyen işi iptal eder veya saklanan sonucu siler |

`category` değerleri `tops`, `bottoms` ve `one-pieces`. `photo_type` değerleri `flat-lay` ve `model`. Modelin gerçek bir ilerleme yüzdesi uygulamada gösterilmez. Yerel ağ modunda istemci `Authorization: Bearer <erişim kodu>` gönderir.

## Unity ve Android

- Editör scripti `VirtualFit.unity` sahnesi ve `VirtualFitAI.prefab` oluşturur. C# kodu çalışma anında safe area içinde kaydırılabilir Unity UI ekranlarını kurar.
- Java köprüsü Android'in kamera uygulamasını yetkilendirilmiş özel bir URI ile açar, sistem dosya seçicisinden giriş alır ve Android paylaşım menüsünde görselleri kabul eder. `ImageDecoder` görseli yönlendirir ve boyutunu sınırlar. MediaStore kullanıcının kaydettiği JPEG'i `Pictures/VirtualFit AI` altında yayınlar. Uygulama yalnızca gerekli URI için kamera uygulamasına geçici erişim verir.
- Geçmiş, kullanıcı **Geçmişe Ekle** dediğinde yalnızca sonuç JPEG'ini uygulamanın özel dizininde tutar.

## Model uyarlaması

Resmi kaynak arşivi `194a30deb69ebf9acc445a13a8695a0d85aa16ea` commit'inden alındı. Yereldeki arşiv ile dosya bazında SHA-256 karşılaştırması fark göstermedi. `AI/engine.py` resmi `TryOnPipeline` sınıfını genişletir. Kayıtlı model ağırlıkları ve örnekleme yordamı resmi kaynakla aynıdır. Uyarlama yardımcı modelleri CPU'ya alır, çalışma zamanında ağ erişimini kapatır ve isteğe bağlı daha küçük tuval ile veri tipi sağlar. Windows ROCm ortamı, sürücüye görünen entegre GPU yerine ilgili `gfx1101` aygıtını seçer. MIOpen yazılabilir proje önbelleğini kullanır.
