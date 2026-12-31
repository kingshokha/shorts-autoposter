"""Эффекты поверх персонажа во время ответа. В серии: fx=['zzz'] или [('hearts',dict(x=450,y=200))]. Любой предмет из kit.IT можно пустить частицей:
('rise',dict(sp='phone')), ('burst',dict(sp=['burger','pizza'])), ('fall',...), ('orbit',...), ('pulse',...). Координаты — как у спрайта персонажа."""
import math,random
from lib import *
import kit
drop='#7a4524'; W_='#ffffff'; TX=lambda t,c='#fffdf6',o='#3f5f86',s=110:f'<text x="0" y="{s*.34:.0f}" font-family="Atk" font-weight="800" font-size="{s}" text-anchor="middle" fill="{c}" stroke="{o}" stroke-width="16" paint-order="stroke" stroke-linejoin="round">{t}</text>'
heart=lambda c:S(crv([(0,34,1),(-38,-4),(-30,-34),(-6,-28),(0,-14,1),(6,-28),(30,-34),(38,-4)]),c,'S')
SP=dict(z=TX('Z'),q=TX('?','#ffd45e','#7a4a14'),ex=TX('!','#ff7a5e','#7a1f14'),heart=heart('#e8504a'),heart2=heart('#f08aa0'),broken=heart('#8f9aa8')+L('M4 -20L-8 -4L8 8L-2 26','#fffdf6',6),
 note=L('M-12 30V-34L30 -46V18','#3f4f86',9)+S(el(-24,32,16,12),'#3f4f86','S')+S(el(18,20,16,12),'#3f4f86','S'),note2=L('M10 30V-40Q30 -30 32 -8','#8a4a9a',9)+S(el(-4,32,17,13),'#8a4a9a','S'),
 star=S('M0 -46Q7 -9 40 0Q7 9 0 46Q-7 9 -40 0Q-7 -9 0 -46Z','#ffd45e','S',3),star5=S('M0 -34L10 -10L35 -10L15 6L22 32L0 16L-22 32L-15 6L-35 -10L-10 -10Z','#f7c12e','S'),
 steam=soft(el(0,-6,34,30),'#ffffff',.9,8)+soft(el(26,4,24,20),'#ffffff',.8,8)+soft(el(-26,6,24,18),'#ffffff',.8,8),
 sweat=S(crv([(0,-22,1),(13,5),(0,18),(-13,5)]),'#a9dcf0','S',2.6,'#4f8fae'),wdrop=S(crv([(0,-20,1),(12,4),(0,16),(-12,4)]),'#8fcbe6','S',2.4,'#4f8fae'),cdrop=S(crv([(0,-20,1),(12,4),(0,16),(-12,4)]),drop,'S',2.4),
 splash=S(crv([(-6,0),(-30,-34),(-22,-70),(-44,-104),(-20,-96),(-8,-126),(4,-90),(24,-118),(20,-76),(46,-70),(24,-40),(8,0)]),drop,'S',3)+S(el(-58,-122,9,12),drop,'S',2.4)+S(el(12,-150,8,11),drop,'S',2.4)+S(el(58,-98,7,9),drop,'S',2.4)+L('M-16 -40Q-12 -66 -16 -84','#c08a5e',5,.8),
 lid=S(rr(-27,-6,54,13,5),'#3a2a26','S',2.4)+S(rr(-21,-15,42,11,4),'#3a2a26','S',2.4),cupo=S('M-24 -76H24L17 0H-17Z','#fffaf0','S')+S('M-22.5 -56H22.5L19 -20H-19Z','#c98b52','S',2.4)+S(el(0,-76,24,7),'#5a2e16','S',2.6),
 sheet=sheet(90,116,hd='#d9654f'),sheet2=S(crv([(-46,-52),(0,-62),(46,-46),(44,50),(0,40),(-46,58)]),'#fffdf7','S',2.6,'#8d8076')+''.join(ln([(-32,-30+i*17),(0,-37+i*17),(32,-27+i*17)],'#9aa3ad',3,.75) for i in range(5)),
 bill=S(rr(-46,-25,92,50,5),'#7fb37a','S')+S(el(0,0,14,14),'#cfe6c8','S',2)+f'<text x="0" y="9" font-family="Atk" font-weight="800" font-size="24" fill="#2f5a38" text-anchor="middle">$</text>',coin=S(el(0,0,20,20),'#f1c94c','S')+f'<text x="0" y="10" font-family="Atk" font-weight="800" font-size="28" fill="#7a5a14" text-anchor="middle">$</text>',
 ring=''.join(L(f'M{g*50} -14Q{g*62} 0 {g*50} 14M{g*66} -24Q{g*84} 0 {g*66} 24','#c2413b',7) for g in(-1,1)),anger=''.join(G(L('M10 -34Q10 -10 34 -10','#d8412f',9),0,0,a) for a in(0,90,180,270)),
 huh=''.join(L(d,'#f2b134',9) for d in('M-26 -10L-40 -44','M0 -18V-56','M26 -10L40 -44')),bolt=S('M10 -60L-26 8H-2L-14 60L30 -14H4L22 -60Z','#ffd45e','S'),
 fly=S(el(0,0,11,8),'#3a3436','S',2)+S(el(-7,-9,9,6),'#cfe0e8','S',1.6)+S(el(8,-9,9,6),'#cfe0e8','S',1.6),cloud=S(crv([(-70,24,1),(-84,0),(-62,-26),(-34,-24),(-14,-50),(22,-46),(38,-20),(70,-22),(84,4),(68,24,1)]),'#7d8796','L'),
 crumb=S(crv([(-8,-4),(2,-9),(9,0),(2,8),(-7,6)]),'#d9a066','S',2),leaf=S(crv([(0,-26,1),(15,-4),(0,26,1),(-15,-4)]),'#d98a3a','S',2.4)+L('M0 -20V26',dk('#d98a3a'),2.4,.5),petal=S(crv([(0,-18,1),(12,0),(0,16),(-12,0)]),'#f5a9b8','S',2.2),snow=soft(el(0,0,12,12),'#ffffff',.95,2),bubble=S(el(0,0,24,24),'#d6f0f8','S',2.4,'#7fb0c4')+L('M-12 -8Q-8 -16 0 -17',W_,4,.9),
 dust=soft(el(0,0,34,24),'#d9c7a8',.75,8),smoke=soft(el(0,0,36,30),'#6b6b74',.6,8),fire=S(crv([(0,-60,1),(20,-22),(32,4),(18,34),(0,40),(-18,34),(-32,4),(-12,-20)]),'#f2792e','S')+S(crv([(0,-22,1),(14,8),(0,32),(-14,8)]),'#ffd45e','S',0),
 blah=S(crv([(-70,-40),(0,-56),(70,-40),(78,0),(60,34),(-10,42),(-40,74,1),(-38,40),(-72,24),(-80,-8)]),'#fffdf8','M',3.4,'#5a4a42')+f'<text x="0" y="12" font-family="Atk" font-weight="800" font-size="44" fill="#2b2430" text-anchor="middle">blah</text>',
 haha=TX('HA','#ffd45e','#a8442a',84),mm_=TX('mmm','#ffd45e','#8a4a1a',64),lol=TX('LOL','#ffd45e','#a8442a',70),dots=''.join(S(el(x,0,13,13),'#fffdf8','S',3,'#5a4a42') for x in(-38,0,38)),
 bulb=soft(el(0,-20,60,60),'#ffe27a',.7,16)+S(crv([(-16,24,1),(-34,-12),(-26,-50),(0,-64),(26,-50),(34,-12),(16,24,1)]),'#ffe27a','M')+S(rr(-15,24,30,22,5),'#aab2ba','S'),wifi=''.join(L(f'M{-r} {-r*.55}Q0 {-r*1.25} {r} {-r*.55}','#5a4a42',9) for r in(18,36,54))+S(el(0,6,8,8),'#5a4a42','S',0),
 trophy=kit.item('trophy'))
