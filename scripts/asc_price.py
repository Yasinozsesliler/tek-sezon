# Tek bir satın almanın fiyatını değiştirir (başka alanlara dokunmaz). Kullanım: asc_price.py <productId> <usd>
import os, sys, time, jwt, requests
KID=os.environ['ASC_KEY_ID']; ISS=os.environ['ASC_ISSUER_ID']; KEY=open(os.environ['ASC_KEY_PATH']).read()
B='https://api.appstoreconnect.apple.com'; BUNDLE='com.ozsstudio.teksezon'
PID=sys.argv[1]; USD=sys.argv[2]
def tok(): return jwt.encode({'iss':ISS,'iat':int(time.time()),'exp':int(time.time())+1100,'aud':'appstoreconnect-v1'},KEY,algorithm='ES256',headers={'kid':KID,'typ':'JWT'})
def call(m,path,body=None,params=None):
    r=requests.request(m,B+path,headers={'Authorization':'Bearer '+tok(),'Content-Type':'application/json'},json=body,params=params)
    if r.status_code>=400: print('HTTP',r.status_code,m,path,r.text[:1200])
    return r.json() if r.text else {}
def allpages(path,params):
    out=[];d=call('GET',path,params=params)
    while True:
        out+=d.get('data',[]);n=d.get('links',{}).get('next')
        if not n:break
        d=requests.get(n,headers={'Authorization':'Bearer '+tok()}).json()
    return out
aid=call('GET','/v1/apps',params={'filter[bundleId]':BUNDLE})['data'][0]['id']
iap=[x for x in call('GET',f'/v1/apps/{aid}/inAppPurchasesV2',params={'limit':50})['data'] if x['attributes']['productId']==PID][0];iid=iap['id']
print('iap',PID,iid,iap['attributes'].get('state'))
pps=allpages(f'/v2/inAppPurchases/{iid}/pricePoints',{'filter[territory]':'USA','limit':200})
pp=[x for x in pps if x['attributes'].get('customerPrice')==USD]
if not pp: sys.exit('price point not found '+USD)
r=call('POST','/v1/inAppPurchasePriceSchedules',{'data':{'type':'inAppPurchasePriceSchedules','relationships':{'inAppPurchase':{'data':{'type':'inAppPurchases','id':iid}},'baseTerritory':{'data':{'type':'territories','id':'USA'}},'manualPrices':{'data':[{'type':'inAppPurchasePrices','id':'${p0}'}]}}},
 'included':[{'type':'inAppPurchasePrices','id':'${p0}','attributes':{'startDate':None},'relationships':{'inAppPurchasePricePoint':{'data':{'type':'inAppPurchasePricePoints','id':pp[0]['id']}}}}]})
print('price',USD,'ok' if r.get('data') else 'FAIL')
time.sleep(5)
s=call('GET',f'/v2/inAppPurchases/{iid}/iapPriceSchedule',params={'include':'manualPrices,manualPrices.inAppPurchasePricePoint'})
for x in s.get('included',[]):
    if x['type']=='inAppPurchasePricePoints':print('now',x['attributes'].get('customerPrice'))
