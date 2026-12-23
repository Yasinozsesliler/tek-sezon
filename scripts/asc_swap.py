# Bekleyen sürüm incelemesini iptal eder, sürümü yeni numaraya çevirir, yeni build + satın almalarla incelemeye gönderir.
import os, sys, time, jwt, requests
KID=os.environ['ASC_KEY_ID']; ISS=os.environ['ASC_ISSUER_ID']; KEY=open(os.environ['ASC_KEY_PATH']).read()
B='https://api.appstoreconnect.apple.com'; BUNDLE='com.ozsstudio.teksezon'
NEWV=sys.argv[1]; BUILD=sys.argv[2]; ONLYCANCEL=BUILD=='cancel'
def tok(): return jwt.encode({'iss':ISS,'iat':int(time.time()),'exp':int(time.time())+1100,'aud':'appstoreconnect-v1'},KEY,algorithm='ES256',headers={'kid':KID,'typ':'JWT'})
def call(m,path,body=None,params=None):
    r=requests.request(m,B+'/v1'+path if not path.startswith('/v2') else B+path,headers={'Authorization':'Bearer '+tok(),'Content-Type':'application/json'},json=body,params=params)
    if r.status_code>=400: print('HTTP',r.status_code,m,path,r.text[:1200])
    return r.json() if r.text else {}
aid=call('GET','/apps',params={'filter[bundleId]':BUNDLE})['data'][0]['id']
if BUILD.startswith('b'):
    vers=call('GET',f'/apps/{aid}/appStoreVersions',params={'limit':20})['data'];v=[x for x in vers if x['attributes']['versionString']==NEWV][0]
    b=call('GET','/builds',params={'filter[app]':aid,'filter[version]':BUILD[1:],'filter[preReleaseVersion.version]':NEWV})['data']
    call('PATCH',f"/appStoreVersions/{v['id']}/relationships/build",{'data':{'type':'builds','id':b[0]['id']}})
    print('build set',BUILD[1:],call('GET',f"/appStoreVersions/{v['id']}/build").get('data',{}).get('attributes',{}).get('version'));sys.exit(0)
if BUILD=='diag':
    import json
    for x in call('GET',f'/apps/{aid}/inAppPurchasesV2',params={'limit':50})['data']:
        if x['attributes'].get('state')!='READY_TO_SUBMIT':continue
        print('IAP',x['attributes']['productId'],x['id'])
        vs=call('GET',f"/v2/inAppPurchases/{x['id']}/versions").get('data',[])
        for v in vs:
            print('  ver',v['id'],json.dumps(v['attributes']))
            print('   locs',[(l['attributes'].get('locale'),l['attributes'].get('name')) for l in call('GET',f"/v1/inAppPurchaseVersions/{v['id']}/localizations").get('data',[])])
    sys.exit(0)
vers=call('GET',f'/apps/{aid}/appStoreVersions',params={'limit':20})['data']
edit=[v for v in vers if v['attributes']['appStoreState'] not in ('READY_FOR_SALE','REPLACED_WITH_NEW_VERSION','REMOVED_FROM_SALE')]
print('versions',[(v['attributes']['versionString'],v['attributes']['appStoreState']) for v in vers])
v=edit[0];vid=v['id']
# 1) bekleyen incelemeyi iptal et
for st in ('WAITING_FOR_REVIEW','IN_REVIEW','UNRESOLVED_ISSUES'):
    for s in call('GET','/reviewSubmissions',params={'filter[app]':aid,'filter[state]':st}).get('data',[]):
        print('cancel submission',s['id'],st);call('PATCH',f"/reviewSubmissions/{s['id']}",{'data':{'type':'reviewSubmissions','id':s['id'],'attributes':{'canceled':True}}})
for i in range(40):
    stt=call('GET',f'/appStoreVersions/{vid}')['data']['attributes']['appStoreState']
    if stt not in ('WAITING_FOR_REVIEW','IN_REVIEW'):break
    time.sleep(15)
print('version state',stt)
if ONLYCANCEL: sys.exit(0)
# 2) sürüm numarası
call('PATCH',f'/appStoreVersions/{vid}',{'data':{'type':'appStoreVersions','id':vid,'attributes':{'versionString':NEWV}}})
# 3) sürüm notları
for l in call('GET',f'/appStoreVersions/{vid}/appStoreVersionLocalizations')['data']:
    lc=l['attributes']['locale'];p=f'fastlane/metadata/{lc}/release_notes.txt'
    if os.path.exists(p):call('PATCH',f"/appStoreVersionLocalizations/{l['id']}",{'data':{'type':'appStoreVersionLocalizations','id':l['id'],'attributes':{'whatsNew':open(p).read().strip()}}});print('notes',lc)
