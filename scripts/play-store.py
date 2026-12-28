#!/usr/bin/env python3
"""Google Play mağaza dosyalarını App Store metinleri ve görsellerinden üretir.

Çıktı: fastlane/play/<dil>/ (fastlane supply biçimi)
  title.txt, short_description.txt, full_description.txt, changelogs/<sürüm kodu>.txt
  images/icon.png, images/featureGraphic.png, images/phoneScreenshots/

Kullanım:  python3 scripts/play-feature.py && python3 scripts/play-store.py
"""
import os, shutil
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IOS = os.path.join(ROOT, 'fastlane', 'metadata')
OUT = os.path.join(ROOT, 'fastlane', 'play')
SHOTS = os.path.join(ROOT, 'store', 'screenshots')
PLAY_SHOTS = os.path.join(ROOT, 'store', 'play', 'shots')  # Play'e özel ek ekran görüntüleri (varsa önce bunlar)
FEAT = os.path.join(ROOT, 'store', 'play')

# Play dili -> (App Store metin klasörü, ekran görüntüsü klasörü, kısa açıklama dili)
LOCALES = {
    'tr-TR': ('tr', 'tr', 'tr'),
    'en-US': ('en-US', 'en-US', 'en'),
    'en-GB': ('en-US', 'en-US', 'en'),
}
SHORT = {  # en fazla 80 karakter
    'tr': "Futbol oyunu 3D: futbolcunu yarat, gol kralı ol, Avrupa'ya transfer ol!",
    'en': "3D soccer career game: create your player, score goals and become a legend!",
}
# Yayına alınmış ek diller (scripts/aso_apply.py ile): store/aso/<dil>/
ASO = os.path.join(ROOT, 'store', 'aso')
PLAY_LOC = {'es': ['es-ES', 'es-419', 'es-US'], 'pt': ['pt-BR'], 'de': ['de-DE'], 'fr': ['fr-FR'], 'it': ['it-IT'], 'id': ['id']}
_pl = os.path.join(ASO, 'play_langs.txt')
for _k in (open(_pl).read().split() if os.path.exists(_pl) else []):
    _ios = open(os.path.join(ASO, _k, 'ios_locales.txt')).read().split()[0]
    SHORT[_k] = open(os.path.join(ASO, _k, 'short_description.txt'), encoding='utf-8').read().strip()
    for _p in PLAY_LOC[_k]:
        LOCALES[_p] = (_ios, 'en-US', _k)
MAX_PHONE = 8


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text.strip() + '\n')


def png_rgb(src, dst, crop=None, size=None):
    im = Image.open(src).convert('RGB')
    if crop:
        im = im.crop(crop)
    if size:
        im = im.resize(size, Image.LANCZOS)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    im.save(dst, optimize=True)


def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    icon = os.path.join(ROOT, 'resources', 'icon-only.png')
    for play, (ios, shot, sl) in LOCALES.items():
        base = os.path.join(OUT, play)
        title = open(os.path.join(IOS, ios, 'name.txt'), encoding='utf-8').read().strip()
        assert len(title) <= 30, (play, title)
        short = SHORT[sl]
        assert len(short) <= 80, (play, len(short))
        desc = open(os.path.join(IOS, ios, 'description.txt'), encoding='utf-8').read()
        assert len(desc) <= 4000
        write(os.path.join(base, 'title.txt'), title)
        write(os.path.join(base, 'short_description.txt'), short)
        write(os.path.join(base, 'full_description.txt'), desc)
        vc = os.environ.get('VERSION_CODE')
        if vc:  # Play sürüm notu en fazla 500 karakter
            rn = open(os.path.join(IOS, ios, 'release_notes.txt'), encoding='utf-8').read().strip()
            if len(rn) > 500:
                rn = rn[:rn.rfind('\n', 0, 497)].strip()
            write(os.path.join(base, 'changelogs', f'{vc}.txt'), rn)
        img = os.path.join(base, 'images')
        png_rgb(icon, os.path.join(img, 'icon.png'), size=(512, 512))
        feat = os.path.join(FEAT, f'feature_{sl}.png')
        if not os.path.exists(feat):
            feat = os.path.join(FEAT, 'feature_en.png')
        if os.path.exists(feat):
            png_rgb(feat, os.path.join(img, 'featureGraphic.png'), size=(1024, 500))
        # Telefon: Play en/boy oranı en fazla 2:1; 1290x2796 üstten 1290x2580'e kırpılır
        srcs = []
        for d in (os.path.join(PLAY_SHOTS, shot), os.path.join(SHOTS, shot)):
            if os.path.isdir(d):
                srcs += [os.path.join(d, f) for f in sorted(os.listdir(d), key=lambda x: (len(x), x)) if f.endswith('.png')]
        n = 0
        for src in srcs[:MAX_PHONE]:
            n += 1
            w, h = Image.open(src).size
            png_rgb(src, os.path.join(img, 'phoneScreenshots', f'{n}.png'), crop=(0, 0, w, min(h, w * 2)))
        print(f'{play}: "{title}" | kısa {len(short)} | açıklama {len(desc)} | telefon {n} | öne çıkan {os.path.exists(feat)}')


if __name__ == '__main__':
    main()
