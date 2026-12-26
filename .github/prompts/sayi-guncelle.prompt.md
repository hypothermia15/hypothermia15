---
description: "ÇRS Makale Kulübü sayı/makale/DOI sayıları veya herhangi bir rehberin metriklerini README ve SVG'lerde eşzamanlı güncelle"
---

Verilen güncel sayıları (ör. ÇRS Makale Kulübü sayı, makale ve DOI sayısı; Soru Bankası madde sayısı; Psikofarmakoloji ilaç sayısı) depodaki **tüm eşleşen yerlerde** eşzamanlı güncelle:

1. `README.md` içinde:
   - `Şu An Neredesiniz?` kartı
   - `Öne Çıkan 6 Rehber` kartı (ilgili araç öne çıkanlardaysa)
   - İlgili kategori tablosu satırı
2. Görseller içinde (her ikisi birden: `-light.svg` ve `-dark.svg`):
   - `assets/ecosystem-map-{light,dark}.svg`
   - Varsa `assets/hero-{light,dark}.svg` KPI kartları
3. Hiçbir yerde eski sayı kalmadığını `grep` ile kontrol et, ardından `python3 tools/profil_kontrol.py` çalıştırıp yeşil geçtiğini doğrula.
