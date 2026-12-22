# Test raporu · 9 Aralık 2026

## 1.3.0 · Seçilebilir FLUX.2 klein modeli (21 Aralık 2026)

- Backend testleri 45/45, Unity Play Mode 4/4 geçti.
- Gerçek sunucu, `127.0.0.1:8003`, sentetik kişiler: FLUX ceket 67 sn (yükleme dahil), model alanı göndermeyen eski istemci isteği FASHN ile 240 sn, yeniden FLUX pantolon 143 sn. Geçişte önceki model boşaltıldı. Sunucu zorla kapatılınca FLUX süreci de kapandı.
- FLUX motoru yüklüyken görsel başına 34–36 sn. Ekran kartı belleği en çok 10,0 GB ölçüldü.
- Denemede bulunup düzeltilenler: uzun pantolonun şorta dönüşmesi (kategori artık modele iletiliyor), değişmeyen üstün baskısının kaybolması, eski baskının yeni kıyafette kalması, yüzün yeniden çizilmesi, birleşme yerinde renk halesi.
- Kıyafet dışındaki alanlar orijinal fotoğraftan alınıyor. On gerçek çıktıda hizalama puanı 0,97–0,999 (sınır 0,90). Puan düşükse modelin ham çıktısı kullanılır.
- FASHN'ın elle başlatılan denemelerde 200 sn üstüne çıkmasının nedeni `TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL=1` ayarının eksik olmasıydı. Aynı girdide ayar kapalıyken 199–208 sn, açıkken 56–65 sn ölçüldü. Telefon sunucusu ve `start_server.ps1` ayarı zaten açıyor. Güç planının Dengeli yapılması yavaşlığı gidermedi.
- `Builds/VirtualFitAI-1.3.0.apk`, sürüm kodu 4, SHA-256 `3746311f050cd4661496933a320c162500c9de5c3a3e19446273769c19d101bc`, 1.2.0 ile aynı imza. Galaxy A34'e güncelleme olarak kuruldu.
- Galaxy A34, uygulama 1.3.0, Tailscale adresi, Wi-Fi açık: yeni bir sentetik yetişkin (bol baskılı sweatshirt) ve katalogdaki siyah ceketle FLUX provası 63 sn sürdü, model yüklemesi dahil. Ceket bütün, eski baskı yok, yüz ve oda korunmuş. Küçük hatalar: siyah ceket koyu gri-yeşile kaymış, en alttaki düğme çok küçük. Görseller `TestResults/android-flux-20261221`.
- 22 Aralık 2026, Galaxy A34, mobil veri (LTE), Wi-Fi kapalı, USB yönlendirmesi yok: aynı fotoğraf ve ceketle iki FLUX provası tamamlandı. Provaların öncesinde ve sonrasında varsayılan ağ hücreseldi. Bilgisayar açıldıktan sonraki ilk prova, model yüklemesi dahil yaklaşık 2 dk; model bellekteyken ikincisi 59,5 sn sürdü. Ceket bütün, eski baskı yok, yüz ve oda korunmuş. Renk kayması ve küçük alt düğme sürüyor. Sürenin aşamalara dağılımı ölçülmedi. Görseller `TestResults/android-flux-mobil-20261222`.
- Aynı denemenin başında telefon, Tailscale açık görünürken bilgisayara ulaşamadı (ping %100 kayıp, 8000 zaman aşımı). Telefonun interneti ve bilgisayardaki sunucu çalışıyordu. Telefonda Tailscale kapatılıp açılınca düzeldi. Neden belirlenmedi.
- Telefonda FLUX düğmesine ilk otomatik dokunuş algılanmadı, sonraki üç model seçimi çalıştı. Neden belirlenmedi.
- Sınanmadı: gerçek kişi fotoğrafı, tulum, şort, model üzerinde çekilmiş kıyafet görseli, Tab A9+.
- Bilinen: FLUX ceketi referanstan uzun yapabilir ve rengi kaydırabilir. Görseller `TestResults/flux-app-20261221`.

## 1.2.0 · Tailscale ile ev dışı erişim (21 Aralık 2026)

