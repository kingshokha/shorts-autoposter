import math,colorsys
def hx(c): c=c.lstrip('#'); return [int(c[i:i+2],16) for i in(0,2,4)]
def mix(a,b,t): A,B=hx(a),hx(b); return '#%02x%02x%02x'%tuple(round(x*(1-t)+y*t) for x,y in zip(A,B))
def dk(c,t=.62): return mix(c,'#24100f',t)
def crv(pts,closed=True,t=.5):
    """smooth path through points; a point (x,y,1) is a corner"""
    P=[(p[0],p[1]) for p in pts]; C=[len(p)>2 and p[2] for p in pts]; n=len(P)
    def tan(i):
        if C[i]: return (0,0)
        if closed: a,b=P[i-1],P[(i+1)%n]
        else: a,b=P[max(0,i-1)],P[min(n-1,i+1)]
        return ((b[0]-a[0])*t,(b[1]-a[1])*t)
    d='M%.1f %.1f'%P[0]
    for i in range(n if closed else n-1):
        j=(i+1)%n; a,b=P[i],P[j]; L=math.dist(a,b); ta,tb=tan(i),tan(j)
        def lim(v):
            m=math.hypot(*v); return v if m<=L*1.15 or m==0 else (v[0]*L*1.15/m,v[1]*L*1.15/m)
        ta,tb=lim(ta),lim(tb)
        d+='C%.1f %.1f %.1f %.1f %.1f %.1f'%(a[0]+ta[0]/3*1.15,a[1]+ta[1]/3*1.15,b[0]-tb[0]/3*1.15,b[1]-tb[1]/3*1.15,*b)
    return d+('Z' if closed else '')
from shapely.geometry import Point,Polygon,MultiPoint
from shapely.ops import unary_union
def tube(pts,ws,n=14,cap=True):
    """variable width limb along smooth centre line (clean union outline)"""
    m=len(pts); Q=[];W=[]
    def P(i): return pts[max(0,min(m-1,i))]
    for i in range(m-1):
        for k in range(n):
            u=k/n; p0,p1,p2,p3=P(i-1),P(i),P(i+1),P(i+2)
            f=lambda a,b,c,d:.5*(2*b+(c-a)*u+(2*a-5*b+4*c-d)*u*u+(3*b-a-3*c+d)*u**3)
            Q.append((f(p0[0],p1[0],p2[0],p3[0]),f(p0[1],p1[1],p2[1],p3[1]))); W.append(ws[i]*(1-u)+ws[i+1]*u)
    Q.append(pts[-1]);W.append(ws[-1])
    if cap:
        C=[Point(q[:2]).buffer(w/2,quad_segs=14) for q,w in zip(Q,W)]
        g=unary_union([a.union(b).convex_hull for a,b in zip(C,C[1:])])
    else:
        LL=[];R=[]
        for i,(x,y) in enumerate(Q):
            a=Q[max(0,i-1)];b=Q[min(len(Q)-1,i+1)]; dx,dy=b[0]-a[0],b[1]-a[1]; l=math.hypot(dx,dy) or 1
            LL.append((x-dy/l*W[i]/2,y+dx/l*W[i]/2)); R.append((x+dy/l*W[i]/2,y-dx/l*W[i]/2))
        g=unary_union([MultiPoint([LL[i],LL[i+1],R[i],R[i+1]]).convex_hull for i in range(len(LL)-1)])
    if g.geom_type!='Polygon': g=max(g.geoms,key=lambda q:q.area)
    c=list(g.exterior.simplify(.12).coords)
    return 'M'+'L'.join('%.1f %.1f'%p for p in c[:-1])+'Z'
def S(d,fill,f='M',sw=3.4,ol=None,x=''):
    s=f' stroke="{ol or dk(fill)}" stroke-width="{sw}" stroke-linejoin="round"' if sw else ''
    return f'<path d="{d}" fill="{fill}"{s}{f" filter=\"url(#sh{f})\"" if f else ""} {x}/>'
