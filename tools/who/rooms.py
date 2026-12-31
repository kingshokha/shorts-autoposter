"""Фон 1080x1920 (рисуется с запасом 300 px). room(cfg) -> svg.
cfg = dict(kind='indoor'|'outdoor'|'plane', wall, dado, dado_c, floor=('wood'|'tile'|'carpet',цвет), rug=цвет|None, windows=[(x,ширина)], view='city'|'hills'|'night'|'sea'|'sky',
 lamps=('dome'|'globe'|'strip'|None,цвет), back=[('credenza',x,ширина,цвет) ...], decor=[('poster',x,y,текст,цвет) ...], extra=svg)
Карточка с вопросом закрывает x 110..970, y 288..604; задний ряд людей — x~190/540/886, y 700..1200; передний — x~288/792, y 1170..1800. Поэтому предметы ставьте на y 640..1060 между людьми и по краям."""
from lib import *
import random
X0,X1,Y0,Y1=-300,1380,-300,2220
def leafs(cx,cy,n,R,c,seed,w=26):
    q=random.Random(seed); o=''
    for i in range(n):
        a=-math.pi*(.04+.92*(i+.5)/n)+q.uniform(-.1,.1); l=R*q.uniform(.75,1.08); ex,ey=cx+l*math.cos(a),cy+l*math.sin(a)*1.05; mx,my=cx+l*.5*math.cos(a)-8*math.cos(a),cy+l*.62*math.sin(a)-8
        o+=S(tube([(cx,cy),(mx,my),(ex,ey)],(7,w,4)),mix(c,q.choice(('#ffffff','#1c4030','#ffe9a0')),q.uniform(.04,.2)),'S',2.4)+ln([(cx,cy),(mx,my),(ex,ey)],dk(c,.35),2,.5)
    return o
def cloud(cx,cy,k,o=.85): return ''.join(soft(el(cx+dx*k,cy+dy*k,rx*k,ry*k),'#fff6ea',o,8) for dx,dy,rx,ry in((-34,8,40,15),(10,-4,44,22),(50,9,36,13)))
SKY=dict(city=('#7fa9d6','#ffdcb8'),hills=('#86b8e0','#f4e6c8'),night=('#1f2f57','#5a5f94'),sea=('#7fb8de','#e8f0e4'),sky=('#6fa8dc','#dbeaf2'))
def grad(id,a,b,m=None): return f'<defs><linearGradient id="{id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{a}"/><stop offset=".55" stop-color="{mix(a,b,.5)}"/><stop offset="1" stop-color="{b}"/></linearGradient></defs>'
def view(v,x,y,W,H,seed=9):
    s=f'<rect x="{x}" y="{y}" width="{W}" height="{H}" fill="url(#sky)"/>'; r=random.Random(int(x)+seed)
    if v!='night': s+=cloud(x+W*.3,y+H*.19,1)+cloud(x+W*.78,y+H*.35,.8)+(cloud(x+W*.2,y+H*.5,.6) if W>200 else '')
    else: s+=''.join(f'<circle cx="{r.uniform(x,x+W):.0f}" cy="{r.uniform(y,y+H*.6):.0f}" r="{r.uniform(1.4,3):.1f}" fill="#fff" opacity=".8"/>' for _ in range(int(W/9)))+soft(el(x+W*.72,y+H*.2,26,26),'#fff3c8',.95,2)
    if v in('city','night'):
        for col,lo,hi,step in ((('#a9bcd0',.31,.62,52),('#7e98b5',.19,.46,64),('#5f7c9c',.1,.29,74)) if v=='city' else (('#3f4a7a',.31,.62,52),('#313a64',.19,.46,64),('#252d50',.1,.29,74))):
            xx=x-20
            while xx<x+W+10:
                bw=r.randint(step-16,step+10); bh=H*r.uniform(lo,hi); by=y+H-bh; s+=S(f'M{xx} {by:.0f}H{xx+bw}V{y+H+6}H{xx}Z',col,'S',2,dk(col,.18))
                for wy in range(int(by)+14,int(y+H)-8,20):
                    for wx in range(int(xx)+9,int(xx+bw)-9,14):
                        if r.random()<.55: s+=f'<rect x="{wx}" y="{wy}" width="6" height="9" fill="{"#ffe2a0" if r.random()<(.45 if v=="city" else .8) else mix(col,"#ffffff",.3)}" opacity=".8"/>'
                xx+=bw+r.randint(-4,8)
    if v=='hills':
        for col,h,k in(('#a9c7b0',.42,70),('#86ad7e',.3,46),('#6b9660',.17,28)): s+=S(crv([(x-60,y+H+20,1),(x-60,y+H*(1-h)),(x+W*.25,y+H*(1-h)-k),(x+W*.55,y+H*(1-h)+k*.4),(x+W*.85,y+H*(1-h)-k*.7),(x+W+60,y+H*(1-h)),(x+W+60,y+H+20,1)]),col,'M',2.4)
    if v=='sea': s+=S(f'M{x-10} {y+H*.62}H{x+W+10}V{y+H+10}H{x-10}Z','#5fa3bd','M',2)+''.join(ln([(a,b),(a+18,b-4),(a+36,b)],'#dff1f4',3,.6) for a,b in((r.uniform(x,x+W),r.uniform(y+H*.66,y+H)) for _ in range(int(W/14))))
    return s