| Denetim | Sonuç |
| --- | --- |
| Backend testleri | 35 geçti. 18'i yeni: Tailscale adresi, kilit, şifreli kod, yeniden deneme, bağlantı kopması |
| Unity Play Mode | 3/3 geçti. Yeni test `100.64.0.0/10` aralığının yalnızca Tailscale modunda kabul edildiğini doğruluyor |
| İmzalı APK | `Builds/VirtualFitAI-1.2.0.apk`, sürüm kodu 3, imza 1.1.0 ile aynı, SHA-256 `b2990338f47650eda042035a583cb8fc25b6bfaa6e778ef36ee12ae2913adf59`. A34'e güncelleme olarak kuruldu |
| Erişim kodu, telefondan ev Wi-Fi'si üzerinden | Kodsuz ve yanlış kodlu istekler 401, doğru kod 200. Yanlış kodla prova isteği 401 |
| Gerçek FASHN provası, telefondan ev Wi-Fi'si üzerinden | 97 saniyede tamamlandı, sonuç indirildi (`TestResults/remote-20261221/wifi-shirt.jpg`) |
| Bağlantı ekranı, A34 uygulamasında | Eski yerel ayarlar korundu. Ev Wi-Fi'sinde yanlış kod **Sunucu erişim kodunu kontrol edin** ile reddedildi. Tailscale sekmesi `192.168.1.5` adresini reddetti. Yerel bağlantı USB tüneliyle doğrulandı, dış ağ testi değildir |
| Tailscale bağlantısı | Sunucu görevle yalnızca `<Tailscale-IP>:8000` üzerinde açıldı, `127.0.0.1` ve `<yerel-IP>` kapalıydı. Kodsuz ve yanlış kodlu istekler 401. Günlükte erişim kodu yok. A34 uygulaması doğru kodla bağlandı |
| Mobil veri, A34, Wi-Fi kapalı | Kodsuz istek 401. Uygulamadan başlatılan siyah ceket provasında 30 adımlık gerçek çıkarım tamamlandı. Kullanıcı sonucun telefonda göründüğünü teyit etti, ancak kıyafetlerin yerine tam oturmadığını bildirdi |
| Tailscale kesintisi | Bilgisayarda Tailscale kapanınca sunucu durdu ve nedeni günlüğe yazdı. Tailscale yeniden bağlanınca sunucu kendiliğinden döndü |
| Otomatik başlatma | Görev yönetici hakkı olmadan kuruldu. İki kurulum ve iki başlatma tek görev ve tek sunucu bıraktı. Öldürülen sunucu 10 saniye sonra yeniden başladı. `Stop` ile süreç kalmadı. Tailscale eksikliği günlüğe Türkçe yazıldı |

Kodsuz istek ve prova satırlarındaki istekler telefonun kabuğundan (`nc`) gönderildi, uygulama arayüzünden değil.

**Doğrulanmayanlar:** Tab A9+ henüz tailnet'te görünmüyor ve 1.2.0 ile denenmedi. Tailnet erişim kuralı uygulanmadı. Görevin gerçek Windows oturum açılışında tetiklenmesi 22 Aralık 2026'da görüldü: bilgisayar 17:03:46'da açıldı, oturum 17:03:56'da başladı, görev 17:03:57'de çalıştı ve telefon bu sunucuyu kullandı. Oturumsuz ROCm denemesi "Erişim engellendi" ile durdu, çünkü bu görev türü yönetici hakkı istiyor.

### Kıyafetin oturmaması (açık)

Kullanıcı gerçek telefon fotoğraflarında kıyafetin yerine oturmadığını bildirdi. İki olası neden sentetik kişilerle sınandı: üstte bol veya baskılı kıyafet olması ve loş, gürültülü, uzak kadraj. Dört girdi, maskesiz ve maskeli olarak sekiz kez üretildi. Hiçbirinde belirgin oturma hatası görülmedi, sorun yeniden üretilemedi. Maskeleme oturmayı belirgin iyileştirmedi. Küçük uydurmalar iki yolda da var: maskesiz sonuçlarda ceket altında ekose kumaş ve kol saati, maskelide kemer, tişörtte iki yolda da küçük logo. Kod değiştirilmedi. Sentetik kişilerin hepsinin kolları gövdeden açık, kolları gövdeye yakın poz sınanmadı. Görseller `TestResults/fit-20261221`.