for i,c in enumerate(('#ef6a56','#f2b134','#4f9fa8','#8a5aa8','#6fae6a','#f2a0a8')): SP[f'conf{i}']=L('M-20 0q7 -12 14 0t14 0t14 0',c,7) if i in(2,5) else S(rr(-13,-7,26,14,2),c,None,0) if i%2 else S(el(0,0,9,9),c,None,0)
SP['qb']=S(el(0,0,40,40),'#f2b134','M',0)+'<text x="0" y="20" font-family="Atk" font-weight="800" font-size="58" text-anchor="middle" fill="#17171a">?</text>'
CONF=[f'conf{i}' for i in range(6)]
P=dict( # имя -> (вид, параметры)
 zzz=('rise',dict(sp='z',x=575,y=440,dx=150,h=250,n=3,per=2.7,s=(.28,.8))),hearts=('rise',dict(sp=['heart','heart2'],x=450,y=330,w=360,h=300,n=7,per=2.2,s=(.4,1.0))),music=('rise',dict(sp=['note','note2'],x=600,y=380,w=120,dx=90,h=290,n=5,per=2.3,s=(.45,.95))),
 steam=('rise',dict(sp='steam',x=450,y=190,w=260,h=150,n=8,per=1.0,s=(.5,1.3))),smoke=('rise',dict(sp='smoke',x=450,y=170,w=200,h=200,n=8,per=1.4,s=(.5,1.4))),bubbles=('rise',dict(sp='bubble',x=450,y=560,w=560,h=460,n=10,per=2.6,s=(.4,1.1))),question=('rise',dict(sp='q',x=450,y=150,w=360,h=120,n=4,per=1.9,s=(.4,.85))),
 dots=('pulse',dict(sp='dots',x=600,y=120,rate=5,s=.8)),confetti=('burst',dict(sp=CONF,n=26,fall=20)),money=('burst',dict(sp=['bill','bill','coin'],n=12,fall=12,s=(.7,1.0))),snacks=('burst',dict(sp=['burger','pizza','sandwich','popcorn'],n=8,fall=6,s=(.55,.8))),crumbs=('burst',dict(sp='crumb',n=9,fall=0,x=450,y=370,pw=.45,s=(.8,1.4),loop=1.0)),
 leaves=('fall',dict(sp='leaf',n=12)),petals=('fall',dict(sp='petal',n=16)),snow=('fall',dict(sp='snow',n=22)),sheets=('fly',dict(sp=['sheet','sheet2','sheet2'],n=7)),books=('fly',dict(sp='book',n=4)),
 anger=('pulse',dict(sp='anger',x=662,y=190,rate=12,s=.62)),sparkle=('twinkle',dict(sp='star',pts=((150,330),(566,90),(770,330)))),huh=('pulse',dict(sp='huh',x=352,y=118,rate=9,s=.95,r=-24)),exclaim=('pulse',dict(sp='ex',x=636,y=140,rate=10,s=.95,r=12)),idea=('pulse',dict(sp='bulb',x=450,y=40,rate=5,s=1.0)),lightning=('pulse',dict(sp='bolt',x=640,y=130,rate=14,s=.9)),
 dizzy=('orbit',dict(sp='star5',n=5,x=450,y=130,rx=170,ry=42,v=2.6,s=.62)),flies=('orbit',dict(sp='fly',n=4,x=450,y=210,rx=210,ry=110,v=2.2,s=1.1,wob=1)),
 sweatdrops=('spray',dict(sp='sweat',n=8,x=450,y=210,s=(.5,.8))),tearsplash=('spray',dict(sp='wdrop',n=12,x=450,y=300,s=(.6,.9))),rain=('rain',dict(x=450,y=70)),coffee=('coffee',{}),ring=('ring',dict(x=556,y=648)),blah=('rise',dict(sp='blah',x=640,y=330,w=60,dx=70,h=240,n=3,per=1.9,s=(.5,.95))),haha=('rise',dict(sp='haha',x=450,y=230,w=440,h=190,n=5,per=1.6,s=(.5,.95))),fire=('rise',dict(sp='fire',x=450,y=190,w=230,h=70,n=9,per=.6,s=(.5,1.0))),broken=('rise',dict(sp='broken',x=560,y=330,w=60,dx=60,h=230,n=3,per=2.4,s=(.5,.95))),dust=('burst',dict(sp='dust',n=10,fall=0,x=450,y=1080,pw=.35,s=(.8,1.5),loop=1.2)))
