#!/usr/bin/env python3
"""Depodaki tum DOI'lerin doi.org uzerinde kayitli oldugunu dogrular.

Kullanim:  python3 doi_kontrol.py [depo_koku]

- Izlenen metin dosyalarindaki DOI'leri toplar (git ls-files).
- Her DOI'yi https://doi.org/api/handles/<doi> ile sorgular.
- Kayitli olmayan (404) DOI varsa 1 koduyla cikar ve dosya adlariyla listeler.
- Ag hatasi / zaman asimi / hiz siniri "kayitsiz" sayilmaz; uyari olarak
  raporlanir. Ancak dogrulanamayan DOI orani %10'u asarsa 2 koduyla cikar
  (dogrulama yapilamadiysa sessizce "OK" denmez).
- Depo kokundeki `.doi-kontrol-yoksay` dosyasi (satir basina bir DOI, # yorum)
  bilerek haric tutulacak DOI'leri listeler.
"""
import concurrent.futures as cf
import csv
import html
import io
import json
import pathlib
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

UZANTILAR = {'.html', '.htm', '.js', '.mjs', '.cjs', '.ts', '.mts', '.tsx', '.jsx',
             '.json', '.md', '.cff', '.txt', '.yml', '.yaml', '.csv', '.bib', '.xml', '.svg'}
AYIRAC = r'(?:/|\\/|%2[Ff]|\\u002[fF])'
ADAY = re.compile(r'(?:(?<![A-Za-z0-9.])|(?<=%2[Ff]))10\.\d{4,9}' + AYIRAC + r'[^\s"\'\`|]+')
BITISIK = re.compile(r'(?<=[,;])(?=10\.\d{4,9}' + AYIRAC + ')')
JS_U = re.compile(r'\\u([0-9a-fA-F]{4})')  # JS/JSON unicode kacisi
# DOI icinde beklenmeyen karakterler: bosluk/denetim, ASCII disi (tipografik tirnak,
# uzun tire, NBSP, sifir genislikli bosluk...), tirnaklar, dikey cizgi, ters bolu.
KES = re.compile(r'[^\x21-\x7e]|["\'`|\\]')
SICI = re.compile(r'<[^<>\s]*::[^<>\s]*>')  # ornek: <167::AID-CNE1>3.0.CO;2-Z
BELIRSIZ_ESIK = 0.10  # dogrulanamayan DOI orani bunu asarsa cikis kodu 2


def temizle(d, alanin_tamami=False):
    d = html.unescape(d)
    if '%' in d:
        d = urllib.parse.unquote(d)
    # JSON/JS kacislari: ters bolulu "/" ve unicode kacisi cozulur; kalan ters boluden,
    # tirnaktan, bosluktan ve ASCII disi karakterden itibaren kesilir
    d = JS_U.sub(lambda m: chr(int(m.group(1), 16)), d.replace('\\/', '/'))
    d = KES.split(d, maxsplit=1)[0]
    # Markdown / HTML kalintilari
    d = re.split(r'[?&][A-Za-z_]+=|\]\(|\)\[|\),|\);|</|\*\*|\]\]|\}\}', d)[0]
    # SICI disindaki < > karakterlerinde kes
    cikti, i = [], 0
    while i < len(d):
        c = d[i]
        if c == '<':
            m = SICI.match(d, i)
            if not m:
                break
            cikti.append(m.group(0))
            i = m.end()
            continue
        if c == '>':
            break
        cikti.append(c)
        i += 1
    d = ''.join(cikti)
    # Dengesiz kapanis parantezinde kes
    derinlik = 0
    for i, c in enumerate(d):
        if c == '(':
            derinlik += 1
        elif c == ')':
            if derinlik == 0:
                d = d[:i]
                break
            derinlik -= 1
    onceki = None
    while d != onceki:  # "]." gibi karisik kuyruklar icin sabitlenene kadar
        onceki = d
        for a, k in (('[', ']'), ('{', '}')):
            while d.endswith(k) and d.count(k) > d.count(a):
                d = d[:-1]
        if not alanin_tamami:
            d = d.rstrip('.,;:!?*_~-=/')
    return d