def window(x,W,v,y=228,H=480,fr='#fbf2e0'):
    e=dk(fr,.3); o=S(f'M{x-26} {y-26}H{x+W+26}V{y+H+18}H{x-26}Z',fr,'M',3,e)+clip(f'M{x} {y}H{x+W}V{y+H}H{x}Z',view(v,x,y,W,H)+f'<path d="M{x-40} {y+H}L{x+W*.55} {y}H{x+W*.75}L{x+100} {y+H}Z" fill="#fff" opacity=".13"/>')
    o+=S(f'M{x+W/2-7} {y}h14v{H}h-14Z',fr,'S',2.2,e)+''.join(S(f'M{x} {y+H*k-6}h{W}v12h{-W}Z',fr,'S',2.2,e) for k in(.34,.67))
    return o+f'<path d="M{x} {y}H{x+W}V{y+H}H{x}Z" fill="none" stroke="{e}" stroke-width="3"/>'+S(f'M{x-40} {y+H+14}H{x+W+40}V{y+H+38}H{x-40}Z',mix(fr,'#ffffff',.3),'S',2.6,e)
def floor(kind,c,y=1040):
    r=random.Random(5); s=f'<rect x="{X0}" y="{y}" width="1680" height="{Y1-y}" fill="{c}"/>'
    if kind=='wood':
        yy=y+22
        while yy<Y1:
            h=16+(yy-y)*.05; s+=L(f'M{X0} {yy+h}H{X1}',dk(c,.32),2.4,.5); x=X0+r.randint(0,300)
            while x<X1: s+=L(f'M{x} {yy}v{h}',dk(c,.32),2.4,.5)+f'<rect x="{x}" y="{yy+1}" width="{r.randint(150,330)}" height="{h-2}" fill="{r.choice([mix(c,"#fff0d0",.3),mix(c,"#8a4a20",.18),mix(c,"#fff0d0",.12)])}" opacity=".4"/>'; x+=r.randint(230,420)
            yy+=h
    if kind=='tile':
        rows=[y+22]; h=26
        while rows[-1]<Y1: rows.append(rows[-1]+h); h*=1.13
        for j,(a,b) in enumerate(zip(rows,rows[1:])):
            for i in range(-14,15):
                f=lambda q,Y:540+q*(60+(Y-y)*.17)
                if (i+j)%2: s+=f'<path d="M{f(i,a):.0f} {a:.0f}L{f(i+1,a):.0f} {a:.0f}L{f(i+1,b):.0f} {b:.0f}L{f(i,b):.0f} {b:.0f}Z" fill="{mix(c,"#3a2a30",.16)}"/>'
            s+=L(f'M{X0} {a:.0f}H{X1}',dk(c,.25),2,.4)
    if kind=='carpet':
        for i in range(900): a,b=r.uniform(X0,X1),r.uniform(y+20,Y1); s+=L(f'M{a:.0f} {b:.0f}l{r.uniform(10,26):.0f} {r.uniform(-3,3):.0f}',mix(c,r.choice(('#ffffff','#1d2a3a')),.3),2.4,.28)
    return s
