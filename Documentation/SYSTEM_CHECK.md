# Sistem denetimi · 9 Aralık 2026

| Denetim | Terminalde gözlenen sonuç |
| --- | --- |
| Windows | Windows 11 Pro 26H2, yapı `26300.9974`. |
| İşlemci | AMD Ryzen 7 7800X3D. PyTorch CPU yeteneği `AVX512`. |
| Bellek | `GlobalMemoryStatusEx` toplam `33.462.157.312` bayt gösterdi. Fiziksel kurulum yaklaşık 32 GB. |
| Depolama | İlk kontrolde C: üzerinde 363,38 GiB boş alan. Kullanılabilir sürücü C:. |
| AMD GPU | Radeon RX 7700 XT, kayıt defterinde `12.868.124.672` bayt VRAM. Entegre Radeon Graphics de algılandı. |
| AMD sürücüsü | Radeon RX 7700 XT Windows sürücüsü `32.0.32029.2010`, Adrenalin `26.11.2`. |
| Global Python ve pip | Microsoft Store kısayolu erişim hatası verdi. Kurulu yürütülebilir dosyadan Python `3.15.1`, pip `26.2.2` doğrulandı. |
| Global PyTorch | `2.15.0+cu132`, torchvision `0.29.2+cu132`, CUDA `13.2`, HIP `None`, `torch.cuda.is_available()` sonucu `False`. |
| FastAPI | Kararlı PyPI paketi `0.166.0` ve Uvicorn `0.56.0` iki proje ortamında kuruldu. Projenin başlangıç dizininde FastAPI master arşivi bulunmadı. |
| İzole CPU ortamı | Python `3.12.10`, PyTorch `2.9.1+cpu`, torchvision `0.24.1+cpu`. Gerçek CPU matris çarpımı `[[2, 3], [6, 11]]`. |
| İzole ROCm ortamı | Python `3.12.10`, PyTorch `2.15.0+rocm10.2.0`, torchvision `0.29.2+rocm10.2.0`, HIP `7.17.26434`, CUDA `None`. `gfx1101` RX 7700 XT üzerinde gerçek matris çarpımı geçti. |
| ONNX Runtime | `CPUExecutionProvider` doğrulandı. DWPose modeli bu sağlayıcı ile çalışıyor. |
| Git | `2.54.0.windows.1`, yerel depo `main`. |
| Unity Editor | `6000.3.25f1` proje sürümü ve kurulu yürütülebilir dosya. Ayrıca `6000.3.8f1`, `6000.5.0a7`, `6000.6.4f1` bulundu. |
| Unity Hub | `C:\Program Files\Unity\Hub\Editor` altında kurulum yönetimli Editor'lar bulundu. Hub uygulaması standart yürütülebilir dosya yolunda doğrulanamadı. |
| Unity Android Build Support | Sürüm `6000.3.25f1` altında dosyalar ve build programı doğrulandı. |
| Android SDK | `android-34`, `35`, `36`, `37.0`, Build Tools `36.0.0`. |
| Android NDK ve OpenJDK | NDK `27.2.12479018` (r27c), Temurin OpenJDK `17.0.18`. |
| ADB | Sürüm `1.0.41`, paket `36.0.0-13206524`. Yerel soket yetkisiyle daemon başladı. Aygıt listesi ilk kontrolde boştu. |
| WSL ve Ubuntu | İlk kontrolde WSL yoktu. Microsoft `wsl --install` WSL `3.0.5` ve Virtual Machine Platform kurdu, yeniden başlatma istedi. Varsayılan WSL sürümü 2. Ubuntu dağıtımı kayıtlı değil. |

## Ağırlık doğrulaması

`Get-FileHash`, 1.943.668.048 baytlık mevcut `model.safetensors` dosyası için `d6cd38286885bc29fa487ea9383f80ffeb95862e7747c630d42c5d3c05bdd35a` verdi. Bu değer [resmi Hugging Face dosya kaydı](https://huggingface.co/fashn-ai/fashn-vton-1.5/blob/main/model.safetensors) ile eşleşti. Dosya `AI/weights/model.safetensors` yoluna NTFS sabit bağlantısıyla eklendi.

DWPose için `yolox_l.onnx` SHA-256 `7860ae79de6c89a3c1eb72ae9a2756c0ccfbe04b7791bb5880afabd97855a411`, `dw-ll_ucoco_384.onnx` SHA-256 `724f4ff2439ed61afb86fb8a1951ec39c6220682803b4a8bd4f598cd913b1843`. İki değer resmi DWPose Hugging Face Git LFS kaydıyla eşleşti. Human Parser ağırlıkları resmi paket tarafından proje önbelleğine indirildi ve CPU ile yüklendi. [FASHN DWPose ağırlıkları](https://huggingface.co/fashn-ai/DWPose/tree/main) · [FASHN Human Parser](https://github.com/fashn-AI/fashn-human-parser)

## AMD uyumluluğu

Eski Windows ROCm 7.2.1 PyTorch tablosunda RX 7700 listeleniyor. RX 7700 XT için AMD'nin birleşik ROCm 10.2 tablosu ve `gfx1101` Windows PyTorch paketi bulunuyor. Kurulu Adrenalin 26.11.2 bu ROCm sürümünün Windows sürücüsü. AMD Windows 11 25H2 doğrulaması yayımlıyor. Sistemdeki 26H2 sonucu ayrıca ölçülüyor. [ROCm 7.2.1 Windows tablosu](https://rocm.docs.amd.com/projects/radeon-ryzen/en/latest/docs/compatibility/compatibilityrad/windows/windows_compatibility.html) · [ROCm 10.2 tablosu](https://rocm.docs.amd.com/en/docs-10.2.0/compatibility/compatibility-matrix.html)

CIM sistem bilgisi ilk denemede kısıtlı olduğu için işlemci, GPU ve sistem yapısı kayıt defterinden, bellek Win32 API'den okundu. Yerel izni olan tekrar denetim 31,16 GiB RAM gösterdi. İlk ROCm çarpımı, paylaşımlı bellek raporunda daha büyük görünen `gfx1036` entegre GPU'yu seçip rocBLAS Tensile dosyası hatası verdi. Kod aygıtı ROCm mimarisinden seçince aynı çarpım RX 7700 XT `gfx1101` üzerinde başarılı oldu. Tekrar denetim için `Scripts/check_system.ps1` kullanılabilir.
