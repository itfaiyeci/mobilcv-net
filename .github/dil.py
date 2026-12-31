# -*- coding: utf-8 -*-
"""mobilcv.net dil seçici ve dil ana sayfaları arasındaki hreflang bağlantıları – 02.12.2026.
  python3 .github/dil.py ekle     # her sayfanın </header> satırından sonra dil çubuğunu ekler/yeniler; dil ana sayfalarına hreflang ekler
  python3 .github/dil.py kontrol  # dil çubuğu eksik/eski ya da hreflang eksikse çıkış 1 (CI)
Neden: 02.12 denetimi – Türkçe ana sayfadan başka dile geçiş yoktu, diğer diller yalnız İngilizceye bağlanıyordu,
RU/DE/FR/ES/PT/IT/AR/ZH ana sayfalarında hreflang yoktu.
Japonca ana sayfa 03.12'de eklendi (ja/index.html).
Sayfanın kendi "lang-switch" bağlantısı (karşılık gelen sayfaya giden) olduğu gibi kalır."""
import pathlib, re, sys

KOK = pathlib.Path(__file__).resolve().parent.parent
ATLA = {'.git', 'node_modules'}
# (kod, klasör, görünen ad) – sıra: Türkçe, İngilizce, sonra sayfa sayısına göre
DILLER = [
    ('tr', '', 'Türkçe'), ('en', 'en/', 'English'), ('ru', 'ru/', 'Русский'),
    ('de', 'de/', 'Deutsch'), ('fr', 'fr/', 'Français'), ('es', 'es/', 'Español'),
    ('pt', 'pt/', 'Português'), ('it', 'it/', 'Italiano'), ('ar', 'ar/', 'العربية'),
    ('zh', 'zh/', '中文'), ('ja', 'ja/', '日本語'),
]
SITE = 'https://mobilcv.net/'
BAS, SON = '<!--dil-bar-->', '<!--/dil-bar-->'
STIL = ('<style data-dil-bar>.dil-bar{display:flex;flex-wrap:wrap;justify-content:center;align-items:center;'
        'gap:2px 4px;margin:4px 0 10px;font-size:.82em;line-height:1.6;color:#64748b}'
        '.dil-bar a{color:#475569;text-decoration:none;padding:2px 7px;border-radius:6px}'
        '.dil-bar a:hover{background:#f1f5f9;color:#2563eb}'
        '.dil-bar a[aria-current]{font-weight:700;color:#2563eb}'
        '@media print{.dil-bar{display:none}}</style>')


def sayfa_dili(rel):
    ilk = rel.parts[0] if len(rel.parts) > 1 else ''
    return ilk if ilk in {k for k, _, _ in DILLER} else 'tr'


def cubuk(dil):
    parca = []
    for kod, klasor, ad in DILLER:
        yon = ' dir="rtl"' if kod == 'ar' else ''
        akt = ' aria-current="true"' if kod == dil else ''
        parca.append(f'<a href="{SITE}{klasor}" hreflang="{kod}" lang="{kod}"{yon}{akt}>{ad}</a>')
    return (f'{BAS}<nav class="dil-bar" aria-label="Language / Dil"><span aria-hidden="true">🌐</span> '
            + ' '.join(parca) + f'</nav>{SON}')


# 31.12.2026 – iki ayrı küme (tek yönlü hreflang düzeltmesi):
#  LISTE: meslek örnekleri listesi. Türkçe karşılığı ana sayfanın kendisidir (142 meslek listesi).
#  ANA:   dil ana sayfaları (blog). Türkçede ayrı blog ana sayfası yok; bu yüzden kümede tr yok, x-default İngilizce.
LISTE = {'tr': 'index.html', 'en': 'en/cv-examples.html', 'ru': 'ru/primery-rezyume.html', 'de': 'de/lebenslauf-muster.html',
         'fr': 'fr/exemples-de-cv.html', 'es': 'es/ejemplos-de-curriculum.html', 'pt': 'pt/exemplos-de-curriculo.html',
         'it': 'it/esempi-di-curriculum.html', 'ar': 'ar/namadhij-sira-dhatiya.html', 'zh': 'zh/jianli-moban.html',
         'ja': 'ja/shokushu-betsu-rirekisho.html'}