def rug(c):
    r=random.Random(3); s=soft('M-210 1216H1290L1340 1916H-260Z','#3a2020',.4,8)+S('M-190 1212H1270L1330 1900H-250Z',c,'L',4)+'<path d="M-160 1236H1240L1296 1876H-216Z" fill="none" stroke="#f3e6cc" stroke-width="6" opacity=".5"/>'
    return s+''.join(L(f'M{r.uniform(-180,1260):.0f} {r.uniform(1230,1880):.0f}l{r.uniform(10,26):.0f} {r.uniform(-3,3):.0f}',mix(c,r.choice(('#ffffff','#1d3a3a')),.35),2.4,.28) for _ in range(420))
def lamp(kind,c,x,y=0):
    g=soft(el(x,190+y,190,150),'#fff1c0',.8,30)
    if kind=='strip': return soft(el(x,120,260,60),'#fff6dc',.9,30)+S(rr(x-170,70,340,34,10),'#f4f1e6','M',3,'#b9ad98')+f'<rect x="{x-156}" y="88" width="312" height="10" fill="#fffdf0"/>'
    s=g+L(f'M{x} -300V{70+y}','#4a3a34',5)+S(rr(x-12,62+y,24,26,6),'#4a3a34','S',2)
    if kind=='globe': return s+S(el(x,136+y,54,54),c,'M',3,dk(c,.4))+soft(el(x-14,122+y,24,22),'#ffffff',.8,8)
    return s+S(crv([(x-14,84+y),(x+14,84+y),(x+62,120+y),(x+88,172+y,1),(x-88,172+y,1),(x-62,120+y)]),c,'M')+S(el(x,172+y,88,13),'#fff3c8','S',3,dk(c))+soft(el(x,186+y,62,34),'#fffbe6',.95,8)
# ---- предметы у задней стены (стоят на y=1056)
def books(x,y,n,seed=1,hh=84):
    r=random.Random(seed); s=''
    for i in range(n): c=r.choice(('#d9654f','#4f8f8a','#e8b04a','#5b7fae','#8a5aa8','#6f9a6a','#fbf2e0')); w=r.randint(14,24); h=r.randint(int(hh*.72),hh); s+=S(f'M{x} {y-h}h{w}v{h}h{-w}Z',c,'S',2.4)+L(f'M{x+3} {y-h+12}h{w-6}','#fff4d6',3,.7); x+=w+1
    return s
def b_credenza(x,w,c='#b97f4e'):
    n=max(2,round(w/155)); q=(w-24)/n; s=soft(el(x+w/2,1062,w*.6,16),'#3d1a18',.45,8)+S(rr(x,852,w,204,8),c,'L')+S(f'M{x-16} 838H{x+w+16}V862H{x-16}Z',mix(c,'#ffffff',.18),'S')
    return s+''.join(S(rr(x+12+i*q+4,876,q-8,166,5),mix(c,'#ffffff',.08),'M',2.8)+S(el(x+12+i*q+(q-22 if i%2==0 else 22),960,6,6),'#e9c98a','S',2) for i in range(n))
def b_bookcase(x,w,c='#9a6a44'):
    s=soft(el(x+w/2,1062,w*.6,14),'#3d1a18',.45,8)+S(rr(x,560,w,498,8),c,'L')
    for i in range(4): y=580+i*118; s+=S(rr(x+14,y,w-28,104,3),mix(c,'#2a1512',.5),'S',2)+books(x+20,y+102,int((w-50)/21),int(x)+i)
    return s
