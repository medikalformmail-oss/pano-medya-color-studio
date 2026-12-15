# Pano Medya Color Studio

Windows masaüstü fotoğraf renk düzenleme uygulaması. Tekli fotoğraf düzenleme, referans fotoğrafla temel renk eşleştirme, Bej preset ve klasör bazlı toplu işleme içerir.

## Sürüm

**0.1.0 – İlk kaynak kodu**

> Bu kaynak, önceki prototipin konuşma geçmişinde kayıtlı özelliklerine dayanılarak yeniden oluşturulmuş ilk GitHub sürümüdür. Önceki ZIP'in birebir dosya kopyası olduğu iddia edilmez.

## Gereksinimler

- Windows 10/11
- Python 3.10 veya üzeri
- İnternet bağlantısı (ilk kurulumda Python paketleri için)

## Çalıştırma

1. Depoyu bilgisayarınıza indirin veya klonlayın.
2. `Baslat.bat` dosyasını çalıştırın.
3. Uygulama ilk açılışta gerekli Python paketlerini yükler.

Komut satırından:

```powershell
py -3 -m pip install -r requirements.txt
py -3 pano_medya_color_studio.py
```

## EXE oluşturma

`EXE_Olustur.bat` dosyasını çalıştırın. Çıktı `dist/PanoMedyaColorStudio.exe` altında oluşur.

## Özellikler

- Tek fotoğraf açma ve düzenleme
- Referans fotoğrafla LAB istatistik tabanlı renk eşleştirme
- Pozlama, sıcaklık, tint, kontrast, parlak alan, gölge, doygunluk ve krem tonu kontrolleri
- Bej başlangıç preseti
- JPEG, PNG ve TIFF dışa aktarma
- Seçilen klasördeki görselleri ayrı çıktı klasörüne toplu işleme
- Orijinal fotoğrafların üzerine yazmama

## Bilinen sınırlamalar

Bu sürüm ilk çalışan prototip seviyesindedir. Yüz/ten, gelinlik, beyaz gömlek ve siyah takım elbise için bölgesel koruma maskeleri; RAW işleme; LUT desteği; alt klasörleri tarama; EXIF/renk profili koruma ve gelişmiş karşılaştırmalı önizleme henüz bulunmaz. LAB renk eşleştirme global istatistik tabanlıdır; profesyonel AI renk aktarımı değildir.

## Geliştirme yol haritası

1. **0.2.x:** Önizleme performansı, kaydırıcı senkronizasyonu, işlem kuyruğu ve hata raporu.
2. **0.3.x:** Ten, gelinlik/beyaz ve siyah kıyafet koruma seçenekleri.
3. **0.4.x:** LUT içe aktarma, otomatik beyaz dengesi ve pozlama araçları.
4. **0.5.x:** RAW desteği, alt klasörler, EXIF/ICC yönetimi ve gelişmiş toplu işlem.

## Lisans

Henüz lisans seçilmedi. Açık kaynak dağıtımından önce lisans kararı verilmelidir.