def L(d,c,w=3,o=1,x=''): return f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" opacity="{o}" {x}/>'
def ln(pts,c,w=3,o=1): return L(crv(pts,False),c,w,o)
def el(cx,cy,rx,ry): return f'M{cx-rx} {cy}a{rx} {ry} 0 1 0 {2*rx} 0a{rx} {ry} 0 1 0 {-2*rx} 0Z'
def rr(x,y,w,h,r): return f'M{x+r} {y}h{w-2*r}a{r} {r} 0 0 1 {r} {r}v{h-2*r}a{r} {r} 0 0 1 {-r} {r}h{-(w-2*r)}a{r} {r} 0 0 1 {-r} {-r}v{-(h-2*r)}a{r} {r} 0 0 1 {r} {-r}Z'
def soft(d,c,o=.3,b=8): return f'<path d="{d}" fill="{c}" opacity="{o}" filter="url(#bl{b})"/>'
def G(s,tx=0,ty=0,r=0,sx=1,sy=None,f=None): 
    return f'<g transform="translate({tx} {ty}) rotate({r}) scale({sx} {sy if sy is not None else abs(sx)})"{f" filter=\"url(#{f})\"" if f else ""}>{s}</g>'
def _sh(i,o,b,so,lo):
    return f'''<filter id="sh{i}" x="-25%" y="-25%" width="150%" height="150%" color-interpolation-filters="sRGB">
<feComponentTransfer in="SourceAlpha" result="inv"><feFuncA type="table" tableValues="1 0"/></feComponentTransfer>
<feOffset in="inv" dx="{-o}" dy="{-o}"/><feGaussianBlur stdDeviation="{b}" result="b1"/><feFlood flood-color="#4a1c3a" flood-opacity="{so}"/><feComposite in2="b1" operator="in"/><feComposite in2="SourceAlpha" operator="in" result="s1"/>
<feOffset in="inv" dx="{o*.8}" dy="{o}"/><feGaussianBlur stdDeviation="{b*.8}" result="b2"/><feFlood flood-color="#fff2cf" flood-opacity="{lo}"/><feComposite in2="b2" operator="in"/><feComposite in2="SourceAlpha" operator="in" result="s2"/>
<feMerge><feMergeNode in="SourceGraphic"/><feMergeNode in="s2"/><feMergeNode in="s1"/></feMerge></filter>'''
DEFS='<defs>'+_sh('L',16,20,.5,.42)+_sh('M',9,10,.46,.4)+_sh('S',4,4.5,.42,.4)+''.join(f'<filter id="bl{b}" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="{b}"/></filter>' for b in(2,4,8,16,30))+'''
<filter id="tex" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB" filterUnits="objectBoundingBox">
<feTurbulence type="fractalNoise" baseFrequency=".55" numOctaves="3" seed="4" result="n"/><feColorMatrix in="n" values="0 0 0 0 .16  0 0 0 0 .08  0 0 0 0 .1  .8 .5 0 0 -.60" result="g"/>
<feTurbulence type="fractalNoise" baseFrequency=".018 .03" numOctaves="4" seed="9" result="m"/><feColorMatrix in="m" values="0 0 0 0 .42  0 0 0 0 .2  0 0 0 0 .16  .5 0 0 0 -.19" result="mm"/>
<feTurbulence type="fractalNoise" baseFrequency=".5" numOctaves="2" seed="21" result="w"/><feColorMatrix in="w" values="0 0 0 0 1  0 0 0 0 .97  0 0 0 0 .9  0 1.0 .4 0 -.66" result="ww"/>
<feMerge result="all"><feMergeNode in="mm"/><feMergeNode in="g"/><feMergeNode in="ww"/></feMerge>
<feComposite in="all" in2="SourceAlpha" operator="in" result="t"/><feComponentTransfer in="t" result="t2"><feFuncA type="linear" slope=".4"/></feComponentTransfer>
<feMerge><feMergeNode in="SourceGraphic"/><feMergeNode in="t2"/></feMerge></filter></defs>'''
_id=[0]
def clip(d,inner):
    _id[0]+=1; return f'<clipPath id="c{_id[0]}"><path d="{d}"/></clipPath><g clip-path="url(#c{_id[0]})">{inner}</g>'