def b_plant(x,w=0,c='#5f9160'): return soft(el(x,1066,80,14),'#3d1a18',.4,8)+leafs(x,930,13,190,c,int(x)%7+2,36)+S(crv([(x-60,926,1),(x+60,926,1),(x+42,1060),(x,1066),(x-42,1060)]),'#efe6d6','M')
def b_sofa(x,w,c='#c2705a'): return soft(el(x+w/2,1064,w*.6,16),'#3d1a18',.45,8)+S(rr(x,790,w,240,50),c,'L')+S(rr(x+20,900,w-40,130,26),mix(c,'#ffffff',.1),'L')+S(rr(x-26,860,64,186,30),c,'M')+S(rr(x+w-38,860,64,186,30),c,'M')
def b_counter(x,w,c='#4f8f8a'):
    n=max(2,round(w/170)); q=(w-30)/n; return soft(el(x+w/2,1064,w*.55,14),'#3d1a18',.45,8)+S(rr(x,846,w,212,8),c,'L')+S(rr(x-18,820,w+36,34,10),'#ecd9b8','M')+''.join(S(rr(x+19+i*q,872,q-8,170,8),mix(c,'#ffffff',.12),'M',2.6) for i in range(n))
def b_lockers(x,w,c='#5b8fae'):
    n=max(2,round(w/92)); q=w/n; return soft(el(x+w/2,1062,w*.55,14),'#3d1a18',.45,8)+''.join(S(rr(x+i*q,600,q,456,5),c if i%2 else mix(c,'#ffffff',.12),'M')+''.join(L(f'M{x+i*q+q*.25} {640+j*14}h{q*.5}',dk(c,.4),4,.6) for j in range(4))+S(rr(x+i*q+q*.7,820,8,34,4),'#e9e4d6','S',2) for i in range(n))
def b_fridge(x,w=150,c='#dfe8ea'): return soft(el(x+w/2,1064,w*.6,14),'#3d1a18',.45,8)+S(rr(x,600,w,458,18),c,'L')+L(f'M{x} 770H{x+w}',dk(c,.4),4)+S(rr(x+16,690,12,60,6),'#8b98a3','S')+S(rr(x+16,800,12,110,6),'#8b98a3','S')
def b_piano(x,w=300,c='#4a2f2a'): return soft(el(x+w/2,1064,w*.6,14),'#3d1a18',.45,8)+S(rr(x,760,w,296,8),c,'L')+S(rr(x-14,890,w+28,40,6),mix(c,'#ffffff',.12),'M')+f'<rect x="{x+6}" y="894" width="{w-12}" height="18" fill="#fffdf4"/>'+''.join(f'<rect x="{x+12+i*18}" y="894" width="8" height="11" fill="#1c1412"/>' for i in range(int((w-20)/18)))
def b_treadmill(x,w=200,c='#4a5560'): return soft(el(x+w/2,1064,w*.6,12),'#3d1a18',.45,8)+S(rr(x,1024,w,34,10),c,'M')+L(f'M{x+w-30} 1024L{x+w-6} 800',c,14)+S(rr(x+w-60,770,90,54,10),c,'M')+S(rr(x+w-48,780,62,30,5),'#8fd0e6','S',2)
def b_rack(x,w=260,c='#5a6470'): return soft(el(x+w/2,1064,w*.6,12),'#3d1a18',.45,8)+S(rr(x,780,16,278,4),c,'S')+S(rr(x+w-16,780,16,278,4),c,'S')+''.join(S(rr(x,830+j*84,w,14,4),c,'S')+''.join(S(rr(x+24+i*62,802+j*84,16,30,4),q,'S')+S(rr(x+54+i*62,802+j*84,16,30,4),q,'S')+L(f'M{x+38+i*62} {817+j*84}h20','#c9ced4',7) for i,q in enumerate(('#c2413b','#4f8f8a','#e8b04a')[:max(1,int((w-30)/62))])) for j in range(3))
def b_shelves(x,w,c='#e8dcc4'): # магазинные полки с товарами
    r=random.Random(int(x)); s=soft(el(x+w/2,1064,w*.55,14),'#3d1a18',.45,8)+S(rr(x,620,w,438,6),c,'L')
    for j in range(4):
        y=720+j*102; s+=S(f'M{x+6} {y}h{w-12}v14h{12-w}Z',mix(c,'#6b4a2a',.25),'S',2); xx=x+16
        while xx<x+w-34: k=r.randint(24,40); h=r.randint(38,74); q=r.choice(('#d9654f','#e8b04a','#6f9a6a','#5b7fae','#f2a0a8','#fffaf0','#8a5aa8')); s+=S(rr(xx,y-h,k,h,r.choice((4,12))),q,'S',2.4)+S(rr(xx+4,y-h*.62,k-8,h*.3,2),'#fffaf0','S',0); xx+=k+5
    return s