def dosyalar(kok):
    try:
        out = subprocess.run(['git', '-C', str(kok), 'ls-files', '-z'], capture_output=True, check=True).stdout
        adlar = [a for a in out.decode('utf-8', 'ignore').split('\0') if a]
    except Exception:
        adlar = [str(p.relative_to(kok)) for p in kok.rglob('*') if p.is_file()
                 and '.git' not in p.parts and '.doi-kontrol-araci' not in p.parts]
    for a in adlar:
        p = kok / a
        if p.suffix.lower() in UZANTILAR and 'node_modules' not in p.parts and p.is_file():
            yield a, p


def adaylar(metin, yapilandirilmis=False):
    """Metindeki temizlenmis DOI adaylarini verir."""
    metin = BITISIK.sub(' ', metin)
    for m in ADAY.finditer(metin):
        onek = metin[:m.start()].strip().lower()
        tam = (yapilandirilmis and not metin[m.end():].strip()
               and onek in ('', 'https://doi.org/', 'http://doi.org/',
                            'https://dx.doi.org/', 'http://dx.doi.org/', 'doi:'))
        d = temizle(m.group(0), tam)
        if '/' in d and d.split('/', 1)[1]:
            yield d


def bib_degerleri(metin):
    """BibTeX alan degerlerini ic ice suslu parantezleri koruyarak verir."""
    alan = re.compile(r'\b[\w:-]+\s*=')
    konum = 0
    while m := alan.search(metin, konum):
        konum = m.end()
        parcalar = []
        while True:
            while konum < len(metin) and metin[konum].isspace():
                konum += 1
            if konum >= len(metin):
                break
            bas = konum
            if metin[konum] in '{"':
                acilis = metin[konum]
                konum += 1
                bas = konum
                derinlik = 1 if acilis == '{' else 0
                while konum < len(metin):
                    c = metin[konum]
                    if c == '\\' and konum + 1 < len(metin):
                        konum += 2
                        continue
                    if c == '{':
                        derinlik += 1
                    elif c == '}':
                        derinlik -= 1
                        if acilis == '{' and derinlik == 0:
                            break
                    elif c == '"' and acilis == '"' and derinlik == 0:
                        break
                    konum += 1
                parcalar.append(metin[bas:konum])
                konum += konum < len(metin)
            else:
                while konum < len(metin) and metin[konum] not in ',}#\r\n':
                    konum += 1
                parcalar.append(metin[bas:konum].strip())
            while konum < len(metin) and metin[konum].isspace():
                konum += 1
            if konum >= len(metin) or metin[konum] != '#':
                break
            konum += 1
        yield ''.join(parcalar)


def topla(kok):
    bulunan = {}
    for ad, p in dosyalar(kok):
        try:
            metin = p.read_text(encoding='utf-8', errors='ignore')
        except OSError:
            continue
        if p.suffix.lower() == '.csv':
            metinler = (hucre for satir in csv.reader(io.StringIO(metin, newline='')) for hucre in satir)
        elif p.suffix.lower() == '.bib':
            metinler = bib_degerleri(metin)
        else:
            metinler = (metin,)
        for parca in metinler:
            for d in adaylar(parca, p.suffix.lower() in ('.csv', '.bib')):
                bulunan.setdefault(d.lower(), (d, set()))[1].add(ad)
    return bulunan


def _yanit_kodu(govde):
    """Handle API JSON govdesindeki responseCode (1 = bulundu, 100 = kayit yok)."""
    try:
        return json.loads(govde.decode('utf-8', 'ignore')).get('responseCode')
    except Exception:
        return None


