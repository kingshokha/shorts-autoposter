"""Уровни CEFR без сети-браузера: python3 levels.py <WORK> слово слово ...
Источники: Oxford 5000 (json), CEFR-J, Octanove C1-C2. Печатает уровень и источник; «—» = нет в списках."""
import sys,json,os,csv,subprocess
W=sys.argv[1]; D=f'{W}/levels'; os.makedirs(D,exist_ok=True); R='https://raw.githubusercontent.com/'
SRC={'oxford.json':R+'winterdl/oxford-5000-vocabulary-audio-definition/main/data/oxford_5000.json','cefrj.csv':R+'openlanguageprofiles/olp-en-cefrj/master/cefrj-vocabulary-profile-1.5.csv','octanove.csv':R+'openlanguageprofiles/olp-en-cefrj/master/octanove-vocabulary-profile-c1c2-1.0.csv'}
for f,u in SRC.items():
    if not os.path.exists(f'{D}/{f}'): subprocess.run(['curl','-sfL','-o',f'{D}/{f}',u])
ox={}
try:
    j=json.load(open(f'{D}/oxford.json')); it=j.values() if isinstance(j,dict) else j
    for e in it: 
        if 'adj' in str(e.get('type','')): ox.setdefault(str(e.get('word')).lower(),str(e.get('cefr','')).upper())
except Exception as e: print('oxford:',e)
cj={};oc={}
for f,d in(('cefrj.csv',cj),('octanove.csv',oc)):
    try:
        for r in csv.reader(open(f'{D}/{f}')):
            if len(r)>2 and r[1]=='adjective':
                for w in r[0].split('/'): d.setdefault(w.lower(),r[2])
    except Exception as e: print(f,e)
for w in sys.argv[2:]:
    w=w.lower(); print(f"{w:16s} Oxford 5000: {ox.get(w,'—'):3s}  CEFR-J: {cj.get(w,'—'):3s}  Octanove: {oc.get(w,'—')}")
