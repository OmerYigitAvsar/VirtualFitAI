# VirtualFit AI

- Çalışma dizini `C:\VirtualFitAI`. Gereksinimdeki `D:` sürücüsü bu makinede bulunamadı.
- Önce `PROJECT_STATUS.md` ve `TEST_REPORT.md` dosyalarına bak. Yalnızca çalıştırılmış testleri başarılı olarak kaydet.
- Doğrulanmış Windows AMD GPU ortamı `.venv-rocm`, CPU ortamı `.venv` içinde. WSL2 seçeneği `INSTALLATION.md` dosyasında. Global CUDA paketlerini, sistem sürücülerini ve güvenlik duvarını değiştirme.
- FASHN resmi kaynakları `AI/fashn-vton-1.5` altında. Projeye özgü model uyarlamalarını `AI` içinde tut. Ağırlıkları, kullanıcı görsellerini ve APK dosyalarını Git'e ekleme.
- Backend varsayılan olarak `127.0.0.1:8000` adresini kullanır. Telefona açmak için yerel IP adresi seçilir. Ev dışı erişim `--tailscale` ile yalnızca Tailscale adresinde açılır. Modeli tek işçiyle çalıştır.
- Unity projesi `MobileApp` altında. Editör sürümünü `ProjectVersion.txt` dosyasından al. Kullanıcı arayüzü ve hata mesajları Türkçe olmalı.
