from kit import *
import random as _r
# ---------- свои детали серии: вечеринка
def wear(r,p,hat='',bodyx='',under='',over=''):
    """поза person() + вещь на голове (координаты головы) и/или на теле"""
    o=[]
    for l in person(r['look'],p,r['base']):
        l=list(l)
        if l[0]=='head' and hat:
            dx,dy=p.get('head',(0,0)); g=G(hat,450+dx,290+dy,p.get('tilt',0)); l[1]+=g; l[2]+=g
        o.append(tuple(l))
        if l[0]=='body': last=len(o)-1
    if bodyx: q=list(o[last]); q[1]+=bodyx; o[last]=tuple(q)
    return [('static',under)]*bool(under)+o+[('front',over)]*bool(over)
def lampshade(c='#f2d9a0',t='#c2413b'):
    s=soft(el(0,-70,120,26),'#3d1a18',.3,8)+S('M-62 -214H62L132 -74Q0 -40 -132 -74Z',c,'L')+''.join(L(f'M{x*.47:.0f} -206L{x} {-66+8*(1-(x/120)**2):.0f}',dk(c,.3),3,.35) for x in(-96,-48,0,48,96))
    s+=S('M-62 -222H62L67 -204H-67Z',t,'S')+S('M-126 -88Q0 -54 126 -88L134 -70Q0 -36 -134 -70Z',t,'S')
    return s+''.join(S(el(x,-50+14*(1-(x/130)**2),6,10),'#ffd45e','S',2) for x in range(-120,121,24))+soft(el(-36,-140,20,46),'#ffffff',.4,8)
def pot_plant(): # держит в обнимку, листья по бокам лица
    o=''
    for x,y,c in((-150,-190,'#4f8a56'),(150,-196,'#5f9c5f'),(-118,-250,'#6bab68'),(122,-256,'#4f8a56'),(-172,-110,'#6bab68'),(174,-112,'#6bab68'),(-98,-140,'#5f9c5f'),(100,-138,'#6bab68'),(-44,-92,'#4f8a56'),(42,-94,'#5f9c5f'),(0,-86,'#6bab68')):
        m=(x*.42,y*.66); o+=S(tube([(0,-20),m,(x,y)],(9,42,5)),c,'S',2.6)+ln([(0,-20),m,(x,y)],dk(c,.35),2.6,.55)
    return o+S(crv([(-74,-34,1),(74,-34,1),(54,96),(0,104),(-54,96)]),'#d9785a','M')+S(rr(-84,-48,168,32,10),'#e58f70','M')+''.join(S(el(x,36,9,9),'#fff0d8','S',0) for x in(-36,0,36))
def flame(x,y,k): return G(S(crv([(0,-96,1),(14,-58),(34,-30),(36,4),(16,26),(0,30),(-16,26),(-36,4),(-32,-26),(-12,-50)]),'#f2792e','S')+S(crv([(0,-44,1),(16,-8),(12,18),(0,24),(-12,18),(-16,-8)]),'#ffd45e','S',0),x,y,0,k)
def bigcake(y=652,x=672,burn=0,lit=0):
    s=shadow_on(x,y+4,100,14)+S(el(x,y,98,15),'#eef2f4','S')+S(rr(x-78,y-74,156,74,10),'#f2a0a8' if not burn else '#d98a86','M')+S(rr(x-54,y-124,108,56,9),'#fff4e0' if not burn else '#dcb98e','M')
    s+=S(crv([(x-80,y-68),(x-40,y-50),(x,y-64),(x+40,y-48),(x+80,y-68),(x+74,y-82),(x-74,y-82)]),'#fffaf0','S')
    if burn: s+=soft(el(x,y-122,56,16),'#3a2420',.75,4)+soft(el(x-50,y-70,26,10),'#3a2420',.5,4)
    s+=''.join(S(el(x+a,y-28,8,8),c,'S',2) for a,c in((-52,'#4f9fa8'),(-18,'#f2b134'),(18,'#8a5aa8'),(52,'#4f9fa8')))
    if lit: s+=flame(x-40,y-134,1.15)+flame(x+44,y-132,1.3)+flame(x+4,y-146,1.85)
    elif not burn: s+=''.join(L(f'M{x+a} {y-126}v-32','#4f9fa8',8)+S(crv([(x+a,y-186,1),(x+a+8,y-168),(x+a,y-158),(x+a-8,y-168)]),'#f7b52e','S',2) for a in(-32,0,32))
    return s