Kullanıcının paylaştığı örnekte ceket, eski sweatshirt'ten kısa üretildi. Arada ten rengi bir boşluk ve pantolonda olmayan gri-mavi bir bant oluştu, pantolonun rengi açıldı. Örnek projeye kaydedilmedi.

### FLUX.2 klein 4B karşılaştırması

Mevcut `C:\AssetStudio` ComfyUI kurulumundaki fp8 model, özel eklentiler kapalı ve ayrı çıktı klasörüyle RX 7700 XT üzerinde çalıştırıldı. 4 adım, iki referans görsel. Beş sentetik girdi, ikişer tohum. Uygulamaya bağlanmadı.

| Ölçüm | FASHN VTON v1.5 | FLUX.2 klein 4B |
| --- | --- | --- |
| Çıktı boyutu | 576 × 864 | 832 × 1248 veya 880 × 1168 |
| Süre | yaklaşık 58 sn | 23–28 sn, ilk yükleme dahil 41,5 sn |
| Uydurma ayrıntı | Beş çıktının ikisinde (ceket altında ekose, saat ve logo) | On çıktıda belirgin uydurma görülmedi |
| Yüz bölgesinde ortalama fark (0–255, üç girdi) | 1,6–7,7 | 10,2–16,9 |

FLUX kumaş dokusu, kıvrım ve oturmada daha gerçekçi. Zayıf yanları: yüzü hafifçe yeniden çiziyor, siyahı ve tişört rengini biraz kaydırıyor, elbise kollarını referanstan dar yapıyor. Poz ve çıktı denetimi incelenen altı FLUX çıktısında geçti. Gerçek telefon fotoğrafı, pantolon ve desenli kıyafet sınanmadı. Görseller `TestResults/flux-20261221`.

### Koridor sahnesi, kusurun yeniden üretilmesi

FLUX ile üretilen iki sentetik yetişkin: loş koridor, kollar yanda, bol baskılı sweatshirt, telefon gürültüsü. Ceket ve tişört denendi. FASHN tek tohum (42), FLUX iki tohum. Üçüncü sahne beyaz terlik nedeniyle "Ayaklarınız görünmüyor" diye reddedildi, provaya alınmadı.

| Ölçüm | FASHN VTON v1.5 | FLUX.2 klein 4B |
| --- | --- | --- |
| Ceket | 2/2 bozuk: önü açık, altında ten rengi alan; birinde bel de açık | 4/4 kapalı ve bütün, ancak referanstan uzun |
| Tişört | 2/2 ciddi kusur yok, kumaş düz ve bulanık | 4/4 ciddi kusur yok, kumaş dokulu |
| Küçük hatalar | kolye izi, arka planda bulanık alan | bir bileklik, bir göğüs cebi, bir ceketin düğmesi eksik |
| Yüz bölgesinde ortalama fark | 4,2–7,7 | 7,0–11,9 |
| Süre | 202–215 sn (hızlandırma ayarı eksikti, doğru ayarla 56–65 sn) | 23–34 sn, iki çalışmada 86 ve 92 sn |

Mevcut çıktı denetimi FASHN'ın iki bozuk ceketini de yakalamadı (`output_issue` boş döndü). Sahneleri FLUX ürettiği için karşılaştırma FLUX lehine yanlı olabilir. Gerçek fotoğraf sınanmadı. Görseller `TestResults/koridor-20261221`.

## 1.1.0 · Kalite ve akıllı kamera

İlk sürüm, dağıtılan modelin 576 × 864 girişini yerel başlatıcıda 288 × 432'ye ve örneklemeyi 10 adıma indiriyordu. Aynı resmi üst giyim çifti eski API'de görünür bir kişi ve tişört üretti. Küçük tuvalde kumaş ve baskı ayrıntıları kayboldu. Kullanıcının bildirdiği iki ağır bozulmanın ekran görüntüleri ve kaynak fotoğrafları ekte bulunmadığı için olay tekrar üretilemedi.

