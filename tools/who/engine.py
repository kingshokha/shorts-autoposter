import os,json,math,sys,subprocess,ctypes,random,numpy as np,cv2
from timeline import *; import fxlib
cv2.setNumThreads(1)
W,H=1080,1920; SC=1.25; HERE=os.path.dirname(os.path.abspath(__file__)); lib=ctypes.CDLL(f'{WK}/blit.so'); F=ctypes.c_float
META=json.load(open(f'{OUT}/art/meta.json')); M=META['ch']; FXM=META['fx']; GEO=META['geo']; U=json.load(open(f'{OUT}/ui/ui.json')); ROUNDS=R; RC={r['c']:r for r in R}
def pm(im):
    a=im[...,3:].astype(np.uint16); r=im.copy(); r[...,:3]=(im[...,:3].astype(np.uint16)*a+127)//255; return np.ascontiguousarray(r[...,[2,1,0,3]])
SPR={}
def spr(n):
    if n not in SPR:
        im=pm(cv2.imread(f'{OUT}/art/{n}.png',-1)); L=[im]
        while min(L[-1].shape[:2])>24 and len(L)<4: L.append(np.ascontiguousarray(cv2.resize(L[-1],((L[-1].shape[1]+1)//2,(L[-1].shape[0]+1)//2),interpolation=cv2.INTER_AREA)))
        SPR[n]=L
    return SPR[n]
def blit(dst,im,A,al=1,mul=(1,1,1),sat=1,clip=None):
    """A: 2x3 im px->screen"""
    if al<=.004: return
    h,w=im.shape[:2]; a,b,c,d,e,f=A; det=a*e-b*d
    if abs(det)<1e-6: return
    xs=[a*x+b*y+c for x in(0,w) for y in(0,h)]; ys=[d*x+e*y+f for x in(0,w) for y in(0,h)]
    x0,x1,y0,y1=int(min(xs))-1,int(max(xs))+2,int(min(ys))-1,int(max(ys))+2
    if clip: y0=max(y0,clip[0]); y1=min(y1,clip[1])
    if x1<=0 or y1<=0 or x0>=dst.shape[1] or y0>=dst.shape[0] or y1<=y0: return
    ia,ib,id_,ie=e/det,-b/det,-d/det,a/det
    lib.blit(dst.ctypes.data_as(ctypes.c_void_p),dst.shape[1],dst.shape[0],im.ctypes.data_as(ctypes.c_void_p),w,h,F(ia),F(ib),F(-ia*c-ib*f),F(id_),F(ie),F(-id_*c-ie*f),F(al),F(mul[0]),F(mul[1]),F(mul[2]),F(sat),x0,y0,x1,y1)
def mm(P,Q_): a,b,c,d,e,f=P; g,h,i,j,k,l=Q_; return (a*g+b*j,a*h+b*k,a*i+b*l+c,d*g+e*j,d*h+e*k,d*i+e*l+f)
def rot(deg,x,y,sx=1,sy=1,dx=0,dy=0):
    r=math.radians(deg); c,s=math.cos(r),math.sin(r); a,b,d,e=c*sx,-s*sy,s*sx,c*sy
    return (a,b,x-a*x-b*y+dx,d,e,y-d*x-e*y+dy)
def draw(dst,ref,A,**k):
    n,ox,oy=ref; L=spr(n); sc=math.sqrt(abs(A[0]*A[4]-A[1]*A[3]))/SC; m=0
    while m<len(L)-1 and sc*2**(m+1)<=1.18: m+=1
    im=L[m]; q=L[0].shape[1]/im.shape[1]/SC; r=L[0].shape[0]/im.shape[0]/SC
    blit(dst,im,mm(A,(q,0,ox,0,r,oy)),**k)
def fx(dst,name,A,x,y,s=1,r=0,al=1,sy=None,**k): 
    al=al*k.pop('_al',1); draw(dst,FXM[name],mm(A,mm((1,0,x,0,1,y),mm(rot(r,0,0),(s,0,0,0,sy if sy is not None else s,0)))),al=al,**k)
g=np.linspace(-1,1,256); rr=np.sqrt(g[None]**2+g[:,None]**2); q=np.clip(1-rr,0,1); q=(q*q*(3-2*q)); GL=np.ascontiguousarray(np.repeat((q*255).astype(np.uint8)[...,None],4,2))
def glow(dst,cx,cy,rx,ry,col,al): blit(dst,GL,(rx/128,0,cx-rx,0,ry/128,cy-ry),al,tuple(c/255 for c in col))
room=cv2.cvtColor(cv2.imread(f'{OUT}/art/room.png'),cv2.COLOR_BGR2RGB); room=cv2.addWeighted(room,.86,np.full_like(room,(246,232,208)),.14,0); 
ROOMA=np.dstack([room,np.full(room.shape[:2],255,np.uint8)]); ROOMA=np.ascontiguousarray(ROOMA)
UI={}
def ui(n):
    if n not in UI: UI[n]=pm(cv2.imread(f'{OUT}/ui/{n}.png',-1))
    return UI[n]
CARDB=1500; CH={r['c']:SLOTS[r['slot']] for r in R}; FRONT=[r['c'] for r in R if r['slot'][0]=='F']; BACK=[r['c'] for r in R if r['slot'][0]=='B']
def _close(i,r):
    if 'close' in r: return r['close']
    g=GEO[r['c']]; sy=r.get('cut',dict(stand=676,seat=690,armchair=690).get(r['bn'],700)); ct=CARDB-U[f'd{i}']['card'][3]+14; hw=max(450-g['left'],g['right']-450)
    return (round(min(1.12,(ct-385)/max(1,sy-g['top'])/1.03,565/hw),3),sy)
CLOSE={r['c']:_close(i,r) for i,r in enumerate(R)}
BADGE={r['c']:r.get('badge',(min(676,GEO[r['c']]['headA'][0]+GEO[r['c']]['headA'][2]+26) if GEO[r['c']]['headA'][2]<400 else 640,max(120,GEO[r['c']]['headA'][1]+62))) for r in R}
CHIP={r['c']:r.get('chip',(450,max(-60,GEO[r['c']]['headB'][1]-32))) for r in R}
IDX={r['c']:i for i,r in enumerate(ROUNDS)}
ez=lambda u:(lambda u:u*u*u*(u*(6*u-15)+10))(min(1,max(0,u)))
cl=lambda u:min(1,max(0,u))
def back(u,s=1.9): u=cl(u)-1; return 1+u*u*((s+1)*u+s)
def elastic(u): return 0 if u<=0 else (0 if u>=1 else math.exp(-5*u)*math.cos(u*15))
def pose(c,t):
    """returns pose, time since swap"""
    m=T[IDX[c]]['main']
    if t<m: return 'A',9
    x=t-m; per=RC[c].get('alt')
    if not per: return 'B',x
    if t>END0: return 'B',9+t-END0
    p=x%(sum(per)); return ('B',p) if p<per[0] else ('A',p-per[0])
def fxs(dst,c,po,A,t,x,k):
    for f in RC[c][po].get('fxs',[]):
        fxlib.run(lambda n,px,py,s,rr,al,sy=None: fx(dst,n,A,px,py,s,rr,al,sy,**k) if al>.01 and s>.01 else None,f,t,x)
def anim(n,t,x,ph):
    """-> поворот головы, сдвиг головы y, сдвиг тела x,y, дыхание, поворот всего"""
    s=math.sin; hr=hy=bx=by=w=0; bs=1+.007*s(t*2.3+ph)
    if n=='nod': p=(t/2.7)%1; v=(p/.78)**2.4 if p<.78 else 1-ez((p-.78)/.12); hr=-5*v+1; hy=9*v
    elif n=='sleep': bs=1+.014*s(t*2.1); hy=-6*s(t*2.1); hr=1.2*s(t*2.1)
    elif n=='tremble': bx=2.2*s(t*40); hr=1.6*s(t*31)+1.5*s(t*1.9)
    elif n=='shake': bx=4.5*s(t*46); hr=3.2*s(t*13)
    elif n=='bounce': by=-18*abs(s(t*5)); hr=3.2*s(t*5)
    elif n=='jump': by=-46*abs(s(t*4.6)); hr=3*s(t*4.6)
    elif n=='sob': by=5*max(0,s(t*9)); hy=4*s(t*9); hr=2.5*s(t*2.2)
    elif n=='chat': hr=3.4*s(t*5.2)+1.5*s(t*8.7); hy=-4*abs(s(t*7.3)); bx=4*s(t*2.4)
    elif n=='chew': hy=4*s(t*11); hr=2*s(t*2)
    elif n=='wobble': hr=5*s(t*1.8); bx=7*s(t*1.8); w=1.0*s(t*1.8)
    elif n=='trip': w=6*back(x/.3)-1.5+2.6*s(t*5.2); hr=4*s(t*2.4+1); by=-26*s(math.pi*cl(x/.32))
    elif n=='dance': hr=6*s(t*6); bx=12*s(t*3); by=-10*abs(s(t*6)); w=2*s(t*3)
    elif n=='lean': hr=2.4*s(t*2.8); bx=6*s(t*1.7); w=.6*s(t*1.7)
    elif n=='laugh': by=-6*abs(s(t*14)); hr=4*s(t*3); hy=-3*abs(s(t*14))
    elif n=='still': hr=.6*s(t*1.3)
    else: hr=2.0*s(t*1.7+ph); bx=4*s(t*1.2+ph)
    return hr,hy,bx,by,bs,w
def char(dst,c,cam,t,lit=0,dim=0,al=1,clip=None):
    X,Y,S=CH[c]; zx,zy,z=cam; po,x=pose(c,t); sc=S*z
    B=(sc,0,(X-450*S)*z+zx,0,sc,(Y-1128*S)*z+zy)
    d=1-.40*dim; b=1+.05*lit; k=dict(al=al,mul=(d*b,d*.985*b,d*1.0*b),sat=1-.22*dim,clip=clip)
    if 1:
        glow_y=(Y-4)*z+zy; r=(330 if not RC[c]['stand'] else 150)*sc
        if clip is None or glow_y<clip[1]: 
            if clip is None: glow(dst,X*z+zx,glow_y,r*1.12,30*sc*1.3,(45,22,14),.62*al)
    i=IDX[c]; ph=i*1.7; br=math.sin(t*2.3+ph); q_=elastic(x/.5) if t>T[i]['main'] else 0
    sx,sy=1-.10*q_,1+.12*q_
    hr,hy,bx,by,bs,w=anim(RC[c][po]['anim'],t,x,ph); whole=rot(w,450,1128) if w else (1,0,0,0,1,0)
    py=1128 if RC[c]['stand'] else 700; BD=mm(B,mm(whole,rot(0,450,py,sx,bs*sy,bx,by)))
    bl=((t*1.0+ph*1.3)%3.3)<.12 and t>1
    for l in M[c][po]:
        ro=l['role']; ref=l['a']
        if ro=='static': A=mm(B,whole)
        elif ro=='head':
            px,py_=l['piv'] or (450,430); A=mm(BD,rot(hr,px,py_,1,1,0,hy+1.5*br))
            if bl and 'blink' in l: ref=l['blink']
        else: A=BD
        draw(dst,ref,A,**k)
    fxs(dst,c,po,B,t,x,dict(mul=k['mul'],sat=k['sat'],clip=k['clip'],_al=k['al']))
def overlay(dst,c,cam,t,act,vis,e):
    """badges and chips"""
    X,Y,S=CH[c]; zx,zy,z=cam; i=IDX[c]; tin=T[i]['zin']; ce=T[i]['zout']+.72; k=S/.445*.0+1
    f=lambda sx,sy:((X+(sx-450)*S)*z+zx,(Y+(sy-1128)*S)*z+zy)
    if t<tin+.2:
        x,y=f(*BADGE[c]); y+=3*math.sin(t*2.4+i*2); s=z*(.92 if c in FRONT else .84)*(1+.34*act)*(1-cl((t-tin)/.18))*vis
        if s>.02: glow(dst,x+2,y+9,46*s,40*s,(60,30,10),.42*vis); draw(dst,FXM['qb'],(s,0,x,0,s,y),al=vis)
    elif t>ce:
        x,y=f(*CHIP[c]); im=ui('c_'+c); r=U['c_'+c]; s=.80*z*back((t-ce)/.32,2.6)*(1+.0*act); y+=2*math.sin(t*2+i)
        cx,cy=r[0]+r[2]/2,r[1]+r[3]/2; x=max(x,(cx-r[0]+14)*s) if e<.02 else x
        if e<.02: x=min(x,W-(r[2]/2+14)*s)
        blit(dst,im,(s,0,x-cx*s,0,s,y-cy*s),vis)
gy=np.arange(H,dtype=np.float32); TOP=np.clip((372-gy)/130,0,1); TOP=TOP*TOP*(3-2*TOP); TOP=(np.repeat((TOP*255).astype(np.uint8)[:,None,None],4,2)); TOP=np.ascontiguousarray(np.repeat(TOP,8,1))
def blur(im,s):
    if s<.6: return im
    f=1 if s<3 else 2 if s<7 else 4
    if f==1: return cv2.GaussianBlur(im,(0,0),s)
    q=cv2.resize(im,(W//f,H//f),interpolation=cv2.INTER_AREA); q=cv2.GaussianBlur(q,(0,0),s/f); return cv2.resize(q,(W,H),interpolation=cv2.INTER_LINEAR)
END=cv2.cvtColor(cv2.imread(f'{OUT}/ui/end.png'),cv2.COLOR_BGR2RGB)
def rect(dst,x0,y0,x1,y1,col,al=1):
    x0,y0,y1=round(x0),round(y0),round(y1); n=int(x1-x0); fr=x1-x0-n
    if n<1: return
    for u,v,k in((x0,x0+n,1),(x0+n,x0+n+1,fr)):
        r=dst[y0:y1,u:v]; r[:]=(r*(1-al*k)+np.array(col,np.float32)*al*k+.5).astype(np.uint8)
def bar(dst,x0,y0,x1,y1,col):
    if x1-x0<2: return
    r=(y1-y0)/2; n=8
    p=np.array([[x0+r,y0+r],[max(x0+r,x1-r),y0+r]]); cv2.line(dst,tuple(int(v*16) for v in p[0]),tuple(int(v*16) for v in p[1]),col,int(y1-y0),cv2.LINE_AA,4)
def detail(dst,i,t):
    d=T[i]; u=U[f'd{i}']; ca=cl((t-d['zin']-.36)/.26); co=cl((t-d['zout'])/.24); al=ca*(1-co)
    if al<=0: return
    x0,y0,w,h=u['card']; ox=110-x0; oy=round(CARDB-h-y0+70*(1-back(ca,1.2))+46*ez(co)); blit(dst,ui(f'd{i}_bg'),(1,0,ox,0,1,oy),al)
    mx,my,mw,mh=u['mw']; p=ez((t-d['main']-.02)/.42)
    if p>0: rect(dst,ox+mx-10,oy+my+mh*.53,ox+mx-10+(mw+24)*p,oy+my+mh*.93,(251,220,156),al)
    im=ui(f'd{i}_dim').copy(); act,done=ui(f'd{i}_act'),ui(f'd{i}_done')
    def bl(r,src,a):
        if a<=0: return
        X0,Y0,X1,Y1=int(r[0])-6,int(r[1])-3,int(r[0]+r[2])+7,int(r[1]+r[3])+4; im[Y0:Y1,X0:X1]=cv2.addWeighted(im[Y0:Y1,X0:X1],1-a,src[Y0:Y1,X0:X1],a,0)
    nx=d['easy'][1:]+[d['main']]
    for r,a,b in zip(u['e'],d['easy'],nx): bl(r,act,cl((t-a)/.14)); bl(r,done,cl((t-b)/.2))
    bl(u['m'],act,cl((t-d['main'])/.14))
    for j,(r,a) in enumerate(zip(u['w'],d['words'])): bl((r[0]+5,r[1]+2,r[2]-9,r[3]-5),act,cl((t-a)/.12))
    blit(dst,np.ascontiguousarray(im),(1,0,ox,0,1,oy),al)
    for j,(r,a) in enumerate(zip(u['w'],d['words'])):
        n=d['words'][j+1] if j+1<len(d['words']) else 1e9
        if a<=t<n: rect(dst,ox+r[0],oy+r[1]+r[3]-3,ox+r[0]+r[2]*ez((t-a)/.16),oy+r[1]+r[3]+2,(242,177,52),al)
def frame(t):
    if t>=CUT:
        z=1+.035*(t-CUT)/(TOTAL-CUT); im=cv2.warpAffine(END,np.float32([[z,0,540*(1-z)],[0,z,1000*(1-z)]]),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); return im
    # which camera
    i=max([k for k,d in enumerate(T) if t>=d['zin']],default=-1); e=0; foc=None
    if i>=0:
        d=T[i]; foc=ROUNDS[i]['c']; e=ez((t-d['zin'])/.78)*(1-ez((t-d['zout'])/.74)); e=e if e>.0004 else 0
    if e==0: foc=None
    dr=1+.012*math.sin(t*.55); cx,cy,z=540+5*math.sin(t*.42),960+4*math.cos(t*.37),1.012*dr
    def cam(k):
        if not foc: return (540-cx*z+0,960-cy*z,z)
        X,Y,S=CH[foc]; cs,sy=CLOSE[foc]; push=1+.03*cl((t-d['zin'])/(d['zout']-d['zin'])); Z=cs*push/S; h=U[f'd{i}']['card'][3]; ty=CARDB-h+14
        wx,wy=X,Y+(sy-1128)*S; zz=math.exp(math.log(z)*(1-e)+math.log(Z)*e)
        # screen position of focus point moves from wide to target
        sx0,sy0=(wx-cx)*z+540,(wy-cy)*z+960; u=(zz-z)/(Z-z); fx_,fy_=sx0+(494-sx0)*u,sy0+(ty-sy0)*u
        zl=z+(zz-z)*k; return (fx_-wx*zl,fy_-wy*zl,zl)
    fb=foc in BACK; c0=cam(1); cbg=cam(.80 if foc else 1); cb=c0 if fb else cam(.86); cf=c0 if not fb else cam(1.35)
    # spotlight
    r=next((k for k,d_ in enumerate(T) if t<d_['zout']+.32),None); lit={}; dim=0
    if r is not None:
        d_=T[r]; hs=d_['hops']
        if t>=hs[0][0]-.05 :
            dim=cl((t-hs[0][0]+.05)/.12); cur=[h for h in hs if t>=h[0]-.03]; 
            for n,(ht,c) in enumerate(hs):
                nt=hs[n+1][0] if n+1<len(hs) else 1e9; lit[c]=max(lit.get(c,0),cl((t-ht+.05)/.10)*(1-cl((t-nt+.03)/.10)))
            if t>d_['zout']: dim*=1-ez((t-d_['zout'])/.5); 
        if t>d_['zout']: lit={c:v*(1-ez((t-d_['zout'])/.5)) for c,v in lit.items()}
    dst=np.empty((H,W,3),np.uint8); dst[:]=(238,224,200)
    bx,by,bz=cbg; rm=1-.10*dim*(1-e*.7); blit(dst,ROOMA,(bz,0,-300*bz+bx,0,bz,-300*bz+by),1,(rm,rm*.99,rm*.985))
    top_=[]
    def spot(c,cm,a):
        X,Y,S=CH[c]; zx,zy,z_=cm; s=S*z_
        glow(dst,X*z_+zx,(Y-610*S)*z_+zy,620*s,760*s,(255,216,104),.78*a); glow(dst,X*z_+zx,(Y-10*S)*z_+zy,470*s,95*s,(248,190,50),.75*a)
    vis=1-ez(e/.55)
    for c in BACK:
        if c==foc: continue
        a=lit.get(c,0)
        if a: spot(c,cb,a)
        char(dst,c,cb,t,a,dim*(1-a)*(1-.75*e)); 
    for c in BACK:
        if c!=foc: overlay(dst,c,cb,t,lit.get(c,0),1 if not foc else vis,e)
    fa=1-ez((e-.05)/.5) if foc else 1
    order=FRONT
    if not fb:
        pass
    for c in order:
        if c==foc: continue
        a=lit.get(c,0)
        if a: spot(c,cf,a)
        char(dst,c,cf,t,a,dim*(1-a),al=fa)
    for c in FRONT:
        if c!=foc: overlay(dst,c,cf,t,lit.get(c,0),fa,e)
    if foc:
        dst=np.ascontiguousarray(blur(dst,19*e**1.3)); 
        a=lit.get(foc,0); spot(foc,c0,max(a*(1-e*.45),0))
        if e>.02: blit(dst,TOP,(W/8,0,0,0,1,0),.96*ez(e*1.2),(243/255,237/255,225/255))
        ct=int(CARDB-U[f'd{i}']['card'][3]+22); ca=cl((t-d['zin']-.36)/.26)*(1-cl((t-d['zout'])/.24))
        if ca<=0: char(dst,foc,c0,t,a,0)
        else:
            char(dst,foc,c0,t,a,0,clip=(0,ct)); char(dst,foc,c0,t,a,0,al=(1-ca),clip=(ct,H))
        overlay(dst,foc,c0,t,0,1,e)
        detail(dst,i,t)
    # header
    for k,d_ in enumerate(T):
        a0=1 if k==0 else ez((t-d_['t0']+.02)/.26); a1=1-ez((t-d_['zin']-.02)/.3); oy=248-round(18*(1-a0))
        if a0*a1>0 and t<d_['zin']+.4:
            blit(dst,ui(f'h{k}'),(1,0,70,0,1,oy),a0*a1); tr=U[f'h{k}']['track']; p=cl((t-d_['hops'][0][0])/(d_['zin']-d_['hops'][0][0]))
            if p>0: rect(dst,70+tr[0]+3,oy+tr[1],70+tr[0]+max(6,tr[2]*p)-3,oy+tr[1]+tr[3],(242,177,52),a0*a1); 
        ta=a0*(1-ez((t-d_['zout'])/.25))
        if ta>0: blit(dst,ui(f't{k}'),(1,0,70,0,1,oy),ta)
    if t>END0: a0=ez((t-END0)/.28); blit(dst,ui('hend'),(1,0,70,0,1,248-round(18*(1-a0))),a0)
    return dst
def times():
    o=[0,(T[0]['hops'][1][0]+.2)]
    for d in T: o+=[d['main']-.25,d['main']+1.15,d['words'][-1]+.1]
    return o+[T[2]['hops'][2][0]+.2,END0+1.2,CUT+1]
if __name__=='__main__':
    m=sys.argv[1]
    if m=='still':
        for a in sys.argv[2:]: cv2.imwrite(f'{OUT}/s_{a}.jpg',cv2.cvtColor(frame(float(a)),cv2.COLOR_RGB2BGR),[1,92]); print(f'{OUT}/s_{a}.jpg')
    elif m=='preview':
        ts=times(); f=[cv2.resize(frame(t),(378,672),interpolation=cv2.INTER_AREA) for t in ts]; 
        while len(f)%5: f.append(np.zeros_like(f[0]))
        cv2.imwrite(f'{OUT}/preview.jpg',cv2.cvtColor(np.vstack([np.hstack(f[i:i+5]) for i in range(0,len(f),5)]),cv2.COLOR_RGB2BGR),[1,90]); print(f'{OUT}/preview.jpg',[round(t,2) for t in ts])
    else:
        a,b,o=int(m),int(sys.argv[2]),sys.argv[3]
        p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-preset','veryfast','-crf','14','-threads','1','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-video_track_timescale','30000',o+'.tmp.mp4'],stdin=subprocess.PIPE)
        for n in range(a,b): p.stdin.write(frame(n/30).tobytes())
        p.stdin.close(); assert p.wait()==0; os.rename(o+'.tmp.mp4',o)
