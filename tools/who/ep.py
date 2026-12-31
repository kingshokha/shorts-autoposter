"""Загрузка серии: WHO_EP=<файл серии.py>, WHO_WORK=<рабочая папка>. В файле серии — словарь EP."""
import os,re
WK=os.environ['WHO_WORK']; _g={}
exec(compile(open(os.environ['WHO_EP'],encoding='utf-8').read(),os.environ['WHO_EP'],'exec'),_g); EP=_g['EP']
SLUG=EP['slug']; OUT=f"{WK}/{SLUG}"; os.makedirs(OUT+'/art',exist_ok=True); os.makedirs(OUT+'/ui',exist_ok=True); os.makedirs(OUT+'/tts',exist_ok=True)
R=EP['rounds']; assert len(R)==5,'нужно ровно 5 персонажей'
SLOTS=dict(BL=(190,1200,.445),BC=(540,1200,.445),BR=(886,1200,.445),FL=(288,1800,.63),FR=(792,1800,.63)); assert sorted(r['slot'] for r in R)==sorted(SLOTS),'слоты BL BC BR FL FR — по одному'
AN=dict(asleep='sleep',relaxed='sleep',sleepy='nod',scared='tremble',petrified='tremble',nervous='tremble',sick='wobble',queasy='wobble',furious='shake',angry='shake',joy='bounce',excited='bounce',love='bounce',happy='sway',crying='sob',talking='chat',singing='chat',eating='chew')
for i,r in enumerate(R):
    r['c']=re.sub(r'\W+','_',r['w'].lower()); r.setdefault('q',f"Who is {r['w']}?"); r.setdefault('who','Who is')
    for p in 'AB': r[p].setdefault('anim',AN.get(r[p].get('expr'),'sway'))
    b=r.get('base','desk'); r['base']=b; bn=b if isinstance(b,str) else b[0]; r['bn']=bn; r['stand']=bn=='stand'
T1=EP['title'].upper(); N1=EP['noun']; O1=EP['one']
ORD=['A1','A2','B1','B2','C1','C2']; TOP_=max((r['lv'] for r in R),key=ORD.index)