def sparkly(seed=4): # блёстки на платье
    q=_r.Random(seed); return ''.join(f'<path d="M{x:.0f} {y-7:.0f}l2 5 5 2-5 2-2 5-2-5-5-2 5-2Z" fill="#fff6d0" opacity=".9"/>' for x,y in((q.uniform(345,555),q.uniform(470,800)) for _ in range(46)))
def boa(c='#e8508a'): # пушистое боа
    q=_r.Random(2); P=[(330,640),(318,560),(332,486),(372,444),(450,462),(528,444),(568,486),(582,560),(570,640)]; o=''
    pts=[]
    for (a,b),(d,e) in zip(P,P[1:]): pts+=[(a+(d-a)*i/4,b+(e-b)*i/4) for i in range(4)]
    for x,y in pts+[P[-1]]:
        n=9; o+=S(crv([(x+(30+q.uniform(-5,7))*math.cos(6.283*i/(2*n))*(1 if i%2 else .72),y+(30+q.uniform(-5,7))*math.sin(6.283*i/(2*n))*(1 if i%2 else .72)) for i in range(2*n)]),mix(c,'#ffffff',q.uniform(0,.22)),'S',2)
    return o
def diamonds(): return ''.join(S(f'M{x} {y-9}l8 8-8 11-8-11Z','#dff6ff','S',2,'#5a8fa8') for x,y in((402,412),(416,430),(433,442),(450,448),(467,442),(484,430),(498,412)))
flash=soft(el(0,0,40,40),'#ffffff',.75,8)+S('M0 -80Q8 -12 74 0Q8 12 0 80Q-8 12 -74 0Q-8 -12 0 -80Z','#ffffff',None,0)
# ---------- подсказки ДО ответа: характер виден сразу
def chicken(c='#f7cf4a'): # резиновая курица, держит за шею
    return S(crv([(-16,-30),(16,-30),(20,20),(50,70),(44,130),(0,154),(-44,130),(-50,70),(-20,20)]),c,'M')+''.join(L(f'M{g*18} 146l{g*8} 46m0 0l-14 12m14 -12l2 16m-2 -16l16 8','#ef8a3c',8) for g in(-1,1))+S(crv([(-40,70),(-66,110),(-40,126),(-26,92)]),mix(c,'#c98020',.25),'S')+S(crv([(40,70),(66,110),(40,126),(26,92)]),mix(c,'#c98020',.25),'S')+S(crv([(-10,-106),(-18,-128),(-4,-120),(2,-136),(10,-120),(24,-126),(16,-104)]),'#d8402f','S')+S(el(0,-76,36,36),c,'M')+S('M-16 -70L0 -40L18 -70Z','#ef8a3c','S')+S(el(-14,-86,10,11),'#ffffff','S',2)+S(el(14,-86,10,11),'#ffffff','S',2)+''.join(S(el(x,-85,4,5),'#1c1210',None,0) for x in(-12,12))
clown=S(el(0,34,25,24),'#e2332f','M')+soft(el(-8,26,8,6),'#ffffff',.85,2)
clown_hat=S('M-60 -104Q0 -84 60 -104L8 -248Z','#4f9fa8','M')+''.join(S(el(x,y,10,10),'#ffd45e','S',0) for x,y in((-24,-124),(18,-130),(-4,-166),(12,-196)))+S(el(8,-252,22,22),'#ef6a56','S')
def dots_bow(): # огромная бабочка в горох
    b=lambda g:S(crv([(450,452,1),(450+g*74,404),(450+g*100,452),(450+g*74,502)]),'#8a5aa8','M')+''.join(S(el(450+g*x,y,8,8),'#ffe08a','S',0) for x,y in((46,444),(72,430),(72,474),(44,468)))
    return b(-1)+b(1)+S(rr(430,430,40,44,12),'#6f4790','S')