Resmi örnek Python betiği değiştirilmemiş FASHN kaynak ağacından, RX 7700 XT üzerinde çalıştırıldı. `torch.bfloat16`, ROCm 10.2.0, `guidance_scale=1.5`, `num_samples=1`, `segmentation_free=True`, `seed=42`, `tops` ve `model` ayarları kullanıldı. Deneysel ROCm dikkat çekirdeği bu iki ölçümde etkinleştirildi. Süre model yüklemesini ve örnek betiğin tamamını içerir.

| Profil | Boyut | Süre | Görsel |
| --- | --- | --- | --- |
| Eski API, 10 adım | 288 × 432 | Bu karşılaştırmada kaydedilmedi | `TestResults/quality-old-api-tops.jpg` |
| Resmi betik, 30 adım | 576 × 864 | 311,72 sn | `TestResults/quality-reference-30/output_00.png` |
| Resmi betik, 50 adım | 576 × 864 | 471,34 sn | `TestResults/quality-reference-50/output_00.png` |

30 ve 50 adımda yüz, oturuş, tişört ve baskı görünür. 50 adımda sınırlı doku ve renk farkı görüldü. 30 ve 50 adımlı görüntülerin kanal başına ortalama mutlak piksel farkı 8 bit aralıkta 0,639. Bu örnekte belirgin bir kalite artışı gözlenmediği için varsayılan 30 adım. Görsel karşılaştırma `TestResults/quality-official-comparison.png` dosyasında. Resmi kişi girdisi oturuyor ve bir ayağı kısmen kadraj dışında. FastAPI aynı dosyayı 422 ve **Ayaklarınız görünmüyor** yanıtıyla üretimden önce reddetti.

Kaynak incelemesinde Android JPEG yönü ve sunucudaki EXIF düzeltmesi, RGB girişi, DWPose için BGR dönüşümü, FASHN'ın `[-1, 1]` normalizasyonu, orantılı boyutlandırma ve dolgu kaldırma, kategori ve fotoğraf türü parametreleri, iş kimliğiyle sonuç erişimi ve `no-store` yanıtları kontrol edildi. İki ürün fotoğrafını MediaPipe tek insan olarak işaretlediği için kıyafet türü kullanıcının seçimine dayanıyor. MediaPipe kişi fotoğrafını ve çıktıdaki pozu denetliyor.

| Poz örneği | Ölçülen sonuç |
| --- | --- |
| İzinli, üretilmiş boydan fotoğraf | Python ve Galaxy A34 galerisi kabul etti |
| Geniş kadraj | Python, 1024 × 1536 girdiden oranı koruyan 708 × 1062 kadraj üretti |
| Çok küçük kişi, karanlık, bulanık, iki kişi | Python her örneği gerekçesiyle reddetti |
| Ayaklar kesik | Python ve Galaxy A34 galerisi reddetti |
| Kollar gövde üzerinde | Python, üretilmiş örnekte elleri gövdeden uzaklaştırma uyarısı verdi |
| Aynadan telefonla çekim | Üretilmiş portre ayak görünürlüğü nedeniyle reddedildi. Ayrı dijital telefon engelleme simülasyonu kabul edildi. Bağımsız telefon nesnesi algılaması yok. |
| Boş yapay zekâ çıktısı | Sonuç kontrolü reddetti |

Galaxy A34'te `1.1.0` / sürüm kodu `2` kuruldu. Ön ve arka kamerada dinamik Türkçe yönlendirme ve devre dışı çekim düğmesi görüldü. Geçerli canlı pozda otomatik çekim ve hareket sırasında geri sayım iptali fiziksel teste açık. Kamera görüntüsü bu testte kaydedilmedi. Yeni APK'nın SHA-256 değeri `57345a9d1e7afbb92e4f4f0c892f1c27714930ebea13df8a9b17b0f08670515e`. Android APK v2 imzası doğrulandı. İki Unity Play Mode ve beş FastAPI testi geçti.

Galaxy A34, USB üzerinden geçici FastAPI test sunucusuna boydan kişi görselini ve katalogdaki lavanta tişörtü gönderdi. Gerçek FASHN çıkarımı ve sonuç kontrolü 216,38 saniyede tamamlandı. İş `ad7bc54d483245029322bd339fff29ae`, `tops`, `flat-lay`, 30 adım, `torch.bfloat16`. Hem `result.jpg` hem `comparison.jpg` 576 × 864 olarak açıldı. Telefon ekranı solda sonucu, sağda hizalı orijinali gösterdi. `TestResults/a34-v110-final-at-stop.png` ekranı, iş kimliğine ait `TestResults/diagnostics` alt klasörü ise gerçek JPEG'leri ve işlem kayıtlarını içeriyor.