# 4) build
b=call('GET','/builds',params={'filter[app]':aid,'filter[version]':BUILD,'filter[preReleaseVersion.version]':NEWV})['data']
bid=b[0]['id'];call('PATCH',f'/appStoreVersions/{vid}/relationships/build',{'data':{'type':'builds','id':bid}});print('build',BUILD,bid)
# 6) sürümü incelemeye gönder
subs=call('GET','/reviewSubmissions',params={'filter[app]':aid,'filter[state]':'READY_FOR_REVIEW'}).get('data',[])
sid=subs[0]['id'] if subs else call('POST','/reviewSubmissions',{'data':{'type':'reviewSubmissions','attributes':{'platform':'IOS'},'relationships':{'app':{'data':{'type':'apps','id':aid}}}}})['data']['id']
items=call('GET',f'/reviewSubmissions/{sid}/items').get('data',[])
print('items before',len(items))
if not any((i.get('relationships',{}).get('appStoreVersion',{}).get('data') or {}).get('id')==vid for i in items):
    call('POST','/reviewSubmissionItems',{'data':{'type':'reviewSubmissionItems','relationships':{'reviewSubmission':{'data':{'type':'reviewSubmissions','id':sid}},'appStoreVersion':{'data':{'type':'appStoreVersions','id':vid}}}}})
# 5) satın almalar: yeni IAP sürümü (yerelleştirmeleri kopyala) ve aynı incelemeye ekle
import json
for x in call('GET',f'/apps/{aid}/inAppPurchasesV2',params={'limit':50})['data']:
    if x['attributes'].get('state')!='READY_TO_SUBMIT':continue
    pid=x['attributes']['productId'];vs=call('GET',f"/v2/inAppPurchases/{x['id']}/versions").get('data',[])
    draft=[v for v in vs if v['attributes'].get('state') in ('PREPARE_FOR_SUBMISSION','READY_FOR_REVIEW')]
    if draft: ivid=draft[0]['id']
    else:
        old=sorted(vs,key=lambda v:v['attributes'].get('version') or 0)[-1] if vs else None
        r=call('POST','/v1/inAppPurchaseVersions',{'data':{'type':'inAppPurchaseVersions','relationships':{'inAppPurchase':{'data':{'type':'inAppPurchases','id':x['id']}}}}})
        ivid=r.get('data',{}).get('id');print('iap version',pid,ivid)
        if not ivid: continue
        have={l['attributes']['locale'] for l in call('GET',f'/v1/inAppPurchaseVersions/{ivid}/localizations').get('data',[])}
        if old:
            for l in call('GET',f"/v1/inAppPurchaseVersions/{old['id']}/localizations").get('data',[]):
                a=l['attributes']
                if a['locale'] in have: continue
                r=call('POST','/v2/inAppPurchaseLocalizations',{'data':{'type':'inAppPurchaseLocalizations','attributes':{'locale':a['locale'],'name':a.get('name'),'description':a.get('description')},'relationships':{'version':{'data':{'type':'inAppPurchaseVersions','id':ivid}}}}})
                print(' loc',a['locale'],'ok' if r.get('data') else 'err')
    r=call('POST','/reviewSubmissionItems',{'data':{'type':'reviewSubmissionItems','relationships':{'reviewSubmission':{'data':{'type':'reviewSubmissions','id':sid}},'inAppPurchaseVersion':{'data':{'type':'inAppPurchaseVersions','id':ivid}}}}})
    print('iap item',pid,'ok' if r.get('data') else 'err')
print('items now',len(call('GET',f'/reviewSubmissions/{sid}/items').get('data',[])))
r=call('PATCH',f'/reviewSubmissions/{sid}',{'data':{'type':'reviewSubmissions','id':sid,'attributes':{'submitted':True}}})
print('submitted',r.get('data',{}).get('attributes',{}).get('state'))
time.sleep(10)
print('final',call('GET',f'/appStoreVersions/{vid}')['data']['attributes'])
for x in call('GET',f'/apps/{aid}/inAppPurchasesV2',params={'limit':50})['data']:print('IAP',x['attributes']['productId'],x['attributes'].get('state'))
