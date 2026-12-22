# Kurulum ve çalıştırma

## Windows CPU kurulumu

Projeyi bu bilgisayarda `C:\VirtualFitAI` üzerinde hazırladık. Gereksinimdeki `D:` sürücüsüne ortamdan erişilemiyordu. Scriptler proje kökünü kendi konumlarından bulur. Python 3.12.10 bu bilgisayarda `.tools/Python312` altında kurulu. Taşınan projede [Python 3.12 Windows kurucusu](https://www.python.org/downloads/release/python-31210/) kullanılabilir. Python kurucusunu kullanıcı kapsamına kur ve gerekirse `-Python` ile yolunu ver.

```powershell
.\Scripts\setup_ai.ps1
.\Scripts\test_gpu.ps1 -Cpu
.\.venv\Scripts\python.exe -m pip install -r Backend/requirements-test.txt
.\Scripts\run_tests.ps1
```

`setup_ai.ps1` CPU PyTorch, FastAPI, FASHN ve yardımcı kütüphaneleri `.venv` içine kurar. İndirilecek ağırlıklar için resmi Hugging Face kaynakları kullanılır. Doğrulanan dosyalar yeniden indirilmez. Sunucu model dosyalarını yerel önbellekten okur.

`Scripts/start_server.bat` AMD GPU ortamını sınar ve uygunsa GPU ile başlar. CPU yolu resmi `float32` hassasiyetini kullanır. Her iki yolda model tuvali 576 × 864, varsayılan örnekleme adımı 30. `-FullQuality` 50 adım seçer. FASHN dolguyu kaldırırken kişi kadrajının en/boy oranını korur. Karşılaştırma için sunucu aynı kadrajın ve boyutun orijinalini de döndürür.

## AMD GPU

### Windows üzerinde ROCm

AMD'nin güncel ROCm 10.2 tablosu, RX 7700 XT'nin `gfx1101` mimarisini ve Adrenalin 26.11.2 sürücüsünü kapsar. Windows 11 25H2 resmi doğrulama sürümüdür. Bu makine 26H2 kullanıyor. Kurulum ayrı `.venv-rocm` ortamına yapılır. [AMD uyumluluk tablosu](https://rocm.docs.amd.com/en/docs-10.2.0/compatibility/compatibility-matrix.html) · [AMD PyTorch kurulumu](https://rocm.docs.amd.com/projects/ai-ecosystem/en/latest/frameworks/pytorch/install.html?rocm-ver=10.2.0)

```powershell
.\Scripts\setup_rocm.ps1
.\Scripts\test_gpu.ps1
.\Scripts\start_server.ps1 -Rocm
```

Yerel ağ için aynı komuta `-PhoneDemo` ekle. AMD tensör testi `torch.version.hip`, cihaz adı ve GPU'da oluşan matris çarpımının sonucunu doğrular. Windows GPU başlatıcısı RX 7700 XT'de ölçülen deneysel ROCm dikkat çekirdeğini etkinleştirir. Önceden `TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL=0` ayarlayarak bu seçimi kapatabilirsin. DWPose, Human Parser ve MediaPipe CPU üzerinde çalışır. MIOpen önbelleği proje içindeki `.cache/miopen` dizinine yazılır.

### WSL2 üzerinden ROCm

WSL, ayrı bir GPU kurulum yoludur. Windows WSL 3.0.5 ve Sanal Makine Platformu kurulumunda yeniden başlatma istedi. Ubuntu ilk açılışı ve GPU doğrulaması için önce Windows'u yeniden başlat. `wsl --status` sonrasında sanallaştırma hatası sürerse UEFI'deki SVM ayarını kontrol et. Ubuntu'nun ilk açılışında kullanıcı hesabını ve parolasını oluştur.

```powershell
wsl --install -d Ubuntu-24.04
wsl --list --verbose
```

Ubuntu içinde AMD'nin ROCDXG 7.2.1 yönergesine göre uyumlu Windows sürücüsünü ve ROCDXG çalışma zamanını doğrula. `python3.12-venv` kurulu olmalı. [AMD WSL rehberi](https://rocm.docs.amd.com/projects/radeon-ryzen/en/latest/docs/install/installrad/wsl/howto_wsl.html) · [ROCDXG](https://github.com/ROCm/librocdxg)

```bash
cd /mnt/c/VirtualFitAI
bash Scripts/setup_wsl.sh
bash Scripts/run_wsl.sh -m Scripts.test_gpu
bash Scripts/run_wsl.sh -m AI.benchmark --name wsl-tops
bash Scripts/run_wsl.sh
```

Önce Windows'tan `http://127.0.0.1:8000/health` bağlantısını dene. Telefon için Windows ve WSL'de birer ayrı sunucu başlatma. WSL'yi yerel ağa açmak gerekiyorsa Microsoft'un yansıtılmış ağ yönergesindeki tek port için Hyper-V kuralını, güvenilir ağ ve gerekli kaynak adresleriyle sınırla. Sunucuyu WSL'nin gördüğü özel IP'ye bağla. Sistem ağ ayarını değiştirmek yönetici işlemi gerektirir. [Microsoft WSL ağ rehberi](https://learn.microsoft.com/windows/wsl/networking)

## İkinci model: FLUX.2 klein 4B

İsteğe bağlıdır. Sunucu, `C:\AssetStudio\ComfyUI_windows_portable` altındaki AMD ComfyUI kurulumunun Python'unu ve şu dosyaları salt okunur kullanır. Başka bir klasör için `VIRTUALFIT_COMFYUI` ortam değişkenini ayarla.

- `models/diffusion_models/flux-2-klein-4b-fp8.safetensors`
- `models/text_encoders/qwen_3_4b_fp8_mixed.safetensors`
- `models/vae/flux2-vae.safetensors`

ComfyUI'yi açmaya gerek yoktur. Sunucu modeli ayrı süreçte çalıştırır, fotoğrafları bellekten aktarır ve yeni port açmaz. Dosyalar eksikse FASHN çalışmaya devam eder. ComfyUI güncellenirse FLUX provasını yeniden dene.

## Ev dışından erişim (Tailscale)

Model evdeki bilgisayarda çalışır. Telefon ve tablet bilgisayara Tailscale'in şifreli ağı üzerinden bağlanır. Modemde port açılmaz.

1. Bilgisayara [Tailscale](https://tailscale.com/download) kur ve giriş yap. Kurulum yönetici onayı ister.
2. Galaxy A34 ve Tab A9+'a Play Store'dan Tailscale kur, aynı hesapla gir ve Android VPN iznini onayla.
3. Sunucuyu başlat. Adres Tailscale'den okunur ve bu bilgisayara ait olduğu doğrulanır.

```powershell
.\Scripts\start_server.ps1 -Rocm -Tailscale
```

4. `Scripts/show_access_code.bat` erişim kodunu gösterir. Kod ilk kullanımda üretilir, bu Windows hesabına bağlı olarak `.runtime/access-code.bin` içinde şifreli saklanır ve günlüğe yazılmaz. Yenilemek için sunucuyu durdur, bu dosyayı sil ve sunucuyu yeniden başlat.
5. Uygulamada **Ayarlar → Tailscale** seç. Bilgisayarın `100.x.y.z` adresini, `8000` portunu ve erişim kodunu gir, **Bağlantıyı Test Et** ile kaydet. Yerel Ağ ayarları ayrı saklanır.

   Tailscale açık görünürken sunucuya ulaşılamazsa telefonda Tailscale bağlantısını kapatıp aç ve yeniden dene.

### Erişimi iki cihazla sınırlama

Varsayılan Tailscale politikası tailnet içindeki bütün cihazlara izin verir. İzinler toplanır, bu yüzden aşağıdaki kural yalnızca varsayılan "her şeye izin ver" kuralının **yerine** yazılırsa sınırlama sağlar. Tailnet'i başka işlerde de kullanıyorsan o izinleri ayrıca ekle. [Tailscale yönetim paneli](https://login.tailscale.com/admin/acls/file) içinde örnek adresleri kendi cihazlarının adresleriyle değiştir:

```json
{
  "hosts": {
    "virtualfit-pc": "100.64.0.1",
    "galaxy-a34": "100.64.0.2",
    "galaxy-tab": "100.64.0.3"
  },
  "grants": [
    { "src": ["galaxy-a34", "galaxy-tab"], "dst": ["virtualfit-pc"], "ip": ["tcp:8000"] }
  ],
  "tests": [
    { "src": "galaxy-a34", "accept": ["virtualfit-pc:8000"], "deny": ["virtualfit-pc:3389"] },
    { "src": "galaxy-tab", "accept": ["virtualfit-pc:8000"], "deny": ["virtualfit-pc:3389"] }
  ]
}
```

Kaynaklar: [politika sözdizimi](https://tailscale.com/docs/reference/syntax/policy-file), [grants](https://tailscale.com/docs/features/access-control/grants). Erişim kodu bu kuraldan bağımsız olarak her istekte zorunludur.

### Otomatik başlatma

```powershell
.\Scripts\autostart.ps1 -Action Install
```

`Install` yönetici hakkı istemez ve yeniden çalıştırılınca aynı görevi günceller. Diğer eylemler: `Start`, `Status`, `Stop` (bir sonraki oturuma kadar durdurur), `Remove` (tamamen kapatır). Günlük `.runtime/autostart.log`.

- Görev **Windows oturumu açılınca** başlar. Bilgisayar yeniden başlayıp oturum ekranında kalırsa sunucu çalışmaz. Oturumsuz görev yönetici hakkı istediği için ROCm bu durumda doğrulanmadı. Ölçmek istersen yönetici PowerShell'inde `Scripts/test_rocm_no_logon.ps1` çalıştır.
- Sunucu Tailscale'i bekler. Hazır değilse nedenini günlüğe yazar ve 10 saniyeden 5 dakikaya uzayan aralıklarla yeniden dener.
- Aynı portta ikinci sunucu açılmaz. Yerel Ağ modunu 8000'de kullanmak için önce `-Action Stop` çalıştır.
- Bilgisayar uykudayken erişim olmaz.

## Android APK

Unity 6000.3.25f1, Android Build Support, Android SDK API 36, NDK r27c ve OpenJDK 17 gereklidir. Unity proje klasörü `MobileApp`. `Scripts/build_android.ps1` sahneyi ve prefabı hazırlar, ardından `Builds/VirtualFitAI.apk` dosyasını üretir. APK Android 10+ ARM64 hedefli yerel demo paketidir. [Unity Android bağımlılıkları](https://docs.unity3d.com/6000.3/Documentation/Manual/android-supported-dependency-versions.html)

```powershell
.\Scripts\build_android.ps1
```

`-OutputName VirtualFitAI-1.1.0.apk` seçeneği sürümlü bir paket üretir. Derleme, Google Maven üzerinden CameraX ve MediaPipe Tasks Vision indirir. `Scripts/setup_pose.ps1`, hem APK hem sunucu için gereken Pose Landmarker Lite dosyasını indirir ve SHA-256 değerini doğrular.

Cihaz testi için USB hata ayıklamayı aç, telefonu bağla ve ekrandaki ADB yetkisini ver. APK'nın kurulumunu dosya yöneticisinden veya Unity Android SDK içindeki ADB ile yap. Windows güvenlik duvarı bağlantıyı engelliyorsa yalnızca seçilen TCP portu için Özel ağ ve yerel alt ağdan gelen bağlantılara izin ver. Yönlendiricide internetten port açma.

Yerel HTTP fotoğrafları ağda şifrelemez. Kontrollü demoda güvendiğin ağ ve izinli fotoğraflar kullan. Bir üretim yayını HTTPS ve ayrı erişim tasarımı gerektirir.

## Geliştirici kayıtları

Yalnızca izinli test görselleri kullanılan bir sunucu oturumunda `VIRTUALFIT_TEST_CAPTURE=1` ayarla. Sunucu, yüklenen kaynak JPEG/PNG/WebP baytlarını, EXIF yönü düzeltilmiş ve kadrajlanmış kişi görsellerini, FASHN girdilerini, DWPose görsellerini, ayrıştırma etiketlerini, ham ve indirilen sonuçları, parametreleri, süreyi ve hata nedenini `TestResults/diagnostics/<iş-kimliği>` altında saklar. Android'de daha önce oluşturulmuş kaynak dosyanın özgün baytlarına bu sunucu kaydı erişmez. Normal kullanım için değişkeni kaldır. Kamera analizi telefonda çalışır. MediaPipe'ın dağıtılan paketlerinde kullanım ve performans telemetrisi bulunabilir. [MediaPipe gizlilik notu](https://developers.google.com/edge/mediapipe/solutions/tasks#mediapipe_tasks_privacy_notice)