Kullanıcının durdurma isteğinden sonra pantolon işi ilk örnekleme aşamasında kapatıldı. Diğer yeni kategori işleri tamamlanmadı. Kaydırıcının hareketi, tam ekran, galeriye kaydetme ve güncel sürümde canlı otomatik çekim yeniden doğrulanmayı bekliyor. Test sunucusu kapatıldı ve Galaxy A34 önceki yerel demo sunucusuna yeniden bağlandı.

Android bağımlılıkları CameraX `1.5.3`, AndroidX Activity `1.12.2`, MediaPipe Tasks Vision `1.3.0`. Python ortamlarına MediaPipe `0.10.35` ve yardımcı paketleri kuruldu. Android ve Python, SHA-256 doğrulamalı Pose Landmarker Lite modelini kullanıyor.

### Galaxy A34 sonuç ekranı ve güncel bağlantı

- Galaxy A34 akıllı kamerası açıldı ve yetersiz ışıkta deklanşör pasif kaldı. Canlı otomatik çekim için boydan çekime uygun fiziksel ortam bekleniyor.
- Geçici USB sunucusu yalnızca önceki gerçek tişört provasının birebir aynı girdilerini kabul etti ve o işlemde kaydedilen iki JPEG'i döndürdü. Kaydırıcı hareketinde kıyafet pikselleri değişti ve karşılaştırma alanının sınırları sabit kaldı. Tam ekrandaki **Orijinal / Sonuç** geçişi doğrulandı. MediaStore ile kaydedilen `VirtualFit-20261219-232241-516.jpg` 576 × 864 boyutunda açıldı. SHA-256 değeri gerçek FASHN çıktısıyla eşleşti (`02633daf3c13159d383cdbe4d980c578571571231e008394d83f8a2f2867e544`). Arayüz kontrolü sırasında yeni çıkarım yapılmadı.
- USB test sunucusu kapatıldı. Galaxy A34, `<yerel-IP>:8000` üzerindeki 1.1.0 sunucusuna bağlandı. Gerçek sunucuda kimlik bilgisi olmadan 401, ayakları kesik test fotoğrafıyla 422 alındı. Model yüklenmeden bu kontroller tamamlandı. Beş FastAPI testi de geçti.
- `.venv-rocm` içinde `opencv-contrib-python` 4.14.0.94 kuruldu. `pip check`, OpenCV 4.14.0 ve MediaPipe 0.10.35 içe aktarma kontrolleri geçti. Yeni kıyafet çıkarımları PC'deki oyun sırasında bekletildi.

### Galaxy Tab A9+ ve farklı kişilerle prova

