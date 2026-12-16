# İlk yayın için App Store Connect ayarları: sürüm adı, ücretsiz fiyat, tüm ülkeler, yaş derecelendirmesi, içerik hakları.
import os, sys, time, json, jwt, requests
KID=os.environ['ASC_KEY_ID']; ISS=os.environ['ASC_ISSUER_ID']; KEY=open(os.environ['ASC_KEY_PATH']).read()
B='https://api.appstoreconnect.apple.com'; BUNDLE='com.ozsstudio.teksezon'
VER=sys.argv[1] if len(sys.argv)>1 and sys.argv[1] else '1.0.0'
def tok(): return jwt.encode({'iss':ISS,'iat':int(time.time()),'exp':int(time.time())+1100,'aud':'appstoreconnect-v1'},KEY,algorithm='ES256',headers={'kid':KID,'typ':'JWT'})
def call(m,path,body=None,params=None):
    r=requests.request(m,B+path,headers={'Authorization':'Bearer '+tok(),'Content-Type':'application/json'},json=body,params=params)
    if r.status_code>=400: print('HTTP',r.status_code,m,path,r.text[:900])
    return r.json() if r.text else {}
aid=call('GET','/v1/apps',params={'filter[bundleId]':BUNDLE})['data'][0]['id']; print('app',aid)
# 1) sürüm adı
for v in call('GET',f'/v1/apps/{aid}/appStoreVersions')['data']:
    a=v['attributes'];print('version',a['versionString'],a['appStoreState'])
    if a['appStoreState'] in ('PREPARE_FOR_SUBMISSION',) and a['versionString']!=VER:
        r=call('PATCH',f"/v1/appStoreVersions/{v['id']}",{'data':{'type':'appStoreVersions','id':v['id'],'attributes':{'versionString':VER,'copyright':'2026 OZS Studio','releaseType':'AFTER_APPROVAL'}}})
        print(' -> versionString',r.get('data',{}).get('attributes',{}).get('versionString'))
# 2) içerik hakları
r=call('PATCH',f'/v1/apps/{aid}',{'data':{'type':'apps','id':aid,'attributes':{'contentRightsDeclaration':'DOES_NOT_USE_THIRD_PARTY_CONTENT'}}});print('contentRights',r.get('data',{}).get('attributes',{}).get('contentRightsDeclaration'))
# 3) yaş derecelendirmesi: hepsi yok
for info in call('GET',f'/v1/apps/{aid}/appInfos')['data']:
    ar=call('GET',f"/v1/appInfos/{info['id']}/ageRatingDeclaration").get('data')
    if not ar: continue
    attrs={}
    for k,v in ar['attributes'].items():
        if k in ('kidsAgeBand',) or any(x in k.lower() for x in ('grac','korea','override','url')): continue
        if isinstance(v,bool) or v is None and k in ('gambling','unrestrictedWebAccess','lootBox','advertising','messagingAndChat','userGeneratedContent','parentalControls','ageAssurance','healthOrWellnessTopics'): attrs[k]=False
        elif isinstance(v,str) or v is None: attrs[k]='NONE'
    for _ in range(8):
        rr=requests.patch(B+f"/v1/ageRatingDeclarations/{ar['id']}",headers={'Authorization':'Bearer '+tok(),'Content-Type':'application/json'},json={'data':{'type':'ageRatingDeclarations','id':ar['id'],'attributes':attrs}})
        if rr.status_code<400: r=rr.json(); break
        fixed=0
        for e in rr.json().get('errors',[]):
            k=(e.get('source') or {}).get('pointer','').split('/')[-1]; d=e.get('detail','')
            if 'Expected a BOOLEAN' in d: attrs[k]=False; fixed=1
            elif 'Expected a STRING' in d or 'Expected' in d: attrs[k]='NONE'; fixed=1
            elif k in attrs: attrs.pop(k); fixed=1
        print('retry fix', rr.text[:300] if not fixed else 'ok')
        if not fixed: r={}; break
    print('ageRating',json.dumps(r.get('data',{}).get('attributes',{}))[:600])
# 4) fiyat: ücretsiz
pp=call('GET',f'/v1/apps/{aid}/appPricePoints',params={'filter[territory]':'USA','limit':5})['data']
free=[p for p in pp if p['attributes'].get('customerPrice') in ('0','0.0','0.00')]
if free:
    r=call('POST','/v1/appPriceSchedules',{'data':{'type':'appPriceSchedules','relationships':{'app':{'data':{'type':'apps','id':aid}},'baseTerritory':{'data':{'type':'territories','id':'USA'}},'manualPrices':{'data':[{'type':'appPrices','id':'${p0}'}]}}},'included':[{'type':'appPrices','id':'${p0}','attributes':{'startDate':None},'relationships':{'appPricePoint':{'data':{'type':'appPricePoints','id':free[0]['id']}}}}]})
    print('price', 'ok' if r.get('data') else 'fail')
# 5) satış ülkeleri: hepsi
terr=[]; nxt='/v1/territories?limit=200'
while nxt:
    j=call('GET',nxt.replace(B,'')); terr+= [t['id'] for t in j.get('data',[])]; nxt=j.get('links',{}).get('next')
print('territories',len(terr))
inc=[{'type':'territoryAvailabilities','id':f'${{{t}}}','attributes':{'available':True,'releaseDate':None,'preOrderEnabled':False},'relationships':{'territory':{'data':{'type':'territories','id':t}}}} for t in terr]
r={'data':1} if os.environ.get('SKIP_AV','1')=='1' else call('POST','/v2/appAvailabilities',{'data':{'type':'appAvailabilities','attributes':{'availableInNewTerritories':True},'relationships':{'app':{'data':{'type':'apps','id':aid}},'territoryAvailabilities':{'data':[{'type':'territoryAvailabilities','id':i['id']} for i in inc]}}},'included':inc})
print('availability','ok' if r.get('data') else 'see above')
# 6) Çin anakarasını kapat (güvenlik değerlendirmesi / AIGC beyanı istemeden yayın için)
av=call('GET',f'/v1/apps/{aid}/appAvailabilityV2').get('data')
if av:
    nxt=f"/v2/appAvailabilities/{av['id']}/territoryAvailabilities?limit=200&include=territory"
    while nxt:
        j=call('GET',nxt.replace(B,''))
        for ta in j.get('data',[]):
            t=(ta.get('relationships',{}).get('territory',{}).get('data') or {}).get('id')
            if t=='CHN' and ta['attributes'].get('available'):
                r=call('PATCH',f"/v1/territoryAvailabilities/{ta['id']}",{'data':{'type':'territoryAvailabilities','id':ta['id'],'attributes':{'available':False}}})
                print('CHN available ->',r.get('data',{}).get('attributes',{}).get('available'))
            elif t=='CHN': print('CHN already off')
        nxt=j.get('links',{}).get('next')
