# Uygulama içi satın almaları (tüketilmeyen) App Store Connect'te oluşturur/günceller:
# ad, açıklamalar (tr, en-US), fiyat (taban: ABD), tüm ülkeler (Çin hariç), inceleme ekran görüntüsü ve notu.
import os, sys, time, json, hashlib, jwt, requests
KID=os.environ['ASC_KEY_ID']; ISS=os.environ['ASC_ISSUER_ID']; KEY=open(os.environ['ASC_KEY_PATH']).read()
B='https://api.appstoreconnect.apple.com'; BUNDLE='com.ozsstudio.teksezon'
def tok(): return jwt.encode({'iss':ISS,'iat':int(time.time()),'exp':int(time.time())+1100,'aud':'appstoreconnect-v1'},KEY,algorithm='ES256',headers={'kid':KID,'typ':'JWT'})
def call(m,path,body=None,params=None,ok404=False):
    r=requests.request(m,B+path,headers={'Authorization':'Bearer '+tok(),'Content-Type':'application/json'},json=body,params=params)
    if r.status_code>=400 and not (ok404 and r.status_code==404): print('HTTP',r.status_code,m,path,r.text[:1200])
    return r.json() if r.text else {}
def allpages(path,params=None):
    out=[];p=dict(params or {});url=path
    while url:
        r=requests.get(url if url.startswith('http') else B+url,headers={'Authorization':'Bearer '+tok()},params=p if not url.startswith('http') else None).json()
        out+=r.get('data',[]);url=(r.get('links') or {}).get('next');p=None
    return out

aid=call('GET','/v1/apps',params={'filter[bundleId]':BUNDLE})['data'][0]['id']; print('app',aid)
SHOT='store/iap/pass.png'
NOTE=("Open the main menu > SEZON 1 PASS (or the Pass banner on the career home screen). "
      "The purchase buttons are in the 'PASS'I AÇ' card. Rewards unlock immediately on the Pass reward track. "
      "Restore Purchases: Menu > Settings > SATIN ALIMLARI GERİ YÜKLE.")