BACK=dict(credenza=b_credenza,bookcase=b_bookcase,plant=b_plant,sofa=b_sofa,counter=b_counter,lockers=b_lockers,fridge=b_fridge,piano=b_piano,treadmill=b_treadmill,rack=b_rack,shelves=b_shelves)
# ---- на стене
def _t(t,x,y,s,c): return f'<text x="{x}" y="{y}" font-family="Atk" font-weight="800" font-size="{s}" fill="{c}" text-anchor="middle">{t}</text>'
def d_poster(x,y,t='',c='#ef6a56'): return S(rr(x-70,y,140,176,5),'#fdf6e8','M')+S(rr(x-58,y+12,116,110,3),c,'M',2)+S(el(x,y+66,30,30),'#fff0c0','S')+_t(t,x,y+156,24,'#3a2a26')
def d_clock(x,y,t='',c='#fdf6e8'): return S(el(x,y,52,52),'#5a4038','M')+S(el(x,y,41,41),c,'S')+L(f'M{x} {y}V{y-27}M{x} {y}L{x+18} {y+9}','#2b1614',5)
def d_frame(x,y,t='',c='#7fa3a8'): return S(rr(x-80,y,160,124,5),'#a8743f','M')+clip(rr(x-66,y+14,132,96,2),view('hills',x-66,y+14,132,96).replace('url(#sky)',c))
def d_shelf(x,y,t='',c='#a8743f'): return books(x-80,y,6,int(x),70)+S(el(x+62,y-26,20,26),'#d9654f','S')+S(rr(x-100,y,200,16,4),c,'S')
def d_board(x,y,t='',c='#3f6b56'): return S(rr(x-330,y,660,330,8),'#b97f4e','M')+S(rr(x-312,y+18,624,294,4),c,'M')+_t(t,x,y+290,54,'#eef4e8')
def d_sign(x,y,t='OPEN',c='#c2413b'): return S(rr(x-len(t)*13-22,y,len(t)*26+44,62,12),c,'M')+_t(t,x,y+45,40,'#fff8ea')
def d_bunting(x,y,t='',c=None): return ln([(-60,y),(540,y+70),(1140,y)],'#8a6a50',4)+''.join(S(f'M{a-24} {y+70*(1-((a-540)/600)**2)}h48l-24 52Z',q,'S') for a,q in zip(range(-20,1140,72),('#ef6a56','#f2b134','#4f9fa8','#8a5aa8','#6fae6a')*4))
def d_tv(x,y,t='',c='#5b8fb8'): return S(rr(x-110,y,220,134,8),'#2b2f36','M')+S(rr(x-98,y+12,196,106,3),c,'S',2)+_t(t,x,y+78,34,'#ffffff')
DECOR=dict(poster=d_poster,clock=d_clock,frame=d_frame,shelf=d_shelf,board=d_board,sign=d_sign,bunting=d_bunting,tv=d_tv)
def indoor(c):
    wl=c.get('wall','#f1e2c6'); v=c.get('view','city'); s=grad('sky',*SKY[v])+f'<rect x="{X0}" y="{Y0}" width="1680" height="1360" fill="{wl}"/>'+soft(el(540,330,620,420),'#fff7e2',.6,30)
    m=mix(wl,'#ffffff',.45); s+=S(f'M{X0} 52H{X1}V74H{X0}Z',m,'S',2.4,dk(wl,.2))+S(f'M{X0} 84H{X1}V92H{X0}Z',m,'S',2,dk(wl,.2))
    dd=c.get('dado','plank'); w=c.get('dado_c','#c98f72')
    if dd:
        s+=f'<rect x="{X0}" y="742" width="1680" height="312" fill="{w}"/>'
        if dd=='plank': s+=''.join(L(f'M{x} 760V1040',dk(w,.35),2.4,.35)+L(f'M{x+4} 760V1040',mix(w,'#fff0d8',.5),2,.35) for x in range(X0,X1,84))
        if dd=='tile': s+=''.join(L(f'M{X0} {y}H{X1}',mix(w,'#ffffff',.5),3,.7) for y in range(790,1040,48))+''.join(L(f'M{x+(24 if j%2 else 0)} {742+j*48}v48',mix(w,'#ffffff',.5),3,.7) for j in range(7) for x in range(X0,X1,96))
        s+=S(f'M{X0} 734H{X1}V758H{X0}Z',mix(w,'#fff4e0',.7),'S',2.6,dk(w,.3))
    for x,W in c.get('windows',[(-66,366),(780,366)]): s+=window(x,W,v)
    for n,*a in c.get('decor',[]): s+=DECOR[n](*a)
    s+=floor(*c.get('floor',('wood','#dcab72')))+S(f'M{X0} 1028H{X1}V1062H{X0}Z',mix(wl,'#ffffff',.5),'S',2.6,dk(wl,.3))+soft(f'M{X0} 1060H{X1}V1100H{X0}Z','#6b3a26',.35,16)
    for n,*a in c.get('back',[]): s+=BACK[n](*a)
    if c.get('rug'): s+=rug(c['rug'])
    lk,lc=c.get('lamps',('dome','#4f8f8a')) or (None,None)
    if lk: s+=''.join(lamp(lk,lc,x) for x in((150,930) if lk!='strip' else (120,960)))
    return s