def union(ds,fill,f='M',sw=3.4,ol=None):
    o=ol or dk(fill)
    return f'<g filter="url(#sh{f})">'+''.join(f'<path d="{d}" fill="{o}" stroke="{o}" stroke-width="{sw*2}" stroke-linejoin="round"/>' for d in ds)+''.join(f'<path d="{d}" fill="{fill}"/>' for d in ds)+'</g>'
# ---------- face parts
def eye(cx,cy,rx,ry,look=(0,0),lid=0,low=0,skin='#eebf95',iris='#4a2d1c',pr=None,lash=0,ang=0):
    e=el(cx,cy,rx,ry); pr=pr or rx*.52; px,py=cx+look[0]*(rx-pr*.8),cy+look[1]*(ry-pr*.8); o='#2b1614'
    s=f'<path d="{el(px,py,pr,pr*1.12)}" fill="{iris}"/><path d="{el(px,py,pr*.66,pr*.74)}" fill="#120a0a"/><circle cx="{px-pr*.35}" cy="{py-pr*.42}" r="{pr*.27}" fill="#fff"/><circle cx="{px+pr*.35}" cy="{py+pr*.4}" r="{pr*.12}" fill="#fff" opacity=".7"/>'
    s=f'<path d="{e}" fill="#fffdf6"/>'+soft(f'M{cx-rx} {cy-ry}h{2*rx}v{ry*.7}h{-2*rx}Z','#7a5a70',.35,4)+s
    if lid>0:
        y=cy-ry+2*ry*lid; k=ry*.28; q=f'M{cx-rx-4} {cy-ry-6}H{cx+rx+4}V{y+ang}Q{cx} {y+k} {cx-rx-4} {y-ang}Z'
        s+=f'<path d="{q}" fill="{mix(skin,"#7a3040",.16)}" stroke="{o}" stroke-width="5"/>'
    if low>0:
        y=cy+ry-2*ry*low; s+=f'<path d="M{cx-rx-4} {cy+ry+6}H{cx+rx+4}V{y}Q{cx} {y-ry*.35} {cx-rx-4} {y}Z" fill="{mix(skin,"#7a3040",.1)}" stroke="{dk(skin,.5)}" stroke-width="3"/>'
    s=clip(e,s)+f'<path d="{e}" fill="none" stroke="{dk(skin,.55)}" stroke-width="3"/>'
    if lid<.25: s+=L(f'M{cx-rx} {cy-ry*.25}A{rx} {ry} 0 0 1 {cx+rx} {cy-ry*.25}',o,6.5)
    for i in range(lash):
        sgn=1 if cx>0 else -1; a=math.radians(-25-28*i); s+=L(f'M{cx+sgn*rx*math.cos(a)} {cy+ry*math.sin(a)}l{sgn*11*math.cos(a)} {11*math.sin(a)-3}',o,4.5)
    return s
def shut(cx,cy,w,up=1,c='#2b1614',lash=0):
    """closed eye. up=1 happy arc, -1 sleeping arc"""
    s=L(f'M{cx-w} {cy+up*w*.28}Q{cx} {cy-up*w*.75} {cx+w} {cy+up*w*.28}',c,6.5)
    for i in range(lash):
        sgn=1 if cx>0 else -1; s+=L(f'M{cx+sgn*(w-3-i*9)} {cy+up*w*.18-up*i*5}l{sgn*8} {-8 if up>0 else 9}',c,4)
    return s
