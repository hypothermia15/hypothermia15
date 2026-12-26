# Çocuk ve Ergen Psikiyatrisi (ÇRS) Profil & Copilot Pro Geliştirme İlkeleri

Bu depo Doç. Dr. Miraç Barış Usta (Ondokuz Mayıs Üniversitesi Tıp Fakültesi, Çocuk ve Ergen Ruh Sağlığı ve Hastalıkları AD) tarafından yürütülen açık erişimli dijital eğitim ve klinik karar destek ekosisteminin ana profil ve ortak doğrulama deposudur.

## Temel Klinik ve Hukuki İlkeler

1. **Veri Kaydetmeme & KVKK Güvencesi:** Tüm araçlar %100 istemci taraflı çalışır. Hiçbir hasta yanıtı, klinik ölçek girdisi veya kişisel veri `localStorage`, `sessionStorage`, çerez veya uzak sunucuya kaydedilmez (`localStorage` yalnızca tema ve yazı boyutu gibi arayüz tercihleri için kullanılabilir).
2. **Yalnızca Doğrulanabilir Hakemli Kaynak (DOI / PMID / Resmî KÜB / Mevzuat):** Uydurma veya doğrulanmamış kaynak, oran ya da kesme puanı kesinlikle eklenmez; her klinik iddia Crossref/PubMed üzerinden doğrulanmış DOI ile desteklenir.
3. **Keyfi Norm ve Tanı Etiketi Yok:** Eğitim ve ham puan / karar destek araçları klinik değerlendirmenin yerine geçmez; keyfi norm, T-puanı, bireysel kader skoru veya otomatik tanı etiketi üretmez.
4. **Özel Depo + Açık GitHub Pages Bağlantı Kuralı:** Özgün 18 depo `Private` olarak barındırılır ve herkese açık web sayfalarından yayınlanır. `README.md` veya HTML/JS içinde dış ziyaretçiye `404` verecek `https://github.com/hypothermia15/<ozel-depo>` bağlantısı kullanılmaz; `LICENSE` dosyasına asla dokunulmaz, `CITATION.cff` ise yalnızca yeni akademik sürüm (`version` / `date-released`) uyumlandırmalarında güncellenir.
5. **Erişilebilirlik ve Hekim Dostu Dil:** Profil vitrininde teknik bilgisi olmayan doktorlar esas alınır. `#research` üstünde yazılım jargonu (`PWA`, `XML`, `SM-2`, `CODEOWNERS`, `dogrulama.yml`) ve `| özel |` sütun etiketi kullanılmaz; tüm görseller koyu/açık tema uyumludur (`920px` SVG).

## Zorunlu Doğrulama Komutları (Copilot Cloud Agent & Yerel)

- **Çevrimdışı doğrulama (her değişiklikte zorunlu — bulut ajanında güvenlik duvarına takılmaz):**
  ```bash
  python3 -m unittest discover -s tools -p "test_*.py" -v
  python3 tools/profil_kontrol.py
  ```
- **Canlı DOI doğrulaması (yerel geliştirme & GitHub Actions PR CI):**
  - `python3 tools/doi_kontrol.py .` komutu `https://doi.org` dış ağ erişimi gerektirir. GitHub Copilot Cloud Agent ortamının varsayılan güvenlik duvarı `doi.org` çıkışını engellediğinden bulut oturumunda bu komutu zorlamayın; PR açıldığında `.github/workflows/profil-doi-kontrol.yml` GitHub Actions üzerinde tüm DOI'leri birleştirme öncesi otomatik doğrular.

## Dosya-Bazlı Kurallar ve Özel Ajanlar

- Ayrıntılı kurallar `.github/instructions/` altındadır (`svg-editorial`, `doctor-readme`, `doi-and-workflows`).
- Uzmanlaşmış işler için `.github/agents/klinik-editor.agent.md` ve `.github/agents/gorsel-atlas.agent.md` özel ajanları ile `.github/prompts/` altındaki hazır istemleri kullanın.
