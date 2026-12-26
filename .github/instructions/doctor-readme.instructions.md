---
applyTo: "README.md"
---

# Hekim Dostu Profil `README.md` Kuralları

`README.md` dosyasının birincil okuyucusu teknik bilgisi olmayan çocuk-ergen psikiyatristleri, pediatristler ve asistan hekimlerdir:

1. **Sıfır Yazılım Jargonu (`#research` üstünde):** `PWA`, `XML`, `SM-2`, `CODEOWNERS`, `dogrulama.yml`, `copilot-instructions` gibi terimler `#research` üstündeki Türkçe hekim bölümünde kullanılmaz (teknik kalite ayrıntıları yalnızca `#atif` altındaki katlanabilir blokta yer alır).
2. **Erişim Sütunu ve Lisans Doğruluğu:**
   - Tablolarda `| Kod |` başlığı veya `| özel |` hücresi **kesinlikle kullanılmaz**.
   - Her aracın `Erişim` sütununda `[**Aç&nbsp;→**](canlı_url)` yer alır; yalnızca kaynak kodu herkese açık olan depolarda altında `<br><sub><a href="https://github.com/hypothermia15/<depo>">kod</a></sub>` bulunur.
   - `karar-algoritmalari` (*All Rights Reserved*) hiçbir satırda "açık kaynak" diye etiketlenmez.
   - 18 özel deponun `https://github.com/hypothermia15/<ozel-depo>` URL'si (404 verir) asla eklenmez.
3. **Derin Bağlantılar ve Otomasyon İşaretleri:**
   - `Hızlı Geçiş` bölümündeki 44 `https://hypothermia15.github.io/...#...` hash derin bağlantısı `miracbarisusta.com`'a çevrilmez (açılış sayfaları SPA hash rotasını desteklemez).
   - `<!-- BLOG-POST-LIST:START -->` ve `<!-- BLOG-POST-LIST:END -->` işaretleri `latest-posts.yml` için dokunulmadan korunur.
   - Tüm 16 SVG `<picture>` ile (`prefers-color-scheme: dark` + `light`) referanslanır; her iç `#anchor` bir `<a id="...">` hedefine karşılık gelir.
4. **Doğrulama:** Her düzenlemeden sonra `python3 tools/profil_kontrol.py` çalıştır.
