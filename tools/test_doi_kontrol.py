import contextlib
import io
import pathlib
import tempfile
import unittest
import urllib.error
from unittest import mock

from tools import doi_kontrol as kontrol


class CikarimTesti(unittest.TestCase):
    def test_kacislar_ve_tek_karakterli_sonek(self):
        metin = r'10.1234\u002fx,10.1234\u002Fy;10.1234%2Fz,10.1234\/w'
        self.assertEqual(list(kontrol.adaylar(metin)), [
            '10.1234/x', '10.1234/y', '10.1234/z', '10.1234/w',
        ])
        self.assertEqual(list(kontrol.adaylar('10.1234/ 10.1234/x')), ['10.1234/x'])

    def test_csv_ve_bib_alanlari(self):
        with tempfile.TemporaryDirectory() as dizin:
            kok = pathlib.Path(dizin)
            csv = kok / 'kaynaklar.csv'
            bib = kok / 'kaynaklar.bib'
            csv.write_text('id,doi,year\n1,10.3390/ijms272210332,2026\n'
                           '2,"10.1234/a,b;(c)",2025\n'
                           '3,"10.1234/end,",2024\n', encoding='utf-8')
            bib.write_text('@article{key,doi={10.3389/fmed.2026.2017024},year={2026},'
                           'note="{see 10.1234/a,b;(c)}",'
                           'other = {10.1234/nested{a,b}} # "/tail",'
                           'url = 10.1234/x,year=2024,'
                           'doi={10.1234/end;}}\n', encoding='utf-8')
            with mock.patch.object(kontrol, 'dosyalar', return_value=[
                    (p.name, p) for p in (csv, bib)]):
                bulunan = kontrol.topla(kok)
            self.assertEqual(set(bulunan), {
                '10.3390/ijms272210332', '10.3389/fmed.2026.2017024',
                '10.1234/a,b;(c)', '10.1234/nested{a,b}/tail', '10.1234/x',
                '10.1234/end,', '10.1234/end;',
            })
            self.assertEqual(bulunan['10.1234/a,b;(c)'][1], {csv.name, bib.name})


class SorguTesti(unittest.TestCase):
    def test_handle_yaniti_ve_kayitsiz(self):
        yanit = mock.MagicMock()
        yanit.__enter__.return_value.status = 200
        yanit.__enter__.return_value.read.return_value = b'{"responseCode":1}'
        with mock.patch.object(kontrol.urllib.request, 'urlopen', return_value=yanit) as ac:
            self.assertEqual(kontrol.sorgula('10.1234/a,b'), 200)
            self.assertIn('10.1234/a%2Cb', ac.call_args.args[0].full_url)
        hata = urllib.error.HTTPError('url', 404, 'missing', {}, io.BytesIO(b'{"responseCode":100}'))
        with mock.patch.object(kontrol.urllib.request, 'urlopen', side_effect=hata):
            self.assertEqual(kontrol.sorgula('10.1234/x'), 404)

    def test_gecici_hatalar_ve_bekleme(self):
        hata = urllib.error.HTTPError('url', 429, 'rate limit', {'Retry-After': '7'}, io.BytesIO())
        with mock.patch.object(kontrol.urllib.request, 'urlopen', side_effect=[
                hata, TimeoutError(), TimeoutError(), TimeoutError()]), \
                mock.patch.object(kontrol.time, 'sleep') as bekle:
            self.assertEqual(kontrol.sorgula('10.1234/x'), 'ERR')
            self.assertEqual(bekle.call_args_list, [mock.call(7), mock.call(4), mock.call(6)])

    def test_sahte_404_ve_gecersiz_200_kesin_sayilmaz(self):
        hata = urllib.error.HTTPError('url', 404, 'proxy', {}, io.BytesIO(b'not json'))
        yanit = mock.MagicMock()
        yanit.__enter__.return_value.status = 200
        yanit.__enter__.return_value.read.return_value = b'not json'
        with mock.patch.object(kontrol.urllib.request, 'urlopen', side_effect=[hata, yanit]), \
                mock.patch.object(kontrol.time, 'sleep'):
            self.assertEqual(kontrol.sorgula('10.1234/x', 2), 'ERR')


class CikisTesti(unittest.TestCase):
    def calistir(self, durumlar, yoksay=''):
        with tempfile.TemporaryDirectory() as dizin:
            kok = pathlib.Path(dizin)
            (kok / '.doi-kontrol-yoksay').write_text(yoksay, encoding='utf-8')
            bulunan = {f'10.1234/{i}': (f'10.1234/{i}', {'kaynak.csv'})
                       for i in range(len(durumlar))}
            def sorgu(doi, deneme_sayisi=4):
                return durumlar[int(doi.rsplit('/', 1)[1])]
            with mock.patch.object(kontrol, 'topla', return_value=bulunan), \
                    mock.patch.object(kontrol, 'sorgula', side_effect=sorgu) as sor, \
                    mock.patch.object(kontrol.time, 'sleep') as bekle, \
                    mock.patch.object(kontrol.sys, 'argv', ['doi_kontrol.py', str(kok)]), \
                    contextlib.redirect_stdout(io.StringIO()) as cikti:
                kod = kontrol.main()
            return kod, cikti.getvalue(), sor.call_args_list, bekle.call_args_list

    def test_temiz_ve_yoksay(self):
        kod, cikti, sor, _ = self.calistir([200, 404], '10.1234/1 # bilerek\n')
        self.assertEqual(kod, 0)
        self.assertIn('Toplam benzersiz DOI: 1', cikti)
        self.assertEqual(sor, [mock.call('10.1234/0')])

    def test_kayitsiz_hata_onceligi(self):
        kod, cikti, sor, bekle = self.calistir([404, 'ERR'])
        self.assertEqual(kod, 1)
        self.assertIn('HATA doi.org kaydi yok', cikti)
        self.assertIn(mock.call('10.1234/1', 2), sor)
        self.assertEqual(bekle, [mock.call(1)])

    def test_belirsiz_esik(self):
        kod, cikti, _, _ = self.calistir(['ERR'] + [200] * 9)
        self.assertEqual(kod, 0)
        self.assertIn('UYARI dogrulanamadi', cikti)
        kod, cikti, _, _ = self.calistir(['ERR'] * 2 + [200] * 8)
        self.assertEqual(kod, 2)
        self.assertIn('2/10 DOI dogrulanamadi', cikti)

    def test_toplu_kesintide_sirali_tekrar_yapilmaz(self):
        kod, _, sor, bekle = self.calistir(['ERR'] * 26)
        self.assertEqual(kod, 2)
        self.assertEqual(len(sor), 26)
        self.assertEqual(bekle, [])


if __name__ == '__main__':
    unittest.main()
