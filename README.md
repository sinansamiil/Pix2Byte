# Pix2Byte — OLED & Embedded Bitmap Dönüştürücü

`Pix2Byte`, `image2cpp` mantığını temel alarak geliştirilmiş; modern, karanlık temalı (Dark UI), yüksek performanslı ve gelişmiş görüntü işleme algoritmalarına sahip profesyonel bir masaüstü uygulamasıdır.

Gerçek fotoğrafları ve grafikleri OLED (`SSD1306`, `SH1106`) ve TFT (`ST7735`, `ST7789`, `ILI9341`) ekranlar için piksel monokrom veya 16-bit RGB565 bit eşlem formatlarına dönüştürür; canlı donanım simülasyonu sunar ve Arduino / ESP32 derleyicilerine doğrudan yapıştırılabilir C++ kodları üretir.

---

## 🚀 Başlıca Özellikler

### 1. Canlı OLED ve TFT Donanım Simülasyonu
- **Renk Seçenekleri:**
  - ⚪ `Beyaz (White OLED)`
  - 🔵 `Buz Mavisi (Ice Blue)`
  - 🟡🔵 `Sarı-Mavi (SSD1306 Çift Bölgeli)` — İlk 16 satır sarı, alt 48 satır buz mavisi olan orijinal çift renkli ekran simülasyonu.
  - 🟢 `Matris Yeşili (Matrix Green)`
  - 🌈 `RGB Renkli TFT Önizleme`
- **Piksel Izgarası (Grid):** Yakınlaştırma yapıldığında gerçek donanım piksellerini simüle eden açılıp kapanabilir ızgara çizgileri.
- **Dinamik Pan & Zoom:** Fare tekerleğiyle serbest yakınlaştırma/uzaklaştırma, sürükleyerek kaydırma (pan) ve tek tıkla `Fit` / `100%` modları.

### 2. ✨ Yapay Zeka (AI) Piksel Karakter Motoru & Retro Sprite Engine
Gerçek fotoğrafları veya çizimleri doğrudan bir piksel sanatçısının elinden çıkmış gibi stilize retro 2D oyun karakterlerine (chibi anime/retro RPG sprite) dönüştürür:
- **`✨ AI Oyun Karakteri Oluştur` :** Fotoğrafı OpenCV yüz tespiti ile otomatik kadrajlar, yapay zeka istemiyle 1-bit monokrom oyun karakterine dönüştürür ve doğrudan OLED ekran çözünürlüğüne binarize eder.
- **Bulut API & Yerel Model Desteği (`⚙️` Ayarlar):**
  - **OpenAI:** DALL-E / GPT model entegrasyonu.
  - **Google Gemini:** Çok modlu (Multimodal) Image-to-Image dönüştürücü.
  - **Replicate:** SDXL / Flux ControlNet piksel sanatı modelleri.
  - **Yerel Akıllı Heuristic Motoru:** İnternet veya API anahtarı olmadan da anında çalışan akıllı yerel çizgi ve pikselleme motoru.
- **Stil Seçenekleri:**
  - *1-Bit OLED Sprite (Siyah Zemin)*
  - *Game Boy Karakter Portresi*
  - *8-Bit RPG Avatarı*
- **Yüz Odaklı Otomatik Kırpma (Face Focus):** OpenCV Haar Cascade ile yüzü tespit edip OLED en-boy oranına göre mükemmel portre kadrajı oluşturur.
- **Piksel Blok Boyutu & Kontur Çizgileri:** 1x, 2x, 3x, 4x, 6x blok boyutları, siyah karakter dış hatları (Sobel) ve posterize tonlama.
- **Yönlendirme & Döndürme Araçları:** Tek tıkla `↶ 90° Sol`, `↷ 90° Sağ`, `↻ 180°`, `⇄ Yatay Aynala`.

### 3. Gelişmiş Dithering & Fotoğraf Optimizasyon Motoru
Gerçek fotoğrafların 1-bit monokrom ekranlarda detay kaybetmeden net görünmesi için 4 farklı pikselleme algoritması:
1. **Floyd-Steinberg Dithering:** Gerçek fotoğraflardaki gölge ve ton geçişlerini koruyan hata yayma algoritması.
2. **Atkinson Dithering:** Retro Apple Macintosh tarzı, yüksek kontrastlı ve keskin kenarlı 1-bit estetiği.
3. **Bayer 4x4 Ordered Dithering:** Düzenli piksel matrisi görünümü.
4. **Simple Threshold:** Logolar ve teknik çizimler için keskin siyah-beyaz eşikleme.
- **Gerçek Zamanlı Filtreler:** Parlaklık (Brightness), Kontrast (Contrast) ve Keskinleştirme (Sharpness) kaydırıcıları.
- **Canlı Eşikleme (Threshold):** 0-255 anlık sayısal göstergeli kaydırıcı.
- **Renkleri Ters Çevir (Invert B/W):** Siyah ve beyaz pikselleri tek tıkla tersine çevirme.

