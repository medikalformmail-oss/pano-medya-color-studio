# Pano Medya Color Studio

Windows masaüstü fotoğraf renk düzenleme uygulaması. Tekli ve toplu düzenleme, referans fotoğraf, 3D LUT ve düğün fotoğrafçılığına yönelik koruma kontrolleri içerir.

## Sürüm

**0.3.0 – HSL renk kanalı kontrolü**

Bu sürüm önceki prototipin birebir ZIP kopyası değildir; proje için GitHub üzerinde yeniden oluşturulan kaynak kodunun geliştirilmiş devamıdır.

## Özellikler

- Tek fotoğraf düzenleme ve Bej başlangıç preseti
- Pozlama, sıcaklık, tint, kontrast, parlak alan, gölge, doygunluk ve krem tonu
- Referans fotoğrafla LAB tabanlı temel renk eşleştirme
- **HSL paneli:** Kırmızı, turuncu, sarı, yeşil, aqua, mavi, mor ve magenta kanallarına ayrı ton, doygunluk ve açıklık ayarı\n- **3D .cube LUT yükleme ve yoğunluk kontrolü**
- **Ten tonu, gelinlik/beyaz alan ve koyu alan koruma kontrolleri**
- Orijinal / düzenlenmiş görüntü karşılaştırma düğmesi
- JPEG, PNG ve TIFF dışa aktarma
- EXIF yön bilgisini uygulama; mevcut EXIF ve ICC profilini mümkün olduğunca koruma
- Toplu işlemde ayar, referans fotoğraf ve LUT anlık görüntüsü kullanma
- Orijinal fotoğrafların üzerine yazmama

## Önemli teknik not

Ten, beyaz ve koyu alan koruması bu sürümde renk/parlaklık eşiklerine dayalı yumuşak sezgisel maskeler kullanır. Bunlar yapay zekâ ile yüz tanıma veya kusursuz nesne segmentasyonu değildir. Özellikle karışık ışıkta ve farklı ten renklerinde sonuçlar kontrol edilmelidir. Orijinal fotoğrafları saklayın ve dışa aktarılan örnekleri gözle doğrulayın.

## Henüz bulunmayan özellikler

- RAW dosyalarını doğrudan geliştirme
- Yapay zekâ tabanlı hassas yüz/ten, gelinlik ve kıyafet maskeleri
- HSL renk kanalı paneli, eğriler ve renk tekerlekleri
- Otomatik beyaz dengesi ve gelişmiş gürültü/görüntü keskinleştirme
- Alt klasörleri tarama, işlem kuyruğu, iptal ve ayrıntılı hata raporu
- Gelişmiş renk yönetimi ve soft-proof

## Kurulum

Windows 10/11 ve Python 3.10+ gerekir. `Baslat.bat` paketleri kurup uygulamayı açar. EXE üretmek için `EXE_Olustur.bat` çalıştırılabilir.

GitHub Actions, her main dalı güncellemesinde Windows EXE üretir ve testleri çalıştırır. Çıktı Actions sayfasındaki artifact olarak sunulur.

## Testler

PowerShell komutu: `python -m unittest discover -s tests -v`

## Lisans

Henüz lisans seçilmedi. Açık kaynak dağıtımından önce lisans kararı verilmelidir.
