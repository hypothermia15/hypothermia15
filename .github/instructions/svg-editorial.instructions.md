---
applyTo: "assets/**/*.svg"
---

# Editoryal SVG Tasarım Kuralları (*Lancet / Nature Digital Medicine*)

`assets/` altındaki tüm SVG görsellerini düzenlerken şu kurallara kesin olarak uy:

1. **Boyut ve Koyu/Açık Eşliği:**
   - Her görselin `-light.svg` ve `-dark.svg` ikiz sürümü birlikte güncellenmelidir.
   - Sabit genişlik `920` (`width="920"`):
     - `hero-{light,dark}.svg`: `viewBox="0 0 920 256"` (`height="256"`)
     - `doctor-guide-{light,dark}.svg`: `viewBox="0 0 920 96"` (`height="96"`)
     - `ecosystem-map-{light,dark}.svg`: `viewBox="0 0 920 448"` (`height="448"`)
     - `section-*-{light,dark}.svg`: `viewBox="0 0 920 62"` (`height="62"`)
   - Her kök `<svg>` etiketinde `role="img"` ve açıklayıcı `aria-label` bulunmalıdır.
2. **GitHub Camo Güvenliği:**
   - `<script>`, `<foreignObject>`, `@import` ve harici web fontu URL'leri (`fonts.googleapis.com` vb.) **kesinlikle yasaktır**.
   - Yalnızca çapraz platform font yığınları kullanılır: `Georgia, 'Times New Roman', serif` ve `system-ui, -apple-system, 'Segoe UI', Roboto, Arial, sans-serif`.
   - `@keyframes` içeren her SVG'de `@media (prefers-reduced-motion: reduce)` kuralı bulunmalıdır.
3. **Renk Paleti ve Türkçe Tipografi:**
   - Açık tema zemini `#FCFBF8 → #F2F6F4`, mürekkep `#142220`, vurgular `#174D3D` (Klinik), `#8C5A2B` (Asistan), `#25548C` (Modeller), `#634082` (Aile).
   - Koyu tema zemini `#0C1413 → #12201E`, mürekkep `#F2F8F7`, vurgular `#6EE7D2`, `#FBBF24`, `#7DD3FC`, `#D8B4FE`.
   - Linux `DejaVu Sans` metrikleri daha geniştir; kart ve rozet içi metinlerde en az `16px` sağ boşluk bırak.
   - Sabit ay/yıl damgası (`Aralık 2026` gibi) ve yazılım jargonu (`PWA`, `XML`, `SM-2`, `GitHub Pro CI`) ekleme.
4. **Doğrulama:** Her değişiklikten sonra `python3 tools/profil_kontrol.py` çalıştır.