### 3. C++ PROGMEM ve Arduino Kod Üretimi
- **Formatlar:**
  - `MONO 1-bit (Adafruit_GFX Horizontal)` — Yatay bit paketleme (`drawBitmap` uyumlu).
  - `SSD1306 Vertical Pages (LSB-top)` — 8 piksellik dikey sayfalar halinde doğrudan SSD1306 ekran belleği dizilimi.
  - `RGB565 (16-bit Renkli TFT)` — ST7735 / ST7789 gibi renkli ekranlar için 16-bit renk formatı.
- **Değişken Adı Temizleyici:** Türkçe karakterleri (`ç`, `ğ`, `ı`, `ö`, `ş`, `ü`), boşlukları ve geçersiz sembolleri otomatik olarak C++ standardına uygun geçerli tanımlayıcılara dönüştürür.
- **Tam Arduino `.ino` Taslak Anahtarı:**
  - Kapalıyken: Sade `PROGMEM` byte dizisi üretir.
  - Açıkken: `<Wire.h>`, `<Adafruit_GFX.h>`, `<Adafruit_SSD1306.h>` kütüphanelerini, `setup()` ve `display.drawBitmap(...)` fonksiyonlarını içeren, Arduino IDE'ye doğrudan yapıştırılıp derlenebilir eksiksiz kod üretir.

### 4. BYTE → IMAGE Tersine Dönüştürücü (Reverse Tool)
- Elinizdeki mevcut bir C++ `0x00, 0xFF, ...` dizisini yapıştırıp genişlik/yükseklik belirterek ekranda nasıl göründüğünü anında simüle edin.
- Çözülen görseli `PNG` veya `JPG` olarak kaydedin.

### 5. Dışa Aktarma Seçenekleri
- **Panoya Kopyala:** Tek tıkla görsel onay (`✓ Kopyalandı!`) ile panoya aktarma.
- **Header (.h) Dosyası:** Üretilen C++ kodunu doğrudan dosya olarak indirme.
- **Piksel Sanatı Kaydetme:** Görseli 1x orijinal boyutunda veya `Image.Resampling.NEAREST` algoritmasıyla 8x büyütülmüş net piksel sanatı formatında kaydetme.

---

## 🛠️ Kurulum ve Çalıştırma

### Gereksinimler:
- Python 3.10 veya üzeri
- `customtkinter`
- `Pillow`
- `numpy`

### Kurulum:
```bash
pip install -r requirements.txt
```

### Uygulamayı Başlatma:
```bash
python main.py
```

### Otomatik Testleri Çalıştırma:
```bash
python verify_pipeline.py
```

---

## 📂 Proje Mimarisi

```
Pix2Byte/
│
├── main.py                     # Uygulama giriş noktası ve ana kontrolör
├── requirements.txt            # Bağımlılık listesi
├── verify_pipeline.py          # Uçtan uca otomatik entegrasyon testleri
├── README.md                   # Kullanım kılavuzu ve teknik detaylar
│
├── core/
│   ├── __init__.py
│   ├── image_processor.py      # Boyutlandırma, kırpma, filtreler ve 4 dithering algoritması
│   └── code_generator.py       # C++ PROGMEM üretimi, .ino şablonu ve tersine byte çözücü
│
├── ui/
│   ├── __init__.py
│   ├── theme.py                # Renk paleti, koyu tema ve OLED donanım şablonları
│   ├── header.py               # Tipografik PIX 2 BYTE logosu ve canlı durum çubuğu
│   ├── canvas_view.py          # Donanım simülasyonu, piksel ızgarası, pan ve zoom tuvali
│   ├── control_panel.py        # Sol scrollable ayar paneli (6 modüler kart)
│   └── preview_panel.py        # Sağ çalışma alanı (IMAGE → BYTE ve BYTE → IMAGE sekmeleri)
│
└── sample_images/              # Örnek test fotoğrafları ve logolar
```
