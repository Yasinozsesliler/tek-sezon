#!/usr/bin/env python3
"""Google Play mağaza sayfasını (başlık, açıklamalar, telefon görselleri, öne çıkan görsel) API ile yükler.
Önce scripts/play-store.py çalıştırılıp fastlane/play/ üretilmelidir. Sürüm/kanal değişmez.
Kullanım:  PLAY_JSON=play.json python3 scripts/play_listing.py
"""
import os, glob, requests
from google.oauth2 import service_account
from google.auth.transport.requests import Request
PKG='com.ozsstudio.teksezon'
API=f'https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}'
UP=f'https://androidpublisher.googleapis.com/upload/androidpublisher/v3/applications/{PKG}'
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));PLAY=os.path.join(ROOT,'fastlane','play')
cred=service_account.Credentials.from_service_account_file(os.environ['PLAY_JSON'],scopes=['https://www.googleapis.com/auth/androidpublisher'])
def H(ct='application/json'):
    if not cred.valid: cred.refresh(Request())
    return {'Authorization':'Bearer '+cred.token,'Content-Type':ct}
def chk(r):
    if r.status_code>=400: print('HTTP',r.status_code,r.text[:800]); r.raise_for_status()
    return r.json() if r.text else {}
eid=chk(requests.post(f'{API}/edits',headers=H(),json={}))['id'];print('edit',eid)
rd=lambda p:open(p,encoding='utf-8').read().strip()
for lang in sorted(os.listdir(PLAY)):
    b=os.path.join(PLAY,lang)
    body={'language':lang,'title':rd(f'{b}/title.txt'),'shortDescription':rd(f'{b}/short_description.txt'),'fullDescription':rd(f'{b}/full_description.txt')}
    chk(requests.put(f'{API}/edits/{eid}/listings/{lang}',headers=H(),json=body));print(lang,'metin ok')
    for typ,files in [('phoneScreenshots',sorted(glob.glob(f'{b}/images/phoneScreenshots/*.png'),key=lambda x:int(os.path.basename(x)[:-4]))),('featureGraphic',glob.glob(f'{b}/images/featureGraphic.png'))]:
        if not files: continue
        chk(requests.delete(f'{API}/edits/{eid}/listings/{lang}/{typ}',headers=H()))
        for f in files:
            chk(requests.post(f'{UP}/edits/{eid}/listings/{lang}/{typ}',headers=H('image/png'),params={'uploadType':'media'},data=open(f,'rb').read()))
        print(lang,typ,len(files))
print('commit',chk(requests.post(f'{API}/edits/{eid}:commit',headers=H())).get('id'))
