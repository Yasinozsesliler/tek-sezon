# App Store Connect API yardımcıları: python3 scripts/asc.py status | release_pending
import os, sys, time, json, jwt, requests
KID=os.environ['ASC_KEY_ID']; ISS=os.environ['ASC_ISSUER_ID']; KEY=open(os.environ['ASC_KEY_PATH']).read()
API='https://api.appstoreconnect.apple.com/v1'
def tok(): return jwt.encode({'iss':ISS,'iat':int(time.time()),'exp':int(time.time())+1100,'aud':'appstoreconnect-v1'},KEY,algorithm='ES256',headers={'kid':KID,'typ':'JWT'})
def call(m,path,body=None,params=None):
    r=requests.request(m,API+path,headers={'Authorization':'Bearer '+tok(),'Content-Type':'application/json'},json=body,params=params)
    if r.status_code>=400: print('HTTP',r.status_code,m,path,r.text[:6000])
    return r.json() if r.text else {}
app=call('GET','/apps',params={'filter[bundleId]':'com.ozsstudio.teksezon'})['data'][0]; aid=app['id']
print('apple_id',aid,'https://apps.apple.com/tr/app/id'+aid)
vers=call('GET',f'/apps/{aid}/appStoreVersions',params={'limit':10})['data']
for v in vers: print('version',v['attributes']['versionString'],v['attributes']['appStoreState'],v['attributes'].get('releaseType'))
b=call('GET','/builds',params={'filter[app]':aid,'sort':'-uploadedDate','limit':4,'include':'preReleaseVersion'})
vm={x['id']:x['attributes']['version'] for x in b.get('included',[])}
for x in b.get('data',[]): print('build',vm.get(x['relationships']['preReleaseVersion']['data']['id']),x['attributes']['version'],x['attributes']['processingState'])
cmd=sys.argv[1] if len(sys.argv)>1 else 'status'
if cmd=='release_pending':
    p=[v for v in vers if v['attributes']['appStoreState']=='PENDING_DEVELOPER_RELEASE']
    if not p: print('No version pending developer release'); sys.exit(0)
    r=call('POST','/appStoreVersionReleaseRequests',{'data':{'type':'appStoreVersionReleaseRequests','relationships':{'appStoreVersion':{'data':{'type':'appStoreVersions','id':p[0]['id']}}}}})
    print('release request', json.dumps(r)[:300])
    time.sleep(5)
    for v in call('GET',f'/apps/{aid}/appStoreVersions',params={'limit':10})['data']: print('now',v['attributes']['versionString'],v['attributes']['appStoreState'])
if cmd=='auto_release':
    ver=sys.argv[2]
    v=[x for x in vers if x['attributes']['versionString']==ver][0]
    r=call('PATCH',f"/appStoreVersions/{v['id']}",{'data':{'type':'appStoreVersions','id':v['id'],'attributes':{'releaseType':'AFTER_APPROVAL'}}})
    print('releaseType now',r.get('data',{}).get('attributes',{}).get('releaseType'),r.get('data',{}).get('attributes',{}).get('appStoreState'))
