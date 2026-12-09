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

`Scripts/start_server.bat` AMD GPU ortamını sınar ve uygunsa GPU ile başlar. CPU'ya geçerse bu Ryzen 7 7800X3D için bfloat16 kullanır. İki durumda da demo profili 288 × 432 tuval ve 10 örnekleme adımı kullanır. Başka bir CPU'da float32 için `Scripts/start_server.ps1` kullan. `-FullQuality` ile 576 × 864 tuval ve 20 adım seçilebilir. Bu profil belirgin şekilde daha uzun sürer. Girdi en/boy oranına göre çıktı kenarları kırpılabilir.

## AMD GPU

### Windows üzerinde ROCm

AMD'nin güncel ROCm 10.2 tablosu, RX 7700 XT'nin `gfx1101` mimarisini ve Adrenalin 26.11.2 sürücüsünü kapsar. Windows 11 25H2 resmi doğrulama sürümüdür. Bu makine 26H2 kullanıyor. Kurulum ayrı `.venv-rocm` ortamına yapılır. [AMD uyumluluk tablosu](https://rocm.docs.amd.com/en/docs-10.2.0/compatibility/compatibility-matrix.html) · [AMD PyTorch kurulumu](https://rocm.docs.amd.com/projects/ai-ecosystem/en/latest/frameworks/pytorch/install.html?rocm-ver=10.2.0)

```powershell
.\Scripts\setup_rocm.ps1
.\Scripts\test_gpu.ps1
.\Scripts\start_server.ps1 -Rocm
```

Yerel ağ için aynı komuta `-PhoneDemo` ekle. Gerçek AMD tensör testi `torch.version.hip`, cihaz adı ve `cuda` aygıtında oluşan matris çarpımının sonucu üzerinden doğrulama yapar. FASHN üst giyim denemesi Windows ROCm ortamında 26,29 saniyede gerçek görsel verdi. DWPose ve Human Parser aşamaları CPU üzerinde çalışır. MIOpen kullanıcı veritabanı ve çekirdek önbelleği projenin `.cache/miopen` dizinine yazılır.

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

## Android APK

Unity 6000.3.25f1, Android Build Support, Android SDK API 36, NDK r27c ve OpenJDK 17 gereklidir. Unity proje klasörü `MobileApp`. `Scripts/build_android.ps1` sahneyi ve prefabı hazırlar, ardından `Builds/VirtualFitAI.apk` dosyasını üretir. APK Android 10+ ARM64 hedefli yerel demo paketidir. [Unity Android bağımlılıkları](https://docs.unity3d.com/6000.3/Documentation/Manual/android-supported-dependency-versions.html)

```powershell
.\Scripts\build_android.ps1
```

Cihaz testi için USB hata ayıklamayı aç, telefonu bağla ve ekrandaki ADB yetkisini ver. APK'nın kurulumunu dosya yöneticisinden veya Unity Android SDK içindeki ADB ile yap. Windows güvenlik duvarı bağlantıyı engelliyorsa yalnızca seçilen TCP portu için Özel ağ ve yerel alt ağdan gelen bağlantılara izin ver. Yönlendiricide internetten port açma.

Yerel HTTP fotoğrafları ağda şifrelemez. Kontrollü demoda güvendiğin ağ ve izinli fotoğraflar kullan. Bir üretim yayını HTTPS ve ayrı erişim tasarımı gerektirir.
