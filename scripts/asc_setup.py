# App Store Connect: paket kimliğini (bundle ID) kaydeder ve uygulama kaydının açılıp açılmadığını kontrol eder.
import os, time, sys, jwt, requests
KID=os.environ['ASC_KEY_ID']; ISS=os.environ['ASC_ISSUER_ID']; KEY=open(os.environ['ASC_KEY_PATH']).read()
BUNDLE='com.ozsstudio.teksezon'; NAME='Tek Sezon'; API='https://api.appstoreconnect.apple.com/v1'
def tok(): return jwt.encode({'iss':ISS,'iat':int(time.time()),'exp':int(time.time())+1100,'aud':'appstoreconnect-v1'},KEY,algorithm='ES256',headers={'kid':KID,'typ':'JWT'})
def call(m,path,body=None,params=None):
    r=requests.request(m,API+path,headers={'Authorization':'Bearer '+tok(),'Content-Type':'application/json'},json=body,params=params)
    if r.status_code>=400: print('HTTP',r.status_code,m,path,r.text[:500])
    return r.json() if r.text else {}
b=call('GET','/bundleIds',params={'filter[identifier]':BUNDLE}).get('data',[])
b=[x for x in b if x['attributes']['identifier']==BUNDLE]
if b: print('Bundle ID kayıtlı:',BUNDLE)
else:
    r=call('POST','/bundleIds',{'data':{'type':'bundleIds','attributes':{'identifier':BUNDLE,'name':NAME,'platform':'IOS'}}})
    print('Bundle ID oluşturuldu:',BUNDLE if r.get('data') else 'HATA')
apps=call('GET','/apps',params={'filter[bundleId]':BUNDLE}).get('data',[])
if apps: print('App Store Connect uygulaması var:',apps[0]['attributes']['name'],apps[0]['id'])
else:
    print(f"::error::App Store Connect'te '{BUNDLE}' paket kimliğiyle bir uygulama yok. appstoreconnect.apple.com → Uygulamalar → + → Yeni Uygulama ile oluştur (APP_STORE.md 2. adım), sonra iş akışını tekrar çalıştır.")
    sys.exit(1)
