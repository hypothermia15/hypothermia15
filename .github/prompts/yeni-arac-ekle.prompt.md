---
description: "Profil README'sine, 4 sütunlu Ekosistem Haritasına ve Hero/kategori SVG sayaçlarına yeni bir klinik veya eğitim aracı ekle"
---

Yeni bir etkileşimli klinik/eğitim aracını `hypothermia15/hypothermia15` vitrinine eksiksiz ve tutarlı biçimde ekle:

1. **Envanter kontrolü:** Aracın canlı URL'sini, kategorisini (`klinik` / `asistan` / `modeller` / `aile`), kaynak kodunun açık olup olmadığını (özel depo ise asla GitHub repo URL'si ekleme!) ve `assets/thumbs/<slug>.jpg` kapak görselinin varlığını doğrula.
2. **`README.md` güncellemesi:**
   - Üst navigasyon çubuğundaki kategori sayacını 1 artır.
   - Uygunsa `Şu An Neredesiniz?` kartına ekle.
   - İlgili kategori tablosuna jargonsuz Türkçe açıklamayla satır ekle; `Erişim` sütununda `[**Aç&nbsp;→**](canlı_url)` (ve yalnızca açık kaynak/kodlu depoysa altında nötr `kod` bağlantısı) kullan.
   - İngilizce `#research` özetindeki toplam araç sayısını güncelle.
3. **Koyu/Açık SVG güncellemesi:**
   - `assets/hero-{light,dark}.svg` içindeki toplam etkileşimli araç (ve çevrimdışı) sayacını güncelle.
   - `assets/ecosystem-map-{light,dark}.svg` başlık, ilgili sütun kartı ve alt şerit sayaçlarını güncelle.
   - İlgili `assets/section-<kategori>-{light,dark}.svg` sağ rozet sayacını güncelle.
4. **Doğrulama:**
   - `python3 -m unittest discover -s tools -p "test_*.py" -v` ve `python3 tools/profil_kontrol.py` komutlarını çalıştırıp yeşil geçtiğini doğrula.
