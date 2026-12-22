# Proje durumu

## VirtualFit AI 1.3.0

Ayarlar ekranında FASHN veya FLUX.2 klein 4B seçiliyor. Varsayılan FASHN. Ekran kartında aynı anda tek model duruyor. Galaxy A34'te sentetik fotoğrafla FLUX provası hem Wi-Fi hem mobil veriyle tamamlandı. Gerçek kişi fotoğrafı henüz sınanmadı.

## VirtualFit AI 1.2.0

- Yerel Ağ modunun yanına ayrı Tailscale modu, şifreli saklanan erişim kodu ve oturum açılışında otomatik başlatma eklendi. A34 mobil veri üzerinden Tailscale ile bağlandı ve gerçek çıkarım tamamlandı. Tab A9+ kurulumu ve tailnet erişim kuralı bekliyor. Kullanım `INSTALLATION.md`, ölçümler `TEST_REPORT.md` içinde.

## VirtualFit AI 1.1.0

- 21 Aralık 2026 denetiminde demo sunucusu kapalıydı ve bilgisayarın adresi `<yerel-IP>` idi. Galaxy Tab A9+ son testinde `<yerel-IP>:8000` adresine bağlanmıştı. Galaxy A34 son testinde önceki `<yerel-IP>:8000` adresini kullanıyordu.
- Kararlı geri dönüş noktası `backup/pre-quality-camera` dalındaki `a9d44dc` commit'i. Önceki `Builds/VirtualFitAI.apk` dosyası korundu. Yeni imzalı paket `Builds/VirtualFitAI-1.1.0.apk` olarak üretildi ve Galaxy A34'e kuruldu.
- Önceki demo 288 × 432 ve 10 adım kullanıyordu. Resmi FASHN örneği 576 × 864, 30 ve 50 adımda geçerli çıktı verdi. Kullanıcının bahsettiği iki ekran görüntüsü ek klasöründe bulunamadı. Bu iki denemenin bozulma nedeni kesinleşmedi.
- Kamera ve galeri, Android'de MediaPipe ile poz kontrolüne bağlı. Galaxy A34'te ön ve arka kamera, geçersiz kadrajda pasif deklanşör, boydan fotoğrafın kabulü ve ayakları kesik fotoğrafın reddi doğrulandı. Tab A9+'ta kontrollü poz girdileriyle hareketin sayacı sıfırladığı ve sabitlik sağlanınca arka sensörün yaklaşık 5,14 saniyede otomatik çektiği doğrulandı.
- Galaxy A34'te lavanta tişört gerçek sonuç verdi. Galaxy Tab A9+'ta üç farklı sentetik kişiyle lavanta kapüşonlu, indigo pantolon ve mürdüm elbise provaları tamamlandı. Tablette eş kadrajlı kaydırıcı, tam ekran ve üç sonucun galeriye kaydı doğrulandı. İki kişinin bulunduğu kare tablet galerisinde ve sunucuda reddedildi. Otomatik çekilen karanlık ortam JPEG'i reddedildi. Canlı bir kişinin kamera önünde kabulü ve otomatik fotoğrafın Unity'ye dönüşü doğrulama bekliyor.
- Elbise testinde kaynak pantolonun boyanarak kaldığı görüldü. FASHN'ın kişi maskelemesi pantolonsuz olarak algılanan elbiselerde devreye giriyor. Sonuç kontrolü, elbisenin altında belirgin pantolon tespit ederse sonucu reddediyor. Düzeltilmiş akış aynı kişiyle tablette pantolon paçası görünmeyen elbise üretti. Düzeltme sonrası aynı kot pantolon girdisinin API sonucu önceki çıktı ile bayt bayt eşleşti.
- Gerçek çıkarım, karşılaştırma ve sonuç dosyaları hakkında güncel ölçümler `TEST_REPORT.md` altında. Alt tablodaki ilk sürüm ölçümleri geçmişi gösterir.

| Aşama | Durum | Doğrulama |
| --- | --- | --- |
| Sistem envanteri | Tamamlandı | Windows, donanım, Python ve Unity Android araçları gerçek komutlarla denetlendi. Hub yürütülebilir dosyası standart konumunda bulunamadı. |
| Ana model ağırlığı | Tamamlandı | 1.943.668.048 bayt ve SHA-256 resmi Hugging Face kaydıyla eşleşti. |
| AMD GPU | Tamamlandı | AMD ROCm 10.2.0 ile RX 7700 XT üzerinde tensör çarpımı ve 26,29 saniyelik gerçek FASHN çıkarımı doğrulandı. |
| CPU ile gerçek model | Tamamlandı | Üç kategori ve tam çözünürlükte resmi üst giyim örneği çıktı verdi. |
| FastAPI | Tamamlandı | Dört otomatik test ve iki ardışık gerçek API işi geçti. |
| Unity ve Android APK | Tamamlandı | İki Play Mode testi geçti. ARM64 Android APK üretildi, imza doğrulandı. |
| Galaxy A34 testi | Tamamlandı | APK kuruldu. Kamera, galeri, paylaşım, URL, katalog, gerçek Wi-Fi provası, karşılaştırma, galeri kaydı, geçmiş ve iki ekran çözünürlüğü doğrulandı. |
| Teslim dosyaları | Tamamlandı | İmzalı APK, gerçek model sonuçları, kurulum ve çalıştırma scriptleri, test raporu ve yerel Git kayıtları hazır. |

## Sonraki oturum için

- Yerel Windows GPU, WSL2'ye göre ilk tercih. WSL Windows bileşenleri yeniden başlatma bekliyor ve Ubuntu kurulu değil.
- Fiziksel cihaz testinde yalnızca bu uygulamaya ait APK ve izinli örnekler kullanılmalı.
- Ölçüm dosyaları `TestResults`, kurulum günlükleri `.tools`, Android derleme günlüğü `Builds` altında.
