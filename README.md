# VirtualFit AI

VirtualFit AI, Android telefondaki bir kişi fotoğrafı ile kıyafet görselini bilgisayarında çalışan FASHN VTON v1.5 modeline gönderir. Türkçe Unity uygulamasında sonucu kaydırıcıyla karşılaştırabilir, Android galerisine kaydedebilir veya cihazdaki geçmişe ekleyebilirsin.

## Telefon demosu

1. `Builds/VirtualFitAI.apk` dosyasını Android 10 veya üzeri ARM64 telefona kur. Samsung Galaxy A34 bu hedefe uygun.
2. Bilgisayarda `Scripts/start_phone_demo.bat` dosyasını aç. Bilgisayarın yerel IPv4 adresini gir. Açılan pencereyi açık tut.
3. Telefonu bilgisayarla aynı güvenilir ağa bağla. Uygulamada **Ayarlar** üzerinden sunucunun gösterdiği IP adresini, portu ve erişim kodunu gir. **Bağlantıyı Test Et** ile kaydet.
4. **Kıyafet Dene** ile kişi fotoğrafı çek veya seç. Kıyafeti katalogdan, galeriden ya da doğrudan HTTPS görsel bağlantısından ekle. **Yapay Zekâ ile Dene** düğmesine dokun.
5. **Fotoğrafı Kaydet** sonucu Android galerisine ekler. **Geçmişe Ekle** ayrı bir tercihtir ve yalnızca sonuç fotoğrafını cihazda tutar.

PC üzerinden yerel deneme için `Scripts/start_server.bat` dosyasını aç. Başlatıcı doğrulanmış RX 7700 XT ortamını tercih eder ve gerekirse CPU kullanır. Varsayılan adres `http://127.0.0.1:8000`. `Scripts/stop_server.bat` sunucuyu güvenli şekilde durdurur.

- [Kurulum ve çalıştırma](INSTALLATION.md)
- [Teknik mimari](Documentation/ARCHITECTURE.md)
- [Sistem envanteri](Documentation/SYSTEM_CHECK.md)
- [Doğrulama ve bilinen sınırlamalar](TEST_REPORT.md)
- [Güncel proje durumu](PROJECT_STATUS.md)
- [Üçüncü taraf lisansları](THIRD_PARTY_LICENSES.md)
