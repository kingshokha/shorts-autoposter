"""Контакт-листы конструктора: python3 sheet.py faces|arms|items|outfits  -> $WHO_WORK/sheet_*.png"""
import sys,os; from kit import *; from shot import Shot,WK
def grid(cells,cols,cw,ch,name,sc=.62,label=True):
    rows=-(-len(cells)//cols); s=''
    for i,(t,svg,tr) in enumerate(cells): x,y=i%cols*cw,i//cols*ch; s+=G(svg,x+tr[0],y+tr[1],0,tr[2])+f'<text x="{x+cw/2}" y="{y+ch-8}" font-family="Atk" font-weight="700" font-size="24" text-anchor="middle">{t}</text>'
    S_=Shot(cols*cw,rows*ch,sc); S_.svg('<rect width="100%" height="100%" fill="#e9dcc2"/>'+s,f'{WK}/sheet_{name}.png',bg='#e9dcc2'); S_.close(); print(f'{WK}/sheet_{name}.png')
w=sys.argv[1]
hs=['messy','tufts','short','buzz','spiky','bald','bald_clean','bun','bob','long','ponytail','pigtails','curly','afro','hijab']; hc=['#5b3a24','#d9622b','#2c1c1f','#e3b64f','#7a4a2a','#8b8f96','#3a2f30']; sk=list(SKIN)
if w=='faces':
    grid([(e+' / '+hs[i%len(hs)],face(dict(skin=sk[i%7],hair=(hs[i%len(hs)],hc[i%7]),fem=int(hs[i%len(hs)] in('bun','bob','long','ponytail','pigtails','hijab')),shape=['oval','round','long','square'][i%4],beard=[None,None,('full','#3a2f30'),None,('stubble','#5b4640'),('moustache','#3a2f30')][i%6] if hs[i%len(hs)] in('messy','tufts','short','buzz','spiky','bald','bald_clean') else None,glasses=[None,('round','#1f8f8a'),None][i%3]),dict(expr=e)),(170,200,.8)) for i,e in enumerate(EX)],8,340,400,'faces',.7)
if w=='arms':
    ks=[dict(skin=sk[i%7],hair=(hs[(i*4+2)%len(hs)],hc[i%7]),outfit=o) for i,o in enumerate([('sweater','#e3ad3b'),('shirt','#8fb4d6'),('hoodie','#6f9a6a'),('tshirt','#ef6a56'),('blazer','#5a4a78','#fff4e2'),('cardigan','#c2705a','#fbf3e6'),('polo','#4f8f8a')])]
    names=[a for a in AR if a not in('none',)]+['crossed','asleep']; its=list(IT)
    grid([(a,''.join(l[1] for l in person(ks[i%7],dict(expr='happy',arms=a,hold=(its[i%len(its)],None)),['stand','desk'][a=='asleep'])),(20,0,.6)) for i,a in enumerate(names)],8,560,700,'arms',.42)
if w=='items': grid([(n,item(n),(130,200,.95)) for n in IT],9,260,320,'items',.7)
if w=='outfits':
    O=[('shirt','#8fb4d6'),('shirt_tie','#fbf6ea','#2f7d6b'),('polo','#4f8f8a','#fbfaf4'),('sweater','#e3ad3b'),('tshirt','#ef6a56'),('striped','#fbfaf4','#c2413b'),('turtleneck','#5b6b52'),('hoodie','#6f8fc0'),('cardigan','#8a5aa8','#fbf3e6'),('blazer','#ef6a56','#fff4e2'),('suit','#3f4f66','#ffffff','#c2413b'),('jacket','#7a5a3a','#f4eee2'),('dress','#c2417a','#fff4e2'),('tank','#4f9fa8'),('overalls','#5b7fae','#f2c14e'),('uniform','#dfe8ee','#2f5a78')]
    ex=[['badge'],[],[],['scarf'],['necklace'],[],[],['cap'],['pearls'],['headband','earrings'],['bowtie'],['beanie'],['bow'],['headphones'],[],['chef']]
    b=['stand','desk','seat','table','armchair','counter','stand','stand']
    grid([(o[0]+'/'+b[i%8],''.join(l[1] for l in person(dict(skin=sk[i%7],hair=(hs[i%len(hs)],hc[i%7]),outfit=o,extra=ex[i],fem=int(o[0] in('dress','cardigan','blazer','tank')),skirt='#3f4f66' if o[0]=='dress' else None),dict(expr=['happy','smug','nervous','grumpy'][i%4],arms=['rest','hold','show','wave'][i%4],hold=(['book','coffee','phone','none'][i%4],None),legs=['stand','wide','walk','jump'][i//8]),b[i%8])),(20,0,.6)) for i,o in enumerate(O)],8,560,740,'outfits',.42)