- Samsung SM-X210, Android 16 ve 1200 × 1920 ekranda APK 1.1.0 kuruldu. APK v2 imzası doğrulandı. Tablet `<yerel-IP>:8000` üzerinden RX 7700 XT sunucusuna bağlandı. Ön ve arka kamerada uygunsuz kadraj için Türkçe uyarı ve pasif çekim düğmesi görüldü. Canlı geri sayım, otomatik çekim ve hareketle iptal çalıştırılmadı.
- Tablet iki kişinin göründüğü test karesini reddetti, A ve C boydan portrelerini kabul etti. Sunucu da iki farklı kişinin bulunduğu kareyi iş kuyruğuna almadan 422 ve **Kadrajda yalnızca bir kişi bulunmalıdır** mesajıyla reddetti. Portreler bu testler için üretilmiş sentetik örneklerdir. Prova JPEG'leri FASHN tarafından üretildi.
- Tablette A kişisi için lavanta kapüşonlu, C kişisi için indigo pantolon, B kişisi için düzeltilmiş mürdüm elbise üretildi. Üç sonuç da galeriden geri okunarak 576 × 864 JPEG olarak doğrulandı. Kaydırıcının görüntü alanını koruduğu, tam ekranda orijinal ve sonucun değiştirilebildiği gözlendi. Kanıtlar `TestResults/tablet-qa/ACCEPTANCE.md` altında.
- Model üzerinde çekilmiş tişört A kişisine 30 adımda uygulandı. Sonuç 576 × 864, iş süresi model yüklemesi dahil 95 saniye. Yüz, el ve ayaklar görünür kaldı. Pantolon için ilk API denemesinde ve tablet çıktısında da belirgin anatomik bozulma gözlenmedi.
- B kişisine elbise uygulandığında ilk maskelemesiz çıktı kaynak pantolonu mürdüm renkte korudu. Aynı girdiler, seed, kategori ve 30 adımla resmî kişi maskelemesi denendi. Görünür pantolon kalktı. FASHN ayrıştırıcısında pantolon etiketli alan 9.096 pikselden 40 piksele düştü. Karşılaştırma `TestResults/multi-person/elbise-maskeleme-karsilastirma.png` dosyasında.
- Sunucu, referansta belirgin elbise ve kayda değer pantolon alanının bulunmaması durumunda FASHN kişi maskesini kullanır. Sonuçta belirgin pantolon alanı tespit edilirse 50 adımlı yeniden deneme yapılır. Geçersiz sonuç istemciye gönderilmez. İki elbise regresyon testiyle birlikte yedi otomatik test geçti.
- Güncel sunucuyla Galaxy Tab A9+'ta tekrarlanan elbise testinde iki baldır ve ayakkabılar göründü, kaynak pantolon paçası görülmedi. Aynı pantolon girdisinin düzeltme öncesi ve sonrası API JPEG'leri SHA-256 düzeyinde eşleşti. İnce bağcık ve çorap kenarı ayrıntılarında küçük değişimler gözlendi.
- A, B ve C için gerçek API sonuçları eş boyutlu orijinalleriyle yeniden denetlendi. Vücut referans noktalarının medyan konum farkları sırasıyla %0,20, %0,76 ve %0,35 olarak ölçüldü. Bu değerler normalize edilmiş görüntü koordinatlarında hesaplandı. Görsel inceleme sayfası `TestResults/multi-person/uc-kisi-karsilastirma.png`, ölçüm ve iş kayıtları `TestResults/multi-person/validation.json` altında.

### Galaxy Tab A9+ otomatik çekim ve hareket iptali

Kurulu imzalı APK'nın SHA-256 değeri yerel 1.1.0 paketiyle eşleşti. Ayrı geçici Android test paketi, tabletteki üretim MediaPipe VIDEO denetimini ve `SmartCameraActivity` akışını iki geçerli sentetik pozla çalıştırdı. Üretim APK'sı değiştirilmedi. Cihaz Samsung SM-X210, Android 16.

| Senaryo | Gözlenen sonuç |
| --- | --- |
| Geri sayım sırasında hareket | Sayaç 3 gösterirken 0,08184 normalize hareket ölçüldü. Eşik 0,032. Sayaç silindi, çekim düğmesi pasifleşti ve eski bitişte kare çekilmedi. |
| Yeniden sabit poz | Sayaç yeniden kuruldu. Sabitlik başlangıcından 5.141 ms sonra arka CameraX sensörü, elle deklanşöre basılmadan JPEG üretti. |
| Çekim sonrası kalite | 1213 × 1536 normalize ortam JPEG'i düşük ışık nedeniyle reddedildi. Ayrı bir 1024 × 1536 boydan sentetik JPEG üretim still denetiminden geçti. |
| Kesinti | Android ana ekranına geçiş ve Activity'nin yeniden oluşturulması sayacı temizledi. Activity yeniden oluşturulduğunda kamera yeniden bağlandı. |

Canlı bir kişinin optik kadrajda kabulü ve başarılı otomatik fotoğrafın Unity önizlemesine dönüşü bu testte doğrulanmadı. Geçici Android test paketi kaldırıldı ve ana uygulama tablette yeniden açıldı. Kanıt `TestResults/tablet-qa/camera-instrumentation.json` dosyasında.

### 21 Aralık 2026 · Devir sonrası yerel doğrulama