def floor_plant(): # большой куст в горшке, за которым прячется
    q=_r.Random(8); o=''
    for i in range(30):
        a=math.pi*(1.02+.96*((i*7)%30+.5)/30); l=q.uniform(300,385); u=abs(math.cos(a)); l*=.84+.30*u; x,y=450+l*.80*math.cos(a),880+l*1.30*math.sin(a)
        if y<425 and abs(x-450)<112: y=425+q.uniform(0,40)
        c=q.choice(('#4f8a56','#5f9c5f','#6bab68','#3f7a4c')); m=(450+(x-450)*.35,880+(y-880)*.62); o+=S(tube([(450,890),m,(x,y)],(12,62,6)),c,'S',2.8)+ln([(450,890),m,(x,y)],dk(c,.35),2.8,.55)
    return o+S(crv([(330,880,1),(570,880,1),(540,1096),(450,1106),(360,1096)]),'#d9785a','L')+S(rr(316,858,268,44,12),'#e58f70','M')+''.join(S(el(x,980,13,13),'#fff0d8','S',0) for x in(390,450,510))
def gown(c='#e8b23a'): # платье в пол
    return S(crv([(336,664,1),(564,664,1),(600,820),(668,1076,1),(560,1104),(450,1096),(340,1104),(232,1076,1),(300,820)]),c,'L')+''.join(ln([(450+x*.55,700),(450+x*.8,880),(450+x*1.3,1080)],dk(c,.4),3.4,.4) for x in(-120,-60,0,60,120))+sparkly2()
def sparkly2():
    q=_r.Random(11); o=''
    for _ in range(60):
        y=q.uniform(700,1070); w=100+(y-700)*.26; x=450+q.uniform(-w,w); o+=f'<path d="M{x:.0f} {y-9:.0f}l2.5 6.5 6.5 2.5-6.5 2.5-2.5 6.5-2.5-6.5-6.5-2.5 6.5-2.5Z" fill="#fff6d0" opacity=".9"/>'
    return o
carpet=S('M196 1070H704L770 1160H130Z','#c2303a','M')+L('M206 1082H694M150 1148H750','#f2c04e',5,.9)
def shades(): return ''.join(S(crv([(g*4,-34,1),(g*92,-44,1),(g*84,18),(g*48,36),(g*12,18)]),'#241a2c','M')+L(f'M{g*30} -22L{g*52} -25',W_,7,.7)+S(el(g*84,-34,5,5),'#dff6ff','S',0) for g in(-1,1))+L('M-12 -28H12','#241a2c',9)
def photo(): # рамка с общим фото и сердцем
    f=lambda x,c,h:S(el(x,14,17,19),c,'S',2)+S(crv([(x-24,56,1),(x-20,36),(x,30),(x+20,36),(x+24,56,1)]),h,'S',2)
    return S(rr(-86,-76,172,146,8),'#b8763a','M')+S(rr(-70,-60,140,114,3),'#fdf0dc','S',2)+clip(rr(-70,-60,140,114,2),f(-26,'#e8b98a','#5b86c0')+f(26,'#b97b50','#e0607a'))+S(crv([(0,-10,1),(-22,-32),(-16,-50),(-3,-46),(0,-38,1),(3,-46),(16,-50),(22,-32)]),'#e2413f','S',2)
tear=''.join(S(crv([(g*46,30,1),(g*46+13,56),(g*46,72),(g*46-13,56)]),'#8fd0f0','S',2.6,'#4f8fae') for g in(-1,1))
# ---------- комната
def balloons(x,y,cs):
    o=''.join(ln([(x+a,y+b+66),(x+a*.5,y+150),(x,y+230)],'#efe3f5',3,.7) for a,b in((-46,10),(46,4),(0,-46)))
    for (a,b),c in zip(((-46,10),(46,4),(0,-46)),cs): o+=S(crv([(x+a,y+b+62,1),(x+a-42,y+b+14),(x+a-36,y+b-36),(x+a,y+b-56),(x+a+36,y+b-36),(x+a+42,y+b+14)]),c,'M')+L(f'M{x+a-22} {y+b-22}q4 -14 15 -18','#ffffff',6,.7)
    return o
