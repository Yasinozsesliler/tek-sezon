import re
#!/usr/bin/env python3
"""store/aso/<dil> metinlerini yayına hazırlar: fastlane/metadata/<iOS dili>/ altına kopyalar,
Google Play için store/aso/play_langs.txt listesine ekler.  Kullanım: python3 scripts/aso_apply.py es pt"""
import os, sys, shutil
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A=os.path.join(ROOT,'store','aso');MD=os.path.join(ROOT,'fastlane','metadata')
PL=os.path.join(A,'play_langs.txt')
cur=set(open(PL).read().split()) if os.path.exists(PL) else set()
for k in sys.argv[1:]:
    src=os.path.join(A,k)
    for loc in open(os.path.join(src,'ios_locales.txt')).read().split():
        dst=os.path.join(MD,loc);os.makedirs(dst,exist_ok=True)
        for f in ['name.txt','subtitle.txt','keywords.txt','promotional_text.txt','description.txt','release_notes.txt']:
            t=open(os.path.join(src,f),encoding='utf-8').read()
            t=re.sub(r'(?m)^[ \t]+','',re.sub('[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]','',t))  # App Store emojiye izin vermiyor
            open(os.path.join(dst,f),'w',encoding='utf-8').write(re.sub(r' {2,}',' ',t))
        for f in ['marketing_url.txt','privacy_url.txt','support_url.txt']:
            shutil.copy(os.path.join(MD,'en-US',f),os.path.join(dst,f))
        print('ios',loc)
    cur.add(k)
open(PL,'w').write(' '.join(sorted(cur))+'\n');print('play',sorted(cur))
