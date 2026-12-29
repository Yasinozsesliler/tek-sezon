# App Store önizleme videolarını yükler: python3 scripts/asc_preview.py <sürüm>
# store/previews/<dil>.mp4 -> o dilin IPHONE_67 önizleme seti (yoksa en.mp4)
import os,sys,time,json,hashlib,jwt,requests
KID=os.environ['ASC_KEY_ID'];ISS=os.environ['ASC_ISSUER_ID'];KEY=open(os.environ['ASC_KEY_PATH']).read()
API='https://api.appstoreconnect.apple.com/v1'
def tok():return jwt.encode({'iss':ISS,'iat':int(time.time()),'exp':int(time.time())+1100,'aud':'appstoreconnect-v1'},KEY,algorithm='ES256',headers={'kid':KID,'typ':'JWT'})
def call(m,path,body=None,params=None):
    r=requests.request(m,API+path,headers={'Authorization':'Bearer '+tok(),'Content-Type':'application/json'},json=body,params=params)
    if r.status_code>=400:print('HTTP',r.status_code,m,path,r.text[:3000])
    return r.json() if r.text else {}
ver=sys.argv[1]
aid=call('GET','/apps',params={'filter[bundleId]':'com.ozsstudio.teksezon'})['data'][0]['id']
v=[x for x in call('GET',f'/apps/{aid}/appStoreVersions',params={'limit':10})['data'] if x['attributes']['versionString']==ver][0]
print('version',ver,v['attributes']['appStoreState'])
def video_for(loc):
    for k in (loc,loc.split('-')[0]):
        if os.path.exists(f'store/previews/{k}.mp4'):return f'store/previews/{k}.mp4'
    return 'store/previews/en.mp4'
for L in call('GET',f"/appStoreVersions/{v['id']}/appStoreVersionLocalizations")['data']:
    loc=L['attributes']['locale'];fp=video_for(loc)
    sets=call('GET',f"/appStoreVersionLocalizations/{L['id']}/appPreviewSets")['data']
    st=[s for s in sets if s['attributes']['previewType']=='IPHONE_67']
    if st:st=st[0]
    else:st=call('POST','/appPreviewSets',{'data':{'type':'appPreviewSets','attributes':{'previewType':'IPHONE_67'},'relationships':{'appStoreVersionLocalization':{'data':{'type':'appStoreVersionLocalizations','id':L['id']}}}}})['data']
    for p in call('GET',f"/appPreviewSets/{st['id']}/appPreviews")['data']:
        call('DELETE',f"/appPreviews/{p['id']}")
    data=open(fp,'rb').read()
    r=call('POST','/appPreviews',{'data':{'type':'appPreviews','attributes':{'fileName':os.path.basename(fp),'fileSize':len(data),'mimeType':'video/mp4','previewFrameTimeCode':'00:00:02:00'},'relationships':{'appPreviewSet':{'data':{'type':'appPreviewSets','id':st['id']}}}}})
    p=r['data']
    for op in p['attributes']['uploadOperations']:
        h={x['name']:x['value'] for x in op.get('requestHeaders',[])}
        rr=requests.request(op['method'],op['url'],headers=h,data=data[op['offset']:op['offset']+op['length']])
        if rr.status_code>=300:print('upload err',rr.status_code,rr.text[:300])
    r=call('PATCH',f"/appPreviews/{p['id']}",{'data':{'type':'appPreviews','id':p['id'],'attributes':{'uploaded':True,'sourceFileChecksum':hashlib.md5(data).hexdigest()}}})
    print('preview',loc,fp,(r.get('data') or {}).get('attributes',{}).get('assetDeliveryState'))
# işlenmesini bekle
for i in range(40):
    states=[]
    for L in call('GET',f"/appStoreVersions/{v['id']}/appStoreVersionLocalizations")['data']:
        for s in call('GET',f"/appStoreVersionLocalizations/{L['id']}/appPreviewSets")['data']:
            for p in call('GET',f"/appPreviewSets/{s['id']}/appPreviews")['data']:
                states.append((L['attributes']['locale'],(p['attributes'].get('assetDeliveryState') or {}).get('state')))
    print(i,states)
    if all(x[1] in('COMPLETE','FAILED') for x in states):break
    time.sleep(30)
bad=[x for x in states if x[1]!='COMPLETE']
if bad:print('FAILED',bad);