- Yedi backend testi, iki Unity Play Mode testi, iki Python ortamında `pip check` ve RX 7700 XT tensör testi geçti.
- Ayrı `127.0.0.1:8002` sunucusunda ayakları kesik, iki kişili, karanlık, bulanık, çok küçük ve kolları gövde önünde altı fotoğraf beklenen Türkçe gerekçeyle 422 aldı.
- Önceki kayıtlarda bulunmayan dört kişi ve kıyafet eşleşmesi 30 adımda üretildi. Hepsi 576 × 864 sonuç ve eş boyutlu orijinal döndürdü, otomatik kalite denetiminden geçti. Dördü art arda kuyruğa verildi. Süre yalnızca üretim ve denetimi kapsar.

| Prova | Üretim | Görsel inceleme |
| --- | --- | --- |
| A, indigo pantolon | 69 sn | Belirgin bozulma yok. Tişörtün etek ucu biraz değişti. |
| B, lavanta kapüşonlu | 57 sn | **Kusurlu.** Kapüşonlunun altında kaynakta ve kıyafette olmayan beyaz bir bant oluştu. |
| C, mürdüm elbise | 62 sn | **Kusurlu.** Pantolon kalktı. Ayak bileklerinde bordo bot benzeri kalıntı ve ortada sarkan etek ucu var. |
| B, model üzerindeki tişört | 56 sn | Baskı korundu. Pantolonun bel kısmı yeniden çizildi. |

- Otomatik denetim bu iki kusuru yakalamıyor. Nedenler aşağıda. Görseller `TestResults/live-20261221-*-sheet.png` (kıyafet, orijinal, sonuç).
- Galaxy A34 USB'den bağlandı. Kurulu 1.1.0 APK'nın SHA-256 değeri yerel paketle eşleşti. Uçtan uca test aşağıda.
- Kod incelemesine göre kamera fotoğrafı kişi önizlemesine dönmüyor. `ReadPhoto` kıyafet sayfasını açıyor, kıyafet ve kategori seçiliyse provayı hemen başlatıyor. Cihazda doğrulanmadı.

#### Kusur araştırması

On yedi ek çıkarım yapıldı. Kişi, kıyafet ve `guidance_scale=1.5` sabit tutuldu. Uygulama kodu değiştirilmedi. Görseller ve deney betikleri `TestResults/defects-20261221` altında.

- **Elbise, neden doğrulandı.** Kişi maskesi ayakkabıyı bilek hizasında kesiyor. Model üstteki boşluğu ayakkabı dokusuyla dolduruyor. Kalıntı maskeli üç tohumda da (42, 1, 2) oluştu. Yalnızca ayakkabının rengi mora çevrilince kalıntı da mor oldu. Bilek bölgesine ten rengi ipucu verilince kalıntı kayboldu, bacaklar düz ve yapay göründü. Ayaklar da maskelenince kalıntı kayboldu, ayakkabı değişti.
- **Kapüşonlu, tetikleyici başlangıç gürültüsü.** Maskesiz beş tohumun ikisinde beyaz leke oluştu (42'de alt bant, 4'te göğüs). Maskeleme 42'deki bandı giderdi, 4'teki lekeyi gidermedi. Modelin bu tohumlarda neden beyaz alan ürettiği bilinmiyor.
- **Yeniden deneme bandı düzeltemez.** `Engine.render` tohumu 42'ye sabitliyor. Aynı tohumla 50 adım aynı bandı üretti.
- **Denetim eksik.** `output_issue` ve `dress_output_issue` denetlenen kusurlu görselleri geçirdi (maskeli 4 tohumu denetlenmedi). Buna karşılık ten rengi ipuçlu elbise, pantolon görünmediği hâlde pantolon gerekçesiyle reddedildi. Maskesiz elbisede açıkça görünen paçalar da geçti. Ayrıştırıcı bunların çoğunu elbise olarak etiketledi (pantolon 1.088 piksel).

#### Kusur düzeltmeleri