def brow(x0,y0,x1,y1,b,w,c):
    mx,my=(x0+x1)/2,(y0+y1)/2-b
    return S(crv([(x0,y0-w*.5),(mx,my-w*.62),(x1,y1-w*.12),(x1,y1+w*.12),(mx,my+w*.42),(x0,y0+w*.5)]),c,'S',2)
def ear(x,y,skin,s=1,sz=1):
    d=crv([(x,y-26*sz),(x+s*18*sz,y-34*sz),(x+s*31*sz,y-14*sz),(x+s*22*sz,y+14*sz),(x+s*8*sz,y+30*sz),(x-s*4,y+20*sz)])
    return S(d,skin,'S')+ln([(x+s*6,y-14*sz),(x+s*19*sz,y-19*sz),(x+s*17*sz,y-2),(x+s*8*sz,y+8*sz)],dk(skin,.45),3,.7)
def head(skin,w=92,h=112,jaw=.72,chin=.36,cheek=1.0):
    d=crv([(0,-h),(w*.72,-h*.82),(w*1.0,-h*.25),(w*.98*cheek,h*.28),(w*jaw,h*.72),(w*chin,h*.98),(0,h*1.03),(-w*chin,h*.98),(-w*jaw,h*.72),(-w*.98*cheek,h*.28),(-w*1.0,-h*.25),(-w*.72,-h*.82)])
    return d,S(d,skin,'L')
def nose(x,y,skin,w=17,h=36,s=1):
    c=dk(skin,.5); f=mix(skin,'#d9573f',.24); w=w*1.12
    return soft(el(x+s*4,y+4,w*1.1,h*.42),'#8a2f2a',.28,4)+S(crv([(x-w*.32,y-h*.5),(x+w*.3,y-h*.45),(x+w*.55,y),(x+w,y+h*.3),(x+w*.55,y+h*.5),(x,y+h*.55),(x-w*.6,y+h*.5),(x-w,y+h*.3),(x-w*.6,y)]),f,'S',0)+ln([(x+s*w*.35,y-h*.45),(x+s*w*.55,y-h*.05),(x+s*w*1.02,y+h*.28),(x+s*w*.6,y+h*.52),(x-s*w*.1,y+h*.5)],c,3.4,.9)+ln([(x-s*w*.55,y+h*.5),(x-s*w*1.0,y+h*.38),(x-s*w*.92,y+h*.14)],c,3,.7)
def blush(xs,y,c='#e4573f',o=.38,r=24): return ''.join(soft(el(x,y,r,r*.72),c,o,8) for x in xs)
def mouth_open(cx,cy,w,h,teeth=1,tongue=1,top=.15,skin='#eebf95'):
    d=crv([(cx-w,cy-h*top),(cx,cy-h*top*.4-2),(cx+w,cy-h*top),(cx+w*.72,cy+h*.55),(cx,cy+h),(cx-w*.72,cy+h*.55)])
    i=f'<path d="{d}" fill="#5c1a1f"/>'
    if tongue: i+=S(el(cx,cy+h*.86,w*.58,h*.42),'#e0706c','S',0)
    if teeth: i+=f'<path d="M{cx-w} {cy-h}H{cx+w}V{cy+h*.12}Q{cx} {cy+h*.3} {cx-w} {cy+h*.12}Z" fill="#fffaf0"/>'
    return clip(d,i)+f'<path d="{d}" fill="none" stroke="#3a1416" stroke-width="4" stroke-linejoin="round"/>'+L(f'M{cx-w*.45} {cy+h*1.17}Q{cx} {cy+h*1.3} {cx+w*.45} {cy+h*1.17}',dk(skin,.4),3,.6)
