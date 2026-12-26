---
applyTo: ".github/workflows/**,tools/**"
---

# İş Akışları ve DOI Doğrulama Araçları Kuralları

1. **En Düşük Yetki (`permissions`):** Her iş akışında açık ve asgari `permissions:` bloğu tanımla (`contents: read`; yalnızca `latest-posts.yml` için `contents: write`, yalnızca `codeql.yml` için `security-events: write`). `write-all` kesinlikle yasaktır.
2. **Ortak DOI Sözleşmesi (`doi-kontrol.yml` & `tools/doi_kontrol.py`):**
   - `.github/workflows/doi-kontrol.yml` 14+ uydu depo tarafından `uses: hypothermia15/hypothermia15/.github/workflows/doi-kontrol.yml@main` şeklinde çağrılır; arayüzünü (`workflow_call`) geriye dönük bozacak değişiklik yapma.
   - `tools/doi_kontrol.py` çıkış kodlarını koru (`0` temiz, `1` kayıtsız DOI, `2` ağ hatası > %10).
3. **Copilot Cloud Agent Güvenlik Duvarı:**
   - `.github/workflows/copilot-setup-steps.yml` içindeki tek job adı kesinlikle `copilot-setup-steps` olmalıdır.
   - `copilot-setup-steps.yml` içinde `doi.org` dış ağ erişimi gerektiren `tools/doi_kontrol.py` çağrılmaz; yalnızca çevrimdışı `tools/profil_kontrol.py` ve `unittest` çalışır.
4. **Test Zorunluluğu:** `tools/` altındaki her değişiklikte `python3 -m unittest discover -s tools -p "test_*.py" -v` ve `python3 tools/profil_kontrol.py` yeşil geçmelidir.
