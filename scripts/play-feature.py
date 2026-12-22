#!/usr/bin/env python3
"""Google Play "Öne çıkan grafik" (1024x500): store/play/feature_<dil>.png
Arka plan: store/play/feature_bg.jpg (oyunun 3D motorundan alınmış kare).
Kullanım: python3 scripts/play-feature.py  (playwright gerekir)"""
import os
from playwright.sync_api import sync_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));OUT=os.path.join(ROOT,'store','play')
import base64
BG='data:image/jpeg;base64,'+base64.b64encode(open(os.path.join(OUT,'feature_bg.jpg'),'rb').read()).decode()
T={'tr':('FUTBOLCU KARİYERİ','Amatörden','Avrupa\'ya','Golünü at, Klip\'te viral ol, Altın Top\'u kaldır.','YENİ · KARİYER MODU'),
   'en':('FOOTBALL CAREER','Amateur','to Europe','Score, go viral on Klip, lift the Golden Ball.','NEW · CAREER MODE')}
with sync_playwright() as p:
    b=p.chromium.launch();pg=b.new_page(viewport={'width':1024,'height':500})
    for l,(sub,a,c,line,badge) in T.items():
        pg.set_content(f'''<!doctype html><html><head><meta charset="utf-8"><style>
*{{margin:0;box-sizing:border-box}}body{{width:1024px;height:500px;overflow:hidden;position:relative;font-family:"DejaVu Sans Condensed","Arial Narrow",sans-serif;color:#fff;background:#06110b}}
.bg{{position:absolute;inset:0;background:url('{BG}') 170px 50%/auto 100% no-repeat}}
.bg::after{{content:"";position:absolute;inset:0;background:linear-gradient(90deg,#06110b 0%,rgba(6,17,11,.94) 34%,rgba(6,17,11,.45) 58%,rgba(6,17,11,0) 78%),linear-gradient(0deg,rgba(6,17,11,.55),transparent 35%)}}
.t{{position:absolute;left:56px;top:0;bottom:0;display:flex;flex-direction:column;justify-content:center;gap:12px;width:520px}}
.logo{{font-weight:900;font-style:italic;font-size:74px;line-height:.9;letter-spacing:-1px;text-shadow:0 4px 18px rgba(0,0,0,.5)}}
.logo b{{color:#ffd23f}}
.sub{{font-weight:800;font-size:20px;letter-spacing:6px;color:#9fe0b6}}
h2{{font-weight:900;font-size:40px;line-height:1;text-transform:uppercase}}h2 em{{font-style:normal;color:#ffd23f}}
p{{font-size:21px;color:#d7e4dc;font-weight:600}}
.bd{{align-self:flex-start;font-weight:900;font-size:16px;letter-spacing:2px;background:#ffd23f;color:#111;padding:6px 12px;border-radius:8px}}
</style></head><body><div class="bg"></div><div class="t"><span class="bd">{badge}</span><div class="logo">TEK <b>SEZON</b></div><span class="sub">{sub}</span><h2>{a} <em>{c}</em></h2><p>{line}</p></div></body></html>''')
        pg.wait_for_timeout(300);out=os.path.join(OUT,f'feature_{l}.png');pg.screenshot(path=out);print(out)
    b.close()