if cmd=='submit':
    ver=sys.argv[2] if len(sys.argv)>2 else None
    vv=[x for x in vers if x['attributes']['versionString']==ver]
    if not vv:
        ed=[x for x in vers if x['attributes']['appStoreState'] in ('PREPARE_FOR_SUBMISSION','DEVELOPER_REJECTED','REJECTED','METADATA_REJECTED')]
        if ed:
            r=call('PATCH',f"/appStoreVersions/{ed[0]['id']}",{'data':{'type':'appStoreVersions','id':ed[0]['id'],'attributes':{'versionString':ver}}}); print('renamed',ed[0]['attributes']['versionString'],'->',ver)
            vv=[r['data']]
        else:
            r=call('POST','/appStoreVersions',{'data':{'type':'appStoreVersions','attributes':{'platform':'IOS','versionString':ver,'releaseType':'AFTER_APPROVAL'},'relationships':{'app':{'data':{'type':'apps','id':aid}}}}}); print('created',ver); vv=[r['data']]
    v=vv[0]; vid=v['id']
    # sürüm notları (fastlane/metadata/<dil>/release_notes.txt)
    LM={'tr':'tr','en-US':'en-US'}
    for L in call('GET',f'/appStoreVersions/{vid}/appStoreVersionLocalizations')['data']:
        loc=L['attributes']['locale'];fp=f'fastlane/metadata/{loc}/release_notes.txt'
        if os.path.exists(fp):
            r=call('PATCH',f"/appStoreVersionLocalizations/{L['id']}",{'data':{'type':'appStoreVersionLocalizations','id':L['id'],'attributes':{'whatsNew':open(fp).read().strip()}}}); print('whatsNew',loc,'ok' if 'data' in r else r)
    want=sys.argv[3] if len(sys.argv)>3 and sys.argv[3] else None
    if want:
        for i in range(40):
            bl=call('GET','/builds',params={'filter[app]':aid,'filter[version]':want,'filter[preReleaseVersion.version]':ver}).get('data',[])
            if bl and bl[0]['attributes']['processingState']=='VALID': break
            print('waiting for build',want,bl and bl[0]['attributes']['processingState']); time.sleep(30)
        call('PATCH',f'/appStoreVersions/{vid}/relationships/build',{'data':{'type':'builds','id':bl[0]['id']}}); print('attached build',want)
    # ekran görüntüleri işlenene kadar bekle
    for i in range(30):
        locs=call('GET',f'/appStoreVersions/{vid}/appStoreVersionLocalizations')['data']
        pending=0; bad=0
        for L in locs:
            for ss in call('GET',f"/appStoreVersionLocalizations/{L['id']}/appScreenshotSets")['data']:
                for sh in call('GET',f"/appScreenshotSets/{ss['id']}/appScreenshots",params={'limit':50})['data']:
                    st=(sh['attributes'].get('assetDeliveryState') or {}).get('state')
                    if st in ('AWAITING_UPLOAD','UPLOAD_COMPLETE'): pending+=1
                    if st=='FAILED': bad+=1
        print('screenshots pending',pending,'failed',bad)
        if pending==0: break
        time.sleep(20)
    subs=call('GET','/reviewSubmissions',params={'filter[app]':aid,'filter[state]':'READY_FOR_REVIEW'}).get('data',[])
    sid=subs[0]['id'] if subs else call('POST','/reviewSubmissions',{'data':{'type':'reviewSubmissions','attributes':{'platform':'IOS'},'relationships':{'app':{'data':{'type':'apps','id':aid}}}}})['data']['id']
    items=call('GET',f'/reviewSubmissions/{sid}/items',params={'include':'appStoreVersion'}).get('data',[])
    if not any((i.get('relationships',{}).get('appStoreVersion',{}).get('data') or {}).get('id')==vid for i in items):
        r=call('POST','/reviewSubmissionItems',{'data':{'type':'reviewSubmissionItems','relationships':{'reviewSubmission':{'data':{'type':'reviewSubmissions','id':sid}},'appStoreVersion':{'data':{'type':'appStoreVersions','id':vid}}}}})
        print('item',json.dumps(r))
    # hazır uygulama içi etkinlikleri aynı incelemeye ekle
    have={(i.get('relationships',{}).get('appEvent',{}).get('data') or {}).get('id') for i in call('GET',f'/reviewSubmissions/{sid}/items',params={'include':'appEvent'}).get('data',[])}
    for e in call('GET',f'/apps/{aid}/appEvents',params={'limit':50}).get('data',[]):
        if e['attributes'].get('eventState') in ('DRAFT','READY_FOR_REVIEW','REJECTED') and e['id'] not in have:
            r=call('POST','/reviewSubmissionItems',{'data':{'type':'reviewSubmissionItems','relationships':{'reviewSubmission':{'data':{'type':'reviewSubmissions','id':sid}},'appEvent':{'data':{'type':'appEvents','id':e['id']}}}}})
            print('event item',e['attributes'].get('referenceName'),json.dumps(r)[:600])
    # incelemeye hazır uygulama içi satın almaları bu sürümle birlikte gönder
    for ip in call('GET',f'/apps/{aid}/inAppPurchasesV2',params={'limit':50}).get('data',[]):
        if ip['attributes'].get('state')=='READY_TO_SUBMIT':
            r=call('POST','/inAppPurchaseSubmissions',{'data':{'type':'inAppPurchaseSubmissions','relationships':{'inAppPurchaseV2':{'data':{'type':'inAppPurchases','id':ip['id']}}}}})
            print('iap submit',ip['attributes'].get('productId'),'ok' if 'data' in r else json.dumps(r)[:400])
    r=call('PATCH',f'/reviewSubmissions/{sid}',{'data':{'type':'reviewSubmissions','id':sid,'attributes':{'submitted':True}}})
    print('submitted', json.dumps(r.get('data',{}).get('attributes',{})))
if cmd=='cancel':
    subs=call('GET','/reviewSubmissions',params={'filter[app]':aid,'filter[state]':'WAITING_FOR_REVIEW,IN_REVIEW'}).get('data',[])
    for sb in subs:
        r=call('PATCH',f"/reviewSubmissions/{sb['id']}",{'data':{'type':'reviewSubmissions','id':sb['id'],'attributes':{'canceled':True}}})
        print('canceled', sb['id'], json.dumps(r.get('data',{}).get('attributes',{}))[:300])
    if not subs: print('no active submission')
if cmd=='reviews':
    r=call('GET',f'/apps/{aid}/customerReviews',params={'sort':'-createdDate','limit':50})
    for x in r.get('data',[]):
        a=x['attributes'];print('REVIEW',a.get('createdDate'),a.get('territory'),'*'*int(a.get('rating',0)),'|',a.get('title'),'|',(a.get('body') or '').replace('\n',' '))
    print('total',len(r.get('data',[])))
if cmd=='iapdiag':
    for x in call('GET',f'/apps/{aid}/inAppPurchasesV2',params={'limit':50})['data']:
        a=x['attributes'];iid=x['id']
        av=call('GET',f'/v2/inAppPurchases/{iid}/inAppPurchaseAvailability',params={'include':'availableTerritories','limit[availableTerritories]':50})
        terr=((av.get('data') or {}).get('relationships',{}).get('availableTerritories',{}).get('meta',{}).get('paging',{}).get('total'))
        newt=(av.get('data') or {}).get('attributes',{})
        ps=call('GET',f'/v2/inAppPurchases/{iid}/iapPriceSchedule',params={'include':'manualPrices,baseTerritory'})
        base=((ps.get('data') or {}).get('relationships',{}).get('baseTerritory',{}).get('data') or {}).get('id')
        mp=len((ps.get('data') or {}).get('relationships',{}).get('manualPrices',{}).get('data',[]) or [])
        print('IAPDIAG',a.get('productId'),a.get('state'),'type',a.get('inAppPurchaseType'),'familyShare',a.get('familySharable'),'territories',terr,newt,'base',base,'manualPrices',mp)
    ag=call('GET',f'/apps/{aid}/appAvailabilityV2',params={'include':'territoryAvailabilities','limit[territoryAvailabilities]':5})
    print('APPAVAIL',str(ag)[:300])