def firework(x,y,R_,c):
    return soft(el(x,y,R_,R_),c,.35,16)+''.join(L(f'M{x+R_*.3*math.cos(a):.0f} {y+R_*.3*math.sin(a):.0f}L{x+R_*math.cos(a):.0f} {y+R_*math.sin(a):.0f}',c,5,.95)+f'<circle cx="{x+R_*1.16*math.cos(a):.0f}" cy="{y+R_*1.16*math.sin(a):.0f}" r="5" fill="{mix(c,"#ffffff",.5)}"/>' for a in(6.283*i/12 for i in range(12)))
def lights(y):
    o=ln([(-60,y),(270,y+70),(540,y+20),(810,y+70),(1140,y)],'#4a3a5a',4)
    for i in range(17):
        x=-20+i*70; yy=y+35-35*math.cos((x+60)/600*2*math.pi)+ (10 if 400<x<680 else 0)
        o+=soft(el(x,yy+18,30,30),'#ffe9a0',.55,8)+S(el(x,yy+16,10,13),('#ffe08a','#ff9f7a','#9fe0d0','#f5a6d0')[i%4],'S',2)
    return o
def partytable(): # стол с подарками и пуншем за спинами
    s=gift_(366,846,1.25,'#e2574a')+gift_(322,846,.8,'#4f9fa8')
    s+=S(crv([(650,790,1),(770,790,1),(752,838),(710,848),(668,838)]),'#cfeaf0','M',3,'#6b9fb0')+S(el(710,792,60,12),'#f0637a','S',2.6)+''.join(S(el(x,790,10,6),'#ffb24a','S',1.6) for x in(686,714,738))
    return s
