from kit import *
import random as _r
# ---------- свои детали серии: спортзал
def wear(r,p,hat='',bodyx='',behind='',over=''):
    """person() + вещь на голове (координаты головы), на теле, за телом (движется вместе с ним), поверх всего"""
    o=[];last=0
    for l in person(r['look'],p,r['base']):
        l=list(l)
        if l[0]=='head' and hat:
            dx,dy=p.get('head',(0,0)); g=G(hat,450+dx,290+dy,p.get('tilt',0)); l[1]+=g; l[2]+=g
        o.append(tuple(l))
        if l[0]=='body': last=len(o)-1
    if bodyx: q=list(o[last]); q[1]+=bodyx; o[last]=tuple(q)
    return [('body',behind)]*bool(behind)+o+[('front',over)]*bool(over)
# штанга: (0,0) — середина грифа
def barbell(c='#ef6a56',c2='#f2b134'):
    s=L('M-420 0H420',dk('#aab2ba'),19)+L('M-420 0H420','#c9ced4',12)+L('M-400 -3H400','#ffffff',3,.6)
    for g in(-1,1):
        s+=S(rr(g*345-22,-104,44,208,16),c,'M')+S(rr(g*389-17,-76,34,152,13),c2,'M')+S(rr(g*312-9,-20,18,40,5),'#8b98a3','S')
    return s
AR['press']=([(340,474),(222,330),(238,128)],(240,112,0),'fist','back',(240,86,0))
AR['skip']=([(336,470),(250,590),(176,580)],(158,574,-78),'fist','front',(138,576,-78))
mini=lambda c:G(item(('dumbbell',c)),0,0,0,.72)
# шлем и защита
def helmet(c='#e2574a'):
    s=ln([(-96,-46),(-88,40),(-52,98),(0,118),(52,98),(88,40),(96,-46)],'#2f3540',9)+S(rr(-16,106,32,20,6),'#2f3540','S',2)
    s+=S(crv([(-122,-52,1),(-120,-116),(-76,-172),(0,-192),(76,-172),(120,-116),(122,-52,1),(70,-82),(0,-92),(-70,-82)]),c,'L')
    s+=''.join(S(crv([(x-13,-112+abs(x)*.12),(x*.8-9,-168+abs(x)*.28),(x*.8+9,-168+abs(x)*.28),(x+13,-112+abs(x)*.12)]),'#3a2a33','S',2.4) for x in(-64,0,64))
    return s+L('M-112 -64Q0 -116 112 -64','#fff4d6',7,.85)
def pads(c='#3a4658'): return ''.join(S(rr(x-40,820,80,92,26),c,'M')+S(rr(x-24,838,48,54,18),mix(c,W_,.25),'S',2.4)+L(f'M{x-40} 846h-4M{x+40} 846h4','#20262e',8) for x in(400,502))
def belly(c='#f7cf5e'): # подушка в цветочек, примотанная скотчем
    fl=''.join(S(el(x+7*math.cos(a),y+7*math.sin(a),5,5),W_,'S',0)+S(el(x,y,4,4),'#ef6a56','S',0) for x,y in((-46,-28),(0,-20),(44,-30),(-24,26),(26,24),(-58,14),(60,10),(2,4)) for a in(0,1.26,2.51,3.77,5.03))
    return G(item(('pillow',c))+fl,450,592,-3,1.72)+S('M298 572L602 556V580L298 596Z','#b9bfc7','S',2.6)+L('M310 580L590 565',W_,3,.6)
# мяч для фитнеса
def ball_(c='#4fb3a8'):
    s=soft(el(450,1112,230,20),'#1f1a24',.45,8)+S(el(450,884,256,232),c,'L')
    s+=''.join(ln([(450-x,690+abs(k)*6),(450-x*1.16,884+k*4),(450-x,1078)],dk(c,.25),4,.45) for x,k in((-150,1),(-60,0),(60,0),(150,1)))
    return s+soft(el(350,770,60,36),'#ffffff',.5,16)
def weary(r,p,down):
    k=r['look']; c=k['outfit'][1]; sk=sc(k['skin'])
    if not down:
        o=person(k,p,'stand'); i=max(j for j,l in enumerate(o) if l[0]=='front'); return o[:i]+[('static',ball_())]+o[i:]
    arm_=lambda g:S(tube([(450+g*140,560),(450+g*212,660),(450+g*236,800)],(78,64,56)),sk,'L')+S(tube([(450+g*140,556),(450+g*186,618)],(92,84)),c,'L')+G(hand('open',sk),450+g*238,806,180-g*4,g,1)
    tw=S(crv([(-104,-40,1),(-100,-120),(-40,-160),(40,-160),(100,-120),(106,-34,1),(150,60,1),(84,70,1),(92,-40),(0,-74),(-92,-40),(-84,74,1),(-150,64,1)]),'#fffaf0','M')+''.join(L(d,'#4f8fc0',8,.9) for d in('M-142 44L-88 52','M142 40L88 48'))
    f=lambda b:G(face(k,p,b)+tw,450,566,-9)
    return [('body',S(crv([(282,640),(306,540),(380,470),(450,452),(520,470),(594,540),(618,640),(560,700),(340,700)]),c,'L')),('static',ball_()),('front',arm_(-1)+arm_(1)),('head',f(0),f(1),(450,660))]
