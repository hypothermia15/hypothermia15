---
description: "Depodaki tüm profil, SVG, README, CITATION.cff ve DOI bütünlüğünü uçtan uca denetle"
---

Depoda kapsamlı bir kalite ve akademik doğruluk denetimi yap:

1. **Çevrimdışı bütünlük ve şema testleri (her ortamda çalışır):**
   ```bash
   python3 -m unittest discover -s tools -p "test_*.py" -v
   python3 tools/profil_kontrol.py
   ```
2. **Canlı DOI kaydı denetimi (yalnızca dış ağa açık yerel ortamda; Copilot Cloud Agent'ta `doi.org` güvenlik duvarı nedeniyle PR CI `profil-doi-kontrol.yml` üzerinden doğrulanır):**
   ```bash
   python3 tools/doi_kontrol.py .
   ```
3. Tespit edilen her sorunu dosya:satır referansıyla özetle ve yalnızca doğrulanmış kaynaklarla (uydurma DOI/sayı olmadan) en küçük düzeltmeyi öner.
