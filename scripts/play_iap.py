#!/usr/bin/env python3
"""Google Play uygulama içi ürünlerini (tek seferlik, tüketilmeyen) oluşturur, günceller ve etkinleştirir.

Ürün kimlikleri, adlar ve dolar fiyatları scripts/asc_iap.py içindeki PRODUCTS listesinden okunur,
böylece iOS ve Android aynı paketleri satar. Diğer ülkelerin fiyatlarını Google dolar fiyatından çevirir;
'try' alanı olan ürünlerde Türkiye fiyatı elle verilir.

Kullanım:  PLAY_JSON=play.json python3 scripts/play_iap.py [list|sync]
"""
import ast, json, os, sys, time
import requests
from google.oauth2 import service_account
from google.auth.transport.requests import Request

PKG = 'com.ozsstudio.teksezon'
API = f'https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}'
HERE = os.path.dirname(os.path.abspath(__file__))

# iOS ürün listesini, asc_iap.py'yi çalıştırmadan oku
src = open(os.path.join(HERE, 'asc_iap.py'), encoding='utf-8').read()
tree = ast.parse(src)
PRODUCTS = None
for node in tree.body:
    if isinstance(node, ast.Assign) and any(getattr(t, 'id', '') == 'PRODUCTS' for t in node.targets):
        PRODUCTS = eval(compile(ast.Expression(node.value), 'asc_iap.py', 'eval'), {})
assert PRODUCTS, 'PRODUCTS bulunamadı'

# Android'de de reklamlar açık: ürün metinleri iOS ile aynı
ANDROID_TEXT = {}
PLAY_LANG = {'tr': ['tr-TR'], 'en-US': ['en-US', 'en-GB']}

cred = service_account.Credentials.from_service_account_file(
    os.environ.get('PLAY_JSON', 'play.json'), scopes=['https://www.googleapis.com/auth/androidpublisher'])

def hdr():
    if not cred.valid:
        cred.refresh(Request())
    return {'Authorization': 'Bearer ' + cred.token, 'Content-Type': 'application/json'}

def call(method, path, body=None, params=None, quiet=False):
    r = requests.request(method, API + path, headers=hdr(), json=body, params=params, timeout=60)
    if not quiet or r.status_code >= 400:
        print('->', method, path, r.status_code, '' if r.status_code < 400 else r.text[:900])
    try:
        return r.json(), r.status_code
    except Exception:
        return {}, r.status_code

def money(cur, amount):
    units, _, frac = str(amount).partition('.')
    return {'currencyCode': cur, 'units': units, 'nanos': int((frac + '000000000')[:9])}

def listings(p):
    loc = dict(p['loc']); loc.update(ANDROID_TEXT.get(p['pid'], {}))
    out = []
    for k, (title, desc) in loc.items():
        for lang in PLAY_LANG.get(k, []):
            out.append({'languageCode': lang, 'title': title[:55], 'description': desc[:200]})
    return out

REGVER = '2022/02'

def region_configs(p):
    conv, code = call('POST', '/pricing:convertRegionPrices', {'price': money('USD', p['usd'])}, quiet=True)
    if code >= 400:
        return None, None
    global REGVER
    REGVER = (conv.get('regionVersion') or {}).get('version') or REGVER
    cfgs = []
    for region, v in sorted(conv.get('convertedRegionPrices', {}).items()):
        price = v['price']
        if region == 'TR' and p.get('try'):
            price = money('TRY', p['try'])
        cfgs.append({'regionCode': region, 'price': price, 'availability': 'AVAILABLE'})
    other = conv.get('convertedOtherRegionsPrice') or {}
    new_regions = None
    if other.get('usdPrice') and other.get('eurPrice'):
        new_regions = {'usdPrice': other['usdPrice'], 'eurPrice': other['eurPrice'], 'availability': 'AVAILABLE'}
    return cfgs, new_regions

