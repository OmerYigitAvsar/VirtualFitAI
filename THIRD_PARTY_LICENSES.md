# Üçüncü taraf bileşenleri

| Bileşen | Lisans veya koşullar |
| --- | --- |
| FASHN VTON v1.5 kaynak kodu ve model | Apache 2.0. [Kaynak lisansı](https://github.com/fashn-AI/fashn-vton-1.5/blob/main/LICENSE) · [Model kartı](https://huggingface.co/fashn-ai/fashn-vton-1.5) |
| FASHN Human Parser | Model, NVIDIA SegFormer kaynak kodu lisans koşullarını devralır. [FASHN lisans bilgisi](https://github.com/fashn-AI/fashn-human-parser#license) |
| DWPose | Apache 2.0 uyarlaması. [DWPose kaynak kodu](https://github.com/IDEA-Research/DWPose) · [Yardımcı ağırlıklar](https://huggingface.co/fashn-ai/DWPose) |
| FLUX.2 klein 4B (isteğe bağlı) | Apache 2.0. Depoda ağırlık yok. [Model kartı](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B) |
| MediaPipe, CameraX | Apache 2.0. [MediaPipe](https://github.com/google-ai-edge/mediapipe/blob/master/LICENSE) · [AndroidX](https://github.com/androidx/androidx/blob/androidx-main/LICENSE.txt) |
| PyTorch, torchvision | BSD tarzı lisanslar ve dağıtıma göre üçüncü taraf bildirimleri. [PyTorch](https://github.com/pytorch/pytorch/blob/main/LICENSE) · [torchvision](https://github.com/pytorch/vision/blob/main/LICENSE) |
| ONNX Runtime | MIT. [ONNX Runtime](https://github.com/microsoft/onnxruntime/blob/main/LICENSE) |
| FastAPI, Pydantic | MIT. [FastAPI](https://github.com/fastapi/fastapi/blob/master/LICENSE) · [Pydantic](https://github.com/pydantic/pydantic/blob/main/LICENSE) |
| Uvicorn, NumPy, psutil | BSD 3-Clause. [Uvicorn](https://github.com/Kludex/uvicorn/blob/main/LICENSE.md) · [NumPy](https://github.com/numpy/numpy/blob/main/LICENSE.txt) · [psutil](https://github.com/giampaolo/psutil/blob/master/LICENSE) |
| Pillow | HPND. [Pillow](https://github.com/python-pillow/Pillow/blob/main/LICENSE) |
| Python | PSF lisansı ve üçüncü taraf bildirimleri. [Python](https://docs.python.org/3/license.html) |
| Unity Editor ve Android SDK | Kendi ürün ve SDK lisansları geçerlidir. Ücretsiz uygunluk koşullarına göre Unity Personal kullanılabilir. [Unity koşulları](https://unity.com/legal/terms-of-service) · [Android SDK](https://developer.android.com/studio/terms) |

`AI/fashn-vton-1.5` altındaki FASHN kaynağında `pipeline.py` ve `tryon_mmdit.py` bu proje için değiştirildi. Özgün lisans aynı klasörde duruyor.

## Görseller

- `Documentation/images` uygulamanın ekran görüntüleridir. Görünen kişi yapay zekâ ile üretildi.
- `AI/fashn-vton-1.5/examples/data` FASHN'ın yayımladığı resmi test çiftidir. Bu görseller model testi içindir ve mobil kataloğa eklenmez. [Resmi örnekler](https://github.com/fashn-AI/fashn-vton-1.5/tree/main/examples/data)
- Mobil katalogdaki ürün fotoğrafları bu proje için yerleşik ImageGen aracıyla üretildi. Gerçek mağaza ürünleri veya kullanıcı fotoğrafları kullanılmadı. Görsellerin konumu `MobileApp/Assets/Resources/Catalog`.
- Üretim istemi, krem stüdyo zemini üzerinde önden serilmiş markasız kıyafetlerin 3 × 3 fotoğraf kataloğuydu. Sıralama lavanta tişört, ekru Oxford, mürdüm kazak, lavanta sweatshirt, siyah ceket, indigo kot, kum rengi etek, mürdüm elbise ve ekru triko. Katalog hücreleri ayrı JPEG dosyalarına ayrıldı.
- Doğrudan HTTPS aktarım testi Wikimedia Commons'taki Elkagye adlı üreticinin kamu malına bıraktığı tişört fotoğrafıyla yapıldı. [Test görselinin lisansı](https://commons.wikimedia.org/wiki/File:T-shirt2.jpg#Licensing)

Yerleşik ImageGen aracına verilen istem

> Single project asset: a clean 3-column by 3-row contact sheet of nine unbranded photorealistic clothing flat lays, for a Turkish fashion app's sample catalog. Square canvas, precisely equal square cells, exact 3 by 3 spacing, each item centered and entirely contained in the central 72% of its own cell with very wide margins. No captions, dividers, logos, props, people, or hangers. Uniform warm ivory studio background across the whole sheet. Overhead product photography, accurate fabric texture and soft shadows. Ordered from top left to bottom right: lavender crew-neck T-shirt; off-white button-up Oxford shirt; dark plum knit sweater; soft lilac hooded sweatshirt; black short structured jacket; indigo straight-leg jeans; tan A-line midi skirt; plum long-sleeve midi dress; oatmeal short-sleeve knit shirt. All full garments visible, facing front and laid flat. Color direction polished high-end independent fashion, subtle editorial styling.