# бицепс под лупой
def flex(r,p):
    k=r['look']; sk=sc(k['skin']); o=wear(r,p)
    a=S(tube([(560,480),(600,590),(470,610),(374,540)],(70,62,52,46)),sk,'L')
    lens=S(rr(-10,40,20,92,9),'#7a4a2a','S')+S(el(0,0,66,66),'#dff3fa','S',0)+clip(el(0,0,60,60),S(crv([(-90,70,1),(-90,26),(-52,20),(-30,-8),(2,-22),(32,-8),(54,18),(90,24),(90,70,1)]),sk,'M',4)+soft(el(-6,-4,18,8),W_,.6,4)+''.join(L(d,'#f2b134',6) for d in('M0 -34V-50','M-30 -26L-38 -40','M30 -26L38 -40')))
    lens+=f'<path d="{el(0,0,62,62)}" fill="none" stroke="#4a3322" stroke-width="17"/><path d="{el(0,0,62,62)}" fill="none" stroke="#f2b134" stroke-width="10"/>'+L('M-40 -22Q-30 -42 -10 -46',W_,7,.9)
    return o+[('front',a+G(lens,272,408,-42)+G(hand('grip',sk),356,520,-50,-1,1))]
# скакалка
def rope(c='#ef6a56'):
    P=[(118,584),(40,420),(70,160),(250,34),(450,8),(650,34),(830,160),(860,420),(782,584)]
    gh=''.join(ln([(450+(x-450)*q,y+d) for x,y in P],W_,6,.35) for q,d in((.90,46),(.80,92)))
    return gh+ln(P,dk(c),15)+ln(P,c,9)
handle=S(rr(-9,-46,18,70,8),'#3a4658','S'); IT['handle']=lambda c=None:handle
def rope_neck(c='#ef6a56'): 
    P=[(372,690),(360,560),(384,450),(408,424)];Q=[(528,690),(540,560),(516,450),(492,424)]
    return ''.join(ln(p,dk(c),15)+ln(p,c,9)+G(handle,p[0][0],p[0][1]+10,0) for p in(P,Q))
# ---------- комната
def cooler(x):
    return soft(el(x+44,1062,70,12),'#1f1a24',.45,8)+S(rr(x,800,88,258,10),'#f4f1e6','M')+S(rr(x+16,836,56,54,6),'#8b98a3','S')+S(rr(x+24,850,12,18,3),'#5fa3d0','S',2)+S(rr(x+52,850,12,18,3),'#e2574a','S',2)+S(crv([(x+26,802,1),(x+28,780),(x+6,756),(x+6,664),(x+24,648),(x+64,648),(x+82,664),(x+82,756),(x+60,780),(x+62,802,1)]),'#a9dcf0','M')+L(f'M{x+20} 680V742',W_,8,.8)
def kettle(x,y,k,c): return G(shadow_on(4,2,40,8)+L('M-20 -58Q-26 -96 0 -96Q26 -96 20 -58',dk(c),17)+L('M-20 -58Q-26 -96 0 -96Q26 -96 20 -58',mix(c,W_,.15),9)+S(crv([(-26,0),(-40,-30),(-24,-62),(24,-62),(40,-30),(26,0)]),c,'M')+S(el(0,-30,15,15),W_,'S',0),x,y,0,k)
def mats(x): # свёрнутые коврики
    return ''.join(S(rr(x+i*44,846+j,40,210-j,14),c,'M')+S(el(x+i*44+20,852+j,20,11),mix(c,W_,.35),'S',2.4)+S(rr(x+i*44,930,40,14,3),'#fff4d6','S',2) for i,(c,j) in enumerate((('#8a5aa8',0),('#ef6a56',22),('#4f8fc0',-14))))