- Yeniden deneme artık farklı tohum kullanıyor (42, sonra 1 ve 2). En fazla üç deneme yapılıyor. `VIRTUALFIT_RETRY_STEPS` varsayılanı 30.
- Üst giyimde `color_spot`, kıyafette ve kişinin aynı bölgesinde bulunmayan tek parça rengi arıyor. Alanın %2'sini aşan leke yeniden deneme başlatıyor. Her denemede leke kalırsa en az lekeli sonuç gönderiliyor. Eldeki 15 üst giyim çıktısında dört kusurlu görüntü %4,99 ile %10,87 arasında, 11 temiz görüntü en fazla %0,21 ölçüldü.
- Maskelenen elbiselerde `add_ankle_hint`, ayakkabının üstüne kişinin ten renginden kısa ve gölgeli bir şerit koyuyor. İlk sürümdeki kumlama bilekte nokta izi bıraktığı için kaldırıldı. İki elbise son kodla `Engine.generate_checked` üzerinden yeniden üretildi ve temiz çıktı.
- 17 backend testi geçti. On yeni test önce başarısız görüldü.

| Gerçek API provası | Deneme | Sonuç |
| --- | --- | --- |
| B, kapüşonlu | 2 (leke %10,87, sonra %0,12) | Beyaz bant yok, toplam 136 sn |
| C, elbise | 1 | Bordo kalıntı yok, ayakkabılar korundu |
| B, elbise | 1 | Belirgin bozulma yok |
| A, pantolon | 1 | Düzeltme öncesiyle bayt bayt aynı |
| C, ekru gömlek | 1 | Yanlış alarm yok |
| C, mürdüm triko | 1 | Yanlış alarm yok |

Sınırlar: Ölçümler sentetik kişiler ve düz renkli katalog kıyafetleriyle yapıldı. Desenli kıyafetler aşağıda ayrıca sınandı. Gerçek telefon fotoğrafı sınanmadı. Beyaz kıyafetteki beyaz leke renkle ayırt edilemez. Maskesiz elbisedeki paçaları kaçıran `dress_output_issue` değiştirilmedi. Görseller `TestResults/fix-20261221` altında.

#### Desenli kıyafetler

Katalog görsellerine yapay desen giydirildi. Beş gerçek prova ilk denemede, 69–82 saniyede tamamlandı. Yanlış alarm oluşmadı.

| Prova | Leke ölçümü | Görsel inceleme |
| --- | --- | --- |
| A, çizgili tişört | %0,09 | **Kusurlu.** Boyunda kolye benzeri ince bir iz oluştu, beyaz çizgiler griye döndü. Denetim yakalamadı. |
| B, ekose gömlek | %0,14 | Desen ve renkler korundu |
| A, puantiyeli triko | %0,05 | Desen korundu |
| C, baskılı kapüşonlu | %0,65 | Baskı ve yazı korundu |
| B, çiçekli elbise | Uygulanmaz | Desen korundu, bilekler temiz. Etek referanstan kısa, kenarında ince beyaz iz var. |

Temiz çıktılara üst giyim alanının %4,4–7,3'ü kadar yapay leke eklendi. On altı renk ve desen eşleşmesinin on biri yakalandı. Kaçanlar çizgilide beyaz ve gri, puantiyelide beyaz ve bej, ekosede gri (%1,9 ile eşiğin hemen altında). Desendeki bir renge yakın lekeler ayırt edilemiyor. Görseller `TestResults/pattern-20261221` altında.

#### Galaxy A34 uçtan uca test

Telefon USB tüneliyle geçici `127.0.0.1:8002` sunucusuna bağlandı. Test Wi-Fi yolunu sınamadı.

- Bağlantı testi geçti. Arka kamera **Daha aydınlık bir ortama geçin**, ön kamera **Ayaklarınız görünmüyor** uyarısı verdi. İkisinde de çekim düğmesi pasifti.
- Galeride ayakları kesik fotoğraf reddedildi, boydan sentetik fotoğraf kabul edildi.
- Siyah ceket provası model yükleme dahil yaklaşık 108 saniyede tamamlandı. Belirgin bozulma görülmedi.
- Kaydırıcı iki uca, tam ekran ve **Orijinal / Sonuç** geçişi çalıştı. Galeriye kaydedilen JPEG 576 × 864 olarak açıldı.
- Eski sunucu ayarı geri yazıldı. Kapalı sunucuda Türkçe bağlantı hatası göründü.
- Canlı kişiyle otomatik çekim ve hareketle iptal denenmedi. Kanıtlar `TestResults/a34-20261221` altında.

## İlk sürümün ölçümleri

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