def sync_new_api(p):
    cfgs, new_regions = region_configs(p)
    if not cfgs:
        return False
    opt = {'purchaseOptionId': 'standard', 'buyOption': {'legacyCompatible': True, 'multiQuantityEnabled': False},
           'regionalPricingAndAvailabilityConfigs': cfgs}
    if new_regions:
        opt['newRegionsConfig'] = new_regions
    body = {'packageName': PKG, 'productId': p['pid'], 'listings': listings(p), 'purchaseOptions': [opt]}
    params = {'updateMask': 'listings,purchaseOptions', 'allowMissing': 'true',
              'regionsVersion.version': REGVER, 'latencyTolerance': 'PRODUCT_UPDATE_LATENCY_TOLERANCE_LATENCY_TOLERANT'}
    _, code = call('PATCH', f"/onetimeproducts/{p['pid']}", body, params)
    if code >= 400:
        return False
    _, code = call('POST', f"/oneTimeProducts/{p['pid']}/purchaseOptions:batchUpdateStates",
                   {'requests': [{'activatePurchaseOptionRequest': {'packageName': PKG, 'productId': p['pid'],
                                                                     'purchaseOptionId': 'standard',
                                                                     'latencyTolerance': 'PRODUCT_UPDATE_LATENCY_TOLERANCE_LATENCY_TOLERANT'}}]})
    return code < 400

def sync_legacy(p):
    loc = {l['languageCode']: {'title': l['title'], 'description': l['description']} for l in listings(p)}
    prices = {}
    if p.get('try'):
        prices['TR'] = {'priceMicros': str(int(round(float(p['try']) * 1e6))), 'currency': 'TRY'}
    body = {'packageName': PKG, 'sku': p['pid'], 'status': 'active', 'purchaseType': 'managedUser',
            'defaultLanguage': 'tr-TR', 'listings': loc,
            'defaultPrice': {'priceMicros': str(int(round(float(p['usd']) * 1e6))), 'currency': 'USD'}, 'prices': prices}
    _, code = call('PUT', f"/inappproducts/{p['pid']}", body, {'autoConvertMissingPrices': 'true', 'allowMissing': 'true'})
    return code < 400

def show():
    d, code = call('GET', '/oneTimeProducts', params={'pageSize': 100}, quiet=True)
    for x in d.get('oneTimeProducts', []):
        states = [(o.get('purchaseOptionId'), o.get('state')) for o in x.get('purchaseOptions', [])]
        tr = next((c['price'] for o in x.get('purchaseOptions', []) for c in o.get('regionalPricingAndAvailabilityConfigs', []) if c.get('regionCode') == 'TR'), None)
        us = next((c['price'] for o in x.get('purchaseOptions', []) for c in o.get('regionalPricingAndAvailabilityConfigs', []) if c.get('regionCode') == 'US'), None)
        print('product', x['productId'], states, 'US', us and f"{us.get('units','0')}.{str(us.get('nanos',0))[:2]} {us['currencyCode']}", 'TR', tr and f"{tr.get('units','0')}.{str(tr.get('nanos',0))[:2]} {tr['currencyCode']}")
    if code >= 400 or not d.get('oneTimeProducts'):
        d2, _ = call('GET', '/inappproducts', quiet=True)
        for x in d2.get('inappproduct', []):
            print('legacy', x['sku'], x.get('status'), x.get('defaultPrice'))

mode = sys.argv[1] if len(sys.argv) > 1 else 'sync'
if mode == 'sync':
    ok = 0
    for p in PRODUCTS:
        print('==', p['pid'], p['usd'], 'USD', ('/ ' + p['try'] + ' TRY') if p.get('try') else '')
        done = sync_new_api(p) or sync_legacy(p)
        print('   ', 'OK' if done else 'FAILED')
        ok += done
        time.sleep(1)
    print(f'RESULT: {ok}/{len(PRODUCTS)} products ready')
show()