def norm(f):
    n,o=(f,{}) if isinstance(f,str) else f; k,b=P[n] if n in P else (n,{}); o={**b,**o}; sp=o.get('sp',[]); o['sp']=[sp] if isinstance(sp,str) else list(sp); return k,o
def need(fs):
    s=set()
    for f in fs:
        k,o=norm(f); s|=set(o['sp']); s|=dict(coffee={'splash','coffee','cupo','lid','cdrop'},ring={'ring'},rain={'cloud','wdrop'}).get(k,set())
    return s
def sprite(n,extra={}):
    return extra[n] if n in extra else SP[n] if n in SP else kit.item(n)
cl=lambda u:min(1,max(0,u)); back=lambda u,s=1.6:1+(cl(u)-1)**2*((s+1)*(cl(u)-1)+s)
def run(D,f,t,x):
    """D(name,x,y,s,r,al,sy)"""
    k,o=norm(f); a=cl(x/.12); sp=o['sp']; X,Y=o.get('x',450),o.get('y',200); lo,hi=o['s'] if isinstance(o.get('s'),tuple) else (o.get('s',1),)*2; n=o.get('n',6)
    if k=='rise':
        for i in range(n):
            v=x/o['per']-i/n
            if v<0: continue
            p=v%1; rn=random.Random(i*31+int(v)*7); D(sp[(i+int(v))%len(sp)],X+rn.uniform(-.5,.5)*o.get('w',0)+o.get('dx',0)*p+16*math.sin(p*7+i),Y-o['h']*p,lo+(hi-lo)*p,12*math.sin(p*6+i),a*(math.sin(math.pi*p)**.6 if p<.98 else 0))
    elif k=='burst':
        n2=n+o.get('fall',0); lp=o.get('loop'); xx=x%lp if lp else x
        for i in range(n2):
            rn=random.Random(i+(int(x/lp)*97 if lp else 0)); per=rn.uniform(1.9,2.9); s=rn.uniform(lo,hi) if hi>lo else rn.uniform(.9,1.5)*lo
            if i<n and xx<1.3: an=rn.uniform(-2.9,-.25); q=rn.uniform(520,900)*o.get('pw',1); px=X+math.cos(an)*q*xx*(1-.25*xx); py=(o.get('y',560))+math.sin(an)*q*xx*1.25+620*o.get('pw',1)*xx*xx; al=a*cl((1.3-xx)*4); r=xx*rn.uniform(-500,500)
            else:
                if not o.get('fall'): continue
                y_=x-(1.0 if i<n else .35)-rn.uniform(0,.9)
                if y_<0: continue
                p=(y_/per)%1; px=rn.uniform(60,840)+26*math.sin(p*9+i); py=20+700*p; al=cl(p*6)*cl((1-p)*4); r=y_*rn.uniform(-240,240)
            D(sp[i%len(sp)],px,py,s,r,al,s*(.35+.65*abs(math.cos(t*5+i))) if sp[0][:4] in('conf','bill') else None)
    elif k=='fall':
        for i in range(n): rn=random.Random(i); per=rn.uniform(2.2,3.6); p=(x/per+rn.random())%1; s=rn.uniform(.7,1.3); D(sp[i%len(sp)],rn.uniform(40,860)+40*math.sin(p*7+i),-20+740*p,s,p*rn.uniform(-200,200),a*cl(p*6)*cl((1-p)*4))
    elif k=='fly':
        for i in range(n):
            v=x/1.75-i/n
            if v<0: continue
            p=v%1; g=1 if i%2 else -1; rn=random.Random(i*7+int(v)*13); D(sp[i%len(sp)],(690 if g>0 else 208)+g*(-20+rn.uniform(40,130)*p)+18*math.sin(p*9+i),430-(rn.uniform(760,980)*p-880*p*p),.62,rn.uniform(-40,40)+p*rn.uniform(-190,190),a*cl((1-p)*5)*cl(p*9),.62*(.55+.45*abs(math.cos(p*8+i))))
    elif k=='pulse': D(sp[0],X,Y,lo*back(x/.25)*(1+.13*math.sin(x*o.get('rate',10))),o.get('r',0)+5*math.sin(x*8),a)
    elif k=='twinkle':
        for i,(px,py) in enumerate(o['pts']): p=(x*.8+i*.37)%1; D(sp[0],px,py,.8*math.sin(math.pi*p)**1.5,p*60,a)
    elif k=='orbit':
        for i in range(n): u=x*o['v']+i*6.283/n; w=30*math.sin(x*7+i*2) if o.get('wob') else 0; D(sp[i%len(sp)],X+o['rx']*math.cos(u)+w,Y+o['ry']*math.sin(u)+w*.6,lo*(1+.2*math.sin(u)),20*math.sin(u),a)
    elif k=='spray':
        for i in range(n):
            v=x/.8-i/n
            if v<0: continue
            p=v%1; g=1 if i%2 else -1; rn=random.Random(i+int(v)*11); D(sp[0],X+g*(95+rn.uniform(60,150)*p),Y+rn.uniform(-60,40)-120*p+190*p*p,rn.uniform(lo,hi),g*(30+90*p),a*cl((1-p)*4))
    elif k=='rain':
        D('cloud',X+10*math.sin(x*2),Y,1.5*back(x/.3),0,a)
        for i in range(12): p=(x*1.7+i*.37)%1; D('wdrop',X-100+i*18,Y+36+250*p,.7,0,a*cl((1-p)*4)*cl(p*8))
    elif k=='ring': j=int(t*20)%2; D('ring',X+(3 if j else -3),Y,.92+.08*j,0,a)
    elif k=='coffee':
        q=back(x/.42)
        for m,x1,y1,r,s,ph in(('splash',292,214,-46,1.0,0),('coffee',262,190,-52,1.0,0),('splash',650,160,40,.9,2),('coffee',668,184,44,1.0,1),('cupo',356,110,-150,.95,2.2),('cdrop',318,196,190,1.1,.5),('cdrop',560,120,20,1.0,3),('lid',566,176,25,.9,.8),('cdrop',742,118,30,1.1,4)): D(m,492+(x1-492)*q,520+(y1-520)*q+7*math.sin(t*3.1+ph),s*min(1,.4+q*.6),r*q+7*math.sin(t*2.6+ph),a)