def scream(cx,cy,w,h,skin):
    d=crv([(cx-w*.72,cy-h*.35),(cx,cy-h*.62),(cx+w*.72,cy-h*.35),(cx+w,cy+h*.45),(cx+w*.55,cy+h*.62),(cx,cy+h*.52),(cx-w*.55,cy+h*.62),(cx-w,cy+h*.45)])
    i=f'<path d="{d}" fill="#4f1519"/>'+S(el(cx,cy+h*.5,w*.62,h*.3),'#e0706c','S',0)+f'<path d="M{cx-w} {cy-h}H{cx+w}V{cy-h*.26}Q{cx} {cy-h*.46} {cx-w} {cy-h*.26}Z" fill="#fffaf0"/>'
    return clip(d,i)+f'<path d="{d}" fill="none" stroke="#3a1416" stroke-width="4"/>'
def glasses(xs,y,rx,ry,c,w=6,arm=95,tint=.16):
    s=''
    for x in xs: s+=f'<path d="{el(x,y,rx,ry)}" fill="#dff1f7" opacity="{tint}"/>'+L(f'M{x-rx*.5} {y-ry*.55}L{x-rx*.15} {y-ry*.75}','#fff',5,.7)+f'<path d="{el(x,y,rx,ry)}" fill="none" stroke="{c}" stroke-width="{w}" filter="url(#shS)"/>'
    a,b=xs; return s+L(f'M{a+rx} {y-4}Q{(a+b)/2} {y-14} {b-rx} {y-4}',c,w)+L(f'M{a-rx} {y-5}L{-arm} {y-9}',c,w*.9)+L(f'M{b+rx} {y-5}L{arm} {y-9}',c,w*.9)
# ---------- hands (local coords, wrist at 0,0, fingers point up -y, right-hand thumb on +x)
def hand(kind,skin,nail=None):
    c=dk(skin,.5)
    if kind=='open':
        F=[([(-19,-34),(-33,-66),(-40,-90)],(17,16,13)),([(-8,-42),(-13,-80),(-15,-107)],(18,17,14)),([(6,-42),(9,-82),(11,-108)],(18,17,14)),([(18,-36),(29,-70),(36,-94)],(17,16,13)),([(20,-14),(42,-30),(56,-50)],(20,18,14))]
        P=crv([(-15,6),(-24,-16),(-26,-40),(-6,-50),(16,-48),(27,-30),(22,-8),(15,6)])
        s=union([P]+[tube(p,w) for p,w in F],skin,'S')+ln([(-12,-22),(0,-30),(14,-26)],c,2.6,.45)+ln([(17,-34),(9,-22),(8,-8)],c,2.6,.5)
        return s
    if kind=='fist':
        P=crv([(-17,6),(-28,-14),(-30,-36),(-16,-48),(4,-52),(22,-47),(31,-30),(26,-10),(16,6)])
        F=[tube([(-22,-38),(-22,-18)],(17,16)),tube([(-7,-43),(-7,-17)],(17,16)),tube([(8,-43),(8,-17)],(17,16)),tube([(22,-38),(21,-18)],(16,15))]
        T=tube([(27,-14),(12,-6),(-6,-9)],(19,18,15))
        return union([P]+F,skin,'S')+''.join(L(f'M{x} -40V-19',c,2.8,.7) for x in(-14.5,.5,15))+union([T],skin,'S',2.6)
    if kind=='grip': # holding something, fingers wrap (side)
        P=crv([(-16,8),(-26,-10),(-26,-34),(-10,-44),(14,-44),(26,-28),(24,-8),(15,8)])
        F=[tube([(-20,-40+i*13),(20,-42+i*13)],(15,14)) for i in range(4)]
        return union([P]+F,skin,'S')+''.join(L(f'M-18 {-33.5+i*13}L22 {-35.5+i*13}',c,2.6,.65) for i in range(3))
    if kind=='flat': # resting on table, seen from front, fingers toward viewer (down)
        F=[tube([(-21+i*14,-4),(-24+i*16,22),(-25+i*17,34+(6 if i in(1,2) else 0))],(18,17,14)) for i in range(4)]
        P=crv([(-26,-30),(0,-38),(26,-30),(31,-4),(20,12),(-20,12),(-31,-4)])
        return union([P]+F+[tube([(26,-14),(42,2),(44,16)],(17,16,13))],skin,'S')+''.join(L(f'M{-14+i*14} 4L{-16+i*16.5} 24',c,2.6,.6) for i in range(3))
    if kind=='cup': # cupped, side view (fingers together, curving)
        F=[tube([(-14+i*9,-30),(-20+i*9,-62+i*2),(-10+i*9,-92+i*6)],(17,16,13)) for i in range(4)][::-1]
        P=crv([(-15,6),(-25,-16),(-22,-42),(4,-48),(22,-38),(24,-12),(15,6)])
        return union([P]+F+[tube([(20,-14),(36,-34),(34,-54)],(18,17,14))],skin,'S')+''.join(ln([(-9+i*9,-36),(-15+i*9,-62),(-6+i*9,-84)],c,2.4,.5) for i in range(3))