# İngilizcesi Türkçesine bağlanan, Türkçesi geri bağlanmayan çiftler
CIFT = {'iletisim.html': 'en/contact.html', 'cv-rehberi.html': 'en/cv-guide.html',
        'uzaktan-mulakatlarda-basarili-olma-taktikleri.html': 'en/tactics-for-succeeding-in-remote-interviews.html',
        'mulakat-sonrasi-tesekkur-e-postasi-nasil-yazilir.html': 'en/how-to-write-a-thank-you-email-after-an-interview.html'}


def hreflang_kumesi(yol):
    """Sayfanın tam hreflang kümesi [(dil, adres)] ya da None (bu betik karışmaz)."""
    u = lambda d: SITE + ('' if d == 'index.html' else re.sub(r'index\.html$', '', d))
    if yol in LISTE.values():
        s = [(k, u(LISTE[k])) for k, _, _ in DILLER if (KOK / LISTE[k]).exists()]
        return s + [('x-default', SITE)]
    if re.fullmatch(r'[a-z]{2}/index\.html', yol) and yol[:2] in {k for k, _, _ in DILLER}:
        return [(k, SITE + d) for k, d, _ in DILLER if k != 'tr'] + [('x-default', SITE + 'en/')]
    for tr, en in CIFT.items():
        if yol in (tr, en):
            return [('tr', SITE + tr), ('en', SITE + en), ('x-default', SITE + tr)]
    return None


def sayfalar():
    return [p for p in KOK.rglob('*.html') if not (set(p.relative_to(KOK).parts) & ATLA)
            and not re.match(r'(google[0-9a-f]+|yandex_[0-9a-f]+)\.html$', p.name)]


def isle(p, t):
    rel = p.relative_to(KOK)
    dil = sayfa_dili(rel)
    yeni = re.sub(r'\n[ \t]*' + re.escape(BAS) + r'.*?' + re.escape(SON), '', t, flags=re.S)
    if '</header>' in yeni:
        yeni = yeni.replace('</header>', '</header>\n    ' + cubuk(dil), 1)
        if 'data-dil-bar' not in yeni:
            yeni = yeni.replace('</head>', '    ' + STIL + '\n</head>', 1)
    kume = hreflang_kumesi(rel.as_posix())
    if kume:
        yeni = re.sub(r'\n[ \t]*<link rel="alternate" hreflang="[^"]+" href="[^"]*">', '', yeni)
        yeni = re.sub(r'(<link rel="canonical"[^>]*>)', lambda m: m.group(1) + ''.join(
            f'\n    <link rel="alternate" hreflang="{k}" href="{a}">' for k, a in kume), yeni, count=1)
    return yeni


def main(kip):
    sorun, degisen, atlanan = [], 0, []
    for p in sayfalar():
        t = p.read_text(encoding='utf-8')
        if '</header>' not in t:
            atlanan.append(str(p.relative_to(KOK)))
        yeni = isle(p, t)
        if yeni != t:
            if kip == 'ekle':
                p.write_text(yeni, encoding='utf-8'); degisen += 1
            else:
                sorun.append(f'{p.relative_to(KOK)}: dil çubuğu/hreflang eksik ya da eski (python3 .github/dil.py ekle)')
    # karşılıklılık: A sayfası B'yi gösteriyorsa B de A'yı göstermeli
    H = {}
    for p in sayfalar():
        H[p.relative_to(KOK).as_posix()] = {(m[1] + 'index.html' if m[1].endswith('/') or not m[1] else m[1]) for m in re.findall(
            r'<link rel="alternate" hreflang="([^"]+)" href="' + re.escape(SITE) + r'([^"]*)"', p.read_text(encoding='utf-8')) if m[0] != 'x-default'}
    for y, hedefler in sorted(H.items()):
        for h in sorted(hedefler - {y}):
            if h not in H or y not in H[h]:
                sorun.append(f'{y}: hreflang tek yönlü ya da kırık → {h}')
    if kip == 'ekle':
        print(f'{degisen} sayfa güncellendi')
    print(f'başlıksız (çubuk eklenmedi): {", ".join(sorted(atlanan)) or "yok"}')
    for s in sorun:
        print('::error::' + s)
    print(f'{len(sayfalar())} sayfa, {len(sorun)} sorun')
    return 1 if sorun else 0


sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'kontrol'))