def gift_(x,y,k,c): return G(item(('gift',c)),x,y-18*k,0,k)
extra=clip('M-66 228H300V708H-66Z',firework(70,330,56,'#ffcf5e')+firework(214,420,42,'#ff8fb0'))+clip('M780 228H1146V708H780Z',firework(900,350,58,'#8fe6d8')+firework(1030,300,40,'#ffcf5e'))
extra+=S('M107 228h14v480h-14ZM953 228h14v480h-14Z','#fbf2e0','S',2.2)+lights(118)+partytable()+balloons(366,690,('#ef6a56','#f2b134','#4f9fa8'))+balloons(712,672,('#f2a0c8','#6fc0b0','#f2b134'))
EP=dict(slug='party',title='5 guests at every party',noun='guests',one='guest',your='your party',src='Levels: Oxford, CEFR-J, Octanove',sprites=dict(flash=flash),
 room=dict(kind='indoor',wall='#c9b3de',dado='plank',dado_c='#7d659f',view='night',floor=('wood','#c08a62'),rug='#2f7f80',lamps=('globe','#f7c65a'),
  back=[('credenza',286,508,'#a8684a')],extra=extra),end=(1,2,0),
 rounds=[
 dict(w='nonchalant',lv='C2',easy=[('B1','calm')],m='calm, as if nothing worries you',s="She's nonchalant. The cake is on fire.",slot='FL',base=('table',dict(top='#f0dcc0',cloth='#f7efe2',chair='#8a5a78')),
  look=dict(skin='light',hair=('bob','#2e2a3a'),outfit=('turtleneck','#3f8f6a'),fem=1,shape='oval',extra=[('earrings','#f2b134')],pants='#3a4658'),
  A=dict(expr='bored',mouth='smile',look=(-.6,.45),arms=('near','cheek'),hold=('phone',None),tilt=10,head=(30,8),props=bigcake(x=694,lit=1),fxs=[('rise',dict(sp='smoke',x=700,y=340,w=60,h=190,n=5,per=1.7,s=(.4,1.1)))]),
  B=dict(expr='smug',mouth='smile',brows='up',look=(-.5,.1),arms=('near','rest'),hold=(('mug','#e2674a'),None),props=bigcake(burn=1),fxs=[('rise',dict(sp='smoke',x=672,y=440,w=90,h=250,n=7,per=1.5,s=(.5,1.5))),('rise',dict(sp='fire',x=672,y=520,w=110,h=70,n=9,per=.75,s=(.9,1.5)))]),sfx=[('steam',0),('gulp',.7)]),
 dict(w='hilarious',lv='B2',easy=[('A1','funny')],m='extremely funny',s="He's hilarious. He came dressed as a lamp.",slot='BC',base='stand',
  look=dict(skin='brown',hair=('bald','#4a3a38'),beard=('moustache','#3a2c2a'),outfit=('shirt','#f08a3c'),pants='#3f4a6a',shape='round',build=1.08),
  A=dict(expr='silly',arms=('up_fist','point_self'),hold=(G(chicken(),-4,0,30),None),legs='wide',tilt=-6),B=dict(expr='joy',arms=('show','shrug'),hold=('mic',None),legs='wide',fxs=['haha']),sfx=['drum',('laugh',.9)]),
 dict(w='timid',lv='C1',easy=[('B1','shy')],m='shy and nervous, not brave',s="He's timid. He's only talked to the plant.",slot='BL',base='stand',
  look=dict(skin='fair',hair=('tufts','#c2562b'),glasses=('round','#2b3a4a'),outfit=('sweater','#5b86c0'),pants='#6b5a4a',shape='long',extra=['freckles'],build=.94),
  A=dict(expr='nervous',look=(.8,.1),arms='behind',head=(0,14),tilt=-6),B=dict(expr='nervous',arms='hug',hold=(pot_plant(),None),look=(-.8,.05),fxs=['sweatdrops']),sfx=[('heartbeat',0),('gulp',1.2)]),
 dict(w='glamorous',lv='B2',easy=[('B1','stylish')],m='attractive in an exciting way',s="She's so glamorous. She wore diamonds to a pizza party.",slot='FR',base='stand',
  look=dict(skin='deep',hair=('afro','#2a1c20'),outfit=('dress','#e8b23a'),pants='#e8b23a',shoes='#c2413b',fem=1,extra=[('earrings','#dff6ff')]),
  A=dict(expr='proud',arms=('hip','up_open'),fxs=['sparkle']),B=dict(expr='proud',arms=('hip','show'),hold=(None,'pizza'),fxs=[('twinkle',dict(sp='flash',pts=((120,300),(640,40),(800,470)))),'sparkle']),sfx=['camera',('camera',.35),('harp',.6)]),
 dict(w='sentimental',lv='C1',easy=[('B2','emotional')],m='easily moved by love or sadness',s="She's sentimental. The birthday song made her cry.",slot='BR',base=('armchair',dict(c='#d9695a')),
  look=dict(skin='tan',hair=('bun','#c9c6cf'),glasses=('round','#8a4a6a'),outfit=('cardigan','#8fc7b4','#fff6ea'),fem=1,extra=['wrinkles','pearls'],pants='#6a5a7a',shape='round'),
  A=dict(expr='sad',mouth='smile',arms='hug',hold=(photo(),None),tilt=6),B=dict(expr='crying',mouth='open_smile',arms=('near','heart'),hold=('tissue',None),fxs=['tearsplash',('hearts',dict(n=4))]),sfx=['sob']),
 ])
_R={r['w']:r for r in EP['rounds']}
def _lay(w,p,**k): r=_R[w]; r[p]['layers']=(lambda q:lambda:wear(r,q,**k))(dict(r[p]))
_lay('hilarious','B',hat=lampshade())
_lay('hilarious','A',hat=clown+clown_hat,bodyx=dots_bow())
_lay('timid','A',over=floor_plant())
_g=gown()+sparkly()+diamonds()+boa()
_lay('glamorous','A',hat=shades(),bodyx=_g,under=carpet); _lay('glamorous','B',bodyx=_g,under=carpet)
_lay('sentimental','A',hat=tear)