def sleeve(pts,ws,col,f='L',cuff=None,cw=None,bl=1):
    s=S(tube(pts,ws),col,f)
    (ax,ay),(bx,by)=pts[0][:2],pts[1][:2]; l=math.dist((ax,ay),(bx,by)); g=1 if ax<450 else -1
    if bl: s+=f'<path d="{el(ax+g*ws[0]*.20,ay+4,ws[0]*.47,ws[0]*.50)}" fill="{col}" filter="url(#bl4)"/>'
    m=pts[len(pts)//2]; d=dk(col,.45)
    s+=ln([(m[0]-ws[1]*.3,m[1]-10),(m[0]-2,m[1]-2),(m[0]+ws[1]*.22,m[1]-8)],d,3,.4)+ln([(m[0]-ws[1]*.2,m[1]+12),(m[0]+4,m[1]+14)],d,3,.32)
    if cuff:
        (x0,y0),(x1,y1)=pts[-2][:2],pts[-1][:2]; l=math.dist((x0,y0),(x1,y1)); ux,uy=(x1-x0)/l,(y1-y0)/l; cw=cw or ws[-1]*1.12
        s+=S(tube([(x1-ux*6,y1-uy*6),(x1+ux*15,y1+uy*15)],(cw,cw),cap=False),cuff,'S')
    return s
# ---------- furniture & props
def chair(c='#4a5a68',w=122,top=350):
    return S(rr(450-w,top,2*w,330,46),c,'L')+S(rr(450-w+20,top+20,2*w-40,280,34),mix(c,'#ffffff',.1),'M',2)
def desk(top='#d9a566',front='#f4eee2',y=640,ex=''):
    leg=mix(top,'#3a2115',.55)
    s=S('M150 700h26v428h-26ZM724 700h26v428h-26Z',leg,'S')
    s+=S(f'M142 {y+58}H758V1086Q758 1098 746 1098H154Q142 1098 142 1086Z',front,'L')
    d=dk(front,.3)
    s+=S(rr(562,y+92,170,104,8),mix(front,'#ffffff',.3),'S',2.6,d)+S(rr(562,y+208,170,104,8),mix(front,'#ffffff',.3),'S',2.6,d)+S(rr(562,y+324,170,104,8),mix(front,'#ffffff',.3),'S',2.6,d)
    for i in range(3): s+=S(rr(622,y+136+116*i,50,13,6),'#b9894e','S',2)
    s+=''.join(L(f'M{x} {y+84}V1078',d,2.6,.22) for x in(248,354,460))
    s+=soft(f'M142 {y+58}H758V{y+104}H142Z','#5b3550',.36,8)
    s+=S(f'M176 {y-32}H724L782 {y+36}Q784 {y+62} 766 {y+62}H134Q116 {y+62} 118 {y+36}Z',top,'M',3.6)
    s+=L(f'M120 {y+38}H780',mix(top,'#fff3d0',.55),3.5,.8)+S(f'M119 {y+40}H781Q783 {y+62} 766 {y+62}H134Q117 {y+62} 119 {y+40}Z',mix(top,'#6b3a1c',.3),'S',2)
    for a,b,k in((200,340,-16),(420,640,-6),(260,520,12),(560,720,20),(150,250,26)): s+=ln([(a,y+k),((a+b)/2,y+k-3),(b,y+k+1)],dk(top,.4),2.2,.28)
    return s+ex
def shadow_on(cx,cy,rx,ry,o=.3): return soft(el(cx,cy,rx,ry),'#3d1a18',o,4)
def mug(x,y,c='#e8604c',s=1,steam=0):
    m=S('M34 -52q34 -2 30 22q-4 24 -34 20',"none",None,11,dk(c,.62))+L('M34 -52q34 -2 30 22q-4 24 -34 20',c,6)
    m=L('M34 -56q36 -2 32 23q-4 26 -36 21',dk(c),15)+L('M34 -56q36 -2 32 23q-4 26 -36 21',c,8)
    m+=S('M-38 -78H38L34 -6Q32 4 20 4H-20Q-32 4 -34 -6Z',c,'M')+S(el(0,-78,38,10),mix(c,'#ffffff',.25),'S',3)+f'<path d="{el(0,-76,31,7)}" fill="#4a2412"/>'
    return shadow_on(x+6,y+3,46*s,11*s)+G(m,x,y,0,s)
def cupgo(c='#fffaf0',lid='#3a2a26',band='#c98b52'): # paper cup, base at 0,0, height 88
    return S('M-24 -76H24L17 0H-17Z',c,'S')+S('M-22.5 -56H22.5L19 -20H-19Z',band,'S',2.4)+S(rr(-27,-86,54,13,5),lid,'S',2.4)+S(rr(-21,-95,42,11,4),lid,'S',2.4)
def sheet(w=90,h=116,c='#fffdf7',lines=6,hd=None):
    s=S(rr(-w/2,-h/2,w,h,3),c,'S',2.6,'#8d8076')
    if hd: s+=f'<rect x="{-w/2+12}" y="{-h/2+12}" width="{w*.5}" height="9" fill="{hd}"/>'
    return s+''.join(L(f'M{-w/2+12} {-h/2+34+i*13}H{w/2-12-(i%3)*12}','#9aa3ad',3,.75) for i in range(lines) if -h/2+34+i*13<h/2-8)
def pile(x,y,n,w=128,seed=1,lean=0):
    import random; r=random.Random(seed); s=shadow_on(x+8,y+2,w*.62,13)
    cols=['#fffdf7','#f6efe0','#fbf7ec','#fffdf7','#f3d9a0','#fffdf7','#bcd6dd']
    for i in range(n):
        dx=r.uniform(-9,9)+lean*(i/n)**1.6; yy=y-i*13; k=w/2; c=cols[r.randrange(len(cols))]; t=r.uniform(-2.5,2.5)
        s+=G(S(f'M{-k} -13H{k}L{k+3} 0H{-k-3}Z',c,'S',2.4,'#8d8076')+L(f'M{-k+4} -6H{k-4}','#a79c90',1.6,.6),x+dx,yy,t)
    yy=y-n*13+3; s+=G(S(f'M{-w/2+16} -22H{w/2-10}L{w/2} 0H{-w/2}Z','#fffdf7','S',2.6,'#8d8076')+''.join(L(f'M{-w/2+26+i*2} {-17+i*6}H{w/2-26}','#9aa3ad',2.4,.7) for i in range(3)),x+lean,yy)
    return s
def laptop_back(x,y,s=1,c='#c9ced4'):
    m=S('M-96 0H96L104 14H-104Z',mix(c,'#5a6470',.25),'S')+S('M-86 -122Q-86 -132 -76 -132H76Q86 -132 86 -122L92 0H-92Z',c,'M')+S(el(0,-66,15,15),mix(c,'#ffffff',.55),'S',2)
    return shadow_on(x,y+12,112*s,14)+G(m,x,y,0,s)
