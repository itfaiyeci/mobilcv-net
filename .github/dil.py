# -*- coding: utf-8 -*-
"""mobilcv.net dil seçici ve dil ana sayfaları arasındaki hreflang bağlantıları – 02.12.2026.
  python3 .github/dil.py ekle     # her sayfanın </header> satırından sonra dil çubuğunu ekler/yeniler; dil ana sayfalarına hreflang ekler
  python3 .github/dil.py kontrol  # dil çubuğu eksik/eski ya da hreflang eksikse çıkış 1 (CI)
Neden: 02.12 denetimi – Türkçe ana sayfadan başka dile geçiş yoktu, diğer diller yalnız İngilizceye bağlanıyordu,
RU/DE/FR/ES/PT/IT/AR/ZH ana sayfalarında hreflang yoktu.
Japonca (ja/) ana sayfası yok: çubukta gösterilmez, ana sayfa açılınca DILLER listesine eklenir.
Sayfanın kendi "lang-switch" bağlantısı (karşılık gelen sayfaya giden) olduğu gibi kalır."""
import pathlib, re, sys

KOK = pathlib.Path(__file__).resolve().parent.parent
ATLA = {'.git', 'node_modules'}
# (kod, klasör, görünen ad) – sıra: Türkçe, İngilizce, sonra sayfa sayısına göre
DILLER = [
    ('tr', '', 'Türkçe'), ('en', 'en/', 'English'), ('ru', 'ru/', 'Русский'),
    ('de', 'de/', 'Deutsch'), ('fr', 'fr/', 'Français'), ('es', 'es/', 'Español'),
    ('pt', 'pt/', 'Português'), ('it', 'it/', 'Italiano'), ('ar', 'ar/', 'العربية'),
    ('zh', 'zh/', '中文'),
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
    return ilk if ilk in {k for k, _, _ in DILLER} | {'ja'} else 'tr'


def cubuk(dil):
    parca = []
    for kod, klasor, ad in DILLER:
        yon = ' dir="rtl"' if kod == 'ar' else ''
        akt = ' aria-current="true"' if kod == dil else ''
        parca.append(f'<a href="{SITE}{klasor}" hreflang="{kod}" lang="{kod}"{yon}{akt}>{ad}</a>')
    return (f'{BAS}<nav class="dil-bar" aria-label="Language / Dil"><span aria-hidden="true">🌐</span> '
            + ' '.join(parca) + f'</nav>{SON}')


def hreflang_satirlari():
    s = [f'<link rel="alternate" hreflang="{k}" href="{SITE}{d}">' for k, d, _ in DILLER]
    return s + [f'<link rel="alternate" hreflang="x-default" href="{SITE}">']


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
    # dil ana sayfaları: tam hreflang kümesi (tr ana sayfası İngilizce karşılığı olarak cv-examples'ı gösterir, ona dokunulmaz)
    if rel.name == 'index.html' and len(rel.parts) == 2 and dil in {k for k, _, _ in DILLER if k != 'tr'}:
        eksik = [s for s in hreflang_satirlari()
                 if f'<link rel="alternate" hreflang="{re.search(r"hreflang=.([^\"]+)", s).group(1)}"' not in yeni]
        if eksik:
            yeni = re.sub(r'(<link rel="canonical"[^>]*>)', lambda m: m.group(1) + ''.join('\n    ' + s for s in eksik), yeni, count=1)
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
    if kip == 'ekle':
        print(f'{degisen} sayfa güncellendi')
    print(f'başlıksız (çubuk eklenmedi): {", ".join(sorted(atlanan)) or "yok"}')
    for s in sorun:
        print('::error::' + s)
    print(f'{len(sayfalar())} sayfa, {len(sorun)} sorun')
    return 1 if sorun else 0


sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'kontrol'))