def outdoor(c):
    v=c.get('view','hills'); g=c.get('ground','#8fb56a'); s=grad('sky',*SKY[v])+f'<rect x="{X0}" y="{Y0}" width="1680" height="1400" fill="url(#sky)"/>'
    if v=='night': s+=view('night',X0,-60,1680,960)
    else: s+=cloud(180,140,2.2)+cloud(860,90,1.8)+cloud(560,250,1.5)+cloud(1000,330,1.2)
    if v=='city': s+=view('city',X0,240,1680,700).split('/>',1)[1]
    if v in('hills','sky'): s+=''.join(S(crv([(X0-40,1100,1),(X0-40,y),(120,y-k),(520,y+k*.5),(900,y-k*.8),(X1+40,y),(X1+40,1100,1)]),q,'L',2.6) for q,y,k in(('#a9c7b0',800,90),('#86ad7e',880,60)))
    if v=='sea': s+=S(f'M{X0} 700H{X1}V1060H{X0}Z','#5fa3bd','L',2)+''.join(ln([(a,b),(a+24,b-5),(a+48,b)],'#dff1f4',4,.6) for a,b in [(random.Random(i).uniform(X0,X1),random.Random(i+99).uniform(730,1000)) for i in range(60)])
    r=random.Random(4)
    s+=S(crv([(X0-20,Y1,1),(X0-20,1010,1),(200,996),(540,1012),(900,994),(X1+20,1010,1),(X1+20,Y1,1)]),g,'L',3)
    if g not in('#e8cf9a',): s+=''.join(L(f'M{a:.0f} {b:.0f}l-5 -{h:.0f}M{a:.0f} {b:.0f}l4 -{h*.8:.0f}',mix(g,q,.35),3,.55) for a,b,h,q in((r.uniform(X0,X1),r.uniform(1030,Y1),r.uniform(9,22),r.choice(('#ffffff','#2a4a20'))) for _ in range(620)))
    if c.get('path'): s+=S('M-260 1240H1340L1420 1880H-340Z',c['path'],'L',3,dk(c['path'],.3))+''.join(L(f'M{r.uniform(-200,1280):.0f} {r.uniform(1260,1860):.0f}h{r.uniform(10,40):.0f}',dk(c['path'],.25),3,.3) for _ in range(120))
    for n,*a in c.get('back',[]):
        if n=='tree': x,k,q=(a+[1,'#6b9a55'])[:3] if len(a)<3 else a; s+=soft(el(x,1040,90*k,14),'#24301a',.4,8)+S(f'M{x-16*k} 1036L{x-11*k} {1036-240*k}H{x+11*k}L{x+16*k} 1036Z','#8a5a3a','M')+S(crv([(x+R*math.cos(i*.52)*(1+(.09 if i%2 else -.04)),1036-330*k+R*.92*math.sin(i*.52)*(1+(.09 if i%2 else -.04))) for R in [130*k] for i in range(12)]),q,'L')
        elif n=='bench': x=a[0]; s+=S(rr(x,900,260,26,6),'#b97f4e','M')+S(rr(x,940,260,26,6),'#b97f4e','M')+S(rr(x-10,990,280,30,6),'#c98f5c','M')+S(rr(x+20,896,14,156,4),'#4a5560','S')+S(rr(x+226,896,14,156,4),'#4a5560','S')
        elif n=='fence': s+=''.join(S(f'M{x} 880l18 -24l18 24v160h-36Z',a[0] if a else '#fbf2e0','S') for x in range(X0,X1,50))+S(f'M{X0} 910H{X1}v18H{X0}Z',a[0] if a else '#fbf2e0','S')
        elif n=='umbrella': x,q=a; s+=L(f'M{x} 1040V640','#e9dcc0',12)+S(crv([(x-190,700,1),(x-130,600),(x,560),(x+130,600),(x+190,700,1),(x+95,684),(x,700,1),(x-95,684)]),q,'L')
        elif n=='house': x,w,q=a; s+=S(rr(x,700,w,350,4),q,'L')+S(f'M{x-30} 706L{x+w/2} 560L{x+w+30} 706Z','#a8543f','L')+S(rr(x+w/2-34,900,68,150,6),'#7a4a2a','M')+''.join(S(rr(z,770,64,74,4),'#bfe0ee','S') for z in(x+24,x+w-88))
        else: s+=BACK[n](*a)
    return s+''.join(DECOR[n](*a) for n,*a in c.get('decor',[]))