PRODUCTS=[
 {'pid':'tek_sezon_premium','name':'Tek Sezon Premium','usd':'1.99','shot':'store/iap/premium.png',
  'note':"Main menu > PREMIUM (also shown after some matches). Premium removes interstitial ads, grants rewards without watching ads, adds +500 EP and unlocks the Futbolpedia page. Restore: Menu > Settings > SATIN ALIMLARI GERİ YÜKLE.",
  'loc':{'tr':('Tek Sezon Premium','Reklamsız oyun, +500 EP ve Futbolpedia sayfan.'),
         'en-US':('Tek Sezon Premium','Ad-free play, +500 EP and your Futbolpedia page.')}},
 {'pid':'tek_sezon_pass_s1','name':'Sezon 1 Pass','usd':'2.99',
  'loc':{'tr':('Sezon 1 Pass','50 seviyelik ödül yolunun Pass ödüllerini açar.'),
         'en-US':('Season 1 Pass','Unlocks the Pass rewards on the 50-tier reward track.')}},
 {'pid':'tek_sezon_bundle_s1','name':'Baslangic Paketi','usd':'3.99','shot':'store/iap/bundle.png',
  'note':"Starter bundle: unlocks Tek Sezon Premium and Sezon 1 Pass together. It appears in the main menu (BAŞLANGIÇ PAKETİ) and at the top of the PREMIUM screen for 24 hours after the player's first career ends. Restore: Menu > Settings > SATIN ALIMLARI GERİ YÜKLE.",
  'loc':{'tr':('Başlangıç Paketi','Premium ve Sezon 1 Pass birlikte, tek pakette.'),
         'en-US':('Starter Bundle','Premium and Season 1 Pass together in one bundle.')}},
 {'pid':'tek_sezon_pass_s1_plus','name':'Sezon 1 Pass Plus','usd':'5.99',
  'loc':{'tr':('Sezon 1 Pass+','Sezon 1 Pass ödülleri ve anında 10 seviye atlama.'),
         'en-US':('Season 1 Pass+','Season 1 Pass rewards plus an instant 10-tier boost.')}},
 {'pid':'tek_sezon_tix_5','name':'Tekrar Bileti 5','usd':'0.99','type':'CONSUMABLE','shot':'store/iap/tickets.png',
  'note':"Consumable. Main menu > the BİLET button (bottom row), or tap TEKRAR · BİLET after a missed chance in a match, or retry the daily challenge (GÜNLÜK MEYDAN OKUMA). Each pack adds Retry Tickets to the balance shown on the BİLET button; one ticket is spent per retry.",
  'loc':{'tr':('5 Tekrar Bileti','Kaçan pozisyonu tekrar oyna: 5 bilet.'),'en-US':('5 Retry Tickets','Replay a missed chance: 5 tickets.')}},
 {'pid':'tek_sezon_tix_15','name':'Tekrar Bileti 15','usd':'2.49','type':'CONSUMABLE','shot':'store/iap/tickets.png',
  'note':"Consumable. Same as the 5-ticket pack, adds 15 Retry Tickets.",
  'loc':{'tr':('15 Tekrar Bileti','Kaçan pozisyonu tekrar oyna: 15 bilet.'),'en-US':('15 Retry Tickets','Replay a missed chance: 15 tickets.')}},
 {'pid':'tek_sezon_tix_40','name':'Tekrar Bileti 40','usd':'4.99','type':'CONSUMABLE','shot':'store/iap/tickets.png',
  'note':"Consumable. Same as the 5-ticket pack, adds 40 Retry Tickets.",
  'loc':{'tr':('40 Tekrar Bileti','Kaçan pozisyonu tekrar oyna: 40 bilet.'),'en-US':('40 Retry Tickets','Replay a missed chance: 40 tickets.')}},
 {'pid':'tek_sezon_welcome','name':'Hos Geldin Paketi','usd':'0.99','shot':'store/iap/welcome.png',
  'note':"Welcome pack for new players: 500 Legend Points (EP), 5 Retry Tickets and an exclusive pair of boots. It is offered once for 24 hours after the player's second match (pop-up and main menu button 'Hoş geldin paketi'). Also visible in Main menu > EFSANE MAĞAZASI > GÖRÜNÜM > boots list. Restore: Menu > Settings > SATIN ALIMLARI GERİ YÜKLE.",
  'loc':{'tr':('Hoş Geldin Paketi','500 EP, 5 Tekrar Bileti ve özel krampon.'),'en-US':('Welcome Pack','500 EP, 5 Retry Tickets and exclusive boots.')}},
 {'pid':'tek_sezon_cele_pack','name':'Sevinc Paketi','usd':'0.99','shot':'store/iap/cosmetics.png',
  'note':"Cosmetic: unlocks 5 new goal celebrations (samba, backflip, salute, hip-hop, knee). Main menu > EFSANE MAĞAZASI > GÖRÜNÜM tab > 'SEVİNÇ PAKETİ' card. Restore: Menu > Settings.",
  'loc':{'tr':('Sevinç Paketi','5 yeni gol sevinci: samba, salto, selam, hip-hop, tek diz.'),'en-US':('Celebration Pack','5 new goal celebrations: samba, backflip, salute, hip-hop, knee.')}},
 {'pid':'tek_sezon_boots_pack','name':'Krampon Koleksiyonu','usd':'1.99','shot':'store/iap/cosmetics.png',
  'note':"Cosmetic: unlocks 5 new boot colours. Main menu > EFSANE MAĞAZASI > GÖRÜNÜM tab > 'KRAMPON KOLEKSİYONU' card. Restore: Menu > Settings.",
  'loc':{'tr':('Krampon Koleksiyonu','5 yeni krampon rengi.'),'en-US':('Boot Collection','5 new boot colours.')}},
 {'pid':'tek_sezon_gloves_pack','name':'Kaleci Eldiven Seti','usd':'0.99','shot':'store/iap/cosmetics.png',
  'note':"Cosmetic: unlocks 5 goalkeeper glove designs used in goalkeeper career. Main menu > EFSANE MAĞAZASI > GÖRÜNÜM tab > 'KALECİ ELDİVEN SETİ' card. Restore: Menu > Settings.",
  'loc':{'tr':('Kaleci Eldiven Seti','Kaleci kariyeri için 5 eldiven.'),'en-US':('Goalkeeper Glove Set','5 gloves for goalkeeper career.')}},
 {'pid':'tek_sezon_efsane','name':'Efsane Paketi','usd':'9.99','shot':'store/iap/efsane.png',
  'note':"Everything bundle: Tek Sezon Premium + Season 1 Pass+ + Celebration Pack + Boot Collection + Goalkeeper Glove Set + 300 EP. Main menu > PREMIUM > 'Efsane Paketi' card, or EFSANE MAĞAZASI > GÖRÜNÜM. Restore: Menu > Settings.",
  'loc':{'tr':('Efsane Paketi','Premium, Pass+, tüm kozmetik paketleri ve 300 EP.'),'en-US':('Legend Pack','Premium, Pass+, all cosmetic packs and 300 EP.')}},
]
existing={x['attributes']['productId']:x for x in allpages(f'/v1/apps/{aid}/inAppPurchasesV2',{'limit':200})}
print('existing',{k:v['attributes'].get('state') for k,v in existing.items()})
terr=[t['id'] for t in allpages('/v1/territories',{'limit':200}) if t['id']!='CHN']
ONLY=[x for x in os.environ.get('ONLY','').split(',') if x.startswith('tek_')]
for P in PRODUCTS:
    if ONLY and P['pid'] not in ONLY: continue
    pid=P['pid'];SHOT=P.get('shot','store/iap/pass.png');PNOTE=P.get('note',NOTE)
    if pid in existing: iid=existing[pid]['id']
    else:
        r=call('POST','/v2/inAppPurchases',{'data':{'type':'inAppPurchases','attributes':{'name':P['name'],'productId':pid,'inAppPurchaseType':P.get('type','NON_CONSUMABLE'),'reviewNote':PNOTE,'familySharable':False},'relationships':{'app':{'data':{'type':'apps','id':aid}}}}})
        iid=r['data']['id']
    call('PATCH',f'/v2/inAppPurchases/{iid}',{'data':{'type':'inAppPurchases','id':iid,'attributes':{'reviewNote':PNOTE}}})
    print('iap',pid,iid)
    # yerelleştirmeler
    locs={l['attributes']['locale']:l for l in call('GET',f'/v2/inAppPurchases/{iid}/inAppPurchaseLocalizations').get('data',[])}
    for lc,(n,d) in P['loc'].items():
        if lc in locs: call('PATCH',f"/v1/inAppPurchaseLocalizations/{locs[lc]['id']}",{'data':{'type':'inAppPurchaseLocalizations','id':locs[lc]['id'],'attributes':{'name':n,'description':d}}})
        else: call('POST','/v1/inAppPurchaseLocalizations',{'data':{'type':'inAppPurchaseLocalizations','attributes':{'locale':lc,'name':n,'description':d},'relationships':{'inAppPurchaseV2':{'data':{'type':'inAppPurchases','id':iid}}}}})
    # fiyat
    pps=allpages(f'/v2/inAppPurchases/{iid}/pricePoints',{'filter[territory]':'USA','limit':200})
    pp=[x for x in pps if x['attributes'].get('customerPrice')==P['usd']]
    if pp:
        r=call('POST','/v1/inAppPurchasePriceSchedules',{'data':{'type':'inAppPurchasePriceSchedules','relationships':{'inAppPurchase':{'data':{'type':'inAppPurchases','id':iid}},'baseTerritory':{'data':{'type':'territories','id':'USA'}},'manualPrices':{'data':[{'type':'inAppPurchasePrices','id':'${p0}'}]}}},
            'included':[{'type':'inAppPurchasePrices','id':'${p0}','attributes':{'startDate':None},'relationships':{'inAppPurchasePricePoint':{'data':{'type':'inAppPurchasePricePoints','id':pp[0]['id']}}}}]})
        print(' price', P['usd'], 'ok' if r.get('data') else 'FAIL')
    else: print(' price point not found',P['usd'],len(pps))
    # ülkeler
    r=call('POST','/v1/inAppPurchaseAvailabilities',{'data':{'type':'inAppPurchaseAvailabilities','attributes':{'availableInNewTerritories':True},'relationships':{'inAppPurchase':{'data':{'type':'inAppPurchases','id':iid}},'availableTerritories':{'data':[{'type':'territories','id':t} for t in terr]}}}})
    print(' availability', 'ok' if r.get('data') else 'see above')
    # inceleme ekran görüntüsü
    cur=call('GET',f'/v2/inAppPurchases/{iid}/appStoreReviewScreenshot',ok404=True).get('data')
    if cur and cur['attributes'].get('assetDeliveryState',{}).get('state') in ('COMPLETE','UPLOAD_COMPLETE'):
        print(' screenshot exists')
    else:
        if cur: call('DELETE',f"/v1/inAppPurchaseAppStoreReviewScreenshots/{cur['id']}")
        data=open(SHOT,'rb').read()
        r=call('POST','/v1/inAppPurchaseAppStoreReviewScreenshots',{'data':{'type':'inAppPurchaseAppStoreReviewScreenshots','attributes':{'fileName':os.path.basename(SHOT),'fileSize':len(data)},'relationships':{'inAppPurchaseV2':{'data':{'type':'inAppPurchases','id':iid}}}}})
        sid=r['data']['id']
        for op in r['data']['attributes']['uploadOperations']:
            h={x['name']:x['value'] for x in op['requestHeaders']}
            requests.request(op['method'],op['url'],headers=h,data=data[op['offset']:op['offset']+op['length']]).raise_for_status()
        call('PATCH',f'/v1/inAppPurchaseAppStoreReviewScreenshots/{sid}',{'data':{'type':'inAppPurchaseAppStoreReviewScreenshots','id':sid,'attributes':{'uploaded':True,'sourceFileChecksum':hashlib.md5(data).hexdigest()}}})
        print(' screenshot uploaded')
time.sleep(5)
for x in allpages(f'/v1/apps/{aid}/inAppPurchasesV2',{'limit':200}):
    print('STATE',x['attributes']['productId'],x['attributes'].get('state'))
