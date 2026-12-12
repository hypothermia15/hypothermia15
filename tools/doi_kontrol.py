#!/usr/bin/env python3
"""Depodaki tum DOI'lerin doi.org uzerinde kayitli oldugunu dogrular.

Kullanim:  python3 doi_kontrol.py [depo_koku]

- Izlenen metin dosyalarindaki DOI'leri toplar (git ls-files).
- Her DOI'yi https://doi.org/api/handles/<doi> ile sorgular.
- Kayitli olmayan (404) DOI varsa 1 koduyla cikar ve dosya adlariyla listeler.
- Ag hatasi / zaman asimi kesin hata sayilmaz; uyari olarak raporlanir.
- Depo kokundeki `.doi-kontrol-yoksay` dosyasi (satir basina bir DOI, # yorum)
  bilerek haric tutulacak DOI'leri listeler.
"""
import concurrent.futures as cf
import html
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
ADAY = re.compile(r'(?<![\w.])10\.\d{4,9}/[^\s"\'\`|]+')
SICI = re.compile(r'<[^<>\s]*::[^<>\s]*>')  # ornek: <167::AID-CNE1>3.0.CO;2-Z


def temizle(d):
    d = html.unescape(d)
    if '%' in d:
        d = urllib.parse.unquote(d)
    # Markdown / HTML kalintilari
    d = re.split(r'[?&][A-Za-z_]+=|\]\(|\)\[|\),|\);|</|&quot|&#|\*\*|\]\]|\}\}', d)[0]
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
    for a, k in (('[', ']'), ('{', '}')):
        while d.endswith(k) and d.count(k) > d.count(a):
            d = d[:-1]
    return d.rstrip('.,;:!?*_~-=/')


def dosyalar(kok):
    try:
        out = subprocess.run(['git', '-C', str(kok), 'ls-files', '-z'], capture_output=True, check=True).stdout
        adlar = [a for a in out.decode('utf-8', 'ignore').split('\0') if a]
    except Exception:
        adlar = [str(p.relative_to(kok)) for p in kok.rglob('*') if p.is_file() and '.git' not in p.parts]
    for a in adlar:
        p = kok / a
        if p.suffix.lower() in UZANTILAR and 'node_modules' not in p.parts and p.is_file():
            yield a, p


def topla(kok):
    bulunan = {}
    for ad, p in dosyalar(kok):
        try:
            metin = p.read_text(encoding='utf-8', errors='ignore')
        except OSError:
            continue
        for m in ADAY.finditer(metin):
            d = temizle(m.group(0))
            if '/' not in d or len(d.split('/', 1)[1]) < 2:
                continue
            bulunan.setdefault(d.lower(), (d, set()))[1].add(ad)
    return bulunan


def sorgula(doi):
    url = 'https://doi.org/api/handles/' + urllib.parse.quote(doi, safe='/')
    son = 'ERR'
    for deneme in range(4):
        try:
            istek = urllib.request.Request(url, headers={'User-Agent': 'doi-kontrol/1.0'})
            with urllib.request.urlopen(istek, timeout=30) as y:
                return y.status
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return 404
            son = e.code
        except Exception:
            son = 'ERR'
        time.sleep(2 * (deneme + 1))
    return son


def main():
    kok = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '.').resolve()
    yoksay = set()
    yf = kok / '.doi-kontrol-yoksay'
    if yf.exists():
        yoksay = {s.split('#')[0].strip().lower() for s in yf.read_text(encoding='utf-8').splitlines()}
        yoksay.discard('')
    bulunan = {k: v for k, v in topla(kok).items() if k not in yoksay}
    with cf.ThreadPoolExecutor(8) as havuz:
        sonuc = dict(zip(bulunan, havuz.map(sorgula, [v[0] for v in bulunan.values()])))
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
    print('OK: Tum DOI kayitlari doi.org uzerinde dogrulandi.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