def plane(c):
    w='#eef0ee'; q=c.get('accent','#3f6d9a'); s=grad('sky','#5f9bd4','#d6e8f2')+f'<rect x="{X0}" y="{Y0}" width="1680" height="1400" fill="{w}"/>'+soft(el(540,420,640,420),'#fff8e6',.7,30)
    s+=S(f'M{X0} 40H{X1}V250Q540 290 {X0} 250Z','#dfe4e6','L',3)+''.join(S(rr(x,60,300,168,26),'#f8f8f4','L',3,'#a8b0b4')+S(rr(x+120,196,60,14,6),'#a8b0b4','S',2) for x in(-280,40,360,680,1000))+S(f'M{X0} 262Q540 302 {X1} 262V276Q540 316 {X0} 276Z','#fff3c8','S',2,'#c9b98a')
    for x in(-190,30,250,470,690,910,1130): s+=S(rr(x,620,140,196,58),'#fbfaf4','M',3,'#a8b0b4')+clip(rr(x+18,640,104,156,44),view('sky',x+18,640,104,156)+soft(el(x+70,800,90,26),'#ffffff',.95,8))+f'<path d="{rr(x+18,640,104,156,44)}" fill="none" stroke="#8b979d" stroke-width="3"/>'
    s+=S(f'M{X0} 900H{X1}V1060H{X0}Z',mix(q,'#ffffff',.55),'L',3)+S(f'M{X0} 890H{X1}V910H{X0}Z','#fbfaf4','S',2.4,'#a8b0b4')
    return s+floor('carpet',c.get('floor','#5f7488'))+S('M-190 1212H1270L1330 1900H-250Z',mix(c.get('floor','#5f7488'),'#ffffff',.13),'L',3)
def room(c):
    if callable(c): return c()
    return dict(indoor=indoor,outdoor=outdoor,plane=plane)[c.get('kind','indoor')](c)+c.get('extra','')