def wallbars(x): return ''.join(S(rr(x+i*150,560,16,498,4),'#c98f5c','S') for i in(0,1))+''.join(S(rr(x+8,600+j*58,150,14,6),'#e0b07a','S') for j in range(8))
extra=wallbars(630)+mats(296)+kettle(672,1060,.95,'#4f8fc0')+kettle(748,1062,.75,'#8a5aa8')+cooler(986)+S(rr(6,800,74,256,10),'#5a6470','M')+''.join(S(rr(12,y,62,22,5),W_,'S',2.4)+L(f'M18 {y+11}h50',c,5,.8) for y,c in((816,'#ef6a56'),(846,'#4f8fc0'),(876,'#f2b134'),(906,'#ef6a56')))
EP=dict(slug='gym',title='5 people in every gym',noun='people',one='gym buddy',your='your gym',src='Levels: Oxford, CEFR-J, Octanove',phonemes={'tenacious':'tənˈeɪʃəs'},
 room=dict(kind='indoor',wall='#f3d78f',dado='tile',dado_c='#5fa79b',windows=[(-120,300),(900,300)],view='city',floor=('tile','#8f98a8'),rug='#4a5470',lamps=('strip','#ffffff'),
  decor=[('bunting',0,96),('sign',540,182,'NEW YEAR, NEW ME','#e2574a')],extra=extra),end=(0,4,3),
 rounds=[
 dict(w='cautious',lv='C1',easy=[('A2','careful')],m='careful to avoid danger',s="He's cautious. He wears a helmet to lift two pounds.",slot='BR',base='stand',
  look=dict(skin='light',hair=('short','#3a2f30'),glasses=('round','#2f6f8f'),outfit=('polo','#f08a3c','#fbfaf4'),pants='#5b6b8a',shoes='#fbfaf4',shape='long'),
  A=dict(expr='nervous',eyes='open',mouth='flat',fx=[],arms=('hold','chin'),hold=('clipboard',None),look=(-.35,.55)),
  B=dict(expr='scared',arms=('show','shrug'),hold=(mini('#f08ab0'),None),look=(-.8,.3),fxs=['sweatdrops']),sfx=['heartbeat',('gulp',1.0)]),
 dict(w='weary',lv='B2',easy=[('A1','tired')],m='very tired',s="He's weary. He walked all the way from his car.",slot='FL',base='stand',cut=790,
  look=dict(skin='brown',hair=('curly','#2e2224'),beard=('full','#2e2224'),outfit=('tshirt','#8a5aa8'),pants='#3f4a6a',shape='round',build=1.05,extra=[('scarf','#fffaf0')]),
  A=dict(expr='sleepy',eyes='half',brows='sad',look=(0,.3),mouth='frown',arms='rest',tilt=7,head=(4,14)),
  B=dict(expr='sleepy',eyes='half',brows='sad',mouth='tongue',fx=['bags','sweat'],look=(.1,.7),anim='sleep',fxs=[('sweatdrops',dict(y=480))]),sfx=['sigh',('thud',.5)]),
 dict(w='optimistic',lv='B2',easy=[('A1','positive')],m='expecting things to go well',s="He's optimistic. One push-up, and he sees muscles!",slot='BL',base='stand',
  look=dict(skin='fair',hair=('messy','#c9622b'),outfit=('tank','#3f7fc0'),pants='#2f3f5f',shoes='#ef6a56',build=.9,extra=['freckles']),
  A=dict(expr='happy',arms=('hip','show'),hold=(None,mini('#f2b134')),look=(.6,-.1)),
  B=dict(expr='excited',arms=('up_fist','none'),tilt=-6,fxs=[('sparkle',dict(pts=((120,250),(330,120),(770,300))))]),sfx=[('harp',0),('ding',.9)]),
 dict(w='tenacious',lv='C2',easy=[('B1','determined')],m='never giving up easily',s="She's tenacious. She's been holding it since Monday.",slot='BC',base='stand',
  look=dict(skin='dark',hair=('ponytail','#2a1c20'),outfit=('tank','#e0457b'),pants='#3a3560',shoes='#f2b134',fem=1,extra=[('headband','#f2b134'),'studs']),
  A=dict(expr='determined',arms='down',hold=(G(barbell(),142,4),None),legs='wide'),
  B=dict(expr='determined',mouth='teeth',fx=['redface','sweat'],arms='press',hold=(G(barbell(),210,0),None),legs='wide',anim='shake',fxs=['sweatdrops']),sfx=['growl',('creak',.6)]),
 dict(w='agile',lv='C2',easy=[('A1','quick')],m='able to move quickly and easily',s="She's agile. She's eighty-two years old!",slot='FR',base='stand',
  look=dict(skin='olive',hair=('bun','#d6d3dc'),glasses=('round','#8a4a6a'),outfit=('hoodie','#3f9a68'),pants='#2f7a52',shoes='#ef6a56',fem=1,extra=['wrinkles',('earrings','#f2b134')],shape='round'),
  A=dict(expr='happy',arms=('up_open','hip'),tilt=-8,legs='walk'),
  B=dict(expr='joy',arms='skip',hold=('handle','handle'),legs='jump',anim='jump',fxs=[('confetti',dict(n=14,fall=10))]),sfx=[('whip',0),('whip',.35),('whip',.7),('ding',1.0)]),
 ])
_R={r['w']:r for r in EP['rounds']}
def _lay(w,p,fn=wear,**k): r=_R[w]; r[p]['layers']=(lambda q:lambda:fn(r,q,**k))(dict(r[p]))
_lay('cautious','A',bodyx=pads()); _lay('cautious','B',hat=helmet(),bodyx=pads()+belly())
_lay('weary','A',weary,down=0); _lay('weary','B',weary,down=1)
_lay('optimistic','B',flex)
_lay('agile','A',bodyx=rope_neck()); _lay('agile','B',behind=rope())