def sorgula(doi, deneme_sayisi=4):
    """200 = kayitli, 404 = kayitsiz; diger her sey (429, 5xx, 'ERR') = dogrulanamadi.

    Yalnizca Handle API'nin kendi JSON yaniti kesin sayilir; araya giren bir
    vekil/CDN sayfasinin 200 ya da 404 donmesi sahte "gecerli"/"kayitsiz" uretmez.
    """
    url = 'https://doi.org/api/handles/' + urllib.parse.quote(doi, safe='/')
    son = 'ERR'
    for deneme in range(deneme_sayisi):
        bekle = 2 * (deneme + 1)
        try:
            istek = urllib.request.Request(url, headers={'User-Agent': 'doi-kontrol/1.0'})
            with urllib.request.urlopen(istek, timeout=30) as y:
                if y.status == 200 and _yanit_kodu(y.read()) == 1:
                    return 200
                son = 'ERR'
        except urllib.error.HTTPError as e:
            if e.code == 404:
                try:
                    kod = _yanit_kodu(e.read())
                except Exception:
                    kod = None
                if kod == 100:
                    return 404
                son = 'ERR'
            else:
                son = e.code
                try:
                    bekle = max(bekle, min(60, int(e.headers.get('Retry-After') or 0)))
                except (TypeError, ValueError):
                    pass
        except Exception:
            son = 'ERR'
        if deneme < deneme_sayisi - 1:
            time.sleep(bekle)
    return son


def main():
    for akis in (sys.stdout, sys.stderr):  # konsol kod sayfasi yuzunden cokme olmasin
        try:
            akis.reconfigure(errors='backslashreplace')
        except Exception:
            pass
    kok = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '.').resolve()
    yoksay = set()
    yf = kok / '.doi-kontrol-yoksay'
    if yf.exists():
        yoksay = {s.split('#')[0].strip().lower() for s in yf.read_text(encoding='utf-8').splitlines()}
        yoksay.discard('')
    bulunan = {k: v for k, v in topla(kok).items() if k not in yoksay}
    with cf.ThreadPoolExecutor(8) as havuz:
        sonuc = dict(zip(bulunan, havuz.map(sorgula, [v[0] for v in bulunan.values()])))
    # Hiz siniri / gecici hata alanlari bir kez de sirayla (yavas) yeniden dene
    kalan = [k for k, s in sonuc.items() if s not in (200, 404)]
    if len(kalan) <= 25:  # toplu kesintide dakikalarca beklemenin anlami yok
        for k in kalan:
            time.sleep(1)
            sonuc[k] = sorgula(bulunan[k][0], 2)
    gecersiz = sorted(k for k, s in sonuc.items() if s == 404)
    belirsiz = sorted(k for k, s in sonuc.items() if s not in (200, 404))
    print(f'Toplam benzersiz DOI: {len(bulunan)} | gecerli: {len(bulunan) - len(gecersiz) - len(belirsiz)} '
          f'| kayitsiz: {len(gecersiz)} | dogrulanamadi: {len(belirsiz)}')
    for k in belirsiz:
        print(f'UYARI dogrulanamadi ({sonuc[k]}): {bulunan[k][0]}  <- {", ".join(sorted(bulunan[k][1]))}')
    for k in gecersiz:
        print(f'HATA doi.org kaydi yok: {bulunan[k][0]}  <- {", ".join(sorted(bulunan[k][1]))}')
    if gecersiz:
        print('\nDuzeltin ya da bilerek haric tutmak icin .doi-kontrol-yoksay dosyasina ekleyin.')
        return 1
    if belirsiz:
        if len(belirsiz) > BELIRSIZ_ESIK * len(bulunan):
            print(f'\nHATA: {len(belirsiz)}/{len(bulunan)} DOI dogrulanamadi (ag hatasi / hiz siniri); '
                  'sonuc guvenilir degil, yeniden calistirin.')
            return 2
        print(f'OK: Kayitsiz DOI yok; ancak {len(belirsiz)} DOI ag hatasi nedeniyle dogrulanamadi (uyarilara bakin).')
        return 0
    print('OK: Tum DOI kayitlari doi.org uzerinde dogrulandi.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
