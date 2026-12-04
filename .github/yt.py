"""Sayfa altındaki sosyal bağlantılara (<p data-social-link>) o dilin YouTube kanalını ekler.
Kullanım: python3 .github/yt.py ekle | kontrol   (idempotent; kalite.yml kontrol, blog-publisher.yml ekle)
Kanallar 04.12.2026'da açıldı; kimlikler claude/sosyal-medya-takip.md."""
import re, sys, pathlib
KOK = pathlib.Path(__file__).resolve().parent.parent
KANAL = {'': 'mobilcv', 'en': 'mobilcven', 'ru': 'mobilcvru', 'de': 'mobilcvde', 'fr': 'mobilcvfr', 'es': 'mobilcves',
         'pt': 'mobilcvpt', 'it': 'mobilcvit', 'ar': 'mobilcvar', 'zh': 'mobilcvzh', 'ja': 'mobilcvjp'}
P = re.compile(r'(<p data-social-link[^>]*>)(.*?)(</p>)', re.S)
YT = re.compile(r' · <a href="https://www\.youtube\.com/@[^"]+" data-yt[^>]*>YouTube</a>')
def bag(k): return f' · <a href="https://www.youtube.com/@{KANAL[k]}" data-yt target="_blank" rel="noopener me">YouTube</a>'
def sayfalar():
    for k in KANAL:
        d = KOK / k if k else KOK
        for f in sorted(d.glob('*.html')): yield k, f
def main(mod):
    sorun, degisen, n = [], 0, 0
    for k, f in sayfalar():
        s = f.read_text(encoding='utf-8')
        if not P.search(s): continue
        n += 1
        yeni = P.sub(lambda m: m.group(1) + YT.sub('', m.group(2)) + bag(k) + m.group(3), s, count=1)
        if yeni != s:
            if mod == 'ekle': f.write_text(yeni, encoding='utf-8'); degisen += 1
            else: sorun.append(str(f.relative_to(KOK)))
    if mod == 'kontrol':
        print(f'{n} sayfa, {len(sorun)} sorun'); [print(' -', x) for x in sorun[:20]]; sys.exit(1 if sorun else 0)
    print(f'{n} sayfa, {degisen} degisti')
if __name__ == '__main__': main(sys.argv[1] if len(sys.argv) > 1 else 'kontrol')
